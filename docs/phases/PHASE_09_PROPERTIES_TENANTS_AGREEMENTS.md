# Phase 9 — Properties, Units, Tenants and Agreements

Requirements: **PROP-01…04**, **TEN-01…04** (TEN-05 is deferred), **AGR-01**, **AGR-02**, **AGR-04**, **AGR-05 (summary part)**, **USR-03** (attribution), **CHG-01** (charge ticks at agreement start).
Desktop UI text stays English in this phase (Nepali arrives in Phase 12). Dates are entered and shown in AD until Phase 13 adds the BS picker.
Estimated time: 12–16 hours.

---

## A. Phase overview

**What is built:** the first real business screens, backed by real endpoints and rules.

Backend (FastAPI + services + SQLAlchemy, tested):
- **Properties** — list (active / include archived), create, edit, archive. Archiving a property is refused while any of its units has an active agreement (`PROPERTY_HAS_ACTIVE_AGREEMENT`); otherwise the property and its units are archived together.
- **Units** — list (by property, or filter by status), create, edit, archive. Unit label is unique per property among non-archived units. Archiving a unit is refused while it has an active agreement.
- **Occupancy is derived, never stored as truth:** a unit is "occupied" when an active agreement points at it. Lists return `status: occupied/vacant`, `tenant_name`, `tenant_id`, `agreement_id` for each unit.
- **Tenants** — list (active / former / all, search by name or phone), create, edit, archive (refused with active agreement), detail with profile and current agreement summary.
- **Agreements (open-ended)** — `POST /agreements` with: tenant, unit, start date (AD for now), monthly rent, due day (BS day 1–30, default from Settings), deposit amount, opening balance (owes / paid ahead + amount + note), charge ticks (electricity on/off + starting reading; water on/off + amount; waste on/off + amount). Refusals: unit occupied (`UNIT_OCCUPIED`), tenant already has an active agreement (`TENANT_HAS_ACTIVE_AGREEMENT`), archived unit/tenant, electricity ticked without a starting reading, bad ranges. One transaction; the unit row is locked (`SELECT … FOR UPDATE`) so two simultaneous starts cannot occupy one unit twice.
- `GET /agreements` (list with tenant, unit, property names, status), `GET /agreements/{id}` (detail incl. rent-change history placeholder and opening credit remaining), `PATCH /agreements/{id}` (non-financial terms only: due day, deposit, water/waste ticks and amounts, electricity starting reading while no readings exist — this phase has no dues yet), `POST /agreements/{id}/terminate` (end date AD ≥ start date, reason; sets status and end date; the unit becomes vacant automatically).
- **Attribution:** every created record stores `created_by` = logged-in user; responses include creator display name where useful.
- **Settings used:** default due day for new agreements.

Desktop (Flet):
- **Properties page** (real): property list with unit counts; add/edit/archive with confirmation dialogs; property detail: address, units table (label, type, floor, status, tenant), add/edit/archive unit, "Start agreement" on vacant units.
- **Tenants page** (real): search box, list (name, phone, status, current unit), add/edit/archive; tenant detail: profile, current agreement summary card (unit, rent, due day, deposit, charges, start date), "Start agreement" button (chooses a vacant unit), "View agreement".
- **Agreement detail page**: summary, charge lines, opening balance line, terminate action (dialog with end date + reason), placeholders: monthly dues/ledger and rent changes ("Built in Phase 10").
- New forms validate in the UI and show server error codes as field messages; the API remains the authority.

**Why this phase is necessary:** these records are the backbone every later feature hangs on: rent dues (Phase 10) belong to agreements; payments and receipts reference tenants and agreements; sync sends them to the phone. The rules here (one active agreement per unit and per tenant; derived occupancy; opening balances; charge ticks) must be enforced on the server before any money is calculated.

**After this phase you can:** add your real buildings, units and tenants; start and end agreements with the right charges; search; understand why archived is not deleted; and see who created what.

---

## B. Learning objectives

### 1. REST resources and why the API mirrors the nouns

- **Meaning:** each thing (property, unit, tenant, agreement) has a URL; actions are HTTP verbs; related lists are nested (`/properties/{id}/units`). Clean resources stay readable and stable as the app grows.
- **Compare:** Laravel `Route::apiResource(...)`; here the routes are explicit functions, which for nine routes is clearer.
- **Example:** `POST /api/v1/tenants` body `{"full_name": "Sita Sharma", "phone": "9800000001"}` → `201 {"id": 3, "full_name": "...", ...}`.

### 2. Request validation with Pydantic schemas

- **Meaning:** a Pydantic model describes the body: names, types, length limits. FastAPI rejects a wrong body with 422 before your code runs. Rules that need other data (is the unit free?) live in the service.
- **Where used:** `backend/app/schemas/properties.py`, `tenants.py`, `agreements.py`.
- **Compare:** Laravel FormRequest rules; the Pydantic class is the rule list and the parsed object in one.
- **Example:**

```python
from decimal import Decimal

from pydantic import BaseModel, Field


class AgreementCreate(BaseModel):
    tenant_id: int
    unit_id: int
    start_date_ad: str          # ISO date "2025-04-14"; parsed in the service for now (BS arrives Phase 13)
    monthly_rent: Decimal = Field(gt=0, le=Decimal("10000000"))
    due_day_bs: int = Field(ge=1, le=30)
    deposit_amount: Decimal = Field(default=Decimal("0"), ge=0)
    electricity_enabled: bool = False
    electricity_start_reading: Decimal | None = Field(default=None, ge=0)
    water_enabled: bool = False
    water_amount: Decimal = Field(default=Decimal("0"), ge=0)
    waste_enabled: bool = False
    waste_amount: Decimal = Field(default=Decimal("0"), ge=0)
```

