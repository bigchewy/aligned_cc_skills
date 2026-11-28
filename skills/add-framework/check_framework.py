#!/usr/bin/env python3
"""Count what add-framework Steps 1, 3 and 4 ask for in one framework folder.

Usage: python3 check_framework.py <framework-folder> [--registry <path>]

Prints the number of examples for every phase, then a list of problems. Also
checks that sources.md has content, that the registry (frameworks/registry.yaml
beside the folder, or --registry) has one complete entry for the framework, and,
when e2e/trigger-map.yaml exists, that it maps the prompt to scenarios that exist.
Exits 0 when there are no problems, 1 when there are any, 2 when it could not
check (usage errors). It reads files and changes nothing.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "_shared"))
from registry_yaml import RegistryError, load_entries  # noqa: E402

REGISTRY_FIELDS = ["id", "name", "advisor", "purpose", "domains", "use_when"]
FILES = ["prompt.md", "examples.md", "anti-examples.md", "sources.md"]
MIN_EXAMPLES = 2
MIN_ANTI_EXAMPLES = 3

PHASE = re.compile(r"^(#{1,4})[ \t]*(?:PHASE|Phase|STEP|Step)[ \t]*(\d+)\b", re.M)
HEADING = re.compile(r"^(#{1,6})[ \t]+\S.*$", re.M)


def sections(text, pattern):
    """Yield (match, body) for each heading the pattern finds, body running to the next one."""
    marks = list(pattern.finditer(text))
    for i, mark in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        yield mark, text[mark.end():end]


def count_examples(text):
    """Return {phase number: [body of each example]} for an examples.md."""
    found = {}
    for mark, body in sections(text, PHASE):
        deeper = len(mark.group(1)) + 1
        example = re.compile(rf"^#{{{deeper}}}[ \t]+\S.*$", re.M)
        bodies = [b for _, b in sections(body, example)]
        found.setdefault(int(mark.group(2)), []).extend(bodies)
    return found


def count_anti_examples(text):
    """A failure mode is a headed section that shows both a wrong and a right response."""
    total = 0
    for mark, body in sections(text, HEADING):
        if len(mark.group(1)) == 1:
            continue
        lower = body.lower()
        if "wrong" in lower and "right" in lower:
            total += 1
    return total


def check(folder, registry=None):
    """Return (lines, problems). Prints nothing and never exits."""
    folder = Path(folder)
    lines, problems = [], []

    missing = [name for name in FILES if not (folder / name).is_file()]
    for name in missing:
        problems.append(f"{name} is missing.")

    phases = []
    if "prompt.md" not in missing:
        prompt = (folder / "prompt.md").read_text(encoding="utf-8")
        phases = sorted({int(m.group(2)) for m in PHASE.finditer(prompt)})
        if not phases:
            problems.append(
                "prompt.md has no phase headings of the form '### PHASE 1: Name', "
                "so the examples can't be counted."
            )

    if phases and "examples.md" not in missing:
        found = count_examples((folder / "examples.md").read_text(encoding="utf-8"))
        lines.append("Examples per phase:")
        for number in phases:
            bodies = found.get(number, [])
            lines.append(f"  PHASE {number}: {len(bodies)}")
            if len(bodies) < MIN_EXAMPLES:
                noun = "example" if len(bodies) == 1 else "examples"
                problems.append(
                    f"examples.md: PHASE {number} has {len(bodies)} {noun}. "
                    f"Every phase needs at least {MIN_EXAMPLES}."
                )
            bare = sum(1 for b in bodies if not re.search(r"^>[ \t]*\S", b, re.M))
            if bare:
                problems.append(
                    f"examples.md: PHASE {number} has {bare} example(s) with no note "
                    "saying why the response works (a line starting with '>')."
                )

    if "anti-examples.md" not in missing:
        total = count_anti_examples((folder / "anti-examples.md").read_text(encoding="utf-8"))
        lines.append(f"Anti-examples: {total}")
        if total < MIN_ANTI_EXAMPLES:
            problems.append(
                f"anti-examples.md has {total} failure modes with a wrong and a right "
                f"response. It needs at least {MIN_ANTI_EXAMPLES}."
            )

    problems.extend(check_sources(folder))
    problems.extend(check_registry(folder, registry))
    problems.extend(check_scenario(folder))

    return lines, problems


def check_sources(folder):
    path = folder / "sources.md"
    if path.is_file() and not path.read_text(encoding="utf-8").strip():
        return ["sources.md is empty."]
    return []


def blank(value):
    return value is None or (isinstance(value, (str, list, dict)) and not value) or (
        isinstance(value, str) and not value.strip()
    )


def check_registry(folder, registry):
    path = Path(registry) if registry is not None else folder.parent / "registry.yaml"
    try:
        entries = load_entries(path, "frameworks")
    except RegistryError as exc:
        return [f"The framework registry can't be read: {exc}"]
    matches = [e for e in entries if e.get("id") == folder.name]
    if not matches:
        return [f"{path} has no entry with id {folder.name}."]
    if len(matches) > 1:
        return [f"{path} has {len(matches)} entries with id {folder.name}. It needs exactly one."]
    return [
        f"{path}: the entry for {folder.name} has no {field}."
        for field in REGISTRY_FIELDS
        if blank(matches[0].get(field))
    ]


def as_list(value):
    if isinstance(value, str):
        return [value]
    return value if isinstance(value, list) else []


def strip_dot_slash(path):
    """Drop one leading './' (not every '.' and '/' character)."""
    return path[2:] if path.startswith("./") else path


def check_scenario(folder):
    root = folder.parent.parent
    trigger_map = root / "e2e" / "trigger-map.yaml"
    if not trigger_map.is_file():
        return []
    try:
        entries = load_entries(trigger_map, "triggers")
    except RegistryError as exc:
        return [f"The trigger map can't be read: {exc}"]
    prompt = f"frameworks/{folder.name}/prompt.md"
    found = [e for e in entries if prompt in [strip_dot_slash(str(p)) for p in as_list(e.get("paths"))]]
    if not found:
        return [f"{trigger_map} has no entry whose paths include {prompt}."]
    problems = []
    scenarios = [str(s) for e in found for s in as_list(e.get("scenarios"))]
    if not scenarios:
        problems.append(f"{trigger_map}: the entry for {prompt} names no scenario.")
    for scenario in scenarios:
        if not (root / "e2e" / scenario).is_file():
            problems.append(f"The eval scenario {scenario} named in the trigger map does not exist.")
    return problems


def parse_args(argv):
    """Return (folder, registry), or None for a usage error."""
    args = list(argv[1:])
    registry = None
    if "--registry" in args:
        i = args.index("--registry")
        if i + 1 >= len(args):
            return None
        registry = Path(args[i + 1])
        del args[i:i + 2]
    if len(args) != 1 or args[0].startswith("--"):
        return None
    return Path(args[0]), registry


def main(argv):
    parsed = parse_args(argv)
    if parsed is None:
        print("Usage: python3 check_framework.py <framework-folder> [--registry <path>]")
        return 2
    folder, registry = parsed
    if not folder.is_dir():
        print(f"{folder} is not a folder.")
        return 2

    lines, problems = check(folder, registry)
    print(f"Framework: {folder.name}")
    for line in lines:
        print(line)
    if not problems:
        print("Problems: none")
        return 0
    print(f"Problems: {len(problems)}")
    for problem in problems:
        print(f"  - {problem}")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
