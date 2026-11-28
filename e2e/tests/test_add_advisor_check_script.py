"""add-advisor counts what it makes with a script, so a thin advisor can't be reported as done.

check_advisor.py checks the research file, the quote result, the prompt's seven sections,
the registry entry, every framework the advisor owns, the eval scenario and (when writing to
the plugin itself) the counts. A Stop hook imports check() in-process, so check() never
prints or exits. Tests never touch the network: the fetch is faked, or the saved quote result
is read offline.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "skills" / "add-advisor" / "check_advisor.py"
sys.path.insert(0, str(REPO / "skills" / "add-advisor"))
sys.path.insert(0, str(REPO / "skills" / "_shared"))

import check_advisor  # noqa: E402
import check_quotes  # noqa: E402

ID = "test-advisor"
NAME = "Test Advisor"
FIELDS = ["id", "name", "summary", "prompt", "domains", "best_for", "not_for", "evaluation_expertise"]
SECTIONS = [
    "The Voice", "How You Speak", "What You Do NOT Sound Like", "Signature Questions",
    "Core Frameworks", "Blind Spots You Surface", "Failure Modes",
]
PHRASES = ["Not buying it.", "Say it again, slower."]
QUOTES = [f"Quote number {i} said plainly" for i in range(8)] + PHRASES


def quote_line(words, i):
    return f'- "{words}" — https://host{i % 2}.example.com/page{i}'


def research_text(quotes=None, skip=(), bare=False):
    quotes = QUOTES if quotes is None else quotes
    parts = {
        "Sources": "- A book — https://example.com/book\n- An essay — https://example.com/essay\n",
        "Voice": "\n".join(quote_line(q, i) for i, q in enumerate(quotes)) + "\n",
        "Framework candidates": "- Test Method — https://example.com/method\n",
        "From memory, not checked": "- Probably wrote a second book.\n",
    }
    if bare:
        parts["Voice"] += '- "A quote with no link at all"\n'
    out = "# Test Advisor research\n\n"
    for title, body in parts.items():
        if title not in skip:
            out += f"## {title}\n\n{body}\n"
    return out


def prompt_text(skip=(), first=None, phrases=None):
    phrases = PHRASES if phrases is None else phrases
    first = first or f"You are {NAME}, a test coach. You say what you see."
    bodies = {
        "The Voice": "Blunt and warm.",
        "How You Speak": "\n".join(f'- "{p}"' for p in phrases),
        "What You Do NOT Sound Like": "- Never hedge.",
        "Signature Questions": "- What would you do if nobody was watching?",
        "Core Frameworks": "- test-method",
        "Blind Spots You Surface": "- What you avoid.",
        "Failure Modes": "- Fails with people in crisis.",
    }
    out = first + "\n\n"
    for title in SECTIONS:
        if title not in skip:
            out += f"## {title}\n{bodies[title]}\n\n"
    return out


def advisor_entry(skip=(), **overrides):
    values = {
        "id": ID,
        "name": f'"{NAME}"',
        "summary": '"A test coach"',
        "prompt": f"advisors/prompts/{ID}.md",
        "domains": "[testing]",
        "best_for": '"Tests."',
        "not_for": '"Real work."',
        "evaluation_expertise": '"Checks tests."',
    }
    values.update(overrides)
    lines = []
    for key in FIELDS:
        if key in skip:
            continue
        lines.append(("- " if not lines else "  ") + f"{key}: {values[key]}")
    return "\n".join(lines) + "\n"


FRAMEWORK_PROMPT = """You are Test Advisor, guiding someone through Test Method - a test.

### PHASE 1: Open

"What brings you here?"

**WAIT for user response before continuing.**

### PHASE 2: Close

