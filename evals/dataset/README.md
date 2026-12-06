# Eval dataset

`run_eval.py` always includes the hand-built snippets in `tests/samples/` (22 positives, 7 clean negatives). Those are only a smoke test: the local Semgrep rules were written against them, so static-mode scores on them are optimistic by construction.

Real evidence comes from cases added here. Drop any number of `*.json` files in this folder. Each file holds one case or a list of cases, in one of two shapes.

**Simple: whole files treated as newly added**

```json
{
  "name": "juice-shop-login-sqli",
  "files": {"routes/login.ts": "...file content..."},
  "expected": [{"file_path": "routes/login.ts", "line": 34, "category": "sql_injection"}]
}
```

**Realistic: a real PR diff**

```json
{
  "name": "cve-2023-xxxx-fix-reverted",
  "request": { "...": "a full ReviewRequest, same JSON the backend sends" },
  "expected": [{"file_path": "src/app.py", "line": 120, "category": "path_traversal"}]
}
```

`expected: []` (or no `expected`) marks a **negative**: a clean merged PR where any finding is a false positive.

Where to get cases (from the plan):

- Positives: OWASP Juice Shop, DVWA, NodeGoat, PyGoat, and CVE-fix commits (take the parent commit's vulnerable lines; the fix commit tells you the line and class).
- Negatives: ordinary merged PRs from well-maintained repos.

Do not commit large third-party code. Keep each case to the files that matter and check the source repo's licence.
