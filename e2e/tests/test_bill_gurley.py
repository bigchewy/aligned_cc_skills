"""Bill Gurley: the board's venture investor on growth quality and how to finance it.

He asks whether the growth is worth paying for and how to pay for it. He ships with three
frameworks, each from one of his essays: Revenue Quality Scorecard (ten traits, graded),
LTV Stress Test (ten warnings turned on one growth plan) and Financing Under Pressure (four
ways to fund the company when the easy round is gone). Retention and funnel repair for B2B
software stay with Jacco van der Kooij.
"""

import re
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ADVISOR = REPO_ROOT / "advisors" / "prompts" / "bill-gurley.md"
RESEARCH = REPO_ROOT / "docs" / "advisors" / "new_advisors" / "v_bill-gurley.md"
CONSULT = REPO_ROOT / "e2e" / "scenarios" / "use-advisor" / "bill-gurley-consult.yaml"
TRIGGER_MAP = REPO_ROOT / "e2e" / "trigger-map.yaml"
LAYERS = REPO_ROOT / "skills" / "playbook" / "layers.yaml"
SEATS = REPO_ROOT / "skills" / "org-chart" / "seats.yaml"

FRAMEWORKS = {
    "revenue-quality-scorecard": ("Revenue Quality Scorecard", "analysis"),
    "ltv-stress-test": ("LTV Stress Test", "analysis"),
    "financing-under-pressure": ("Financing Under Pressure", "decision"),
}

HANDOFFS = ("Jacco van der Kooij", "Ben Horowitz", "Patrick Campbell")

