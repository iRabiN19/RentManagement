# Phase 11 — Payments and Receipts

Requirements: **PAY-01…05**, **RENT-04**, **RENT-05**, **CHG-02** (verified end to end), **AGR-02** (past dues stay payable), **USR-03**, D-12 (receipt numbers), D-15 / D-22 (receipt PDF and layout), **SET-01** (landlord details on the receipt), **S4** (Nepali PDF shaping check).
Desktop UI text stays English in this phase (Nepali UI arrives in Phase 12). Receipt labels follow PAY-04: Nepali by default, English when asked — this works only if spike S4 passes; the spike is the first step of this phase.
Estimated time: 14–18 hours.

---

## A. Phase overview

**What is built:** money coming in. One payment can be split across several months of one agreement. Receipt numbers are per BS year. Nothing is edited: a wrong payment is voided with a reason. A printable A4 receipt is generated as a PDF by the server.

**Step 0 — spike S4 (must pass before the receipt PDF is built):**
1. Get the font: download **Noto Sans Devanagari Regular** (Google Fonts, OFL licence) as `backend/assets/fonts/NotoSansDevanagari-Regular.ttf` and commit it with its licence file `OFL.txt` next to it.
2. Install `reportlab` and `uharfbuzz` (pinned) into `.venv`.
3. Write a small temporary script `scripts/spike_pdf.py` that uses ReportLab with HarfBuzz shaping (the `uharfbuzz` shaping callback that ReportLab exposes) and the embedded font to draw this sentence on an A4 page: **"मासिक भाडा संकलन प्रतिवेदन, क्षेत्र, त्रुटि, श्रीमती"**. Save `spike_s4.pdf`.
4. Open the PDF and check the matras and conjuncts: क्षेत्र, त्रुटि, श्रीमती must sit correctly (no broken or separated ि, no dotted boxes). Also open it on another PC or print it.
5. Record PASS or FAIL with evidence in the handover. Delete the temporary script and the sample PDF.
   - **PASS:** use ReportLab + `uharfbuzz` for the receipt PDF (D-15 accepted).
   - **FAIL:** stop and report to Agent 1 with the sample; do not install WeasyPrint or anything else without a decision (WeasyPrint needs GTK system libraries on Windows).

Backend (FastAPI + services + SQLAlchemy, tested):
- **Migration `0004_payments_receipts`** — new tables `payments`, `payment_allocations`, `receipt_counters` (columns exactly as ARCHITECTURE.md §5.3).
- **Record a payment** — `POST /payments` with agreement, payment date (AD), one or more allocations `{rent_due_id, amount}` on that agreement, optional note. One transaction:
  - lock every chosen due row (`SELECT … FOR UPDATE`, in id order) and re-check the balance: each allocation must be `> 0` and `≤ balance(due)` at that moment → otherwise `ALLOCATION_EXCEEDS_BALANCE` (409) with the month and balance in `params`.
  - all dues must belong to the agreement and each due may appear once (`ALLOCATION_DUE_NOT_IN_AGREEMENT` 400, `DUPLICATE_ALLOCATION` 400).
  - payment date may be today or in the past (never in the future → `PAYMENT_DATE_IN_FUTURE` 400); a past date takes the BS year of that date for the receipt number.
  - total = sum of allocations; method = `cash` only; received_by = logged-in user; `created_by_device_id` null (phone sync is Phase 14).
  - **Receipt number** in the same transaction: BS year of the payment date; `SELECT last_seq FROM receipt_counters WHERE bs_year = :y FOR UPDATE` (insert the row with 0 if missing) → `last_seq + 1` → format `YYYY-NNNN` (e.g. `2082-0001`) → insert payment → update counter → commit. Numbers never repeat; voided payments keep theirs.
- **Advance payments (RENT-04)** — to pay a future month, the month's due must exist: `POST /agreements/{id}/advance-due {bs_year, bs_month}` creates (or returns the existing) due row for a month after the current BS month, up to 12 months ahead, for an active agreement. The normal due rules apply (rent in force, water/waste, electricity pending, opening credit slice).
- **Void (PAY-03)** — `POST /payments/{id}/void {reason}`: reason required; not already voided (`PAYMENT_ALREADY_VOIDED` 409); sets `voided_at`, `voided_by`, `void_reason`; the row, its allocations and its receipt number stay; balances restore automatically because they are derived. Payments are never edited.
- **Payment history (PAY-05)** — `GET /payments` with filters: tenant, agreement, BS month (converted to an AD date range), date from/to, receipt-number text search, and `include_void` (default **true**: voided payments are included and marked, as PAY-05 says; `include_void=false` hides them). Ordered newest first, at most 100 rows, `{items, total}`.
- **Receipt PDF (PAY-04, D-22)** — `GET /payments/{id}/receipt.pdf?lang=ne|en&mark=duplicate` returns `application/pdf` bytes. Layout per D-22 and GLOSSARY §9: A4; title `भाडा रसिद` / `RENT RECEIPT`; receipt number; date line with BS and AD; landlord block (name, address, phone from Settings); tenant; property and unit; one line per allocated month with that month's breakdown (rent, electricity units × rate, water, waste, opening item if any, discount, then paid on this receipt and balance left); total paid; method Cash; received by (name); **no logo, no signature line**. A voided payment gets a `VOID (अमान्य)` watermark/mark; `mark=duplicate` adds `प्रतिलिपि / DUPLICATE`. The receipt shows the data as it stands when the PDF is made (a reprint after a reading correction shows the corrected figures).
- **Changes to Phase 10 data:** due detail now lists real allocations (receipt number, date, amount, voided flag); ledger items show real `paid_total`; a due with allocations is blocked from rent changes (already in Phase 10); `PATCH /agreements` and terminate unchanged (past dues stay payable; old agreements accept payments).
- **Endpoints added:** `POST /payments`, `GET /payments`, `GET /payments/{id}`, `POST /payments/{id}/void`, `GET /payments/{id}/receipt.pdf`, `POST /agreements/{id}/advance-due`.

Desktop (Flet):
- **Payments page** (real; replaces the placeholder): filter row — tenant search/dropdown, BS month (dropdown year+month, optional), date from/to (AD pickers for now), receipt number search, "Include voided" checkbox (default on); table: receipt no, date (AD for now), tenant, unit, total, status (Paid / VOID); row click opens payment detail; "Record payment" button.
- **Record payment page/dialog:** choose tenant (search) → the tenant's active agreement is shown (or the one you came from) → list of open dues (balance > 0), oldest first / overdue first, each row: month, bill total, already paid, balance, checkbox, amount field, "Full" quick button; "Add advance month" adds the next BS month (calls advance-due; up to 12 months ahead); payment date (AD picker, default today); note field; live Total = sum; Save → server decides; on success a message with the receipt number, buttons "Open receipt (PDF)", "New payment", "Close". Server errors mapped inline: over-balance shows the month and its balance; duplicate month; future date; etc.
- **Payment detail:** receipt number, date (AD; BS label from API), tenant, property/unit, allocation lines with breakdown and "paid on this receipt" per month, total, note, received by, void info (who, when, reason). Buttons: **Print receipt** (first print, no mark), **Reprint (duplicate)** (adds the duplicate mark — D-27: the mark is chosen by the button, no print counter is stored), **Void payment** (reason dialog; warning that balances restore and the number is kept; hidden/disabled when already voided), Close.
- **Receipt handling on the desktop:** the button fetches the PDF bytes via the API client, saves the file to the app data folder under `receipts/<receipt_no>.pdf` (or `<receipt_no>_duplicate.pdf`), then opens it with the system's default PDF viewer (Windows: `os.startfile`). If it cannot open a viewer, show the saved file path.
- **Dues page / due detail / agreement ledger:** add "Record payment" buttons (from a due row → payment form prefilled with that agreement and that due ticked with its full balance); due detail lists allocations (date, receipt no, amount, voided); README/labels updated.
- Payments in the desktop talk only to the API; the desktop never computes a balance for saving.

