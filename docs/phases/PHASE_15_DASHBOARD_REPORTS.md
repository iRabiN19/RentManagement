# Phase 15 — Dashboard, Reminders and Reports

Requirements: **DASH-01**, **NOTIF-01**, **NOTIF-02**, **NOTIF-03**, **REP-01**, **REP-02**, **REP-03**, **REP-04**, **REP-05**, **REP-06**, **CHG-07** (reports), **GEN-06** (both calendars on papers), **LANG-02/03** (report labels in both languages), **SET-01** (remind_days; landlord block), **D-32**, **D-33**, **D-35**.
No migration, no phone change. One new package on the PC: `openpyxl` (backend only). PDF export reuses the font + shaping helper from Phase 11.
Both languages and both calendars work on these screens (Phases 12–13).
Estimated time: 12–16 hours.

---

## A. Phase overview

**What is built:** the owner's daily screen and the four reports, in both languages, on screen, as PDF and as Excel. Every number comes from the same dues and payments data — nothing is stored twice.

Backend (FastAPI + services + SQLAlchemy, tested):
- **Dashboard read model** — `GET /api/v1/dashboard?bs_year=&bs_month=` (default: current BS month; calls `ensure_dues()` first). Returns one JSON object:
  - **cards:** `properties` (active count), `units` (active count), `occupied` (units with an active agreement), `vacant` (`units − occupied`), `expected_total` (Σ `billed` of that month's dues), `expected_charges` `{rent, electricity, water, waste}` (Σ of each line of that month's dues), `collected_total` (cash collected in that BS month — see the definitions below), `discounts_total` (Σ non-void discounts on that month's dues), `outstanding_total` (Σ balance of **all** dues with balance > 0, any month), `overdue_total` (Σ balance of all overdue dues), `readings_pending` (count of that month's dues with `reading_pending`).
  - **monthly_summary (NOTIF-03):** `{bs_year, bs_month, month_label_en, month_label_ne, collected, outstanding, unpaid_months}` where `outstanding` = Σ balance of that month's dues and `unpaid_months` = count of that month's dues with balance > 0.
  - **due_soon (NOTIF-01):** dues with balance > 0, not overdue, `0 ≤ due_date_ad − today ≤ remind_days` (from Settings), ordered by due date: `{rent_due_id, agreement_id, tenant_id, tenant_name, unit_label, property_name, month_label_en, month_label_ne, due_date_ad, due_date_display, balance, days_until_due}`.
  - **overdue (NOTIF-02):** dues with balance > 0 and `today > due_date_ad`, ordered by overdue days desc then due date: same fields plus `overdue_days`. In-app only (no push, NOTIF-04 out of v1).
  - **recent_payments:** the 10 latest non-void payments: `{payment_id, receipt_no, payment_date_ad, payment_date_display, tenant_name, unit_label, total_amount}`.
  - **charges_by_property:** optional small list for the month: `{property_id, property_name, expected, collected}` — include it if cheap; state the final shape.
- **Four reports, each in three formats** (`json` default, `pdf`, `xlsx`) with `lang=ne|en` and `calendar=bs|ad` (both default from Settings):
  1. **REP-01 Monthly collection report** — `GET /api/v1/reports/monthly?bs_year=&bs_month=&format=&lang=&calendar=`:
     - `period` (BS year/month + month labels + start/end AD dates), `generated_at` (UTC ISO), `lang`, `calendar`;
     - `totals`: `expected`, `collected`, `collected_split {rent, electricity, water, waste}`, `discounts`, `outstanding`;
     - `payments`: non-void payments dated inside that BS month: `{receipt_no, payment_date_ad, payment_date_display, tenant_name, unit_label, property_name, total_amount, allocations: [{month_label, amount}]}`;
     - `dues`: every due of that BS month: `{tenant_name, unit_label, property_name, month_label, rent_amount, electricity_amount, electricity_units, electricity_rate, water_amount, waste_amount, opening_applied, billed, discounts_total, paid_total, balance, status, reading_pending, overdue_days}`; rows with balance > 0 are the "unpaid / partly paid months" list (the PDF/XLSX splits the table into paid and unpaid sections or marks the status column — state which).
  2. **REP-02 Outstanding dues list** — `GET /api/v1/reports/outstanding?bs_year=&bs_month=&format=&lang=&calendar=` (default current BS month): all dues with balance > 0 whose due date is in the chosen BS month **or earlier** (so opening balances and earlier unpaid months are included), ordered by `overdue_days` desc, `due_date_ad` asc, tenant name; rows: tenant, phone, property, unit, month label, due date, billed, discounts, paid, balance, overdue_days (0 when not yet overdue), status; `totals {balance, count, overdue_total}` and a note of the cut-off month.
  3. **REP-03 Tenant payment history** — `GET /api/v1/reports/tenants/{tenant_id}/history?format=&lang=&calendar=`: tenant profile; every agreement (all agreements, active and terminated) with facts (unit/property, start date, end date if terminated, rent, due day, deposit, charges, opening direction/amount/note); for each agreement: the full ledger (all dues in month order with breakdown, discounts, paid, balance, status), the discounts list (incl. voided, reason, who, when), the payments list (receipt number, date, total, method, note, received by, voided info, allocations with month labels); running totals (`billed`, `discounts`, `paid`, `balance`) that match the agreement ledger and the desktop agreement detail; overall summary across agreements. 404 `TENANT_NOT_FOUND`.
  4. **REP-04 BS-year summary** — `GET /api/v1/reports/yearly/{bs_year}?format=&lang=&calendar=`: 12 rows Baishakh…Chaitra, each `{bs_month, month_label_en, month_label_ne, collected, collected_split {rent, electricity, water, waste}, discounts, outstanding}` plus `total` (sums); `by_property`: rows per property with `{property_name, collected, discounts, outstanding, total}`; `year_total` equals the sum of the 12 monthly rows **and** equals the sum of the 12 monthly reports for the same BS year (tested).
- **Definitions used everywhere (recorded as D-32 and D-35; keep them in one service module):**
  - **Expected (month M)** = Σ `billed(due)` over dues with `(bs_year, bs_month) = M`. `billed` includes `opening_applied`; electricity is 0 while reading pending.
  - **Collected (month M)** = Σ `total_amount` of non-void payments whose `payment_date_ad` lies between `bs_month_start(M)` and `bs_month_end(M)` (cash received in that month, by payment date, not by due month).
  - **Collected split (rent / electricity / water / waste)** = for each allocation of those payments, look at its due: `collected_on_due = min(paid_total(due), billed(due) − discounts_total(due))`; split `collected_on_due` across the due's rent, electricity, water and waste lines in proportion to those four line amounts, to the paisa, with the rounding remainder added to the last line with a non-zero amount (largest-remainder method; if the four lines are all zero — impossible in practice — put everything under rent). `opening_applied` and discounts are not part of the split. One shared helper `split_collected(due)` in `services/ledger_split.py` (or inside `services/reports.py`) used by monthly, yearly and dashboard; tested with Sita's 9,000 / 750 / 500 / 300 example.
  - **Discounts (month M)** = Σ non-void discounts on dues of month M (monthly report, yearly row, dashboard card).
  - **Outstanding (monthly report, yearly row, dashboard monthly summary)** = Σ balance of dues of month M as of today.
  - **Outstanding total (dashboard card)** = Σ balance of all dues with balance > 0 (any month). **Overdue total** = Σ balance of dues with status `overdue`.
  - **Yearly rows:** collected / collected_split / discounts / outstanding exactly as above per month; yearly `total` = sum of the 12 rows; `by_property` attributes each payment's collection to the property of the agreement of the dues it paid, and discounts/outstanding to the property of the due's agreement.
