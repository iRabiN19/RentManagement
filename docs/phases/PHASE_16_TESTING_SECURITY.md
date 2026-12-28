# Phase 16 — Testing, Security and the Users Screen

Requirements: **SET-03** (users screen), **USR-01**, **USR-02**, **USR-03**, **USR-04**, **USR-05** (final audit), **QA-01**, **QA-02**, **GEN-07** (layering audit), **SEC-01**, **SEC-02**, **SEC-03**, **SEC-04** (audit), **DB-03**, **DB-04** (audit), **LANG-01** (missing-key warning in logs), **CHG-08** (correction log), **USR-06** (stays out of v1 — one role only).
No migration, no new package, no change to dues, payments or sync rules. The backend user endpoints already exist from Phase 5. This phase adds the desktop **Users** screen, the audit tests that guard the rules, the requirement-by-requirement audit document and a full regression run.
Estimated time: 8–12 hours.

---

## A. Phase overview

**What is built:** the owner can add users, disable a user, enable them again and reset a password from the desktop. Then the whole app is checked against the requirements, with evidence written down for every requirement and automated guard tests that stop future phases from breaking the layering and security rules.

Backend:
- **No new endpoints expected.** Verify the Phase 5 user endpoints and close small gaps only if you find one (record it in the handover, do not change their paths):
  - `GET /api/v1/users` (list: id, username, full_name, is_active, created_at; no hashes or tokens);
  - `POST /api/v1/users` (username, full_name, password) — `USERNAME_TAKEN`, `WEAK_PASSWORD`;
  - `PATCH /api/v1/users/{id}` (full_name, is_active) — `USER_NOT_FOUND`, `CANNOT_DISABLE_SELF`;
  - `POST /api/v1/users/{id}/reset-password` (new password) — revokes that user's sessions; `USER_NOT_FOUND`, `WEAK_PASSWORD`;
  - `POST /api/v1/auth/change-password` (own old + new password) — `WRONG_PASSWORD`, `WEAK_PASSWORD`.
  - Expected behaviour to confirm by test: a disabled user cannot log in (`ACCOUNT_DISABLED` or the existing code); a disabled user's open sessions are revoked at the point of disabling (if Phase 5 does not revoke them, add it: disabling must end sessions); every record that names a user (`created_by`, `received_by`, `voided_by`, corrected-by) keeps showing the disabled user's name; a password reset does not change the user's name on old records; disabling yourself is refused.
