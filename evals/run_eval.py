"""Phase 6: evaluate the reviewer and print one results table.

    python evals/run_eval.py                       # all modes, default dataset
    python evals/run_eval.py --modes static        # no model server needed
    python evals/run_eval.py --models qwen2.5-coder:7b,deepseek-coder-v2:16b
    python evals/run_eval.py --out evals/results.md --json evals/results.json

Cases come from:
  * tests/samples/manifest.json  (hand-built snippets; positives + clean negatives)
  * evals/dataset/*.json         (your real-world cases; format in evals/dataset/README.md)

Modes (the ablations from the plan):
  static  Semgrep + secrets only
  triage  static + small-model triage (no deep review)
  full    static + triage + deep review on escalated files

Metrics: precision / recall per vulnerability class, false positives per clean PR,
line accuracy, JSON validity rate, latency per PR, tokens per PR.
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import code_reviewer as cr  # noqa: E402

SAMPLES = ROOT / "tests" / "samples"
DATASET = ROOT / "evals" / "dataset"
LINE_TOLERANCE = 2


@dataclass
class Case:
    name: str
    request: cr.ReviewRequest
    expected: list[dict] = field(default_factory=list)  # [{"file_path", "line", "category"}]

    @property
    def is_negative(self) -> bool:
        return not self.expected


def _new_file(path: str, content: str) -> cr.ChangedFile:
    return cr.ChangedFile(path=path, status="added", patch=cr.patch_for_new_file(content), content=content)


def _request(name: str, files: list[cr.ChangedFile]) -> cr.ReviewRequest:
    return cr.ReviewRequest(repo_full_name=f"eval/{name}", pr_number=1, head_sha="eval", files=files)


def load_cases(include_samples: bool = True, dataset: Path = DATASET) -> list[Case]:
    cases: list[Case] = []
    if include_samples:
        manifest = json.loads((SAMPLES / "manifest.json").read_text())
        for v in manifest["vulnerable"]:
            content = (SAMPLES / v["file"]).read_text()
            cases.append(Case(v["file"], _request(v["file"], [_new_file(v["file"], content)]),
                              [{"file_path": v["file"], **e} for e in v["expected"]]))
        for rel in manifest["clean"]:
            cases.append(Case(rel, _request(rel, [_new_file(rel, (SAMPLES / rel).read_text())])))
    for path in sorted(dataset.glob("*.json")):
        raw = json.loads(path.read_text())
        for i, item in enumerate(raw if isinstance(raw, list) else [raw]):
            if "request" in item:
                req = cr.ReviewRequest.model_validate(item["request"])
            else:
                req = _request(item["name"], [_new_file(p, c) for p, c in item["files"].items()])
            cases.append(Case(item.get("name", f"{path.stem}#{i}"), req, item.get("expected", [])))
    return cases


def match(findings: list[cr.Finding], expected: list[dict]) -> tuple[int, int, int, int, list[tuple[str, str]]]:
    """Greedy one-to-one matching. Returns (tp, fp, fn, exact_line_hits, per-class events)."""
    unmatched = list(expected)
    tp = fp = exact = 0
    events: list[tuple[str, str]] = []
    for f in findings:
        hit = None
        for e in unmatched:
            if f.file_path == e["file_path"] and f.category.value == e["category"] and \
                    f.start_line - LINE_TOLERANCE <= e["line"] <= f.end_line + LINE_TOLERANCE:
                hit = e
                break
        if hit:
            unmatched.remove(hit)
            tp += 1
            exact += int(f.start_line <= hit["line"] <= f.end_line)
            events.append((hit["category"], "tp"))
        else:
            fp += 1
            events.append((f.category.value, "fp"))
    events += [(e["category"], "fn") for e in unmatched]
    return tp, fp, len(unmatched), exact, events


def evaluate(cases: list[Case], cfg: cr.Config, label: str) -> dict:
    per_class: dict[str, dict[str, int]] = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})
    tp = fp = fn = exact = 0
    neg_fps: list[int] = []
    latencies: list[float] = []
    tokens: list[int] = []
    llm_calls = json_failures = 0
    ai_statuses: set[str] = set()
    for case in cases:
        t0 = time.monotonic()
        result = cr.run_review(case.request, cfg)
        latencies.append(time.monotonic() - t0)
        s = result.stats
        tokens.append(s.prompt_tokens + s.completion_tokens)
        llm_calls += s.llm_calls
        json_failures += s.llm_json_failures
        ai_statuses.add(s.ai_status)
        a, b, c, d, events = match(result.findings, case.expected)
        tp, fp, fn, exact = tp + a, fp + b, fn + c, exact + d
        for cat, kind in events:
            per_class[cat][kind] += 1
        if case.is_negative:
            neg_fps.append(len(result.findings))

    def ratio(x: int, y: int) -> float | None:
        return round(x / y, 3) if y else None

    return {
        "mode": label,
        "model": cfg.triage_model if cfg.enable_ai else "-",
        "deep_model": (cfg.deep_model or cfg.triage_model) if cfg.enable_ai and cfg.enable_deep else "-",
        "cases": len(cases),
        "precision": ratio(tp, tp + fp),
        "recall": ratio(tp, tp + fn),
        "fp_per_clean_pr": round(statistics.mean(neg_fps), 2) if neg_fps else None,
        "line_accuracy": ratio(exact, tp),
        "json_validity": ratio(llm_calls - json_failures, llm_calls) if llm_calls else None,
        "latency_p50_s": round(statistics.median(latencies), 2),
        "latency_max_s": round(max(latencies), 2),
        "tokens_per_pr": round(statistics.mean(tokens)),
        "ai_status": ",".join(sorted(ai_statuses)),
        "per_class": {k: {**v, "precision": ratio(v["tp"], v["tp"] + v["fp"]), "recall": ratio(v["tp"], v["tp"] + v["fn"])}
                      for k, v in sorted(per_class.items())},
        "prompt_version": cr.PROMPT_VERSION,
    }


def _fmt(v) -> str:
    return "-" if v is None else str(v)


def to_markdown(rows: list[dict]) -> str:
    cols = ["mode", "model", "deep_model", "cases", "precision", "recall", "fp_per_clean_pr", "line_accuracy",
            "json_validity", "latency_p50_s", "latency_max_s", "tokens_per_pr", "ai_status"]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    out += ["| " + " | ".join(_fmt(r[c]) for c in cols) + " |" for r in rows]
    out += ["", "Per-class precision / recall:", ""]
    classes = sorted({c for r in rows for c in r["per_class"]})
    out.append("| class | " + " | ".join(f"{r['mode']} ({r['model']})" for r in rows) + " |")
    out.append("|" + "---|" * (len(rows) + 1))
    for c in classes:
        cells = []
        for r in rows:
            pc = r["per_class"].get(c)
            cells.append(f"{_fmt(pc['precision'])} / {_fmt(pc['recall'])}" if pc else "-")
        out.append(f"| {c} | " + " | ".join(cells) + " |")
    out.append(f"\nPrompt version: `{cr.PROMPT_VERSION}`. Line tolerance: ±{LINE_TOLERANCE}.")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modes", default="static,triage,full")
    ap.add_argument("--models", default="", help="comma-separated triage models to compare (default: config)")
    ap.add_argument("--deep-model", default=None)
    ap.add_argument("--no-samples", action="store_true", help="only use evals/dataset/*.json")
    ap.add_argument("--offline", action="store_true", help="local Semgrep rules only (no registry download)")
    ap.add_argument("--out", help="write the markdown table here")
    ap.add_argument("--json", dest="json_out", help="write raw results JSON here")
    args = ap.parse_args()

    base = cr.Config.from_env().with_overrides(review_timeout_s=600, max_concurrent_reviews=1)
    if args.offline:
        base = base.with_overrides(semgrep_configs=(str(cr.RULES_DIR),))
    if args.deep_model is not None:
        base = base.with_overrides(deep_model=args.deep_model)
    cases = load_cases(include_samples=not args.no_samples)
    models = [m for m in args.models.split(",") if m] or [base.triage_model]

    rows = []
    for mode in [m.strip() for m in args.modes.split(",") if m.strip()]:
        if mode == "static":
            rows.append(evaluate(cases, base.with_overrides(enable_ai=False), "static"))
            continue
        for model in models:
            cfg = base.with_overrides(enable_ai=True, enable_deep=(mode == "full"), triage_model=model)
            row = evaluate(cases, cfg, mode)
            if "unavailable" in row["ai_status"] or "error" in row["ai_status"]:
                print(f"warning: {mode}/{model}: local model server unavailable; row reflects static fallback",
                      file=sys.stderr)
            rows.append(row)

    table = to_markdown(rows)
    print(table)
    if args.out:
        Path(args.out).write_text(table + "\n")
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(rows, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
