# API Documentation

The FastAPI backend is served by Uvicorn over HTTPS on `https://127.0.0.1:8443` in development.
All routes are under `/api/v1` and use JSON only.

## Start and stop (development)

From the repository root with `.venv` active:

```powershell
python scripts/run_backend.py
```

The port comes from `API_PORT` in `backend/.env` (default 8443). The server binds all
network addresses, so phones on the same Wi-Fi can reach that port. Add `--local` to
accept this PC only.
Keep the terminal open while you use the API. Press `Ctrl+C` to stop it.
The certificate is `backend/data/certs/cert.pem` (git-ignored; created on first run).
Interactive docs: <https://127.0.0.1:8443/docs> (Swagger UI) and
<https://127.0.0.1:8443/openapi.json>.

## Local-only rule

Every route checks the caller address. Loopback callers (`127.0.0.1`, `::1`, or
the TestClient host `testclient`) need no extra header. Any other caller needs
a valid device token in `X-Device-Token` (from `POST /api/v1/pairing/claim`);
an unknown token gets `401 DEVICE_TOKEN_REQUIRED` and a revoked one gets
`403 DEVICE_REVOKED`. The one exception is `POST /api/v1/pairing/claim`, which
a phone calls from the LAN with no device token yet. This check runs before the
route code, so a non-local call to `/health` or `/setup/owner` also gets
`401 DEVICE_TOKEN_REQUIRED`.
`POST /api/v1/setup/owner` and `POST /api/v1/pairing/sessions` have a second
local-only check inside the route (`403 SETUP_LOCAL_ONLY`, `403 PAIRING_LOCAL_ONLY`);
the router check above runs first.

## Error body

Every error, including 404, 422 and 500, has this shape:

```json
{"error": {"code": "CAPS_CODE", "params": {}, "message": "English fallback"}}
```

