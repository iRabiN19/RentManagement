# Phase 5 — FastAPI and Login

Requirements: **GEN-03** (API-only access), **USR-01**, **USR-02**, **USR-03** (fields only), **USR-04**, **SEC-01**, **SEC-03** (localhost binding in dev), **SEC-04** (login throttle), **LANG-03** (error shape and codes), **QA-01** (API tests).
Dev-only note: the API listens on plain `http://127.0.0.1:8000` until Phase 8 creates the certificate and switches to HTTPS on port 8443. Loopback only; nothing on the Wi-Fi can reach it before Phase 8.
Estimated time: 8–12 hours.

---

## A. Phase overview

**What is built:** the backend API skeleton in `backend/app/`, served by FastAPI and Uvicorn:
- `GET /api/v1/health` — no login; reports status, API version, schema revision.
- `POST /api/v1/setup/owner` — first-run creation of the owner account (only when no user exists, only from the same PC).
- `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `POST /api/v1/auth/change-password`, `GET /api/v1/auth/me`.
- `GET/POST /api/v1/users`, `PATCH /api/v1/users/{id}`, `POST /api/v1/users/{id}/reset-password`.
- One error format for every failure: `{"error": {"code", "params", "message"}}`.
- A "loopback rule": requests from another machine must present a valid device token (no devices exist yet, so such requests get 401; the full rule is completed in Phase 8).
- Automated tests for all of it, running against `rentdb_test`.
- `docs/API_DOCUMENTATION.md` started; fastapi/uvicorn/httpx added and pinned.

**Why this phase is necessary:** every later feature is an endpoint guarded by this login layer. Sessions, password hashing and error shapes are security-critical and easiest to get right once, here, with tests — before any tenant or money data exists.

**After this phase you can:** start the API and open its interactive docs at `/docs`; create the owner, log in with a username and password from a tool; call protected endpoints with a token; explain hashing, tokens, sessions and throttling; and read a pytest failure in API tests.

---

## B. Learning objectives

### 1. What a REST API is (your Laravel knowledge applies)

- **Meaning:** the API is a list of URLs (routes). Each route takes JSON in, runs code, returns JSON out with an HTTP status (200 ok, 204 no content, 400/401/403/404/409/422 errors, 429 too many requests, 500 server error). The desktop and phone apps are just clients.
- **Compare:** Laravel `routes/api.php` + controllers + `FormRequest` validation. FastAPI combines route and validation in one function: the parameters with type hints are validated automatically. Pydantic models are FastAPI's FormRequest.
- **Example route:**

```python
from fastapi import APIRouter, Depends

from app.api.deps import current_user

router = APIRouter(prefix="/api/v1")


@router.get("/auth/me")
def me(user=Depends(current_user)):
    return {"user": {"id": user.id, "username": user.username, "display_name": user.display_name}}
```

`Depends(current_user)` is like Laravel middleware + `$request->user()` in one line; FastAPI runs the dependency before the route body.

### 2. Password hashing with `hashlib.scrypt`

- **Meaning:** never store a password. Store a slow one-way hash made with a random salt. To check a login, hash the typed password with the stored salt and compare. `scrypt` is deliberately slow and memory-hungry, which makes guessing expensive.
- **Where used:** `backend/app/security/passwords.py`; user creation, login, password change, reset.
- **Compare:** Laravel `Hash::make()` / `Hash::check()`; PHP `password_hash()`. Python here uses the standard library, so no extra package is needed.
- **Example (shape; exact parameters are fixed in the prompt):**

```python
import hashlib
import hmac
import secrets


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=16384, r=8, p=1, dklen=32)
    return f"scrypt$16384$8$1${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    _, n, r, p, salt_hex, hash_hex = stored.split("$")
    digest = hashlib.scrypt(
        password.encode("utf-8"), salt=bytes.fromhex(salt_hex),
        n=int(n), r=int(r), p=int(p), dklen=len(hash_hex) // 2,
    )
    return hmac.compare_digest(digest.hex(), hash_hex)