- **Report renderers:**
  - **JSON** — the dicts above, money as 2-decimal strings, dates ISO AD plus the `date_display` objects already used by the API.
  - **PDF (REP-05)** — `backend/app/pdf/reports.py` using the Phase 11 shaping helper and bundled Noto Sans Devanagari: A4 (landscape for wide tables if needed), header with report title (`report.<type>.title`), period line (BS month label or BS year; "as of" date), landlord name/address from Settings, `generated_at`; money via `rentcore.money.format_money(value, lang)` (lakh grouping, no decimals for whole rupees); dates in the chosen calendar (`bs` → compact `2082-08-25` or long; `ad` → `2025-12-11` / long — choose compact in tables, long in headers, state it); voided rows marked `VOID`/`अमान्य`; totals rows bold; page footer with page numbers optional. Labels from the `report.*` catalogue keys in both languages (Nepali default).
  - **XLSX (REP-06)** — `backend/app/pdf/`-style module `backend/app/xlsx/reports.py` with **openpyxl**: one sheet per report, name from the report/catalogue (≤ 31 characters); top rows: title, period, generated line; a header row with column names from the catalogue in the chosen language; data rows; **money and counts written as numbers** (float of the 2-decimal `Decimal`, `number_format = '#,##0.00'` for money, integer for counts) — never as text; a totals row using Excel `SUM(...)` formulas over the data range so sums recalculate in Excel; dates as text in the chosen calendar (compact); freeze the header row and set sensible column widths; no merged cells over data.
  - **Response:** `format=json` → JSON; `format=pdf` → `application/pdf` with `Content-Disposition: inline; filename="<type>_<period>_<lang>.pdf"`; `format=xlsx` → `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` with `attachment; filename="<type>_<period>_<lang>.xlsx"`. Unknown format → 400 `INVALID_REPORT_FORMAT`; invalid lang/calendar → 400 `INVALID_SETTING_VALUE`-style or 422 (state which; prefer 400 `INVALID_REPORT_FORMAT` for format and 422 for lang/calendar values not in en/ne, bs/ad); BS out of range → 400 `BS_DATE_OUT_OF_RANGE`; tenant unknown → 404 `TENANT_NOT_FOUND`. All routes require auth.
  - **Settings default:** `lang` defaults to the `language` setting, `calendar` to the `calendar` setting; the desktop sends its current choices.

Desktop (Flet):
- **Dashboard page** (real; replaces the placeholder; nav item "Dashboard" first):
  - Header: title, BS month selector (reuse the BS month field), Refresh button; "as of" today label (from the API).
  - Cards grid: Properties, Units (occupied / vacant shown inside the Units card or separate cards), Expected this month, Collected this month, Discounts, Outstanding total, Overdue total, Readings pending. All money via the existing display format, brand `रु.`/`Rs`.
  - **Due soon (within N days)** list with tenant · unit · month · balance (tap opens the agreement ledger or the due detail); **Overdue** list with days overdue wording (`{days} दिन नाघेको` / "Overdue by {days} days") and balance; **Monthly summary** block (collected, outstanding, unpaid months count); **Recent payments** list (receipt no, date, tenant, amount; tap opens payment detail); **Charge totals this month** (rent, electricity, water, waste). Empty states when nothing is due soon/overdue.
  - Links: buttons to open the monthly report for the selected month, and to "Needs review" when the open count is above zero.
- **Reports page** (real; replaces the placeholder):
  - Left/top: report type selector (Monthly collection / Outstanding dues / Tenant history / BS-year summary).
  - Controls per type: BS month field (monthly, outstanding), BS year selector 2070–2100 (yearly), tenant search field (tenant history) — reuse the Phase 9 tenant search or a dropdown over tenants; export options: Language (Nepali / English, default current), Calendar (BS / AD, default current); buttons: **Show** (loads JSON and renders a readable on-screen table: same columns as the export; money formatted; status words from the catalogue), **Export PDF**, **Export Excel** (fetch bytes, save to the app data folder under `reports/`, open with the system viewer like receipts; show the saved path on failure).
  - The on-screen table for each report family: monthly (totals cards + payments table + dues table), outstanding (totals + list), tenant history (profile + per-agreement dues/payments/discounts with running totals), yearly (12-month table + by-property table + totals). Keep tables scrollable; long text wrapped.
  - Error states: offline banner, mapped error messages, busy indicator while loading (off-thread).
- Shell: Dashboard and Reports real (placeholders gone); Needs review nav from Phase 14 stays with its badge.
- All new strings (cards, report titles, column headers, buttons, empty states, `report.*` labels are in the catalogue already; desktop screen labels also in the catalogue) in both languages; coverage test passes.

**Why this phase is necessary:** the owner needs one glance each morning (who is due, who is late, what came in this month) and papers for the year end and for tenants. Both come from the same ledger that dues and payments already use, so numbers reconcile by construction and are checked by tests.

**After this phase you can:** open the Dashboard and see today's picture for any BS month; see due-soon and overdue lists and the monthly summary; run each report on screen; export any report to PDF (Nepali or English, BS or AD dates) and to Excel with numbers that add up; and open the exported files from the app.

---

## B. Learning objectives

### 1. A read model over the same ledger (no second truth)

- **Meaning:** a dashboard and reports are **views** of data that already exists: dues (billed, discounts, paid, balance, status), payments and discounts. Nothing is stored for them. One service module computes the numbers once (the "definitions" block), and the dashboard, the monthly report and the yearly summary all call it, so they cannot disagree — and a test compares them.
- **Where used:** `backend/app/services/reports.py` (shared helpers), `api/dashboard.py`, `api/reports.py`.
- **Compare:** SQL views or Laravel query classes reading the ledger; a Vue dashboard component that only formats API numbers.

### 2. Cash collected vs money owed: two clocks

- **Meaning:** "expected" is about the **month the bill belongs to** (dues of Mangsir); "collected" is about the **day the cash arrived** (payments dated in Mangsir). An advance payment for Poush made in Mangsir counts in Mangsir's collected but reduces Poush's balance. Reports state both clearly so nobody thinks money is missing.
- **Where used:** monthly report, yearly rows, dashboard cards; explanatory labels in the report headers (`report.monthly.collected_note` etc.).
- **Compare:** accounting reports: accrual vs cash basis; here shown side by side in one page.

### 3. Splitting collected money across charge lines

