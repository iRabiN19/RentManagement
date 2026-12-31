# Example Copy-Paste Prompt — Phase 5: FastAPI and login

Give everything between the two lines below to the implementation agent (Agent 2). Nothing outside the lines is part of the prompt.

---

You are Agent 2 (implementation agent) for the Rent Management Application. You write and change code only. Agent 1 (planner) owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase

Build the backend API skeleton: health check, one error format, user accounts, login sessions, password hashing, throttling, and API tests. After this phase, a user can be created, a desktop client can log in, and every later endpoint has a working auth guard to build on.

Requirements covered: GEN-03, USR-01, USR-02, USR-03 (fields only), USR-04, SEC-01, SEC-03, SEC-04 (login part), LANG-03 (error shape and codes), QA-01.

## 2. Read these first (do not edit them)

- `ARCHITECTURE.md`: §4.2 (network), §5.1 (database conventions), §6.1 (API conventions), §7 (authentication), §13 (environments).
- `REQUIREMENTS.md`: USR-01, USR-02, USR-04, SEC-01, SEC-03, SEC-04, LANG-03.
- `DECISIONS.md`: D-02, D-06.
- `PHASE_PROGRESS.md`: confirm Phase 4 status is Done.

If the repository does not match the "Assumed state" below, stop and report the difference. Do not redesign.

**Assumed state:** the repository follows ARCHITECTURE.md §3. `backend/` has a FastAPI app factory (`app/main.py`), `config.py`, a SQLAlchemy session helper, and Alembic migrations with at least the tables described in Phase 4. `rentcore/` exists. `pytest` runs. `.env` is git-ignored.

## 3. Allowed dependencies (exact list, no others)

Already installed from earlier phases: `fastapi`, `uvicorn`, `sqlalchemy`, `alembic`, `pymysql`, `cryptography`, `pydantic-settings`, `pytest`, `httpx`.
Do not add any new package. Do not add `passlib`, `python-jose`, `pyjwt`, `bcrypt` or `argon2`. Password hashing uses the standard library (`hashlib.scrypt`, `secrets`) as described in ARCHITECTURE.md §7.

## 4. Files to create or modify

Create:
- `backend/app/security/passwords.py` — hash and verify passwords.
- `backend/app/security/tokens.py` — create session tokens, hash tokens.
- `backend/app/security/throttle.py` — small in-memory failure counter.
- `backend/app/api/deps.py` — dependencies: database session, current user, loopback check, optional device-token check (stub only; full device tokens come in Phase 8).
- `backend/app/api/errors.py` — error helper and exception handlers.
- `backend/app/api/auth.py` — `/setup/owner`, `/auth/login`, `/auth/logout`, `/auth/change-password`, `/auth/me`.
- `backend/app/api/users.py` — list, add, edit, reset password.
- `backend/app/schemas/auth.py`, `backend/app/schemas/users.py` — request/response models.
- `backend/tests/conftest.py`, `backend/tests/test_auth.py`, `backend/tests/test_users.py`, `backend/tests/test_health.py`.

Modify:
- `backend/app/main.py` — register routers, exception handlers.
- `backend/app/db/models.py` — add `User` and `UserSession` models if missing.
- `backend/app/migrations/` — add ONE new Alembic revision if the tables or columns are missing. Never edit an applied migration.
- `backend/app/config.py` — settings for DB URL, host, port, environment name.
- `.env.example` — placeholder values only (no real secrets).
- `docs/API_DOCUMENTATION.md` — add the endpoints below.
- `PHASE_PROGRESS.md` — only Agent 1 edits this. Do not change it.

## 5. Behaviour to implement

All routes under `/api/v1`. JSON only. Error body exactly:
`{"error": {"code": "CODE_IN_CAPS", "params": {...}, "message": "English fallback text"}}`.
`Accept-Language: ne` or `en`; default `ne`; include `message` in that language only if `rentcore.messages` has it, otherwise English.

**Tables (if not already present):**
- `users`: id, username (unique, lower-case, 3–30 chars: letters, digits, `_`), display_name, password_hash, is_active (default true), created_at, updated_at.
- `user_sessions`: id, user_id (FK users), token_hash (unique, 64 hex chars), device_id (nullable, no FK yet), created_at, expires_at, revoked_at (nullable).

**Password rules:** minimum 8 characters. Stored as a single string: `scrypt$n$r$p$<salt_hex>$<hash_hex>` with n=16384, r=8, p=1, 16-byte salt, 32-byte hash, compared with `hmac.compare_digest`. Never log or return a password or hash.

**Session token:** `secrets.token_urlsafe(32)` returned once. DB stores only `sha256(token)` hex. Expiry: created_at + 30 days. A request is authenticated when it has `Authorization: Bearer <token>`, the hash matches a session that is not expired and not revoked, and the user is active.

