#!/usr/bin/env python3
"""The check gate: runs the skills' checks at each stop, and blocks the stop while one fails.

Usage (from hooks/check_gate.sh, with the hook's JSON on stdin):

  python3 check_gate.py start    PostToolUse on Skill, and UserPromptExpansion
  python3 check_gate.py record   PostToolUse on Write|Edit
  python3 check_gate.py stop     Stop

These hooks fire in every session where the plugin is enabled. `start` marks the session with
one file per skill, <state-dir>/<session_id>/started-<skill>, when add-framework, add-advisor
or find-potential-advisors starts. Without a marker, `record` and `stop` exit at once with no
output: the session owes nothing.

`record` appends {"seq", "path"} to <state-dir>/<session_id>/<agent_id or main>.jsonl. `stop`
reads every agent's log, groups the written paths into targets (framework folders, advisors,
find-potential-advisors briefs), runs check_framework, check_advisor (offline) and the saved
quote check result in-process, and prints {"decision": "block", "reason": ...} while any
target fails. It allows after 3 blocks in a row within one prompt, and saves the targets
still failing with a hash of their files: later stops skip them until their files change.
When the last assistant message has a line starting "Still running <skill>:" for a started
skill, it allows the stop, with a systemMessage naming any target that still fails. A marks
file (*.quote-marks.md) the main session wrote is a problem for its advisor or brief. While a
find-potential-advisors workflow runs in the background, briefs are not checked yet. When the
gate itself breaks in a session that owes a check, it blocks once with CHECK NOT VERIFIED
(counting toward the same cap) and allows the next stop. It always exits 0.

`start` also removes session folders whose newest file is more than 30 days old, and saved
quote results more than 30 days old.

hooks/hooks.json runs this file through hooks/check_gate.sh, which exits before Python starts
in a session with no start marker, and reports a missing Python 3.9 in one that has one.

The state dir comes from state_dir(): ALIGNED_CHECK_STATE_DIR if set, else
~/.cache/aligned/check-gate. It does not use CLAUDE_PLUGIN_DATA, which hooks get and the
model's Bash tool does not, so the hook and the check scripts share one folder.

Standard library only, plus the plugin's skills/_shared modules. Python 3.9 or later.
"""
from __future__ import annotations

import json
import os
import posixpath
import re
import hashlib
import shlex
import shutil
import sys
import time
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
SAFE_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")
SESSION_IN_TEXT = re.compile(r'"session_id"\s*:\s*"([^"\\]+)"')
RESEARCH_NAME = re.compile(r"^v_(.+)\.md$")
MARKS_NAME = re.compile(r"^v_(.+)\.quote-marks\.md$")
BRIEF_NAME = re.compile(r"^.*-find-advisor-.*-brief\.md$")
BRIEF_MARKS_SUFFIX = ".quote-marks.md"
MARKS_SUFFIX = ".quote-marks.md"
MARKER = "started-"
FRAMEWORK_FILES = ("prompt.md", "examples.md", "anti-examples.md", "sources.md")
QUOTE_CHECKS = "quote-checks"
MAX_AGE_DAYS = 30
CAPPED = "capped.json"
MARKS_BY_MAIN = ("the marks file was written by the main session; only the fresh check agent "
                 "writes it")


class GateBroke(Exception):
    pass


# --- input ------------------------------------------------------------------------


def parse(raw: str) -> Tuple[Optional[dict], Optional[str]]:
    """Return (data, error). data is None when the text is not a JSON object."""
    try:
        data = json.loads(raw)
    except ValueError as exc:
        return None, str(exc)
    if not isinstance(data, dict):
        return None, "the hook input is not a JSON object"
    return data, None


def safe_session(sid) -> Optional[str]:
    if isinstance(sid, str) and SAFE_ID.match(sid) and sid not in (".", ".."):
        return sid
    return None


def session_of(data: Optional[dict], raw: str) -> Optional[str]:
    if data is not None:
        return safe_session(data.get("session_id"))
    m = SESSION_IN_TEXT.search(raw)
    return safe_session(m.group(1)) if m else None


