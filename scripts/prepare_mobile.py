"""Stage the pure-Python rentcore package into the mobile app before building.

Usage: python scripts/prepare_mobile.py
Copies packages/rentcore/rentcore into apps/mobile/rentcore (gitignored).
"""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "packages" / "rentcore" / "rentcore"
DST = ROOT / "apps" / "mobile" / "rentcore"


def main() -> None:
    if not SRC.is_dir():
        raise SystemExit(f"Source not found: {SRC}")
    if DST.exists():
        shutil.rmtree(DST)
    shutil.copytree(SRC, DST)
    print(f"Staged rentcore at {DST}")


if __name__ == "__main__":
    main()