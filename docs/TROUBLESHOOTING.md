# Troubleshooting

Exact errors met while setting up or running the project, with their fixes.

| Error message (exact text) | Cause | Fix | Phase |
|---|---|---|---|
| `python : The term 'python' is not recognized as the name of a cmdlet, function, script file, or operable program.` | Python is not on PATH, or the terminal was opened before installing Python. | Open a new terminal. If it still fails, repair the Python install and tick "Add python.exe to PATH". Use `py` in the meantime. | 0 |
| `.\\.venv\\Scripts\\Activate.ps1 cannot be loaded because running scripts is disabled on this system.` | PowerShell execution policy blocks activation scripts. | Run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`, open a new terminal, activate again. | 0 |
| `mysql : The term 'mysql' is not recognized as the name of a cmdlet, function, script file, or operable program.` | MySQL `bin` folder is not on PATH. | Add `C:\Program Files\MySQL\MySQL Server 8.4\bin` to PATH, or call the full path to `mysql.exe`, or use MySQL Workbench. | 0 |
| `Cannot connect to MySQL service` | The MySQL Windows service is not running. | Open PowerShell as Administrator and run `Start-Service MySQL84` (use the name shown by `Get-Service *mysql*`). | 0 |
| `Failed: DID NOT RAISE RuleViolation` in `test_month_status_negative_balance_raises` | The test used `month_status(10550, 0, 10001, False)`. `10550 - 10001 = 549`, so the balance is positive and no error is raised. | Use a paid value larger than the bill, for example `month_status(10550, 0, 10551, False)`, so the balance is negative. | 3 |
| `ValueError: invalid interpolation syntax in 'mysql+pymysql://...'` from Alembic `Config.set_main_option` | The database password contains `%` (URL-encoded), and ConfigParser treats `%` as interpolation. | Do not set `sqlalchemy.url` through `set_main_option`; pass the test URL with `DATABASE_URL_OVERRIDE` and let `env.py` read it. | 4 |
| `OperationalError: (1044, "Access denied for user 'rentapp'@'localhost' to database 'rentdb_dev_test'")` | The test URL is `DB_NAME + "_test"` (for `DB_NAME=rentdb_dev` it is `rentdb_dev_test`), but that database did not exist or `rentapp` had no rights on it. | Create the database and grant rights: `CREATE DATABASE rentdb_dev_test ...; GRANT ALL PRIVILEGES ON rentdb_dev_test.* TO 'rentapp'@'localhost';` (or set `DB_NAME` to a name ending `_test`). | 4 |
| `OperationalError: (1553, "Cannot drop index 'ix_agreements_tenant_status': needed in a foreign key constraint")` during `alembic downgrade base` | The downgrade dropped an index that MySQL still needs for a foreign key. | Let `drop_table` remove its indexes; do not call `drop_index` explicitly before dropping the table. | 4 |
| `OperationalError: (3819, "Check constraint 'ck_agreements_...' is violated.")` (instead of `IntegrityError`) | PyMySQL reports MySQL error 3819 as `OperationalError`; also the constraint name was doubled (`ck_agreements_ck_agreements_...`) because a full name was given while the naming convention adds the prefix. | Pass the bare check name (`due_day_bs_range`) in the migration; in the test expect `(IntegrityError, OperationalError)` and check the constraint name in the message. | 4 |
| `StarletteDeprecationWarning: Using 'httpx' with 'starlette.testclient' is deprecated; install 'httpx2' instead.` | FastAPI 0.168.5 with Starlette 1.11.2 shows this warning when tests use `TestClient`. | Warning only; tests still pass. Phase 5 allows `httpx` only. Switch to `httpx2` in a later phase if the dependency list allows it. | 5 |
| `403 SETUP_ALREADY_DONE` from `POST /api/v1/setup/owner` | The `users` table already has a user, for example after the first `/setup/owner` call. | Expected. Log in with the existing owner, or use `reset-password` / `change-password`. To start again on dev, restore a backup taken before setup or delete the rows in `user_sessions` and `users` (dev/test only). | 5 |
| `429 RATE_LIMITED` from `POST /api/v1/auth/login` | 5 failed logins in 60 seconds for the same username from the same address. | Wait for `params.retry_after_seconds` seconds. The counter is kept in memory, so restarting the API clears it. | 5 |
| `TypeError: TextField.__init__() got an unexpected keyword argument 'helper_text'. Did you mean 'helper_style'?` | Flet 1.2 renamed the text field parameters for helper and error text. | Use `helper=` and `error=` on `ft.TextField` (not `helper_text` / `error_text`). | 6 |
| `flet : The term 'flet' is not recognized as the name of a cmdlet, function, script file, or operable program.` | `.venv` is not active, or Flet is not installed in it. | Activate `.venv`, run `pip install -r requirements.txt`, then `flet --version`. | 6 |
| Window shows `Cannot reach the server. Start the backend, then press Retry.` | The API is not running, or the desktop does not trust its certificate. | Start the API in terminal 1 from the repository root (`python scripts/run_backend.py`), then press Retry. In development also set `RENTAPP_EXTERNAL_BACKEND=1`. The desktop trusts `backend/data/certs/cert.pem` (or the path in `RENTAPP_CERT_FILE`). | 8 |
| `RuntimeError: Cannot start the backend inside the app. In development, run the backend separately and set RENTAPP_EXTERNAL_BACKEND=1.` | The desktop app tried to start its own backend thread but could not import the backend package (for example, it was moved or started without `RENTAPP_EXTERNAL_BACKEND=1`). | In development start the backend in its own terminal and run the desktop with `$env:RENTAPP_EXTERNAL_BACKEND="1"`. The in-process start is only for the packaged app (Phase 17). | 6 |
| `pydantic_core._pydantic_core.ValidationError` when importing `app.main` | A required setting is missing from `backend/.env`. | Run the API from the repository root with `python scripts/run_backend.py` and check that `backend/.env` has `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`. | 5 |
| `Backup failed: mysqldump: Got error: 2004: Can't create TCP/IP socket (10106) when trying to connect` | A child process started with an environment dict that lacked the Windows system variables (for example `SystemRoot`). | Pass a copy of `os.environ` with only the needed override, for example `{**os.environ, "DB_NAME": drill_db}`. | 7 |

