#!/usr/bin/env python3
"""Run the framework and advisor check scripts over everything that exists.

Author-only. Usage: python3 scripts/scan_checks.py [--root DIR]

--root defaults to the repo this script lives in. The advisor checks run offline, so
they read the saved quote results and fetch nothing. Prints a totals line, then one
line per advisor or framework with problems, as "<kind> <id>: <label>, <label>".
Research files with no registry entry are listed too. It reports and always exits 0.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

HERE = Path(__file__).resolve()
SKILLS = HERE.parents[1] / "skills"
for sub in ("_shared", "add-framework", "add-advisor"):
    sys.path.insert(0, str(SKILLS / sub))

import check_advisor  # noqa: E402
import check_framework  # noqa: E402
from registry_yaml import RegistryError, load_entries  # noqa: E402

REGISTRY_FIELDS = set(check_advisor.REGISTRY_FIELDS) | set(check_framework.REGISTRY_FIELDS)

SHORT_PHASE = re.compile(r"PHASE (\d+) has \d+ examples?\.")
MISSING_FIELD = re.compile(r"the entry for .+ has no (\w+)\.")


def label_for(problem: str, root: Path) -> str:
    """Turn one problem into a short label. Unmatched problems keep their text."""
    text = problem.replace(str(root) + "/", "")
    lower = text.lower()
    if "research file" in lower and ("missing" in lower or "can't be read" in lower):
        return "no research file"
    if "quote lines in the form" in lower:
        return "old quote format"
    if "scenario" in lower or "trigger-map" in lower:
        return "no eval scenario"
    short = SHORT_PHASE.search(text)
    if short:
        return f"short phase in PHASE {short.group(1)}"
    missing = MISSING_FIELD.search(text)
    if missing and missing.group(1) in REGISTRY_FIELDS:
        return f"missing registry field: {missing.group(1)}"
    if re.search(r"PHASE \d+ has \d+ example\(s\) with no note", text):
        return "example without a why note"
    if "failure modes with a wrong and a right" in lower:
        return "too few anti-examples"
    if "under how you speak is not in" in lower:
        return "How You Speak phrase not in the research Voice section"
    if lower.startswith("no quote check result"):
        return "no quote check result"
    file_missing = re.match(r"([\w.-]+\.md) is missing\.$", text)
    if file_missing:
        return f"no {file_missing.group(1)}"
    section = re.search(r"has no '(?:## )?([^']+)' section", text)
    if section:
        return f"missing section: {section.group(1)}"
    return text


def labels_for(problems: List[str], root: Path) -> List[str]:
    seen: List[str] = []
    for problem in problems:
        label = label_for(problem, root)
        if label not in seen:
            seen.append(label)
    return seen


def registry_ids(path: Path, key: str, notes: List[Tuple[str, str, str]]) -> List[str]:
    if not path.is_file():
        return []
    try:
        entries = load_entries(path, key)
    except RegistryError as exc:
        notes.append((key[:-1], "registry", f"the registry can't be read: {exc}"))
        return []
    return [str(e["id"]) for e in entries if e.get("id")]


def scan(root: Path) -> Tuple[str, List[str]]:
    """Return (totals line, result lines)."""
    root = Path(root)
    # (kind, id, text) for every line that will be printed.
    found: List[Tuple[str, str, str]] = []

    # Frameworks.
    fdir = root / "frameworks"
    fregistry = fdir / "registry.yaml"
    framework_ids = set(registry_ids(fregistry, "frameworks", found))
    if fdir.is_dir():
        framework_ids |= {d.name for d in fdir.iterdir()
                          if d.is_dir() and not d.name.startswith((".", "_"))}
    bad_frameworks = 0
    for fid in sorted(framework_ids):
        try:
            _, problems = check_framework.check(fdir / fid, fregistry if fregistry.is_file() else None)
        except Exception as exc:
            problems = [f"the check failed: {exc}"]
        if problems:
            bad_frameworks += 1
            found.append(("framework", fid, ", ".join(labels_for(problems, root))))

    # Advisors.
    entry_ids = registry_ids(root / "advisors" / "registry.yaml", "advisors", found)
    advisor_ids = set(entry_ids)
    pdir = root / "advisors" / "prompts"
    if pdir.is_dir():
        advisor_ids |= {p.stem for p in pdir.glob("*.md")}
    bad_advisors = 0
    counts: List[str] = []
    for aid in sorted(advisor_ids):
        try:
            _, problems = check_advisor.check(aid, root, None, True, root)
        except Exception as exc:
            problems = [f"the check failed: {exc}"]
        # Framework problems are listed once, under the framework. The plugin counts
        # are the same for every advisor, so they are listed once too.
        own = [p for p in problems if not p.startswith("framework ")]
        for p in own:
            if p.startswith("Counts:") and p not in counts:
                counts.append(p)
        own = [p for p in own if not p.startswith("Counts:")]
        if own:
            bad_advisors += 1
            found.append(("advisor", aid, ", ".join(labels_for(own, root))))
    for p in counts:
        found.append(("counts", "plugin", p.replace(str(root) + "/", "")))

    # Research files with no registry entry.
    orphans = 0
    rdir = root / "docs" / "advisors" / "new_advisors"
    if rdir.is_dir():
        for path in sorted(rdir.glob("v_*.md")):
            if path.name.endswith(".quote-marks.md"):
                continue
            if path.stem[2:] not in entry_ids:
                orphans += 1
                found.append(("research file", path.name, "no registry entry"))

    totals = (
        f"Frameworks checked: {len(framework_ids)}, with problems: {bad_frameworks}. "
        f"Advisors checked: {len(advisor_ids)}, with problems: {bad_advisors}. "
        f"Orphan research files: {orphans}."
    )
    lines = [f"{kind} {ident}: {text}" for kind, ident, text in sorted(found)]
    return totals, lines


def parse_root(argv: List[str]) -> Optional[Path]:
    args = argv[1:]
    if "--root" in args:
        i = args.index("--root")
        if i + 1 < len(args):
            return Path(args[i + 1])
        return None
    return HERE.parents[1]


def main(argv: List[str]) -> int:
    root = parse_root(argv)
    if root is None:
        print("Usage: python3 scripts/scan_checks.py [--root DIR]")
        return 0
    totals, lines = scan(root)
    print(totals)
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
