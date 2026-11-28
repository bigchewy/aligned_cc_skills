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
import ipaddress
import json
import re
import socket
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable, List, Optional, Set

sys.path.insert(0, str(Path(__file__).resolve().parent))
from state_dir import state_dir as default_state_dir  # noqa: E402

TIMEOUT = 15
MAX_BYTES = 2 * 1024 * 1024
USER_AGENT = "aligned-check-quotes/1.0"
# Quote URLs come from web research and can be planted. Tests that serve pages from
# 127.0.0.1 patch this to True. Nothing else should.
ALLOW_PRIVATE_HOSTS = False

QUOTE_RE = re.compile(r'^\s*-\s*"(.+?)"\s*[—-]+\s*(\S+)\s*$')
BARE_QUOTE_RE = re.compile(r'^\s*-\s*"(.+)"\s*$')
MARK_RE = re.compile(r'^\s*-\s*"(.+?)"\s*:\s*(.+?)\s*$')


class FetchError(Exception):
    def __init__(self, reason: str, connection: bool = False):
        super().__init__(reason)
        self.reason = reason
        # True for connection-level failures: DNS, refused, unreachable, proxy.
        self.connection = connection


class ResultNotSaved(Exception):
    """The check ran but its result file could not be written."""

    def __init__(self, path: Path, error: OSError):
        super().__init__("the result could not be saved to %s: %s" % (path, error))
        self.path = path
        self.error = error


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


_TRANS = str.maketrans({
    "‘": "'", "’": "'", "‚": "'", "‛": "'",
    "“": '"', "”": '"', "„": '"',
    "–": "-", "—": "-", "‐": "-", "‑": "-", "‒": "-", "−": "-",
    " ": " ",
})


def normalize(text: str, unescape: bool = True) -> str:
    if unescape:
        text = html.unescape(text)
    text = text.translate(_TRANS)
    return " ".join(text.lower().split())


class _TextCollector(HTMLParser):
    """Collects page text in linear time. Script and style text is skipped, and every tag is a word break."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.chunks: List[str] = []
        self._skip: Optional[str] = None

    def handle_starttag(self, tag, attrs):
        self.chunks.append(" ")
        if tag in ("script", "style"):
            self._skip = tag

    def handle_startendtag(self, tag, attrs):
        self.chunks.append(" ")

    def handle_endtag(self, tag):
        self.chunks.append(" ")
        if tag == self._skip:
            self._skip = None

    def handle_comment(self, data):
        self.chunks.append(" ")

    def handle_data(self, data):
        if self._skip is None:
            self.chunks.append(data)


def normalize_page(raw: str) -> str:
    parser = _TextCollector()
    try:
        parser.feed(raw)
        parser.close()
    except Exception:  # noqa: BLE001  (malformed markup: keep the text gathered so far)
        pass
    return normalize("".join(parser.chunks), unescape=False)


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


_NAT64_A = ipaddress.ip_network("64:ff9b::/96")
_NAT64_LOCAL = ipaddress.ip_network("64:ff9b:1::/48")


def _refuse_private_host(url: str) -> None:
    """Raise FetchError when the URL's host resolves to a non-public address."""
    if ALLOW_PRIVATE_HOSTS:
        return
    try:
        parts = urllib.parse.urlsplit(url)
        host, port = parts.hostname, parts.port
    except ValueError:
        raise FetchError("bad URL")
    if not host:
        raise FetchError("refused: no host")
    try:
        infos = socket.getaddrinfo(host, port or (443 if parts.scheme == "https" else 80),
                                   type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        raise FetchError("network error: %s" % e, connection=True)
    for info in infos:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        to_check = [ip]  # the raw address is always checked
        if isinstance(ip, ipaddress.IPv6Address):
            if ip in _NAT64_LOCAL:
                # Local-use NAT64 (RFC 8215): the IPv4 is not always in the low 32 bits.
                raise FetchError("refused: private address")
            # An IPv6 address can wrap an IPv4 one. Check the IPv4 inside too.
            if ip.ipv4_mapped is not None:
                to_check.append(ip.ipv4_mapped)
            elif ip.sixtofour is not None:
                to_check.append(ip.sixtofour)
            elif ip.teredo is not None:
                to_check.extend(ip.teredo)  # (server, client)
            elif ip in _NAT64_A or 2 <= int(ip) < 2 ** 32:
                # NAT64 (64:ff9b::/96) and IPv4-compatible (::/96, not :: or ::1): the low
                # 32 bits are an IPv4 address. The raw address of these ranges is marked
                # reserved by Python, so only the IPv4 inside is checked.
                to_check = [ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)]
        # Allow only global addresses, and also refuse every special class by name:
        # on Python 3.9 IPv4 multicast reports is_global true.
        for a in to_check:
            if (not a.is_global or a.is_loopback or a.is_private or a.is_link_local
                    or a.is_multicast or a.is_reserved or a.is_unspecified
                    or getattr(a, "is_site_local", False)):
                raise FetchError("refused: private address")


