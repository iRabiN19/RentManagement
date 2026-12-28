# Phase 6 — Desktop App Foundation

Requirements: **GEN-01** (Windows desktop app, first working version), **GEN-07** (layered structure), **SET-01** (base settings keys), **USR-04** (UI for change password and logout), groundwork for **LANG-01** (all labels from one dictionary).
Estimated time: 8–12 hours. UI text is English in this phase; Nepali comes in Phase 12.

---

## A. Phase overview

**What is built:**

Backend additions (small, tested):
- `GET /api/v1/health` now also returns `setup_required` (true when no user exists), so the desktop knows whether to show "create owner" or "log in".
- `GET /api/v1/settings` and `PUT /api/v1/settings` with a whitelist of keys and defaults: `default_due_day_bs` (5), `remind_days` (7), `electricity_rate_per_unit` ("15"), `landlord_name`, `landlord_address`, `landlord_phone`, `backup_folder`, `backup_hour` (2), `allow_lan` (false).

Desktop app `apps/desktop/` (Flet 1.2, Python):
- `main.py` starts the app; in development the backend runs separately in another terminal (env `RENTAPP_EXTERNAL_BACKEND=1`); the packaged single-icon start (backend thread inside the desktop app) is implemented but only fully validated in Phase 17.
- **First-run screen** (`/setup/owner`): username, display name, password, confirm → then automatic login.
- **Login screen**: username, password; clear messages for wrong password, disabled user, too many attempts (with seconds), and "server not reachable".
- **Main shell**: left navigation rail (Dashboard, Properties, Tenants, Payments, Reports, Settings), top bar with your name and Log out. The feature pages are honest placeholders that name the phase where they get built.
- **Settings screen** (working): general settings form saved to the API, change-password form, and an About block showing API health (version, schema revision) and the logged-in user.
- All UI text lives in one dictionary `src/labels.py` (English entries now; Nepali keys added in Phase 12).
- `apps/desktop/src/backend_runner.py`: starts the backend in a background thread when the app is packaged (not used in dev yet); waits for `/health` before opening the window.

**Why this phase is necessary:** this is the first time the full chain works: a click in a window → HTTP call → FastAPI → MySQL → response → screen. Everything after this phase adds pages to this shell instead of inventing a new app. The login/setup/settings routines are also the ones you will use every day.

**After this phase you can:** start the backend and the desktop app, create your owner account, log in, move between pages, save your landlord and due-day settings, change your password, log out; and explain how a Flet app, an HTTP client and an API fit together.

---

## B. Learning objectives

All Flet code below is for **Flet 1.2**. The 0.x names (`ft.app`, `ft.ElevatedButton`, `page.client_storage`) are gone and will raise errors. When unsure, read the installed docs at flet.dev.

### 1. How a Flet app is structured

- **Meaning:** `main(page)` receives the page (the window). You add a tree of **controls** (`Column`, `Row`, `TextField`, `Button`, `Text`, `NavigationRail`, `Container`) to it. Each control has properties (value, label, colour) and events (`on_click`, `on_change`). When a handler runs, Flet sends the changed controls to the window and redraws it.
- **Where used:** every screen of the desktop app and the phone app.
- **Compare:** close to Flutter widgets (Flet draws with Flutter); a `Column(controls=[...])` is like a flex column div in Vue with `v-if`/`v-for` replaced by Python; an event handler is like a Vue `@click` method.
- **Complete example** (run it — the first Flet taste):

```python
import flet as ft


def main(page: ft.Page):
    page.title = "Flet check"
    username = ft.TextField(label="Username")
    message = ft.Text("")

    def on_click(e):
        who = username.value.strip() or "stranger"
        message.value = f"Hello, {who}"

    page.add(
        ft.Column(
            [username, ft.Button(content="Log in", on_click=on_click), message],
            width=300,
        )
    )


ft.run(main)
```

What to notice: no HTML, no CSS files, no template language — the UI is Python objects. `ft.run(main)` is the 1.x entry point.

### 2. One thread: never block the UI

- **Meaning:** in Flet 1.x your event handlers run on one thread. A slow call inside a handler (a database query, a web request that hangs) freezes the window until it finishes. Flet 1.x updates the view after a handler returns; you usually do not call `page.update()` yourself any more.
- **Where used:** every API call in the desktop and phone apps must run off the UI thread: either an async handler with `await` (async HTTP client + `page.run_task`) or Flet's helper for running a normal function in a background thread (for example `page.run_thread`) and then updating controls. Use what the installed Flet 1.2 docs show for "running blocking code"; record which one you used.
- **Compare:** in Vue, `fetch()` is async and the page stays responsive; a synchronous `XMLHttpRequest` would freeze it — same idea.
- **Complete example** (forcing the UI to stay alive while a slow call runs):

