"""The check gate hook runs the checks at each stop of a session that started a gated skill.

hooks/check_gate.py is plugin-wide (hooks/hooks.json), so it fires in every session. `start`
marks the session when add-framework, add-advisor or find-potential-advisors starts. `record`
logs each Write and Edit once the session is marked. `stop` groups the written paths into
targets, runs the checks in-process and blocks the stop while any target fails. Unmarked
sessions get no output and no files.

Every test runs the hook as a subprocess with the spike's real payloads (fixtures/check_gate),
with the session id and paths swapped, and ALIGNED_CHECK_STATE_DIR pointed at a temp folder.
"""

import json
import os
import shlex
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from tests.test_add_advisor_check_script import (
    ID,
    QUOTES,
    add_framework,
    build_advisor,
    fetch_for,
    state_for,
)

REPO = Path(__file__).resolve().parents[2]
HOOK = REPO / "hooks" / "check_gate.py"
FIXTURES = Path(__file__).parent / "fixtures" / "check_gate"
SESSION = "sess-1"
sys.path.insert(0, str(REPO / "skills" / "_shared"))

import check_quotes  # noqa: E402


# --- helpers --------------------------------------------------------------------


def fixture(name):
    data = json.loads((FIXTURES / name).read_text(encoding="utf-8"))
    data["session_id"] = SESSION
    return data


def base_env(tmp_path, **extra):
    env = {k: v for k, v in os.environ.items()
           if k not in ("CLAUDE_PLUGIN_ROOT", "ALIGNED_NO_PYYAML", "CLAUDE_PLUGIN_DATA",
                        "ALIGNED_CHECK_STATE_DIR")}
    env["ALIGNED_CHECK_STATE_DIR"] = str(state_for(tmp_path))
    env["CLAUDE_PLUGIN_DATA"] = str(tmp_path / "hook-plugin-data")  # hooks get it, the Bash tool does not
    env.update(extra)
    return env


def run_hook(tmp_path, command, data, python=None, **env):
    text = data if isinstance(data, str) else json.dumps(data)
    return subprocess.run(
        [python or sys.executable, str(HOOK), command], input=text, capture_output=True,
        text=True, env=base_env(tmp_path, **env), timeout=60)


def output(proc):
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout) if proc.stdout.strip() else {}


def gate_dir(tmp_path):
    return state_for(tmp_path)


def session_dir(tmp_path):
    return gate_dir(tmp_path) / SESSION


def skill_call(skill, args=None):
    data = fixture("post_write.json")
    data["tool_name"] = "Skill"
    data["tool_input"] = {"skill": skill}
    if args is not None:
        data["tool_input"]["args"] = args
    data["tool_response"] = {"success": True, "commandName": skill}
    return data


def typed_prompt(prompt):
    data = fixture("stop.json")
    for key in ("stop_hook_active", "last_assistant_message", "background_tasks", "session_crons"):
        data.pop(key)
    data["hook_event_name"] = "UserPromptExpansion"
    data["prompt"] = prompt
    return data


def start(tmp_path, skill="add-framework", **env):
    proc = run_hook(tmp_path, "start", skill_call(f"aligned:{skill}"), **env)
    assert proc.returncode == 0 and not proc.stdout.strip(), proc.stderr
    return proc


def record(tmp_path, path, agent=None, fixture_name="post_write.json", **env):
    data = fixture(fixture_name)
    data["tool_input"]["file_path"] = str(path)
    if agent:
        data["agent_id"] = agent
        data["agent_type"] = "general-purpose"
    proc = run_hook(tmp_path, "record", data, **env)
    assert proc.returncode == 0 and not proc.stdout.strip(), proc.stderr
    return proc


def stop(tmp_path, message="done", background=None, python=None, **env):
    data = fixture("stop.json")
    data["last_assistant_message"] = message
    if background is not None:
        data["background_tasks"] = background
    return output(run_hook(tmp_path, "stop", data, python=python, **env))


def blocked(out):
    return out.get("decision") == "block"


def started_skills(tmp_path):
    sdir = session_dir(tmp_path)
    names = {p.name[len("started-"):] for p in sdir.glob("started-*")} if sdir.exists() else set()
    return names or None


def rerun_lines(reason):
    return [line for line in reason.splitlines() if line.startswith("Rerun:")]


def framework(root, fid, counts=(2, 2)):
    add_framework(root, fid, counts=counts)
    return root / "frameworks" / fid


def brief_path(root):
    path = root / "docs" / "plans" / "2026-11-27-find-advisor-pricing-brief.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Brief\n\n" + "\n".join(f'- "{q}" — https://e.example.com/p' for q in QUOTES) + "\n",
                    encoding="utf-8")
    return path


# --- start ----------------------------------------------------------------------