stored = hash_password("correct horse")
print(verify_password("correct horse", stored))   # True
print(verify_password("wrong", stored))           # False
```

Reading the stored string `scrypt$16384$8$1$salt$hash`: future parameter changes stay readable because the parameters travel with the hash.

### 3. Tokens and sessions

- **Meaning:** after a correct login the server makes a random **session token** (`secrets.token_urlsafe(32)`). The client keeps it and sends it on every request as `Authorization: Bearer <token>`. The database stores only `sha256(token)`, never the token itself. Logout sets `revoked_at`; expiry is 30 days; a disabled user's sessions are revoked.
- **Where used:** every protected endpoint; from Phase 8 attached to a pair of user session + device token on the phone.
- **Compare:** Laravel Sanctum tokens are the same idea; here there is no JWT and no signing secret.
- **Why hashing the token:** if someone reads the database copy, they still cannot log in with the hashes.

### 4. Dependencies in FastAPI (`Depends`)

- **Meaning:** small functions that prepare shared needs: a database session, the current user, the loopback check. FastAPI calls them before the route and injects the result. Raising `HTTPException` inside a dependency stops the request (e.g. 401).
- **Compare:** Laravel middleware and gates. This is where authentication and authorisation live.
- **Data flow of a protected request:** request → `deps.get_db` opens a Session → `deps.current_user` reads `Authorization`, hashes the token, looks up the session and user → route body → response. Any failure raises an error handled by the error helpers.

### 5. One error shape and stable codes

- **Meaning:** every error answers with `{"error": {"code": "INVALID_CREDENTIALS", "params": {...}, "message": "..."}}`. The `code` is stable and machine-readable; apps translate it later (Phase 12). FastAPI's own validation errors (422) and uncaught rule errors (`rentcore.errors.RuleViolation`) are converted into the same shape by exception handlers.
- **Compare:** Laravel's JSON error responses; here one helper guarantees it for all routes.
- **Why codes matter:** the phone will show `INVALID_CREDENTIALS` in Nepali without the server sending Nepali text.

### 6. Throttling

- **Meaning:** a small in-memory counter per (username, source address): after 5 failed logins in 60 seconds, further attempts get 429 with `retry_after_seconds`. It resets on restart; good enough for a home server (the design says so).
- **Where used:** `/auth/login` here; the pairing claim endpoint in Phase 8.

### 7. Testing an API without a browser: `TestClient`

- **Meaning:** `from fastapi.testclient import TestClient`; `client.post("/api/v1/auth/login", json={...})` calls the app in-process. Tests use the same guard as Phase 4: the database name must end with `_test`. Each test starts from a known state.
- **Compare:** Laravel feature tests (`$this->postJson(...)`) — same idea, no running server needed.
- **Example:**

```python
def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
```

### 8. `HTTPException` vs domain errors

- **Meaning:** raise `HTTPException(status_code=401, detail=...)` for transport/security failures; raise `RuleViolation` from `rentcore` for business rules; one handler turns `RuleViolation` into 400/409 with its code. Handlers decide the status; services stay free of HTTP imports.

---

## C. Prerequisites

- Phase 4 is **Done**: eight tables exist via `0001_master_data`; `rentapp` MySQL user works; `backend/.env` filled; pytest passes including schema tests.
- You can read `models.py`, run Alembic and a backup/restore.
- A REST client for manual checks: the browser page `/docs` is enough; optional: VS Code "Thunder Client" or curl.

---

## D. Environment preparation

Nothing for you to install by hand; Agent 2 installs the allowed packages and pins them. You only verify readiness.

| Step | Folder | Command | Expected |
|---|---|---|---|
| 1 | any | VS Code → `<repo>` → terminal (Ctrl+`) | — |
| 2 | `<repo>` | `.\.venv\Scripts\Activate.ps1` if needed | `(.venv)` |
| 3 | `<repo>` | `python scripts/check_env.py` | ALL GOOD |
| 4 | `backend` | `python -m alembic current` | `0001_master_data (head)` |
| 5 | `<repo>` | `python -m pytest -q` | all currently passing (rentcore + schema) |
| 6 | any | Confirm `backend/.env` exists with DB values | file present; `git status` clean |

