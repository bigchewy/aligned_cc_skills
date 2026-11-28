#!/usr/bin/env python3
"""Look for each quote on the page it cites.

Usage: python3 check_quotes.py <file>

Quote line format:  - "the quoted words" — https://example.com/page
Hand marks go in <name>.quote-marks.md beside the file:  - "the quoted words": what the agent read
Exit codes: 0 no problems, 1 problems, 2 could not check (no network).
"""
from __future__ import annotations

import hashlib
import html
import json
import re
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable, List, Optional, Set

sys.path.insert(0, str(Path(__file__).resolve().parent))
from state_dir import state_dir as default_state_dir  # noqa: E402

TIMEOUT = 15
MAX_BYTES = 2 * 1024 * 1024
USER_AGENT = "aligned-check-quotes/1.0"

QUOTE_RE = re.compile(r'^\s*-\s*"(.+?)"\s*[—-]+\s*(\S+)\s*$')
BARE_QUOTE_RE = re.compile(r'^\s*-\s*"(.+)"\s*$')
MARK_RE = re.compile(r'^\s*-\s*"(.+?)"\s*:\s*(.+?)\s*$')


class FetchError(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass
class Quote:
    line_no: int
    words: str
    url: Optional[str]


@dataclass
class Miss:
    line_no: int
    words: str
    url: str
    reason: str


@dataclass
class QuoteResult:
    found: int = 0
    marked: int = 0
    missed: List[Miss] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)
    no_network: bool = False


def parse_quotes(text: str) -> List[Quote]:
    quotes = []
    for i, line in enumerate(text.lstrip("﻿").splitlines(), start=1):
        m = QUOTE_RE.match(line)
        if m:
            quotes.append(Quote(i, m.group(1), m.group(2)))
            continue
        m = BARE_QUOTE_RE.match(line)
        if m:
            quotes.append(Quote(i, m.group(1), None))
    return quotes


_TAG_RE = re.compile(r"<[^>]*>")
_SCRIPT_RE = re.compile(r"<(script|style)\b.*?</\1\s*>", re.I | re.S)
_TRANS = str.maketrans({
    "‘": "'", "’": "'", "‚": "'", "‛": "'",
    "“": '"', "”": '"', "„": '"',
    "–": "-", "—": "-", "‐": "-", "‑": "-", "‒": "-", "−": "-",
    " ": " ",
})


def normalize(text: str) -> str:
    text = html.unescape(text)
    text = text.translate(_TRANS)
    return " ".join(text.lower().split())


def normalize_page(raw: str) -> str:
    raw = _SCRIPT_RE.sub(" ", raw)
    raw = _TAG_RE.sub(" ", raw)
    return normalize(raw)


def quote_on_page(words: str, page: str) -> bool:
    parts = [normalize(p) for p in re.split(r"\.\.\.|…", words)]
    parts = [p for p in parts if p]
    if not parts:
        return False
    pos = 0
    for part in parts:
        idx = page.find(part, pos)
        if idx < 0:
            return False
        pos = idx + len(part)
    return True


def load_marks(marks_path: Path) -> Set[str]:
    try:
        text = Path(marks_path).read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return set()
    marks = set()
    for line in text.splitlines():
        m = MARK_RE.match(line)
        if m:
            marks.add(normalize(m.group(1)))
    return marks


def marks_path_for(path: Path) -> Path:
    path = Path(path)
    return path.with_name(path.stem + ".quote-marks.md")


def result_path(path: Path, state_dir: Path) -> Path:
    path = Path(path)
    h = hashlib.sha256()
    h.update(path.read_bytes())
    mp = marks_path_for(path)
    h.update(mp.read_bytes() if mp.exists() else b"")
    return Path(state_dir) / "quote-checks" / (h.hexdigest() + ".json")


