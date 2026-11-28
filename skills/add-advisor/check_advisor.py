#!/usr/bin/env python3
"""Count what add-advisor makes for one advisor.

Usage: python3 check_advisor.py <advisor-id> [--root DIR] [--prompt-dir DIR] [--offline]

Checks the research file (Step 1), the quote check result for its current content, the
prompt's seven sections (Step 4), the registry entry (Step 7), every framework the advisor
owns (through check_framework.py), the eval scenario when e2e/trigger-map.yaml exists, and,
when writing to the plugin itself, the counts (Step 8).

--root defaults to the current folder. --prompt-dir defaults to advisors/prompts under it.
--offline only checks that a clean quote result exists for the research file's current
content. Without it the quotes are fetched.

Prints one line starting "Problems:" for the whole run. Exits 0 when there are no problems,
1 when there are any, 2 when it could not check (usage errors, an unreadable advisor
registry, no network for the quotes). check() prints nothing and never exits, so a hook can
import it. It changes no file except the saved quote result.
"""
from __future__ import annotations

import json
import re
import shlex
import sys
from pathlib import Path
from typing import List, Optional, Tuple

_HERE = Path(__file__).resolve()
sys.path.insert(0, str(_HERE.parents[1] / "_shared"))
sys.path.insert(0, str(_HERE.parents[1] / "add-framework"))
import check_framework  # noqa: E402
import check_quotes  # noqa: E402
from registry_yaml import RegistryError, load_entries  # noqa: E402
from state_dir import state_dir  # noqa: E402

PLUGIN_ROOT = _HERE.parents[2]

REGISTRY_FIELDS = ["id", "name", "summary", "prompt", "domains", "best_for", "not_for",
                   "evaluation_expertise"]
PROMPT_SECTIONS = [
    "The Voice", "How You Speak", "What You Do NOT Sound Like", "Signature Questions",
    "Core Frameworks", "Blind Spots You Surface", "Failure Modes",
]
RESEARCH_SECTIONS = [
    ("Sources", "sources"),
    ("Voice", "voice"),
    ("Framework candidates", "framework candidates"),
    ("From memory, not checked", "from memory, not checked"),
]
MIN_QUOTES = 8
MAX_QUOTES = 12

HEADING = re.compile(r"^(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$", re.M)
LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*\S)\s*$")
PHRASE = re.compile(r'"([^"\n]+)"|“([^”\n]+)”')
URL = re.compile(r"https?://\S+")


def sections(text: str) -> List[Tuple[int, str, str]]:
    """Return (level, title, body) for each heading. A body runs to the next heading of the
    same or a higher level."""
    marks = list(HEADING.finditer(text))
    found = []
    for i, mark in enumerate(marks):
        level = len(mark.group(1))
        end = len(text)
        for later in marks[i + 1:]:
            if len(later.group(1)) <= level:
                end = later.start()
                break
        found.append((level, mark.group(2).strip(), text[mark.end():end]))
    return found


def find_section(text: str, prefix: str, level: Optional[int] = None) -> Optional[str]:
    for lvl, title, body in sections(text):
        if _title_key(title) == _title_key(prefix) and (level is None or lvl == level):
            return body
    return None


def _title_key(title: str) -> str:
    return " ".join(title.lower().split()).rstrip(" .:;,!?")


def without_subsection(body: str, title: str) -> str:
    """Remove the subsections of `body` whose heading is `title` (up to the next heading of
    the same or a higher level)."""
    out = []
    skip_level = None
    for line in body.splitlines():
        m = HEADING.match(line)
        if m:
            level = len(m.group(1))
            if skip_level is not None and level <= skip_level:
                skip_level = None
            if skip_level is None and _title_key(m.group(2)) == _title_key(title):
                skip_level = level
        if skip_level is None:
            out.append(line)
    return "\n".join(out)


def source_items(body: str) -> List[str]:
    """The source list: list items before the first line that is neither a list item, blank,
    nor an indented continuation. Continuation lines are joined onto their item."""
    items: List[str] = []
    for line in body.splitlines():
        if not line.strip():
            continue
        m = LIST_ITEM.match(line)
        if m:
            items.append(m.group(1))
        elif items and line[0] in " \t":
            items[-1] += " " + line.strip()
        else:
            break
    return items


def as_list(value) -> list:
    if isinstance(value, str):
        return [value]
    return value if isinstance(value, list) else []


def read_text(path: Path) -> Tuple[Optional[str], Optional[str]]:
    """Return (text, None), or (None, reason)."""
    try:
        return path.read_bytes().decode("utf-8-sig"), None
    except (OSError, UnicodeDecodeError) as exc:
        return None, str(exc)


