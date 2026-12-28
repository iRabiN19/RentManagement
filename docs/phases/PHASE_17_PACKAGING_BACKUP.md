# Phase 17 — Packaging, Backup and Final Handover

Requirements: **SET-04**, **SET-05**, **SET-01** (backup keys), **DB-05**, **ARCH-07**, **GEN-01**, **GEN-02** (final real-use acceptance), **SEC-03** (live HTTPS on LAN check), **REP-05/06** (exports on the packaged app), **QA-01**, **QA-02**, **D-36**, **D-37**.
Risk closed here: **S2** (packaging and one-icon start, first tried in Phase 6's dry run).
One new database tool use (not a Python package): the MySQL command-line tools `mysqldump` and `mysql`, already installed with MySQL on the PC. **No new Python package, no migration.**
Estimated time: 14–20 hours (plus the owner's own install-and-use steps).

---

## A. Phase overview

**What is built:** the app becomes a real product the owner installs and keeps using: a Windows installer (one icon; the backend starts inside the app), the final Android APK, automatic daily backup with "Back up now" and a confirmed restore, the firewall step for phone access, every document finished, and the final handover.

### 1. Backup and restore (backend + desktop)
- **Backup service** — `backend/app/services/backup_runner.py` (moved from the dev scripts, one copy) and `backend/app/services/backups.py`, `backend/app/api/backups.py`:
  - **Where:** the `backup_folder` setting; when it is empty use `Documents\RentAppBackups` (create if missing). If the folder cannot be created or written → `BACKUP_FOLDER_INVALID` (400).
  - **How:** `mysqldump` (single transaction, no tablespaces lock; credentials passed through a temporary defaults file that is deleted afterwards, same pattern as `scripts/backup_dev.py`) writes `backup_YYYYMMDD_HHMMSS_<kind>.sql` with `kind` = `auto`, `manual` or `pre_restore`; next to it a small sidecar `backup_…_<kind>.json`: `{kind, created_at_utc, created_by, app_version, schema_revision (alembic head at the time), database, size_bytes, sha256 (of the .sql file)}`. `scripts/backup_dev.py` and `scripts/restore_dev.py` call the same runner.
  - **Endpoints (auth required; desktop loopback):**
    - `GET /api/v1/backups` → `{folder, backup_hour, retention: 30, last_backup, last_automatic_backup, entries: [...]}` newest first (sorted by file time, then name); entries are `{name, kind, created_at_utc, size_bytes, app_version, schema_revision, created_by}`; unreadable or orphan `.sql` files are listed with `corrupt_metadata: true` instead of failing the whole list.
    - `POST /api/v1/backups` → "Back up now": creates a `manual` backup and returns 201 with the entry. Errors: `BACKUP_FOLDER_INVALID` 400, `MYSQL_TOOLS_NOT_FOUND` 500 (clear message: install the MySQL command-line tools or add them to PATH), `BACKUP_FAILED` 500 (generic message; details in the log, never a password).
    - `POST /api/v1/backups/{name}/restore` with body `{"confirm_name": "<the exact backup file name>"}`. See the restore steps below. Errors: `INVALID_BACKUP_NAME` 400 (name must match `^backup_\d{8}_\d{6}_(auto|manual|pre_restore)\.sql$` — blocks path tricks), `BACKUP_NOT_FOUND` 404, `RESTORE_CONFIRMATION_MISMATCH` 400, `BACKUP_FILE_CORRUPT` 400 (file missing or sha256 differs from the sidecar), `RESTORE_LOCAL_ONLY` 403 (non-loopback caller — phones can never restore), `RESTORE_FAILED` 500.
  - **Automatic daily backup (SET-04):** a small asyncio timer started in the app lifespan (no scheduler library; ARCHITECTURE §16) checks every 60 seconds: compute `auto_backup_due(now_local, today_has_auto_backup, backup_hour)` — due when local hour ≥ `backup_hour` and no `auto` backup exists with local date today. If the app was off at `backup_hour`, the backup runs at the first check after the next start that day. Runs in a worker thread; a failure logs the reason and is retried at the next check; a failure never stops the app. Runs in dev and packaged builds (so you can test it).
  - **Retention:** after each successful `auto` backup delete the oldest `auto` backups so that only the latest **30** remain (`.sql` + `.json` pair). `manual` and `pre_restore` backups are **not** auto-deleted; the owner removes old ones from the folder if wanted. (D-36)
  - **Restore steps (SET-05, DB-05)** — `restore_backup(name, confirm_name)`:
    1. Validate name, file and sha256; compare `confirm_name` with the name exactly.
    2. Create a safety backup `pre_restore` first. If it fails, abort with `RESTORE_FAILED` (nothing changed).
    3. Set the **maintenance flag**: while it is set, every other API request gets 503 `MAINTENANCE` (localised). The restore request itself continues.
    4. Drop and recreate the database and import the backup file with the `mysql` client (shared runner with `scripts/restore_dev.py`).
    5. Run `alembic upgrade head` (a backup from an older version gets the newer schema; a backup from a **newer** schema than the code is refused before import? it fails at step 5 → roll back from the safety backup).
    6. Dispose the SQLAlchemy connection pool (`engine.dispose()`), run `ensure_dues()`, check health (`SELECT 1` + schema revision = head).
    7. On any failure in steps 4–6: import the `pre_restore` safety backup back, clear the flag, return `RESTORE_FAILED` with a message that names the safety backup. On success: clear the flag and return `{restored_from, safety_backup, schema_revision, message}`.
    - **After a restore, what the owner sees:** sessions and paired devices come from the backup too. A login made after the backup is gone → the desktop goes back to the login screen with the message "Restore complete. Log in again." A phone paired after the backup must pair again (QR); a phone paired before it keeps working after its next sync. Payments made after the backup are gone (they are in the `pre_restore` safety backup). The desktop shows these warnings in the confirmation dialog and logs them.
  - **Error catalogue:** add `BACKUP_FOLDER_INVALID`, `BACKUP_FAILED`, `BACKUP_NOT_FOUND`, `INVALID_BACKUP_NAME`, `RESTORE_CONFIRMATION_MISMATCH`, `BACKUP_FILE_CORRUPT`, `RESTORE_LOCAL_ONLY`, `RESTORE_FAILED`, `MAINTENANCE`, `MYSQL_TOOLS_NOT_FOUND` with EN + NE messages and error-code coverage.
- **Desktop Settings → Backup section:**
  - Backup folder: text field + Browse button (Flet directory picker), saved with Settings; shows the default path hint when empty. Backup hour: dropdown 0–23 saved in Settings.
  - **Back up now** button (spinner, then a confirmation with the file name; errors mapped).
  - Backup list (from `GET /backups`): date/time in the active calendar, kind word (automatic / manual / before restore), size, app version, schema short; a **Restore** button on each row and a **Refresh** button. Empty state text ("No backups yet").
  - Restore dialog: warning text (data after the backup is lost; a safety backup will be made first; you will need to log in again; phones paired after the backup must pair again; the app must stay open) and a text field: "Type the backup file name to confirm" (the exact name shown above the field; Paste allowed). Confirm button enabled only when the text matches. Busy indicator; on success the desktop clears the token and returns to the login screen with the success message; errors mapped.
  - All strings in the catalogue (EN + NE), calls off the UI thread, no backup path or metadata secret logged.

### 2. Packaging (S2, GEN-01, GEN-02)
- **Spike S2 first — a packaging dry run** (before writing the backup code) using the current app: `flet build windows` from `apps/desktop` and `flet build apk` from `apps/mobile`; install the Windows output on the PC and run it. Record: build commands and time, output paths and sizes, whether the packaged app could import and start the backend thread, find `packages/rentcore`, `backend/app`, `backend/assets/fonts` (Nepali PDF), `alembic.ini` + `migrations/`, and open `%LOCALAPPDATA%\RentApp\`. If the bundling cannot include the backend cleanly, stop and report the blocker to Agent 1 (S2 fail) instead of inventing a new architecture. The same dry run for the APK: install on the real phone, pair to the **packaged** backend (not the dev one), record the result.
- **Version:** one number, `1.0.0`, from a single place (`rentcore/version.py`, `APP_VERSION = "1.0.0"`), used by `/health`, the desktop title/About, backup metadata and the build files. `CHANGELOG.md` gets the 1.0.0 entry.
- **Packaged desktop boot flow** (D-37) — `apps/desktop/main.py` + `src/backend_runner.py` (the thread start built in Phase 6, finished here):
  1. App data folder `%LOCALAPPDATA%\RentApp\` (`.env`, `tls\`, `logs\`).
  2. If `.env` is missing: show the **Database setup dialog**: host (fixed `127.0.0.1`), port (3306), MySQL user, password, database name (`rentdb`), "Test connection" button. On success write `%LOCALAPPDATA%\RentApp\.env` with those values plus a random `SECRET_KEY` (never shown, never logged) and `RENTAPP_ENV=production`; file readable only by the user. Failure shows a plain message (wrong password, server not running) — never the password.
  3. If the TLS certificate/key is missing in `tls\`, generate the self-signed certificate (reuse the Phase 5 certificate code; the fingerprint is the one shown on the Devices screen).
  4. Start the backend in a thread on `127.0.0.1:8443` (HTTPS) when the `allow_lan` setting is false, or `0.0.0.0:8443` when it is true; packaged start always uses HTTPS. On start the backend runs `alembic upgrade head`; if the database schema revision is **newer** than the code, stop with the message `SCHEMA_TOO_NEW` ("This database was made by a newer version of the app. Install the newer app."). Logs go to `%LOCALAPPDATA%\RentApp\logs\`.
  5. Wait for `/health`, then continue with the existing first-run setup (owner user + settings) or login. Desktop API base URL `https://127.0.0.1:8443`; the desktop must accept the self-signed certificate for loopback (as built in Phase 6/8 — confirm).
  6. Changing `allow_lan` in Settings shows "Restart the app to apply"; the packaged app does not restart itself.
  - Dev mode is unchanged: `RENTAPP_EXTERNAL_BACKEND=1`, backend on `127.0.0.1:8000` over HTTP.
- **Build and release steps** — documented in `docs/RELEASE_CHECKLIST.md` and run once by Agent 2 with the owner:
  - Build Windows from `apps/desktop` (`flet build windows`) and the APK from `apps/mobile` (`flet build apk`).
  - Copy the Windows installer (or portable output) and the APK into `release/` at the repo root (git-ignored): `release/RentApp-1.0.0-Setup.exe` (or the exact name flet produces — record it), `release/RentApp-1.0.0.apk`, and `release/SHA256SUMS.txt` (SHA256 of both, produced with `Get-FileHash`). Release files are **not committed** to Git; the handover lists their names, sizes and hashes.
  - `scripts/setup_firewall.ps1`: idempotent script that adds the inbound rule for TCP 8443 on the Private profile (`New-NetFirewallRule -DisplayName "RentApp Desktop" …`), run once in an elevated PowerShell by the owner; also an optional `-Remove` switch. Documented in USER_GUIDE.
- **Update rules for later versions** (documented, not automated beyond what exists): back up first, install the new version over the old one, migrations run on start, a newer-schema database is refused. The practice of a backup before every install is in RELEASE_CHECKLIST.

### 3. Documents finished
- `README.md` (root): what the app is, requirements, quick start for the owner, project layout, where every doc lives, version.
- `docs/USER_GUIDE.md` (owner's guide, plain words): install, first run (MySQL, DB setup dialog, firewall script, owner account, landlord settings), daily use in order (properties → units → tenants → agreements → readings → dues → payments → receipts → discounts → dashboard → reports), phone pairing (QR, Wi-Fi, reconnect, revoke), language and calendar switches, Users, Backup folder and hour, Back up now, Restore with typed confirmation and what changes after a restore, update steps, where data lives, everyday troubleshooting, the five glossary words.
- `docs/BACKUP_AND_RESTORE.md`: what a backup contains, where it goes, schedule and retention, the restore steps (app and manual `restore_dev.py`/MySQL route for DB-05), what is lost after a restore, practice restore steps, personal-data warning.
- `docs/RELEASE_CHECKLIST.md`: version bump place (one file), build commands for Windows and APK, copying to `release/`, SHA256, install test on the PC, phone install test, backup-before-update rule, what to do when a migration fails (matching TROUBLESHOOTING).
- `docs/FINAL_HANDOVER.md`: the final state for the owner — what was built, requirement audit summary (link to `docs/REQUIREMENTS_AUDIT.md` and `docs/SECURITY_AUDIT.md`), release files with hashes, how to start and stop, where the data, backups and logs are, maintenance routine (weekly: check backups, export monthly report; monthly: copy backups to another drive), known limits and deferred items, what to do if the PC fails (restore on a new PC: install MySQL, install the app, point to the backup folder, restore), and the support notes the owner needs.
- Updates to existing docs: `TROUBLESHOOTING.md` (backup folder, `mysqldump` not found, restore failures, `SCHEMA_TOO_NEW`, firewall, packaged start), `DEVELOPMENT_SETUP.md` (dev scripts now call the backend runner; packaging commands), `API_DOCUMENTATION.md` (the three backup endpoints), `CHANGELOG.md` (1.0.0), `DATABASE_SCHEMA.md` (no schema change — note only if needed). `docs/REQUIREMENTS_AUDIT.md` gets the SET-04, SET-05, DB-05, GEN-01/02 and SEC-03 rows updated with the evidence from this phase. `docs/SECURITY_AUDIT.md`: the "HTTPS on LAN" line is closed with a live test result (phone paired and synced over Wi-Fi against the packaged backend).

**Why this phase is necessary:** until now the app ran from two terminals on the dev PC. The owner needs one icon to start it, a phone app that connects to it, and backups the owner can trust when a payment is deleted by mistake or the PC fails. This phase makes the app installable, recoverable and documented, and proves the whole thing once in real use.

**After this phase:** the owner installs `RentApp-1.0.0-Setup.exe` on the PC and `RentApp-1.0.0.apk` on the phone, uses every feature over Wi-Fi, backs up and restores, and has the final handover document to keep.

---

## B. Learning objectives

### 1. A backup is a file plus a label

- **Meaning:** a `.sql` dump alone tells you nothing about which app version or schema made it. The sidecar `.json` (time, version, schema revision, size, SHA256) lets the app list backups with their dates and refuse a damaged file before it touches the database. The SHA256 is a fingerprint: one changed byte and the restore stops.
- **Where used:** `services/backups.py`, restore validation, `test_backups.py`.
- **Compare:** `mysqldump` scripts plus a manifest file in operations work; a checksum next to a download.

### 2. A safe restore: confirm, save a safety copy, lock, replace, check

- **Meaning:** restore is the most dangerous button in the app. It needs a typed confirmation, it first saves the current state (`pre_restore`), it blocks other requests while the database is replaced, and it keeps a way back if any step fails. Nothing is overwritten without a copy of what was there.
- **Where used:** `restore_backup`, maintenance flag middleware, desktop restore dialog.
- **Compare:** database restore procedures; "verify after deploy"; a `try/rollback` pattern at database level.

### 3. After a restore, the whole app looks like the backup

- **Meaning:** the backup holds every table, including users' sessions and paired devices. So the app's identity state returns to that moment too: a login made later is gone (log in again), a phone paired later must pair again, a payment made later is gone (it lives in the safety backup). The UI says this before the owner confirms.
- **Where used:** restore dialog warnings, `docs/BACKUP_AND_RESTORE.md`, `FINAL_HANDOVER.md`.
- **Compare:** restoring a full server snapshot, not only the business tables.

### 4. A timer without a scheduler library

- **Meaning:** "automatic daily backup when the app runs" needs one small loop: every minute ask a pure function "is a backup due?" (hour reached, none today) and run it in a worker thread if yes. A pure function of (now, last backup date, hour) is easy to test with fake times. If the PC was off at the backup hour, the next start that day catches up.
- **Where used:** lifespan timer in `main.py`, `auto_backup_due(...)`, its unit test.
- **Compare:** cron or Task Scheduler — not available cross-platform here, so an asyncio timer (allowed by ARCHITECTURE §16).

### 5. One version number, one place

- **Meaning:** `APP_VERSION` lives in `rentcore/version.py`; the API `/health`, the desktop About/title, backup metadata, the build files and the changelog all use it. Changing a release means changing it once.
- **Where used:** `rentcore/version.py`, release checklist.
- **Compare:** `composer.json` version + config; a single `VERSION` file.

### 6. A packaged app that starts its own server

- **Meaning:** in development two terminals run the API and the desktop. In the product, the desktop app starts the API **inside itself** (a background thread), on HTTPS port 8443, and waits for `/health` before showing the window. The first packaged start also collects the database connection and writes it to `%LOCALAPPDATA%\RentApp\.env`, because there is no `backend/.env` on the owner's PC.
- **Where used:** `main.py`, `backend_runner.py`, DB setup dialog, packaged boot flow.
- **Compare:** Electron apps that start a local process; Laravel's `artisan serve` is only for development — production uses one entry point.

### 7. Packaging as a spike

- **Meaning:** building the desktop app with its Python backend inside, and the APK, can fail for reasons unrelated to business logic (missing files in the bundle, fonts, permissions). So the first thing done is a dry run on the current code (S2), before any new feature work, and the phase stops for a decision if the bundle cannot work.
- **Where used:** section D/G of this phase and the handover.
- **Compare:** CI smoke test of a build before adding features.

---

## C. Prerequisites

- Phase 16 is **Done**: all tests pass including guard and security tests; the requirement audit has no open Gap; the backend runs cleanly.
- MySQL 8.4 is installed with its `bin` folder available, or the Agent notes where `mysqldump.exe` and `mysql.exe` live (add to the handover; the app looks in PATH and the default install folder, or uses `MYSQL_BIN`).
- The PC's Windows account has access to `Documents\RentAppBackups`; the owner (or Agent 2) can run an elevated PowerShell for the firewall rule.
- Real Android phone available for the final pair/sync test (owner step).
- `release/` in `.gitignore`; backup of the dev database taken.

---

## D. Environment preparation

| Step | Folder | Command | Expected |
|---|---|---|---|
| 1 | `<repo>` | `.venv` active: `python scripts/check_env.py` | ALL GOOD |
| 2 | `<repo>` | `python -m pytest -q` | baseline passing |
| 3 | `<repo>` | `python scripts/backup_dev.py` | backup file printed |
| 4 | `<repo>` | `Get-Command mysqldump, mysql \| Select-Object Name, Source` (PowerShell) | both tools found; if not, locate `C:\Program Files\MySQL\MySQL Server 8.4\bin` |
| 5 | `<repo>` | `git status` | clean |
| 6 | `apps/desktop` | `flet --version`; `flet build windows --help` | flet build available |
| 7 | `apps/mobile` | `flet build apk --help` | available; phone connected or APK installable |

Create `release/` only when building; add `release/` to `.gitignore` (if not already there). The packaged app writes to `%LOCALAPPDATA%\RentApp\`; make sure the old copy (if any) is removed before the first test install.

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 17 — packaging, backup and final handover)
Make the app a finished product: automatic daily backup, "Back up now" and confirmed restore (backend + desktop); package the Windows desktop app (one icon, backend inside) and the final Android APK; firewall script; all documents finished; final real-use acceptance on the PC and the phone where possible; final handover.

Requirements covered: SET-04, SET-05, SET-01 (backup_folder, backup_hour), DB-05, ARCH-07, GEN-01, GEN-02, SEC-03 (live LAN HTTPS test), QA-01, QA-02, D-36, D-37; risk S2 closed. Do the S2 packaging dry run FIRST (section A.2) and stop with a report if it fails.

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §4.1–4.4 (runtime, network, data folders), §6.2 (backups rows), §9 (sync — phones re-sync after restore), §12 (backup and recovery), §13 (environments, packaging, updates), §14 (S2), §15 (security), §16 (no scheduler framework), §17
- docs/REQUIREMENTS.md: SET-01, SET-04, SET-05, GEN-01, GEN-02, DB-05, QA-01, QA-02, SEC-03, USR-05
- docs/DECISIONS.md: D-03, D-07, D-24, D-36, D-37
- docs/phases/PHASE_04_DATABASE.md (scripts/backup_dev.py and restore_dev.py, credential temp file, mysqldump approach), PHASE_05_FASTAPI_LOGIN.md (certificate generation, health), PHASE_06_DESKTOP_FOUNDATION.md (backend_runner, data folders), PHASE_17_PACKAGING_BACKUP.md sections B and F
- docs/REQUIREMENTS_AUDIT.md, docs/SECURITY_AUDIT.md (from Phase 16), docs/RELEASE_CHECKLIST (if present), docs/TROUBLESHOOTING.md, docs/DEVELOPMENT_SETUP.md, docs/CHANGELOG.md, README.md

Assumed state: Phases 0–16 Done. Dev: backend on 127.0.0.1:8000 over HTTP started by scripts/run_backend.py; desktop started with RENTAPP_EXTERNAL_BACKEND=1 and API base URL env RENTAPP_API_URL; scripts/backup_dev.py and restore_dev.py work against backups/dev using a temporary credentials file; Settings has backup_folder (default "") and backup_hour (default 2), allow_lan; desktop has backend_runner.py with wait_for_health and start_backend_thread (not yet fully used); TLS cert generation code exists from Phase 5 (self-signed, fingerprint shown on Devices); alembic.ini + migrations exist under backend/; phone builds with flet build apk from apps/mobile; all tests pass; docs/REQUIREMENTS_AUDIT.md exists.

## 3. Allowed dependencies (exact list, no others)
- No new Python package. Use the MySQL CLI tools mysqldump and mysql (installed with MySQL; find them on PATH, in MYSQL_BIN, or in C:\Program Files\MySQL\MySQL Server 8.4\bin; clear error MYSQL_TOOLS_NOT_FOUND if missing). Standard library for timers (asyncio), subprocess, hashlib, shutil, tempfile. openpyxl, reportlab, uharfbuzz etc. already present.
- No APScheduler, no apsw, no zip libraries, no installer framework.

## 4. Work items

### A. S2 packaging dry run FIRST
1. Windows: from apps/desktop run flet build windows with the backend included; install/run the output on this PC. Find out exactly how the bundle picks up packages/rentcore, backend/app, backend/assets/fonts, alembic.ini and migrations/, and what the packaged main.py must do to import and start them. Record time, output paths, sizes, errors.
2. APK: from apps/mobile run flet build apk; install on the real phone if connected; pair the phone to the PACKAGED backend (LAN HTTPS 8443) and do one sync. If no phone is connected, record the build result and "live test awaits owner".
3. If the bundle cannot include the backend cleanly or the packaged app cannot start, stop and report the S2 evidence to Agent 1 (do not redesign the architecture). Otherwise continue and record the working recipe in docs/RELEASE_CHECKLIST.md.

### B. Backup runner (shared) — backend/app/services/backup_runner.py
- Move the working mysqldump/mysql logic from scripts/backup_dev.py and scripts/restore_dev.py into backend/app/services/backup_runner.py: dump_to_file(sql_path) using a temporary credentials defaults file (0600/owner-only temp file, deleted in finally; never pass passwords on the command line), restore_from_file(sql_path) that drops and recreates the target database then imports; honour MYSQL_BIN / default install folder; command output captured; errors raised as a BackupToolError with the exit code and a sanitised stderr tail (strip anything that looks like a password/argument value; never log the temp file content).
- Rewrite scripts/backup_dev.py and scripts/restore_dev.py to call this module and keep their dev behaviour (same folders, same output lines where possible; they must still work).
- tests: scripts' behaviour is covered through test_backups.py; keep restore_dev.py refusing the production database name unless the explicit flag it already uses is given (keep the existing safety).

### C. Backups service and API
Create backend/app/services/backups.py, backend/app/backups_util.py (or inside the service) and backend/app/api/backups.py:
- default folder: backup_folder setting if non-empty, else Path.home()/"Documents"/"RentAppBackups" (create missing folders); invalid/unwritable -> RuleViolation("BACKUP_FOLDER_INVALID", details without secrets).
- file name: backup_YYYYMMDD_HHMMSS_<kind>.sql (local time), kind auto|manual|pre_restore; sidecar .json {kind, created_at_utc, created_by (username or "system" for automatic), app_version (rentcore.version.APP_VERSION), schema_revision (alembic current), database, size_bytes, sha256}; JSON written after the .sql; permissions minimal.
- create_backup(session, kind, username, folder) -> entry; removes a partial .sql on failure; logs one line (kind, name, size, duration; no credentials).
- list_backups(folder) -> entries newest first; orphan .sql without/invalid json listed with corrupt_metadata true; do not fail the list.
- apply_retention(folder, keep=30): keep the latest 30 auto backups (by name/time), delete older auto .sql+.json pairs only.
- auto_backup_due(now_local, dates_with_auto_today: bool, backup_hour: int) -> bool: pure function: True when now_local.hour >= backup_hour and not dates_with_auto_today (where dates_with_auto_today means an auto backup exists whose local date == now_local.date()). Provide last_auto_backup(folder).
- start_backup_timer(folder_provider, hour_provider, app_state...): asyncio task started in the lifespan; loop every 60 s; when due, run create_backup(kind="auto", username="system") in a worker thread (asyncio.to_thread), then apply_retention; on failure log the error and try again at the next tick; cancel cleanly on shutdown. In tests, the timer is not started unless enabled (make it controllable by the app factory existing in tests — state how).
- No secrets in the sidecar, list response or logs (the sidecar has no credentials by design).
- API endpoints in backend/app/api/backups.py (auth required; mounted under /api/v1/backups):
  * GET /backups -> {folder, backup_hour, retention: 30, last_backup, last_automatic_backup, entries}
  * POST /backups -> 201 entry (manual backup now)
  * POST /backups/{name}/restore, body {"confirm_name": str} ->
      - name must match ^backup_\d{8}_\d{6}_(auto|manual|pre_restore)\.sql$ else 400 INVALID_BACKUP_NAME;
      - request.client address must be loopback else 403 RESTORE_LOCAL_ONLY;
      - file and sidecar exist else 404 BACKUP_NOT_FOUND; sha256 mismatch or missing sidecar else 400 BACKUP_FILE_CORRUPT;
      - confirm_name != name else 400 RESTORE_CONFIRMATION_MISMATCH (check order: name format, loopback, exists, confirmation, sha256 — state the order you implement);
      - perform the restore (steps below); errors as in the error table.
- Maintenance flag: a simple module-level state/flag (backend/app/maintenance.py) with is_maintenance()/set_maintenance(bool) or a context manager; middleware returns 503 with error code MAINTENANCE (localised message) for every request except the running restore (check the flag only when set; the restore handler sets it after its own request has passed the middleware). Tested.
- restore_backup(session, name, folder, username) steps:
  1. checks above; 2. create pre_restore safety backup (abort RESTORE_FAILED if it fails); 3. set maintenance; 4. restore_from_file(backup.sql) (drop + recreate database + import); 5. run alembic upgrade head programmatically against the same database URL (backend/.env dev or %LOCALAPPDATA%\RentApp\.env packaged; use the alembic Config programmatically from backend/, not a shell that depends on the current directory — state how); 6. dispose the SQLAlchemy engine pool, run ensure_dues(), health check SELECT 1 and alembic current == head; 7. on any error in 4–6: restore_from_file(pre_restore.sql), clear maintenance, raise RESTORE_FAILED with params naming the safety backup; on success: clear maintenance, log (restored_from, safety backup, schema revision, user; no secrets), return {restored_from, safety_backup, schema_revision, message} and the desktop logs out. Use try/finally so maintenance is always cleared.
- Error codes to add to the catalogue (EN + NE) with correct HTTP status: BACKUP_FOLDER_INVALID 400, BACKUP_FAILED 500, BACKUP_NOT_FOUND 404, INVALID_BACKUP_NAME 400, RESTORE_CONFIRMATION_MISMATCH 400, BACKUP_FILE_CORRUPT 400, RESTORE_LOCAL_ONLY 403, RESTORE_FAILED 500, MAINTENANCE 503, MYSQL_TOOLS_NOT_FOUND 500. Coverage test passes.

### D. Desktop Backup section (Settings)
Add a Backup section/tab in Settings (follow the existing Settings layout):
- Folder row: text field + Browse (Flet FilePicker get_directory_path; Flet 1.2 API — check the existing usage of FilePicker in the app if any) + Save; default hint when empty ("Documents\\RentAppBackups").
- Hour row: dropdown 0–23 saved in Settings.
- "Back up now" button with spinner; success message with the saved file name; mapped errors.
- Backup list: date/time in the active calendar, kind word, size, app version, schema short, Restore button; Refresh; empty state.
- Restore dialog: the backup name shown; warning text (data after this backup is lost; a safety backup is made first; you will need to log in again; phones paired after this backup must pair again with the QR; keep the app open until it finishes); text field "Type the backup file name to confirm"; Confirm disabled until the text equals the name exactly; busy indicator; on success: clear the saved token/state, go to the login screen with the success message ("Restore complete. Log in again."); on error show the mapped message (and, for RESTORE_FAILED, the safety backup name).
- All strings via the catalogue (backup.* keys, EN + NE), calls off the UI thread, no secrets or credentials shown or logged.

### E. Packaging — version 1.0.0, packaged boot, firewall, release files
- packages/rentcore/rentcore/version.py with APP_VERSION = "1.0.0"; use it in /health, the desktop title/About, backend-meta endpoints, backup sidecar; CHANGELOG.md 1.0.0 entry summarising the release.
- Packaged boot (D-37), apps/desktop/main.py + src/backend_runner.py + new src/db_setup_dialog.py (or in views):
  * packaged = RENTAPP_EXTERNAL_BACKEND != "1"; in packaged mode: data dir %LOCALAPPDATA%\RentApp with .env, tls\, logs\.
  * first run: if .env missing, show the Database setup dialog (host fixed 127.0.0.1, port, user, password, database default rentdb, Test connection) -> on success write .env (DB values, random SECRET_KEY urlsafe 48+, RENTAPP_ENV=production, do not log values) and continue; on failure show a plain message and stay.
  * TLS: if tls\cert.pem + key.pem missing, generate the self-signed cert using the Phase 5 code path (cert/key files with the same loader used by the backend); the fingerprint shown on Devices must come from this cert.
  * backend thread: uvicorn on https 127.0.0.1:8443 when allow_lan is false, 0.0.0.0:8443 when true (read allow_lan from Settings DB at startup through the backend's settings code or via the API after start — state how; if startup needs the setting before uvicorn, read it with a tiny direct query using the same SQLAlchemy engine); migrations run on start (alembic upgrade head; if DB revision is newer than code, stop with a clear dialog message SCHEMA_TOO_NEW); logs to %LOCALAPPDATA%\RentApp\logs\ (rotating file handler, UTF-8).
  * desktop API base URL https://127.0.0.1:8443 in packaged mode (the desktop's HTTP client must trust the local self-signed cert for loopback — reuse the existing arrangement; state it); wait_for_health before the window; first-run setup screen (owner user + settings) then login.
  * Settings allow_lan change: show "Restart the app to apply" (restart_note key) in packaged mode.
  * Dev mode stays exactly as it is (RENTAPP_EXTERNAL_BACKEND=1, 127.0.0.1:8000 HTTP).
- Firewall: create scripts/setup_firewall.ps1 (parameters -Remove optional): adds/removes an inbound allow rule for TCP 8443 on the Private profile, DisplayName "RentApp Desktop", idempotent, clear output; document that it must be run once in an elevated PowerShell. Do not run it yourself if this is not allowed; the owner runs it (note it in the handover if so).
- Release files: git-ignore release/; build flet build windows (apps/desktop) and flet build apk (apps/mobile); copy outputs to release/ as RentApp-1.0.0-Setup.exe (or the actual installer/exe name: record it) and RentApp-1.0.0.apk; write release/SHA256SUMS.txt using Get-FileHash; record names, sizes, hashes in docs/FINAL_HANDOVER.md. Do not commit release/ files.

### F. Documents (finish all)
- README.md: update to 1.0.0: what the app is, owner quick start (link to USER_GUIDE), project layout, document index (ARCHITECTURE, REQUIREMENTS, DECISIONS, GLOSSARY, USER_GUIDE, BACKUP_AND_RESTORE, DEVELOPMENT_SETUP, TROUBLESHOOTING, API_DOCUMENTATION, DATABASE_SCHEMA, RELEASE_CHECKLIST, FINAL_HANDOVER, REQUIREMENTS_AUDIT, SECURITY_AUDIT, CHANGELOG), how to start in dev, how to run tests.
- docs/USER_GUIDE.md (new; plain English, short sentences; Nepali headings/keys beside English where it helps the owner, Western digits): install; MySQL setup; first start; firewall; owner account; landlord settings; daily use in order; language/calendar; phone pairing (QR + typed code, Wi-Fi, reconnect, revoke); Users; Backup (folder, hour, Back up now, list, restore with typed name and what changes after); updates; where data lives; common problems; five glossary words.
- docs/BACKUP_AND_RESTORE.md (new): contents of a backup; folder and default; schedule, catch-up, retention (30 automatic, manual and pre_restore kept); restore steps in the app; what is lost, what must be repeated (login, phone re-pair), safety backup use; manual restore via scripts/restore_dev.py and the MySQL route; practice restore procedure (DB-05); personal-data warning; copying backups off the PC.
- docs/RELEASE_CHECKLIST.md (new): S2 working recipe; version bump (rentcore/version.py); build commands; release folder + SHA256; install test list; phone install; backup before update; schema-too-new rule; rollback.
- docs/FINAL_HANDOVER.md (new): summary of the built app, requirement audit status counts (link to the audit docs), release files with sizes and SHA256, how to start/stop, data and log locations, maintenance routine, known limits and deferred list, restore-on-a-new-PC procedure, support notes, where the source and backups are.
- Update: TROUBLESHOOTING.md (backup/restore/packaged/firewall/SCHEMA_TOO_NEW/mysqldump), DEVELOPMENT_SETUP.md (runner shared with scripts; Windows/APK build commands; release folder), API_DOCUMENTATION.md (three backup endpoints, errors, files), CHANGELOG.md (1.0.0), docs/REQUIREMENTS_AUDIT.md (SET-04, SET-05, DB-05, ARCH-07, GEN-01, GEN-02, SEC-03 rows updated with evidence; note the live items), docs/SECURITY_AUDIT.md (close "HTTPS on LAN" with the live packaged test result; note where the packaged secrets live, %LOCALAPPDATA%\RentApp\.env untracked).
- Keep the style of the existing docs; do not paste any secret or real password.

### G. Tests
Create backend/tests/test_backups.py (use the test DB as in other tests; the MySQL CLI tools are available on the dev PC; set backup_folder to a tmp_path in tests; never the real dev database):
- auto_backup_due() pure cases: before the hour -> False; at/after the hour with no backup today -> True; at/after with one today -> False; 23:59 after hour -> True; hour 0 at 00:00 -> True.
- name regex accepts auto/manual/pre_restore with 8+6 digits; rejects ../x, absolute paths, wrong kinds, wrong digit counts (INVALID_BACKUP_NAME).
- backup now: creates .sql and .json; sha256 matches the file; .json has kind manual, app_version, schema_revision, database, size; the .sql contains "CREATE TABLE" and "users"; list entries newest first; GET /backups shape {folder, backup_hour, retention 30, last_backup, last_automatic_backup, entries}; orphan sql listed with corrupt_metadata; invalid folder (a file path as folder) -> BACKUP_FOLDER_INVALID; missing tools -> MYSQL_TOOLS_NOT_FOUND (monkeypatch the tool lookup).
- retention: 31+ auto backups (create small dummy pairs with older names) -> cleanup leaves the 30 newest auto; manual and pre_restore pairs untouched.
- restore: mismatched confirm_name -> 400 RESTORE_CONFIRMATION_MISMATCH; missing -> 404; corrupt (change one byte of the .sql) -> 400 BACKUP_FILE_CORRUPT; non-loopback client -> 403 RESTORE_LOCAL_ONLY (use the existing non-loopback test mechanism); success path: take a backup of the test DB, change data afterwards (insert a tenant or payment marker), restore -> the change is gone, a pre_restore backup exists and contains the change, schema revision = head, response fields present, maintenance flag cleared; failure path (monkeypatch restore_from_file to fail) -> safety backup restored, window returns RESTORE_FAILED and the flag is cleared.
- maintenance: with the flag set, a normal route returns 503 with error code MAINTENANCE (localised in ne and en by Accept-Language); restore route unaffected logic.
- no secrets: sidecar json, list response and log lines from a backup/restore run contain no DB password, token or SECRET_KEY.
- timer: with the app factory in test mode (timer disabled by default) start the timer manually with hour 0 and tmp backup folder, wait one tick (shorten the tick via a parameter) and see one auto backup created and a second tick not creating another that day. Record how you made the interval testable.
- existing tests updated only where the version or /health payload changed (health includes version 1.0.0).
Run python -m pytest -q: everything passes; paste the summary and new-test count; guard and security tests from Phase 16 pass with the new backup module.

## 5. Out of scope — do not build
Cloud backup, backup encryption/compression beyond what mysqldump gives, scheduled restore, backup to a USB automatically, auto-update mechanism, code signing certificates for the installer, Play Store publishing, iOS, new features beyond this prompt (no new business rules), new packages, migrations, roles, background scheduler framework, MSI customisation beyond flet's output.

## 6. Tests, manual acceptance and checks (record one line per item with its result)
Automated: python -m pytest -q (paste summary + counts). Also run the guard tests and confirm scripts/backup_dev.py still works.

Packaging and real-use acceptance (GEN-02) on this PC where possible — record results; items that need the owner's own hands or the real phone go in a clearly separated list "awaits owner" with exact steps:
1. Build Windows and APK (S2 recipe, final build, sizes, hashes); files in release/ (not committed).
2. Install the Windows build (clean %LOCALAPPDATA%\RentApp first); first run: DB setup dialog -> test connection -> backend starts on 8443 HTTPS -> first-run setup -> owner login.
3. Close and reopen the app: everything comes back, single icon start works; changes to backup_folder and backup_hour; Back up now -> file appears in the folder and in the list.
4. Automatic backup: set backup_hour to the next clock hour (or restart after that hour) -> an auto backup appears without pressing anything; check the log line; restore the hour.
5. Business walk on the packaged app: property -> unit -> tenant -> agreement -> reading -> dues -> discount -> payment -> receipt PDF (Nepali, shaped) -> language/calendar switches -> Dashboard -> Reports export PDF/Excel -> Users -> Devices.
6. Phone on Wi-Fi: firewall rule applied (owner may need the elevated PowerShell), pair by QR against the packaged backend, record a payment offline, sync, see it on the desktop, see the review flow; SEC-03 live HTTPS result recorded. If the phone is not connected: list it under "awaits owner".
7. Restore practice: after step 5, press Back up now; make one more payment and add one tenant; restore the backup with the typed name -> the two later changes are gone, the safety backup exists and lists, the desktop returns to login, log in again; the phone's next sync works (or re-pair if it was paired after the backup — record which happened); per DB-05 also do the manual restore route from docs/BACKUP_AND_RESTORE.md once.
8. Update docs statuses (REQUIREMENTS_AUDIT, SECURITY_AUDIT, FINAL_HANDOVER with hashes/sizes/paths); commit "Phase 17: backups, restore, packaging and final handover" (release/ not committed); working tree clean; paste git status --short.

## 7. Acceptance criteria (Agent 1 will check each)
- S2 dry run done first, recipe recorded; packaged Windows app starts the backend itself, HTTPS 8443, one icon, clean first run with the DB setup dialog and .env in %LOCALAPPDATA%\RentApp (no secrets logged); SCHEMA_TOO_NEW refusal; dev mode unchanged; APK 1.0.0 built from apps/mobile.
- Backups: runner shared with dev scripts; file + sidecar (sha256, version, schema, kind, created_by); list/create/restore endpoints with the §A shapes, error codes and statuses (incl. RESTORE_LOCAL_ONLY non-loopback, INVALID_BACKUP_NAME, confirmation mismatch, corrupt sha, MAINTENANCE 503); automatic timer with pure auto_backup_due catch-up logic; retention 30 automatic only; safety backup before restore; rollback from safety backup on failure; maintenance always cleared; after-restore consequences documented and shown in the UI warnings; no secret in files/logs/responses/responses.
- Desktop Backup section: folder + Browse, hour, Back up now, list with dates in active calendar and kinds, Restore dialog with typed name, warning text, logout to login on success, mapped errors, all strings via catalogue in EN+NE, calls off UI thread.
- Docs complete: README, USER_GUIDE, BACKUP_AND_RESTORE, RELEASE_CHECKLIST, FINAL_HANDOVER, updated TROUBLESHOOTING/DEVELOPMENT_SETUP/API_DOCUMENTATION/CHANGELOG/REQUIREMENTS_AUDIT/SECURITY_AUDIT; version 1.0.0 in one place.
- release/ has the installer (or exe) + APK + SHA256SUMS.txt, git-ignored, hashes recorded; firewall script present and documented.
- Manual acceptance lines recorded; "awaits owner" list explicit with steps; tests pass; no Agent 1 document changed; commit exists.
- Decisions recorded for Agent 1: exact error check order in restore, how allow_lan is read at packaged startup, how the desktop trusts the loopback self-signed cert, how the timer interval is made testable, the final release file names (flet output vs renamed copies), installer type produced by flet build windows, how the manual DB-05 route went, any gap.

## 8. Out-of-scope edits
Do not change: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, docs/phases/*; business rules in dues/payments/discounts/readings/sync/reports; migrations; catalogue mechanics (add keys only); existing API response shapes (additions only); apps/mobile business logic (report a real gap instead). Do not commit release/ files, logs, .env, data or exports.

## 9. Commands you may run
Repo root with .venv active: pip (none needed), python -m pytest -q, python scripts/run_backend.py [--lan] (stop before finishing), python scripts/check_env.py, python scripts/backup_dev.py, git status/diff/add/commit, Get-FileHash. apps/desktop: $env:RENTAPP_EXTERNAL_BACKEND="1"; flet run; flet build windows. apps/mobile: flet build apk. PowerShell: Get-Command mysqldump, mysql; elevated firewall script only when allowed/asked. Restarting the packaged app from the Windows Start menu/its exe is part of the acceptance. Do not touch rentdb; do not push or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections; "none" where it applies) with exact outputs: S2 evidence and recipe, pytest summary and new-test counts, build commands and durations, release file names/sizes/SHA256, the manual acceptance lines (packaged install, first run, backup, automatic backup, restore, phone, documents), the "awaits owner" list with exact steps, the DB-05 practice result, and any edge decision. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md (for example the packaging dry run fails, mysqldump is not available on the owner PC, or the restore cannot be completed reliably), stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### Backup pieces

```
Settings: backup_folder (empty -> Documents\RentAppBackups), backup_hour (0..23)
        │
        ▼
services/backups.py ── create_backup(kind, user) ──► backup_runner.dump_to_file()
        │                                             (mysqldump via temp credentials file)
        ├─► backup_20261227_021500_auto.sql   +   backup_..._auto.json
        │      {kind, created_at_utc, created_by, app_version, schema_revision,
        │       database, size_bytes, sha256}
        ├─► apply_retention(folder, 30): delete oldest AUTO pairs only
        └─► list_backups(folder): newest first; orphan .sql flagged corrupt_metadata
```

### Automatic backup: one pure function and a tick

```
every 60 s:  due = auto_backup_due(now_local, has_auto_backup_today(folder, now_local.date()), backup_hour)
             if due: create_backup(kind="auto", username="system") in a worker thread; then retention
on start:    the same check runs at the first tick, so a missed 02:15 is caught up the same day
```

`auto_backup_due` cases (tested): 01:59 → False; 02:00 with no backup today → True; 02:00 with one today → False; hour 0 at 00:00 → True; 23:59 → True when none today. Failure: log, try again next tick; the app never stops for a backup failure.

### Restore, step by step

```
POST /api/v1/backups/backup_20261227_021500_auto.sql/restore   {"confirm_name": "backup_20261227_021500_auto.sql"}
  1 name format?          no  -> 400 INVALID_BACKUP_NAME
  2 loopback client?      no  -> 403 RESTORE_LOCAL_ONLY
  3 file + sidecar exist? no  -> 404 BACKUP_NOT_FOUND
  4 confirm_name equal?   no  -> 400 RESTORE_CONFIRMATION_MISMATCH
  5 sha256 matches?       no  -> 400 BACKUP_FILE_CORRUPT
  6 safety backup pre_restore (abort on failure)
  7 maintenance flag ON   -> other requests get 503 MAINTENANCE
  8 mysql: drop + recreate database + import backup file
  9 alembic upgrade head
 10 engine.dispose(); ensure_dues(); health check (SELECT 1, revision == head)
 11 failure in 8–10 -> import the pre_restore file back -> 500 RESTORE_FAILED (names safety backup)
    success         -> flag OFF -> 200 {restored_from, safety_backup, schema_revision, message}
```

After success the desktop drops its token and returns to login with "Restore complete. Log in again." Sessions and devices come from the backup: logins made after it are gone; phones paired after it must pair again; phones paired before it continue after the next sync. Payments made after the backup are only in the `pre_restore` safety backup.

### Packaged start (one icon)

```
Start menu -> RentApp 1.0.0 (apps/desktop packaged)
  ├─ %LOCALAPPDATA%\RentApp\ exists?  no -> create (tls\, logs\)
  ├─ .env missing?  yes -> Database setup dialog -> Test connection -> write .env (random SECRET_KEY) -> continue
  ├─ tls\cert.pem + key.pem missing? -> generate self-signed cert (fingerprint shown on Devices)
  ├─ start backend thread: uvicorn, HTTPS :8443
  │      host 127.0.0.1 if allow_lan false, else 0.0.0.0
  │      on start: alembic upgrade head; if DB revision > code -> stop, show SCHEMA_TOO_NEW
  │      logs -> %LOCALAPPDATA%\RentApp\logs\
  ├─ wait for https://127.0.0.1:8443/health  (version 1.0.0)
  ├─ first run: setup screen (owner user + settings), then login
  └─ window with API base https://127.0.0.1:8443
Dev: RENTAPP_EXTERNAL_BACKEND=1 -> backend on 127.0.0.1:8000 HTTP, desktop connects there (unchanged).
```

### Error codes added in this phase

| Code | HTTP | When |
|---|---|---|
| `BACKUP_FOLDER_INVALID` | 400 | Backup folder cannot be created or written |
| `MYSQL_TOOLS_NOT_FOUND` | 500 | `mysqldump`/`mysql` not found (PATH, `MYSQL_BIN`, default MySQL folder) |
| `BACKUP_FAILED` | 500 | Dump failed (generic message; detail in the log) |
| `BACKUP_NOT_FOUND` | 404 | Restore target file or sidecar missing |
| `INVALID_BACKUP_NAME` | 400 | Name does not match the backup file pattern |
| `RESTORE_CONFIRMATION_MISMATCH` | 400 | Typed name does not equal the file name |
| `BACKUP_FILE_CORRUPT` | 400 | SHA256 differs from the sidecar, or sidecar unreadable |
| `RESTORE_LOCAL_ONLY` | 403 | Restore called from a non-loopback address (phone) |
| `RESTORE_FAILED` | 500 | Restore failed; the safety backup was put back |
| `MAINTENANCE` | 503 | Any other request while a restore is running |
| `SCHEMA_TOO_NEW` | startup | Packaged start finds a database newer than the app |

**Safe to change yourself:** backup list layout and wording, dialog sizes, tick interval (keep the pure function), log message texts, release file naming (record it), document wording, retention count only if the requirement changes (SET-04 says 30).
**Do not change without understanding:** what a backup contains and the sidecar fields (sha256, version, schema); credentials via the temp defaults file only; safety backup before restore and rollback from it; maintenance window; restore must be loopback-only; retention deleting only automatic backups; the single version source; HTTPS-only in packaged mode; keeping `release/` out of Git.

---

## G. Execution instructions

Commands for the owner (also in `docs/USER_GUIDE.md` and `docs/BACKUP_AND_RESTORE.md`):

```
[PowerShell]   (once, as administrator)   .\scripts\setup_firewall.ps1
[Windows]      Run release\RentApp-1.0.0-Setup.exe   -> first run: Database setup (MySQL user/password) -> owner account
[Android]      Install release\RentApp-1.0.0.apk   -> pair with the QR on the desktop Devices screen (same Wi-Fi)
[App]          Settings -> Backup: folder, hour, Back up now; Restore on a backup row (type the file name)
```

Dev loop remains: terminal 1 `python scripts/run_backend.py`, terminal 2 `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run`, tests `python -m pytest -q`.

Walk-through to repeat yourself (after the packaged install):
1. Start the app from the Start menu icon only (no terminals). Log in.
2. Settings → Backup: folder shows `Documents\RentAppBackups` (or your chosen folder); click **Back up now**: the list shows the new file with time, kind "manual", size and version; the file exists in the folder; open the sidecar JSON: version 1.0.0, schema revision, sha256, database — no credentials.
3. Set the backup hour to the next clock hour, leave the app open, wait: a new entry with kind "automatic" appears; the folder has exactly one automatic backup for today; a second wait adds none. Set the hour back.
4. Restore practice: note a payment you have now; Back up now; add one payment and one tenant; click Restore on that manual backup, read the warning, type the file name; after success the app returns to login with "Restore complete. Log in again."; log in: the two later changes are gone, and the safety backup ("before restore") is in the list. Compare with the agreement ledger and the tenant list.
5. Phone: after a restore, do a sync; if the phone was paired after the backup it asks to pair again — re-pair with the QR and sync; check the phone's payment reaches the desktop.
6. Update: install the same version over the installed version (or a newer internal build): data stays, migrations do not fail. Record the steps you actually ran.

**Common errors and fixes**

| What you see | Cause | Fix |
|---|---|---|
| `MYSQL_TOOLS_NOT_FOUND` on backup | `mysqldump`/`mysql` not on PATH | Add `C:\Program Files\MySQL\MySQL Server 8.4\bin` to PATH or set `MYSQL_BIN`; restart the app |
| Auto backup never appears | Hour not reached yet or an auto backup exists today (by design), or folder not writable | Check clock and `backup_hour`; check the log line and the folder's write permission |
| Restore says `BACKUP_FILE_CORRUPT` | Sidecar JSON changed or backup file edited | Use another backup; do not edit backup files by hand |
| Restore fails and reports `RESTORE_FAILED` | Import or migration failed | The safety copy was put back; read the log; if the backup is from an older version let the app run its migrations by restoring again; otherwise report with the log tail |
| Desktop cannot connect after restore | Sessions came from the backup; the old token is gone | Log in again (expected) |
| Phone cannot sync after restore | Phone was paired after the backup | Pair again with the QR on the Devices screen |
| "This database was made by a newer version" (`SCHEMA_TOO_NEW`) | A newer app made the data, an older app was started | Install the newer app version |
| Packaged app starts but API fails on 8443 | Port in use, cert files broken, or firewall rule missing for the phone | Close other instance; delete `%LOCALAPPDATA%\RentApp\tls\` to regenerate (phones must re-pair); run the firewall script |
| Phone cannot connect from Wi-Fi | Firewall rule missing, network is "Public", or `allow_lan` off | Run `setup_firewall.ps1` as admin; set the Wi-Fi network to Private; turn "Allow phone access" on in Settings and restart the app |
| `msilib`/build errors during `flet build windows` | Flutter/Windows toolchain missing or output locked | Close running app; rerun the build; record the error in the handover for Agent 1 |

---

## H. Testing and verification checklist

**Automated**
- [ ] `python -m pytest -q`: all rentcore, backend, mobile tests pass; paste summary and new-test count; Phase 16 guard and security tests still pass.
- [ ] `test_backups.py`: auto_backup_due cases; name regex; backup now (sql + json with sha256/version/schema/kind/created_by/database/size); list shape and order; orphan flagged; invalid folder; missing tools; retention keeps 30 auto and touches no manual/pre_restore; restore errors (mismatch, missing, corrupt, non-loopback, failure rollback); restore success (later change gone, safety backup has it, schema head, flag cleared); maintenance 503 localised in both languages; no secrets in sidecar/list/logs; timer creates one auto backup per day (testable interval).
- [ ] `scripts/backup_dev.py` still works and prints a backup path; dev restore script unchanged in behaviour.

**Functional (packaged app on the PC)**
- [ ] Installer runs; single icon starts the app; first-run DB setup dialog writes `.env` in `%LOCALAPPDATA%\RentApp\`; HTTPS 8443 in use; backend logs in `%LOCALAPPDATA%\RentApp\logs\`; restart works without any terminal.
- [ ] Settings → Backup: folder (with Browse), hour, Back up now, list (date in active calendar, kind, size, version), Refresh, empty state; restore dialog warning, typed-name confirm, busy, logout to login on success, mapped errors.
- [ ] Manual acceptance walk 1–6 recorded (backup, automatic backup, restore, business walk, phone, update).
- [ ] Exports (PDF, Excel) work on the packaged app; PDF Nepali shaped; Download/open paths still work.
- [ ] Firewall script adds the rule; real phone pairs over Wi-Fi to the packaged backend and syncs (SEC-03 live; record "awaits owner" steps if the phone is unavailable).
- [ ] `release/` has the installer/exe, APK and `SHA256SUMS.txt`; hashes recorded in `docs/FINAL_HANDOVER.md`; files not committed.

**Negative**
- [ ] Restore with a wrong typed name → Confirm disabled; a wrong `confirm_name` in the API → 400 mapped message.
- [ ] Restore a backup whose `.sql` was edited → `BACKUP_FILE_CORRUPT`, nothing changed.
- [ ] `../` or non-backup names → `INVALID_BACKUP_NAME`/404, no file access.
- [ ] A phone calling restore → 403 `RESTORE_LOCAL_ONLY`.
- [ ] Another request during a restore → 503 `MAINTENANCE` (automated; manual note).
- [ ] Backup folder set to a read-only or invalid path → mapped error, app still works.
- [ ] Packaged start against a database made by a newer schema → clear message, no data change.

**Regression and closure**
- [ ] All main flows on the packaged app: setup, login, Properties, Tenants, Agreements, Dues, Readings/discounts, Payments, Receipts (PDF), Needs review, Devices, Dashboard, Reports, Users, Backup, language and calendar switches.
- [ ] `docs/REQUIREMENTS_AUDIT.md`: no `M` requirement without evidence; SET-04/05, DB-05, GEN-01/02, SEC-03 rows updated; `docs/SECURITY_AUDIT.md`: HTTPS-on-LAN closed with live result.
- [ ] `python scripts/check_env.py` ALL GOOD; final backup taken; `git status` clean; Phase 17 commit present; no release files, logs, `.env`, data or exports committed.

---

## I. Completion gate

- [ ] Section H ticked with evidence.
- [ ] Handover has all 10 sections plus: S2 evidence and recipe, new-test counts, build commands/durations, release file names/sizes/SHA256, acceptance lines, "awaits owner" list, DB-05 practice result, edge decisions.
- [ ] Agent 1 verifies: S2 recipe worked; packaged start (DB setup, cert, HTTPS 8443, migrations, `SCHEMA_TOO_NEW`, logs location); backup endpoints and error table; restore flow (checks, safety backup, maintenance, rollback); timer catch-up; retention 30 automatic only; desktop Backup section; documents complete (README, USER_GUIDE, BACKUP_AND_RESTORE, RELEASE_CHECKLIST, FINAL_HANDOVER + updates); version 1.0.0 single source; release files out of Git; firewall script; no Agent 1 document changed; commit exists.
- [ ] Local commit; Agent 1 verdict DONE; PHASE_PROGRESS row 17 signed; REQ SET-04, SET-05, DB-05, ARCH-07, GEN-01, GEN-02, SEC-03 verified; all phases 0–17 Done.
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. What is in a backup, and why is a sidecar `.json` written next to the `.sql` file?
2. List the checks a restore makes before it touches the database, and the order they must happen in.
3. What happens to (a) a desktop that was logged in, (b) a phone paired after the backup, (c) a payment recorded after the backup, when you restore?
4. When does the automatic daily backup run if the PC is off at the backup hour? Which automatic backups get deleted by retention, and which never do?
5. Why does the packaged app ask for the database password on first run, and where does the answer go? Why is it not asked in development?
6. Why is the restore endpoint loopback-only, and what does a phone get if it tries?
7. Why are `release/` files not committed to Git, and what goes into `FINAL_HANDOVER.md` so the owner can rebuild or recover?

Self-check answers:
1. A full `mysqldump` of the `rentdb` database as `.sql`. The sidecar has kind, time, who, app version, schema revision, database name, size and the SHA256 of the `.sql` file. It lets the app show dates and versions in the list, and lets restore refuse a damaged or edited file before changing anything.
2. Name format → loopback → file and sidecar exist → typed confirmation equals the name → SHA256 matches → (then) safety backup `pre_restore` → maintenance flag on → drop/recreate/import → `alembic upgrade head` → dispose pool, `ensure_dues()`, health check. A failure after the import starts puts the safety backup back and clears the flag.
3. (a) Its session is not in the restored data, so it returns to the login screen and must log in again. (b) It must pair again with the QR, because device rows come from the backup. (c) It is gone (it exists only in the `pre_restore` safety backup made just before the restore).
4. It runs at the first check (within a minute) after the app starts on a day when the hour has passed and no automatic backup exists for that date — so it catches up the same day. Retention deletes only the oldest **automatic** backups beyond the latest 30; `manual` and `pre_restore` backups are never auto-deleted.
5. The packaged app has no `backend/.env`; it must learn the MySQL user/password once. The values are written to `%LOCALAPPDATA%\RentApp\.env` with a random `SECRET_KEY`; they are never logged or written to the repo. In development the developer owns `backend/.env` and runs the backend separately.
6. Restore replaces the whole database, so only the PC's own desktop (loopback) may ask for it; a phone on Wi-Fi gets 403 `RESTORE_LOCAL_ONLY`.
7. Installers and APKs are big binary files; Git is for source. `release/` is git-ignored and rebuilt from source with the release checklist. `FINAL_HANDOVER.md` records the file names, sizes and SHA256 hashes, the build commands, where the data, backups and logs live, and the steps to restore on a new PC.

---

## J. Final handover (end of the playbook)

**Send to Agent 1 with the handover:** S2 evidence and recipe; new-test counts; build commands and durations; release file names, sizes, SHA256; acceptance lines; "awaits owner" list with exact steps; DB-05 practice result; edge decisions.

**Deliverables of the whole playbook now in the owner's hands:**
- Installed Windows app (one icon) with the backend inside, HTTPS 8443 on the LAN, and `release/RentApp-1.0.0-Setup.exe` (or the built exe) kept for reinstall.
- `release/RentApp-1.0.0.apk` for the phone.
- `docs/FINAL_HANDOVER.md`, `docs/USER_GUIDE.md`, `docs/BACKUP_AND_RESTORE.md`, `docs/RELEASE_CHECKLIST.md`, `docs/REQUIREMENTS_AUDIT.md`, `docs/SECURITY_AUDIT.md`, plus the project documents (requirements, architecture, decisions, glossary, API, schema, troubleshooting, development setup, changelog).
- A backup folder (`Documents\RentAppBackups` by default) with automatic daily backups, retention 30, manual and safety backups kept, and a practised restore (DB-05).
- The full test suite as the living safety net: run `python -m pytest -q` after any change.

**Owner's routine after handover:** daily — just use the app; weekly — open Settings → Backup and check the latest backup and date, export the monthly report to Excel/PDF; monthly — copy the backup folder to another drive (it holds personal data: keep it private); before any update — Back up now, then install (see `docs/RELEASE_CHECKLIST.md`). If the PC fails: new PC → install MySQL 8.4 → install the app → set the backup folder to the copied backups → restore the latest backup (see `docs/BACKUP_AND_RESTORE.md`).

**What remains open after this phase (by design):** deferred items listed in REQUIREMENTS §3 (expenses/profit reports, roles, push notifications, cloud backup, login away from home, and the rest); the owner's confirmations that only the owner can give (the five glossary words Q-01 — default words were used in Phases 12–17 and the owner can still confirm or change them; real-phone pairing on the owner's own Wi-Fi); and the "awaits owner" items from the handover that need the owner's own hands.
