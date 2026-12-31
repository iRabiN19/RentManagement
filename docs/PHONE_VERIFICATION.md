# Phone Verification Sheet (Phase 7)

Use this sheet to record the on-phone check results for the Android APK.
Status: **owner checked 2 phones, no issues reported** (2026-12-29: Xiaomi 14T Android 16 and Xiaomi 15 Ultra Android 17). The owner gave summary results only; the exact card text was not captured. Rows marked "not captured" can be filled later if needed. Agent 1 can now review the sheet for the phase gate.

## APK under test

Build the APK from the repository root:
```
.venv/Scripts/python.exe scripts/build_mobile.py
```

Fill this table from the script output:

| Item | Value |
|---|---|
| Build date | 2026-12-29 |
| APK path | `apps/mobile/build/apk/rent-mobile.apk` |
| Size (bytes / MiB) | 145,847,123 bytes (139.1 MiB) |
| SHA-1 | `05c2d110bededcf4e15b012a919bb15cdbaf3646` |
| Build commit (App info card) | `b6dec02` |
| Signing key | Fixed release keystore (`CN=RentApp`) |

Note: this APK is built from clean commit `b6dec02`. The app is named **GharBhada / घरभाडा** (same package ID `np.rentapp.rent_mobile`). It adds the house logo, splash and boot screen, skeleton loading screen, the SafeArea fix, saved language, and glass-style panels on a soft teal/cream gradient. The emulator pre-check was run on earlier builds and again on `b6dec02` (SHA-1 `05c2d110…`); the `b6dec02` run is the current result in the table.

## Steps on each phone

1. If the phone has an older "Rent" app from Phase 7 (signed with the debug key), uninstall it first. Settings -> Apps -> Rent -> Uninstall. The new APK cannot install over it because the signing key changed. The old app holds only diagnostic rows. The release-signed app from Phase 7 is named "GharBhada" and updates in place.
2. Copy the APK to the phone, or run `adb install apps/mobile/build/apk/rent-mobile.apk`.
3. Open the file and install it. Allow install from this source if Android asks.
4. Open the app "GharBhada". The splash screen shows the house logo on a cream background. The welcome screen must show in Nepali (घरभाडा).
5. Tap "Language" and check that the text changes to English. Tap again for Nepali.
6. Tap "Run device checks", then "Run checks".
7. Read all six cards and write the result in the tables below.
8. Close the app fully (recent apps, swipe away), reopen it, and run the checks again.
   Write the SQLite "diag rows" number before and after.
9. Turn on airplane mode and open the app again. The screens must still open.
10. If you have a phone older than Android 10, try it and record the error. Do not change min SDK.

## Required emulator check

This check is required before any phase or feature is called complete (see `docs/HANDOVER_PROTOCOL.md` rule 9). It does not replace the 2 real phones in Phase 7. Record the result in the table at the end of this section.

`scripts/pairing_smoke.py` runs this check on every APK build. When no adb device is connected it starts the `rentapp_test` emulator itself, installs the APK, opens the app, checks for crashes, and shuts the emulator down. A failed check fails the build (`scripts/build_mobile.py`).

Setup on this PC (done on 2026-12-29; the emulator and AVD `rentapp_test` are installed):

1. Install Android Studio, or run `sdkmanager "emulator" "system-images;android-36;google_apis;x86_64"` with `JAVA_HOME` set to JDK 21 and `ANDROID_HOME` set to `C:\Users\PREDATOR\Android\sdk`. Free disk needed: about 10 GB. Windows needs hardware virtualization on.
2. Open Android Studio -> Device Manager -> Create Device. Pick a Pixel phone and an Android 10 (API 29) or newer image. Finish.
3. Start the emulator from Device Manager, or run `emulator -avd <name>`.

On this PC: Android Studio 2026.2.3.7 is installed. The emulator and `system-images;android-36;google_apis;x86_64` are installed with `sdkmanager`. The AVD `rentapp_test` (Pixel 6, Android 16, API 36) is made with `avdmanager`.

Run the pre-check:

1. Install the APK: `C:\Users\PREDATOR\Android\sdk\platform-tools\adb.exe install -r apps/mobile/build/apk/rent-mobile.apk` (or drag the APK file onto the emulator window).
2. Open "GharBhada". Check the splash and skeleton loading screen, then Nepali and the language switch.
3. Tap "Run device checks", then "Run checks". Read the six cards.
4. Close the app fully, reopen it, and check that the SQLite diag rows went up by one.
5. Tap the emulator's airplane mode button and open the app again. The screens must still open.