| Code | HTTP | When |
|---|---|---|
| `DEVICE_TOKEN_REQUIRED` | 401 | Caller is not local and has no device token. |
| `NOT_AUTHENTICATED` | 401 | No Bearer token, unknown token, or revoked session. |
| `SESSION_EXPIRED` | 401 | The session is older than 30 days. |
| `INVALID_CREDENTIALS` | 401 | Wrong username or wrong password (same response for both). |
| `SETUP_LOCAL_ONLY` | 403 | Inner guard of `/setup/owner` for a non-local address (the router gate normally answers first with `DEVICE_TOKEN_REQUIRED`). |
| `SETUP_ALREADY_DONE` | 403 | A user already exists; `/setup/owner` can run only once. |
| `PAIRING_LOCAL_ONLY` | 403 | `/pairing/sessions` called from a non-local address (the router gate normally answers first). |
| `NO_LAN_ADDRESS` | 409 | This PC has no Wi-Fi or LAN IPv4 address to show to the phone. |
| `PAIR_CODE_INVALID` | 400 | The pairing code does not exist. |
| `PAIR_CODE_USED` | 400 | The pairing code was already claimed. |
| `PAIR_CODE_EXPIRED` | 400 | The pairing code is older than 5 minutes. |
| `DEVICE_REVOKED` | 403 | The `X-Device-Token` is unknown or the device was revoked. |
| `DEVICE_NOT_FOUND` | 404 | No device with that id on revoke. |
| `PROPERTY_NOT_FOUND`, `UNIT_NOT_FOUND`, `TENANT_NOT_FOUND`, `AGREEMENT_NOT_FOUND` | 404 | Unknown id. |
| `PROPERTY_NAME_TAKEN`, `UNIT_LABEL_TAKEN` | 409 | Active property name, or unit label in the same property, already exists (case-insensitive). |
| `PROPERTY_HAS_ACTIVE_AGREEMENT`, `UNIT_HAS_ACTIVE_AGREEMENT`, `TENANT_HAS_ACTIVE_AGREEMENT` | 409 | Archive refused because an active agreement exists. |
| `UNIT_OCCUPIED` | 409 | Starting a second active agreement on a unit. |
| `PROPERTY_ARCHIVED`, `UNIT_ARCHIVED`, `TENANT_ARCHIVED` | 409 | The property/unit/tenant is archived and cannot be used or edited. |
| `ELECTRICITY_READING_REQUIRED`, `ELECTRICITY_NOT_ENABLED`, `INVALID_OPENING_BALANCE`, `END_BEFORE_START`, `END_IN_FUTURE` | 400 | Invalid input combinations (electricity reading, opening balance, end date). |
| `AGREEMENT_NOT_ACTIVE` | 409 | Editing or terminating a terminated agreement. |
| `BS_DATE_OUT_OF_RANGE` | 400 | A BS date or month is outside BS 2070–2100. |
| `READING_EXISTS` | 409 | A reading already exists for that agreement and BS month. |
| `NEW_READING_LOWER` | 400 | New reading is lower than the previous reading; `params.previous` holds the previous value. |
| `READING_MONTH_FUTURE` | 400 | Reading month is after the current BS month. |
| `READING_MONTH_BEFORE_START` | 400 | Reading month is before the agreement start month. |
| `READING_MONTH_AFTER_END` | 400 | Reading month is after the termination month. |
| `CORRECTION_BREAKS_CHAIN` | 400 | Correction makes a later reading negative; `params.month` names the month. |
| `RENT_CHANGE_EXISTS` | 409 | A rent change already exists for that effective BS month. |
| `RENT_CHANGE_CONFLICT` | 409 | A due at or after that month has a discount or payment; `params.month` names it. |
| `RENT_CHANGE_BEFORE_START` | 400 | Rent change is before the agreement start month. |
| `DISCOUNT_EXCEEDS_BALANCE` | 409 | Discount is larger than the due balance; `params.balance` holds the balance. |
| `DISCOUNT_ALREADY_VOIDED` | 409 | The discount is already void. |
| `DUE_NOT_FOUND`, `READING_NOT_FOUND`, `DISCOUNT_NOT_FOUND` | 404 | Unknown id. |
| `ELECTRICITY_START_READING_MISSING` | 400 | The agreement has no starting reading to compare with. |
| `ELECTRICITY_HAS_READINGS` | 409 | Electricity cannot be turned off or have its starting reading changed after a reading exists. |
| `USER_DISABLED` | 403 | Password is correct but the user is disabled. |
| `USER_NOT_FOUND` | 404 | No user with that id. |
| `WEAK_PASSWORD` | 400 | Password shorter than 8 characters. |
| `WRONG_PASSWORD` | 400 | `old_password` is wrong on change-password. |
| `CANNOT_DISABLE_SELF` | 400 | You tried to disable your own account. |
| `USERNAME_TAKEN` | 409 | Username already exists. |
| `UNKNOWN_SETTING` | 400 | `PUT /settings` has a key that is not in the whitelist; `params.key` names it. |
| `INVALID_SETTING_VALUE` | 400 | A settings value has the wrong type or range; `params` has `key` and `reason`. |
| `RULE_VIOLATION` code | per `ERROR_STATUS` | A `rentcore` rule failed. Known codes map to their status (for example `new_reading_lower` → `NEW_READING_LOWER` 400). Unknown codes become 500 `INTERNAL_ERROR`. |
| `VALIDATION_ERROR` | 422 | Bad request body; `params.fields` lists the field names. |
| `RATE_LIMITED` | 429 | 5 failed logins in 60 s, or 5 failed pairing claims in 15 min; `params.retry_after_seconds` says when to retry. |
| `INTERNAL_ERROR` | 500 | Unexpected server error; details are not sent to the client. |
| `HTTP_ERROR` | 404/405 | Unknown path or method. |

## Security rules

- Passwords: minimum 8 characters. Stored as
  `scrypt$16384$8$1$<salt_hex 16 bytes>$<hash_hex 32 bytes>`.
- Sessions: token is `secrets.token_urlsafe(32)`, sent to the client once in the
  login response. The database stores only its sha256 hex hash in
  `user_sessions.token_hash`. Sessions last 30 days.
- Send the token on each protected call: `Authorization: Bearer <token>`.
- Throttle: 5 failed logins in 60 seconds per (lowercased username, caller
  address). The 6th attempt gets `429 RATE_LIMITED`. A successful login clears
  the counter. Pairing claims: 5 failed claims in 15 minutes per caller address,
  cleared by a successful claim.
- Device tokens: `POST /api/v1/pairing/sessions` (desktop, local only) makes a
  6-digit code that lasts 5 minutes and can be used once, plus the LAN host,
  port and certificate fingerprint. The phone checks the certificate fingerprint,
  then sends code and `device_name` to `POST /api/v1/pairing/claim` and gets a
  device token. The database stores only the token's sha256 hash in
  `devices.token_hash`. Later non-local calls send `X-Device-Token`.
- Never put a token, password or hash in logs or documentation.

## Endpoints

