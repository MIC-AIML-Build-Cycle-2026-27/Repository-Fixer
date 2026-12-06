import json
import shutil
from pathlib import Path

import pytest

import code_reviewer as cr

SAMPLES = Path(__file__).parent / "samples"
MANIFEST = json.loads((SAMPLES / "manifest.json").read_text())
HAS_SEMGREP = shutil.which("semgrep") is not None


def new_file(path: str, content: str) -> cr.ChangedFile:
    return cr.ChangedFile(path=path, status="added", patch=cr.patch_for_new_file(content), content=content)


def sample_request(*rels: str) -> cr.ReviewRequest:
    files = [new_file(rel, (SAMPLES / rel).read_text()) for rel in rels]
    return cr.ReviewRequest(repo_full_name="acme/demo", pr_number=7, head_sha="abc123", files=files)


@pytest.fixture
def cfg() -> cr.Config:
    """Offline config: local rules only, short budgets, no real model server."""
    return cr.Config(
        semgrep_configs=(str(cr.RULES_DIR),),
        review_timeout_s=60,
        llm_retries=0,
        llm_timeout_s=5,
        max_concurrent_reviews=8,
    )