What the emulator cannot prove: the Nepali font result (the emulator has its own system fonts), real phone storage behaviour, and the S1/S3 sign-off. The phase gate still needs the 2 real phones.

| Emulator check | Result |
|---|---|
| Date and AVD name | 2026-12-29, `rentapp_test` (Pixel 6, Android 16, API 36, headless, software GPU) |
| Install result | `adb install -r` -> Success (latest APK, `b6dec02`, SHA-1 `05c2d110…`) |
| App info detail (`device=... commit=...`) | OK. `device=Google sdk_gphone64_x86_64 Android 16 (API 36)`, `platform=android python=3.14.11 app=0.1.0 commit=b6dec02`, `data=/data/user/0/np.rentapp.rent_mobile/files/rentapp` |
| SQLite rows before / after reopen | 1 before, 2 after full close and reopen (OK, on `641f86f`); `3d300f7` run shows `diag rows: 2` on the second run |
| Token storage (fallback) | OK. `app-private file (fallback: SecureStorage missing) · RISK: not protected by OS keystore` |
| rentcore | OK. `ne=रु. 10,550 en=Rs 10,550` |
| QR scanner | INFO (not a failure). `Scanner not available in this build - manual code entry will be used (D-14).` |
| Nepali font (look only; not the sign-off) | INFO. Nepali sentence and 12 month names show with no boxes on the emulator screen; this is not the font sign-off |
| Opens in airplane mode | Yes. Airplane mode icon on; app opens to the welcome screen and the checks screen runs again |

Emulator notes:
- Welcome screen starts in Nepali on first run. The language switch changes all text to English and saves the choice to `settings.json` in the app data folder. Retested on `rentapp_test` with the `3f23572` build (SHA-1 `43307ca6…`): after switching to English and a full close and reopen, the app opened in English (title "GharBhada", English checks cards, App info `commit=3f23572`). A saved value that is not `ne` or `en` falls back to Nepali.
- The owner's two phones (Xiaomi 14T Android 16 and Xiaomi 15 Ultra Android 17) passed on builds before `3f23572`; the language and glass changes are checked on the emulator only so far.
- Glass-style panels (2026-12-29, commit `b6dec02`, APK SHA-1 `05c2d110…`), checked on `rentapp_test`: the screens sit on a full-width soft teal/cream gradient; the welcome status and language toggle are frosted white rounded panels with a thin white border and soft shadow; the switch is teal when on; the diagnostics cards use the same frosted panels; the language switch still changes Nepali and English (the saved English opened on start in this run, then the switch changed it to Nepali).
- Status bar overlap on Android 16 (API 36), found on 2026-12-29 with the `641f86f` build: the clock covered the "Rent" and "Device checks" titles, and the status icons covered the "Back" button.
- Fix (2026-12-29, commit `3d300f7`, APK SHA-1 `cf5c7acc…`): both views are wrapped in `ft.SafeArea`. Retested on `rentapp_test`: the titles sit below the status bar and the "Back" button is fully visible and returns to the welcome screen. The fix is checked on the emulator only; check it on the real phones.
- Rename and loading screens (2026-12-29, commit `0f89393`, APK SHA-1 `0e9b9d86…`), checked on `rentapp_test`: the app label on the launcher is "GharBhada" with the teal house icon; the splash shows the house logo with घ on a cream background; the boot screen shows a teal spinner and "Starting GharBhada..."; the in-app skeleton (grey placeholder blocks) shows before the welcome screen; the welcome title is घरभाडा in Nepali and GharBhada in English; "Run checks" shows all six cards with App info `commit=0f89393`.
- The emulator ran without a window, so Wi-Fi was off; airplane mode was set with `adb shell cmd connectivity airplane-mode enable`.
- HTTPS pairing check (2026-12-31, release build at commit `1d99be2`, SHA-1 `c0e54ac4…`): app data cleared on `rentapp_test`; backend on `scripts/run_backend.py` (test DB); PC address `192.168.1.69`, port 8443, 6-digit code typed into the pairing screen. The screen showed fingerprint `6234 548A … 7373`, equal to the desktop dialog. The backend log had 0 claims before the confirm tap, then one `POST /api/v1/pairing/claim` 201 from `192.168.1.69`, and the phone appeared in the device list. This build also saves the paired port and adds `paired_request` (not yet used by a phone screen; covered by unit tests).
- HTTPS pairing check (2026-12-31, build SHA-1 `02c76703…`, commit `0317782-dirty`): backend on `scripts/run_backend.py` (test DB; it binds all addresses by default), phone on `rentapp_test`. The Pair with PC screen showed the new text (HTTPS, port 8443) and port 8443. With PC address `192.168.1.69` and a 6-digit code, the phone showed the certificate fingerprint `6234 548A … 7373`, which matched the desktop dialog and the server. Tapping "They match - pair" sent the claim over HTTPS from `192.168.1.69` for the first time (201 Created in the backend log); the backend device list showed the phone and the app returned to the welcome screen with "Paired successfully". The saved-certificate mismatch path was not checked on the emulator; it is covered by the mobile unit tests.

