# Development Setup

How to prepare a Windows PC to work on RentApp. Do the steps in order. Run the environment check at the end.

## 1. What to install

| Tool | Version | Notes |
|---|---|---|
| Python | 3.13.x | On the first installer screen, tick "Add python.exe to PATH". |
| VS Code + Python extension | latest stable | Extension publisher: Microsoft. |
| Git for Windows | latest stable | Default options. Set your name and email once. |
| MySQL Server | 8.4 LTS | "Use Strong Password Encryption". Run as a Windows service. |

Set your Git name and email once in PowerShell:

```powershell
git config --global user.name "<Your Name>"
git config --global user.email "<you@example.com>"
```

## 2. Create and activate the virtual environment (Windows PowerShell)

Open PowerShell in the repository folder:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python --version
pip --version
```

A good result shows `(.venv)` at the start of the prompt and prints Python 3.13.x.

Note: on this machine, the `python` command on PATH is the Microsoft Store stub and does not run Python. Create new virtual environments with `py -3.13 -m venv .venv`. Inside an active `.venv`, `python` works as normal.

If activation fails with "running scripts is disabled on this system", run this once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Close the terminal, open a new one, and activate again. This setting allows locally written scripts to run.

## 3. Open the folder in VS Code

1. VS Code → File → Open Folder → the repository folder.
2. Ctrl+Shift+P → "Python: Select Interpreter" → choose `.venv\Scripts\python.exe`.
3. Open the terminal (Ctrl+`). It opens in the repository folder. If the prompt does not start with `(.venv)`, run `.\.venv\Scripts\Activate.ps1`.

## 4. Run the environment check

From the repository root with `.venv` active:

```powershell
python scripts/check_env.py
$LASTEXITCODE
```

Success: each line is OK, the last line says `Result: ALL GOOD`, and the exit code is `0`. Exit code `1` means something is missing; read the lines above the result.

## 5. Tool versions found on this machine

Recorded on 28 December 2026:

| Tool | Found |
|---|---|
| VS Code | 1.151.1 (user install) with Python extension ms-python.python 2026.14.0 |
| Python (system) | 3.14.7 |
| Python (project, `py -3.13`) | 3.13.17 |
| Git | git version 2.56.0.windows.2 |
| MySQL client | mysql 8.4.9 on PATH (user PATH updated; open a new terminal to see it) |
| MySQL service | MySQL84 running, start type Automatic |
| `.venv` | created with Python 3.13.17 |

Update this table after installing the missing tools and running the check again.

## 5a. Shared package and tests

Install the pinned packages and the shared `rentcore` package in editable mode (edits to `packages/rentcore` take effect at once):

```powershell
pip install -r requirements.txt
```

Run all tests from the repository root with `.venv` active:

```powershell
python -m pytest -q
```

Installed versions: pytest 9.2.0; rentcore 0.1.0 (editable install from `./packages/rentcore`); nepali-datetime 1.0.8.5 (pure Python, used only by `rentcore/bs_calendar.py`).

## 5b. Database (MySQL) and migrations

Log in to MySQL as root (`mysql -u root -p`) and create the dev and test databases and the app user (replace the password with your own; the same password goes into `backend/.env`):

```sql
CREATE DATABASE rentdb_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE DATABASE rentdb_test CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER 'rentapp'@'localhost' IDENTIFIED BY '<rentapp password>';
GRANT ALL PRIVILEGES ON rentdb_dev.* TO 'rentapp'@'localhost';
GRANT ALL PRIVILEGES ON rentdb_test.* TO 'rentapp'@'localhost';
FLUSH PRIVILEGES;
```

Connection settings live in `backend/.env` (git-ignored; create it by hand from the Phase 4 setup notes). Keys: `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME=rentdb_dev`, `API_PORT` (default 8443), `MYSQL_BIN_DIR`. `API_HOST` is still in `backend/app/config.py` but the dev launcher does not use it: it binds all network addresses unless you add `--local`. Never commit this file or paste it into a chat.

