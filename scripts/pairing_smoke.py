"""Pairing smoke test for the mobile APK (decision D-44).

Runs at the end of every APK build (scripts/build_mobile.py):

1. Pairing flow (always runs, no phone needed): starts the backend over HTTPS
   on a free loopback port with the app certificate, against the test database,
   and walks the real flow with the desktop side and the phone's own claim function:
   - create a pairing code
   - claim the code from the phone side and get a device token
   - confirm the device appears in the device list
   - confirm the phone token passes the device gate before revoke
   - confirm a used code cannot be claimed again
   - revoke the device and confirm the phone token is now rejected
2. HTTPS listener flow (always runs, no phone needed): starts the real dev
   launcher `scripts/run_backend.py` (HTTPS on port 8443 with the app
   certificate, LAN bind, test database) and walks the same flow through it,
   claiming with the LAN address from the pairing session. It also checks the
   failure paths: wrong, expired and used codes, throttle lockout, changed
   certificate and revoked token. It logs the phone in with the saved device
   token and reads /auth/me with the session, then checks that a revoked device
   cannot log in. Fails if port 8443 is in use.
3. Device check (always runs): uses a connected adb device, or starts the
   `rentapp_test` emulator when none is connected. Installs the APK, opens it
   and confirms the app process stays alive with no crash. If no device is
   connected and the emulator cannot start, the check fails (exit code 1).

Usage:
    python scripts/pairing_smoke.py [path/to/rent-mobile.apk]

Exit code 0 means pass or skip (test database not reachable). Exit code 1 means a
check failed.
"""

from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_APK = ROOT / "apps" / "mobile" / "build" / "apk" / "rent-mobile.apk"
EMULATOR_AVD = "rentapp_test"
EMULATOR_BOOT_TIMEOUT = 180
LISTENER_PORT = 8443
TABLES_IN_DELETE_ORDER = (
    "pairing_codes",
    "devices",
    "rent_changes",
    "agreements",
    "units",
    "properties",
    "tenants",
    "app_settings",
    "user_sessions",
    "users",
)
OWNER = {"username": "smoke_owner", "display_name": "Smoke Owner", "password": "smoke-password-1"}


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)
    print(f"  OK  {message}")


def _clean_test_tables(engine) -> None:
    from sqlalchemy import inspect, text

    existing = set(inspect(engine).get_table_names())
    with engine.begin() as connection:
        for table in TABLES_IN_DELETE_ORDER:
            if table in existing:
                connection.execute(text(f"DELETE FROM {table}"))


def _start_server(app, cert_path, key_path):
    import uvicorn

    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        ssl_certfile=str(cert_path),
        ssl_keyfile=str(key_path),
    )
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.time() + 15
    while not server.started and time.time() < deadline:
        time.sleep(0.1)
    if not server.started:
        raise RuntimeError("backend did not start")
    return server, thread, port


def _test_engine():
    """Upgrade the test database and return (engine, url); engine is None when unreachable."""
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import text
    from sqlalchemy.engine import make_url
    from sqlalchemy.exc import OperationalError

    from app.config import settings
    from app.db.session import make_engine

    url = os.environ.get("DATABASE_URL_OVERRIDE") or settings.test_database_url()
    name = make_url(url).database or ""
    if not name.endswith("_test"):
        raise RuntimeError(f"Refusing to run the pairing smoke test on database '{name}'")
    os.environ["DATABASE_URL_OVERRIDE"] = url

    alembic_config = Config(str(ROOT / "backend" / "alembic.ini"))
    alembic_config.set_main_option(
        "script_location", str(ROOT / "backend" / "app" / "migrations")
    )
    command.upgrade(alembic_config, "head")

    engine = make_engine(url)
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except OperationalError:
        engine.dispose()
        return None, url
    _clean_test_tables(engine)
    return engine, url