Keep the old backup safety habit: before Agent 2 runs this phase, run `python scripts/backup_dev.py` once from `<repo>` (no schema change is expected in this phase, but the habit costs 5 seconds).

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 5 — FastAPI and login)
Build the backend API skeleton: app factory, health check, one error format, user accounts, login sessions, password hashing, login throttling, the loopback rule stub, API tests, and API documentation. After this phase a user can be created, a client can log in and call protected endpoints.

Requirements covered: GEN-03, USR-01, USR-02, USR-03 (fields only), USR-04, SEC-01, SEC-03 (dev binding), SEC-04 (login part), LANG-03 (error shape and codes), QA-01.

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §4.2 (network), §5.1 (conventions), §6.1 (API conventions), §7 (authentication and authorisation), §13 (environments)
- docs/REQUIREMENTS.md: USR-01, USR-02, USR-04, SEC-01, SEC-03, SEC-04, LANG-03
- docs/DECISIONS.md: D-02, D-06
- docs/phases/PHASE_05_FASTAPI_LOGIN.md sections B and F

Assumed state: Phase 4 Done. backend/app has config.py, db/base.py, db/session.py, db/models.py with the eight tables (users and user_sessions already exist with columns: users(id, username unique, display_name, password_hash, is_active, created_at, updated_at); user_sessions(id, user_id FK, token_hash unique, device_id nullable integer, created_at, expires_at, revoked_at nullable)), Alembic revision 0001_master_data, pytest configured with testpaths including backend/tests and pythonpath ["backend"], tests build rentdb_test themselves. backend/.env has DB settings. Plain HTTP on 127.0.0.1:8000 in this phase only (HTTPS arrives in Phase 8): do not add TLS or certificates here.

## 3. Allowed dependencies (exact list, no others)
Install into .venv and pin with == in requirements.txt: fastapi (0.168.x), uvicorn (latest stable 0.3x, without [standard] extras), httpx (latest stable, used by TestClient). python-multipart is NOT allowed (no form uploads). Do not install passlib, bcrypt, argon2, python-jose, pyjwt, email-validator, any database driver beyond Phase 4's pymysql, or any ORM other than SQLAlchemy. If uvicorn[standard] tries to come in as a transitive dependency, report it; plain uvicorn is enough.

