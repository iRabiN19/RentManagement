# Phase 13 — BS and AD Calendar, Verified

Requirements: **CAL-01**, **CAL-02**, **CAL-03**, **CAL-04**, **GEN-06**, **RENT-06** (verified), **LANG-02** (month and weekday names in both languages), **SET-01** (new key `calendar`), spikes **S5** and **S6**.
UI languages: Nepali and English (from Phase 12). No new package, no migration (the `nepali-datetime` library was pinned in Phase 10).
Estimated time: 10–14 hours.

---

## A. Phase overview

**What is built:** the Nepali calendar becomes the normal way to see and pick dates, the full calendar data is checked against official sources (spike S5), and a switch shows AD everywhere.

**Step 0 — spike S5 (data verification, the first thing in this phase):**
1. Commit two official data files under `packages/rentcore/tests/data/`:
   - `bs_month_lengths_2070_2100.csv` — one row per BS year 2070…2100 with the 12 real month lengths (Baishakh…Chaitra), each 29–32, sum 365 or 366.
   - `bs_known_pairs.csv` — at least **40** official BS↔AD date pairs spanning BS 2070–2100 (include month starts and ends, a few year boundaries, a 366-day year, and Chaitra ends).
   Each file starts with a short header comment naming the source(s): an official Nepal calendar/panchanga publication, cross-checked with a second published calendar. Record the source names and how they were checked in the handover. Do not copy the library's own table as the "official" source.
2. Tests in `packages/rentcore/tests/test_bs_calendar_official.py` (keep the Phase 10 test file too):
   - every pair converts both ways exactly (`ad_to_bs`, `bs_to_ad`);
   - `bs_month_lengths(year)` equals the CSV row for every year; each length 29–32; sum 365 or 366;
   - `bs_month_start(year, month)` and `bs_month_end(year, month)` agree with `bs_to_ad` and with the next month's start minus one day for every month of every year (never a fixed 30 days);
   - invalid days (32, day 0, or one more than the real month length, e.g. day 31 in a 30-day month) are refused; years 2069 and 2101 are refused.
3. Run the tests. If a mismatch appears between the library and the official data: **stop and report to Agent 1** with the exact dates and sources. Do not change the official data to match the library and do not clamp or "fix" dates silently. Agent 1 decides (second library behind the same facade, or a documented data fix).
4. Record **PASS** and the **S6** note: the pinned `nepali-datetime` version, its last release date, maintenance risk (one maintainer), and the fact that `rentcore/bs_calendar.py` is the single swap point if the engine ever changes.

Then the features:

Shared core (`rentcore/bs_calendar.py`, stdlib except the one calendar import):
- **Weekday names:** `BS_WEEKDAY_NAMES_EN = ("Sunday", ..., "Saturday")`, `BS_WEEKDAY_NAMES_NE = ("आइतबार", "सोमबार", "मंगलबार", "बुधबार", "बिहिबार", "शुक्रबार", "शनिबार")`.
- **AD month names:** `AD_MONTH_NAMES_EN` (January…December) and `AD_MONTH_NAMES_NE` (जनवरी, फेब्रुअरी, मार्च, अप्रिल, मे, जुन, जुलाई, अगस्ट, सेप्टेम्बर, अक्टोबर, नोभेम्बर, डिसेम्बर).
- **Formatting helpers** (display only; no logic in UI code):
  - `format_bs_date(year, month, day, lang) -> str` — `"25 Mangsir 2082"` / `"25 मंसिर 2082"`.
  - `format_bs_month(year, month, lang) -> str` — `"Mangsir 2082"` / `"मंसिर 2082"`.
  - `format_bs_compact(year, month, day) -> str` — `"2082-08-25"`.
  - `format_ad_date(day: date, lang) -> str` — `"25 December 2025"` / `"25 डिसेम्बर 2025"`; `format_ad_compact(day) -> "2025-12-25"`.
  - `weekday_name(day: date, lang)` and `bs_weekday_name(year, month, day, lang)`.
  - `bs_days_in_month(year, month) -> int` (alias of the lengths table entry), `bs_is_valid_date(year, month, day) -> bool`.
  - `parse_bs_date(text: str) -> BSDate` — accepts `"2082-08-25"`, `"25 Mangsir 2082"`, `"25 मंसिर 2082"` (month name in English case-insensitive or Nepali; spaces flexible); invalid → `RuleViolation("bs_date_invalid", ...)`. Out-of-range → `bs_date_out_of_range` as before.
- Month names stay in `bs_calendar` (data), as agreed in Phase 12.
- All formatting function tests go in `packages/rentcore/tests/test_bs_calendar_format.py` (both languages, both calendars, invalid text, weekday names, leap-year-like 366-day year).

Backend:
- **New setting `calendar`** — `"bs"` (default) or `"ad"`; added to the settings whitelist and validation (invalid → 400 `INVALID_SETTING_VALUE` with `key`); returned by `GET /settings`, accepted by `PUT /settings`; included in the login settings summary (with `language`).
- **Date display helper** — `backend/app/services/dates.py date_display(d: date | None) -> dict | None` returning:
  `{ "ad": "2025-12-11", "bs": {"year": 2082, "month": 8, "day": 25}, "bs_compact": "2082-08-25", "bs_label_en": "25 Mangsir 2082", "bs_label_ne": "25 मंसिर 2082", "ad_label_en": "11 December 2025", "ad_label_ne": "11 डिसेम्बर 2025", "weekday_en": "Thursday", "weekday_ne": "बिहिबार" }`.
  Use it in responses (existing fields stay):
  - agreement detail: add `start_date_display`, `end_date_display` (keep `start_date_ad`, `end_date_ad`);
  - agreement list items: add `start_date_display`;
  - due ledger items and due detail: add `due_date_display` (keep `due_date_ad`, `due_date_bs`, month labels);
  - payment list items and payment detail: add `payment_date_display` (keep `payment_date_ad`, `payment_date_bs`, existing labels);
  - readings list items: add `month_label_en`, `month_label_ne` if not already returned;
  - `GET /calendar/today` becomes `{ad, bs, today_display}` using `date_display(today_ad())` (keep the old keys if any screen already uses them — state which).
- **BS date input on the API (CAL-02, CAL-04)** — request bodies accept a BS form as an alternative to the AD form; the server converts and stores AD:
  - `POST /agreements`: `start_date_ad` (existing) **or** `start_date_bs {year, month, day}`;
  - `POST /agreements/{id}/terminate`: `end_date_ad` **or** `end_date_bs {year, month, day}`;
  - `POST /payments`: `payment_date_ad` **or** `payment_date_bs {year, month, day}`.
  Rules for all three: exactly one form must be present (both or neither → 422 `VALIDATION_ERROR` with `params` naming both fields or the missing one); BS form validated with `bs_calendar` (range → 400 `BS_DATE_OUT_OF_RANGE`; not a real date → 400 `bs_date_invalid` mapped as `BS_DATE_INVALID`); then converted to AD with `bs_to_ad` and the existing AD rules run unchanged (end date not before start, end not in the future, payment date not in the future, start month due date rule, receipt BS year from the converted payment date). Responses still return the AD fields (plus the display helper). Request models stay `extra="forbid"`.
