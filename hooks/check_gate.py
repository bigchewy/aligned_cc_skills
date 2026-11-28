#!/usr/bin/env python3
"""The check gate: runs the skills' checks at each stop, and blocks the stop while one fails.

Usage (from hooks/hooks.json, with the hook's JSON on stdin):

  python3 check_gate.py start    PostToolUse on Skill, and UserPromptExpansion
  python3 check_gate.py record   PostToolUse on Write|Edit
  python3 check_gate.py stop     Stop

These hooks fire in every session where the plugin is enabled. `start` marks the session in
<state-dir>/<session_id>/started.json when add-framework, add-advisor or
find-potential-advisors starts. Without that file, `record` and `stop` exit at once with no
output: the session owes nothing.

`record` appends {"seq", "path"} to <state-dir>/<session_id>/<agent_id or main>.jsonl. `stop`
reads every agent's log, groups the written paths into targets (framework folders, advisors,
find-potential-advisors briefs), runs check_framework, check_advisor (offline) and the saved
quote check result in-process, and prints {"decision": "block", "reason": ...} while any
target fails. It allows after 3 blocks in a row, when the last assistant message has a line
starting "Still running ", and when find-potential-advisors has a background task running.
When the gate itself breaks in a session that owes a check, it blocks once with
CHECK NOT VERIFIED and allows the next stop. It always exits 0.

Standard library only, plus the plugin's skills/_shared modules. Python 3.9 or later.
"""
from __future__ import annotations

import json
import os
import posixpath
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HERE = Path(__file__).resolve()
CODE_ROOT = HERE.parents[1]
sys.path.insert(0, str(CODE_ROOT / "skills" / "_shared"))
from state_dir import state_dir  # noqa: E402

GATED = ("add-framework", "add-advisor", "find-potential-advisors")
CAP = 3
DEFAULT_PROMPT_DIR = "advisors/prompts"
SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,199}$")
SESSION_IN_TEXT = re.compile(r'"session_id"\s*:\s*"([^"\\]+)"')
RESEARCH_NAME = re.compile(r"^v_(.+)\.md$")
BRIEF_NAME = re.compile(r"^.*-find-advisor-.*-brief\.md$")


class GateBroke(Exception):
    pass


# --- input ------------------------------------------------------------------------


def read_payload() -> Tuple[Optional[dict], str, Optional[str]]:
    """Return (data, raw text, error). data is None when stdin is not a JSON object."""
    try:
        raw = sys.stdin.read()
    except Exception as exc:  # unreadable stdin
        return None, "", str(exc)
    try:
        data = json.loads(raw)
    except ValueError as exc:
        return None, raw, str(exc)
    if not isinstance(data, dict):
        return None, raw, "the hook input is not a JSON object"
    return data, raw, None


def session_of(data: Optional[dict], raw: str) -> Optional[str]:
    sid = data.get("session_id") if data is not None else None
    if sid is None and data is None:
        m = SESSION_IN_TEXT.search(raw)
        sid = m.group(1) if m else None
    if isinstance(sid, str) and SAFE_ID.match(sid) and sid not in (".", ".."):
        return sid
    return None


def agent_of(data: dict) -> str:
    agent = data.get("agent_id")
    if not isinstance(agent, str) or not agent:
        return "main"
    agent = re.sub(r"[^A-Za-z0-9._-]", "_", agent)[:200]
    return agent if agent.strip(".") else "main"


def write_json(path: Path, value) -> None:
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(value), encoding="utf-8")
    os.replace(str(tmp), str(path))


# --- start ------------------------------------------------------------------------


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


def exact_names(text: str) -> set:
    return {name for name in GATED if text in (name, f"aligned:{name}", f"/aligned:{name}")}


def prompt_names(text: str) -> set:
    found = set()
    for name in GATED:
        prefix = f"/aligned:{name}"
        if text.startswith(prefix) and (len(text) == len(prefix) or text[len(prefix)].isspace()):
            found.add(name)
    return found


def started_by(data: dict) -> set:
    """The gated skills this Skill call or typed prompt starts. Only an exact value counts, so a
    call whose args mention a gated skill does not."""
    if data.get("hook_event_name") == "PostToolUse" or "tool_input" in data:
        tool_input = data.get("tool_input")
        if isinstance(tool_input, dict) and isinstance(tool_input.get("skill"), str):
            values = [tool_input["skill"]]
        else:
            values = list(strings(tool_input))
        return set().union(*(exact_names(v.strip()) for v in values)) if values else set()
    found = set()
    for value in strings(data):
        found |= exact_names(value.strip()) | prompt_names(value.lstrip())
    return found