def agent_of(data: dict) -> str:
    agent = data.get("agent_id")
    if not isinstance(agent, str) or not agent:
        return "main"
    agent = re.sub(r"[^A-Za-z0-9._-]", "_", agent)[:200]
    return agent if agent.strip(".") else "main"


def started_skills(sdir: Path) -> set:
    try:
        names = [p.name[len(MARKER):] for p in sdir.glob(MARKER + "*")]
    except OSError:
        return set()
    return {n for n in names if n in GATED}


def nothing_owed(raw: str) -> bool:
    """True when no session id in the raw text has a start marker. Cheap: no JSON parse."""
    root = state_dir()
    for sid in SESSION_IN_TEXT.findall(raw):
        sid = safe_session(sid)
        if sid and started_skills(root / sid):
            return False
    return True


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


def newest_mtime(folder: Path) -> float:
    """The newest mtime of any file under folder, or the folder's own when it holds none."""
    newest = None
    for dirpath, _, files in os.walk(str(folder)):
        for name in files:
            mtime = os.lstat(os.path.join(dirpath, name)).st_mtime
            newest = mtime if newest is None else max(newest, mtime)
    return newest if newest is not None else os.lstat(str(folder)).st_mtime


def clean_old_state(root: Path, keep: str) -> None:
    """Remove session folders whose newest file is older than MAX_AGE_DAYS, and saved quote
    results older than that. Each removal fails on its own, quietly."""
    cutoff = time.time() - MAX_AGE_DAYS * 24 * 3600
    try:
        children = list(root.iterdir())
    except OSError:
        return
    for child in children:
        try:
            if child.is_symlink() or not child.is_dir() or child.name == keep:
                continue
            if child.name == QUOTE_CHECKS:
                for f in child.iterdir():
                    try:
                        if f.is_file() and f.lstat().st_mtime < cutoff:
                            f.unlink()
                    except OSError:
                        pass
            elif newest_mtime(child) < cutoff:
                shutil.rmtree(str(child))
        except Exception:  # noqa: BLE001  (cleanup must never break start)
            pass


def cmd_start(raw: str) -> None:
    data, _ = parse(raw)
    if data is None:
        return
    sid = session_of(data, raw)
    skills = started_by(data)
    if not sid or not skills:
        return
    sdir = state_dir() / sid
    sdir.mkdir(parents=True, exist_ok=True)
    for skill in skills:  # one file per skill, so parallel starts can't drop one
        (sdir / f"{MARKER}{skill}").touch(exist_ok=True)
    try:
        clean_old_state(state_dir(), keep=sid)
    except Exception:  # noqa: BLE001
        pass


# --- record -----------------------------------------------------------------------


