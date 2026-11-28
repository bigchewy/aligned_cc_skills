"""add-advisor's text matches what the check gate and the check scripts do.

Step 7 writes all eight registry fields. Step 1 gives the quote line format. Step 10 runs
check_quotes, then a fresh agent, then check_advisor, and only that agent writes the marks file.
"""

import re
from pathlib import Path

import pytest

ADVISOR = Path(__file__).resolve().parents[2] / "skills" / "add-advisor"
FIELDS = ["id", "name", "summary", "prompt", "domains", "best_for", "not_for", "evaluation_expertise"]


def read(name):
    return (ADVISOR / name).read_text(encoding="utf-8")


def step(number):
    text = read("SKILL.md")
    m = re.search(rf"### {number}\. (.*?)(?=\n### \d+\. |\n## [A-Z][^\n]*\n\n(?!```)|\Z)", text, re.S)
    assert m, f"step {number} missing"
    return m.group(0)


def step7_block():
    m = re.search(r"```yaml\n(.*?)```", step(7), re.S)
    blocks = re.findall(r"```yaml\n(.*?)```", step(7), re.S)
    assert blocks, "no yaml block in Step 7"
    return max(blocks, key=len)


@pytest.mark.parametrize("field", FIELDS)
def test_step7_names_all_eight_fields(field):
    assert re.search(rf"^\s*-?\s*{field}:", step7_block(), re.M)


def test_step7_does_not_write_note():
    assert "note:" not in step7_block()
    assert "Not yet profiled" not in step(7)


def test_step7_shows_the_style_of_the_three_judged_fields():
    seven = step(7)
    for field in ["best_for", "not_for", "evaluation_expertise"]:
        assert field in seven
    assert "research file" in seven


def test_step1_gives_quote_line_format():
    one = step(1)
    assert '- "the quoted words, exactly" — https://example.com/page' in one
    assert "### Terms" in one
    for title in ["## Sources", "## Voice", "## Framework candidates", "## From memory, not checked"]:
        assert title in one


def test_step10_runs_check_quotes_then_agent_then_check_advisor():
    ten = step(10)
    quotes = ten.index("check_quotes.py")
    agent = ten.index("fresh agent")
    advisor = ten.index("check_advisor.py")
    assert quotes < agent < advisor
    assert "Problems: none" in ten
    assert "Marked by hand" in ten and "Missed" in ten and "Found" in ten
    assert "CHECK NOT PASSED: add-advisor" in ten


def test_step10_reruns_check_quotes_after_the_agent_and_before_check_advisor():
    ten = step(10)
    agent = ten.index("fresh agent")
    rerun = ten.index("check_quotes.py", agent)
    assert agent < rerun < ten.index("check_advisor.py")
    assert "research file and its marks file" in " ".join(ten.split())


def test_step10_names_the_marks_file_and_the_cap_is_mentioned():
    text = read("SKILL.md")
    assert "v_jane-doe.quote-marks.md" in text
    assert "three blocks in" in " ".join(text.split())


def test_skill_says_only_the_check_agent_writes_marks():
    text = read("SKILL.md")
    assert ".quote-marks.md" in text
    ten = step(10)
    assert "only" in ten.lower() and "marks file" in ten
    assert "never edits" in ten


def test_skill_gives_still_running_line():
    text = read("SKILL.md")
    assert "Still running add-advisor:" in text


def test_skill_says_the_plugin_runs_the_checks_and_files_use_write_or_edit():
    text = read("SKILL.md")
    assert "won't let the turn end" in text
    assert "Write or Edit" in text


def test_report_template_drops_items_the_script_counts():
    text = read("report-template.md")
    check = text.split("## Check agent")[1].split("## Report")[0]
    assert "Counts." not in check
    assert "Registries." not in check
    assert "Prompt sections." not in check
    for kept in ["Voice", "Frameworks", "quality"]:
        assert kept in check
    assert "check_quotes" in check or "quote" in check.lower()
    report = text.split("## Report")[1]
    assert "Marked by hand" in report