- **Overdue wording (RENT-06 verified):** the days are real AD day differences (`today_ad() − due_date_ad`); the desktop shows `overdue_days` with the catalogue text "Overdue by {days} days" / "{days} दिन नाघेको" (Western digits). No server text change; the value is already in the ledger items. Verify with the fake-today example (due day 5, on day 8 → 3).
- **Receipt PDF:** date line carries both calendars, BS first, in the active language's labels, e.g. `मिति: 2082-08-25 (वि.सं.) / 2025-12-11 (ई.सं.)` (ne) and `Date: 2082-08-25 (BS) / 2025-12-11 (AD)` (en) — keep the ISO-style compact forms (GLOSSARY §9) and add the labels from the catalogue; verify the BS value equals the converted payment date. No other layout change. (Reports in Phase 15 reuse `date_display` and the same "both calendars" rule.)

Desktop (Flet):
- **Calendar switch (one tap):** a small `वि.सं. | ई.सं.` (or `BS | AD` in English) segmented control beside the language control in the shell header, and a "Calendar" dropdown in Settings → General. Stored in the `calendar` setting via `PUT /settings`; switching re-renders the current view immediately (same mechanism as the language switch); default `"bs"`; choice survives restart/login. A fresh install shows BS dates.
- **Shared date field** `src/components/date_field.py` (replaces the Phase 9 AD picker and the payment date pickers):
  - shows the chosen date in the active calendar in a read-only text field with the label "(BS)" or "(AD)" and a small calendar icon; a tooltip shows the other calendar's date;
  - click opens a dialog:
    - BS mode: year dropdown 2070–2100 (default the current BS year or the field's year), month dropdown with month names in the active language, day grid 1..`bs_days_in_month(year, month)` (only real days are offered; today outlined; selected filled); buttons Today (BS today), Cancel, Select;
    - AD mode: the same dialog with AD year, AD month names and day grid 1..real AD days (or Flet DatePicker — choose the grid for one consistent look and state the choice);
  - returns a Python `datetime.date` (AD) to the form; the form keeps sending the existing `*_ad` fields (the picker uses `rentcore.bs_calendar` for the grid and formatting — display only, GEN-04); show the picked date in the field in the active calendar.
  - Input by typed text may be offered as a small extra (optional): accept "2082-08-25" and "25 Mangsir 2082" via `parse_bs_date`; if you add it, show a clear error for invalid text.
- **Where the field is used:** start agreement (start date), terminate agreement (end date), record payment (payment date), payment history date from/to (range; converts the picked AD date to ISO for the existing `from`/`to` query), settings none. BS month fields (dues, readings, discounts, rent changes) stay as dropdowns but take month names in the active language and keep showing the BS month.
- **Date display in views:** wherever a date appears alone (agreement detail facts, payment list/detail, due detail, ledger, dialogs), show it in the active calendar using `date_display` fields from the API: compact "2082-08-25" / "2025-12-25" in tables, long "25 Mangsir 2082" / "25 December 2025" in details; tooltip shows the other calendar where the widget supports it (`ft.Tooltip`/`tooltip=`). Receipts and reports always show both calendars.
- All new strings (calendar labels, picker buttons, "वि.सं."/"ई.सं.", weekday names if shown, errors `BS_DATE_INVALID`, `BS_DATE_OUT_OF_RANGE`) go into `rentcore.messages` in both languages; coverage test must pass.
- Switching calendar or language changes nothing stored: a date picked in BS and a date picked in AD give the same stored AD date; closing and reopening shows the same data in the new display.

**Why this phase is necessary:** rent is collected by BS month and due day, and the owner and tenants think in BS dates. The calendar is now fully checked against official data, so every due date, overdue count and receipt date is trustworthy; the AD switch is there for anyone who prefers it.

**After this phase you can:** see and pick every date in BS by default; switch to AD with one tap and enter dates in AD; trust the conversion (40+ official pairs and every month length checked); see both calendars on receipts; and read overdue counts in the chosen language.

---

## B. Learning objectives

### 1. One conversion layer, tested against official data

- **Meaning:** dates come from a library, but "library says so" is not proof. You commit an official month-length table and official BS↔AD pairs as test data, then assert the library matches every one. A mismatch fails the test; nothing is adjusted silently. The facade (`rentcore/bs_calendar.py`) is the only place the library is imported, so the engine can be swapped without touching screens or services.
- **Where used:** `rentcore/bs_calendar.py`, `tests/test_bs_calendar_official.py`, every due date, overdue count, receipt date and picker.
- **Compare:** like testing a currency conversion library against the central bank's published rates, not against its own docs.
- **Example:** one official row checked both ways: `ad_to_bs(date(2025, 12, 11)) == BSDate(2082, 8, 25)` and `bs_to_ad(2082, 8, 25) == date(2025, 12, 11)`.

### 2. Store one calendar, show another

- **Meaning:** the database keeps AD dates only (one storage format, D-08). BS months are integer pairs `(bs_year, bs_month)` for rent periods. Display is a pure function of the stored date: BS or AD depending on the setting. Input in BS is converted at the API boundary before validation. Nothing converts twice, and switching the display never touches data (CAL-04).
- **Where used:** `date_display` on API responses; the picker converts the picked day to AD before sending; `*_bs` request fields are converted server-side.
- **Compare:** storing timestamps in UTC and showing local time: one stored truth, a display setting on top.

### 3. A date picker built on real month lengths

- **Meaning:** BS months have 29–32 days, so a picker cannot offer "1..31". The day grid asks the calendar facade for the real number of days of the chosen BS year and month; the picked BS triple is converted to an AD date for storage. Changing year or month rebuilds the grid; an impossible day like Chaitra 32 is never offered (and the API refuses it anyway).
- **Where used:** `src/components/date_field.py` (desktop), phone in Phase 14 uses the same facade.
- **Compare:** a custom date input component in Vue with a `daysInMonth` helper behind it.

### 4. Weekdays and month names in two languages

- **Meaning:** the same date has different words: "Thursday" / "बिहिबार", "December" / "डिसेम्बर", "Mangsir" / "मंसिर". These are data in the calendar facade (not translated sentences), so both languages come from one place; numbers stay Western digits (W-02).
- **Where used:** picker headers, date tooltips, `GET /calendar/today`, receipts (compact ISO-style date line; long forms in the UI), later reports.
- **Compare:** `Intl.DateTimeFormat` month/weekday names in JavaScript; here a small constant table per language.

### 5. Testing a picker and a switch without clicking

- **Meaning:** the testable parts of this phase are pure: format helpers, `parse_bs_date`, valid days per month, conversion of `*_bs` inputs to stored AD values, `date_display` shapes, the `calendar` setting. Clicking through the dialog is a short manual check. That split keeps automated tests fast and reliable.
- **Where used:** rentcore tests, backend API tests, short manual checklist.
- **Compare:** testing a date util and an API contract in unit tests; the widget itself is checked by hand like other Flet UI in this project.

---

## C. Prerequisites

- Phase 12 is **Done**: the catalogue and language switch work in both languages; the coverage test passes; the language switch re-render pattern exists.
- Phase 10's `rentcore/bs_calendar.py` and tests exist; `nepali-datetime` is pinned; `RENTAPP_FAKE_TODAY` works.
- Official calendar data is available to the owner/Agent 2 (a published Nepali calendar; the owner may need to provide a photo/transcription of the month-length table or a trusted website; the source is cited).
- `.venv` active; two-terminal dev start works; backup taken.

---

## D. Environment preparation

| Step | Folder | Command | Expected |
|---|---|---|---|
| 1 | `<repo>` | `.venv` active: `python scripts/check_env.py` | ALL GOOD |
| 2 | `<repo>` | `python -m pytest -q` | baseline passing |
| 3 | `<repo>` | `python scripts/backup_dev.py` | backup file printed |
| 4 | data | Obtain the official BS month-length table and 40+ official date pairs (BS 2070–2100) with source names; put them under `packages/rentcore/tests/data/` (Agent 2) | two CSV files, sources noted in the header |
| 5 | `<repo>` | `python -m pytest packages/rentcore/tests/test_bs_calendar_official.py -v` (spike S5) | PASS, or stop and report the mismatch |
| 6 | `<repo>` (terminal 1) | `python scripts/run_backend.py` | HTTPS 8443 ready |
| 7 | `apps/desktop` (terminal 2) | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens; login works |

No new package (calendar library already pinned in Phase 10). No database change (only the `calendar` setting row, stored in `app_settings`).

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 13 — BS and AD calendar, verified)
Verify the BS calendar against official data (spike S5, commit the official month-length table and 40+ date pairs as test data; record S6), add weekday/AD-month names and date formatting/parsing helpers to rentcore.bs_calendar, add the `calendar` setting ("bs" default, "ad"), accept BS date inputs on the API as an alternative to AD inputs, add date display helpers to API responses, replace the desktop's AD-only date pickers with a BS/AD date picker driven by the active calendar, add the one-tap वि.सं./ई.सं. switch, show dates in the chosen calendar with the other calendar in tooltips, verify the overdue wording (RENT-06) and show both calendars on the receipt date line.