def cmd_start(data: Optional[dict], raw: str) -> None:
    if data is None:
        return
    sid = session_of(data, raw)
    skills = started_by(data)
    if not sid or not skills:
        return
    sdir = state_dir() / sid
    sdir.mkdir(parents=True, exist_ok=True)
    path = sdir / "started.json"
    try:
        old = set(json.loads(path.read_text(encoding="utf-8")).get("skills", []))
    except (OSError, ValueError, AttributeError, TypeError):
        old = set()
    write_json(path, {"skills": sorted(old | skills)})


# --- record -----------------------------------------------------------------------


def cmd_record(data: Optional[dict], raw: str) -> None:
    if data is None:
        return
    sid = session_of(data, raw)
    if not sid:
        return
    sdir = state_dir() / sid
    if not (sdir / "started.json").is_file():
        return
    try:
        tool_input = data.get("tool_input")
        path = tool_input.get("file_path") if isinstance(tool_input, dict) else None
        if not isinstance(path, str) or not path:
            return
        if not os.path.isabs(path):
            path = os.path.join(str(data.get("cwd") or os.getcwd()), path)
        path = os.path.normpath(path)
        log = sdir / f"{agent_of(data)}.jsonl"
        try:
            with open(log, "rb") as f:
                seq = f.read().count(b"\n") + 1
        except FileNotFoundError:
            seq = 1
        with open(log, "a", encoding="utf-8") as f:
            f.write(json.dumps({"seq": seq, "path": path}) + "\n")
    except Exception as exc:
        try:
            with open(sdir / "record-error.txt", "a", encoding="utf-8") as f:
                f.write(f"{exc}\n")
        except OSError:
            pass


# --- targets ----------------------------------------------------------------------


class Target:
    def __init__(self, kind: str, name: str, owner: str, **where):
        self.kind = kind
        self.name = name
        self.owner = owner
        self.where = where

    @property
    def label(self) -> str:
        return f"{self.kind} {self.name}"


def strip_dot_slash(path: str) -> str:
    return path[2:] if path.startswith("./") else path


class Grouper:
    def __init__(self, started: set):
        self.started = started
        self.registries: Dict[Path, list] = {}

    def advisor_entries(self, root: Path) -> list:
        if root not in self.registries:
            from registry_yaml import RegistryError, load_entries
            try:
                self.registries[root] = load_entries(root / "advisors" / "registry.yaml", "advisors")
            except RegistryError:
                self.registries[root] = []  # check_advisor reports the unreadable registry
        return self.registries[root]

    def prompt_dir(self, root: Path, advisor_id: str) -> str:
        for entry in self.advisor_entries(root):
            if isinstance(entry, dict) and entry.get("id") == advisor_id:
                prompt = entry.get("prompt")
                if isinstance(prompt, str) and prompt.strip():
                    return posixpath.dirname(strip_dot_slash(prompt.strip())) or "."
        return DEFAULT_PROMPT_DIR

    def advisor(self, root: Path, advisor_id: str) -> Target:
        return Target("advisor", advisor_id, "add-advisor", root=root,
                      prompt_dir=root / self.prompt_dir(root, advisor_id))

    def targets_for(self, p: Path) -> List[Tuple[tuple, Target]]:
        found = []
        parts = p.parts
        if "add-framework" in self.started or "add-advisor" in self.started:
            for i in range(len(parts) - 3, -1, -1):
                if parts[i] == "frameworks":
                    folder = Path(*parts[:i + 2])
                    owner = "add-framework" if "add-framework" in self.started else "add-advisor"
                    found.append((("framework", folder),
                                  Target("framework", parts[i + 1], owner, folder=folder)))
                    break
        if "add-advisor" in self.started and p.suffix == ".md":
            m = RESEARCH_NAME.match(p.name)
            if m and parts[-4:-1] == ("docs", "advisors", "new_advisors"):
                root = p.parents[3]
                found.append((("advisor", root, m.group(1)), self.advisor(root, m.group(1))))
            else:
                for root in p.parents:
                    if (root / "advisors" / "registry.yaml").is_file():
                        rel = p.parent.relative_to(root).as_posix()
                        if rel == self.prompt_dir(root, p.stem):
                            found.append((("advisor", root, p.stem), self.advisor(root, p.stem)))
                        break
        if "find-potential-advisors" in self.started and BRIEF_NAME.match(p.name) \
                and parts[-3:-1] == ("docs", "plans"):
            found.append((("brief", p), Target("brief", p.name, "find-potential-advisors", path=p)))
        return found


