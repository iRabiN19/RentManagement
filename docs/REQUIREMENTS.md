# Rent Management Application — Requirements Register

Version: 1.0 (agreed after the requirements interview, 27 December 2026)
Owner: Project owner (you) · Maintained by: Agent 1 (planner/teacher)
Status: Agreed for v1 planning. Minor open points are listed in section 6.

---

## 1. Summary of agreed scope

| Topic | Agreed decision |
|---|---|
| Properties | Your own properties only. No owner accounts. |
| Scale | 1–3 properties, fewer than 10 rental units today. Design must handle up to ~30 units without redesign. |
| Units | Whole flats, houses or shops. One tenant per unit. |
| Agreements | Open-ended (until the tenant leaves with notice). No end date. |
| Rent due day | A fixed BS day of each BS month (e.g. "5 गते"). Default from Settings; can differ per agreement. |
| Rent cycle | BS months (Baishakh … Chaitra). |
| Security deposit | Single recorded amount paid. No refund/deduction tracking in v1. |
| Payments | Cash only. Partial payments and advance payments happen regularly. You choose which month each payment is for. |
| Other charges | Per agreement: electricity (metered), water (fixed monthly), waste (fixed monthly). Any combination, ticked per agreement. Electricity = (new units − old units) × rate; one flat rate in Settings (default Rs 15), saved with each reading. All charges join the same monthly bill as rent. |
| Late fees | None. Discounts/waivers are allowed for a specific month with a reason. |
| Rent increases | Supported: change rent from a chosen BS month. Older months keep the old rent. |
| Starting data | Existing tenants can be added with an opening balance (owed or paid ahead). |
| Expenses | Out of scope for v1 (database designed so it can be added later). |
| Language | Nepali and English. Default: Nepali. One-tap switch. |
| Digits | Nepali labels and month names. Western digits for all numbers and money. |
| Dates | BS shown by default; AD available. Database stores Gregorian (AD) dates. |
| Users | 2–4 named users, each with own login and full access. Every entry records who made it. |
| Phones | 2–4 Android phones paired to one PC. |
| Phone offline | Must view tenant dues, record payments and enter electricity readings offline. No adding/editing properties, tenants or agreements on the phone. |
| Sync | Only at home, on the same Wi-Fi as the PC. Sync runs when the app opens and on a manual "Sync now". |
| Receipts | Numbered per payment. PDF + print. Receipt number format `2082-0001` (BS year + counter). |
| Reports | Monthly collection + outstanding list; tenant payment history; BS-year summary (Baishakh–Chaitra). Export to PDF and Excel. |
| Reminders | Rent due within N days; overdue with days count; monthly summary. In-app only (dashboard + phone home). No push notifications. |
| Backup | Automatic daily + manual "Back up now" + restore, to a folder you choose. |
| Second user rights | Same as owner. Own login. Name saved on every entry. |

---

## 2. Requirement register

Priority: **M** = must have for v1, **S** = should have, **C** = could have (later).
"Depends on" lists requirement IDs or architecture items.

### 2.1 General and platform

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| GEN-01 | Windows desktop app | M | Built with Flet. Runs on Windows 10/11. Starts the local backend and opens the UI. | ARCH-01 | Double-click start opens the app and it reaches the API. |
| GEN-02 | Android app | M | Built with Flet from the same code base. Installs as APK on 2–4 phones. | ARCH-01, PAIR-01 | APK installs and opens on an Android phone. |
| GEN-03 | API-only data access | M | Apps call FastAPI over REST/JSON. MySQL listens on 127.0.0.1 only. The phone never opens a MySQL connection. | ARCH-02 | A network scan from the phone finds no MySQL port. |
| GEN-04 | Shared core package | M | One Python package holds models, validation, date logic, calculations and message catalogues. Backend and both apps import it. | ARCH-03 | A rule change in core shows on both desktop and phone after rebuild. |
| GEN-05 | Nepali + English UI | M | All labels, buttons, messages, receipts, reports in both languages. Default Nepali. | LANG-01 | Every screen has a language switch and shows no untranslated key in either language. |
| GEN-06 | BS + AD dates | M | Default display is BS. A switch shows AD. Receipts show both. DB stores AD. | CAL-01 | Date shown in BS matches the official Nepali calendar. |
| GEN-07 | Maintainable structure | M | Layered code: UI → API/service → repository → database. No SQL in UI code. | ARCH-02 | Code review in Phase 17 finds no SQL in UI files. |

