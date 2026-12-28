# Phase 14 — Offline Phone Use and Sync

Requirements: **SYNC-01…08**, **CHG-03** (phone), **CHG-09**, **GEN-05** and **GEN-06** (phone), **NOTIF-01**, **NOTIF-02** (phone home), **PAY-01**, **PAY-02** (phone path), **USR-03**, **D-04**, **D-05**, **D-18**, **D-34**, spike **S7**.
Phone screens are bilingual (Phase 12 catalogue) and use the BS/AD helpers (Phase 13). Desktop UI is bilingual from Phase 12; nothing new on the desktop changes its language handling.
No new package, one migration (`0005_review_items`). This is the largest phase of the project.
Estimated time: 16–22 hours.

---

## A. Phase overview

**What is built:** the phone works without the PC. It keeps its own copy of the needed data (SQLite), lets the user record payments and meter readings offline, and syncs with the PC when home Wi-Fi is reachable. Things the server cannot accept become "Needs review" on the desktop, never lost records.

Backend (FastAPI + services + SQLAlchemy, tested):
- **Migration `0005_review_items`** — new table `review_items` exactly per ARCHITECTURE.md §5.3 (id, op_type `payment`/`meter_reading`, client_uuid unique, device_id, agreement_id, payload_json, reason_code, recorded_at_phone, received_at, status `open`/`recorded`/`dismissed`, resolved_by, resolved_at; indexes on status and device_id). `payments.client_uuid` and `meter_readings.client_uuid` already exist (nullable, unique).
- **`POST /sync`** (paired device or loopback + valid session) — body `{"queue": [item, ...]}` (items in the order the phone saved them; may be empty). One call returns `{results, review, snapshot, server_time, server_today_ad, server_today_bs, device}`.
  - **Push:** each queue item is processed **in order, in its own transaction** (one item fails → the next item still runs; the snapshot still returns):
    - `op_type: "payment"` — `client_uuid` already on `payments` → outcome `duplicate` with the existing `payment_id` and `receipt_no`. Else validate with the existing payment rules inside the transaction: agreement exists (active or terminated — old dues stay payable), allocations non-empty, no repeated due, each due belongs to the agreement, each `0 < amount ≤ balance(due)` at that moment (dues locked in id order). Recording user = `recorded_by_user_id` in the item when that user is active, else review `USER_DISABLED`. Valid → insert payment (`client_uuid`, `recorded_offline = true`, `created_by_device_id` = device, `received_by` = the recording user), allocations, receipt number (existing counter rule, BS year of `payment_date_ad`), and **create any missing dues first with the existing `ensure_dues()`** so a phone that was offline across a month boundary can still pay the new month. Reply outcome `accepted` with `payment_id`, `receipt_no`, `total_amount`.
      - Invalid → **no payment row**; insert `review_items` row (`op_type "payment"`, client_uuid, device, agreement_id, full payload JSON, reason_code, recorded_at_phone from item, received_at now, status open). Reason codes: `AGREEMENT_NOT_FOUND`, `INVALID_ALLOCATION` (allocation due not in the agreement or due unknown), `DUE_ALREADY_PAID` (balance 0), `ALLOCATION_EXCEEDS_BALANCE` (amount > balance > 0), `PAYMENT_DATE_IN_FUTURE`, `USER_DISABLED`. Reply outcome `review` with `reason_code` and `params` (e.g. month, balance).
    - `op_type: "meter_reading"` — `client_uuid` already on `meter_readings` → outcome `duplicate` with the existing `reading_id`, `units_used`, `amount`. Else validate: agreement exists and `electricity_enabled` (`AGREEMENT_NOT_FOUND` / `AGREEMENT_HAS_NO_ELECTRICITY`), user active (`USER_DISABLED`), month not in the future (`READING_MONTH_IN_FUTURE`), not before start month (`READING_MONTH_BEFORE_START`), not after a terminated agreement's end month (`READING_MONTH_AFTER_END`), no reading for that month yet (`READING_ALREADY_ENTERED`), `new_reading ≥ previous` where previous is the **server's** latest earlier reading or the agreement's starting reading (`READING_BELOW_PREVIOUS`). Valid → recompute with the server's previous reading and the **current Settings rate** (same as Phase 10 `enter_reading`), insert `meter_readings` (`client_uuid`, `recorded_offline = true`, `entered_by` = recording user, `created_by_device_id` = device), update that month's due, reply `accepted` with `reading_id`, `units_used`, `rate_per_unit`, `amount` (final values — the phone replaces its estimate).
      - Invalid → `review_items` row with the reason code above, status open; outcome `review`.
    - Unknown `op_type` or malformed item → outcome `review` with `INVALID_OPERATION` and a review row storing the raw item (agreement_id null allowed).
  - **Snapshot pull** (built after the queue is processed, in the same request): the scoped snapshot from ARCHITECTURE §9.2, as of server time:
    `properties`, `units` (active), `tenants` (all not-former plus former tenants of agreements that still have dues or recent payments), `agreements` (active + terminated agreements with unpaid dues or payments in the snapshot; with charge fields, starting reading, opening_credit_remaining), `rent_changes` (for those agreements), `readings` (current and previous BS month plus the latest earlier reading for each electricity agreement; with `client_uuid`), `dues` (every due with `balance > 0`, plus dues of the current and previous BS month; with month labels, breakdown, `opening_applied`, `billed`, `discounts_total`, `paid_total`, `balance`, `status`, `overdue_days`, `reading_pending`, `electricity_enabled`, `meter_reading_id`, `is_due_soon`), `payments` (all payments of those agreements inside the last 3 BS months **including voided ones marked `is_void`** — D-34 — plus every payment created from a review item for those agreements; with `client_uuid`), `payment_allocations` (for those payments), `settings_view` (language, calendar, remind_days, electricity_rate_per_unit, landlord name/address/phone), `server_time` (UTC ISO), `server_today_ad`, `server_today_bs` (with labels). All money as 2-decimal strings; dates ISO AD plus the Phase 13 display objects where the desktop uses them (not required inside the snapshot — keep the snapshot compact, state the shape in the handover).
  - **Review echo:** `review.open` = this device's open items (`client_uuid`, `op_type`, `reason_code`, `params`, `received_at`); `review.resolved` = this device's items resolved since the phone's last sync (status `recorded` or `dismissed`, `client_uuid`, `payment_id`/`receipt_no` or `reading_id`, `resolved_at`, `note` for dismissed). Simple implementation: return all `resolved` items of this device last updated... use `resolved_at >= last successful sync time` — the phone sends `last_sync_at` in the body (nullable); `resolved` = this device's non-open items with `resolved_at > last_sync_at` (all non-open when null).
  - **Device sync time:** update `devices.last_sync_at = now (UTC)` when the snapshot was delivered (at the end, one commit). Devices list in Settings shows it.
  - **Clock (S7):** the snapshot's `server_today_ad` / overdue_days are authoritative; the phone uses them until the next sync. Test a boundary (phone local date one day ahead/behind — the displayed overdue days follow the server).
  - Concurrency/idempotency: retrying the same queue (same client_uuid values) creates nothing new (payments/readings already exist → `duplicate`); a review item already open for the same client_uuid is not duplicated (unique client_uuid on review_items → return the existing row as outcome `review` with the same reason).
- **Desktop review resolution:**
  - `GET /api/v1/review-items?status=open|all` → `{items: [{id, op_type, client_uuid, device_id, device_name, recorded_by_user_id, recorded_by_name, agreement_id, tenant_name, payload (decoded JSON), reason_code, reason_params, recorded_at_phone, received_at, status, resolved_by_name, resolved_at, resolve_note}], total, open_count}` ordered newest first.
  - `POST /api/v1/review-items/{id}/dismiss {note (0..300)}` → 200 item; 404 REVIEW_ITEM_NOT_FOUND; 409 REVIEW_ITEM_ALREADY_RESOLVED.
  - **Record it** reuses the normal forms: `POST /api/v1/payments` and `POST /api/v1/meter-readings` accept two extra optional fields: `client_uuid` (string UUID) and `review_item_id` (int). When `review_item_id` is given: the item must exist, be `open`, `op_type` must match the endpoint (`REVIEW_ITEM_TYPE_MISMATCH` 409 or 422), and `client_uuid` must equal the item's `client_uuid` (422 otherwise). On success the created row gets that `client_uuid`, `recorded_offline = true`, `created_by_device_id = item.device_id`; the item becomes `recorded` with `resolved_by` = the desktop user, `resolved_at` = now. If the form's amount differs from what the phone queued, that is allowed (the desktop user decides); note the difference in the handover. `POST /payments`/`POST /meter-readings` without `review_item_id` behave exactly as before; a plain request that brings a `client_uuid` that already exists behaves idempotently (duplicate → 200/201 with the existing receipt? choose: `POST /payments` with an existing `client_uuid` returns 409 `DUPLICATE_CLIENT_UUID` with the existing payment id and receipt number in `params` — only `/sync` returns duplicates softly; state the choice). Codes: `REVIEW_ITEM_NOT_FOUND` 404, `REVIEW_ITEM_ALREADY_RESOLVED` 409.

Desktop (Flet):
- **Needs review page** (new nav entry "Needs review" with a count badge of open items; also linked from the Dashboard later): table of open items — Type (Payment / Reading), Device, User, Phone time, Summary (payment: total + "for Mangsir 2082" etc.; reading: "Mangsir 2082 · new 1,250"), Reason (catalogue text by `reason_code` with params, e.g. "That month is already fully paid (balance रु. 0)" / "A reading already exists for this month"), Received. Row actions: **Record it** and **Dismiss**; a filter "Show all" toggles open/resolved history (resolved rows marked Recorded / Dismissed with who and when).
  - **Record it — payment:** opens the Phase 11 record-payment form prefilled: tenant/agreement from the item, payment date = the phone's `payment_date_ad`, allocations from the payload (rent_due_id + amount) for the dues that exist and still have a balance; if a queued due is now fully paid the form shows it with balance 0 and lets the user change the amounts or add another month (this is how "second phone paid the same month" is fixed: record as advance on another month). Save sends `review_item_id` + `client_uuid` with the normal payment request. On success: message with receipt number, item disappears from the open list.
  - **Record it — reading:** opens the Phase 10 reading-entry dialog prefilled with agreement, phone month, new reading; the server's current previous reading is shown; if the server refuses (`NEW_READING_LOWER`, `READING_EXISTS`), the normal error is shown and the user can correct the value or dismiss the item. Save sends `review_item_id` + `client_uuid`.
  - **Dismiss:** small dialog with a note field (optional) → POST dismiss → item leaves the open list; show history under "Show all".
