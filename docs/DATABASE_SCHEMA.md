# Database Schema

Version: Phase 8 · 31 December 2026
Engine: MySQL 8.4 LTS · `utf8mb4` · `utf8mb4_0900_ai_ci` · InnoDB

## Conventions

- Primary keys are integer `id` columns.
- Money columns are `Numeric(12, 2)` (`DECIMAL(12,2)`) and `Decimal` in Python. Never floats.
- Calendar dates are stored as AD `Date`. Timestamps are stored as UTC naive `DateTime`.
- All tables, keys, indexes and constraints have explicit names (naming convention `ix_`, `uq_`, `ck_`, `fk_`, `pk_`).
- Records are never deleted; archiving uses boolean flags. No cascade deletes.

## Tables

### users

| Column | Type | Null | Key / notes |
|---|---|---|---|
| id | INTEGER | no | PK |
| username | VARCHAR(30) | no | UNIQUE `uq_users_username` |
| display_name | VARCHAR(100) | no | |
| password_hash | VARCHAR(200) | no | |
| is_active | BOOLEAN | no | default True |
| created_at | DATETIME | no | UTC |
| updated_at | DATETIME | no | UTC |

### user_sessions

| Column | Type | Null | Key / notes |
|---|---|---|---|
| id | INTEGER | no | PK |
| user_id | INTEGER | no | FK → users.id |
| token_hash | VARCHAR(64) | no | UNIQUE `uq_user_sessions_token_hash` |
| device_id | INTEGER | yes | no FK (plain integer, unused so far) |
| created_at | DATETIME | no | UTC |
| expires_at | DATETIME | no | UTC |
| revoked_at | DATETIME | yes | UTC |

### app_settings

| Column | Type | Null | Key / notes |
|---|---|---|---|
| key | VARCHAR(60) | no | PK |
| value | TEXT | no | JSON text |
| updated_at | DATETIME | no | UTC |
| updated_by | INTEGER | yes | FK → users.id |

### properties

| Column | Type | Null | Key / notes |
|---|---|---|---|
| id | INTEGER | no | PK |
| name | VARCHAR(120) | no | |
| address | TEXT | yes | |
| notes | TEXT | yes | |
| is_archived | BOOLEAN | no | default False |
| created_at | DATETIME | no | UTC |
| updated_at | DATETIME | no | UTC |
| created_by | INTEGER | yes | FK → users.id |

### units

| Column | Type | Null | Key / notes |
|---|---|---|---|
| id | INTEGER | no | PK |
| property_id | INTEGER | no | FK → properties.id |
| label | VARCHAR(40) | no | UNIQUE with property_id: `uq_units_property_label` |
| unit_type | VARCHAR(10) | no | CHECK `ck_units_unit_type_values`: flat, house, shop |
| floor | VARCHAR(40) | yes | |
| notes | TEXT | yes | |
| is_archived | BOOLEAN | no | default False |
| created_at | DATETIME | no | UTC |
| updated_at | DATETIME | no | UTC |

### tenants

| Column | Type | Null | Key / notes |
|---|---|---|---|
| id | INTEGER | no | PK |
| full_name | VARCHAR(120) | no | |
| phone | VARCHAR(20) | yes | |
| alt_phone | VARCHAR(20) | yes | |
| id_type | VARCHAR(30) | yes | |
| id_number | VARCHAR(40) | yes | |
| address | TEXT | yes | |
| emergency_name | VARCHAR(120) | yes | |
| emergency_phone | VARCHAR(20) | yes | |
| notes | TEXT | yes | |
| is_former | BOOLEAN | no | default False |
| created_at | DATETIME | no | UTC |
| updated_at | DATETIME | no | UTC |

### agreements

| Column | Type | Null | Key / notes |
|---|---|---|---|
| id | INTEGER | no | PK |
| tenant_id | INTEGER | no | FK → tenants.id |
| unit_id | INTEGER | no | FK → units.id |
| start_date_ad | DATE | no | AD date |
| due_day_bs | SMALLINT | no | CHECK `ck_agreements_due_day_bs_range`: 1..30 |
| monthly_rent | DECIMAL(12,2) | no | |
| deposit_amount | DECIMAL(12,2) | no | default 0 |
| status | VARCHAR(12) | no | default 'active'; CHECK `ck_agreements_status_values`: active, terminated |
| end_date_ad | DATE | yes | |
| end_reason | TEXT | yes | |
| opening_direction | VARCHAR(8) | yes | CHECK `ck_agreements_opening_direction_values`: owes, credit |
| opening_amount | DECIMAL(12,2) | no | default 0 |
| opening_note | TEXT | yes | |
| opening_credit_remaining | DECIMAL(12,2) | no | default 0 |
| electricity_enabled | BOOLEAN | no | default False |
| electricity_start_reading | DECIMAL(10,2) | yes | |
| water_enabled | BOOLEAN | no | default False |
| water_amount | DECIMAL(12,2) | no | default 0 |
| waste_enabled | BOOLEAN | no | default False |
| waste_amount | DECIMAL(12,2) | no | default 0 |
| created_at | DATETIME | no | UTC |
| updated_at | DATETIME | no | UTC |
| created_by | INTEGER | yes | FK → users.id |