| Method | Path | Auth | Body | Success |
|---|---|---|---|---|
| GET | `/api/v1/health` | No | — | 200 `{status, api_version, schema_version, setup_required, time}` |
| POST | `/api/v1/setup/owner` | No (local only) | `{username, display_name, password}` | 201 `{user}` |
| POST | `/api/v1/auth/login` | No | `{username, password}` | 200 `{token, expires_at, user}` |
| POST | `/api/v1/auth/logout` | Bearer | — | 204 |
| GET | `/api/v1/auth/me` | Bearer | — | 200 `{user, expires_at}` |
| POST | `/api/v1/auth/change-password` | Bearer | `{old_password, new_password}` | 204 |
| GET | `/api/v1/users` | Bearer | — | 200 `{items: [user], total}` |
| POST | `/api/v1/users` | Bearer | `{username, display_name, password}` | 201 `{user}` |
| PATCH | `/api/v1/users/{user_id}` | Bearer | `{display_name?, is_active?}` | 200 `{user}` |
| POST | `/api/v1/users/{user_id}/reset-password` | Bearer | `{new_password}` | 204 |
| GET | `/api/v1/settings` | Bearer | — | 200 `{settings: {...}}` |
| PUT | `/api/v1/settings` | Bearer | any subset of the settings keys | 200 `{settings: {...}}` |
| POST | `/api/v1/pairing/sessions` | Bearer (local only) | — | 201 `{id, code, host, port, fingerprint, expires_at}` |
| POST | `/api/v1/pairing/claim` | No (LAN allowed) | `{code, device_name}` | 201 `{device_id, device_token}` |
| GET | `/api/v1/devices` | Bearer | — | 200 `{items: [device], total}` |
| POST | `/api/v1/devices/{device_id}/revoke` | Bearer | — | 204 |
| GET | `/api/v1/properties?include_archived=` | Bearer | — | 200 `{items: [property], total}` |
| POST | `/api/v1/properties` | Bearer | `{name, address?, notes?}` | 201 property |
| PATCH | `/api/v1/properties/{id}` | Bearer | `{name?, address?, notes?}` | 200 property |
| POST | `/api/v1/properties/{id}/archive` | Bearer | — | 200 archived property |
| GET | `/api/v1/properties/{id}/units?include_archived=` | Bearer | — | 200 `{items: [unit], total}` |
| POST | `/api/v1/properties/{id}/units` | Bearer | `{label, unit_type: flat\|house\|shop, floor?, notes?}` | 201 unit |
| GET | `/api/v1/units?status=&property_id=&include_archived=` | Bearer | — | 200 `{items: [unit], total}` |
| PATCH | `/api/v1/units/{id}` | Bearer | `{label?, unit_type?, floor?, notes?}` | 200 unit |
| POST | `/api/v1/units/{id}/archive` | Bearer | — | 200 archived unit |
| GET | `/api/v1/tenants?status=active\|former\|all&q=` | Bearer | — | 200 `{items: [tenant row], total}` |
| POST | `/api/v1/tenants` | Bearer | profile fields, `full_name` required | 201 tenant detail |
| GET | `/api/v1/tenants/{id}` | Bearer | — | 200 tenant detail |
| PATCH | `/api/v1/tenants/{id}` | Bearer | profile fields | 200 tenant detail |
| POST | `/api/v1/tenants/{id}/archive` | Bearer | — | 200 tenant detail (`is_former: true`) |
| GET | `/api/v1/agreements?status=active\|terminated\|all&tenant_id=&unit_id=` | Bearer | — | 200 `{items: [agreement row], total}` |
| POST | `/api/v1/agreements` | Bearer | start agreement body | 201 agreement detail |
| GET | `/api/v1/agreements/{id}` | Bearer | — | 200 agreement detail |
| PATCH | `/api/v1/agreements/{id}` | Bearer | `{due_day_bs?, deposit_amount?, water_enabled?, water_amount?, waste_enabled?, waste_amount?, electricity_enabled?, electricity_start_reading?}` | 200 agreement detail |
| POST | `/api/v1/agreements/{id}/terminate` | Bearer | `{end_date_ad, reason?}` | 200 agreement detail |
| GET | `/api/v1/calendar/today` | Bearer | — | 200 `{ad, bs: {year, month, day}, month_label_en, month_label_ne}` |
| GET | `/api/v1/dues?bs_year=&bs_month=&status=&property_id=&q=` | Bearer | — | 200 `{items, total, totals}` |
| GET | `/api/v1/dues/outstanding?as_of=` | Bearer | — | 200 `{items, total, totals}` |
| GET | `/api/v1/rent-dues/{id}` | Bearer | — | 200 due detail with discounts, reading and allocations |
| GET | `/api/v1/agreements/{id}/ledger` | Bearer | — | 200 `{agreement_id, opening_credit_remaining, current_rent, totals, items}` |
| GET | `/api/v1/agreements/{id}/readings` | Bearer | — | 200 `{items, total}` |
| POST | `/api/v1/agreements/{id}/rent-changes` | Bearer | `{effective_bs_year, effective_bs_month, new_rent, reason?}` | 201 rent change |
| POST | `/api/v1/meter-readings` | Bearer | `{agreement_id, bs_year, bs_month, new_reading}` | 201 `{reading, due}` |
| PATCH | `/api/v1/meter-readings/{id}` | Bearer | `{new_reading, reason}` | 200 `{reading, due, affected_months}` |
| POST | `/api/v1/rent-dues/{id}/discounts` | Bearer | `{amount, reason}` | 201 due detail |
| POST | `/api/v1/discounts/{id}/void` | Bearer | `{reason}` | 200 due detail |
| GET | `/api/v1/legacy-ledger?status=&page=&q=` | Bearer | — | 200 `{items, total, summary, pages}` with raw and verified values |
| PATCH | `/api/v1/legacy-ledger/{id}` | Bearer | `{verified_date_bs?, verified_rent?, verified_unit_reading?, verified_batti?, verified_fohor?}` | 200 row with `confirmed` |
| POST | `/api/v1/payments` | Bearer | `{agreement_id, payment_date_ad, allocations: [{rent_due_id, amount}], note?}` | 201 payment detail with receipt number |
| GET | `/api/v1/payments?include_void=&q=` | Bearer | — | 200 `{items, total, limited}` |
| GET | `/api/v1/payments/{id}` | Bearer | — | 200 payment detail with allocations and void info |
| POST | `/api/v1/payments/{id}/void` | Bearer | `{reason}` | 200 payment detail |