**Why this phase is necessary:** payments are the only money coming in and the only rows the phone will later push offline (Phase 14). The transaction shape (lock dues, check balances, lock counter, insert, commit) is the pattern the sync endpoint reuses for each queued phone payment.

**After this phase you can:** record a payment for one month or split it across several; take money for a future month in advance; see receipt numbers in order per BS year; void a wrong payment with a reason and watch the balances come back; print (and reprint as duplicate) an A4 receipt with Nepali labels; and list and filter payment history.

---

## B. Learning objectives

### 1. One money action = one locked transaction

- **Meaning:** saving a payment touches four tables: payment, allocations, dues (checked), and the receipt counter. All or nothing. Before checking a balance, the due row is locked (`SELECT … FOR UPDATE`), and dues are locked in id order so two payments cannot both pass the "amount ≤ balance" check or deadlock each other. The lock is released at commit.
- **Where used:** `services/payments.py create_payment`; the same pattern comes back for rent-change conflicts, discounts, and the phone sync loop.
- **Compare:** Laravel `DB::transaction(...)` with `lockForUpdate()`. Same idea: the database makes the second writer wait and see the new state.
- **Example (order inside the transaction):**

```python
with session.begin():
    dues = session.execute(
        select(RentDue).where(RentDue.id.in_(ids)).order_by(RentDue.id).with_for_update()
    ).scalars().all()
    # ... check each due belongs to the agreement, sum allocated <= balance(due) at this moment
    counter = session.execute(
        select(ReceiptCounter).where(ReceiptCounter.bs_year == bs_year).with_for_update()
    ).scalar_one_or_none()
    # create counter if missing, seq = counter.last_seq + 1, format f"{bs_year}-{seq:04d}"
    # insert Payment + PaymentAllocation rows, update counter.last_seq
```

### 2. Receipt numbers: per BS year, never reused

- **Meaning:** the number is `YYYY-NNNN`, where `YYYY` is the BS year of the payment date and `NNNN` counts from `0001` in that year. The counter row is locked inside the same transaction, so two payments saved at the same moment get consecutive numbers with no gap and no repeat. A voided payment keeps its number; the next payment continues from the last used one.
- **Where used:** `services/payments.py`; §5.5 of ARCHITECTURE.
- **Compare:** a database sequence per year implemented as a locked row; in Laravel you would lock a `counters` row or use `lockForUpdate` on a max query (the locked row is safer).
- **Example:** `bs_to_ad` is not needed for the year: `ad_to_bs(payment_date_ad).year` gives `2082`; seq 14 → `2082-0014`.

### 3. Void, never edit

- **Meaning:** a saved payment is fixed. If it was wrong, a new row is not created and nothing is deleted: `voided_at`, `voided_by`, `void_reason` are filled. Because balances are derived and ignore voided payments, the month's balance comes back by itself. The receipt number stays in history so gaps never appear.
- **Where used:** `void_payment`; the same pattern for discounts (Phase 10) and later for readings? No — readings are corrected, payments and discounts are voided (D-19 note: reading corrections desktop-only).
- **Compare:** append-only accounting: an entry is reversed, not erased.

### 4. Splitting a payment and the allocation limit

- **Meaning:** a payment picks one or more months of the same agreement and an amount for each. Each amount must be `> 0` and not more than that month's remaining balance at the moment of saving. Excess is not allowed: the UI must add another month (or lower the amount). The total is the sum of allocations — the client never posts a separate total that could disagree.
- **Where used:** `POST /payments`; the desktop payment form; the phone's payment screen (Phase 14) keeps the same rule.
- **Example:** Sita, Mangsir 2082: bill 10,550; pay 10,000 → balance 550, status partly_paid, receipt `2082-0001`; then 550 → balance 0, status paid.

### 5. Serving a PDF from an API

- **Meaning:** the server builds the PDF bytes in memory (`BytesIO`), sends them with `Content-Type: application/pdf` and `Content-Disposition: inline; filename="2082-0014.pdf"`. The desktop receives bytes, writes a file, and opens it. The server does not store receipt files; it rebuilds the receipt from the database each time (so a reprint always matches the data, and a void shows the VOID mark).
- **Where used:** `backend/app/pdf/receipt.py`, route `GET /payments/{id}/receipt.pdf`, desktop `api_client.get_receipt_pdf(payment_id, lang, mark)`.
- **Compare:** an Express/Laravel response with a streamed file; here it is a plain `Response(content=pdf_bytes, media_type="application/pdf")`.

### 6. Why Devanagari needs text shaping, and why the spike comes first

- **Meaning:** Nepali letters are not drawn one by one: a vowel sign like `ि` moves before its consonant, and letters join into conjuncts (क्ष, त्र, श्री). A PDF library must "shape" the text (HarfBuzz does this) and embed a font that has Devanagari glyphs. Without shaping you get boxes or wrongly placed signs. That is why spike S4 is a gate: render the test sentence, look at it, then decide the library.
- **Where used:** receipt PDF now; reports PDF in Phase 15 reuses the same font + shaping helper.
- **Compare:** CSS in a browser shapes automatically; a PDF canvas does not — you must shape and place the glyph runs yourself (or use a library path that does).
- **Bundled font:** Noto Sans Devanagari (OFL) at `backend/assets/fonts/NotoSansDevanagari-Regular.ttf`, licence file next to it; register it with ReportLab so it is embedded in every PDF (works on any PC).

### 7. API tests for byte responses

- **Meaning:** a PDF test can only check what is cheap and stable: status 200, content type `application/pdf`, non-empty bytes starting with `%PDF`, and that a voided payment's PDF request still succeeds. The visual check (shaping, layout, A4, marks) is manual and recorded in the handover.
- **Where used:** `backend/tests/test_receipt_pdf.py`.
- **Compare:** Jest tests checking `res.headers['content-type']` and the first bytes of a buffer.

---

## C. Prerequisites

- Phase 10 is **Done**: dues generation, readings, discounts and the ledger work; tests pass; `RENTAPP_FAKE_TODAY` works.
- Internet access once to download the Noto Sans Devanagari font file (or the owner downloads it and places it under `backend/assets/fonts/`).
- `.venv` active; two-terminal dev start works.
- Backup first: `python scripts/backup_dev.py`.

---

## D. Environment preparation

| Step | Folder | Command | Expected |
|---|---|---|---|
| 1 | `<repo>` | `.venv` active: `python scripts/check_env.py` | ALL GOOD |
| 2 | `<repo>` | `python -m pytest -q` | baseline passing |
| 3 | `<repo>` | `python scripts/backup_dev.py` | backup file printed |
| 4 | `<repo>` | `pip install reportlab uharfbuzz` | installed; Agent 2 pins both |
| 5 | any | Download `NotoSansDevanagari-Regular.ttf` (Google Fonts, OFL) + `OFL.txt` | file exists at `backend/assets/fonts/` |
| 6 | `<repo>` (terminal 1) | `python scripts/run_backend.py` | HTTPS 8443 ready |
| 7 | `apps/desktop` (terminal 2) | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens; login works |

New packages: `reportlab` and `uharfbuzz` only (backend). No desktop package, no phone change. If the font download fails, tell the owner; do not use a random font from the web.

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 11 — Payments and receipts)
Make payments real: record a payment split across one or more BS months of one agreement with allocation limits, assign receipt numbers per BS year in the same transaction, void with a reason, list and filter payment history, create advance-month dues so future months can be paid, and produce a printable A4 receipt PDF (Nepali default and English) with the landlord block, month breakdown, void watermark and duplicate mark. The first step is spike S4 (Nepali shaping). Then add the matching desktop screens (Payments page, record payment, payment detail, receipt opening).