## Phase 7 build notes

- Gradle wrapper download can time out on a slow/unstable connection (java.net.ConnectException). Retry on a stable connection; the partial file in `~/.gradle/wrapper/dists` will resume.
- Flutter 3.50.4 requires Android SDK 36. If the Flet-installed SDK is older, install `platforms;android-36` and `build-tools;36.0.0` via sdkmanager with JAVA_HOME set to the JDK 21 install.
- Visual Studio / Chrome warnings from `flutter doctor` are not required for an Android APK build.

## Phase 7 build result (retry, 2026-12-28)

- Build succeeded after pre-downloading Gradle 9.5.0-all.zip via curl (Java wrapper timed out on direct download).
- APK: apps/mobile/build/apk/rent-mobile.apk (139 MB).
- Remaining flutter doctor warnings (Visual Studio, Chrome) are not required for Android APK builds.

## Phase 7 rebuild result (2026-12-29)

Rebuild after the token-storage fallback and the localized diagnostics screen (EN/NE titles and status labels).

- Command: `python scripts/prepare_mobile.py`, then `flet build apk` from `apps/mobile` with `JAVA_HOME` set to JDK 21 and `ANDROID_HOME` set to the Android SDK.
- Result: build exited with code 0, about 4 minutes.
- APK: apps/mobile/build/apk/rent-mobile.apk (145,618,111 bytes, 138.9 MiB).
- SHA-1: c500213b92269875af897a504508f8942ce38254 (`rent-mobile.apk.sha1`).
- On-phone installation and the on-phone check results are still awaiting owner confirmation.

## Phase 7 rebuild result (2026-12-29, reduced local database)

Rebuild after `local_db.py` was reduced to the `meta` and `pending_operations` tables only.

- Command: `python scripts/prepare_mobile.py`, then `flet build apk` from `apps/mobile` with `JAVA_HOME` set to JDK 21 and `ANDROID_HOME` set to the Android SDK.
- Result: build exited with code 0, about 1.5 minutes.
- APK: apps/mobile/build/apk/rent-mobile.apk (145,618,923 bytes, 138.9 MiB).
- SHA-1: 29e9129362ad91f4580f488cfce2330b01419a98 (`rent-mobile.apk.sha1`).
- On-phone installation and the on-phone check results are still awaiting owner confirmation.

## Phase 7 build result (2026-12-29, one-command build script)

First build with `scripts/build_mobile.py`.

- Command: `python scripts/build_mobile.py` from the repository root with `.venv` active.
- Result: build exited with code 0, about 1.5 minutes.
- APK: apps/mobile/build/apk/rent-mobile.apk (145,618,759 bytes, 138.9 MiB).
- SHA-1: 2498d56fe0a58207392171499f5ed4da3735f719.
- Later rebuilds replaced this file with newer APKs in the same path.

