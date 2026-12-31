# Rent Management Application — System Architecture

Version: 1.0 · 27 December 2026
Companion documents: REQUIREMENTS.md (what), ARCHITECTURE.md (how), DATABASE_SCHEMA.md / API_DOCUMENTATION.md (generated in detail during phases), DECISIONS.md (decision log).

---

## 1. Architecture at a glance

Principles, in priority order:

1. **One source of truth.** MySQL on the PC owns all data. One backend owns all business rules. No second copy of a rule on the phone or desktop UI.
2. **Simple first.** Small data, small team, one PC. Choose the simplest design that meets the requirements and stays open to growth.
3. **Protect the database.** MySQL listens on localhost only. Nothing on the Wi-Fi talks to it except the backend.
4. **Beginner-comprehensible.** Every component should be explainable in a few sentences. No message queues, no Docker requirement, no microservices.
5. **Nothing is lost.** Archive instead of delete. Void instead of edit. Backups before risky operations.

```
                            Your Windows PC
 +---------------------------------------------------------------------+
 |                                                                     |
 |  +-------------------+      HTTPS (localhost)    +---------------+  |
 |  |  Desktop UI       | ------------------------> |               |  |
 |  |  (Flet, Python)   |                           |   FastAPI     |  |
 |  |  in-process       |                           |   backend     |  |
 |  |  server thread    |                           |               |  |
 |  +-------------------+                           |  - routers    |  |
 |         |  starts / stops                         |  - services   |  |
 |         v                                         |  - repos      |  |
 |  +-------------------+                            +-------+-------+  |
 |  | Backend thread    |                                    |          |
 |  | (uvicorn)         |                                    | SQL      |
 |  +-------------------+                                    v          |
 |         ^                                        +-----------------+  |
 |         | HTTPS :8443, same Wi-Fi only           |  MySQL 8 (rentdb)|  |
 |         | (self-signed cert, phone pins          |  127.0.0.1 only |  |
 |         |  the fingerprint learned at pairing)    +-----------------+  |
 |         |                                                           |
 +---------+-----------------------------------------------------------+
           |
   Home Wi-Fi router (LAN only, no internet exposure)
           |
 +---------+---------------------------------------------+
 |  Android phones x2–4                                   |
 |  +-----------------------------------------------+    |
 |  |  Flet app (same UI code as desktop)            |    |
 |  |   - local SQLite working copy (offline)        |    |
 |  |   - pending queue (payments, readings)          |    |
 |  |   - sync client (pull snapshot + push queue)   |    |
 |  +-----------------------------------------------+    |
 +--------------------------------------------------------+
```

Data flow, in one line: **Phone/Desktop UI → HTTPS JSON → FastAPI router → service (rules) → repository (SQLAlchemy) → MySQL**, with phone sync adding a local SQLite cache and a queue.

---

## 2. Technology stack: decisions and alternatives

All versions confirmed current on 27 Dec 2026.

| Layer | Choice | Version note |
|---|---|---|
| Language | Python 3.13 | 3.13 is stable and supported by Flet build, SQLAlchemy, FastAPI. 3.14 is newer; we stay one step behind for library safety. |
| UI (desktop + Android) | Flet 1.2.x | One Python code base for both. |
| Backend | FastAPI + Uvicorn | |
| ORM / migrations | SQLAlchemy 2.1 + Alembic 1.20 | |
| Database | MySQL 8.x (or 8.4 LTS) | Free for personal use; MariaDB is a drop-in fallback. |
| MySQL driver | PyMySQL (+ `cryptography` for MySQL 8 auth) | Pure Python, no compiler needed on Windows. |
| Date conversion | `nepali-datetime` behind our own facade | MIT, most-used Nepali calendar package (≈25k downloads/month, last release May 2026). |
| QR generation (desktop) | `qrcode` + Pillow | Pure Python. |
| QR scanning (phone) | `flet-barcode-scanner` extension; **fallback: manual 6-digit code** | Flet has no official scanner. See risk S3. |
| PDF | ReportLab 5.x with HarfBuzz shaping (`uharfbuzz`) + bundled Noto Sans Devanagari; fallback WeasyPrint | See risk S4. English-only fallback if shaping cannot be verified. |
| Excel | `openpyxl` | Pure Python. |
| Hashing | Python `hashlib.scrypt` (passwords) and `sha256` (tokens) | Standard library, no native deps. |
| TLS certificate | `cryptography` (self-signed generator) | |
| Tests | `pytest`, FastAPI `TestClient` | |
| Local phone store | SQLite via standard `sqlite3` | Verify on Android in spike S1. |

### Alternatives considered

Format: problem solved → why preferable → what you lose → beginner difficulty.

| # | Alternative | Problem it solves | Why preferable | What you lose | Harder for a beginner? |
|---|---|---|---|---|---|
| A1 | **React Native / Expo** instead of Flet for Android | Native mobile UI with an ecosystem you already know | More mature camera/scanner libraries; familiar to you from JS | One-language project. You would maintain two code bases in two languages (Dart/JS + Python), and the shared date/text logic could not be shared as Python. Flet lets the desktop and phone share UI patterns and `rentcore`. | Mixed: easier UI for you, harder whole-project (two toolchains). **Stick with Flet.** |
| A2 | **MariaDB** instead of MySQL | Avoid MySQL's licence changes (MySQL is free for personal use, but its licence changed in 2025) | Same commands, same drivers, fully open | Slightly different edge features; none we use | No. Stay on MySQL as planned; switching later is a connection-string change. |
| A3 | `mysqlclient` / `mysql-connector` instead of **PyMySQL** | Driver for MySQL | PyMySQL is pure Python, so it installs on Windows without compilers and can be packaged with Flet | Slightly slower than the C driver; irrelevant at our scale | No — easier install. |
| A4 | **Opaque session tokens** instead of JWT | Login sessions | Opaque tokens stored (hashed) in the DB are trivially revocable, carry no secret in the client, and need no signing library | No offline-verifiable token (irrelevant: there is one server and you are always online to it) | Easier: no JWT concepts. |
| A5 | **Scoped snapshot pull** instead of a change-log sync | Getting server changes to the phone | Our whole working set is tens of KB. A change-log needs triggers/versioning per table and risks missed rows; a scoped snapshot cannot miss anything and needs no sync tables | More bytes per sync (negligible) and no partial push for master data (the phone has no master-data edits anyway) | Much easier. |
| A6 | **Scoped snapshot pull** instead of Sync via files or sending whole database | Avoid "copy the DB when connected" | The phone gets only what it needs (no users, sessions, pairing codes, audit data), and MySQL never leaves the PC | — | Simple. |
| A7 | **ReportLab + HarfBuzz** vs **WeasyPrint** for Nepali PDF | Devanagari needs text shaping; without it, "ि" and conjuncts sit in the wrong place | ReportLab + `uharfbuzz` shaping is pure-Python-installable; WeasyPrint needs Pango/GTK system libraries on Windows (painful for beginners) | HTML/CSS templating convenience of WeasyPrint; ReportLab needs layout code | Depends on spike S4. Whichever renders a test Nepali sentence correctly wins; WeasyPrint is the fallback. |
| A8 | **Manual pairing code** as the QR fallback | Scanner extension is young/unmaintained | A typed 6-digit code paired with a visible PC address is simple, robust and needs no camera permission | You type a code instead of pointing a camera | Easier; keep it in all builds as an accessibility fallback. |
| A9 | `nepali-datetime` vs `sambat` | Accurate BS↔AD conversion | `nepali-datetime` has the largest user base and a `datetime`-like API. `sambat` (2026) checks data against official panchanga but only covers BS 1975–2083. | Neither covers the far future; both need our own tests over BS 2070–2100 | No: both are used behind our facade. |

---

## 3. Components and repository layout

A **monorepo** (one Git repository) with four Python projects. You run each in one VS Code window and one virtual environment.