Commands from the repository root with `.venv` active:

```powershell
cd backend
python -m alembic upgrade head    # apply migrations to rentdb_dev
python -m alembic current         # show current revision
python -m alembic history         # list revisions
python -m alembic downgrade base  # undo all migrations (dev only)
cd ..
python scripts/seed_dev.py        # insert fake demo data (idempotent; rentdb_dev only)
python scripts/backup_dev.py      # backup to backups/dev/rentdb_dev_YYYYMMDD_HHMMSS.sql
python scripts/restore_dev.py backups\dev\<file>.sql
```

Migration `0003_dues_readings_discounts` adds `meter_readings`, `rent_dues` and
`discounts`. Take a backup with `python scripts/backup_dev.py` before you run it.
The BS calendar facade is `packages/rentcore/rentcore/bs_calendar.py`. It supports
BS 2070–2100 and is the only file that imports `nepali-datetime`.

For repeatable demos and tests, set `RENTAPP_FAKE_TODAY` to an ISO AD date:

```powershell
$env:RENTAPP_FAKE_TODAY = "2025-12-14"
```

This fixes "today" for due generation, overdue days and status checks. Clear the
variable for normal use. Do not set it in production.

Backup and restore only work on database names ending in `_dev` or `_test`; `backups/` is git-ignored. Tests use `DB_NAME + "_test"` (for `rentdb_dev` that is `rentdb_dev_test`) and refuse any database name that does not end in `_test`.

Pinned versions added in Phase 4: sqlalchemy 2.1.10, alembic 1.20.1, pymysql 1.2.4, cryptography 51.0.1, pydantic-settings 2.16.4.

## 5c. API server (HTTPS on 8443)

Start the API from the repository root with `.venv` active:

```powershell
python scripts/run_backend.py
```

The API listens on `https://127.0.0.1:8443` with the app certificate. The port comes from
`API_PORT` in `backend/.env` (default 8443 in `backend/app/config.py`). The first run
creates `backend/data/certs/cert.pem` and `key.pem` (git-ignored) and prints the
certificate fingerprint. Open <https://127.0.0.1:8443/docs> in a browser.
The server binds all network addresses, so phones on the same Wi-Fi can connect on the
same port. Add `--local` to accept this PC only. Press `Ctrl+C` in the terminal to stop
the server.

Quick check from a second terminal:

```powershell
curl.exe --cacert backend/data/certs/cert.pem https://127.0.0.1:8443/api/v1/health
```

Expect `status: ok` and `schema_version: 0002_devices_pairing` (the current Alembic revision; check it with `python -m alembic current` from `backend/`). Take a backup with
`python scripts/backup_dev.py` before first-run setup or data changes. Endpoints,
error codes and the Swagger walkthrough are in `docs/API_DOCUMENTATION.md`.

Pinned versions added in Phase 5: fastapi 0.168.5, uvicorn 0.39.0, httpx 0.29.0.

## 5d. Desktop app (Flet) in development

Two terminals stay open, both with `.venv` active. Terminal 1 runs the API;
terminal 2 runs the desktop app and talks to that API.

Terminal 1, from the repository root:

```powershell
python scripts/run_backend.py
```

The desktop app connects to `https://127.0.0.1:8443` and trusts
`backend/data/certs/cert.pem` (override with `RENTAPP_CERT_FILE`). The server accepts
phone connections on the same Wi-Fi by default; use `python scripts/run_backend.py
--local` for this PC only. If you change `API_PORT` in `backend/.env`, also set
`$env:RENTAPP_API_URL="https://127.0.0.1:<port>"` for the desktop.

Terminal 2, from `apps/desktop/` (PowerShell):

```powershell
$env:RENTAPP_EXTERNAL_BACKEND="1"
flet run
```