- **Meaning:** a payment reduces a month's combined balance, not individual lines. To show "collected split rent / electricity / water / waste", each due's collected amount (`min(paid_total, billed − discounts)`) is divided across its rent, electricity, water and waste lines in proportion to those lines, with paise rounding handled by largest remainder so the parts always add up to the whole.
- **Where used:** `split_collected(due)`; monthly `collected_split`; yearly `collected_split`.
- **Compare:** allocating a shared cost by weights; the same "ring-fence rounding" trick as invoice line VAT.
- **Example:** Sita's due: rent 9,000, electricity 750, water 500, waste 300 (total 10,550), paid 10,000, no discount → collected 10,000 split: rent 8,530.81, electricity 710.90, water 473.93, waste 284.36 (sum = 10,000.00; exact values from the helper and its test).

### 4. One report data structure, three renderers

- **Meaning:** the service returns one dict per report. The JSON response is that dict. The PDF renderer and the Excel writer take the **same dict** and only lay it out. One place decides numbers; three places only present them. That is why the screen, the PDF and the Excel file always agree.
- **Where used:** `services/reports.py` → `pdf/reports.py`, `xlsx/reports.py`, API routes.
- **Compare:** a report object serialised to JSON, CSV and PDF in a backend; the template never computes totals.

### 5. Excel cells have types

- **Meaning:** Excel users sum columns. If money is written as text (`"10000.00"`), `SUM` gives 0. openpyxl writes numbers when you give it numbers: write `float(Decimal("10000.00"))` with a `#,##0.00` format, and totals as `=SUM(E2:E20)` formulas. Tests open the saved workbook and check the cell types and the sums.
- **Where used:** `backend/app/xlsx/reports.py`, `test_report_exports.py`.
- **Compare:** a CSV export where Excel guesses types — here we control it with a real workbook library.

### 6. PDF in two languages and two calendars, with shaped Devanagari

- **Meaning:** the same shaping helper from Phase 11 (uharfbuzz + embedded Noto Sans Devanagari) draws report text; labels come from the `report.*` catalogue keys; money uses the project's `format_money(lang)` (lakh grouping); dates use the chosen calendar. No HTML, no browser, no extra font.
- **Where used:** `backend/app/pdf/reports.py`; shared with receipts.
- **Compare:** server-side PDF generation with a template engine; here table layout is drawn directly, one helper for the hard part (shaping).

### 7. Reconciliation tests

- **Meaning:** the valuable tests for reports are not "the function runs" but "the numbers agree": dashboard cards equal the monthly report for the same month; the yearly total equals the sum of 12 monthly reports; the outstanding report lists exactly the dues with a balance; the tenant history matches the agreement ledger; the PDF is a PDF; the XLSX has numeric cells and correct sums. These tests catch the expensive mistakes.
- **Where used:** `backend/tests/test_dashboard.py`, `test_reports.py`, `test_report_exports.py`.
- **Compare:** finance "trial balance" checks in accounting systems; a Vue dashboard test comparing cards to the underlying API.

---

## C. Prerequisites

- Phase 14 is **Done**: sync and review items work; payments, discounts, readings and the ledger are reliable; both languages and both calendars work; devices show last sync.
- Dev data with a few months of history is useful for the walk (Sita and Hari agreements, readings, a payment, a discount). `RENTAPP_FAKE_TODAY` works for "today".
- `.venv` active; two-terminal dev start works; backup taken.

---

## D. Environment preparation

| Step | Folder | Command | Expected |
|---|---|---|---|
| 1 | `<repo>` | `.venv` active: `python scripts/check_env.py` | ALL GOOD |
| 2 | `<repo>` | `python -m pytest -q` | baseline passing |
| 3 | `<repo>` | `python scripts/backup_dev.py` | backup file printed |
| 4 | `<repo>` | `pip install openpyxl` | installed; Agent 2 pins it |
| 5 | `<repo>` (terminal 1) | `python scripts/run_backend.py` | HTTPS 8443 ready |
| 6 | `apps/desktop` (terminal 2) | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens; login works |

Only one new package: `openpyxl` (backend, pinned in `requirements.txt`). No migration, no phone change.

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 15 — Dashboard, reminders and reports)
Build the dashboard read model and endpoint (cards, due-soon, overdue, monthly summary, recent payments, charge totals), the four reports (monthly collection, outstanding dues, tenant payment history, BS-year summary) in JSON, PDF and Excel with language and calendar options, and the desktop Dashboard and Reports pages. Numbers must reconcile: dashboard = monthly report for the same month; yearly = sum of 12 monthly reports; tenant history = agreement ledger.

Requirements covered: DASH-01, NOTIF-01..03 (in-app on the desktop dashboard and phone home already has due soon/overdue from the snapshot), REP-01..06, CHG-07 (reports), GEN-06 (both calendars on papers), LANG-02/03, SET-01 (remind_days, landlord block), D-32, D-33, D-35. No push notifications (NOTIF-04 out of v1), no expenses/profit reports (REP-07 deferred), no migration, no phone screen change (phone home already shows due-soon/overdue from Phase 14), no new business rules.

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §5.4 (ledger rules), §6.1–6.2 (dashboard and reports endpoint map), §11.2–11.3 (calendar and language on papers), §14 (no new risk)
- docs/REQUIREMENTS.md: DASH-01, NOTIF-01..03, REP-01..06, CHG-02, CHG-07, RENT-02, RENT-06, DISC-01, PAY-05, GEN-05, GEN-06, SET-01
- docs/DECISIONS.md: D-22, D-28, D-29, D-31, D-32, D-33, D-35, W-02, W-03, W-07, W-08, W-11
- docs/GLOSSARY.md: sections 3, 4, 6, 8, 9 (status words, report headings, month names, date lines)
- docs/phases/PHASE_15_DASHBOARD_REPORTS.md sections B and F

Assumed state: Phases 0–14 Done. Backend has dues ledger services (items with billed, discounts_total, paid_total, balance, status, overdue_days, reading_pending, due_date_ad, month labels, money as 2-decimal strings), payments service (list filters, receipt numbers, void), discounts (non-void sums), rentcore.messages catalogue (en+ne; key coverage test), rentcore.money.format_money (lakh grouping), rentcore.bs_calendar (labels, formatting, month start/end), services/dates.py date_display, services/clock.py today_ad with RENTAPP_FAKE_TODAY, settings (language, calendar, remind_days, landlord_*, electricity_rate_per_unit), error handler localised; PDF helper backend/app/pdf/fonts.py (Noto Sans Devanagari + uharfbuzz shaping) and pdf/receipt.py as the reference for ReportLab use; desktop has shell with Dashboard and Reports placeholders, language + calendar switches, BS month field component, date_field, money display, api_client, labels via the catalogue; phone complete from Phase 14 (no change now).

## 3. Allowed dependencies (exact list, no others)
- Backend: openpyxl (latest stable; install into .venv, pin exact version with == in requirements.txt). Use the already-pinned reportlab + uharfbuzz for PDFs. Nothing else (no pandas, no xlsxwriter, no jinja2, no weasyprint).
- Desktop/phone: none.

## 4. Files to create or modify