```
rent-app/
├── docs/                          REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, ...
├── packages/
│   └── rentcore/                  Pure-stdlib shared library (works on Android too)
│       ├── rentcore/
│       │   ├── bs_calendar.py     BS↔AD conversion facade, BS month lengths, BS dates
│       │   ├── money.py           NPR formatting for en/ne
│       │   ├── messages.py        Message catalogue en/ne + error codes
│       │   ├── rules.py           Pure rules: allocation limits, status, overdue days
│       │   └── data/              bs_month_lengths.csv, fonts (Noto Sans Devanagari)
│       └── tests/
├── backend/
│   ├── app/
│   │   ├── main.py                create_app(), startup/shutdown, router mounting
│   │   ├── config.py              Settings from .env (pydantic-settings)
│   │   ├── api/                   HTTP layer only: routers, request/response schemas
│   │   ├── services/              Business rules: dues, payments, receipts, reports, sync, pairing
│   │   ├── repositories/          SQLAlchemy queries
│   │   ├── db/                    models.py, session.py
│   │   ├── security/              password hashing, tokens, TLS cert, rate limiting
│   │   ├── reports/               PDF and XLSX builders
│   │   └── migrations/            Alembic
│   └── tests/
├── apps/
│   ├── desktop/                   Flet desktop project
│   │   ├── main.py                starts backend thread (unless dev mode), then Flet UI
│   │   └── src/                   api_client.py, state.py, views/, components/
│   └── mobile/                    Flet mobile project
│       ├── main.py
│       ├── src/                   api_client.py, local_db.py, sync.py, views/
│       └── assets/                fonts
├── scripts/                       backup.py, restore.py, check_env.py (Phase 0 helpers)
├── .env.example                   (no real secrets; .env is git-ignored)
├── .gitignore
└── pyproject.toml                 dev tooling (pytest, ruff) only
```

Dependency direction (enforced by a Phase 17 review):

- `rentcore` ← `backend`, `apps/desktop`, `apps/mobile`
- `backend` ← `apps/desktop` (to start the server in-process). `apps/mobile` never imports `backend`.
- UI code never imports SQLAlchemy or opens a DB connection. Phone UI imports its own `local_db` only; all writes to the server go through `api_client`.

