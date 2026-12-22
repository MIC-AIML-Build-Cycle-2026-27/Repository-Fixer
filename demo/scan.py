"""Demo: scan any source files with the reviewer and write an HTML report.

    python demo/scan.py demo/vulnerable/shop_api.py                 # Semgrep + local model
    python demo/scan.py demo/vulnerable/shop_api.py --no-ai         # Semgrep + secrets only
    python demo/scan.py src/ --out demo/report.html --open

Each file is treated as newly added in a PR, so every line is in scope.
"""

from __future__ import annotations

import argparse
import html
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import code_reviewer as cr  # noqa: E402

EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".go", ".rb", ".php"}
SEV_COLOR = {"critical": "#b42318", "high": "#c4320a", "medium": "#b54708", "low": "#175cd3", "info": "#475467"}


def collect(paths: list[str]) -> list[Path]:
    out: list[Path] = []
    for p in map(Path, paths):
        if p.is_dir():
            out += sorted(f for f in p.rglob("*") if f.suffix in EXTS and ".venv" not in f.parts)
        elif p.is_file():
            out.append(p)
    return out


def build_request(files: list[Path]) -> cr.ReviewRequest:
    changed = []
    for f in files:
        content = f.read_text(errors="replace")
        rel = f.resolve().relative_to(ROOT) if f.resolve().is_relative_to(ROOT) else f.name
        changed.append(cr.ChangedFile(path=str(rel), status="added", patch=cr.patch_for_new_file(content),
                                      content=content))
    return cr.ReviewRequest(repo_full_name="demo/scan", pr_number=0, head_sha="local", title="Local scan",
                            files=changed)