### 2.2 Users, login and access

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| USR-01 | Named user accounts | M | 2–4 users. Username + password. Full access for all users. First user is created on first run. | SEC-01 | Each user logs in with own credentials. Wrong password is rejected. |
| USR-02 | Password storage | M | Passwords stored hashed (never plain text). Minimum length rule enforced. | SEC-01 | DB shows only hash. |
| USR-03 | Attribution | M | Every payment, discount, void, agreement change stores `created_by` (user) and time. | USR-01 | Payment and receipt show the user's name. |
| USR-04 | Logout and change password | M | User can log out; user can change own password (must confirm old password). | USR-01 | Actions work on desktop and phone. |
| USR-05 | Phone sign-in | M | Phone app asks the user to log in (same username/password) before recording. The UI shows who is logged in. | PAIR-01, USR-01 | Payment recorded on phone shows the logged-in user on the receipt. |
| USR-06 | Roles and permissions | C | Reserved for later. v1 has one role only. | — | — |

### 2.3 Properties and units

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| PROP-01 | Manage properties | M | Add, edit, archive a property: name, address, notes. Archived property is hidden from active lists but history kept. | DB-01 | Create/edit/archive works; archived property not in active lists. |
| PROP-02 | Units in a property | M | Add, edit, archive units: label (e.g. "Flat 1A"), type (flat / house / shop), floor (optional text), notes. | PROP-01 | Unit appears under its property. |
| PROP-03 | Unit status | M | Unit is vacant or occupied. Status changes automatically when an agreement starts or ends. Cannot manually set to opposite of reality. | AGR-01, AGR-02 | Starting an agreement makes the unit occupied; terminating frees it. |
| PROP-04 | One tenant per unit | M | A unit can have only one active agreement at a time. | AGR-01 | Starting a second agreement on an occupied unit is blocked with a clear message. |

### 2.4 Tenants

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| TEN-01 | Tenant profile | M | Name, phone, alternate phone (optional), ID type and number (optional), address (optional), emergency contact name and phone (optional), notes. | DB-01 | Can create, edit, archive a tenant. |
| TEN-02 | Tenant status and history | M | Tenant is active or former. Former tenant keeps all agreements, dues and payments visible. | TEN-01, AGR-02 | Former tenant appears under "Former tenants" and their history still opens. |
| TEN-03 | Search and find | S | Search tenants by name or phone; search units by label. | TEN-01 | Typing part of a name filters the list. |
| TEN-04 | One active agreement | M | A tenant can have only one active agreement at a time. | AGR-01 | Starting a second active agreement for the same tenant is blocked. |
| TEN-05 | Tenant photo | C | Not in v1. | — | — |

### 2.5 Rental agreements

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| AGR-01 | Start an agreement | M | Fields: tenant, unit, start date (entered in BS, stored in AD), monthly rent, rent due day (BS day 1–30, default from Settings), deposit amount paid, optional notes. | CAL-01, PROP-04, TEN-04 | Agreement starts; unit becomes occupied; tenant becomes active. |
| AGR-02 | Terminate an agreement | M | End date (BS entry), reason/notes. Unit becomes vacant, tenant becomes former (if no other active agreement). History kept. Past dues stay payable. | AGR-01 | Terminated agreement is read-only except for recording payments against old dues. |
| AGR-03 | Rent change | M | "Change rent from BS month X" with new amount and reason. Applies to month X and later. Earlier months keep old rent. History of changes visible. | AGR-01 | Changing rent from Mangsir 2082 does not change Kartik 2082. |
| AGR-04 | Opening balance | M | At agreement start, optional opening balance: direction (tenant owes / tenant paid ahead), amount, note. Shown as an item titled "Opening balance" dated at the start month. | AGR-01 | Opening "owes 1 month" shows as a due; "paid 1 month ahead" shows as credit. |
| AGR-05 | Agreement detail screen | M | Shows tenant, unit, rent, due day, start date, deposit, rent-change history, and this agreement's monthly dues and payments. | AGR-01, RENT-01 | All facts visible on one screen in both languages. |

