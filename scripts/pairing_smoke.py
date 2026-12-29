"""Pairing smoke test for the mobile APK.

Runs on every APK build (best effort). It checks the pairing flow end to end:
1. Install the latest APK on a connected emulator or phone.
2. Open the app and enter a typed pairing code.
3. Confirm the device appears on the PC.
4. Revoke the device on the PC.
5. Confirm the phone is rejected after revoke.

Usage:
    python scripts/pairing_smoke.py [path/to/rent-mobile.apk]

If no device is connected (no `adb` device), the script prints a skip message and
exits 0, so builds without an emulator are not broken.

Pairing screens are added in Phase 8. Until then, steps 2-5 print TODO and exit 0.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_APK = ROOT / "apps" / "mobile" / "build" / "apk" / "rent-mobile.apk"


def _adb_exe() -> str:
    android_home = os.environ.get("ANDROID_HOME") or str(Path.home() / "Android" / "sdk")
    candidate = Path(android_home) / "platform-tools" / "adb.exe"
    if candidate.is_file():
        return str(candidate)
    for name in ("adb.exe", "adb"):
        found = shutil.which(name)
        if found:
            return found
    return "adb"


def _adb(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([_adb_exe(), *args], capture_output=True, text=True)


def main() -> int:
    apk = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_APK
    if not apk.is_file():
        print(f"pairing smoke: APK not found at {apk}; skipping")
        return 0

    devices = _adb("devices").stdout
    online = [line for line in devices.splitlines()[1:] if line.strip() and not line.startswith("List")]
    if not online:
        print("pairing smoke: no adb device connected; skipping")
        return 0

    print(f"pairing smoke: installing {apk}")
    result = _adb("install", "-r", str(apk))
    if result.returncode != 0:
        print("pairing smoke: install failed")
        print(result.stderr or result.stdout)
        return 1
    print("pairing smoke: install OK")

    # Phase 8 pairing steps are not implemented yet.
    print("pairing smoke: pairing steps are TODO (Phase 8 not started); skipping flow")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