Requirements covered: CAL-01..04, GEN-06, RENT-06 (verified), LANG-02 (names in both languages), SET-01 (calendar key), S5, S6. No phone data screens or sync (Phase 14), no dashboard/reports (Phase 15), no new packages, no migration, no new business rules.

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §5.1 (dates stored AD; BS period integers), §6.1 (date display helper object in JSON), §11.1–11.2 (calendar facade and date entry/display rules), §14 risks S5 and S6
- docs/REQUIREMENTS.md: CAL-01..04, GEN-06, RENT-06, RENT-01, AGR-01, PAY-01, LANG-02, SET-01
- docs/DECISIONS.md: D-08, D-09, D-20, D-21, D-25, D-30, D-31, W-02, W-08, W-11
- docs/GLOSSARY.md: section 8 (calendars, month names, weekdays), section 9 (receipt date line)
- docs/phases/PHASE_13_BS_AD_CALENDAR.md sections B and F

Assumed state: Phases 0–12 Done. rentcore.bs_calendar has ad_to_bs, bs_to_ad, bs_month_lengths, bs_month_start, bs_month_end, bs_add_months, bs_today, nepal_today, BS_MONTH_NAMES_EN/NE, BSDate, out-of-range RuleViolation "bs_date_out_of_range" and a small test file; nepali-datetime pinned and imported only there. rentcore.messages has the catalogue (en+ne) and translate; language setting and language switch work on desktop and phone; coverage/i18n tests pass. Backend has services/clock.py today_ad(), services/dues.py ledger items with due_date_ad/due_date_bs/month labels, payments service and receipt builder with both-calendar date line from GLOSSARY §9 (compact forms), GET /calendar/today -> {ad, bs, month_label_en, month_label_ne}, settings whitelist incl. language; request schemas extra="forbid". Desktop has Phase 9 AD date picker component (src/components/date_field.py or similar) and payment date pickers; BS month dropdowns in Dues/readings/dialogs; shell header has the language control and show(view) re-render mechanism. Phone has pair/login/home/diagnostics screens and its own language switch.

## 3. Allowed dependencies (exact list, no others)
None new. Use nepali-datetime only inside packages/rentcore/rentcore/bs_calendar.py (D-25). Everything else standard library, existing FastAPI/SQLAlchemy/Pydantic/Flet/rentcore.

## 4. Files to create or modify

### Step 0 — spike S5/S6 (do this first)
- Create packages/rentcore/tests/data/bs_month_lengths_2070_2100.csv: header comment lines starting with "#" naming the official source(s) and the date checked; then rows year,baishakh,jestha,...,chaitra (month order 1..12) for every year 2070..2100.
- Create packages/rentcore/tests/data/bs_known_pairs.csv: header comments naming the source(s); at least 40 rows bs_year,bs_month,bs_day,ad_date (ISO), spanning BS 2070..2100 and including month starts/ends, year boundaries, at least one 366-day year and Chaitra ends.
- Create packages/rentcore/tests/test_bs_calendar_official.py: every pair converts both ways exactly; for every year 2070..2100 bs_month_lengths(year) == the CSV row; lengths 29..32; sum 365 or 366; for every month of every year bs_month_start == bs_to_ad(year, month, 1), bs_month_end == bs_to_ad of the last real day, and bs_month_start(next month) == bs_month_end + 1 day (never +30 days); invalid days (0, 32, real length + 1) refused; years 2069 and 2101 refused.
- Run it. If any mismatch: STOP and report to Agent 1 with the exact dates/rows and sources; do not edit the official data to fit the library; do not clamp values.
- Record PASS/FAIL and the S6 note (nepali-datetime pinned version, last release date if visible from pip metadata/PyPI, one-maintainer risk, fact that bs_calendar.py is the swap point).

