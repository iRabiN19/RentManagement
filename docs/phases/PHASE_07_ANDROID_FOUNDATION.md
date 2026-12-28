# Phase 7 — Android App Foundation and Risk Checks

Requirements: **GEN-02** (Android app exists and installs), plus the must-pass risk checks **S1** (SQLite, secure storage, Nepali font, pure-Python package inside a release APK) and **S3, first trial** (QR scanner availability). No server connection in this phase; pairing arrives in Phase 8.
Estimated time: 4–8 hours of your time, plus a long first build (toolchain download).

---

## A. Phase overview

**What is built:** `apps/mobile/` — a Flet 1.2 Android app, built as a release APK and installed on your real phones:
- **Welcome screen** (no pairing yet): app name in Nepali and English, a short line "Not connected to the PC yet. Mobile pairing is added in Phase 8.", and a button "Run device checks".
- **Diagnostics screen** (the reason this phase exists): runs and shows green/red checks:
  1. App and Python version.
  2. **SQLite**: creates the phone's local database file, writes a row, reads it back. The database module `src/local_db.py` already creates the real tables for Phase 14 (snapshot tables + `pending_operations` + `meta`) so the layout is proven now.
  3. **Secure storage**: stores a test value, reads it back, deletes it — proving where the device token will live.
  4. **Nepali font**: shows a Nepali sample sentence and the twelve month names; you confirm by eye that nothing is a box or broken.
  5. **Shared code (`rentcore`)**: prints `रु. 10,550` using `rentcore.money.format_money` — proving the pure-Python package can be included in the phone build (by dependency or by a packaging script; the method that works is recorded).
  6. **QR scanner trial**: a button "Test QR scan" that, if the scanner extension works on your phone, opens the camera, reads any QR (for example the one shown by `flet run` or a website), and displays the text; otherwise the screen states "Scanner unavailable — manual code entry will be used" and that is a recorded result, not a failure (decision D-14).
- **Build settings**: `apps/mobile/pyproject.toml` with app metadata and `[tool.flet.android] min_sdk_version = 29` (Android 10, decision D-23).
- `docs/DEVELOPMENT_SETUP.md` gains the Android build and install steps; `docs/TROUBLESHOOTING.md` gains the build errors met.

**Why this phase is necessary:** Flet builds for Android on Windows in one command, but the moving parts (JDK 21, Flutter, Android SDK download, pure-Python package inclusion, SecureStorage, camera scanner extension) are exactly the risky ones. Testing all of them now, on your real phones, with a small app, means Phase 8 (pairing) and Phase 14 (offline and sync) build on proven ground. If something does not work, the fallback is known now, not in the middle of money features.

**After this phase you can:** explain what an APK contains; build and install the app on the phones; read a build log enough to know which step failed; use SQLite from Python; say which of the risk checks passed and which fallback applies.

---

## B. Learning objectives

### 1. What an APK is and what a release build means

- **Meaning:** an APK is a zip-like Android package containing the app's compiled interface (Flutter), your Python code, the Python runtime, any included packages, and a manifest (app id, name, permissions, minimum Android API). A **release** build is the normal installable build (the Flet default for `flet build apk`); it does not attach to a development server. Flet can also "hot run" a dev app on the phone with `flet run --android` (phone shows a QR, the PC serves the code) — good for quick trials, not for real use.
- **Where used:** every install on the phones from now on; final builds in Phase 17.
- **Compare:** like a compiled mobile bundle in React Native/Expo; the difference is the Python runtime travels inside.

### 2. Android version ↔ API level

- **Meaning:** Android versions have numbers and API levels. The app's `min_sdk_version` is the lowest API level allowed to install it. Look at the phone: Settings → About phone → Android version.

| Android version | API level |
|---|---|
| 10 | 29 |
| 11 | 30 |
| 12 | 31 |
| 13 | 33 |
| 14 | 34 |
| 15 | 35 |
| 16 | 36 |

Our setting: **29 (Android 10)**. Flet 1.2 itself needs at least API 23. If one of your phones is older than 10, stop and tell Agent 1: changing 29 to a lower value is one line in `pyproject.toml` (decision D-23 allows lowering only for an older real phone).

### 3. SQLite inside the app

- **Meaning:** SQLite is a complete small database in a single file, built into Python (`import sqlite3`). The phone uses it for its private copy of data (so it works offline). It is the same Python module your app uses on the PC for tests. Parameter placeholders `?` keep values out of the SQL text (never use f-strings to build SQL).
- **Where used:** `apps/mobile/src/local_db.py`; filled with data through sync in Phase 14.
- **Compare:** MySQL on the PC is a server that many programs can reach; SQLite is a file that only this app opens. That is why the phone keeps a local file and never connects to MySQL.
- **Complete example** (works on the PC too):

