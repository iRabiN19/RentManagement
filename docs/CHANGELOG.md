# Changelog

Newest first. One line per phase and per fix.

## Unreleased

- Phase 6 — `/health` now returns `setup_required`; `GET/PUT /api/v1/settings` with a key whitelist, defaults and validation; Flet 1.2 desktop app in `apps/desktop/` with API client, retry screen, first-run setup, login, navigation shell with placeholders, working Settings screen (general, change password, About), logout, labels dictionary and in-process backend runner.
- Phase 5 — FastAPI skeleton (`backend/app/main.py`), passwords with scrypt, hashed session tokens, login throttle, `/health`, `/setup/owner`, `/auth/*` and `/users/*` routes, one error body shape, API tests and `docs/API_DOCUMENTATION.md`.
- Phase 4 — database, SQLAlchemy models, first Alembic migration (0001_master_data), seed/backup/restore scripts and schema tests.
- Phase 3 — rentcore shared package (money, errors, rules) with pytest tests, editable install and pinned pytest.
- Phase 2 — functions, modules, classes and errors lessons under lessons/phase2/.
- Phase 1 — Python fundamentals lessons under lessons/phase1/.
- Phase 0 fix — environment check now reports when the MySQL service is not running.
- Phase 0 — project skeleton, environment check script, documentation set.

## Phase 7 - Android app foundation
- Added apps/mobile Flet 1.2 project with welcome and diagnostics screens.
- Added local_db.py SQLite schema module and tests.
- Added device checks: SQLite, secure storage (unavailable in Flet 1.2.2), Nepali font sample, rentcore money formatting, QR scanner trial (unavailable, fallback recorded).
- min_sdk_version = 29 (Android 10).

## Phase 7 follow-up - token storage fallback
- Replaced the failing SecureStorage diagnostic with an app-private file fallback.
- Added storage helpers write_token/read_token/delete_token with documented risk.
- Diagnostics card now reports "Token storage (fallback)" with OS-keystore risk note.
- Reduced the local SQLite schema to meta and pending_operations; snap_* tables move to Phase 14 with the real sync contract.