Note what stays out of the schema: `created_by`, `id`, `status` — the server sets those; a client must never be able to choose them.

### 3. One action = one transaction, and locking the row you depend on

- **Meaning:** starting an agreement checks the unit, checks the tenant, creates the agreement and updates the opening credit — all in one transaction. To stop two requests racing ("both saw the unit vacant"), the service locks the unit row with `SELECT … FOR UPDATE`; the second request waits, then sees the new agreement and fails cleanly with `UNIT_OCCUPIED`.
- **Where used:** `services/agreements.py` create/terminate; later dues and payments.
- **Compare:** `DB::transaction` + `lockForUpdate()` in Laravel. Same idea, same purpose.
- **Example:**

```python
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Agreement, Unit


def start_agreement(session: Session, unit_id: int, tenant_id: int, ...) -> Agreement:
    unit = session.execute(
        select(Unit).where(Unit.id == unit_id).with_for_update()
    ).scalar_one_or_none()
    # ... validate, create Agreement, session.flush(), return it; the caller commits
```

### 4. Derived state beats stored truth

- **Meaning:** "occupied" is a question answered by asking "does an active agreement point at this unit?" Storing an `occupied` flag too would eventually contradict the agreements. One source of truth, computed on read.
- **Where used:** unit lists and unit detail; tenant "current agreement"; later the dashboard.
- **Compare:** like a computed property in a Vue component instead of duplicated state in the store.

### 5. Archive is a flag, not DELETE

- **Meaning:** archiving sets `is_archived` (tenants: `is_former`); rows referenced by history are never removed. Lists hide archived items by default; "include archived" shows them; history screens (later) still find them. Foreign keys keep working; nothing disappears from old receipts.
- **Where used:** properties, units, tenants; agreements use `status = terminated`.
- **Compare:** Laravel `SoftDeletes`, but with explicit domain names (`archived`, `former`) instead of a generic "deleted".

### 6. Opening balance conventions (D-11) — get them right here

- **Meaning:** at agreement start you may record one opening item: direction `owes` (tenant already owes) or `credit` (tenant paid ahead), with amount ≥ 0 and a note. Both are stored on the agreement (`opening_direction`, `opening_amount`, `opening_note`); for `credit`, `opening_credit_remaining` starts equal to the amount. Creating the first month's due and applying these values happens in Phase 10 — **no money calculation in this phase**. Validation here: amount > 0 when a direction is given; direction must be `owes` or `credit`; no direction with amount > 0 refused.
- **Compare:** like a signed balance field, but with an explicit direction so the UI never shows a confusing minus sign at entry.

### 7. Flet forms, dialogs and error mapping

- **Meaning:** a form is a set of `TextField`s, switches and dropdowns; Save validates locally, calls the API off the UI thread, then either closes and refreshes, or shows the server's error code next to the right field. Confirmation dialogs (`AlertDialog`) are required for archive and terminate.
- **Where used:** property/unit/tenant/agreement forms and dialogs.
- **Compare:** a Vue form component with local validation + server error mapping. Pattern: `api_client.create_agreement(payload)` → `ApiError(code, params)` → `labels.py` message by code (`UNIT_OCCUPIED` → "This unit already has an active tenant").
- **Dates:** use Flet's date picker for start/end dates for now, labelled "(AD)"; Phase 13 swaps in the BS picker in one place per field.

---

## C. Prerequisites

- Phase 8 is **Done**: HTTPS dev start works (`python scripts/run_backend.py [--lan]`), desktop logs in, phones are paired and logged in, tests pass.
- You are comfortable with the two-terminal dev start and the Devices screen.
- Take a backup: `python scripts/backup_dev.py`.

---

## D. Environment preparation

| Step | Folder | Command | Expected |
|---|---|---|---|
| 1 | `<repo>` | `.venv` active: `python scripts/check_env.py` | ALL GOOD |
| 2 | `<repo>` | `python -m pytest -q` | baseline passing |
| 3 | `<repo>` | `python scripts/backup_dev.py` | backup file |
| 4 | `<repo>` (terminal 1) | `python scripts/run_backend.py` (add `--lan` if you want the phones to see it; not needed for this phase's screens) | HTTPS on 8443 |
| 5 | `apps/desktop` (terminal 2) | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens, login works |

No new packages are expected on the PC (both backend and desktop dependencies already exist). No changes to the phone in this phase.

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 9 — Properties, tenants and agreements)
Implement the properties/units, tenants and open-ended agreements features end to end: backend models are already there (Phase 4) — add services, schemas, endpoints and tests; add the matching desktop screens (Properties, Tenants, agreement detail with start and terminate), replacing the Phase 6 placeholders for Properties and Tenants.

Requirements covered: PROP-01..04, TEN-01..04, AGR-01, AGR-02, AGR-04, AGR-05 (summary part), USR-03 (attribution), CHG-01. No dues, no rent calculation, no payments, no rent changes (Phase 10), no phone sync (Phase 14), English UI only (Phase 12), dates in AD for now (Phase 13).

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §5.3 (tables: properties, units, tenants, agreements, rent_changes), §5.4 (only the definitions of agreement fields; the ledger is Phase 10), §6.1–6.2 (API conventions and endpoint map for properties, units, tenants, agreements), §9.1 (ownership: desktop owns master data)
- docs/REQUIREMENTS.md: PROP-01..04, TEN-01..04, AGR-01, AGR-02, AGR-04, AGR-05, USR-03, CHG-01, business rules 2, 3 and 12 (agreement start, opening balance, charge ticks)
- docs/DECISIONS.md: D-08, D-09, D-11, D-19, W-01, W-04
- docs/phases/PHASE_09_PROPERTIES_TENANTS_AGREEMENTS.md sections B and F

