import sys
sys.path.insert(0, "tests")
from conftest import sample_request
import code_reviewer as cr

name = sys.argv[1]                       # e.g. sqli_fstring.py
cfg = cr.Config.from_env().with_overrides(
    semgrep_configs=(str(cr.RULES_DIR),), enable_ai="--ai" in sys.argv)
result = cr.run_review(sample_request(name), cfg)

print("status:", result.status, "| semgrep_ran:", result.stats.semgrep_ran)
for f in result.findings:
    print(f"line {f.start_line}-{f.end_line}  {f.severity}  {f.category.value}  via {f.source.value}")
    print("   ", f.title)
if not result.findings:
    print("no findings")