@pytest.mark.parametrize("value", ["aligned:add-advisor", "add-advisor", "/aligned:add-advisor"])
def test_start_matches_exact_skill_values(tmp_path, value):
    run_hook(tmp_path, "start", skill_call(value))
    assert started_skills(tmp_path) == {"add-advisor"}


def test_start_for_another_skill_whose_args_mention_a_gated_skill_does_not_match(tmp_path):
    proc = run_hook(tmp_path, "start", skill_call("aligned:use-advisor", "then run aligned:add-advisor"))
    assert proc.returncode == 0 and not proc.stdout.strip()
    assert not gate_dir(tmp_path).exists()


def test_start_for_an_ungated_skill_writes_nothing(tmp_path):
    run_hook(tmp_path, "start", skill_call("aligned:use-framework"))
    assert not gate_dir(tmp_path).exists()


def test_typed_prompt_with_args_matches(tmp_path):
    proc = run_hook(tmp_path, "start", typed_prompt("/aligned:add-advisor foo"))
    assert proc.returncode == 0 and not proc.stdout.strip()
    assert started_skills(tmp_path) == {"add-advisor"}


@pytest.mark.parametrize("prompt", ["/aligned:add-advisor-extra foo", "please /aligned:add-advisor",
                                    "tell me about add-advisor later"])
def test_typed_prompt_that_only_mentions_a_skill_does_not_match(tmp_path, prompt):
    run_hook(tmp_path, "start", typed_prompt(prompt))
    assert not gate_dir(tmp_path).exists()


def test_starts_add_up(tmp_path):
    start(tmp_path, "add-framework")
    run_hook(tmp_path, "start", typed_prompt("/aligned:find-potential-advisors pricing"))
    assert started_skills(tmp_path) == {"add-framework", "find-potential-advisors"}