Assumed state: Phase 8 Done (HTTPS dev start, desktop login, devices). Tables existing via migrations 0001 and 0002: properties, units, tenants, agreements (including electricity_enabled, electricity_start_reading, water_enabled, water_amount, waste_enabled, waste_amount, opening_direction, opening_amount, opening_note, opening_credit_remaining, status, end_date_ad, end_reason), rent_changes, users, app_settings. Flet 1.2 desktop app with shell, labels.py, settings view, devices view. No new migration should be needed in this phase; if you believe one is, stop and report why.

## 3. Allowed dependencies (exact list, no others)
None new. Use FastAPI, SQLAlchemy, httpx (tests), rentcore (rules/money formatting: use rentcore.money.to_money when storing Decimal values so rounding is the project rule), Flet already pinned. Do not add form/validation packages; Pydantic comes with FastAPI.

## 4. Files to create or modify
Backend create:
- backend/app/services/__init__.py, services/properties.py (create/update/archive property; create/update/archive unit; list helpers with occupancy), services/tenants.py (create/update/archive/list/search; detail), services/agreements.py (create_agreement with row lock; update_terms; terminate; list; detail), services/errors.py or reuse: raise rentcore.errors.RuleViolation with stable codes (the API error handler maps RuleViolation to the standard body; choose status per code: conflicts 409 like UNIT_OCCUPIED/PROPERTY_HAS_ACTIVE_AGREEMENT/UNIT_HAS_ACTIVE_AGREEMENT/TENANT_HAS_ACTIVE_AGREEMENT/TENANT_HAS_ACTIVE_AGREEMENT; invalid input 400 like INVALID_OPENING_BALANCE, ELECTRICITY_READING_REQUIRED; verify existing RuleViolation handler supports choosing status; if it maps everything to 409, extend the mapping table centrally; state the mapping in the handover).
- backend/app/schemas/properties.py, tenants.py, agreements.py — request models (Field constraints) and response shapes as plain dicts or response models.
- backend/app/api/properties.py (properties + nested units routes), backend/app/api/tenants.py, backend/app/api/agreements.py.
- backend/tests/test_properties.py, test_units.py, test_tenants.py, test_agreements.py.
Modify: backend/app/main.py (mount routers), docs/API_DOCUMENTATION.md, docs/TROUBLESHOOTING.md, docs/CHANGELOG.md, docs/DEVELOPMENT_SETUP.md only if a command changes (it should not).
Backend contract (routes under /api/v1; all require auth; loopback/device gate as built):
Properties:
- GET /properties?include_archived=false -> {items:[{id,name,address,notes,is_archived,unit_count,occupied_count,created_by_name?}],total}, ordered by name.
- POST /properties {name (1..120), address?, notes?} -> 201 property. created_by = current user.
- PATCH /properties/{id} {name?,address?,notes?} -> 200; renaming to an existing active name -> 409 PROPERTY_NAME_TAKEN (case-insensitive among non-archived; decide and test) or allow duplicates? Choose: allow duplicate names? No — refuse with PROPERTY_NAME_TAKEN; document.
- POST /properties/{id}/archive -> 200 archived property; 409 PROPERTY_HAS_ACTIVE_AGREEMENT if any unit of the property has an active agreement; otherwise archive the property and all its non-archived units in one transaction. Archiving an already archived property -> 409? Make it idempotent 200.
Units:
- GET /properties/{property_id}/units?include_archived=false -> {items:[{id,label,unit_type,floor,notes,is_archived,status:"occupied"|"vacant",tenant_id,tenant_name,agreement_id}],total}; 404 PROPERTY_NOT_FOUND.
- GET /units?status=vacant|occupied&property_id= -> same item shape (for the agreement start picker; active, non-archived only unless include_archived=true).
- POST /properties/{property_id}/units {label (1..40), unit_type in flat|house|shop, floor?, notes?} -> 201; duplicate label in same property among non-archived -> 409 UNIT_LABEL_TAKEN.
- PATCH /units/{id} {label?, unit_type?, floor?, notes?} -> 200 (same duplicate rule).
- POST /units/{id}/archive -> 200; 409 UNIT_HAS_ACTIVE_AGREEMENT if occupied; idempotent 200.
Tenants:
- GET /tenants?status=active|former|all (default active)&q= -> {items:[{id,full_name,phone,is_former,current_unit,current_property,current_agreement_id}],total}, ordered by full_name; q searches full_name and phone (case-insensitive contains; empty q allowed).
- POST /tenants {full_name (1..120), phone?, alt_phone?, id_type?, id_number?, address?, emergency_name?, emergency_phone?, notes?} -> 201.
- GET /tenants/{id} -> {tenant fields incl. is_former, created_by_name, current_agreement: {...summary...}|null}; 404 TENANT_NOT_FOUND.
- PATCH /tenants/{id} -> 200 (any profile field).
- POST /tenants/{id}/archive -> 200 (sets is_former true); 409 TENANT_HAS_ACTIVE_AGREEMENT if an active agreement exists; idempotent 200.
Agreements:
- POST /agreements {tenant_id, unit_id, start_date_ad (ISO date), monthly_rent (>0), due_day_bs (1..30), deposit_amount (>=0 default 0), opening_direction? ("owes"|"credit"|null), opening_amount (>=0 default 0), opening_note?, electricity_enabled (default false), electricity_start_reading? (>=0), water_enabled (default false), water_amount (>=0 default 0), waste_enabled (default false), waste_amount (>=0 default 0)} -> 201 detail. Rules in one transaction with the unit row locked (select ... with_for_update) and re-checking:
  * unit exists, not archived -> else 404 UNIT_NOT_FOUND / 409 UNIT_ARCHIVED
  * tenant exists, not former -> 404 / 409 TENANT_ARCHIVED
  * unit has no active agreement -> 409 UNIT_OCCUPIED
  * tenant has no active agreement -> 409 TENANT_HAS_ACTIVE_AGREEMENT
  * electricity_enabled true requires electricity_start_reading not null -> 400 ELECTRICITY_READING_REQUIRED
  * electricity_start_reading given while electricity disabled -> 400 ELECTRICITY_NOT_ENABLED
  * opening: direction and amount consistent (direction given -> amount > 0; direction null -> amount must be 0) -> 400 INVALID_OPENING_BALANCE; opening_credit_remaining = opening_amount when direction credit else 0 (use to_money)
  * money values stored via rentcore.money.to_money
  * status active, end_date_ad null, created_by = current user