### Backend — shared numbers (one place)
Create backend/app/services/reports.py (you may split the split helper into backend/app/services/ledger_split.py):
- month_range(bs_year, bs_month) -> (start_ad, end_ad) using bs_month_start/bs_month_end; validate BS year 2070..2100 and month 1..12 else RuleViolation("BS_DATE_OUT_OF_RANGE").
- Definitions exactly as §A of the phase file:
  * expected(month dues) = Σ billed(due);
  * collected(month) = Σ total_amount of non-void payments with payment_date_ad between start_ad and end_ad inclusive;
  * split_collected(due, paid_total) -> {"rent", "electricity", "water", "waste"}: base = collected_on_due = min(paid_total, billed − discounts_total) (>= 0); weights = the due's rent, electricity, water, waste line amounts (use to_money strings -> Decimal); if sum(weights) == 0 -> all under rent; else proportional shares to the paisa using largest-remainder: floor each share to 2 decimals, distribute the remaining paisa (up to 3) to the largest fractional remainders, ties to the earlier line in the order rent, electricity, water, waste; sums always equal collected_on_due exactly. Write a unit test with Sita's 9,000 / 750 / 500 / 300 and paid 10,000 (parts must sum to 10,000.00) and with a fully paid due with a discount.
  * monthly_collected_split(bs_year, bs_month) = for each non-void payment dated in the month, for each allocation, take its due and add paid_total-based split of that due ONCE per due (careful not to double count a due allocated by several payments: compute per due: collected_on_due = min(paid_total(due), billed − discounts) and split that once; then sum across dues that have at least one allocation from a payment dated in this month). State the rule precisely in a docstring and test it with two payments on the same due in the same month (split not doubled).
  * discounts_on_month_dues, outstanding_on_month_dues (Σ balance), year_month_rows, property totals.