# --- research file and quotes --------------------------------------------------


def check_research(path: Path, display: str, lines: List[str], problems: List[str]) -> Optional[str]:
    """Check the research file. Returns its Voice section text, or None."""
    text, why = read_text(path)
    if text is None:
        problems.append(f"The research file {display} can't be read: {why}")
        return None
    lines.append(f"Research file: {display}")

    bodies = {}
    for title, prefix in RESEARCH_SECTIONS:
        body = find_section(text, prefix)
        bodies[title] = body
        if body is None:
            problems.append(f"{display} has no '{title}' section.")
        elif not body.strip():
            problems.append(f"{display}: the '{title}' section is empty.")

    for item in source_items(bodies["Sources"] or ""):
        if not URL.search(item):
            problems.append(f'{display}: Sources line has no URL: "{item}"')

    voice = bodies["Voice"]
    if voice is not None:
        count = len(check_quotes.parse_quotes(without_subsection(voice, "Terms")))
        lines.append(f"Voice quotes: {count}")
        if not MIN_QUOTES <= count <= MAX_QUOTES:
            problems.append(
                f'{display}: Voice has {count} quote lines in the form - "words" — URL; '
                f"it needs {MIN_QUOTES} to {MAX_QUOTES}."
            )
    return voice


def check_quote_result(path: Path, display: str, offline: bool, lines: List[str],
                       problems: List[str], unreadable: List[str]) -> None:
    script = Path(check_quotes.__file__).resolve()
    if offline:
        try:
            result = check_quotes.read_result(path, state_dir())
        except OSError as exc:
            problems.append(f"The quote check result for {display} can't be read: {exc}")
            return
        if result is None:
            problems.append(
                f"No quote check result for the current content of {display}. "
                f"Run: python3 {shlex.quote(str(script))} {shlex.quote(display)}"
            )
            return
    else:
        try:
            result = check_quotes.check_file(path, fetch=check_quotes.fetch_url, state_dir=state_dir())
        except Exception as exc:  # a bad file or fetch must not crash a hook
            problems.append(f"The quote check failed on {display}: {exc}")
            return
        if result.no_network:
            reason = result.missed[0].reason if result.missed else "unknown"
            unreadable.append(
                f"The quotes could not be checked from this machine (every fetch failed: {reason})."
            )
            return
    lines.append(
        f"Quotes: found {result.found}, marked by hand {result.marked}, missed {len(result.missed)}"
    )
    problems.extend(f"quote check: {p}" for p in result.problems)


# --- registry entry ------------------------------------------------------------


def check_registry_entry(advisor_id: str, root: Path, problems: List[str],
                         unreadable: List[str]) -> Optional[dict]:
    path = root / "advisors" / "registry.yaml"
    if not path.is_file():
        problems.append(f"{path} does not exist, so {advisor_id} has no registry entry.")
        return None
    try:
        entries = load_entries(path, "advisors")
    except RegistryError as exc:
        unreadable.append(f"The advisor registry can't be read: {exc}")
        return None
    matches = [e for e in entries if e.get("id") == advisor_id]
    if not matches:
        problems.append(f"{path} has no entry with id {advisor_id}.")
        return None
    if len(matches) > 1:
        problems.append(f"{path} has {len(matches)} entries with id {advisor_id}. It needs exactly one.")
    for field in REGISTRY_FIELDS:
        if check_framework.blank(matches[0].get(field)):
            problems.append(f"{path}: the entry for {advisor_id} has no {field}.")
    return matches[0]


def is_original_persona(entry: Optional[dict]) -> bool:
    """True when the registry entry marks an invented persona with original_persona: true."""
    if entry is None:
        return False
    value = entry.get("original_persona")
    return value is True or (isinstance(value, str) and value.strip().lower() == "true")


# --- prompt --------------------------------------------------------------------


def check_prompt(advisor_id: str, prompt_file: Path, entry: Optional[dict], voice: Optional[str],
                 problems: List[str]) -> None:
    text, why = read_text(prompt_file)
    if text is None:
        problems.append(f"The prompt file {prompt_file} can't be read: {why}")
        return

    for section in PROMPT_SECTIONS:
        if find_section(text, section, level=2) is None:
            problems.append(f"{prompt_file.name} has no '## {section}' section.")

    name = ""
    if entry is not None and isinstance(entry.get("name"), str):
        name = entry["name"].strip()
    first = next((ln for ln in text.splitlines() if ln.strip()), "")
    if name:
        if not first.startswith(f"You are {name}"):
            problems.append(f"{prompt_file.name}: the first line must start 'You are {name}, ...'.")
    elif not first.startswith("You are "):
        problems.append(f"{prompt_file.name}: the first line must start 'You are <Name>, ...'.")

    speak = find_section(text, "How You Speak", level=2)
    if speak is not None and voice is not None:
        haystack = check_quotes.normalize(voice)
        for match in PHRASE.finditer(speak):
            phrase = match.group(1) or match.group(2)
            needle = check_quotes.normalize(phrase).strip(" .,;:!?")
            if needle and needle not in haystack:
                problems.append(
                    f'{prompt_file.name}: "{phrase}" under How You Speak is not in the '
                    "research file's Voice section."
                )


