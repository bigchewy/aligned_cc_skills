"""Read the plugin's advisor and framework registries.

Uses PyYAML when it can be imported. Otherwise falls back to a small reader
for the YAML shapes the registries use: block mappings, block lists, nested
lists of mappings, plain / single-quoted / double-quoted scalars (including
ones folded across lines), block scalars (| and >), and one-line flow lists.

Set ALIGNED_NO_PYYAML=1 to force the fallback reader.

Standard library only. Runs on Python 3.9.
"""
from __future__ import annotations

import os
import re
from pathlib import Path


class RegistryError(Exception):
    """The registry file is missing or cannot be parsed."""


def using_pyyaml() -> bool:
    """True when load_entries will use PyYAML."""
    return _import_yaml() is not None


def _import_yaml():
    if os.environ.get("ALIGNED_NO_PYYAML") == "1":
        return None
    try:
        import yaml  # type: ignore
    except Exception:
        return None
    return yaml


def load_entries(path: Path, key: str) -> list:
    """Return the list under `key` ('advisors' or 'frameworks') in the registry at `path`."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise RegistryError("cannot read %s: %s" % (path, exc))
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    yaml = _import_yaml()
    try:
        if yaml is not None:
            data = yaml.safe_load(text)
        else:
            data = _Parser(text).parse_document()
    except RegistryError:
        raise
    except Exception as exc:
        raise RegistryError("cannot parse %s: %s" % (path, exc))

    if not isinstance(data, dict) or key not in data:
        raise RegistryError("%s has no top-level '%s' list" % (path, key))
    entries = data[key]
    if entries is None:
        return []
    if not isinstance(entries, list) or not all(isinstance(e, dict) for e in entries):
        raise RegistryError("'%s' in %s is not a list of mappings" % (key, path))
    return entries


# ---------------------------------------------------------------------------
# Fallback reader
# ---------------------------------------------------------------------------

_QUOTED_KEY = re.compile(r"""^("(?:[^"\\]|\\.)*"|'(?:[^']|'')*')\s*:(?:\s+(.*)|)$""")
_PLAIN_KEY = re.compile(r"""^([^'"\[\]{}#\s,&*!|>%@`-][^:]*?|-[^\s:][^:]*?)\s*:(?:\s+(.*)|)$""")
_INT = re.compile(r"^[-+]?[0-9]+$")
_FLOAT = re.compile(r"^[-+]?(\.[0-9]+|[0-9]+(\.[0-9]*)?)([eE][-+]?[0-9]+)?$")
_ESCAPES = {
    "0": "\0", "a": "\a", "b": "\b", "t": "\t", "\t": "\t", "n": "\n", "v": "\v",
    "f": "\f", "r": "\r", "e": "\x1b", " ": " ", '"': '"', "/": "/", "\\": "\\",
    "N": "\x85", "_": "\xa0", "L": " ", "P": " ",
}