## Phase 7 rebuild result (2026-12-29, device model in App info)

Rebuild with `scripts/build_mobile.py` after the device model was added to the App info card, the Nepali font was bundled, and the app version moved to one source (`src/version.py`).

- Command: `python scripts/build_mobile.py` from the repository root with `.venv` active.
- Result: build exited with code 0, about 1.5 minutes.
- APK: apps/mobile/build/apk/rent-mobile.apk (145,971,175 bytes, 139.2 MiB).
- SHA-1: 3b144e67ee9212dd4b55e02e8de2f92de097b183.
- Checked in the APK: `assets/app.zip` holds `assets/fonts/NotoSansDevanagari-Regular.ttf`, and the compiled `src/checks.pyc` and `src/views/diagnostics_view.pyc` contain the device-model code.
- On-phone check of the device model line and the font card is awaiting owner confirmation.

## Backup drill result (2026-12-29)

First run of `scripts/backup_drill.py` from the repository root with `.venv` active.

- Command: `python scripts/backup_drill.py`.
- Target database: `rentdb_dev_test` (derived from `DB_NAME=rentdb_dev` plus `_test`). `rentdb` and `rentdb_dev` are never touched.
- Steps that passed: migrate test database, insert marker row `Drill Marker ...`, `backup_dev.py` wrote a 11,600-byte SQL file, delete the marker row, `restore_dev.py` restored the file, marker row found again.
- Result: printed `BACKUP DRILL OK`, exit code 0.
- Cleanup: the marker row was deleted and the drill backup file was removed. 0 drill rows were left in `rentdb_dev_test`.
- First attempt failed with the `mysqldump ... 2004` socket error in the table above; fixed in the script.

## CI workflow (Phase 7)

- File: `.github/workflows/ci.yml`. Runs on push to `master`, on pull requests, and by hand.
- Setup: Ubuntu, Python 3.13, MySQL 8.4 service container with database `rentdb_dev_test` and user `rentapp`, then `pip install -r requirements.txt` and `python -m pytest -q`.
- The backend tests take the test database name from `DB_NAME=rentdb_dev` plus `_test`, so the service creates `rentdb_dev_test` directly.
- First real run on GitHub (2026-12-29, run 52449877595, commit `3b07434`): the `pytest` job passed. The MySQL 8.4 service, `rentdb_dev_test`, dependency install and `python -m pytest -q` all succeeded. Run time about 1 minute. No CI failure was met.

## Release keystore build result (2026-12-29)

First APK built and signed with the fixed release keystore instead of the Android debug key.

- Keystore: `C:\Users\PREDATOR\rentapp-keys\rentapp-release.jks`, alias `rentapp`, created with JDK 21 `keytool` (RSA 2048, 10000 days).
- Keystore path and alias: in `apps/mobile/pyproject.toml` under `[tool.flet.android.signing]`. Password: from the `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` environment variable only.
- Command: `python scripts/build_mobile.py` from the repository root with `.venv` active and the password env var set.
- Result: build exited with code 0, about 1.5 minutes.
- APK: apps/mobile/build/apk/rent-mobile.apk (145,971,175 bytes, 139.2 MiB).
- SHA-1: c4e2781e02174e52dcb5aa1ac0822ad022c17f0b.
- Signer check from the build script (`apksigner verify --print-certs`): `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`. Not the debug key.
- Phones with the old debug-signed app must uninstall it once before installing this APK. On-phone result is awaiting owner confirmation.
- Later build with the pyproject signing section and env-only password: APK 145,971,487 bytes, SHA-1 07aab383495bc56ac164fab39d48ec7ac5c9a444. The script printed clear errors when the password env var or the keystore file was missing.

## Phase 7 rebuild result (2026-12-29, clean commit hash in App info)

Rebuild from the clean working tree at commit `76a3476`.

- Command: `python scripts/build_mobile.py` from the repository root with `.venv` active and `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 1.5 minutes.
- Build commit written to `build_info.py`: `76a3476` (no `-dirty` suffix). Checked inside the APK (`assets/app.zip` -> `src/build_info.pyc`).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,971,443 bytes, 139.2 MiB).
- SHA-1: e4de71afef8fc424b71846d8cce3981a9421e168.
- Signer check (`apksigner verify --print-certs`): `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- On-phone install and the device model line are awaiting owner confirmation. Phones with the old debug-signed app must uninstall it once first.

## Phase 7 rebuild result (2026-12-29, commit 7eece32 in App info)