- **Devices page:** last sync column now shows the real `last_sync_at` (dates via the calendar display helper) and an open review count per device or a link to Needs review.
- Shell: add "Needs review" between Payments and Reports; badge = open count refreshed when the page is opened and after recording/dismissing (no background polling needed; a manual refresh button is fine).

Phone (apps/mobile) — the real screens, offline first:
- **Local database** (`local_db.py`, extend the Phase 7 skeleton; tables exactly per ARCHITECTURE §10):
  - snapshot tables: `snap_properties`, `snap_units`, `snap_tenants`, `snap_agreements`, `snap_rent_changes`, `snap_readings`, `snap_dues`, `snap_payments`, `snap_payment_allocations` (store the snapshot fields as columns needed by the screens; JSON columns are acceptable for rarely used details — state the schema);
  - `pending_operations` (client_uuid PK, op_type, agreement_id, payload_json, recorded_by_user_id, created_at_phone, state `pending`/`review`/`dismissed`, reason_code, reason_params_json);
  - `snap_meta` (server_url, cert_fingerprint, language, calendar, last_sync_at, last_sync_error, server_today_ad, server_today_bs_json, snapshot_version/server_time, user_display_name, user_id);
  - `session_state` as in Phase 7/8 (keep tokens in SecureStorage, not in SQLite).
- **Sync engine** (`src/sync.py`): `sync_now(page)`:
  1. If offline/unreachable (timeout 3 s): set `last_sync_error` = network error key, keep everything, return; the UI shows "Cannot reach the PC — working offline" without blocking.
  2. Build the queue from `pending_operations` where state = `pending`, ordered by `created_at_phone`, rowid (save order; ties keep insertion order); each item's payload = {op_type, client_uuid, agreement_id, ... fields, recorded_by_user_id, recorded_at}.
  3. POST `/sync` with `Authorization: Bearer` session + `X-Device-Token` (existing stdlib pinned client) and body `{queue, last_sync_at}`.
  4. Handle results: `accepted` → mark/remove the local pending item, remember the final receipt no/reading amount for a short message; `duplicate` → remove local item, store the returned receipt no/reading; `review` → set state `review`, store reason_code/params; `review.resolved` entries → `recorded`: remove the item (the payment/reading now arrives via snapshot), `dismissed`: remove from the queue and remember to show "Dismissed on the PC" once (or mark state dismissed and hide it after showing; state your choice).
  5. **Replace snapshot tables in ONE SQLite transaction** (delete + insert all snapshot rows from the response, update `snap_meta`); a crash before commit leaves the old snapshot intact.
  6. 401 `DEVICE_REVOKED` → clear tokens, go to pair view, message; 401 `SESSION_EXPIRED`/`NOT_AUTHENTICATED` → go to phone login (queue stays; after login sync sends the same queue with the new session, items still carry `recorded_by_user_id`); other errors → show the mapped message, keep the queue.
  - Auto-sync: when the Home screen opens/comes to the foreground and when the app resumes (use the Flet page lifecycle available in Flet 1.2; if foreground resume is not reliably available, sync on Home build + a short timer while the app is open; state what you used), with the 3 s timeout, off the UI thread (`page.run_thread`/`run_task`), then re-render. Plus the **Sync now** button on Home, the queue screen and Settings. Never run two syncs at once (a simple in-memory lock).
- **Screens** (follow PHONE_MOCKUPS.md for layout, wording keys from the Phase 12 catalogue, colours per its layout rules):
  - **Home:** top bar with app name, user display name, last sync time (from `snap_meta`; "Never" if none); cards: total outstanding (Σ snapshot dues balance — or the snapshot's own totals if you add them), collected this month (Σ non-void snapshot payments with payment date in the current BS month from `server_today_bs`), readings pending (count of snapshot dues in the current BS month with `reading_pending`); "Due soon (within N days)" list — snapshot dues with `is_due_soon` true (or computed as status unpaid and due within remind_days — prefer the server field), each row tenant · unit · month label · balance; "Overdue" list — snapshot dues with status overdue, each row with "X days overdue" wording via the catalogue and balance; pending badge "Pending sync: N" + "Needs review: M" when above zero (tap → queue screen); [Sync now]; offline banner when the last sync failed with a network error; bottom navigation: Home · Dues · Settings. Tapping a due row opens the tenant dues screen.
  - **Dues search list** (bottom nav "Dues"): search box over snapshot tenants (name/phone, SQLite LIKE), list rows tenant · unit · property, tapping opens **Tenant dues**.
  - **Tenant dues:** tenant name, unit, phone; agreement facts (rent, due day, charges); month cards ordered current month first then earlier unpaid then paid months of the snapshot, each: month label (language), status word (catalogue `status.*` colours), breakdown lines (rent, electricity "50 × 15" or "Reading pending", water, waste, opening if non-zero, discounts if any, total bill, paid, balance); buttons on cards with balance > 0: [Record payment]; on cards with `reading_pending` (and month not before start): [Enter reading]; pending local payments for that agreement listed under the card as "Pending sync" rows (amount + date) and **local preview** of the balance = snapshot balance − sum of local pending allocations on that due (min 0; label the preview as including pending); a pending local reading shows the estimated electricity on the card marked "Final after sync".
  - **Record payment:** opened from a due card (prefilled with that agreement + due) or from a due's card list: month cards for this agreement's snapshot dues with balance > 0 (current first, then older unpaid; exclude dues with a local pending payment covering the full balance — or show them with the remaining preview balance); each card: bill, already paid, balance (preview), amount field (numeric, default = balance), "Full" button; "+ Add another month"; payment date via a BS/AD date field using `rentcore.bs_calendar` + the `calendar` setting (default today's BS date from `server_today_bs`); method Cash (fixed); note optional; live total; validation: amount > 0 and ≤ preview balance, at least one month, date not in the future vs `server_today_ad` (the server still decides at sync); [Save payment] → create a local payment item: `client_uuid` = uuid4, `op_type = payment`, agreement_id, `payment_date_ad` (converted from the picked date), allocations [{rent_due_id, amount}], note, recorded_by_user_id, recorded_at (UTC ISO), state pending, stored in `pending_operations` in ONE transaction → back to tenant dues with "Pending sync" and the preview balance; then trigger sync (online → gets a receipt number at once; offline → stays pending). Show "Receipt number comes after sync"; a pending slip screen/dialog on the queue item shows the short client_uuid, agreement, allocations, amount, date, "Pending sync".
  - **Enter reading:** from a due card with reading pending: agreement + month shown, previous reading = snapshot's previous for that month (latest snapshot reading before the month or the agreement's starting reading; show "fixed"), new reading field (numeric), live units = new − previous, rate from `settings_view.electricity_rate_per_unit`, estimated amount = units × rate (rentcore.rules.electricity_amount; round with to_money), marked "Final after sync"; warning line when new < previous ("New reading cannot be lower than the previous reading") or a local reading already exists for the month (hide the button in that case); [Save] → `client_uuid` = uuid4, `op_type = meter_reading`, agreement_id, bs_year, bs_month, new_reading, recorded_by_user_id, recorded_at, state pending → back to tenant dues with the estimated electricity marked "Final after sync"; then trigger sync.
  - **Queue screen** (from the pending badge): pending items (type, tenant/unit, month/amount or reading, time saved) and needs-review items (reason from the catalogue by `reason_code` with params, "Waiting for the PC"); tapping a pending payment shows the pending slip; no delete of a pending item while offline? Allow "Remove" for a pending (not yet sent) item with confirmation — the user may have made a mistake before syncing; a review item cannot be removed from the phone (the PC decides) — state this rule.
  - **Settings:** language switch (Phase 12), calendar switch (Phase 13; re-renders dates and the date field), Sync now, last sync time and last error, pending/review counts, device checks link (Phase 7 diagnostics), server address, log out, unpair this phone (Phase 8 behaviour). Remember: tokens in SecureStorage; nothing secret in SQLite.
  - Errors: `DEVICE_REVOKED` global handler; `SESSION_EXPIRED` → login then sync; network messages from the catalogue; never show a raw exception or a stack trace.
- **Phone tests** (`apps/mobile/tests/`): pure/DB tests with a temporary SQLite file: snapshot replace is one transaction (old data intact if a failure is simulated mid-way); queue ordering by save order; local preview balance = snapshot balance − pending allocations (not below 0); building a payment queue item gives a UUID and the right payload; reading estimate = units × rate at the stored rate; merge of sync results (accepted/duplicate/review/resolved) produces the expected `pending_operations` state and removes accepted items; a repeated result (duplicate) never doubles a local item; second sync with empty queue sends no items; building the payload list only includes state `pending` in save order. Plus the existing pure tests still pass.

**Why this phase is necessary:** rent is often collected at the tenant's door or on the stairs with no signal. The phone must show the bill and record cash and a meter reading without the PC, and bring them home safely. The design (read-only snapshot + one queue + `client_uuid` + review items) means a lost connection, a double tap or two phones offline can never lose or duplicate money.

**After this phase you can:** open the phone in airplane mode and see dues, breakdowns and last readings; record a payment and a reading offline (they show "Pending sync"); tap "Sync now" on home Wi-Fi and see receipt numbers appear; watch a conflicting item land in "Needs review" on the desktop and fix it with one click; and see each phone's last sync and open review count on the desktop.

---

## B. Learning objectives

### 1. Offline-first: a read-only mirror plus one queue

- **Meaning:** the phone keeps a **snapshot** of what it needs to read (tenants, agreements, dues with server-computed balances and status, recent payments, readings, settings) and **one queue** for what it writes (payments, readings). The snapshot is replaced completely in one SQLite transaction on every sync — it is self-healing: whatever the phone missed, the next sync fixes. The queue is append-only until the server answers.
- **Where used:** `apps/mobile/src/sync.py`, `local_db.py`, screens reading `snap_*` tables and writing `pending_operations`.
- **Compare:** an offline-first mobile app with a local cache (like a Vue app using IndexedDB) plus an outbox pattern for writes; "last write wins" is not used for money — the server decides.
- **Example:** `snap_dues` has Sita's Mangsir row with `balance 550`, `status partly_paid`; the phone shows it as is (it never recalculates status or overdue days).

### 2. `client_uuid`: safe retry and no double payments

- **Meaning:** before the phone sends a payment or reading, it gives it a random unique id (UUID4) and stores it with the queue item. The same id travels on every retry. The server checks: "do I already have a row with this `client_uuid`?" If yes → return the existing payment id and receipt number (outcome `duplicate`); if no → do the work once. A dropped connection after the server saved can therefore be retried safely.
- **Where used:** `pending_operations.client_uuid`; `payments.client_uuid`; `meter_readings.client_uuid`; `POST /sync`; recording from review items.
- **Compare:** idempotency keys in payment APIs (Stripe-style `Idempotency-Key`); a unique constraint in the database is the final guard.
- **Example:** two taps on "Save payment" offline create **one** queue item (disable the button while saving); a sync whose reply is lost creates nothing new when retried.

### 3. "Needs review" instead of lost or forced records

- **Meaning:** some offline writes cannot be accepted: the month was paid on the desktop meanwhile, a reading for the month already exists, the new reading is lower than the server's latest, the user was disabled, the agreement has no electricity. The server does **not** create a half-valid payment and does **not** silently drop the item: it stores a `review_items` row with the item's full payload and a reason code, and tells the phone "review". The desktop shows it for a human decision: record it (through the normal form) or dismiss it.
- **Where used:** `/sync`, `review_items`, desktop Needs review page, `review.open`/`review.resolved` echo to the phone.
- **Compare:** a dead-letter queue in a message system with a small admin screen; the conflict cases table in ARCHITECTURE §9.6 is the test list.

### 4. The server is the authority on money and "today"

- **Meaning:** the phone's balance preview, estimated reading amount and due-soon/overdue lists are conveniences. Final balances come from the server snapshot (server-computed `balance`, `status`, `overdue_days`); a reading's final amount uses the server's previous reading and the Settings rate at sync time (D-18); "today" for overdue counts is `server_today_ad` from the last snapshot (spike S7). Two devices that disagree by a few minutes produce the same overdue numbers.
- **Where used:** snapshot fields; `server_today_ad`/`server_today_bs` in `snap_meta`; sync result handling replaces estimates.
- **Compare:** server-side totals in a dashboard API; clients show them, never recompute them for truth.

### 5. One sync = push, then pull, then one local commit

- **Meaning:** a sync run is a short, ordered conversation: send the pending queue → get results + the new snapshot + review info → apply the results and replace the snapshot in one SQLite transaction. If the network dies at any point, the local state is still consistent: before the local commit, the old snapshot and the queue remain; after it, everything matches the server answer. Retrying is always safe because of `client_uuid`.
- **Where used:** `POST /sync` (server side: each queue item its own transaction, snapshot built after); `sync_now` on the phone.
- **Compare:** a two-phase exchange like an order sync in a POS app; commit at the end, idempotent on retry.

### 6. Flet on the phone: slow work off the UI thread

- **Meaning:** the sync call can take seconds or fail by timeout (3 s). It runs in a worker thread (`page.run_thread` / `run_task`) and the screen is rebuilt when it finishes; the UI shows "Syncing…" and never freezes. Only one sync runs at a time.
- **Where used:** `sync_now`, auto-sync on Home, the "Sync now" buttons.
- **Compare:** calling an API in a Vue action and awaiting it; here the handler must not block the single Flet UI thread (same rule learned on the desktop in Phase 6).

### 7. Testing an offline app without a phone network

- **Meaning:** the sync logic and local database rules are testable on the PC with a temporary SQLite file and fake sync responses. The phone build and real offline/online tests (airplane mode, two phones, desktop fix) are manual checks on real phones.
- **Where used:** `apps/mobile/tests/`; backend sync tests; manual checklist with two phones.
- **Compare:** unit tests for a Redux/React Query offline cache; manual device checks for the native parts.

---

## C. Prerequisites

- Phases 0–13 are **Done**: payments, receipts, review-less sync not yet built, dues ledger, bilingual catalogue, BS/AD calendar helpers on the phone (rentcore included in the APK), pairing and phone login work on the real phones.
- Two real Android phones are paired and logged in (Phase 8) and the APK build works (Phase 7).
- The dev backend runs over HTTPS (`--lan` when testing phones); desktop `flet run` works.
- Backup: `python scripts/backup_dev.py`.

---

## D. Environment preparation

| Step | Folder | Command | Expected |
|---|---|---|---|
| 1 | `<repo>` | `.venv` active: `python scripts/check_env.py` | ALL GOOD |
| 2 | `<repo>` | `python -m pytest -q` | baseline passing |
| 3 | `<repo>` | `python scripts/backup_dev.py` | backup file printed |
| 4 | `<repo>` | `cd backend; python -m alembic upgrade head` (Agent 2 after writing 0005) | 0004 -> 0005 |
| 5 | `<repo>` (terminal 1) | `python scripts/run_backend.py --lan` | HTTPS 8443 on the Wi-Fi address |
| 6 | `apps/desktop` (terminal 2) | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens; login works |
| 7 | `apps/mobile` | `flet build apk` → install on both phones | new APK with the real screens |

No new package. One migration.

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 14 — Offline phone use and sync)
Build the real phone screens that work offline (home, tenant dues, enter reading, record payment, queue, settings) from a local SQLite snapshot, the offline write queue with client_uuid, the server POST /sync endpoint (queued push in save order, per-item transaction, duplicate detection, "needs review" rows, scoped snapshot, review echo, device last sync), and the desktop "Needs review" page where a human records or dismisses items. Phone screens are bilingual (Phase 12 catalogue) and use the BS/AD helpers and calendar setting (Phase 13).