### Shared core — formatting and parsing
Modify packages/rentcore/rentcore/bs_calendar.py (keep everything existing; keep nepali-datetime imported only here):
- BS_WEEKDAY_NAMES_EN = ("Sunday","Monday","Tuesday","Wednesday","Thursday","Friday","Saturday"); BS_WEEKDAY_NAMES_NE = ("आइतबार","सोमबार","मंगलबार","बुधबार","बिहिबार","शुक्रबार","शनिबार").
- AD_MONTH_NAMES_EN = ("January", ..., "December"); AD_MONTH_NAMES_NE = ("जनवरी","फेब्रुअरी","मार्च","अप्रिल","मे","जुन","जुलाई","अगस्ट","सेप्टेम्बर","अक्टोबर","नोभेम्बर","डिसेम्बर").
- format_bs_date(year, month, day, lang="ne") -> "25 मंसिर 2082" (ne) / "25 Mangsir 2082" (en) (month name from BS_MONTH_NAMES_*, day and year in Western digits); format_bs_month(year, month, lang="ne") -> "मंसिर 2082" / "Mangsir 2082"; format_bs_compact(year, month, day) -> "2082-08-25"; format_ad_date(day: date, lang="ne") -> "11 डिसेम्बर 2025" / "11 December 2025"; format_ad_compact(day) -> "2025-12-11"; weekday_name(day: date, lang="ne"); bs_weekday_name(year, month, day, lang="ne"); bs_days_in_month(year, month) -> int; bs_is_valid_date(year, month, day) -> bool.
- parse_bs_date(text: str) -> BSDate: accept "2082-08-25" (also "2082/8/25" with 1–2 digit month/day), "25 Mangsir 2082", "25 मंसिर 2082" (English month name case-insensitive; Nepali exact; flexible spaces). Invalid text, unknown month name, day 0, real-day overflow -> RuleViolation("bs_date_invalid", text=...). Year outside 2070..2100 or month outside 1..12 -> RuleViolation("bs_date_out_of_range", ...). Strip input first.
- All helpers use the existing range checks; nepali-datetime stays the only non-stdlib import; keep the module docstring.
Create packages/rentcore/tests/test_bs_calendar_format.py: both languages for every formatter (BS and AD), compact forms zero-padded, weekday names (a known date: 2025-12-11 is Thursday/बिहिबार), bs_days_in_month equals the table entry, bs_is_valid_date true/false cases, parse_bs_date accepts the example formats and returns the same BSDate, rejects "32 Mangsir 2082", "30 Falgun 2082" when the real month is shorter, "Mangsir 2082", "2082-13-01", "31 Chaitra 2082" when shorter, non-text; unknown language falls back to "ne" or "en" per your choice (state it; use "ne" like translate default).

