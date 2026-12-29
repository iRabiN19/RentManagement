"""Build the Android APK in one command.

Usage: python scripts/build_mobile.py

Steps:
1. Stage rentcore into apps/mobile (prepare_mobile.py).
2. Set JAVA_HOME (JDK 21) and ANDROID_HOME (Android SDK) if they are not set.
3. Run `flet build apk` from apps/mobile.
4. Print the APK path, size and SHA-1.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOBILE = ROOT / "apps" / "mobile"

# Defaults for this PC when the environment variables are not set.
DEFAULT_JAVA_HOME = Path.home() / "java" / "21.0.13.1+2"
DEFAULT_ANDROID_HOME = Path.home() / "Android" / "sdk"


def _set_env_default(name: str, default: Path) -> None:
    if os.environ.get(name):
        return
    if not default.is_dir():
        raise SystemExit(f"{name} is not set and the default path is missing: {default}")
    os.environ[name] = str(default)
    print(f"{name}={default}")


def _sha1(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha1").hexdigest()


def main() -> None:
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "prepare_mobile.py")],
        check=True,
    )
    _set_env_default("JAVA_HOME", DEFAULT_JAVA_HOME)
    _set_env_default("ANDROID_HOME", DEFAULT_ANDROID_HOME)

    # Run the Flet CLI from this venv, so a PATH without flet still works.
    subprocess.run(
        [sys.executable, "-c", "from flet.cli import main; main()", "build", "apk"],
        cwd=MOBILE,
        check=True,
    )

    apks = list((MOBILE / "build" / "apk").glob("*.apk"))
    if not apks:
        raise SystemExit("Build finished but no APK was found in apps/mobile/build/apk.")
    apk = max(apks, key=lambda p: p.stat().st_mtime)
    size = apk.stat().st_size
    print()
    print("APK result")
    print(f"  path:  {apk}")
    print(f"  size:  {size:,} bytes ({size / (1024 * 1024):.1f} MiB)")
    print(f"  sha1:  {_sha1(apk)}")


if __name__ == "__main__":
    main()