Requirements covered: SYNC-01..08, CHG-03 (phone), CHG-09, GEN-05 and GEN-06 (phone), NOTIF-01 and NOTIF-02 (phone home), PAY-01/02 (phone path), USR-03, D-04, D-05, D-18, D-34, S7.

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §9 (all: ownership, snapshot, push, review resolution, trigger/status/failure, conflict table 9.6), §10 (offline data strategy on the phone: SQLite tables, reading path), §5.3 (review_items), §5.4 (ledger rules the server keeps), §6.1–6.2, §14 risk S7
- docs/REQUIREMENTS.md: SYNC-01..08, CHG-03, CHG-09, PAY-01, PAY-02, PAY-03, RENT-01..06, NOTIF-01, NOTIF-02, GEN-05, GEN-06, USR-03, business rules 15 (offline order)
- docs/DECISIONS.md: D-04, D-05, D-18, D-19, D-20, D-21, D-29, D-30, D-31, D-34, W-07, W-08, W-11
- docs/PHONE_MOCKUPS.md: all four screens and the layout rules (the phone UI follows this)
- docs/GLOSSARY.md: words for screens, statuses, sync states
- docs/phases/PHASE_14_OFFLINE_SYNC.md sections B and F

Assumed state: Phases 0–13 Done. Migrations 0001..0004 applied; tables include payments, payment_allocations, receipt_counters, rent_dues, meter_readings, discounts, devices (last_sync_at exists), user_sessions. Backend services: dues (ensure_dues, ledger items with paid_total/balance/status/overdue_days), readings.enter_reading, payments.create_payment (locks, limits, receipt counter), clock.today_ad, dates.date_display; error handler maps RuleViolation codes to HTTP statuses and localises messages from Accept-Language; rentcore.messages catalogue complete; bs_calendar helpers; desktop has Payments, Dues, Properties, Tenants, Devices screens, the language and calendar switches, show(view) re-render, date_field component; phone (apps/mobile) has pair/login/home (placeholder home from Phase 8), diagnostics, local_db with meta table, SecureStorage wrapper, stdlib pinned HTTPS client, labels wrapper over rentcore.messages with EN+NE, language stored in meta, rentcore included in the APK (method from Phase 7), scanner status as recorded in Phase 7. review_items table does not exist yet; /sync does not exist; phone has no real data screens.

## 3. Allowed dependencies (exact list, no others)
None new. Backend: FastAPI/SQLAlchemy/Pydantic/rentcore. Desktop: Flet + rentcore + existing. Phone: Flet + sqlite3 + standard library (http.client/ssl/json/uuid) + rentcore (existing inclusion) — do NOT add requests/httpx to apps/mobile. No new packages, no phone-side date library (use rentcore.bs_calendar).

## 4. Files to create or modify

### Backend — migration and models
Modify backend/app/db/models.py: add ReviewItem exactly per ARCHITECTURE §5.3: id, op_type String(20) CHECK in ('payment','meter_reading'), client_uuid String(36) unique not null, device_id FK devices.id nullable, agreement_id FK agreements.id nullable, payload_json Text not null, reason_code String(40) not null, recorded_at_phone DateTime nullable, received_at DateTime not null, status String(12) not null default 'open' CHECK in ('open','recorded','dismissed'), resolved_by FK users.id nullable, resolved_at DateTime nullable, resolve_note Text nullable; indexes on status and device_id. Relationship ReviewItem.device, ReviewItem.agreement. No cascade deletes.
Create backend/app/migrations/versions/0005_review_items.py: upgrade creates review_items + indexes + named constraints; downgrade drops it. Never edit 0001..0004.

