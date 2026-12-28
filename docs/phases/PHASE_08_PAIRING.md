# Phase 8 — QR Pairing and the Secure Phone Link

Requirements: **PAIR-01…05**, **SEC-02** (encrypted and pinned transport), **SEC-03** (verify), **SEC-04** (pairing throttle), **SET-06**, **SET-07**, **USR-05**, **GEN-02** (real use).
Switch-over: the API moves from `http://127.0.0.1:8000` to **HTTPS `https://…:8443`** with the app's own certificate. Plain HTTP is retired. Dev stays on loopback; LAN binding happens only when `allow_lan` is on.
Estimated time: 12–16 hours (the largest phase so far).

---

## A. Phase overview

**What is built (one connected flow):**

On the PC (backend):
- A **certificate** generated once on first start (self-signed, valid 10 years, SANs: `localhost`, `127.0.0.1`, PC hostname, current LAN IP; marked as its own CA so the desktop can trust it). Files in the data folder, never in Git. A helper computes its **SHA-256 fingerprint** (64 hex chars).
- **HTTPS on port 8443.** Loopback by default. Binds the LAN (`0.0.0.0`) only when `allow_lan` is true (dev: `python scripts/run_backend.py --lan`; packaged: Phase 17).
- New tables via migration `0002_devices_pairing`: `devices` (paired phones) and `pairing_codes` (short-lived codes), and a foreign key `user_sessions.device_id → devices.id`.
- **Device gate completed:** any request from outside the PC must present `X-Device-Token` matching a non-revoked device, else `401 DEVICE_TOKEN_REQUIRED` / `401 DEVICE_REVOKED`.
- Endpoints: create a pairing session (code + QR payload), poll its status, claim (phone, no login yet), list devices, revoke a device (also ends its sessions), create a reconnect payload, and `GET /settings/server-info` (LAN IP, port, fingerprint, `allow_lan`, whether the server is actually bound on the LAN).

On the PC (desktop app):
- Talks HTTPS to `https://127.0.0.1:8443`, trusting the app certificate file (no browser warnings, no "ignore errors").
- Settings → **Devices**: "Connect mobile device" button → dialog with the **QR code** (drawn from the payload), the same 8-character code typed in `XXXX-XXXX` form, the PC's Wi-Fi address, and a countdown; polls until claimed or expired; on success the phone appears in the list. Device list with name, paired date, last sync ("never" for now) and status. Buttons: **Reconnect** (new QR with the current address, for when the router changes the PC's IP) and **Remove device** (revoke, with confirmation). Helper text explains that "Allow phones on this Wi-Fi" in General settings must be on, and that turning it on or off needs a backend restart (dev: `run_backend.py --lan`).

On the phone (mobile app):
- First screen is now **"Connect to your PC"**: [Scan QR] (if the scanner extension passed in Phase 7) or [Enter code manually] (address like `192.168.1.23:8443`, the 8-character code, and a one-time fingerprint confirmation — see TOFU note below).
- Claim → the phone receives its **device token**, stored in secure storage; the server address and certificate fingerprint are saved locally.
- **Login screen** (username/password, same accounts as the PC) → session token stored in secure storage → simple **Home** screen: "Connected to your PC", your name, server address, buttons "Log out" and "Unpair this phone", and a note that dues, payments, readings and sync arrive in Phase 14 (Phase 8 proves the connection; it does not sync data).
- On restart the app remembers the pairing and the login (calls `/auth/me` with both tokens).
- **Reconnect:** scanning (or typing the address of) a reconnect QR updates the saved address after checking the fingerprint still matches; no new pairing, no new login.
- Revoked from the PC → the phone's next request gets 401 `DEVICE_REVOKED` → the app returns to "Connect to your PC" and clears its stored tokens (local data stays readable later).

**Why this phase is necessary:** it is the only door between phone and PC. After this phase, adding phone features (Phase 14) means using an already-secure, already-paired channel. The security design (short-lived code, hashed tokens, pinned certificate, revocable device) is implemented and tested once, here.

**After this phase you can:** explain HTTPS certificates and pinning in plain words; pair each of your phones in under a minute; log in on the phone; revoke a lost phone; reconnect after the PC's Wi-Fi address changes; and read the device list with its last-sync column.

---

## B. Learning objectives

### 1. HTTPS and certificates, in plain words

- **Meaning:** HTTPS wraps each connection in encryption and asks the server to show a certificate. Normally a public authority signs certificates and the client trusts that authority. On a home Wi-Fi we have no authority, so both apps use the PC's **own** certificate and trust it directly: the desktop trusts the certificate file; the phone trusts only the **fingerprint** (a SHA-256 hash of the certificate) that it learned at pairing. A wrong or changed certificate fails the check before any password is sent.
- **Where used:** uvicorn serves HTTPS with `ssl_certfile`/`ssl_keyfile`; desktop `httpx` verifies the certificate file; phone client compares the live certificate's fingerprint with the stored one.
- **Compare:** like a self-signed certificate with SSH-style "known host" pinning; `fetch` in the browser would show a warning unless trusted, which is why the apps use their own clients.
- **Fingerprint example** (how a fingerprint is computed from a certificate file):

```python
import hashlib

from cryptography import x509


def cert_fingerprint(pem_path: str) -> str:
    cert = x509.load_pem_x509_certificate(open(pem_path, "rb").read())
    return hashlib.sha256(cert.public_bytes(__import__("cryptography.hazmat.primitives.serialization").hazmat.primitives.serialization.Encoding.DER)).hexdigest()
```

(In the real code import `Encoding` properly; the point is: read the certificate, take its DER bytes, SHA-256, lowercase hex. The fingerprints on the desktop screen and on the phone must match character for character.)

### 2. Two credentials on the phone: device token and session token

- **Meaning:** the **device token** says "this is a phone that was paired with me by someone at my PC"; it does not say who the user is. The **session token** (from `/auth/login`) says "this is Sita". A request from the phone carries both; the desktop (loopback) only needs a session. Revoking a device kills the device token **and** all sessions tied to that device.
- **Where used:** `X-Device-Token` header + `Authorization: Bearer` header; `user_sessions.device_id`.
- **Compare:** device token ≈ a "remember this device" cookie or a machine certificate; session token ≈ an ordinary login cookie.