**Endpoints:**
- `GET /health` — no auth. Returns `{"status": "ok", "api_version": "0.1.0", "schema_version": "<alembic head>", "time": "<UTC ISO>"}`.
- `POST /setup/owner` — no auth, allowed only if `users` has zero rows and the request comes from loopback (127.0.0.1). Body: username, display_name, password. Creates the first user. If any user exists → 403 `SETUP_ALREADY_DONE`.
- `POST /auth/login` — username, password. Throttle: 5 failed attempts per username+source address per 60 seconds → 429 `RATE_LIMITED` with `retry_after_seconds`. Success: creates a session, returns `{token, expires_at, user: {id, username, display_name, is_active}}`. Wrong username or password → 401 `INVALID_CREDENTIALS` (same message for both; do not reveal which). Inactive user → 403 `USER_DISABLED`.
- `POST /auth/logout` — auth required. Sets `revoked_at` on the calling session. 204.
- `POST /auth/change-password` — auth required. Body: old_password, new_password. Wrong old → 400 `WRONG_PASSWORD`. Success: changes hash and revokes all sessions of that user except the current one. 204.
- `GET /auth/me` — auth required. Returns user and session expiry.
- `GET /users` — auth required. Returns all users (id, username, display_name, is_active, created_at). Never hashes.
- `POST /users` — auth required. username, display_name, password (rule above). 409 `USERNAME_TAKEN` on duplicate. Returns created user.
- `PATCH /users/{id}` — auth required. display_name and/or is_active. A user cannot deactivate themselves → 400 `CANNOT_DISABLE_SELF`. Deactivating a user revokes their sessions. Returns updated user.
- `POST /users/{id}/reset-password` — auth required. Body: new_password. Sets the new hash and revokes all sessions of that user. 204.

**Loopback rule (already designed):** any request from a non-loopback address must carry a valid `X-Device-Token` or get 401 `DEVICE_TOKEN_REQUIRED`. In this phase no devices exist yet, so the dependency exists and returns 401 for non-loopback callers. Do not add a bypass. Do not make the server listen on `0.0.0.0` by default in dev.

**Attribution:** a `current_user` dependency returns the user object; later phases use `current_user.id` for `created_by`. Never take a user id from the request body.

**Seed data:** none in the API. Tests create their own users.

## 6. Out of scope — do not build

Properties, units, tenants, agreements, payments, devices, pairing, sync, TLS certificate, desktop or phone code, Nepali translation of responses beyond `Accept-Language` code lookup when a key already exists in `rentcore.messages`, refresh tokens, roles/permissions, password reset by email.

## 7. Tests (pytest, `backend/tests/`)

Use a separate test database from `RENTAPP_TEST_DB_URL` (must contain `_test`; refuse to run otherwise). Create the schema with Alembic, and drop it after the session.

Write tests for:
1. `/health` returns ok and the current Alembic head.
2. Setup owner works once from loopback; a second call returns 403.
3. Login with correct credentials returns a token; the token works on `/auth/me`.
4. Login with wrong password returns 401 `INVALID_CREDENTIALS`; 6th failure within a minute returns 429.
5. Disabled user cannot log in (403 `USER_DISABLED`).
6. Logout revokes the session: the same token then gets 401.
7. Expired session gets 401 (insert a session with past `expires_at` directly in the test).
8. Password hashing: hash starts with `scrypt$16384$8$1$`, two hashes of the same password differ, verify accepts the right password and rejects a wrong one, short password rejected with 422/400 `WEAK_PASSWORD`.
9. `POST /users` rejects duplicate username (409) and never returns `password_hash` in any response.
10. Deactivating a user revokes their sessions; self-deactivation returns 400.
11. Reset password revokes old sessions and the new password works.
12. Change password with wrong old password fails; with right old password revokes other sessions but keeps the current one.
13. Error body shape check on one 401 and one 409 response (keys `code`, `params`, `message`; HTTP status matches).
14. DB check: the `user_sessions.token_hash` column contains a 64-character hex string different from the token returned.

Run: `python -m pytest backend/tests -q` from the repository root.

## 8. Acceptance criteria (Agent 1 will check each)

- All endpoints in §5 answer as specified; status codes match.
- No secret, password, hash or token appears in logs or responses.
- `git grep -i "password" -- backend/app` shows no hard-coded password, and no `.env` file is tracked.
- The non-loopback rule is covered by one test that fakes a non-loopback client and expects 401 `DEVICE_TOKEN_REQUIRED`.
- New Alembic revision upgrades from empty and downgrades cleanly on the test database; no old migration edited.
- `ruff`/formatter clean if the project uses them; no new dependencies added.
- The tests in §7 pass; no previously passing test is removed or weakened.
- `docs/API_DOCUMENTATION.md` lists the new endpoints with request/response examples and error codes.
- No file outside §4 was modified.

## 9. Commands you may run

From the repository root (with `.venv` active): `python scripts/run_backend.py` runs the backend over HTTPS on port 8443 (LAN bind by default, `--local` for this PC only; port from `API_PORT` in `backend/.env`). Migrations run from `backend/` (with `.venv` active): `python -m alembic upgrade head`, `python -m alembic revision --autogenerate -m "..."`. Tests: `python -m pytest -q`.
Do not run commands against `rentdb` (production name) or touch `rentdb_dev` in tests. Do not run `git push` or rewrite history. Commit locally with the message `Phase 5: FastAPI skeleton, auth and users`.

## 10. Report back in exactly this format (Agent 1's review depends on it)

1. Files created
2. Files modified
3. Dependencies added (expected: none)
4. Commands executed
5. Tests performed
6. Test results (counts passed/failed, and the full output of any failure)
7. Outstanding issues or deviations from this prompt (say "none" if none)
8. Git commit reference
9. How to run: exact commands to start the API and try one login
10. Suggested next steps

If any instruction here conflicts with `ARCHITECTURE.md` or `REQUIREMENTS.md`, stop and report the conflict instead of guessing.

---

## How to use this format (note for you, not part of the prompt)

- **One prompt = one phase.** Each phase of the playbook will have a prompt in this same shape, with the same ten sections and the same report format at the end.
- **You paste the block; you keep the report.** When Agent 2 answers, bring its ten-point report back to me. The phase is only "Done" after I check the acceptance criteria, not when the agent says it is complete.
- **Sections that protect you:** §3 (no surprise packages), §6 (no scope creep), §8 (how I judge), §9 (what it may run), §10 (its report must fit a fixed format).