```python
import time

import flet as ft


def main(page: ft.Page):
    status = ft.Text("Idle")

    def slow_work():
        time.sleep(2)                 # pretend this is an HTTP call
        status.value = "Done after 2 seconds"

    def start(e):
        status.value = "Working..."
        page.run_thread(slow_work)    # or an async handler with await

    page.add(status, ft.Button(content="Run slow work", on_click=start))


ft.run(main)
```

If the "Working..." text never appears, you ran the slow work directly in the handler. Confirm the exact helper name in the installed Flet docs before relying on it.

### 3. Views and a small state object

- **Meaning:** the window shows exactly one view at a time: setup, login, or the shell. Keep a small `AppState` object (token, user, settings, current page, language). A function `show(view)` clears the page and adds the new view's controls. Handlers call `show(...)` to move around.
- **Where used:** app shell navigation; later phone screens.
- **Compare:** conditional rendering on a top-level `v-if` in Vue with a tiny store instead of Vue Router. One app, one window: a real router is unnecessary here.
- **Rule:** API calls live in `api_client.py`; views call the client, never `httpx` directly; the client holds no UI code.

### 4. Talking to the API with `httpx`

- **Meaning:** `httpx.get(url, timeout=...)` or a `httpx.Client(base_url=...)` sends HTTP; `response.status_code` tells success; `response.json()` gives a Python dict. Header `Authorization: Bearer <token>` identifies the user. A refused connection raises `httpx.ConnectError` (server not running); a timeout raises `httpx.TimeoutException`.
- **Where used:** `apps/desktop/src/api_client.py`.
- **Compare:** `fetch()`/`axios` in JavaScript; `Http::post(...)` in Laravel.
- **Complete example** (try it with the backend running from Phase 5):

```python
import httpx

try:
    response = httpx.get("http://127.0.0.1:8000/api/v1/health", timeout=3)
    print(response.status_code, response.json().get("status"))
except httpx.ConnectError:
    print("server not reachable")
```

On an error response, the body is always `{"error": {"code", "params", "message"}}`. The client turns it into `ApiError(code, params, message, status)`; views decide what words to show, using `labels.py` (Phase 12 will swap in Nepali).

### 5. A background thread for the local server

- **Meaning:** a `threading.Thread(..., daemon=True)` runs a function beside the main program; a daemon thread stops when the program exits. `uvicorn.Server(config).run()` inside such a thread serves the API while the desktop window is open, and stops when the app closes.
- **Where used:** `backend_runner.py` in the packaged app (Phase 17 is where it is fully tried). In development you run the backend yourself in a separate terminal with `--reload`.
- **Compare:** like starting a Node server with `child_process.spawn` and killing it on app quit; here it shares the process.
- **Think about:** the desktop must not open before the server answers `/health`; `backend_runner.py` therefore waits and retries for a few seconds.

### 6. Settings as validated key/value pairs on the server

- **Meaning:** the server keeps settings in the `app_settings` table (key → JSON text). `PUT /settings` accepts only known keys with valid types/ranges; unknown or invalid input is refused with a clear code (`UNKNOWN_SETTING`, `INVALID_SETTING_VALUE` with `params.key`). The server returns the full settings object after every save, so the screen always shows what the server holds.
- **Where used:** Phase 6 keys now; language and calendar keys join in Phases 12–13; backup settings in Phase 17.
- **Compare:** Laravel `settings` package behaviour; validation like FormRequest but done in a small explicit function.

---

## C. Prerequisites

- Phase 5 is **Done**: API runs on `http://127.0.0.1:8000`, tests pass, `/docs` works, at least one user exists in `rentdb_dev` (or you know how to create one via `/docs`).
- Terminal skills: activating `.venv`, running two terminals at once.
- Take a backup once before starting: `python scripts/backup_dev.py` from `<repo>`.

---

## D. Environment preparation