Rebuild from the clean working tree at commit `7eece32`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 1.5 minutes.
- Build commit in `build_info.py`: `7eece32` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,971,683 bytes, 139.2 MiB).
- SHA-1: e862517181ac588b44d0b0750146dafb0a35e26e.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 7 rebuild result (2026-12-29, commit b6dec02)

Rebuild from the clean working tree at commit `b6dec02`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 1.5 minutes.
- Build commit in `build_info.py`: `b6dec02` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,847,123 bytes, 139.1 MiB).
- SHA-1: 05c2d110bededcf4e15b012a919bb15cdbaf3646.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- This build adds glass-style panels and the gradient background. It was installed on the `rentapp_test` emulator and the checks passed (see `docs/PHONE_VERIFICATION.md`).
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 9 notes (2026-12-31)

- Request bodies reject unknown fields with `422 VALIDATION_ERROR`; agreement `PATCH` cannot change rent, status, tenant, unit or creator.
- Unit labels are unique per property including archived units (the database unique constraint covers all rows). Refused with `409 UNIT_LABEL_TAKEN`.
- Starting an agreement locks the unit row. Terminating an agreement leaves the tenant Active until the tenant is archived separately.
- Agreement dates are typed as AD `YYYY-MM-DD` text fields labelled `(AD)` in the desktop app; the BS picker arrives in Phase 13.
- Desktop walk on the dev stack (test DB): created property "Ghar 1" and unit "Flat 2B" through the dialogs, saw occupancy `2/2` and `Occupied — Sita Sharma` / `Occupied — Hari Thapa`, tenant list and detail current agreement card, start agreement form with due day 5 prefilled, and agreement detail with `Rs 9,000`, charge lines and Phase 10 placeholders. One layout bug found and fixed: charge lines in the tenant agreement card were raw strings instead of `ft.Text` (showed a grey error block).

## Phase 8 rebuild result (2026-12-31, commit 1d99be2)

Rebuild from the clean working tree at commit `1d99be2`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 2 minutes (113 seconds).
- Build commit in `build_info.py`: `1d99be2` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,862,603 bytes, 139.1 MiB).
- SHA-1: c0e54ac444a47d7b17a6b0ce4d4adfe2b7a42688.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- Pairing smoke (runs in the build): both pairing flows passed (in-process HTTPS and the 8443 listener); the `rentapp_test` emulator installed the APK, opened it, stayed running and had no crash.
- This build adds the saved PC port and `paired_request`, which sends the device token only after the certificate fingerprint matches the pin (D-24).
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 8 rebuild result (2026-12-31, commit 38bd185)

Rebuild from the clean working tree at commit `38bd185`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 1.5 minutes (95 seconds).
- Build commit in `build_info.py`: `38bd185` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,862,111 bytes, 139.1 MiB).
- SHA-1: 0211fc0ccf6fe1125c16aa9aeebbbdf4d966821f.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- Pairing smoke (runs in the build): pairing flow passed over HTTPS; the `rentapp_test` emulator installed the APK, opened it, stayed running and had no crash; the emulator shut down after the check.
- This build moves the phone HTTPS calls into `pc_client.py`: the certificate fingerprint is checked before the code or the device token is sent.
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 8 rebuild result (2026-12-31, commit f77d6b7)

Rebuild from the clean working tree at commit `f77d6b7`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 1.5 minutes (90 seconds).
- Build commit in `build_info.py`: `f77d6b7` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,861,287 bytes, 139.1 MiB).
- SHA-1: 52e76ed376bf99a19c8c0df8c363b6f2500c383e.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- Pairing smoke (runs in the build): pairing flow passed over HTTPS with the app certificate; the `rentapp_test` emulator started, the APK installed, the app opened, stayed running and had no crash in logcat; the emulator shut down after the check.
- This build adds Phase 8 phone pairing over HTTPS on port 8443 with certificate fingerprint check on the phone.
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 7 rebuild result (2026-12-29, commit 609700e)

Rebuild from the clean working tree at commit `609700e`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 1.5 minutes.
- Build commit in `build_info.py`: `609700e` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,852,827 bytes, 139.1 MiB).
- SHA-1: 1d10d8df8e324765191378c325a7cc030969f718.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- This build makes the text on the glass panels readable (dark text on the light gradient) and refreshes the app icon (teal gradient background with the white house mark).
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 7 rebuild result (2026-12-29, commit 3f23572)