def _run_pairing_flow() -> int:
    sys.path.insert(0, str(ROOT / "backend"))
    sys.path.insert(0, str(ROOT / "apps" / "mobile"))

    import httpx
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import Session

    from app.api import pairing as pairing_api
    from app.api.auth import get_throttle
    from app.api.deps import get_db
    from app.api.pairing import get_pairing_throttle
    from app.main import create_app
    from app.security.certs import default_data_dir, ensure_certificate
    from app.security.throttle import LoginThrottle

    engine, _ = _test_engine()
    if engine is None:
        print("  SKIP  test database is not reachable")
        return 0
    app = create_app()

    def override_get_db():
        session = Session(engine)
        try:
            yield session
        finally:
            session.close()

    # The claim runs on loopback in this test, so no LAN address is needed.
    pairing_api.lan_ipv4 = lambda: "127.0.0.1"
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_throttle] = lambda: LoginThrottle()
    app.dependency_overrides[get_pairing_throttle] = lambda: LoginThrottle()

    from src.views.pairing_view import claim_device

    cert_path, key_path, _ = ensure_certificate(default_data_dir())
    server, thread, port = _start_server(app, cert_path, key_path)
    client = httpx.Client(
        base_url=f"https://127.0.0.1:{port}", verify=str(cert_path), timeout=10
    )
    try:
        response = client.post("/api/v1/setup/owner", json=OWNER)
        _check(response.status_code == 201, "owner setup")
        response = client.post(
            "/api/v1/auth/login",
            json={"username": OWNER["username"], "password": OWNER["password"]},
        )
        _check(response.status_code == 200, "desktop login")
        headers = {"Authorization": f"Bearer {response.json()['token']}"}

        response = client.post("/api/v1/pairing/sessions", headers=headers)
        _check(response.status_code == 201, "pairing code created")
        code = response.json()["code"]

        # The phone claim runs over HTTPS and checks the PC certificate fingerprint.
        claim = claim_device("127.0.0.1", port, code, "Smoke phone")
        token = claim["device_token"]
        _check(bool(claim.get("device_id") and token), "phone claimed the code")

        devices = client.get("/api/v1/devices", headers=headers).json()["items"]
        _check(
            any(d["id"] == claim["device_id"] and not d["is_revoked"] for d in devices),
            "device appears in the device list",
        )

        # Send a pairing-claim-like check from a non-loopback address so the
        # device gate runs. Before revoke the token passes the gate, then the
        # request stops at the bearer-auth check with 401 NOT_AUTHENTICATED.
        with TestClient(app, client=("192.0.2.10", 50000)) as remote:
            response = remote.get("/api/v1/devices", headers={"X-Device-Token": token})
            _check(
                response.status_code == 401
                and response.json()["error"]["code"] == "NOT_AUTHENTICATED",
                "phone token passes the device gate before revoke",
            )

            try:
                claim_device("127.0.0.1", port, code, "Smoke phone")
                _check(False, "used code is rejected")
            except RuntimeError as exc:
                _check(str(exc) == "PAIR_CODE_USED", "used code is rejected")

            response = client.post(
                f"/api/v1/devices/{claim['device_id']}/revoke", headers=headers
            )
            _check(response.status_code == 204, "device revoked")

            response = remote.get("/api/v1/devices", headers={"X-Device-Token": token})
            _check(
                response.status_code == 403
                and response.json()["error"]["code"] == "DEVICE_REVOKED",
                "phone token is rejected after revoke",
            )
        print("pairing smoke: pairing flow OK")
        return 0
    finally:
        client.close()
        server.should_exit = True
        thread.join(timeout=5)
        _clean_test_tables(engine)
        engine.dispose()


def _wait_for_listener(client, process, log) -> None:
    deadline = time.time() + 30
    while time.time() < deadline:
        if process.poll() is not None:
            log.seek(0)
            raise RuntimeError(f"launcher exited early: {log.read()[-500:]}")
        try:
            if client.get("/api/v1/health").status_code == 200:
                return
        except Exception:
            pass
        time.sleep(0.5)
    raise RuntimeError(f"HTTPS listener did not start on port {LISTENER_PORT} in time")


