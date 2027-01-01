# Changelog

Newest first. One line per phase and per fix.

## Unreleased

- Phase 10 — BS calendar facade (`rentcore/bs_calendar.py`), migration `0003_dues_readings_discounts`, idempotent monthly dues, opening balance/credit, rent changes, meter readings with correction chain, discounts and voids, derived ledger/status, new API routes and the desktop Dues page with due detail and agreement ledger.

- QR pairing now uses a `gharbhadha://pair` deep link scanned by the phone's normal camera; desktop Connect phone shows a QR code, the mobile app opens prefilled, and typed-code plus TOFU fingerprint comparison remain the fallback. Deep-link config added to the mobile build.

- Phase 9 — properties, units, tenants and open-ended agreements: `/properties`, `/properties/{id}/units`, `/units`, `/tenants`, `/agreements` routes with services, strict request schemas, derived occupancy, archive rules, locked agreement start, opening balance and charge ticks, terminate, and desktop Properties, Tenants, Start agreement and Agreement detail screens with shared form helpers.

- Phase 8 (in progress) — HTTPS backend launcher on port 8443 with the app certificate (`scripts/run_backend.py`, port from `API_PORT`, LAN bind by default, `--local` for this PC only); migration `0002_devices_pairing` (`devices`, `pairing_codes`); pairing endpoints (`/pairing/sessions`, `/pairing/claim`, `/devices`, `/devices/{id}/revoke`); device-token gate for non-local callers; desktop Devices screen with Connect phone dialog showing host, port, code and certificate fingerprint; phone pairing screen with first-use fingerprint match and pinned HTTPS client (`pc_client.py`, `paired_request`); pairing smoke test over HTTPS (in-process and 8443 listener) run by the APK build; firewall setup script `scripts/setup_firewall.ps1`; APK rebuilds recorded in `docs/APK_UPDATE_LOG.md`.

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
