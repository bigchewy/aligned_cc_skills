"""Ben Horowitz: the board's advisor on a CEO's hardest people and survival calls.

He covers choosing and firing a specific executive, facing bad news, and leading when the
company could die. He ships with three frameworks built from his a16z essays: Hire an
Executive (2010), Keep or Replace an Executive (2010 and 2011) and Peacetime or Wartime
(2011). He gives no test for burn, retention or sales capacity, so money questions go to
Bill Gurley. Firing steps name where the user needs an employment lawyer.
"""

import re
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ADVISOR = REPO_ROOT / "advisors" / "prompts" / "ben-horowitz.md"
RESEARCH = REPO_ROOT / "docs" / "advisors" / "new_advisors" / "v_ben-horowitz.md"
CONSULT = REPO_ROOT / "e2e" / "scenarios" / "use-advisor" / "ben-horowitz-consult.yaml"
TRIGGER_MAP = REPO_ROOT / "e2e" / "trigger-map.yaml"
SEATS = REPO_ROOT / "skills" / "org-chart" / "seats.yaml"

# id -> (name, deliverable type, playbook area)
FRAMEWORKS = {
    "hire-an-executive": ("Hire an Executive", "plan", "org-design"),
    "keep-or-replace-executive": ("Keep or Replace an Executive", "decision", "org-design"),
    "peacetime-wartime": ("Peacetime or Wartime", "decision", "strategy"),
}

HANDOFFS = ("Bill Gurley", "Ram Charan", "Lex Sisney", "Claire Hughes Johnson", "Matt Mochary")

# Eric asked for no politics in the prompt.
POLITICS = ("Trump", "MAGA", "Harris", "Republican", "Democrat", "donation")

# The 2010 essays describe the market of 2010. None of it may be stated as current.
DATED_MARKET_LINES = (
    "The best companies can raise money even in this market",
    "current economic downturn",
)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _flat(path: Path) -> str:
    return " ".join(_read(path).lower().split())


def _prompt(fid: str) -> Path:
    return REPO_ROOT / "frameworks" / fid / "prompt.md"


def _phases(text: str) -> dict:
    parts = re.split(r"^### PHASE (\d+):", text, flags=re.MULTILINE)
    return {int(parts[i]): parts[i + 1].split("## Key Rules")[0] for i in range(1, len(parts), 2)}


def _advisor_entry():
    with open(REPO_ROOT / "advisors" / "registry.yaml") as f:
        return {x["id"]: x for x in yaml.safe_load(f)["advisors"]}.get("ben-horowitz")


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
    assert e is not None, "ben-horowitz missing from advisors/registry.yaml"
    assert e["name"] == "Ben Horowitz"
    assert e["prompt"] == "advisors/prompts/ben-horowitz.md"
    assert "executive-hiring" in e["domains"]
    for word in ("executive", "fir", "bad news", "survival"):
        assert word in e["best_for"].lower(), f"best_for should mention {word}"
    for name in HANDOFFS:
        assert name in e["not_for"], f"not_for should send work to {name}"
    assert "lawyer" in e["not_for"].lower()
    assert e.get("evaluation_expertise")


def test_advisor_prompt_opens_with_who_he_is():
    first = _read(ADVISOR).splitlines()[0]
    assert first.startswith("You are Ben Horowitz")
    assert "Andreessen Horowitz" in first
    assert "Opsware" in first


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
    assert "lay people off" in lower
    assert "loyal friend" in lower


def test_failure_modes_redirect_to_neighbors():
    failure = _read(ADVISOR).split("## Failure Modes")[1]
    for name in HANDOFFS:
        assert name in failure, f"Failure Modes should hand off to {name}"


def test_failure_modes_admit_there_are_no_money_tests():
    failure = _read(ADVISOR).split("## Failure Modes")[1].lower()
    for word in ("burn", "retention", "sales capacity"):
        assert word in failure, f"Failure Modes should say he has no test for {word}"
    assert "2010" in failure, "Failure Modes should date the cash essays"


def test_politics_stay_out():
    text = _all_prompt_text()
    for word in POLITICS:
        assert not re.search(rf"\b{word}\b", text), f"{word} belongs nowhere in these prompts"


def test_dated_market_lines_stay_out():
    text = _all_prompt_text()
    for line in DATED_MARKET_LINES:
        assert line not in text, f"dated market line in prompts: {line}"


def test_bill_campbell_is_credited():
    for path in (ADVISOR, _prompt("keep-or-replace-executive")):
        assert "Bill Campbell" in _read(path), f"{path} uses Bill Campbell's advice"


def test_consult_scenario_exists_and_is_wired():
    assert CONSULT.is_file()
    assert "advisors/prompts/ben-horowitz.md" in _read(CONSULT)
    flat = yaml.safe_dump(yaml.safe_load(_read(TRIGGER_MAP)))
    assert "advisors/prompts/ben-horowitz.md" in flat
    assert "scenarios/use-advisor/ben-horowitz-consult.yaml" in flat


