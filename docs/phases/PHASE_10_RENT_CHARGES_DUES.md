# Phase 10 — Rent Dues, Charges, Readings and Discounts

Requirements: **RENT-01…04**, **RENT-06**, **AGR-03**, **AGR-05** (ledger part), **CHG-02** (bill part), **CHG-03** (desktop), **CHG-04…08**, **DISC-01**, **DISC-02**, **CAL-01** and **CAL-03** (first version), **CHG-07** (screens), **USR-03**.
Desktop UI text stays English in this phase (Nepali arrives in Phase 12). Months are picked with simple BS month dropdowns (the full BS picker and the AD switch arrive in Phase 13).
Estimated time: 14–18 hours.

---

## A. Phase overview

**What is built:** the money rules of the app. Every BS month, each agreement gets one bill row (**due**). Payments come in Phase 11.

Backend (FastAPI + services + SQLAlchemy, tested):
- **Calendar facade, first version** — `rentcore/bs_calendar.py`: AD↔BS conversion, BS month lengths, BS month start/end, add months, Nepal "today". The pinned library `nepali-datetime` is imported **only** in this file (D-25). Supported range: BS 2070–2100; outside → clear error `BS_DATE_OUT_OF_RANGE`. A first small set of known official date pairs is tested here; the full 40+ pair check is Phase 13 (spike S5).
- **Migration `0003_dues_readings_discounts`** — new tables `rent_dues`, `meter_readings`, `discounts` (columns exactly as ARCHITECTURE.md §5.3).
- **Due generation (idempotent)** — `ensure_dues()` creates the missing due rows for every month from an agreement's start BS month up to the current BS month. It runs: when an agreement starts (the start month, same transaction), when an agreement is terminated (through the end month), and lazily on every dues/ledger/reading call (so a PC that was off on the 1st catches up). The unique key `(agreement_id, bs_year, bs_month)` makes it safe to run again.
  - Rent = the rent in force for that BS month (latest `rent_changes` with effective month ≤ this month, else `agreements.monthly_rent`).
  - Water/waste = copied from the agreement when ticked (else 0). Electricity = 0 and "Reading pending" until a reading is saved.
  - Due date = BS day `min(due_day_bs, days_in_that_month)`, converted to AD. **Start month only:** the later of that date and the agreement start date (D-09).
  - Opening "tenant owes X" = `opening_applied = +X` on the start-month due only. Opening "paid ahead X" = each due takes `min(opening_credit_remaining, rent_amount)` as a negative `opening_applied`, and the agreement's remaining credit goes down by the same amount.
  - No pro-rating on termination either: the BS month in which an agreement ends keeps the full bill; the owner can give a discount for a partial waiver (D-26).
