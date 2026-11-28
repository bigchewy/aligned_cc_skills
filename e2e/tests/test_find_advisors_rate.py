"""rate.js: the fallback path's rating script must rate exactly like workflow.js."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

FPA = Path(__file__).resolve().parents[2] / "skills" / "find-potential-advisors"
RATE_JS = FPA / "rate.js"
WORKFLOW_JS = FPA / "workflow.js"
FIXTURE = Path(__file__).parent / "fixtures" / "check_gate" / "evaluations.json"

needs_node = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")


def extract_function(text: str, signature: str) -> str:
    """Return `signature ... }` through its matching brace, skipping braces in strings."""
    start = text.index(signature)
    i = text.index("{", start)
    depth = 0
    quote = None
    while i < len(text):
        ch = text[i]
        if quote:
            if ch == "\\":
                i += 1
            elif ch == quote:
                quote = None
        elif ch in "'\"`":
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
        i += 1
    raise AssertionError(f"no closing brace for {signature}")


def squash(text: str) -> str:
    return re.sub(r"\s+", "", text)


def run_rate(path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", str(RATE_JS), str(path)], capture_output=True, text=True, timeout=30
    )


def test_rate_function_bodies_identical():
    ours = extract_function(RATE_JS.read_text(), "function rate(e) {")
    theirs = extract_function(WORKFLOW_JS.read_text(), "function rate(e) {")
    assert squash(ours) == squash(theirs)


def test_has_url_helper_identical():
    ours = RATE_JS.read_text()
    theirs = WORKFLOW_JS.read_text()
    pattern = r"const hasUrl = [^\n]*"
    assert squash(re.search(pattern, ours).group(0)) == squash(re.search(pattern, theirs).group(0))


@needs_node
def test_rate_js_matches_workflow_rate_on_fixture():
    result = run_rate(FIXTURE)
    assert result.returncode == 0, result.stderr
    out = json.loads(result.stdout)
    ratings = [(r["name"], r["rating"], r["hours"]) for r in out]
    # High: books>=2, hours>=5, terms>=3. Medium: (books>=1 or hours>=2) and terms>=1.
    # Sorted High, Medium, Low, then more hours first. Cara and Gus tie, so input order holds.
    assert ratings == [
        ("Alice High", "High", 6.0),
        ("Eve High", "High", 5.0),
        ("Dan Medium", "Medium", 2.0),
        ("Bob Medium", "Medium", 1.0),
        ("Cara Low", "Low", 0),
        ("Gus Low", "Low", 0),
    ]
    alice = out[0]
    assert alice["books_counted"] == 2
    assert alice["talk_minutes"] == [180, 180]
    assert alice["terms_counted"] == 3
    cara = next(r for r in out if r["name"] == "Cara Low")
    assert cara["books_counted"] == 0 and cara["talk_minutes"] == [] and cara["terms_counted"] == 0


@needs_node
def test_missing_file_exits_nonzero_with_message(tmp_path):
    result = run_rate(tmp_path / "nope.json")
    assert result.returncode == 1
    assert result.stdout == ""
    assert result.stderr.strip() and len(result.stderr.strip().splitlines()) == 1


@needs_node
def test_no_argument_exits_nonzero_with_message():
    result = subprocess.run(["node", str(RATE_JS)], capture_output=True, text=True, timeout=30)
    assert result.returncode == 1
    assert result.stderr.strip()


@needs_node
def test_malformed_json_exits_nonzero_with_message(tmp_path):
    bad = tmp_path / "bad.json"
    bad.write_text("{not json")
    result = run_rate(bad)
    assert result.returncode == 1
    assert result.stdout == ""
    assert "JSON" in result.stderr or "json" in result.stderr


@needs_node
def test_non_array_exits_nonzero_with_message(tmp_path):
    obj = tmp_path / "obj.json"
    obj.write_text('{"name": "x"}')
    result = run_rate(obj)
    assert result.returncode == 1
    assert "array" in result.stderr


def test_fallback_step4_runs_rate_js():
    text = (FPA / "SKILL.md").read_text()
    flat = " ".join(text.split())
    assert "rate.js" in flat
    assert "node {base-directory}/rate.js" in flat
    assert "Work out each rating yourself" not in flat
    assert "Count only items with URLs" in flat


def test_gate_section_says_brief_checked_after_workflow_finishes():
    flat = " ".join((FPA / "SKILL.md").read_text().split())
    assert "once the workflow finishes, the plugin checks the brief at the next stop" in flat.lower()