### 2.6 Rent dues and calculations

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| RENT-01 | Monthly rent due | M | For each active agreement, a rent due for each BS month from the start month onward, created automatically when the month arrives (and for the current month when the agreement starts mid-month). Amount = rent in force for that BS month. Due date = BS day N of that BS month; for the start month only, the later of that date and the agreement start date. | CAL-01, AGR-03 | A new BS month creates one due per active agreement. A tenant starting on Mangsir 18 with due day 5 has the first due on Mangsir 18, not overdue. |
| RENT-02 | Due statuses | M | Each month shows: Unpaid, Partly paid, Paid, Overdue (after due date and not fully paid), or partly discounted. Remaining balance is the visible number. | RENT-01, PAY-01, DISC-01 | Status changes as payments arrive and as the due date passes. |
| RENT-03 | Partial payments | M | A payment can be less than the balance. Balance carries forward. No minimum amount. | PAY-01 | Paying 5,000 of 9,000 leaves 4,000 as balance and status Partly paid. |
| RENT-04 | Advance payments | M | You choose which month a payment is for. A payment may be split across one or more months. Amount allocated per month is chosen by you. Selecting a future month records rent in advance for that month. | PAY-01 | Paying September rent in August marks September as Paid; August stays unaffected. |
| RENT-05 | Allocation limit | M | A month cannot be paid more than its remaining balance (rent plus charges). Excess must go to another month (future or past due). | RENT-04 | Paying 10,000 against a 9,000 balance is blocked until another month is added or the amount reduced. |
| RENT-06 | Overdue days | M | Days overdue counted in real days from the BS due date to today. Shown in BS context. | RENT-02, CAL-01 | Due on Mangsir 5, shown as "overdue by 3 days" on Mangsir 8. |
| RENT-07 | Refund of overpayment | C | Not in v1. Overpayment cannot happen because of RENT-05. | — | — |