### Backend — sync service and endpoints
Create backend/app/services/sync.py:
- build_snapshot(session, device_id, today_ad, now) -> dict: the scoped snapshot per §9.2 of ARCHITECTURE and §A of the phase file. Current BS month = bs_today(today_ad). Include:
  * properties (active), units (active), tenants (all where is_former = false OR the tenant has an agreement with unpaid dues or payments in the snapshot window), agreements (active OR terminated with unpaid dues or payments in the window; all charge fields, opening_credit_remaining, start_date_ad, due_day_bs, status, end_date_ad),
  * rent_changes for those agreements,
  * readings for those agreements: current and previous BS month plus the latest earlier reading per electricity agreement (id, agreement_id, bs_year, bs_month, previous_reading, new_reading, units_used, rate_per_unit, amount, client_uuid),
  * dues: every due of those agreements with balance > 0, plus dues of the current and previous BS month (ledger-style fields: id, agreement_id, bs_year, bs_month, month_label_en, month_label_ne, due_date_ad, due_date_bs, rent_amount, electricity_amount, water_amount, waste_amount, opening_applied, billed, discounts_total, paid_total, balance, status, overdue_days, reading_pending, electricity_enabled, meter_reading_id, is_due_soon (status unpaid and 0 <= due_date_ad - today_ad <= remind_days)),
  * payments: all payments of those agreements with payment_date_ad inside the last 3 BS months (current BS month and the two before: from bs_month_start(bs_add_months(cur, -2)) to bs_month_end(cur)) INCLUDING voided ones marked is_void (D-34), plus every payment created from a review item for those agreements (any date), with id, client_uuid, receipt_no, agreement_id, payment_date_ad, total_amount, method, note, received_by_name, is_void, voided_at, void_reason,
  * payment_allocations for those payments (payment_id, rent_due_id, amount),
  * settings_view {language, calendar, remind_days, electricity_rate_per_unit, landlord_name, landlord_address, landlord_phone},
  * server_time (UTC ISO), server_today_ad (ISO), server_today_bs {year, month, day, label_en, label_ne}.
  Use rentcore.money for all amounts as 2-decimal strings. Keep the key names exactly as listed; document the full shape in API_DOCUMENTATION.md.