- **New audit tests** (no production behaviour change unless a test finds a real gap — fix the gap, not the test):
  - `backend/tests/test_users_admin.py` — the user-admin behaviour above, incl. "old records keep the disabled user's name" (record a payment, disable that user, read the payment/receipt and the ledger → name still shown) and "payment recorded on the phone shows the logged-in user on the receipt" (USR-05; the sync request's session user is the `received_by`; reuse Phase 14 sync test helpers).
  - `backend/tests/test_architecture_guard.py` — imports scanned with Python's `ast` module:
    - `packages/rentcore/**` (outside `bs_calendar.py`): only standard-library modules and `rentcore.*`; `bs_calendar.py` may add `nepali_datetime` and nothing else (D-25);
    - `backend/app/services/**` and `backend/app/pdf/**` and `backend/app/xlsx/**`: no `fastapi`, no `starlette`, no `Request`/`Response` imports; services must not import `app.api` or `app.main`;
    - `apps/desktop/**` and `apps/mobile/**` source: no `sqlalchemy`, `pymysql`, `MySQLdb`, `app.models`, `app.db`, `app.services` imports (UI never touches the database);
    - `backend/app/api/**`: no raw `SELECT `, `INSERT `, `UPDATE `, `DELETE ` SQL strings (API layer uses services; `select(...)` from SQLAlchemy is fine).
    The guard test lists files it scans and fails with the file and line for any violation.
  - `backend/tests/test_security_audit.py`:
    - after a login, a user creation and a failed login, the log file(s) do not contain the password, the raw session token, the password hash or `Bearer ` followed by a token (run the logging handlers in a temp folder, or read the log file the app writes in tests);
    - no response body of login / users / change-password / reset-password contains `password_hash`, `password`, `token_hash` or a raw token;
    - non-loopback requests without a device token get 401 on a sample of routes across every router (master data, dues, payments, sync, dashboard, reports, backups when they exist); loopback (test client) is exempt except claim;
    - throttling works (login after repeated wrong passwords returns the existing throttle error code; pairing code guessing is throttled);
    - error bodies keep the `{"error": {"code", "params", "message"}}` shape and never contain a traceback or a file path;
    - `.gitignore` covers `.env`, `data/`, `backups/`, `*.sql`, `*.log`, build folders and the app `reports/` folder; no `.env` file is tracked (check with a subprocess `git ls-files`).
  - Keep `test_language_catalogue.py` (both languages, coverage) and `test_import_rules`-style tests passing; extend them only if the guard test overlaps (move, do not duplicate).
- **Logging check (audit):** the log files (location as built in Phases 5–11; state it) contain: errors with user-safe codes, `MISSING_TRANSLATION` warnings, `ensure_dues` failures, sync review outcomes, backup and restore runs; they never contain passwords, hashes, raw tokens, `.env` values, full request bodies for `/auth/*` or full connection strings. If anything logs a secret, fix the logger call (not the test).
- **Audit documents (new, owned by Agent 2, kept under `docs/`):**
  - `docs/REQUIREMENTS_AUDIT.md` — one row for every requirement ID in `docs/REQUIREMENTS.md` (all sections, including Deferred §3 items marked "Deferred — not in v1" with the reason): ID, priority, status (`Done`, `Done with note`, `Deferred`, `Gap`), evidence (test file::test name, manual check, or file), notes for any deviation. Every `M` requirement must be `Done` (or `Deferred` only if it is in REQUIREMENTS §3). Any `Gap` stops the phase for an Agent 1 decision.
  - `docs/SECURITY_AUDIT.md` — the checks you ran and their results: secrets scan (`git grep` for the DB password, `SECRET_KEY`, any token), tracked `.env` check, logs review, throttling, device-token rule, password hashing confirmation (DB rows show `scrypt...` hashes), session revocation on disable/reset/change-password, backup-folder personal-data note, HTTPS binding in production (Phase 17 validates it live; note "to verify in Phase 17").
- **QA-02 evidence:** a table in `docs/REQUIREMENTS_AUDIT.md` listing Phase 0–15 section H checklists and where the sign-off is recorded (`docs/PHASE_PROGRESS.md` rows), each pointing to the phase file; say if any older phase is missing a sign-off so Agent 1 can chase it.

Desktop (Flet):
- **Users screen** — a "Users" section inside Settings (or a Settings tab, following the existing Settings layout):
  - User list: full name, username, status (`Active` / `Disabled`), created date (active calendar). The current user is marked "(you)".
  - Buttons: **Add user** (dialog: full name, username, password, confirm password, a short password rule hint from the catalogue; errors mapped: `USERNAME_TAKEN`, `WEAK_PASSWORD`, validation), **Disable** / **Enable** (confirm dialog; the Disable button is hidden or disabled for yourself; server still refuses `CANNOT_DISABLE_SELF`), **Reset password** (dialog: new password + confirm; warning "The user must log in again on every device"; note for yourself), **Change my password** (old password, new password, confirm; existing action stays).
  - Note under the list: "Disabled users cannot log in. Their name stays on the records they made." (`users.disabled_note`), and "One role for all users in this version." (`users.single_role_note`).
  - After add/disable/enable/reset: reload the list, show a short confirmation message; busy indicator; calls off the UI thread; all strings in the catalogue (EN+NE); dates in the active calendar; no password ever shown or logged by the desktop.
- **Phone check (no code change expected):** when the logged-in phone user is disabled on the desktop, the phone's next API call returns 401; the phone asks the user to log in again and the disabled user is refused. Record the manual result; fix only if the phone shows a wrong message.

**Why this phase is necessary:** the app has many rules (money, dates, sync, security) that are easy to break by accident. This phase writes down proof for every requirement, adds small guard tests that fail the moment a rule is broken, and finishes the users screen the owner asked for (add, disable, reset password).

**After this phase you can:** manage users in Settings; see every requirement with its evidence; and trust that automated tests guard the layering (rentcore stdlib-only, services without FastAPI, UI without SQLAlchemy) and the secret rules.

---

## B. Learning objectives

### 1. Guard tests for architecture (import guards)

- **Meaning:** a rule like "the UI never touches SQLAlchemy" is worth nothing if nothing checks it. A test reads the import lines of every file with `ast` and fails when a forbidden package appears. The error shows the file and line, so the fix is obvious.
- **Where used:** `backend/tests/test_architecture_guard.py`.
- **Compare:** ESLint `no-restricted-imports` in a Vue project; PHPStan rules in Laravel; here in 40 lines of Python.
- **Example:** if `apps/desktop/src/views/dues_view.py` imported `sqlalchemy`, the test would fail with `apps/desktop/src/views/dues_view.py:12 imports sqlalchemy (UI must not use the database)`.

### 2. Audit tests for security behaviour

- **Meaning:** test the rule, not the implementation: after a login the log file contains no password or token; a non-loopback call without a device token is refused; disabling a user ends their session; old records keep the disabled user's name. Each check is a test with a clear name, so a later change that breaks it turns red.
- **Where used:** `backend/tests/test_security_audit.py`, `backend/tests/test_users_admin.py`.
- **Compare:** feature tests in Laravel for middleware; "does not log secrets" tests.

### 3. Requirement traceability

- **Meaning:** a table with one row per requirement: is it done, and what proves it (test, manual check, file)? Writing it finds gaps and makes the final sign-off fast. A requirement that is not in the audit is not proven.
- **Where used:** `docs/REQUIREMENTS_AUDIT.md`.
- **Compare:** a test plan traceability matrix in a coursework report; a checklist against a contract.

### 4. Disable, do not delete

- **Meaning:** records point to users by id, and old slips must keep showing who took the money. So a user is never deleted: `is_active = false` stops new logins while every old record still shows the name. Reset password changes only the password hash; the name on old records is untouched.
- **Where used:** users service (Phase 5), Users screen, `test_users_admin.py`.
- **Compare:** `deleted_at` soft deletes in Laravel; deactivating an employee account in accounting software.

### 5. One role, many users

- **Meaning:** v1 gives every user full access (USR-06 is deferred). "Users" exists for attribution and accountability — who took the payment, who voided it, who corrected the reading — not for permissions. The screen says this in one line so nobody expects roles.
- **Where used:** Users screen note; audit doc.
- **Compare:** staff accounts in a small shop's billing software.

### 6. Missing-key warning and the catalogue check

- **Meaning:** every `translate("...")` key used in code must exist in both languages; a missing key falls back to English and writes a `MISSING_TRANSLATION` warning to the log, and the coverage test fails so it never ships.
- **Where used:** `rentcore/messages.py` (Phases 12–15), coverage test, logging audit.
- **Compare:** i18n linting for Vue (`@intlify` key checks); Laravel translation key tests.

---

## C. Prerequisites

- Phases 0–15 are **Done** (sync, dashboard, reports, both languages, both calendars).
- The dev app runs with at least one payment, one discount, one void and one reading correction in the data, so the attribution checks have real rows.
- `.venv` active; backup taken; `git status` clean before starting.

---

## D. Environment preparation

| Step | Folder | Command | Expected |
|---|---|---|---|
| 1 | `<repo>` | `.venv` active: `python scripts/check_env.py` | ALL GOOD |
| 2 | `<repo>` | `python -m pytest -q` | baseline passing (count noted) |
| 3 | `<repo>` | `python scripts/backup_dev.py` | backup file printed |
| 4 | `<repo>` | `git status` | clean |
| 5 | `<repo>` (terminal 1) | `python scripts/run_backend.py` | HTTPS 8443 ready |
| 6 | `apps/desktop` (terminal 2) | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | login works |

No new package and no migration.

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 16 — testing, security and the users screen)
Add the desktop Users screen (add user, disable/enable, reset password, change own password), write the guard and security audit tests, complete the requirement-by-requirement audit and the security audit documents, check logging, and run the full regression suite. This phase is mostly audit and tests: fix real gaps you find, do not weaken tests, and report anything that needs an Agent 1 decision.

