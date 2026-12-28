# Phase 4 — Database, SQLAlchemy Models and Alembic

Requirements: **DB-01**, **DB-02**, **DB-03**, **DB-04**, **DB-05 (first version)**, groundwork for **SEC-01** (database password in `.env`).
Tables created in this phase: `users`, `user_sessions`, `app_settings`, `properties`, `units`, `tenants`, `agreements`, `rent_changes`. Later phases add their own tables in new migrations.
Estimated time: 8–10 hours.

---

## A. Phase overview

**What is built:**
- Two MySQL databases on your PC: `rentdb_dev` (development) and `rentdb_test` (automated tests), owned by a dedicated MySQL user `rentapp` with rights on those two databases only.
- The `backend/` folder becomes a real Python project: configuration from `backend/.env` (never committed), SQLAlchemy 2.1 models for the first eight tables, and one Alembic migration `0001_master_data` that builds them from empty and can undo itself.
- Helper scripts: `scripts/seed_dev.py` (fake demo data), `scripts/backup_dev.py` (save a copy of the dev database before any risky step), `scripts/restore_dev.py` (put the copy back).
- `docs/DATABASE_SCHEMA.md` written for these tables; first database test proving the migration builds the schema on `rentdb_test`.

**Why this phase is necessary:** every later phase reads and writes these tables through the API. Getting the keys, money columns, constraints and migration workflow right now avoids painful reshaping later. The backup/restore routine must exist **before** the first migration, not after the first loss.

**After this phase you can:** create a MySQL database and a limited user; read and write SQLAlchemy models; change the schema only through Alembic; run seed, backup, restore and tests from the terminal; and explain what a transaction and a foreign key are.

---

## B. Learning objectives

### 1. Relational tables, keys and constraints

- **Meaning:** a table is rows with the same columns. A **primary key** (the `id`) names each row. A **foreign key** points to a row in another table (`units.property_id → properties.id`). A **unique constraint** forbids duplicates (`agreements` one active agreement per unit is enforced by code; `(property_id, label)` on units by the database). A **check constraint** limits values (`due_day_bs` between 1 and 30).
- **Where used:** every table in this phase and later.
- **Compare:** exactly like Laravel migrations and MySQL tables you may have seen with Eloquent.
- **See it in SQL** `[MySQL]`: `SHOW TABLES; DESCRIBE agreements; SHOW CREATE TABLE units;`

### 2. SQLAlchemy 2.1 typed models