Indexes: `ix_agreements_unit_status` (unit_id, status), `ix_agreements_tenant_status` (tenant_id, status).

### devices

| Column | Type | Null | Key / notes |
|---|---|---|---|
| id | INTEGER | no | PK `pk_devices` |
| name | VARCHAR(120) | no | |
| token_hash | VARCHAR(64) | no | UNIQUE `uq_devices_token_hash` (sha256 of the device token) |
| paired_at | DATETIME | no | UTC |
| last_sync_at | DATETIME | yes | UTC |
| is_revoked | BOOLEAN | no | default False |
| revoked_at | DATETIME | yes | UTC |

### pairing_codes

| Column | Type | Null | Key / notes |
|---|---|---|---|
| id | INTEGER | no | PK `pk_pairing_codes` |
| code_hash | VARCHAR(64) | no | sha256 of the 6-digit code |
| expires_at | DATETIME | no | UTC, 5 minutes after creation |
| used_at | DATETIME | yes | UTC, set on claim |
| created_by | INTEGER | yes | FK → users.id (`fk_pairing_codes_created_by_users`) |
| created_at | DATETIME | no | UTC |

### rent_changes

| Column | Type | Null | Key / notes |
|---|---|---|---|
| id | INTEGER | no | PK |
| agreement_id | INTEGER | no | FK → agreements.id |
| effective_bs_year | SMALLINT | no | |
| effective_bs_month | SMALLINT | no | CHECK `ck_rent_changes_effective_bs_month_range`: 1..12 |
| new_rent | DECIMAL(12,2) | no | |
| reason | TEXT | yes | |
| created_at | DATETIME | no | UTC |
| created_by | INTEGER | yes | FK → users.id |

Unique: `uq_rent_changes_agreement_month` (agreement_id, effective_bs_year, effective_bs_month).

### meter_readings

| Column | Type | Null | Key / notes |
|---|---|---|---|
| id | INTEGER | no | PK `pk_meter_readings` |
| agreement_id | INTEGER | no | FK → agreements.id (`fk_meter_readings_agreement_id_agreements`) |
| bs_year | SMALLINT | no | |
| bs_month | SMALLINT | no | CHECK `meter_reading_bs_month_range`: 1..12 |
| previous_reading | DECIMAL(12,2) | no | CHECK `>= 0` |
| new_reading | DECIMAL(12,2) | no | CHECK `>= 0` |
| units_used | DECIMAL(12,2) | no | CHECK `>= 0` |
| rate_per_unit | DECIMAL(12,2) | no | CHECK `>= 0` |
| amount | DECIMAL(12,2) | no | CHECK `>= 0` |
| client_uuid | VARCHAR(36) | yes | UNIQUE `uq_meter_readings_client_uuid` (reserved for phone sync) |
| recorded_offline | BOOLEAN | no | default False |
| created_by_device_id | INTEGER | yes | FK → devices.id |
| entered_by | INTEGER | yes | FK → users.id |
| corrected_by | INTEGER | yes | FK → users.id |
| corrected_at | DATETIME | yes | UTC |
| correction_reason | VARCHAR(300) | yes | |
| created_at | DATETIME | no | UTC |
| updated_at | DATETIME | no | UTC |

Unique: `uq_meter_readings_agreement_month` (agreement_id, bs_year, bs_month).

### rent_dues

| Column | Type | Null | Key / notes |
|---|---|---|---|
| id | INTEGER | no | PK `pk_rent_dues` |
| agreement_id | INTEGER | no | FK → agreements.id (`fk_rent_dues_agreement_id_agreements`) |
| bs_year | SMALLINT | no | |
| bs_month | SMALLINT | no | CHECK `rent_due_bs_month_range`: 1..12 |
| due_date_ad | DATE | no | Index `ix_rent_dues_due_date` |
| rent_amount | DECIMAL(12,2) | no | |
| electricity_amount | DECIMAL(12,2) | no | default 0 |
| water_amount | DECIMAL(12,2) | no | default 0 |
| waste_amount | DECIMAL(12,2) | no | default 0 |
| meter_reading_id | INTEGER | yes | FK → meter_readings.id |
| opening_applied | DECIMAL(12,2) | no | signed; default 0 |
| created_at | DATETIME | no | UTC |
| updated_at | DATETIME | no | UTC |

Unique: `uq_rent_dues_agreement_month` (agreement_id, bs_year, bs_month).
Index: `ix_rent_dues_year_month` (bs_year, bs_month).
Balance and status are not stored columns; they are calculated from facts when read.

### discounts