### 3. Short-lived, single-use pairing codes

- **Meaning:** the desktop creates an 8-character code (alphabet without `0/O/1/I`, stored only as a SHA-256 hash) with a 2-minute expiry. The phone sends the code once; the server checks it exists, is unused and unexpired, creates the device and token, and marks the code used. Any reuse or late use fails. Claim attempts are throttled (5 per minute per address).
- **Where used:** `pairing_codes`, `POST /pairing/sessions`, `POST /pairing/claim`.
- **Compare:** a one-time login link; the code is a temporary secret that becomes useless in two minutes.

### 4. A phone HTTP client with certificate pinning, standard library only

- **Meaning:** on Android we avoid extra HTTP libraries, so the phone client uses `urllib.request`/`http.client` with an `ssl` context that does **not** use the system CAs (our certificate is self-signed) and a custom `HTTPSConnection.connect()` that: connects, grabs the server certificate bytes (`sock.getpeercert(binary_form=True)`), computes SHA-256 and **refuses** the connection unless it equals the stored fingerprint. That gives real encryption and pins the exact server.
- **Where used:** `apps/mobile/src/api_client.py`.
- **Complete example** (works on a PC when run against the test HTTPS server):

```python
import hashlib
import http.client
import ssl


class PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host, port, fingerprint, *, timeout=10):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False          # identity is proven by the pin instead
        context.verify_mode = ssl.CERT_NONE
        super().__init__(host, port, timeout=timeout, context=context)
        self._expected = fingerprint.lower()

    def connect(self):
        super().connect()
        der = self.sock.getpeercert(binary_form=True)
        actual = hashlib.sha256(der).hexdigest()
        if actual != self._expected:
            self.close()
            raise ssl.SSLCertVerificationError("Certificate fingerprint mismatch")
```

Why not `verify_mode=CERT_REQUIRED` with the cert file on the phone? Because the phone's system trust store rejects a self-signed cert; checking the fingerprint yourself is the pinning the design chose (SEC-02).

### 5. Manual entry and the fingerprint (TOFU)

- **Meaning:** scanning the QR gives the phone the fingerprint automatically. When a code is typed by hand, the phone has the address and the code but not the fingerprint. Rule **D-24 (TOFU = trust on first use)**: the phone connects, reads the certificate fingerprint it sees, shows it on screen in grouped characters, and the person compares it with the fingerprint shown on the desktop "Devices" screen; only after pressing "They match" does the phone save it and send the code. After that it is a normal pin.
- **Where used:** Pair screen manual path ONLY; reconnect always compares against the already-saved fingerprint (no TOFU).

### 6. Binding changes and settings that need a restart

- **Meaning:** the server chooses its listening address at start. Turning `allow_lan` on in settings changes the database, not the running listener; the backend must be restarted to bind `0.0.0.0`. The server-info endpoint reports both the setting and whether it is actually bound on the LAN, so the screens can show "Restart the backend to finish" instead of confusing "not reachable" errors.
- **Where used:** `run_backend.py` dev helper (`--lan`), `backend_runner.py` (packaged path, Phase 17 uses the setting at start), Settings → Devices hints.
- **Compare:** like changing a Laravel `.env` value: config is read at boot.

---

## C. Prerequisites

- Phase 7 is **Done** with S1 passing on your phones (at least 2 phones paired targets are available), permission to install APKs, and the scanner verdict recorded (extension working, or manual code only).
- Phase 6 is **Done**: desktop shell, login, settings.
- `flet build apk` works on this PC (toolchains installed in Phase 7).
- Phones and PC are on the same home Wi-Fi (not a guest network with "client isolation").
- Backup first: `python scripts/backup_dev.py` from `<repo>` in `.venv`.

---

## D. Environment preparation

| Step | Where | Action / command | Expected |
|---|---|---|---|
| 1 | phone | Settings → Wi-Fi → confirm same network name as the PC (Windows: Wi-Fi icon → connected network name) | same home Wi-Fi |
| 2 | `<repo>` | `.venv` active: `python scripts/check_env.py`; `python -m pytest -q` | ALL GOOD; baseline tests pass |
| 3 | `<repo>` | `python scripts/backup_dev.py` | backup file printed |
| 4 | PC | Find your Wi-Fi IPv4 address: `ipconfig` → under the Wi-Fi adapter, "IPv4 Address" (e.g. `192.168.1.23`) | record it for comparison later |
| 5 | Windows | When the backend first binds the LAN and Windows Defender Firewall asks, allow on **Private** networks only (not Public). If no prompt appears, allow TCP 8443 on the Private profile via the firewall prompt shown by Agent 2's docs or ask Agent 1 in Phase 17's rule | phone can reach the PC on port 8443 |
| 6 | any | After this phase, dev commands change to HTTPS: dev backend is `python scripts/run_backend.py` (loopback) or `python scripts/run_backend.py --lan` (with phones); desktop base URL becomes `https://127.0.0.1:8443` | — |

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 8 — QR pairing and secure phone link)
Switch the API to HTTPS on 8443 with an app-generated certificate; add devices, pairing codes, pairing/claim/devices/reconnect/server-info endpoints with tests; bring the desktop onto HTTPS and add the Devices section (QR dialog, device list, revoke, reconnect); build the phone pairing, login and connected-home screens with a stdlib-only pinned HTTPS client and secure token storage. Manual code entry (with TOFU fingerprint confirmation, decision D-24) must work whether or not the QR scanner works.

Requirements covered: PAIR-01..05, SEC-02, SEC-03 (verify), SEC-04 (pairing throttle), SET-06, SET-07, USR-05, GEN-02 (real use).

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §4.2–4.3 (network, address changes), §5.3 (devices, pairing_codes, user_sessions), §7 (auth), §8 (QR pair flows, payload, pinning, reconnect, revocation, failure codes), §9.1 (ownership)
- docs/REQUIREMENTS.md: PAIR-01..05, SEC-02, SEC-03, SEC-04, SET-06, SET-07, USR-05, GEN-02
- docs/DECISIONS.md: D-06, D-07, D-14, D-23; W-01 (labels dictionary structure), W-04
- docs/phases/PHASE_08_PAIRING.md sections B and F
- docs/CERT note: none yet — this phase creates it; document in docs/DEVELOPMENT_SETUP.md

