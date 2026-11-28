"""Where the check scripts keep their saved results."""
from __future__ import annotations

import os
from pathlib import Path


def state_dir() -> Path:
    """The folder for saved check results.

    ALIGNED_CHECK_STATE_DIR wins when it is set and not empty (tests use it). Otherwise the
    folder is ~/.cache/aligned/check-gate. CLAUDE_PLUGIN_DATA is not read: Claude Code sets it
    for hook processes but not for the model's Bash tool, so using it would put the hook and
    the check scripts in different folders.
    """
    override = os.environ.get("ALIGNED_CHECK_STATE_DIR")
    if override:
        return Path(override)
    return Path.home() / ".cache" / "aligned" / "check-gate"