- build_dashboard(session, bs_year, bs_month, today_ad) -> dict (exact keys in §A: cards block, monthly_summary, due_soon, overdue, recent_payments, charges_by_property optional, as_of/today, period labels).
- build_monthly_report(session, bs_year, bs_month, today_ad) -> JSON dict per §A (period, generated_at UTC ISO, lang/calendar added by the route, totals, payments list with allocations' month labels, dues list with units/rate for electricity where a reading exists: electricity_units and electricity_rate from the linked meter_reading (null when pending)).
- build_outstanding_report(session, bs_year, bs_month, today_ad) -> dues with balance > 0 and due_date_ad <= end of chosen month, ordered overdue_days desc, due_date_ad asc, tenant name; totals {balance, count, overdue_total}; cut_off month labels.
- build_tenant_history(session, tenant_id, today_ad) -> per §A: tenant, agreements (all, active and terminated) each with facts + dues ledger + discounts (incl. voided with who/when/reason) + payments (incl. voided, with allocations and month labels) + running totals; grand totals; 404 TENANT_NOT_FOUND via RuleViolation("TENANT_NOT_FOUND").
- build_yearly_report(session, bs_year, today_ad) -> 12 month rows (bs_month 1..12, labels, collected, collected_split, discounts, outstanding), total row (sums; collected_split sums too), by_property rows, year_total equal to the sum of the 12 rows.
- All money as 2-decimal strings in JSON; dates ISO AD + date_display where useful; totals computed from the same ledger helper functions as dues (do not re-implement the balance formula).

### Backend — API
Create backend/app/api/dashboard.py: GET /api/v1/dashboard?bs_year=&bs_month= (both optional -> current BS month from bs_today(today_ad()); validate range -> 400 BS_DATE_OUT_OF_RANGE; auth required; call ensure_dues() first). Returns the dict.
Create backend/app/api/reports.py:
- GET /api/v1/reports/monthly?bs_year=&bs_month=&format=json|pdf|xlsx&lang=&calendar=
- GET /api/v1/reports/outstanding?bs_year=&bs_month=&format=&lang=&calendar= (bs month optional -> current)
- GET /api/v1/reports/tenants/{tenant_id}/history?format=&lang=&calendar=
- GET /api/v1/reports/yearly/{bs_year}?format=&lang=&calendar=
Rules: auth required; format default json, unknown -> 400 INVALID_REPORT_FORMAT; lang in ne|en else 422 VALIDATION_ERROR with params {field: "lang"}; calendar in bs|ad else 422 with params {field: "calendar"}; defaults from Settings (language, calendar); numbers same in all three formats (renderers receive the same dict); money strings in JSON.
Responses: json -> application/json; pdf -> Response(content=bytes, media_type="application/pdf", headers Content-Disposition inline; filename="<type>_<period>_<lang>.pdf"); xlsx -> media_type "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", Content-Disposition attachment; filename="<type>_<period>_<lang>.xlsx" (period e.g. "2082-08", "2082", "tenant-3").
Create backend/app/pdf/reports.py: PDF renderers for the four reports using ReportLab + the SINGLE shaping helper in backend/app/pdf/fonts.py and the bundled Noto Sans Devanagari; labels from rentcore.messages `report.*` keys in both languages; money via rentcore.money.format_money(value, lang); dates in the chosen calendar (compact in tables, long in the header period line); A4 (landscape for wide tables), title, period line, landlord name/address from settings, generated_at line, tables with header row and totals row, voided rows marked (VOID/अमान्य), status words from the catalogue (status.* keys), page footer with page numbers if easy. Keep one shared small layout helper (table drawing, page breaks) inside this module. No browser/HTML.
Create backend/app/xlsx/reports.py: openpyxl writers for the four reports: one worksheet each (title ≤ 31 chars from the catalogue); rows: title, period/as-of, generated line (lang/calendar from params); header row from the catalogue; data rows; money and counts as NUMBERS (float of the 2-decimal Decimal; number_format '#,##0.00' for money, '0' for counts) — never text; a totals row with `=SUM(<col><first>:<col><last>)` formulas over the data range; dates as text in the chosen calendar; freeze header row; reasonable column widths; no merged cells over data. The workbook is written to BytesIO and returned as bytes.
Create backend/app/schemas/reports.py if you need query-model helpers (optional). Modify backend/app/main.py (mount dashboard and reports routers). Modify the error-code table/catalogue: add INVALID_REPORT_FORMAT (400) with error.INVALID_REPORT_FORMAT in EN+NE; add all new report.* keys (titles, section headings, column headers, notes such as collected-vs-expected note, totals labels, "as of", "period", "generated", "page", void/duplicate words already in receipt.* may be reused or duplicated under report.*) in both languages; keep the coverage test passing (the literals scan will see translate("report....") calls; add dynamic-key handling as you did in Phase 12).
Modify docs: API_DOCUMENTATION.md (dashboard + four reports: params, JSON shape, format responses, errors), DEVELOPMENT_SETUP.md (openpyxl pinned; where desktop saves reports), TROUBLESHOOTING.md, CHANGELOG.md, requirements.txt (openpyxl pinned). No migration.

### Desktop (apps/desktop)
Create src/views/dashboard_view.py — real Dashboard (replaces placeholder):
- Header: title, BS month selector (reuse bs_month_field), Refresh button, "as of" date (from API, shown in active calendar).
- Cards: Properties, Units (occupied/vacant), Expected this month, Collected this month, Discounts, Outstanding total, Overdue total, Readings pending. Money in the app's display format (brand by language); labels from the catalogue.
- Lists/blocks: Due soon (within remind_days — title uses remind_days from /settings), Overdue (with overdue wording via catalogue), Monthly summary (collected, outstanding, unpaid months), Recent payments (receipt no, date, tenant, amount; click opens payment detail), Charge totals (rent, electricity, water, waste). Clicking a due/agreement row opens the agreement ledger (or due detail if that exists); clicking a payment opens payment detail. Empty states when a list is empty.
- Buttons: "Monthly report" (opens Reports page for the same month) and "Needs review (N)" when open review count > 0 (navigate to the Needs review page from Phase 14).
Create src/views/reports_view.py — real Reports (replaces placeholder):
- Report type selector: Monthly collection / Outstanding dues / Tenant history / BS-year summary.
- Controls: BS month field (monthly, outstanding), BS year selector (yearly, 2070..2100), tenant search field with suggestions from GET /tenants?q= (tenant history; picking sets tenant_id), Language dropdown (default current language), Calendar dropdown (default current calendar), buttons Show / Export PDF / Export Excel.
- Show: calls the JSON endpoint with lang/calendar, renders an on-screen readable table for the selected report: monthly (totals cards: expected, collected, split rent/electricity/water/waste, discounts, outstanding; payments table; dues table with status words); outstanding (totals + table with overdue days); tenant history (profile, agreements with dues/payments/discounts tables and running totals); yearly (12-month table + by-property table + totals). Money formatted with the app's display format; dates in the chosen calendar (use the API display fields or format via rentcore.bs_calendar for the chosen export options — prefer server-provided labels/compact dates; state what you did).
- Export PDF / Export Excel: call the endpoint with the chosen format/lang/calendar, get bytes via api_client (binary-safe), save under the app data folder `reports/` as the server filename, open with the system viewer (reuse the Phase 11 receipts helper pattern); show the saved path if opening fails.
- Busy indicator, offline banner and mapped error messages; calls off the UI thread.
Modify src/views/shell_view.py: render Dashboard and Reports (real views; placeholders gone); keep Needs review nav from Phase 14 with its badge. Modify src/api_client.py: get_dashboard(bs_year=None, bs_month=None), get_report_json(type, params), get_report_bytes(type, params, fmt) -> (bytes, filename) (binary-safe). Modify src/labels.py data: all new sheet/screen strings go to the catalogue (EN+NE); coverage test passes.
Behaviour: language/calendar switches still re-render instantly; money no floats; every label from the catalogue.

## 5. Out of scope — do not build
Push notifications (NOTIF-04), expenses/profit reports (REP-07), custom report builder, saved report filters, charts/graphs beyond the card numbers (no new chart package), scheduled/emailed reports, CSV export, phone screen changes (phone home cards already exist from Phase 14), new business rules or changes to dues/payments/discounts/readings, migrations (none), new packages beyond openpyxl, HTML templates/WeasyPrint, editing GLOSSARY/DECISIONS/REQUIREMENTS/ARCHITECTURE/PHASE_PROGRESS.

## 6. Tests and checks
Backend tests (rentdb_test; fake today via the existing fixture; seed with helpers/fixtures: property/units/tenants/agreements, dues via fake-today advancing months, readings, discounts, payments; a second property for yearly by-property tests):
test_dashboard.py:
- shape: all card keys and sub-objects present as in §A; auth required (401); default month = current BS month; explicit month; BS out of range -> 400; calls ensure_dues (a new month appears).
- numbers: build a small fixed scenario and assert every card: properties/units/occupied/vacant; expected = Σ billed of month dues (including opening_applied; electricity 0 while pending); expected_charges split per line; collected = non-void payments dated in the month (including an advance payment for next month, excluding a voided payment and a payment dated in another month); discounts = non-void discounts on month dues; outstanding_total = Σ balance over all open dues any month; overdue_total = Σ overdue balances; readings_pending count; monthly_summary {collected, outstanding, unpaid_months}; due_soon window with remind_days (change remind_days in settings -> list changes, NOTIF-01); overdue list ordered by overdue_days desc with the right wording data (NOTIF-02: fake today Mangsir 8, due day 5 -> 3); recent_payments latest 10 non-void.
- reconciliation: dashboard expected_total == monthly report totals.expected; collected_total == monthly totals.collected; discounts_total == monthly totals.discounts; monthly_summary.outstanding == monthly totals.outstanding; readings_pending == count of monthly dues rows with reading_pending.
test_reports.py:
- monthly: totals per definitions with Sita (rent 9000 + electricity 750 + water 500 + waste 300 = 10,550, paid 10,000 -> collected 10,000, outstanding 550, collected_split parts sum to 10,000.00 and use the split rule); payments list only non-void payments dated in the month with receipt numbers and allocation month labels; dues list includes paid and unpaid rows with breakdown; two payments on the same due in the same month do not double the split; discount reduces outstanding and appears in discounts; advance payment for next month counts in this month's collected but not in this month's dues; electricity pending shows units/rate null, reading_pending true.
- outstanding: includes only balance > 0 with due date <= end of chosen month; earlier unpaid months and opening balances included; ordered overdue first; totals; excludes later months' dues.
- tenant history: matches agreement ledger (same balances); all agreements (terminated included); payments with receipt numbers incl. voided marked; discounts incl. voided; running totals; unknown tenant -> 404.
- yearly: 12 rows Baishakh..Chaitra with labels; total = sum of 12 rows; equals sum of the 12 monthly report JSONs (call build_monthly_report for each month and compare totals); by_property sums to totals; different BS year (e.g. 2081) works and refused outside 2070..2100.
- params: format=json default; format=xx -> 400 INVALID_REPORT_FORMAT; lang=xx / calendar=xx -> 422; lang/calendar defaults follow settings; auth required on all four routes.
test_report_exports.py:
- PDF: each of the four reports format=pdf -> 200, application/pdf, bytes start with b"%PDF", size > 2000; Content-Disposition contains the filename; lang=en and lang=ne both 200; calendar=ad and bs both 200; unknown tenant id -> 404; invalid month -> 400.
- XLSX: each report format=xlsx -> 200, correct content type, bytes start with b"PK" (zip); load with openpyxl.load_workbook(BytesIO(body)): sheet exists; header row contains the catalogue headers for the chosen lang (spot-check 2 headers per report in ne and en); at least one money cell is numeric (isinstance(value, (int, float))) with number_format '#,##0.00'; counts are ints; a totals row contains a formula string starting with '=SUM('; summing the numeric data cells equals the total (or compute expected and compare with the report JSON numbers); dates are text in the chosen calendar (calendar=bs -> contains "2082" style, ad -> "2025" style) — state what you assert.
- numbers agree across formats: JSON totals equal PDF/XLSX source numbers (compare the same dict passed to renderers in a unit test; for XLSX read the total formula's range values and sum them).
- PDF visual check (manual, record in handover): one report in ne and one in en, BS and AD, open and look: Nepali shaped correctly, title/headers/columns/totals readable, void rows marked, money with lakh grouping (test with an amount ≥ 1,00,000), no clipped columns.
- A tiny manual check of the XLSX: open in Excel/LibreOffice, totals recalculate (press F9/auto), numbers right-aligned as numbers.
Run python -m pytest -q from the repo root: all rentcore, backend and mobile tests pass; paste the summary and new-test counts; coverage test passes with the new report.* keys.

Manual walk (you do with dev backend + desktop; paste one line per step; do both languages at least once):
- Create a small history if needed (Sita: rent 9,000, electricity 1200->1250 at 15 = 750, water 500, waste 300; payment 10,000 in Mangsir 2082; a discount on some month; Hari with opening paid-ahead 5,000; a second property/unit for by-property). Use RENTAPP_FAKE_TODAY to set the current BS month for the walk.
- Dashboard: cards show the expected numbers (paste values); due-soon list within remind_days (change remind_days in Settings to 0/7 and see the list change); overdue list with days (fake today Mangsir 8, due day 5 -> "3 दिन नाघेको" / "Overdue by 3 days"); recent payments; monthly summary; charge totals; Readings pending count matches the Dues page.
- Reconcile by hand: Expected card equals the sum of the dues table's bills for the month in the monthly report; Collected equals the payments table total; Outstanding card equals the sum of the Outstanding dues report for the month and later? (state exactly which report total you compared and that it matched).
- Reports page: Show monthly (ne, bs); switch to en/ad; Show again — dates and labels follow, numbers identical. Export PDF (ne) -> file saved and opened; export Excel -> file saved; open it: numbers are numbers, SUM totals show, headers in the chosen language. Repeat for outstanding, tenant history (Sita), yearly (BS year): yearly total = sum of the 12 month rows; by-property rows sum to the total.
- Error cases: format=xx -> mapped message; unknown tenant in the URL -> mapped message; empty month (a month with no dues) -> report shows empty lists and zero totals without crashing.
- Update docs; commit with message "Phase 15: dashboard, reminders and reports with PDF and Excel exports (API + desktop)"; working tree clean; no build output, .env, exports, data committed. Paste: pytest summary, reconciliation values, manual lines, PDF visual check result, XLSX check result.

## 7. Acceptance criteria (Agent 1 will check each)
- Definitions implemented once and reused (expected, collected by payment date, collected split by due with largest-remainder rounding, discounts on month dues, outstanding month vs outstanding total, overdue total) — docstrings and tests match §A/D-32/D-35; dashboard = monthly report reconciliation tested; yearly = Σ 12 monthly reports tested; tenant history = ledger tested.
- Endpoints/paths/params per §4; json/pdf/xlsx; defaults from Settings; format/lang/calendar validation; auth; 404 tenant; 400 BS range; INVALID_REPORT_FORMAT in catalogue; no new dependency beyond openpyxl (pinned); no migration.
- PDF renderers: ReportLab + existing shaping helper + bundled font; labels both languages; money format_money(lang) with lakh grouping; dates in the chosen calendar; headline rules met (title, period, landlord block, totals, void marks, page footer optional); no HTML/WeasyPrint.
- XLSX writers: openpyxl; one sheet per report; numeric money/counts; SUM formulas for totals; headers from the catalogue in both languages; dates text in chosen calendar; tests read cells back and check types/sums.
- Desktop: Dashboard real (cards, due soon, overdue, monthly summary, recent payments, charge totals, readings pending, month selector, links, empty/offline states); Reports real (4 types, controls, Show tables, Export PDF/Excel via byte download to reports folder + open, busy/error states); all strings via catalogue; both languages and both calendars on these screens; no floats; calls off UI thread.
- Manual walk recorded; all tests pass; docs updated; no Agent 1 document changed; commit exists.
- Decisions recorded for Agent 1: final dashboard shape (incl. charges_by_property if added); collected-split rounding confirmation; PDF/XLSX file names pattern; calendar display choice in report headers/tables; what you assert for dates in xlsx; any edge rule you had to decide.

## 8. Out-of-scope edits
Do not change: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, docs/phases/*, lessons/*, scripts/*, apps/mobile/*, migrations (any), business rules in dues/payments/readings/discounts (read-only reporting), Phase 14 sync/review behaviour, receipt PDF layout, catalogue mechanics (add keys only), existing API response shapes (additions only).

## 9. Commands you may run
Repo root with .venv active: pip install openpyxl (pin), pip show, python -m pytest -q, python scripts/backup_dev.py, python scripts/run_backend.py [--lan] (stop before finishing), python scripts/check_env.py, git ... . apps/desktop: $env:RENTAPP_EXTERNAL_BACKEND="1"; flet run (stop before finishing). Open exported PDF/XLSX with the system viewer. Do not touch rentdb; do not push or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections; "none" where it applies) with exact outputs: openpyxl pinned version, pytest summary and new-test counts, coverage test result, the reconciliation values you checked, PDF visual check result (ne/en, bs/ad), XLSX check result, manual walk lines, and any edge decision you had to make. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md (for example a report definition that cannot satisfy "yearly total = sum of 12 monthly reports"), stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### Where the numbers come from

```
        rent_dues + discounts(non-void) + payment_allocations(payments non-void)
                 │                         │                          │
                 ▼                         ▼                          ▼
        services/dues.py ledger      payments service           gate: payment_date_ad
        (billed, discounts, paid,     (receipt_no, void,          in [bs_month_start, bs_month_end]
         balance, status, overdue)     paid_total sums)
                 │
                 ▼
        services/reports.py  ── shared definitions (one place)
          expected(month)   = Σ billed of month dues
          collected(month)  = Σ total of non-void payments dated in the month
          split_collected(due) → rent / electricity / water / waste (largest remainder)
          discounts(month)  = Σ non-void discounts on month dues
          outstanding(month)= Σ balance of month dues
                 │
     ┌───────────┼────────────────┬───────────────────┬──────────────────┐
     ▼           ▼                ▼                   ▼                  ▼
 dashboard   monthly report   outstanding report  tenant history   yearly report
   JSON         JSON→PDF/XLSX    JSON→PDF/XLSX      JSON→PDF/XLSX    JSON→PDF/XLSX
```

### Collected vs expected, with the example numbers

```
Sita, Mangsir 2082 due: rent 9,000 + electricity 750 + water 500 + waste 300 = 10,550
payment in Mangsir 2082: 10,000 (receipt 2082-0001)

expected (month dues)            = 10,550.00
collected (payments dated Mangsir)= 10,000.00
collected_split (weights 9000:750:500:300) = rent 8,530.81, electricity 710.90,
                                              water 473.93, waste 284.36   (sum 10,000.00)
discounts                         = 0.00
outstanding (Mangsir dues)        = 550.00
```

An advance payment for Poush made in Mangsir adds to **Mangsir's collected** (cash came in Mangsir) and lowers Poush's balance; Poush's expected and outstanding belong to Poush. Report headers say what each column means (`report.monthly.collected_note`).

### `split_collected(due)` — largest remainder in words

1. `collected_on_due = min(paid_total, billed − discounts_total)`; if ≤ 0, all four parts are 0.
2. Weights = `(rent, electricity, water, waste)` of the due; total weight `W`.
3. If `W == 0`, put everything under rent. Else each share = `collected × weight / W`; floor each to 2 decimals; the remaining paisa (0–3) go to the lines with the largest fractional remainders (ties: earlier line order rent, electricity, water, waste).
4. The four parts always add up exactly to `collected_on_due` (tested).

### What each report contains

| Report | Main data | Totals / checks |
|---|---|---|
| Monthly collection (REP-01) | totals (expected, collected, split, discounts, outstanding); payments dated in the month (with allocations); dues of the month (breakdown, status) | totals match the Dashboard for the same month |
| Outstanding dues (REP-02) | dues with balance > 0 and due date ≤ end of the chosen month (earlier months and opening balances included), most overdue first | total balance and count |
| Tenant history (REP-03) | tenant; each agreement (active and terminated) with dues, discounts, payments (receipt nos, allocations, void info) and running totals | equals the agreement ledger |
| BS-year summary (REP-04) | 12 rows Baishakh→Chaitra: collected, split, discounts, outstanding; by-property rows | yearly total = Σ 12 monthly reports |

### Report request path (PDF example)

```
Desktop Reports → Export PDF (type=monthly, bs_year=2082, bs_month=8, lang=ne, calendar=bs)
  -> GET /api/v1/reports/monthly?bs_year=2082&bs_month=8&format=pdf&lang=ne&calendar=bs
  -> auth; validate params (format/lang/calendar/BS range); ensure_dues()
  -> data = build_monthly_report(session, 2082, 8, today_ad())     # one dict
  -> bytes = build_monthly_pdf(data, lang="ne", calendar="bs")
        ReportLab + uharfbuzz shaping + Noto Sans Devanagari (pdf/fonts.py)
        title report.monthly.title; period line; landlord block; tables; totals row
        money: rentcore.money.format_money(value, "ne") -> "रु. 10,550" (lakh grouping above 1,00,000)
        dates: calendar bs -> "2082-08-25" style; void rows marked अमान्य
  <- 200 application/pdf  Content-Disposition: inline; filename="monthly_2082-08_ne.pdf"
Desktop: bytes -> save under <app data>/reports/ -> open with the system PDF viewer.
```

XLSX has the same path with `format=xlsx`; the writer takes the same `data` dict and puts numbers in numeric cells, a `=SUM(...)` totals row, and headers from the catalogue in the chosen language.

### Error codes added in this phase

| Code | HTTP | When |
|---|---|---|
| `INVALID_REPORT_FORMAT` | 400 | `format` is not `json`, `pdf` or `xlsx` |
| `BS_DATE_OUT_OF_RANGE` | 400 | BS year/month outside 2070–2100 (existing code) |
| `TENANT_NOT_FOUND` | 404 | Tenant history for an unknown tenant (existing code) |
| `VALIDATION_ERROR` | 422 | `lang` not ne/en or `calendar` not bs/ad (`params.field`) |

**Safe to change yourself:** report layout (column widths, font sizes, spacing), sheet column widths, the order of table columns, headings wording (from the catalogue), whether a report shows compact or long dates in its header.
**Do not change without understanding:** the shared definitions (expected/collected/split/discounts/outstanding), collected by payment date, the split rounding rule, the "yearly = Σ monthly" rule, JSON money strings vs XLSX numbers, the single shaping helper, the `lang`/`calendar` defaults, and the reconciliation tests.

---

## G. Execution instructions

| Terminal | Folder | Command | Success |
|---|---|---|---|
| tests | `<repo>` | `python -m pytest -q` | all passed |
| 1 — backend | `<repo>` | `python scripts/run_backend.py` | HTTPS 8443 ready |
| 2 — desktop | `apps/desktop` | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens; login works |

Reports and exports are saved by the desktop under the app data folder in `reports/` (path printed in the handover and written in DEVELOPMENT_SETUP).

Walk-through to repeat yourself (use a BS month with a payment, a discount, a pending reading and an overdue month):
1. Dashboard: cards show Properties, Units, Expected, Collected, Discounts, Outstanding, Overdue, Readings pending; due-soon list; overdue list with `X दिन नाघेको` / "Overdue by X days"; monthly summary; recent payments; charge totals.
2. Change `remind_days` in Settings to 0 then back to 7 and watch the due-soon list change (NOTIF-01).
3. Recompute by hand: Expected card = sum of dues bills for the month in the monthly report; Collected card = total of the payments table; Outstanding card = total of the Outstanding report (for that month, plus later? compare and record the exact comparison you used); Overdue total = overdue rows on the Dues page.
4. Reports → Monthly collection → Show: totals, payments, dues; switch Language to English and Calendar to AD and Show again: labels and dates change, numbers identical. Export PDF → file saved and opened (check Nepali shaping, title, landlord block, totals, a void row if you made one). Export Excel → open in Excel/LibreOffice: money right-aligned as numbers, the totals row shows the result of `SUM` and equals the report total.
5. Outstanding dues → Show for Mangsir 2082 → includes earlier unpaid months and opening balances, most overdue first; totals match the list.
6. Tenant history → search "Sita" → agreements (active and any terminated), dues, discounts, payments with receipt numbers, running totals; compare with the agreement detail ledger (equal).
7. BS-year summary → BS year 2082 → 12 rows Baishakh…Chaitra, totals row equals the sum of the rows; by-property rows add up to the totals; the sum of the 12 monthly reports equals the yearly total.
8. Negative: open a URL with `format=csv` → mapped error; a tenant id that does not exist → mapped error; a month with no dues → empty report, zeros, no crash.
9. Open `/docs` and check one report with `lang=en&calendar=ad` directly.

Stopping/restarting: Ctrl+C both terminals; start the backend first.

**Common errors and fixes**

| What you see | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: openpyxl` | Not installed in `.venv` | Activate `.venv`, `pip install -r requirements.txt`, restart backend |
| Excel shows money as text / `SUM` gives 0 | Numbers written as strings | Write `float(Decimal)` cells with `number_format '#,##0.00'` and build totals as `=SUM(...)`; the xlsx tests check cell types |
| Dashboard Expected ≠ monthly report Expected | Different definitions used (e.g. paid vs billed, or months chosen differently) | Both must call the same shared helper in `services/reports.py`; report as a defect if not |
| Collected looks too high in a month with advance payments | Correct: collected is cash by payment date, so advance payments for future months count in the month they were paid | Explain with the report note; balance columns are per due month |
| Yearly total ≠ sum of 12 monthly reports | Monthly `outstanding` computed "as of month end" vs "as of today", or payments counted by due month | Use the definitions in §A (outstanding as of today; collected by payment date) — the test compares them |
| PDF Nepali shows boxes or broken signs | Report PDF bypassed the shaping helper or the font is missing | Use `pdf/fonts.py` helper + bundled Noto Sans Devanagari; check `backend/assets/fonts/` |
| PDF columns clipped on A4 | Too many columns for portrait | Use landscape for the wide reports or shrink font/column widths |
| Export opens a blank file | Bytes decoded as text on the desktop before saving | API client must return raw bytes for pdf/xlsx; check the binary-safe method |
| `422` on a report with `lang=xx` | Invalid value | Send `ne` or `en` (and `bs`/`ad` for calendar) |

---

## H. Testing and verification checklist

**Automated**
- [ ] `python -m pytest -q` from `<repo>`: all rentcore, backend and mobile tests pass; paste summary and new-test count; coverage test passes with new `report.*` keys.
- [ ] Dashboard: shape, defaults, auth, numbers for a fixed scenario, due-soon window changes with `remind_days`, overdue list and days, recent payments, reconciliation with monthly report.
- [ ] Reports JSON: monthly definitions and split (parts add up; two payments same due not doubled); outstanding scope and order; tenant history equals ledger incl. voided rows; yearly 12 rows and totals = Σ 12 monthly reports; by-property sums; params and errors; auth.
- [ ] Exports: PDF 200/`%PDF`/content type/filename for all four in ne/en and bs/ad; XLSX 200/zip/openpyxl: numeric money cells with format, SUM totals row, headers in the chosen language, dates in the chosen calendar; JSON/PDF/XLSX agree.

**Functional (desktop, both languages)**
- [ ] Dashboard cards and lists; month selector; refresh; as-of date in the active calendar; links to agreement/payment/Needs review; reminders (due soon, overdue, monthly summary) with empty states.
- [ ] Reports page: each type Shows a readable table; language and calendar choices change labels/dates not numbers; Export PDF and Export Excel save and open; busy/offline/error states; totals visible on screen match the exported files.
- [ ] Money formatting: `रु. 10,550` / `Rs 10,550`; lakh grouping on a large amount (`रु. 1,00,000` style); no decimals for whole rupees; Western digits.
- [ ] PDF visual check: ne and en, bs and ad; Devanagari shaped; headers, columns, totals, void marks; A4 readable; no clipped columns.
- [ ] Excel check: opens in Excel/LibreOffice; numbers are numbers; SUM totals recalculate/equal; headers language; dates calendar.

**Negative**
- [ ] `format=csv` → 400 `INVALID_REPORT_FORMAT`; `lang=xx`, `calendar=xx` → 422; BS year 2069/2101 → 400 `BS_DATE_OUT_OF_RANGE`; unknown tenant → 404 `TENANT_NOT_FOUND`.
- [ ] Report endpoints without a token → 401.
- [ ] Empty month (no dues) → zeros and empty tables in JSON, PDF and XLSX without errors; tenant with no history → empty sections, no crash.
- [ ] Overdue list is ordered by days overdue (NOTIF-02); due soon excludes overdue items.

**Regression**
- [ ] Phase 14 sync still works (phone sync, review items); Phase 10–13 screens (dues, readings, discounts, payments, receipts, language, calendar) unchanged.
- [ ] Agreement detail ledger equals tenant history report for the same tenant.
- [ ] `python scripts/check_env.py` ALL GOOD; `python scripts/backup_dev.py` works; back up after the phase.
- [ ] `git status` clean; Phase 15 commit present; no exports, build output, `.env` or data committed.

---

## I. Completion gate

- [ ] Section H ticked with evidence (automated summary, reconciliation values, manual lines, PDF visual check, XLSX check).
- [ ] Handover has all 10 sections plus: openpyxl version; final dashboard shape; split rounding confirmation with the Sita numbers; file-name pattern of exports; calendar display choices; what the xlsx date assertions check; anything decided.
- [ ] Agent 1 verifies: shared definitions in one place; reconciliation tests (dashboard = monthly, yearly = Σ monthly, history = ledger); endpoints/params/formats; PDF uses the single shaping helper + font and both languages/calendars; XLSX numeric cells + SUM totals; INVALID_REPORT_FORMAT and new report keys in the catalogue (both languages); no new dependency beyond openpyxl; no migration; no Agent 1 document edited.
- [ ] Desktop Dashboard and Reports real (placeholders gone), both languages/calendars, exports saved and opened, all strings via catalogue, calls off UI thread.
- [ ] Local commit exists; Agent 1 verdict DONE; PHASE_PROGRESS updated; REQ REP-05/REP-06 verified.
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. Why are the dashboard and reports "read models" and not stored numbers? What test proves they agree with the dues data?
2. Sita's Mangsir bill is 10,550 and she paid 10,000 in Mangsir. What are Expected, Collected, the collected split, and Outstanding for Mangsir? What if she had paid that 10,000 in Kartik for Mangsir?
3. How is collected money split across rent, electricity, water and waste, and why must the four parts add up to the collected amount exactly?
4. Why does the yearly summary's total equal the sum of the 12 monthly reports, and what definitions make that true?
5. What is the difference between the "outstanding" in the monthly report and "Outstanding total" on the dashboard?
6. Why do Excel money cells need to be numbers, and how do the tests check it? What happens if they are text?
7. Why do all PDFs go through one shaping helper and the bundled font? What would go wrong with the default PDF font?

Self-check answers:
1. Because the facts are dues, discounts and payments; the balance and status already exist in the ledger. A stored dashboard number would go stale after a void, payment or reading. Tests compare the dashboard cards with the monthly report for the same month (and both with the dues data) — if they differ, the test fails.
2. Expected 10,550 (dues of Mangsir); Collected 10,000 (payments dated in Mangsir); split of 10,000 by the due's lines: rent 8,530.81, electricity 710.90, water 473.93, waste 284.36; Outstanding 550 (balance of Mangsir dues). If she paid in Kartik for Mangsir: it counts in **Kartik's** collected (cash), and Mangsir's outstanding is 0; Mangsir's expected stays 10,550.
3. For each due, `collected_on_due = min(paid_total, billed − discounts)` is divided in proportion to the rent, electricity, water and waste lines; shares are floored to the paisa and the remaining paise go to the largest remainders. It must add up exactly so the parts equal the total and no report "loses" a paisa.
4. Because both use the same definitions: a month's collected = payments dated in that month, discounts = non-void discounts on that month's dues, outstanding = balances of that month's dues as of today. Summing the 12 monthly rows gives exactly the yearly row totals (tested by calling the monthly builder for each month).
5. Monthly "outstanding" is only the balance left on **that month's** dues; dashboard "Outstanding total" is the sum of balances of **all** open dues from every month (what tenants owe in total). Dashboard also has "Overdue total" for the late part only.
6. Because Excel sums only numeric cells; text like "10000.00" is ignored by `SUM`. The writer stores `float` of the 2-decimal Decimal with a `#,##0.00` format and totals as `=SUM(...)`; tests load the workbook with openpyxl and assert the cell types, the number format and that the summed values equal the expected total.
7. Devanagari needs shaping (vowel signs move, consonants join) and a font with those glyphs. Without it the text shows boxes or misplaced signs. One helper + embedded Noto Sans Devanagari keeps every report (and the receipt) identical and readable on any PC.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** openpyxl pinned version; test summary and new-test counts; coverage result; reconciliation values; PDF visual check (ne/en, bs/ad); XLSX check; manual walk lines; final dashboard shape; file-name pattern; anything decided.

**Files to preserve and pass forward:** `backend/app/services/reports.py` (shared definitions + split helper), `backend/app/api/dashboard.py`, `api/reports.py`, `backend/app/pdf/reports.py`, `backend/app/xlsx/reports.py`; new `report.*` catalogue keys; desktop `dashboard_view.py`, `reports_view.py`, `api_client` additions; `docs/API_DOCUMENTATION.md`, `docs/DEVELOPMENT_SETUP.md`; dev data; exported sample reports for the handover (not committed).

**What Phase 16 needs from you:** working dashboard and reports with reconciliation tests, the final catalogue (both languages), complete error-code list, the existing automated suite as the regression baseline for the requirement-by-requirement audit, and clean layering (UI → API → services → database) for the audit. Phase 16 adds the user-management screen, the full requirement audit, the regression run, and the security, logging and layering checks. Phase 17 then packages, adds the automatic backup/restore, the firewall step and the final handover.
