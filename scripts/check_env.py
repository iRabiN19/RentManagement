"""Check that this machine has the tools the project needs.

Run from the repository root:  python scripts/check_env.py
Exit code 0 = all good, 1 = something is missing.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

MIN_PYTHON = (3, 13)
TOOLS = ["git", "mysql"]


def first_line_containing(text: str) -> str:
    """Return the first non-empty line, or 'ok' when there is none."""
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return "ok"


def tool_version(name: str) -> tuple[bool, str]:
    """Find a program on PATH and return (found, description)."""
    path = shutil.which(name)
    if path is None:
        return False, "NOT FOUND on PATH"
    try:
        result = subprocess.run(
            [name, "--version"], capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return True, f"found at {path} but could not run: {exc}"
    output = result.stdout or result.stderr
    return True, f"{first_line_containing(output)}  ({path})"


def main() -> int:
    print("RentApp environment check")
    print("-------------------------")
    all_good = True

    v = sys.version_info
    py_ok = v.major == 3 and (v.major, v.minor) >= MIN_PYTHON
    print(f"Python {v.major}.{v.minor}.{v.micro}: {'OK' if py_ok else 'TOO OLD (need 3.13+)'}")
    all_good = all_good and py_ok

    for tool in TOOLS:
        found, description = tool_version(tool)
        print(f"{tool}: {description}")
        all_good = all_good and found

    root = Path.cwd()
    has_venv = (root / ".venv").is_dir()
    has_docs = (root / "docs" / "REQUIREMENTS.md").is_file()
    print(f".venv in current folder: {'OK' if has_venv else 'not found'}")
    print(f"docs/REQUIREMENTS.md in current folder: {'OK' if has_docs else 'not found'}")

    print("-------------------------")
    if all_good and has_venv and has_docs:
        print("Result: ALL GOOD")
        return 0
    print("Result: SOMETHING IS MISSING (see lines above)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