class _SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urljoin(req.full_url, newurl)
        if urllib.parse.urlsplit(target).scheme.lower() not in ("http", "https"):
            raise FetchError("refused: redirect to a scheme other than http or https")
        _refuse_private_host(target)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_url(url: str) -> str:
    scheme = urllib.parse.urlsplit(url).scheme.lower()
    if scheme not in ("http", "https"):
        raise FetchError("only http and https URLs can be checked")
    _refuse_private_host(url)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    opener = urllib.request.build_opener(_SafeRedirect)
    try:
        with opener.open(req, timeout=TIMEOUT) as resp:
            data = resp.read(MAX_BYTES)
            charset = resp.headers.get_content_charset() or "utf-8"
    except FetchError:
        raise
    except urllib.error.HTTPError as e:
        raise FetchError(str(e.code))
    except (socket.timeout, TimeoutError):
        raise FetchError("timeout")
    except urllib.error.URLError as e:
        if isinstance(e.reason, (socket.timeout, TimeoutError)):
            raise FetchError("timeout")
        if isinstance(e.reason, OSError) and not isinstance(e.reason, ssl.SSLError):
            raise FetchError("network error: %s" % e.reason, connection=True)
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
        try:
            parts = urllib.parse.urlsplit(q.url)
            parts.port  # raises ValueError on a port out of range
        except ValueError:
            parts = None
        if parts is None:
            reason = "bad URL"
            result.missed.append(Miss(q.line_no, q.words, q.url, reason))
            if normalize(q.words) in marks:
                result.marked += 1
            else:
                result.problems.append(
                    'line %d: quote not found at %s (%s): "%s"' % (q.line_no, q.url, reason, q.words))
            continue
        scheme = parts.scheme.lower()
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
                if e.connection:
                    fetch_failures.append(urllib.parse.urlsplit(key).hostname or key)
                else:
                    fetch_failures.append(None)  # a non-connection failure: never "no network"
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

    # No network: every fetch failed at the connection level, on at least 2 distinct hosts.
    # A timeout, an HTTP error or a refused address never counts.
    if fetch_count and len(fetch_failures) == fetch_count and None not in fetch_failures \
            and len(set(fetch_failures)) >= 2:
        result.no_network = True
    if result.no_network:
        return result  # not saved: a later read_result must not treat this failure as a real result

    out = result_path(path, sdir)
    try:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(asdict(result), indent=2), encoding="utf-8")
    except OSError as e:
        raise ResultNotSaved(out, e)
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
        print("Problems: 1")
        print("  - wrong arguments")
        return 2
    path = Path(argv[1])
    if not path.is_file():
        print("Could not read %s" % path)
        print("Problems: 1")
        print("  - could not read the file")
        return 2
    try:
        r = check_file(path, fetch=fetch_url)  # fetch_url is looked up now, so tests can patch it
    except ResultNotSaved as e:
        print("The quotes were checked, but the result could not be saved.")
        print("Problems: 1")
        print("  - %s" % e)
        return 2
    if r.no_network:
        reason = r.missed[0].reason if r.missed else "unknown"
        print("The quotes could not be checked from this machine (every fetch failed: %s)." % reason)
        print("Problems: 1")
        print("  - the quotes could not be checked from this machine")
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