def read_logs(sdir: Path) -> List[str]:
    paths = []
    for log in sorted(sdir.glob("*.jsonl")):
        try:
            text = log.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise GateBroke(f"the write log {log} can't be read: {exc}")
        # The last piece has no newline yet: a write still in progress, or nothing.
        for number, line in enumerate(text.split("\n")[:-1], start=1):
            if not line.strip():
                continue
            try:
                path = json.loads(line)["path"]
            except (ValueError, KeyError, TypeError):
                raise GateBroke(f"line {number} of the write log {log} is not a write record")
            if not isinstance(path, str):
                raise GateBroke(f"line {number} of the write log {log} has no path")
            paths.append(path)
    return paths


def group(paths: List[str], started: set) -> List[Target]:
    grouper = Grouper(started)
    seen: Dict[tuple, Target] = {}
    for path in paths:
        for key, target in grouper.targets_for(Path(path)):
            seen.setdefault(key, target)
    order = {"framework": 0, "advisor": 1, "brief": 2}
    return sorted(seen.values(), key=lambda t: (order[t.kind], t.name, str(t.where)))


# --- checks -----------------------------------------------------------------------


def plugin_root() -> Path:
    env = os.environ.get("CLAUDE_PLUGIN_ROOT")
    return Path(env) if env else CODE_ROOT


def run_check(target: Target) -> Tuple[List[str], List[str], str]:
    """Return (lines, problems, the command that reruns the check)."""
    for sub in ("add-framework", "add-advisor"):
        path = str(CODE_ROOT / "skills" / sub)
        if path not in sys.path:
            sys.path.insert(0, path)
    plugin = plugin_root()
    if target.kind == "framework":
        import check_framework
        folder = target.where["folder"]
        lines, problems = check_framework.check(folder)
        return lines, problems, f'python3 "{plugin}/skills/add-framework/check_framework.py" "{folder}"'
    if target.kind == "advisor":
        import check_advisor
        root, prompt_dir = target.where["root"], target.where["prompt_dir"]
        lines, problems = check_advisor.check(target.name, root, prompt_dir, True, CODE_ROOT)
        command = f'python3 "{plugin}/skills/add-advisor/check_advisor.py" {target.name} --root "{root}"'
        if prompt_dir != root / DEFAULT_PROMPT_DIR:
            command += f' --prompt-dir "{prompt_dir}"'
        return lines, problems, command
    import check_quotes
    path = target.where["path"]
    command = f'python3 "{plugin}/skills/_shared/check_quotes.py" "{path}"'
    if not path.is_file():
        return [], [f"The brief {path} is missing."], command
    result = check_quotes.read_result(path, state_dir())
    if result is None:
        return [], [f"No quote check result for the current content of {path}."], command
    lines = [f"Quotes: found {result.found}, marked by hand {result.marked}, "
             f"missed {len(result.missed)}"]
    return lines, list(result.problems), command


# --- stop -------------------------------------------------------------------------


def paused(message) -> bool:
    if not isinstance(message, str):
        return False
    return any(line.lstrip().startswith("Still running ") for line in message.splitlines())


def background_running(data: dict) -> bool:
    tasks = data.get("background_tasks")
    return isinstance(tasks, list) and any(
        isinstance(t, dict) and t.get("status") == "running" for t in tasks)


def read_blocks(sdir: Path) -> int:
    try:
        count = json.loads((sdir / "blocks-main.json").read_text(encoding="utf-8"))["count"]
        return count if isinstance(count, int) and count >= 0 else 0
    except (OSError, ValueError, KeyError, TypeError):
        return 0


def clear(path: Path) -> None:
    try:
        path.unlink()
    except FileNotFoundError:
        pass


def allow(sdir: Path, message: Optional[str] = None) -> Optional[dict]:
    clear(sdir / "blocks-main.json")
    clear(sdir / "broke")
    return {"systemMessage": message} if message else None