| Step | Folder | Command | Expected |
|---|---|---|---|
| 1 | any | Open VS Code in `<repo>`; terminal 1 (Ctrl+`) | — |
| 2 | `<repo>` | `.\.venv\Scripts\Activate.ps1` if needed | `(.venv)` |
| 3 | `<repo>` | `python scripts/check_env.py` | ALL GOOD |
| 4 | `<repo>` | `python -m pytest -q` | all passing before the phase starts (baseline) |
| 5 | `<repo>` | `python scripts/backup_dev.py` | a backup file printed |
| 6 | any | Agent 2 will install `flet` (pinned 1.2.x) into `.venv`; you do not run pip yourself | after the phase, `flet --version` works inside `.venv` |
| 7 | any | No Windows packaging tools needed yet (Phase 17) | — |

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 6 — Desktop app foundation)
Extend the API with `setup_required` in `/health` and the base `/settings` endpoints (with tests), then create the Flet 1.2 desktop app in apps/desktop: first-run setup, login, navigation shell with placeholders, working settings screen, change password, logout, and the API client. Development mode runs the backend as a separate process in another terminal; the in-app backend thread is implemented for later packaging but is not the dev path.

Requirements covered: GEN-01 (first working desktop build), GEN-07, SET-01 (base keys), USR-04 (UI), groundwork LANG-01 (labels dictionary).

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §3 (layout), §4.1–4.4 (runtime model, network, data folders), §6.1–6.2 (API conventions; settings and health rows), §11.3 (language architecture: labels from one catalogue)
- docs/REQUIREMENTS.md: GEN-01, GEN-07, SET-01, SET-02, USR-04
- docs/DECISIONS.md: D-01, D-03, W-01, W-04
- docs/phases/PHASE_06_DESKTOP_FOUNDATION.md sections B and F
- Flet 1.2 docs at flet.dev for the controls and APIs you use (installed package help may also be used)

Assumed state: Phase 5 Done. API has /health, /setup/owner, /auth/login, /auth/logout, /auth/change-password, /auth/me, /users endpoints on http://127.0.0.1:8000 (plain HTTP loopback only in dev; HTTPS comes Phase 8). backend/.env filled; rentdb_dev has a migration head 0001; tests pass. Node is not required anywhere.

## 3. Allowed dependencies (exact list, no others)
- flet==1.2.x (latest 1.2 patch; install into .venv with pip, pin with == in requirements.txt; note it is used by desktop and mobile apps)
- Backend additions: none (FastAPI etc. already installed).
Do not install flet-cli separately if it ships inside flet; do not install flet[all]; do not install extra Flet extensions; do not add async HTTP libraries; httpx is already installed. Flet 1.x notes: use ft.run(main); buttons are ft.Button(content=...); icons ft.Icons.*; colors ft.Colors.*; ft.app, ft.ElevatedButton and page.client_storage do not exist in 1.x — do not use them.

## 4. Files to create or modify

### Backend (small scope, tested)
Create: backend/app/api/settings.py (router), backend/app/schemas/settings.py, backend/tests/test_settings.py.
Modify: backend/app/main.py (mount settings router; health returns setup_required), backend/app/api/health.py or wherever health lives (add setup_required: true when users table has zero rows), backend/tests/test_health.py (assert setup_required), docs/API_DOCUMENTATION.md, docs/CHANGELOG.md, docs/DEVELOPMENT_SETUP.md (add: how to start desktop in dev, the two-terminal commands, flet version), docs/TROUBLESHOOTING.md (new rows), requirements.txt.

Settings contract:
- Keys and defaults: default_due_day_bs = 5 (int 1..30), remind_days = 7 (int 0..60), electricity_rate_per_unit = "15" (numeric string, Decimal-parseable, 0 < value <= 1000; stored as string to keep exact decimals), landlord_name = "" (str up to 120), landlord_address = "" (str up to 300), landlord_phone = "" (str up to 30), backup_folder = "" (str up to 300), backup_hour = 2 (int 0..23), allow_lan = false (bool).
- GET /api/v1/settings (auth required; loopback rule applies): returns {"settings": {all keys with stored or default values}}.
- PUT /api/v1/settings (auth required): body is a JSON object with any subset of known keys; unknown key -> 400 UNKNOWN_SETTING with params {key}; wrong type/range -> 400 INVALID_SETTING_VALUE with params {key, reason}; empty body {} is allowed and changes nothing; save changed keys in app_settings (value stored as JSON text) with updated_at and updated_by = current user; return 200 {"settings": {...full set...}}. Only whitelisted keys; never store arbitrary keys. No secrets in settings.

### Desktop app (apps/desktop/)
Create:
- pyproject.toml — minimal project metadata for the Flet app: name "rent-desktop", version 0.1.0, requires-python >=3.13, dependencies ["flet"]; [tool.flet] org/product/company placeholders suitable for a personal app (e.g. org "np.rentapp", product "Rent Management"); no Android settings here. Full packaging settings are completed in Phase 17; `flet run` must work from apps/desktop in this phase.
- main.py — entry point: ensure the backend is reachable (start in-process thread only when the environment variable RENTAPP_EXTERNAL_BACKEND is not "1"; in dev the owner sets RENTAPP_EXTERNAL_BACKEND=1 and runs uvicorn separately), insert the repo root/backend on sys.path only as needed for the in-process start, then ft.run(main).
- src/__init__.py, src/config.py (API base URL from env RENTAPP_API_URL default "http://127.0.0.1:8000"; app version "0.1.0"), src/labels.py (one dict EN of every visible string and error code message; structure that Phase 12 can extend with "ne" entries), src/state.py (AppState dataclass: base_url, token, user, settings, current_view; small helpers), src/api_client.py, src/backend_runner.py, src/views/__init__.py, src/views/setup_view.py, src/views/login_view.py, src/views/shell_view.py, src/views/settings_view.py, src/views/placeholder_view.py, src/components/__init__.py, src/components/widgets.py.
Modify: nothing else in the repo. Do not touch backend/app/db/models.py, migrations, packages/rentcore, scripts, lessons, apps/mobile (does not exist yet), or Agent 1 documents.

Desktop behaviour:
- Startup: call GET /health with a short timeout. Connection error or timeout -> full-window message "Cannot reach the server. Start the backend, then press Retry." with a Retry button (do not crash, do not spin). Success -> if setup_required: show Setup view; else Login view.
- State has one view at a time: "setup", "login", "shell". A show(view_name) function clears page.controls and adds the new view. Handlers run API calls off the UI thread (Flet 1.2 single-thread rule; use the documented async or page.run_thread/run_task approach; record which in the handover) and show a progress state while waiting (button disabled or text "Please wait...").
- Setup view: fields username, display_name, password, confirm password; button "Create owner account"; client checks: username 3-30 lower-case letters/digits/underscore, password >= 8, confirm matches, show inline error; on success POST /setup/owner then POST /auth/login with the same credentials and go to the shell; on API error show the mapped message from labels.py by code (SETUP_ALREADY_DONE, WEAK_PASSWORD, VALIDATION_ERROR, RATE_LIMITED with retry seconds from params, etc.).
- Login view: fields username, password; button "Log in" (Enter key in password field also submits); on success store token + user in AppState and show shell; on 401 INVALID_CREDENTIALS show "Wrong username or password"; 403 USER_DISABLED show "This user is disabled"; 429 show "Too many attempts. Try again in {retry_after_seconds} seconds"; network error as above.
- Shell view: layout Row: left ft.NavigationRail with destinations Dashboard, Properties, Tenants, Payments, Reports, Settings (icons from ft.Icons); right: Column with top bar (current page title left; "Logged in as <display name>" and a Log out text button right) and the page content below. Content switching: placeholder views for Dashboard ("Shows totals, dues and recent payments. Built in Phase 15."), Properties ("Built in Phase 9."), Tenants ("Built in Phase 9."), Payments ("Built in Phase 11."), Reports ("Built in Phase 15."); Settings real. Log out: call POST /auth/logout best effort (ignore network errors), clear token and user, show login view.
- Settings view (real): loads GET /settings each time it opens (show loading); sections:
  General: default_due_day_bs (number field 1-30), remind_days (0-60), electricity_rate_per_unit (text numeric), landlord_name, landlord_address (multiline), landlord_phone, backup_folder (text path, helper text in labels), backup_hour (0-23), allow_lan (switch with helper text "Allow phones on the same Wi-Fi to reach this PC. Turn on when pairing a phone."); Save button: client-side validation with inline errors; PUT only the changed keys (or all — your choice); after save show the server-returned values and a short "Saved" confirmation; API errors mapped by code and field.
  Account: change-password form (old, new, confirm) -> POST /auth/change-password; success message "Password changed. Other devices have been logged out."; errors WRONG_PASSWORD, WEAK_PASSWORD mapped; clear fields after success.
  About: app version, API base URL, /health result (api_version, schema_version, status), logged-in username and display name (never the token).
- api_client.py: class ApiClient(base_url, token=None) using httpx.Client(timeout=10); methods: health(), setup_owner(...), login(...), logout(), me(), change_password(...), get_settings(), update_settings(dict). Every non-2xx response with the standard error body raises ApiError(status, code, params, message); non-JSON bodies map to code "BAD_RESPONSE"; network errors raise a dedicated ApiUnreachable. Never log tokens or passwords; never put the token in labels/messages.
- backend_runner.py: wait_for_health(base_url, timeout_seconds=20) polling /health twice per second; start_backend_thread() starting uvicorn in a daemon thread for the packaged path (only called when RENTAPP_EXTERNAL_BACKEND != "1"); if the backend package cannot be imported, raise a clear error telling the user to run the backend separately in dev. Keep it small; it will be exercised for real in Phase 17.
- Flet API hygiene: only 1.x names (ft.run, ft.Button(content=...), ft.Icons.*, ft.Colors.*); no blocking HTTP inside handlers on the UI thread; no control creation inside a loop without keys where Flet needs them (use ft.Column/Row and rebuild the view on navigation).

## 5. Out of scope — do not build
Property/tenant/agreement/payment screens or endpoints, dashboard calculations, reports, language switching (labels stay English; dictionary structure only), calendar logic, QR/pairing (Phase 8), HTTPS, phone app, packaging (flet build) — Phase 17, Windows Firewall, notifications, tests that drive the GUI (manual checks only for the UI; automated tests are API tests for settings/health).

## 6. Tests to write and checks to run
Backend tests (backend/tests/test_settings.py, extend test_health.py):
1. /health contains setup_required true on an empty users table and false after a user exists (test both states by cleaning the users table in the test database).
2. GET /settings returns all keys with defaults when nothing stored; requires auth (401 without token).
3. PUT /settings with a subset updates only those keys and returns the full set; a following GET shows the stored values.
4. PUT with unknown key -> 400 UNKNOWN_SETTING with params.key; with due day 0 or 31 -> 400 INVALID_SETTING_VALUE; with non-int remind_days -> 400 INVALID_SETTING_VALUE; with rate "abc" or "0" or "1000.01" -> 400 INVALID_SETTING_VALUE; allow_lan non-bool -> 400 INVALID_SETTING_VALUE.
5. Stored values are JSON text in app_settings; updated_by is the current user id; updated_at moves on save.
6. Error body shape for one settings error (code/params/message).
Run: python -m pytest -q from the repository root — all previous tests plus these pass.

Manual checks for the desktop app (owner will repeat; you do them first and paste results):
- Terminal 1: cd backend; python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
- Terminal 2: cd apps/desktop; $env:RENTAPP_EXTERNAL_BACKEND="1"; flet run
- Walk through: backend stopped -> retry screen; backend started -> first-run setup (use a fresh dev database state or an existing user: if users already exist the login view must appear instead — test both if you can, or state which state your dev DB was in); login -> shell; navigate all six rail items (placeholders show their texts); Settings -> change default due day to 6, remind days 10, rate 16.5, landlord name, save -> restart the app -> values persist; change password -> log in with the new password; Log out -> login view.
- Paste in the handover: the results of each step, any Flet 1.2 API surprises you met, and which off-UI-thread approach you used.
Commit with message "Phase 6: desktop app foundation, setup/login shell, settings API and screen" after tests pass; working tree clean. Note: dev database may now contain your test user/settings; that is acceptable for rentdb_dev (never rentdb).

## 7. Acceptance criteria (Agent 1 will check each)
- Backend: /health has setup_required; /settings GET/PUT match §4 exactly (keys, defaults, validation, error codes); tests §6 pass; API_DOCUMENTATION updated.
- Desktop: files exist as listed; uses only Flet 1.2 APIs; all visible strings come from labels.py; no HTTP calls outside api_client; no token/password in any message or log; network failure shows the retry screen, not a traceback.
- Views: setup, login, placeholders for five pages with the exact phase numbers, working settings (general + account + about), logout.
- Manual walk recorded with evidence; off-UI-thread approach named; flet pinned in requirements.txt; no package beyond the allowed list.
- No Agent 1 document changed; no files outside §4 (plus allowed docs); commit exists; working tree clean.

## 8. Out-of-scope edits
Do not change: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, docs/phases/*, packages/rentcore/*, scripts/*, lessons/*, migrations, backend/app/db/models.py (no schema change in this phase).

## 9. Commands you may run
From the repository root with .venv active: pip install flet==<ver>, pip freeze, python -m pytest -q, git ..., python scripts/check_env.py. From backend/: python -m uvicorn ... (127.0.0.1 only; stop before finishing). From apps/desktop/: flet run (with the env var set). Do not bind to 0.0.0.0, do not connect to rentdb, do not run flet build in this phase, do not run git push or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections; "none" where it applies) with exact outputs pasted and the manual walk results. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md, stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### The request path of one click (Log in)

```
Login view (TextField username/password; Button on_click)
   |  handler -> off the UI thread
   v
ApiClient.login(username, password)
   |  POST http://127.0.0.1:8000/api/v1/auth/login  {"username": ..., "password": ...}
   v
FastAPI: schema validation -> throttle -> verify scrypt hash -> insert user_sessions -> token
   |  200 {"token": "...", "expires_at": "...", "user": {...}}
   |  or 401 {"error": {"code": "INVALID_CREDENTIALS", ...}}
   v
ApiClient: 2xx -> dict; error -> raise ApiError(code, params, ...)
   v
Login handler: ok -> state.token = ...; state.user = ...; show("shell")
               ApiError -> labels.message(code, params) shown under the button
               ApiUnreachable -> "Cannot reach the server..." banner
```

### `apps/desktop/src/api_client.py` (reference shape)

```python
"""HTTP client for the desktop app. All API calls go through this class."""

from __future__ import annotations

from typing import Any

import httpx


class ApiError(Exception):
    """The server answered with the standard error body."""

    def __init__(self, status: int, code: str, params: dict[str, Any], message: str) -> None:
        super().__init__(f"{status} {code}")
        self.status = status
        self.code = code
        self.params = params
        self.message = message


class ApiUnreachable(Exception):
    """The server did not answer (not running, wrong address, timeout)."""


class ApiClient:
    def __init__(self, base_url: str, token: str | None = None) -> None:
        self._http = httpx.Client(base_url=base_url, timeout=10.0)
        self.token = token

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    def _request(self, method: str, path: str, json: dict[str, Any] | None = None) -> Any:
        try:
            response = self._http.request(method, path, json=json, headers=self._headers())
        except httpx.HTTPError as exc:                 # ConnectError, timeout, ...
            raise ApiUnreachable(str(exc)) from exc
        if response.status_code == 204:
            return None
        try:
            body = response.json()
        except ValueError:
            body = None
        if response.status_code >= 400:
            error = (body or {}).get("error", {})
            raise ApiError(response.status_code, error.get("code", "BAD_RESPONSE"),
                           error.get("params", {}), error.get("message", ""))
        if body is None:
            raise ApiError(response.status_code, "BAD_RESPONSE", {}, "Server sent an unexpected response")
        return body

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/health")

    def login(self, username: str, password: str) -> dict[str, Any]:
        return self._request("POST", "/api/v1/auth/login", {"username": username, "password": password})

    def get_settings(self) -> dict[str, Any]:
        return self._request("GET", "/api/v1/settings")["settings"]

    def update_settings(self, changes: dict[str, Any]) -> dict[str, Any]:
        return self._request("PUT", "/api/v1/settings", changes)["settings"]
    # setup_owner, logout, me, change_password follow the same three-line pattern
```

Reading it:
- Every call goes through `_request`, so the error shape is handled once. A new endpoint is a three-line method.
- `ApiUnreachable` and `ApiError` are separate because the UI reacts differently: "start the server" vs "fix what you typed".
- `timeout=10.0`: a forgotten server can never hang the app forever.

### `src/labels.py` (structure)

```python
EN: dict[str, str] = {
    # screens
    "app.title": "Rent Management",
    "setup.heading": "Create owner account",
    "login.heading": "Log in",
    "nav.dashboard": "Dashboard",
    "nav.properties": "Properties",
    "nav.tenants": "Tenants",
    "nav.payments": "Payments",
    "nav.reports": "Reports",
    "nav.settings": "Settings",
    # errors by API code
    "error.INVALID_CREDENTIALS": "Wrong username or password",
    "error.USER_DISABLED": "This user is disabled",
    "error.RATE_LIMITED": "Too many attempts. Try again in {retry_after_seconds} seconds",
    "error.WEAK_PASSWORD": "Password must be at least 8 characters",
    # ...
}


def label(key: str, **params: object) -> str:
    text = EN.get(key, key)
    return text.format(**params) if params else text
```

Phase 12 adds `NE` beside `EN` and a current-language switch; views already call `label("nav.settings")`, so nothing in the views changes then. The API's machine codes (`USER_DISABLED`) are the dictionary keys — that is why error codes must stay stable.

### Backend: the settings service (behaviour, not code)

`PUT /settings` → for each key in the body: known? (else `UNKNOWN_SETTING`) → valid type/range? (else `INVALID_SETTING_VALUE` with `key`, `reason`) → write `app_settings` row (JSON text, `updated_at`, `updated_by`) → commit → read the full set (stored values over defaults) → return. Reading validates stored values on the way out too; a corrupt value falls back to the default and logs a warning, so one bad row can never break the Settings page.

**Safe to change yourself:** label texts, colours/spacing, placeholder wording, the order of nav items, the list of settings in the form (when the key exists on the server).
**Do not change without understanding:** error-code keys (views and later translations depend on them), where the token is stored and sent, the whitelist validation on the server, the rule that handlers do not block the UI thread, and the fact that the settings screen always reloads from the server before editing.

---

## G. Execution instructions

Two terminals stay open (this is the normal dev setup).

| Terminal | Folder | Command |
|---|---|---|
| 1 — backend | `backend` | `.venv` active: `python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000` |
| 2 — desktop | `apps/desktop` | `.venv` active: `$env:RENTAPP_EXTERNAL_BACKEND="1"` then `flet run` (PowerShell). Or `python main.py` with the same env var |

What success looks like:

1. Terminal 1 ends with `Application startup complete`.
2. Terminal 2 opens a window titled "Rent Management".
3. Fresh dev database (no users): the window shows **Create owner account**. Existing users: **Log in**.
4. After setup or login you see the left rail with six items, the top bar with your name, Dashboard selected and its placeholder text.
5. Settings → change "Default due day" to 6, save → "Saved" appears; close and reopen the app and log in again → value is still 6.
6. Settings → change password → log out (top right) → log in with the new password.

Stopping: Ctrl+C in terminal 2 (desktop) closes the window; Ctrl+C in terminal 1 stops the API. Restarting: run both commands again (order: backend first, then desktop). If you start the desktop first, it shows the retry screen — start the backend, press Retry.

PowerShell environment variable note: `$env:RENTAPP_EXTERNAL_BACKEND="1"` only lasts for that terminal window. A new terminal needs the line again before `flet run`.

**Common errors and fixes**

| What you see (terminal or window) | Cause | Fix |
|---|---|---|
| `flet : The term 'flet' is not recognized` | `.venv` not active, or flet not installed | Activate `.venv`; `pip show flet`; if missing, `pip install -r requirements.txt` |
| `AttributeError: module 'flet' has no attribute 'app'` or `has no attribute 'ElevatedButton'` | Old 0.x Flet code copied from a tutorial | Use Flet 1.2 names: `ft.run(main)`, `ft.Button(content=...)`, `ft.Icons.*` (report as a defect if found in our code) |
| Window shows "Cannot reach the server" | Backend not started, wrong port, or crashed | Check terminal 1 (running? port 8000? errors after startup?); start backend, press Retry |
| Window opens but stays blank / freezes during login | A blocking HTTP call ran on the UI thread | The prompt requires API calls off the UI thread; report as a defect with the terminal output |
| `Port 8000 is already in use` in terminal 1 | An older uvicorn still runs | Close the old terminal or Ctrl+C there; restart |
| `flet run` opens a blank white window that never loads | First run downloading/starting the desktop client, or antivirus delay | Wait 15 s; if still blank, close, run from a terminal and read output |
| `422 VALIDATION_ERROR` shown after clicking save on Settings | A field sent as text where a number is required (or empty number) | The form must convert numbers/booleans before sending; report with the `params` shown |
| Setup screen does not appear although you expected it | `rentdb_dev` already has a user | That is correct behaviour: log in. To re-test first-run, create a fresh user through the API docs or ask Agent 1 for a clean-up script; do not delete rows by hand |
| Settings change lost after reopening | Save was not confirmed ("Saved" not seen) or you edited a second window | Open one desktop window only; save and wait for the confirmation |

---

## H. Testing and verification checklist

**Automated**
- [ ] `python -m pytest -q` from `<repo>`: all tests pass, including the new settings tests and the updated health test; paste the summary line.

**Functional (desktop)**
- [ ] With backend stopped: window shows the retry screen; start backend, press Retry → login/setup appears.
- [ ] Fresh state: Create owner account → lands in shell as that user.
- [ ] Login → shell; top bar shows your display name; all six rail items open their pages (five placeholders name the correct phase).
- [ ] Settings: defaults shown on first open (due day 5, remind days 7, rate 15, backup hour 2, allow_lan off).
- [ ] Change several settings, Save → "Saved"; reopen app and log in → values persist; `/docs` `GET /settings` shows the same values.
- [ ] Invalid input: due day `31` or rate `abc` → inline error before saving (and API returns 400 if bypassed).
- [ ] Account: wrong old password shows a clear message; correct change works; other sessions (e.g. a second app window logged in before the change) are logged out.
- [ ] Log out returns to login; restarting the app requires login again (token only in memory).
- [ ] About shows api_version, schema_version and your username, never a token.

**Negative**
- [ ] Stop the backend while logged in, then open Settings → clear "server not reachable" behaviour, no crash and no frozen window.
- [ ] Wrong username/password three times → "Wrong username or password"; six rapid attempts → the too-many-attempts message with seconds (wait a minute or restart backend to clear).
- [ ] `GET /api/v1/settings` in `/docs` without Authorize → 401 (loopback still needs login for user endpoints).
- [ ] From the phone browser on Wi-Fi: `http://<pc-ip>:8000/api/v1/health` cannot connect (dev binds to 127.0.0.1 only).

**Regression**
- [ ] Phase 5 API checks still work in `/docs` (health, login, me, users).
- [ ] `python -m pytest packages/rentcore/tests -q` passes.
- [ ] `python scripts/check_env.py` → ALL GOOD; `python scripts/backup_dev.py` still works.
- [ ] `git status` clean; Phase 6 commit present.

---

## I. Completion gate

- [ ] Section H ticks with outputs/notes pasted (automated summary, manual walk results).
- [ ] Handover has all 10 sections; off-UI-thread approach named; Flet API surprises listed.
- [ ] Agent 1 checks: settings contractions match prompt §4 (keys/defaults/ranges/codes), tests pass, labels come from `labels.py`, no HTTP outside the client, no secrets in output.
- [ ] No package beyond `flet`; only §4 files changed; no Agent 1 document touched.
- [ ] Local commit exists; Agent 1 verdict DONE; PHASE_PROGRESS updated.
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. What runs in terminal 1 and terminal 2 in development, and why does the desktop need `RENTAPP_EXTERNAL_BACKEND=1` now?
2. What happens in the app if a handler makes a slow HTTP call directly (no thread, no async)?
3. Where does the login token live in the desktop app, and what happens to it when you log out?
4. How does the Settings screen avoid showing old values after another change on the server?
5. Why does the server validate setting keys and ranges when the form already does?
6. What is the difference between `ApiError` and `ApiUnreachable`, and what does the UI show for each?
7. Why is the API's error `code` used as the dictionary key in `labels.py`?

Self-check answers:
1. Terminal 1: the API server (uvicorn with `--reload`); terminal 2: the Flet desktop app. In dev the backend runs separately so code changes reload automatically; `RENTAPP_EXTERNAL_BACKEND=1` tells the desktop not to try starting its own backend thread.
2. The window freezes until the call ends (Flet 1.x runs handlers on one thread); other clicks are ignored meanwhile.
3. In memory in `AppState` only; logging out calls the API to revoke the session and clears the stored token, so reopening the app requires a new login. (Nothing is written to disk in this phase.)
4. It reloads `GET /settings` from the server every time the screen opens, and after saving it replaces the form values with the server's returned settings.
5. The server cannot trust a client: another client (later the phone, or `/docs`) could send anything; server-side validation is the real guard, and the form's checks just give faster feedback.
6. `ApiError` means the server answered with an error body (show a mapped message by code, e.g. wrong password); `ApiUnreachable` means no answer at all (show "Cannot reach the server" with Retry).
7. Because codes are stable and language-independent; the same code can be shown in English now and Nepali in Phase 12 without changing the server.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** the pytest summary; the manual walk results (which state your dev DB was in); the name of the Flet off-UI-thread helper you used; a screenshot-free description of the shell if anything looked off; the exact list of settings keys as implemented; the flet version pinned.

**Files to preserve and pass forward:** `apps/desktop/` (main, src), the backend changes (`api/settings.py`, health change, tests), `docs/API_DOCUMENTATION.md`, `requirements.txt`, `docs/DEVELOPMENT_SETUP.md`.

**What Phase 7 needs from you:** Flet installed and working in `.venv`; the desktop shell runs; the API runs from `backend/`. Phase 7 builds the Android app and proves the phone-side risks; it does not connect to the API yet (pairing is Phase 8).