```python
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)")
conn.execute("INSERT INTO meta (key, value) VALUES (?, ?)", ("schema_version", "1"))
row = conn.execute("SELECT value FROM meta WHERE key = ?", ("schema_version",)).fetchone()
print(row[0])            # 1
conn.commit()
conn.close()
```

### 4. App-private storage and secure storage

- **Meaning:** every app has a private data folder that other apps and the gallery cannot read. Plain data (the SQLite file) goes there. Small **secrets** (the device token from Phase 8) go to the system's secure storage (Android Keystore), reached through Flet's SecureStorage service. A phone file system is not a safe place for secrets.
- **Where used:** data folder helper in `src/storage.py`; secure storage in Phase 8, tested here.
- **Compare:** like `SharedPreferences`/Keystore in React Native; `flutter_secure_storage` in Flutter.

### 5. Including shared Python code in the mobile build

- **Meaning:** the phone app needs `rentcore` (money formatting now; calendar and messages from Phase 12/14). Flet builds an Android package from a project's `pyproject.toml` dependencies. Pure-Python packages (no compiled parts) are the simplest to include; binary packages need Android wheels (Flet hosts these for common packages). Our `rentcore` is deliberately standard-library-only, so it should travel easily — but the include method (path/editable dependency vs a packaging step) has to be proven once, here.
- **Compare:** like bundling a shared workspace package in an Expo build; Metro does it automatically, Flet needs the dependency declared or copied before the build.

### 6. Time-boxed spikes and fallbacks

- **Meaning:** a spike is a short experiment that answers one risky question. Rule: try, time-box (about 45 minutes of your time; at most 2 rebuild attempts for the scanner), record the outcome in the handover, and use the agreed fallback if it fails. A failed spike is information, not a project failure.
- **Spikes here:** S1 (six checks) and S3 first trial. Fallbacks: S1 → JSON files for local data and an app-private file with a documented risk for the token (only if SecureStorage truly fails); S3 → manual typed code only (already designed in ARCHITECTURE.md §8.3).

---

## C. Prerequisites

- Phase 6 is **Done** (`flet` installed and pinned; desktop shell runs; tests pass).
- **Your phones:** the 2–4 Android phones you will use, each with Android 10 or newer and charger. Know each phone's Android version before starting (Settings → About phone). Keep them at hand for installing and reading the diagnostics screen.
- A data-capable USB cable for each phone (or you can transfer the APK by Bluetooth/Google Drive). To use `adb install`, enable Developer options: Settings → About phone → tap "Build number" 7 times, then Settings → System → Developer options → enable "USB debugging". (Not required if you copy the APK file to the phone and tap it.)
- PC: about 10 GB free disk space and internet for the first build (Flutter, JDK 21, Android SDK are downloaded by Flet on first use). Build uses the same `.venv` as Phase 6.
- Take a backup of the dev database first (`python scripts/backup_dev.py`) — habit only; no database change is expected.

---

## D. Environment preparation

| Step | Where | Command / action | Expected |
|---|---|---|---|
| 1 | each phone | Settings → About phone → find "Android version" | 10 or higher (record version + API level from section B table) |
| 2 | each phone | Allow installing apps from the file manager (the phone asks when you first open the APK) | one-time confirmation |
| 3 | `<repo>` | terminal, `.venv` active: `python scripts/check_env.py`; `python -m pytest -q` | ALL GOOD; tests pass before the phase |
| 4 | `<repo>` | `flet --version` | 1.2.x (from Phase 6) |
| 5 | `<repo>` | disk check: `Get-PSDrive C` (Free column) | at least ~10 GB free |

First build note: `flet build apk` may ask whether to install Flutter/JDK/Android SDK or ask you to accept Android licences. Say yes. JDK 21 is required by Flet 1.2 and is installed by Flet when `JAVA_HOME` is not already a JDK 21. This can take 15–30 minutes the first time; later builds take a few minutes.

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 7 — Android app foundation and risk checks)
Create the Flet 1.2 Android project apps/mobile with a welcome screen, a diagnostics screen implementing risk checks S1 and the first trial of S3, and the local SQLite schema module for Phase 14. Build a release APK, document the build and install steps, and record the check results. The owner installs the APK on the real phones and reports the on-phone results; you cannot operate the phones.