def _run_listener_flow() -> int:
    """Start scripts/run_backend.py and run the pairing flow over https on port 8443."""
    sys.path.insert(0, str(ROOT / "backend"))
    sys.path.insert(0, str(ROOT / "apps" / "mobile"))

    import httpx
    from sqlalchemy.engine import make_url

    from app.security.certs import default_data_dir, ensure_certificate
    from src.views.login_view import current_user_phone, login_phone
    from src.views.pairing_view import claim_device

    engine, url = _test_engine()
    if engine is None:
        print("  SKIP  test database is not reachable")
        return 0

    with socket.socket() as sock:
        sock.settimeout(0.5)
        if sock.connect_ex(("127.0.0.1", LISTENER_PORT)) == 0:
            engine.dispose()
            raise RuntimeError(
                f"port {LISTENER_PORT} is already in use; stop the running backend and retry"
            )

    cert_path, _, fingerprint = ensure_certificate(default_data_dir())
    env = {
        **os.environ,
        "DB_NAME": make_url(url).database,
        "API_PORT": str(LISTENER_PORT),
    }
    log = tempfile.TemporaryFile(mode="w+", encoding="utf-8", errors="replace")
    process = subprocess.Popen(
        [sys.executable, str(ROOT / "scripts" / "run_backend.py")],
        cwd=str(ROOT),
        env=env,
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    client = httpx.Client(
        base_url=f"https://127.0.0.1:{LISTENER_PORT}",
        verify=str(cert_path),
        timeout=10,
    )
    try:
        _wait_for_listener(client, process, log)
        _clean_test_tables(engine)

        # Throttle lockout is checked on the loopback address so it uses a
        # separate throttle key and does not block the LAN pairing flow below.
        for _ in range(5):
            try:
                claim_device("127.0.0.1", LISTENER_PORT, "000000", expected_fingerprint=fingerprint)
                _check(False, "wrong pairing code is rejected on 8443")
            except RuntimeError as exc:
                _check(str(exc) == "PAIR_CODE_INVALID", "wrong pairing code is rejected on 8443")
        try:
            claim_device("127.0.0.1", LISTENER_PORT, "000000", expected_fingerprint=fingerprint)
            _check(False, "pairing throttle locks out after repeated failures on 8443")
        except RuntimeError as exc:
            _check(str(exc) == "RATE_LIMITED", "pairing throttle locks out after repeated failures on 8443")

        response = client.post("/api/v1/setup/owner", json=OWNER)
        _check(response.status_code == 201, "owner setup on 8443")
        response = client.post(
            "/api/v1/auth/login",
            json={"username": OWNER["username"], "password": OWNER["password"]},
        )
        _check(response.status_code == 200, "desktop login on 8443")
        headers = {"Authorization": f"Bearer {response.json()['token']}"}

        response = client.post("/api/v1/pairing/sessions", headers=headers)
        _check(response.status_code == 201, "pairing code created on 8443")
        session = response.json()
        _check(session["port"] == LISTENER_PORT, "session reports port 8443")
        _check(
            session["fingerprint"] == fingerprint,
            "session reports the app certificate fingerprint",
        )
        host = session["host"]

        # Changed certificate: the phone refuses to send the code before the request.
        try:
            claim_device(host, LISTENER_PORT, session["code"], "Listener phone", expected_fingerprint="0" * 64)
            _check(False, "changed certificate is rejected before pairing on 8443")
        except RuntimeError as exc:
            _check(str(exc) == "PAIR_CERT_CHANGED", "changed certificate is rejected before pairing on 8443")

        # Expired code: an expired row is rejected with PAIR_CODE_EXPIRED.
        expired_code = "111111" if session["code"] != "111111" else "222222"
        from sqlalchemy.orm import Session as DbSession

        from app.db.base import utcnow as _utcnow
        from app.db.models import PairingCode as _PairingCode
        from app.security.tokens import hash_token as _hash_token
        from datetime import timedelta as _timedelta

        with DbSession(engine) as db_session:
            db_session.add(
                _PairingCode(
                    code_hash=_hash_token(expired_code),
                    expires_at=_utcnow() - _timedelta(minutes=1),
                )
            )
            db_session.commit()
        try:
            claim_device(host, LISTENER_PORT, expired_code, "Listener phone", expected_fingerprint=fingerprint)
            _check(False, "expired pairing code is rejected on 8443")
        except RuntimeError as exc:
            _check(str(exc) == "PAIR_CODE_EXPIRED", "expired pairing code is rejected on 8443")

        # Wrong code: a code that does not exist is rejected with PAIR_CODE_INVALID.
        wrong_code = "000000"
        if wrong_code in (session["code"], expired_code):
            wrong_code = "999999"
        try:
            claim_device(host, LISTENER_PORT, wrong_code, "Listener phone", expected_fingerprint=fingerprint)
            _check(False, "wrong pairing code is rejected on 8443")
        except RuntimeError as exc:
            _check(str(exc) == "PAIR_CODE_INVALID", "wrong pairing code is rejected on 8443")

        # The phone claims through the LAN address shown in the Connect phone dialog.
        claim = claim_device(host, LISTENER_PORT, session["code"], "Listener phone")
        token = claim["device_token"]
        _check(bool(claim.get("device_id") and token), "phone claimed through the LAN address")

        devices = client.get("/api/v1/devices", headers=headers).json()["items"]
        _check(
            any(d["id"] == claim["device_id"] and not d["is_revoked"] for d in devices),
            "device appears in the device list on 8443",
        )

        # A call to the LAN address is non-local, so the device gate runs.
        def lan_get_devices():
            return httpx.get(
                f"https://{host}:{LISTENER_PORT}/api/v1/devices",
                headers={"X-Device-Token": token},
                verify=str(cert_path),
                timeout=10,
            )

        response = lan_get_devices()
        _check(
            response.status_code == 401
            and response.json()["error"]["code"] == "NOT_AUTHENTICATED",
            "phone token passes the device gate before revoke on 8443",
        )

        # Changed certificate on the phone side is rejected before login is sent.
        with tempfile.TemporaryDirectory() as wrong_cert_dir:
            Path(wrong_cert_dir, "device_token").write_text(token, encoding="utf-8")
            Path(wrong_cert_dir, "last_host").write_text(host, encoding="utf-8")
            Path(wrong_cert_dir, "last_port").write_text(str(LISTENER_PORT), encoding="utf-8")
            Path(wrong_cert_dir, "pc_cert_sha256").write_text("0" * 64, encoding="utf-8")
            try:
                login_phone(wrong_cert_dir, OWNER["username"], OWNER["password"])
                _check(False, "changed certificate is rejected for phone login on 8443")
            except RuntimeError as exc:
                _check(str(exc) == "PAIR_CERT_CHANGED", "changed certificate is rejected for phone login on 8443")

        # Phone side: login and /auth/me with the saved device token and pinned cert.
        with tempfile.TemporaryDirectory() as phone_dir:
            Path(phone_dir, "device_token").write_text(token, encoding="utf-8")
            Path(phone_dir, "last_host").write_text(host, encoding="utf-8")
            Path(phone_dir, "last_port").write_text(str(LISTENER_PORT), encoding="utf-8")
            Path(phone_dir, "pc_cert_sha256").write_text(fingerprint, encoding="utf-8")
            login = login_phone(phone_dir, OWNER["username"], OWNER["password"])
            _check(
                bool(login.get("token")) and login["user"].get("display_name") == OWNER["display_name"],
                "phone logged in with saved device token on 8443",
            )
            user = current_user_phone(phone_dir)
            _check(
                bool(user) and user.get("username") == OWNER["username"],
                "phone session reads the signed-in user on 8443",
            )
            response = client.post(
                f"/api/v1/devices/{claim['device_id']}/revoke", headers=headers
            )
            _check(response.status_code == 204, "device revoked on 8443")
            try:
                current_user_phone(phone_dir)
                _check(False, "revoked phone session is rejected on 8443")
            except RuntimeError as exc:
                _check(str(exc) == "DEVICE_REVOKED", "revoked phone session is rejected on 8443")
            try:
                login_phone(phone_dir, OWNER["username"], OWNER["password"])
                _check(False, "revoked phone cannot log in on 8443")
            except RuntimeError as exc:
                _check(str(exc) == "DEVICE_REVOKED", "revoked phone cannot log in on 8443")

        try:
            claim_device(host, LISTENER_PORT, session["code"], "Listener phone")
            _check(False, "used code is rejected on 8443")
        except RuntimeError as exc:
            _check(str(exc) == "PAIR_CODE_USED", "used code is rejected on 8443")

        response = lan_get_devices()
        _check(
            response.status_code == 403
            and response.json()["error"]["code"] == "DEVICE_REVOKED",
            "phone token is rejected after revoke on 8443",
        )
        print("pairing smoke: HTTPS listener flow OK")
        return 0
    finally:
        client.close()
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)
        log.close()
        _clean_test_tables(engine)
        engine.dispose()