## 4. Files to create or modify
Create:
- backend/app/security/__init__.py, passwords.py, tokens.py, throttle.py
- backend/app/api/__init__.py, errors.py, deps.py, auth.py, users.py
- backend/app/schemas/__init__.py, auth.py, users.py
- backend/tests/test_health.py, test_auth.py, test_users.py, test_errors_shape.py
- docs/API_DOCUMENTATION.md
Modify:
- backend/app/main.py (create it if it does not exist) — create_app() factory, mounts routers under /api/v1, registers exception handlers, sets FastAPI title/version 0.1.0 and docs_url only when the environment is not production (production flag arrives Phase 17; for now docs always on)
- backend/app/config.py — add any setting you need (nothing secret new; keep API_HOST default 127.0.0.1 and API_PORT default 8000)
- backend/app/db/models.py only if a column from §5 is missing (users/user_sessions exist; add an Alembic revision 0002_<name> if models change; never edit 0001)
- requirements.txt, docs/DEVELOPMENT_SETUP.md (how to start the API, how to call it, how to stop it), docs/CHANGELOG.md, docs/TROUBLESHOOTING.md (errors met and fixed)
- backend/tests/conftest.py — extend Phase 4's fixtures with a TestClient fixture bound to the test database (dependency overrides or a test-scoped engine) and a helper that creates a user directly via the service/route; tests must never touch rentdb_dev
Do not modify: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, docs/phases/*, lessons/*, packages/rentcore/* (use rentcore where noted), scripts/*, migrations/versions/0001_master_data.py.

## 5. Behaviour to implement
Routes under /api/v1, JSON only. Error body exactly:
{"error": {"code": "CODE_IN_CAPS", "params": {...}, "message": "English fallback text"}}
Handlers: HTTPException -> use its status and a code from its detail (design a tiny helper raising HTTPException with a code+params, or a custom ApiError exception class); RequestValidationError (422) -> code "VALIDATION_ERROR" with params listing field names; RuleViolation from rentcore -> status 409 with its code and params (400 for codes ending in _invalid or "not_positive" style checks; keep one simple mapping: allocation/rule violations used later will be mapped explicitly then — for now 409); unexpected exceptions -> 500 code "INTERNAL_ERROR", never leak tracebacks in the response. `params` defaults to {} and `message` is the English fallback (Nepali lookup comes in Phase 12).

Health:
- GET /health -> data {"status": "ok", "api_version": "0.1.0", "schema_version": "<current alembic revision from the database>", "time": "<UTC ISO 8601>"}. No auth. Must work even before any user exists.

First-run owner:
- POST /setup/owner body {username, display_name, password}: allowed only when the users table has zero rows AND the request comes from loopback (127.0.0.1 or ::1). 403 SETUP_ALREADY_DONE if any user exists; 403 SETUP_LOCAL_ONLY if not loopback. Creates the user and returns the same user shape as POST /users (never the hash). Consider a tiny race guard (unique constraint on username is the final guard).

Auth:
- POST /auth/login body {username, password}. Throttle per (lowercased username, client address): 5 failures within 60 seconds -> 429 RATE_LIMITED with params {retry_after_seconds}; a successful login clears the counter for that key. Wrong username or wrong password -> 401 INVALID_CREDENTIALS (identical message and code for both). Inactive user with correct password -> 403 USER_DISABLED. Success: create user_sessions row (token_hash = sha256 hex of token, expires_at = now + 30 days), return {token, expires_at, user: {id, username, display_name, is_active}}. Token = secrets.token_urlsafe(32); returned once; never stored raw; never logged.
- POST /auth/logout (auth) -> set revoked_at on the calling session, 204.
- POST /auth/change-password (auth) body {old_password, new_password}: old wrong -> 400 WRONG_PASSWORD; new shorter than 8 -> 400 WEAK_PASSWORD; success: new hash, revoke all sessions of that user except the calling one, 204.
- GET /auth/me (auth) -> {user: {...}, expires_at}.

Users (all require auth):
- GET /users -> {items: [users...], total: n} ordered by username; fields id, username, display_name, is_active, created_at. Never password_hash.
- POST /users body {username, display_name, password}: username 3–30 chars, lower-case, letters/digits/underscore; duplicate -> 409 USERNAME_TAKEN; password rules below; returns 201 with the created user.
- PATCH /users/{id} body optional {display_name, is_active}: unknown id -> 404 USER_NOT_FOUND; is_active false on yourself -> 400 CANNOT_DISABLE_SELF; deactivating revokes that user's sessions; returns updated user.
- POST /users/{id}/reset-password body {new_password}: unknown -> 404; sets new hash, revokes all sessions of that user, 204.

Password rules: minimum 8 characters (no maximum beyond 200); hash format scrypt$16384$8$1$<salt_hex 16 bytes>$<hash_hex 32 bytes>; verify with hmac.compare_digest; never log, never return.

Authentication dependency (deps.py):
- get_db yields a Session (close in finally).
- current_user: reads Authorization: Bearer <token>; missing/invalid -> 401 NOT_AUTHENTICATED; hash token with sha256 and find a user_sessions row with that token_hash, revoked_at IS NULL, expires_at > now, whose user is_active; otherwise -> 401 SESSION_EXPIRED for expired, 401 NOT_AUTHENTICATED otherwise (do not reveal which part failed beyond expired). Return the user.
- Loopback rule: a dependency used on every route (middleware-style or router dependency): if request.client.host is not 127.0.0.1/::1/testclient, require header X-Device-Token; this phase has no devices, so always answer 401 DEVICE_TOKEN_REQUIRED for non-loopback callers. No bypass setting, no header that switches it off. TestClient's host counts as loopback.

Modules:
- passwords.py: hash_password, verify_password (+ parameter constants).
- tokens.py: new_session_token() -> (token, token_hash), hash_token(token).
- throttle.py: class LoginThrottle with allow(key) / record_failure(key) / reset(key), thread-safe enough for one process, in-memory, 5 failures / 60 s window; injectable clock for tests.
- errors.py: ApiError exception + handlers; response helper.
- deps.py, auth.py, users.py, schemas/* as described. Keep routers thin: validation and rules in small functions; no SQL in route bodies beyond calling a small repository function in the same file or a services/ module if you prefer (either is fine; state which in the handover).
No seed users. Tests create their own users.

## 6. Out of scope — do not build
Properties, units, tenants, agreements, dues, payments, readings, devices, pairing, sync, TLS/HTTPS/certificates, desktop/phone code, Nepali translations of messages, roles/permissions, refresh tokens, email, cookies (token in header only), CORS (same-PC clients use the same origin later; phone app does not need browser CORS), docs/PHASE_PROGRESS.md edits.

## 7. Tests (pytest, backend/tests/)
Use the test database only (name must end with _test; keep the Phase 4 guard). Build the schema with Alembic once; isolate tests by cleaning users and user_sessions between tests.

Write tests for:
1. GET /health -> 200, status ok, api_version 0.1.0, schema_version equals the alembic head, time parses as ISO.
2. POST /setup/owner succeeds once from loopback (201), second call 403 SETUP_ALREADY_DONE; a fake non-loopback caller gets 403 SETUP_LOCAL_ONLY (or 401 DEVICE_TOKEN_REQUIRED from the loopback rule — whichever your dependency order produces; state which and test that exact behaviour consistently).
3. Login success returns token; GET /auth/me with that token returns the user; without header -> 401 NOT_AUTHENTICATED; with garbage token -> 401 NOT_AUTHENTICATED.
4. Wrong password -> 401 INVALID_CREDENTIALS; unknown username -> same body and status; 6th failure within a minute -> 429 RATE_LIMITED, and the 429 response is not counted as a new failure indefinitely (a later attempt after reset works; use the injectable clock).
5. Inactive user -> 403 USER_DISABLED on login.
6. Logout -> 204; the old token then gets 401; the session row has revoked_at set.
7. Expired session -> 401 SESSION_EXPIRED (insert a session with past expires_at directly).
8. Password hashing unit tests: format prefix scrypt$16384$8$1$; two hashes differ; verify true/false; 7-char password -> 400 WEAK_PASSWORD on user creation.
9. POST /users duplicate username -> 409 USERNAME_TAKEN; invalid username ("A B", 2 chars) -> 422 VALIDATION_ERROR; response never contains password_hash or hash material.
10. PATCH /users/{id} self is_active=false -> 400 CANNOT_DISABLE_SELF; disabling another user revokes their sessions (their token stops working -> 401).
11. reset-password revokes old sessions; old password fails, new password logs in.
12. change-password wrong old -> 400 WRONG_PASSWORD; right old -> 204 and other sessions revoked while the calling session still works.
13. Error shape: every error response in the tests above has {"error": {"code": str, "params": dict, "message": str}} — add explicit assertions on one 401, one 409 and one 422.
14. DB check: user_sessions.token_hash is 64 hex chars and differs from the returned token; users.password_hash never equals the plain password.
15. Loopback rule: fake a non-loopback client on a protected route -> 401 DEVICE_TOKEN_REQUIRED (how to fake the host depends on your implementation; e.g. override request.client or test the dependency function directly — state what you did).
16. No secrets in responses or logs: an assertion that response texts for login/user creation contain no password/hash; logging configuration does not log request bodies for /auth/*.

Run: python -m pytest -q from the repository root. Also start the server once and exercise /docs manually:
- From backend/ with .venv active: `python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000`
- Open http://127.0.0.1:8000/docs in the browser; use /setup/owner, /auth/login, /auth/me in the page; paste in the handover what you saw (status and short response).

## 8. Acceptance criteria (Agent 1 will check each)
- Routes, status codes, error codes and shapes match §5 exactly.
- All §7 tests exist and pass; no earlier test removed or weakened; no test points at rentdb_dev or rentdb.
- No secret, password, hash or token in responses or logs; errors never expose tracebacks.
- scrypt parameters and token hashing match ARCHITECTURE.md §7; throttling is injectable/tested; loopback rule has no bypass.
- Dependencies: exactly fastapi, uvicorn, httpx added, pinned; requirements.txt otherwise unchanged in meaning.
- docs/API_DOCUMENTATION.md lists every endpoint with method, path, auth, request example, success response, error codes, and the error body shape.
- The manual /docs check was done and its result pasted; commit exists ("Phase 5: FastAPI skeleton, auth and users"); working tree clean; no Agent 1 document changed.

## 9. Commands you may run
From the repository root with .venv active: `python -m pytest -q`, `python -c "..."`, `git ...`, `pip install <allowed>`, `pip freeze`, `python scripts/check_env.py`. From backend/: `python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000` (stop it when done; do not leave it running), `python -m alembic current/history/upgrade head`. Do not bind to 0.0.0.0. Do not connect to rentdb (production). Do not run `git push` or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections, "none" where it applies), with exact outputs pasted, including the pytest summary and the manual /docs result. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md, stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### Request flow for a protected endpoint

```
Client:  GET /api/v1/auth/me
         Authorization: Bearer <token>
   |
   v
FastAPI router (api/auth.py) -> dependencies (api/deps.py)
   |-- get_db(): opens a SQLAlchemy Session          (closed after the request)
   |-- loopback check: caller is 127.0.0.1? pass      (else needs X-Device-Token -> 401)
   |-- current_user: sha256(token) -> user_sessions lookup
   |       no row / revoked        -> 401 NOT_AUTHENTICATED
   |       expires_at in the past  -> 401 SESSION_EXPIRED
   |       user inactive           -> 401 NOT_AUTHENTICATED
   |       ok -> User object
   v
Route body returns a dict  ->  FastAPI serialises JSON  ->  200 {"user": {...}, "expires_at": "..."}
```

Any raised `ApiError` / `HTTPException` / `RequestValidationError` / `RuleViolation` is caught by the handlers in `errors.py` and turned into:

```json
{"error": {"code": "INVALID_CREDENTIALS", "params": {}, "message": "Invalid username or password"}}
```

### Login flow and what is stored

1. Body validated (`username`, `password` strings; wrong types → 422 `VALIDATION_ERROR`).
2. Throttle checks the key `(username.lower(), client address)`: if 5 failures in the last 60 s → 429 with `retry_after_seconds`.
3. User looked up by lower-cased username; missing user and wrong password both produce the same 401 `INVALID_CREDENTIALS`. (Hash verification is skipped for a missing user in a way that does not reveal the difference; keep the code simple, the identical response is the requirement.)
4. Inactive user → 403 `USER_DISABLED`.
5. New token → `token_hash = sha256(token)`; insert `user_sessions` (`expires_at = now + 30 days`); commit.
6. Response includes the raw token once. The database has only the hash.

### Why these details matter

| Detail | Reason |
|---|---|
| Same 401 body for wrong user and wrong password | Prevents guessing which usernames exist |
| Raw token returned once, only hash stored | Database leaks do not become logins |
| 30-day expiry + `revoked_at` | Sessions can be ended (logout, password change, device revoke in Phase 8) |
| `change-password` keeps only the current session | You stay logged in on the device you are using; other devices must log in again |
| Loopback rule with no bypass | Phone traffic can never reach data without pairing; tested now, completed in Phase 8 |
| Codes in CAPS_SNAKE, `message` as fallback | Phase 12 maps codes to Nepali/English words without touching the server logic |
| `params` in errors | Lets the UI show details ("balance 4,000") without parsing English sentences |

### Where things live (files you will read most)

- `api/deps.py` — the two gates: your session, and the loopback rule. Read this first when an endpoint returns 401.
- `security/passwords.py`, `security/tokens.py` — small pure helpers; easy to test and read.
- `api/errors.py` — the single place that defines what an error looks like.
- `api/auth.py`, `api/users.py` — routes: read inputs via schemas, call small functions, return dicts.
- `schemas/*.py` — Pydantic models: field names, types, length limits. A request with the wrong shape never reaches your code; it becomes 422 `VALIDATION_ERROR`.

**Safe to change yourself:** messages in `message`, throttle limits in config-like constants, docstrings, adding a new harmless read-only endpoint following the same pattern.
**Do not change without understanding:** scrypt parameters and hash string format (existing hashes would stop verifying), the same-body rule for login failures, token hashing, expiry length, the loopback gate, error codes and shapes.

---

## G. Execution instructions

**Start the API (development)**

| Step | Folder | Command |
|---|---|---|
| 1 | any | Open VS Code in `<repo>`, terminal (Ctrl+`), activate `.venv` |
| 2 | `backend` | `python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000` |
| 3 | browser | Open `http://127.0.0.1:8000/docs` |
| 4 | docs page | Expand `POST /api/v1/setup/owner`, "Try it out", body `{"username":"ram","display_name":"Ram","password":"test-password-1"}`, Execute → expect 201 |
| 5 | docs page | Login with the same username/password → copy the `token` value |
| 6 | docs page | Click "Authorize" (top right), paste the token, then `GET /api/v1/auth/me` → 200 with your user |
| 7 | docs page | `GET /api/v1/health` → 200 with `"status": "ok"` |

What success looks like: step 6 shows `id`, `username: "ram"`, `display_name: "Ram"`.
Stopping: click in the terminal running uvicorn and press **Ctrl+C**. It prints "Shutting down" and you get the prompt back.
Restarting: run step 2 again. `--reload` watches files: saving a Python file restarts the server by itself while it is running.
Note: `setup/owner` succeeds only on an **empty** `users` table. Your dev database may already contain users from tests? No — tests use `rentdb_test`. If you already created "ram", log in instead; to start fresh, ask Agent 1 (do not truncate tables casually).

**Alternatives to the docs page (optional)** — PowerShell:

```powershell
curl.exe -s -X POST http://127.0.0.1:8000/api/v1/auth/login -H "Content-Type: application/json" -d '{\"username\":\"ram\",\"password\":\"test-password-1\"}'
```

PowerShell quoting is fussy; the `/docs` page is the recommended beginner path.

**Run tests**

| Folder | Command | Success |
|---|---|---|
| `<repo>` | `python -m pytest -q` | summary line with `passed`, no failures |

**Common errors and fixes**

| What you see | Cause | Fix |
|---|---|---|
| `[Errno 10048] error while attempting to bind on address ('127.0.0.1', 8000)` | Port 8000 already in use (another uvicorn still running) | Find the old window and Ctrl+C, or start with `--port 8001` for this session only |
| `Address already in use` after closing the window | Orphan server process | Reopen the terminal, start again; if it persists, restart the PC (Windows shows the port owner with `Get-NetTCPConnection -LocalPort 8000`) |
| `ModuleNotFoundError: No module named 'app'` | Uvicorn started from `<repo>` instead of `backend/` | `cd backend` first; or `python -m uvicorn app.main:app --app-dir backend` from `<repo>` |
| `401 NOT_AUTHENTICATED` although you logged in | Forgot "Authorize" in `/docs`, or the token was copied with quotes/spaces | Copy the `token` value only; click Authorize and paste; try `/auth/me` |
| `/docs` shows "Failed to fetch" | Server not running or stopped | Check the terminal still shows "Application startup complete" |
| `500 INTERNAL_ERROR` on `/health` | Database unreachable or migration not applied | Check MySQL service; run `python -m alembic upgrade head` from `backend/`; read the server terminal traceback |
| Tests fail with "must end with _test" | Test URL derived wrongly | Check `backend/.env` `DB_NAME` is `rentdb_dev`; the helper adds `_test`; don't edit around the guard |
| Tests fail with `Address already in use` / locked tables | Another pytest run still active | Close the other terminal; rerun |
| `422 VALIDATION_ERROR` where you expected 400 | FastAPI validated the body before your code ran (missing field, wrong type) | Read `params` in the error; send the right JSON shape; business checks like WEAK_PASSWORD return 400 |
| Browser shows the JSON error body instead of a page | You opened an API URL; that is correct | Errors are JSON by design; the `/docs` page is the friendly view |

---

## H. Testing and verification checklist

**Functional**
- [ ] `python -m pytest -q` from `<repo>`: all tests pass (rentcore + schema + API); paste the summary line.
- [ ] Server starts from `backend/`; `/docs` loads.
- [ ] In `/docs`: `/health` returns `status: ok` with a `schema_version`.
- [ ] `/setup/owner` creates the owner once (201); a second attempt returns 403 `SETUP_ALREADY_DONE`.
- [ ] Login returns a token; Authorize + `/auth/me` returns your user.
- [ ] `POST /auth/logout` returns 204; `/auth/me` with the same token afterwards returns 401.
- [ ] `GET /users` lists the user without `password_hash`.

**Negative**
- [ ] In `/docs`, login with a wrong password → 401 `INVALID_CREDENTIALS`; repeat 6 times quickly → 429 `RATE_LIMITED` (wait a minute or restart the server to clear the in-memory counter).
- [ ] Call `/auth/me` with no Authorize → 401 `NOT_AUTHENTICATED`.
- [ ] Send `POST /users` with password `"short"` → 400 `WEAK_PASSWORD`.
- [ ] Try `PATCH /users/{your id}` with `{"is_active": false}` → 400 `CANNOT_DISABLE_SELF`.
- [ ] From another device on your Wi-Fi (e.g. phone browser) open `http://<pc-ip>:8000/api/v1/health` → it cannot connect (server bound to 127.0.0.1). That is the intended state before Phase 8. (If Windows Firewall asks, deny.)

**Regression**
- [ ] `python scripts/check_env.py` → ALL GOOD.
- [ ] `python -m pytest packages/rentcore/tests -q` passes.
- [ ] `python scripts/backup_dev.py` still works (run once before starting Agent 2 and once after if you wish).
- [ ] `git status` clean; Phase 5 commit present.

---

## I. Completion gate

- [ ] Section H ticks with pasted evidence.
- [ ] Handover has all 10 sections; test output in full; manual `/docs` result included.
- [ ] Agent 1 reviews routes against prompt §5 and checks: error shape, code names, scrypt format, token hashing, throttle, loopback gate, no secrets in output.
- [ ] No package outside the allowed list; requirements pinned; no Agent 1 document changed; `rentcore` untouched.
- [ ] Local commit exists; Agent 1 verdict DONE; PHASE_PROGRESS updated.
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. What is stored in `users.password_hash`, and what is **not** stored anywhere?
2. A client sends the token in which header, and what does the server compare it with in the database?
3. Why do wrong username and wrong password give the same 401?
4. What does `Depends(current_user)` do for a route, and in what order do the checks run?
5. What does the API return when a request body is missing a required field, and where does that error come from?
6. Why is the loopback rule tested now although no phone can connect yet?
7. Where would you look first if Authorize with a fresh token gives 401 `SESSION_EXPIRED` even though you just logged in?

Self-check answers:
1. Stored: the scrypt string with parameters, salt and hash. Not stored: the plain password anywhere; the raw session token is not stored either, only its sha256 hash.
2. `Authorization: Bearer <token>`; the server hashes the token with sha256 and looks for that hex string in `user_sessions.token_hash` where the session is not revoked and not expired.
3. So an attacker cannot learn which usernames exist (account enumeration); both cases look identical.
4. It runs before the route body, opens/uses the database session, checks the bearer token against `user_sessions` and the user's active flag, and gives the route a ready User object; failures raise 401 before any route code runs.
5. 422 with code `VALIDATION_ERROR`; it comes from FastAPI/Pydantic validating the body before the route function is called, converted by our handler into the standard error shape.
6. It is a security control: the dependency and its test exist before any LAN binding does, so Phase 8 cannot forget it; until then it blocks everything non-local.
7. Compare the computer clock and the stored `expires_at` (30 days) — a wrong system date makes sessions appear expired; otherwise ask Agent 1 with the handover details. (Do not change the expiry to "fix" it.)

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** the pytest summary line, the list of error codes actually implemented (compare with prompt §5), the manual `/docs` result, whether `/setup/owner` was used on `rentdb_dev` (and the username only, never the password), and any wording differences in `API_DOCUMENTATION.md`.

**Files to preserve and pass forward:** `backend/app/` (api, security, schemas, main), `backend/tests/`, `docs/API_DOCUMENTATION.md`, `requirements.txt`, `backend/.env` (private), `rentcore` package.

**What Phase 6 needs from you:** a startable API with `/health`, `/setup/owner`, `/auth/login` and `/auth/me` working on `127.0.0.1:8000`; tests green; the API docs describing the error shape and codes. Phase 6 builds the desktop app shell that talks to these endpoints.