`rentcore` is deliberately **standard library only**. That is what lets the same module run inside the phone app (via Flet's Android Python) without depending on heavy C libraries.

---

## 4. Runtime model: how the backend starts, stops and is reached

### 4.1 Processes

| Situation | Backend | Desktop UI | Phone |
|---|---|---|---|
| Development (daily coding) | `python scripts/run_backend.py` in its own terminal, HTTPS on port 8443 on all network addresses (`--local` for `127.0.0.1` only) | `flet run main.py` with env `RENTAPP_EXTERNAL_BACKEND=1`, connects to `https://127.0.0.1:8443` and trusts the app certificate file | APK on the same Wi-Fi, HTTPS to the PC LAN address on 8443, certificate pinned by fingerprint (typed code: TOFU confirmation) |
| Packaged desktop (production) | Started automatically by the desktop app as a **background thread** inside the same process (`uvicorn.Server(...).run()` in a daemon thread) | Normal app window | APK, paired |
| Status | "Backend" is just the API server | | |

Why in-process in the packaged app:

- You double-click one icon. No separate server window to start or forget.
- Closing the desktop app stops the server and releases the port. The phone then simply shows "PC not reachable" and keeps working offline.
- No second Python runtime to package.

The dev workflow keeps `--reload` in a separate terminal because auto-reload cannot run inside a thread. The desktop's `main.py` therefore does:

```
if os.environ.get("RENTAPP_EXTERNAL_BACKEND") == "1":
    wait_for_health("https://127.0.0.1:8443")     # dev: server started separately
else:
    start_backend_thread()                        # packaged: start it here
    wait_for_health("https://127.0.0.1:8443")
```

### 4.2 Network exposure

| Listener | Address | Port | Purpose |
|---|---|---|---|
| MySQL | `127.0.0.1` only | 3306 | Backend only; unreachable from Wi-Fi |
| FastAPI/uvicorn | `127.0.0.1` in dev; `0.0.0.0` in packaged mode | 8443 TCP | Desktop (localhost) and paired phones (Wi-Fi) |

- HTTPS only, with one self-signed certificate generated at first run (see §8.4). No plain HTTP listener.
- Windows Firewall: Phase 17 adds one inbound rule for TCP 8443 on the **Private** profile only. If no phone has ever been paired, the server binds to localhost only (setting `allow_lan=false` until first pairing).
- No port forwarding on the router. No UPnP. Nothing on the internet can reach the PC.

### 4.3 Address changes

- Pairing and reconnection use the PC's current LAN IPv4 address, discovered at the moment the QR is shown (enumerate non-loopback interfaces). It is never stored as a permanent fact.
- If the router assigns a new IP to the PC, the phone shows "PC not reachable". The desktop screen Settings → Devices → **Reconnect** shows a QR (new address, same certificate fingerprint, no secret). Scanning it updates the phone's saved server address. No re-pairing, no new token.
- Recommendation (documented in setup, not enforced): set a DHCP reservation for the PC on the home router. This is optional convenience, not a design dependency.

### 4.4 Application data folders (PC)

| Path | Content |
|---|---|
| `%LOCALAPPDATA%\RentApp\` | `.env` copy for the packaged app (DB credentials, secret key), TLS cert/key, logs, uploads |
| `Documents\RentAppBackups\` (configurable) | Backup `.sql` files + metadata |
| `backend/.env` (dev only) | Development secrets; git-ignored |

---

## 5. Database architecture

Full column-by-column specifications go to `DATABASE_SCHEMA.md` in Phase 4. This section fixes the model decisions.

### 5.1 Conventions

- Schema `rentdb`, `utf8mb4_0900_ai_ci` (Nepali text searches work), InnoDB.
- Integer auto-increment primary keys. No business meaning in IDs.
- **Money:** `DECIMAL(12,2)`, computed in Python `Decimal`. Never float.
- **Dates:** calendar dates (payment date, due date, start/end) as `DATE`, always Gregorian. Timestamps (`created_at`, ...) as `DATETIME` in UTC. Nepal time (UTC+05:45) is used for "today" and display only.
- **BS fields:** `bs_year`, `bs_month` (1–12), `due_day_bs` are stored as integers only where they define a *period* (rent month, rent change month, receipt year). They are validated on write by converting with `rentcore`.
- **Audit columns:** every table has `created_at`, `updated_at`. Tables where a user acts also have `created_by` / `voided_by` (FK → users). Financial records are never hard-deleted.
- **Archive flags:** `is_archived` on properties, units; `is_former` on tenants; `status` on agreements; `voided_at` on payments and discounts.
- **Migrations:** every schema change is an Alembic revision. `alembic upgrade head` must build the DB from empty. No manual edits to tables.
- **Sync read model:** phone sync reads plain rows plus a computed ledger; no separate sync tables.

### 5.2 Entity Relationship Diagram (logical)

```
 users 1───* user_sessions
   │ 1
   │ * (created_by / voided_by on business tables — many arrows omitted for clarity)
   │
 properties 1───* units
                     │ 1
                     │ * (0..1 active)
                  agreements *───1 tenants
                     │ 1
                     ├──* rent_changes          (rent history)
                     ├──* meter_readings        (one per BS month, if electricity)
                     ├──* rent_dues ──* discounts
                     │        │
                     │        └──* payment_allocations *──1 payments
                     │                                   │
                     │                                   └──* (device, user)
                     └── opening credit fields
 devices 1───* (payments.created_by_device_id; meter_readings.created_by_device_id)
 pairing_codes (short-lived)      review_items (offline payments/readings needing review)
 app_settings (key/value)         receipt_counters (bs_year → last_seq)
```

Cardinality rules:

- `units` → `agreements`: many historical, **at most one active** (enforced in the service inside a transaction).
- `tenants` → `agreements`: many historical, **at most one active**.
- `agreements` → `rent_dues`: one row per BS month from start month on; `UNIQUE(agreement_id, bs_year, bs_month)`.
- `payments` → `payment_allocations` → `rent_dues`: a payment allocates to 1..n dues of the **same agreement**; `UNIQUE(payment_id, rent_due_id)`.
- `rent_dues` → `discounts`: 0..n, each with a required reason.
- `agreements` → `meter_readings`: at most one per BS month, only for agreements with electricity ticked; `UNIQUE(agreement_id, bs_year, bs_month)`. A reading links to the month's due row (`rent_dues.meter_reading_id`).

### 5.3 Table specifications (logical level)

| Table | Key columns | Notes |
|---|---|---|
| `users` | id, username (unique), display_name, password_hash, is_active | First-run creates owner account; disabled users cannot log in, their name stays on records. |
| `user_sessions` | id, user_id, token_hash (unique), device_id (nullable), created_at, expires_at, revoked_at | 30-day expiry; phone sessions are tied to a device, so revoking a device kills its sessions too. |
| `devices` | id, name, token_hash (unique), paired_at, last_sync_at, is_revoked, revoked_at | Only hashes of device tokens are stored. |
| `pairing_codes` | id, code_hash, expires_at (now + 5 min), used_at, created_by, created_at | Single use; expired and used codes are refused; old rows purged after 7 days. |
| `app_settings` | key (PK), value (JSON), updated_at, updated_by | Keys: language default, calendar default, default_due_day_bs, remind_days, electricity_rate_per_unit (default 15), landlord_name/address/phone, backup_folder, backup_hour, allow_lan. |
| `properties` | id, name, address, notes, is_archived, audit | |
| `units` | id, property_id, label, unit_type (`flat`/`house`/`shop`), floor, notes, is_archived | `UNIQUE(property_id, label)` among non-archived. Occupancy is **derived** from the active agreement, never stored as editable truth. |
| `tenants` | id, full_name, phone, alt_phone, id_type, id_number, address, emergency_name, emergency_phone, notes, is_former | |
| `agreements` | id, tenant_id, unit_id, start_date_ad, due_day_bs (1–30), monthly_rent, deposit_amount, status (`active`/`terminated`), end_date_ad, end_reason, opening_direction (`owes`/`credit`/none), opening_amount, opening_note, opening_credit_remaining, **electricity_enabled, electricity_start_reading, water_enabled, water_amount, waste_enabled, waste_amount** | `opening_amount` ≥ 0; direction decides the sign. Open-ended = `terminated` rows have an end date; active rows never do. Water/waste amounts ≥ 0 and are used only when the matching flag is true. |
| `rent_changes` | id, agreement_id, effective_bs_year, effective_bs_month, new_rent, reason | `UNIQUE(agreement_id, effective_bs_year, effective_bs_month)`. Initial rent lives on the agreement; changes live here. |
| `meter_readings` | id, agreement_id, bs_year, bs_month, previous_reading, new_reading, units_used, rate_per_unit, amount, client_uuid (unique, nullable), recorded_offline (bool), created_by_device_id (nullable), entered_by, corrected_by (nullable), corrected_at (nullable), correction_reason (nullable), audit | `UNIQUE(agreement_id, bs_year, bs_month)`. `units_used = new_reading − previous_reading` (≥ 0); `amount = units_used × rate_per_unit` (rate copied from Settings at save). Readings use meter units to 2 decimals and are stored as `DECIMAL(12,2)`. Created only when `agreements.electricity_enabled`. |
| `rent_dues` | id, agreement_id, bs_year, bs_month, due_date_ad, rent_amount, electricity_amount (default 0), water_amount (default 0), waste_amount (default 0), meter_reading_id (nullable FK), opening_applied (signed, default 0), created_at, updated_at | `UNIQUE(agreement_id, bs_year, bs_month)`. `due_date_ad` = converted BS date (day `min(due_day_bs, days_in_month)`). Water/waste amounts are copied from the agreement at creation. `electricity_amount` stays 0 until a reading is saved for this month and due row. "Reading pending" is derived: `electricity_enabled` on the agreement and `meter_reading_id IS NULL`. |
| `discounts` | id, rent_due_id, amount (>0), reason (required), voided_at, voided_by, void_reason, audit | |
| `payments` | id, client_uuid (unique, nullable), receipt_no (unique), bs_receipt_year, receipt_seq, agreement_id, payment_date_ad, total_amount, method (`cash`), note, received_by (user), created_by_device_id (nullable), recorded_offline (bool), voided_at, voided_by, void_reason, audit | `receipt_no` is NULL only while a phone-queued payment waits in `review_items`; accepted payments always have one. |
| `payment_allocations` | id, payment_id, rent_due_id, amount (>0) | |
| `receipt_counters` | bs_year (PK), last_seq | Incremented under `SELECT ... FOR UPDATE` inside the payment transaction. |
| `review_items` | id, op_type (`payment`/`meter_reading`), client_uuid (unique), device_id, agreement_id, payload_json, reason_code, recorded_at_phone, received_at, status (`open`/`recorded`/`dismissed`), resolved_by, resolved_at | Holds offline payments **and readings** the server could not accept. Shown on desktop as "Items needing review". |
| `alembic_version` | — | Alembic bookkeeping. |

### 5.4 Calculated ledger (the core business rule)

For a `rent_due` row:

```
billed(due)     = rent_amount + electricity_amount + water_amount + waste_amount + opening_applied
paid(due)       = Σ payment_allocations.amount  where payment NOT voided
discounts(due)  = Σ discounts.amount            where discount NOT voided
balance(due)    = billed(due) − discounts(due) − paid(due)
```

- `balance == 0` → **Paid** (or "Paid with discount" if discounts > 0)
- `0 < balance < billed(due) − discounts(due)` → **Partly paid**
- `balance > 0` and `today > due_date_ad` → **Overdue** with `overdue_days = today − due_date_ad`
- `balance > 0` and `today <= due_date_ad` → **Unpaid** (or **Due soon** if within N days)

Rules that follow from it:

- A payment allocation must satisfy `0 < amount ≤ balance(due)` at the moment of saving, inside a transaction with the due row locked (`SELECT ... FOR UPDATE`). This prevents double-spending a due from two devices at once.
- A discount must satisfy `0 < amount ≤ balance(due)`.
- **Rent amount for a BS month** = the `new_rent` of the latest `rent_change` with `(effective_bs_year, effective_bs_month) ≤ (month)`; if none, `agreement.monthly_rent`.
- **Due generation.** `ensure_dues_for_month()` runs inside the monthly job at month start and lazily on the first API call of a new BS month. For every active agreement where `(bs_year, bs_month) ≥ start month`, it creates the missing due row. Doing both (job + lazy) means a PC that was off on the 1st still gets correct dues the next time it starts. The job is idempotent thanks to the unique key.
- **Charges inside a due.** At creation, `water_amount` / `waste_amount` are copied from the agreement when their flags are on (else 0). If `electricity_enabled`, `electricity_amount` is 0 and the due displays "Reading pending". The month can still be paid on its current balance.
- **Electricity reading.** Saving a reading for the month (which must not already have one, must be the current or a past BS month, and must not be earlier than the agreement start month): `previous_reading` = the latest reading of that agreement with an earlier BS month, or `electricity_start_reading` if none; it must satisfy `new_reading ≥ previous_reading`. `rate_per_unit` = the `app_settings` electricity rate at the moment of saving. `units_used = new_reading − previous_reading`; `amount = units_used × rate_per_unit`. The same transaction writes `rent_dues.electricity_amount = amount` and `meter_reading_id` for that month. Back-dated readings use the rate current on the day they are saved (stated on the reading), so past bills never change when the rate changes.
- **Reading correction (desktop only).** Re-validate against the previous reading (next month's reading, if any, must still be ≥ corrected value; if not, refuse and ask to correct that month first). Recompute units and amount with the reading's **stored** rate, update the due, store `corrected_by/at/reason`.
- **Discounts** apply to the month's whole balance (rent and charges together); the limit rule `0 < amount ≤ balance(due)` still applies.
- **Starting mid-month:** the start BS month gets one full bill (full rent; water and waste per the agreement's flags). No pro-rating (D-09). **Start-month due date** = the later of the normal due date (BS day `min(due_day_bs, days_in_month)`) and the agreement start date; this applies to the start month only. A reading in the start month is allowed and its previous reading is `electricity_start_reading` (D-21).
- **Opening balance.**
  - "Tenant owes X": start-month due gets `opening_applied = +X`.
  - "Tenant paid ahead X": the agreement stores `opening_direction = credit`, `opening_amount = X`, `opening_credit_remaining = X`. When the start-month due is created, `applied = min(opening_credit_remaining, rent_amount)` is put in `opening_applied` as a negative number and the remainder waits. Each later generated due takes the next slice of the remaining credit. While credit remains, the agreement screen shows "Advance credit: X".
  - A negative opening balance can therefore never make a due go below zero, and totals never double-count.

### 5.5 Receipt numbering

`YYYY-NNNN`, where `YYYY` is the **BS year of the payment date** and `NNNN` restarts at `0001` each BS year. Assigned in the same transaction as the payment insert:

```
SELECT last_seq FROM receipt_counters WHERE bs_year = :y FOR UPDATE
→ last_seq + 1 → INSERT payment → UPDATE counter → COMMIT
```

Online desktop payments get their number at save. Offline phone payments get theirs at sync, in the order the server accepts them (phone-side order is preserved per device). Voided payments keep their number. Numbers are never reused.

### 5.6 Indexes (initial set)

- `payments(agreement_id, payment_date_ad)`, `payments(payment_date_ad)`, `payments(receipt_no)` unique, `payments(client_uuid)` unique
- `rent_dues(agreement_id, bs_year, bs_month)` unique; `rent_dues(due_date_ad)`
- `payment_allocations(rent_due_id)`, `payment_allocations(payment_id)`
- `discounts(rent_due_id)`
- `agreements(unit_id, status)`, `agreements(tenant_id, status)`
- `rent_changes(agreement_id, effective_bs_year, effective_bs_month)` unique

### 5.7 Referential integrity

FKs with `RESTRICT` on delete (we never delete business rows). Services do all archiving/voiding. Money and allocation rows are written in one transaction per action, so a crash never leaves a payment without allocations.

---

## 6. API specification (overview)

Full request/response schemas go into `API_DOCUMENTATION.md` when each endpoint is built. FastAPI's auto-generated `/docs` is the living, interactive reference; it is enabled in dev/test only.

### 6.1 Conventions

- Base path `/api/v1`. JSON request/response, UTF-8.
- Auth headers: `Authorization: Bearer <session token>`; phones also send `X-Device-Token: <device token>`.
- **Loopback rule:** requests from another machine on the LAN **must** carry a valid device token, or get `401`. Requests from 127.0.0.1 (the desktop) need only the session token.
- Language: `Accept-Language: ne` or `en` (default `ne`, from settings). Error bodies contain a machine `code`, `params`, and a localized `message`.
- Error shape: `{"error": {"code": "ALLOCATION_EXCEEDS_BALANCE", "params": {"month": "मंसिर २०८२", "balance": "4000.00"}, "message": "..."}}`. HTTP status: 400 validation, 401 unauthenticated, 403 forbidden/revoked device, 404, 409 conflict (e.g. unit already occupied), 422 schema, 429 throttle, 500 unknown.
- Dates in JSON: calendar dates as `"2025-12-11"` (AD) **plus** a display helper object `{ "ad": "2025-12-11", "bs": "2082-08-25", "bs_label_ne": "मंसिर २५, २०८२", "bs_label_en": "25 Mangsir 2082" }` where useful. Clients never compute conversions for logic; only for display via `rentcore`.
- Money in JSON: strings like `"9000.00"` (avoid float drift), parsed as `Decimal` in `rentcore.money`.
- List endpoints return `{items: [...], total: n}`. No pagination needed at our scale, except payment history (limit 100 + filters).
- Every mutating endpoint is idempotent where stated (§10).

### 6.2 Endpoint map

**Auth and users**

| Method | Path | Notes |
|---|---|---|
| POST | `/auth/login` | username, password → session token, user, settings summary. Throttled. |
| POST | `/auth/logout` | revokes the calling session |
| POST | `/auth/change-password` | old + new password |
| GET | `/auth/me` | current user, expiry, device info (phones use this after reconnect) |
| GET/POST | `/users` | list / add (username, display name, initial password) |
| PATCH | `/users/{id}` | display name, active flag |
| POST | `/users/{id}/reset-password` | sets a new password |

**Properties and units**

| Method | Path | Notes |
|---|---|---|
| GET/POST | `/properties` | list (active default; `?include_archived=true`) / create |
| PATCH | `/properties/{id}` | edit |
| POST | `/properties/{id}/archive` | archive (needs no active units? warn and allow; units archived with it by choice) |
| GET/POST | `/properties/{id}/units`, `/units` | list / create: label, unit_type, floor, notes |
| PATCH | `/units/{id}` | edit |
| POST | `/units/{id}/archive` | blocked if unit has an active agreement |
| GET | `/units?status=vacant\|occupied` | filter by derived occupancy |

**Tenants**

| Method | Path | Notes |
|---|---|---|
| GET/POST | `/tenants` | list (active / former / all; `?q=` name/phone search) / create |
| GET | `/tenants/{id}` | profile + current agreement + active dues summary |
| PATCH | `/tenants/{id}` | edit |
| POST | `/tenants/{id}/archive` | blocked if an active agreement exists |

**Agreements**

| Method | Path | Notes |
|---|---|---|
| POST | `/agreements` | tenant_id, unit_id, start date (AD; UI inputs BS), monthly_rent, due_day_bs, deposit_amount, opening {direction, amount, note} → 409 if unit occupied or tenant already active |
| GET | `/agreements?status=active\|all&tenant_id=&unit_id=` | list |
| GET | `/agreements/{id}` | detail: current rent, due day, deposit, rent change history, opening credit remaining |
| POST | `/agreements/{id}/rent-changes` | effective bs_year, bs_month, new_rent, reason → applies from that month |
| POST | `/agreements/{id}/terminate` | end date (AD), reason; blocks if future months need handling? No: unpaid dues stay; future dues that do not exist are simply not generated. Returns warning if later-month dues already exist (created automatically only up to current month) |
| GET | `/agreements/{id}/ledger` | all due rows with computed paid/discount/balance/status/overdue_days, plus opening credit header |

**Dues, discounts, payments**

| Method | Path | Notes |
|---|---|---|
| GET | `/dues?bs_year=&bs_month=&status=` | month view across agreements |
| GET | `/dues/outstanding?as_of=` | everything with balance > 0, most overdue first |
| GET | `/agreements/{id}/readings` | all readings for an agreement (month, previous, new, units, rate, amount, flags) |
| POST | `/meter-readings` | agreement_id, bs_year, bs_month, new_reading → server fills previous reading, units, rate (from Settings) and amount; 409 if a reading exists for the month or `new_reading < previous`; 400 if the agreement has no electricity or the month is in the future or before the start month |
| PATCH | `/meter-readings/{id}` | correction: new_reading, reason → re-validates the reading chain, recalculates units/amount with the stored rate, updates the month's due |
| POST | `/rent-dues/{due_id}/discounts` | amount, reason → 409 if exceeds balance |
| POST | `/discounts/{id}/void` | reason |
| POST | `/payments` | agreement_id, payment_date (AD), allocations [{rent_due_id, amount}], note → full payment + allocations + receipt number in one transaction |
| GET | `/payments?tenant_id=&bs_year=&bs_month=&from=&to=&q=&include_void=true` | payment history + allocations |
| GET | `/payments/{id}` | detail with allocations and void info |
| POST | `/payments/{id}/void` | reason; restores balances; keeps number |
| GET | `/payments/{id}/receipt.pdf?lang=ne\|en&mark=duplicate` | PDF bytes (`application/pdf`); layout per D-22 (A4, Nepali default, landlord block, month lines with breakdown, no logo, no signature line, void/duplicate marks) |

**Dashboard, notifications, reports**

| Method | Path | Notes |
|---|---|---|
| GET | `/dashboard?bs_year=&bs_month=` | cards (properties, units, occupied, vacant, expected rent and charges, collected, discounts, outstanding, overdue, electricity readings pending), recent payments (10), due soon (N days), overdue list, monthly summary, charge totals for the month |
| GET | `/reports/monthly?bs_year=&bs_month=&format=json\|pdf\|xlsx` | collection + outstanding for month |
| GET | `/reports/outstanding?bs_year=&bs_month=&format=` | outstanding dues list |
| GET | `/reports/tenants/{tenant_id}/history?format=json\|pdf\|xlsx` | tenant history |
| GET | `/reports/yearly/{bs_year}?format=json\|pdf\|xlsx` | Baishakh–Chaitra summary, by month and property |

**Settings, backups, devices, pairing, mobile**

| Method | Path | Notes |
|---|---|---|
| GET | `/settings` | all settings (no secrets) |
| PUT | `/settings` | whitelisted keys only |
| GET | `/settings/server-info` | current LAN address, port, cert fingerprint, allow_lan, backup status |
| POST | `/backups` | "Back up now" → file name, size, time |
| GET | `/backups` | list from the backup folder with metadata |
| POST | `/backups/{name}/restore` | requires confirm token = name typed; creates safety backup first |
| POST | `/pairing/sessions` | desktop creates a pairing session → payload for QR: `{v, host, port, code, fp, exp}` |
| GET | `/pairing/sessions/{id}` | status poll: pending / claimed / expired (+ device name) |
| POST | `/pairing/claim` | phone, unauthenticated but LAN-only working with device token? (no: pre-auth) — code + device_name → device token, once |
| GET | `/devices` | paired devices: name, paired_at, last_sync_at, is_revoked |
| POST | `/devices/{id}/revoke` | revokes device + its sessions |
| POST | `/devices/{id}/reconnect-session` | desktop creates a reconnect payload for QR: `{v, host, port, fp, reconnect: true}` |
| POST | `/sync` | phone: queued payments in, accepted/review results + snapshot out |
| GET | `/health` | `{status, api_version, schema_version, time}` (no auth, loopback or paired) |

Out of v1 per requirements: expenses, owners, late-fee rules, payment methods other than cash, deposit refunds, push notifications. Routes are **not** created for them, so nothing half-built lingers.

---

## 7. Authentication and authorisation

| Concern | Decision |
|---|---|
| Passwords | Hashed with `hashlib.scrypt` (per-user random salt, n=2¹⁴, r=8, p=1; parameters stored with the hash). Minimum 8 characters. Never logged, never returned. |
| Sessions | Opaque 32-byte random token, returned once at login; DB stores only SHA-256 hash. Expiry 30 days. Desktop session is not tied to a device; a phone session is tied to the device, so revoking the device ends its sessions. |
| Device tokens | 32-byte random token issued at pairing; DB stores only SHA-256 hash. Stored on the phone in Flet's SecureStorage (OS keystore). Sent only in `X-Device-Token` over HTTPS. |
| Authorisation | One role in v1: every active user may do everything. Authorisation = "valid session of an active user" + (for non-loopback) "valid, non-revoked device token". Role checks are added later behind one dependency function, `require_user(...)`. |
| First run | No users exist → desktop shows "Create owner account". Cannot be reached from the LAN until `allow_lan` is on, which only happens after an owner exists. |
| Throttling | Login: 5 failures in 60 s per (username, source). Pairing claim: 5 failures in 15 min per source. Then 429 `RATE_LIMITED` with `retry_after_seconds` (in-memory counter, reset on restart — acceptable). |
| Attribution | `received_by` / `created_by` come from the session, never from the request body. |
| Logging | Structured log lines with user id, never passwords/tokens. Request logging excludes `/auth/*` bodies. |

---

## 8. QR pairing and transport security

### 8.1 QR payload

```json
{"v":1,"h":"192.168.1.23","p":8443,"c":"482913","f":"3b1e...9a","e":1798260000}
```

`h` host, `p` port, `c` one-time code, `f` SHA-256 fingerprint of the server certificate, `e` expiry (Unix time, now + 300 s). It contains **no permanent credential**. The QR is drawn on the desktop screen by `qrcode`; it is not written to disk or logs.

### 8.2 Pairing sequence

```
Desktop                         Backend                       Phone
   |  "Connect Mobile Device"       |                            |
   |------------------------------->| create pairing session     |
   |<------ code(6 digits), exp(+5min), fp, host, port ------|
   |  show QR   (screen)            |                            |
   |                                |                            |
   |                                |      scan QR / or type code|
   |                                |<---------------------------|
   |                                | POST /pairing/claim {c, name}
   |                                |  check: v, not expired,    |
   |                                |  not used, throttle ok      |
   |                                |  create device + token     |
   |                                |  mark code used            |
   |                                |------ {device_id, token} ->|
   |<-- poll: claimed + device name |                            |
   |  show "Phone paired"           |   store token (SecureStorage)
   |                                |   login screen             |
   |                                |<--- POST /auth/login ------|
   |                                |------ session token ------>|
   |                                |<--- POST /sync ------------|
```

### 8.3 Flow details

- **Scanning:** the desktop Connect phone dialog shows a QR code for a `gharbhadha://pair` deep link. The phone's normal camera opens GharBhada with the PC address, port, one-time code and certificate fingerprint already filled in, and pairing runs without the manual fingerprint check. The typed 6-digit code and TOFU fingerprint comparison remain available as the fallback. Both paths call the same `/pairing/claim`.
- **Certificate pinning:** before any code or device token is sent, the phone checks that the live TLS certificate fingerprint equals the pinned value (`src/pc_client.py`, `pc_request`). `paired_request` reads the saved token, host, port and pin, so every later phone call does the same check; a different certificate gets no token. CA-based checks are not used (the certificate is self-signed). The desktop trusts the same certificate file from its local cert path.
- **Typed code without QR (TOFU, D-24):** the phone connects, reads the live certificate fingerprint, shows it grouped in fours, and asks the person to compare it with the fingerprint on the desktop Devices screen. Only after "They match" does the phone save the fingerprint and send the claim. Later connections are normal pin checks, and reconnect never offers TOFU.
- **Certificate contents:** self-signed, RSA 2048 or ECDSA P-256, 10-year validity, SANs: `localhost`, `127.0.0.1`, PC hostname, and the current LAN IP. It is generated once and kept. A changed LAN IP does **not** regenerate it (that would break pinning).
- **Expiry and single use:** the code row gets `expires_at = now + 5 min`. `claim` refuses expired or already-used codes. A new QR replaces the old one. Polling tells the desktop when the phone has claimed it, and the QR disappears from the screen.
- **Reconnect:** separate payload with `"reconnect": true` and no code. The phone updates its stored server URL after checking the fingerprint (same cert) and calling `/auth/me` with its existing device token. The desktop polls nothing; the phone just starts syncing.
- **Revocation:** desktop revokes the device → device token fail, sessions of that device revoked → phone's next call gets 401 with code `DEVICE_REVOKED` → phone clears the token, keeps its local data read-only, shows "Pair again".
- **Failure messages:** `PAIR_CODE_EXPIRED`, `PAIR_CODE_USED`, `PAIR_CODE_INVALID`, `PAIR_UNREACHABLE` (client-side network error), `PAIR_CERT_CHANGED` (client-side pin failure — never continue), `DEVICE_REVOKED`, `RATE_LIMITED`, each with en/ne text on the phone and in `rentcore.messages`.
- **Multiple phones:** each pairing creates a separate `devices` row and token; devices do not affect each other. Revoking one leaves the others working.

### 8.4 Transport

Single uvicorn HTTPS listener with the certificate above. The phone reaches it only on home Wi-Fi. If the phone is on mobile data, the private LAN address is simply unreachable. Nothing is published to the internet.

---

## 9. Synchronisation architecture

### 9.1 Ownership model

| Data | Owner | Phone access |
|---|---|---|
| Properties, units, tenants, agreements, rent changes, dues, discounts, settings, users' names, payments from any device | Server (desktop) | **Read** via snapshot |
| Payment recorded on the phone (offline or online) | Phone creates, server accepts and numbers | **Write** via queue |
| Electricity reading for a BS month (offline or online) | Phone creates, server recomputes amount and accepts | **Write** via queue |

No other data is written from the phone. Corrections of readings and all master-data edits happen only on the desktop. Both phone writes use the same queue and the same rules: a locally created row has a `client_uuid`, the server validates and either accepts or sends it to "Needs review". This single rule removes most conflict cases: two devices never edit the same master record.

### 9.2 Pull = scoped snapshot

Why snapshot instead of a change log: the working set is tiny (≈ dozens of rows, well under 100 KB) and a change log is the classic source of "missed row" bugs. A snapshot is self-healing: any phone state converges to the server state on the next sync.

`POST /sync` response snapshot contains, as of the server time:

1. `properties`, `units` (active; archived units referenced by old dues only if needed), `tenants`, `agreements` (active and those with unpaid dues, including charge settings and starting readings), `rent_changes` (for those agreements), `meter_readings` (current and previous BS month plus the latest earlier reading for each electricity agreement, with units, rate and amount).
2. `dues`: every due with `balance > 0`, plus dues of the current and previous BS month, with rent/electricity/water/waste amounts, `reading_pending`, and server-computed `balance`, `status` and `overdue_days` as of server "today". (Server computes status so the phone never re-derives money rules.)
3. `payments`: non-void payments inside the last 3 BS months and all payments with pending/review status for those agreements, with allocations.
4. `settings_view`: language default, remind_days, electricity_rate_per_unit, landlord info, server time, BS "today".

The phone replaces its local snapshot tables in **one SQLite transaction**, so the phone is never half-updated. Its own pending and review payments are kept in separate tables and merged for display.

### 9.3 Push = queued offline operations

Every offline write gets a `client_uuid` (UUID4) on the phone at the moment it is saved, and a `op_type`. Queue item for a payment:

```json
{"op_type":"payment","client_uuid":"...","agreement_id":12,"payment_date_ad":"2025-12-11",
 "allocations":[{"rent_due_id":88,"amount":"9000.00"}],"note":"","recorded_at":"..."}
```

Queue item for an electricity reading:

```json
{"op_type":"meter_reading","client_uuid":"...","agreement_id":12,"bs_year":2082,"bs_month":8,
 "new_reading":"1250.00","recorded_at":"..."}
```

Server processes items one at a time in queue order (the order the phone saved them), each in its **own transaction**:

**Payment**

1. `client_uuid` already on `payments` → duplicate → return existing `payment_id` and `receipt_no` (idempotent; safe retry).
2. Validate: device OK, user OK, agreement known, allocations belong to the agreement, each `0 < amount ≤ current balance(due)`, sum > 0. (The server re-checks everything; the phone's check is only a convenience.)
3. Valid → insert payment (`recorded_offline = true`, `received_by` = the user who queued it, `created_by_device_id` = device) + allocations + receipt number (BS year of `payment_date_ad`). Reply `accepted`.
4. Invalid → do **not** create a payment. Insert a `review_items` row (`op_type = payment`) with `reason_code` (`DUE_ALREADY_PAID`, `AGREEMENT_NOT_FOUND`, `ALLOCATION_EXCEEDS_BALANCE`, `INVALID_ALLOCATION`, `USER_DISABLED`). Reply `review`. The phone moves the item to "Needs review" and stops retrying it.

**Meter reading**

1. `client_uuid` already on `meter_readings` → duplicate → return the existing reading (idempotent).
2. Reject to review if: agreement unknown or has no electricity (`AGREEMENT_HAS_NO_ELECTRICITY`), month is in the future, month is before the agreement start, the month already has a reading (`READING_ALREADY_ENTERED`), or `new_reading` is lower than the **server's** latest previous reading or the starting reading (`READING_BELOW_PREVIOUS`).
3. Valid → the server uses **its own** previous reading and **its current Settings rate**; computes units and amount; inserts the reading (`recorded_offline = true`, `entered_by` = queued user, device) and updates that month's due (`electricity_amount`, `meter_reading_id`). Reply `accepted` with the final units and amount. The phone replaces its estimated amount with the server's.
4. Return all results, then the snapshot (§9.2).

Because a phone can hold both kinds of item, queue order matters. If a reading was saved before a payment on the same month, the reading is accepted first and the payment check sees the bill including electricity; if the payment was saved first, it is checked against the balance at that moment. Each case is consistent with what the phone showed at the time.

The user who queued an item is taken from the phone's session token that travels with the sync. If that session expired, the phone logs in first (online) and sends the queue with the new session; each item carries `recorded_by_user_id` of the original recorder, and the server uses that user if still active.

### 9.4 Review resolution (desktop)

Desktop shows "Items needing review" with: type (payment or reading), device, user, phone time, amount/reading, reason, and what changed on the server. The desktop user either:

- **Record it** — payments: open the normal payment form pre-filled; readings: open the normal reading form pre-filled with the server's previous reading. The server saves it with the same `client_uuid` (linking it) and marks the review row `recorded`; or
- **Dismiss** — the item was already recorded manually or is not valid; mark `dismissed` with a note.

The phone learns the outcome at the next sync: the review item disappears, or turns into a numbered payment / applied reading.

### 9.5 Trigger, status and failure handling

- Auto-sync when the phone app comes to the foreground and the saved server is reachable (short timeout 3 s); plus a "Sync now" button.
- Status shown on phone home: last successful sync (date/time), pending count, needs-review count, last error.
- A sync is: push queue → receive snapshot → one local transaction. If the connection drops after the server committed a payment but before the phone received the reply, the retry hits the `client_uuid` de-duplication and gets the receipt number. No duplicates, no lost payments.
- Desktop shows per-device `last_sync_at` and pending review count in Settings → Devices and on the dashboard.
- Clock: sync results use server time as authoritative for "today" and overdue days; the phone stores `server_today_ad` from the snapshot and uses it until the next sync.

### 9.6 Conflict cases table

| Case | Handling |
|---|---|
| Same payment uploaded twice (retry, double tap) | `client_uuid` de-dup → one payment |
| Two phones pay the same month offline | First accepted; second becomes "Needs review: DUE_ALREADY_PAID" (desktop can record as advance on another month) |
| Desktop recorded the payment meanwhile | Same as above |
| Desktop changed rent / due day before sync | Server's snapshot wins; payment still valid against its due row (amounts already re-checked) |
| Desktop voided a payment the phone has in its snapshot | Snapshot shows it void; phone updates |
| Agreement terminated / tenant archived while phone offline | Phone's queued payment for old dues is still accepted (dues remain payable). New dues are not generated for future months. |
| Phone user disabled while offline | Item goes to "Needs review: USER_DISABLED" for desktop decision |
| Reading queued offline for a month already read on desktop | First accepted; second becomes "Needs review: READING_ALREADY_ENTERED" |
| Phone's last reading is stale (desktop entered an earlier month meanwhile) | Server recomputes units from its own previous reading; if `new_reading` is lower → "Needs review: READING_BELOW_PREVIOUS" |
| Reading and payment queued offline for the same month | Processed in save order; both outcomes are consistent with the phone's view (D-18) |
| Phone deleted/reinstalled | Pair again (or reconnect if token lost? token lost = re-pair); snapshot refills data |
| PC IP changed | Reconnect QR (§8.3) |
| PC off / unreachable | Phone works offline; pending badge grows; retry on next sync |

---

## 10. Offline data strategy on the phone

Local SQLite file `rentapp_local.db` in the app's private data folder, tables:

| Table | Content |
|---|---|
| `snap_meta` | server_url, cert_fingerprint, last_sync_at, server_today_ad, snapshot_version |
| `snap_properties`, `snap_units`, `snap_tenants`, `snap_agreements`, `snap_rent_changes`, `snap_readings`, `snap_dues`, `snap_payments`, `snap_payment_allocations` | mirror of the snapshot (server-computed values kept as-is) |
| `pending_operations` | client_uuid, op_type (`payment`/`meter_reading`), agreement_id, payload_json, recorded_by_user_id, created_at, state (`pending`/`review`), reason_code |
| `session_state` | logged-in user id/name, token expiry (token itself in SecureStorage) |

Reading path when offline:

- Home: upcoming dues (due within N days using `server_today_ad` + local date difference), overdue list, pending badge.
- Tenant search → tenant → units/agreements → month list with balance and status.
- Record payment: choose agreement → month(s) → amount (validated against the local balance) → save to `pending_operations` → shown as "Pending sync". A payment made online goes through the same queue and syncs immediately, so there is exactly **one write path** on the phone.
- Enter electricity reading: choose agreement (electricity ones are listed) → month (default current) → new reading, with the previous reading pre-filled from the snapshot → the phone checks "new ≥ previous" and "no reading for this month yet", shows an estimated amount (local rate, marked "final after sync") → saves to `pending_operations`. Locally, the month's displayed bill shows the estimated electricity and is marked as estimated until the sync reply replaces it with the server amount.
- Receipt PDF for offline pending payments: not available until sync (no number yet); a "Pending" slip can be shown on screen with the client UUID short form.

Security on the phone: local DB lives in app-private storage; device token in SecureStorage; no other phone on the network can use this data. If the phone is lost, revoking the device blocks API access (local data remains on the device — documented; OS screen lock is the remaining protection).

---

## 11. Language and calendar architecture

### 11.1 Layers

```
Stored: Gregorian date (DATE) + BS period integers (bs_year, bs_month)
Pattern: pure functions in rentcore.bs_calendar
      ad_to_bs(date) -> BSDate(year, month, day)
      bs_to_ad(year, month, day) -> date
      bs_month_lengths(year) -> [31, 32, ...]
      bs_month_start(year, month) -> date      (converted, never +30 days)
      bs_month_end(year, month) -> date
      bs_add_months(bs_year, bs_month, n) -> (year, month)
      bs_today() -> BSDate
Display: views call formatters with the user's chosen calendar and language
```

- The library (`nepali-datetime`) is imported **only** inside `rentcore/bs_calendar.py`. If we ever switch libraries, one file changes.
- Month lengths are taken from the library's table, cross-checked in tests against an official BS month-length table for BS 2070–2100 committed as test data in `rentcore/tests/data/`. A mismatch fails the test; it does not silently convert.
- Supported range for v1: BS 2070–2100 (AD 2013–2044). Outside the range: a clear validation error, never a guess.
- Stored BS period integers are validated on write (`1 ≤ month ≤ 12`, `1 ≤ due_day_bs ≤ 30`, real month has that day).

### 11.2 Date entry and display rules

| Context | Rule |
|---|---|
| Database | Always AD `DATE` / UTC `DATETIME`. |
| User picks a date | Default: BS picker (year → month with Nepali+English names → day, only valid days enabled). If the user's date preference is AD, an AD picker is shown. Switching preference never changes stored dates. |
| Date shown alone | In the chosen calendar. A tooltip/long-press shows the other calendar's date. |
| Receipts and reports | Both calendars always (e.g. `मिति: २०८२/०८/२५ (2082-08-25 BS) / 11 Dec 2025 (AD)`). |
| Rent month | Always a BS month (`bs_year`, `bs_month`). Its due date is the BS day `min(due_day_bs, days_in_that_month)` converted to AD. |
| "Today" | Nepal local date (`Asia/Kathmandu`, UTC+05:45). |
| Overdue days | Real AD day difference (`server_today - due_date_ad`), displayed with BS wording ("३ दिन नाघेको") using Western digits per settings. |

### 11.3 Language

- Message catalogue lives in `rentcore/messages.py` as nested dicts `{code: {"en": "...", "ne": "..."}}` with `{name}` placeholders. Codes cover labels, validation messages, error codes, receipt/report headings, PDF/XLSX headers.
- API returns `code` + `params`; both apps render via the catalogue, so desktop, phone and server-generated PDFs use the same words.
- Server-generated PDF/XLSX receive `lang` and `calendar` from the request; report tables use the same catalogues.
- Language switch is instant (state change + re-render); it does not need a restart.
- A Nepali glossary (tenancy terms, not just calendar words) is agreed in GLOSSARY.md before Phase 12: e.g. property = सम्पत्ति/घर, unit = युनिट/कोठा, agreement = सम्झौता, due = बाँकी, paid = तिरेको, receipt = रसिद, discount = छुट, outstanding = बक्यौता, advance = अग्रिम. Final wording is chosen by the owner in Phase 11/12.
- Missing Nepali key: falls back to English and logs `MISSING_TRANSLATION` warning; the Phase 12 checklist requires zero missing keys.
- Numbers: Western digits everywhere. Money: `Rs 12,500` (en) / `रु. 12,500` (ne); no decimals when the paisa part is zero; Nepali lakh grouping (last three digits, then pairs of two): `Rs 12,50,000` / `रु. 12,50,000` (W-11).

---

## 12. Backup and recovery architecture

| Aspect | Decision |
|---|---|
| What is backed up | MySQL database `rentdb` (including `alembic_version`) as a single `.sql` dump + a JSON metadata sidecar (`app_version`, `schema_revision`, `created_at`, `bs_date`, `size`, `sha256`). |
| How | `mysqldump` client binary shipped with MySQL, located by absolute path from config (auto-detected on first run, stored in `.env`). Credentials are passed with a temporary `--defaults-extra-file` (deleted right after), never on the command line or in logs. |
| When | (a) automatic: on server start if the last backup is older than 24 h, then daily at a configured hour while running; (b) "Back up now"; (c) automatically before every restore. |
| Where | `backup_folder` setting, default `Documents\RentAppBackups`; file name `rentdb_YYYYMMDD_HHMMSS.sql`. Retention: last 30 automatic backups; manual and pre-restore backups are kept. |
| Restore | From the desktop Settings list, after typing the backup name to confirm. Steps: safety backup → stop accepting requests (server enters maintenance mode) → `mysql` client imports the dump → re-run `alembic upgrade head` (in case the backup is from an older app version) → drop pooled connections → health check → leave maintenance mode → phones re-sync snapshot. |
| If restore fails | The safety backup stays; the app stays in maintenance mode with the error and the exact command to retry manually (TROUBLESHOOTING.md). |
| Migration failure | Alembic runs in a transaction where MySQL supports DDL transactions (DDL in MySQL is not transactional, so): always take a pre-migration backup, documented downgrade or restore path per revision. Phase 4 setup includes a practice restore. |
| Off-PC copy | The owner may point `backup_folder` at a synced folder or external drive; cloud sync is out of scope for v1. |

---

## 13. Environments and deployment

| Environment | Database | Server | Purpose |
|---|---|---|---|
| **Development** | `rentdb_dev` on local MySQL; seed script with fake data | `python scripts/run_backend.py`, HTTPS on port 8443 on all network addresses with the app cert always (`--local` for this PC only), so code paths are identical to production | Daily coding, learning, phases |
| **Testing** | `rentdb_test` (pytest creates/drops schema per run; or SQLite for pure unit tests of `rentcore`) | In-process `TestClient` | Automated tests |
| **Production** | `rentdb` on local MySQL | In-process thread inside packaged desktop app, HTTPS `0.0.0.0:8443` (LAN) | Real use on your PC |

- `.env` per environment on the PC; `.env.example` in Git with placeholders only. `.env` is in `.gitignore`, and `git grep` in Phase 16 for the DB password must find nothing.
- Dev and production databases are separate so experiments never touch real rent data.
- Packaging (Phase 17):
  - Desktop: `flet build windows` → installer/portable folder containing UI + backend packages + `rentcore` + fonts. First run generates cert and asks for DB credentials/settings.
  - Phone: `flet build apk` (also AAB if ever published) → APK installed on 2–4 phones. Builds may also be done in the cloud with Flet Studio; local build needs JDK 21 and the Android SDK (Flet installs these on first build).
  - Startup: one desktop shortcut. Firewall rule for TCP 8443 on Private profile, added by the installer/setup doc.
- Updates: keep the `rentdb` backup before installing a new version; Alembic runs pending migrations on server start and refuses to start (with a clear message) if the schema is newer than the app.

---

## 14. Risks and validation spikes

Each spike is a **must-pass gate** before the phases that depend on it. A failed spike uses the stated fallback; the decision is recorded in DECISIONS.md.

| # | Risk | When | Pass condition | Fallback if it fails |
|---|---|---|---|---|
| S1 | `sqlite3`, `ssl`, SecureStorage, fonts and pure-Python packages inside a real Flet Android release build | Phase 7 | A test APK stores and reads SQLite rows, keeps a value in SecureStorage, and shows Nepali text | JSON snapshot files for local data; token in app-private file (documented risk) |
| S2 | `flet build windows` bundles the `backend` package and can run uvicorn in a thread | Phase 17 (earlier dry try in Phase 6) | Built app serves `/health` from a thread and opens the UI | Backend packaged separately with PyInstaller and launched by the desktop app |
| S3 | QR scanning with `flet-barcode-scanner` on the target phones | Phase 7/8 | Decodes the pairing QR in a release APK on the real phone | Manual 6-digit code entry only (built) |
| S4 | Nepali PDF shaping (ReportLab + `uharfbuzz` vs WeasyPrint) | Phase 11 (spike before receipts) | Test sentence with matras and conjuncts (e.g. "मासिक भाडा संकलन प्रतिवेदन, क्षेत्र, त्रुटि, श्रीमती") renders correctly, embedded font, on another PC too | WeasyPrint with GTK runtime; last resort: English-only PDF labels (rejected if avoidable) |
| S5 | BS calendar accuracy over BS 2070–2100 | Phase 13 (basic conversions earlier in Phase 10) | 40+ official date pairs both directions + month lengths match; month ends verified | Switch engine to `sambat` or a second library behind the same facade; tests stay |
| S6 | `nepali-datetime` maintenance (one maintainer) | Phase 13 | Data verified by S5; library pinned in requirements | Same as S5 fallback |
| S7 | Local graph of clock/day boundary: PC and phone disagree on "today" | Phase 14 | Server `server_today_ad` used for overdue display; one-day differences tested | Show "as of" label with sync time |

---

## 15. Security summary

- MySQL on `127.0.0.1`; no DB user with remote host access.
- One HTTPS port on the LAN; self-signed cert pinned by fingerprint on the phone; cert is generated once.
- Passwords: scrypt hashes. Tokens: random 32 bytes, stored hashed. Sessions 30 days, revocable.
- Pairing codes: 6 digits, 5-minute expiry, single use, throttled (5 failed claims in 15 min per caller address).
- Non-loopback requests need a device token; revoked devices get 401.
- `created_by`/`received_by`/`voided_by` from the session, never from the body.
- Secrets in `.env` / `%LOCALAPPDATA%\RentApp\.env`, never in Git, never in logs or PDFs.
- Backup files contain personal data: the backup folder is on the PC's disk/user folder, and the docs say to keep copies off shared machines.
- Threat model explicitly covered: lost/left phone, neighbour on Wi-Fi, someone at the PC without an account. Out of scope: malware on the PC, stolen PC with unlocked Windows account (Windows login is your first line of defence).

---

## 16. Simplicity guardrails (do not add without a new decision)

- No Docker, Redis, message queue, background worker framework (APScheduler or a simple asyncio timer is enough), Celery, GraphQL, WebSockets.
- No microservices, no separate sync server, no cloud component.
- No change-log sync tables, no CRDTs, no automatic merging. Conflicts go to human review.
- No Pro-rating, late fees, deposits ledger, expenses, roles, push notifications in v1.
- No third-party service is required; everything runs on your PC.

If a later feature needs one of these, write a new entry in DECISIONS.md with the problem it solves and the cost before adding it.

---

## 17. Decisions recorded here (to be copied into DECISIONS.md as ADR entries)

| ID | Decision | Main reason |
|---|---|---|
| D-01 | Flet for desktop and Android; one Python code base | One language for a Python learner; shared core |
| D-02 | FastAPI + SQLAlchemy 2.1 + PyMySQL + Alembic + MySQL 8 | Matches your Laravel/Eloquent model; pure-Python driver on Windows |
| D-03 | Desktop uses the same API; packaged desktop starts the backend in a thread | One set of rules; one icon to start |
| D-04 | Scoped snapshot pull + queued-payment push (no change log) | Small data; cannot miss changes; simple to reason about |
| D-05 | Phone master data is read-only; payment is the only phone write | Removes most conflicts |
| D-06 | Opaque session tokens and hashed device tokens; scrypt passwords | Revocable, no extra libraries |
| D-07 | Self-signed TLS certificate pinned by fingerprint from the QR | Secure LAN traffic without a public CA |
| D-08 | Rent months are BS months; all dates stored as Gregorian | Matches how rent is collected; one storage format |
| D-09 | No pro-rating for mid-month start; start-month due date = later of due day and start date | Owner's choice; never overdue on day one |
| D-10 | Rent history via `rent_changes` effective from a BS month | Past months stay correct |
| D-11 | Opening balance: owes → start due; paid ahead → credit consumed by future dues | Never negative dues, totals consistent |
| D-12 | Receipt numbers per BS year from a locked counter; voided numbers never reused | Legal-ish clarity and auditability |
| D-13 | `rentcore` stdlib-only shared package | Runs on Android unchanged |
| D-14 | QR scanning via community extension with manual-code fallback | Flet has no official scanner (risk S3) |
| D-15 | Nepali PDF via ReportLab+uharfbuzz if spike S4 passes, else WeasyPrint | Devanagari shaping is mandatory |
| D-16 | Electricity, water and waste are part of the same monthly bill as rent | One balance, one payment, one receipt per month; matches how the owner collects |
| D-17 | Charges are ticked per agreement; water/waste are fixed amounts copied at due creation; electricity is a reading row per month | "Some tenants pay" and "fixed monthly amount" from the requirements |
| D-18 | Server recomputes an offline reading's units from its own previous reading and its current rate; queue is processed in save order | Makes offline readings safe to retry and prevents stale-rate/duplicate mistakes |
| D-19 | Reading corrections are desktop-only and keep the reading's stored rate | Auditability; past bills stay stable |
| D-20 | Readings valid only for current or past BS months, never before the start month | Prevents future-month mistakes; late past entry still possible |
| D-21 | Start-month reading allowed; previous = starting reading | No charge for electricity used before move-in |
| D-22 | Receipt layout: A4, Nepali default, no logo, no signature line; receiver name printed | Owner's choice; simple to print |
| D-23 | Android minimum API 29 (Android 10), set explicitly; lowered only if a phone is older | Owner's choice; check real phones in Phase 7 |
| D-24 | Typed-code pairing uses TOFU: the phone shows the fingerprint it sees, the person compares it with the desktop Devices screen, and only then the phone saves it and sends the code. Reconnect never uses TOFU (fingerprint must already match) | QR pairing gives the fingerprint automatically; typed entry needs one safe way to learn it without a public CA |
| D-25 | `rentcore/bs_calendar.py` is the only file that imports the pinned pure-Python `nepali-datetime`; other `rentcore` modules stay standard-library only | One calendar facade; pure Python travels to Android |
| D-26 | No pro-rating when an agreement ends: its final BS month keeps the full bill; use a discount for a partial waiver | Same simple rule as D-09 |
| D-27 | The receipt duplicate mark is chosen by the desktop button (Print / Reprint duplicate); no print counter is stored | Receipt is rebuilt from the database on every request |
| D-28 | Month status set: `paid_with_discount`, `paid`, `overdue`, `partly_paid`, `unpaid`; a partly discounted month shows `partly_paid` with a discount line | Matches RENT-02 and W-07 |
| D-29 | One app-wide `language` setting (`ne` default); phone keeps its own copy in local `meta`; API error `message` localised from `Accept-Language` else the setting; one catalogue in `rentcore/messages.py` | LANG-01..03, GEN-05 |
| D-30 | API accepts `*_bs {year, month, day}` as an alternative to `*_ad` (exactly one); stores AD; responses add `date_display` helpers | CAL-02/CAL-04, D-08 |
| D-31 | `calendar` setting (`bs` default, `ad` optional) with one-tap re-render; clients use `rentcore.bs_calendar` for picker display only; official month-length/pair data are committed test data (S5) | GEN-06, CAL-01..03, S5 |
| D-32 | Reports: expected = Σ billed of month dues; collected = non-void payments dated in the BS month; collected split by charge lines per due (proportional, largest remainder); discounts/outstanding on month dues | REP-01, REP-04; yearly = Σ 12 monthly reports |
| D-33 | Report formats json/pdf/xlsx; PDF via the one shaping helper; XLSX numeric cells + SUM totals; `lang`/`calendar` default from Settings | REP-05, REP-06, GEN-06 |
| D-34 | Sync snapshot includes voided payments of the last 3 BS months, marked `is_void` | SYNC-03, §9.6 |
| D-35 | Dashboard definitions: outstanding total = all open dues; overdue total = overdue dues; monthly summary = that month's dues; due soon within `remind_days` | DASH-01, NOTIF-01..03 |
| D-36 | Backup `.sql` + `.json` sidecar (sha256, version, schema, kind); auto backup catches up on start; retention keeps 30 auto only; restore loopback-only with typed name, safety backup, maintenance 503, rollback from safety copy; sessions/devices return to backup state | SET-04, SET-05, DB-05, §12 |
| D-37 | Single `APP_VERSION` 1.0.0; packaged app runs backend thread on HTTPS 8443 (host by `allow_lan`, restart to apply), `.env`/`tls`/`logs` in `%LOCALAPPDATA%\RentApp\`, migrations on start, `SCHEMA_TOO_NEW` refusal; `release/` git-ignored with hashes in the final handover | GEN-01, GEN-02, SEC-03, §13, S2 |
