"""Build the Android APK in one command.

Usage: python scripts/build_mobile.py

Steps:
1. Stage the pure-Python rentcore package into apps/mobile (prepare_mobile.py).
2. Set JAVA_HOME (JDK 21) and ANDROID_HOME (Android SDK) if they are not set.
3. Run `flet build apk` from apps/mobile with the current Python's venv.
4. Print the APK path, size and SHA-1.
"""

from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOBILE = ROOT / "apps" / "mobile"

DEFAULT_JAVA_HOME = Path("C:/Users/PREDATOR/java/21.0.13.1+2")
DEFAULT_ANDROID_HOME = Path("C:/Users/PREDATOR/Android/sdk")

APK_CANDIDATES = (
    MOBILE / "build" / "apk" / "rent-mobile.apk",
    MOBILE / "build" / "apk" / "app-release.apk",
)


def _find_flet() -> str:
    scripts = Path(sys.executable).parent
    for name in ("flet.exe", "flet"):
        candidate = scripts / name
        if candidate.exists():
            return str(candidate)
    found = shutil.which("flet")
    if found:
        return found
    raise SystemExit("flet not found. Run this script with the project .venv Python.")


def _set_default(name: str, default: Path) -> None:
    if os.environ.get(name):
        return
    if not default.is_dir():
        raise SystemExit(f"{name} is not set and the default path is missing: {default}")
    os.environ[name] = str(default)
    print(f"{name}={default}")


def _sha1(path: Path) -> str:
    digest = hashlib.sha1()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "prepare_mobile.py")],
        check=True,
    )
    _set_default("JAVA_HOME", DEFAULT_JAVA_HOME)
    _set_default("ANDROID_HOME", DEFAULT_ANDROID_HOME)

    subprocess.run(
        [_find_flet(), "build", "apk"],
        cwd=MOBILE,
        check=True,
    )

    apk = next((p for p in APK_CANDIDATES if p.is_file()), None)
    if apk is None:
        raise SystemExit("Build finished but no APK was found in apps/mobile/build/apk.")
    size = apk.stat().st_size
    print()
    print("APK result")
    print(f"  path:  {apk}")
    print(f"  size:  {size:,} bytes ({size / (1024 * 1024):.1f} MiB)")
    print(f"  sha1:  {_sha1(apk)}")


if __name__ == "__main__":
    main()