Requirements covered: SET-03, USR-01..05 (final audit of the existing behaviour; USR-06 stays out of v1), QA-01, QA-02, GEN-07 (audit), SEC-01..04 (audit), DB-03, DB-04 (audit), LANG-01 (missing-key warning in logs), CHG-08 (correction log), all requirements of docs/REQUIREMENTS.md traced in docs/REQUIREMENTS_AUDIT.md. No migration, no new package, no change to dues/payments/discounts/sync/report rules.

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §3 (layering), §4.4 (data folders), §6.1–6.2 (API conventions, user endpoints), §14 (risks), §15 (security summary), §16 (simplicity guardrails)
- docs/REQUIREMENTS.md: whole file (you will trace every ID), especially USR-01..05, QA-01/02, SEC-01..04, DB-03/04, GEN-07, CHG-08, LANG-01, SET-03
- docs/DECISIONS.md: D-06 (sessions, hashing), D-13, D-25 (rentcore facade), D-29, D-30
- docs/phases/PHASE_05_FASTAPI_LOGIN.md (user endpoints, error codes, tests), PHASE_16_TESTING_SECURITY.md sections B and F
- docs/HANDOVER_PROTOCOL.md section A, docs/PHASE_PROGRESS.md (to cite the section H sign-off rows)
- Existing tests: backend/tests/*, packages/rentcore/tests/*, apps/mobile/tests/*

Assumed state: Phases 0–15 Done. Backend has user endpoints GET/POST /api/v1/users, PATCH /api/v1/users/{id}, POST /api/v1/users/{id}/reset-password, POST /api/v1/auth/change-password, with error codes USERNAME_TAKEN, USER_NOT_FOUND, CANNOT_DISABLE_SELF, WEAK_PASSWORD, WRONG_PASSWORD, ACCOUNT_DISABLED (check exact names in code and keep them). Sessions are opaque tokens stored hashed; passwords are scrypt hashes; non-loopback requests need a device token; login and pairing are throttled; logs go to the files built in earlier phases (state where). Desktop Settings page exists with language, calendar, remind_days, landlord block, electricity rate, allow_lan, and the change-my-password action from earlier phases. Phone login screen exists (Phase 8). rentcore is stdlib-only except bs_calendar.py -> nepali_datetime (D-25).

## 3. Allowed dependencies (exact list, no others)
- None. No new runtime or test package (no pytest-cov, no bandit, no pip-audit). Use ast (standard library) for the import guard, standard-library subprocess for git commands, openpyxl already present if needed (not expected here).

## 4. Work items

### A. Users screen (desktop) — SET-03
Modify apps/desktop Settings view (or add src/views/users_section.py used by Settings) to add a Users section:
- List of users (GET /users): full name, username, status word (users.status.active / users.status.disabled from the catalogue), created date in the active calendar; mark the current user "(you)".
- Add user dialog: full name, username, password, confirm password, password rule hint (from the catalogue; same rule as the backend). Calls POST /users. Mapped errors USERNAME_TAKEN, WEAK_PASSWORD and validation (field errors), busy indicator, reload list, confirmation message.
- Disable / Enable button per user (not shown/enabled for the current user; the server still refuses CANNOT_DISABLE_SELF): confirm dialog; PATCH /users/{id} {is_active}. For disable, the dialog warns that the user is logged out everywhere. Reload list.
- Reset password dialog per user: new password + confirm, warning that the user must log in again on every device; POST /users/{id}/reset-password; mapped errors; reload list.
- Change my password: keep the existing action (old password, new password, confirm, POST /auth/change-password).
- Notes under the list from the catalogue: "Disabled users cannot log in. Their name stays on the records they made." and "One role for all users in this version."
- All strings through the catalogue in EN and NE (new users.* keys, both languages, coverage test passes); no password or token written to the desktop log or shown anywhere; calls off the UI thread.
- Verify (fix only if broken) that the desktop handles a session that the server has revoked (disabled user or reset password elsewhere): the next call returns 401 -> the app returns to the login screen with a message. State what you found.

### B. Backend checks — add tests; change production code only for real gaps
Create backend/tests/test_users_admin.py:
- create user (valid), duplicate username -> USERNAME_TAKEN (case-insensitive if that is the Phase 5 rule — check and keep), weak password -> WEAK_PASSWORD; username rules as built.
- list users: no password_hash, no token, no secret in the response; disabled users appear with is_active false.
- disable a user: the user cannot log in (existing code); open sessions of that user are revoked (if Phase 5 does not revoke them on disable, add that in the users service and revoke via the existing session mechanism); a disabled user's token gets 401 on any route; you cannot disable yourself -> CANNOT_DISABLE_SELF.
- old records keep the name: with user A, record a payment on the desktop API and a payment through POST /sync as a phone user; disable A; GET /payments, the payment detail, the receipt PDF (bytes contain no user name issues; text check optional) and the ledger still show A's name (received_by / created_by name, never "Unknown" and never an id alone); the same for a discount, a void and a reading correction made by A.
- phone sign-in attribution (USR-05): a sync payment recorded with a phone session belongs to the logged-in user; the payment and receipt show that user's name; a disabled phone user's sync is refused (existing 401 path).
- reset password: old password fails, new password logs in, the user's old sessions are revoked, other users' sessions stay valid, the user's name on old records is unchanged; change own password: wrong old password -> WRONG_PASSWORD, success keeps the current session or requires re-login (state which is the Phase 5 behaviour and test it).
- re-enable a user: login works again.
Create backend/tests/test_architecture_guard.py (use ast; list scanned files in the failure message):
- packages/rentcore/**/*.py (excluding bs_calendar.py): every import is relative, rentcore.* or a standard-library module (sys.stdlib_module_names); bs_calendar.py may additionally import nepali_datetime only.
- backend/app/services/**, backend/app/pdf/**, backend/app/xlsx/**/*.py: must not import fastapi, starlette, app.api, app.main (and not `from fastapi import ...`).
- apps/desktop/**/*.py and apps/mobile/**/*.py (skip virtualenv/build folders): must not import sqlalchemy, pymysql, MySQLdb, app.models, app.db, app.services, app.api.
- backend/app/api/**/*.py: no raw SQL keywords as string literals ("SELECT ", "INSERT INTO", "UPDATE ", "DELETE FROM" in one string).
Create backend/tests/test_security_audit.py:
- secrets in logs: with logging pointed at a temp directory (or by reading the log files the test run writes — state which), perform a successful login, a failed login, a user creation and a password change; assert no log line contains the password text, the raw session token, the password hash prefix ("scrypt"), "Bearer <token>", or SECRET_KEY from settings/test env. If a log line leaks any of these, fix the logger call that writes it.
- responses: no body of login, users list/create/patch/reset-password, change-password contains "password_hash", "token_hash", "password", or a raw token (except the token value itself in the login response field `token`).
- device token rule: for one GET per router (properties, tenants, agreements, dues/dashboard, payments, sync snapshot, review-items, dashboard, reports; plus backups if present), a request with a non-loopback client address and no X-Device-Token gets 401 (use the existing test mechanism for non-loopback; if none exists, construct the request with client address "192.168.1.50" as earlier security tests did — check how Phase 8 tests do it); with a valid device token it passes; loopback is exempt except /devices/claim.
- throttling: repeated wrong logins reach the throttle error; pairing code guessing is throttled (reuse/extend Phase 5/8 tests; do not duplicate them — move shared helpers).
- error shape: sample errors (400, 401, 403, 404, 409, 422, 500 handler) have {"error": {"code", "params", "message"}}, no "Traceback", no file path containing "\\" or "/app/".
- repository hygiene: subprocess `git ls-files` shows no ".env", no "*.log", no "data/", no "backups/", no "*.sql", no "reports/" export files, no "build/" or "dist/" files; .gitignore contains the patterns for them (if a pattern is missing, add it to .gitignore).
Run these and the full suite; fix real gaps in production code only where a test proves a needed behaviour is missing, and list every such fix in the handover.

