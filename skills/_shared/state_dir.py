"""Where the check scripts keep their saved results."""
from __future__ import annotations

import os
from pathlib import Path


def state_dir() -> Path:
    data = os.environ.get("CLAUDE_PLUGIN_DATA")
    if data:
        return Path(data) / "check-gate"
    return Path.home() / ".cache" / "aligned" / "check-gate"