def cmd_record(raw: str) -> None:
    if nothing_owed(raw):
        return
    data, _ = parse(raw)
    if data is None:
        return
    sid = session_of(data, raw)
    if not sid:
        return
    sdir = state_dir() / sid
    if not started_skills(sdir):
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
        line = (json.dumps({"seq": seq, "path": path}) + "\n").encode("utf-8")
        fd = os.open(str(log), os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        try:
            os.write(fd, line)
        finally:
            os.close(fd)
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
        self.safe = kind == "brief" or bool(SAFE_NAME.match(name))
        self.extra: List[str] = []  # problems the hook finds itself, before the check runs

    @property
    def label(self) -> str:
        return f"{self.kind} {self.name}" if self.safe else f"{self.kind} {self.name!r}"

    @property
    def key(self) -> str:
        where = {k: str(v) for k, v in sorted(self.where.items())}
        return json.dumps([self.kind, self.name, where])

    def files(self) -> List[Path]:
        """The files whose bytes decide this target's check result."""
        w = self.where
        if self.kind == "framework":
            folder = w["folder"]
            found = sorted(p for p in folder.rglob("*") if p.is_file()) if folder.is_dir() else []
            return found + [folder.parent / "registry.yaml"]
        if self.kind == "advisor":
            research = w["root"] / "docs" / "advisors" / "new_advisors" / f"v_{self.name}.md"
            return [research, research.with_name(f"v_{self.name}{MARKS_SUFFIX}"),
                    w["prompt_dir"] / f"{self.name}.md", w["root"] / "advisors" / "registry.yaml"]
        path = w["path"]
        return [path, path.with_name(path.stem + MARKS_SUFFIX)]

    def quoted_file(self) -> Optional[Path]:
        if self.kind == "advisor":
            return self.where["root"] / "docs" / "advisors" / "new_advisors" / f"v_{self.name}.md"
        return self.where["path"] if self.kind == "brief" else None


def target_hash(target: Target) -> Optional[str]:
    """A hash of the target's files and its saved quote result, or None when one can't be read."""
    h = hashlib.sha256()
    try:
        for path in target.files():
            h.update(str(path).encode("utf-8") + b"\0")
            h.update(path.read_bytes() if path.is_file() else b"\0missing\0")
        quoted = target.quoted_file()
        if quoted is not None and quoted.is_file():
            import check_quotes
            result = check_quotes.result_path(quoted, state_dir())
            h.update(result.read_bytes() if result.is_file() else b"\0no result\0")
    except Exception:  # noqa: BLE001  (unreadable: treat as changed)
        return None
    return h.hexdigest()


def strip_dot_slash(path: str) -> str:
    return path[2:] if path.startswith("./") else path


class Grouper:
    def __init__(self, started: set, skip_briefs: bool):
        self.started = started
        self.skip_briefs = skip_briefs
        self.registries: Dict[Tuple[Path, str], list] = {}

    def entries(self, path: Path, key: str) -> list:
        if (path, key) not in self.registries:
            from registry_yaml import RegistryError, load_entries
            try:
                self.registries[(path, key)] = load_entries(path, key) if path.is_file() else []
            except RegistryError:
                self.registries[(path, key)] = []  # the check reports the unreadable registry
        return self.registries[(path, key)]

    def is_framework(self, frameworks: Path, fid: str) -> bool:
        if (frameworks / fid / "prompt.md").is_file():
            return True
        return any(isinstance(e, dict) and e.get("id") == fid
                   for e in self.entries(frameworks / "registry.yaml", "frameworks"))

    def prompt_dir(self, root: Path, advisor_id: str) -> str:
        for entry in self.entries(root / "advisors" / "registry.yaml", "advisors"):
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
            owner = "add-framework" if "add-framework" in self.started else "add-advisor"
            for i in range(len(parts) - 3, -1, -1):
                if parts[i] == "frameworks":
                    frameworks, fid = Path(*parts[:i + 1]), parts[i + 1]
                    if self.is_framework(frameworks, fid):
                        found.append((("framework", frameworks / fid),
                                      Target("framework", fid, owner, folder=frameworks / fid)))
                    break
            # App-specific layouts (src/lib/frameworks/prompts/<id>/): a framework file names
            # its folder as a framework, wherever it sits.
            if p.name in FRAMEWORK_FILES and SAFE_NAME.match(p.parent.name):
                found.append((("framework", p.parent),
                              Target("framework", p.parent.name, owner, folder=p.parent)))
        if "add-advisor" in self.started and p.suffix == ".md":
            # v_<id>.quote-marks.md is the marks file of v_<id>.md: a marks edit re-checks <id>.
            m = MARKS_NAME.match(p.name) or RESEARCH_NAME.match(p.name)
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
        if "find-potential-advisors" in self.started and not self.skip_briefs \
                and parts[-3:-1] == ("docs", "plans"):
            # <brief stem>.quote-marks.md is the marks file of the brief: a marks edit re-checks the brief.
            brief = p
            if p.name.endswith(BRIEF_MARKS_SUFFIX):
                brief = p.with_name(p.name[:-len(BRIEF_MARKS_SUFFIX)] + ".md")
            if BRIEF_NAME.match(brief.name):
                found.append((("brief", brief), Target("brief", brief.name, "find-potential-advisors", path=brief)))
        return found


def read_logs(sdir: Path) -> List[Tuple[str, str]]:
    """Return (agent, path) for every recorded write. The agent is the log's name: main or an id."""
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
            paths.append((log.stem, path))
    return paths


def group(writes: List[Tuple[str, str]], started: set, skip_briefs: bool = False) -> List[Target]:
    grouper = Grouper(started, skip_briefs)
    seen: Dict[tuple, Target] = {}
    for agent, path in writes:
        p = Path(path)
        for key, target in grouper.targets_for(p):
            target = seen.setdefault(key, target)
            # Only the fresh check agent writes a marks file (add-advisor Step 10, the
            # find-potential-advisors Check agent), never the session that wrote the quotes.
            if agent == "main" and p.name.endswith(MARKS_SUFFIX) \
                    and target.kind in ("advisor", "brief") and MARKS_BY_MAIN not in target.extra:
                target.extra.append(MARKS_BY_MAIN)
    order = {"framework": 0, "advisor": 1, "brief": 2}
    return sorted(seen.values(), key=lambda t: (order[t.kind], t.name, str(t.where)))


# --- checks -----------------------------------------------------------------------


def plugin_root() -> Path:
    env = os.environ.get("CLAUDE_PLUGIN_ROOT")
    return Path(env) if env else CODE_ROOT


def command(*args) -> str:
    return " ".join(["python3"] + [shlex.quote(str(a)) for a in args])


def run_check(target: Target) -> Tuple[List[str], List[str], Optional[str]]:
    """Return (lines, problems, the command that reruns the check, or None)."""
    if not target.safe:
        return [], [f"skipped: unsafe name {target.name!r}"], None
    for sub in ("add-framework", "add-advisor"):
        path = str(CODE_ROOT / "skills" / sub)
        if path not in sys.path:
            sys.path.insert(0, path)
    plugin = plugin_root()
    if target.kind == "framework":
        import check_framework
        folder = target.where["folder"]
        lines, problems = check_framework.check(folder)
        return lines, problems, command(plugin / "skills" / "add-framework" / "check_framework.py", folder)
    if target.kind == "advisor":
        import check_advisor
        root, prompt_dir = target.where["root"], target.where["prompt_dir"]
        lines, problems = check_advisor.check(target.name, root, prompt_dir, True, CODE_ROOT)
        args = [plugin / "skills" / "add-advisor" / "check_advisor.py", target.name, "--root", root]
        if prompt_dir != root / DEFAULT_PROMPT_DIR:
            args += ["--prompt-dir", prompt_dir]
        return lines, problems, command(*args)
    import check_quotes
    path = target.where["path"]
    rerun = command(plugin / "skills" / "_shared" / "check_quotes.py", path)
    if not path.is_file():
        return [], [f"The brief {path} is missing."], rerun
    result = check_quotes.read_result(path, state_dir())
    if result is None:
        return [], [f"No quote check result for the current content of {path}."], rerun
    lines = [f"Quotes: found {result.found}, marked by hand {result.marked}, "
             f"missed {len(result.missed)}"]
    return lines, list(result.problems), rerun


# --- stop -------------------------------------------------------------------------


def paused(message, started: set) -> bool:
    if not isinstance(message, str):
        return False
    prefixes = tuple(f"Still running {skill}:" for skill in started)
    return bool(prefixes) and any(line.lstrip().startswith(prefixes) for line in message.splitlines())


def workflow_running(data: dict) -> bool:
    tasks = data.get("background_tasks")
    return isinstance(tasks, list) and any(
        isinstance(t, dict) and t.get("type") == "workflow" and t.get("status") == "running"
        for t in tasks)


def clear(path: Path) -> None:
    try:
        path.unlink()
    except FileNotFoundError:
        pass


class Blocks:
    """The count of blocks in a row, kept per prompt when the payload names one."""

    def __init__(self, sdir: Path, prompt_id):
        self.path = sdir / "blocks-main.json"
        self.prompt_id = prompt_id if isinstance(prompt_id, str) else None

    def count(self) -> int:
        try:
            stored = json.loads(self.path.read_text(encoding="utf-8"))
            count = stored["count"]
        except (OSError, ValueError, KeyError, TypeError):
            return 0
        if self.prompt_id is not None and stored.get("prompt_id") != self.prompt_id:
            return 0  # a new prompt starts the count over
        return count if isinstance(count, int) and count >= 0 else 0

    def save(self, count: int) -> None:
        prompt_id = self.prompt_id
        if prompt_id is None:  # a payload with no prompt id keeps the stored one
            try:
                prompt_id = json.loads(self.path.read_text(encoding="utf-8")).get("prompt_id")
            except (OSError, ValueError, AttributeError):
                prompt_id = None
        write_json(self.path, {"count": count, "prompt_id": prompt_id})

    def reset(self) -> None:
        clear(self.path)


def allow(sdir: Path, blocks: Blocks, message: Optional[str] = None) -> Optional[dict]:
    blocks.reset()
    clear(sdir / "broke")
    return {"systemMessage": message} if message else None


def block(sdir: Path, blocks: Blocks, failing) -> dict:
    skills = ", ".join(sorted({t.owner for t, _, _, _ in failing}))
    labels = ", ".join(t.label for t, _, _, _ in failing)
    count = blocks.count() + 1
    clear(sdir / "broke")
    if count > CAP:
        blocks.reset()
        save_capped(sdir, [t for t, _, _, _ in failing])
        return {"systemMessage": (
            f"CHECK NOT PASSED: {skills}. The check gate blocked {CAP} times in a row and now lets "
            f"the turn end. Still failing: {labels}.")}
    blocks.save(count)

    parts = [
        f"The check gate found problems in what {skills} made, so this turn can't end yet. "
        "Fix each problem, rerun the command under it until it prints \"Problems: none\", and "
        "paste that output in your reply.",
    ]
    for target, lines, problems, rerun in failing:
        body = [f"== {target.label} =="] + lines + [f"Problems: {len(problems)}"]
        body += [f"  - {p}" for p in problems]
        if rerun:
            body.append(f"Rerun: {rerun}")
        parts.append("\n".join(body))
    parts.append(
        f"This is block {count} of {CAP}. If you can't fix everything, the gate lets the turn end "
        f"after block {CAP}: then start your reply with \"CHECK NOT PASSED: {skills}\", paste what "
        f"the check printed, and list what is unfinished.")
    return {"decision": "block", "reason": "\n\n".join(parts)}


def load_capped(sdir: Path) -> Dict[str, str]:
    """Targets the cap let through, with the hash of their files at that time."""
    try:
        stored = json.loads((sdir / CAPPED).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(stored, dict):
        return {}
    return {k: v for k, v in stored.items() if isinstance(k, str) and isinstance(v, str)}


def save_capped(sdir: Path, targets: List[Target], drop: Tuple[str, ...] = ()) -> None:
    capped = load_capped(sdir)
    for key in drop:
        capped.pop(key, None)
    for target in targets:
        digest = target_hash(target)
        if digest is not None:
            capped[target.key] = digest
    try:
        if capped:
            write_json(sdir / CAPPED, capped)
        else:
            clear(sdir / CAPPED)
    except OSError:
        pass  # the next turn checks these targets again: costs blocks, loses nothing


def broke(sdir: Path, blocks: Blocks, error: Exception) -> dict:
    marker = sdir / "broke"
    text = f"the check gate broke: {error}"
    count = blocks.count() + 1
    if marker.exists() or count > CAP:
        clear(marker)
        blocks.reset()
        return {"systemMessage": f"CHECK NOT VERIFIED: {text}"}
    try:
        marker.write_text(text, encoding="utf-8")
        blocks.save(count)
    except OSError:
        return {"systemMessage": f"CHECK NOT VERIFIED: {text}"}  # can't block only once, so allow
    return {"decision": "block", "reason": (
        f"{text}. The checks did not run, so nobody knows whether what this skill made passes. "
        "Start your reply with \"CHECK NOT VERIFIED\", say what broke, and list the checks a person "
        f"should run by hand. The next stop is allowed. This is block {count} of {CAP}.")}


def check_all(sdir: Path, targets: List[Target]):
    """Run each target's check, skipping a target the cap let through while its files are
    unchanged. Return (results, skipped)."""
    capped = load_capped(sdir)
    results, skipped, rechecked = [], [], []
    for target in targets:
        if target.key in capped:
            if capped[target.key] == target_hash(target):
                skipped.append(target)
                continue
            rechecked.append(target.key)
        lines, problems, rerun = run_check(target)
        results.append((target, lines, target.extra + problems, rerun))
    if rechecked:
        save_capped(sdir, [], drop=tuple(rechecked))
    return results, skipped


def decide(data: dict, sdir: Path, started: set, blocks: Blocks) -> Optional[dict]:
    # A running find-potential-advisors workflow is still writing the brief: check it later.
    skip_briefs = "find-potential-advisors" in started and workflow_running(data)
    if paused(data.get("last_assistant_message"), started):
        # The session waits for the user: let it stop, but say what still fails.
        try:
            results, _ = check_all(sdir, group(read_logs(sdir), started, skip_briefs))
        except Exception as exc:  # noqa: BLE001
            return allow(sdir, blocks, f"Paused; the checks could not run: {exc}.")
        failing = [r for r in results if r[2]]
        if failing:
            labels = ", ".join(t.label for t, _, _, _ in failing)
            return allow(sdir, blocks, f"Paused with failing checks: {labels}.")
        return allow(sdir, blocks)
    errors = sdir / "record-error.txt"
    if errors.exists():
        try:
            why = errors.read_text(encoding="utf-8").strip().splitlines()[-1]
        except (OSError, IndexError, UnicodeDecodeError):
            why = "unknown error"
        clear(errors)
        raise GateBroke(f"a write could not be recorded ({why})")
    targets = group(read_logs(sdir), started, skip_briefs)
    if not targets:
        return allow(sdir, blocks)
    results, skipped = check_all(sdir, targets)
    failing = [r for r in results if r[2]]
    if failing:
        return block(sdir, blocks, failing)
    notes = []
    if results:
        notes.append(f"Checked: {', '.join(t.label for t, _, _, _ in results)}. Problems: none.")
    if skipped:
        notes.append("Not checked again, unchanged since the gate let a turn end with "
                     f"CHECK NOT PASSED: {', '.join(t.label for t in skipped)}.")
    return allow(sdir, blocks, " ".join(notes))


def cmd_stop(raw: str) -> Optional[dict]:
    if nothing_owed(raw):
        return None
    data, error = parse(raw)
    sid = session_of(data, raw)
    if not sid:
        return None
    sdir = state_dir() / sid
    started = started_skills(sdir)
    if not started:
        return None
    if data is not None and data.get("agent_id"):
        return None  # only the main session's stop is gated
    blocks = Blocks(sdir, data.get("prompt_id") if data is not None else None)
    try:
        if data is None:
            raise GateBroke(f"the hook input is not valid JSON ({error})")
        return decide(data, sdir, started, blocks)
    except Exception as exc:
        return broke(sdir, blocks, exc)


def main(argv: List[str]) -> int:
    if len(argv) != 2 or argv[1] not in ("start", "record", "stop"):
        sys.stderr.write("Usage: python3 check_gate.py start|record|stop  (hook JSON on stdin)\n")
        return 0
    try:
        raw = sys.stdin.read()
        if argv[1] == "start":
            cmd_start(raw)
        elif argv[1] == "record":
            cmd_record(raw)
        else:
            out = cmd_stop(raw)
            if out:
                sys.stdout.write(json.dumps(out) + "\n")
    except Exception as exc:  # never fail a hook for a session that owes nothing
        sys.stderr.write(f"check_gate {argv[1]}: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