Assumed state: Phases 0–7 Done. Backend on plain http://127.0.0.1:8000; tests green. Desktop at apps/desktop (Flet 1.2; HTTP base http://127.0.0.1:8000; settings screen; labels.py). Mobile at apps/mobile (Flet 1.2; welcome/diagnostics; local_db.py with meta table; SecureStorage usage proven or fallback recorded in Phase 7 — check docs/PHASE_PROGRESS.md and TROUBLESHOOTING for the S1 result before choosing secure-storage code). Phones are Android 10+ (API 29). qrcode/Pillow are not installed yet.

## 3. Allowed dependencies (exact list, no others)
- Backend: none new (cryptography already installed Phase 4).
- Desktop: qrcode and Pillow (for drawing the QR PNG). Pin both with == in requirements.txt.
- Mobile: none new beyond Phase 7 state. The phone HTTPS client uses the Python standard library only (http.client, ssl, urllib, json, hashlib). Do not add httpx/requests to apps/mobile.
- If the scanner extension was dropped in Phase 7, do not add it now; manual entry is the supported path on the phone and Scan QR shows a clear "Scanner not available — enter code manually" message.

## 4. Files to create or modify

### Backend
Create: backend/app/security/certs.py (ensure_certificate(data_dir) -> (cert_path, key_path, fingerprint_hex): generate a self-signed certificate once if missing; if present verify fingerprint; parameters: ECDSA P-256 or RSA 2048+, validity 10 years, basicConstraints CA:TRUE, keyUsage keyCertSign+digitalSignature, SANs: DNS localhost, DNS <hostname>, IP 127.0.0.1, IP <current LAN IP(s)>; store cert.pem/key.pem under <data_dir>/certs with restrictive permissions where the OS allows; fingerprint = sha256 of DER, lowercase hex; function current_lan_ipv4() picking the primary non-loopback IPv4 or None; function format_code() for the pairing code alphabet "ABCDEFGHJKMNPQRSTUVWXYZ23456789" 8 chars shown as XXXX-XXXX; normalize_code(text) uppercases and strips spaces/hyphens; hash_code(code) -> sha256 hex).
backend/app/api/pairing.py (sessions create/poll, claim, reconnect-session), backend/app/api/devices.py (list, revoke), extend backend/app/api/settings.py or new backend/app/api/server.py for GET /settings/server-info, backend/app/schemas/pairing.py, backend/app/schemas/devices.py, scripts/run_backend.py (dev launcher: ensures certificate, starts uvicorn over HTTPS; host 127.0.0.1 by default, 0.0.0.0 with --lan; port from settings; --reload default on; prints the URL and that phones need --lan), backend/tests/test_tls.py, backend/tests/test_pairing.py, backend/tests/test_devices.py, backend/tests/test_device_gate.py.
Modify: backend/app/db/models.py (Device, PairingCode; user_sessions.device_id gets FK devices.id), new Alembic revision 0002_devices_pairing (create devices and pairing_codes; add FK on user_sessions.device_id; downgrade reverses; never edit 0001), backend/app/config.py (api_port default 8443 now; API_HOST default 127.0.0.1; DATA_DIR default backend/data for dev; certificate paths derived from DATA_DIR), backend/app/api/deps.py (device gate: non-loopback requires valid X-Device-Token against devices.token_hash not revoked; attach request.state.device; errors 401 DEVICE_TOKEN_REQUIRED and 401 DEVICE_REVOKED; claim endpoint is the only route allowed without a device token from non-loopback), backend/app/api/auth.py (login: when a valid device token is present, store user_sessions.device_id), backend/app/api/health.py (keep), backend/app/main.py (mount new routers; serve nothing over plain HTTP), backend/tests/conftest.py (tests now use the test app over HTTP client without TLS — TestClient does not need HTTPS; keep device-gate tests by faking non-loopback as in Phase 5 tests), .gitignore (backend/data/), docs/API_DOCUMENTATION.md, docs/DEVELOPMENT_SETUP.md (HTTPS dev flow, run_backend.py commands, cert location/fingerprint how to view, firewall note for Private network, phone pairing steps incl. gateway requirement), docs/SCHEMA? (DATABASE_SCHEMA.md: add the two tables + FK), docs/TROUBLESHOOTING.md, docs/CHANGELOG.md, requirements.txt (qrcode, Pillow pinned).

Pairing contract:
- POST /api/v1/pairing/sessions (auth, desktop, loopback or paired device): requires allow_lan setting true (409 LAN_DISABLED otherwise, params hint) and returns 409 LAN_NOT_BOUND when allow_lan is true but the running server is not bound to a LAN address (config api_host is loopback — the runner sets this; expose a runtime value the app can read, e.g. settings/api_host in app state) with a message that the backend must be restarted with LAN enabled; if no LAN IPv4 found -> 409 NO_LAN_ADDRESS. On success: create pairing_codes row (purpose 'pair', code_hash, expires_at = now + 120 s, created_by), return 201 {session_id, host, port, code (formatted XXXX-XXXX), fingerprint, expires_at, payload} where payload is exactly {"v":1,"h":host,"p":port,"c":code,"f":fingerprint,"e":unix_expiry}. Only ONE active (unused, unexpired) session at a time per call is required; creating a new one invalidates older unused ones (set used_at). Never log or return the code hash.
- GET /api/v1/pairing/sessions/{id} (auth): 200 {status: "pending"|"claimed"|"expired", device_id, device_name, claimed_at} or 404.
- POST /api/v1/pairing/claim (no session auth; allowed from non-loopback without device token; throttled 5 requests per minute per client address -> 429 RATE_LIMITED with retry_after_seconds; body {code, device_name}): normalize code, hash, find pairing_codes row by hash; missing -> 400 PAIR_CODE_INVALID; used_at set -> 400 PAIR_CODE_USED; expires_at <= now -> 400 PAIR_CODE_EXPIRED; device_name 1..60 chars -> 422 otherwise. Success in ONE transaction: create devices row (name, random token = secrets.token_urlsafe(32), token_hash = sha256 hex, paired_at now), set pairing_codes.used_at=now, return 201 {device_id, device_token} (raw token only here, never stored raw).
- GET /api/v1/devices (auth): {items:[{id, name, paired_at, last_sync_at, is_revoked, revoked_at}], total} ordered by paired_at.
- POST /api/v1/devices/{id}/revoke (auth): 404 DEVICE_NOT_FOUND unknown; sets is_revoked, revoked_at, and revokes all user_sessions with device_id=id; idempotent 204 if already revoked.
- POST /api/v1/devices/{id}/reconnect-session (auth): 404 unknown, 400 DEVICE_REVOKED if revoked, 409 LAN_DISABLED / LAN_NOT_BOUND / NO_LAN_ADDRESS as above; returns 200 {payload: {"v":1,"h":host,"p":port,"f":fingerprint,"reconnect":true}}.
- GET /api/v1/settings/server-info (auth): {lan_ip, port, fingerprint, allow_lan, lan_bound (true when the process is bound to a LAN address), server_name (PC hostname)}.
- Security rules: claim does not reveal whether the code exists vs expired beyond the defined codes? Simplicity: use the three codes as specified (acceptable for a home LAN); keep throttle. No raw tokens in logs/responses other than the two single-issue responses. Revocation and device gate tests per below.

