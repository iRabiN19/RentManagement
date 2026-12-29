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
| Build date | |
| APK path | `apps/mobile/build/apk/rent-mobile.apk` |
| Size (bytes / MiB) | |
| SHA-1 | |

## Steps on each phone

1. Copy the APK to the phone, or run `adb install -r apps/mobile/build/apk/rent-mobile.apk`.
2. Open the file and install it. Allow install from this source if Android asks.
3. Open the app "Rent". The welcome screen must show in Nepali.
4. Tap "Language" and check that the text changes to English. Tap again for Nepali.
5. Tap "Run device checks", then "Run checks".
6. Read all six cards and write the result in the table below.
7. Close the app fully (recent apps, swipe away), reopen it, and run the checks again.
   Write the SQLite "diag rows" number before and after.
8. Turn on airplane mode and open the app again. The screens must still open.
9. If you have a phone older than Android 10, try it and record the error. Do not change min SDK.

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