def test_parallel_starts_keep_every_skill(tmp_path):
    for _ in range(5):
        shutil.rmtree(gate_dir(tmp_path), ignore_errors=True)
        threads = [threading.Thread(target=start, args=(tmp_path, skill))
                   for skill in ("add-framework", "add-advisor")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert started_skills(tmp_path) == {"add-framework", "add-advisor"}


DAY = 24 * 3600


def aged(path, days):
    t = time.time() - days * DAY
    os.utime(path, (t, t))


def old_session(root, name, days, files=("started-add-framework", "main.jsonl")):
    folder = root / name
    folder.mkdir(parents=True)
    for f in files:
        (folder / f).write_text("x\n", encoding="utf-8")
        aged(folder / f, days)
    aged(folder, days)
    return folder


def test_start_removes_session_folders_older_than_30_days(tmp_path):
    root = gate_dir(tmp_path)
    old = old_session(root, "old-sess", 31)
    recent = old_session(root, "recent-sess", 29)
    mixed = old_session(root, "mixed-sess", 40)
    (mixed / "main.jsonl").write_text("new\n", encoding="utf-8")  # one new file keeps it
    checks = root / "quote-checks"
    checks.mkdir()
    (checks / "old.json").write_text("{}", encoding="utf-8")
    aged(checks / "old.json", 31)
    (checks / "new.json").write_text("{}", encoding="utf-8")
    aged(checks, 60)
    start(tmp_path)
    assert not old.exists()
    assert recent.exists() and mixed.exists()
    assert sorted(p.name for p in checks.iterdir()) == ["new.json"]
    assert started_skills(tmp_path) == {"add-framework"}


def test_start_cleanup_failure_does_not_break_start(tmp_path):
    if os.geteuid() == 0:
        pytest.skip("root can delete any file")
    root = gate_dir(tmp_path)
    old = old_session(root, "old-sess", 31)
    locked = old_session(root, "locked-sess", 31)
    inner = locked / "inner"
    inner.mkdir()
    (inner / "f").write_text("x", encoding="utf-8")
    aged(inner / "f", 31)
    aged(inner, 31)
    aged(locked, 31)
    inner.chmod(0o500)  # its file can't be removed
    try:
        proc = start(tmp_path)
        assert not proc.stderr.strip()
        assert started_skills(tmp_path) == {"add-framework"}
        assert not old.exists()
    finally:
        inner.chmod(0o700)


def test_start_for_an_ungated_skill_does_not_clean(tmp_path):
    old = old_session(gate_dir(tmp_path), "old-sess", 31)
    run_hook(tmp_path, "start", skill_call("aligned:use-framework"))
    assert old.exists()


def test_start_with_bad_stdin_exits_quietly(tmp_path):
    proc = run_hook(tmp_path, "start", "{not json")
    assert proc.returncode == 0 and not proc.stdout.strip()
    assert not gate_dir(tmp_path).exists()


# --- sessions that started nothing -------------------------------------------------


def test_record_and_stop_without_a_start_exit_fast_with_no_output_and_no_files(tmp_path):
    root = tmp_path / "proj"
    folder = framework(root, "short", counts=(2, 1))
    t0 = time.monotonic()
    rec = run_hook(tmp_path, "record", {**fixture("post_write.json"),
                                        "tool_input": {"file_path": str(folder / "examples.md")}})
    st = run_hook(tmp_path, "stop", fixture("stop.json"))
    elapsed = time.monotonic() - t0
    for proc in (rec, st):
        assert proc.returncode == 0 and not proc.stdout.strip() and not proc.stderr.strip()
    assert not gate_dir(tmp_path).exists()
    assert elapsed < 2.0


def test_bad_stdin_without_a_session_id_exits_quietly(tmp_path):
    for command in ("record", "stop"):
        proc = run_hook(tmp_path, command, "garbage")
        assert proc.returncode == 0 and not proc.stdout.strip()
    assert not gate_dir(tmp_path).exists()


def test_no_log_allows_and_writes_nothing(tmp_path):
    start(tmp_path)
    assert stop(tmp_path) == {}
    assert sorted(p.name for p in session_dir(tmp_path).iterdir()) == ["started-add-framework"]


# --- framework targets ---------------------------------------------------------------


def test_two_framework_folders_one_short_blocks_and_names_it(tmp_path):
    root = tmp_path / "proj"
    good = framework(root, "good-one")
    short = framework(root, "short-one", counts=(2, 1))
    start(tmp_path)
    record(tmp_path, good / "prompt.md")
    record(tmp_path, short / "examples.md", fixture_name="post_edit.json")
    out = stop(tmp_path)
    assert blocked(out)
    assert "framework short-one" in out["reason"]
    assert "PHASE 2 has 1 example" in out["reason"]
    assert "framework good-one" not in out["reason"]


def test_all_targets_pass_allows(tmp_path):
    root = build_advisor(tmp_path)
    other = framework(root, "second-method")
    start(tmp_path, "add-advisor")
    record(tmp_path, root / "advisors" / "prompts" / f"{ID}.md")
    record(tmp_path, root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md")
    record(tmp_path, other / "prompt.md")
    out = stop(tmp_path)
    assert not blocked(out)
    assert out["systemMessage"] == f"Checked: framework second-method, advisor {ID}. Problems: none."


def test_write_after_pass_that_breaks_target_blocks(tmp_path):
    folder = framework(tmp_path / "proj", "method")
    start(tmp_path)
    record(tmp_path, folder / "prompt.md")
    assert not blocked(stop(tmp_path))
    (folder / "anti-examples.md").write_text("# Anti\n", encoding="utf-8")
    record(tmp_path, folder / "anti-examples.md")
    out = stop(tmp_path)
    assert blocked(out) and "anti-examples.md has 0 failure modes" in out["reason"]


def test_subagent_writes_count_at_main_stop(tmp_path):
    short = framework(tmp_path / "proj", "short", counts=(1, 2))
    start(tmp_path)
    record(tmp_path, short / "examples.md", agent="AGENT")
    record(tmp_path, tmp_path / "proj" / "notes.txt", fixture_name="post_write_workflow_agent.json")
    assert (session_dir(tmp_path) / "AGENT.jsonl").is_file()
    out = stop(tmp_path)
    assert blocked(out) and "framework short" in out["reason"]


def test_subagent_stop_is_not_gated(tmp_path):
    short = framework(tmp_path / "proj", "short", counts=(1, 2))
    start(tmp_path)
    record(tmp_path, short / "examples.md")
    data = fixture("subagent_stop.json")
    assert output(run_hook(tmp_path, "stop", data)) == {}


def test_project_framework_checked_against_project_registry(tmp_path):
    root = tmp_path / "proj"
    folder = framework(root, "local-method")
    start(tmp_path)
    record(tmp_path, folder / "sources.md")
    assert "framework local-method" in stop(tmp_path)["systemMessage"]
    registry = root / "frameworks" / "registry.yaml"
    registry.write_text("frameworks:\n", encoding="utf-8")
    out = stop(tmp_path)
    assert blocked(out)
    assert f"{registry} has no entry with id local-method" in out["reason"]


def test_unrelated_write_makes_no_target(tmp_path):
    start(tmp_path)
    record(tmp_path, tmp_path / "proj" / "notes.txt")
    record(tmp_path, tmp_path / "proj" / "frameworks" / "registry.yaml")
    assert stop(tmp_path) == {}


@pytest.mark.parametrize("rel", ["frameworks/proj/notes.txt", "src/frameworks/react/index.ts"])
def test_folder_named_frameworks_without_a_framework_makes_no_target(tmp_path, rel):
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    path.write_text("x\n", encoding="utf-8")
    start(tmp_path)
    record(tmp_path, path)
    assert stop(tmp_path) == {}


def test_app_specific_framework_layout_is_a_target(tmp_path):
    folder = tmp_path / "proj" / "src" / "lib" / "frameworks" / "prompts" / "demo"
    folder.mkdir(parents=True)
    (folder / "prompt.md").write_text("# Demo\n", encoding="utf-8")
    start(tmp_path)
    record(tmp_path, folder / "prompt.md")
    out = stop(tmp_path)
    assert blocked(out)
    assert "== framework demo ==" in out["reason"]
    assert "framework prompts" not in out["reason"]


def test_app_specific_layout_with_an_unsafe_folder_name_makes_no_target(tmp_path):
    folder = tmp_path / "proj" / "src" / "Bad Name"
    folder.mkdir(parents=True)
    (folder / "prompt.md").write_text("# Demo\n", encoding="utf-8")
    start(tmp_path)
    record(tmp_path, folder / "prompt.md")
    assert stop(tmp_path) == {}


def test_framework_in_the_registry_without_a_prompt_is_a_target(tmp_path):
    folder = framework(tmp_path / "proj", "gone")
    (folder / "prompt.md").unlink()
    start(tmp_path)
    record(tmp_path, folder / "prompt.md")
    out = stop(tmp_path)
    assert blocked(out) and "prompt.md is missing" in out["reason"]


def test_unsafe_framework_name_is_skipped_with_no_command(tmp_path):
    root = tmp_path / "proj"
    folder = root / "frameworks" / "x;rm -rf ~"
    folder.mkdir(parents=True)
    (folder / "prompt.md").write_text("### PHASE 1: A\n", encoding="utf-8")
    start(tmp_path)
    record(tmp_path, folder / "prompt.md")
    out = stop(tmp_path)
    assert blocked(out)
    assert "skipped: unsafe name 'x;rm -rf ~'" in out["reason"]
    assert not any(";rm" in line for line in rerun_lines(out["reason"]))


def test_unsafe_advisor_name_is_skipped_with_no_command(tmp_path):
    root = build_advisor(tmp_path)
    research = root / "docs" / "advisors" / "new_advisors" / "v_bad$(id).md"
    research.write_text("x\n", encoding="utf-8")
    start(tmp_path, "add-advisor")
    record(tmp_path, research)
    out = stop(tmp_path)
    assert blocked(out) and "skipped: unsafe name 'bad$(id)'" in out["reason"]
    assert not any("$(id)" in line for line in rerun_lines(out["reason"]))


def test_framework_write_does_not_count_when_only_find_potential_advisors_started(tmp_path):
    short = framework(tmp_path / "proj", "short", counts=(1, 2))
    start(tmp_path, "find-potential-advisors")
    record(tmp_path, short / "examples.md")
    assert stop(tmp_path) == {}


# --- advisor and brief targets ---------------------------------------------------------


def test_quote_check_from_the_bash_tool_satisfies_the_hook(tmp_path, monkeypatch):
    """The Bash tool has no CLAUDE_PLUGIN_DATA; hooks do. Both must use the same folder."""
    root = build_advisor(tmp_path)
    research = root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md"
    start(tmp_path, "add-advisor")
    record(tmp_path, research)
    research.write_text(research.read_text(encoding="utf-8") + "\nOne more line.\n", encoding="utf-8")
    assert blocked(stop(tmp_path))
    monkeypatch.delenv("CLAUDE_PLUGIN_DATA", raising=False)
    monkeypatch.setenv("ALIGNED_CHECK_STATE_DIR", str(state_for(tmp_path)))
    check_quotes.check_file(research, fetch=fetch_for(QUOTES))  # default state dir, as the CLI does
    assert not blocked(stop(tmp_path, CLAUDE_PLUGIN_DATA=str(tmp_path / "somewhere-else")))


def test_state_dir_is_the_same_with_and_without_plugin_data(tmp_path, monkeypatch):
    import state_dir as state_dir_mod
    monkeypatch.setenv("ALIGNED_CHECK_STATE_DIR", str(tmp_path / "shared"))
    monkeypatch.delenv("CLAUDE_PLUGIN_DATA", raising=False)
    without = state_dir_mod.state_dir()
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path / "hook-data"))
    assert state_dir_mod.state_dir() == without == tmp_path / "shared"