### Backend
Create backend/app/services/dates.py: date_display(d: date | None) -> dict | None returning {"ad": ISO, "bs": {"year","month","day"}, "bs_compact": "2082-08-25", "bs_label_en", "bs_label_ne", "ad_label_en", "ad_label_ne", "weekday_en", "weekday_ne"}; uses rentcore.bs_calendar; None -> None.
Modify the settings whitelist/service: add key `calendar` (string, allowed "bs" or "ad", default "bs"); invalid -> 400 INVALID_SETTING_VALUE with params {key, reason}; GET /settings returns it (default when not stored); PUT /settings accepts it; login settings summary includes calendar (and language).
Modify response builders:
- agreements: detail adds start_date_display, end_date_display; list items add start_date_display. Keep start_date_ad/end_date_ad.
- dues ledger items and due detail: add due_date_display (keep due_date_ad, due_date_bs, month labels).
- payments list items and payment detail: add payment_date_display (keep payment_date_ad, payment_date_bs, labels; keep the BS date label format from Phase 11/12).
- readings list items: include month_label_en and month_label_ne if not already present.
- GET /calendar/today: return {ad, bs, today_display} using date_display(today_ad()); keep existing keys (ad, bs, month_label_en, month_label_ne) for compatibility and state exactly what it returns now.
Modify request schemas and services for BS date input (CAL-02, CAL-04):
- schemas: agreements.AgreementCreate gets optional start_date_bs: BsDateInput | None (BsDateInput: year: int, month: int, day: int; extra="forbid"); keep start_date_ad optional-or-existing as it is now (it is required today — make both start_date_ad and start_date_bs optional in the schema and validate "exactly one" in the service/validator). terminate schema: end_date_ad or end_date_bs. payments.PaymentCreate: payment_date_ad or payment_date_bs.
- rule (one shared helper, e.g. services/dates.resolve_date(ad_value, bs_value, field_ad, field_bs)): exactly one present -> if both or none -> 422 VALIDATION_ERROR with params listing the two field names; if BS given: validate with rentcore.bs_calendar (bs_is_valid_date; bs_date_out_of_range) -> 400 BS_DATE_OUT_OF_RANGE or 400 BS_DATE_INVALID (add error.BS_DATE_INVALID to the catalogue in both languages and to the central error mapping 400); convert bs_to_ad; then pass the AD date into the existing AD logic unchanged (start agreement, terminate end rules, payment date not future, receipt BS year, start-month due date rule). Responses still carry the AD fields + display helpers.
- Do NOT accept BS strings for `from`/`to` list filters or for reading/rent-change months (those already use bs_year/bs_month integers). State this in the handover.
Modify backend/app/pdf/receipt.py: date line with both calendars (BS first) using the catalogue labels: ne e.g. "मिति: 2082-08-25 (वि.सं.) / 2025-12-11 (ई.सं.)"; en e.g. "Date: 2082-08-25 (BS) / 2025-12-11 (AD)"; labels via translate("receipt.date_line_bs"/"receipt.date_line_ad" or one key with params — your choice, add keys to the catalogue both languages and keep the coverage test green). Verify the BS compact value equals format_bs_compact(ad_to_bs(payment_date_ad)). Keep the rest of the layout unchanged.
Overdue (RENT-06): no server change needed; confirm the desktop shows overdue days via the catalogue key with {days} ("Overdue by {days} days" / "{days} दिन नाघेको") and the ledger returns overdue_days as real AD day difference. Add a test proving due day 5 with fake today on day 8 gives overdue_days 3 (probably exists from Phase 10; add if missing).
Create backend/tests/test_calendar_api.py:
- setting `calendar`: default "bs"; PUT "ad" -> saved and returned; PUT "xx" -> 400 INVALID_SETTING_VALUE; login summary includes it.
- POST /agreements with start_date_bs {2082,1,1} -> 201; stored start_date_ad "2025-04-14"; start_date_display.bs == {2082,1,1}; the start-month due is created with the right month labels; both start_date_ad and start_date_bs -> 422 VALIDATION_ERROR; neither -> 422; start_date_bs {2082,13,1} -> 400; invalid day (e.g. day 32, and a real-day overflow from the official table) -> 400 BS_DATE_INVALID; year 2069 -> 400 BS_DATE_OUT_OF_RANGE; compare with the AD path start_date_ad "2025-04-14" -> same stored values.
- terminate with end_date_bs (same BS day as today's BS date) -> 200; end_date_bs in the future -> 400 END_IN_FUTURE; both/neither forms -> 422.
- POST /payments with payment_date_bs -> receipt number uses the BS year of the converted date (e.g. a BS date in 2082 -> "2082-..."); payment_date_bs in the future -> 400 PAYMENT_DATE_IN_FUTURE; both forms -> 422.
- date_display shape on agreement detail, dues item, payment detail, /calendar/today (keys ad, bs, bs_compact, bs_label_en, bs_label_ne, ad_label_en, ad_label_ne, weekday_en, weekday_ne); weekday for 2025-12-11 is Thursday/बिहिबार.
- overdue_days: due day 5, fake today on day 8 -> 3.
- existing tests pass (some Phase 9/10/11 request bodies may need the schema to keep accepting start_date_ad/payment_date_ad/end_date_ad as before — do not break them; update only if the schema change requires it and report).
- Update the catalogue (both languages) with new keys: settings.calendar, calendar.bs (वि.सं.), calendar.ad (ई.सं.), picker labels (today, select, cancel, year, month, day), error.BS_DATE_INVALID; keep the coverage test passing.
- docs: API_DOCUMENTATION.md (calendar setting, *_bs inputs, BS_DATE_INVALID, date_display fields, /calendar/today), DEVELOPMENT_SETUP.md (official data files, S5 command, how the picker works, where weekday/AD month names live), TROUBLESHOOTING.md, CHANGELOG.md; docs/DATABASE_SCHEMA.md unchanged (no schema change).

### Desktop (apps/desktop)
Create src/components/date_field.py (shared BS/AD date field; replaces the Phase 9 AD-picker component and the payment date pickers — update all call sites):
- Props/params: label key, value (datetime.date | None), on_change callback, allow_clear=False; shows the value in the active calendar (compact "2082-08-25" or long "25 Mangsir 2082" depending on the compact flag you choose per use: long in forms, compact in table filters; state the choice), suffix "(BS)" or "(AD)", tooltip with the other calendar's long date; clicking opens a dialog.
- Dialog in BS mode: year dropdown 2070..2100 (default the value's BS year or current BS year), month dropdown with BS_MONTH_NAMES in the active language, day grid 1..bs_days_in_month(year, month) as buttons (today outlined, selected filled, disabled not offered), buttons: Today (bs_today), Cancel, Select. Changing year/month rebuilds the grid and clears an invalid day.
- Dialog in AD mode: year dropdown (current-5 .. current+2 or similar), month dropdown with AD_MONTH_NAMES in the active language, day grid 1..real days in that AD month, same buttons (Today = today_ad from a small helper or date.today() — prefer the server's /calendar/today value stored in state so "today" matches the server; state what you use).
- Picking produces a Python date (AD) for the callback; the field re-renders in the active calendar. Optional typed input: if you add it, accept "2082-08-25" and "25 Mangsir 2082" via rentcore.bs_calendar.parse_bs_date and show error.BS_DATE_INVALID for bad text; otherwise skip typing and say so.
- Import rentcore.bs_calendar for the grid and formatting (display only; GEN-04; desktop is in the same venv).
Modify src/state.py: AppState.calendar: str = "bs" (loaded from the login settings summary; current_today from GET /calendar/today cached for "today" defaults).
Modify the shell header (shell_view.py) and settings_view.py: add the one-tap calendar control ("वि.सं. | ई.सं." / "BS | AD" using catalogue labels) beside the language control; on tap: update state.calendar, PUT /settings {"calendar": lang}, re-render the current view (same mechanism as language); Settings → General gets a "Calendar" dropdown saving the same setting. Login/setup screens: calendar control not needed before login; after login set state.calendar from the summary.
Views using date fields (replace the old pickers):
- start_agreement_form.py (start date), agreement_detail_view.py (terminate dialog end date), record_payment_view.py (payment date; default today in BS display), payments_view.py (date-range from/to filters: the filter labels show the active calendar; send from/to as ISO AD dates to the API as today), and any other date field you find (search for DatePicker).
- Dues page and dialogs: BS month dropdowns use month names from BS_MONTH_NAMES_* in the active language (replacing any English-only list); keep values (year, month).
- Display of dates in tables/details: use the API's *_display objects (start_date_display, end_date_display, due_date_display, payment_date_display) — compact in tables, long in detail headers/cards, tooltip with the other calendar where supported; do not format dates for display from raw ISO strings when a display object exists.
- Overdue text: status/overdue cells show "Overdue by {days} days" / "{days} दिन नाघेको" via the catalogue when overdue.
Behaviour: switching calendar or language never changes stored data and never saves a form; after switching, the current view re-renders with dates in the new calendar; newly picked dates in either calendar produce the same AD value; all new strings from labels.py / catalogue (EN+NE); calls off the UI thread; no floats.

### Phone (apps/mobile) — minimal for this phase
No new screens (due/payment screens are Phase 14). Only: the phone keeps using its existing screens; if a date is shown on the phone today (pairing code expiry etc. is time, not date), leave it; the phone will adopt the picker and calendar switch with the real screens in Phase 14. Do not add phone date pickers now. Confirm nothing breaks in the phone build/tests.

## 5. Out of scope — do not build
Phone dues/payments/reading screens, phone calendar picker, sync, review items (Phase 14); dashboard, reminders, reports, PDF/XLSX reports (Phase 15); Devanagari digits (CAL-05 out of v1); changing stored dates or adding DB columns/migrations (no schema change: only the settings row `calendar`); changing the rent-month/due rules; accepting BS text for list filters or `bs_year`/`bs_month` integer fields; editing GLOSSARY.md / DECISIONS.md / REQUIREMENTS.md (Agent 1 only); new packages or major UI redesign; changing receipt layout beyond the date line wording.

## 6. Tests and checks
- rentcore: test_bs_calendar_official.py (S5) + test_bs_calendar_format.py + existing tests; backend: test_calendar_api.py + all existing tests; message coverage test must pass with the new keys; phone pure tests unchanged or updated only if a label key changed; desktop pure tests unchanged.
- python -m pytest -q from the repo root: all pass; paste the summary and new-test counts; paste the official-data test result and counts (pairs, years, months checked).

Manual walk (you do; paste one line per step; try both languages where text appears):
- Start backend + desktop; log in. Header shows वि.सं. | ई.सं. (or BS | AD in English); Settings → General shows Calendar = BS (default). Login not required for checking: default setting value "bs".
- Fresh start: dates in Properties/Agreements/Dues/Payments show in BS (compact in tables, long in details); tooltips (where supported) show the other calendar.
- Start agreement: BS picker opens with current BS year/month; try Mangsir: day grid shows only 1..real length (≠ 31); try a 29-day month: day grid stops at 29; pick a date (e.g. Baishakh 1, 2082) -> field shows "1 Baishakh 2082" / "1 बैशाख 2082"; Save -> agreement detail shows the same in BS and the stored AD is 2025-04-14; the start-month due date follows the D-09 rule.
- Switch header to ई.सं. (AD) one tap: all screens re-render with AD dates, no restart, no data change; open the same agreement → AD dates match the BS ones. Switch back.
- Terminate dialog: pick an AD date in AD mode and a BS date in BS mode → same stored value appears in both displays.
- Payments: record a payment with a BS date (e.g. Mangsir 25, 2082) -> receipt year 2082 (e.g. 2082-00xx), payment shows 2082-08-25 / 2025-12-11 in the two calendars; payment history date filters work from both modes.
- Overdue wording: with RENTAPP_FAKE_TODAY set to Mangsir 8 2082 (compute the AD date with bs_to_ad) and a due day 5: dues row shows 3 days overdue in both languages ("Overdue by 3 days" / "3 दिन नाघेको").
- Receipt PDF: open one payment's receipt in ne and en: date line shows both calendars (BS first), values correct.
- Settings: PUT calendar "ad" via Settings dropdown -> saved; restart backend+desktop -> still AD after login.
- Try invalid input via /docs (as user with a token): POST /agreements with start_date_bs day 32 -> 400 BS_DATE_INVALID; with both start_date_ad and start_date_bs -> 422; year 2069 -> 400 BS_DATE_OUT_OF_RANGE.
- Update docs; commit with message "Phase 13: verified BS calendar, BS/AD picker, calendar switch and date display"; working tree clean; no build output, .env or data committed. Paste: S5 result (pairs/years checked, sources), S6 note, test summary, manual walk lines.

## 7. Acceptance criteria (Agent 1 will check each)
- S5 PASS recorded with official data files (>=40 pairs, every year 2070..2100 month lengths, sources named) and tests; no mismatch hidden; S6 note recorded. If S5 failed, the phase stops for an Agent 1 decision instead of shipping a mismatch.
- rentcore helpers per §4 (weekday names, AD month names, formatters, parser, valid-day helpers) with tests; nepali-datetime still imported only in bs_calendar.py.
- `calendar` setting whitelist/default/validation/GET/PUT/login summary; invalid value refused.
- API accepts *_bs alternatives (agreements start, terminate end, payments date) with exactly-one rule, validation, conversion and unchanged AD rules/responses; date_display fields on the listed responses; /calendar/today shape; BS_DATE_INVALID mapped 400 and in the catalogue; all new keys in both languages; coverage test passes.
- Receipt date line shows both calendars in both languages and correct BS values.
- Desktop: date_field.js-equivalent component (date_field.py) with BS/AD modes and real month lengths; one-tap calendar switch in the header + Settings dropdown, no restart, saved, restored; all date fields replaced; BS month dropdowns use language-aware names; dates displayed from *_display in compact/long form with tooltips; overdue wording via catalogue; all strings from the catalogue (both languages); no floats.
- Manual walk recorded; all tests pass; docs updated; no Agent 1 document changed by Agent 2; commit exists.
- Decisions recorded for Agent 1: unknown-lang fallback in formatters; "today" source for the AD picker; keyword choice for typed input (added or skipped); /calendar/today final shape; source(s) of official data; any edge decision you had to make.

## 8. Out-of-scope edits
Do not change: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, docs/phases/*, lessons/*, scripts/*, migrations (any), business rules in backend services other than date resolution and the settings whitelist, rentcore money/rules semantics (bs_calendar additions allowed), receipt layout beyond the date line, existing error codes, existing API response field names (only additions), Phase 12 catalogue mechanics (add keys only), phone screens.

## 9. Commands you may run
Repo root with .venv active: python -m pytest -q (incl. the S5 test), python scripts/backup_dev.py, python scripts/run_backend.py [--lan] (stop before finishing), python scripts/check_env.py, git ... . apps/desktop: $env:RENTAPP_EXTERNAL_BACKEND="1"; flet run (stop before finishing). apps/mobile: flet run or existing pure tests only (do not spend time on an APK build in this phase unless it fails tests). Do not touch rentdb; do not push or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections; "none" where it applies) with exact outputs: S5 result and counts + data sources, S6 note, pytest summary and new-test counts, the /calendar/today shape, list of new catalogue keys (both languages present), manual walk result lines, and any edge decision you had to make. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md (for example an official-data mismatch in S5, or missing official data), stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### Three layers around one stored date

```
DATABASE                         API / SERVICES                          SCREENS / PAPERS
one AD date (DATE)  ◄── store ─  *_ad (existing)    ──► date_display  ──►  BS view (default): "25 Mangsir 2082"
e.g. 2025-12-11     ── read ──   *_bs input forms   ──►  ad, bs{...},       AD view (switch):    "11 December 2025"
(never a BS date)                (converted at the       bs_label_en/ne,   tooltip: the other calendar
rent month: (2082, 8)            boundary, then        ad_label_en/ne,    receipts: both calendars, BS first
integer pair, the                the normal AD rules   weekday_en/ne)
rent period)                     run unchanged)
```

- Stored dates are always AD (D-08). Changing the display (`calendar` setting) never writes to the database.
- A date picked in BS is converted to AD by the picker before sending (`*_ad`), and the API also accepts `*_bs` and converts with the same facade. Either way the stored value is the same AD date.
- `date_display(d)` is the single builder of the display helper object; add fields to it once, and every response gains them.

### The official-data test (spike S5), in words

```
packages/rentcore/tests/data/bs_month_lengths_2070_2100.csv    (official month lengths, 31 rows + header comments)
packages/rentcore/tests/data/bs_known_pairs.csv                (>= 40 official BS<->AD pairs)
        │
        ▼
test_bs_calendar_official.py
   for each pair: ad_to_bs(ad) == (y, m, d) and bs_to_ad(y, m, d) == ad
   for each year:  bs_month_lengths(year) == row; all 29..32; sum in {365, 366}
   for each month: bs_month_start == bs_to_ad(y, m, 1);
                   bs_month_end   == bs_to_ad(y, m, last real day);
                   next month's start == this end + 1 day
   invalid days / out-of-range years are refused
   → any mismatch: STOP, report exact rows to Agent 1 (do not edit the data to fit)
```

S5 PASS means the library (through the facade) matches official published data for every month and every checked pair. S6 is about the library's maintenance: the version is pinned, the risk is one maintainer, and `bs_calendar.py` is the single file to swap if that ever becomes a problem.

### The BS picker (desktop, pure logic part)

```python
from datetime import date

from rentcore.bs_calendar import (
    BS_MONTH_NAMES_EN, BS_MONTH_NAMES_NE, ad_to_bs, bs_days_in_month, bs_to_ad, bs_today,
)

def day_numbers(year: int, month: int) -> list[int]:
    """Only real BS days are offered: 29, 30, 31 or 32 depending on the month."""
    return list(range(1, bs_days_in_month(year, month) + 1))

def pick_to_ad(year: int, month: int, day: int) -> date:
    """The picked BS day becomes the stored AD date."""
    return bs_to_ad(year, month, day)

# e.g. pick Baishakh 1, 2082 -> date(2025, 4, 14)
# selected BS date shown in the field: "1 बैशाख 2082" (ne) / "1 Baishakh 2082" (en)
# tooltip / AD view: "14 April 2025" / "14 अप्रिल 2025"
```

`ad_to_bs(picked_ad)` supplies the year/month/day defaults when the field already has a value. The month names come from `BS_MONTH_NAMES_NE/EN` selected by the active language; the AD dialog uses `AD_MONTH_NAMES_NE/EN`.

### The calendar switch (same pattern as the language switch)

```
Header control: [ वि.सं. | ई.सं. ]   (or BS | AD when the UI language is English)
  -> on change(calendar):
        state.calendar = "ad" | "bs"
        api_client.update_settings({"calendar": calendar})   # saved on the server
        show(state.current_view)                             # same view, dates re-rendered
  Login answers with settings summary {language, calendar} -> state restored next time.
  Stored data untouched: only the display helpers decide what text is shown.
```

### Receipt date line (both calendars, BS first)

```
ne:  मिति: 2082-08-25 (वि.सं.) / 2025-12-11 (ई.सं.)
en:  Date: 2082-08-25 (BS) / 2025-12-11 (AD)

payment_date_ad = 2025-12-11  ->  ad_to_bs -> 2082-08-25  ->  format_bs_compact -> "2082-08-25"
The BS part is checked in a test against the conversion; the labels come from rentcore.messages.
```

### Overdue display (RENT-06)

```
due_date_ad = 2025-11-21 (Mangsir 5, 2082), today_ad() = 2025-11-24 (Mangsir 8, 2082)
overdue_days = (2025-11-24 − 2025-11-21).days = 3
ne: "3 दिन नाघेको"      en: "Overdue by 3 days"      (Western digits; catalogue key with {days})
```

### Error codes added or changed in this phase

| Code | HTTP | When |
|---|---|---|
| `BS_DATE_INVALID` | 400 | A BS date that is not real (bad day, unknown month name, unreadable text) |
| `BS_DATE_OUT_OF_RANGE` | 400 | BS year outside 2070–2100 (existing code; now also returned for `*_bs` inputs) |
| `VALIDATION_ERROR` | 422 | Both or neither of the AD and BS forms were sent for a date field (`params` names the fields) |

**Safe to change yourself:** dialog sizes, day-grid button sizes, tooltip wording, which fields use compact or long form, column widths, ordering of buttons in the picker.
**Do not change without understanding:** the official-data test (never edit data to fit the library), `bs_calendar.py` as the only library import, stored-dates-are-AD, the exactly-one rule for `*_ad`/`*_bs`, `date_display` key names, the `calendar` default `"bs"`, the "both calendars, BS first" rule on receipts, and the switch-without-restart re-render pattern.

---

## G. Execution instructions

| Terminal | Folder | Command | Success |
|---|---|---|---|
| S5 test | `<repo>` | `python -m pytest packages/rentcore/tests/test_bs_calendar_official.py -v` | all pass; counts printed |
| tests | `<repo>` | `python -m pytest -q` | all passed |
| 1 — backend | `<repo>` | `python scripts/run_backend.py` | HTTPS 8443 ready |
| 2 — desktop | `apps/desktop` | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens; login works |

Demo date tip: `$env:RENTAPP_FAKE_TODAY="2025-11-24"` (PowerShell) is Mangsir 8, 2082 — with a due day 5, the dues row shows 3 days overdue. Clear it afterwards (`Remove-Item Env:RENTAPP_FAKE_TODAY`).

Walk-through to repeat yourself:
1. Start backend + desktop; log in. Header: `वि.सं. | ई.सं.` (Nepali) / `BS | AD` (English). Settings → General: Calendar = BS (default).
2. Dues and Payments tables show dates compact in BS (e.g. `2082-08-25`); agreement detail and payment detail show long BS dates (`25 मंसिर 2082` / `25 Mangsir 2082`).
3. Start agreement: open the date field → BS picker: year 2082, month मंसिर → day grid offers only real days (e.g. 1..30). Switch month to a 29-day month → the grid stops at 29. Pick a day → the field shows it in BS. Save → the agreement detail shows the same date in BS; in AD mode it shows the matching AD date.
4. Tap ई.सं. (AD) in the header: every screen re-renders with AD dates, no restart. Open the same agreement → the dates are the same day in AD. Tap वि.सं. → back to BS. Stored data is unchanged.
5. Terminate dialog: pick an end date in BS mode; switch to AD and reopen the agreement → same date in AD.
6. Record payment: pick Mangsir 25, 2082 in the BS picker → Save → receipt number year 2082 (e.g. `2082-0005`), payment detail shows `2082-08-25` (BS) and `2025-12-11` (AD). Open the receipt (ne and en) → date line shows both calendars, BS first.
7. Payment history: use the date-range filter in BS mode → results match the same range picked in AD mode.
8. Overdue: stop the backend, start it with `RENTAPP_FAKE_TODAY=2025-11-24` (Mangsir 8, 2082), open Dues for Mangsir 2082 with a due day 5 → `3 दिन नाघेको` (ne) / "Overdue by 3 days" (en).
9. /docs: with a token, POST an agreement with `start_date_bs` day 32 → `400 BS_DATE_INVALID`; with both `start_date_ad` and `start_date_bs` → `422 VALIDATION_ERROR`; with year 2069 → `400 BS_DATE_OUT_OF_RANGE`.
10. Restart backend + desktop → the calendar choice (BS or AD) and language are remembered.

Stopping/restarting: Ctrl+C both terminals; start the backend first.

**Common errors and fixes**

| What you see | Cause | Fix |
|---|---|---|
| `BS_DATE_INVALID` from a form | A day that does not exist in the chosen BS month (e.g. 31 in a 30-day month) or bad typed text | Pick the day from the grid (the picker should never offer it); check `parse_bs_date` input |
| Picker offers day 31 for every month | The grid uses a fixed 31 instead of `bs_days_in_month(year, month)` | Rebuild the grid on every year/month change from `bs_days_in_month`; report if helper is bypassed |
| Dates show one day off in BS | A conversion done twice or by day arithmetic (`+30`) | Use `bs_calendar` functions only; never add days to get months |
| A receipt BS date differs from the screen | The receipt builds the BS date from something other than the converted payment date | Use `ad_to_bs(payment_date_ad)` and `format_bs_compact`; test covers it |
| `S5` test fails at one year/month | The library and the official table disagree | Stop and report the exact row(s) and sources to Agent 1; do not edit the official data |
| `calendar` setting refused | Value not "bs"/"ad" | Send "bs" or "ad"; 400 `INVALID_SETTING_VALUE` otherwise |
| Switch changes the header but not the dates | View not re-rendered or view formats raw ISO strings instead of `*_display` | Re-render via `show(current_view)`; display from `*_display` objects |
| Picker "Today" wrong near midnight | Using `date.today()` on the PC instead of the server's Nepal today | Use `GET /calendar/today` (cached in state) for "today"; report if `date.today()` is used for business defaults |

---

## H. Testing and verification checklist

**Spike S5 / S6 (record in handover)**
- [ ] Official files committed: month lengths for 2070–2100 and ≥40 date pairs; sources named in the headers.
- [ ] S5 tests pass: all pairs both ways; all month lengths; all month starts/ends; invalid days and out-of-range years refused. Counts pasted (pairs, years, months).
- [ ] S6 note recorded (pinned version, maintenance risk, swap point).

**Automated**
- [ ] `python -m pytest -q` from `<repo>`: all pass (rentcore + backend + phone pure tests); paste summary and new-test count.
- [ ] Format/parse tests in both languages for BS and AD; weekday names; valid-day helper; `parse_bs_date` cases.
- [ ] API: `*_bs` inputs convert and store the right AD; exactly-one rule; invalid day/year errors; date_display shapes; `calendar` setting; receipt BS date conversion; overdue_days 3 example.
- [ ] Message coverage test passes with the new keys.

**Functional (desktop, both languages)**
- [ ] Default calendar is BS; dates in tables compact BS, details long BS; tooltips show the other calendar where supported.
- [ ] BS picker: years 2070–2100, month names in the active language, day grid = real month lengths (check a 29-, 30-, 31- and 32-day month), Today/Cancel/Select work; picked value shown in BS; stored value is AD.
- [ ] AD picker (after switching): same day grid logic with AD months; picked value in AD; stored value AD.
- [ ] Header switch `वि.सं. | ई.सं.` and Settings Calendar dropdown; switching re-renders without restart; saved; restored after restart/login; data unchanged.
- [ ] Start agreement, terminate dialog, record payment, payment history date range all use the new field; BS month dropdowns (dues/readings/rent change) use language-aware month names.
- [ ] Overdue wording with the fake-today example: "Overdue by 3 days" / "3 दिन नाघेको".
- [ ] Receipt PDF: date line shows both calendars, BS first, correct values, in ne and en.

**Negative**
- [ ] API: BS day 32, real-day overflow, month 13, year 2069/2101 → 400 with `BS_DATE_INVALID` / `BS_DATE_OUT_OF_RANGE`; both/neither date forms → 422 with the field names in `params`.
- [ ] Picker never offers an impossible day; changing month after picking day 30 clears or adjusts the day (no stale invalid selection).
- [ ] `PUT /settings {"calendar": "xx"}` → 400 `INVALID_SETTING_VALUE`.
- [ ] A BS future date for a payment or an end date in the future → the normal AD-rule errors (`PAYMENT_DATE_IN_FUTURE`, `END_IN_FUTURE`).

**Regression**
- [ ] Phase 12 language switch still works alongside the calendar switch in both directions (no restart, both remembered).
- [ ] Payments, receipts, dues, readings, discounts, agreements, devices, pairing still work; existing AD entry via /docs still works.
- [ ] Phone build/pure tests unaffected (pair/login/home still work).
- [ ] `python scripts/check_env.py` ALL GOOD; `python scripts/backup_dev.py` works; take a backup after the phase.
- [ ] `git status` clean; Phase 13 commit present; official data files committed; no build output, `.env` or data committed.

---

## I. Completion gate

- [ ] Section H ticked with evidence (S5 counts and sources, S6 note, automated summary, manual walk lines).
- [ ] Handover has all 10 sections plus: S5 PASS with counts/sources; S6 note; formatter unknown-lang fallback; "today" source for the AD picker; typed input added or skipped; `/calendar/today` final shape; new catalogue keys list; any edge decision.
- [ ] Agent 1 verifies: official-data test present and genuine (sources named; not copied from the library); facade still the only library import; `calendar` setting rules; `*_bs` inputs + exactly-one rule and unchanged AD rules; `date_display` fields; receipt date line both calendars; desktop picker uses real month lengths and language-aware month names; switch without restart; no SQL/date logic in UI beyond display helpers; all strings in the catalogue; coverage test passes.
- [ ] Local commit exists; Agent 1 verdict DONE; PHASE_PROGRESS updated; S5/S6 results recorded in DECISIONS.md by Agent 1 (D-15-style note) and risk §14 outcome noted.
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. Why does the app store only AD dates but keep rent months as BS integer pairs?
2. What exactly does spike S5 prove, and why must the official data not be edited when a test fails?
3. A user picks Baishakh 1, 2082 in the picker. Describe the path from the tapped day to the stored value and to what is shown when the calendar switch is later set to AD.
4. Why does the BS picker ask the calendar facade for the number of days instead of showing 1–31?
5. What happens when an API request sends both `start_date_ad` and `start_date_bs`? What error shape tells the client what to fix?
6. Give the checklist for "overdue by 3 days" (due day 5, today Mangsir 8) and say where the number comes from.
7. Which parts of this phase are tested automatically, and which parts are checked by hand?

Self-check answers:
1. AD is one unambiguous storage format for every date (D-08); rent periods are BS months, which are naturally a pair of integers (year, month) used for generation, labels and ordering; the date inside a month (due date) is computed by converting BS day N of that month to AD.
2. It proves the pinned calendar library (through the facade) matches official published data: at least 40 BS↔AD pairs both ways and the real month lengths of every month from BS 2070 to 2100, with month starts/ends consistent. Editing the data to fit the library would make the test meaningless and could give wrong due dates/overdue counts to real tenants; a mismatch is an Agent 1 decision (another engine behind the same facade or a documented fix).
3. Tap day 1 in month Baishakh 2082 → picker computes `bs_to_ad(2082, 1, 1)` = 2025-04-14 → form sends `start_date_ad: "2025-04-14"` (or `start_date_bs` and the server converts the same way) → stored AD date 2025-04-14. Later, with the calendar switch on AD, the screen shows `2025-04-14` / "14 April 2025" from `date_display`; with BS it shows "1 Baishakh 2082". The stored value never changed.
4. Because BS months have 29, 30, 31 or 32 days depending on the year and month; showing 1–31 would offer days that do not exist (and the API would refuse them anyway). The facade's `bs_days_in_month(year, month)` gives the real count.
5. It is refused with 422 `VALIDATION_ERROR` and `params` naming the two fields (both or neither must not happen — exactly one form is required). The client removes one of the fields and retries.
6. The due date is Mangsir 5, 2082 = 2025-11-21 AD; fake today Mangsir 8, 2082 = 2025-11-24 AD; `overdue_days = (2025-11-24 − 2025-11-21).days = 3`; the screen shows the catalogue text "{days} दिन नाघेको" or "Overdue by {days} days" with Western digits. The number comes from real AD day subtraction in the ledger service (RENT-06).
7. Automatic: official pairs and month lengths, formatter/parser helpers, valid days, `*_bs` API conversion and errors, `date_display` shapes, the `calendar` setting, receipt BS date conversion, overdue_days example, message coverage. By hand: the picker dialog interaction (grid, buttons, look in both languages), the one-tap switch re-rendering every screen, tooltips, receipt visual date line, and the read/enter flow across screens.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** S5 result with counts and data sources; S6 note; pytest summary and new-test counts; `/calendar/today` final shape; list of new catalogue keys; manual walk result lines; any edge rule you decided.

**Files to preserve and pass forward:** `packages/rentcore/rentcore/bs_calendar.py` (with formatting/parsing helpers and names), `packages/rentcore/tests/data/` (official tables), the official tests; `backend/app/services/dates.py` and the `*_bs` input handling; the `calendar` setting; desktop `src/components/date_field.py`, the header calendar control, and updated views; `docs/API_DOCUMENTATION.md`, `docs/DEVELOPMENT_SETUP.md`; dev data.

**What Phase 14 needs from you:** working BS/AD picker and display helpers, `date_display` on dues and payment payloads, the `calendar` and `language` settings in the login summary and on `GET /settings` (the phone reads them), the catalogue keys for phone texts and status/overdue wording, and the pure `rentcore.bs_calendar` helpers (the phone includes rentcore). Phase 14 adds the real phone screens working offline (dues with breakdown, enter reading, record payment), the sync queue with `client_uuid` de-duplication, the desktop "needs review" list, sync status on both sides and the phone calendar/language switch on the real screens (spike S7: one "server today").