Requirements covered: PAY-01..05, RENT-04, RENT-05, CHG-02 (verified), AGR-02 (past dues stay payable), USR-03, D-12, D-15, D-22, S4. No phone screens or sync or review items (Phase 14), no dashboard/reports/exports (Phase 15), no Nepali UI translation (Phase 12), no BS day picker or AD switch (Phase 13), no payment methods other than cash, no editing payments, no refunds, no deposit handling.

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §5.3 (payments, payment_allocations, receipt_counters), §5.4 (ledger and allocation rule), §5.5 (receipt numbering), §6.2 (payments endpoints), §14 spike S4
- docs/REQUIREMENTS.md: PAY-01..05, RENT-04, RENT-05, CHG-02, AGR-02, business rules 5, 6, 7, 8, 10, 11
- docs/DECISIONS.md: D-12, D-15, D-19, D-22, D-27, W-03, W-07, W-08, W-10, W-11
- docs/GLOSSARY.md: sections 4 (payments and money), 8 (months), 9 (receipt headings)
- docs/phases/PHASE_11_PAYMENTS_RECEIPTS.md sections B and F

Assumed state: Phases 0–10 Done. Migrations 0001..0003 applied. Tables include rent_dues, meter_readings, discounts; services/dues.py with ledger items, ensure_dues, due_detail (allocations query already written but empty); services/clock.py today_ad() and RENTAPP_FAKE_TODAY; rentcore.bs_calendar; desktop Dues page, due detail, agreement ledger; api_client.py and labels.py. NEPALI UI strings are not in the desktop yet. receipt_counters, payments, payment_allocations tables do not exist yet.

## 3. Allowed dependencies (exact list, no others)
- Backend: reportlab and uharfbuzz (latest stable; install into .venv, pin both with == in requirements.txt). These are allowed ONLY if spike S4 passes (see §4 step 0). Do not install WeasyPrint, fpdf, xhtml2pdf, or any other PDF/HTML package. Pillow is already present from Phase 8 (qrcode) and may be used if ReportLab needs it; state that in the handover.
- Desktop: none new.
- Font: Noto Sans Devanagari Regular (OFL) committed at backend/assets/fonts/NotoSansDevanagari-Regular.ttf with backend/assets/fonts/OFL.txt. If it is not present, ask the owner to supply it; do not download an unverified font or use a system font.

## 4. Files to create or modify

### Step 0 — spike S4 (do this first, before writing payment code)
- scripts/spike_pdf.py (temporary): draw the sentence "मासिक भाडा संकलन प्रतिवेदन, क्षेत्र, त्रुटि, श्रीमती" on an A4 page using ReportLab + uharfbuzz shaping + the embedded font; write spike_s4.pdf. Open it yourself and check the conjuncts and matras; also check it opens on another PC and when printed. Record PASS/FAIL and what you saw. Delete the script and spike_s4.pdf afterwards.
- If PASS: continue. If FAIL: stop and report to Agent 1 with the sample and evidence; do not install a fallback library or switch to English-only receipts without a decision.

### Backend — migration and models
Modify backend/app/db/models.py: add Payment (id, client_uuid String(36) nullable unique, receipt_no String(20) unique not null, bs_receipt_year SmallInteger not null, receipt_seq Integer not null, agreement_id FK agreements.id not null, payment_date_ad Date not null, total_amount Numeric(12,2) not null, method String(10) not null default 'cash' CHECK in ('cash'), note Text nullable, received_by FK users.id not null, created_by_device_id FK devices.id nullable, recorded_offline Boolean default false, voided_at nullable, voided_by FK users.id nullable, void_reason Text nullable, created_at/updated_at), PaymentAllocation (id, payment_id FK payments.id not null, rent_due_id FK rent_dues.id not null, amount Numeric(12,2) not null CHECK amount > 0; UniqueConstraint(payment_id, rent_due_id) named), ReceiptCounter (bs_year SmallInteger PK, last_seq Integer not null default 0). Indexes per ARCHITECTURE §5.6. Relationships: Payment.allocations, Payment.agreement, Payment.receiver (users), PaymentAllocation.rent_due. No cascade deletes.
Create backend/app/migrations/versions/0004_payments_receipts.py: upgrade creates receipt_counters, payments, payment_allocations + indexes + named constraints; downgrade drops them in reverse order. Never edit 0001..0003.

### Backend — services
Create backend/app/services/payments.py:
- next_receipt_number(session, payment_date_ad) -> (bs_year, seq, receipt_no): bs_year = rentcore.bs_calendar.ad_to_bs(payment_date_ad).year; lock the receipt_counters row for bs_year (SELECT ... FOR UPDATE), create it with last_seq 0 if missing (handle the insert race via savepoint + retry select), seq = last_seq + 1, receipt_no = f"{bs_year}-{seq:04d}", update last_seq. Caller commits.
- create_payment(session, agreement_id, payment_date_ad, allocations: list[{rent_due_id, amount}], note, user, today_ad=None) -> Payment:
  * agreement exists (404 AGREEMENT_NOT_FOUND); may be active or terminated (past dues stay payable, AGR-02); ensure_dues already ran.
  * payment_date_ad is a date; if > today_ad() -> 400 PAYMENT_DATE_IN_FUTURE.
  * allocations list not empty (schema); amounts > 0 (schema); no repeated rent_due_id -> 400 DUPLICATE_ALLOCATION.
  * lock all due rows of the given ids in ascending id order (SELECT ... FOR UPDATE). Every due must exist and belong to this agreement -> 404 DUE_NOT_FOUND / 400 ALLOCATION_DUE_NOT_IN_AGREEMENT. For each: recompute its balance now (billed − non-void discounts − non-void allocations); amount > balance -> 409 ALLOCATION_EXCEEDS_BALANCE with params {month: "<MonthName> <bs_year>", balance: "4000.00", amount: "..."} (use rentcore.rules.check_allocation for the rule; map its codes: allocation_not_positive -> 400 ALLOCATION_NOT_POSITIVE, allocation_exceeds_balance -> 409 ALLOCATION_EXCEEDS_BALANCE — raise the UPPER_CASE API code with params).
  * total = sum of allocations (to_money); method "cash"; received_by = user.id; note trimmed, <= 500 chars; insert Payment with client_uuid=None, recorded_offline=False, created_by_device_id=None; insert PaymentAllocation rows; assign receipt number (next_receipt_number); commit; return payment id.
  * The client does NOT send a total; if it does, extra fields are forbidden by the schema (422).
