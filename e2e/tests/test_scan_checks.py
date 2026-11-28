"""scripts/scan_checks.py runs the check scripts over every advisor and framework and reports.

The fixture root has one good and one bad framework, one good and one bad advisor, and one
research file with no registry entry. The scan runs as a subprocess, offline.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.test_add_advisor_check_script import (
    ID,
    add_framework,
    advisor_entry,
    build_advisor,
    prompt_text,
)

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "scan_checks.py"


@pytest.fixture
def root(tmp_path):
    root = build_advisor(tmp_path)
    # A framework with one example in PHASE 1.
    add_framework(root, "thin-method", counts=(1, 2))
    # An advisor with no research file and no summary.
    registry = root / "advisors" / "registry.yaml"
    registry.write_text(
        registry.read_text(encoding="utf-8")
        + advisor_entry(skip=("summary",), id="bad-advisor", prompt="advisors/prompts/bad-advisor.md"),
        encoding="utf-8",
    )
    (root / "advisors" / "prompts" / "bad-advisor.md").write_text(prompt_text(), encoding="utf-8")
    # A research file nobody registered, and its marks file, which is skipped.
    research = root / "docs" / "advisors" / "new_advisors"
    (research / "v_ghost.md").write_text("# Ghost\n", encoding="utf-8")
    (research / "v_ghost.quote-marks.md").write_text("marks\n", encoding="utf-8")
    return root


def scan(root, tmp_path):
    env = dict(os.environ, ALIGNED_CHECK_STATE_DIR=str(tmp_path / "plugin-data" / "check-gate"))
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root)],
        capture_output=True, text=True, env=env,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout.splitlines()


def test_totals_line(root, tmp_path):
    lines = scan(root, tmp_path)
    assert lines[0] == (
        "Frameworks checked: 2, with problems: 1. "
        "Advisors checked: 2, with problems: 1. "
        "Orphan research files: 1."
    )


def test_bad_items_listed_with_labels(root, tmp_path):
    lines = scan(root, tmp_path)
    assert "framework thin-method: short phase in PHASE 1" in lines
    assert "advisor bad-advisor: no research file, missing registry field: summary" in lines


def test_good_items_not_listed(root, tmp_path):
    text = "\n".join(scan(root, tmp_path))
    assert f"advisor {ID}" not in text
    assert "framework test-method" not in text


def test_orphan_research_file_listed(root, tmp_path):
    lines = scan(root, tmp_path)
    assert "research file v_ghost.md: no registry entry" in lines
    assert not any("quote-marks" in line for line in lines)


def test_lines_sorted_by_kind_then_id(root, tmp_path):
    lines = scan(root, tmp_path)[1:]
    assert lines == sorted(lines)


@pytest.mark.parametrize("problem, label", [
    ("The research file docs/x.md is missing.", "no research file"),
    ("docs/x.md: Voice has 3 quote lines in the form - \"words\" — URL; it needs 8 to 12.", "old quote format"),
    ("e2e/trigger-map.yaml has no entry whose paths include frameworks/x/prompt.md.", "no eval scenario"),
    ("The eval scenario s.md named in the trigger map does not exist.", "no eval scenario"),
    ("examples.md: PHASE 4 has 1 example. Every phase needs at least 2.", "short phase in PHASE 4"),
    ("r.yaml: the entry for x has no purpose.", "missing registry field: purpose"),
    ("sources.md is missing.", "no sources.md"),
    ("something unexpected", "something unexpected"),
])
def test_labels(problem, label):
    sys.path.insert(0, str(REPO / "scripts"))
    import scan_checks
    assert scan_checks.label_for(problem, Path("/nowhere")) == label


def test_a_broken_registry_is_reported_not_a_crash(root, tmp_path):
    (root / "frameworks" / "registry.yaml").write_text("not: [valid\n", encoding="utf-8")
    lines = scan(root, tmp_path)
    assert lines[0].startswith("Frameworks checked:")
