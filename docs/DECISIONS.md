# Decisions Log

Version: 1.0 · 27 December 2026
Purpose: one short list of every decision that is settled. When a decision changes, add a new row; do not delete the old one.
How to add: next free ID, one-sentence decision, one-line reason. Status is **Accepted** (settled), **Pending** (needs the owner's answer) or **Superseded** (replaced by a newer ID).
Full reasoning for the architecture items is in ARCHITECTURE.md §17.

## A. Architecture and technology

| ID | Decision | Why (short) | Status |
|---|---|---|---|
| D-01 | Flet for desktop and Android; one Python code base | One language for a Python learner; shared core | Accepted |
| D-02 | FastAPI + SQLAlchemy 2.1 + PyMySQL + Alembic + MySQL 8 | Matches Laravel/Eloquent thinking; pure-Python driver installs cleanly on Windows | Accepted |
| D-03 | Desktop uses the same API; the packaged desktop starts the backend in a thread | One set of rules; one icon to start | Accepted |
| D-04 | Scoped snapshot pull + queued-operation push (no change log) | Small data; a snapshot cannot miss rows; simpler to reason about | Accepted |
| D-05 | Phone master data is read-only; payments and meter readings are the only phone writes | Removes most conflicts | Accepted |
| D-06 | Opaque session tokens and hashed device tokens; scrypt for passwords | Revocable; no extra libraries | Accepted |
| D-07 | Self-signed TLS certificate, pinned by fingerprint from the QR | Secure Wi-Fi traffic without a public certificate authority | Accepted |
| D-08 | Rent months are BS months; all dates stored as Gregorian (AD) | Matches how rent is collected; one storage format | Accepted |
| D-09 | No pro-rating when a tenant starts mid-month; the start month's due date is the later of the due day and the start date | Owner's choice; keeps the first bill simple and never overdue on day one | Accepted (owner, 27 Dec 2026) |
| D-10 | Rent history kept in `rent_changes`, effective from a BS month | Past months stay correct | Accepted |
| D-11 | Opening balance: "owes" goes on the first due; "paid ahead" becomes credit that future dues consume | Balances never go below zero; totals stay consistent | Accepted |
| D-12 | Receipt numbers per BS year from a locked counter; voided numbers never reused | Clean audit trail | Accepted |
| D-13 | `rentcore` shared package uses only the Python standard library | Runs on Android unchanged | Accepted |
| D-14 | QR scanning through a community Flet extension, with an always-available typed-code fallback | Flet has no official scanner; the fallback removes the risk | Accepted |
| D-15 | Nepali PDF: ReportLab + HarfBuzz shaping if the test passes, otherwise WeasyPrint | Devanagari text must shape correctly | Pending test (Phase 11) |
| D-16 | Electricity, water and waste join the same monthly bill as rent | One balance, one payment, one receipt per month | Accepted |
| D-17 | Charges are ticked per agreement; water and waste are fixed amounts copied when a due is created; electricity is one reading per BS month | "Some tenants pay"; fixed monthly amounts | Accepted |
| D-18 | Server recomputes an offline reading's units from its own previous reading and its current rate; the queue is processed in save order | Makes retries safe and avoids stale-rate and duplicate mistakes | Accepted |
| D-19 | Reading corrections happen only on the desktop and keep the reading's stored rate | Auditability; past bills stay stable | Accepted |
| D-20 | Readings are accepted only for the current BS month or a past BS month, never before the agreement start month and never a future month | Future-month readings are always typing mistakes; late entry for past months stays possible | Accepted (owner, 27 Dec 2026) |
| D-21 | A reading in the month the tenant moved in is allowed; its previous reading is the agreement's starting reading | Tenant pays only for units used after moving in; no part-month electricity before move-in | Accepted (owner, 27 Dec 2026) |
| D-22 | Receipt: A4, Nepali by default, landlord block, receipt number, BS+AD dates, tenant, property and unit, month lines with breakdown, discount, paid, balance, total, method, receiver name; void and duplicate marks; no logo, no signature line | Simple to print and read; names are printed instead of lines | Accepted (owner, 27 Dec 2026) |
| D-23 | Phone app minimum is Android 10 (API 29), set explicitly; lowered only if an owner's phone is older (Flet 1.2 needs at least API 23) | Modern phones; fewer permission and security problems; Phase 7 checks the real phones | Accepted (owner, 27 Dec 2026) |
| D-24 | Typed-code pairing uses TOFU: the phone shows the certificate fingerprint it sees, the person compares it with the desktop Devices screen, and only then the phone saves it and sends the code. Reconnect never uses TOFU (fingerprint must already match) | QR pairing gives the fingerprint automatically; typed entry needs one safe way to learn it without a certificate authority | Accepted |
| D-25 | `rentcore/bs_calendar.py` is the only file that imports the pinned `nepali-datetime` library; all other `rentcore` modules stay standard-library only. The library must be pure Python because the phone build includes `rentcore` | One calendar facade to swap engines behind; pure Python travels to Android unchanged | Accepted |
| D-26 | No pro-rating when an agreement ends: the BS month in which it ends keeps the full bill; for a partial waiver the owner gives a discount on that month | Same simple rule as the start month (D-09); no half-month arithmetic | Accepted |
| D-27 | The receipt duplicate mark is chosen by the desktop button: "Print receipt" sends no mark, "Reprint (duplicate)" sends `mark=duplicate`. The app stores no print counter | Simple, and the receipt is rebuilt from the database on every request | Accepted |
| D-28 | Status set for a month's bill is exactly: `paid_with_discount` (`छुटसहित तिरेको`), `paid`, `overdue`, `partly_paid`, `unpaid`. A month settled fully with a discount shows `paid_with_discount`; a partly discounted month shows `partly_paid` with the discount line in its breakdown | Matches RENT-02 and the fixed words in W-07 | Accepted |
| D-29 | Language is one app-wide setting (`language`, `"ne"` default) saved on the server; the desktop switches with one tap and saves it, the phone keeps its own copy in local `meta` with the server value as the default. API error `message` is localised from `Accept-Language` else the setting; `code` + `params` stay the contract. One catalogue in `rentcore/messages.py`; missing value falls back to English and logs `MISSING_TRANSLATION` | One word list for desktop, phone, receipts and reports (LANG-01..03, GEN-05) | Accepted |
| D-30 | The API accepts BS date inputs as `*_bs {year, month, day}` as an alternative to `*_ad` (exactly one form required) and always stores AD. Responses keep the AD fields and add display helpers (`date_display`: ad, bs, compact and long labels in both languages, weekday in both languages). List date filters and `bs_year`/`bs_month` integer fields keep their current form | CAL-02/CAL-04 with one storage format (D-08) and one conversion layer | Accepted |
| D-31 | Calendar display is one app-wide setting (`calendar`, `"bs"` default, `"ad"` optional) saved on the server; the desktop switch re-renders without restart. Clients use `rentcore.bs_calendar` for picker layout and display only; the server validates and converts BS input. Official month-length and date-pair data are committed test data (spike S5); a mismatch stops the phase for an Agent 1 decision | GEN-06, CAL-01..03, S5; the calendar cannot be trusted on the library's word alone | Accepted |
| D-32 | Report definitions: "expected" for a BS month = Σ billed of that month's dues; "collected" = Σ non-void payments dated inside that BS month (cash basis); `collected_split` (rent/electricity/water/waste) divides each due's `min(paid_total, billed − discounts)` across its four charge lines in proportion, rounded to the paisa by largest remainder (ties: rent, electricity, water, waste). Discounts and outstanding for a month are computed on that month's dues, outstanding as of today | REP-01, REP-04; gives yearly total = sum of 12 monthly reports and one definition for dashboard and reports | Accepted |
| D-33 | Report formats: `json` (default), `pdf` (ReportLab + uharfbuzz via the one shaping helper and bundled font; `lang` and `calendar` default from Settings), `xlsx` (openpyxl; money and counts are numeric cells with `#,##0.00`/`0` formats, totals as `=SUM(...)` formulas, dates as text in the chosen calendar). Exports are rebuilt from the database on every request; the desktop saves them under the app data `reports/` folder | REP-05, REP-06, GEN-06; papers match screens | Accepted |
| D-34 | The sync snapshot's payments include voided payments inside the last 3 BS months, marked `is_void`, so the phone sees a desktop void on its next sync | SYNC-03, conflict table in ARCHITECTURE §9.6 | Accepted |
| D-35 | Dashboard definitions: `outstanding_total` = Σ balance of all open dues (any month); `overdue_total` = Σ balance of overdue dues; monthly summary `outstanding` = Σ balance of that month's dues and `unpaid_months` = count of that month's dues with balance > 0; `readings_pending` = count of that month's dues with reading pending; `due_soon` = balance > 0, not overdue, due within `remind_days`; `expected_total` = Σ billed of that month's dues | DASH-01, NOTIF-01..03; cards must reconcile with the monthly report | Accepted |
| D-36 | Backup and restore: backups go to `backup_folder` (default `Documents\RentAppBackups` when empty) as `backup_YYYYMMDD_HHMMSS_<auto|manual|pre_restore>.sql` plus a `.json` sidecar (kind, time, user, app version, schema revision, database, size, sha256). Automatic daily backup runs when the app runs: due at the first check at/after `backup_hour` if no auto backup exists for that local date; retention keeps the latest 30 **auto** backups only (manual and pre_restore are never auto-deleted). Restore is loopback-only (403 otherwise), needs the typed backup name, first makes a `pre_restore` safety backup, blocks other requests with 503 `MAINTENANCE`, imports the dump, runs `alembic upgrade head`, rolls back from the safety backup on failure. Sessions and devices come from the backup, so after a restore the desktop logs in again and phones paired after the backup must pair again | SET-04, SET-05, DB-05, ARCH-07, S2-adjacent safety; a restore must never destroy data without a way back | Accepted |
| D-37 | Release and packaged runtime: one version source `rentcore/version.py` (`APP_VERSION = "1.0.0"`); the packaged Windows app starts the backend in a thread on HTTPS 8443 (`127.0.0.1` when `allow_lan` is false, `0.0.0.0` when true; changing `allow_lan` needs an app restart), keeps `.env`, `tls\` and `logs\` under `%LOCALAPPDATA%\RentApp\`, runs migrations on start and refuses a database newer than the code (`SCHEMA_TOO_NEW`). Build output goes to `release/` (git-ignored: Windows installer/exe, APK, `SHA256SUMS.txt`); hashes are recorded in `docs/FINAL_HANDOVER.md`. Dev mode also uses HTTPS 8443 with the app certificate (`python scripts/run_backend.py` binds all network addresses for phones, `--local` for this PC only; desktop with `RENTAPP_EXTERNAL_BACKEND=1`); no plain HTTP listener | GEN-01, GEN-02, SEC-03, D-03, §13, S2 | Accepted |

## B. Wording and display

Full term list: GLOSSARY.md. These rows fix the rules for using it.

| ID | Decision | Why (short) | Status |
|---|---|---|---|
| W-01 | Default language is Nepali; English is one tap away; every screen switches without restart | Owner's choice | Accepted |
| W-02 | Nepali labels and Nepali month names; Western digits for all numbers, dates and money | Less risk of misreading an amount | Accepted |
| W-03 | Money shows as `रु. 12,500` in Nepali and `Rs 12,500` in English; no decimals when the amount is whole rupees | Matches local habit and stays short | Accepted |
| W-04 | Buttons and menu items in Nepali use the polite command form: `...गर्नुहोस्` (e.g. `सुरक्षित गर्नुहोस्`) | Clear, consistent, respectful | Accepted |
| W-05 | One term per concept on every screen, receipt and report. Everyday words win over legal words | Fixes wording early and avoids two names for one thing | Accepted |
| W-06 | Common Nepali loanwords stay as they are spoken (बिल, मिटर रिडिङ, पासवर्ड, ड्यासबोर्ड, सेटिङ, ब्याकअप, सिंक) and are not translated into rare formal words | People already use these words; formal replacements confuse | Accepted |
| W-07 | Status words on a month's bill are exactly: `तिरेको`, `आंशिक तिरेको`, `नतिरेको`, `म्याद नाघेको`; "due soon" is `तिर्नुपर्ने` | Short enough for table columns; clear | Accepted |
| W-08 | Receipts and reports always show dates in both calendars, BS first | Papers are read by tenants and others who may use either calendar | Accepted |
| W-09 | The word "Archive" on screen is `निष्क्रिय गर्नुहोस्` (make inactive, history stays) — never "delete" | Matches what the app really does | Accepted |
| W-10 | "Void" on screen is `अमान्य गर्नुहोस्` (record stays, marked invalid); "Cancel" (leave a form) is `रद्द गर्नुहोस्` | Keeps the two actions apart | Accepted |
| W-11 | Money grouping is the Nepali lakh style: the last three digits stay together, then digits are grouped in pairs (`रु. 12,50,000` / `Rs 12,50,000`). English and Nepali use the same grouping; W-03 still fixes the prefix and the no-decimals rule | Local reading habit; replaces thousands grouping (`Rs 1,250,000`), which Phase 3 used before this change | Accepted (owner, 27 Dec 2026) |

## D. Pairing and secure phone link (Phase 8)

Settled items D-06, D-07, D-14 and D-24 already cover the core choices (hashed device tokens, self-signed TLS pinned by fingerprint, QR with typed-code fallback, TOFU for typed entry). The rows below record the remaining pairing choices. Pending rows need the owner's answer before Phase 8 ships; defaults are listed so work can start.

| ID | Decision | Why (short) | Status |
|---|---|---|---|
| D-38 | Phone device token is stored in an app-private file (`device_token` in the app data folder). Flet 1.2.2 has no SecureStorage and no native bridge is added, so the OS keystore is not used. Mitigations: the file lives in app-private storage, `allowBackup=false` stops Android backup copying it off the phone, and the risk is shown on the device checks card. Accepted as a written risk | Keeps the Python-only code base and avoids native Android code; the token is hashed on the server (D-06) and can be revoked (D-42), so a stolen file only exposes one device token that the owner can revoke | Accepted (owner, Phase 8 start) |
| D-39 | Reconnect after an IP change: the phone remembers the last host and, on a TLS or pairing failure, shows a "re-scan or re-type code" prompt. No silent retry and no automatic host guessing | Silent retries hide real failures and confuse the owner; guessing a new host is unsafe | Accepted (owner, Phase 8 prep) |
| D-40 | Typed pairing code: 6 digits, single use, 5-minute expiry, shown with a countdown on the phone | Short enough to type, long enough to resist guessing with the throttle in D-41 | Accepted (owner, Phase 8 prep) |
| D-41 | Pairing throttle on the PC: 5 failed attempts per 15 minutes per source IP, then a 15-minute lockout, with each attempt logged | A short code with no limit is easy to guess (SEC-04) | Accepted (owner, Phase 8 prep) |
| D-42 | The desktop shows a Devices screen listing each paired phone (name, last seen, status) with a Revoke action; revoking kills the device token at once | PAIR-04, USR-05; gives the owner a way to recover from a lost phone | Accepted |
| D-43 | Windows Firewall gets an inbound rule for the PC server port, documented in DEVELOPMENT_SETUP.md, before any real-phone pairing test | A blocked port looks like a code bug | Accepted |
| D-44 | One pairing test script runs on every APK build: install, type a code, confirm the device appears on the PC, revoke, confirm rejection | Catches pairing regressions without the owner | Accepted |
| D-45 | Pairing screens use the saved language from storage (D-29) and every pairing message is localized in Nepali and English; a missing translation falls back to English and logs MISSING_TRANSLATION | Avoids mixed-language errors on the phone | Accepted |

## C. Open questions (to settle before the phase shown)

| ID | Question | Default if no answer | Needed by |
|---|---|---|---|
| Q-01 | Confirm the five Nepali terms marked "check" in GLOSSARY.md: landlord = घरबेटी (or घरधनी), unit = युनिट (or इकाइ), occupied = भाडामा दिइएको (or भरिएको), advance credit = अग्रिम जम्मा (or अग्रिम रकम), record payment = भुक्तानी प्रविष्ट गर्नुहोस् (or भुक्तानी लेख्नुहोस्) | As listed in GLOSSARY.md | Phase 12 |

Settled on 27 December 2026 and removed from this table: Q-02 (pro-rating → D-09), Q-03 (receipt layout → D-22), Q-04 (reading before start month → D-20), Q-05 (Android minimum → D-23). New questions get the next free Q-ID.