## Results per phone

Fill one copy of this section for each phone (at least 2 phones).

### Phone 1

Owner report, 2026-12-29: checked on the phone, no issues identified. The owner gave the summary only, not the card text.

| Item | Value |
|---|---|
| Owner / label | Owner's phone (Phone 1) |
| Model | Xiaomi 14T |
| Android version | 16 |
| API level (Android 12 = 31) | 36 (not reported; matches Android 16) |
| Install result | Installed, no issues (owner report) |
| Language toggle (EN/NE) | Works (owner report, no issues) |

| Card | Status (OK / FAILED / INFO) | Detail text |
|---|---|---|
| App info (shows device model) | OK (owner report) | Not captured; owner reported no issues |
| SQLite | OK (owner report) | Not captured; owner reported no issues |
| Token storage (fallback) | OK (owner report) | Not captured; owner reported no issues |
| Shared code (rentcore) | OK (owner report) | Not captured; owner reported no issues |
| QR scanner | INFO (owner report) | Not captured; owner reported no issues |
| Nepali font | INFO (owner report) | No boxes (owner report, no issues) |

| Check | Result |
|---|---|
| Nepali sentence and 12 month names show with no boxes | Yes (owner report) |
| SQLite diag rows before reopening | Not captured |
| SQLite diag rows after reopening | Not captured |
| App opens in airplane mode | No issues (owner report) |

### Phone 2

Owner report, 2026-12-29: checked on the phone, no issues identified. The owner gave the summary only, not the card text.

| Item | Value |
|---|---|
| Owner / label | Owner's phone (Phone 2) |
| Model | Xiaomi 15 Ultra |
| Android version | 17 |
| API level (Android 12 = 31) | 37 (not reported; matches Android 17) |
| Install result | Installed, no issues (owner report) |
| Language toggle (EN/NE) | Works (owner report, no issues) |

| Card | Status (OK / FAILED / INFO) | Detail text |
|---|---|---|
| App info (shows device model) | OK (owner report) | Not captured; owner reported no issues |
| SQLite | OK (owner report) | Not captured; owner reported no issues |
| Token storage (fallback) | OK (owner report) | Not captured; owner reported no issues |
| Shared code (rentcore) | OK (owner report) | Not captured; owner reported no issues |
| QR scanner | INFO (owner report) | Not captured; owner reported no issues |
| Nepali font | INFO (owner report) | No boxes (owner report, no issues) |

| Check | Result |
|---|---|
| Nepali sentence and 12 month names show with no boxes | Yes (owner report) |
| SQLite diag rows before reopening | Not captured |
| SQLite diag rows after reopening | Not captured |
| App opens in airplane mode | No issues (owner report) |

### Phone 3 (optional)

Use a copy of the Phone 2 section.

## Expected results

- App info: OK. The detail line starts with `device=` and shows the model and Android version.
- SQLite: OK. The diag rows number goes up by one after closing and reopening.
- Token storage (fallback): OK. The detail line notes the OS keystore risk.
- Shared code (rentcore): OK, with `ne=रु. 10,550`.
- QR scanner: INFO. The build has no scanner, so manual code entry will be used (D-14). This is not a failure.
- Nepali font: INFO. You confirm by eye that there are no boxes.

## What to send back

For each phone:
- Model, Android version, and API level.
- Install result, or the exact error text.
- For each of the six cards: title, status, and detail text.
- Font result: boxes or no boxes.
- SQLite diag rows before and after reopening.
- Language toggle and airplane mode result.

## Sign-off

| Item | Result | Date | Confirmed by |
|---|---|---|---|
| S1: SQLite, token storage, Nepali font, rentcore in APK | Pass, no issues (summary report; card text not captured) | 2026-12-29 | Owner (2 phones) |
| S3 first trial: scanner unavailable, manual code fallback | Pass, no issues (summary report; card text not captured) | 2026-12-29 | Owner (2 phones) |