- process_queue(session_factory or session, device, user, queue_items, today_ad, now) -> list[results]:
  For each item in order, in ITS OWN transaction (create a new Session per item; commit on success; rollback on error and record a review item in a fresh transaction or same-handled path):
  * validate the envelope: op_type in ('payment','meter_reading'), client_uuid non-empty string; else outcome review with INVALID_OPERATION (review row with agreement_id null if unknown).
  * recording user: item.recorded_by_user_id if that user exists and is_active; else outcome review USER_DISABLED (if the user id is missing/unknown -> use the authenticated sync user if active; state your rule).
  * PAYMENT:
      - if payments has client_uuid -> outcome {client_uuid, op_type, outcome: "duplicate", payment_id, receipt_no}.
      - if a review_items row exists for this client_uuid -> outcome {client_uuid, op_type, outcome: "review", reason_code (existing row's)} (do not duplicate).
      - ensure_dues(session, today_ad) first (a phone offline across a month boundary can pay the new month).
      - validate: agreement exists (else AGREEMENT_NOT_FOUND); payment_date_ad is a valid date and <= today_ad (else PAYMENT_DATE_IN_FUTURE); allocations non-empty list; no repeated rent_due_id (INVALID_ALLOCATION); lock due rows in id order; each due exists and belongs to the agreement (INVALID_ALLOCATION); balance(due) computed now: if balance == 0 -> DUE_ALREADY_PAID; if amount > balance -> ALLOCATION_EXCEEDS_BALANCE with params {month, balance}; amount <= 0 -> INVALID_ALLOCATION; total = sum.
      - valid: insert Payment(client_uuid, receipt_no from the existing counter logic, recorded_offline=True, created_by_device_id=device.id, received_by=recording user, method 'cash', note, payment_date_ad), allocations; return {client_uuid, op_type, outcome: "accepted", payment_id, receipt_no, total_amount}.
      - invalid: insert ReviewItem(op_type 'payment', client_uuid, device_id, agreement_id (if known), payload_json = the full original item JSON, reason_code, recorded_at_phone parsed from item.recorded_at if present, received_at now, status 'open') and return {client_uuid, op_type, outcome: "review", reason_code, params}.
  * METER_READING:
      - duplicate check on meter_readings.client_uuid -> outcome "duplicate" with reading_id, units_used, rate_per_unit, amount.
      - existing review row -> outcome "review" with its reason_code.
      - ensure_dues first.
      - validate: agreement exists and electricity_enabled (AGREEMENT_NOT_FOUND / AGREEMENT_HAS_NO_ELECTRICITY); month valid BS range (else review INVALID_MONTH or use READING_MONTH_IN_FUTURE etc. — map: future -> READING_MONTH_IN_FUTURE, before start -> READING_MONTH_BEFORE_START, after end -> READING_MONTH_AFTER_END, not a real month -> INVALID_MONTH); reading already exists for (agreement, month) -> READING_ALREADY_ENTERED; previous = server's latest reading before the month or electricity_start_reading (None -> ELECTRICITY_START_READING_MISSING as review); new_reading < previous -> READING_BELOW_PREVIOUS with params {previous, new}; new_reading numeric string >= 0 -> else INVALID_ALLOCATION -> use INVALID_READING.
      - valid: rate = current settings electricity_rate_per_unit; units = new - previous; amount = rentcore.rules.electricity_amount(previous, new, rate); lock the agreement row; insert MeterReading(client_uuid, recorded_offline=True, entered_by=recording user, created_by_device_id=device.id, previous_reading=previous, new_reading, units_used, rate_per_unit=rate, amount); update the month's due (electricity_amount, meter_reading_id); return accepted with reading_id, bs_year, bs_month, units_used, rate_per_unit, amount.
      - invalid: ReviewItem(op_type 'meter_reading', ...) and outcome review.
  * Unknown/malformed item -> ReviewItem with reason_code INVALID_OPERATION (agreement_id null, payload_json = str(item)[:4000]) and outcome review.
  Every review outcome must include a unique client_uuid (if the item had none, use a generated fallback and return it) — state how you handle missing client_uuid.
- review_echo(session, device_id, last_sync_at) -> {"open": [...], "resolved": [...]}: open = this device's review_items with status 'open' (client_uuid, op_type, reason_code, reason_params from payload if useful, received_at); resolved = this device's items with status in ('recorded','dismissed') and resolved_at > last_sync_at (or all when last_sync_at is None), each {client_uuid, status, payment_id, receipt_no, reading_id, resolved_at, note}.
- review_items service: list_review_items(session, status), dismiss_review_item(session, id, note, user), attach_to_payment / attach_to_reading helpers used by payments/readings services when review_item_id is given (see below).
Create backend/app/schemas/sync.py: SyncItem (permissive: op_type, client_uuid, agreement_id, payment_date_ad?, allocations?, note?, bs_year?, bs_month?, new_reading?, recorded_by_user_id?, recorded_at?, extra="allow" so unknown fields are stored in payload_json; validate only client_uuid non-empty and op_type str), SyncRequest {queue: list (max 100 items per call; more -> process first 100 and tell the phone to call again? simpler: 422 if > 100, phones send in chunks), last_sync_at: datetime | None}.
Create backend/app/api/sync.py:
- POST /api/v1/sync (auth + device gate as built; loopback allowed; returns 401 if not authenticated): body SyncRequest -> process queue -> build snapshot -> review echo -> update devices.last_sync_at = now (if device present; on loopback with no device, skip and set null in response) -> response 200 {results: [...], review: {open, resolved}, snapshot: {...}, server_time, server_today_ad, server_today_bs, device: {id, name, last_sync_at}}. Commit the last_sync_at after the snapshot is built; results already committed per item. Error shape standard.
- GET /api/v1/review-items?status=open|all (default open): list shape in §A; 401 without auth.
- POST /api/v1/review-items/{id}/dismiss {note?: 0..300} (extra="forbid"): 200 item; 404 REVIEW_ITEM_NOT_FOUND; 409 REVIEW_ITEM_ALREADY_RESOLVED; sets status dismissed, resolved_by, resolved_at, resolve_note.
Modify backend/app/schemas/payments.py (PaymentCreate) and readings schema: add optional client_uuid: str | None (UUID format check -> 422), review_item_id: int | None. Modify services/payments.create_payment and services/readings.enter_reading: when review_item_id is given: item exists (404 REVIEW_ITEM_NOT_FOUND), status open (409 REVIEW_ITEM_ALREADY_RESOLVED), op_type matches (409 REVIEW_ITEM_TYPE_MISMATCH), client_uuid matches item.client_uuid (422 VALIDATION_ERROR); on success set the created row's client_uuid = item.client_uuid, recorded_offline = True, created_by_device_id = item.device_id; update the review item status recorded, resolved_by = current user, resolved_at = now, in the same transaction. Without review_item_id: plain requests behave as before; if client_uuid is sent and already exists on payments/readings -> 409 DUPLICATE_CLIENT_UUID with params {payment_id/receipt_no} or {reading_id} (state this choice). Add error codes REVIEW_ITEM_NOT_FOUND (404), REVIEW_ITEM_ALREADY_RESOLVED (409), REVIEW_ITEM_TYPE_MISMATCH (409), DUPLICATE_CLIENT_UUID (409), INVALID_OPERATION (review only, not an HTTP error unless used) to the catalogue (EN+NE) and the central error mapping/coverage test.
Modify backend/app/main.py: mount routers. Modify docs/API_DOCUMENTATION.md (sync request/response full shape, review endpoints, new optional fields, error codes), DATABASE_SCHEMA.md (review_items), DEVELOPMENT_SETUP.md (sync flow, how to test sync with curl or /docs, phone build/install steps), TROUBLESHOOTING.md, CHANGELOG.md, docs/CHANGELOG.md. No new packages. No changes to migrations 0001..0004.

Backend tests (backend/tests; rentdb_test; fake today as in Phase 10; create a device via the Phase 8 flow or fixture):
test_sync.py:
- empty queue -> 200 with snapshot shape keys (properties, units, tenants, agreements, rent_changes, readings, dues, payments, payment_allocations, settings_view, server_time, server_today_ad, server_today_bs); unauthenticated -> 401; device last_sync_at updated.
- snapshot scope: due with balance 0 older than previous BS month excluded; due with balance > 0 included; current and previous BS month dues included even when paid; payments inside last 3 BS months included (voided marked is_void=true, D-34); older non-void payments excluded unless from a review item; readings current/previous + latest earlier per electricity agreement; settings_view fields; is_due_soon true within remind_days.
- payment push happy path: queue one payment (client_uuid, allocations) -> outcome accepted, receipt_no issued, payment row recorded_offline true, created_by_device_id set, received_by = recorded_by_user_id (active), allocations stored; snapshot after contains the payment and updated due balance/status.
- payment duplicate: send the same client_uuid again (next sync or same queue twice) -> outcome duplicate with same payment_id/receipt_no; no second payment row.
- payment review cases: due fully paid (desktop paid meanwhile) -> review DUE_ALREADY_PAID, no payment row, review_items row open with payload; amount over balance -> ALLOCATION_EXCEEDS_BALANCE with params; inactive user -> USER_DISABLED; unknown agreement -> AGREEMENT_NOT_FOUND; allocation for another agreement's due -> INVALID_ALLOCATION; future payment date -> PAYMENT_DATE_IN_FUTURE; repeated item with the same client_uuid after review -> still one review row, outcome review with the same reason.
- reading push happy path: queue a reading -> accepted with server-computed units, rate (current setting), amount; meter_readings row recorded_offline true; due updated; phone-estimated value irrelevant (send a different payload? the payload has only new_reading — assert the server used its own previous reading and current rate by changing the rate in Settings first and checking the accepted rate is the new current one).
- reading review cases: month already read (desktop entered meanwhile) -> READING_ALREADY_ENTERED; new reading below server's latest/starting -> READING_BELOW_PREVIOUS (params.previous/new even if the phone's snapshot was stale); future month -> READING_MONTH_IN_FUTURE; before start -> READING_MONTH_BEFORE_START; agreement without electricity -> AGREEMENT_HAS_NO_ELECTRICITY; no review row duplication.
- queue order (D-18): one sync with [reading for month M, payment to month M] -> reading accepted first and payment checked against the bill including electricity; reversed order [payment, reading] -> payment checked against the pre-reading balance (consistent with each case; assert both).
- per-item transaction: item 1 fails (review) and item 2 succeeds in the same queue; results both present.
- review echo: after a review item is resolved via dismiss -> next sync returns it in review.resolved (dismissed, note); after recording via POST /payments with review_item_id + client_uuid -> item recorded, payment has the client_uuid and recorded_offline/device; phone's next sync (with old last_sync_at) sees it resolved/recorded; with last_sync_at after resolve it is not repeated; open items returned in review.open.
- review endpoints: list open/all, dismiss rules (404, 409 already resolved), record mismatch cases (type mismatch, client_uuid mismatch, already resolved), plain POST /payments with an existing client_uuid -> 409 DUPLICATE_CLIENT_UUID.
- S7 clock: phone-side irrelevant; server_today_ad equals today_ad(); overdue_days in snapshot come from the server (fake today).
- snapshot replace test is a phone test (below). All new routes: auth required (401).
test_review_items.py (or inside test_sync.py) for the desktop listing shape (device_name, recorded_by_name, tenant name, payload decoded, open_count).
Run python -m pytest -q from the repo root: all rentcore, backend and mobile tests pass; paste the summary and new-test counts.

### Desktop (apps/desktop)
Create src/views/review_view.py — Needs review page:
- Header: title, open count badge, "Refresh" button, toggle "Show all" (open + resolved history) / "Open only".
- Table rows (open): Type, Device, User, Phone time (date via the Phase 13 display helper), Summary (payment: total amount + "for Mangsir 2082" style using the payload's allocations' month labels looked up from GET /dues/detail when available; reading: "Mangsir 2082 · new 1,250"), Reason (catalogue key review.reason.<CODE> with params, e.g. balance), Received (date/time). Row buttons: Record it, Dismiss. Resolved rows show Recorded/Dismissed, resolved_by_name, resolved_at, note.
- Record it - payment: open the existing record-payment form (record_payment_view.py) pre-filled: agreement/tenant from the item, payment date from payload payment_date_ad, allocations prefilled for the payload's rent_due_id + amount where the due still exists in that agreement; show the server's current balances for those dues; if a due is now fully paid show balance 0 and let the user edit amounts / add another open month (normal form behaviour); on save call POST /payments with the form data plus client_uuid and review_item_id; on success show the receipt number, refresh the review list and payments. If payload parsing fails, open the form with just the agreement and date prefilled and say so.
- Record it - reading: open the existing reading dialog (Phase 10 reading_dialog.py) pre-filled with agreement, bs_year, bs_month, new_reading; previous reading shown from the server; on save call POST /meter-readings with client_uuid and review_item_id; normal errors (NEW_READING_LOWER, READING_EXISTS) shown inline; on success refresh.
- Dismiss: dialog with an optional note (0..300) -> POST dismiss -> refresh; on error show mapped message.
- Empty state: "Nothing needs review." Loading/error states standard (offline banner, mapped messages).
Modify src/views/shell_view.py: add "Needs review" nav item (with badge = open_count; refresh badge when opening the page and after actions; no background polling). Modify src/views/devices_view.py: show last_sync_at via the calendar display helper ("Never" when null) and an open review count link (open Needs review) if you have it from GET /review-items. Modify src/api_client.py: methods sync not needed on desktop; list_review_items(status), dismiss_review_item(id, payload). Modify src/labels.py keys go to rentcore.messages (add new keys both languages; coverage test must pass). Modify src/views/record_payment_view.py and reading dialog to accept optional review context (review_item_id, client_uuid) passed through to the API payload.
Behaviour: all calls off the UI thread; after recording/dismissing, the item leaves the open list; receipt open works as in Phase 11.

### Phone (apps/mobile)
Modify src/local_db.py (extend the Phase 7 schema; keep the meta table and existing helpers):
- create snapshot tables: snap_properties, snap_units, snap_tenants, snap_agreements, snap_rent_changes, snap_readings, snap_dues, snap_payments, snap_payment_allocations: columns for the fields the screens use (ids, names, labels, amounts as TEXT 2-decimal strings, status, overdue days, flags, client_uuid where present, due_date_ad); store extra rarely used bits as JSON text columns if simpler; add indexes on agreement_id, tenant_id, bs_year/bs_month where useful.
- pending_operations (client_uuid TEXT PK, op_type TEXT, agreement_id INTEGER, payload_json TEXT, recorded_by_user_id INTEGER, created_at_phone TEXT, state TEXT default 'pending' CHECK in ('pending','review','dismissed'), reason_code TEXT, reason_params_json TEXT, received_receipt_no TEXT, received_payment_id INTEGER, received_reading_id INTEGER). Add a helper module or functions: queue_add(item), queue_list_pending(), queue_mark_accepted(client_uuid, receipt_no/payment_id or reading info), queue_mark_review(client_uuid, reason_code, params), queue_mark_dismissed(client_uuid), queue_remove(client_uuid) (only for pending items; review items cannot be removed from the phone), local_pending_allocations_for_due(rent_due_id), local_pending_reading_for_month(agreement_id, bs_year, bs_month), preview_balance(due) = max(0, snapshot balance - sum of pending allocations for that due), replace_snapshot(snapshot_dict) in ONE transaction (delete all snap_* rows, insert new, update snap_meta: last_sync_at, server_today_ad, server_today_bs_json, snapshot_version/server_time, settings_view into meta keys language? careful: keep the user's chosen phone language/calendar unless not chosen yet; store settings_view values in snap_meta or a snap_settings table for remind_days, electricity_rate_per_unit, landlord info).
- Keep all existing functions/behaviour (meta, diagnostics) working.
Create src/sync.py: sync data layer (pure where possible for tests):
- build_queue(db) -> list of payload dicts for state 'pending' ordered by created_at_phone then rowid (save order), each payload: {op_type, client_uuid, agreement_id, ...fields, recorded_by_user_id, recorded_at}; payment: {op_type: "payment", client_uuid, agreement_id, payment_date_ad, allocations:[{rent_due_id, amount}], note, recorded_by_user_id, recorded_at}; reading: {op_type: "meter_reading", client_uuid, agreement_id, bs_year, bs_month, new_reading, recorded_by_user_id, recorded_at}.
- apply_sync_response(db, response, now_iso) : apply results, review.open/resolved, replace snapshot in ONE transaction (as above); return a summary {accepted, duplicates, reviews, resolved_recorded, resolved_dismissed}. Must be idempotent if applied twice with the same response (state/record rules).
- sync_now(api, db) -> result or raises SyncUnreachable/SyncError(code, params): calls the existing stdlib API client's POST /sync with {queue, last_sync_at}, handles 401 DEVICE_REVOKED (raise a typed error for the app to route to pair view) and 401 session errors (typed error to route to login), applies the response.
Create/modify app/views:
- src/views/phone_home_view.py — real Home per PHONE_MOCKUPS §1: last sync time, cards (total outstanding, collected this month, readings pending), due-soon list (is_due_soon snapshot dues), overdue list (overdue_days wording), pending/review badges, Sync now button, offline banner, bottom nav (Home · Dues · Settings). Follow the mock-up layout rules and status colours.
- src/views/dues_search_view.py — bottom-nav Dues: tenant search (snapshot SQLite LIKE on name/phone) list.
- src/views/tenant_dues_view.py — tenant dues screen per PHONE_MOCKUPS §2: agreement facts, month cards (current first then earlier), breakdown lines, status, local pending preview (pending payments reduce the shown balance, marked; pending reading shows estimated electricity marked "Final after sync"), buttons Record payment / Enter reading per conditions, pending slips list.
- src/views/record_payment_view.py — per PHONE_MOCKUPS §4 and §A of the phase file: existing open dues of the agreement (balance > 0 preview), amount per month (default full), Add another month, payment date field (BS/AD using rentcore.bs_calendar + calendar setting, default server_today_bs), note, total, validation (amount > 0 <= preview balance, date not after server_today_ad), Save -> queue item (uuid4) -> back + trigger sync. Disable the Save button while saving to prevent double taps.
- src/views/enter_reading_view.py — per PHONE_MOCKUPS §3: month (fixed from the card), previous reading fixed from snapshot (latest snapshot reading before that month for the agreement, else electricity_start_reading), new reading field, live units/rate (settings_view.electricity_rate_per_unit)/estimated amount via rentcore.rules + to_money, warning when new < previous, Save -> queue item -> back + trigger sync.
- src/views/queue_view.py — pending items (type, tenant/unit, summary, time), pending slip dialog (short client_uuid, allocations, amount, date, "Receipt number comes after sync"), Remove for pending items only with confirmation; needs-review items with reason (catalogue review.reason.<CODE> with params) and "Waiting for the PC"; show dismissed items briefly or remove and show a one-time message (state your choice).
- src/views/phone_settings_view.py — language switch, calendar switch, server info (address, last sync, last error), Sync now, pending/review counts, Device checks link, log out, unpair this phone. Keep the Phase 8 behaviours.
- Modify src/app.py: route the real screens (after login+pairing: Home; bottom nav; back navigation); global handling of DEVICE_REVOKED and SESSION_EXPIRED (pair view / login view); auto-sync on Home show and when the app comes to the foreground if Flet 1.2 exposes a lifecycle/resume hook — if not, sync on Home build plus when any screen returns to Home, and state what you used; one sync at a time (lock); run sync off the UI thread (page.run_thread/run_task) and rebuild after; keep diagnostics reachable.
- Modify src/api_client.py: add post_sync(payload) using the existing PinnedHTTPS (with device token + bearer), with a short timeout option (3 s for auto-sync, longer for manual) — do not block the UI thread.
- Modify src/labels.py usage: all new strings from the catalogue (EN+NE); add the new keys to rentcore.messages in both languages; coverage test passes.
Phone tests (apps/mobile/tests/, pure + temporary SQLite file — no network):
- test_local_db.py: snapshot replace in one transaction (simulate an exception mid-way via a failing insert helper or by passing a callback; old snapshot intact); queue add/list/save order; preview balance never below 0; preview after pending allocations; pending reading lookup; queue state transitions.
- test_sync.py: build_queue only pending items in save order; apply_sync_response handles accepted (item removed, receipt no stored), duplicate (removed, no new item), review (state review with reason), resolved recorded (removed), resolved dismissed (removed/state dismissed per your choice); idempotent apply (second apply with same response changes nothing harmful); snapshot replaced; empty queue sends no items; queue items carry recorded_by_user_id and recorded_at.
- existing tests still pass; run `python -m pytest -q` from the repo root (add apps/mobile tests to testpaths if not already; state it).

Manual checks (you do what you can on PC + one real phone; the owner repeats with two real phones — list what the owner must do):
- Backend `python scripts/run_backend.py --lan`; desktop running; phone APK installed and paired/logged in.
- Online sync: open Home → snapshot fills; dues search shows tenants; tenant dues shows month cards with breakdown (Sita Flat 2B Mangsir 2082: rent 9,000, electricity 50 × 15 = 750, water 500, waste 300, total 10,550, paid 10,000, balance 550, partly paid); Settings shows last sync time; desktop Devices shows last sync for that phone.
- Airplane mode: reopen the app → Home shows outstanding/collected/pending lists from the snapshot; open a tenant → dues visible; record a payment 550 on Sita's Mangsir → shows "Pending sync" and preview balance 0; enter a reading for another electricity agreement's month → estimated amount marked "Final after sync"; queue screen lists both pending items.
- Online again → Sync now → payment accepted (receipt number appears in the phone's history/snackbar and in desktop Payments), reading accepted with final units/amount (replace estimate), pending list empty, desktop shows the new payment/reading.
- Refresh test: record a payment on the desktop for a due that the phone has in its snapshot; phone offline records the same month's full balance → after sync the phone item goes to Needs review DUE_ALREADY_PAID with the reason; desktop Needs review shows it; Record it → opens prefilled payment form → save → receipt; phone's next sync removes it from review and shows the payment. Also Dismiss path with a note.
- Reading conflict: desktop enters a reading for a month; phone offline enters a reading for the same month → sync → Needs review READING_ALREADY_ENTERED; desktop dismisses; phone sees it dismissed.
- Duplicate retry: with the queue pending, stop the backend (or turn off Wi-Fi) and try Sync now → clear "Cannot reach the PC — working offline" message, queue unchanged; start the backend and Sync now → exactly one payment, one receipt.
- Two phones offline paying the same month → one accepted, the other Needs review DUE_ALREADY_PAID on the desktop; record as advance on another month or dismiss.
- Revoke the device on desktop while the phone is offline → phone's next sync returns DEVICE_REVOKED → phone goes to pair screen and clears tokens; local snapshot stays (documented).
- Language and calendar switches on the real screens re-render the current screen (BS dates, Nepali/English words, status colours per mock-ups).
- Save the S7 note: overdue days shown from server_today_ad; change the phone date by a day and confirm overdue numbers follow the last server snapshot (record what you observed).
Commit with message "Phase 14: offline phone screens, sync queue, review items and desktop review page"; working tree clean; no build output, .env, DB or data committed. Paste: test summaries, migration 0005 output, manual check results (and what awaits the owner), S7 note.

## 7. Acceptance criteria (Agent 1 will check each)
- Migration 0005 creates review_items per ARCHITECTURE §5.3; earlier migrations untouched; downgrade works.
- POST /sync: queue processed in order, each item its own transaction; client_uuid duplicate -> duplicate outcome; all listed review reason codes produced with a review row and no payment/reading row; reading recomputed from the server's previous reading and current rate; snapshot scope per §9.2/§A incl. is_void payments (D-34) and is_due_soon; review open/resolved echo; devices.last_sync_at updated; auth + device gate as built; 401s tested.
- Review endpoints: list/dismiss; record via POST /payments and POST /meter-readings with review_item_id + client_uuid (server sets client_uuid, recorded_offline, device; item recorded); duplicate behaviour on plain requests (DUPLICATE_CLIENT_UUID); new error codes in the catalogue (EN+NE) and mapping; coverage test passes.
- Desktop: Needs review page with badge, Record it for both types through the existing forms (prefilled), Dismiss with note, history toggle, devices last sync; everything via labels.py; calls off UI thread.
- Phone: local DB schema per ARCHITECTURE §10 + pending_operations; one write path (payments and readings only via the queue); client_uuid UUID4 per item; pending/review display; local preview rules; snapshot replaced in one transaction; build_queue save order; sync handles accepted/duplicate/review/resolved, 401 flows, unreachable (3 s timeout, no data loss, clear message); auto + manual sync off the UI thread, one at a time; screens per PHONE_MOCKUPS (home, dues search, tenant dues, enter reading, record payment, queue, settings) with breakdown, statuses, colours, pending badges, "Final after sync"/"Pending sync" labels, pending slip, review reasons; bilingual (catalogue only) and BS/AD via rentcore + calendar setting; tokens only in SecureStorage; DEVICE_REVOKED/SESSION_EXPIRED routes.
- Phone pure/DB tests listed pass; backend tests listed pass; all earlier tests pass.
- Manual checks recorded (incl. two-phone conflict if the owner did it); S7 note recorded; docs updated; no Agent 1 document changed by Agent 2; commit exists.
- Decisions recorded for Agent 1: how a missing client_uuid is handled; whether local dismissed items are removed or kept; what triggers auto-sync on the phone (hook/timer); how duplicate client_uuid is answered on plain POST (DUPLICATE_CLIENT_UUID); received_by/entered_by user when recording from a review item; what the phone does with resolved-dismissed items; anything else decided.

## 8. Out-of-scope edits
Do not change: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, docs/phases/*, lessons/*, scripts/*, migrations 0001..0004, rentcore money/rules/bs_calendar/messages semantics (add message keys only), Phase 5–13 auth/pairing/payment/receipt/calendar/language behaviour (additions listed only), the desktop Dues/Payments/Properties/Tenants screens except the review/reading prefill hooks and shell nav, receipt PDF, reports/dashboard (Phase 15).

## 9. Commands you may run
Repo root with .venv active: python -m pytest -q, python scripts/backup_dev.py, python scripts/run_backend.py [--lan] (stop before finishing), alembic for 0005 (backup first), python scripts/check_env.py, git ... . apps/desktop: $env:RENTAPP_EXTERNAL_BACKEND="1"; flet run (stop before finishing). apps/mobile: flet build apk (report path/size and build time), tests with python -m pytest -q from repo root. Do not touch rentdb; do not push or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections; "none" where it applies) with exact outputs: pytest summary and new-test counts, migration 0005 output, the review reason-code list and new error codes, the snapshot shape confirmed, manual check results you did and what awaits the owner (with exact steps), S7 note, and any edge rule you had to decide. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md (for example snapshot scope vs review echo, or a Flet 1.2 lifecycle hook that does not exist), stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### One sync, end to end

```
Phone Home opens / Sync now tapped
  -> sync_now() in a worker thread (one sync at a time; 3 s timeout for auto)
  -> POST /api/v1/sync   X-Device-Token: <device>   Authorization: Bearer <session>
       { queue: [ {op_type, client_uuid, ...}, ... in save order ],
         last_sync_at: "2025-12-27T08:00:00Z" | null }
  -> server:
       1. for each queue item (its own transaction, in order):
            payment:  client_uuid exists? -> duplicate {payment_id, receipt_no}
                      validate with the normal rules (ensure_dues first, dues locked, limits)
                      valid  -> payment + allocations + receipt no -> accepted
                      invalid-> review_items row (payload, reason) -> review {reason_code}
            reading:  client_uuid exists? -> duplicate {reading_id, units, amount}
                      validate (no reading, not future/before start, >= server previous)
                      valid  -> server previous + current rate -> reading + due -> accepted
                      invalid-> review_items row -> review {reason_code}
       2. build snapshot (dues with balance>0 + current/previous month, 3 BS months of payments
          incl. voided marked is_void, readings current/previous/latest, agreements, settings_view, server today)
       3. review echo: open items + resolved since last_sync_at
       4. devices.last_sync_at = now
  <- 200 { results, review, snapshot, server_time, server_today_ad, server_today_bs, device }
  -> phone: apply results to pending_operations; replace snap_* tables in ONE SQLite transaction;
            update snap_meta; rebuild Home / current screen
```

### The local database on the phone

```
rentapp_local.db (app-private folder)
  snap_properties, snap_units, snap_tenants, snap_agreements, snap_rent_changes,
  snap_readings, snap_dues, snap_payments, snap_payment_allocations   <- read-only mirror, replaced on sync
  pending_operations  (client_uuid PK, op_type, agreement_id, payload_json, recorded_by_user_id,
                       created_at_phone, state pending|review|dismissed, reason_code, ...)  <- the queue
  snap_meta / meta    (server_url, cert_fingerprint, language, calendar, last_sync_at, last_sync_error,
                       server_today_ad, server_today_bs_json, server_time)
Tokens (device + session) stay in SecureStorage — never in SQLite.
```

Reading path (always offline-safe): screens read only `snap_*` tables + `pending_operations`. Writing path: only the queue.

### The phone's preview rule (display only)

```
shown balance for a due = max(0, snapshot balance − Σ local pending allocations for that due)
month card: snapshot lines + (if a local pending reading exists for the month) estimated electricity
            marked "Final after sync"
after sync: snapshot values replace everything; estimates disappear
```

### Review reasons (what the desktop shows and the phone sees)

| reason_code | When (phone item) | Desktop wording key |
|---|---|---|
| `DUE_ALREADY_PAID` | Payment for a due whose server balance is 0 (paid on desktop/other phone meanwhile) | `review.reason.DUE_ALREADY_PAID` |
| `ALLOCATION_EXCEEDS_BALANCE` | Payment amount larger than the due's current server balance | `review.reason.ALLOCATION_EXCEEDS_BALANCE` ({month}, {balance}) |
| `INVALID_ALLOCATION` | Due unknown, not in the agreement, repeated due, or zero/negative amount | `review.reason.INVALID_ALLOCATION` |
| `AGREEMENT_NOT_FOUND` | Agreement id no longer known on the server | `review.reason.AGREEMENT_NOT_FOUND` |
| `PAYMENT_DATE_IN_FUTURE` | Payment date later than the server's today (clock mismatch) | `review.reason.PAYMENT_DATE_IN_FUTURE` |
| `AGREEMENT_HAS_NO_ELECTRICITY` | Reading for an agreement without electricity | `review.reason.AGREEMENT_HAS_NO_ELECTRICITY` |
| `READING_ALREADY_ENTERED` | A reading exists for that month on the server | `review.reason.READING_ALREADY_ENTERED` |
| `READING_BELOW_PREVIOUS` | New reading lower than the server's previous/starting reading | `review.reason.READING_BELOW_PREVIOUS` ({previous}, {new}) |
| `READING_MONTH_IN_FUTURE`, `READING_MONTH_BEFORE_START`, `READING_MONTH_AFTER_END` | Month outside the allowed window | matching keys |
| `INVALID_READING`, `INVALID_MONTH` | Not a number / not a real BS month | matching keys |
| `USER_DISABLED` | The user who recorded the item is now disabled | matching key |
| `INVALID_OPERATION` | Unknown op_type or malformed item | matching key |

Every reason key exists in both languages; the coverage test checks them.

### Recording a review item from the desktop

```
Needs review -> [Record it] (payment)
  -> record_payment form prefilled: agreement, payment date, allocations (amounts as queued)
     server balances shown; user may adjust amounts or add another month
  -> POST /api/v1/payments  { ..., review_item_id: 7, client_uuid: "<from the item>" }
     server (one transaction): validate the normal payment rules; create Payment with
        client_uuid, recorded_offline=true, created_by_device_id=item.device_id;
        ReviewItem status -> recorded, resolved_by = me, resolved_at = now
  -> 201 payment detail with receipt_no; item leaves the open list
  -> phone's next sync: review.resolved [recorded ...] + the payment in the snapshot
        -> phone removes its review item; the receipt number shows up in its history
```

Same for a reading through the reading dialog (`POST /meter-readings` + `review_item_id` + `client_uuid`).

### Failure points and why nothing is lost

| Failure | Result |
|---|---|
| Phone offline / PC off | Sync fails with a network error; queue and snapshot unchanged; banner shows "working offline" |
| Connection drops during push, server saved payment 1 of 2 | Next retry: item 1 returns `duplicate` with its receipt number, item 2 is processed normally |
| Server returns 200 but the phone app dies before the local commit | Next sync resends the same queue: all `client_uuid`s are duplicates; nothing doubled; snapshot replaces cleanly |
| Queue contains a reading then a payment for the same month | Processed in save order (D-18): reading accepted, payment checked against the bill including electricity |
| Two phones pay the same due offline | First accepted; second becomes `DUE_ALREADY_PAID` review; desktop records it as advance on another month or dismisses |
| Phone user disabled while offline | Item becomes `USER_DISABLED` review; desktop decides |
| Device revoked while offline | Next sync → 401 `DEVICE_REVOKED` → phone clears tokens and returns to the pair screen (local snapshot stays; documented) |
| Session expired while offline | Next sync → 401 → phone login; after login, the same queue is sent with the new session (items keep `recorded_by_user_id`) |

### Error codes added in this phase

| Code | HTTP | When |
|---|---|---|
| `REVIEW_ITEM_NOT_FOUND` | 404 | Unknown review item id |
| `REVIEW_ITEM_ALREADY_RESOLVED` | 409 | Recording/dismissing an item that is not open |
| `REVIEW_ITEM_TYPE_MISMATCH` | 409 | Recording a payment item through the reading endpoint or the reverse |
| `DUPLICATE_CLIENT_UUID` | 409 | A plain POST with a `client_uuid` that already exists (only `/sync` answers duplicates softly) |
| review reason codes (`DUE_ALREADY_PAID`, …) | — | Not HTTP errors: stored in `review_items.reason_code` and returned as sync outcomes; they still have catalogue keys for display |

**Safe to change yourself:** list column widths, card spacing and colours (follow the mock-up rules), wording of the new review reason messages (keep the meaning), dialog sizes, the order of pending items on screen (not the send order).
**Do not change without understanding:** queue send order (save order), `client_uuid` generation and reuse on retry, the per-item transaction boundary, the snapshot scope and replacement-in-one-transaction rule, `server_today_ad` as the phone's "today", status/overdue values coming from the server, the review code list, and the rule that the phone only reads master data.

---

## G. Execution instructions

| Terminal | Folder | Command | Success |
|---|---|---|---|
| backup | `<repo>` | `python scripts/backup_dev.py` | backup file printed |
| migration | `<repo>` | `cd backend; python -m alembic upgrade head` | 0004 -> 0005 |
| tests | `<repo>` | `python -m pytest -q` | all passed |
| 1 — backend (with phones) | `<repo>` | `python scripts/run_backend.py --lan` | HTTPS 8443 on the Wi-Fi address |
| 2 — desktop | `apps/desktop` | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens; login works |
| phone APK | `apps/mobile` | `flet build apk` → `build\apk\app-release.apk`, install on both phones | new installs open on Home |

Walk-through to repeat yourself (with at least one real phone; two for the conflict test):
1. Desktop + backend (`--lan`) running; phones on the same Wi-Fi. On each phone open Home → it syncs: last sync time appears; Settings shows pending 0; desktop Settings → Devices shows last sync for each phone.
2. Airplane mode on the phone. Reopen the app. Home shows total outstanding, collected this month, readings pending, due-soon and overdue lists from the snapshot; Dues → search "Sita" → tenant dues: Mangsir 2082 card with rent 9,000, electricity "50 × 15" 750, water 500, waste 300, total 10,550, paid 10,000, balance 550, status "Partly paid"; earlier months listed below.
3. Record payment: 550 on Mangsir → Save → "Pending sync" badge 1; the card's preview balance becomes 0. On another open electricity month press Enter reading: previous shown fixed; type a lower value → warning; type a valid value → units, estimated amount, "Final after sync"; Save → pending badge 2. Queue screen lists both; the pending payment slip shows the short id and "Receipt number comes after sync".
4. Airplane mode off → Sync now → items become accepted: the payment gets a receipt number (desktop Payments shows it, balance 0, Paid); the reading's final amount replaces the estimate; pending badge 0; last sync time updates; desktop Devices last sync updates.
5. Conflict — payment: with the phone in airplane mode, record a payment on the desktop for Hari's open month. On the phone (offline) record the full balance for the same month → Sync now → phone queue shows the item under "Needs review: already fully paid"; desktop → Needs review lists it. Press Record it → payment form opens prefilled with the amount and date → change it to another open month (or keep and let the desktop tell you it's over) → Save → receipt number appears; the item disappears from both lists on the next phone sync.
6. Conflict — reading: desktop enters a reading for a month; phone offline enters a reading for the same month → Sync now → Needs review `READING_ALREADY_ENTERED`; desktop Dismiss with note "entered on PC" → phone's next sync removes it and shows "Dismissed on the PC" once.
7. Retry: with a pending item, turn the Wi-Fi off and tap Sync now → message "Cannot reach the PC — working offline" (translated), queue unchanged. Turn Wi-Fi on, tap Sync now → one receipt, no duplicate. (Do one retry where the backend is stopped mid-sync if you can; the receipts must still be unique.)
8. Two phones offline paying the same due: both save; sync phone A (accepted), then phone B → Needs review DUE_ALREADY_PAID on the desktop; record on another month or dismiss; phone B updates on next sync.
9. Revoke phone A in Devices while it is offline → phone A syncs → goes back to the "Connect to your PC" screen; phone B unaffected. Rate-limit/re-login: delete the session on the desktop side (log out in /docs or wait for expiry) → phone sync gets 401 → login screen → after login the same queue syncs.
10. Language/calendar on the phone: switch to English then back; switch to AD and back; Home/dues/reading/payment screens re-render with the right words, Western digits, `रु.`/`Rs` money (lakh grouping above a lakh), BS or AD dates.

Stopping/restarting: Ctrl+C both terminals; data stays in the dev database and in the phone's SQLite file.

**Common errors and fixes**

| What you see | Cause | Fix |
|---|---|---|
| Phone Home empty after first install | No sync yet / not logged in | Connect to home Wi-Fi, tap Sync now; check the pair/login state |
| `401 DEVICE_REVOKED` on the phone | Device removed on the desktop, or database reset | Pair again on the PC; local snapshot stays |
| `401 SESSION_EXPIRED` / `NOT_AUTHENTICATED` on sync | Session expired (30 days) or server restarted with a fresh DB | Log in on the phone; the queue stays and syncs after login |
| "Cannot reach the PC — working offline" | PC off, backend not started with `--lan`, phone on mobile data/another Wi-Fi, firewall | Start `run_backend.py --lan`; same Wi-Fi; allow 8443 on Private network; tap Sync now |
| Same payment appears twice on the desktop | `client_uuid` missing or the phone generated a new one on retry | The queue item must keep its `client_uuid`; duplicate handling uses it; report as a defect if not |
| Item stuck in "Pending sync" but sync says success | Result handler did not remove the item | Check `apply_sync_response` handles accepted/duplicate; report with the result JSON |
| Needs review item cannot be recorded: "type mismatch" | Opened the wrong form for the item type | Use Record it from the row (it opens the right form) |
| Recording a review item: client_uuid mismatch | The desktop sent a different `client_uuid` than the item's | Pass the item's `client_uuid` through with `review_item_id` |
| Phone shows old balances after desktop changes | No sync yet | Tap Sync now; the snapshot replaces all rows in one transaction |
| A phone in airplane mode shows overdue by a different number than the desktop | Phone local date used instead of `server_today_ad` | Use the snapshot's `server_today_ad` for "today"; report if the phone reads its own clock for overdue |
| `flet build apk` fails after adding tables | A new import missing from the phone build or a phone-only package | Check the build log; only Flet + stdlib + rentcore are allowed on the phone |

---

## H. Testing and verification checklist

**Automated**
- [ ] `python -m pytest -q` from `<repo>`: all rentcore, backend and mobile pure/DB tests pass; paste summary and new-test count.
- [ ] Backend sync tests: snapshot scope (open dues, current/previous month, 3-month payments incl. voided marked, readings set, settings_view, is_due_soon); payment happy path/duplicate/review cases; reading happy path/review cases; queue order both ways; per-item transaction; review echo open/resolved; review list/dismiss; record with review_item_id + client_uuid; plain duplicate client_uuid; auth 401; device last_sync_at; S7 server today.
- [ ] Phone tests: snapshot replace one transaction; queue save order; preview balance; queue item shapes; apply_sync_response transitions; idempotent apply; empty queue.

**Functional (phone, real device; do on at least one phone, owner repeats on two)**
- [ ] Home offline: cards, due-soon, overdue, pending badge, offline banner; bottom nav Home/Dues/Settings.
- [ ] Tenant dues offline: month cards current first, breakdown lines, status words and colours, paid months, pending previews; Dues search by name and phone.
- [ ] Record payment offline (single month and two months via "Add another month", partial and full amounts, date picker in BS/AD) → pending item, preview updated, pending slip.
- [ ] Enter reading offline → previous fixed, units/rate/estimate, warning for a lower value, saved as pending with "Final after sync".
- [ ] Online sync: accepted results, receipt numbers appear, reading final amounts replace estimates, pending badge clears, last sync updates; desktop Payments/Dues/Devices show the same.
- [ ] Auto-sync on Home open and the Sync now button both work off the UI thread; a sync button you tap twice quickly does not create two payments.
- [ ] Language switch and calendar switch re-render every screen; money `रु.`/`Rs` with lakh grouping; Western digits; status words per W-07/glossary.

**Functional (desktop)**
- [ ] Needs review page: badge count, open list with type/device/user/phone time/summary/reason/received; Show all history; Record it for payment and for reading (prefilled forms, receipt/reading created, item leaves the list); Dismiss with note; empty state.
- [ ] Devices page: last sync time shown for each phone (and "Never" when null), open review count/link.
- [ ] A new payment/reading from the phone appears in Payments/Dues with its receipt number and creator device.

**Negative / conflicts**
- [ ] Payment for a fully paid month offline → Needs review DUE_ALREADY_PAID; no payment row created; record or dismiss works.
- [ ] Two phones pay the same month offline → one accepted, one review; desktop can record as advance on another month.
- [ ] Reading for a month already read on desktop → Needs review READING_ALREADY_ENTERED; dismissed → phone clears it.
- [ ] Reading lower than the server's latest while the phone's snapshot was stale → Needs review READING_BELOW_PREVIOUS.
- [ ] User disabled while offline → Needs review USER_DISABLED.
- [ ] Backend unreachable → clear message, queue intact, no partial data; retry creates no duplicates.
- [ ] Revoked device → phone returns to pair view, tokens cleared; other phone unaffected.
- [ ] Expired session → login on phone, then the same queue syncs (no lost items).
- [ ] Plain `POST /payments` with an existing `client_uuid` → 409 `DUPLICATE_CLIENT_UUID`.

**Regression**
- [ ] Phase 10–13 desktop screens still work (dues, readings, discounts, payments, receipt PDF in ne/en, language and calendar switches, date picker).
- [ ] Pairing, reconnect, devices revoke/remove still work (Phase 8); diagnostics still reachable on the phone.
- [ ] `python scripts/check_env.py` ALL GOOD; `python scripts/backup_dev.py` works; back up after the phase.
- [ ] `git status` clean; Phase 14 commit present; no build output, `.env`, DB, SQLite file or data committed.

---

## I. Completion gate

- [ ] Section H ticked with evidence (automated summaries, manual walk results on a real phone, owner's two-phone conflict results, S7 note).
- [ ] Handover has all 10 sections plus: snapshot shape confirmed; review reason-code list; new error codes and their statuses; client_uuid rules (missing uuid handling, DUPLICATE_CLIENT_UUID on plain POST); recording user rules (received_by/entered_by); auto-sync trigger used; dismissed-item handling; anything decided.
- [ ] Agent 1 verifies: `/sync` contract per §A (order, per-item transactions, duplicates, all review codes, server-side recompute for readings, snapshot scope incl. D-34 and is_due_soon, review echo, last_sync_at); review endpoints and record hooks; desktop Needs review page; phone queue/snapshot/preview rules and tests; phone screens per PHONE_MOCKUPS; bilingual strings via catalogue only; no new dependencies; no Agent 1 document edited.
- [ ] Local commit exists; Agent 1 verdict DONE; PHASE_PROGRESS updated; S7 outcome recorded in ARCHITECTURE §14 by Agent 1.
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. Why does the phone keep a snapshot that is replaced completely instead of a list of changes since the last sync?
2. What is `client_uuid` for, where is it created, and how does it prevent a double payment when the connection drops after the server saved but before the phone got the reply?
3. A phone offline recorded a payment for a month that was fully paid on the desktop meanwhile. Step by step: what happens at sync, what does the phone show, what does the desktop show, and what can the user do?
4. The phone shows an estimated reading amount of `रु. 750` and the server accepts `रु. 800` at sync. Why can they differ, and which one is final?
5. In one sync queue, the phone saved a reading first and a payment for the same month second. How does the server process them, and why does the order matter?
6. The phone's clock says it is one day later than the PC. Which date decides "overdue by X days" on the phone, and where does it come from?
7. What is the one SQLite transaction on the phone, and what is left unchanged if the app closes in the middle of applying a sync reply?

Self-check answers:
1. The data set is small (dozens of rows) and a full snapshot is self-healing: whatever the phone missed or kept wrongly is corrected on the next sync, with no chance of a missed change row. It is replaced in one transaction, so the phone is never half-updated.
2. `client_uuid` is a random unique id (UUID4) made on the phone when the payment or reading is saved locally, stored with the queue item and sent on every retry. The server has a unique column for it: if a row with the same id already exists, it answers `duplicate` with the existing receipt number/reading instead of creating a new one — so a retry after a lost reply cannot double the payment.
3. At sync the server validates the payment against the due's current balance (0), does not create a payment, stores a `review_items` row with reason `DUE_ALREADY_PAID` and returns outcome `review`. The phone marks the item "Needs review" with that reason and stops retrying it. The desktop "Needs review" page lists it with the device, user, amount and reason. The user can **Record it** (opens the payment form prefilled; e.g. put the money on another open month as advance) or **Dismiss** it with a note. At the phone's next sync the item disappears (or the new receipt shows in the snapshot).
4. The estimate uses the phone's snapshot: its previous reading and the rate it knew. The server recomputes with its own previous reading and the Settings rate at the moment of sync (D-18). The server's amount is final; the phone replaces the estimate with it after sync. That is why the label says "Final after sync".
5. In save order (D-18): the reading is processed first and accepted, updating that month's bill with electricity; the payment is then checked against the balance that now includes electricity. If the payment had been saved first, it would be checked against the pre-reading balance. Each outcome matches what the phone showed when the item was saved.
6. The server's date: `server_today_ad` from the last snapshot (and the `overdue_days` computed by the server), not the phone's own clock (spike S7). The phone uses that date for due-soon/overdue display until the next sync.
7. Replacing the `snap_*` tables and updating `snap_meta` from the sync reply happens in one SQLite transaction (after the queue results are applied). If the app closes before it commits, SQLite rolls it back: the old snapshot and the pending queue remain exactly as before, and the next sync (with the same `client_uuid`s) answers duplicates or accepts the items — nothing is lost or doubled.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** test summary and counts; migration 0005 output; snapshot shape and review reason-code list; new error codes; the two-phone conflict results (owner) or what awaits the owner; S7 note; auto-sync trigger used; decisions recorded.

**Files to preserve and pass forward:** backend `services/sync.py`, `api/sync.py`, review services, migration `0005_review_items`; desktop Needs review page and review-aware payment/reading forms; phone `local_db.py` (snapshot + queue tables), `sync.py`, the Home/Dues/Tenant dues/Record payment/Enter reading/Queue/Settings views, `api_client.post_sync`; `docs/API_DOCUMENTATION.md`, `docs/DATABASE_SCHEMA.md`, `docs/DEVELOPMENT_SETUP.md`; dev data; the installed APK build on both phones.

**What Phase 15 needs from you:** reliable server data (dues with balances/status, payments, discounts, settings), the snapshot's `server_today_ad` idea for dashboard dates, and an unchanged ledger. Phase 15 adds the desktop Dashboard (cards, due soon, overdue, recent payments, monthly summary), the four reports (monthly collection, outstanding dues, tenant history, BS-year summary) with PDF and Excel exports in both languages and calendars, using the existing font/shaping helper and the catalogue.
