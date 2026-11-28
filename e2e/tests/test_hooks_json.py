"""hooks/hooks.json wires hooks/check_gate.sh (which hands off to check_gate.py) to the events
the check gate needs."""

import json
import os
import re
import shlex
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
HOOKS_JSON = REPO / "hooks" / "hooks.json"
FIXTURES = Path(__file__).parent / "fixtures" / "check_gate"
PREFIX = 'sh "${CLAUDE_PLUGIN_ROOT}/hooks/check_gate.sh" '


def entries():
    """Yield (event, matcher, command, timeout) for every hook in hooks.json."""
    data = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
    for event, groups in data["hooks"].items():
        for group in groups:
            for hook in group["hooks"]:
                yield event, group.get("matcher"), hook["command"], hook.get("timeout")


def test_hooks_json_parses_with_top_level_hooks_key():
    data = json.loads(HOOKS_JSON.read_text(encoding="utf-8"))
    assert list(data) == ["hooks"]
    assert isinstance(data["hooks"], dict) and data["hooks"]
    for _, _, _, _ in entries():
        pass


def test_every_command_uses_plugin_root_and_points_at_a_real_file():
    found = list(entries())
    assert found
    for _, _, command, _ in found:
        assert command.startswith(PREFIX), command
        assert re.fullmatch(r"(start|record|stop)", command[len(PREFIX):]), command
        assert (REPO / "hooks" / "check_gate.sh").is_file()
        assert (REPO / "hooks" / "check_gate.py").is_file()


def test_no_command_runs_python_directly():
    for _, _, command, _ in entries():
        assert "python" not in command, command


def test_events_and_matchers():
    found = {(event, matcher, command[len(PREFIX):]): timeout
             for event, matcher, command, timeout in entries()}
    assert found == {
        ("PostToolUse", "Skill", "start"): 10,
        ("PostToolUse", "Write|Edit", "record"): 10,
        ("UserPromptExpansion", None, "start"): 10,
        ("Stop", None, "stop"): 60,
    }
    assert "SubagentStop" not in json.loads(HOOKS_JSON.read_text(encoding="utf-8"))["hooks"]


def test_record_and_stop_exit_fast_without_marker(tmp_path):
    env = dict(os.environ, CLAUDE_PLUGIN_ROOT=str(REPO), CLAUDE_PLUGIN_DATA=str(tmp_path / "data"),
               ALIGNED_CHECK_STATE_DIR=str(tmp_path / "data" / "check-gate"))
    cases = {
        "record": FIXTURES / "post_write.json",
        "stop": FIXTURES / "stop.json",
    }
    for event, matcher, command, _ in entries():
        sub = command[len(PREFIX):]
        if sub not in cases:
            continue
        payload = cases[sub].read_text(encoding="utf-8")
        run = subprocess.run(["sh", "-c", command], input=payload, env=env,
                             capture_output=True, text=True, timeout=30)
        assert run.returncode == 0, run.stderr
        assert run.stdout == ""
        assert run.stderr == ""
    assert not (tmp_path / "data").exists()