Requirements covered: GEN-02 (Android app builds and installs), S1 checks, S3 first trial. No server calls, no pairing, no sync in this phase.

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §10 (offline data strategy: local SQLite tables), §8.3 (pairing scan and manual-code fallback), §14 (risks S1, S3), D-14 and D-23 in §17
- docs/REQUIREMENTS.md: GEN-02, GEN-06, SYNC-01 (what the phone will store), Q-05 note; DECISIONS.md D-14, D-23
- docs/GLOSSARY.md sections 1, 2, 7, 8 (Nepali sample text you may use on screen)
- docs/phases/PHASE_07_ANDROID_FOUNDATION.md sections B and F
- Flet 1.2 docs at flet.dev (installed package help may also be used): ft.run, ft.Button(content=...), Flet services including SecureStorage/SharedPreferences, storage paths, flet build android options

Assumed state: Phase 6 Done. flet==1.2.x installed in .venv and pinned; apps/desktop works; tests pass. The owner has phones with Android 10+ and will install the APK; min SDK 29 agreed (D-23).

## 3. Allowed dependencies (exact list, no others)
- Mobile runtime: flet (already pinned), `rentcore` (our local pure-Python package). Try to include rentcore through apps/mobile/pyproject.toml dependencies (path/local reference as flet build supports) or through the documented flet build mechanism; if the build cannot include a local package, use the fallback: a small script scripts/prepare_mobile.py that copies packages/rentcore/rentcore into apps/mobile (into a build staging folder, not committed as a duplicate source) before building, and document it. Record which method worked.
- QR scanner trial: flet-barcode-scanner (or the currently documented Flet barcode-scanner extension built on mobile_scanner). Add it only for the trial; if the app fails to build with it after at most 2 attempts, remove it from the default build and keep the trial documented as failed. No other packages. Do not add Pillow, cryptography, pydantic, httpx to the mobile app in this phase.
- Remember every non-pure package needs Android wheels (Flet hosts pypi.flet.dev); rentcore must stay pure Python.

## 4. Files to create or modify
Create:
- apps/mobile/pyproject.toml — [project] name "rent-mobile", version 0.1.0, requires-python >=3.13, dependencies ["flet", "rentcore via the chosen mechanism"]; [tool.flet] org "np.rentapp", product "Rent", company "RentApp"; [tool.flet.app] path "." (module main); [tool.flet.android] min_sdk_version = 29. Keep build options minimal; the owner's Phase 17 build reuses this file.
- apps/mobile/main.py — entry: ft.run(main).
- apps/mobile/src/__init__.py, src/app.py (main(page): routes between welcome and diagnostics views, shows app version), src/labels.py (EN and NE dictionaries for the handful of strings on these two screens; a label(lang, key, **params) helper), src/storage.py (app data folder helper using the documented Flet storage path; the SQLite file path is <data>/rentapp_local.db), src/local_db.py, src/checks.py (functions run_sqlite_check(), run_secure_storage_check(), run_rentcore_check(), run_scanner_probe(); each returns a result dict {name, ok, detail} and never raises), src/views/__init__.py, src/views/welcome_view.py, src/views/diagnostics_view.py.
- apps/mobile/tests/test_local_db.py — pure-Python tests that run on the PC against a temporary file / :memory: (no phone needed).
- apps/mobile/README.md — how to run diagnostics on the PC (`flet run` from apps/mobile), how to build (`flet build apk` from apps/mobile; output build/apk/app-release.apk), how to install on a phone (copy + tap, or adb install), and what each check means.
Modify: requirements.txt (only flet already there; do not add mobile-only packages to the PC requirements unless needed for tests; state what you did), docs/DEVELOPMENT_SETUP.md (Android build & install section: prerequisites, first-build time, output path, install steps, phone Android version check, min SDK value), docs/CHANGELOG.md, docs/TROUBLESHOOTING.md (build errors met and fixed). Do not modify Agent 1 documents or backend/ or apps/desktop/.

## 5. Behaviour to implement
Welcome view (default): app name in Nepali ("भाडा") and English ("Rent"), version 0.1.0, a status card "Not connected to the PC yet" / "अहिलेसम्म कम्प्युटरसँग जोडिएको छैन" with the note that pairing arrives in Phase 8, a language toggle Nepali/English (local only, default Nepali; proves two-language labels on the phone), and a button "Run device checks" / "यन्त्र जाँच गर्नुहोस्" that opens the Diagnostics view. No network calls anywhere.