Public user fields: `id`, `username`, `display_name`, `is_active`, `created_at`.
Hashes are never returned.

Notes:

- `username` must match `^[a-z0-9_]{3,30}$`. Login lowercases the username.
- `GET /api/v1/health` returns `schema_version` from `alembic_version` (currently
  `0007_receipt_counters`) and `setup_required`, which is `true` while the `users`
  table is empty. The desktop app uses it to choose the setup or login screen.
- `POST /api/v1/setup/owner` works only when the `users` table is empty.
- `POST /api/v1/auth/logout` revokes only the current session.
- `POST /api/v1/auth/change-password` revokes all other sessions of the user and
  keeps the current session.
- `POST /api/v1/users` checks the password minimum (400 `WEAK_PASSWORD`).
- `PATCH /api/v1/users/{user_id}` with `is_active: false` revokes all sessions of
  that user. You cannot disable yourself.
- `POST /api/v1/users/{user_id}/reset-password` revokes all sessions of that user.
- `GET /api/v1/users` lists users in username order (oldest to newest, A to Z).
- `POST /api/v1/pairing/sessions` returns the LAN IPv4 address, the port from the
  request, and the app certificate SHA-256 fingerprint in lowercase hex.
- `POST /api/v1/pairing/claim` needs no login. A used, expired or unknown code
  returns `400`; a wrong code counts toward the pairing throttle.
- `GET /api/v1/devices` lists newest pairing first. Public fields: `id`, `name`,
  `paired_at`, `last_sync_at`, `is_revoked`.
- `POST /api/v1/devices/{device_id}/revoke` marks the device revoked. A revoked
  device token gets `403 DEVICE_REVOKED`. Revoking twice still returns `204`.
- Request bodies for properties, units, tenants and agreements reject unknown
  fields (`422 VALIDATION_ERROR`). On agreement `PATCH`, `monthly_rent`, `status`,
  `tenant_id`, `unit_id` and `created_by` are refused this way.
- Money fields (rent, deposit, amounts, opening credit) are JSON strings with two
  decimals, for example `"9000.00"`. Dates are ISO AD dates, for example
  `"2025-04-14"`.
- Unit items include `status` (`occupied` or `vacant`), `tenant_id`, `tenant_name`,
  `agreement_id` and `property_name`; occupancy is derived from active agreements.
- Starting an agreement locks the unit row (`SELECT ... FOR UPDATE`). It refuses an
  archived unit/tenant, an occupied unit, a tenant with an active agreement,
  electricity enabled without a starting reading, a reading while electricity is
  off, and inconsistent opening direction/amount. Opening `credit` sets
  `opening_credit_remaining` equal to the amount; `owes` sets it to `0.00`.
- Terminate: end date must be on or after the start date and not after today.
  Terminating does not mark the tenant as former; archiving a tenant is a separate
  action and is refused while the tenant has an active agreement.