def test_stale_quote_result_blocks(tmp_path):
    root = build_advisor(tmp_path)
    research = root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md"
    start(tmp_path, "add-advisor")
    record(tmp_path, research)
    assert not blocked(stop(tmp_path))
    research.write_text(research.read_text(encoding="utf-8") + "\nOne more line.\n", encoding="utf-8")
    out = stop(tmp_path)
    assert blocked(out)
    assert f"advisor {ID}" in out["reason"]
    assert "No quote check result for the current content" in out["reason"]


def test_marks_file_write_rechecks_the_advisor_not_a_bogus_target(tmp_path):
    root = build_advisor(tmp_path)
    research = root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md"
    marks = research.with_name(f"v_{ID}.quote-marks.md")
    marks.write_text('- "Quote number 1 said plainly": read it at 41:10\n', encoding="utf-8")
    start(tmp_path, "add-advisor")
    record(tmp_path, marks, agent="CHECKER")  # only the fresh check agent writes marks
    out = stop(tmp_path)
    assert blocked(out)  # the marks changed the hash, so the saved quote check is stale
    assert f"advisor {ID}:" in out["reason"] or f"advisor {ID} " in out["reason"]
    assert "advisor test-advisor.quote-marks" not in out["reason"]
    check_quotes.check_file(research, fetch=fetch_for(QUOTES), state_dir=state_for(tmp_path))
    assert not blocked(stop(tmp_path))