- **Meaning:** a Python class is one table; each attribute is a column. `Mapped[Decimal]` and `mapped_column(Numeric(12, 2))` say "this column holds exact money". `relationship(...)` links classes (e.g. an agreement's unit). A **Session** collects changes and sends them as one transaction at `commit()`.
- **Where used:** `backend/app/db/models.py`; every service in later phases uses a Session.
- **Compare:** very close to Laravel Eloquent models; here the fields are declared in Python with type hints and `mapped_column`, save is `session.commit()`.
- **Complete example** (a scratch file `scratch_model.py`, run from `backend/` with `(.venv)` active, after the migration exists):

```python
from decimal import Decimal

from app.db.models import Agreement, Property, Unit

new = Property(name="Scratch House", address="Test-1")
print(new.name, new.id)          # Scratch House None   (not in the database yet)
```

Insert/rollback example (real form used by services):

```python
from sqlalchemy.orm import Session

from app.db.session import engine

with Session(engine) as session:
    with session.begin():                       # opens a transaction
        # session.add(obj); session.flush()  -> sends INSERT, fills obj.id
        # an error inside the block rolls everything back
        pass
```

### 3. Transactions: all or nothing

- **Meaning:** a transaction is a group of statements that either all succeed or all undo. A payment (payment row + allocations + receipt number + counter update) must be one transaction. `with Session(engine) as s: with s.begin():` commits on success and rolls back on error.
- **Where used:** every money-changing service (payments in Phase 11, reading entry in Phase 10).
- **Compare:** `DB::transaction(function () { ... })` in Laravel. Same concept.

### 4. Alembic migrations

- **Meaning:** a migration is a small Python file with `upgrade()` (apply a change) and `downgrade()` (undo it). `alembic upgrade head` applies everything pending; `alembic downgrade -1` undoes the last one. The database remembers which revisions ran in `alembic_version`. **Never edit a migration that has already run**; add a new one. `--autogenerate` writes a draft from the models, which you always read and fix before using.
- **Where used:** now, and each later phase adds one revision of its own.
- **Compare:** Laravel migrations (`up`/`down`). Same idea, different command (`php artisan migrate` → `alembic upgrade head`).
- **Commands** (from `backend/`): `python -m alembic upgrade head`, `python -m alembic downgrade -1`, `python -m alembic current`, `python -m alembic history`.

### 5. Configuration and secrets: `.env` + pydantic-settings

- **Meaning:** `backend/.env` holds `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`. `config.py` reads them into one typed `Settings` object. `.env` is git-ignored; `.env.example` with dummy values is committed. Code never contains a password.
- **Where used:** now; API and scripts import the same settings.
- **Compare:** Laravel `.env` + `config()`. Same idea: `from app.config import settings; settings.db_name`.
- **Example `backend/.env`** (real values typed by you only):

```text
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=rentapp
DB_PASSWORD=<your rentapp password>
DB_NAME=rentdb_dev
API_HOST=127.0.0.1
API_PORT=8000
MYSQL_BIN_DIR=
```

### 6. MySQL accounts and least privilege

- **Meaning:** the app should not connect as `root`. Make a user `rentapp` with rights only on its own databases. `GRANT ALL PRIVILEGES ON rentdb_dev.* TO 'rentapp'@'localhost';` gives rights on that database only.
- **Where used:** now for dev/test; production user/database in Phase 17.
- **Compare:** same in any MySQL-backed app.

---

## C. Prerequisites

- Phase 3 is **Done** (`rentcore` installed, `python -m pytest -q` passes, working tree clean).
- MySQL 8.4 service is running; you know the root password.
- Terminal in `<repo>` with `(.venv)` active; `python scripts/check_env.py` prints ALL GOOD.

---

## D. Environment preparation

### Step 1 — Create the databases and the app user `[MySQL]`

Log in as root: `[PowerShell]` `mysql -u root -p` (or use MySQL Workbench). In the `mysql>` prompt type (replace the password; use a new one, not the root password; no spaces or `#`):

```sql
CREATE DATABASE rentdb_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE DATABASE rentdb_test CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
CREATE USER 'rentapp'@'localhost' IDENTIFIED BY '<rentapp password>';
GRANT ALL PRIVILEGES ON rentdb_dev.* TO 'rentapp'@'localhost';
GRANT ALL PRIVILEGES ON rentdb_test.* TO 'rentapp'@'localhost';
FLUSH PRIVILEGES;
SHOW DATABASES;
EXIT;
```

Success: `SHOW DATABASES;` lists `rentdb_dev` and `rentdb_test`. The account has no rights on `mysql` or other databases.

Quick test of the new user `[PowerShell]`:

```powershell
mysql -u rentapp -p -e "SELECT DATABASE(), CURRENT_USER();" rentdb_dev
```

Expected: `rentdb_dev` and `rentapp@localhost`.

### Step 2 — Create `backend/.env` `[VS Code]`

Create the file `backend/.env` with the content from section B point 5 (real password). Confirm `git status` does **not** list it (`.env` is ignored). Never paste this file into any chat.

### Step 3 — Ready the test database for pytest

Nothing manual: tests (in the prompt) will build and clean `rentdb_test` themselves and must refuse any database name that does not end with `_test`.

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 4 — Database and SQLAlchemy)
Create the backend package skeleton, configuration from backend/.env, SQLAlchemy 2.1 models for the first eight tables, the first Alembic migration (upgrade and downgrade), a dev seed script, backup/restore scripts for the dev database, docs/DATABASE_SCHEMA.md, and a database test. No API and no FastAPI in this phase.

Requirements covered: DB-01, DB-02, DB-03, DB-04, DB-05 (first version), SEC-01 (configuration only).

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §3 (layout), §5.1–5.7 (conventions, ERD, table specifications, indexes, integrity), §13 (environments)
- docs/REQUIREMENTS.md: DB-01..05, AGR-01, AGR-04, CHG-01, CHG-05, PROP-01..04, TEN-01..02, USR-01..03
- docs/DECISIONS.md: D-02, D-06, D-08, D-11, D-13
- docs/phases/PHASE_04_DATABASE.md sections B and F