Rebuild from the clean working tree at commit `3f23572`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 1.5 minutes.
- Build commit in `build_info.py`: `3f23572` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,845,775 bytes, 139.1 MiB).
- SHA-1: 43307ca6f9e987e05dc05111473cdca4a533d45a.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- This build saves the chosen language in `settings.json` and loads it at startup. It was installed on the `rentapp_test` emulator: after switching to English and a full close and reopen, the app opened in English.
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 7 rebuild result (2026-12-29, commit 0f89393)

Rebuild from the clean working tree at commit `0f89393`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 3.5 minutes (icons and splash regenerated).
- Build commit in `build_info.py`: `0f89393` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,844,783 bytes, 139.1 MiB).
- SHA-1: 0e9b9d863695cbfe2c04e240f841f4da54166802.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- This build renames the app to GharBhada, adds the house logo, splash, boot screen and skeleton view. It was installed on the `rentapp_test` emulator and the checks passed (see `docs/PHONE_VERIFICATION.md`).
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 7 rebuild result (2026-12-29, commit 3d300f7)

Rebuild from the clean working tree at commit `3d300f7`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 1.5 minutes.
- Build commit in `build_info.py`: `3d300f7` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,968,423 bytes, 139.2 MiB).
- SHA-1: cf5c7accf20c2ab1f8596513e312ab7a5b19763f.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- This build adds the `ft.SafeArea` fix for the Android 16 status bar overlap. It was installed on the `rentapp_test` emulator and the checks passed (see `docs/PHONE_VERIFICATION.md`).
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 7 rebuild result (2026-12-29, commit e810687)

Rebuild from the clean working tree at commit `e810687`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 1.5 minutes.
- Build commit in `build_info.py`: `e810687` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,968,347 bytes, 139.2 MiB).
- SHA-1: b8416398ef95362357bbb83b8a2287b3a1b62b9e.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- Checked in the APK: `android:allowBackup=false` in the manifest.
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 7 rebuild result (2026-12-29, commit 1138730)

Rebuild from the clean working tree at commit `1138730`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 1.5 minutes.
- Build commit in `build_info.py`: `1138730` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,968,335 bytes, 139.2 MiB).
- SHA-1: 14514cab1e589a9a0f0f956dbafe24d57aa2d57d.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 7 rebuild result (2026-12-29, commit 3b4c24d)

Rebuild from the clean working tree at commit `3b4c24d`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 1.5 minutes.
- Build commit in `build_info.py`: `3b4c24d` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,968,327 bytes, 139.2 MiB).
- SHA-1: 2cd0f0a69d8251ea262a9c403190d1e4fd48040e.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 7 rebuild result (2026-12-29, commit fd1cd52)

Rebuild from the clean working tree at commit `fd1cd52`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 1.5 minutes.
- Build commit in `build_info.py`: `fd1cd52` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,968,307 bytes, 139.2 MiB).
- SHA-1: 0a480774024cf13eb14744c78a4f7876cb33b751.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 7 rebuild result (2026-12-29, commit 641f86f, allowBackup off)

Rebuild from the clean working tree at commit `641f86f`.

- Command: `python scripts/build_mobile.py` with `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD` set.
- Result: build exited with code 0, about 1.5 minutes.
- Build commit in `build_info.py`: `641f86f` (no `-dirty` suffix).
- APK: apps/mobile/build/apk/rent-mobile.apk (145,968,343 bytes, 139.2 MiB).
- SHA-1: d574e7c38758093e8d499bfb8d5349f9cd031702.
- Signer check: `CN=RentApp, O=RentApp, C=NP`, certificate SHA-256 `c1e1b9107f68174bdb112cf8a680a71c145e414722819469b5db7a5ff5301d62`.
- Checked in the APK: `android:allowBackup=false` in the manifest; no `tests/` files in `assets/app.zip`; font assets included.
- On-phone install and the App info device line are awaiting owner confirmation.

## Phase 9 desktop walk result (2026-12-31)

Walked on the dev stack (backend on https://127.0.0.1:8443, desktop in web mode), user `ram`.

- Terminate agreement: opened agreement 1, used the terminate dialog with end date 2025-12-31; API returned status `terminated`, end date saved. Pass.
- Archive refusals: property 1 refused with `PROPERTY_HAS_ACTIVE_AGREEMENT`; unit 1 refused with `UNIT_HAS_ACTIVE_AGREEMENT`; tenant 1 refused with `TENANT_HAS_ACTIVE_AGREEMENT`. Pass.
- Tenant search box: `q=Sita` returned 1 row, `q=Hari` returned 1 row, `q=zzz` returned 0 rows. Pass.
- Include-archived toggle: properties list returned 1 row with `include_archived=false`. Pass.
- No failures found in these checks.