def fetch_url(url: str) -> str:
    scheme = urllib.parse.urlsplit(url).scheme.lower()
    if scheme not in ("http", "https"):
        raise FetchError("only http and https URLs can be checked")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            data = resp.read(MAX_BYTES)
            charset = resp.headers.get_content_charset() or "utf-8"
    except urllib.error.HTTPError as e:
        raise FetchError(str(e.code))
    except (socket.timeout, TimeoutError):
        raise FetchError("timeout")
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise FetchError("timeout")
        raise FetchError("network error: %s" % e.reason)
    except Exception as e:  # noqa: BLE001
        raise FetchError("error: %s" % e)
    try:
        return data.decode(charset, errors="replace")
    except LookupError:
        return data.decode("utf-8", errors="replace")


def _cache_key(url: str) -> str:
    u, _ = urllib.parse.urldefrag(url)
    return u[:-1] if u.endswith("/") and urllib.parse.urlsplit(u).path != "/" else u


def check_file(path: Path, fetch: Callable[[str], str] = fetch_url,
               state_dir: Optional[Path] = None) -> QuoteResult:
    path = Path(path)
    sdir = Path(state_dir) if state_dir is not None else default_state_dir()
    quotes = parse_quotes(path.read_bytes().decode("utf-8-sig", errors="replace"))
    marks = load_marks(marks_path_for(path))
    result = QuoteResult()
    cache: dict = {}
    fetch_failures: List[str] = []
    fetch_count = 0

    for q in quotes:
        if q.url is None:
            result.problems.append('line %d: quote has no URL: "%s"' % (q.line_no, q.words))
            continue
        scheme = urllib.parse.urlsplit(q.url).scheme.lower()
        if scheme not in ("http", "https"):
            result.problems.append(
                "line %d: %s is not checkable, only http and https URLs are allowed" % (q.line_no, q.url))
            continue
        key = _cache_key(q.url)
        if key not in cache:
            fetch_count += 1
            try:
                cache[key] = normalize_page(fetch(key))
            except FetchError as e:
                cache[key] = e
                fetch_failures.append(e.reason)
        page = cache[key]
        if isinstance(page, FetchError):
            reason = page.reason
        elif quote_on_page(q.words, page):
            result.found += 1
            continue
        else:
            reason = "not on page"
        result.missed.append(Miss(q.line_no, q.words, q.url, reason))
        if normalize(q.words) in marks:
            result.marked += 1
        else:
            result.problems.append(
                'line %d: quote not found at %s (%s): "%s"' % (q.line_no, q.url, reason, q.words))

    if fetch_count and len(fetch_failures) == fetch_count and len(set(fetch_failures)) == 1:
        reason = fetch_failures[0]
        if not reason.isdigit():
            result.no_network = True

    out = result_path(path, sdir)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(asdict(result), indent=2), encoding="utf-8")
    return result


def read_result(path: Path, state_dir: Path) -> Optional[QuoteResult]:
    try:
        data = json.loads(result_path(path, state_dir).read_text(encoding="utf-8"))
        return QuoteResult(
            found=data["found"], marked=data["marked"],
            missed=[Miss(**m) for m in data["missed"]],
            problems=list(data["problems"]), no_network=bool(data["no_network"]),
        )
    except (FileNotFoundError, KeyError, TypeError, ValueError):
        return None


def main(argv: List[str]) -> int:
    if len(argv) != 2:
        print("usage: check_quotes.py <file>")
        return 2
    path = Path(argv[1])
    if not path.is_file():
        print("Could not read %s" % path)
        return 2
    r = check_file(path)
    if r.no_network:
        reason = r.missed[0].reason if r.missed else "unknown"
        print("The quotes could not be checked from this machine (every fetch failed: %s)." % reason)
        return 2
    print("Found: %d" % r.found)
    print("Marked by hand: %d" % r.marked)
    print("Missed: %d" % len(r.missed))
    for m in r.missed:
        print("  line %d: %s (%s)" % (m.line_no, m.url, m.reason))
    if r.problems:
        print("Problems: %d" % len(r.problems))
        for p in r.problems:
            print("  - %s" % p)
        return 1
    print("Problems: none")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