"Here is what you said."
"""


def framework_files(counts=(2, 2)):
    examples = "# Examples\n\n"
    for i, n in enumerate(counts, start=1):
        examples += f"## PHASE {i}: Name\n\n"
        for j in range(n):
            examples += f'### Example {i}.{j}\n\n**User:** "x"\n\n**Advisor:** "y"\n\n> Why\n\n'
    anti = "# Anti\n\n"
    for i in range(3):
        anti += f'### Mistake {i}\n\n**Wrong:** "a"\n\n**Right:** "b"\n\n'
    return {
        "prompt.md": FRAMEWORK_PROMPT,
        "examples.md": examples,
        "anti-examples.md": anti,
        "sources.md": "PHASE 1 - https://example.com\n",
    }


def framework_entry(fid, advisor=ID):
    return (
        f"- id: {fid}\n  name: {fid}\n  advisor: {advisor}\n"
        "  purpose: a test\n  domains: [testing]\n  use_when: testing\n"
    )


def add_framework(root, fid, advisor=ID, counts=(2, 2)):
    """Add a framework folder under root/frameworks and an entry in root's registry."""
    folder = root / "frameworks" / fid
    folder.mkdir(parents=True, exist_ok=True)
    for name, text in framework_files(counts).items():
        (folder / name).write_text(text, encoding="utf-8")
    registry = root / "frameworks" / "registry.yaml"
    old = registry.read_text(encoding="utf-8") if registry.exists() else "frameworks:\n"
    registry.write_text(old + framework_entry(fid, advisor), encoding="utf-8")


def fetch_for(quotes):
    """A fake fetch: every page holds every quote."""
    page = "<html><body>" + " ".join(f"<p>{q}</p>" for q in quotes) + "</body></html>"
    return lambda url: page


def build_advisor(tmp_path, monkeypatch=None, skip_fields=(), skip_sections=(), skip_research=(),
                  quotes=None, bare=False, first=None, phrases=None, duplicate=False,
                  save_result=True, name="root"):
    """Build a root with a passing advisor. Returns the root."""
    root = tmp_path / name
    (root / "advisors" / "prompts").mkdir(parents=True)
    entry = advisor_entry(skip=skip_fields)
    (root / "advisors" / "registry.yaml").write_text(
        "advisors:\n" + entry + (entry if duplicate else ""), encoding="utf-8")
    (root / "advisors" / "prompts" / f"{ID}.md").write_text(
        prompt_text(skip=skip_sections, first=first, phrases=phrases), encoding="utf-8")
    research_dir = root / "docs" / "advisors" / "new_advisors"
    research_dir.mkdir(parents=True)
    research = research_dir / f"v_{ID}.md"
    quotes = QUOTES if quotes is None else quotes
    research.write_text(research_text(quotes, skip=skip_research, bare=bare), encoding="utf-8")
    add_framework(root, "test-method")
    if save_result:
        check_quotes.check_file(research, fetch=fetch_for(quotes), state_dir=state_for(tmp_path))
    return root


def state_for(tmp_path):
    return tmp_path / "plugin-data" / "check-gate"


@pytest.fixture(autouse=True)
def state_env(tmp_path, monkeypatch):
    """Point the saved quote results at a folder inside tmp_path."""
    monkeypatch.setenv("ALIGNED_CHECK_STATE_DIR", str(tmp_path / "plugin-data" / "check-gate"))
    return tmp_path


def run_check(root, prompt_dir=None, offline=True, plugin_root=None):
    prompt_dir = prompt_dir or root / "advisors" / "prompts"
    plugin_root = plugin_root or root
    return check_advisor.check(ID, root, prompt_dir, offline, plugin_root)


def problems_for(root, **kw):
    return run_check(root, **kw)[1]


def run_cli(root, *extra, env=None):
    import os
    full = {**os.environ, "ALIGNED_CHECK_STATE_DIR": str(root.parent / "plugin-data" / "check-gate"), **(env or {})}
    return subprocess.run(
        [sys.executable, str(SCRIPT), ID, "--root", str(root), *extra],
        capture_output=True, text=True, env=full)


def mentions(problems, text):
    return any(text in p for p in problems)