- GET /agreements?status=active|terminated|all (default active)&tenant_id=&unit_id= -> {items:[{id, tenant_id, tenant_name, unit_id, unit_label, property_name, start_date_ad, monthly_rent, due_day_bs, status, end_date_ad}],total}
- GET /agreements/{id} -> detail: all agreement fields + tenant {id, full_name, phone} + unit {id, label, unit_type} + property {id, name} + created_by_name + opening_credit_remaining + rent_changes: [] placeholder list (empty in this phase; sorted by month) ; 404 AGREEMENT_NOT_FOUND.
- PATCH /agreements/{id} -> non-financial terms while active: due_day_bs, deposit_amount, water_enabled, water_amount, waste_enabled, waste_amount, electricity_enabled, electricity_start_reading. Changing electricity_enabled false->true requires start reading; true->false clears reading only if no readings exist (no readings table yet but Phase 10 expects the field; refuse disabling electricity entirely? Keep simple: allow toggling but when disabling set electricity_start_reading to null; note that Phase 10 will restrict further once dues exist). Do not accept monthly_rent here (rent changes are Phase 10), status, opening fields, tenant_id, unit_id. On terminated agreement -> 409 AGREEMENT_NOT_ACTIVE.
- POST /agreements/{id}/terminate {end_date_ad, reason?} -> 200 detail (status terminated, end date, reason). Rules: must be active (else 409 AGREEMENT_NOT_ACTIVE); end_date_ad >= start_date_ad (else 400 END_BEFORE_START); end_date_ad not in the future? Allow up to today only -> 400 END_IN_FUTURE if after today (server date, AD); reason optional 0..300 chars. No dues to handle in this phase (Phase 10 generates them only up to the current month; state in the handover that termination leaves unpaid past months payable — the ledger handles it later).
- created_by: set from the session on create; include created_by_name (display_name) in detail responses where noted.
Serialization: dates as ISO strings, money as strings with 2 decimals (e.g. "9000.00") using Decimal quantisation, so clients never see floats. Error body shape unchanged. Every list is small; no pagination.

Desktop create:
- apps/desktop/src/views/properties_view.py (list + add/edit/archive dialogs; selecting a property opens detail), apps/desktop/src/views/property_detail_view.py (units list, add/edit/archive unit, Start agreement on vacant units, back), apps/desktop/src/views/tenants_view.py (search, list, add/edit/archive, open detail, add tenant), apps/desktop/src/views/tenant_detail_view.py (profile, current agreement summary card, Start agreement, View agreement, edit/archive), apps/desktop/src/views/agreement_detail_view.py (summary + charge lines + opening line + terminate dialog + placeholders for "Monthly dues — Phase 10" and "Rent changes — Phase 10"), apps/desktop/src/components/forms.py (shared field builders/validation helpers) if useful, apps/desktop/src/components/date_field.py (AD date picker for now: Flet DatePicker + read-only text field; label "(AD)"), apps/desktop/src/views/start_agreement_form.py (or a dialog; prefers a full page: choose tenant if not fixed, choose vacant unit via dropdown (label + property), start date, monthly rent, due day (default from settings), deposit, opening direction dropdown none/owes/credit + amount + note, charge switches with amounts/starting reading; validation and API error mapping).
Modify: apps/desktop/src/views/shell_view.py (render the real views for Properties and Tenants; keep Dashboard/Payments/Reports placeholders; keep page title changes), apps/desktop/src/api_client.py (methods for every endpoint above), apps/desktop/src/labels.py (all new visible strings and error-code messages), apps/desktop/src/state.py if needed (e.g. remembered selected property / simple navigation stack for detail pages: back path). Do not add a real router; a small view stack (list of view builders + back) is enough.