class _Parser:
    def __init__(self, text: str) -> None:
        self.lines = text.split("\n")
        self.i = 0

    # -- helpers ----------------------------------------------------------

    @staticmethod
    def _indent(line: str) -> int:
        return len(line) - len(line.lstrip(" "))

    def _skip_blank(self) -> None:
        while self.i < len(self.lines):
            s = self.lines[self.i].strip()
            if s == "" or s.startswith("#") or s in ("---",):
                self.i += 1
            else:
                break

    def _peek(self):
        """Return (indent, stripped) of the next structural line, or None."""
        self._skip_blank()
        if self.i >= len(self.lines):
            return None
        line = self.lines[self.i]
        if "\t" in line[: self._indent(line) + 1]:
            raise RegistryError("tab indentation on line %d" % (self.i + 1))
        return self._indent(line), line.strip()

    @staticmethod
    def _is_seq(stripped: str) -> bool:
        return stripped == "-" or stripped.startswith("- ")

    @staticmethod
    def _match_key(stripped: str):
        m = _QUOTED_KEY.match(stripped)
        if m:
            k = _Parser._quoted(m.group(1))
            return k, (m.group(2) or "")
        m = _PLAIN_KEY.match(stripped)
        if m:
            return m.group(1).strip(), (m.group(2) or "")
        return None

    # -- structure --------------------------------------------------------

    def parse_document(self):
        p = self._peek()
        if p is None:
            return None
        indent, stripped = p
        if self._is_seq(stripped):
            return self._parse_seq(indent)
        if self._match_key(stripped) is None:
            raise RegistryError("top level is not a mapping or list")
        return self._parse_map(indent)

    def _parse_block(self, indent: int):
        stripped = self.lines[self.i].strip()
        if self._is_seq(stripped):
            return self._parse_seq(indent)
        if self._match_key(stripped) is None:
            raise RegistryError("unexpected text on line %d" % (self.i + 1))
        return self._parse_map(indent)

    def _parse_map(self, indent: int) -> dict:
        result: dict = {}
        while True:
            p = self._peek()
            if p is None or p[0] != indent or self._is_seq(p[1]):
                if p is not None and p[0] > indent:
                    raise RegistryError("bad indentation on line %d" % (self.i + 1))
                return result
            km = self._match_key(p[1])
            if km is None:
                raise RegistryError("expected 'key: value' on line %d" % (self.i + 1))
            key, value = km
            value = value.strip()
            if value == "" or value.startswith("#"):
                self.i += 1
                nxt = self._peek()
                if nxt is not None and nxt[0] > indent:
                    result[key] = self._parse_block(nxt[0])
                elif nxt is not None and nxt[0] == indent and self._is_seq(nxt[1]):
                    result[key] = self._parse_seq(indent)
                else:
                    result[key] = None
            else:
                result[key] = self._parse_value(value, indent)

    def _parse_seq(self, indent: int) -> list:
        result: list = []
        while True:
            p = self._peek()
            if p is None or p[0] != indent or not self._is_seq(p[1]):
                if p is not None and p[0] > indent:
                    raise RegistryError("bad indentation on line %d" % (self.i + 1))
                return result
            stripped = p[1]
            rest = stripped[1:].lstrip(" ")
            if rest == "" or rest.startswith("#"):
                self.i += 1
                nxt = self._peek()
                if nxt is not None and nxt[0] > indent:
                    result.append(self._parse_block(nxt[0]))
                else:
                    result.append(None)
                continue
            item_indent = indent + (len(stripped) - len(rest))
            if self._is_seq(rest) or self._match_key(rest) is not None:
                self.lines[self.i] = " " * item_indent + rest
                result.append(self._parse_block(item_indent))
            else:
                result.append(self._parse_value(rest, indent))

    # -- scalars ----------------------------------------------------------

    def _parse_value(self, text: str, parent_indent: int):
        """Parse the value starting with `text` on the current line; advance past it."""
        c = text[0]
        if c in "'\"":
            return self._parse_quoted(text)
        if c in "|>":
            return self._parse_block_scalar(text, parent_indent)
        if c == "[":
            return self._parse_flow_seq(text)
        if c == "{":
            return self._parse_flow_map(text)
        return self._parse_plain(text, parent_indent)

    def _parse_quoted(self, text: str):
        quote = text[0]
        buf = text
        while True:
            end = self._find_close(buf, quote)
            if end >= 0:
                break
            self.i += 1
            if self.i >= len(self.lines):
                raise RegistryError("unterminated quoted string")
            buf += "\n" + self.lines[self.i]
        rest = buf[end + 1:].strip()
        if rest and not rest.startswith("#"):
            raise RegistryError("unexpected text after quoted string on line %d" % (self.i + 1))
        self.i += 1
        return self._decode_quoted(buf[: end + 1])

    @staticmethod
    def _find_close(buf: str, quote: str) -> int:
        j = 1
        while j < len(buf):
            ch = buf[j]
            if quote == "'":
                if ch == "'":
                    if j + 1 < len(buf) and buf[j + 1] == "'":
                        j += 2
                        continue
                    return j
            else:
                if ch == "\\":
                    j += 2
                    continue
                if ch == '"':
                    return j
            j += 1
        return -1

    @staticmethod
    def _fold(raw: str, double: bool) -> str:
        lines = raw.split("\n")
        if len(lines) == 1:
            return raw
        stripped = []
        for n, ln in enumerate(lines):
            if n == 0:
                stripped.append(ln.rstrip(" \t"))
            elif n == len(lines) - 1:
                stripped.append(ln.lstrip(" \t"))
            else:
                stripped.append(ln.strip(" \t"))
        out = stripped[0]
        pending = 0
        last = len(stripped) - 1
        for n in range(1, len(stripped)):
            pending += 1
            if stripped[n] != "" or n == last:
                out += (" " if pending == 1 else "\n" * (pending - 1)) + stripped[n]
                pending = 0
        return out

    @staticmethod
    def _quoted(token: str) -> str:
        return _Parser._decode_quoted(token)

    @staticmethod
    def _decode_quoted(token: str) -> str:
        quote = token[0]
        inner = token[1:-1]
        if quote == "'":
            return _Parser._fold(inner, False).replace("''", "'")
        folded = _Parser._fold(inner, True)
        out = []
        j = 0
        while j < len(folded):
            ch = folded[j]
            if ch != "\\":
                out.append(ch)
                j += 1
                continue
            j += 1
            if j >= len(folded):
                raise RegistryError("bad escape in double-quoted string")
            e = folded[j]
            if e in "xuU":
                width = {"x": 2, "u": 4, "U": 8}[e]
                digits = folded[j + 1: j + 1 + width]
                try:
                    out.append(chr(int(digits, 16)))
                except ValueError:
                    raise RegistryError("bad escape in double-quoted string")
                j += 1 + width
            elif e in _ESCAPES:
                out.append(_ESCAPES[e])
                j += 1
            else:
                raise RegistryError("unknown escape \\%s in double-quoted string" % e)
        return "".join(out)

    def _parse_plain(self, text: str, parent_indent: int):
        first = self._strip_comment(text)
        parts = [first]
        self.i += 1
        # continuation lines: more indented than the parent, or blank lines between them
        while self.i < len(self.lines):
            line = self.lines[self.i]
            s = line.strip()
            if s == "":
                j = self.i
                while j < len(self.lines) and self.lines[j].strip() == "":
                    j += 1
                if j < len(self.lines) and self._indent(self.lines[j]) > parent_indent \
                        and not self.lines[j].strip().startswith("#"):
                    parts.extend([""] * (j - self.i))
                    self.i = j
                    continue
                break
            if self._indent(line) > parent_indent and not s.startswith("#"):
                parts.append(self._strip_comment(s))
                self.i += 1
            else:
                break
        value = self._fold("\n".join(parts), False) if len(parts) > 1 else first
        return self._resolve_plain(value) if len(parts) == 1 else value

    @staticmethod
    def _strip_comment(text: str) -> str:
        m = re.search(r"\s#", text)
        return (text[: m.start()] if m else text).strip()

    @staticmethod
    def _resolve_plain(value: str):
        low = value.lower()
        if value in ("", "~") or low == "null":
            return None
        if low in ("true", "yes", "on"):
            return True
        if low in ("false", "no", "off"):
            return False
        if _INT.match(value):
            return int(value)
        if _FLOAT.match(value) and any(c in value for c in ".eE"):
            return float(value)
        return value

    def _parse_block_scalar(self, header: str, parent_indent: int) -> str:
        m = re.match(r"^([|>])([+-]?)([1-9]?)([+-]?)\s*(#.*)?$", header)
        if not m:
            raise RegistryError("bad block scalar header on line %d" % (self.i + 1))
        style = m.group(1)
        chomp = m.group(2) or m.group(4)
        self.i += 1
        body = []
        block_indent = None
        while self.i < len(self.lines):
            line = self.lines[self.i]
            if line.strip() == "":
                body.append("")
                self.i += 1
                continue
            ind = self._indent(line)
            if ind <= parent_indent:
                break
            if block_indent is None:
                block_indent = ind
            if ind < block_indent:
                break
            body.append(line[block_indent:])
            self.i += 1
        trailing = 0
        while body and body[-1] == "":
            body.pop()
            trailing += 1
        if style == "|":
            text = "\n".join(body)
        else:
            out = ""
            pending = 0
            for n, ln in enumerate(body):
                if n == 0:
                    out = ln
                    continue
                pending += 1
                if ln != "" or n == len(body) - 1:
                    if ln.startswith(" ") or out.endswith(" "):
                        out += "\n" * pending + ln
                    else:
                        out += (" " if pending == 1 else "\n" * (pending - 1)) + ln
                    pending = 0
            text = out
        if not body:
            return "\n" * trailing if chomp == "+" else ""
        if chomp == "-":
            return text
        if chomp == "+":
            return text + "\n" * (trailing + 1)
        return text + "\n"

    def _parse_flow_seq(self, text: str) -> list:
        buf = text
        while not self._balanced(buf):
            self.i += 1
            if self.i >= len(self.lines):
                raise RegistryError("unterminated flow list")
            buf += " " + self.lines[self.i].strip()
        self.i += 1
        end = self._last_close(buf, "]")
        rest = buf[end + 1:].strip()
        if rest and not rest.startswith("#"):
            raise RegistryError("unexpected text after flow list")
        return self._flow_items(buf[1:end])

    def _parse_flow_map(self, text: str):
        buf = text
        while not self._balanced(buf):
            self.i += 1
            if self.i >= len(self.lines):
                raise RegistryError("unterminated flow mapping")
            buf += " " + self.lines[self.i].strip()
        self.i += 1
        return buf.strip()  # flow mappings are not used by the registries; keep the raw text

    @staticmethod
    def _balanced(buf: str) -> bool:
        depth = 0
        quote = None
        j = 0
        while j < len(buf):
            ch = buf[j]
            if quote:
                if quote == "'" and ch == "'":
                    if j + 1 < len(buf) and buf[j + 1] == "'":
                        j += 1
                    else:
                        quote = None
                elif quote == '"':
                    if ch == "\\":
                        j += 1
                    elif ch == '"':
                        quote = None
            elif ch in "'\"":
                quote = ch
            elif ch in "[{":
                depth += 1
            elif ch in "]}":
                depth -= 1
            j += 1
        return depth <= 0 and quote is None

    @staticmethod
    def _last_close(buf: str, close: str) -> int:
        end = buf.rfind(close)
        if end < 0:
            raise RegistryError("unterminated flow list")
        return end

    def _flow_items(self, inner: str) -> list:
        items = []
        cur = []
        quote = None
        depth = 0
        j = 0
        while j < len(inner):
            ch = inner[j]
            if quote:
                cur.append(ch)
                if quote == "'" and ch == "'":
                    if j + 1 < len(inner) and inner[j + 1] == "'":
                        cur.append("'")
                        j += 1
                    else:
                        quote = None
                elif quote == '"':
                    if ch == "\\" and j + 1 < len(inner):
                        cur.append(inner[j + 1])
                        j += 1
                    elif ch == '"':
                        quote = None
            elif ch in "'\"":
                quote = ch
                cur.append(ch)
            elif ch in "[{":
                depth += 1
                cur.append(ch)
            elif ch in "]}":
                depth -= 1
                cur.append(ch)
            elif ch == "," and depth == 0:
                items.append("".join(cur).strip())
                cur = []
            else:
                cur.append(ch)
            j += 1
        last = "".join(cur).strip()
        if last:
            items.append(last)
        out = []
        for tok in items:
            if tok[0] in "'\"":
                out.append(self._decode_quoted(tok))
            elif tok[0] == "[":
                out.append(self._flow_items(tok[1:-1]))
            else:
                out.append(self._resolve_plain(tok))
        return out
