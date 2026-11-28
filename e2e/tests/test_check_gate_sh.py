"""hooks/check_gate.sh runs before any Python and decides whether Python starts at all.

Every hook in hooks/hooks.json calls it. In a session with no start marker, `record` and
`stop` exit with no output and no Python. With a marker and no working Python 3.9, `stop`
blocks once with CHECK NOT VERIFIED. With Python, the result is the same as calling
check_gate.py directly.

Each test runs the script under /bin/sh (and dash, when installed) with a PATH that holds only the tools the script needs
(cat, sed, grep) plus, where the test says so, a fake or a real Python. HOME and
ALIGNED_CHECK_STATE_DIR point inside tmp_path.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from tests.test_check_gate_hook import SESSION, fixture, framework, skill_call

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "hooks" / "check_gate.sh"
HOOK = REPO / "hooks" / "check_gate.py"
SHARED = REPO / "skills" / "_shared"
SH = "/bin/sh"
# dash is the strictest common POSIX sh (Debian and Ubuntu's /bin/sh); run every test under it too.
SHELLS = [s for s in ("/bin/sh", "/bin/dash", "/usr/bin/dash") if os.path.exists(s)]
TOOLS = ("cat", "sed", "grep")


@pytest.fixture(autouse=True, params=SHELLS)
def shell(request, monkeypatch):
    monkeypatch.setattr(sys.modules[__name__], "SH", request.param)
    return request.param
NO_PYTHON_BLOCK = {
    "decision": "block",
    "reason": "The check gate can't run: no working Python 3.9 or newer was found. "
              "Start the reply with CHECK NOT VERIFIED and say so.",
}


def tool_bin(tmp_path, fake_python=False):
    """A bin folder with only the script's tools, and a fake python3/python when asked."""
    b = tmp_path / "bin"
    b.mkdir(exist_ok=True)
    for tool in TOOLS:
        link = b / tool
        if not link.exists():
            link.symlink_to(shutil.which(tool))
    sentinel = tmp_path / "python-started"
    if fake_python:
        for name in ("python3", "python"):
            fake = b / name
            fake.write_text(f"#!/bin/sh\n: > '{sentinel}'\nexit 0\n", encoding="utf-8")
            fake.chmod(0o755)
    return b, sentinel


def env_for(tmp_path, path, state=True, **extra):
    env = {"PATH": str(path), "HOME": str(tmp_path / "home")}
    if state:
        env["ALIGNED_CHECK_STATE_DIR"] = str(tmp_path / "state")
    env.update(extra)
    return env


def run_sh(sub, data, env):
    text = data if isinstance(data, str) else json.dumps(data, indent=2)
    return subprocess.run([SH, str(SCRIPT), sub], input=text, capture_output=True, text=True,
                          env=env, timeout=60)


def run_py(sub, data, state):
    env = {k: v for k, v in os.environ.items()
           if k not in ("CLAUDE_PLUGIN_ROOT", "ALIGNED_NO_PYYAML", "CLAUDE_PLUGIN_DATA")}
    env["ALIGNED_CHECK_STATE_DIR"] = str(state)
    return subprocess.run([sys.executable, str(HOOK), sub], input=json.dumps(data),
                          capture_output=True, text=True, env=env, timeout=60)


def marker(state, skill="add-framework"):
    folder = state / SESSION
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"started-{skill}").touch()
    return folder


def stop_data():
    return fixture("stop.json")


def write_data(path):
    data = fixture("post_write.json")
    data["tool_input"]["file_path"] = str(path)
    return data


# --- no marker: nothing starts ------------------------------------------------------


@pytest.mark.parametrize("sub", ["record", "stop"])
def test_without_a_marker_exits_quietly_and_never_starts_python(tmp_path, sub):
    b, sentinel = tool_bin(tmp_path, fake_python=True)
    data = write_data(tmp_path / "proj" / "frameworks" / "x" / "prompt.md") if sub == "record" \
        else stop_data()
    proc = run_sh(sub, data, env_for(tmp_path, b))
    assert proc.returncode == 0
    assert proc.stdout == "" and proc.stderr == ""
    assert not sentinel.exists(), "Python started in a session that owes nothing"
    assert not (tmp_path / "state").exists()
    assert not (tmp_path / "home").exists()


def test_start_for_an_ungated_skill_never_starts_python(tmp_path):
    b, sentinel = tool_bin(tmp_path, fake_python=True)
    proc = run_sh("start", skill_call("aligned:use-framework"), env_for(tmp_path, b))
    assert proc.returncode == 0 and proc.stdout == "" and proc.stderr == ""
    assert not sentinel.exists()


def test_an_escaped_session_id_inside_a_string_does_not_count(tmp_path):
    b, sentinel = tool_bin(tmp_path, fake_python=True)
    marker(tmp_path / "state")
    data = stop_data()
    data["session_id"] = "other"
    data["last_assistant_message"] = f'"session_id": "{SESSION}"'  # escaped in the JSON text
    proc = run_sh("stop", data, env_for(tmp_path, b))
    assert proc.returncode == 0 and proc.stdout == ""
    assert not sentinel.exists()