The environment variable tells the desktop app not to start its own backend
thread. It lasts only for that terminal window; set it again in a new window.
`python main.py` works with the same variable. Start order: backend first, then
desktop. If the backend is not running, the window shows a Retry screen; start
the backend and press Retry. The first `flet run` downloads the Flet desktop
client once. Close the window or press `Ctrl+C` in terminal 2 to stop the
desktop app; press `Ctrl+C` in terminal 1 to stop the API.

Settings are stored in the `app_settings` table and served by
`GET/PUT /api/v1/settings`; the desktop Settings screen edits them. Endpoints and
error codes are in `docs/API_DOCUMENTATION.md`.

### Phone pairing in development (HTTPS only)

The PC and the phone use one HTTPS path: TCP port 8443 with the app certificate
`backend/data/certs/cert.pem`. There is no plain HTTP path.

1. Start the API: `python scripts/run_backend.py` (it binds the Wi-Fi address by
   default and prints the certificate fingerprint).
2. Start the desktop app, log in, open Devices, and press Connect phone. The dialog shows
   the 6-digit code, the PC address (`<LAN IP>:8443`), the certificate fingerprint and the
   countdown.
3. On the phone, open GharBhada, press Pair with PC, and type the PC address, port 8443
   and the 6-digit code.
4. Press Pair. On the first pairing with this PC, the phone shows the certificate
   fingerprint. Check that it matches the fingerprint in the desktop dialog, then press
   "They match - pair".
5. The phone sends the code and keeps the device token over HTTPS. It saves the
   fingerprint and rejects a different PC certificate on later calls. If the PC
   certificate changed (for example after `backend/data/certs/` was deleted), the phone
   blocks pairing and offers "Forget saved certificate".

If the phone shows "Cannot reach the PC": check that the API was not started with
`--local`, that the phone is on the same Wi-Fi, and the Windows Firewall rule for TCP
8443.

Pinned version added in Phase 6: flet 1.2.2 (used by the desktop and mobile apps).

## 6. Environments and secrets

The project uses three environments:

| Name | Database | Use |
|---|---|---|
| Development (dev) | `rentdb_dev` | Build and learn. Fake data only. |
| Testing (test) | `rentdb_test` | Automated tests only. |
| Production (prod) | `rentdb` | Real tenants and real money. Never used for experiments. |

Database names and other settings live in `.env`. Secrets live only in `.env`, which is git-ignored and must never be committed. Never put a password in a documented file inside the project.

## Android build and install (Phase 7)

Prerequisites: phones with Android 10+ (API 29+), USB cable, ~10 GB free disk, internet for first build. JDK 21 is required (Flet installs Temurin 21 if needed).

1. Check env: `python scripts/check_env.py`; `python -m pytest -q` (all pass).
2. `flet --version` should print 1.2.x.
3. Stage shared code: `python scripts/prepare_mobile.py`.
4. Build: `python scripts/build_mobile.py` (see below). First run downloads Flutter, JDK 21, Android SDK (~15-30 min). Output: `apps/mobile/build/apk/rent-mobile.apk`, signed with the release keystore. A plain `flet build apk` in `apps/mobile/` makes an APK without the release signing step; do not use it for phones.
6. Open app -> "Run device checks"; record the six cards.

One-command build (from the repository root with `.venv` active):

```
python scripts/build_mobile.py
```

This runs `prepare_mobile.py`, sets `JAVA_HOME` (JDK 21) and `ANDROID_HOME` (Android SDK) when they are not set, runs `flet build apk`, and prints the APK path, size and SHA-1. Default paths: `~/java/21.0.13.1+2` and `~/Android/sdk`. Set the environment variables to use other paths. Output: `apps/mobile/build/apk/rent-mobile.apk`.

min SDK is 29 (Android 10). Lower only for an older real phone (decision D-23).