- void_payment(session, payment_id, reason, user) -> payment detail: 404 PAYMENT_NOT_FOUND; already voided -> 409 PAYMENT_ALREADY_VOIDED; reason 1..300 required; set voided_at (UTC now), voided_by, void_reason (trimmed). Number and allocations stay. One transaction.
- list_payments(session, tenant_id=None, agreement_id=None, bs_year=None, bs_month=None, date_from=None, date_to=None, q=None, include_void=True): filters; BS month filter -> AD range [bs_month_start(y,m), bs_month_end(y,m)] for payment_date_ad (bs_year alone -> BS year start Baishakh 1 .. Chaitra end); q matches receipt_no contains (case-insensitive; also allow the digits only); include_void default True (PAY-05); order payment_date_ad desc, id desc; limit 100 rows; return {items: [{id, receipt_no, payment_date_ad, payment_date_bs {year,month,day}, tenant_id, tenant_name, agreement_id, unit_label, property_name, total_amount, method, is_void, voided_at, void_reason}], total (total matching rows, may exceed items when capped — add a note field "limited": true when capped)}.
- payment_detail(session, payment_id, today_ad=None) -> {id, receipt_no, payment_date_ad, payment_date_bs, bs_receipt_year, bs_label_en, bs_label_ne, agreement_id, tenant {id, full_name, phone}, unit {id, label}, property {id, name}, total_amount, method, note, received_by_name, recorded_offline, created_by_device_name (or null), created_at, is_void, voided_at, voided_by_name, void_reason, allocations: [{rent_due_id, bs_year, bs_month, month_label_en, month_label_ne, due_date_ad, rent_amount, electricity_amount, water_amount, waste_amount, opening_applied, electricity_enabled, reading_pending, meter_reading_id, discounts_total (before this payment? show current non-void total), paid_before_this_payment (non-void allocations excluding this payment), paid_on_this_receipt (this payment's allocation amount), balance_after_this_receipt (current balance after this payment and discounts; for a voided payment show the current balance with a note), amount}]}. Keep it readable: the receipt builder computes its own numbers from the due + allocations state; payment_detail exposes the same fields so the desktop detail screen shows what the receipt shows. State your shape in the handover.
- receipt_context(session, payment_id, lang) -> dict with everything the PDF builder needs: payment, tenant, unit, property, landlord (from app_settings: landlord_name, landlord_address, landlord_phone — blank strings if unset), lines (one per allocation: month label in lang, rent, electricity + units + rate (or "reading pending" if no reading; for the receipt use the values as they stand now), water, waste, opening_applied (show only if non-zero; label + amount, negative shown as "Advance credit applied"), discount total (only if > 0), paid_on_this_receipt, balance_after (current balance after all non-void payments; for a voided payment show the current balance), note), total_amount, method, received_by_name, is_void, date_bs (formatted YYYY-MM-DD BS), date_ad ISO, lang.
Create backend/app/services/advance.py or add to services/dues.py:
- create_advance_due(session, agreement_id, bs_year, bs_month, today_ad=None) -> (due, created: bool): agreement exists (404); must be active (409 AGREEMENT_NOT_ACTIVE); month valid BS range (400 BS_DATE_OUT_OF_RANGE); month must be after the current BS month (400 ADVANCE_MONTH_NOT_FUTURE) and not more than 12 months after the current BS month (400 ADVANCE_TOO_MONTH_FAR: use code ADVANCE_MONTH_TOO_FAR); must not be before the start month (400 BS... use READING-like code: ADVANCE_BEFORE_START not expected since future; keep simple); not beyond a fixed start? then ensure_due(agreement, y, m, today_ad) (creates with the normal rules; if the due already exists return it with created=false). One transaction. Route returns 201 when created, 200 when it already existed: {created, due: ledger item}.
Create backend/app/pdf/__init__.py, backend/app/pdf/fonts.py (register the bundled Noto Sans Devanagari with ReportLab; shaping helper using uharfbuzz — a function shape_text(text, font_path) or the ReportLab shaping callback that uharfbuzz docs/examples provide for Devanagari; keep it in one place so the Phase 15 reports reuse it), backend/app/pdf/receipt.py (build_receipt_pdf(context) -> bytes using ReportLab canvas or platypus; A4; labels NE/EN from a private dict in this module keyed by lang (Nepali default per PAY-04/D-22; GLOSSARY §9 words; English: RENT RECEIPT, Receipt No, Date, Landlord, Address, Phone, Tenant, Property/Unit, Month, Rent, Electricity (units × rate), Water, Waste, Opening balance, Discount, Paid now, Balance, Total paid, Method: Cash, Received by, VOID, DUPLICATE); money formatted with rentcore.money.format_money(amount, lang) — Nepali lakh grouping; whole rupees without decimals; voided payment: grey/red "VOID / अमान्य" watermark diagonally and a line under the title; mark=duplicate adds "प्रतिलिपि / DUPLICATE" near the title; no logo, no signature line; footer with page text optional). All shaping through the one helper.
Create backend/app/schemas/payments.py (PaymentCreate with allocations [AllocationCreate]; model_config extra="forbid"; amount > 0; note <= 500), advance.py (AdvanceDueCreate), and any discount/void schemas reuse pattern.
Create backend/app/api/payments.py (routes below). Modify backend/app/main.py (mount router). Modify backend/app/services/dues.py due_detail(): allocations list now real: [{payment_id, receipt_no, payment_date_ad, amount, is_void, void_reason}] ordered by payment date, id (all allocations incl. voided, marked). Confirm ledger item paid_total uses non-void allocations only.
Modify docs: API_DOCUMENTATION.md (all new routes, shapes, errors), DATABASE_SCHEMA.md (three new tables), DEVELOPMENT_SETUP.md (receiptlab/uharfbuzz pinned versions; the bundled font path and licence; where desktop saves receipt PDFs), TROUBLESHOOTING.md, CHANGELOG.md, requirements.txt, README.md if commands change.

Endpoint contract (all under /api/v1, auth required, money as 2-decimal strings, dates ISO AD):
- POST /payments {agreement_id, payment_date_ad, allocations:[{rent_due_id, amount}] (1..12 items), note?} -> 201 payment detail. Errors: PAYMENT_DATE_IN_FUTURE 400, DUPLICATE_ALLOCATION 400, ALLOCATION_DUE_NOT_IN_AGREEMENT 400, DUE_NOT_FOUND 404, AGREEMENT_NOT_FOUND 404, ALLOCATION_NOT_POSITIVE 400, ALLOCATION_EXCEEDS_BALANCE 409 {month, balance, amount}, VALIDATION_ERROR 422.
- GET /payments?tenant_id=&agreement_id=&bs_year=&bs_month=&from=&to=&q=&include_void=true -> list shape above.
- GET /payments/{id} -> payment detail; 404 PAYMENT_NOT_FOUND.
- POST /payments/{id}/void {reason (1..300 required)} -> 200 payment detail; 404; 409 PAYMENT_ALREADY_VOIDED; 422 missing reason.
- GET /payments/{id}/receipt.pdf?lang=ne|en (default ne; anything else 422 or falls back ne — choose 422) &mark=duplicate (optional flag "1"/"true") -> 200 application/pdf, Content-Disposition inline; filename="<receipt_no>.pdf" (add "_duplicate" when marked); 404 PAYMENT_NOT_FOUND. Works for voided payments (VOID mark). lang=en must not require shaping but goes through the same builder.
- POST /agreements/{id}/advance-due {bs_year, bs_month} -> 201 {created: true, due} or 200 {created: false, due}; errors ADVANCE_MONTH_NOT_FUTURE 400, ADVANCE_MONTH_TOO_FAR 400, AGREEMENT_NOT_ACTIVE 409, AGREEMENT_NOT_FOUND 404, BS_DATE_OUT_OF_RANGE 400.
Extend the central RuleViolation→HTTP table with the new codes (allocation codes map to the uppercase API codes as listed; record the final table in the handover). Confirm the Phase 10 ledger totals now reflect payments (and ignore voided payments) with a test.

### Desktop (apps/desktop)
Create:
- src/views/payments_view.py — Payments page (replaces the placeholder in shell_view): filter bar (tenant search field + dropdown of active/former tenants or a simple searchable dropdown; BS year dropdown 2070..2100 optional + BS month dropdown optional; date from/to using the Phase 9 AD date field component labelled "(AD)"; receipt number search field; Include voided checkbox default on; Apply/Clear), table: Receipt No, Date (AD), Tenant, Unit, Total, Status (Paid / VOID); totals row (sum of shown non-void rows, note when capped at 100); click row -> payment detail; top-right "Record payment" button.
- src/views/record_payment_view.py (full page or large dialog; choose one and state it) — tenant chooser (search, picks a tenant with at least one agreement having open dues; if the tenant has no open dues show an empty-state message), agreement shown (active agreement; if the tenant has only terminated agreements with unpaid dues, allow choosing the agreement from a list with its unpaid months — AGR-02 says past dues stay payable; implement this chooser), open dues table: Month (BS label from API), Bill, Already paid, Balance, checkbox, amount field (numeric; prefilled with balance when ticked), "Full" quick button per row; "Add advance month" button -> POST advance-due for the next BS month after the latest unpaid/current month (repeatable up to 12 months ahead; errors shown), adding the new row; payment date (AD picker, default today), note field; live Total = sum of ticked amounts (validate against balance client-side for friendliness only — server is authority); Save -> POST /payments; on success show a result dialog with the receipt number and buttons "Open receipt (PDF)" (calls the same PDF open helper with mark none), "New payment" (reset form), "Close" (back to Payments list refreshed). Map server errors inline: ALLOCATION_EXCEEDS_BALANCE (month + balance), PAYMENT_DATE_IN_FUTURE, DUPLICATE_ALLOCATION, ALLOCATION_NOT_POSITIVE, DUE_NOT_FOUND, VALIDATION_ERROR (params fields).
- src/views/payment_detail_view.py or dialog — fields from GET /payments/{id}: receipt no (large), date (AD + BS label), tenant, property/unit, allocation table (month, breakdown lines, paid on this receipt, balance after), total, method "Cash", received by, note; void banner when voided (by, when, reason); buttons: Print receipt, Reprint (duplicate), Void payment (only when not voided), Close.
- src/services/receipts.py (desktop helper): get_receipt_bytes(payment_id, lang="ne", duplicate=False) via api_client; save to the app data folder receipts/<receipt_no>.pdf or <receipt_no>_duplicate.pdf; open with os.startfile on Windows (guard with a try/except and show the saved path when opening fails). Never use floats; format money only for on-screen display.
- src/components/money_text.py if not already present (display money using the desktop's existing format; do not send formatted text to the API).
Modify:
- src/views/shell_view.py — render Payments page in place of the Payments placeholder; add "Record payment" entry point; keep Dashboard and Reports placeholders.
- src/views/due_detail_dialog.py — allocations now shown with receipt number, date, amount, voided flag; add "Record payment" button (opens record payment with the due's agreement and that due ticked at its balance).
- src/views/agreement_detail_view.py or agreement_ledger_section.py — add "Record payment" per month row / header; show paid amounts.
- src/views/dues_view.py — row action "Record payment" (optional, simple).
- src/api_client.py — methods: create_payment(payload), list_payments(params), get_payment(id), void_payment(id, payload), get_receipt_pdf(id, lang="ne", duplicate=False) returning bytes, create_advance_due(agreement_id, payload). Binary response handling must not decode as text.
- src/labels.py — new strings and error-code messages (EN only; keep structure for Phase 12).
Behaviour: API calls off the UI thread; after save/void refresh the list and balances; "Print receipt" sends no mark, "Reprint (duplicate)" sends mark=duplicate (D-27: the button chooses the mark; no print counter is stored); receipt language: default "ne" (PAY-04); add a small selector "Receipt language: Nepali / English" in the payment detail or before printing (both must work after S4; if English is chosen the PDF uses English labels). Do not compute receipt numbers or balances on the desktop for saving.

## 5. Out of scope — do not build
Phone screens, sync, review items, offline queue, client_uuid use (Phase 14 — keep the column nullable and unused; the sync work sets it); dashboard, reminders, reports, PDF/XLSX reports (Phase 15; only the shared font/shaping helper is prepared); Nepali UI translation of the desktop (Phase 12); full BS day picker / AD switch (Phase 13); payment methods other than cash; editing payments or allocations (void only); refunds or overpayment credit (RENT-07 out of v1; RENT-05 forbids excess); receipts saved on disk by the server; email/printing directly from the server; deposit handling; deleting anything; new packages beyond reportlab + uharfbuzz; changes to migrations 0001..0003; changes to rentcore money/rules/bs_calendar semantics (you may add a small pure helper to rentcore only if it is clearly general and tested — prefer keeping PDF code in backend).

## 6. Tests (backend/tests; rentdb_test; use the RENTAPP_FAKE_TODAY fixture from Phase 10; clean rows between tests)
test_payments.py:
- Happy path: Sita, Mangsir 2082, due bill 10,550 (rent 9000, electricity 750, water 500, waste 300, no opening); pay 10,000 -> 201, receipt_no "2082-0001" (fresh test DB; or assert sequence relative to the counter), total_amount "10000.00", balance 550.00, status partly_paid; pay 550 -> receipt "2082-0002", balance 0.00, status paid. Allocation rows stored with the right due ids and amounts.
- Split payment: one payment allocating 6,000 to month A (balance 10,550) and 3,000 to month B -> both balances reduced, total 9,000.00, one receipt number.
- Advance month: POST /agreements/{id}/advance-due for the next BS month -> 201 created; again -> 200 created false, same due id; due rules applied (rent in force, water/waste copy, electricity pending); paying it works (RENT-04: "paying next month now marks next month paid, current month unaffected"). ADVANCE_MONTH_NOT_FUTURE for the current/previous month; ADVANCE_MONTH_TOO_FAR beyond 12 months ahead; terminated agreement -> 409 AGREEMENT_NOT_ACTIVE.
- Limits: allocation > balance -> 409 ALLOCATION_EXCEEDS_BALANCE with params month/balance; allocation equal to balance -> OK; 0 or negative amount -> 422 (schema) or 400 ALLOCATION_NOT_POSITIVE via rentcore (state which, test it); due of another agreement -> 400 ALLOCATION_DUE_NOT_IN_AGREEMENT; same due twice -> 400 DUPLICATE_ALLOCATION; empty allocations -> 422; unknown due -> 404; unknown agreement -> 404; payment date tomorrow -> 400 PAYMENT_DATE_IN_FUTURE; payment date today or in the past -> OK; past payment in a previous BS year gets that year's receipt number and does not consume the current year's counter.
- Receipt numbering: consecutive numbers within a BS year; new BS year restarts at 0001 (use fake today or past dates across a BS year boundary); voided number is never reused and the next payment takes the next number; two reads of the counter never return the same number (single-threaded test with two sequential payments suffices; optional two-thread test on MySQL: both payments save, numbers distinct and consecutive).
- Void: 200; voided_at/by/reason set; balances restored to before the payment; status recomputed; second void -> 409 PAYMENT_ALREADY_VOIDED; reason missing -> 422; receipt number and allocations remain; list shows the row marked void; include_void=false hides it; include_void default includes it.
- History filters: tenant_id, agreement_id, BS month (payment dates inside that BS month only), from/to, q by receipt number fragment, ordering newest first, limit 100 with limited flag if more.
- Payment detail shape: includes breakdown, received_by_name, void info, dates BS+AD labels.
- Concurrency (optional on MySQL): two threads paying the full balance of the same due at once -> exactly one succeeds, the other gets 409 ALLOCATION_EXCEEDS_BALANCE; state if skipped.
- Ledger/due detail updated: paid_total includes non-void allocations; a voided payment is excluded; discounts still counted; CHG-02 verified end to end: bill 10,550, pay 5,000 -> balance 5,550.
- Auth required on every new route (401).
test_receipt_pdf.py:
- GET receipt.pdf for a valid payment -> 200, content-type application/pdf, body starts with b"%PDF", length > 1000; Content-Disposition contains the receipt number.
- mark=duplicate accepted; lang=en works; lang=xx -> 422; unknown payment -> 404; voided payment PDF -> 200 (VOID mark is visual; check bytes only).
- Receipt builder unit test (no HTTP): receipt_context for a payment with all charges and a discount contains the expected lines and totals; running with lang ne uses the Nepali labels dict and with en the English one; money strings formatted with rentcore.money.format_money (e.g. "रु. 10,550" / "Rs 10,550"); no exception when landlord settings are missing (blank fields).
- Manual visual check (record in handover): open the PDF for Sita's Mangsir payment: A4, Nepali labels, receipt number, BS+AD date, landlord block, tenant, property/unit, month line with breakdown, total, Cash, received by, no logo, no signature line; reprint shows प्रतिलिपि / DUPLICATE; a voided payment shows VOID / अमान्य; English version all English labels; Devanagari shaped correctly (same sentence test as S4 plus real names "सीता शर्मा", "घर १"? use "घर 1" with Western digits: "सीता शर्मा", "फ्ल्याट 2B", "मंसिर 2082").
Run: python -m pytest -q from the repository root — all rentcore, backend and mobile pure tests pass; paste the summary.

Manual walk (you do with dev backend + desktop; paste one line per step):
- Backend + desktop; log in; Payments page shows the empty state.
- Record payment: Sita, current BS month due (e.g. Mangsir: 10,550) -> tick, amount 10,000 -> Save -> receipt number shown (e.g. 2082-0001 on fresh data), balance 550, status Partly paid. Open receipt: PDF saved under the receipts folder and opened; check the layout list above.
- Reprint (duplicate) -> file `..._duplicate.pdf` with the duplicate mark.
- Record payment again: 550 for the same month -> status Paid, receipt 2082-0002.
- Split payment: create/have a second month due (Hari or Sita with RENTAPP_FAKE_TODAY next month): one payment 5,000 + 3,000 across two months -> one receipt, both balances reduced.
- Advance payment: Record payment -> Add advance month -> next BS month appears (electricity pending) -> pay its balance -> next month shows Paid, current month unaffected.
- Over-payment attempt: enter 9,999 on a 550 balance -> inline message with the month and balance; server also refuses.
- Void: open payment 2082-0001 -> Void with reason "wrong entry" -> balances restored (550 back), list shows VOID, number kept; open its receipt -> VOID mark; next payment gets 2082-0003 (number not reused).
- History filters: tenant, BS month, date range, receipt fragment ("0002"), Include voided on/off.
- Close and restart the backend; data persists; receipt numbers continue (no repeats after restart).
- Update docs; commit with message "Phase 11: payments, receipt numbering, voiding and receipt PDF (API + desktop)"; working tree clean; report migration 0004 output for rentdb_dev (after a backup) and the downgrade/upgrade round trip on rentdb_test; commit the font + OFL.txt.

## 7. Acceptance criteria (Agent 1 will check each)
- Spike S4 result recorded (PASS/FAIL, evidence); if PASS, receipt PDF uses ReportLab + uharfbuzz shaping with the embedded Noto Sans Devanagari font and the single shaping helper; Nepali default, English supported; no other PDF library installed.
- Migration 0004 creates the three tables per ARCHITECTURE §5.3; earlier migrations untouched; downgrade works.
- create_payment does everything in one transaction with dues locked in id order and the counter locked; allocation limits enforced with the rentcore rule and the specified codes/statuses; total = sum of allocations; payment date rules; cash only; received_by from session.
- Receipt numbering per BS year with restart, no reuse, void keeps number; tested.
- Void sets audit fields, restores balances (derived), no delete; history includes voided by default and filters work; detail shape per §4.
- Advance-due rules per §4; RENT-04 tested end to end.
- Receipt PDF: layout meets D-22/PAY-04 (A4, Nepali default, landlord block, receipt no, BS+AD date, tenant, property/unit, month lines with breakdown, discount, paid, balance, total, method, received by, no logo, no signature line, VOID and duplicate marks); money formatted with rentcore (lakh grouping, no decimals for whole rupees).
- Desktop: Payments page, record payment with split and advance month, payment detail with print/reprint/void, due detail allocations, receipt file save + open; all strings in labels.py; calls off UI thread; no floats; placeholders removed for Payments only.
- Tests pass (paste summary and counts); docs updated; no Agent 1 document changed by Agent 2; commit exists; no .env or data/receipts committed.
- Decisions recorded for Agent 1: S4 outcome and the exact shapinger helper used; final error-code/status list; include_void default as implemented; receipt language default and selector; how "reprint" marks are chosen (button); any edge rule you had to decide.

## 8. Out-of-scope edits
Do not change: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, docs/phases/*, lessons/*, scripts/* (except the temporary spike script you delete), apps/mobile/*, migrations 0001..0003, packages/rentcore semantics (money/rules/bs_calendar; no new dependency in rentcore), auth/devices/pairing behaviour, settings keys (no new keys in this phase; landlord_name/address/phone already exist from Phase 6), existing Phase 9/10 endpoints except the additions listed.

## 9. Commands you may run
Repo root with .venv active: pip install reportlab uharfbuzz, pip show, python -m pytest -q, python scripts/backup_dev.py, python scripts/spike_pdf.py (temporary; delete after), python scripts/run_backend.py [--lan] (stop before finishing), alembic from backend/ for 0004 (backup first), mysql client for SHOW TABLES on rentdb_dev/rentdb_test, python scripts/check_env.py, git ... . apps/desktop: $env:RENTAPP_EXTERNAL_BACKEND="1"; flet run (stop before finishing). Do not touch rentdb; do not run flet build; do not push or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections; "none" where it applies) with exact outputs: S4 evidence and verdict, reportlab/uharfbuzz versions, pytest summary, migration 0004 output, final error-code/status list, the receipt manual-visual checklist result, manual walk result lines, and any edge rule you had to decide. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md (for example spike S4 fails, or the font cannot be obtained), stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### Recording a payment — the request path

```
Desktop Record payment (tenant, allocations, payment date, note)
  -> POST /api/v1/payments   (Bearer token)
     {agreement_id, payment_date_ad, allocations:[{rent_due_id, amount}], note}
  -> schema (Pydantic, extra fields forbidden) -> 422 VALIDATION_ERROR
  -> service.payments.create_payment(session, ...)   ONE transaction:
       1. agreement exists (active or terminated)                   else 404
       2. payment_date_ad <= today_ad()                             else 400 PAYMENT_DATE_IN_FUTURE
       3. no repeated due id                                        else 400 DUPLICATE_ALLOCATION
       4. lock due rows WHERE id IN (...) ORDER BY id FOR UPDATE
       5. every due belongs to this agreement                       else 404 / 400 ALLOCATION_DUE_NOT_IN_AGREEMENT
       6. for each: check_allocation(amount, balance(due) now)      else 409 ALLOCATION_EXCEEDS_BALANCE {month, balance}
       7. total = Σ amounts (to_money), method "cash", received_by = me
       8. receipt counter: SELECT ... FOR UPDATE (bs_year of payment date), seq+1,
          receipt_no = "2082-0001"
       9. INSERT payments + payment_allocations; UPDATE counter.last_seq
      10. COMMIT   (any error -> nothing is written; the counter does not move)
  <- 201 payment detail (receipt_no, allocations with breakdown, balances)
Desktop: shows the receipt number; dues and ledger refresh (balances are derived).
```

Why lock the due rows: two payments saved together could both read "balance 9,000" and both take 9,000. With the row lock the second waits, recomputes the balance (now 0) and is refused with `ALLOCATION_EXCEEDS_BALANCE`. Why lock the counter: two payments at the same moment would otherwise get the same receipt number; the lock makes them 0001 and 0002.

### Receipt numbering, one picture

```
payment_date_ad 2025-12-11  ->  ad_to_bs -> 2082-08-25  ->  bs year 2082
receipt_counters row (bs_year=2082): last_seq 13  ->  lock -> 14  ->  "2082-0014"
payment inserted with receipt_no "2082-0014", receipt_seq 14, bs_receipt_year 2082
counter.last_seq = 14, commit
Void later: receipt_no stays "2082-0014"; the next payment is "2082-0015".
New BS year 2083: no counter row -> create with 0 -> first payment "2083-0001".
```

### Receipt PDF — from data to bytes

```
GET /payments/12/receipt.pdf?lang=ne&mark=duplicate
   -> auth, 404 if missing payment
   -> receipt_context(session, 12, "ne"): payment + tenant + unit + property
        + landlord (app_settings landlord_name/address/phone)
        + one line per allocation: month label (नेपाली: "मंसिर 2082"), rent,
          electricity (units × rate, or "मिटर रिडिङ बाँकी"), water, waste,
          opening item, discount, paid now, balance left
        + total, method (नगद), received_by_name, is_void, date BS + AD
   -> build_receipt_pdf(context):
        ReportLab page A4; register bundled Noto Sans Devanagari;
        every Nepali string shaped with uharfbuzz (one helper in pdf/fonts.py);
        money via rentcore.money.format_money(value, lang)   e.g. "रु. 10,550"
        title भाडा रसिद; void -> "अमान्य / VOID" watermark; duplicate -> "प्रतिलिपि / DUPLICATE"
        no logo, no signature line
   -> Response(bytes, media_type="application/pdf",
               headers={"Content-Disposition": 'inline; filename="2082-0014_duplicate.pdf"'})
Desktop: api_client.get_receipt_pdf(...) -> bytes -> save under <app data>/receipts/ -> open with the system viewer.
Server stores no receipt files; every request rebuilds from the database.
```

What the receipt shows for a voided payment: the same lines, plus the VOID mark; balances are the current balances and the void reason can be printed under the total if you add a line for it (optional; keep the required lines). What it shows after a later reading correction or discount: the figures as they stand now, because it is rebuilt — the reprint is marked duplicate by the button (D-27).

### Money formatting in the PDF

- `format_money(Decimal("10550"), "ne")` → `रु. 10,550`; English → `Rs 10,550`; whole rupees have no decimals; lakh grouping is used above one lakh (`रु. 12,50,000`).
- Never build money strings with f-strings or floats inside the PDF code; call `rentcore.money.format_money`. That keeps the receipt identical to the screens.

### Error codes added in this phase

| Code | HTTP | When |
|---|---|---|
| `PAYMENT_NOT_FOUND` | 404 | Unknown payment id |
| `PAYMENT_DATE_IN_FUTURE` | 400 | Payment date after today |
| `DUPLICATE_ALLOCATION` | 400 | Same due listed twice in one payment |
| `ALLOCATION_DUE_NOT_IN_AGREEMENT` | 400 | A due that belongs to another agreement |
| `ALLOCATION_NOT_POSITIVE` | 400 | Mapped from `rentcore.rules.check_allocation` |
| `ALLOCATION_EXCEEDS_BALANCE` | 409 | Amount above the month's remaining balance (`params.month`, `params.balance`) |
| `PAYMENT_ALREADY_VOIDED` | 409 | Voiding a voided payment |
| `ADVANCE_MONTH_NOT_FUTURE`, `ADVANCE_MONTH_TOO_FAR` | 400 | Advance-due month is not after the current BS month, or more than 12 months ahead |

**Safe to change yourself:** table column widths, receipt spacing and font sizes, dialog wording, the order of a few receipt lines (keep every required field), label texts in labels.py (English now).
**Do not change without understanding:** the transaction order (lock dues → check → counter → insert → commit), the receipt-number format and the counter lock, balance checks through `rentcore.rules.check_allocation`, the void-only rule (no edits, no deletes), `receipt_no` uniqueness, the `extra="forbid"` schemas, money serialisation and the single shaping helper.

---

## G. Execution instructions

| Terminal | Folder | Command | Success |
|---|---|---|---|
| backup | `<repo>` | `python scripts/backup_dev.py` | backup file printed |
| migration | `<repo>` | `cd backend; python -m alembic upgrade head` | "Running upgrade 0003 -> 0004" |
| tests | `<repo>` | `python -m pytest -q` | all passed |
| 1 — backend | `<repo>` | `python scripts/run_backend.py` | HTTPS 8443 ready |
| 2 — desktop | `apps/desktop` | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens; login works |

Receipts are saved by the desktop under the app data folder in `receipts/` (the exact path is printed in the handover and written in DEVELOPMENT_SETUP); open the file with your PDF viewer.

Walk-through to repeat yourself:
1. Payments page → Record payment → choose Sita → the open due for the current BS month shows (e.g. Mangsir 2082: bill 10,550) → tick it, amount 10,000 → Save. A success box shows the receipt number (e.g. `2082-0001` on fresh data); the Dues page now shows balance 550 and status Partly paid.
2. Open that payment → Print receipt: the PDF is saved and opens. Check: A4, Nepali labels, receipt number, BS and AD dates, landlord name/address/phone from Settings, tenant, property and unit, the month line with rent / electricity (units × rate) / water / waste, total, Cash, received by, no logo, no signature line; Devanagari joins and signs sit correctly.
3. Reprint (duplicate) → the file name ends `_duplicate.pdf` and the page carries the duplicate mark.
4. Pay the remaining 550 → status Paid, receipt `2082-0002`. Try typing 9,999 against a 550 balance → refused with the month and balance shown.
5. Split payment: set `RENTAPP_FAKE_TODAY` to a date in the next BS month and restart the backend so two months are open; one payment with 5,000 on the older month and 3,000 on the newer → one receipt, two allocations, both balances reduced.
6. Advance payment: Record payment → Add advance month → the next BS month appears with electricity "pending" → pay its rent → the next month shows Paid and the current month is untouched.
7. Void: open `2082-0001` → Void payment, reason "wrong entry" → the 550 balance is back, the list shows VOID, the number stays; the receipt PDF now carries the VOID mark; the next new payment is `2082-0003`.
8. History filters: tenant, BS month, date range, receipt fragment ("0002"), Include voided off/on.
9. Restart the backend and the desktop; receipt numbers continue without repeats.

Clearing the demo date: `Remove-Item Env:RENTAPP_FAKE_TODAY` in the backend terminal, then restart.

**Common errors and fixes**

| What you see | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: reportlab` / `uharfbuzz` | Not installed in `.venv` | Activate `.venv`, `pip install -r requirements.txt`, restart backend |
| PDF text shows boxes or broken vowel signs | Font not embedded or shaping helper not used | Use the bundled Noto Sans Devanagari through the single shaping helper; report if the helper is bypassed |
| `FileNotFoundError: NotoSansDevanagari-Regular.ttf` | Font file missing | Put the font and `OFL.txt` at `backend/assets/fonts/` |
| Receipt opens but Devanagari is missing on another PC | Font was referenced from the system, not embedded | Embed the bundled font in the PDF (ReportLab registers the TTF file for every PDF) |
| `409 ALLOCATION_EXCEEDS_BALANCE` although the screen showed a bigger balance | Another payment/discount changed the month after the screen loaded | Close the form, reopen the payment form (fresh balances), retry |
| Receipt number repeats or jumps | Counter lock or transaction wrong | Check `next_receipt_number` is inside the same transaction with `FOR UPDATE`; never format a number from `max(receipt_no)` |
| `PAYMENT_DATE_IN_FUTURE` | Picked tomorrow, or the fake-today date is behind the picked date | Use today or earlier, or change `RENTAPP_FAKE_TODAY` |
| Desktop freezes while the PDF is fetched or opened | API call on the UI thread | Report as defect; follow the off-thread pattern |
| `405`/`404` on `/advance-due` | Wrong route path (singular/plural) | Use `POST /api/v1/agreements/{id}/advance-due` |
| Receipt file not found after clicking Print | Save/open failed silently | Show the saved path in a snackbar/message; check the receipts folder under the app data folder |

---

## H. Testing and verification checklist

**Automated**
- [ ] `python -m pytest -q` from `<repo>`: all tests pass (rentcore + backend + mobile pure tests); paste the summary and new-test count.
- [ ] Tests prove: allocation limits and split payments; advance-month dues; receipt numbering sequence, per-year restart, no reuse after void; void restores balances and keeps the number; history filters; payment detail shape; receipt PDF bytes/content-type/404/422; auth on each new route.

**Spike S4 (record in handover)**
- [ ] Test sentence rendered with ReportLab + uharfbuzz + embedded Noto Sans Devanagari: conjuncts and matras correct (क्षेत्र, त्रुटि, श्रीमती), opens on another PC / prints. Verdict PASS or FAIL recorded.

**Functional (desktop)**
- [ ] Record a payment for one month (full and partial); balances and statuses update; receipt number issued.
- [ ] Split payment across two months of one agreement; one receipt, two allocation lines.
- [ ] Advance payment: add a future month, pay it; that month is Paid; the current month is unchanged.
- [ ] Receipt PDF (Nepali default): A4, all D-22 fields, Devanagari correct, amount formatting (e.g. `रु. 10,550`); English version works; reprint shows the duplicate mark.
- [ ] Void with reason: balances restored; list shows VOID; receipt shows the VOID mark; next number not reused.
- [ ] Payment history filters: tenant, BS month, date range, receipt fragment, include voided on/off; detail shows allocation breakdown and who received the cash.
- [ ] Due detail (Dues page / agreement ledger) shows the payment allocations with receipt numbers.

**Negative**
- [ ] Over-payment (more than a month's balance) → refused, server message names the month and balance.
- [ ] Payment date in the future → refused.
- [ ] Same month twice in one payment → refused.
- [ ] Void twice → refused; void with empty reason → refused.
- [ ] Advance month in the past/current → refused; more than 12 months ahead → refused.
- [ ] `GET /payments` or `POST /payments` without a token → 401.
- [ ] A payment id that does not exist → 404 on detail, void and receipt.

**Regression**
- [ ] Phase 10 screens still work: Dues page, readings, corrections, discounts, rent change conflict when a payment exists.
- [ ] Phase 9 screens still work; a terminated agreement's old dues can still be paid (AGR-02).
- [ ] Desktop login/settings/devices work; phone (Phase 8) still logs in and stays on its home screen.
- [ ] `python scripts/check_env.py` ALL GOOD; `python scripts/backup_dev.py` works; back up after this phase and keep the file.
- [ ] `git status` clean; Phase 11 commit present; font + OFL.txt committed; no `.env`, receipts folder, PDF sample or database files committed.

---

## I. Completion gate

- [ ] Section H ticked with evidence (automated summary, S4 evidence, visual receipt checklist, manual walk notes).
- [ ] Handover has all 10 sections plus: S4 PASS/FAIL and the shaping helper used; pinned reportlab/uharfbuzz versions; migration 0004 output; final error-code/status list; the include_void default and receipt-language handling as implemented; the extra edge rules you decided.
- [ ] Agent 1 verifies: payment transaction (locks, limits, counter, commit); receipt numbering rules; void-only; advance rules; receipt PDF layout vs D-22/PAY-04 and money via rentcore; API contract per prompt §4; tests listed in §6; no float money; no DELETE; no extra packages; migrations 0001..0003 untouched.
- [ ] Desktop: Payments page real (placeholder gone), record/detail/void, receipt open, due detail allocations; all strings in labels.py; calls off the UI thread; Dashboard/Reports remain placeholders.
- [ ] Local commit exists; Agent 1 verdict DONE; PHASE_PROGRESS updated; S4 result noted in DECISIONS.md by Agent 1 (D-15 accepted).
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. Why must the chosen due rows be locked before the balance check, and why in id order?
2. Two payments for the same BS year are saved at the same instant. How do they still get different receipt numbers with no gap?
3. A payment was entered for the wrong tenant. What do you do, what happens to its receipt number, and why not edit or delete it?
4. Sita's Mangsir bill is 10,550. She pays 10,000. What are the balance, the status and the receipt number (fresh BS year 2082), and what happens when she pays the rest?
5. How do you record September's rent in August, when the month's due row does not exist yet?
6. Why does the receipt PDF go through uharfbuzz shaping, and what would go wrong without it?
7. The desktop shows "Reprint (duplicate)". How does it decide to add the duplicate mark, and why does the server not need a "printed" counter?

Self-check answers:
1. Without the lock, two requests could read the same balance and both allocate it. Locking the rows in id order makes the second wait, then re-read the new balance and get `ALLOCATION_EXCEEDS_BALANCE`; a fixed order avoids deadlocks between payments touching the same months in different orders.
2. Both transactions lock the one `receipt_counters` row for that BS year with `SELECT … FOR UPDATE`; the second waits for the first to commit, then reads the new `last_seq` and takes the next number. No gap, no repeat.
3. Void the payment with a reason (and re-record it for the right tenant). The receipt number stays on the voided row and is never reused; the record is kept for the audit trail (who voided, when, why). Editing or deleting would hide what really happened and break the number sequence.
4. Balance 550, status partly_paid, receipt `2082-0001` (first payment of BS 2082). Paying 550 gives balance 0, status paid, and the next receipt number `2082-0002`.
5. Create the future month's due first with `POST /agreements/{id}/advance-due` (the desktop's "Add advance month" button); it uses the normal due rules (rent in force, water/waste, electricity pending). Then allocate the payment to that due in the same payment; the current month is unaffected.
6. Devanagari text needs shaping so vowel signs and conjuncts sit in the right place; without shaping you get misplaced signs or boxes. Embedding the font makes it look the same on another PC.
7. D-27: the duplicate mark is chosen by the button the operator presses ("Print" sends no mark, "Reprint (duplicate)" sends `mark=duplicate`). The server rebuilds the receipt from current data on every request, so there is nothing to count; if a printed copy is lost, the operator reprints with the mark.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** S4 result with evidence; reportlab/uharfbuzz versions; test summary and new-test count; migration 0004 output; final error-code/status list; the receipt visual checklist result (Nepali and English); the manual walk notes (payment, split, advance, void, reprint); any edge rule you decided; where the desktop saves receipt PDFs.

**Files to preserve and pass forward:** `backend/app/services/payments.py`, `backend/app/pdf/` (fonts + shaping helper + receipt builder), `backend/assets/fonts/Noto Sans Devanagari` + `OFL.txt`; migration `0004_payments_receipts`; desktop Payments views, record-payment form, payment detail, receipt helper; `docs/API_DOCUMENTATION.md`, `docs/DATABASE_SCHEMA.md`, `docs/DEVELOPMENT_SETUP.md`; dev data.

**What Phase 12 needs from you:** every new desktop string is in `labels.py` (English) with a clear key; the Nepali month labels and receipt label words already exist as data (bs_calendar month names, the receipt labels dict) so the translation phase can move them into the shared catalogue; the error-code list is final. Phase 12 adds the Nepali/English catalogue for all screens, messages, receipts and reports, confirms the six glossary words with the owner, and adds the language switch (no restart). Phase 13 then verifies the calendar fully (spike S5) and adds the BS day picker and AD switch.