# --- a marker and no Python ------------------------------------------------------------


def test_marker_without_python_blocks_once_with_check_not_verified_then_allows(tmp_path):
    b, _ = tool_bin(tmp_path)
    folder = marker(tmp_path / "state")
    env = env_for(tmp_path, b)
    first = run_sh("stop", stop_data(), env)
    assert first.returncode == 0, first.stderr
    assert json.loads(first.stdout) == NO_PYTHON_BLOCK
    assert (folder / "no-python").is_file()
    second = run_sh("stop", stop_data(), env)
    assert second.returncode == 0 and second.stdout == "" and second.stderr == ""
    third = run_sh("stop", stop_data(), env)
    assert third.stdout == "", "the block comes once per session"


def test_marker_without_python_record_exits_quietly(tmp_path):
    b, _ = tool_bin(tmp_path)
    folder = marker(tmp_path / "state")
    proc = run_sh("record", write_data(tmp_path / "a.md"), env_for(tmp_path, b))
    assert proc.returncode == 0 and proc.stdout == "" and proc.stderr == ""
    assert sorted(p.name for p in folder.iterdir()) == ["started-add-framework"]


def test_python_older_than_3_9_counts_as_none(tmp_path):
    b, _ = tool_bin(tmp_path)
    old = b / "python3"
    old.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")  # fails the version check
    old.chmod(0o755)
    marker(tmp_path / "state")
    proc = run_sh("stop", stop_data(), env_for(tmp_path, b))
    assert json.loads(proc.stdout) == NO_PYTHON_BLOCK


@pytest.mark.parametrize("skill", ["aligned:add-framework", "aligned:add-advisor",
                                   "aligned:find-potential-advisors"])
def test_start_without_python_warns_for_a_gated_skill(tmp_path, skill):
    b, _ = tool_bin(tmp_path)
    proc = run_sh("start", skill_call(skill), env_for(tmp_path, b))
    assert proc.returncode == 0, proc.stderr
    message = json.loads(proc.stdout)["systemMessage"]
    assert "can't run on this machine" in message and "Python 3.9 or newer" in message


def test_start_without_python_is_quiet_for_other_skills(tmp_path):
    b, _ = tool_bin(tmp_path)
    proc = run_sh("start", skill_call("aligned:use-advisor"), env_for(tmp_path, b))
    assert proc.returncode == 0 and proc.stdout == "" and proc.stderr == ""


# --- with Python -------------------------------------------------------------------------


def test_with_python_the_result_matches_check_gate_py(tmp_path):
    b, _ = tool_bin(tmp_path)
    path = f"{Path(sys.executable).parent}{os.pathsep}{b}"
    short = framework(tmp_path / "proj", "short", counts=(2, 1))
    via_sh = tmp_path / "state"
    direct = tmp_path / "direct-state"
    env = env_for(tmp_path, path)
    for proc in (run_sh("start", skill_call("aligned:add-framework"), env),
                 run_sh("record", write_data(short / "examples.md"), env),
                 run_py("start", skill_call("aligned:add-framework"), direct),
                 run_py("record", write_data(short / "examples.md"), direct)):
        assert proc.returncode == 0 and proc.stdout == "", proc.stderr
    assert sorted(p.name for p in (via_sh / SESSION).iterdir()) == \
        sorted(p.name for p in (direct / SESSION).iterdir())
    sh_out = run_sh("stop", stop_data(), env)
    py_out = run_py("stop", stop_data(), direct)
    assert sh_out.returncode == 0 and py_out.returncode == 0
    assert json.loads(sh_out.stdout)["decision"] == "block"
    assert json.loads(sh_out.stdout) == json.loads(py_out.stdout)


# --- the state folder rule -----------------------------------------------------------------


@pytest.mark.parametrize("how", ["set", "unset", "empty"])
def test_state_folder_rule_matches_state_dir(tmp_path, how):
    home = tmp_path / "home"
    extra = {"set": {"ALIGNED_CHECK_STATE_DIR": str(tmp_path / "custom")},
             "unset": {}, "empty": {"ALIGNED_CHECK_STATE_DIR": ""}}[how]
    py_env = {"PATH": os.environ.get("PATH", ""), "HOME": str(home), **extra}
    expected = Path(subprocess.run(
        [sys.executable, "-c",
         "import sys; sys.path.insert(0, sys.argv[1]); from state_dir import state_dir; "
         "print(state_dir())", str(SHARED)],
        capture_output=True, text=True, env=py_env, check=True).stdout.strip())
    assert str(expected).startswith(str(tmp_path))
    folder = marker(expected)
    b, _ = tool_bin(tmp_path)
    proc = run_sh("stop", stop_data(), env_for(tmp_path, b, state=False, **extra))
    assert json.loads(proc.stdout) == NO_PYTHON_BLOCK
    assert (folder / "no-python").is_file()