Assumed state: Phase 3 Done. packages/rentcore installed editable and tests pass. requirements.txt has the editable rentcore line and a pinned pytest line. The owner has created MySQL databases rentdb_dev and rentdb_test and MySQL user rentapp (rights on those two only), and has created backend/.env with real values (not committed). .venv active, Python 3.13.

## 3. Allowed dependencies (exact list, no others)
Install into .venv and pin with == in requirements.txt: sqlalchemy (2.1.x), alembic (1.20.x), pymysql, cryptography, pydantic-settings. Do not install mysqlclient, mysql-connector, python-dotenv, psycopg, or any ORM other than SQLAlchemy. Do not upgrade packages already pinned in Phase 3.

## 4. Files to create or modify
Create:
- backend/app/__init__.py
- backend/app/config.py — pydantic-settings Settings reading backend/.env: DB_HOST (default 127.0.0.1), DB_PORT (3306), DB_USER, DB_PASSWORD (SecretStr), DB_NAME (default rentdb_dev), API_HOST (127.0.0.1), API_PORT (8000), MYSQL_BIN_DIR (default empty). Property database_url building mysql+pymysql://user:password@host:port/dbname?charset=utf8mb4 with the password URL-encoded. A helper test_database_url() that returns the URL whose database name ends with _test (from DB_NAME + "_test" unless DB_NAME already ends with _test); it must raise ValueError if the result does not end with _test. Never print the password; a masked __repr__ or no repr is acceptable.
- backend/app/db/__init__.py
- backend/app/db/base.py — DeclarativeBase with naming convention (ix, uq, ck, fk, pk as in ARCHITECTURE conventions style), two mixins: CreatedUpdated (created_at, updated_at as DateTime, UTC, server/client default now, updated_at on update) and nothing else.
- backend/app/db/session.py — engine built from settings.database_url (pool_pre_ping=True, echo=False), sessionmaker SessionLocal, and a make_engine(url) helper used by tests. No FastAPI imports.
- backend/app/db/models.py — SQLAlchemy 2.1 typed models (Mapped / mapped_column) for exactly these eight tables with these columns and constraints (use Numeric(12,2) for money, Decimal in Python; DateTime stored UTC; Date for calendar dates):
  users: id PK; username String(30) unique not null; display_name String(100) not null; password_hash String(200) not null; is_active Boolean not null default True; created_at/updated_at.
  user_sessions: id PK; user_id FK users.id not null; token_hash String(64) unique not null; device_id Integer nullable (no foreign key yet — devices table arrives in Phase 8); created_at not null; expires_at DateTime not null; revoked_at DateTime nullable.
  app_settings: key String(60) PK; value Text not null (JSON text); updated_at DateTime not null; updated_by FK users.id nullable.
  properties: id PK; name String(120) not null; address Text nullable; notes Text nullable; is_archived Boolean not null default False; created_at/updated_at; created_by FK users.id nullable.
  units: id PK; property_id FK properties.id not null; label String(40) not null; unit_type String(10) not null with CHECK in ('flat','house','shop'); floor String(40) nullable; notes Text nullable; is_archived Boolean not null default False; created_at/updated_at. UniqueConstraint(property_id, label) named uq_units_property_label.
  tenants: id PK; full_name String(120) not null; phone String(20) nullable; alt_phone String(20) nullable; id_type String(30) nullable; id_number String(40) nullable; address Text nullable; emergency_name String(120) nullable; emergency_phone String(20) nullable; notes Text nullable; is_former Boolean not null default False; created_at/updated_at.
  agreements: id PK; tenant_id FK tenants.id not null; unit_id FK units.id not null; start_date_ad Date not null; due_day_bs SmallInteger not null with CHECK 1..30; monthly_rent Numeric(12,2) not null; deposit_amount Numeric(12,2) not null default 0; status String(12) not null default 'active' with CHECK in ('active','terminated'); end_date_ad Date nullable; end_reason Text nullable; opening_direction String(8) nullable with CHECK in ('owes','credit'); opening_amount Numeric(12,2) not null default 0; opening_note Text nullable; opening_credit_remaining Numeric(12,2) not null default 0; electricity_enabled Boolean not null default False; electricity_start_reading Numeric(10,2) nullable; water_enabled Boolean not null default False; water_amount Numeric(12,2) not null default 0; waste_enabled Boolean not null default False; waste_amount Numeric(12,2) not null default 0; created_at/updated_at; created_by FK users.id nullable. Indexes on (unit_id, status) and (tenant_id, status).
  rent_changes: id PK; agreement_id FK agreements.id not null; effective_bs_year SmallInteger not null; effective_bs_month SmallInteger not null with CHECK 1..12; new_rent Numeric(12,2) not null; reason Text nullable; created_at; created_by FK users.id nullable. UniqueConstraint(agreement_id, effective_bs_year, effective_bs_month) named uq_rent_changes_agreement_month.
  Every explicit CheckConstraint and UniqueConstraint must be named (needed by the naming convention). Relationships: Unit.property, Agreement.tenant, Agreement.unit, RentChange.agreement, with simple back_populates; do not add cascade deletes (deletes are forbidden; archiving is a flag).