# --- frameworks ----------------------------------------------------------------


def check_frameworks(advisor_id: str, root: Path, plugin_root: Path, lines: List[str],
                     problems: List[str]) -> None:
    registries = [root / "frameworks" / "registry.yaml"]
    if plugin_root.resolve() != root.resolve():
        registries.append(plugin_root / "frameworks" / "registry.yaml")
    for registry in registries:
        if not registry.is_file():
            continue
        try:
            entries = load_entries(registry, "frameworks")
        except RegistryError as exc:
            problems.append(f"The framework registry can't be read: {exc}")
            continue
        for entry in entries:
            if advisor_id not in [str(a) for a in as_list(entry.get("advisor"))]:
                continue
            fid = str(entry.get("id"))
            folder = registry.parent / fid
            lines.append(f"Framework {fid}:")
            if not folder.is_dir():
                problems.append(f"framework {fid}: the folder {folder} does not exist.")
                lines.append("  (no folder)")
                continue
            try:
                f_lines, f_problems = check_framework.check(folder, registry)
            except Exception as exc:
                problems.append(f"framework {fid}: the check failed: {exc}")
                continue
            lines.extend("  " + ln for ln in f_lines)
            problems.extend(f"framework {fid}: {p}" for p in f_problems)


# --- evals ---------------------------------------------------------------------


def check_scenario(root: Path, prompt_file: Path, advisor_id: str, problems: List[str]) -> None:
    trigger_map = root / "e2e" / "trigger-map.yaml"
    if not trigger_map.is_file():
        return
    try:
        entries = load_entries(trigger_map, "triggers")
    except RegistryError as exc:
        problems.append(f"The trigger map can't be read: {exc}")
        return
    try:
        rel = prompt_file.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        rel = f"advisors/prompts/{advisor_id}.md"
    found = [e for e in entries if rel in [check_framework.strip_dot_slash(str(p)) for p in as_list(e.get("paths"))]]
    if not found:
        problems.append(f"{trigger_map} has no entry whose paths include {rel}.")
        return
    scenarios = [str(s) for e in found for s in as_list(e.get("scenarios"))]
    if not scenarios:
        problems.append(f"{trigger_map}: the entry for {rel} names no scenario.")
    for scenario in scenarios:
        if not (root / "e2e" / scenario).is_file():
            problems.append(f"The eval scenario {scenario} named in the trigger map does not exist.")


# --- counts --------------------------------------------------------------------


