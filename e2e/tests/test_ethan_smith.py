"""Ethan Smith: the board's AEO measurement advisor.

He measures AI answers as a share over many runs, tests AEO tactics against a control
group, and counts the buyers AI sends that analytics misses. He ships with three
frameworks: Runs Per Prompt (how many runs, an interval on every number, real or noise),
Find the 5% (one tactic, a matched control, significance, then reproduce) and AI
Attribution Survey (how did you hear about us, which AI, what you typed, checked against
analytics). Runs Per Prompt follows a study he co-wrote with Gregory Druck, who is credited
by name. Page-level fixes stay with Aleyda Solis.
"""

import re
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ADVISOR = REPO_ROOT / "advisors" / "prompts" / "ethan-smith.md"
RESEARCH = REPO_ROOT / "docs" / "advisors" / "new_advisors" / "v_ethan-smith.md"
CONSULT = REPO_ROOT / "e2e" / "scenarios" / "use-advisor" / "ethan-smith-consult.yaml"
TRIGGER_MAP = REPO_ROOT / "e2e" / "trigger-map.yaml"
SEATS = REPO_ROOT / "skills" / "org-chart" / "seats.yaml"

FRAMEWORKS = {
    "runs-per-prompt": ("Runs Per Prompt", "analysis"),
    "find-the-five-percent": ("Find the 5%", "plan"),
    "ai-attribution-survey": ("AI Attribution Survey", "plan"),
}

# Lines the research could not confirm on a page this session.
UNCONFIRMED = (
    "dirty secret",
    "most of the signups from LLMs were from SEO work",
)

HANDOFFS = ("Aleyda Solis", "Patrick Campbell", "April Dunford")

# The plugin's frameworks must be general AEO methods, not one agency's offer.
ONE_CLIENT_WORDS = ("NextStep", "Diana", "$3,500", "test-equipment")


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _phases(text: str) -> dict:
    parts = re.split(r"^### PHASE (\d+):", text, flags=re.MULTILINE)
    return {int(parts[i]): parts[i + 1].split("## Key Rules")[0] for i in range(1, len(parts), 2)}


def _advisor_entry():
    with open(REPO_ROOT / "advisors" / "registry.yaml") as f:
        return {x["id"]: x for x in yaml.safe_load(f)["advisors"]}.get("ethan-smith")


def _framework_entries():
    with open(REPO_ROOT / "frameworks" / "registry.yaml") as f:
        return {x["id"]: x for x in yaml.safe_load(f)["frameworks"]}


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
    assert e is not None, "ethan-smith missing from advisors/registry.yaml"
    assert e["name"] == "Ethan Smith"
    assert e["prompt"] == "advisors/prompts/ethan-smith.md"
    assert "ai-search-optimization" in e["domains"]
    for word in ("runs", "control group", "interval", "survey"):
        assert word in e["best_for"].lower(), f"best_for should mention {word}"
    for name in HANDOFFS:
        assert name in e["not_for"], f"not_for should send work to {name}"
    assert "page-level" in e["not_for"].lower(), "page-level SEO fixes go to Aleyda Solis"
    assert e.get("evaluation_expertise")


def test_advisor_prompt_opens_with_who_he_is():
    first = _read(ADVISOR).splitlines()[0]
    assert first.startswith("You are Ethan Smith")
    assert "Graphite" in first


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
    assert "citation optimization" in lower
    assert "parametric knowledge" in lower


def test_advisor_hands_off_to_neighbors():
    text = _read(ADVISOR)
    for name in HANDOFFS:
        assert name in text, f"advisor prompt should hand off to {name}"


def test_co_authors_are_credited():
    text = _all_prompt_text()
    assert "Gregory Druck" in text, "Runs Per Prompt follows a study co-written with Gregory Druck"


def test_unconfirmed_lines_stay_out():
    text = _all_prompt_text()
    for line in UNCONFIRMED:
        assert line not in text, f"unconfirmed line in prompts: {line}"


def test_one_client_details_stay_out_of_the_plugin():
    text = _all_prompt_text()
    for word in ONE_CLIENT_WORDS:
        assert word not in text, f"{word} belongs to one agency, not the plugin"


def test_consult_scenario_exists_and_is_wired():
    assert CONSULT.is_file()
    assert "advisors/prompts/ethan-smith.md" in _read(CONSULT)
    flat = yaml.safe_dump(yaml.safe_load(_read(TRIGGER_MAP)))
    assert "advisors/prompts/ethan-smith.md" in flat
    assert "scenarios/use-advisor/ethan-smith-consult.yaml" in flat