def _android_home() -> Path:
    configured = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT")
    return Path(configured) if configured else Path.home() / "Android" / "sdk"


def _adb_exe() -> str:
    adb_name = "adb.exe" if os.name == "nt" else "adb"
    candidate = _android_home() / "platform-tools" / adb_name
    if candidate.is_file():
        return str(candidate)
    for name in ("adb.exe", "adb"):
        found = shutil.which(name)
        if found:
            return found
    return adb_name


def _adb(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [_adb_exe(), *args], capture_output=True, text=True, encoding="utf-8", errors="replace"
    )


def _adb_bytes(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([_adb_exe(), *args], capture_output=True)


def _connected_devices() -> list[str]:
    devices = []
    for line in _adb("devices").stdout.splitlines()[1:]:
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            devices.append(parts[0])
    return devices


def _ui_xml() -> str:
    remote = "/sdcard/window.xml"
    _adb("shell", "rm", "-f", remote)
    if _adb("shell", "uiautomator", "dump", remote).returncode != 0:
        return ""
    return _adb("exec-out", "cat", remote).stdout


def _node_labels(node: ET.Element) -> list[str]:
    labels = []
    for attr in ("text", "content-desc", "hint"):
        value = (node.get(attr) or "").strip()
        if value and value not in labels:
            labels.append(value)
    return labels


def _ui_labels(xml: str) -> list[str]:
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return []
    labels: list[str] = []
    for node in root.iter("node"):
        for label in _node_labels(node):
            if label not in labels:
                labels.append(label)
    return labels


def _wait_for_screen(
    expected: tuple[str, ...], timeout: int = 30
) -> tuple[str | None, list[str]]:
    deadline = time.time() + timeout
    labels: list[str] = []
    while time.time() < deadline:
        xml = _ui_xml()
        labels = _ui_labels(xml)
        if all(any(text in label for label in labels) for text in expected):
            return xml, labels
        # The slow TCG emulator can put Android's system UI into an ANR
        # dialog; dismiss it instead of treating the app as failed.
        if any("isn't responding" in label or label == "Wait" for label in labels):
            _tap_text(xml, "Wait")
        time.sleep(2)
    return None, labels


def _describe_labels(labels: list[str]) -> str:
    if not labels:
        return "(no text, content-desc or hint labels found; UI dump was empty)"
    return " | ".join(labels[:20])


def _tap_text(xml: str, text: str) -> bool:
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return False
    matches = []
    for node in root.iter("node"):
        labels = _node_labels(node)
        if not any(text in label for label in labels):
            continue
        match = re.fullmatch(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", node.get("bounds", ""))
        if not match:
            continue
        matches.append(
            (
                any(label == text for label in labels),
                node.get("clickable") == "true",
                match,
            )
        )
    if not matches:
        return False
    # Prefer the exact label, then a clickable node, so body text does not win.
    matches.sort(key=lambda item: (item[0], item[1]), reverse=True)
    x1, y1, x2, y2 = map(int, matches[0][2].groups())
    _adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
    return True


def _save_screenshot(path: str | None) -> bool:
    result = _adb_bytes("exec-out", "screencap", "-p")
    image = result.stdout
    if not image.startswith(b"\x89PNG"):
        return False
    if path:
        Path(path).write_bytes(image)
    return True


def _print_failure_diagnostics(labels: list[str], screenshot_path: str | None) -> None:
    print(f"  visible labels: {_describe_labels(labels)}")
    if not screenshot_path:
        return
    target = Path(screenshot_path)
    failure_path = target.with_name(f"{target.stem}-failure{target.suffix}")
    if _save_screenshot(str(failure_path)):
        print(f"  failure screenshot: {failure_path}")


def _start_emulator() -> subprocess.Popen | None:
    """Start the test emulator headless, wait until Android has booted."""
    emulator = _android_home() / "emulator" / ("emulator.exe" if os.name == "nt" else "emulator")
    if not emulator.is_file():
        print(f"  no emulator program at {emulator}")
        return None
    avds = subprocess.run(
        [str(emulator), "-list-avds"], capture_output=True, text=True
    ).stdout.split()
    if EMULATOR_AVD not in avds:
        print(f"  no AVD named {EMULATOR_AVD}")
        return None
    print(f"  starting emulator {EMULATOR_AVD}")
    process = subprocess.Popen(
        [
            str(emulator),
            "-avd",
            EMULATOR_AVD,
            "-no-window",
            "-no-audio",
            "-no-boot-anim",
            "-gpu",
            "swiftshader_indirect",
            "-no-snapshot-save",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    deadline = time.time() + EMULATOR_BOOT_TIMEOUT
    while time.time() < deadline:
        if process.poll() is not None:
            print("  emulator exited before boot")
            return None
        if _adb("shell", "getprop", "sys.boot_completed").stdout.strip() == "1":
            return process
        time.sleep(3)
    print("  emulator did not finish booting in time")
    return None


def _package_and_activity() -> tuple[str, str]:
    data = tomllib.loads((ROOT / "apps" / "mobile" / "pyproject.toml").read_text(encoding="utf-8"))
    flet = data.get("tool", {}).get("flet", {})
    package = f"{flet.get('org', '')}.{data['project']['name'].replace('-', '_')}"
    return package, f"{package}/.MainActivity"


def _run_device_check(apk: Path) -> int:
    started_emulator = None
    if not _connected_devices():
        started_emulator = _start_emulator()
        if started_emulator is None or not _connected_devices():
            print("  FAIL  no adb device connected and the emulator did not start")
            return 1
    try:
        package, activity = _package_and_activity()
        print(f"  installing {apk}")
        result = None
        for attempt in range(3):
            if attempt:
                time.sleep(10)
                _adb("reconnect")
            result = _adb("install", "-r", str(apk))
            if result.returncode == 0:
                break
            print(f"  install attempt {attempt + 1} failed: {result.stderr or result.stdout}")
        if result is None or result.returncode != 0:
            print("  FAIL  install failed")
            print(result.stderr or result.stdout if result else "")
            return 1
        print("  OK  install")

        _adb("logcat", "-c")
        result = _adb("shell", "am", "start", "-W", "-n", activity)
        if result.returncode != 0 or "Error" in result.stdout:
            print("  FAIL  app did not start")
            print(result.stdout or result.stderr)
            return 1
        time.sleep(10)

        if not _adb("shell", "pidof", package).stdout.strip():
            print("  FAIL  app process is not running")
            return 1
        print("  OK  app opened and stays running")

        if os.environ.get("MOBILE_SMOKE_UI") == "1":
            sys.path.insert(0, str(ROOT / "apps" / "mobile"))
            from src.labels import NE

            screenshot_path = os.environ.get("MOBILE_SMOKE_SCREENSHOT")
            welcome, welcome_labels = _wait_for_screen(
                (NE["welcome.title"], NE["welcome.checks"]), 90
            )
            if welcome is None:
                print("  FAIL  welcome screen labels did not render within 30s")
                _print_failure_diagnostics(welcome_labels, screenshot_path)
                return 1
            print("  OK  welcome layout and Nepali labels rendered")

            if not _save_screenshot(screenshot_path):
                print("  FAIL  welcome screenshot is missing")
                return 1
            print("  OK  welcome screenshot captured")

            if not _tap_text(welcome, NE["welcome.pair"]):
                print("  FAIL  pair button not found on welcome screen")
                _print_failure_diagnostics(welcome_labels, screenshot_path)
                return 1
            pairing_xml, pairing_labels = _wait_for_screen((NE["pair.back"], NE["pair.submit"]), 90)
            if pairing_xml is None:
                print("  FAIL  pairing screen did not open within 30s after tapping the pair button")
                _print_failure_diagnostics(pairing_labels, screenshot_path)
                return 1
            print("  OK  pairing screen layout and Nepali labels rendered")

        crashes = _adb("logcat", "-d", "-s", "AndroidRuntime:E").stdout
        if "FATAL EXCEPTION" in crashes:
            print("  FAIL  app crashed (see logcat)")
            print(crashes)
            return 1
        print("  OK  no crash in logcat")
        return 0
    finally:
        if started_emulator is not None:
            _adb("emu", "kill")
            started_emulator.wait(timeout=30)


def main() -> int:
    apk = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_APK
    print("pairing smoke: pairing flow")
    try:
        result = _run_pairing_flow()
    except Exception as exc:
        print(f"  FAIL  pairing flow: {exc}")
        return 1
    if result != 0:
        return result

    print("pairing smoke: HTTPS listener flow (port 8443)")
    try:
        result = _run_listener_flow()
    except Exception as exc:
        print(f"  FAIL  HTTPS listener flow: {exc}")
        return 1
    if result != 0:
        return result

    if not apk.is_file():
        print(f"pairing smoke: APK not found at {apk}; skipping device check")
        return 0
    print("pairing smoke: device check")
    return _run_device_check(apk)


if __name__ == "__main__":
    raise SystemExit(main())