def writing_to_plugin(root: Path) -> bool:
    try:
        data = json.loads((root / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and data.get("name") == "aligned"


def check_counts(root: Path, problems: List[str]) -> None:
    prompts = root / "advisors" / "prompts"
    advisors = len(list(prompts.glob("*.md"))) if prompts.is_dir() else 0
    fdir = root / "frameworks"
    frameworks = (
        len([d for d in fdir.iterdir() if d.is_dir() and (d / "prompt.md").is_file()])
        if fdir.is_dir() else 0
    )

    def read(rel: str) -> Optional[str]:
        text, why = read_text(root / rel)
        if text is None:
            problems.append(f"Counts: {rel} can't be read: {why}")
        return text

    def compare(rel: str, label: str, said: List[str], actual: int) -> None:
        if not said:
            problems.append(f"Counts: {rel} has no {label} count to compare.")
        for n in said:
            if int(n) != actual:
                problems.append(f"Counts: {rel} says {n} {label}. The folder has {actual}.")

    for rel in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
        text = read(rel)
        if text is None:
            continue
        m = re.search(r"(\d+) advisor personas, (\d+) frameworks", text)
        if not m:
            problems.append(f"Counts: {rel} has no '{{N}} advisor personas, {{M}} frameworks' description.")
            continue
        compare(rel, "advisors", [m.group(1)], advisors)
        compare(rel, "frameworks", [m.group(2)], frameworks)

    text = read("README.md")
    if text is not None:
        compare("README.md", "advisors", re.findall(
            r"(\d+) (?:expert personas|advisor personas|advisor prompts|expert advisors)\b", text), advisors)
        compare("README.md", "frameworks",
                re.findall(r"(\d+) structured (?:decision )?frameworks\b", text)
                + re.findall(r"advisor personas, (\d+) frameworks\b", text)
                + re.findall(r"(\d+) frameworks live in\b", text), frameworks)

    text = read("advisors/README.md")
    if text is not None:
        compare("advisors/README.md", "advisors", re.findall(r"(\d+) advisors\b", text)[:1], advisors)
    text = read("frameworks/README.md")
    if text is not None:
        compare("frameworks/README.md", "frameworks", re.findall(r"(\d+) frameworks\b", text)[:1], frameworks)


# --- the check -----------------------------------------------------------------


def run(advisor_id: str, root: Path, prompt_dir: Optional[Path], offline: bool,
        plugin_root: Optional[Path]) -> Tuple[List[str], List[str], List[str]]:
    """Return (lines, problems, unreadable). unreadable holds reasons the check could not run."""
    root = Path(root)
    prompt_dir = Path(prompt_dir) if prompt_dir is not None else root / "advisors" / "prompts"
    plugin_root = Path(plugin_root) if plugin_root is not None else PLUGIN_ROOT
    lines: List[str] = []
    problems: List[str] = []
    unreadable: List[str] = []

    # The entry is read first so an original persona can skip the research file, but its
    # problems are listed after the research file's, in the order the steps run.
    registry_problems: List[str] = []
    entry = check_registry_entry(advisor_id, root, registry_problems, unreadable)

    research = root / "docs" / "advisors" / "new_advisors" / f"v_{advisor_id}.md"
    display = f"docs/advisors/new_advisors/v_{advisor_id}.md"
    voice = None
    if is_original_persona(entry):
        # An invented persona has no real person to quote, so there is no research file or
        # quote check. Its prompt sections are still checked.
        lines.append("Original persona: no research file or quote check.")
    elif research.is_file():
        voice = check_research(research, display, lines, problems)
        check_quote_result(research, display, offline, lines, problems, unreadable)
    else:
        problems.append(f"The research file {display} is missing.")
    problems.extend(registry_problems)

    prompt_file = prompt_dir / f"{advisor_id}.md"
    if prompt_file.is_file():
        check_prompt(advisor_id, prompt_file, entry, voice, problems)
    else:
        problems.append(f"The prompt file {prompt_file} is missing.")

    check_frameworks(advisor_id, root, plugin_root, lines, problems)
    check_scenario(root, prompt_file, advisor_id, problems)
    if writing_to_plugin(root):
        check_counts(root, problems)
    return lines, problems, unreadable


def check(advisor_id: str, root: Path, prompt_dir: Optional[Path] = None, offline: bool = True,
          plugin_root: Optional[Path] = None) -> Tuple[List[str], List[str]]:
    """Return (lines, problems). Prints nothing and never exits. A reason the check could not
    run becomes a problem line."""
    try:
        lines, problems, unreadable = run(advisor_id, root, prompt_dir, offline, plugin_root)
    except Exception as exc:
        return [], [f"The advisor check failed: {exc}"]
    return lines, unreadable + problems


def parse_args(argv):
    """Return (advisor id, root, prompt dir, offline), or None for a usage error."""
    args = list(argv[1:])
    offline = False
    if "--offline" in args:
        offline = True
        args.remove("--offline")
    values = {}
    for flag in ("--root", "--prompt-dir"):
        if flag in args:
            i = args.index(flag)
            if i + 1 >= len(args):
                return None
            values[flag] = Path(args[i + 1])
            del args[i:i + 2]
    if len(args) != 1 or args[0].startswith("--"):
        return None
    return args[0], values.get("--root", Path(".")), values.get("--prompt-dir"), offline


def main(argv) -> int:
    parsed = parse_args(argv)
    if parsed is None:
        print("Usage: python3 check_advisor.py <advisor-id> [--root DIR] [--prompt-dir DIR] [--offline]")
        return 2
    advisor_id, root, prompt_dir, offline = parsed
    if not root.is_dir():
        print(f"{root} is not a folder.")
        return 2

    try:
        lines, problems, unreadable = run(advisor_id, root, prompt_dir, offline, None)
    except Exception as exc:
        lines, problems, unreadable = [], [], [f"The advisor check failed: {exc}"]
    all_problems = unreadable + problems
    print(f"Advisor: {advisor_id}")
    for line in lines:
        print(line)
    if not all_problems:
        print("Problems: none")
        return 0
    print(f"Problems: {len(all_problems)}")
    for problem in all_problems:
        print(f"  - {problem}")
    return 2 if unreadable else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