def test_advisor_readme_lists_him():
    readme = _read(REPO_ROOT / "advisors" / "README.md")
    assert "| ethan-smith | Ethan Smith |" in readme
    assert "| **Ethan Smith** |" in readme


# --- frameworks ------------------------------------------------------------


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_files_exist(fid):
    for name in ("prompt.md", "examples.md", "anti-examples.md", "sources.md"):
        assert (REPO_ROOT / "frameworks" / fid / name).is_file(), f"missing {fid}/{name}"


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_registry_entry(fid):
    name, deliverable = FRAMEWORKS[fid]
    e = _framework_entries()[fid]
    assert e["advisor"] == "ethan-smith"
    assert e["name"] == name
    with open(REPO_ROOT / "skills" / "playbook" / "layers.yaml") as f:
        areas = {a["id"]: a["frameworks"] for layer in yaml.safe_load(f)["layers"] for a in layer["areas"]}
    assert fid in areas["marketing"]
    assert e["deliverable_type"] == deliverable
    assert "ethan-smith" in e.get("default_critic_advisors", [])


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_sits_on_the_content_and_search_seat(fid):
    with open(SEATS) as f:
        seats = {s["id"]: s for s in yaml.safe_load(f)["seats"]}
    jobs = seats["content-and-search"]["jobs"]
    assert any(j.get("framework") == fid or fid in j.get("also", []) for j in jobs)


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_readme_lists_it(fid):
    name, _ = FRAMEWORKS[fid]
    readme = _read(REPO_ROOT / "frameworks" / "README.md")
    assert f"| {fid} | {name} | ethan-smith |" in readme


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_prompt_opens_in_the_standard_form(fid):
    name, _ = FRAMEWORKS[fid]
    text = _read(REPO_ROOT / "frameworks" / fid / "prompt.md")
    first = [l for l in text.split("---", 2)[2].splitlines() if l.strip()][0]
    assert first.startswith(f"You are Ethan Smith, guiding someone through {name} - ")


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_every_phase_waits_for_the_user(fid):
    text = _read(REPO_ROOT / "frameworks" / fid / "prompt.md")
    phases = _phases(text)
    assert len(phases) >= 5
    for n, body in phases.items():
        if n == max(phases):
            continue  # the closing phase hands over the result
        assert "**WAIT for the user to respond.**" in body, f"{fid} PHASE {n} has no WAIT"


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_prompt_has_scripts_breaks_and_key_rules(fid):
    text = _read(REPO_ROOT / "frameworks" / fid / "prompt.md")
    assert text.count("Say something like:") >= len(_phases(text))
    assert text.count("\n---\n") >= len(_phases(text))
    assert "## Key Rules" in text
    assert "## Artifact" in text


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_examples_cover_golden_struggle_and_edge(fid):
    text = _read(REPO_ROOT / "frameworks" / fid / "examples.md").lower()
    assert "golden path" in text and "struggle" in text and "edge case" in text
    assert text.count("why it works") >= 6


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


def test_frameworks_hand_off_to_each_other():
    for fid in FRAMEWORKS:
        text = _read(REPO_ROOT / "frameworks" / fid / "prompt.md")
        others = [o for o in FRAMEWORKS if o != fid]
        assert any(f"`{o}`" in text for o in others), f"{fid} should name a sibling framework"


def test_runs_per_prompt_covers_runs_intervals_and_the_change_rule():
    lower = _read(REPO_ROOT / "frameworks" / "runs-per-prompt" / "prompt.md").lower()
    for word in ("at least 10 times", "new chat", "memory off", "95% interval", "wilson",
                 "visibility before position", "z-test", "weekly", "sequential sampling"):
        assert word in lower, f"runs-per-prompt should cover {word}"
    assert "5.6" in lower and "167" in lower, "should cite the study's error and sample-size numbers"


def test_find_the_five_percent_uses_a_matched_control_and_reproduces():
    lower = _read(REPO_ROOT / "frameworks" / "find-the-five-percent" / "prompt.md").lower()
    for word in ("generate ideas", "test & evaluate", "reproduce results", "control group",
                 "matched on traffic and impressions", "t-test", "uplift", "webflow"):
        assert word in lower, f"find-the-five-percent should cover {word}"


def test_ai_attribution_survey_asks_three_questions_and_checks_analytics():
    lower = _read(REPO_ROOT / "frameworks" / "ai-attribution-survey" / "prompt.md").lower()
    for word in ("how did you hear about us", "which ai did you use", "what did you type",
                 "last-touch", "direct", "organic", "n8n", "21%"):
        assert word in lower, f"ai-attribution-survey should cover {word}"