| Column | Type | Null | Key / notes |
|---|---|---|---|
| id | INTEGER | no | PK `pk_discounts` |
| rent_due_id | INTEGER | no | FK → rent_dues.id (`fk_discounts_rent_due_id_rent_dues`) |
| amount | DECIMAL(12,2) | no | CHECK `discount_amount_positive`: > 0 |
| reason | VARCHAR(300) | no | |
| created_by | INTEGER | yes | FK → users.id |
| created_at | DATETIME | no | UTC |
| voided_at | DATETIME | yes | UTC |
| voided_by | INTEGER | yes | FK → users.id |
| void_reason | VARCHAR(300) | yes | |

### legacy_ledger_rows

Staging table for transcribed paper ledger rows. Raw handwritten values are stored as text. Do not treat them as verified transactions.

| Column | Type | Null | Key / notes |
|---|---|---|---|
| id | INTEGER | no | PK `pk_legacy_ledger_rows` |
| source_page | SMALLINT | no | page number in the source PDF |
| source_row | SMALLINT | no | row number on that page |
| tenant_label_raw | VARCHAR(120) | yes | handwritten page heading |
| date_raw | VARCHAR(60) | yes | |
| rent_raw | VARCHAR(80) | yes | |
| unit_reading_raw | VARCHAR(80) | yes | |
| batti_raw | VARCHAR(80) | yes | |
| fohor_raw | VARCHAR(80) | yes | |
| final_column_raw | VARCHAR(80) | yes | page 4 extra column |
| notes | TEXT | yes | |
| verified_date_bs | VARCHAR(60) | yes | owner-confirmed value |
| verified_rent | VARCHAR(80) | yes | owner-confirmed value |
| verified_unit_reading | VARCHAR(80) | yes | owner-confirmed value |
| verified_batti | VARCHAR(80) | yes | owner-confirmed value |
| verified_fohor | VARCHAR(80) | yes | owner-confirmed value |
| verified_by | VARCHAR(120) | yes | |
| verified_at | VARCHAR(40) | yes | |
| created_at | DATETIME | no | UTC |
| updated_at | DATETIME | no | UTC |

Unique: `uq_legacy_ledger_page_row` (source_page, source_row). Load rows with `python scripts/import_ledger_csv.py`. After the verified columns are filled, create a mapping CSV with columns `page,property,unit,tenant` that points each ledger page to an existing property, unit and tenant. Then load the rows into agreements, dues, readings and payments with `python scripts/import_verified_ledger.py --mapping pages.csv --apply`.

### receipt_counters

| Column | Type | Null | Key / notes |
|---|---|---|---|
| bs_year | SMALLINT | no | PK `pk_receipt_counters` |
| last_seq | INTEGER | no | last receipt number used in that BS year |

## ERD (master data, pairing and dues tables)

```text
users (1) ──< user_sessions
users (1) ──< app_settings
users (1) ──< properties
users (1) ──< agreements
users (1) ──< rent_changes

properties (1) ──< units
units (1) ──< agreements        (no cascade delete)
tenants (1) ──< agreements      (no cascade delete)
agreements (1) ──< rent_changes
agreements (1) ──< rent_dues
agreements (1) ──< meter_readings
rent_dues (1) ──< discounts
rent_dues (1) ──> meter_readings (optional)
users (1) ──< pairing_codes
users (1) ──< meter_readings (entered_by, corrected_by)
users (1) ──< discounts (created_by, voided_by)
devices (1) ──< meter_readings (created_by_device_id, optional)

devices (standalone; token checked by the X-Device-Token gate)
```

## Migration list

| Revision | Down revision | What it does |
|---|---|---|
| `0001_master_data` | none | Creates the eight master-data tables, indexes and named constraints; downgrade drops them in reverse order. |
| `0002_devices_pairing` | `0001_master_data` | Creates `devices` and `pairing_codes`; downgrade drops `pairing_codes`, then `devices`. |
| `0003_dues_readings_discounts` | `0002_devices_pairing` | Creates `meter_readings`, `rent_dues` and `discounts` with indexes and named constraints; downgrade drops `discounts`, `rent_dues`, then `meter_readings`. |
| `0004_legacy_ledger_rows` | `0003_dues_readings_discounts` | Creates `legacy_ledger_rows` for the transcribed paper ledger; downgrade drops it. |
| `0005_payments_allocations` | `0004_legacy_ledger_rows` | Creates `payments` and `payment_allocations`; downgrade drops `payment_allocations`, then `payments`. |
| `0006_drop_legacy_import_batch` | `0005_payments_allocations` | Drops the unused `legacy_ledger_rows.import_batch` column; downgrade adds it back. |
| `0007_receipt_counters` | `0006_drop_legacy_import_batch` | Creates `receipt_counters` for receipt numbers per BS year; downgrade drops it. |

Run migrations from `backend/` with `.venv` active: `python -m alembic upgrade head`, `python -m alembic current`, `python -m alembic history`.
