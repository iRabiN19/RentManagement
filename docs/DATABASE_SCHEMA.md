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

## ERD (master data and pairing tables)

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
users (1) ──< pairing_codes

devices (standalone; token checked by the X-Device-Token gate)
```

## Migration list

| Revision | Down revision | What it does |
|---|---|---|
| `0001_master_data` | none | Creates the eight master-data tables, indexes and named constraints; downgrade drops them in reverse order. |
| `0002_devices_pairing` | `0001_master_data` | Creates `devices` and `pairing_codes`; downgrade drops `pairing_codes`, then `devices`. |

Run migrations from `backend/` with `.venv` active: `python -m alembic upgrade head`, `python -m alembic current`, `python -m alembic history`.