- Properties, units and tenants archive idempotently (`200` when already archived).
  Archiving a property archives all its units in the same transaction.
- Phase 10 adds monthly dues, a derived ledger and the BS calendar facade. All BS
  conversion goes through `packages/rentcore/rentcore/bs_calendar.py`. Supported
  range is BS 2070–2100; outside that range returns `400 BS_DATE_OUT_OF_RANGE`.
  Nothing else in the code imports the calendar library.
- `ensure_dues()` runs inside agreement start and terminate, and lazily on dues,
  ledger, due-detail, outstanding and reading calls. It creates only missing due
  rows and is safe to run again. The unique key `(agreement_id, bs_year, bs_month)`
  is the final guard.
- A due balance and status are never stored. The server derives them from rent,
  electricity, water, waste, opening adjustment, non-void discounts and payments.
  Status values: `paid_with_discount`, `paid`, `overdue`, `partly_paid`, `unpaid`.
- Month labels in payloads are data from the BS calendar: `"Mangsir 2082"` (English)
  and `"मंसिर 2082"` (Nepali).
- Reading entry stores the electricity rate at save time. Later rate changes do not
  change old readings. A correction recalculates later readings in the chain with
  each reading's own stored rate, or returns `400 CORRECTION_BREAKS_CHAIN`.
- Discounts require a reason. They cannot exceed the balance and are never edited;
  a wrong discount is voided with a reason.
- Request bodies for Phase 10 routes reject unknown fields (`422 VALIDATION_ERROR`).
- In tests and demos, `RENTAPP_FAKE_TODAY=YYYY-MM-DD` fixes "today" for overdue and
  due-generation checks. Do not set it in normal use.

## Settings

`GET /api/v1/settings` returns all keys, stored values over defaults.
`PUT /api/v1/settings` accepts a JSON object with any subset of known keys. An
empty object `{}` changes nothing. Unknown keys return `400 UNKNOWN_SETTING`.
Bad types or ranges return `400 INVALID_SETTING_VALUE`. The whole body is
checked before anything is saved. Values are stored as JSON text in
`app_settings` with `updated_at` and `updated_by` (the current user id). The
response always returns the full settings object. A corrupt stored value falls
back to its default and logs a warning.

| Key | Default | Rule |
|---|---|---|
| `default_due_day_bs` | `5` | whole number 1 to 30 |
| `remind_days` | `7` | whole number 0 to 60 |
| `electricity_rate_per_unit` | `"15"` | numeric string, greater than 0 and at most 1000 |
| `landlord_name` | `""` | text up to 120 characters |
| `landlord_address` | `""` | text up to 300 characters |
| `landlord_phone` | `""` | text up to 30 characters |
| `backup_folder` | `""` | text up to 300 characters |
| `backup_hour` | `2` | whole number 0 to 23 |
| `allow_lan` | `false` | true or false |

Example body: `{"default_due_day_bs": 6, "electricity_rate_per_unit": "16.5"}`.
No secrets belong in settings.

## Try it with Swagger UI

1. Start the API as above and open <https://127.0.0.1:8443/docs>.
2. Open `POST /api/v1/setup/owner`, click **Try it out**, use username `ram`,
   display name `Ram Owner`, a password of 8 or more characters, then
   **Execute**. Expect `201`. A second call returns `403 SETUP_ALREADY_DONE`.
3. Open `POST /api/v1/auth/login`, log in with the same username and password,
   and copy `token` from the response.
4. Click **Authorize** (top right), paste the token, then **Authorize** and
   **Close**.
5. Open `GET /api/v1/auth/me`, click **Execute**. Expect `200` with the user.
6. Open `GET /api/v1/health`, click **Execute**. Expect `200` and
   `schema_version: 0007_receipt_counters`.

## Try it with PowerShell

```powershell
$base = "https://127.0.0.1:8443/api/v1"
Invoke-RestMethod "$base/health"

# First run only:
$owner = @{ username = "ram"; display_name = "Ram Owner"; password = "<your password>" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$base/setup/owner" -ContentType "application/json" -Body $owner

$login = @{ username = "ram"; password = "<your password>" } | ConvertTo-Json
$session = Invoke-RestMethod -Method Post -Uri "$base/auth/login" -ContentType "application/json" -Body $login

$headers = @{ Authorization = "Bearer $($session.token)" }
Invoke-RestMethod "$base/auth/me" -Headers $headers
Invoke-RestMethod "$base/users" -Headers $headers
```

If an error occurs in PowerShell, wrap the call in `try { ... } catch { $_.ErrorDetails.Message }`
to see the JSON error body.