def test_prompt_dir_comes_from_the_registry_entry(tmp_path):
    root = build_advisor(tmp_path)
    old = root / "advisors" / "prompts" / f"{ID}.md"
    new_dir = root / "personas"
    new_dir.mkdir()
    shutil.move(str(old), str(new_dir / f"{ID}.md"))
    registry = root / "advisors" / "registry.yaml"
    registry.write_text(registry.read_text(encoding="utf-8").replace(
        f"advisors/prompts/{ID}.md", f"personas/{ID}.md"), encoding="utf-8")
    start(tmp_path, "add-advisor")
    record(tmp_path, new_dir / f"{ID}.md")
    out = stop(tmp_path)
    assert out["systemMessage"] == f"Checked: advisor {ID}. Problems: none."
    (new_dir / f"{ID}.md").write_text("You are nobody.\n", encoding="utf-8")
    out = stop(tmp_path)
    assert blocked(out)
    assert f"--prompt-dir {shlex.quote(str(new_dir))}" in out["reason"]


def test_md_file_outside_the_prompt_dir_is_not_an_advisor(tmp_path):
    root = build_advisor(tmp_path)
    notes = root / "advisors" / "notes" / f"{ID}.md"
    notes.parent.mkdir()
    notes.write_text("notes\n", encoding="utf-8")
    start(tmp_path, "add-advisor")
    record(tmp_path, notes)
    assert stop(tmp_path) == {}


def test_brief_needs_a_quote_result_for_its_content(tmp_path):
    brief = brief_path(tmp_path / "proj")
    start(tmp_path, "find-potential-advisors")
    record(tmp_path, brief)
    out = stop(tmp_path)
    assert blocked(out) and f"brief {brief.name}" in out["reason"]
    check_quotes.check_file(brief, fetch=fetch_for(QUOTES), state_dir=state_for(tmp_path))
    out = stop(tmp_path)
    assert out["systemMessage"] == f"Checked: brief {brief.name}. Problems: none."


def test_brief_marks_file_write_rechecks_the_brief_not_a_bogus_target(tmp_path):
    brief = brief_path(tmp_path / "proj")
    marks = brief.with_name(brief.stem + ".quote-marks.md")
    marks.write_text('- "Quote number 1 said plainly": read it at 41:10\n', encoding="utf-8")
    start(tmp_path, "find-potential-advisors")
    record(tmp_path, marks, agent="CHECKER")
    out = stop(tmp_path)
    assert blocked(out)  # no saved quote result for the brief and its marks yet
    assert f"brief {brief.name}" in out["reason"]
    assert "quote-marks" not in out["reason"]
    check_quotes.check_file(brief, fetch=fetch_for(QUOTES), state_dir=state_for(tmp_path))
    assert not blocked(stop(tmp_path))


MARKS_BY_MAIN = "the marks file was written by the main session; only the fresh check agent writes it"


def test_marks_file_written_by_the_main_session_is_a_problem_for_the_advisor(tmp_path):
    root = build_advisor(tmp_path)
    research = root / "docs" / "advisors" / "new_advisors" / f"v_{ID}.md"
    marks = research.with_name(f"v_{ID}.quote-marks.md")
    marks.write_text('- "Quote number 1 said plainly": read it at 41:10\n', encoding="utf-8")
    check_quotes.check_file(research, fetch=fetch_for(QUOTES), state_dir=state_for(tmp_path))
    start(tmp_path, "add-advisor")
    record(tmp_path, marks)
    out = stop(tmp_path)
    assert blocked(out)
    assert f"== advisor {ID} ==" in out["reason"]
    assert MARKS_BY_MAIN in out["reason"]


