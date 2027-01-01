"""Build the Android APK in one command.

Usage: python scripts/build_mobile.py

Steps:
1. Stage rentcore into apps/mobile (prepare_mobile.py).
2. Set JAVA_HOME (JDK 21) and ANDROID_HOME (Android SDK) if they are not set.
3. Sign with the fixed release keystore (path from pyproject.toml; password from env).
4. Run `flet build apk` from apps/mobile.
5. Check the APK signer and print the APK path, size and SHA-1.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOBILE = ROOT / "apps" / "mobile"
PYPROJECT = MOBILE / "pyproject.toml"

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


def _setup_signing() -> None:
    config = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))
    android = config.get("tool", {}).get("flet", {}).get("android", {})
    signing = android.get("signing", {})
    key_store = os.environ.get("FLET_ANDROID_SIGNING_KEY_STORE") or signing.get("key_store")
    if not key_store:
        raise SystemExit(
            "No release keystore configured. Set tool.flet.android.signing.key_store "
            "in apps/mobile/pyproject.toml or FLET_ANDROID_SIGNING_KEY_STORE."
        )
    key_store_path = Path(key_store)
    if not key_store_path.is_absolute():
        key_store_path = MOBILE / key_store_path
    if not key_store_path.is_file():
        raise SystemExit(
            f"Release keystore not found: {key_store_path}. "
            "Restore it from backup or set FLET_ANDROID_SIGNING_KEY_STORE."
        )
    if not os.environ.get("FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD"):
        props = Path.home() / "rentapp-keys" / "release-keystore.properties"
        if props.is_file():
            for line in props.read_text(encoding="utf-8").splitlines():
                if line.startswith("STORE_PASSWORD="):
                    os.environ["FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD"] = line.split("=", 1)[1].strip()
                    break
    if not os.environ.get("FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD"):
        raise SystemExit(
            "FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD is not set. Set it in your shell "
            "before the build; passwords never go in the repo or pyproject.toml."
        )
    alias = (
        os.environ.get("FLET_ANDROID_SIGNING_KEY_ALIAS")
        or signing.get("key_alias")
        or "upload"
    )
    os.environ["FLET_ANDROID_SIGNING_KEY_STORE"] = str(key_store_path)
    os.environ["FLET_ANDROID_SIGNING_KEY_ALIAS"] = alias
    print(f"release keystore: {key_store_path} (alias {alias})")


def _sha1(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha1").hexdigest()


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True
    )
    return result.stdout.strip() if result.returncode == 0 else ""


def _build_commit() -> str:
    commit = _git("rev-parse", "--short", "HEAD")
    if not commit:
        return "unknown"
    return commit + "-dirty" if _git("status", "--porcelain") else commit


def _write_build_info() -> None:
    commit = _build_commit()
    info = MOBILE / "src" / "build_info.py"
    info.write_text(
        '"""Build information written by scripts/build_mobile.py. Do not edit."""\n\n'
        f'BUILD_COMMIT = "{commit}"\n',
        encoding="utf-8",
    )
    print(f"build commit: {commit}")


def _find_apksigner() -> Path | None:
    build_tools = Path(os.environ["ANDROID_HOME"]) / "build-tools"
    if not build_tools.is_dir():
        return None
    for version_dir in sorted(build_tools.iterdir(), reverse=True):
        for name in ("apksigner.bat", "apksigner"):
            tool = version_dir / name
            if tool.is_file():
                return tool
    return None


def _verify_signer(apk: Path) -> None:
    tool = _find_apksigner()
    if tool is None:
        print("  signer: not checked (apksigner not found)")
        return
    result = subprocess.run(
        [str(tool), "verify", "--print-certs", str(apk)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise SystemExit("APK signature check failed:\n" + result.stdout + result.stderr)
    for line in result.stdout.splitlines():
        if "certificate DN:" in line or "SHA-256 digest:" in line:
            print("  " + line.strip())
    if "CN=Android Debug" in result.stdout:
        raise SystemExit("APK is signed with the debug key, not the release keystore.")


def main() -> None:
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "prepare_mobile.py")],
        check=True,
    )
    _set_env_default("JAVA_HOME", DEFAULT_JAVA_HOME)
    _set_env_default("ANDROID_HOME", DEFAULT_ANDROID_HOME)
    _setup_signing()
    _write_build_info()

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
    _verify_signer(apk)

    # Pairing smoke test: in-process HTTPS pairing flow, HTTPS listener flow on
    # port 8443 with scripts/run_backend.py, and the emulator device check. A failure
    # fails the build.
    smoke = ROOT / "scripts" / "pairing_smoke.py"
    print()
    print("Running pairing smoke test...")
    subprocess.run([sys.executable, str(smoke), str(apk)], check=True)


if __name__ == "__main__":
    main()