# --- passing ------------------------------------------------------------------


def test_good_advisor_passes_offline(tmp_path):
    root = build_advisor(tmp_path)
    lines, problems = run_check(root)
    assert problems == []
    assert any("Framework test-method:" in line for line in lines)


def test_good_advisor_cli_exits_0_with_one_problems_line(tmp_path):
    root = build_advisor(tmp_path)
    result = run_cli(root, "--offline")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Problems: none" in result.stdout


# --- registry entry -----------------------------------------------------------


@pytest.mark.parametrize("field", FIELDS)
def test_missing_field_fails(tmp_path, field):
    root = build_advisor(tmp_path, skip_fields=(field,))
    assert mentions(problems_for(root), field)


@pytest.mark.parametrize("field", FIELDS)
def test_empty_field_fails(tmp_path, field):
    root = build_advisor(tmp_path)
    registry = root / "advisors" / "registry.yaml"
    (root / "advisors" / "registry.yaml").write_text(
        "advisors:\n" + advisor_entry(**{field: '""'}), encoding="utf-8")
    assert mentions(problems_for(root), field)
    assert registry.exists()


def test_duplicate_registry_entry_fails(tmp_path):
    root = build_advisor(tmp_path, duplicate=True)
    assert mentions(problems_for(root), "2 entries")


def test_no_registry_entry_fails(tmp_path):
    root = build_advisor(tmp_path)
    (root / "advisors" / "registry.yaml").write_text("advisors:\n", encoding="utf-8")
    assert mentions(problems_for(root), "no entry")


def test_unreadable_registry_exits_2(tmp_path):
    root = build_advisor(tmp_path)
    (root / "advisors" / "registry.yaml").write_text("advisors: [unclosed\n  - : :\n", encoding="utf-8")
    result = run_cli(root, "--offline")
    assert result.returncode == 2, result.stdout
    assert result.stdout.count("Problems:") == 1
    assert "registry" in result.stdout.lower()


def test_unreadable_registry_is_a_problem_line_in_check(tmp_path):
    root = build_advisor(tmp_path)
    (root / "advisors" / "registry.yaml").write_text("advisors: [unclosed\n  - : :\n", encoding="utf-8")
    assert mentions(problems_for(root), "registry")


# --- prompt -------------------------------------------------------------------


@pytest.mark.parametrize("section", SECTIONS)
def test_missing_prompt_section_fails(tmp_path, section):
    root = build_advisor(tmp_path, skip_sections=(section,))
    assert mentions(problems_for(root), section)


def test_missing_prompt_file_fails(tmp_path):
    root = build_advisor(tmp_path)
    (root / "advisors" / "prompts" / f"{ID}.md").unlink()
    assert mentions(problems_for(root), f"{ID}.md")


def test_first_line_must_name_the_advisor(tmp_path):
    root = build_advisor(tmp_path, first="You are Someone Else, a coach.")
    assert mentions(problems_for(root), "You are Test Advisor")


def test_how_you_speak_phrase_not_in_research_fails(tmp_path):
    root = build_advisor(tmp_path, phrases=PHRASES + ["A phrase nobody ever said"])
    problems = problems_for(root)
    assert mentions(problems, "A phrase nobody ever said")
    assert not mentions(problems, "Not buying it")


def test_prompt_dir_flag(tmp_path):
    root = build_advisor(tmp_path)
    other = root / "elsewhere"
    other.mkdir()
    (root / "advisors" / "prompts" / f"{ID}.md").rename(other / f"{ID}.md")
    assert mentions(problems_for(root), f"{ID}.md")
    assert not mentions(problems_for(root, prompt_dir=other), "prompt file")
    result = run_cli(root, "--offline", "--prompt-dir", str(other))
    assert result.returncode == 0, result.stdout


# --- research file ------------------------------------------------------------


def mark_original_persona(root, value="true"):
    registry = root / "advisors" / "registry.yaml"
    registry.write_text(registry.read_text(encoding="utf-8") + f"  original_persona: {value}\n",
                        encoding="utf-8")