Android backup is off: `apps/mobile/pyproject.toml` sets `allowBackup = false` under `[tool.flet.android.manifest_application]`. Flet writes `android:allowBackup="false"` into the app manifest (D-14 token-storage fallback). This stops Android cloud backups from copying the app-private token file off the phone. On Android 12 and newer, phone-to-phone transfer is controlled by the system separately; the file stays app-private and is readable only by the app. To verify a built APK: run `aapt dump xmltree apps/mobile/build/apk/rent-mobile.apk AndroidManifest.xml` (Android build-tools) and look for `android:allowBackup=false`.

### APK signing key (fixed release keystore)

Since the Phase 8 preparation, `scripts/build_mobile.py` signs the APK with a fixed release keystore, not the Android debug key. The same key must be used for every future APK so phones can update in place and keep pairing data and local data.

- Keystore file: `%USERPROFILE%\rentapp-keys\rentapp-release.jks` (on this PC: `C:\Users\PREDATOR\rentapp-keys\rentapp-release.jks`).
- Key alias: `rentapp`. Key: RSA 2048, valid until 2054.
- Keystore path and alias are in `apps/mobile/pyproject.toml` under `[tool.flet.android.signing]` (`key_store`, `key_alias`). They are not secrets.
- Password: only from the environment variable `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD`. Flet uses it for the key password too. Use `FLET_ANDROID_SIGNING_KEY_PASSWORD` only if the key password differs. Passwords never go in `pyproject.toml`, the repo, or docs.
- Local note file (optional, outside the repo): `%USERPROFILE%\rentapp-keys\release-keystore.properties` holds the keystore path and password for your own use. Its access is limited to your Windows user. The build script does not read it. Never commit it, copy it into the repo, or paste its contents into chat.
- Certificate SHA-256: `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- Signer name: `CN=RentApp, O=RentApp, C=NP`.

How `scripts/build_mobile.py` uses the key:

1. It reads `key_store` and `key_alias` from `apps/mobile/pyproject.toml` (or `FLET_ANDROID_SIGNING_KEY_STORE` / `FLET_ANDROID_SIGNING_KEY_ALIAS` if set) and sets the Flet `FLET_ANDROID_SIGNING_*` variables.
2. It requires `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` in the environment. If the password or the keystore file is missing, it stops with a clear message before the build starts.
3. After the build, the script runs `apksigner verify --print-certs` and prints the signer. It stops with an error if the APK is signed with the debug key.

Set the password in your shell before the build (Git Bash, reading your local note file; nothing is printed):

```
export FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD="$(grep '^STORE_PASSWORD=' "$HOME/rentapp-keys/release-keystore.properties" | cut -d= -f2-)"
python scripts/build_mobile.py
```

PowerShell example: `$env:FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD = "<password>"`, then `python scripts/build_mobile.py`.

Verify an APK by hand (from `C:\Users\PREDATOR\Android\sdk\build-tools\36.0.0\` with `JAVA_HOME` set to JDK 21):

```
apksigner verify --print-certs apps/mobile/build/apk/rent-mobile.apk
```

The certificate SHA-256 must equal the value above.

First install on a phone with the old debug-signed app:

1. Uninstall the old "Rent" app. Android refuses the new APK over the old one because the signing key changed. The old app holds only diagnostic rows, so nothing important is lost. Since 2026-12-29 the app is named "GharBhada" on the phone (same package ID). It updates in place over the phase 7 release-signed app.
2. Install the new APK.
3. Pair the phone in Phase 8.

Keystore creation (only if you must recreate it on a new PC; use a new strong password, never reuse the old one in a document):

```
keytool -genkeypair -keystore %USERPROFILE%\rentapp-keys\rentapp-release.jks -alias rentapp -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=RentApp, O=RentApp, C=NP"
```

Backup step (outside the repository):

1. Keep the folder `%USERPROFILE%\rentapp-keys\` outside the repo.
2. Copy both `rentapp-release.jks` and `release-keystore.properties` to a USB drive and to a private cloud folder that only you can open.
3. Do not commit them or place them in the project folder.
4. Record the backup date and folder in `docs/APK_UPDATE_LOG.md` (not the passwords).

If the keystore is lost, no phone can take an in-place update. Each phone must uninstall the app, install it again, and pair again.

The old Android debug key (`%USERPROFILE%\.android\debug.keystore`, alias `androiddebugkey`) is no longer used for phone APKs.

## Firewall rule for phone pairing (Phase 8)

A phone on the same Wi-Fi reaches the PC server on TCP port 8443. Windows Firewall blocks this by default. `scripts/setup_firewall.ps1` adds one inbound rule named "RentApp Desktop" for TCP 8443 on the **Private** network only.

Run it once on each PC, in a PowerShell window opened as Administrator:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\setup_firewall.ps1
```