Desktop behaviour:
- Properties: list shows name, address, units (occupied/total), archived hidden by default; "Add property" button; row actions Edit, Archive (confirm dialog explains units are archived too and it is refused if any unit has an active agreement); clicking a row opens the property detail: address, units table with status (Occupied — tenant name / Vacant), row actions Edit, Archive (disabled with tooltip/message if occupied is checked on the server), and "Start agreement" on vacant units (opens start form with unit fixed and property shown).
- Tenants: search box (live filter server-side q, case-insensitive), status filter (Active/Former/All), list with name, phone, unit; Add tenant; clicking opens detail. Tenant detail: profile fields, Edit, Archive (confirm; server refuses if active agreement), current agreement card with unit/property, rent, due day, deposit, charges summary lines (electricity with starting reading, water amount, waste amount), start date, button View agreement; Start agreement button (chooses vacant unit from dropdown).
- Start agreement page: fields as above; tenant name shown; unit dropdown lists vacant non-archived units "Flat 2B — Ghar 1"; due day prefilled from GET /settings default_due_day_bs; charge switches reveal their amount/reading fields; opening direction "None / Tenant owes / Tenant paid ahead" with amount + note; Save -> POST; on success open agreement detail; error codes mapped inline: UNIT_OCCUPIED, TENANT_HAS_ACTIVE_AGREEMENT, ELECTRICITY_READING_REQUIRED, INVALID_OPENING_BALANCE, VALIDATION_ERROR (show params fields), RATE_LIMITED not expected, ApiUnreachable banner.
- Agreement detail: title "Agreement — <tenant> · <unit>"; facts (property, status Active/Terminated, start date (AD), due day "BS day N", monthly rent formatted with rentcore/labels money format "Rs 9,000", deposit, charges: Electricity: Starting reading 1,200.00 / not included; Water 500 / not included; Waste 300 / not included; opening balance line "Tenant owes Rs X" / "Paid ahead Rs X"; created by); Terminate button (only while active) opens dialog: end date (AD picker), reason; server rules mapped; after terminate the view refreshes and shows status Terminated with end date and reason, and the unit now shows Vacant in property detail.
- All API calls off the UI thread (Phase 6 pattern); all visible strings via labels.py; no floats for money in the UI (format Decimal strings when displaying).
- Keep the Phase 6 settings/devices screens working; Settings default due day is read by the start form.

## 5. Out of scope — do not build
Dues generation, rent months, ledger, rent changes endpoint (Phase 10), discounts, readings entry, payments/receipts (Phase 11), dashboard numbers, reports, phone screens or sync of this data (Phase 14), Nepali UI strings (add EN entries only; keep dictionary structure), BS date picker (AD only; a label "(AD)" where dates appear), delete operations of any kind, editing an agreement's tenant/unit, roles/permissions, bulk import, photos/attachments, changes to rentcore, migrations unless the report-first rule applies.

## 6. Tests (backend/tests; rentdb_test; clean rows between tests; use your existing TestClient/conftest patterns; create users via the API or fixtures)
Properties/units: create/list/edit; duplicate active name -> 409; archive with no agreements archives units too and hides from default list (include_archived=true shows); archive refused when a unit has an active agreement (409 PROPERTY_HAS_ACTIVE_AGREEMENT); archived property units cannot receive new agreements; unknown ids -> 404; auth required (401) on at least one route per module; created_by set to the caller and shown as created_by_name.
Units: create/list shapes; duplicate label in same property -> 409 (same label in another property allowed); edit; archive; archive refused when occupied; occupancy status and tenant_name/agreement_id derived correctly after start and after terminate; GET /units?status=vacant excludes occupied and archived.
Tenants: create/edit; list default active only; former after archive; q by partial name (case-insensitive) and by phone fragment; detail includes current agreement summary or null; archive refused with active agreement; 404s; auth required.
Agreements: start happy path with all charge options (assert stored values incl. opening_credit_remaining 0 vs amount; due_day default not applied by API — client sends it; verify validation limits 1..30, rent > 0). Refusals: unit occupied (start second active on same unit -> 409 UNIT_OCCUPIED, then terminate first, start again succeeds); tenant with active agreement -> 409; archived unit/tenant -> 409; electricity enabled without reading -> 400; reading given while disabled -> 400; invalid opening combos (direction owes amount 0; direction null amount > 0) -> 400; bad date format -> 422 VALIDATION_ERROR; terminate end before start -> 400 END_BEFORE_START; end in future -> 400 END_IN_FUTURE; terminate again -> 409 AGREEMENT_NOT_ACTIVE; PATCH cannot change monthly_rent/status/ids (either ignored by schema or 422 — choose reject-as-unknown-field only if your schema forbids extra fields; simpler: schema lists only allowed fields and extra fields are ignored? Prefer reject: configure the Pydantic model to forbid extra fields and test that sending monthly_rent gives 422. State your choice.); PATCH on terminated -> 409; PATCH due day/charges works on active; list filters; detail includes tenant/unit/property names and empty rent_changes list; auth required.
Concurrency hint test (optional, nice): two threads starting the same unit simultaneously -> exactly one succeeds, the other gets UNIT_OCCUPIED (if hard to do with TestClient/SQLite-in-memory style, skip and say so; MySQL test DB makes it feasible with two sessions in threads).
No float leakage: assert money fields in responses are strings with 2 decimals.
Run: python -m pytest -q from repository root — all prior tests + these pass.