- backend/alembic.ini, backend/app/migrations/env.py, backend/app/migrations/script.py.mako, backend/app/migrations/versions/0001_master_data.py — one initial revision (id "0001_master_data") whose upgrade creates the eight tables + indexes + constraints in dependency order and whose downgrade drops all eight tables in reverse order. env.py reads the URL from app.config settings (not a hard-coded URL) and supports an environment variable DATABASE_URL_OVERRIDE to point at the test database. No other revisions.
- scripts/seed_dev.py — fills rentdb_dev with fake data, refuses any database whose name does not end with _dev: one property "Ghar 1" (address "Ward 5, Lalitpur"), units "Flat 2B" (flat, floor "Second") and "Shop 1" (shop, floor "Ground"); tenants "Sita Sharma" (phone 9800000001) and "Hari Thapa" (phone 9800000002); agreements started 2025-04-14 (placeholder AD date; BS conversion arrives Phase 10): Sita — unit Flat 2B, rent 9000.00, due day 5, deposit 9000.00, electricity enabled with start reading 1200.00, water 500.00, waste 300.00; Hari — unit Shop 1, rent 12000.00, due day 5, deposit 0, electricity enabled with start reading 400.00, waste 300.00, water not enabled (amount 0). Script is idempotent: if the property "Ghar 1" already exists, print "Seed data already present" and exit 0 without changes.
- scripts/backup_dev.py — reads backend/.env itself (small stdlib parser for KEY=VALUE lines, skipping comments and blanks; no packages), runs mysqldump (found via MYSQL_BIN_DIR or shutil.which("mysqldump")) with a temporary --defaults-extra-file (deleted in a finally block) into backups/dev/<db_name>_YYYYMMDD_HHMMSS.sql; refuses databases not ending with _dev or _test; prints the file path and size; exits 1 with a clear message if the client binary is missing.
- scripts/restore_dev.py — takes a backup file path as an argument; refuses if the target database does not end with _dev or _test; asks nothing (scripts must be non-interactive) but prints the target name; imports with the mysql client and the same temp defaults file approach; exits 0 on success.
- backend/tests/conftest.py — fixtures for database tests: build the test engine from DATABASE_URL_OVERRIDE or settings.test_database_url(); assert the database name ends with _test before touching anything; run `alembic upgrade head` once per session (programmatically with Alembic Config, alembic.ini from backend/), yield, then leave the schema in place or downgrade base at the end (your choice, stated in the handover); a per-test cleanup fixture that deletes rows created by the test (or truncates in safe order) so tests are isolated.
- backend/tests/test_schema.py — tests: after upgrade head, all eight tables exist on rentdb_test; alembic current is 0001_master_data; downgrade base then upgrade head again works (run once in the session); inserting a Property with a Unit and reading it back returns the same label; a unique (property_id, label) violation raises IntegrityError; an agreement with due_day_bs 31 is rejected (IntegrityError through CHECK); money round trip: monthly_rent Decimal("9000.55") comes back as Decimal("9000.55"); renting the same data does not involve any float.
- docs/DATABASE_SCHEMA.md — the eight tables with columns, types, nullability, keys, constraints and indexes (a compact table per table), the ERD from ARCHITECTURE.md §5.2 for these tables, the conventions (uv, money Numeric, dates AD, timestamps UTC), and the migration list (0001_master_data).
- docs/CHANGELOG.md entry; docs/DEVELOPMENT_SETUP.md additions: database creation SQL (with a placeholder password), where backend/.env lives, how to run alembic (from backend/), seed, backup and restore, and the new pinned versions line.
Modify:
- requirements.txt — add the pinned lines for the five packages; keep existing lines.
- pyproject.toml (root) — set [tool.pytest.ini_options] testpaths to ["packages/rentcore/tests", "backend/tests"] and pythonpath = ["backend"] (keep any existing settings).
- .gitignore — add backups/.
- docs/TROUBLESHOOTING.md — rows for errors met and fixed.
Do not modify: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, docs/phases/*, lessons/*, packages/rentcore/* (rentcore stays as is in this phase), scripts/check_env.py.

## 5. Behaviour and safety rules
- One transaction per action; no autocommit; `session.commit()` only at the end of a service-like block. No business rules in models beyond trivial defaults; no API, no FastAPI, no Pydantic schemas beyond Settings.
- Money values in Python are Decimal; never float; no float conversion in tests.
- No hard-coded credentials anywhere; backend/.env is the only place; .env.example (if it exists) must contain placeholders only.
- Scripts never print passwords or the content of .env.
- Backup and restore scripts operate only on databases whose name ends with _dev or _test.
- Do not create, drop or touch any database named rentdb (production) in this phase.

## 6. Out of scope — do not build
FastAPI app, routes, authentication logic, migrations beyond 0001_master_data, tables other than the eight listed (no payments, dues, devices, pairing codes, review items yet), the `bs_calendar` module, seed users with passwords, Flet apps, Docker, CI, linters not already present.

## 7. Checks performed by you before reporting
- `python -m alembic upgrade head` from backend/ (dev database): paste the output; then in MySQL `SHOW TABLES;` (via `mysql -u rentapp -p -e "SHOW TABLES;" rentdb_dev`) and paste the list of eight tables plus alembic_version.
- `python -m alembic current` and `python -m alembic history` outputs.
- Downgrade/upgrade round trip on the dev database: `python -m alembic downgrade base`, then `python -m alembic upgrade head` (paste both outputs and the final table list).
- `python scripts/seed_dev.py` twice: second run must print already present; paste both outputs.
- `python scripts/backup_dev.py`: paste printed file path and size; confirm the file exists under backups/dev/ and `git status` does not list backups/ (ignored).
- `python scripts/restore_dev.py backups/dev/<that file>.sql`: paste output; then re-run seed (must print already present) to show data is intact.
- `python -m pytest -q` from the repository root: all rentcore tests plus schema tests pass; paste the summary line and full failure output if any. Confirm the test run left rentdb_dev untouched (test URL ended with _test).
- `git check-ignore -v backend/.env backups/` shows both ignored; `git grep -n "DB_PASSWORD" -- ':!docs'` shows no real password (only settings code or placeholders).
- Commit with message "Phase 4: database, models, first migration, seed and backup scripts"; working tree clean.

If mysqldump or mysql is not on PATH and MYSQL_BIN_DIR is empty, do not guess a path: report the error with the exact client message; the owner will set MYSQL_BIN_DIR or PATH. For a development-only demonstration you may point MYSQL_BIN_DIR to the MySQL bin folder during the check, but record the value you used under a clearly marked temporary setting only if the owner's .env already contains it; otherwise stop and report.

## 8. Acceptance criteria (Agent 1 will check each)
- backend/ layout matches §4; models declare every column, type, nullability and named constraint listed; money columns are Numeric(12,2).
- Exactly one Alembic revision 0001_master_data; upgrade from empty builds eight tables + indexes; downgrade base removes them; re-upgrade works; env.py reads the URL from settings and honors DATABASE_URL_OVERRIDE; no URL hard-coded.
- Seed, backup and restore scripts behave as specified and enforce the _dev/_test name rule.
- Tests pass from the repository root; test run targets only a _test database; the conftest guard is present.
- docs/DATABASE_SCHEMA.md describes all eight tables and the migration list; pinned requirements updated; pyproject pytest paths updated; backups/ ignored; no Agent 1 document changed.
- Pasted outputs in the handover show: 8 tables + alembic_version, seed idempotent, backup file created, restore worked, all tests passing, .env and backups ignored.
- Commit exists with the stated message; working tree clean.

## 9. Commands you may run
From backend/ with .venv active: `python -m alembic ...`, `python -m uvicorn` is NOT allowed yet, plain `python -c "..."` snippets that import app modules. From the repository root: `python scripts/seed_dev.py`, `python scripts/backup_dev.py`, `python scripts/restore_dev.py <file>`, `python -m pytest -q`, `git ...`. From the shell, `mysql -u rentapp -p ...` only for read-only listing of rentdb_dev/rentdb_test (ask the owner for the password; never write it into files you create; do not use the root account). Do not touch a database named rentdb. Do not run `git push` or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections, "none" where it applies), with exact outputs pasted. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md, stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### `backend/app/db/base.py` (reference shape)

```python
"""Shared SQLAlchemy base and naming rules for all models."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, MetaData
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


def utcnow() -> datetime:
    """Current UTC time as a naive datetime (stored consistently in UTC)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class CreatedUpdated:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)
```

- **Naming convention:** makes every generated index, key and check get a predictable name, so Alembic diffs and MySQL errors are readable.
- **Naive UTC:** the database stores UTC without time zone; display converts to Nepal time. One rule everywhere avoids "my timestamps shifted" bugs.

### `backend/app/db/models.py` (one model as reference; the rest follow the same pattern)

```python
class Agreement(Base, CreatedUpdated):
    __tablename__ = "agreements"
    __table_args__ = (
        CheckConstraint("due_day_bs BETWEEN 1 AND 30", name="due_day_bs_range"),
        CheckConstraint("status IN ('active', 'terminated')", name="status_values"),
        CheckConstraint("opening_direction IN ('owes', 'credit')", name="opening_direction_values"),
        Index("ix_agreements_unit_status", "unit_id", "status"),
        Index("ix_agreements_tenant_status", "tenant_id", "status"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[int] = mapped_column(ForeignKey("tenants.id"), nullable=False)
    unit_id: Mapped[int] = mapped_column(ForeignKey("units.id"), nullable=False)
    start_date_ad: Mapped[date] = mapped_column(Date, nullable=False)
    due_day_bs: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    monthly_rent: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    deposit_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="active")
    end_date_ad: Mapped[date | None] = mapped_column(Date)
    end_reason: Mapped[str | None] = mapped_column(Text)
    opening_direction: Mapped[str | None] = mapped_column(String(8))
    opening_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    opening_note: Mapped[str | None] = mapped_column(Text)
    opening_credit_remaining: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    electricity_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    electricity_start_reading: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    water_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    water_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    waste_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    waste_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"))

    tenant: Mapped["Tenant"] = relationship(back_populates="agreements")
    unit: Mapped["Unit"] = relationship(back_populates="agreements")
    rent_changes: Mapped[list["RentChange"]] = relationship(back_populates="agreement")
```

What to notice: `Mapped[int | None]` is the type-hint way to say nullable; `mapped_column(nullable=False)` states it explicitly where it matters; `Numeric(12, 2)` maps to MySQL `DECIMAL(12,2)` and Python `Decimal`; `CheckConstraint` names have no prefix (the naming convention adds `ck_<table>_`); `start_date_ad` is a plain `date`, while `created_at` is a UTC `datetime`.

### Alembic files

- `backend/alembic.ini` — minimal: `script_location = app/migrations`; leave `sqlalchemy.url` empty (env.py supplies it).
- `backend/app/migrations/env.py` — imports `Base` and models (so all tables are known), reads `settings.database_url` or `DATABASE_URL_OVERRIDE`, runs migrations in one transaction, prints nothing secret.
- `backend/app/migrations/versions/0001_master_data.py` — `revision = "0001_master_data"`, `down_revision = None`; `upgrade()` creates the tables in this order: `users` → `user_sessions`, `app_settings`, `properties` → `units` → `tenants` → `agreements` → `rent_changes`; `downgrade()` drops in reverse. Indexes and named constraints are inside each `op.create_table`.

Rule for the rest of the project: a phase that needs new tables or columns adds revision `000N_<name>` with `down_revision` pointing at the previous one. Old revisions are never edited.

### `scripts/backup_dev.py` — what it does, step by step

1. Reads `backend/.env` (simple `KEY=VALUE` lines; ignore comments and blanks).
2. Takes `DB_NAME`; if it does not end with `_dev` or `_test`, prints a refusal and exits 1.
3. Finds `mysqldump` from `MYSQL_BIN_DIR` or PATH; if missing, prints a clear message with the folder hint and exits 1.
4. Writes a temporary credentials file (`[client]` section with host, port, user, password) in the system temp folder, mode readable only by you where supported, and deletes it in `finally`.
5. Runs `mysqldump --defaults-extra-file=<tmp> --single-transaction --routines --events --result-file=<backups/dev/db_YYYYMMDD_HHMMSS.sql> <db>`.
6. Prints the file path and size. Never prints the password.

Why a temp credentials file: putting `-p<password>` on the command line shows it in the process list; the extra file keeps it out of sight and out of logs.

**Safe to change yourself:** names of seeded records (keep them matching the phone mock-ups: Sita, Flat 2B, 9000, 1200/1250; Hari, Shop 1), printed messages, backup retention at dev level.
**Do not change without understanding:** `down_revision` chains, column types for money (`Numeric(12,2)`), the `_dev`/`_test` guard in scripts, the transaction style, the no-delete rule.

---

## G. Execution instructions

All `[Python]` commands assume `(.venv)` active in the stated folder.

| Step | Folder | Command | Success looks like |
|---|---|---|---|
| Create databases and user | any | `[MySQL]` SQL from section D step 1 | `SHOW DATABASES;` lists rentdb_dev, rentdb_test |
| Check the app user | any | `[PowerShell]` `mysql -u rentapp -p -e "SELECT CURRENT_USER();" rentdb_dev` | `rentapp@localhost` |
| Apply migrations | `backend` | `python -m alembic upgrade head` | `Running upgrade  -> 0001_master_data` |
| See where you stand | `backend` | `python -m alembic current` / `python -m alembic history` | `0001_master_data (head)` |
| Look at the tables | any | `[MySQL]` `mysql -u rentapp -p -e "SHOW TABLES;" rentdb_dev` | 8 tables + `alembic_version` |
| Seed demo data | `<repo>` | `python scripts/seed_dev.py` | `Seed data inserted` (first run), `Seed data already present` (second run) |
| Backup dev database | `<repo>` | `python scripts/backup_dev.py` | `Backup written: backups\dev\rentdb_dev_YYYYMMDD_HHMMSS.sql (N bytes)` |
| Restore a backup | `<repo>` | `python scripts/restore_dev.py backups\dev\<file>.sql` | `Restored <file> into rentdb_dev` |
| Run all tests | `<repo>` | `python -m pytest -q` | all passed; schema tests included |

Nothing stays running in this phase. To "restart" the database work, open a new terminal, activate `.venv`, go to `backend/` and run `python -m alembic current` to confirm the state.

**Common errors and fixes**

| Error (last line or message) | Cause | Fix |
|---|---|---|
| `(1045, "Access denied for user 'rentapp'@'localhost'")` | Wrong password in `backend/.env`, or user not created | Check `backend/.env` (never print it); re-run the CREATE USER / GRANT lines if needed |
| `(1049, "Unknown database 'rentdb_dev'")` | Database not created or name typo | Run `SHOW DATABASES;` as root; create with the exact name |
| `cryptography is required for sha256_password or caching_sha2_password` | `cryptography` not installed in `.venv` | `pip install -r requirements.txt` (it contains the pinned cryptography) |
| `Can't locate revision identified by '0001_master_data'` | Alembic run from the wrong folder, or `script_location` wrong in `alembic.ini` | Run from `backend/`; check `script_location = app/migrations` |
| `Target database is not up to date` / autogenerate noise | Ran autogenerate when database is behind | `python -m alembic upgrade head`, then try again; always read the generated revision |
| `'mysqldump' is not recognized` or script exits 1 with "mysqldump not found" | MySQL bin folder not on PATH | Put the full folder path into `MYSQL_BIN_DIR` in `backend/.env` (e.g. `C:\Program Files\MySQL\MySQL Server 8.4\bin`), reopen terminal, retry |
| Test refuses with "must end with _test" | Test URL points at rentdb_dev | Fix the URL/settings; do not remove the guard |
| `IntegrityError ... Duplicate entry` in seed | Ran seed twice when script was not idempotent | The prompt requires idempotent seed; if it fails, report as a defect; otherwise second run should print already present |
| Restore script says database must end with _dev or _test | Typo in DB_NAME | Fix `backend/.env` (dev) — never point dev scripts at rentdb |

---

## H. Testing and verification checklist

**Functional**
- [ ] `SHOW TABLES;` in `rentdb_dev` lists the eight tables and `alembic_version`.
- [ ] `python -m alembic current` in `backend/` prints `0001_master_data (head)`.
- [ ] `python scripts/seed_dev.py` first run inserts, second run prints already present.
- [ ] `[MySQL]` `SELECT name, monthly_rent FROM agreements JOIN tenants ON tenants.id = agreements.tenant_id;` shows Sita 9000.00 and Hari 12000.00.
- [ ] `python scripts/backup_dev.py` writes a file under `backups/dev/`; `git status` does not show it.
- [ ] `python scripts/restore_dev.py <that file>` completes; seed then says already present.
- [ ] `python -m pytest -q` from `<repo>` passes every test, including the schema tests.

**Negative**
- [ ] Insert a second unit "Flat 2B" in the same property (via a test or SQL) → refused (duplicate key on `uq_units_property_label`).
- [ ] Insert an agreement with `due_day_bs = 31` → refused by the CHECK constraint.
- [ ] `python scripts/backup_dev.py` with `DB_NAME` temporarily set to a name not ending `_dev`/`_test` (in a shell variable, not saved to file) → script refuses. Restore the setting.
- [ ] Run `git check-ignore -v backend/.env backups` → both ignored; `git status` never lists them; `git log --all --oneline -- backend/.env` empty.

**Regression**
- [ ] `python -m pytest packages/rentcore/tests -q` still passes.
- [ ] `python scripts/check_env.py` still prints ALL GOOD.
- [ ] `git status` clean; Phase 4 commit present.

---

## I. Completion gate

- [ ] Section H ticks with outputs pasted (tables list, seed twice, backup, restore, tests, ignore checks).
- [ ] Handover has all 10 sections.
- [ ] Agent 1 compares `models.py` and `0001_master_data.py` with ARCHITECTURE.md §5.3: columns, nullability, named constraints, indexes present.
- [ ] No file outside prompt §4 changed; no Agent 1 document touched; `rentcore` untouched.
- [ ] Local commit exists; Agent 1 verdict DONE; PHASE_PROGRESS updated.
- [ ] You can answer the knowledge checkpoint and survived a downgrade/upgrade round trip on `rentdb_dev`.

**Knowledge checkpoint**

1. What is a foreign key, and what does `units.property_id → properties.id` prevent?
2. Why do money columns use `Numeric(12,2)` and Python `Decimal` instead of `Float`?
3. What does `alembic upgrade head` do, and where does Alembic remember what already ran?
4. Why must a migration that already ran never be edited?
5. What is the difference between `session.flush()` and `session.commit()`?
6. Why is the app's MySQL user `rentapp` better than `root`?
7. Why does the backup script not take the password on the command line?

Self-check answers:
1. A column that points to a row in another table; the database refuses a unit that belongs to no existing property (and refuses deleting a property that still has units).
2. Because decimal fractions are exact with Numeric/Decimal and inexact with Float; the ledger must be exact to the paisa.
3. It applies all pending revisions; Alembic keeps the list of applied revisions in the `alembic_version` table.
4. Other databases and teammates already ran it; changing it makes their history disagree with the database; add a new revision instead.
5. `flush()` sends pending SQL to the database inside the open transaction (so generated ids become available); `commit()` makes the transaction permanent; `rollback()` undoes everything in it.
6. Root can change anything on the whole server; rentapp can only touch the project databases, so a mistake or bug cannot damage other databases.
7. Command-line arguments are visible to other processes and often logged; a temporary credentials file keeps it out and the script deletes the file afterwards.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** the outputs listed in section H; the Alembic revision id; whether `mysqldump`/`mysql` worked directly from PATH or via `MYSQL_BIN_DIR` (note the path so Phase 17 can reuse it); the test count line.

**Files to preserve and pass forward:** `backend/` (config, db, migrations), `scripts/` (seed, backup, restore), `docs/DATABASE_SCHEMA.md`, `backend/.env` (never share or commit it), `backups/` folder (ignored), `requirements.txt`.

**What Phase 5 needs from you:** the eight tables present via migration, DB user working, `.env` filled, tests passing. Phase 5 adds FastAPI, user accounts and sessions on top of this schema.