def render(result: cr.ReviewResult, sources: dict[str, list[str]], elapsed: float) -> str:
    s = result.stats
    counts: dict[str, int] = {}
    for f in result.findings:
        counts[f.severity.value] = counts.get(f.severity.value, 0) + 1
    chips = "".join(
        f'<span class="chip" style="background:{SEV_COLOR[k]}">{counts[k]} {k}</span>'
        for k in ("critical", "high", "medium", "low", "info") if k in counts
    )
    cards = []
    for f in result.findings:
        lines = sources.get(f.file_path, [])
        lo, hi = max(1, f.start_line - 2), min(len(lines), f.end_line + 2)
        code = "".join(
            f'<div class="ln{" hit" if f.start_line <= n <= f.end_line else ""}"><span>{n}</span>'
            f"{html.escape(cr.mask(lines[n - 1]))}</div>"
            for n in range(lo, hi + 1)
        )
        found_by = {"semgrep": "Semgrep", "secrets": "Secrets scan", "triage": "AI triage",
                    "deep": "AI deep review"}[f.source.value]
        cards.append(f"""
<article class="card">
  <header>
    <span class="sev" style="background:{SEV_COLOR[f.severity.value]}">{f.severity.value}</span>
    <h2>{html.escape(f.title)}</h2>
  </header>
  <div class="meta"><code>{html.escape(f.file_path)}:{f.start_line}</code> · {f.category.value.replace("_", " ")}
    · found by <b>{found_by}</b> · confidence {f.confidence:.0%}</div>
  <pre class="code">{code}</pre>
  <p>{html.escape(f.message)}</p>
  {f'<p class="fix"><b>Suggested fix:</b> {html.escape(f.suggestion)}</p>' if f.suggestion else ""}
</article>""")
    deep = f"deep <code>{s.deep_model}</code>" if s.deep_model else "deep review off (fast mode)"
    ai = (f"triage <code>{s.triage_model}</code>, {deep}"
          if s.ai_status == "ok" else f"AI status: {s.ai_status}")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Security scan report</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
  body {{ font: 15px/1.5 -apple-system, system-ui, sans-serif; margin: 0; background: #f6f7f9; color: #101828; }}
  main {{ max-width: 920px; margin: 0 auto; padding: 32px 20px 64px; }}
  h1 {{ margin: 0 0 4px; font-size: 26px; }}
  .sub {{ color: #475467; margin-bottom: 18px; }}
  .stats {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 18px 0; }}
  .stat {{ background: #fff; border: 1px solid #e4e7ec; border-radius: 10px; padding: 12px 14px; }}
  .stat b {{ display: block; font-size: 22px; }} .stat span {{ color: #475467; font-size: 13px; }}
  .chip, .sev {{ color: #fff; border-radius: 999px; padding: 2px 10px; font-size: 12px; font-weight: 600;
                 text-transform: uppercase; margin-right: 6px; }}
  .card {{ background: #fff; border: 1px solid #e4e7ec; border-radius: 12px; padding: 16px 18px; margin: 14px 0; }}
  .card header {{ display: flex; align-items: center; gap: 6px; }}
  .card h2 {{ font-size: 17px; margin: 0; }}
  .meta {{ color: #475467; font-size: 13px; margin: 6px 0 10px; }}
  .code {{ background: #0f172a; color: #e2e8f0; border-radius: 8px; padding: 8px 0; overflow-x: auto;
           font: 13px/1.6 ui-monospace, Menlo, monospace; margin: 0; }}
  .ln {{ padding: 0 14px; white-space: pre; }} .ln span {{ display: inline-block; width: 34px; color: #64748b; }}
  .ln.hit {{ background: rgba(248, 113, 113, .22); border-left: 3px solid #f87171; padding-left: 11px; }}
  .fix {{ background: #ecfdf3; border: 1px solid #abefc6; border-radius: 8px; padding: 8px 12px; }}
  footer {{ color: #667085; font-size: 13px; margin-top: 24px; }}
</style></head>
<body><main>
  <h1>Security scan report</h1>
  <div class="sub">{len(sources)} file(s) · {ai} · runs fully on this machine, no code sent to any hosted API</div>
  <div>{chips or "No findings"}</div>
  <div class="stats">
    <div class="stat"><b>{len(result.findings)}</b><span>findings</span></div>
    <div class="stat"><b>{s.static_findings}</b><span>from Semgrep + secrets</span></div>
    <div class="stat"><b>{s.ai_findings}</b><span>raised by the local model</span></div>
    <div class="stat"><b>{elapsed:.1f}s</b><span>total time</span></div>
  </div>
  {"".join(cards)}
  <footer>Status: {result.status} · {s.llm_calls} model calls, {s.prompt_tokens + s.completion_tokens} tokens,
    {s.llm_json_failures} JSON failures · prompt {s.prompt_version}</footer>
</main></body></html>
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+", help="files or directories to scan")
    ap.add_argument("--out", default=str(ROOT / "demo" / "report.html"))
    ap.add_argument("--no-ai", action="store_true", help="Semgrep + secrets only")
    ap.add_argument("--open", action="store_true", help="open the report when done (macOS)")
    args = ap.parse_args()

    files = collect(args.paths)
    if not files:
        ap.error("no source files found")
    req = build_request(files)
    cfg = cr.get_config()
    if args.no_ai:
        cfg = cfg.with_overrides(enable_ai=False)
    print(f"Scanning {len(files)} file(s) with {'Semgrep only' if args.no_ai else cfg.triage_model}...")
    t0 = time.monotonic()
    result = cr.run_review(req, cfg)
    elapsed = time.monotonic() - t0
    sources = {f.path: (f.content or "").splitlines() for f in req.files}
    Path(args.out).write_text(render(result, sources, elapsed))
    for f in result.findings:
        print(f"  [{f.severity.value:>8}] {f.file_path}:{f.start_line}  {f.title}  ({f.source.value})")
    print(f"{len(result.findings)} finding(s) in {elapsed:.1f}s, status {result.status}. Report: {args.out}")
    if args.open:
        subprocess.run(["open", args.out], check=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