def test_marks_file_written_by_the_main_session_is_a_problem_for_the_brief(tmp_path):
    brief = brief_path(tmp_path / "proj")
    marks = brief.with_name(brief.stem + ".quote-marks.md")
    marks.write_text('- "Quote number 1 said plainly": read it at 41:10\n', encoding="utf-8")
    check_quotes.check_file(brief, fetch=fetch_for(QUOTES), state_dir=state_for(tmp_path))
    start(tmp_path, "find-potential-advisors")
    record(tmp_path, marks)
    out = stop(tmp_path)
    assert blocked(out)
    assert f"== brief {brief.name} ==" in out["reason"]
    assert MARKS_BY_MAIN in out["reason"]


# --- pauses and background work ----------------------------------------------------------


def short_session(tmp_path, skill="add-framework"):
    short = framework(tmp_path / "proj", "short", counts=(1, 2))
    start(tmp_path, skill)
    record(tmp_path, short / "examples.md")


def test_still_running_line_with_passing_checks_allows_quietly(tmp_path):
    folder = framework(tmp_path / "proj", "method")
    start(tmp_path)
    record(tmp_path, folder / "prompt.md")
    message = "Here is PHASE 1.\n\nStill running add-framework: waiting for your answer."
    assert stop(tmp_path, message) == {}


def test_still_running_line_with_failing_checks_allows_and_names_them(tmp_path):
    short_session(tmp_path)
    message = "Here is PHASE 1.\n\nStill running add-framework: waiting for your answer."
    out = stop(tmp_path, message)
    assert not blocked(out)
    assert out["systemMessage"] == "Paused with failing checks: framework short."


def test_block_reason_does_not_teach_the_pause_line(tmp_path):
    short_session(tmp_path)
    out = stop(tmp_path)
    assert blocked(out)
    assert "Still running" not in out["reason"]


def test_still_running_inside_a_sentence_does_not_count(tmp_path):
    short_session(tmp_path)
    message = "It is done. Still running add-framework: no, finished."
    assert blocked(stop(tmp_path, "The skill is " + message))


def test_background_task_running_allows(tmp_path):
    brief = brief_path(tmp_path / "proj")
    start(tmp_path, "find-potential-advisors")
    record(tmp_path, brief)
    running = fixture("stop_with_background.json")["background_tasks"]
    assert stop(tmp_path, background=running) == {}
    finished = [{**running[0], "status": "completed"}]
    assert blocked(stop(tmp_path, background=finished))


def test_background_task_does_not_allow_for_other_skills(tmp_path):
    short_session(tmp_path)
    running = fixture("stop_with_background.json")["background_tasks"]
    assert blocked(stop(tmp_path, background=running))


def test_running_workflow_still_checks_advisors(tmp_path):
    root = build_advisor(tmp_path)
    (root / "advisors" / "prompts" / f"{ID}.md").write_text("You are nobody.\n", encoding="utf-8")
    brief = brief_path(root)
    start(tmp_path, "add-advisor")
    start(tmp_path, "find-potential-advisors")
    record(tmp_path, root / "advisors" / "prompts" / f"{ID}.md")
    record(tmp_path, brief)
    running = fixture("stop_with_background.json")["background_tasks"]
    out = stop(tmp_path, background=running)
    assert blocked(out)
    assert f"advisor {ID}" in out["reason"]
    assert f"== brief {brief.name} ==" not in out["reason"]


def test_running_non_workflow_task_does_not_allow_a_failing_brief(tmp_path):
    brief = brief_path(tmp_path / "proj")
    start(tmp_path, "find-potential-advisors")
    record(tmp_path, brief)
    bash = [{"id": "TASK", "type": "bash", "status": "running", "description": "npm test", "name": "t"}]
    out = stop(tmp_path, background=bash)
    assert blocked(out) and f"brief {brief.name}" in out["reason"]


def test_still_running_must_name_a_started_skill(tmp_path):
    short_session(tmp_path)
    assert blocked(stop(tmp_path, "Still running the tests."))
    assert blocked(stop(tmp_path, "Still running add-advisor: waiting."))


# --- logs ---------------------------------------------------------------------------------


