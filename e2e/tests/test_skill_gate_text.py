"""The skill text says how the check gate works.

The plugin's Stop hook (hooks/check_gate.py) runs the checks for add-advisor, add-framework and
find-potential-advisors. These tests pin the lines in each skill that tell the model what the hook
does, how to pause, and how the quote check runs on a find-potential-advisors brief.
"""

import re
from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[2] / "skills"
FPA = SKILLS / "find-potential-advisors"


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def flat(text: str) -> str:
    return re.sub(r"\s+", " ", text)


@pytest.mark.parametrize("skill", ["add-framework", "add-advisor", "find-potential-advisors"])
def test_skill_says_the_plugin_runs_the_check(skill):
    text = flat(read(SKILLS / skill / "SKILL.md"))
    assert "The plugin checks this work." in text
    assert f"CHECK NOT PASSED: {skill}" in text
    assert "three blocks in a row" in text


@pytest.mark.parametrize("skill", ["add-framework", "find-potential-advisors"])
def test_skill_gives_still_running_line(skill):
    text = flat(read(SKILLS / skill / "SKILL.md"))
    assert f"starts exactly `Still running {skill}:`" in text


def test_add_framework_says_to_write_with_write_or_edit():
    text = flat(read(SKILLS / "add-framework" / "SKILL.md"))
    assert "Write or Edit tool, never with a shell command" in text


def test_brief_template_gives_quote_line_format():
    text = read(FPA / "report-template.md")
    assert '- "the quoted words, exactly" — https://example.com/page' in text
    assert "voice sample" in text.lower()


def sections(text: str) -> tuple:
    """The workflow section and the fallback section of find-potential-advisors/SKILL.md."""
    start = text.index("## Phases 2 to 6: Run the workflow")
    fallback = text.index("## If the Workflow tool is not available")
    end = text.index("## Phase 7")
    return text[start:fallback], text[fallback:end]


def test_both_paths_run_check_quotes_on_the_brief():
    workflow, fallback = sections(read(FPA / "SKILL.md"))
    for part in (workflow, fallback):
        assert "check_quotes.py <brief path>" in part
        assert ".quote-marks.md" in part
        assert "Marked by hand" in part
        assert "CHECK NOT PASSED: find-potential-advisors" in part


def test_check_agent_prompt_reads_misses_and_writes_marks_file():
    text = read(FPA / "agent-prompts.md")
    check = text[text.index("## Check"):text.index("## Fix")]
    assert "misses" in check
    assert ".quote-marks.md" in check
    assert '- "<words>": <what you read>' in check
    assert "only agent that writes" in flat(check)


def test_workflow_js_has_no_check_quotes_step():
    assert "check_quotes" not in read(FPA / "workflow.js")