### 2.6a Other monthly charges (electricity, water, waste)

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| CHG-01 | Charges per agreement | M | Each agreement has three optional charges: electricity (metered), water (fixed amount per month), waste (fixed amount per month). Each is ticked on or off on the agreement. When electricity is ticked, a starting meter reading is entered at agreement start. Water and waste amounts are entered on the agreement. | AGR-01 | Agreement with only electricity ticked adds no water/waste to its bills; agreement with no charges ticked bills rent only. |
| CHG-02 | One monthly bill | M | The month's bill = rent + electricity + water + waste (+ opening balance item) − discounts − payments. One balance per month. Partial payments reduce the month's total. | RENT-01, PAY-01 | Example: rent 9,000 + electricity 750 + water 500 + waste 300 = 10,550. Paying 5,000 leaves 5,550. |
| CHG-03 | Electricity reading entry | M | One reading per agreement per BS month. Fields: BS month, new reading (units). The previous reading is filled automatically from the last recorded reading (or the agreement's starting reading). New reading must be ≥ previous reading. The month must be the current BS month or a past BS month, and not earlier than the agreement start month. Entry is possible on desktop and on the phone (including offline). | CHG-01, CAL-01 | Saving a reading fills the month's electricity line. A second reading for the same month is refused. New reading lower than previous is refused. A future month is refused. |
| CHG-04 | Electricity amount and rate | M | Amount = (new reading − previous reading) × rate. The rate comes from Settings (default Rs 15) at the moment the reading is saved and is stored on the reading. Changing the rate later does not change past months. | CHG-03, SET-01 | Reading 1250 from 1200 at Rs 15 gives 750. Changing the rate to 16 leaves that month at 750. |
| CHG-05 | Water and waste per month | M | When a month's due is created, the agreement's water amount and waste amount are copied into it (0 if not ticked). Editing the agreement's amounts affects only dues created later, not past months. | CHG-01, RENT-01 | Changing water from 500 to 600 in Mangsir does not change Kartik's bill. |
| CHG-06 | Reading pending | M | For an electricity agreement, a month with no reading yet shows "Electricity reading pending". The tenant can still pay the rest of the bill. When the reading is entered, the month's balance and status update. | CHG-03 | Paying the whole bill before the reading gives Paid only after the reading is entered and paid; after the reading it shows the remaining balance. |
| CHG-07 | Breakdown on screens, ledger and receipt | M | The month view, agreement ledger, receipt and monthly report show the bill split into rent, electricity (units × rate), water and waste, then discount, paid and balance. | CHG-02, PAY-04 | Receipt for a month with all charges shows each line and the total. |
| CHG-08 | Reading correction | M | A saved reading can be corrected on the desktop with a required reason (e.g. misread meter). Units, amount and the month's balance are recalculated. The correction is logged with user and time. Phone entries are add-only; corrections happen on the desktop. | CHG-03, USR-03 | Changing a reading from 1250 to 1260 at Rs 15 raises the month's electricity by 150 and logs the reason. |
| CHG-09 | Readings in sync and conflicts | M | Readings entered on the phone go in the same offline queue as payments, with the same no-duplicate rule. If the month already has a reading on the desktop, or the new reading is lower than the server's last reading, the item goes to "Needs review" on the desktop. | SYNC-02, SYNC-04, SYNC-05 | Reading queued offline twice produces one reading. Reading for an already-read month becomes "Needs review: READING_ALREADY_ENTERED". |
| CHG-10 | Finance-company / prepaid meters, slab tariffs, shared splitting | C | Not in v1. One flat rate per unit; each unit's agreement carries its own amounts. | — | — |

### 2.7 Discounts and waivers

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| DISC-01 | Discount or waiver on a month | M | Applied to a specific BS month of a specific agreement: amount + reason (required). Reduces that month's balance. Cannot exceed the remaining balance. Status shows "Paid with discount" or "Partly discounted" as appropriate. | RENT-01, USR-03 | Due of 9,000 with 1,000 discount shows 8,000 due, reason on record. |
| DISC-02 | Discount history | M | Discounts cannot be deleted silently. Removing a discount requires a reason and is logged as a void with user and time. | DISC-01 | Voiding a discount restores the balance and leaves an audit entry. |

### 2.8 Payments and receipts

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| PAY-01 | Record payment | M | Fields: tenant (search), payment date (default today in BS, can change), allocation per month (one or more), total, method = Cash, note (optional), received by = logged-in user. | RENT-01, USR-01 | Payment saves, month balances reduce, receipt number issued. |
| PAY-02 | Receipt number | M | `YYYY-NNNN` where YYYY is the BS year of the payment date and NNNN counts from 0001 within that BS year. Numbers never repeat. | PAY-01 | First payment in BS year 2082 is `2082-0001`. |
| PAY-03 | Immutability and voiding | M | Saved payment cannot be edited. It can be voided with a required reason; balance is restored; the record and number stay visible marked VOID. | PAY-01, USR-03 | Voided payment keeps its number and shows who voided it and why. |
| PAY-04 | Receipt PDF | M | Receipt shows: receipt number, landlord name/address/phone (from Settings), tenant name, property + unit, allocation lines (BS month, amount, with that month's breakdown: rent, electricity units × rate, water, waste), total, payment date in BS and AD, method Cash, received by, VOID watermark if voided, duplicate/reprint marker if printed again. Labels default Nepali. | PAY-02, SET-01 | PDF opens, prints on A4, and matches the recorded payment. |
| PAY-05 | Payment history | M | List of payments with filters: tenant, BS month, date range, text search by receipt number. Voided payments included, marked. | PAY-01 | Filtering by month shows only payments dated in that month. |

### 2.9 Dashboard and reminders

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| DASH-01 | Dashboard | M | Cards: properties, units, occupied, vacant, expected rent and charges this BS month, collected this BS month, outstanding total, overdue total, electricity readings still to enter this BS month. Lists: recent payments, due within N days, overdue items (tenant, month, days overdue, balance). | RENT-02, PAY-01, SET-01 | Dashboard numbers reconcile with reports for the same month. |
| NOTIF-01 | Due soon | M | Rent unpaid and due date within N days (setting, default 7). Shown on dashboard and phone home. | DASH-01, SET-01 | Changing N changes the list. |
| NOTIF-02 | Overdue | M | Rent overdue and not fully paid, shown with days overdue. | RENT-06 | Overdue item appears once and stays until paid. |
| NOTIF-03 | Monthly summary | S | On the dashboard: collected, outstanding, count of unpaid months for the current BS month. | DASH-01 | Summary shown for the selected BS month. |
| NOTIF-04 | Push notifications | C | Not in v1. In-app only. | — | — |

### 2.10 Reports and exports

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| REP-01 | Monthly collection report | M | For a chosen BS month: total expected, total collected (split rent / electricity / water / waste), discounts, outstanding, list of payments (with receipt numbers) and list of unpaid/partly paid months with balance and breakdown. | PAY-01, DISC-01, RENT-01 | Totals match the sum of dues and payments for the month. |
| REP-02 | Outstanding dues list | M | For a chosen BS month (default current): all tenants with unpaid balance, most overdue first, with days overdue. | RENT-02 | Includes opening balances and earlier unpaid months. |
| REP-03 | Tenant payment history | M | For one tenant: all agreements, monthly dues, payments (receipt number), discounts, opening balance; running totals. | PAY-05, AGR-05 | Matches the agreement detail screen. |
| REP-04 | BS-year summary | M | For a BS year (Baishakh–Chaitra): month-by-month collected, discounts, outstanding; totals by property and overall. Income only (no expenses in v1). | REP-01 | Year total equals the sum of the 12 monthly reports. |
| REP-05 | Export PDF | M | REP-01 to REP-04 can be saved as PDF with Nepali or English labels and BS or AD dates. | GEN-06 | PDF opens and is readable. |
| REP-06 | Export Excel | M | REP-01 to REP-04 can be saved as `.xlsx` with sensible column headers and numbers as numbers (not text). | — | Excel sums add up in a spreadsheet. |
| REP-07 | Expense and profit reports | C | Deferred with the Expenses module (see section 5). | — | — |

### 2.11 Settings and devices

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| SET-01 | General settings | M | Language (Nepali default), date display (BS default), default rent due day, reminder days (default 7), electricity rate per unit (default Rs 15), landlord name/address/phone for receipts, backup folder. Stored in DB, not hard-coded. | DB-01 | Changing due day affects new agreements only. |
| SET-02 | Currency display | M | Nepalese rupees. English UI shows `Rs 12,500`; Nepali UI shows `रु. 12,500`. Western digits. No decimals when the amount is whole rupees. Nepali lakh grouping: `Rs 12,50,000` / `रु. 12,50,000`. | GEN-05 | Amounts show as above on both apps. |
| SET-03 | Manage users | M | Add a new user, disable a user (cannot log in), reset a password. Disabled user's past entries keep their name. | USR-01 | Disabled user cannot log in; old records unchanged. |
| SET-04 | Backup | M | Automatic daily backup when the app runs, plus "Back up now". Copies the database plus a metadata file (app version, schema version, time) into the chosen folder. Keeps last 30 backups. | ARCH-07 | A backup file is created and listed with its date. |
| SET-05 | Restore | M | Restore from a listed backup after typed confirmation. Before restoring, the app saves a safety backup of the current database. Afterwards the app reconnects and shows a success message. | SET-04 | Restoring a backup brings back its data exactly. |
| SET-06 | Connected devices | M | List paired phones (name, paired date, last sync time, status). Revoke a device; revoked device must pair again. | PAIR-01, SYNC-01 | Revoked phone gets "not authorised" on next sync. |
| SET-07 | Sync settings | S | Show this PC's current Wi-Fi address and server status; show "last sync" per phone. | PAIR-01, SYNC-01 | Desktop shows correct current address. |

### 2.12 Pairing, security and sync

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| PAIR-01 | QR pairing | M | Desktop "Connect Mobile Device" shows a QR code. QR holds: PC's current address on the home Wi-Fi, a one-time pairing code, an expiry time, and the server certificate fingerprint. Expires after 2 minutes. Single use. | ARCH-04 | Phone scans QR, pairs once, then the same QR is rejected. |
| PAIR-02 | Device token | M | After scanning, the phone receives its own device token (stored securely on the phone). Server stores only a hash of the token. Token is required for all API calls from the phone. | PAIR-01, SEC-01 | Requests without a valid token get 401. |
| PAIR-03 | Revocation | M | Desktop can revoke a paired phone. Its next request gets 401 and the phone shows "Pair again". | PAIR-02, SET-06 | Revoked phone cannot sync. |
| PAIR-04 | Reconnect after network change | M | If the PC's Wi-Fi address changes, the phone shows "PC not reachable". Desktop has "Reconnect device" which shows a new QR (new address, same device stays paired). Scanning it updates the phone's address without a new device record. | PAIR-01 | After reconnect, sync works again and the device list shows one entry. |
| PAIR-05 | Pairing failure handling | M | Wrong/expired code, unreachable PC, or invalid certificate fingerprint give clear messages in both languages. No partial pairing. | PAIR-01 | Each failure case shows a readable message and can be retried. |
| SEC-01 | Secrets handling | M | DB password, app secret key and tokens live in a `.env` file that is excluded from Git. No secrets in source code, logs or PDFs. | ARCH-02 | `git grep` for the DB password finds nothing. |
| SEC-02 | Encrypted transport | M | Phone-to-PC API traffic runs over HTTPS. The phone trusts only the PC's certificate fingerprint learned at pairing (pinning). | PAIR-01 | Sniffing on the Wi-Fi does not show readable data. |
| SEC-03 | Local-only MySQL | M | MySQL listens only on 127.0.0.1. Only the API port (HTTPS) is reachable on the home network. | GEN-03 | From another device, API port responds; MySQL port refuses. |
| SEC-04 | Login protection | S | Simple throttle: after 5 failed logins, wait 1 minute. Pairing endpoint throttle: 5 attempts per minute. | USR-01, PAIR-01 | 6th attempt gets "try again later". |
| SYNC-01 | Offline phone data | M | Phone stores its own SQLite copy: properties, units, active agreements (with charges and starting reading), tenants of active agreements, monthly dues (current BS month and all unpaid earlier months) with charge breakdown, electricity readings (current and previous BS month plus the latest reading for each electricity agreement), payments of the last 3 BS months, plus settings and logged-in user state. | ARCH-05 | Phone in airplane mode shows dues, charge breakdown, tenant details and the last reading. |
| SYNC-02 | Offline recording (payments and readings) | M | On the phone with no connection, a payment and an electricity reading can be recorded. Each is queued with a locally generated unique ID and shown as "Pending sync". The official receipt number (payments) and final electricity amount (readings, using the server's current rate) are set by the server at sync. The phone shows an estimated reading amount marked "final after sync". | SYNC-01, PAY-02, CHG-03 | Payment and reading recorded offline appear as Pending until sync; after sync the payment has a receipt number and the reading has its final amount. |
| SYNC-03 | Sync download (pull) | M | Phone fetches changes from the server since its last successful sync: new/changed master data, new dues, void corrections, payments from other devices, settings. | SYNC-01 | A change on desktop shows on phone after sync. |
| SYNC-04 | Sync upload (push) | M | Phone uploads queued payments. Each has a unique ID; the server ignores a duplicate ID and returns the already-issued receipt number. | SYNC-02 | Sending the same queued payment twice creates one payment. |
| SYNC-05 | Conflict rule | M | Master data (properties, units, tenants, agreements, dues) is owned by the desktop; the phone only reads it. If an offline payment or reading can't be accepted (e.g. the month was already fully paid on desktop, the reading for the month already exists on desktop, the reading is lower than the server's last reading, the agreement ended, or the user was disabled), it is not silently dropped: it is marked "Needs review" on the phone with the reason, and shown on desktop for a decision. | SYNC-03, SYNC-04, CHG-09 | Simulated conflicts end as "Needs review", not as lost records. |
| SYNC-06 | Sync trigger and status | M | Sync runs automatically when the phone app opens on home Wi-Fi and is reachable, plus a "Sync now" button. Phone shows last successful sync time, pending count and errors. Desktop shows each phone's last sync. | PAIR-02 | Status visible on both apps. |
| SYNC-07 | Failed sync handling | M | Network drop mid-sync leaves data unchanged (each payment handled as one complete step). Retry is safe. Clear error messages in both languages. | SYNC-04 | Killing the connection mid-sync and retrying creates no duplicates. |
| SYNC-08 | Home Wi-Fi only | M | Phone connects to the PC only on the home Wi-Fi. Elsewhere it works offline. No internet exposure of the PC. | SEC-02 | Phone on mobile data cannot reach the PC. |

### 2.13 Calendar and language

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| CAL-01 | AD↔BS conversion | M | One conversion layer using a maintained Nepali calendar library. All DB dates are AD. Conversion is tested against at least 40 known official date pairs. | ARCH-06 | All test date pairs convert both ways exactly. |
| CAL-02 | BS date input | M | Date fields accept BS year, month (Nepali or English month name), and day; a BS calendar picker is shown; invalid days (e.g. 32) are rejected using real month lengths. | CAL-01 | Picker shows correct days per month. |
| CAL-03 | BS month boundaries | M | Rent periods are BS months. Month start and end are computed by conversion, never by adding a fixed number of days. | CAL-01 | Chaitra 2082 has the correct number of days per official calendar. |
| CAL-04 | AD view and entry | S | Switching display to AD shows AD dates and AD picker. Data entered in AD is stored as AD and shown as BS when switched back. | CAL-01 | Enter in AD, view in BS, values match. |
| CAL-05 | BS digits | C | Digit script switch (Devanagari digits) is not in v1. Western digits are used. | — | — |
| LANG-01 | Translation system | M | All UI strings from a catalogue with `en` and `ne` entries. Missing key falls back to English and logs a warning. | GEN-05 | Switching language re-renders the current screen without restart. |
| LANG-02 | Nepali terms | M | Nepali month names, weekday names, Nepali money label `रु.`, Nepali validation messages. A glossary is agreed before translation starts. | LANG-01 | Nepali UI uses consistent terms (see DECISIONS.md). |
| LANG-03 | Validation messages | M | Errors identified by message code + parameters; each app renders the message in the active language. Same rule on desktop and phone. | GEN-04, LANG-01 | Same invalid input shows correct message in both languages on both apps. |

### 2.14 Data, backup, quality

| ID | Description | Pri | Agreed behaviour | Depends on | Acceptance criteria |
|---|---|---|---|---|---|
| DB-01 | MySQL database | M | Schema `rentdb` on local MySQL, `utf8mb4`. All schema changes via Alembic migrations. | ARCH-03 | `alembic upgrade head` builds the schema from empty. |
| DB-02 | Money storage | M | Stored as `DECIMAL(12,2)`, never floating point. Calculations in Python `Decimal`. | DB-01 | 0.1 + 0.2 type sums never show rounding errors. |
| DB-03 | Archive, not delete | M | Properties, units, tenants, agreements are archived (soft delete); financial records are voided, never deleted. | DB-01 | Deleted items remain in the DB with archived/void flags. |
| DB-04 | Audit fields | M | All tables carry `created_at`, `updated_at`, `created_by` (where a user acts), plus version/counter for sync. | DB-01 | Updated record shows new `updated_at`. |
| DB-05 | Database recovery routine | M | Documented steps to restore from backup or recreate the database if a migration fails (see TROUBLESHOOTING.md, written in architecture phase). | SET-05 | A practice restore succeeds on the dev PC. |
| QA-01 | Automated tests | M | Backend logic (dues, allocations, discounts, BS conversion, receipt numbering, sync idempotency) has automated tests. Every phase gate runs them. | — | Test suite passes at every phase gate. |
| QA-02 | Phase gate checklist | M | Every phase ends with a functional, negative and regression checklist signed off by Agent 1. | — | Checklists stored in IMPLEMENTATION_PLAYBOOK.md. |

---

## 3. Out of scope for v1 (deliberately deferred)

| Item | Reason | Ready when |
|---|---|---|
| Expenses and profit reports | Owner chose not in v1 | Schema keeps room: `expenses` table planned in architecture, unused in v1 |
| Several owners / management for others | Own properties only | Add `owner` table and owner-share field later |
| Late fee automation | None charged | Add rule fields on agreement later |
| Bank / wallet payments | Cash only | Add `payment_method` table later |
| Security deposit refunds and deductions | Only the paid amount is tracked | Add deposit transactions table later |
| Push notifications | In-app only | Later on phone via local notifications |
| Cloud backup (Google Drive etc.) | Local folder only | Later integration |
| Phone editing master data | Phone is read-only for master data | Would extend sync rules |
| Roles and permissions | All users trusted | Add role field later |
| Login sync away from home (mobile data) | Home Wi-Fi only | Needs secure tunnel; not recommended for v1 |
| Devanagari digits | Western digits agreed | Optional display setting later |
| Agreement PDF / lease document | Not requested | Template from agreement data later |
| Shared utility splitting (one bill split between units) | Each agreement carries its own amounts | Add a split rule per charge later |
| Electricity slab tariffs / prepaid meter top-ups | One flat rate per unit agreed | Add tariff tables per agreement later |
| iOS app | Android only requested | Flet can target it later |

---

## 4. Key business rules (collected in one place)

1. **Rent cycle.** Every BS month, each active agreement gets one rent due. Amount = rent in force for that BS month. Due date = BS day *N* of that month (agreement's due day, default from Settings).
2. **Rent change.** Applied "from BS month X". Month X and later use the new amount. Earlier months are unchanged.
3. **Agreement start mid-month.** The start month gets a full monthly bill (rent, water, waste; no pro-rating, D-09). For the start month only, the due date is the later of the normal due day and the agreement start date. Electricity for the start month starts from the agreement's starting reading.
4. **Opening balance.** One optional item at agreement start: "tenant owes X" adds to balance; "tenant paid ahead X" acts as an advance credit for the start month. If it exceeds the start-month rent, the excess stays as credit on the agreement, shown as a negative balance until used.
5. **Allocation.** A payment is split by you across one or more BS months of the same agreement. Each month's allocated amount must be > 0 and ≤ that month's remaining balance. Total = sum of allocations.
6. **Discount.** Adds to discount amount of one BS month, with required reason. Remaining balance = rent + opening-item amounts − discounts − non-void payments. Never below zero.
7. **Voiding.** A payment or discount is never edited; it is voided with a reason. Balances recompute. Totals ignore voided records. Receipt numbers are never reused.
8. **Receipt numbering.** Per BS year of payment date: `YYYY-NNNN`. Numbered on the server when a payment becomes real; offline-queued payments are numbered at sync.
9. **Overdue.** Overdue days = (today in AD − due date in AD) in real days when the month's balance > 0 and today > due date.
10. **Refunds.** Not handled in v1 (allocation limit prevents overpayment).
11. **Monthly bill.** A month's bill = rent + electricity + water + waste (+ opening item) − discounts. One balance per month; payments reduce the whole month, not individual charge lines.
12. **Charges belong to the agreement.** Electricity (with a starting reading), water amount and waste amount are ticked or entered on the agreement. Water and waste are copied into each due when it is created; editing them later changes only future dues.
13. **Electricity reading.** One reading per agreement per BS month. Previous reading = the latest reading for that agreement before this month, or the agreement's starting reading. New reading must be ≥ previous. Units = new − previous. Amount = units × rate, where rate is the Settings rate at the moment the reading is saved (and is stored on the reading). The month must be the current or a past BS month, and not before the agreement start month; a future month is refused. A month with electricity ticked but no reading shows "Reading pending"; the tenant can still pay the rest.
14. **Reading correction.** A reading may be corrected on the desktop with a required reason. The month's electricity amount and balance are recalculated; the correction is logged.
15. **Offline order.** The phone's queue is processed in the order items were created, so a reading saved before a payment is applied before that payment is checked.

---

## 5. Non-functional expectations

- **Scale:** up to 3 properties, 30 units, 30 tenants, about 10 years of history. No performance work beyond sensible indexes.
- **Devices:** 4 users, 4 phones, all phones sync with bookings only through one desktop.
- **Backups:** last 30 kept; restore tested at least once per release.
- **Operating system:** Windows 10/11 for the PC (64-bit); Android 10 or newer for phones (target confirmed at Phase 7).
- **Availability:** the PC must be on and the app running for the phone to sync. Phone works offline otherwise.
- **Security baseline:** hashed passwords, hashed device tokens, HTTPS with pinned certificate on LAN, MySQL bound to localhost, secrets in `.env`, throttled login and pairing.
- **Quality:** clean layered structure, validation at the API boundary, audit fields, automated tests for business rules, per-phase checklists.

---

## 6. Defaults settled with the owner (27 December 2026)

All rows below are agreed and become part of the build. They are recorded again as decisions in DECISIONS.md.

| # | Point | Agreed default | Decision |
|---|---|---|---|
| 1 | Exact Nepali terminology | Term list in GLOSSARY.md is the single word list. The rows marked "check" there are confirmed by the owner before Phase 12. | W-05, Q-01 |
| 2 | Receipt layout | A4 page, Nepali labels by default. Landlord name/address/phone, receipt number, date in BS and AD, tenant, property and unit, one line per month with bill breakdown (rent, electricity units × rate, water, waste), discount, paid now, balance left, total paid, method, `रकम बुझ्ने` name. Void mark `अमान्य`, reprint mark `प्रतिलिपि`. **No logo, no signature line.** | D-22 |
| 3 | Mid-month start / pro-rating | **No pro-rating**: the start month carries full rent, full water and full waste. For the **start month only**, the due date is the later of the normal due day and the agreement start date (so a new tenant never shows overdue on day one). | D-09 |
| 4 | Push notifications | Not in v1. Reminders are shown inside the desktop and phone apps only. | — |
| 5 | AD dates on the phone | Yes. The same date switch (BS default, AD optional) works on desktop and phone. | — |
| 6 | Android minimum version | **Android 10 (API 29)**, set explicitly in the phone project file. Phase 7 checks each phone's Android version first; the value is lowered only if a phone is older (Flet 1.2 needs at least API 23). | D-23 |
| 7 | Electricity reading in the month the tenant moves in | Allowed. Its previous reading is the agreement's starting reading (meter value on move-in day), so the tenant pays only for units used after moving in. No part-month charge before move-in. | D-21 |
| 8 | Reading for a future month | Not allowed. Readings are accepted only for the current BS month or a past BS month, and never for a month before the agreement start month. Past missing months can be entered late. | D-20 |
| 9 | Reading before the agreement start month | Not allowed (same rule as row 8). | D-20 |

Open points remaining: only the six "check" words in GLOSSARY.md (Q-01). Everything else in this register is decided.

---

## 7. Traceability

Every requirement ID above maps to one or more phases in IMPLEMENTATION_PLAYBOOK.md and to acceptance tests in its phase checklist. Updates to this register are logged in CHANGELOG.md; decisions taken during architecture go to DECISIONS.md.
