"""Tests for skills/_shared/registry_yaml.py, the registry reader that works without PyYAML."""
import sys
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "skills" / "_shared"))

import registry_yaml  # noqa: E402
from registry_yaml import RegistryError, load_entries, using_pyyaml  # noqa: E402

ADVISORS = REPO_ROOT / "advisors" / "registry.yaml"
FRAMEWORKS = REPO_ROOT / "frameworks" / "registry.yaml"
FRAMEWORK_FIELDS = ["id", "name", "advisor", "purpose", "domains", "use_when"]


def _expected(path, key):
    return yaml.safe_load(path.read_text(encoding="utf-8"))[key]


def test_plugin_advisor_registry_matches_pyyaml():
    assert load_entries(ADVISORS, "advisors") == _expected(ADVISORS, "advisors")


def test_plugin_framework_registry_ids_and_fields_match_pyyaml():
    got = load_entries(FRAMEWORKS, "frameworks")
    want = _expected(FRAMEWORKS, "frameworks")
    assert [e["id"] for e in got] == [e["id"] for e in want]
    for g, w in zip(got, want):
        for field in FRAMEWORK_FIELDS:
            assert g.get(field) == w.get(field), (w["id"], field)


def test_fallback_reader_matches_on_both_registries(monkeypatch):
    monkeypatch.setenv("ALIGNED_NO_PYYAML", "1")
    assert using_pyyaml() is False
    assert load_entries(ADVISORS, "advisors") == _expected(ADVISORS, "advisors")
    got = load_entries(FRAMEWORKS, "frameworks")
    want = _expected(FRAMEWORKS, "frameworks")
    assert [e["id"] for e in got] == [e["id"] for e in want]
    for g, w in zip(got, want):
        for field in FRAMEWORK_FIELDS:
            assert g.get(field) == w.get(field), (w["id"], field)


def test_fallback_reader_matches_when_import_fails(monkeypatch):
    monkeypatch.setitem(sys.modules, "yaml", None)
    monkeypatch.delenv("ALIGNED_NO_PYYAML", raising=False)
    assert using_pyyaml() is False
    assert load_entries(ADVISORS, "advisors") == _expected(ADVISORS, "advisors")


def test_using_pyyaml_true_when_installed(monkeypatch):
    monkeypatch.delenv("ALIGNED_NO_PYYAML", raising=False)
    assert using_pyyaml() is True


@pytest.mark.parametrize("fallback", [False, True])
def test_missing_file_raises_registry_error(tmp_path, monkeypatch, fallback):
    if fallback:
        monkeypatch.setenv("ALIGNED_NO_PYYAML", "1")
    with pytest.raises(RegistryError):
        load_entries(tmp_path / "nope.yaml", "advisors")


@pytest.mark.parametrize("fallback", [False, True])
@pytest.mark.parametrize(
    "text",
    [
        "advisors: [unclosed\n",
        "advisors:\n- id: 'unterminated\n  name: x\n",
        "just a string\n",
        "other:\n- id: a\n",
    ],
)
def test_malformed_file_raises_registry_error(tmp_path, monkeypatch, fallback, text):
    if fallback:
        monkeypatch.setenv("ALIGNED_NO_PYYAML", "1")
    p = tmp_path / "registry.yaml"
    p.write_text(text, encoding="utf-8")
    with pytest.raises(RegistryError):
        load_entries(p, "advisors")


SAMPLE = (
    "advisors:\n"
    "- best_for: 'Line one\n"
    "    wraps. It''s fine.\n"
    "\n"
    "    '\n"
    "  domains:\n"
    "  - a\n"
    "  - b-c\n"
    "  id: x\n"
    "  name: \"Quoted \\\"Name\\\"\"\n"
    "  summary: plain text that\n"
    "    continues here\n"
    "  helpful_documents:\n"
    "  - doc: one\n"
    "    from: outside\n"
    "  - doc: two\n"
    "    from: y\n"
    "  tags: [p, 'q r']\n"
    "  count: 3\n"
    "  flag: true\n"
    "  empty: ''\n"
    "- id: y\n"
    "  # a comment\n"
    "  name: Why\n"
    "  domains: []\n"
)


@pytest.mark.parametrize("fallback", [False, True])
def test_crlf_registry_reads_the_same(tmp_path, monkeypatch, fallback):
    if fallback:
        monkeypatch.setenv("ALIGNED_NO_PYYAML", "1")
    lf = tmp_path / "lf.yaml"
    crlf = tmp_path / "crlf.yaml"
    lf.write_bytes(SAMPLE.encode("utf-8"))
    crlf.write_bytes(SAMPLE.replace("\n", "\r\n").encode("utf-8"))
    assert load_entries(crlf, "advisors") == load_entries(lf, "advisors")


def test_fallback_matches_pyyaml_on_sample(tmp_path, monkeypatch):
    p = tmp_path / "registry.yaml"
    p.write_text(SAMPLE, encoding="utf-8")
    monkeypatch.setenv("ALIGNED_NO_PYYAML", "1")
    assert load_entries(p, "advisors") == yaml.safe_load(SAMPLE)["advisors"]


def test_module_has_no_py310_syntax():
    src = Path(registry_yaml.__file__).read_text(encoding="utf-8")
    assert src.startswith("#!") or "from __future__ import annotations" in src[:600]
    assert "\nmatch " not in src