- **Rent changes** — `POST /agreements/{id}/rent-changes` (effective BS month + new rent + reason). Month X and later use the new rent; earlier months never change. Untouched existing dues (no payment, no discount) at/after X are updated; if such a month already has money on it, the request is refused (`RENT_CHANGE_CONFLICT`).
- **Electricity readings** — enter one reading per agreement per BS month: new reading in; the server fills previous reading (last reading before that month, or the agreement's starting reading), units, rate (from Settings at the moment of saving, stored on the reading) and amount, then writes the month's due.
  - Allowed months: current BS month or a past BS month; never before the start month; never after the end month of a terminated agreement. A future month → `READING_MONTH_FUTURE`.
  - Second reading for the same month → `READING_EXISTS`. Lower than previous → `NEW_READING_LOWER` with the previous value in `params`.
  - **Correction** (desktop): new value + required reason. The stored rate is kept; units and amount are recomputed; later readings in the chain are re-checked and recalculated forward (their previous reading, units and amount with their own stored rate); if that would make a later month negative → `CORRECTION_BREAKS_CHAIN` naming the month.
- **Discounts** — `POST /rent-dues/{id}/discounts` (amount > 0, reason required; must be ≤ the month's remaining balance) and `POST /discounts/{id}/void` (reason required; row stays, marked void; balance restores).
- **Derived ledger** — nothing is stored as a balance. `billed = rent + electricity + water + waste + opening_applied`; `paid = Σ non-void allocations`; `discounts = Σ non-void discounts`; `balance = billed − discounts − paid`; `overdue_days = today − due_date_ad` when balance > 0 and today > due date (today = Nepal date, injected clock `today_ad()`, override `RENTAPP_FAKE_TODAY` for tests/dev).
  - Status: `balance == 0` and discounts > 0 → `paid_with_discount`; `balance == 0` → `paid`; `balance > 0` and overdue → `overdue`; `balance > 0` and (paid > 0 or discounts > 0) → `partly_paid`; else `unpaid`. A partly discounted month shows `partly_paid`; the discount line is shown in the breakdown.
- **Endpoints:** `GET /dues` (month view), `GET /dues/outstanding`, `GET /rent-dues/{id}`, `GET /agreements/{id}/ledger`, `POST /agreements/{id}/rent-changes`, `GET /agreements/{id}/readings`, `POST /meter-readings`, `PATCH /meter-readings/{id}`, `POST /rent-dues/{due_id}/discounts`, `POST /discounts/{id}/void`, plus the Phase 9 changes listed below.
- **Changes to Phase 9 behaviour:** starting an agreement creates its start-month due in the same transaction; terminating ensures dues through the end month; `PATCH /agreements/{id}` refuses to switch electricity off or change the starting reading once readings exist (`ELECTRICITY_HAS_READINGS`); water/waste and due-day changes affect only dues created later; `GET /agreements/{id}` now returns the real `rent_changes` list and `current_rent`.

Desktop (Flet):
- **Dues page** (new nav item "Dues"): BS year + month dropdowns (default current BS month), filters (status, property, tenant search), table with tenant, unit, rent, electricity (units × rate or "Reading pending"), water, waste, opening, discounts, paid, balance, status, overdue days; totals row; row actions: Enter reading, Correct reading, Add discount, Open agreement ledger.
- **Agreement detail** (real ledger replaces the Phase 9 placeholder): header shows current rent, advance credit remaining, total outstanding; table of months with breakdown, status and balance; "Record rent change" dialog + history list; readings section with "Enter reading" / "Correct reading".
- **Dialogs:** enter reading (month, previous shown, new reading, rate shown, live units × rate preview, server is authority), correct reading (new value + required reason, warning that later months recalculate), add discount (amount ≤ balance shown, reason required), void discount (reason), rent change (effective month, new rent, reason).
- **Due detail** (dialog or page from the Dues table): full breakdown, discount history (active and voided, who and when), payment allocations list (empty in this phase, note "Payments arrive in Phase 11").
- Payments, Dashboard and Reports pages stay placeholders.

**Why this phase is necessary:** every later screen (payments, dashboard, reports, phone sync) reads these due rows and the derived ledger. Get the month generation, the reading chain and the discount limits right once here, in the service and in tests.

**After this phase you can:** open the Dues page for any BS month; see each tenant's bill with its breakdown; enter and correct meter readings; give and void a discount; change a tenant's rent from a chosen month; see overdue days and the advance credit being used up; and explain why a balance is never stored.

---

## B. Learning objectives

### 1. Store the facts, compute the balance

- **Meaning:** the database stores what happened: the rent set for a month, charges, readings, discounts, payments. "Balance" and "status" are computed when the row is read, by one function in one place. A stored balance would drift away from the facts after a void or a correction.
- **Where used:** `backend/app/services/dues.py` ledger helpers; reused by payments (Phase 11), dashboard and reports (Phase 15), and the phone snapshot (Phase 14).
- **Compare:** a Vue `computed` getter from store facts instead of a copied `balance` field in the store.
- **Complete example** (the shape the service follows):

```python
from datetime import date

from rentcore.money import to_money
from rentcore.rules import bill_total, month_balance


def due_figures(due, discounts, paid, today: date) -> dict:
    billed = bill_total(
        due.rent_amount, due.electricity_amount, due.water_amount, due.waste_amount, due.opening_applied
    )
    balance = month_balance(
        due.rent_amount, due.electricity_amount, due.water_amount, due.waste_amount,
        due.opening_applied, discounts, paid,
    )
    overdue_days = 0
    if balance > 0 and today > due.due_date_ad:
        overdue_days = (today - due.due_date_ad).days
    if balance == 0:
        status = "paid_with_discount" if discounts > 0 else "paid"
    elif overdue_days > 0:
        status = "overdue"
    elif paid > 0 or discounts > 0:
        status = "partly_paid"
    else:
        status = "unpaid"
    return {"billed": to_money(billed), "balance": to_money(balance),
            "overdue_days": overdue_days, "status": status}
```

### 2. A calendar facade: BS months on top of AD dates

- **Meaning:** rent periods are BS months `(bs_year, bs_month)`. Dates are stored as AD. All conversion goes through `rentcore/bs_calendar.py`; no other file imports the calendar library (D-25). Month start and end come from conversion, never by adding 30 days. "Today" is the Nepal date (fixed offset UTC+05:45; Nepal has no daylight saving).
- **Where used:** due dates, BS year of a receipt number, month pickers, overdue days, receipts showing both calendars.
- **Compare:** dayjs with a plugin behind a small date utility module; never calling the plugin directly across the codebase.
- **Complete example** (how the facade is used):

```python
from datetime import date

from rentcore.bs_calendar import BSDate, ad_to_bs, bs_month_lengths, bs_to_ad

ad_to_bs(date(2025, 4, 14))          # BSDate(year=2082, month=1, day=1)  Baishakh 1, 2082
bs_to_ad(2082, 8, 25)                # date(2025, 12, 11)                 Mangsir 25, 2082
bs_month_lengths(2082)[7]            # days in Mangsir 2082 (month is 1-based in the API)
```

### 3. Idempotent "make sure the rows exist"

- **Meaning:** `ensure_dues()` may run many times and from many places (agreement start, terminate, page open, backend start). It creates only missing rows per `(agreement_id, bs_year, bs_month)`; the database unique key is the final guard. A crash halfway leaves a state that the next run finishes correctly.
- **Where used:** `services/dues.py ensure_dues()`; called from agreements and dues endpoints.
- **Compare:** Laravel `firstOrCreate` / `upsert` inside a scheduled command plus a call on read.
- **Example:** open the Dues page twice for the same BS month → the row count does not change; the second call creates nothing.

### 4. The reading chain

- **Meaning:** a meter only goes up. A month's previous reading is the newest reading of an earlier month (or the starting reading). Saving a reading links three numbers in one transaction: reading row, units × rate = amount, and the month's due. Correcting an old reading must keep every later month valid: the chain is checked and recalculated forward, or the correction is refused with the month that breaks.
- **Where used:** `services/readings.py` on create and correct; the phone sync (Phase 14) reuses the same create rule.
- **Compare:** same as an ordered list of rows where each row depends on the previous one; recalculate the tail after editing an earlier row.

### 5. Discounts are like payments, but keep a reason

- **Meaning:** a discount lowers the month's balance but is not money received. It needs a reason, cannot exceed the remaining balance, is never edited, and a wrong one is voided with a reason. Both discounts and non-void payments count in the balance formula; voided rows do not.
- **Where used:** `services/discounts.py`; receipts and reports show discounts separate from paid.
- **Compare:** a ledger credit row with audit fields, not a hidden edit of the amount.

### 6. Overdue days and the "injected clock"

- **Meaning:** "today" must be the Nepal date even if the PC's clock or timezone is wrong; services call one helper `today_ad()` instead of `date.today()`. In tests and demos the helper can be fixed with the environment variable `RENTAPP_FAKE_TODAY=2025-12-14` so "overdue by 3 days" is repeatable. Overdue days count real AD days between the due date and today, shown with BS wording.
- **Where used:** due status, overdue days, outstanding order, later the dashboard and the phone's "server today".
- **Compare:** injecting a clock in Laravel (`Carbon::setTestNow`) in tests rather than sleeping.

### 7. Errors as stable codes through every layer

- **Meaning:** `rentcore` and the services raise `RuleViolation(code, **params)`; the API error handler maps the code to an HTTP status and the standard JSON body. Lower-case codes from Phase 3 map to upper-case API codes in one table (`new_reading_lower` → `NEW_READING_LOWER` 400; `allocation_not_positive` → `ALLOCATION_NOT_POSITIVE` 400; `allocation_exceeds_balance` → `ALLOCATION_EXCEEDS_BALANCE` 409). The desktop shows a readable message per code; the server is the authority.
- **Where used:** every new endpoint in this phase and the next.
- **Compare:** Laravel exception classes with `render()` mapping to HTTP status; here one small dictionary in the error handler.

---

## C. Prerequisites

- Phase 9 is **Done**: properties, units, tenants, agreements work on the desktop; tests pass.
- At least one linked agreement exists (e.g. Sita on Flat 2B: rent 9000, due day 5, electricity on with starting reading 1200, water 500, waste 300).
- `.venv` active; the two-terminal dev start works (`python scripts/run_backend.py` and desktop `flet run`).
- Take a backup before the migration: `python scripts/backup_dev.py`.

---

## D. Environment preparation

| Step | Folder | Command | Expected |
|---|---|---|---|
| 1 | `<repo>` | `.venv` active: `python scripts/check_env.py` | ALL GOOD |
| 2 | `<repo>` | `python -m pytest -q` | baseline passing |
| 3 | `<repo>` | `python scripts/backup_dev.py` | backup file printed |
| 4 | `<repo>` | `pip install "nepali-datetime==<latest>"` | installed; Agent 2 pins it |
| 5 | `<repo>` | `pip show nepali-datetime` | "Requires:" shows only pure-Python packages (none with compiled wheels); if it needs a compiled package, stop and tell Agent 1 |
| 6 | `<repo>` | `python scripts/run_backend.py` (terminal 1) | HTTPS 8443 ready |
| 7 | `apps/desktop` | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` (terminal 2) | window opens; login works |

Only one new package in this phase: `nepali-datetime`. No desktop package, no phone change.

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 10 — Rent dues, charges, readings and discounts)
Add the BS calendar facade (first version), the rent_dues, meter_readings and discounts tables, idempotent monthly due generation, rent changes, electricity reading entry and desktop correction, discounts and voids, the derived ledger and status, and the Dues page plus the real agreement ledger on the desktop. Payments and receipts are Phase 11.

Requirements covered: RENT-01..04, RENT-06, AGR-03, AGR-05 (ledger), CHG-02 (bill part), CHG-03 (desktop), CHG-04..08, DISC-01, DISC-02, CAL-01 and CAL-03 (first version), CHG-07 (screens), USR-03. No payments, no receipt numbers or PDF (Phase 11), no dashboard/reports (Phase 15), no phone sync (Phase 14), English UI only (Phase 12), no full BS day picker or AD switch (Phase 13).

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §5.3 (rent_dues, meter_readings, discounts), §5.4 (calculated ledger — the core rule), §6.2 (dues, readings, rent-changes endpoints), §11.1–11.2 (calendar facade and date rules), §14 risk S5
- docs/REQUIREMENTS.md: RENT-01..04, RENT-06, AGR-03, AGR-05, CHG-02..08, DISC-01, DISC-02, CAL-01, CAL-03, business rules 1, 3, 4, 6, 9, 11–14
- docs/DECISIONS.md: D-08, D-09, D-10, D-11, D-13, D-20, D-21, D-25, D-26, W-07, W-08
- docs/GLOSSARY.md: sections 3 (status words), 5 (electricity, water, waste), 8 (month names)
- docs/phases/PHASE_10_RENT_CHARGES_DUES.md sections B and F

Assumed state: Phases 0–9 Done. Migrations 0001_master_data and 0002_devices_pairing applied. Tables: users, user_sessions, devices, pairing_codes, app_settings, properties, units, tenants, agreements (with charge fields, opening_* fields, opening_credit_remaining), rent_changes. Backend HTTPS on 8443 (scripts/run_backend.py), desktop (apps/desktop) with Properties/Tenants/agreement screens and api_client.py, labels.py. rentcore is stdlib-only today (money, errors, rules). Settings keys include electricity_rate_per_unit (default "15"), remind_days (7). "Today" helper does not exist yet.

## 3. Allowed dependencies (exact list, no others)
- `nepali-datetime` (latest stable; install into .venv, pin exact version with == in requirements.txt AND as a dependency of packages/rentcore/pyproject.toml). It is imported ONLY inside packages/rentcore/rentcore/bs_calendar.py (D-25). Before proceeding, check `pip show nepali-datetime` (Requires line) and confirm every dependency is pure Python; if a compiled dependency appears, stop and report (the phone build in Phase 14 includes rentcore).
- Nothing new for the backend or desktop beyond that. No WeasyPrint, no pandas, no dateutil additions, no calendar packages other than nepali-datetime.

## 4. Files to create or modify

### rentcore
Create packages/rentcore/rentcore/bs_calendar.py:
- BS_START_YEAR = 2070, BS_END_YEAR = 2100. BS month numbers 1..12 where 1 = Baishakh, 8 = Mangsir.
- BSDate(NamedTuple or dataclass, frozen): year, month, day.
- BS_MONTH_NAMES_EN = ("Baishakh","Jestha","Ashadh","Shrawan","Bhadra","Ashwin","Kartik","Mangsir","Poush","Magh","Falgun","Chaitra"); BS_MONTH_NAMES_NE = ("बैशाख","जेठ","असार","साउन","भदौ","असोज","कार्तिक","मंसिर","पुस","माघ","फागुन","चैत") (GLOSSARY §8; screen text uses मंसिर even if the library spells it differently).
- ad_to_bs(day: date) -> BSDate; bs_to_ad(year: int, month: int, day: int) -> date; bs_month_lengths(year: int) -> tuple[int, ...] (12 entries); bs_month_start(year, month) -> date (converted, never day arithmetic); bs_month_end(year, month) -> date; bs_add_months(year, month, delta: int) -> tuple[int, int]; bs_compare(a: tuple|BSDate, b) -> int or a helper bs_month_ordinal(year, month) -> int (year*12+month-1) for ordering; bs_month_in_range(year, month) -> bool; bs_today(today: date | None = None) -> BSDate; nepal_today() -> date using a fixed UTC+05:45 timezone (timezone(timedelta(hours=5, minutes=45))) — do NOT use zoneinfo/tzdata (Windows has no tz database).
- Out of supported range (year outside 2070..2100, month outside 1..12, day outside the real month length, non-date input): raise RuleViolation("bs_date_out_of_range", ...) with the offending value in params; bs_month_lengths(year) refuses out-of-range years. Never guess or clamp.
- A module docstring naming nepali-datetime as the single imported library (the only non-stdlib import in rentcore; keep all other rentcore modules stdlib-only).
Create packages/rentcore/tests/test_bs_calendar.py:
- known official pairs both ways (at least: Baishakh 1, 2082 = 2025-04-14; Mangsir 25, 2082 = 2025-12-11; plus at least 8 more pairs you verify against the library and cross-check with a public official calendar source — list them in a comment);
- round-trip ad->bs->ad and bs->ad->bs over a sample of dates in BS 2075–2090;
- bs_month_lengths: 12 entries, each 29..32, sum 365 or 366; bs_month_start/end agree with bs_to_ad and the next month's start minus one day (never +30 days);
- bs_add_months crosses years (2082-12 + 1 = 2083-01; 2082-01 − 1 = 2081-12);
- out-of-range year/month/day raises RuleViolation "bs_date_out_of_range"; bs_today(nepal_today()) equals ad_to_bs(nepal_today()); nepal_today() uses +05:45.
This test list is the first check only; the full 40+ official pairs and month-length table check (spike S5) is Phase 13.

### Backend — migration and models
Modify backend/app/db/models.py: add RentDue, MeterReading, Discount exactly per ARCHITECTURE §5.3 (RentDue: id, agreement_id FK, bs_year, bs_month, due_date_ad Date, rent_amount, electricity_amount default 0, water_amount default 0, waste_amount default 0, meter_reading_id FK meter_readings.id nullable, opening_applied signed default 0, created_at/updated_at; UniqueConstraint(agreement_id, bs_year, bs_month) named; CHECK bs_month 1..12; indexes per §5.6. MeterReading: id, agreement_id FK, bs_year, bs_month, previous_reading, new_reading, units_used, rate_per_unit, amount, client_uuid String(36) nullable unique (unused until Phase 14), recorded_offline bool default false, created_by_device_id nullable (no FK until Phase 8 devices exists — it does; FK devices.id nullable), entered_by FK users.id, corrected_by FK users.id nullable, corrected_at nullable, correction_reason nullable, created_at/updated_at; UniqueConstraint(agreement_id, bs_year, bs_month) named; CHECK amounts >= 0. Discount: id, rent_due_id FK rent_dues.id, amount > 0, reason String(300) not null, created_by FK users.id, created_at, voided_at nullable, voided_by FK users.id nullable, void_reason nullable). Numeric(12,2) for money; Numeric(12,2) for readings. Relationships: RentDue.agreement, RentDue.discounts, RentDue.reading (meter_reading), MeterReading.agreement, Discount.rent_due. No cascade deletes.
Create backend/app/migrations/versions/0003_dues_readings_discounts.py: upgrade creates meter_readings, rent_dues (with FK to meter_readings), discounts + indexes + named constraints; downgrade drops them in reverse order. Never edit 0001/0002.

### Backend — services and routes
Create backend/app/services/clock.py: today_ad() -> date: if env RENTAPP_FAKE_TODAY (ISO date) is set and valid, return it; else return rentcore.bs_calendar.nepal_today(). All services/endpoints use today_ad()/bs_today(today_ad()); never date.today() directly (tests and demos use RENTAPP_FAKE_TODAY; document this in DEVELOPMENT_SETUP).
Create backend/app/services/dues.py:
- month_start_bs(agreement) -> (bs_year, bs_month) from ad_to_bs(agreement.start_date_ad).
- ensure_due(session, agreement, bs_year, bs_month, today_ad) -> RentDue: creates the row if missing (flush, no commit) using the rules below; returns the existing row untouched if present. Wrap insert in a savepoint (session.begin_nested) and return the existing row on IntegrityError (concurrent callers).
- ensure_dues(session, today_ad=None) -> int (rows created): target = bs_today(today_ad); for every agreement: months = start month .. target month, but stop at the BS month of end_date_ad when the agreement is terminated; for each month without a due row, create: rent_amount = rent_in_force(session, agreement, year, month); water_amount = agreement.water_amount if water_enabled else 0; waste_amount likewise; electricity_amount 0; due_date_ad = bs_to_ad(year, month, min(due_day_bs, days_in_month)); if this is the start month: due_date_ad = max(due_date_ad, agreement.start_date_ad); opening: if start month and opening_direction == "owes": opening_applied = +opening_amount (start month only); if opening_direction == "credit" and opening_credit_remaining > 0: applied = min(opening_credit_remaining, rent_amount); opening_applied = -applied; agreement.opening_credit_remaining -= applied. Money with rentcore.money.to_money. Process months in ascending order so credit slices apply in order. Agreements whose start month is after target month get nothing.
- rent_in_force(session, agreement, year, month): latest rent_changes for the agreement with (effective_bs_year, effective_bs_month) <= (year, month) ordered desc; else agreement.monthly_rent.
- due_totals(due, session) and a batch helper that loads non-void discounts sums and non-void allocation sums (join payments where voided_at IS NULL) in few queries; ledger item dict builder with keys: id, agreement_id, bs_year, bs_month, month_label_en, month_label_ne, due_date_ad, due_date_bs {year, month, day}, tenant_id, tenant_name, unit_id, unit_label, property_id, property_name, rent_amount, electricity_amount, water_amount, waste_amount, opening_applied, billed, discounts_total, paid_total, balance, status (paid_with_discount|paid|overdue|partly_paid|unpaid), overdue_days, days_until_due (0 when overdue or paid; else days from today to due date), electricity_enabled (from agreement), reading_pending (electricity_enabled and meter_reading_id is None), meter_reading_id. All money as 2-decimal strings. Status rule exactly as §A of the phase file.
- month_view(session, bs_year, bs_month, status=None, property_id=None, q=None, today_ad=None); outstanding(session, as_of_ad=None, today_ad=None) ordered overdue first (overdue_days desc, due_date_ad asc, id asc), only balance > 0; agreement_ledger(session, agreement_id, today_ad=None) -> {agreement_id, opening_credit_remaining, current_rent (rent in force for current BS month), totals {billed, paid, discounts, balance}, items [ledger items in month order]}.
- due_detail(session, due_id) -> ledger item + discounts [{id, amount, reason, created_by_name, created_at, voided_at, voided_by_name, void_reason, is_void}] + allocations [{payment_id, receipt_no, payment_date_ad, amount, is_void}] (payments arrive Phase 11; list is empty now but the query is written) + reading summary (if reading exists: id, previous_reading, new_reading, units_used, rate_per_unit, amount, corrected flags).
- create_rent_change(session, agreement_id, effective_bs_year, effective_bs_month, new_rent, reason, user): agreement exists and active (409 AGREEMENT_NOT_ACTIVE if terminated; 404 AGREEMENT_NOT_FOUND); effective month valid (bs in range else 400 BS_DATE_OUT_OF_RANGE); not before start month (400 RENT_CHANGE_BEFORE_START); unique (409 RENT_CHANGE_EXISTS); due rows at/after the effective month: if any has a non-void discount or non-void allocation -> 409 RENT_CHANGE_CONFLICT with params {month: "Mangsir 2082"}; otherwise update rent_amount of those existing due rows with to_money(new_rent) and insert the RentChange. One transaction.
- Call ensure_dues() (a) at backend startup (in the app lifespan after migrations check), (b) at the start of GET /dues, GET /dues/outstanding, GET /agreements/{id}/ledger, GET /rent-dues/{id}, POST /meter-readings, and inside create_agreement and terminate.
Create backend/app/services/readings.py:
- current_bs(today_ad) -> (year, month).
- agreement_month_bounds(agreement) -> (start_year, start_month, end_year, end_month | None): end = BS month of end_date_ad when terminated.
- enter_reading(session, agreement_id, bs_year, bs_month, new_reading, user) -> reading: agreement exists (404 AGREEMENT_NOT_FOUND); electricity_enabled else 400 ELECTRICITY_NOT_ENABLED; month valid (400 BS_DATE_OUT_OF_RANGE); month not after current BS month (400 READING_MONTH_FUTURE); not before start month (400 READING_MONTH_BEFORE_START); not after the termination BS month (400 READING_MONTH_AFTER_END); ensure_due for that month (the due row must exist — create if missing using ensure_due); no existing reading for (agreement, month) -> 409 READING_EXISTS; previous = latest reading for the agreement with bs month strictly before this month (ordered by bs year, month desc) or agreement.electricity_start_reading (if None -> 400 ELECTRICITY_START_READING_MISSING); new_reading < previous -> 400 NEW_READING_LOWER with params {previous, new}; rate = Decimal(settings electricity_rate_per_unit, default "15"); units = new - previous; amount = rentcore.rules.electricity_amount(previous, new, rate) (catch RuleViolation "new_reading_lower" and re-raise NEW_READING_LOWER); insert MeterReading(previous_reading, new_reading, units_used, rate_per_unit, amount, entered_by=user.id, recorded_offline=False); due.electricity_amount = amount; due.meter_reading_id = reading.id; one transaction. Advisory lock: lock the agreement row (SELECT ... FOR UPDATE) before checking READING_EXISTS so two simultaneous saves cannot both pass.
- correct_reading(session, reading_id, new_reading, reason, user): reading exists (404 READING_NOT_FOUND); reason 1..300 required (schema); new < reading.previous_reading -> 400 NEW_READING_LOWER {previous}; load the agreement's readings in ascending month order from this reading onward and simulate: for each reading r in order: prev = r.previous_reading (for the first one it is fixed); r.units_used = r.new_reading - prev; if first reading: r.new_reading = new_reading; if any units_used < 0 -> 400 CORRECTION_BREAKS_CHAIN with params {month: "<MonthName> <bs_year>"} (no changes saved); else for each subsequent reading r: prev = previous reading's (possibly corrected) new_reading; r.previous_reading = prev; r.units_used = r.new_reading - prev; if units_used < 0 -> CORRECTION_BREAKS_CHAIN {month}; r.amount = to_money(units_used * r.rate_per_unit) (STORED rate kept); update each month's rent_dues.electricity_amount. Set corrected_by/corrected_at (UTC now)/correction_reason on the corrected reading only. One transaction; lock the agreement row first.
Create backend/app/services/discounts.py:
- add_discount(session, due_id, amount, reason, user): lock the due row (FOR UPDATE); 404 DUE_NOT_FOUND; balance = computed balance; amount <= 0 handled by schema; amount > balance -> 409 DISCOUNT_EXCEEDS_BALANCE with params {balance, month}; insert Discount(amount=to_money(amount), reason, created_by=user.id); return due_detail.
- void_discount(session, discount_id, reason, user): 404 DISCOUNT_NOT_FOUND; already voided -> 409 DISCOUNT_ALREADY_VOIDED; set voided_at (UTC now), voided_by, void_reason; return due_detail of its due.
Create backend/app/schemas/dues.py, readings.py, rent_changes.py, discounts.py — Pydantic request models with Field limits; extra="forbid" on all request models (consistent with Phase 9 PATCH strictness choice; state the choice again in the handover).
Create backend/app/api/dues.py, readings.py, rent_changes.py, discounts.py (or one router file per resource, mounted in main.py; thin routes: auth dependency, current user, call service, return dict). All routes under /api/v1 require a valid session (loopback or paired device as built).
Modify:
- backend/app/services/agreements.py: create_agreement — after flushing the new agreement, call ensure_due(session, agreement, start year, start month, today_ad()) inside the same transaction; terminate — after validating the end date, ensure dues for the agreement through the BS month of end_date_ad (with today_ad as the target) inside the same transaction before setting status; update_terms — keep Phase 9 rules and add: if electricity_enabled was True and is being set to False, or electricity_start_reading is being changed, and the agreement has any MeterReading rows -> 409 ELECTRICITY_HAS_READINGS; changing water_amount/waste_amount/water_enabled/waste_enabled/due_day_bs affects only dues created later (do not touch existing due rows; state this in the handover and confirm with a test).
- backend/app/api/agreements.py + services/agreements.py detail: return the real rent_changes list (ascending effective month: id, effective_bs_year, effective_bs_month, month_label_en/ne, new_rent, reason, created_by_name, created_at), current_rent, and opening_credit_remaining as a 2-decimal string.
- backend/app/main.py: mount new routers; call ensure_dues() at startup (after schema check; catch and log errors without crashing the server — dues must never block login).
- backend/app/api/<error handler location>: extend the RuleViolation → HTTP status mapping centrally (table): known codes -> status: NEW_READING_LOWER, READING_MONTH_FUTURE, READING_MONTH_BEFORE_START, READING_MONTH_AFTER_END, ELECTRICITY_NOT_ENABLED, ELECTRICITY_START_READING_MISSING, BS_DATE_OUT_OF_RANGE, RENT_CHANGE_BEFORE_START, CORRECTION_BREAKS_CHAIN -> 400; READING_EXISTS, DISCOUNT_EXCEEDS_BALANCE, DISCOUNT_ALREADY_VOIDED, RENT_CHANGE_EXISTS, RENT_CHANGE_CONFLICT, ELECTRICITY_HAS_READINGS, AGREEMENT_NOT_ACTIVE -> 409; *_NOT_FOUND -> 404; lowercase rentcore codes new_reading_lower -> NEW_READING_LOWER (400), allocation_not_positive -> ALLOCATION_NOT_POSITIVE (400), allocation_exceeds_balance -> ALLOCATION_EXCEEDS_BALANCE (409), negative_balance -> 500 INTERNAL_ERROR (never expected); unknown -> 500. Errors raised inside services use the UPPER_CASE API code; the handler uppercases a lowercase incoming code as the general rule. Document the table in the handover.
- docs/API_DOCUMENTATION.md, docs/DATABASE_SCHEMA.md (three new tables), docs/DEVELOPMENT_SETUP.md (nepali-datetime pinned version; RENTAPP_FAKE_TODAY for demos/tests; migration 0003 + backup-before-migrate reminder), docs/TROUBLESHOOTING.md, docs/CHANGELOG.md, requirements.txt, packages/rentcore/pyproject.toml (dependencies = ["nepali-datetime==<pinned>"]).

Endpoint contract (routes under /api/v1; all require auth):
- GET /dues?bs_year=&bs_month=&status=&property_id=&q= -> 422 if bs_year/bs_month missing or not ints; 400 BS_DATE_OUT_OF_RANGE if out of range; calls ensure_dues first; {items:[ledger item...], total, totals:{billed, paid, discounts, balance}} ordered by property name, unit label, tenant name. status accepts paid|paid_with_discount|partly_paid|overdue|unpaid. q matches tenant name (case-insensitive contains).
- GET /dues/outstanding?as_of= (optional ISO AD date; default today_ad()) -> same item shape; only balance > 0; ordered overdue_days desc, due_date_ad asc, id asc; {items, total, totals}.
- GET /rent-dues/{id} -> due detail (see service); 404 DUE_NOT_FOUND.
- GET /agreements/{id}/ledger -> {agreement_id, opening_credit_remaining, current_rent, totals, items}; 404 AGREEMENT_NOT_FOUND.
- POST /agreements/{id}/rent-changes {effective_bs_year, effective_bs_month, new_rent (>0), reason? (<=300)} -> 201 change + current_rent; errors as above.
- GET /agreements/{id}/readings -> {items:[{id, agreement_id, bs_year, bs_month, month_label_en/ne, previous_reading, new_reading, units_used, rate_per_unit, amount, entered_by_name, corrected_by_name, corrected_at, correction_reason}], total}; 404 AGREEMENT_NOT_FOUND.
- POST /meter-readings {agreement_id, bs_year, bs_month, new_reading (>=0)} -> 201 {reading, due: ledger item for that month}; errors as above.
- PATCH /meter-readings/{id} {new_reading (>=0), reason (1..300 required)} -> 200 {reading, due: ledger item of that reading's month, affected_months: [ledger items of every month recalculated]}.
- POST /rent-dues/{due_id}/discounts {amount (>0), reason (1..300 required)} -> 201 due detail.
- POST /discounts/{id}/void {reason (1..300 required)} -> 200 due detail.
All money out as 2-decimal strings; dates ISO AD; BS shapes as {year, month, day}; month labels "Mangsir 2082" (en) and "मंसिर 2082" (ne) in every item (these labels are data from bs_calendar, not UI translation; Phase 12 moves display strings into the catalogue).

### Desktop (apps/desktop)
Create:
- src/views/dues_view.py — Dues page: header with BS year (dropdown 2070..2100 default current) and month (dropdown of 12 English month names, default current), Apply updates; filter row: status dropdown (All + 5 statuses), property dropdown (All + properties), tenant search field (Enter/search icon -> server q); totals cards (billed, paid, discounts, balance for the filtered month); table (DataTable or a Column of rows; keep the pattern used in Phase 9 lists) with columns Tenant, Unit, Rent, Electricity, Water, Waste, Discounts, Paid, Balance, Status, Overdue; electricity cell shows "pending" (reading pending) or "750 (50 × 15)"; status cell uses the raw status word mapped via labels.py to readable English text; row click opens due detail dialog; row actions menu or trailing buttons: Enter reading (disabled when reading exists), Correct reading (disabled when no reading), Add discount, Open agreement ledger (navigates to agreement detail).
- src/views/due_detail_dialog.py — breakdown lines (rent, electricity units × rate or "Reading pending", water, waste, opening applied (+/−), discounts, paid, balance), month, due date (BS and AD), status and overdue days; discounts history table with void buttons (void dialog: reason required); allocations list (Phase 11 placeholder text when empty).
- src/components/bs_month_field.py — reusable BS year + month dropdown pair (labels via labels.py), value (year, month), default current BS month from a local helper that calls the server calendar? No calendar in the desktop: use a tiny GET /calendar/today endpoint? Keep simple: add GET /api/v1/calendar/today -> {ad: "2025-12-27", bs: {year, month, day}, month_label_en, month_label_ne} (auth required) for the desktop to prefill "today" and the current BS month; document it.
- src/views/agreement_ledger_section.py (or extend agreement_detail_view.py) — header facts (current rent, advance credit remaining, total outstanding), months table (month, rent, electricity, water, waste, opening, discounts, paid, balance, status, overdue), totals row; buttons: Record rent change, Enter reading, Correct reading (per row), View due.
- src/views/dialogs/reading_dialog.py (enter: month default current, previous reading shown read-only — fetched from the latest reading or agreement start reading via existing data, new reading field, rate from settings shown, live preview units × rate = amount formatted with rentcore-like formatting via the desktop's existing money formatting), correct_reading_dialog.py (new value, reason, warning text "Later months recalculate; the chain must stay valid"), discount_dialog.py (amount, reason, shows remaining balance; max hint), rent_change_dialog.py (effective month, new rent, reason; list of existing changes shown; warning when a month has money on it -> server refuses).
Modify:
- src/views/shell_view.py — add "Dues" to the navigation rail (between Tenants and Payments), render Dues page; keep Payments/Dashboard/Reports placeholders.
- src/views/agreement_detail_view.py — replace the "Monthly dues — Phase 10" and "Rent changes — Phase 10" placeholders with the real ledger section and rent-change history.
- src/api_client.py — methods: get_today_calendar(), list_dues(bs_year, bs_month, status=None, property_id=None, q=None), outstanding_dues(as_of=None), get_due(id), get_ledger(agreement_id), create_rent_change(agreement_id, payload), list_readings(agreement_id), create_reading(payload), correct_reading(id, payload), add_discount(due_id, payload), void_discount(id, payload). Error parsing unchanged.
- src/labels.py — all new visible strings and messages for every new error code (EN only; keep the dictionary structure so Phase 12 can add NE).
Behaviour: all API calls off the UI thread (Phase 6 pattern); after any change (reading, correction, discount, rent change) refresh the current view and totals; money displayed with the desktop's existing money format; no floats; month labels from the API payloads (not computed in the desktop); default BS month = today's BS month from GET /calendar/today; settings change "electricity_rate_per_unit" is read from GET /settings for the rate preview only.

## 5. Out of scope — do not build
Payments, allocations, receipt numbers, receipts or PDF (Phase 11); dashboard, reminders, reports, exports (Phase 15); phone screens, sync, review items (Phase 14); Nepali UI translation (Phase 12; month_label_ne in payloads is data from bs_calendar, not a translated UI); full BS day picker, AD date switch, AD entry for due dates (Phase 13); editing/deleting a rent change or a due (no delete paths); editing an agreement's monthly_rent directly via PATCH (rent changes only); deleting readings (correction only); changing a discount (void only); roles/permissions; new desktop/backend packages beyond nepali-datetime; changes to migration 0001/0002; seed script changes.

## 6. Tests (backend/tests; rentdb_test; clean rows between tests; use monkeypatch or env RENTAPP_FAKE_TODAY — prefer a conftest fixture that sets the fake today per test and clears it)
Calendar (rentcore tests as listed in §4) plus API-level date sanity (BS labels in payloads).
test_dues.py:
- Due generation: agreement starting in BS month M with due day 5 -> start-month due exists on creation; start date mid-month (day 18) -> start due date = later of day-5 date and start date; rent, water, waste values copied; electricity 0 and reading_pending true; opening owes 3000 -> opening_applied +3000.00 on the start due only; opening credit 5000 with rent 12000 -> start due opening_applied −5000.00 and opening_credit_remaining 7000.00; next month due takes −5000.00 and remaining 2000.00; third month −2000.00 and remaining 0.00. ensure_dues called twice creates nothing the second time. With fake today in a later BS month, dues exist for every month from start month to that month (and not after). Terminated agreement: dues exist through the end BS month and none after; terminating mid-month keeps the full last month (D-26).
- Rent in force: rent change effective from month X updates untouched dues at/after X and not earlier; a month with a payment/discount -> 409 RENT_CHANGE_CONFLICT; a change before the start month -> 400 RENT_CHANGE_BEFORE_START; duplicate month -> 409 RENT_CHANGE_EXISTS; future-dated change applies only when later dues are created; agreement detail rent_changes sorted ascending with labels.
- Status and overdue: unpaid (paid 0, today <= due date, days_until_due >= 0); overdue (fake today 3 days after due date -> overdue_days 3, status overdue); partly_paid after a discount only (partly_paid); paid_with_discount when balance 0 and discounts > 0; exact balance paid. month view totals equal the sum of item lines; filters (status, property_id, q) tested; outstanding ordered overdue first and excludes balance 0; all money fields are 2-decimal strings; auth required on each new route (401).
test_readings.py:
- Happy path: Sita (start reading 1200, rate 15) reading 1250 in the start month -> previous 1200, units 50, amount 750.00, rate stored 15, due electricity_amount 750.00 and reading_pending false; change the setting rate to 16 afterwards -> the due and reading keep 15 and 750.00; next month reading 1300 -> previous 1250, units 50, amount 800.00 at rate 16.
- Refusals: second reading same month -> 409 READING_EXISTS; lower than previous -> 400 NEW_READING_LOWER with params.previous; future BS month (fake today) -> 400 READING_MONTH_FUTURE; month before start -> 400 READING_MONTH_BEFORE_START; month after termination month -> 400 READING_MONTH_AFTER_END; agreement without electricity -> 400 ELECTRICITY_NOT_ENABLED; unknown agreement -> 404; reading in the start month allowed and previous = start reading (D-21); start reading 0 allowed.
- Correction: correct 1250 -> 1260 with reason: units 60, amount 900.00 at stored rate 15, due updated; corrected_by/at/reason stored; next month reading 1300 -> its previous becomes 1260, units 40, its amount recomputed with its OWN stored rate; correcting to 1310 when next month is 1300 -> 400 CORRECTION_BREAKS_CHAIN with the next month label and NO rows changed; reason missing -> 422; unknown reading -> 404; correction keeps the stored rate even after the settings rate changed.
test_discounts.py:
- Add discount 1000 on a 9000-balance due -> discount row with reason and created_by; balance 8000; status partly_paid (paid 0) then paid after allocation (Phase 11 test covers paid path; here test paid_with_discount by paying through the service or skip until Phase 11 and state it).
- Discount equal to balance -> allowed, balance 0, status paid_with_discount; discount 1 paisa over balance -> 409 DISCOUNT_EXCEEDS_BALANCE with params.balance; amount 0 or negative -> 422; missing/blank reason -> 422; second discount uses the new remaining balance.
- Void: sets voided_at/by/reason; balance restored; already voided -> 409 DISCOUNT_ALREADY_VOIDED; unknown -> 404; history shows voided rows marked and active rows; due detail lists both.
- Agreement PATCH: disabling electricity after a reading exists -> 409 ELECTRICITY_HAS_READINGS; changing the starting reading after a reading exists -> 409 ELECTRICITY_HAS_READINGS; changing water_amount leaves existing dues unchanged and affects the next created due (test with fake today in the next BS month); changing due_day_bs leaves existing due dates unchanged.
- Error-code mapping test: lowercase rentcore codes from the shared table map correctly (e.g. via the rules endpoint or a direct handler test) — state how you tested it.
- Month-end edge: due_day_bs 30 in a 29-day month -> due date uses min(due_day_bs, days_in_month) (test with a real month from bs_calendar that has fewer days than due_day_bs — e.g. due_day_bs 30 in a 29-day month).
Run: python -m pytest -q from the repository root — all rentcore, backend and mobile pure tests pass; paste the summary.

Manual walk (you do with the dev backend + desktop; paste one line per step):
- Backup (scripts/backup_dev.py), then apply migration 0003 to rentdb_dev; run seed if needed; start backend + desktop; log in.
- Create (or reuse) an agreement starting in the current BS month (Sita: Flat 2B, rent 9000, due day 5, deposit 9000, electricity on reading 1200, water 500, waste 300): agreement detail now shows the start-month due with rent 9,000, electricity pending, water 500, waste 300, balance 9,800; Dues page for the current BS month lists Sita with status unpaid (or overdue depending on today's day vs day 5 — say which you see).
- Dues page: enter reading 1250 -> electricity 750 (50 × 15); row shows balance 10,550; reading pending disappears. Try a lower reading (1200) -> refused with the previous-reading message; try a second reading same month -> refused; try a future BS month in the dialog -> refused.
- Correct the reading to 1260 with reason "misread" -> units 60, amount 900, balance 10,700, correction shown with your name and reason.
- Add discount 500 with reason "water leak" -> balance 10,200, status partly_paid, discount line and history shown; add a discount larger than the balance -> refused; void the discount with reason "wrong tenant" -> balance back to 10,700, history shows the voided row.
- Record a rent change effective next BS month: 9000 -> 9500, reason "annual"; history shows it; current month unchanged; a change for the current month while a discount/payment exists -> refused (or accepted if the test due has none — state exact result with RENTAPP_FAKE_TODAY set to next month to show the new rent applied to the new month's due).
- Terminate a scratch agreement today -> dues up to this BS month stay, no future dues appear; a reading in a later month is refused.
- Restart the backend -> Dues page still shows the same rows; no duplicates on repeated runs (row count unchanged).
- Update docs (API_DOCUMENTATION, DATABASE_SCHEMA, DEVELOPMENT_SETUP, TROUBLESHOOTING, CHANGELOG).
Commit with message "Phase 10: BS calendar, rent dues, readings, rent changes and discounts (API + desktop)"; working tree clean; no data files or .env committed. Confirm the migration 0003 upgraded rentdb_dev (paste output) and downgrade/upgrade round trip on rentdb_test.

## 7. Acceptance criteria (Agent 1 will check each)
- bs_calendar facade complete per §4, only file importing nepali-datetime, pure-Python dependency check reported, tests pass; out-of-range raises RuleViolation.
- Migration 0003 creates the three tables exactly per ARCHITECTURE §5.3; 0001/0002 untouched; downgrade works.
- Due generation idempotent and correct (start month due date, opening owes/credit, rent in force, termination end month, water/waste copy); no stored balances; statuses and overdue days per §A; all listed endpoints/fields/error codes exist and are tested; money is 2-decimal strings.
- Reading create/correction chain rules enforced with locks; stored rate kept; correction recalculates forward or refuses with the breaking month.
- Agreement start/terminate/PATCH changes done; rates and settings read from app_settings; RENTAPP_FAKE_TODAY works and is documented as dev/test only.
- Desktop: Dues page, due detail, real agreement ledger, reading/discount/rent-change dialogs, due-day and water/waste edits behave as specified; all strings via labels.py; calls off UI thread; nav has Dues; Payments/Dashboard/Reports remain placeholders; no floats.
- Manual walk recorded; all tests pass; docs updated; no Agent 1 document changed by Agent 2; commit exists.
- Decisions recorded for Agent 1: the status result for a partly discounted month as implemented; confirmation that budget/time allowed only nepali-datetime (no WeasyPrint etc.); any new edge rule you had to decide (list them).

## 8. Out-of-scope edits
Do not change: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, docs/phases/*, lessons/*, scripts/*, apps/mobile/*, migrations 0001/0002, Phase 5–8 auth/devices/pairing behaviour, rentcore/money.py and rentcore/rules.py semantics (you may add bs_calendar.py and its tests only), settings keys beyond none (no new settings keys in this phase).

## 9. Commands you may run
Repo root with .venv active: pip install nepali-datetime==<ver>, pip show, python -m pytest -q, python scripts/backup_dev.py, python scripts/run_backend.py [--lan] (stop before finishing), alembic from backend/ for 0003, mysql client for SHOW TABLES on rentdb_dev/rentdb_test, python scripts/check_env.py, git ... . apps/desktop: $env:RENTAPP_EXTERNAL_BACKEND="1"; flet run (stop before finishing). Do not touch rentdb; do not run flet build; do not push or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections; "none" where it applies) with exact outputs: pytest summary, nepali-datetime version + Requires line, migration 0003 output, the final error-code/status list, the list of known calendar pairs used, the manual walk result lines, and any edge rule you had to decide. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md (for example nepali-datetime brings a compiled dependency), stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### Saving a reading — the request path

```
Desktop reading dialog (month, new reading; preview only)
  -> POST /api/v1/meter-readings   (Bearer token)   {agreement_id, bs_year, bs_month, new_reading}
  -> schema check (Pydantic, extra fields forbidden) -> 422 VALIDATION_ERROR
  -> service.readings.enter_reading(session, ...)   ONE transaction:
       1. lock agreement row (SELECT ... FOR UPDATE)
       2. agreement exists? electricity_enabled?  else 404 / 400 ELECTRICITY_NOT_ENABLED
       3. month range? bs 2070..2100, <= current BS month, >= start month, <= end month (if terminated)
       4. ensure_due(agreement, month)              (the month's due row exists)
       5. reading exists for (agreement, month)?    -> 409 READING_EXISTS
       6. previous = last reading before month, else electricity_start_reading
       7. new < previous?                           -> 400 NEW_READING_LOWER {previous, new}
       8. rate = settings electricity_rate_per_unit ("15")
          units = new - previous; amount = rentcore.rules.electricity_amount(previous, new, rate)
       9. insert meter_readings row (stored rate, entered_by = me)
          due.electricity_amount = amount; due.meter_reading_id = reading.id
      10. commit
  <- 201 {reading, due}   (money as strings, month labels en/ne)
Desktop: refresh the Dues row and agreement ledger; show the month's new balance.
```

### The ledger calculation, one place

```
rent_dues row + non-void discounts + non-void payment_allocations
        │
        ├─ billed    = rent + electricity + water + waste + opening_applied      (rentcore.rules.bill_total)
        ├─ discounts = Σ discounts.amount (voided_at IS NULL)
        ├─ paid      = Σ allocations.amount (payments.voided_at IS NULL)
        ├─ balance   = billed − discounts − paid                                 (rentcore.rules.month_balance)
        ├─ overdue_days = max(0, today_ad() − due_date_ad) when balance > 0
        └─ status: paid_with_discount | paid | overdue | partly_paid | unpaid
```

`today_ad()` is the only source of "today" in services. Set `RENTAPP_FAKE_TODAY=2025-12-14` in the backend terminal (or a test) to see "overdue by 3 days" on Mangsir 5 (due 2025-12-04); remove it to return to the real Nepal date.

### The calendar facade (why one file)

- `rentcore/bs_calendar.py` is the only file that imports `nepali-datetime`. If Phase 13's verification (spike S5) finds a data problem, switch the engine in one file; tests in `test_bs_calendar.py` stay.
- Supported range BS 2070–2100. Outside the range the facade raises `RuleViolation("bs_date_out_of_range")`; API answers 400 `BS_DATE_OUT_OF_RANGE`. Nothing is clamped or guessed.
- `bs_month_start`/`bs_month_end` always come from conversion; a month is never 30 days. `bs_month_lengths(year)` gives real lengths (29–32).
- `nepal_today()` uses the fixed UTC+05:45 offset, so it works on Windows without a timezone database.

### Error codes added or changed in this phase

| Code | HTTP | When |
|---|---|---|
| `BS_DATE_OUT_OF_RANGE` | 400 | BS year/month/day outside range or not a real date |
| `READING_MONTH_FUTURE`, `READING_MONTH_BEFORE_START`, `READING_MONTH_AFTER_END` | 400 | Month outside the allowed window |
| `NEW_READING_LOWER` | 400 | New reading below the previous reading (`params.previous`, `params.new`) |
| `CORRECTION_BREAKS_CHAIN` | 400 | A later month's reading would become negative (`params.month`) |
| `ELECTRICITY_NOT_ENABLED`, `ELECTRICITY_START_READING_MISSING` | 400 | Agreement has no electricity, or no starting reading |
| `READING_EXISTS` | 409 | A reading already exists for that agreement and month |
| `DISCOUNT_EXCEEDS_BALANCE` | 409 | Discount larger than the remaining balance (`params.balance`, `params.month`) |
| `DISCOUNT_ALREADY_VOIDED` | 409 | Voiding a voided discount |
| `RENT_CHANGE_EXISTS`, `RENT_CHANGE_CONFLICT` | 409 | Same effective month twice; a month at/after it already has money on it (`params.month`) |
| `RENT_CHANGE_BEFORE_START` | 400 | Effective month earlier than the agreement start month |
| `ELECTRICITY_HAS_READINGS` | 409 | Switching electricity off or editing the starting reading after readings exist |
| `DUE_NOT_FOUND`, `READING_NOT_FOUND`, `DISCOUNT_NOT_FOUND` | 404 | Unknown id |
| `ALLOCATION_NOT_POSITIVE` / `ALLOCATION_EXCEEDS_BALANCE` | 400 / 409 | Mapping of the Phase 3 rentcore codes; used from Phase 11 |

**Safe to change yourself:** table column order and widths, dialog wording, labels, empty-state texts, default month in dialogs, the number of summary cards.
**Do not change without understanding:** the due-generation rules (start-month due date, opening owes/credit slices, termination end month), the reading chain lock and correction loop, the discount balance check under the due lock, the status order, `today_ad()` as the only clock, money-as-string serialisation, and the `RuleViolation → HTTP` mapping table.

---

## G. Execution instructions

| Terminal | Folder | Command | Success |
|---|---|---|---|
| backup | `<repo>` | `python scripts/backup_dev.py` | backup file printed |
| migration | `<repo>` | `cd backend; python -m alembic upgrade head` | "Running upgrade 0002 -> 0003" |
| tests | `<repo>` | `python -m pytest -q` | all passed |
| 1 — backend | `<repo>` | `python scripts/run_backend.py` | HTTPS 8443 ready |
| 2 — desktop | `apps/desktop` | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens; login works |

Demo date tip: to repeat the overdue example, stop the backend and start it with `$env:RENTAPP_FAKE_TODAY="2025-12-14"` (PowerShell) before `python scripts/run_backend.py`; clear it afterwards (`Remove-Item Env:RENTAPP_FAKE_TODAY`). Remember the current BS month changes with the date; use the Dues month picker.

Walk-through to repeat yourself:
1. Start backend + desktop, log in. Dues → month = current BS month. Sita's agreement (started this BS month) shows a row: rent 9,000, electricity "pending", water 500, waste 300, balance 9,800, status unpaid or overdue depending on today vs the due day.
2. Click the row → Enter reading → previous 1,200, new 1,250, rate 15, preview 750 → Save. Row shows electricity 750 (50 × 15), balance 10,550, reading pending gone.
3. Enter reading again for the same month → refused ("A reading already exists for this month"). Enter 1,240 (lower than 1,250 in the same attempt or via another agreement) → refused with the previous reading in the message. Pick next BS month (future) → refused.
4. Correct the reading: 1,260, reason "misread" → electricity 900, balance 10,700; agreement ledger shows the correction by your name, time and reason.
5. Add discount 500, reason "water leak" → balance 10,200, status partly paid, discount line; try 20,000 → refused with the balance shown; void the 500 discount with reason → balance 10,700; history shows the voided row.
6. Rent change: effective next BS month, 9,000 → 9,500, reason "annual". Current month unchanged. With `RENTAPP_FAKE_TODAY` set to next month and the backend restarted, the Dues page for that month shows the new due at 9,500 (and the old months unchanged). A change for the current month when a discount or payment exists → refused with `RENT_CHANGE_CONFLICT`.
7. Enter a reading in the next BS month (e.g. 1,300) and also set the electricity rate in Settings to 16: the older month keeps its stored 15; the new month uses 16.
8. Restart the backend; open Dues again: same rows, no duplicates.

Stopping/restarting: Ctrl+C both terminals; start the backend first. Data stays in `rentdb_dev`.

**Common errors and fixes**

| What you see | Cause | Fix |
|---|---|---|
| `alembic` fails with "Can't locate revision" or a duplicate table | Database state from an old attempt | Restore the backup, then `cd backend; python -m alembic upgrade head` |
| `ModuleNotFoundError: nepali_datetime` (or similar) | Package not installed in `.venv` | `.\\.venv\\Scripts\\Activate.ps1`, then `pip install -r requirements.txt`, restart backend |
| `BS_DATE_OUT_OF_RANGE` when opening Dues | Year/month outside BS 2070–2100, or the wrong month was sent | Pick a month inside 2070–2100; check `RENTAPP_FAKE_TODAY` is a sensible date |
| Dues page empty for the current month although an agreement exists | Agreement's start BS month is in the future, or the backend was started before the agreement existed — open the Dues page once to trigger `ensure_dues` | Check the agreement start date; reopen Dues |
| Electricity shows "pending" after saving a reading | The reading was saved for a different month/agreement | Open the agreement ledger; check the reading's month; re-enter under the right month (or correct it) |
| Overdue count wrong by a day | The PC's timezone is not Nepal; `today_ad()` must be the Nepal date | Services use `nepal_today()`; do not use `date.today()`. Report if any service calls `date.today()` |
| Discount refused with balance X | Another payment/discount changed the balance in the meantime | Refresh the due; enter an amount ≤ the shown balance |
| `RENT_CHANGE_CONFLICT` | A month at/after the chosen month already has a payment or discount | Choose a later effective month, or void the payment/discount first |
| Backend start logs "ensure_dues failed" but the app still logs in | Scheduled catch-up failed (e.g. migration not applied) | Run migration 0003; fix the logged error; the app stays usable so dues must never block login |

---

## H. Testing and verification checklist

**Automated**
- [ ] `python -m pytest -q` from `<repo>`: all rentcore + backend + mobile pure tests pass; paste the summary and new-test count.
- [ ] Tests prove: calendar pairs both ways, month lengths, out-of-range error; due generation idempotent, start-month due date, opening owes and credit slices, rent in force, water/waste copy, termination end month; reading chain (create, refusals, stored rate, correction forward recalculation and chain-break refusal); discount limit, void, history; agreement PATCH restrictions; money as strings; 401 without token.

**Functional (desktop)**
- [ ] Dues page: month picker, filters (status/property/tenant search) and totals work; totals equal the sum of rows.
- [ ] Reading entry and correction from both the Dues row and the agreement ledger; preview uses the Settings rate; server result displayed after refresh.
- [ ] Discount add + void; history shows who and when; balance restores after void.
- [ ] Rent change: future month uses the new rent; earlier months unchanged; conflict refused with a readable message.
- [ ] Agreement detail: real ledger (no placeholder), current rent, advance credit remaining (Hari's agreement with 5,000 paid ahead shows credit being used month by month), totals.
- [ ] Overdue example with `RENTAPP_FAKE_TODAY`: due day 5, fake today Mangsir 8 → overdue_days 3 shown; after full discount → status paid_with_discount; after partial discount → partly_paid.

**Negative**
- [ ] Future reading month, month before start, month after termination (terminated scratch agreement) → each refused with its code.
- [ ] Lower reading than previous → refused with the previous value in the message.
- [ ] Second reading same month → refused.
- [ ] Discount over the balance → refused; void twice → refused.
- [ ] Rent change before start month → refused; duplicate effective month → refused.
- [ ] Electricity off with readings present → refused; starting reading edit with readings present → refused.
- [ ] `GET /api/v1/dues` without a token → 401; with a BS year 2060 → 400 `BS_DATE_OUT_OF_RANGE`.

**Regression**
- [ ] Phase 9 screens work: properties, units, tenants, start/terminate agreement (now also creating dues), archive rules.
- [ ] Phase 8 pairing/login still works on the desktop and phones (phone home unchanged).
- [ ] `python scripts/check_env.py` ALL GOOD; `python scripts/backup_dev.py` works; take a backup after the phase.
- [ ] `git status` clean; Phase 10 commit present; no `.env`, data or database files committed.

---

## I. Completion gate

- [ ] Section H ticked with evidence (automated summary, manual walk notes).
- [ ] Handover has all 10 sections plus: nepali-datetime version and Requires line (pure Python confirmed), calendar pairs used, migration 0003 output, final error-code/status list, the partly-discounted status result as implemented, any edge rule decided.
- [ ] Agent 1 verifies: route/rule contract of prompt §4; service-level ledger equals ARCHITECTURE §5.4; `ensure_dues` idempotent; reading chain lock and correction loop; discounts under lock; status order; no float money; no DELETE; only migr. 0003 added; no new package beyond nepali-datetime.
- [ ] Desktop: Dues page real, agreement ledger real, dialogs and error mapping present, all strings in labels.py, API calls off the UI thread; placeholders removed; Payments/Dashboard/Reports still placeholders.
- [ ] Local commit exists; Agent 1 verdict DONE; PHASE_PROGRESS updated.
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. Why does the app store rent, charges, discounts and payments as separate facts instead of storing the month's balance?
2. A tenant starts on Mangsir 18 with due day 5. What is the start month's due date, and what happens to the due date in the following months? Why?
3. How do "tenant owes 3,000" and "tenant paid ahead 5,000" change the start-month due and the months after it?
4. A tenant's electricity reading for the start month is 1,200 → 1,250 at rate 15, and the rate changes to 16 next month. What amounts does each month show, and why?
5. You saved next month's reading as 1,300, then notice the previous month was misread and should be 1,260. What happens to the next month's units and amount? When is the correction refused?
6. Why can a discount not be edited and instead only be voided with a reason?
7. Why is `today_ad()` used instead of `date.today()`, and how do you make "overdue by 3 days" repeatable for a demo?

Self-check answers:
1. Because balance and status are derived from those facts; a stored balance would go stale after a void, a correction or a late reading. One calculation function keeps every screen and report in agreement.
2. Start month: the later of Mangsir 5 and Mangsir 18 — so Mangsir 18 (D-09). Later months: day 5 normally, because no pro-rating and the special rule is start-month only; the tenant is never shown overdue on day one.
3. "Owes 3,000" adds +3,000 (opening_applied) to the start-month bill only. "Paid ahead 5,000" applies min(remaining credit, rent) as a negative amount on each month's bill in order (start month first) until the credit is used up; the agreement's opening_credit_remaining goes down by the same amounts.
4. Start month: 50 units × 15 = 750, because the rate is copied at saving and stored on the reading. Next month: its own reading uses the Settings rate at that moment (16), so 50 × 16 = 800 if units are 50. Changing the Settings rate later never changes a saved reading.
5. The correction recalculates forward: the next month's previous reading becomes 1,260, its units drop to 40, and its amount is recomputed with its own stored rate; both dues update together. It is refused with `CORRECTION_BREAKS_CHAIN` if the next month's new reading (1,300) would be lower than the corrected previous value (e.g. correcting this month to 1,310).
6. A discount reduces money owed without money coming in; keeping the row and voiding it with a reason and a user keeps a full audit trail. Editing would erase what was agreed earlier.
7. Because "today" must be the Nepal date even if the PC clock/timezone is different, and one helper can be injected in tests/demos via `RENTAPP_FAKE_TODAY` — reproducible overdue numbers without waiting for real days.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** test summary and new-test count; nepali-datetime version and dependency check; calendar pair list; migration 0003 upgrade output; final error-code/status list; the partly-discounted status result; any edge rule you decided; manual walk notes.

**Files to preserve and pass forward:** `rentcore/rentcore/bs_calendar.py` + tests; `backend/app/services/dues.py`, `readings.py`, `discounts.py`, `clock.py`; schemas and API modules; migration `0003_dues_readings_discounts`; desktop Dues views, dialogs and components; `docs/API_DOCUMENTATION.md`, `docs/DATABASE_SCHEMA.md`; dev data with Sita's and Hari's agreements.

**What Phase 11 needs from you:** working dues with readings and discounts; ledger items with `paid_total` from non-void allocations (zero for now); `today_ad()`; BS calendar; the error-code table with the allocation codes ready. Phase 11 adds payments split across months, receipt numbering per BS year, voiding, payment history, advance-month dues and the receipt PDF after the Nepali shaping check (spike S4).
