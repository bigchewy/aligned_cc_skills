"""Guard the README agent table against the agent files in agents/.

Every agent file needs a row in the README's Agent table, and every row needs a file.
artifact-verifier was removed because no skill calls it, so it must be gone everywhere
the plugin describes itself (README and docs/workflow.html). The dated plans in
docs/plans/ are history and are left alone.
"""
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
AGENT_HEADER = "| Agent | Description |"


def _readme_agent_names():
    lines = (REPO / "README.md").read_text().splitlines()
    start = lines.index(AGENT_HEADER) + 2  # skip the header and its separator row
    names = []
    for line in lines[start:]:
        if not line.startswith("|"):
            break
        names.append(line.split("|")[1].strip())
    return names


def _agent_file_names():
    return sorted(p.stem for p in (REPO / "agents").glob("*.md"))


def test_every_readme_agent_has_a_file_and_every_file_a_row():
    assert sorted(_readme_agent_names()) == _agent_file_names()


def test_artifact_verifier_is_gone():
    assert not (REPO / "agents" / "artifact-verifier.md").exists()
    assert "artifact-verifier" not in (REPO / "README.md").read_text()
    assert "artifact-verifier" not in (REPO / "docs" / "workflow.html").read_text()