Manual walk (you do first with the dev backend + desktop; paste results):
- Start backend (run_backend.py) and desktop; log in; Properties empty state -> add "Ghar 1" (Ward 5, Lalitpur) -> add units "Flat 2B" (flat, floor Second), "Shop 1" (shop, Ground); edit a unit; try duplicate label -> message; add tenant "Sita Sharma" (phone 9800000001); open Sita -> Start agreement: unit Flat 2B, start date today, rent 9000, due day defaults from settings, deposit 9000, electricity on reading 1200, water 500, waste 300 -> Save -> agreement detail shows facts; property detail shows Flat 2B Occupied — Sita Sharma; try starting another agreement on Flat 2B -> blocked message; add tenant "Hari Thapa" -> start on Shop 1 with electricity on reading 400, waste 300, water off, opening "paid ahead" 5000 -> detail shows opening credit; terminate Hari's agreement with today's date and reason "Left" -> status Terminated, Shop 1 vacant; try archiving Ghar 1 while Sita's agreement is active -> blocked message and reason shown; archive tenant with active agreement -> blocked; archive property with no active agreements works (create a scratch property to test); include-archived toggle shows archived ones; search tenants "sit" and "9800" finds Sita. Paste a short result line per step.
Commit with message "Phase 9: properties, units, tenants and agreements (API + desktop)"; working tree clean; no schema changes expected (report if one was needed).

## 7. Acceptance criteria (Agent 1 will check each)
- Every route, field, validation and error code in §4 exists and is covered by tests; money fields serialized as 2-decimal strings; created_by from session; lists exclude archived by default; occupancy derived; the "start agreement" transaction locks the unit row.
- No float money in API or UI; no DELETE of business rows; no new packages; no migration unless justified and reported (0003 only if truly needed).
- Desktop: real Properties/Tenants pages, property detail, tenant detail, start-agreement form, agreement detail with terminate; placeholders removed for these items; all strings from labels.py; API calls off the UI thread; confirm dialogs for archive/terminate; error codes mapped to readable messages.
- Manual walk recorded; automated tests pass (paste summary and counts); existing tests still pass; docs updated; no Agent 1 document changed by Agent 2; commit exists.
- Decisions for Agent 1 to record: whether duplicate active property names are refused (as specified) and how PATCH rejects forbidden fields (as implemented); any edge rule that had to be decided (list them in handover section 7).