Diagnostics view: a scrollable list of result cards, each with a clear OK / FAILED / INFO state and one-line detail:
1. App info — platform (android on phone, windows on PC), Python version, app version, data folder path.
2. SQLite check — opens <data>/rentapp_local.db via storage.py + local_db.py, ensures the schema, inserts a meta row "diag_<uuid>" with the current time, reads it back, reports row count and file path. Must persist across app restarts (the screen shows how many diag rows exist; the owner reopens the app to verify).
3. Secure storage check — uses Flet's official SecureStorage service (or the documented secure-storage mechanism in the installed Flet 1.2): writes key "diag_secret", reads it back, compares, deletes it. If the service is unavailable or fails, report ok=false with the exact error (fallback will be decided by Agent 1).
4. Nepali font check — displays the sample sentence "मासिक भाडा तिर्नुपर्ने मिति: मंसिर 5 गते" and the twelve month names from GLOSSARY.md section 8 in large text; this check is marked "look at the screen" (ok is a human confirmation; keep state INFO with instruction text).
5. rentcore check — calls rentcore.money.format_money(Decimal("10550"), "ne") and shows the result; ok when it equals "रु. 10,550"; also shows an English example "Rs 10,550". If the import fails, show the exact ImportError text.
6. QR scanner trial — a separate button "Test QR scan" that opens the scanner screen from the extension if included and working; on a successful scan shows the decoded text on the diagnostics screen; if the extension is not present or not included in the build, the card shows "Scanner not available in this build — manual code entry will be used (D-14)" as INFO. The scanner must not be required for the app to start.

local_db.py (schema for Phase 14 — create it now, fill it later):
- Uses sqlite3 with the file path passed in (no global connection); creates tables if not exist and sets PRAGMA journal_mode=WAL and foreign_keys=ON.
- Tables mirroring the planned snapshot (prefix snap_): snap_meta(key TEXT PRIMARY KEY, value TEXT); snap_properties(id INTEGER PRIMARY KEY, name TEXT NOT NULL, address TEXT, is_archived INTEGER NOT NULL DEFAULT 0); snap_units(id INTEGER PRIMARY KEY, property_id INTEGER NOT NULL, label TEXT NOT NULL, unit_type TEXT NOT NULL, floor TEXT, is_archived INTEGER NOT NULL DEFAULT 0); snap_tenants(id INTEGER PRIMARY KEY, full_name TEXT NOT NULL, phone TEXT, is_former INTEGER NOT NULL DEFAULT 0); snap_agreements(id INTEGER PRIMARY KEY, tenant_id INTEGER NOT NULL, unit_id INTEGER NOT NULL, start_date_ad TEXT NOT NULL, due_day_bs INTEGER NOT NULL, monthly_rent TEXT NOT NULL, status TEXT NOT NULL, electricity_enabled INTEGER NOT NULL DEFAULT 0, electricity_start_reading TEXT, water_enabled INTEGER NOT NULL DEFAULT 0, water_amount TEXT NOT NULL DEFAULT '0', waste_enabled INTEGER NOT NULL DEFAULT 0, waste_amount TEXT NOT NULL DEFAULT '0'); snap_rent_changes(id INTEGER PRIMARY KEY, agreement_id INTEGER NOT NULL, effective_bs_year INTEGER NOT NULL, effective_bs_month INTEGER NOT NULL, new_rent TEXT NOT NULL); snap_readings(id INTEGER PRIMARY KEY, agreement_id INTEGER NOT NULL, bs_year INTEGER NOT NULL, bs_month INTEGER NOT NULL, previous_reading TEXT NOT NULL, new_reading TEXT NOT NULL, units_used TEXT NOT NULL, rate_per_unit TEXT NOT NULL, amount TEXT NOT NULL); snap_dues(id INTEGER PRIMARY KEY, agreement_id INTEGER NOT NULL, bs_year INTEGER NOT NULL, bs_month INTEGER NOT NULL, due_date_ad TEXT NOT NULL, rent_amount TEXT NOT NULL, electricity_amount TEXT NOT NULL DEFAULT '0', water_amount TEXT NOT NULL DEFAULT '0', waste_amount TEXT NOT NULL DEFAULT '0', opening_applied TEXT NOT NULL DEFAULT '0', discounts_total TEXT NOT NULL DEFAULT '0', paid_total TEXT NOT NULL DEFAULT '0', balance TEXT NOT NULL, status TEXT NOT NULL, overdue_days INTEGER NOT NULL DEFAULT 0, reading_pending INTEGER NOT NULL DEFAULT 0); snap_payments(id INTEGER PRIMARY KEY, agreement_id INTEGER NOT NULL, receipt_no TEXT, payment_date_ad TEXT NOT NULL, total_amount TEXT NOT NULL, voided INTEGER NOT NULL DEFAULT 0, note TEXT); snap_payment_allocations(id INTEGER PRIMARY KEY, payment_id INTEGER NOT NULL, rent_due_id INTEGER NOT NULL, amount TEXT NOT NULL); pending_operations(client_uuid TEXT PRIMARY KEY, op_type TEXT NOT NULL, agreement_id INTEGER NOT NULL, payload_json TEXT NOT NULL, recorded_by_user_id INTEGER, created_at TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'pending', reason_code TEXT); meta table for schema version. Money is stored as TEXT (exact decimal strings), never REAL. Provide functions: connect(path), ensure_schema(conn), get_meta(conn, key), set_meta(conn, key, value). Add simple indexes on agreement_id columns. No UI in this module.
- Tests (run on the PC with pytest): ensure_schema creates all tables; inserting a sample due and reading it back keeps the decimal string exactly; a unique pending_operations client_uuid rejects duplicates (raise on conflict); WAL pragma set; schema version stored. Add apps/mobile/tests to the root pyproject pytest testpaths and pythonpath so `python -m pytest -q` from the repository root runs them.