# Sources disagree on his title at Benchmark, so no file may state a current one.
TITLE_CLAIMS = (
    "is a general partner",
    "General Partner at Benchmark",
    "former general partner",
    "retired",
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _prompt(fid: str) -> str:
    return _read(REPO_ROOT / "frameworks" / fid / "prompt.md")


def _phases(text: str) -> dict:
    parts = re.split(r"^### PHASE (\d+):", text, flags=re.MULTILINE)
    return {int(parts[i]): parts[i + 1].split("## Artifact")[0] for i in range(1, len(parts), 2)}


def _advisor_entry():
    return {x["id"]: x for x in yaml.safe_load(_read(REPO_ROOT / "advisors" / "registry.yaml"))["advisors"]}.get(
        "bill-gurley"
    )


def _framework_entries():
    return {x["id"]: x for x in yaml.safe_load(_read(REPO_ROOT / "frameworks" / "registry.yaml"))["frameworks"]}


def _all_prompt_text() -> str:
    texts = [_read(ADVISOR)]
    for fid in FRAMEWORKS:
        for name in ("prompt.md", "examples.md", "anti-examples.md"):
            texts.append(_read(REPO_ROOT / "frameworks" / fid / name))
    return "\n".join(texts)


# --- advisor ---------------------------------------------------------------


def test_research_file_exists():
    assert RESEARCH.is_file()


def test_advisor_registry_entry():
    e = _advisor_entry()
    assert e is not None, "bill-gurley missing from advisors/registry.yaml"
    assert e["name"] == "Bill Gurley"
    assert e["prompt"] == "advisors/prompts/bill-gurley.md"
    for word in ("revenue", "lifetime value", "burn", "term sheet"):
        assert word in e["best_for"].lower(), f"best_for should mention {word}"
    for name in HANDOFFS:
        assert name in e["not_for"], f"not_for should send work to {name}"
    assert "retention" in e["not_for"].lower()
    assert e.get("evaluation_expertise")


def test_advisor_prompt_opens_with_who_he_is():
    first = _read(ADVISOR).splitlines()[0]
    assert first.startswith("You are Bill Gurley")
    assert "Benchmark" in first


def test_no_file_states_a_current_title():
    text = _all_prompt_text() + yaml.safe_dump(_advisor_entry())
    for claim in TITLE_CLAIMS:
        assert claim not in text, f"sources disagree on his title: {claim}"


def test_advisor_prompt_has_standard_sections():
    text = _read(ADVISOR)
    for section in ("## The Voice", "## How You Speak", "## What You Do NOT Sound Like",
                    "## Signature Questions", "## Core Frameworks", "## Blind Spots You Surface",
                    "## Failure Modes"):
        assert section in text, f"advisor prompt missing {section}"


def test_advisor_prompt_lists_all_three_frameworks():
    text = _read(ADVISOR)
    for fid in FRAMEWORKS:
        assert f"`{fid}`" in text


def test_advisor_prompt_lists_unbuilt_candidates_as_conversation_only():
    lower = _read(ADVISOR).lower()
    assert "also available in conversation" in lower
    assert "red flag checklist" in lower
    assert "marketplace" in lower


def test_failure_modes_name_the_limits():
    modes = _read(ADVISOR).split("## Failure Modes")[1]
    for name in HANDOFFS:
        assert name in modes, f"Failure Modes should hand off to {name}"
    assert "2011" in modes and "2016" in modes, "say how old the essays are"
    assert "consumer" in modes and "marketplace" in modes
    assert "lawyer" in modes, "term sheets need a lawyer"


def test_consult_scenario_exists_and_is_wired():
    assert CONSULT.is_file()
    assert "advisors/prompts/bill-gurley.md" in _read(CONSULT)
    flat = yaml.safe_dump(yaml.safe_load(_read(TRIGGER_MAP)))
    assert "advisors/prompts/bill-gurley.md" in flat
    assert "scenarios/use-advisor/bill-gurley-consult.yaml" in flat


def test_advisor_readme_lists_him():
    readme = _read(REPO_ROOT / "advisors" / "README.md")
    assert "| bill-gurley | Bill Gurley |" in readme


# --- frameworks ------------------------------------------------------------


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_files_exist(fid):
    for name in ("prompt.md", "examples.md", "anti-examples.md", "sources.md"):
        assert (REPO_ROOT / "frameworks" / fid / name).is_file(), f"missing {fid}/{name}"


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_registry_entry(fid):
    name, deliverable = FRAMEWORKS[fid]
    e = _framework_entries()[fid]
    assert e["advisor"] == "bill-gurley"
    assert e["name"] == name
    assert e["deliverable_type"] == deliverable
    assert e["stages"]
    assert "bill-gurley" in e.get("default_critic_advisors", [])


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_is_placed_on_the_playbook_and_org_chart(fid):
    areas = [a["frameworks"] for layer in yaml.safe_load(_read(LAYERS))["layers"] for a in layer["areas"]]
    assert any(fid in a for a in areas)
    jobs = [j for s in yaml.safe_load(_read(SEATS))["seats"] for j in s.get("jobs") or []]
    assert any(j.get("framework") == fid or fid in (j.get("also") or []) for j in jobs)


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_readme_lists_it(fid):
    name, _ = FRAMEWORKS[fid]
    assert f"| {fid} | {name} | bill-gurley |" in _read(REPO_ROOT / "frameworks" / "README.md")


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_prompt_opens_in_the_standard_form(fid):
    name, _ = FRAMEWORKS[fid]
    first = [l for l in _prompt(fid).split("---", 2)[2].splitlines() if l.strip()][0]
    assert first.startswith(f"You are Bill Gurley, guiding someone through {name} - ")


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_every_phase_waits_for_the_user(fid):
    phases = _phases(_prompt(fid))
    assert len(phases) >= 5
    for n, body in phases.items():
        if n == max(phases):
            continue  # the closing phase hands over the result
        assert "**WAIT for the user to respond.**" in body, f"{fid} PHASE {n} has no WAIT"


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_prompt_has_scripts_breaks_and_key_rules(fid):
    text = _prompt(fid)
    assert text.count("Say something like:") >= len(_phases(text))
    assert text.count("\n---\n") >= len(_phases(text))
    assert "## Key Rules" in text
    assert "## Artifact" in text


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_examples_cover_golden_struggle_and_edge(fid):
    text = _read(REPO_ROOT / "frameworks" / fid / "examples.md").lower()
    assert "golden path" in text and "struggle" in text and "edge case" in text
    assert text.count("why it works") >= 2 * len(_phases(_prompt(fid)))


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_anti_examples_have_the_standard_parts(fid):
    anti = _read(REPO_ROOT / "frameworks" / fid / "anti-examples.md")
    sections = re.findall(r"^## \d+\.", anti, flags=re.MULTILINE)
    assert 3 <= len(sections) <= 5
    for part in ("**User:**", "**Wrong:**", "**Right:**", "**What to do instead:**"):
        assert anti.count(part) == len(sections), f"{fid}: every anti-example needs {part}"


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_scenario_exists_and_is_wired(fid):
    scenario = REPO_ROOT / "e2e" / "scenarios" / "use-framework" / f"{fid}.yaml"
    assert scenario.is_file()
    assert f"frameworks/{fid}/prompt.md" in _read(scenario)
    flat = yaml.safe_dump(yaml.safe_load(_read(TRIGGER_MAP)))
    for name in ("prompt.md", "examples.md", "anti-examples.md"):
        assert f"frameworks/{fid}/{name}" in flat
    assert f"scenarios/use-framework/{fid}.yaml" in flat


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_frameworks_hand_off_to_each_other(fid):
    text = _prompt(fid)
    assert any(f"`{o}`" in text for o in FRAMEWORKS if o != fid), f"{fid} should name a sibling framework"


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_sources_mark_what_was_added(fid):
    sources = _read(REPO_ROOT / "frameworks" / fid / "sources.md")
    assert "Added:" in sources
    assert "https://abovethecrowd.com/" in sources


def test_scorecard_covers_all_ten_traits():
    lower = _prompt("revenue-quality-scorecard").lower()
    for trait in ("competitive advantage", "network effects", "visibility", "switching costs",
                  "gross margin", "marginal", "customer concentration", "partner",
                  "organic", "growth"):
        assert trait in lower, f"scorecard should cover {trait}"


def test_scorecard_sends_retention_repair_to_the_bowtie():
    assert "`bowtie-funnel`" in _prompt("revenue-quality-scorecard")


def test_ltv_stress_test_covers_the_warnings():
    lower = _prompt("ltv-stress-test").lower()
    for word in ("tool, not a strategy", "finance", "organic", "variable cost", "tug",
                 "marginal", "competitor", "stop spending", "bezos", "tren griffin"):
        assert word in lower, f"ltv-stress-test should cover {word}"


def test_financing_compares_four_paths_and_names_the_dirty_terms():
    lower = _prompt("financing-under-pressure").lower()
    for word in ("clean round", "dirty", "cash-flow positive", "go public", "ratchet", "pik",
                 "liquidation preference", "down round", "lawyer", "break-even"):
        assert word in lower, f"financing-under-pressure should cover {word}"