def test_original_persona_needs_no_research_file(tmp_path):
    root = build_advisor(tmp_path)
    (root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md").unlink()
    mark_original_persona(root)
    assert problems_for(root) == []


def test_original_persona_ignores_quoted_how_you_speak_lines(tmp_path):
    root = build_advisor(tmp_path, phrases=["A line nobody ever said"])
    (root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md").unlink()
    mark_original_persona(root)
    assert problems_for(root) == []


def test_original_persona_still_needs_prompt_sections(tmp_path):
    root = build_advisor(tmp_path, skip_sections=("Failure Modes",))
    (root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md").unlink()
    mark_original_persona(root)
    assert mentions(problems_for(root), "Failure Modes")


def test_original_persona_false_still_needs_research_file(tmp_path):
    root = build_advisor(tmp_path)
    (root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md").unlink()
    mark_original_persona(root, "false")
    assert mentions(problems_for(root), f"v_{ID}.md")


@pytest.mark.parametrize("section", ["Sources", "Voice", "Framework candidates", "From memory, not checked"])
def test_research_section_missing_fails(tmp_path, section):
    root = build_advisor(tmp_path, skip_research=(section,))
    assert mentions(problems_for(root), section)


def test_missing_research_file_fails(tmp_path):
    root = build_advisor(tmp_path)
    (root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md").unlink()
    assert mentions(problems_for(root), f"v_{ID}.md")


def test_source_line_without_url_fails(tmp_path):
    root = build_advisor(tmp_path)
    path = root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md"
    path.write_text(path.read_text(encoding="utf-8").replace(
        "- An essay — https://example.com/essay", "- An essay with no link"), encoding="utf-8")
    assert mentions(problems_for(root), "An essay with no link")


@pytest.mark.parametrize("count", [7, 13])
def test_wrong_number_of_quotes_fails(tmp_path, count):
    quotes = [f"Quote number {i} said plainly" for i in range(count - 2)] + PHRASES
    root = build_advisor(tmp_path, quotes=quotes)
    assert mentions(problems_for(root), f"Voice has {count} quote lines")


@pytest.mark.parametrize("count", [8, 12])
def test_edge_quote_counts_pass(tmp_path, count):
    quotes = [f"Quote number {i} said plainly" for i in range(count - 2)] + PHRASES
    root = build_advisor(tmp_path, quotes=quotes)
    assert problems_for(root) == []


def test_quote_without_url_fails(tmp_path):
    root = build_advisor(tmp_path, bare=True)
    assert mentions(problems_for(root), "A quote with no link at all")


# --- quote result -------------------------------------------------------------


def test_no_quote_result_for_current_content_fails_offline(tmp_path):
    root = build_advisor(tmp_path, save_result=False)
    assert mentions(problems_for(root), "quote check")


def test_run_line_is_shell_quoted_when_the_plugin_root_has_a_space(tmp_path):
    import shlex
    import shutil
    plugin = tmp_path / "installed plugin"
    for sub in ("_shared", "add-advisor", "add-framework"):
        shutil.copytree(REPO / "skills" / sub, plugin / "skills" / sub,
                        ignore=shutil.ignore_patterns("__pycache__"))
    root = build_advisor(tmp_path, save_result=False)
    import os
    env = {**os.environ, "ALIGNED_CHECK_STATE_DIR": str(state_for(tmp_path))}
    out = subprocess.run(
        [sys.executable, str(plugin / "skills" / "add-advisor" / "check_advisor.py"), ID,
         "--root", str(root), "--offline"], capture_output=True, text=True, env=env)
    script = plugin / "skills" / "_shared" / "check_quotes.py"
    expected = f"Run: python3 {shlex.quote(str(script.resolve()))} docs/advisors/new_advisors/v_{ID}.md"
    assert expected in out.stdout, out.stdout + out.stderr


def test_edit_after_the_quote_check_fails_offline(tmp_path):
    root = build_advisor(tmp_path)
    path = root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md"
    path.write_text(path.read_text(encoding="utf-8") + "\n- Another thing from memory.\n", encoding="utf-8")
    assert mentions(problems_for(root), "quote check")


def test_quote_result_with_misses_fails_offline(tmp_path):
    root = build_advisor(tmp_path, save_result=False)
    research = root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md"
    check_quotes.check_file(research, fetch=lambda url: "<p>nothing here</p>", state_dir=state_for(tmp_path))
    assert mentions(problems_for(root), "quote not found")


def test_online_runs_the_quote_check(tmp_path, monkeypatch):
    root = build_advisor(tmp_path, save_result=False)
    monkeypatch.setattr(check_quotes, "fetch_url", fetch_for(QUOTES))
    monkeypatch.setattr(check_advisor.check_quotes, "fetch_url", fetch_for(QUOTES))
    assert problems_for(root, offline=False) == []


def test_online_reports_a_miss(tmp_path, monkeypatch):
    root = build_advisor(tmp_path, save_result=False)
    monkeypatch.setattr(check_advisor.check_quotes, "fetch_url", lambda url: "<p>empty</p>")
    assert mentions(problems_for(root, offline=False), "quote not found")


def test_online_fetch_error_is_a_problem_not_an_exception(tmp_path, monkeypatch):
    root = build_advisor(tmp_path, save_result=False)

    def boom(url):
        raise check_quotes.FetchError("HTTP 404")

    monkeypatch.setattr(check_advisor.check_quotes, "fetch_url", boom)
    assert problems_for(root, offline=False)


def test_no_network_exits_2(tmp_path):
    root = build_advisor(tmp_path, save_result=False)
    sitecustomize = tmp_path / "shim"
    sitecustomize.mkdir()
    (sitecustomize / "sitecustomize.py").write_text(
        "import check_quotes\n"
        "def boom(url):\n"
        "    raise check_quotes.FetchError('DNS failure', connection=True)\n"
        "check_quotes.fetch_url = boom\n", encoding="utf-8")
    result = run_cli(root, env={"PYTHONPATH": f"{sitecustomize}:{REPO / 'skills' / '_shared'}"})
    assert result.returncode == 2, result.stdout + result.stderr
    assert "could not be checked" in result.stdout
    assert result.stdout.count("Problems:") == 1


# --- frameworks ---------------------------------------------------------------


def test_failing_framework_in_project_registry_fails(tmp_path):
    root = build_advisor(tmp_path)
    add_framework(root, "thin-method", counts=(2, 0))
    problems = problems_for(root)
    assert mentions(problems, "framework thin-method:")
    assert mentions(problems, "PHASE 2 has 0 examples")


def test_failing_framework_in_plugin_registry_fails(tmp_path):
    root = build_advisor(tmp_path)
    plugin = tmp_path / "plugin"
    (plugin / "frameworks").mkdir(parents=True)
    add_framework(plugin, "plugin-method", counts=(2, 0))
    problems = problems_for(root, plugin_root=plugin)
    assert mentions(problems, "framework plugin-method:")


def test_good_framework_in_plugin_registry_is_listed(tmp_path):
    root = build_advisor(tmp_path)
    plugin = tmp_path / "plugin"
    (plugin / "frameworks").mkdir(parents=True)
    add_framework(plugin, "plugin-method")
    lines, problems = run_check(root, plugin_root=plugin)
    assert problems == []
    assert any("Framework plugin-method:" in line for line in lines)


def test_other_advisors_frameworks_are_not_checked(tmp_path):
    root = build_advisor(tmp_path)
    add_framework(root, "not-mine", advisor="someone-else", counts=(0, 0))
    assert problems_for(root) == []


def test_advisor_field_may_be_a_list(tmp_path):
    root = build_advisor(tmp_path)
    folder = root / "frameworks" / "shared-method"
    folder.mkdir()
    for name, text in framework_files((2, 0)).items():
        (folder / name).write_text(text, encoding="utf-8")
    registry = root / "frameworks" / "registry.yaml"
    entry = (
        "- id: shared-method\n  name: Shared\n  advisor:\n    - other\n    - " + ID + "\n"
        "  purpose: a test\n  domains: [testing]\n  use_when: testing\n"
    )
    registry.write_text(registry.read_text(encoding="utf-8") + entry, encoding="utf-8")
    assert mentions(problems_for(root), "framework shared-method:")


def test_missing_framework_registry_is_skipped(tmp_path):
    root = build_advisor(tmp_path)
    (root / "frameworks" / "registry.yaml").unlink()
    assert problems_for(root) == []


def test_unreadable_framework_registry_is_a_problem(tmp_path):
    root = build_advisor(tmp_path)
    (root / "frameworks" / "registry.yaml").write_text("frameworks: [unclosed\n  - : :\n", encoding="utf-8")
    assert mentions(problems_for(root), "registry")


def test_framework_entry_with_no_folder_is_a_problem(tmp_path):
    root = build_advisor(tmp_path)
    registry = root / "frameworks" / "registry.yaml"
    registry.write_text(registry.read_text(encoding="utf-8") + framework_entry("ghost-method"), encoding="utf-8")
    assert mentions(problems_for(root), "framework ghost-method:")


def test_nested_framework_output_is_indented_and_one_problems_line(tmp_path):
    root = build_advisor(tmp_path)
    add_framework(root, "thin-method", counts=(2, 0))
    result = run_cli(root, "--offline")
    assert result.returncode == 1, result.stdout
    out = result.stdout.splitlines()
    assert sum(1 for line in out if line.startswith("Problems:")) == 1
    assert "Framework thin-method:" in out
    index = out.index("Framework thin-method:")
    assert out[index + 1].startswith("  ")
    assert any(line.startswith("  - framework thin-method:") for line in out)


# --- evals --------------------------------------------------------------------


def write_trigger_map(root, text):
    (root / "e2e").mkdir(exist_ok=True)
    (root / "e2e" / "trigger-map.yaml").write_text(text, encoding="utf-8")


def test_no_scenario_check_without_trigger_map(tmp_path):
    root = build_advisor(tmp_path)
    assert problems_for(root) == []


def test_missing_scenario_fails_when_trigger_map_exists(tmp_path):
    root = build_advisor(tmp_path)
    write_trigger_map(root, "triggers:\n- paths:\n  - advisors/prompts/test-advisor.md\n"
                            "  scenarios:\n  - scenarios/test-advisor.yaml\n")
    assert mentions(problems_for(root), "scenarios/test-advisor.yaml")


def test_no_trigger_entry_fails_when_trigger_map_exists(tmp_path):
    root = build_advisor(tmp_path)
    write_trigger_map(root, "triggers:\n- paths:\n  - advisors/prompts/other.md\n"
                            "  scenarios:\n  - scenarios/other.yaml\n")
    assert mentions(problems_for(root), "advisors/prompts/test-advisor.md")


def test_existing_scenario_passes(tmp_path):
    root = build_advisor(tmp_path)
    (root / "e2e" / "scenarios").mkdir(parents=True)
    (root / "e2e" / "scenarios" / "test-advisor.yaml").write_text("x: 1\n", encoding="utf-8")
    write_trigger_map(root, "triggers:\n- paths:\n  - advisors/prompts/test-advisor.md\n"
                            "  - frameworks/test-method/prompt.md\n"
                            "  scenarios:\n  - scenarios/test-advisor.yaml\n")
    assert problems_for(root) == []


# --- counts -------------------------------------------------------------------


def write_plugin_files(root, advisors=1, frameworks=1, readme_advisors=None):
    (root / ".claude-plugin").mkdir(exist_ok=True)
    desc = f"Skills: {advisors} advisor personas, {frameworks} frameworks, more"
    (root / ".claude-plugin" / "plugin.json").write_text(
        json.dumps({"name": "aligned", "description": desc}), encoding="utf-8")
    (root / ".claude-plugin" / "marketplace.json").write_text(
        json.dumps({"plugins": [{"name": "aligned", "description": desc}]}), encoding="utf-8")
    ra = advisors if readme_advisors is None else readme_advisors
    (root / "README.md").write_text(
        f"# X\n\n{ra} expert personas and {frameworks} structured frameworks.\n\n"
        f"{ra} advisor prompts ship here.\n\n{frameworks} frameworks live in `frameworks/<id>/`.\n",
        encoding="utf-8")
    (root / "advisors" / "README.md").write_text(f"# Advisor Registry\n\n{advisors} advisors | x\n", encoding="utf-8")
    (root / "frameworks" / "README.md").write_text(
        f"# Framework Registry\n\n{frameworks} frameworks across 3 layers\n", encoding="utf-8")


def test_counts_pass_when_they_match(tmp_path):
    root = build_advisor(tmp_path)
    write_plugin_files(root)
    assert problems_for(root) == []


def test_counts_behind_fails_when_writing_to_plugin(tmp_path):
    root = build_advisor(tmp_path)
    (root / "advisors" / "prompts" / "second-advisor.md").write_text("You are Second.\n", encoding="utf-8")
    write_plugin_files(root, advisors=2, readme_advisors=1)
    problems = problems_for(root)
    assert mentions(problems, "README.md")
    assert not mentions(problems, "plugin.json")


@pytest.mark.parametrize("target", [".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"])
def test_manifest_count_behind_fails(tmp_path, target):
    root = build_advisor(tmp_path)
    write_plugin_files(root)
    path = root / target
    path.write_text(path.read_text(encoding="utf-8").replace("1 advisor personas", "0 advisor personas"),
                    encoding="utf-8")
    assert mentions(problems_for(root), target)


@pytest.mark.parametrize("target,old,new", [
    ("advisors/README.md", "1 advisors", "5 advisors"),
    ("frameworks/README.md", "1 frameworks", "5 frameworks"),
])
def test_registry_readme_count_behind_fails(tmp_path, target, old, new):
    root = build_advisor(tmp_path)
    write_plugin_files(root)
    path = root / target
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    assert mentions(problems_for(root), target)


def test_counts_are_not_checked_in_a_project_repo(tmp_path):
    root = build_advisor(tmp_path)
    write_plugin_files(root, advisors=9, frameworks=9)
    (root / ".claude-plugin" / "plugin.json").write_text(json.dumps({"name": "someone-elses"}), encoding="utf-8")
    assert problems_for(root) == []


# --- usage --------------------------------------------------------------------


def test_no_advisor_argument_is_a_usage_error():
    result = subprocess.run([sys.executable, str(SCRIPT)], capture_output=True, text=True)
    assert result.returncode == 2
    assert "Usage" in result.stdout


def test_root_that_is_not_a_folder_exits_2(tmp_path):
    result = subprocess.run([sys.executable, str(SCRIPT), ID, "--root", str(tmp_path / "nope")],
                            capture_output=True, text=True)
    assert result.returncode == 2
    assert "not a folder" in result.stdout


def test_failing_advisor_cli_exits_1(tmp_path):
    root = build_advisor(tmp_path, skip_sections=("Failure Modes",))
    result = run_cli(root, "--offline")
    assert result.returncode == 1
    assert "Failure Modes" in result.stdout


# --- fix round 1 --------------------------------------------------------------


def rewrite_research(root, tmp_path, old, new):
    """Edit the research file, then save a fresh quote result for the new content."""
    path = root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new), encoding="utf-8")
    check_quotes.check_file(path, fetch=fetch_for(QUOTES), state_dir=state_for(tmp_path))


def test_source_url_on_a_continuation_line_passes(tmp_path):
    root = build_advisor(tmp_path)
    rewrite_research(root, tmp_path, "- A book — https://example.com/book\n",
                     "- A book, with a long title that wraps\n  https://example.com/book\n")
    assert problems_for(root) == []


def test_source_with_no_url_after_a_continuation_still_fails(tmp_path):
    root = build_advisor(tmp_path)
    rewrite_research(root, tmp_path, "- A book — https://example.com/book\n",
                     "- A book, with a long title\n  that wraps and has no link\n")
    assert mentions(problems_for(root), "that wraps and has no link")


def test_list_after_a_plain_paragraph_in_sources_is_not_checked(tmp_path):
    root = build_advisor(tmp_path)
    rewrite_research(root, tmp_path, "- An essay — https://example.com/essay\n",
                     "- An essay — https://example.com/essay\n\n"
                     "Pages that failed or gave nothing usable:\n\n- A dead page\n- Another dead page\n")
    assert problems_for(root) == []


def test_terms_subsection_quotes_do_not_count(tmp_path):
    quotes = ["Quote number 1 said plainly", "Quote number 2 said plainly"] + PHRASES
    root = build_advisor(tmp_path, quotes=quotes)
    terms = "".join(f'- "Term number {i}" — https://host0.example.com/term{i}\n' for i in range(6))
    path = root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("## Framework candidates", f"### Terms\n\n{terms}\n## Framework candidates"),
                    encoding="utf-8")
    check_quotes.check_file(path, fetch=fetch_for(quotes + [f"Term number {i}" for i in range(6)]),
                            state_dir=state_for(tmp_path))
    problems = problems_for(root)
    assert mentions(problems, 'Voice has 4 quote lines in the form - "words" — URL; it needs 8 to 12.')


def test_framework_count_in_the_live_in_sentence_is_checked(tmp_path):
    root = build_advisor(tmp_path)
    write_plugin_files(root)
    readme = root / "README.md"
    readme.write_text(readme.read_text(encoding="utf-8") + "\n7 frameworks live in `frameworks/<id>/`.\n",
                      encoding="utf-8")
    problems = problems_for(root)
    assert mentions(problems, "README.md says 7 frameworks")
    assert len(problems) == 1


def test_a_longer_heading_does_not_stand_in_for_a_missing_section(tmp_path):
    root = build_advisor(tmp_path)
    rewrite_research(root, tmp_path, "## Voice\n", "## Voice mimicry rating\n")
    assert mentions(problems_for(root), "has no 'Voice' section")


def test_heading_match_ignores_case_and_trailing_colon(tmp_path):
    root = build_advisor(tmp_path)
    rewrite_research(root, tmp_path, "## Voice\n", "## voice:\n")
    assert problems_for(root) == []


def test_trigger_path_with_leading_dot_slash_matches(tmp_path):
    root = build_advisor(tmp_path)
    (root / "e2e" / "scenarios").mkdir(parents=True)
    (root / "e2e" / "scenarios" / "a.yaml").write_text("x: 1\n", encoding="utf-8")
    write_trigger_map(root, "triggers:\n- paths:\n  - ./advisors/prompts/test-advisor.md\n"
                            "  - ./frameworks/test-method/prompt.md\n"
                            "  scenarios:\n  - scenarios/a.yaml\n")
    assert problems_for(root) == []


def test_trigger_path_with_a_leading_slash_does_not_match(tmp_path):
    root = build_advisor(tmp_path)
    (root / "e2e" / "scenarios").mkdir(parents=True)
    (root / "e2e" / "scenarios" / "a.yaml").write_text("x: 1\n", encoding="utf-8")
    write_trigger_map(root, "triggers:\n- paths:\n  - /advisors/prompts/test-advisor.md\n"
                            "  - frameworks/test-method/prompt.md\n"
                            "  scenarios:\n  - scenarios/a.yaml\n")
    assert mentions(problems_for(root), "advisors/prompts/test-advisor.md")