Diagnostics must never crash the app: wrap each check in try/except and show the error text in the card. State clearly whether the run was on the PC (flet run) or the phone.

## 6. Out of scope — do not build
Pairing, QR generation on desktop, server calls, API client, sync, real snapshot data, login, payments, dues screens, notifications, camera use other than the scanner trial, app icon/splash design (Phase 17), AAB/Play Store, iOS, PC-side packaging (Phase 17). No changes to backend/, apps/desktop/, packages/rentcore/ (use it as-is), or Agent 1 documents.

## 7. Checks and evidence
On the PC:
- `python -m pytest -q` from the repository root: rentcore + backend + new mobile local_db tests pass; paste the summary line.
- `flet run` from apps/mobile (PC window): welcome and diagnostics screens open; SQLite check passes; rentcore check shows "रु. 10,550"; secure storage check result recorded (desktop behaviour may differ from Android; state what happened); pasted results.
- Build: from apps/mobile with .venv active: `flet build apk` (accept toolchain installs; first run long). Paste the last ~15 lines of the build output including the success banner and the APK path; report APK file size from build/apk/app-release.apk. If the build fails, paste the exact failing step and error; fix what is fixable under this prompt; if it still fails, stop and report (do not switch to undocumented workarounds).
- Scanner trial: attempt to include the scanner extension and build once (max 2 attempts). Whether the build succeeds or not, record exactly what happened; the app must still build and run without the scanner (final state of this phase: either scanner included and working on the owner's phone, or scanner removed from the default build with the manual-code fallback recorded).
- Verify the APK includes rentcore: state the mechanism you used and the evidence (e.g. the rentcore check shown on the owner's phone after install).

On the phones (the owner does this after your build; you record the placeholders and ask for results in the handover where needed):
- Install on at least 2 phones; open the app; run device checks; read the six cards; confirm Nepali text renders; reopen the app and confirm diag rows increased (SQLite persists); test the scanner button if included. The owner will paste the on-phone results back through Agent 1; mark on-phone items as "awaiting owner confirmation" in your handover if not yet observed.

Commit with message "Phase 7: Android app foundation, local DB schema and device checks"; working tree clean. Do not commit build/<platform> output or toolchain folders (add build/ and .flet/ to .gitignore if not already ignored).

## 8. Acceptance criteria (Agent 1 will check each)
- apps/mobile structure and files as listed; Flet 1.2 APIs only; all screen strings come from labels.py with both EN and NE entries for these screens.
- Diagnostics cards exist for the six checks and never crash the app; SQLite schema matches the table list and stores money as TEXT; tests for local_db pass from the repository root; root pytest config includes apps/mobile/tests.
- pyproject.toml sets min_sdk_version = 29; no unexpected packages; build command and APK path documented; build log pasted.
- Spike results recorded precisely: SQLite (pass/fail), SecureStorage (pass/fail + error), Nepali font (owner-confirmed later), rentcore inclusion (method + result), scanner trial (included working / removed with fallback), on-phone confirmation status.
- No Agent 1 document changed; no backend/desktop/rentcore changes; commit exists; build output not committed.
- Owner confirms installation on at least 2 phones and reports the on-phone results before the phase is marked DONE.

## 9. Commands you may run
From the repository root with .venv active: pip, python -m pytest -q, git ..., python scripts/check_env.py. From apps/mobile: flet run (PC window; stop before finishing), flet build apk (allow long runtime), adb devices / adb install -r build/apk/app-release.apk only if adb is already installed and a phone is connected with USB debugging enabled. Do not modify system-wide toolchains beyond what flet build installs itself. Do not run git push or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections; "none" where it applies) with the build log tail, APK path/size, PC flet run results, local_db test summary, scanner trial outcome, and the list of on-phone results still awaiting the owner (with what the owner must do). Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md (for example a build requires a package that is not allowed), stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### `apps/mobile/src/local_db.py` (reference shape)

```python
"""Local SQLite database on the phone (and for tests on the PC).

Money is stored as exact decimal TEXT, never REAL.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA_VERSION = "1"

TABLES: dict[str, str] = {
    "meta": "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)",
    "pending_operations": (
        "CREATE TABLE IF NOT EXISTS pending_operations ("
        "client_uuid TEXT PRIMARY KEY, op_type TEXT NOT NULL, agreement_id INTEGER NOT NULL, "
        "payload_json TEXT NOT NULL, recorded_by_user_id INTEGER, created_at TEXT NOT NULL, "
        "state TEXT NOT NULL DEFAULT 'pending', reason_code TEXT)"
    ),
    # snap_meta, snap_properties, snap_units, ... as listed in the prompt
}


def connect(path: str | Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def ensure_schema(conn: sqlite3.Connection) -> None:
    with conn:
        for statement in TABLES.values():
            conn.execute(statement)
        conn.execute("INSERT OR IGNORE INTO meta (key, value) VALUES ('schema_version', ?)", (SCHEMA_VERSION,))


def get_meta(conn: sqlite3.Connection, key: str) -> str | None:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return row[0] if row else None


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    with conn:
        conn.execute(
            "INSERT INTO meta (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
```

What to notice: `with conn:` commits or rolls back the block (like a transaction); `IF NOT EXISTS` makes `ensure_schema` safe to call at every start; `?` placeholders stop SQL injection; WAL mode lets reads and writes coexist nicely (useful during sync); money as TEXT because SQLite has no DECIMAL type that Python maps to `Decimal` — storing `"10550.00"` keeps exactness.

### `apps/mobile/src/checks.py` (shape of a check)

```python
def run_sqlite_check() -> dict:
    try:
        path = database_path()            # from storage.py
        conn = local_db.connect(path)
        local_db.ensure_schema(conn)
        marker = f"diag_{uuid.uuid4().hex[:8]}"
        local_db.set_meta(conn, marker, now_iso())
        value = local_db.get_meta(conn, marker)
        count = conn.execute("SELECT COUNT(*) FROM meta WHERE key LIKE 'diag_%'").fetchone()[0]
        conn.close()
        ok = value is not None
        return {"name": "SQLite", "ok": ok, "detail": f"{path} · diag rows: {count}"}
    except Exception as exc:               # never crash the app on a diagnostic
        return {"name": "SQLite", "ok": False, "detail": f"{type(exc).__name__}: {exc}"}
```

Every check follows the same contract (`{name, ok, detail}`), so the diagnostics view is a simple loop over results. `pytest` on the PC tests `local_db.py` directly with `tmp_path` databases; the phone-only parts (SecureStorage, scanner) are manual.

### Why the tables now instead of in Phase 14

Creating the real schema now catches phone-side SQLite surprises (file permissions, path helper, WAL) in a small phase. Phase 14's sync code only fills and reads these tables; it does not change their names. If Phase 14 needs a column, it runs a small schema-version migration (check `meta.schema_version`, rebuild the local file from the next snapshot — the phone's snapshot is disposable; queued operations are the only thing to keep).