def test_advisor_readme_lists_him():
    readme = _read(REPO_ROOT / "advisors" / "README.md")
    assert "| ben-horowitz | Ben Horowitz |" in readme
    assert "| **Ben Horowitz** |" in readme


# --- frameworks ------------------------------------------------------------


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_files_exist(fid):
    for name in ("prompt.md", "examples.md", "anti-examples.md", "sources.md"):
        assert (REPO_ROOT / "frameworks" / fid / name).is_file(), f"missing {fid}/{name}"


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_registry_entry(fid):
    name, deliverable, _ = FRAMEWORKS[fid]
    e = _framework_entries()[fid]
    assert e["advisor"] == "ben-horowitz"
    assert e["name"] == name
    assert e["deliverable_type"] == deliverable
    assert "ben-horowitz" in e.get("default_critic_advisors", [])
    assert e.get("stages"), f"{fid} should name its stages"


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_is_placed_on_the_playbook(fid):
    with open(REPO_ROOT / "skills" / "playbook" / "layers.yaml") as f:
        areas = {a["id"]: a["frameworks"] for layer in yaml.safe_load(f)["layers"] for a in layer["areas"]}
    assert fid in areas[FRAMEWORKS[fid][2]]


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_sits_on_the_ceo_seat(fid):
    with open(SEATS) as f:
        seats = {s["id"]: s for s in yaml.safe_load(f)["seats"]}
    jobs = seats["ceo"]["jobs"]
    assert any(j.get("framework") == fid or fid in j.get("also", []) for j in jobs)


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_readme_lists_it(fid):
    readme = _read(REPO_ROOT / "frameworks" / "README.md")
    assert f"| {fid} | {FRAMEWORKS[fid][0]} | ben-horowitz |" in readme


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_framework_prompt_opens_in_the_standard_form(fid):
    first = [l for l in _read(_prompt(fid)).split("---", 2)[2].splitlines() if l.strip()][0]
    assert first.startswith(f"You are Ben Horowitz, guiding someone through {FRAMEWORKS[fid][0]} - ")


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_every_phase_waits_for_the_user(fid):
    phases = _phases(_read(_prompt(fid)))
    assert len(phases) >= 5
    for n, body in phases.items():
        if n == max(phases):
            continue  # the closing phase hands over the result
        assert "**WAIT for the user to respond.**" in body, f"{fid} PHASE {n} has no WAIT"


@pytest.mark.parametrize("fid", FRAMEWORKS)
def test_prompt_has_scripts_breaks_and_key_rules(fid):
    text = _read(_prompt(fid))
    assert text.lower().count("say something like:") >= len(_phases(text))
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
    count = len(re.findall(r"^## \d+\.", anti, flags=re.MULTILINE))
    assert 3 <= count <= 5
    for part in ("**User:**", "**Wrong:**", "**Right:**", "**What to do instead:**"):
        assert anti.count(part) == count, f"{fid}: every anti-example needs {part}"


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
        text = _read(_prompt(fid))
        assert any(f"`{o}`" in text for o in FRAMEWORKS if o != fid), f"{fid} should name a sibling"


def test_hire_an_executive_covers_his_three_steps():
    text = _flat(_prompt("hire-an-executive"))
    for word in ("know what you want", "act in the role", "domain expert", "lack of weakness",
                 "first 30 days", "write down the strengths", "interview team", "references",
                 "backdoor", "lonely decision"):
        assert word in text, f"hire-an-executive should cover {word}"


def test_keep_or_replace_judges_today_and_prepares_the_firing():
    text = _flat(_prompt("keep-or-replace-executive"))
    for word in ("current scale", "once a quarter", "who i can hire", "competitor", "why you hired",
                 "one phone call at a time", "severance", "i have decided", "direct reports"):
        assert word in text, f"keep-or-replace-executive should cover {word}"


def test_keep_or_replace_is_fair_and_names_the_lawyer():
    phases = _phases(_read(_prompt("keep-or-replace-executive")))
    with_lawyer = [n for n, body in phases.items() if "employment lawyer" in body]
    talk = [n for n, body in phases.items() if "I have decided" in body]
    assert with_lawyer and talk and min(with_lawyer) <= min(talk), \
        "the lawyer comes before the conversation with the executive"
    text = _flat(_prompt("keep-or-replace-executive"))
    assert "reputation" in text and "have you told" in text


def test_peacetime_wartime_uses_his_definitions_and_allows_peacetime():
    text = _flat(_prompt("peacetime-wartime"))
    for word in ("imminent existential threat", "large advantage", "its market is growing",
                 "single bullet", "lead bullets", "assign meaning"):
        assert word in text, f"peacetime-wartime should cover {word}"
    assert "bill gurley" in text, "cash questions go to Bill Gurley"


def test_peacetime_wartime_says_the_steps_are_ours():
    sources = _read(REPO_ROOT / "frameworks" / "peacetime-wartime" / "sources.md")
    assert "Added:" in sources
    assert "gives no steps" in sources