### C. Logging audit
Read the logging setup (where logs are written, what is logged). Record in docs/SECURITY_AUDIT.md: log file location(s), that errors log user-safe codes, MISSING_TRANSLATION warnings appear, ensure_dues failures, review outcomes and payment voids/restores are logged, and that no secrets appear (point to the automated test). Fix any logger call that writes a secret, a full connection string, or a full /auth request body. Do not add a logging framework; use what exists.

### D. Audit documents
Create docs/REQUIREMENTS_AUDIT.md:
- Header: app version, date, commit hash, test totals (pytest summary line).
- One table row for EVERY requirement ID in docs/REQUIREMENTS.md (sections 2.1 through 2.16 and the Deferred table in §3): ID, short description, priority, status (Done / Done with note / Deferred / Gap), evidence (test file::test, manual walk, or source file), notes for deviations. Every M requirement must be Done or Deferred only if it is listed in REQUIREMENTS §3. Any Gap: stop and report to Agent 1 in the handover instead of marking it Done.
- A second table: QA-02 phase checklist sign-off — one row per phase 0–15 with the section H sign-off recorded in docs/PHASE_PROGRESS.md (row/status) and any missing sign-off flagged.
- A third short table: deferred items (§3) with their reason, to confirm they are documented.
Create docs/SECURITY_AUDIT.md:
- checks and results: secrets scan (`git grep` for the DB password value and SECRET_KEY value shows nothing; do not paste the values — report only "0 matches"), tracked .env files, hashed passwords confirmed in DB rows (scrypt prefix, no plain text), tokens stored hashed, session revocation (disable, reset, change password), device-token rule, throttling, backup-folder personal-data note (doc), HTTPS on LAN "to be verified live in Phase 17", logs review, layering guard test result.
- A short list of accepted limits (from ARCHITECTURE §15 threat model: malware on the PC, unlocked Windows account, lost phone with active session — device can be revoked).

