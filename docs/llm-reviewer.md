# LLM reviewer (`code_reviewer.py`)

The LLM team's whole deliverable is one file, [`code_reviewer.py`](../code_reviewer.py). The backend imports one function and gets one object back. All AI runs on a **local** model server, so PR code never goes to a hosted API.

```
GitHub webhook → Backend (FastAPI + queue) → code_reviewer.run_review(req) → ReviewResult
                                                        ├─ backend posts inline comments
                                                        └─ backend stores rows → frontend
```

## Contract for the backend

```python
from code_reviewer import ReviewRequest, ChangedFile, run_review, ReviewTimeout, LLMUnavailable

req = ReviewRequest(
    repo_full_name="acme/shop", pr_number=42, head_sha="9f1c2ab", base_sha="1d0e3f4",
    repo_path="/work/acme-shop@9f1c2ab",          # head checked out on disk (preferred)
    files=[ChangedFile(path="app/db.py", status="modified", patch=gh_file["patch"])],
)
result = run_review(req)       # synchronous; call it from the worker (or asyncio.to_thread)
```

- `patch` is the `patch` field from GitHub's *List pull request files* API. Instead of `repo_path`, you can send each file's full head `content`.
- Every `Finding` has `file_path`, `start_line` and `end_line` on the **RIGHT** side, already validated against the diff, so it can go straight into `POST /pulls/{n}/comments` (`line`, plus `start_line` when they differ, with `side: "RIGHT"`).
- `result.summary_markdown` is the PR-level comment.
- `result.status == "partial"` means some checks did not finish (model down, budget hit, file cap). Findings are still valid; the summary says what was skipped.
- `run_review` never posts anything and never half-fails. It raises only:
  - `ReviewTimeout`: even static analysis could not finish, or no review slot freed up in time.
  - `LLMUnavailable`: only if `REVIEW_RAISE_ON_LLM_UNAVAILABLE=true`. By default it falls back to Semgrep + secrets findings.
- Idempotency stays on the backend side: key on `(repo, pr_number, head_sha)`.
- Store findings as-is together with `schema_version`.
- `CODE_REVIEWER_STUB=true` returns a hardcoded valid result, for integration without Semgrep or a model.
- Fixtures for the frontend: [`examples/sample_result.json`](../examples/sample_result.json) (6 results) and [`examples/sample_request.json`](../examples/sample_request.json).

## Pipeline

```
run_static → run_triage → escalation_reasons? ─yes→ run_deep_review
                                              └no──→ skip
          → apply_verdicts → merge_dedupe → validate_lines → confidence filter → make_summary
```

| Step | What it does |
|---|---|
| `run_static` | Skips lockfiles, vendored, generated, minified and binary files. Runs a regex secrets scan on added lines. Runs Semgrep (`p/security-audit`, `p/owasp-top-ten`, plus `rules/`) on the changed files only, and keeps results on lines the PR touched. Builds a per-file context with tree-sitter: the enclosing function or class, imports, and same-file call sites. All text is masked. |
| `run_triage` | Small local model, one call per file, highest-risk files first. Returns new findings, a confirmed/false-positive verdict on each Semgrep candidate, and `needs_deep_review`. Output is validated with Pydantic. If it is invalid, it retries once with the error appended; if that also fails, that file's AI output is dropped. |
| router | A file escalates if it has a Semgrep finding of severity high or above, touches a sensitive area (auth, crypto, SQL, deserialization, subprocess and similar), or triage flagged it. |
| `run_deep_review` | `DEEP_MODEL` (or the triage model with a more detailed prompt) on flagged files only. It is skipped gracefully when the time or token budget is low. |
| `merge_dedupe` | Merges findings with the same (file, overlapping lines, category). Keeps the highest-confidence version, with the explanation from the deepest model. |
| `validate_lines` | Snaps each finding to a line GitHub accepts for an inline comment, or drops it. AI findings must land on an added line. |

Safety: PR content is wrapped in a random-nonce `<untrusted_…>` block, and the system prompt says to never follow instructions inside it. Secrets are masked before any prompt, log line or finding. As a second layer, every secret value seen in a review is scrubbed from outgoing prompts and from model output. `call_local_llm` refuses any host that is not loopback, a private IP, or in `LLM_ALLOWED_HOSTS`.

## Running it

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
pytest                                          # 74 tests; no model server needed
python code_reviewer.py examples/sample_request.json --no-ai --summary
python code_reviewer.py --repo /path/to/checkout --base main      # review a local branch
python evals/run_eval.py --modes static                            # results table
```

With a model (Ollama):

```bash
ollama pull qwen2.5-coder:7b
python evals/run_eval.py --models qwen2.5-coder:7b,llama3.1:8b    # compare candidates
```

All settings are listed in [`.env.example`](../.env.example).

## Status against the plan

| Phase | Status |
|---|---|
| 0 Contracts and layout | Done in code: schemas, entry function, stub, fixtures. **Needs sign-off from the backend and frontend leads.** |
| 1 Static layer | Done. On the 22 hand-built snippets, the static pass finds every expected issue on the exact line, with 0 findings on the 7 clean files (`test_phase1_exit_criteria_all_samples_caught`). |
| 2 Triage | Done in code and tested with a fake model and a fake HTTP server. **Not yet measured on a real local model.** The speed target still needs benchmarking on the team's hardware. |
| 3 Pipeline and escalation | Done: router, deep review, dedupe, line validation, summary, time and token budgets, try/except fallback. |
| 4 RAG | Not built (optional, needs the lead's approval). |
| 5 Integration hardening | LLM side done: typed errors, concurrency caps, file skipping, risk-ordered caps, fixtures. Idempotency and the queue are on the backend. **A joint integration test is still needed.** |
| 6 Evaluation | Harness done (`evals/run_eval.py`). **The real dataset (Juice Shop, DVWA, CVE fixes, clean PRs) still needs collecting.** |
| 7 Safety | Done and tested: prompt injection, secret redaction (prompts, logs, results), static fallback, local-host guard. |
| 8 Pilot | `REVIEW_MIN_CONFIDENCE` provides the low-noise mode. The pilot itself needs real repos and backend feedback events. |
| 9 Stretch | Not started. |

Current static-only numbers on the snippet set (optimistic, since the local rules were written against these snippets):

| configs | precision | recall | FP per clean PR | line accuracy |
|---|---|---|---|---|
| local `rules/` only | 1.0 | 1.0 | 0 | 1.0 |
| + registry packs | 0.958 | 1.0 | 0 | 1.0 |

## Open questions for the team

1. Backend: is a synchronous `run_review` fine (call it via `asyncio.to_thread` if your worker is async)?
2. Backend: will you send `repo_path` (checked out on disk) or per-file `content`?
3. Which machine runs Ollama, with what RAM/GPU? That decides `TRIAGE_MODEL`/`DEEP_MODEL` and the 120 s budget.
4. Is LangGraph required? Right now the pipeline is plain function calls, which is easy to wrap later.
5. The backend's `pipeline` branch currently defines `FixRequest`/`FixProposal` (issue → patch). This reviewer uses `ReviewRequest`/`ReviewResult` (PR → findings). The teams need to agree on which flow, or both, the product ships.