It is safe to run again: if the rule already exists, the script enables it and says so. The script prints a clear message and exits with code 1 when it is not started as Administrator.

Check the rule:

```powershell
Get-NetFirewallRule -DisplayName "RentApp Desktop"
```

Remove the rule again (Administrator PowerShell):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\setup_firewall.ps1 -Remove
```

If the rule is not there, the remove command says so and exits with code 0.

The rule is recorded as D-43. The server only runs while the app runs and requires pairing or login, so opening 8443 is safe. An older manual rule named "RentApp PC Server (8443)" (from the netsh command in earlier notes) can be removed with `netsh advfirewall firewall delete rule name="RentApp PC Server (8443)"` once the script rule is in place.

## Dev helper scripts

Run all scripts from the repository root with `.venv` active.

| Script | Command | What it does |
|---|---|---|
| `scripts/build_mobile.py` | `python scripts/build_mobile.py` | Builds the APK in one command and prints its path, size and SHA-1. Runs `pairing_smoke.py` at the end; a failure stops the build. |
| `scripts/pairing_smoke.py` | `python scripts/pairing_smoke.py` | Pairing smoke test (D-44). Runs the pairing flow against the test database twice: first on an in-process HTTPS server, then through the real dev launcher `scripts/run_backend.py` on HTTPS port 8443 with the app certificate (claim through the LAN address; fails if port 8443 is in use). Then it uses the `rentapp_test` emulator (or a connected adb device) to install the APK, open it and check that it does not crash. A failure stops the APK build. |
| `scripts/setup_firewall.ps1` | `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\setup_firewall.ps1` | Adds the inbound firewall rule "RentApp Desktop" for TCP 8443 on the Private network (run as Administrator). Add `-Remove` to delete the rule. |
| `scripts/reset_dev.py` | `python scripts/reset_dev.py` | Clears `pairing_codes`, `user_sessions` and `devices` in a `_dev` or `_test` database for Phase 8 tests. Keeps users, settings, master data and the TLS certificate. Refuses other databases. Restart the backend after a reset. |
| `scripts/backup_drill.py` | `python scripts/backup_drill.py` | Proves backup and restore work. It uses the test database (`rentdb_dev_test`), inserts a marker row, backs up, deletes the row, restores, checks the row is back, then cleans up. Prints `BACKUP DRILL OK`. |
| `scripts/backup_dev.py` | `python scripts/backup_dev.py` | Saves a SQL file of the dev or test database into `backups/dev/`. |
| `scripts/restore_dev.py` | `python scripts/restore_dev.py <file.sql>` | Restores a backup file into a `_dev` or `_test` database. |

## Continuous integration (GitHub Actions)

`.github/workflows/ci.yml` runs the full test suite on GitHub when you push to `master`, open or update a pull request, or start it by hand.

- It uses Ubuntu and Python 3.13.
- It starts a MySQL 8.4 service container with database `rentdb_dev_test` and user `rentapp` (password is a test-only value in the workflow file).
- It installs `requirements.txt` and runs `python -m pytest -q` (rentcore, backend and mobile tests).
- The workflow was added in Phase 7. First run on GitHub (2026-12-29, commit `3b07434`) passed.
- Remote: `origin` is `https://github.com/iRabiN19/RentManagement.git` (public). Local branch: `master`.