### Desktop (apps/desktop)
Modify: src/config.py (API base URL default https://127.0.0.1:8443; cert path from RENTAPP_CERT_FILE or the repo backend/data/certs/cert.pem in dev), src/api_client.py (https base, verify with the certificate PEM so hostname 127.0.0.1 matches the SAN; ApiUnreachable on TLS/connection errors with a clear message; new methods: server_info(), create_pairing_session(), pairing_session(id), list_devices(), revoke_device(id), reconnect_session(id)), src/backend_runner.py (uvicorn with ssl_certfile/ssl_keyfile; host = 0.0.0.0 when allow_lan setting true at start else 127.0.0.1; still dev-path-guarded by RENTAPP_EXTERNAL_BACKEND), src/labels.py (all new strings EN), src/views/settings_view.py (add a Devices section: allow_lan helper text explains restart), new src/views/devices_view.py (Devices page content: list, Connect mobile device button, dialog with QR + code + address + countdown + status, Reconnect dialog, revoke confirm dialog), src/views/shell_view.py (Devices reachable: put a Devices entry in the rail OR under Settings as a sub-tab — choose the simpler; state which), src/state.py if needed.
Desktop behaviour: "Connect mobile device": if allow_lan off -> hint dialog "Turn on 'Allow phones on this Wi-Fi' in General settings, save, then restart the backend (python scripts/run_backend.py --lan in dev)." If LAN_NOT_BOUND -> same restart hint. Else show dialog: QR image (PNG bytes from qrcode of payload, shown via base64 ft.Image), the code in large text (e.g. "K7M4-2QPD"), the address "192.168.1.23:8443", expiry countdown (refresh every second, stop at 0 -> show expired state with a New code button), poll status every 2 s via page.run_thread/run_task (no UI blocking): pending -> show hint "Waiting for the phone…"; claimed -> close dialog, refresh device list, show success message; expired -> expired state. Dialog closed -> stop polling. Device list: name, paired date (AD for now), last sync ("Never" or date), status Active/Revoked; buttons Reconnect (only active devices; shows QR dialog for the reconnect payload with a short instruction "Scan this on the phone to reconnect after the PC address changed") and Remove (confirm dialog -> revoke -> refresh). Server-info line at top of Devices: current Wi-Fi address, port, fingerprint (shortened display with full value selectable/copyable), LAN on/off.

### Mobile (apps/mobile)
Create: src/api_client.py (stdlib-only PinnedHTTPS as in section B; class MobileApi(base_url, fingerprint, device_token=None, session_token=None): request(method, path, json) returning (status, data) or raising ApiError(code, params, message, status) / PinnedCertError / Unreachable; methods health(), claim(code, device_name), login(username, password), me(), logout(), and later sync hooks), src/pairing.py (pure functions: build_base_url(host_port_text) validating host[:port] with default 8443, normalize/validate code format XXXX-XXXX, state helpers), src/secure_store.py (wrapper over the Phase 7 secure-storage mechanism for keys "device_token", "session_token", plus non-secret settings in SQLite meta: server_url, cert_fingerprint), src/views/pair_view.py, src/views/phone_login_view.py, src/views/phone_home_view.py, tests/test_pairing_phone.py (pure tests: URL parsing/validation, code normalization validation, fingerprint format validation).
Modify: src/app.py (startup flow: read meta+secure store: paired + logged in -> verify /auth/me -> home; paired not logged in -> login; else pair view; global handling of DEVICE_REVOKED -> clear tokens, pair view, message), src/views/welcome_view.py (becomes the pair view or is replaced), src/views/diagnostics_view.py (keep reachable from pair/login screens via a small "Device checks" link), src/storage.py/local_db.py (ensure meta keys used; add ensure_meta_defaults if needed), src/labels.py (EN+NE strings for the new screens), apps/mobile/README.md, docs updates via prompt shared list.
Phone behaviour:
- Pair view: app name, "Connect to your PC" heading, buttons [Scan QR] (only if scanner works in this build; otherwise shows a message pointing to manual entry) and [Enter code manually]. Manual form: address field (placeholder "192.168.1.23:8443"), code field, [Continue]: phone connects to https://<address>/api/v1/health with no pin yet, reads the certificate fingerprint from the TLS handshake, shows a TOFU panel "Check this matches the fingerprint on your PC: <fingerprint grouped in 4s>" with buttons [They match — continue] / [Cancel]. On match: save fingerprint tentatively, POST /pairing/claim {code, device_name} (device_name = "Phone" + model if the platform gives it, else a user-editable default field "Phone name" prefilled e.g. "Mobile 1"; 1..60 chars), on 201 store device_token in secure store, server_url and cert_fingerprint in meta, go to login. Errors shown in the current language by code: PAIR_CODE_INVALID, PAIR_CODE_EXPIRED, PAIR_CODE_USED, RATE_LIMITED (seconds), Unreachable ("Is the PC on and the backend running? Same Wi-Fi?"), PinnedCertError. Scan path (when available): parse the QR JSON {v,h,p,c,f,e}; reject v!=1; send directly with pin = f (no TOFU panel). Expired e -> show expired message and ask to generate a new code on the PC.
- Phone login view: username, password, server line "Connected to <host>:<port>"; POST /auth/login with X-Device-Token; store session token in secure store; go home. Errors: INVALID_CREDENTIALS, USER_DISABLED, RATE_LIMITED, DEVICE_REVOKED (handle globally), Unreachable.
- Phone home view: "Connected to <PC server_name/address>", logged-in user display name, "Pairing OK · Login OK"; text "Dues, payments and sync arrive in Phase 14."; buttons [Log out] (POST /auth/logout best effort, clear session token, go to login) and [Unpair this phone] (clear device+session tokens, server_url, fingerprint; go to pair view). Small link to device checks.
- Reconnect: reachable from the pair view caption or the phone home ("PC address changed?"): Scan reconnect QR (if scanner available; payload has reconnect:true: compare f with the stored fingerprint, MUST equal, then save new h:p, verify /auth/me with existing tokens, go home) or type new address (connect, read live fingerprint, compare with stored — MUST equal, then save and verify). Never TOFU on reconnect. If /auth/me fails with DEVICE_REVOKED -> pair view.
- No data sync in this phase; last_sync_at stays null on the desktop (shown as "Never"). The desktop updates nothing here.

## 5. Out of scope — do not build
Data sync, snapshot tables filling, dues/payments/readings screens, background sync, push notifications, status polling of devices' online state, fingerprint rotation, TLS on anything other than the API listener (MySQL stays 127.0.0.1 — verify), Windows packaging/firewall automation (Phase 17), QR scanning if it was dropped in Phase 7, desktop server process auto-restart when allow_lan changes (show the restart hint only), changes to rentcore (none), changes to payments/dues (later phases).

## 6. Tests
Backend (rentdb_test; TestClient for HTTP; fake non-loopback helper as in Phase 5):
- test_tls.py: ensure_certificate creates both files, second call reuses them and returns same fingerprint; fingerprint equals sha256(DER); cert has SAN 127.0.0.1; format_code gives 8 chars from the alphabet with dash; normalize_code handles lower case/spaces/dashes; hash_code is 64 hex.
- test_pairing.py: session create requires auth (401); LAN_DISABLED when allow_lan false; with allow_lan true and runtime lan host flag simulated -> 201 payload keys v,h,p,c,f,e correct, code stored only as hash, expires_at ≈ now+120 s; poll shows pending; claim with correct code -> 201 with token (raw token not present in DB; stored hash matches sha256(token)); poll now claimed with device name; second claim same code -> 400 PAIR_CODE_USED; unknown code -> PAIR_CODE_INVALID; expired (insert row with past expiry) -> PAIR_CODE_EXPIRED; claim throttling: 6th attempt in a minute -> 429 (injectable clock as in Phase 5); new session invalidates older unused session (old code claim -> PAIR_CODE_USED or INVALID, state which).
- test_device_gate.py: non-loopback request without X-Device-Token -> 401 DEVICE_TOKEN_REQUIRED; with valid token -> passes gate (e.g. /health or /auth/login reachable; use a route that needs session to check 401 vs 200 accordingly — /health is open, so test on /api/v1/settings expecting 401 NOT_AUTHENTICATED after gate passes); with revoked device token -> 401 DEVICE_REVOKED; claim is reachable from non-loopback without device token.
- test_devices.py: list after pairing shows device with last_sync_at null; revoke sets revoked_at; revoking also revokes sessions with that device_id (login with device token then revoke -> old session token gets 401); revoke unknown -> 404; reconnect-session returns payload with v,h,p,f,reconnect true and no code; reconnect for revoked -> 400 DEVICE_REVOKED; login with device token stores device_id on the session; server-info returns fields (fingerprint matches cert helper; lan_bound reflects runtime config).
- Keep all earlier tests passing (update tests that assume port 8000/base URL or plain HTTP only where they assert the base URL; TestClient tests do not care about TLS).
Phone pure tests (apps/mobile/tests/test_pairing_phone.py): build_base_url accepts "192.168.1.23", "192.168.1.23:8443", "https://192.168.1.23:8443" -> https URL with port 8443; rejects empty, spaces, non-IP/name garbage, ports out of range; code validation accepts "K7M4-2QPD" and "k7m42qpd", rejects wrong length/alphabet; fingerprint validation accepts 64 lowercase hex and normalizes uppercase; grouped fingerprint formatting equals expected; (if feasible) a local TLS test: generate a self-signed cert in the test, run a tiny https server on 127.0.0.1 in a thread, assert PinnedHTTPS succeeds with the right fingerprint and raises PinnedCertError with a wrong one — this is the key pinning test; implement with stdlib ssl + http.server.
Manual checks (you do, then the owner repeats on the phones; paste results):
- Backend: `python scripts/run_backend.py` from <repo> (loopback HTTPS): desktop on https://127.0.0.1:8443 starts, logs in, Settings shows values.
- Pairing on PC only is not possible (claim from loopback is allowed: you can simulate the phone with a small python script using PinnedHTTPS or curl --cacert? curl -k disables verification — instead write a tiny test script under scripts/ using the mobile api client functions; label it clearly and do NOT keep test scripts in the repo unless the owner wants them; if you use one, put it in apps/mobile/tests/manual_claim_demo.py and say so). Record the simulated claim result.
- Real phones (awaiting the owner; state clearly in the handover what the owner must do): turn allow_lan on in desktop Settings; restart backend with `python scripts/run_backend.py --lan`; desktop Connect mobile device -> QR; on each of 2 phones: install new APK (flet build apk from apps/mobile), pair via Scan QR (if available) or manual code + TOFU check, log in; close and reopen the app -> still logged in; on desktop the device list shows each phone; reconnect test: change the phone's saved address by producing a Reconnect QR on desktop after (optionally) reconnecting; revoke one phone on desktop -> that phone returns to pair view on next action; other phone unaffected. Paste the owner's reported results into the handover as "awaiting owner" until Agent 1 collects them.
Commit with message "Phase 8: HTTPS, QR pairing, device tokens and phone login"; working tree clean; no cert/key files, no backend/data, no build output committed.

## 7. Acceptance criteria (Agent 1 will check each)
- Cert generation/verification, HTTPS dev runner, device gate, all listed endpoints and error codes implemented as §4 specifies; tests §6 written and passing; earlier tests still pass; requirements.txt adds only qrcode and Pillow.
- No plain HTTP listener remains; MySQL untouched (still 127.0.0.1); server binds loopback unless LAN enabled; cert/key/data folder git-ignored; no secrets logged.
- Desktop: HTTPS with certificate verification (no verify=False), Devices UI complete (QR, code, countdown, polling, list, reconnect, revoke confirm, restart hints), all strings in labels.py.
- Phone: stdlib-only pinned client with the fingerprint test passing; pair (scan + manual TOFU), login, home, logout, unpair, reconnect (pin must match), restart persistence, global DEVICE_REVOKED handling; tokens in secure storage, not in SQLite; labels EN+NE.
- Manual walk + owner phone results recorded (phase DONE only after at least 2 real phones are paired, log in, and revoke is shown working on one of them); docs updated; no Agent 1 document changed by Agent 2; commit exists.
- Decisions recorded for Agent 1: TOFU note confirmed (D-24), which secure-storage mechanism worked on the phones, scanner availability used by the pair screen.

## 8. Out-of-scope edits
Do not change: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, docs/phases/*, packages/rentcore/*, lessons/*, scripts/check_env.py, scripts/seed_dev.py, scripts/backup_dev.py, scripts/restore_dev.py, migration 0001.

## 9. Commands you may run
From the repository root with .venv active: pip install qrcode Pillow (pin), python -m pytest -q, python scripts/run_backend.py [--lan] (stop before finishing), git ..., python scripts/check_env.py, python scripts/backup_dev.py. From apps/mobile: flet build apk (report output path/size), python tests scripts as needed. Do not bind LAN without the owner's consent message; do not touch rentdb; do not push or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections, "none" where it applies) with exact outputs, the list of manual checks done and those awaiting the owner, and the phone-device table template for the owner to fill. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md (for example, a Flet API needed for secure storage is unavailable), stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### The pairing sequence, with what lives where

```
Desktop "Connect mobile device" button
  -> POST /pairing/sessions            (session token, loopback)
     server: code = XXXX-XXXX (random, 8 chars), store sha256(code), expires = now+120s
     returns: host, port, code, fingerprint, payload {...}
  -> desktop draws QR from payload (qrcode lib) and shows code + address + countdown
Phone "Scan QR" (or manual: address + code + TOFU fingerprint confirm)
  -> connects HTTPS to host:port, REQUIRES peer cert sha256 == fingerprint
  -> POST /pairing/claim {code, device_name}     (no login; throttled)
     server: check hash exists, unused, not expired -> create device + token (stored hashed)
     returns: device_token (once)
  -> phone: device_token -> SecureStorage; server_url + fingerprint -> SQLite meta
  -> POST /auth/login {username, password}   headers: X-Device-Token
     server: verifies password, creates session with device_id
     returns: session token (once) -> SecureStorage
  -> phone home: "Connected · Login OK"
Desktop polls GET /pairing/sessions/{id} every 2 s -> claimed + device name -> list refresh
```

### Files and their jobs

- `backend/app/security/certs.py` — one place for certificate creation, fingerprint and LAN IP. Run at backend start (and by `run_backend.py`). The private key never leaves the PC's data folder.
- `backend/app/api/deps.py` — the **device gate** now really checks tokens: hash the header value, look up `devices` by `token_hash`; revoked → `DEVICE_REVOKED`; unknown/missing → `DEVICE_TOKEN_REQUIRED`; ok → the request continues with `request.state.device`. The claim route is the single deliberate exception.
- `backend/app/api/pairing.py` — session create/poll, claim (the only route that hands out a device token), reconnect payload. All state changes in one transaction each.
- `backend/app/api/devices.py` — list and revoke. Revoke = set flags + kill that device's sessions; that single rule is what makes a lost phone harmless.
- `apps/desktop/src/api_client.py` — HTTPS with `verify=<cert.pem>`; hostname checking works because the certificate lists `127.0.0.1`. `ApiUnreachable` now also covers certificate or TLS errors, with a label telling you to check the backend.
- `apps/desktop/src/views/devices_view.py` — the QR dialog: creates the session, renders `qrcode` PNG bytes as an `ft.Image` with a data URI, runs the countdown, polls with a background task, stops on close. The expiry countdown and "New code" button exist because codes live only 2 minutes.
- `apps/mobile/src/api_client.py` — the pinned `HTTPSConnection` from section B plus a small request helper that adds both headers, parses the standard error body, and raises typed errors. Everything else on the phone (pair, login, home) calls this one class.
- `apps/mobile/src/secure_store.py` — the only code that touches secure storage, with keys `device_token`, `session_token`. Non-secret settings (server URL, fingerprint) go to the SQLite `meta` table; if the phone is lost, the device is revoked on the PC and the tokens become useless.
- `apps/mobile/src/app.py` — the startup state machine: unpaired → pair; paired, no session → login; both present → `/auth/me` check → home; any `DEVICE_REVOKED` from any call → clear tokens → pair view with a message.

### Error codes you will meet on screen (and what they mean)

| Code | Where | Meaning / what the UI says |
|---|---|---|
| `LAN_DISABLED` / `LAN_NOT_BOUND` | desktop, creating QR | Turn on "Allow phones on this Wi-Fi", save, restart backend |
| `NO_LAN_ADDRESS` | desktop | PC is not on Wi-Fi/LAN — connect it and retry |
| `PAIR_CODE_INVALID` | phone claim | Code typed wrong — check the code on the PC |
| `PAIR_CODE_EXPIRED` | phone claim | Two minutes passed — make a new code on the PC |
| `PAIR_CODE_USED` | phone claim | This code was already used — make a new code |
| `DEVICE_TOKEN_REQUIRED` / `DEVICE_REVOKED` | phone, any call | This phone is not paired or was removed — pair again |
| `RATE_LIMITED` | both | Too many attempts; wait `retry_after_seconds` |
| Pinned certificate mismatch (client side) | phone | Certificate changed unexpectedly — do not continue; ask Agent 1 (this should never happen on the same PC) |

**Safe to change yourself:** label texts, dialog wording, countdown length display, the order of rows in the device list.
**Do not change without understanding:** certificate parameters and fingerprint format (pinned on phones), the 120-second expiry and single-use rule, hashing of codes and tokens (never store raw), the claim route's throttle, the device gate, the rule that reconnect never runs TOFU (fingerprint must match), and `verify` on the desktop client (never `verify=False`).

---

## G. Execution instructions

**Development startup (two terminals) — new commands**

| Terminal | Folder | Command |
|---|---|---|
| 1 — backend (PC only at first) | `<repo>` | `.venv` active: `python scripts/run_backend.py` (prints `https://127.0.0.1:8443`) |
| 1b — backend with phones | `<repo>` | Stop terminal 1 (Ctrl+C), then `python scripts/run_backend.py --lan` (prints LAN URL too) |
| 2 — desktop | `apps/desktop` | `.venv` active: `$env:RENTAPP_EXTERNAL_BACKEND="1"` then `flet run` |
| — phone app build | `apps/mobile` | `.venv` active: `flet build apk` → `build\apk\app-release.apk`, install on the phones |

What success looks like (first run):
1. First backend start creates `backend/data/certs/cert.pem` and `key.pem`; the printed fingerprint is 64 hex characters.
2. The desktop window opens, logs in (HTTPS now), Settings shows your saved values.
3. Settings → General: switch on "Allow phones on this Wi-Fi", Save. Settings → Devices shows a "restart the backend" hint because the running server is still loopback-only.
4. Stop terminal 1; run `python scripts/run_backend.py --lan`. If Windows Firewall asks, allow **Private** networks.
5. In Devices, the hint is gone: top line shows the Wi-Fi address (e.g. `192.168.1.23:8443`), fingerprint and "LAN: on".
6. Press "Connect mobile device": a dialog appears with the QR, the code `XXXX-XXXX`, the address, and a countdown starting near 2:00.
7. On a phone, open the app: the "Connect to your PC" screen. Scan the QR (or type address + code and confirm the fingerprint shown matches the one on the PC). Within a second or two the PC dialog shows a tick / closes and the phone appears in the device list.
8. On the phone log in with your desktop username and password → home shows "Connected" and your name.
9. Close the phone app fully and reopen → it opens on Home (still logged in).
10. Desktop Devices → Remove → confirm: the phone shows the pair screen the next time it acts (or after reopening); the other phone keeps working.

Stopping: Ctrl+C in terminal 1 and 2; close the phone app. Restarting: run both again; the same certificate and fingerprint are reused, so phones stay paired. After any change to `allow_lan`, a backend restart is required (desktop says so).

**Common errors and fixes**

| What you see | Cause | Fix |
|---|---|---|
| Desktop: "Cannot reach the server" after the upgrade | Backend still running the old way (HTTP 8000) or stopped | Stop the old terminal; start `python scripts/run_backend.py`; desktop base URL was updated by Agent 2 |
| Desktop: TLS/certificate verification error | Certificate missing, or desktop points at the wrong cert path | Check `backend/data/certs/cert.pem` exists (regenerate by starting the backend after deleting the certs folder ONLY if no phone is paired yet — otherwise phones must be re-paired); confirm `RENTAPP_CERT_FILE` / dev default path |
| Backend: `[Errno 10048] address already in use` on 8443 | Old backend or another program on 8443 | Find the old terminal and Ctrl+C; `Get-NetTCPConnection -LocalPort 8443` shows the owner |
| Devices dialog says restart the backend | `allow_lan` changed but server still bound to loopback (or started without `--lan`) | Save settings, Ctrl+C terminal 1, `python scripts/run_backend.py --lan`, reopen dialog |
| Phone: "Cannot reach the PC" although backend runs with `--lan` | Phone on another network (mobile data / guest Wi-Fi with isolation), wrong address, or firewall blocking 8443 | Same Wi-Fi name on both; re-check address from Devices screen; allow TCP 8443 on Private profile in Windows Firewall; some routers isolate clients — try another Wi-Fi/router |
| Phone: code expired before you finish typing | 2-minute window passed | Generate a new code on the PC (dialog's "New code") and retry |
| Phone shows fingerprint confirmation and they differ | Wrong address (another device on the network) or MITM | Cancel. Do not press "They match". Re-check the address shown on the PC and try again |
| Phone: "Certificate fingerprint mismatch" during reconnect | Saved pin does not match the certificate now served at that address | Make sure the address is your PC and its cert file was not deleted/regenerated. If the PC certificate was regenerated, phones must be removed and paired again |
| Phone: returns to pair screen with a "device removed" message | Revoked on the PC (or database reset) | Press Connect and pair again |
| Pairing works but login says DEVICE_TOKEN_REQUIRED | Phone client did not send `X-Device-Token` after pairing, or token was cleared by reinstall | Report as defect with the request log; reinstalling the app requires pairing again |
| Everything worked yesterday, today the phone can't connect | Router gave the PC a new address | Desktop Devices → Reconnect → scan on the phone (fingerprint must match; login stays). Consider a DHCP reservation for the PC (optional, see ARCHITECTURE §4.3) |
| Certificate files show up in `git status` | Data folder not ignored | `backend/data/` must be in `.gitignore`; never commit keys |

---

## H. Testing and verification checklist

**Automated**
- [ ] `python -m pytest -q` from `<repo>` passes: rentcore, backend (incl. new tls/pairing/devices/device-gate tests and the HTTPS pinning test), mobile pure tests. Paste summary.
- [ ] Test proves: token stored only as hash; used/expired code refused; revoked device → 401 `DEVICE_REVOKED`; revoking ends that device's sessions; reconnect payload has no code; non-loopback without token → 401.

**Functional (PC)**
- [ ] `python scripts/run_backend.py` prints an `https://` URL; `https://127.0.0.1:8443` works only as HTTPS — plain `http://127.0.0.1:8443` fails.
- [ ] `cert.pem`/`key.pem` created once and reused on restart (same fingerprint shown in Devices and printed by backend).
- [ ] Desktop logs in over HTTPS; Settings works; Devices screen lists previously paired phones with last sync "Never".
- [ ] `GET /api/v1/settings/server-info` via `/docs` shows lan_ip, port 8443, fingerprint, allow_lan, lan_bound.
- [ ] Turning allow_lan on shows restart hint until backend restarted with `--lan`; after restart hint disappears and LAN address is shown.

**Functional (phones — at least 2 real phones; record model + Android version + method used: scan or manual)**
- [ ] Phone on the same Wi-Fi pairs (QR scan if available, and manual code + fingerprint match at least once on one phone); device appears on the PC within ~2 s; dialog closes.
- [ ] Phone login works with your account; wrong password shows the mapped message; 6 wrong tries show the rate-limit message with seconds.
- [ ] Home screen shows connected + your name; Log out returns to login; logging in again works without re-pairing.
- [ ] Close and reopen the phone app: still on Home (no re-login).
- [ ] Unpair this phone on the phone: returns to pair screen; desktop still lists the device until removed there (state this expected behaviour clearly in the handover) — OR removing on the phone also informs the desktop? (Not required; keep simple and document.)
- [ ] Revoke phone A on the PC: phone A goes to pair screen on next action; phone B is unaffected.
- [ ] Reconnect: (a) with a fresh Reconnect QR on the PC, scanning it updates the phone's address and login stays; (b) manual address entry with the same fingerprint works; (c) an address serving a different certificate is refused (simulate by editing the typed port to another HTTPS service, or trust the test).
- [ ] Pair again after revoke works (new code, new token); old token no longer works.

**Negative / security**
- [ ] Reusing a code after a successful claim → "used" message; waiting > 2 minutes → "expired" message (use countdown).
- [ ] Pairing from a phone on mobile data fails with "Cannot reach the PC".
- [ ] MySQL is not reachable from the phone: try a MySQL client app or `Test-NetConnection <pc-ip> -Port 3306` from another device → fails/refused (MySQL bound to 127.0.0.1).
- [ ] `Test-NetConnection <pc-ip> -Port 8443` from the phone (or a browser `https://<pc-ip>:8443/api/v1/health`) → TLS warning page in a browser is expected (untrusted self-signed); tapping through must NOT reveal plain data (it is HTTPS). Prefer the NetConnection check.
- [ ] `git grep -n -i "device_token\b" -- ':!docs' ':!apps/mobile/tests'` shows no raw token constants; no cert/key/data in Git.
- [ ] Deny network to the phone (airplane mode) and open the app: a clear "Cannot reach the PC" message, no crash, no endless spinner.

**Regression**
- [ ] Desktop login/settings/change password/logout still work.
- [ ] Existing backend tests and `/docs` (reachable on `https://127.0.0.1:8443/docs`) work; `/health`, `/setup/owner` still behave.
- [ ] `python scripts/check_env.py` ALL GOOD; `python scripts/backup_dev.py` still works (dev backup unchanged).
- [ ] `git status` clean; Phase 8 commit present.

---

## I. Completion gate

- [ ] Section H ticked with evidence, including at least two real phones paired, logged in, persisted login, and one revoke shown working, plus one reconnect (QR or manual).
- [ ] Handover has all 10 sections plus: phone table (model, Android version, pairing method, results), fingerprint shown on PC and phone match (state how verified), secure-storage mechanism used, scanner availability used by the pair screen, simulated-claim method you used (if any).
- [ ] Agent 1 verifies: no plain HTTP listener; no `verify=False`; cert files and data folder ignored; device gate covers every non-loopback route except claim; codes/tokens stored hashed; tests listed in §6 pass; TOFU only on manual first pairing (D-24 recorded).
- [ ] ARCHITECTURE.md risk S3 outcome recorded by Agent 1; DECISIONS.md gets D-24 (TOFU) and any secure-storage fallback note.
- [ ] Local commit exists; Agent 1 verdict DONE; PHASE_PROGRESS updated.
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. Why can a phone trust our self-signed certificate after pairing, when a browser would warn?
2. What is the difference between the device token and the session token on the phone? Which header carries each?
3. Why does the pairing code expire after two minutes, and why is only its hash stored?
4. Where do the phone's tokens live, and where do the server URL and fingerprint live?
5. What must stay true for "Reconnect" to work, and why does it not ask you to confirm the fingerprint again?
6. A phone was lost. What do you do on the PC, and what happens to that phone's stored data and next request?
7. Why does turning `allow_lan` on require a backend restart?

Self-check answers:
1. Because the phone does not use the public trust system here: it records the exact certificate fingerprint at pairing (from the QR, or confirmed once on the manual path) and refuses any connection whose certificate has a different fingerprint.
2. Device token proves "this phone was paired by someone at the PC" and does not identify a user; session token proves which user is logged in. The phone sends `X-Device-Token` and `Authorization: Bearer …` on every call.
3. A short life limits the time a leaked or shoulder-surfed code is useful; a single use makes it one-time. Only the hash is stored so a database copy does not reveal usable codes.
4. Tokens are in secure storage (Android Keystore via Flet's secure storage); server URL and certificate fingerprint are non-secret settings in the phone's SQLite `meta` table.
5. The same certificate (same fingerprint) must still be at the new address, and the device token and session must still be valid. Reconnect only fixes the address; the identity was already verified at pairing, so it compares the live fingerprint to the saved one — that is the check, no new trust decision.
6. Settings → Devices → Remove (revoke): it marks the device revoked and ends its sessions. The lost phone's stored data stays on the device but is protected by the phone's screen lock; its next API call gets `DEVICE_REVOKED` and it cannot sync or log in again until re-paired in person.
7. The listening address is fixed when the server starts (loopback or LAN); settings are stored in the database and read at startup, so the change takes effect on the next start. The Devices screen tells you when a restart is needed.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** the phone table with real results; the fingerprint confirmation evidence; the certificate info line from Devices; test summary; the scan/manual verdict; the secure-storage mechanism; anything that differed from the plan.

**Files to preserve and pass forward:** `backend/data/certs/` (keep on the PC, never in Git — deleting it breaks all pairings), `devices` and `pairing_codes` migration + models, `scripts/run_backend.py`, desktop Devices UI and HTTPS client, mobile `api_client.py`/`secure_store.py`/pairing views, `docs/DEVELOPMENT_SETUP.md` (new startup commands!), `docs/API_DOCUMENTATION.md`, `.gitignore`.

**What Phase 9 needs from you:** working HTTPS dev start, desktop logged in, phones paired and logged in, tests green. Phase 9 makes Properties, Tenants and Agreements real (API + desktop screens); it does not sync anything to the phone yet (Phase 14).
