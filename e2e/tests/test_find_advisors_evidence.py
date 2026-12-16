"""evidence.js turns a finished search's saved result into the evidence file beside the brief.

Briefs written between 2026-11-01 and 2026-12-16 ran 56 to 87 KB, because an agent copied every
episode link, quote and "not found" note for all ten candidates into them. The brief now holds
what the user decides from, and this script writes everything else with no agent involved.
"""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

EVIDENCE_JS = (
    Path(__file__).resolve().parents[2] / "skills" / "find-potential-advisors" / "evidence.js"
)

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")

RUN = {
    "research": [
        {
            "question": "What works?",
            "findings": [{"claim": "Claim one.", "source_url": "https://r/1", "source_type": "essay"}],
            "approaches": [{"name": "Way A", "evidence": "Strong.", "source_urls": ["https://r/2"]}],
            "names_mentioned": [{"name": "Ada", "why": "Leads.", "source_url": "https://r/3"}],
            "pages_opened": 3,
        }
    ],
    "candidates": [{"name": "Ada", "credentials": "c", "why_considered": "Fits.", "source_url": "https://c/1"}],
    "profiles": [
        {
            "name": "Ada",
            "credentials": "Professor.",
            "approach": "Method.",
            "key_works": [{"title": "Work", "year": "2001", "url": "https://w/1"}],
            "fit": "Good fit.",
            "sources": ["https://p/1"],
            "unverified": ["From memory, not checked: an award."],
        }
    ],
    "evaluations": [
        {
            "name": "Ada",
            "books": [{"title": "Book", "year": "2002", "url": "https://b/1"}],
            "talks": [{"title": "Talk", "minutes": 61, "url": "https://t/1"}],
            "distinctive_terms": [{"term": "the term", "url": "https://d/1"}],
            "quotes": [{"text": "Real words.", "url": "https://q/1"}],
            "availability": "All free.",
            "not_found": ["Talk two shows no length."],
            "books_counted": 1,
            "hours": 1,
            "terms_counted": 1,
            "rating": "Medium",
        }
    ],
    "skipped": ["Profile of Bo: the agent returned none."],
}


def run_evidence(*args):
    return subprocess.run(
        ["node", str(EVIDENCE_JS), *map(str, args)], capture_output=True, text=True, timeout=30
    )


def write_run(tmp_path, data):
    path = tmp_path / "run.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_writes_every_item_beside_the_brief(tmp_path):
    brief = tmp_path / "2026-12-16-find-advisor-x-brief.md"
    result = run_evidence(write_run(tmp_path, RUN), brief)
    assert result.returncode == 0, result.stderr
    out = tmp_path / "2026-12-16-find-advisor-x-brief.evidence.md"
    assert result.stdout.strip() == str(out)
    text = out.read_text(encoding="utf-8")
    for item in [
        "What works?", "Claim one.", "https://r/1", "Way A", "https://r/2", "https://r/3",
        "Fits.", "https://c/1", "Professor.", "Method.", "https://w/1", "Good fit.", "https://p/1",
        "an award", "https://b/1", "Talk", "61 min", "https://t/1", "the term", "https://d/1",
        "Real words.", "https://q/1", "All free.", "Talk two shows no length.", "Medium",
        "Profile of Bo",
    ]:
        assert item in text, item


def test_reads_the_workflow_tools_saved_output(tmp_path):
    # The Workflow tool wraps the script's return value in {"result": ...}.
    brief = tmp_path / "a-brief.md"
    result = run_evidence(write_run(tmp_path, {"summary": "s", "result": RUN}), brief)
    assert result.returncode == 0, result.stderr
    assert "Claim one." in (tmp_path / "a-brief.evidence.md").read_text(encoding="utf-8")


def test_candidate_with_no_profile_or_evaluation_is_still_listed(tmp_path):
    data = {**RUN, "profiles": [], "evaluations": []}
    result = run_evidence(write_run(tmp_path, data), tmp_path / "a-brief.md")
    assert result.returncode == 0, result.stderr
    assert "Fits." in (tmp_path / "a-brief.evidence.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("content", ["{not json", "[]", '{"status": "failed"}'])
def test_input_with_no_run_data_exits_1_and_writes_nothing(tmp_path, content):
    path = tmp_path / "run.json"
    path.write_text(content, encoding="utf-8")
    result = run_evidence(path, tmp_path / "a-brief.md")
    assert result.returncode == 1
    assert result.stderr.startswith("evidence.js:")
    assert not (tmp_path / "a-brief.evidence.md").exists()


def test_missing_arguments_exit_1_with_usage():
    result = run_evidence()
    assert result.returncode == 1
    assert "node evidence.js" in result.stderr