**Safe to change yourself:** welcome/labels wording, order of diagnostic cards, added harmless check rows.
**Do not change without understanding:** the `_test`-style naming of snapshot tables (Phase 14 expects them), money as TEXT, `min_sdk_version = 29`, the `pending_operations` key (Phase 8/14 rely on `client_uuid TEXT PRIMARY KEY`), and the rule that diagnostics never crash.

---

## G. Execution instructions

**Run on the PC first (fast feedback, no phone needed)**

| Step | Folder | Command |
|---|---|---|
| 1 | `<repo>` | Activate `.venv` if needed; `python -m pytest -q` |
| 2 | `apps/mobile` | `flet run` |
| 3 | window | Welcome screen in Nepali; toggle English; press "Run device checks"; read the cards |
| 4 | — | Close the window or Ctrl+C to stop |

Note for step 3 on a PC: the SecureStorage and scanner rows may differ from Android — record what you see; phone results are what count for S1/S3.

**Build the APK** (after Agent 2's changes are in)

| Step | Folder | Command | What success looks like |
|---|---|---|---|
| 1 | `apps/mobile` | `.venv` active: `flet build apk` | first run downloads toolchains; ends with "Successfully built your .apk for Android!" and prints the path `build\apk\app-release.apk` |
| 2 | any | `Get-Item apps\mobile\build\apk\app-release.apk | Select-Object Length` | a size (tens of MB is normal for a Python app) — record it |
| 3 | phone | Copy `app-release.apk` to the phone (USB: open the phone in Explorer → Internal storage → Download; or use `adb install -r apps\mobile\build\apk\app-release.apk` with USB debugging on) | file on phone / adb says Success |
| 4 | phone | Open the APK in the phone's Files app → Install → allow "install unknown apps" for the Files app if asked → Open | app launches to the welcome screen |
| 5 | phone | Run device checks; read each card; confirm Nepali sentence and months render (no boxes); toggle English | cards show OK as expected; record every result |
| 6 | phone | Close the app fully (recent apps → swipe away), reopen, run checks again | SQLite card shows one more diag row than before (persistence) |
| 7 | phone | If scanner card present: press "Test QR scan" → allow camera → point at any QR code | decoded text appears on screen (or scanner unavailable message) |
| 8 | `apps/mobile` | Rebuild after any code change: `flet build apk` again, reinstall | later builds are much faster |

Stop the running app on the phone: Android recents key → swipe the app away. Restart: tap its icon. Stop a build: Ctrl+C in the terminal. On the PC, `flet run` stops with Ctrl+C or closing the window.

**Common errors and fixes**

| What you see | Cause | Fix |
|---|---|---|
| `flet build apk` asks to install Flutter/JDK/Android SDK, or fails with "JAVA_HOME points to a wrong Java version" | Flet 1.2 needs JDK 21; Java not set up | Accept Flet's install prompt (it installs Temurin 21); if `JAVA_HOME` is set to another JDK, remove that variable or point it to JDK 21 and reopen the terminal |
| Build stops at "Android license status unknown" or SDK manager prompt | Android SDK licences not accepted | Re-run the build and answer yes; if it keeps failing, run the suggested `sdkmanager --licenses` command it prints and accept all |
| Build fails with a long path or permission error under `build\` | Windows path length or antivirus lock | Keep the repo short (`C:\Users\<you>\Projects\rent-app`), close Explorer windows inside build, retry; add the project folder to antivirus exclusions if it keeps locking |
| Download of Gradle/Flutter/SDK is slow or times out | First-time downloads are large | Retry on a stable connection; subsequent builds reuse the cache |
| Build fails only after you added the scanner extension | Native extension build problem (risk S3) | That is a spike result: after at most 2 attempts, remove the extension from the build, keep the diagnostics trial note, and report (fallback: typed code) |
| `ModuleNotFoundError: rentcore` at build or on the phone | Local package inclusion did not work | Use the agreed fallback (prepare_mobile.py copy step) and record it; report which method worked |
| Phone refuses to install: "App not installed" or "blocked by Play Protect" | Unknown-sources restriction or old Android below min SDK | Allow install from this source; if the phone is older than Android 10 (API 29), stop and report the phone's version (D-23: lower the setting if needed) |
| App opens a white/blank screen on the phone | Startup error in Python | Report with the device model and, if adb works, `adb logcat -d | Select-String -Pattern "python|Error|Traceback"` output |
| Nepali shows as boxes or broken letters on the phone | Font not bundled correctly | Report: the build must include a Devanagari-capable font (Noto Sans Devanagari) or rely on system font coverage; record a defect |
| Secure storage card shows FAILED on the phone | SecureStorage service issue | Record the exact error text. Do not change other code; the fallback decision belongs to Agent 1 |
| `flet: command not found` | `.venv` not active | Activate `.venv` again |
| App works on the phone but `build\` shows in `git status` | build output not ignored | Ensure `build/` and `.flet/` are in `.gitignore` (prompt requires it) |

---

## H. Testing and verification checklist

**Automated (PC)**
- [ ] `python -m pytest -q` from `<repo>` passes, including `apps/mobile/tests/test_local_db.py`.
- [ ] Tests cover: schema creation, money string round trip, duplicate `client_uuid` rejected, WAL set, schema version stored.

**On the PC (`flet run` in apps/mobile)**
- [ ] Welcome screen shows Nepali first; language toggle switches all visible strings to English and back.
- [ ] Diagnostics opens; SQLite and rentcore checks show OK; rentcore shows `रु. 10,550`.
- [ ] No crash when a check fails (you can force one by temporarily pointing the data path at a file you cannot write — or trust the try/except test; do not modify committed code to test this).

**On each real phone (at least 2 phones; record model + Android version + API level per phone)**
- [ ] APK installs and opens to the welcome screen in Nepali.
- [ ] All diagnostics cards read; record each result (OK/FAILED + detail).
- [ ] Nepali sentence and all 12 month names render correctly (your eyes confirm).
- [ ] SQLite persistence: row count increases after closing and reopening the app.
- [ ] Scanner trial result: worked (decoded text shown) or "not available — manual code entry" recorded.
- [ ] App closes and reopens cleanly; phone in airplane mode shows the same screens (no network is used yet).

**Negative**
- [ ] A phone older than Android 10 (if you have one) refuses the APK: record the version; do not change min SDK without Agent 1.
- [ ] Press the scanner button and deny the camera permission once: the app must show an error state, not crash (if the scanner extension is included).
- [ ] Revoke camera permission from Android settings later and reopen diagnostics: app still starts.

**Regression**
- [ ] `python -m pytest -q` (all backend + rentcore tests) still passes.
- [ ] `python scripts/check_env.py` → ALL GOOD.
- [ ] The desktop app from Phase 6 still starts and logs in.
- [ ] `git status` clean; no build output committed; Phase 7 commit present.

---

## I. Completion gate

- [ ] All of section H are ticked or explicitly recorded as recorded-fallback; the two-phone results are pasted through Agent 1.
- [ ] Handover has all 10 sections plus: per-phone table (model, Android version, API level, install result), the six check results per phone, rentcore inclusion method, scanner outcome, APK path/size, build log tail.
- [ ] Spike S1 verdict: PASS (all six checks OK) or PASS WITH FALLBACK (state which and why). Spike S3 trial verdict recorded (scanner works / scanner dropped → manual code retained).
- [ ] Agent 1 updates ARCHITECTURE.md risk table (S1, S3) and DECISIONS.md if a fallback is chosen; PHASE_PROGRESS updated.
- [ ] No Agent 1 document edited by Agent 2; no unexpected packages; commit exists.
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. What is inside an APK, and why does a release build not need the PC to be running?
2. A phone reports "Android 12". Which API level is that, and why does it matter for our app?
3. Why does the phone use SQLite instead of connecting to MySQL?
4. Why is money stored as TEXT in the phone's SQLite tables?
5. What is a spike, and what would you do if the scanner extension broke the build twice?
6. Where will the device token be stored on the phone from Phase 8, and why not in the SQLite file?

Self-check answers:
1. The app's interface (Flutter), the embedded Python runtime, our code and packages, and a manifest (app id, permissions, minimum Android version). Everything it needs is inside; no development server is involved.
2. Android 12 is API level 31; our minimum is 29 (Android 10), so the app installs on it (31 ≥ 29).
3. MySQL runs only on the PC and listens on localhost for safety; the phone has no MySQL server and keeps its own private copy of the data it needs for offline work, syncing with the PC when possible.
4. SQLite has no exact decimal type that Python maps to `Decimal`; `REAL` is a float and can lose paisa. Storing the decimal text `"10550.00"` keeps exact values; the code parses it with `Decimal(...)`.
5. A short, time-boxed experiment to answer one risky question, with a recorded outcome and a pre-agreed fallback. After two failed scanner builds, drop the extension from the build, keep manual typed-code pairing, and record the decision — do not keep retrying or invent workarounds.
6. In the system secure storage (Android Keystore) through Flet's SecureStorage service, because the SQLite file is ordinary app data; secrets belong behind the OS keystore, and only a token hash is stored on the PC side anyway.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** per-phone results table; six check results from each phone; the exact build command used, APK path and size; the rentcore inclusion method; scanner outcome and whether the extension stays in the build; any fallbacks chosen.

**Files to preserve and pass forward:** `apps/mobile/` (main, src, tests, pyproject.toml, README), `docs/DEVELOPMENT_SETUP.md` Android section, `.gitignore` entries for build output, the installed toolchains on the PC (Flet installed Flutter/JDK 21/Android SDK — keep them; Phase 17 reuses them), `requirements.txt`.

**What Phase 8 needs from you:** a phone with the working APK; the scanner verdict (extension working or manual code only); a desktop app that can log in; the backend with `/health` and login. Phase 8 adds certificate generation, QR display on the desktop, pairing claim, device tokens, phone login, the connected-devices list, revoke and reconnect.
