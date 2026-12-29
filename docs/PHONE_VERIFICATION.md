# Phone Verification Sheet (Phase 7)

Use this sheet to record the on-phone check results for the Android APK.
Status: **awaiting owner confirmation** until at least 2 phones are checked.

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
| Size (bytes / MiB) | 145,971,439 bytes (139.2 MiB) |
| SHA-1 | `8e211f992c2c644fcde5c09ee438895b0224da26` |
| Build commit (App info card) | `1b6f4ee-dirty` |
| Signing key | Fixed release keystore (`CN=RentApp`) |

## Steps on each phone

1. If the phone has an older "Rent" app from Phase 7 (signed with the debug key), uninstall it first. Settings -> Apps -> Rent -> Uninstall. The new APK cannot install over it because the signing key changed. The old app holds only diagnostic rows.
2. Copy the APK to the phone, or run `adb install apps/mobile/build/apk/rent-mobile.apk`.
3. Open the file and install it. Allow install from this source if Android asks.
4. Open the app "Rent". The welcome screen must show in Nepali.
5. Tap "Language" and check that the text changes to English. Tap again for Nepali.
6. Tap "Run device checks", then "Run checks".
7. Read all six cards and write the result in the tables below.
8. Close the app fully (recent apps, swipe away), reopen it, and run the checks again.
   Write the SQLite "diag rows" number before and after.
9. Turn on airplane mode and open the app again. The screens must still open.
10. If you have a phone older than Android 10, try it and record the error. Do not change min SDK.

## Results per phone

Fill one copy of this section for each phone (at least 2 phones).

### Phone 1

| Item | Value |
|---|---|
| Owner / label | |
| Model | |
| Android version | |
| API level (Android 12 = 31) | |
| Install result | |
| Language toggle (EN/NE) | |

| Card | Status (OK / FAILED / INFO) | Detail text |
|---|---|---|
| App info (shows device model) | | |
| SQLite | | |
| Token storage (fallback) | | |
| Shared code (rentcore) | | |
| QR scanner | | |
| Nepali font | | |

| Check | Result |
|---|---|
| Nepali sentence and 12 month names show with no boxes | |
| SQLite diag rows before reopening | |
| SQLite diag rows after reopening | |
| App opens in airplane mode | |

### Phone 2

| Item | Value |
|---|---|
| Owner / label | |
| Model | |
| Android version | |
| API level (Android 12 = 31) | |
| Install result | |
| Language toggle (EN/NE) | |

| Card | Status (OK / FAILED / INFO) | Detail text |
|---|---|---|
| App info (shows device model) | | |
| SQLite | | |
| Token storage (fallback) | | |
| Shared code (rentcore) | | |
| QR scanner | | |
| Nepali font | | |

| Check | Result |
|---|---|
| Nepali sentence and 12 month names show with no boxes | |
| SQLite diag rows before reopening | |
| SQLite diag rows after reopening | |
| App opens in airplane mode | |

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
| S1: SQLite, token storage, Nepali font, rentcore in APK | Awaiting owner confirmation | | |
| S3 first trial: scanner unavailable, manual code fallback | Awaiting owner confirmation | | |