## 8. Out-of-scope edits
Do not change: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, docs/phases/*, packages/rentcore/*, lessons/*, scripts/*, apps/mobile/*, migrations 0001 and 0002, existing settings/devices/auth endpoints (except extending the shared RuleViolation→HTTP status mapping if required — report it).

## 9. Commands you may run
Repo root with .venv: python -m pytest -q, python scripts/run_backend.py [--lan] (stop before finishing), python scripts/backup_dev.py, git ..., python scripts/check_env.py. apps/desktop: $env:RENTAPP_EXTERNAL_BACKEND="1"; flet run (stop before finishing). Do not touch rentdb; do not run flet build in this phase; do not push or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections; "none" where it applies) with exact outputs: pytest summary, manual walk result lines, the final list of error codes added and their HTTP statuses, the PATCH strictness choice, and a short note of anything the owner should try themselves. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md, stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### Request path for starting an agreement

```
Desktop Start agreement form
  -> POST /api/v1/agreements  (Bearer token)  body: tenant_id, unit_id, start_date_ad, monthly_rent, due_day_bs, deposit_amount,
                                                 opening_direction, opening_amount, opening_note,
                                                 electricity_enabled, electricity_start_reading, water_enabled, water_amount,
                                                 waste_enabled, waste_amount
  -> schema check (Pydantic): types, ranges, unknown fields -> 422 VALIDATION_ERROR
  -> service.start_agreement(session, user, payload) in ONE transaction:
       1. lock unit row (SELECT ... FOR UPDATE)
       2. unit exists & not archived?  tenant exists & not former?
       3. active agreement for unit?  -> RuleViolation("UNIT_OCCUPIED") -> 409
          active agreement for tenant? -> RuleViolation("TENANT_HAS_ACTIVE_AGREEMENT") -> 409
       4. charge consistency (electricity reading required / not allowed; opening balance combos)
       5. to_money() on all amounts; opening_credit_remaining = amount if direction == "credit" else 0
       6. insert Agreement(status="active", created_by=user.id)
       7. commit  (any exception -> rollback; nothing half-created)
  <- 201 agreement detail (names, money as strings)
Desktop: opens Agreement detail; Property detail now shows the unit Occupied.
```

### Files and their jobs

| File | Job | Read this when |
|---|---|---|
| `backend/app/services/agreements.py` | The rules: start (lock, checks, opening credit), update terms, terminate | You wonder "why was this refused?" |
| `backend/app/services/properties.py` | Property/unit management + derived occupancy in list helpers | A unit shows the wrong status or archive is refused |
| `backend/app/services/tenants.py` | Tenant CRUD, search, archive rule | Search or "former" behaviour |
| `backend/app/schemas/*.py` | Shapes and limits of requests; extra fields rejected | You get 422 `VALIDATION_ERROR` (check `params`) |
| `backend/app/api/*.py` | Thin routes: auth dependency, call service, return dict | You add a new endpoint |
| `apps/desktop/src/views/start_agreement_form.py` | The form, defaults from Settings, field-level error mapping | Agreement start screen behaviour |
| `apps/desktop/src/views/agreement_detail_view.py` | Summary, charges lines, terminate dialog | Agreement screen |
| `apps/desktop/src/api_client.py` | One method per endpoint, standard error parsing | Adding a call or debugging a request |

### Money and dates across the boundary

- Python `Decimal` → JSON **string** `"9000.00"` (never a JSON number) → desktop formats with Nepali lakh grouping via `rentcore.money.format_money` for display only.
- Dates in JSON are ISO `"2025-04-14"` (AD). The desktop's picker gives an AD date for now; the field label says "(AD)". In Phase 13, only the picker and the label change; the API keeps storing AD dates.
- Why lock the unit row? Without it, two requests could each check "no active agreement" and both insert; the database would then hold two active agreements on one unit and every later money screen would be ambiguous. The unique business rule lives in code + lock because MySQL has no partial unique index for "one active per unit".

### Error codes added in this phase

| Code | HTTP | When |
|---|---|---|
| `PROPERTY_NOT_FOUND`, `UNIT_NOT_FOUND`, `TENANT_NOT_FOUND`, `AGREEMENT_NOT_FOUND` | 404 | Unknown id |
| `PROPERTY_NAME_TAKEN`, `UNIT_LABEL_TAKEN` | 409 | Duplicate among active records |
| `PROPERTY_HAS_ACTIVE_AGREEMENT`, `UNIT_HAS_ACTIVE_AGREEMENT`, `TENANT_HAS_ACTIVE_AGREEMENT` | 409 | Archive refused |
| `UNIT_OCCUPIED` | 409 | Starting a second active agreement on a unit |
| `UNIT_ARCHIVED`, `TENANT_ARCHIVED` | 409 | Starting on archived records |
| `ELECTRICITY_READING_REQUIRED`, `ELECTRICITY_NOT_ENABLED`, `INVALID_OPENING_BALANCE`, `END_BEFORE_START`, `END_IN_FUTURE` | 400 | Input combinations |
| `AGREEMENT_NOT_ACTIVE` | 409 | Editing/terminating a terminated agreement |

**Safe to change yourself:** label texts, dialog wording, field order, table column widths, empty-state texts.
**Do not change without understanding:** the lock + re-check block (the race guard), opening-balance sign conventions (D-11), list defaults hiding archived rows, the "derived occupancy" queries, which fields each PATCH accepts, and money-as-string serialisation.

---

## G. Execution instructions

| Terminal | Folder | Command | Success |
|---|---|---|---|
| 1 — backend | `<repo>` | `.venv` active: `python scripts/run_backend.py` | HTTPS 8443 ready |
| 2 — desktop | `apps/desktop` | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens; login works |
| tests | `<repo>` | `python -m pytest -q` | all passed |

Walk-through to repeat yourself (fresh dev data or existing):
1. Properties → Add property "Ghar 1" → open it → add "Flat 2B" (flat, Second floor) and "Shop 1" (shop, Ground). Try a second "Flat 2B" → inline "already exists" message.
2. Tenants → Add "Sita Sharma" (9800000001) → open → Start agreement: unit Flat 2B, start date today, rent 9000, due day prefilled (5), deposit 9000, electricity on with starting reading 1200, water 500, waste 300 → Save. Agreement detail shows everything; Flat 2B shows Occupied — Sita Sharma.
3. Try Start agreement again on Flat 2B (from the property page) → blocked with the unit-occupied message.
4. Add Hari Thapa → Start agreement on Shop 1, rent 12000, electricity on 400, waste 300, water off, opening "Tenant paid ahead" 5000 → save → notice the opening credit line.
5. On Hari's agreement press Terminate: date today, reason "Left" → status Terminated; Shop 1 becomes Vacant; the terminated agreement can no longer be edited/terminated.
6. Try archiving Ghar 1 now (Sita is still active) → refused with the reason. Archive Ghar 1 only after terminating Sita's agreement too, or test on a scratch property.
7. Tenants search: "sit" and "9800" both find Sita; status filter Active/Former/All behaves as expected.

Stopping/restarting: same as Phase 8 (Ctrl+C both terminals; start backend first). Data persists in `rentdb_dev`, so after a restart the new property/tenants/agreements are still there.

**Common errors and fixes**

| What you see | Cause | Fix |
|---|---|---|
| `401 NOT_AUTHENTICATED` on a Properties call | Token lost (app restarted) | Log in again |
| `503`/retry screen on desktop start | Backend not running or returned an error | Check terminal 1; run `python scripts/run_backend.py` |
| Start agreement: "This unit already has an active tenant" but the unit shows Vacant | Stale screen (another window changed data) | Close the form, reopen from the refreshed property page |
| Unit shows Occupied but no tenant name | Data created directly in the database by hand | Do not edit tables by hand; report; fix via API |
| `422 VALIDATION_ERROR` with params naming a field | Missing/wrong-typed value, or an attempt to send a forbidden field | Check field name in `params`; the form should prevent most of these |
| Terminate fails "End date cannot be in the future" | Picked tomorrow's date | Pick today or earlier |
| Cannot start agreement for a tenant who "left long ago" | Tenant still has an active agreement | Open that agreement and terminate it first |
| `409 TENANT_HAS_ACTIVE_AGREEMENT` when archiving a tenant | The tenant still has an open agreement | Terminate the agreement, then archive the tenant |
| Flet window freezes when saving | API call on the UI thread | Report as defect (must follow the Phase 6 off-thread pattern) |
| Date picker does nothing | Flet 1.2 `DatePicker` must be shown through the page/dialog API (e.g. `page.show_dialog`); old `page.open` is gone | Check installed Flet 1.2 docs; report if our code uses the old call |

---

## H. Testing and verification checklist

**Automated**
- [ ] `python -m pytest -q` from `<repo>`: all tests pass; paste the summary and the count of new tests.
- [ ] Tests prove: duplicate name/label refused; archive rules; occupancy derived after start and after terminate; opening credit stored correctly; electricity reading rules; money strings; `created_by`; 401 without token; PATCH rejects forbidden fields (or ignores per the recorded choice).

**Functional (desktop)**
- [ ] Create/edit/archive property; create/edit unit; duplicate label message; occupancy counts on property list (e.g. "1/2 occupied").
- [ ] Add/edit tenant; search by name fragment and phone fragment; Active/Former/All filter.
- [ ] Start agreement for Sita with all three charges; agreement detail matches what you typed (amounts formatted like `Rs 9,000`).
- [ ] Start agreement for Hari with opening "paid ahead" → opening credit line shows the amount; unit becomes Occupied; Hari's tenant detail shows the current agreement card.
- [ ] Second active agreement on the same unit → blocked message; second active agreement for the same tenant on another unit → blocked message.
- [ ] Terminate Hari's agreement with today's date → status Terminated, end date and reason shown; unit Vacant; tenant still listed under Active (he has no other agreement? If "former" only when no active agreement: check what your implementation does and verify the list matches the rule — a tenant with no active agreement and an archived flag shows in Former; a tenant with no active agreement but not archived stays Active? Agreed rule: tenant is Former only when archived via POST /tenants/{id}/archive; terminating an agreement does not archive the tenant. Confirm the UI shows Hari under Active, with no current agreement, and that Archive now works for him. Record this clarified behaviour in the handover.)
- [ ] Archive rules: property/unit/tenant with active agreement refused with reason; allowed otherwise.
- [ ] Settings default due day (change to 6) → new start-agreement form prefills 6; existing agreements keep their own due day.
- [ ] Include-archived toggle on properties shows archived ones; they are not offered in the start-agreement unit picker.

**Negative**
- [ ] Start agreement with electricity on and empty starting reading → inline message (client and server).
- [ ] Start with opening "owes" and amount 0 → refused.
- [ ] Send a request through `/docs` trying to change `monthly_rent` via PATCH → refused (422) or ignored per recorded choice; sends `status`/`created_by` → ignored/rejected, not honoured.
- [ ] Start date after end date on terminate → refused.
- [ ] From the phone browser on Wi-Fi, plain MySQL port 3306 still refused.

**Regression**
- [ ] Phase 8 pairing/login flows still work on phones (desktop login, device list until the end).
- [ ] Settings, devices, change password, logout still work.
- [ ] `python scripts/check_env.py` ALL GOOD; `python scripts/backup_dev.py` works (do one after this phase and keep it).
- [ ] `git status` clean; Phase 9 commit present.

---

## I. Completion gate

- [ ] Section H ticked with evidence (automated summary, manual walk notes).
- [ ] Handover has all 10 sections plus: final error-code/status list, PATCH strictness choice, clarification of tenant "former" rule as implemented, any edge decision for Agent 1 to record.
- [ ] Agent 1 verifies: routes and rules match prompt §4; tests cover the listed cases; no DELETE paths; no float money; no package additions.
- [ ] Desktop screens replace placeholders correctly; all strings in labels.py; API calls off UI thread; confirmation dialogs exist.
- [ ] Local commit exists; Agent 1 verdict DONE; PHASE_PROGRESS updated.
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. Why is "occupied" not stored as a column on units, and what could go wrong if it were?
2. What does `SELECT … FOR UPDATE` on the unit row prevent when two users start an agreement at the same moment?
3. How do the two opening-balance directions get stored, and which one sets `opening_credit_remaining`? When are they turned into money on a bill (which phase)?
4. Why can you archive a unit but not delete it, and what happens to its old records?
5. Where does `created_by` come from, and why is it not accepted from the request body?
6. What is the difference between a 409 and a 400 in this API? Give one example of each from this phase.
7. Why are money amounts sent as strings in JSON?

Self-check answers:
1. Because occupancy is fully determined by agreements; a stored flag could disagree after a termination or a data fix, and two sources of truth create ghost "occupied" units. Computing it from active agreements always matches reality.
2. A race where two requests both see "no active agreement" and both insert; the lock makes the second wait, then it sees the first agreement and is refused with `UNIT_OCCUPIED`.
3. Direction `owes` stores the amount and an opening item on the first due; direction `credit` also sets `opening_credit_remaining` to the amount. Phase 10 applies them to the monthly dues; nothing is charged in Phase 9.
4. Because receipts, dues and history refer to archived rows; a delete would break or hide history. Archiving sets a flag so the row disappears from pickers and default lists but remains for old records and "include archived" views.
5. From the logged-in session (the bearer token the server verified); the body is client-controlled, and trusting it would let anyone attribute actions to someone else.
6. 409 = the request is valid in shape but conflicts with current state (e.g. `UNIT_OCCUPIED`); 400 = the values themselves are not acceptable (e.g. `END_BEFORE_START`).
7. JSON numbers are floats in most clients and can lose paisa; strings like `"9000.00"` keep exact decimals end to end and are parsed to `Decimal` where needed.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** test summary and new-test count; manual walk notes; the error-code/status list; PATCH strictness choice; the tenant "former" behaviour as implemented; any rule you had to decide along the way; a note on whether a migration was needed (should be no).

**Files to preserve and pass forward:** backend `services/`, `schemas/`, `api/` additions, tests; desktop views/forms and `api_client.py` methods; `docs/API_DOCUMENTATION.md`; dev data (dev only); `docs/TROUBLESHOOTING.md`.

**What Phase 10 needs from you:** working properties/units/tenants/agreements on the desktop, tests green, and an agreement for Sita (Flat 2B, electricity 1200 start reading, water 500, waste 300, rent 9000, due day 5) as the walking example. Phase 10 adds the calendar basics, monthly dues for BS months, rent changes, electricity readings, discounts and the ledger — the heart of the money rules.