### E. Desktop regression pass (manual) and docs
- Run the full manual pass on the desktop in NE and EN (list every step you performed with one line of result): login (good and wrong password), Users add/disable/reset/change password, and a short walk of each main screen (Properties, Tenants, Agreements, Dues, Payments, Receipt, Needs review, Devices, Dashboard, Reports, Settings language/calendar).
- Phone: disable the phone's user on the desktop -> the phone's next call asks to log in again; re-enable -> login works; old receipt still shows the user's name. Record results; state what awaits the owner on the real phone.
- Update docs: FINAL checklist references, TROUBLESHOOTING.md (new user/disabled-user messages), CHANGELOG.md, DEVELOPMENT_SETUP.md if a test command or helper changed. Add the two new audit docs to any docs index (README/IMPLEMENTATION docs list only if such an index exists in docs/ — do not edit Agent 1 files).

## 5. Out of scope — do not build
Roles and permissions (USR-06), user deletion, password policy changes beyond the existing rule, email/SMS, two-factor login, audit-log UI screens (the DB fields and the logs are enough), new log viewer, new test frameworks or packages, coverage tools, CI pipelines, migrations, new endpoints unless a test proves a missing behaviour that an existing requirement demands (then add the smallest one and report it), changes to dues/payments/sync/report rules, edits to Agent 1 documents (REQUIREMENTS, ARCHITECTURE, DECISIONS, GLOSSARY, PHASE_PROGRESS, HANDOVER_PROTOCOL, IMPLEMENTATION_PLAYBOOK, PHONE_MOCKUPS, phases/*).

## 6. Tests and checks
- Run python -m pytest -q from the repo root: all rentcore, backend, mobile tests pass; paste the summary and the new-test count per new file.
- Report the list of real gaps found and the production changes made for them (file + one line why), or "none".
- Paste the section-by-section result of test_architecture_guard.py and test_security_audit.py (pass counts), and the secrets-scan result (0 matches).
- git status clean after the commit; commit message "Phase 16: users screen, security and architecture audits, requirement audit"; no build output, .env, logs, data or exports committed. If a real gap fix touches older behaviour, note it in the handover.

## 7. Acceptance criteria (Agent 1 will check each)
- Users section in Settings: list with status and created date; add, disable/enable, reset password, change own password; cannot disable self; confirmations and warnings; names stay on old records (tested); single-role note; disabled-user note; all strings in the catalogue in both languages; calls off UI thread; no password in any log or screen.
- Backend: user-admin tests and security tests pass; non-loopback rule across routers; throttling; log-secret test; response shape; no secret in responses; a disabled user's sessions revoked (added if missing).
- Guard tests: rentcore stdlib-only (bs_calendar exception), services without FastAPI, UI without SQLAlchemy/app modules, API without raw SQL strings.
- docs/REQUIREMENTS_AUDIT.md: every REQUIREMENTS.md ID present with status and evidence; no M requirement left Gap; QA-02 sign-off table; docs/SECURITY_AUDIT.md complete with 0-match secrets scan and live-HTTPS note for Phase 17.
- Manual pass recorded for desktop (NE+EN, main screens) and phone disable/re-enable; docs updated; no Agent 1 document changed; commit exists.
- Decisions recorded for Agent 1: any gap fixed and why; logging location confirmed; session behaviour on change password; any endpoint added (expected: none).

## 8. Out-of-scope edits
Do not change: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, docs/phases/*, scripts/backup_dev.py and restore_dev.py (unless a test proves a bug — then report), migrations (any), apps/mobile business logic (except a real gap with evidence), rentcore behaviour, catalogue mechanics (add keys only), existing API response shapes (additions only).

## 9. Commands you may run
Repo root with .venv active: python -m pytest -q (and -k for focused runs), python scripts/backup_dev.py, python scripts/run_backend.py [--lan] (stop before finishing), python scripts/check_env.py, git status/diff/ls-files/grep/add/commit. apps/desktop: $env:RENTAPP_EXTERNAL_BACKEND="1"; flet run (stop before finishing). Do not touch rentdb; do not push or rewrite history. Reading the dev DB for audit (SELECT only) is allowed with the dev credentials from backend/.env if you need to confirm hashes; never paste secret values into docs or the handover.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections; "none" where it applies) with exact outputs: pytest summary and new-test counts, guard-test results, security-test results and 0-match secret scan, real gaps fixed (or none), logging location confirmed, manual pass lines (desktop NE/EN, phone disable/re-enable), any endpoint or behaviour you had to add, and what the owner should still try themselves. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md (for example a requirement that cannot be met without a new package or a migration, or a Gap you cannot close), stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### What the audit proves, and how

```
                 guard tests                       behavioural tests
        ┌──────────────────────────────┐   ┌─────────────────────────────────────┐
        │ rentcore  : stdlib only      │   │ users: add, disable, reset, change  │
        │   (bs_calendar: nepali-dt)   │   │   cannot disable self               │
        │ services  : no FastAPI       │   │   disable -> sessions revoked       │
        │ UI        : no SQLAlchemy    │   │   old records keep the name         │
        │ API       : no raw SQL text  │   │ logs : no password / token / hash   │
        └──────────────────────────────┘   │ non-loopback without token -> 401   │
                                           │ throttle works                      │
                                           └─────────────────────────────────────┘
                         │                              │
                         ▼                              ▼
          docs/SECURITY_AUDIT.md        docs/REQUIREMENTS_AUDIT.md
          (checks + results)            (every requirement ID -> status + evidence)
```

### What "disabled, not deleted" means for a payment

```
1. Meera (user) records a payment on the phone at 10:15.        received_by = Meera (id 3)
2. Owner opens Settings -> Users -> Meera -> Disable.            users.is_active = false
   Right after that: Meera's sessions are revoked; her next API call gets 401.
3. Meera cannot log in any more (ACCOUNT_DISABLED).
4. Payment detail, receipt PDF, ledger and Tenant history still show "Meera" —
   the record stores her user id, and the user row is still there (only is_active=false).
5. Owner clicks Enable. Meera logs in again and works as before.
```

### Layering guard in one paragraph

`ast.parse` each source file, walk `ast.Import` / `ast.ImportFrom`, build the top-level module name, and compare with an allow/deny list per folder. The test collects violations with `f"{path}:{line} imports {name} ({rule})"` and asserts the list is empty. Adding an exception requires a new decision in `DECISIONS.md` — that is the point.

### The two audit documents

| Document | Content | Who reads it |
|---|---|---|
| `docs/REQUIREMENTS_AUDIT.md` | Every requirement ID: status + evidence (test, manual check, file); QA-02 sign-off table for phases 0–15; deferred list | Owner and Agent 1 for the final sign-off; gives Phase 17's handover its summary |
| `docs/SECURITY_AUDIT.md` | Each security check and its result (0-match secret scan, hashed passwords, revocation, device token, throttling, logs, backup note, HTTPS note for Phase 17); accepted limits | Owner; Phase 17 closes the HTTPS item by a live test |

**Safe to change yourself:** wording of the audit docs, order of users in the list, dialog layout, log message texts (not their content rules), which test file holds a shared helper if you move it.
**Do not change without understanding:** the guard rules (rentcore stdlib-only, services without FastAPI, UI without SQLAlchemy, API without raw SQL), revoking sessions on disable, `created_by`/`received_by` coming from the session, secret-free logs, the "no Gap" rule in the audit, tests weakened to pass.

---

## G. Execution instructions

| Terminal | Folder | Command | Success |
|---|---|---|---|
| tests | `<repo>` | `python -m pytest -q` | all passed |
| 1 — backend | `<repo>` | `python scripts/run_backend.py` | HTTPS 8443 ready |
| 2 — desktop | `apps/desktop` | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens; login works |

Walk-through to repeat yourself:
1. Log in as the owner; open Settings → Users: you see yourself "(you)" and any other user, with status and created date.
2. Add user "Meera" with a password: she appears as Active; creating her again with the same username shows the mapped message; a short password shows the rule message.
3. Open a second desktop window (or the phone) and log in as Meera; record a test payment or reading correction on the dev data. Now, as the owner, click Disable on Meera: warning text shown; Meera's next action gets "please log in again" and her login is refused.
4. Open the payment she made: it still shows "Meera" as the receiver; the receipt still prints her name.
5. Reset Meera's password: old password fails, new password logs in; her name on old records is unchanged. Enable her.
6. Change your own password: wrong old password is refused; correct old + new works.
7. A user who was logged in and then disabled cannot use the session token (call an API route with `curl` using that token from a non-loopback style request or rely on the automated test — record what you checked).
8. Run `git grep "<your DB password>"` (type the real value only in your terminal, never in a doc): 0 matches; `git ls-files | Select-String "\.env$"` → nothing.
9. Open `docs/REQUIREMENTS_AUDIT.md`: spot-check three requirements against their evidence (run the named test with `-k`).
10. Phone: disable the phone's user on the desktop → phone shows the login screen on next call; enable → login works. Record what the owner should repeat on the real phone.

**Common errors and fixes**

| What you see | Cause | Fix |
|---|---|---|
| Guard test fails on a file in `build/` or `.venv` | Guard walks all folders | Exclude `.venv`, `build`, `dist`, `__pycache__`, `.git` and generated folders from the walk |
| Log-secret test fails with the access token | A debug log writes the Authorization header or login body | Remove that log line or log only the route and status; never log headers |
| Disabled user's token still works | Disable did not revoke sessions in Phase 5 | Revoke the user's sessions in the disable operation (same mechanism as logout/reset) |
| `USERNAME_TAKEN` not raised for "Meera" vs "meera" | Username compare is case-sensitive | Check the Phase 5 rule; if it is case-insensitive, keep it and test it; if not, report the rule to Agent 1 |
| Audit row says "Gap" for an M requirement | Missing evidence or missing behaviour | Find the smallest fix or the existing proof; a real missing behaviour is a gap to report before marking Done |
| Desktop shows 401 after resetting your own password | Your own session was revoked | The app returns to login; log in with the new password (expected) |
| `git ls-files` shows an old `.env` | It was committed earlier | Do not rewrite history; report it for Agent 1 and stop |

---

## H. Testing and verification checklist

**Automated**
- [ ] `python -m pytest -q`: all rentcore, backend and mobile tests pass; paste summary and new-test counts (`test_users_admin.py`, `test_architecture_guard.py`, `test_security_audit.py`).
- [ ] User admin: create, duplicate, weak password, list without secrets, disable (login refused, sessions revoked), cannot disable self, re-enable, reset password (old fails, new works, sessions revoked, name kept), change own password (wrong old refused), old records keep the disabled user's name, phone payment attribution.
- [ ] Guard: rentcore stdlib-only (+ nepali-datetime only in bs_calendar), services without FastAPI, UI without SQLAlchemy/app modules, API without raw SQL strings; failures name file and line.
- [ ] Security: logs without password/token/hash/SECRET_KEY after login/create/change; responses without secrets; non-loopback without device token gets 401 per router; throttle works; error shape has no traceback or path; `git ls-files` clean; `.gitignore` covers the patterns.
- [ ] Existing language coverage test still passes with the new `users.*` keys in both languages.

**Functional (desktop, NE + EN)**
- [ ] Settings → Users: list (name, username, status, created date in the active calendar, "(you)"), add user dialog (validation + mapped errors), disable/enable with confirm and warning, reset password with warning, change own password; busy indicators and confirmations; the two notes shown; dates follow the calendar switch; labels follow the language switch.
- [ ] Revoked-session handling: a desktop whose session was revoked returns to login with a message.
- [ ] Manual pass of the main screens (Properties, Tenants, Agreements, Dues, Payments, Receipt, Needs review, Devices, Dashboard, Reports, Settings) has no new errors.

**Negative**
- [ ] Add user with empty fields / short password / duplicate username → clear mapped message, no crash.
- [ ] Disable yourself → no button (and server refuses if called directly).
- [ ] Disabled user login → refused with the mapped message; phone of a disabled user is asked to log in and refused.
- [ ] Wrong old password on change password → mapped message; new password shorter than the rule → mapped message.
- [ ] Phone with no login (logged out) cannot record.

**Regression**
- [ ] Payments, receipts (name still prints), sync, review items, dashboard, reports and exports work as before.
- [ ] `python -m pytest -q` full suite; `python scripts/check_env.py` ALL GOOD; `python scripts/backup_dev.py` works; back up after the phase.
- [ ] `git status` clean; Phase 16 commit present; no logs, `.env`, data, exports or build output committed.

---

## I. Completion gate

- [ ] Section H ticked with evidence.
- [ ] Handover has all 10 sections plus: new-test counts, real gaps fixed (or none), logging location, session-on-change-password behaviour, any added endpoint/behaviour, manual pass lines (desktop + phone), what awaits the owner.
- [ ] Agent 1 verifies: Users screen functions and notes; guard tests; security tests; log-secret test; audit docs complete (every ID, no M Gap without Agent 1 sign-off, QA-02 table, SECURITY_AUDIT with 0-match scan); no Agent 1 document edited; commit exists.
- [ ] PHASE_PROGRESS updated after Agent 1 sign-off; QA-01, QA-02, SET-03, USR-01..05, GEN-07 verified; SEC/DB audits recorded.
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. Why is a user disabled and never deleted? What would break if a user row were removed?
2. How does the import guard test work, and what happens when a new file breaks a layer rule?
3. A payment is recorded by Meera, then she is disabled. What does the receipt show, and why? What happens if she tries to log in, and what happens to her open desktop session?
4. Name three things that must never appear in a log file. Which test proves it?
5. What is a "Gap" row in the requirement audit and what must happen when you find one?
6. Why is there no "role" field on the Users screen in v1, and which requirement defers it?
7. A phone on the Wi-Fi calls an API route without a device token — what comes back, and which request is the one exception to the loopback exemption?

Self-check answers:
1. Records store the user's id to show who received or changed money. Deleting the row would leave ids with no name (old receipts would print nothing or "Unknown"). `is_active = false` blocks new logins while old records still show the name; resetting a password changes only the hash.
2. It parses each source file with `ast`, collects imports per folder, compares with allow/deny lists (rentcore: standard library only, plus nepali-datetime in bs_calendar only; services: no FastAPI/Starlette; UI: no SQLAlchemy or app modules; API: no raw SQL strings), and fails listing every violation with file and line. The next step is to remove the forbidden import or write a new decision in DECISIONS.md.
3. The receipt shows Meera's name, because the payment stores her user id and the user row still exists with `is_active = false`. Her login is refused (account disabled) and her open sessions were revoked at disable time, so her desktop returns to the login screen.
4. Passwords, raw session or device tokens, password hashes (and the `SECRET_KEY` or `.env` values). `test_security_audit.py` performs login, failed login, user creation and password change, then asserts the log file contains none of them.
5. A Gap means an M requirement with no working behaviour or no evidence. You stop, fix the smallest real gap or report it to Agent 1; you do not mark it Done until the evidence exists.
6. v1 gives every named user full access; users exist for attribution and accountability. USR-06 "Roles and permissions" is deferred (listed in REQUIREMENTS §3).
7. 401 Unauthorized, because non-loopback requests need `X-Device-Token` of a paired, not revoked device. The only loopback exception is the device-claim step (`/devices/claim` — pairing), which must be reachable from the LAN without a device token and is protected by the pairing code and throttle.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** new-test counts; gaps fixed (or none); logging location; session behaviour on change password; any added endpoint/behaviour; the audit docs paths; manual pass lines; what awaits the owner.

**Files to preserve and pass forward:** `docs/REQUIREMENTS_AUDIT.md`, `docs/SECURITY_AUDIT.md`; `backend/tests/test_users_admin.py`, `test_architecture_guard.py`, `test_security_audit.py`; desktop Users section; any real gap fix; the new `users.*` catalogue keys; the complete test suite as the final regression baseline.

**What Phase 17 needs from you:** a clean, fully passing suite with guard tests; the requirement audit close to final (Phase 17 closes the HTTPS-on-LAN, automatic-backup and restore items live); the layering that lets the same backend run inside the packaged desktop; and the list of docs that still need finishing for the release. Phase 17 then packages the Windows app and the APK, adds automatic daily backup and restore, adds the firewall step, finishes all documents and writes the final handover.