def test_parallel_appends_lose_nothing(tmp_path):
    start(tmp_path)

    def worker(n):
        for i in range(200):
            record(tmp_path, tmp_path / "proj" / f"w{n}-{i}.txt")

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    lines = (session_dir(tmp_path) / "main.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 400
    paths = {json.loads(line)["path"] for line in lines}
    assert len(paths) == 400


def test_record_writes_seq_and_path(tmp_path):
    start(tmp_path)
    record(tmp_path, tmp_path / "a.txt")
    record(tmp_path, tmp_path / "b.txt")
    lines = [json.loads(x) for x in (session_dir(tmp_path) / "main.jsonl").read_text().splitlines()]
    assert [(x["seq"], x["path"]) for x in lines] == [(1, str(tmp_path / "a.txt")), (2, str(tmp_path / "b.txt"))]


# --- the cap ------------------------------------------------------------------------------


def test_fourth_block_allows_with_check_not_passed(tmp_path):
    short_session(tmp_path)
    outs = [stop(tmp_path) for _ in range(4)]
    assert [blocked(o) for o in outs] == [True, True, True, False]
    for o in outs[:3]:
        assert "CHECK NOT PASSED: add-framework" in o["reason"]
    assert "block 3 of 3" in outs[2]["reason"]
    assert outs[3]["systemMessage"].startswith("CHECK NOT PASSED: add-framework")


def test_block_count_resets_after_allow(tmp_path):
    short_session(tmp_path)
    assert blocked(stop(tmp_path)) and blocked(stop(tmp_path))
    assert not blocked(stop(tmp_path, "Still running add-framework: waiting for you."))
    outs = [stop(tmp_path) for _ in range(4)]
    assert [blocked(o) for o in outs] == [True, True, True, False]
    assert "block 1 of 3" in outs[0]["reason"]


def test_block_count_starts_over_with_a_new_prompt(tmp_path):
    short_session(tmp_path)
    assert "block 1 of 3" in stop(tmp_path)["reason"]
    assert "block 2 of 3" in stop(tmp_path)["reason"]
    data = fixture("stop.json")
    data["prompt_id"] = "PROMPT-2"
    out = output(run_hook(tmp_path, "stop", data))
    assert "block 1 of 3" in out["reason"]


def stop_with_prompt(tmp_path, prompt_id):
    data = fixture("stop.json")
    data["prompt_id"] = prompt_id
    return output(run_hook(tmp_path, "stop", data))


def test_after_the_cap_an_unchanged_target_is_not_blocked_again_next_turn(tmp_path):
    short_session(tmp_path)
    outs = [stop_with_prompt(tmp_path, "PROMPT-1") for _ in range(4)]
    assert [blocked(o) for o in outs] == [True, True, True, False]
    later = stop_with_prompt(tmp_path, "PROMPT-2")
    assert not blocked(later)
    assert "framework short" in later["systemMessage"]


def test_after_the_cap_a_changed_target_is_checked_again(tmp_path):
    short_session(tmp_path)
    outs = [stop_with_prompt(tmp_path, "PROMPT-1") for _ in range(4)]
    assert not blocked(outs[3])
    examples = tmp_path / "proj" / "frameworks" / "short" / "examples.md"
    examples.write_text(examples.read_text(encoding="utf-8") + "\nmore\n", encoding="utf-8")
    record(tmp_path, examples)
    out = stop_with_prompt(tmp_path, "PROMPT-2")
    assert blocked(out) and "framework short" in out["reason"]


def test_broken_check_blocks_count_toward_the_cap(tmp_path):
    short_session(tmp_path)
    assert blocked(stop(tmp_path)) and blocked(stop(tmp_path))
    cut = json.dumps(fixture("stop.json"))[:80]
    third = output(run_hook(tmp_path, "stop", cut))
    assert blocked(third) and "CHECK NOT VERIFIED" in third["reason"]
    assert "block 3 of 3" in third["reason"]
    fourth = stop(tmp_path)
    assert not blocked(fourth) and fourth["systemMessage"].startswith("CHECK NOT PASSED")


def test_log_is_private_to_the_user(tmp_path):
    start(tmp_path)
    record(tmp_path, tmp_path / "a.txt")
    assert (session_dir(tmp_path) / "main.jsonl").stat().st_mode & 0o777 == 0o600


def test_many_stops_after_pass_all_allow(tmp_path):
    folder = framework(tmp_path / "proj", "method")
    start(tmp_path)
    record(tmp_path, folder / "prompt.md")
    t0 = time.monotonic()
    outs = [stop(tmp_path) for _ in range(20)]
    assert time.monotonic() - t0 < 5.0
    assert all(not blocked(o) for o in outs)


# --- when the hook breaks -------------------------------------------------------------------


def test_bad_stdin_blocks_once_with_check_not_verified_then_allows(tmp_path):
    short_session(tmp_path)
    cut = json.dumps(fixture("stop.json"))[:80]
    assert SESSION in cut
    first = output(run_hook(tmp_path, "stop", cut))
    assert blocked(first) and "CHECK NOT VERIFIED" in first["reason"]
    assert "the check gate broke" in first["reason"]
    second = output(run_hook(tmp_path, "stop", cut))
    assert not blocked(second)
    assert second["systemMessage"].startswith("CHECK NOT VERIFIED")


@pytest.mark.parametrize("how", ["chmod", "garbage"])
def test_unreadable_log_blocks_once_then_allows(tmp_path, how):
    if how == "chmod" and os.geteuid() == 0:
        pytest.skip("root can read any file")
    folder = framework(tmp_path / "proj", "method")
    start(tmp_path)
    record(tmp_path, folder / "prompt.md")
    log = session_dir(tmp_path) / "main.jsonl"
    if how == "chmod":
        log.chmod(0)
    else:
        with open(log, "a", encoding="utf-8") as f:
            f.write("this is not json\n")
    try:
        first = stop(tmp_path)
        assert blocked(first) and "CHECK NOT VERIFIED" in first["reason"]
        assert not blocked(stop(tmp_path))
    finally:
        log.chmod(0o644)


def test_partial_last_line_is_skipped(tmp_path):
    folder = framework(tmp_path / "proj", "method")
    start(tmp_path)
    record(tmp_path, folder / "prompt.md")
    with open(session_dir(tmp_path) / "main.jsonl", "a", encoding="utf-8") as f:
        f.write('{"seq": 2, "pa')
    assert "framework method" in stop(tmp_path)["systemMessage"]


def test_check_that_raises_blocks_once_then_allows(tmp_path):
    folder = framework(tmp_path / "proj", "method")
    (folder / "prompt.md").write_bytes(b"\xff\xfe not utf-8 \x80")
    start(tmp_path)
    record(tmp_path, folder / "prompt.md")
    first = stop(tmp_path)
    assert blocked(first) and "CHECK NOT VERIFIED" in first["reason"]
    second = stop(tmp_path)
    assert not blocked(second) and second["systemMessage"].startswith("CHECK NOT VERIFIED")
    third = stop(tmp_path)
    assert blocked(third), "the next breakage blocks once again"


def test_record_that_fails_makes_the_stop_fail_closed_once(tmp_path):
    folder = framework(tmp_path / "proj", "method")
    start(tmp_path)
    (session_dir(tmp_path) / "main.jsonl").mkdir()  # appending to a folder fails
    record(tmp_path, folder / "prompt.md")
    (session_dir(tmp_path) / "main.jsonl").rmdir()
    first = stop(tmp_path)
    assert blocked(first) and "CHECK NOT VERIFIED" in first["reason"]
    assert "could not be recorded" in first["reason"]
    assert not blocked(stop(tmp_path))


# --- registry reader, commands, python ---------------------------------------------------------


def test_same_results_without_pyyaml(tmp_path):
    root = build_advisor(tmp_path)
    short = framework(root, "short", counts=(2, 1))
    start(tmp_path, "add-advisor")
    record(tmp_path, root / "advisors" / "prompts" / f"{ID}.md")
    record(tmp_path, short / "examples.md")
    with_yaml = stop(tmp_path)
    (session_dir(tmp_path) / "blocks-main.json").unlink()
    without = stop(tmp_path, ALIGNED_NO_PYYAML="1")
    assert blocked(with_yaml)
    assert with_yaml == without


def test_reason_names_the_command_to_run(tmp_path):
    root = build_advisor(tmp_path)
    (root / "advisors" / "prompts" / f"{ID}.md").write_text("You are nobody.\n", encoding="utf-8")
    short = framework(root, "short", counts=(2, 1))
    brief = brief_path(root)
    start(tmp_path, "add-advisor")
    run_hook(tmp_path, "start", skill_call("aligned:find-potential-advisors"))
    record(tmp_path, root / "advisors" / "prompts" / f"{ID}.md")
    record(tmp_path, short / "anti-examples.md")
    record(tmp_path, brief)
    q = shlex.quote
    reason = stop(tmp_path)["reason"]
    assert f"python3 {q(f'{REPO}/skills/add-framework/check_framework.py')} {q(str(short))}" in reason
    assert f"python3 {q(f'{REPO}/skills/add-advisor/check_advisor.py')} {ID} --root {q(str(root))}" in reason
    assert f"python3 {q(f'{REPO}/skills/_shared/check_quotes.py')} {q(str(brief))}" in reason
    assert "paste" in reason.lower()
    plugin = tmp_path / "installed plugin"
    (session_dir(tmp_path) / "blocks-main.json").unlink()
    reason = stop(tmp_path, CLAUDE_PLUGIN_ROOT=str(plugin))["reason"]
    assert f"python3 '{plugin}/skills/add-framework/check_framework.py' {q(str(short))}" in reason


SYSTEM_PYTHON = Path("/usr/bin/python3")


@pytest.mark.skipif(not SYSTEM_PYTHON.exists(), reason="no system python3")
def test_runs_under_the_system_python(tmp_path):
    short = framework(tmp_path / "proj", "short", counts=(2, 1))
    run_hook(tmp_path, "start", skill_call("aligned:add-framework"), python=str(SYSTEM_PYTHON))
    data = fixture("post_write.json")
    data["tool_input"]["file_path"] = str(short / "examples.md")
    assert output(run_hook(tmp_path, "record", data, python=str(SYSTEM_PYTHON))) == {}
    out = stop(tmp_path, python=str(SYSTEM_PYTHON))
    assert blocked(out) and "framework short" in out["reason"]