def block(sdir: Path, failing: List[Tuple[Target, List[str], List[str], str]]) -> dict:
    skills = ", ".join(sorted({t.owner for t, _, _, _ in failing}))
    labels = ", ".join(t.label for t, _, _, _ in failing)
    count = read_blocks(sdir) + 1
    clear(sdir / "broke")
    if count > CAP:
        clear(sdir / "blocks-main.json")
        return {"systemMessage": (
            f"CHECK NOT PASSED: {skills}. The check gate blocked {CAP} times in a row and now lets "
            f"the turn end. Still failing: {labels}.")}
    write_json(sdir / "blocks-main.json", {"count": count})

    parts = [
        f"The check gate found problems in what {skills} made, so this turn can't end yet. "
        "Fix each problem, rerun the command under it until it prints \"Problems: none\", and "
        "paste that output in your reply.",
    ]
    for target, lines, problems, command in failing:
        body = [f"== {target.label} =="] + lines + [f"Problems: {len(problems)}"]
        body += [f"  - {p}" for p in problems]
        body.append(f"Rerun: {command}")
        parts.append("\n".join(body))
    parts.append(
        f"This is block {count} of {CAP}. If you are waiting for the user, add a line that starts "
        f"\"Still running <skill>: \" and says what you are waiting for. If you can't fix "
        f"everything, the gate lets the turn end after block {CAP}: then start your reply with "
        f"\"CHECK NOT PASSED: {skills}\", paste what the check printed, and list what is unfinished.")
    return {"decision": "block", "reason": "\n\n".join(parts)}


def broke(sdir: Path, error: Exception) -> dict:
    marker = sdir / "broke"
    text = f"the check gate broke: {error}"
    if marker.exists():
        clear(marker)
        clear(sdir / "blocks-main.json")
        return {"systemMessage": f"CHECK NOT VERIFIED: {text}"}
    try:
        marker.write_text(text, encoding="utf-8")
    except OSError:
        return {"systemMessage": f"CHECK NOT VERIFIED: {text}"}  # can't block only once, so allow
    return {"decision": "block", "reason": (
        f"{text}. The checks did not run, so nobody knows whether what this skill made passes. "
        "Start your reply with \"CHECK NOT VERIFIED\", say what broke, and list the checks a person "
        "should run by hand. The next stop is allowed.")}


def decide(data: dict, sdir: Path, started: set) -> Optional[dict]:
    if paused(data.get("last_assistant_message")):
        return allow(sdir)
    if "find-potential-advisors" in started and background_running(data):
        return allow(sdir)
    errors = sdir / "record-error.txt"
    if errors.exists():
        try:
            why = errors.read_text(encoding="utf-8").strip().splitlines()[-1]
        except (OSError, IndexError, UnicodeDecodeError):
            why = "unknown error"
        clear(errors)
        raise GateBroke(f"a write could not be recorded ({why})")
    targets = group(read_logs(sdir), started)
    if not targets:
        return allow(sdir)
    results = []
    for target in targets:
        lines, problems, command = run_check(target)
        results.append((target, lines, problems, command))
    failing = [r for r in results if r[2]]
    if failing:
        return block(sdir, failing)
    labels = ", ".join(t.label for t in targets)
    return allow(sdir, f"Checked: {labels}. Problems: none.")


def read_started(path: Path) -> set:
    try:
        skills = json.loads(path.read_text(encoding="utf-8"))["skills"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise GateBroke(f"{path} can't be read: {exc}")
    if not isinstance(skills, list):
        raise GateBroke(f"{path} has no list of skills")
    return {s for s in skills if isinstance(s, str)}


def cmd_stop(data: Optional[dict], raw: str, error: Optional[str]) -> Optional[dict]:
    sid = session_of(data, raw)
    if not sid:
        return None
    sdir = state_dir() / sid
    if not (sdir / "started.json").is_file():
        return None
    if data is not None and data.get("agent_id"):
        return None  # only the main session's stop is gated
    try:
        if data is None:
            raise GateBroke(f"the hook input is not valid JSON ({error})")
        return decide(data, sdir, read_started(sdir / "started.json"))
    except Exception as exc:
        return broke(sdir, exc)


def main(argv: List[str]) -> int:
    if len(argv) != 2 or argv[1] not in ("start", "record", "stop"):
        sys.stderr.write("Usage: python3 check_gate.py start|record|stop  (hook JSON on stdin)\n")
        return 0
    data, raw, error = read_payload()
    try:
        if argv[1] == "start":
            cmd_start(data, raw)
        elif argv[1] == "record":
            cmd_record(data, raw)
        else:
            out = cmd_stop(data, raw, error)
            if out:
                sys.stdout.write(json.dumps(out) + "\n")
    except Exception as exc:  # never fail a hook for a session that owes nothing
        sys.stderr.write(f"check_gate {argv[1]}: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
