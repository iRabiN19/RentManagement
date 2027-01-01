# Phase Progress Register

Version: 1.0 · 27 December 2026
Purpose: the single list of phases, what each covers, and how far it has got. A new coding-agent conversation reads this file first.
Status values: `Not started` · `In progress` · `Blocked` · `Done` (a phase is Done only after Agent 1 accepts the phase gate).
Sequence change (owner's instruction, 27 Dec 2026): QR pairing and the secure phone link moved from old Phase 13 to **Phase 8**, right after the Android foundation. Old Phases 8–13 shifted down by one (old 8 → 9, 9 → 10, 10 → 11, 11 → 12, 12 → 13). Old Phase 13 was removed. Phases 14–17 keep their numbers. Total: 18 phases, 0 to 17.

Progress update (29 Dec 2026): Phases 0–7 are Done. Phase 7 closed after the owner checked the GharBhada APK on 2 phones (Xiaomi 14T Android 16 and Xiaomi 15 Ultra Android 17) with no issues; the emulator pre-check is recorded in `docs/PHONE_VERIFICATION.md`.

Progress update (31 Dec 2026): Phase 8 is Done.

Progress update (1 Jan 2027): Phase 11 is in progress

Progress update (1 Jan 2027): Phase 12 is done (desktop EN/NE label dictionaries, language setting, mobile labels, receipt/report language support, API error messages with Accept-Language, and tests updated). (payments, receipt numbering, receipt PDF, desktop payments view, concurrency tests, and receipt cleanup are implemented and tested). Phase 15 is in progress (Dashboard and Reports screens are implemented and tested). Phase 16 is in progress (focused concurrency and UI tests added). Phase 17 is in progress (backup script fixed and tested). Implemented: HTTPS launcher on port 8443, migration `0002_devices_pairing`, pairing endpoints, device list and revoke, device-token gate, desktop Devices screen with the Connect phone dialog and QR link, phone pairing screen with QR deep link and first-use certificate fingerprint check, pinned HTTPS client, phone login and session check, and the pairing smoke test in the APK build. Reconnect was removed; re-pairing with a new code covers address changes.

| Phase | One-line goal | Requirements covered | Spikes / checks | Status |
|---|---|---|---|---|
| **0. Setup and tools** | Working development machine: Python, VS Code, Git, MySQL, Flet, project folder, first "all tools found" script. | Enables all; QA-02 checklist starts | — | Done |
| **1. Python fundamentals** | Read and write basic Python with small scripts about rent and tenants. | Groundwork for DB-02, LANG-02 | — | Done |
| **2. Functions, modules, classes** | Functions, modules, classes and errors, with a tiny agreement model and bill. | Groundwork for GEN-04, DB-02 | — | Done |
| **3. Git, structure, packages, tests** | One-repository layout, virtual environments, `rentcore` skeleton, pytest, secret-safe `.gitignore`. | GEN-04, QA-01 (starts), SEC-01 (hygiene) | — | Done |
| **4. Database and SQLAlchemy** | MySQL database, first tables, Alembic migrations, seed data, practised backup-before-migration routine. | DB-01, DB-02, DB-03, DB-04, DB-05 (first version) | — | Done |
| **5. FastAPI and login** | API skeleton: health check, error format, user accounts, login sessions, password hashing, throttling, API tests. | GEN-03, USR-01, USR-02, USR-04, SEC-01, SEC-03, SEC-04, LANG-03 (error codes), QA-01 | — | Done |
| **6. Desktop app foundation** | Desktop app starts the server, shows login, navigation shell and the settings screen. | GEN-01, GEN-07, SET-01 (base keys), USR-04 (UI) | S2 dry run | Done |
| **7. Android app foundation** | APK on a real phone; prove SQLite, secure token storage, Nepali font display and QR scanning. | GEN-02 (build) | S1, S3 (first trial) | Done |
| **8. QR pairing and secure phone link** | Connect a phone to the PC: QR with typed-code fallback, certificate pinning, device tokens, phone login, device list, revoke. | PAIR-01–05, SEC-02, SEC-03 (verify), SEC-04 (pairing throttle), SET-06, SET-07, USR-05, GEN-02 (real use) | S3 (pass on real phone), S1 (confirm) | Done |
| **9. Properties, tenants, agreements** | Manage properties, units, tenants and open-ended agreements on desktop and API: start, terminate, opening balance, who pays which charges. | PROP-01–04, TEN-01–04, AGR-01, AGR-02, AGR-04, AGR-05 (summary), USR-03, CHG-01 | — | Done |
| **10. Rent, charges, dues, discounts** | Auto-generate each BS month's bill (rent, electricity, water, waste), with rent changes, overdue days, reading entry and correction, discounts. | RENT-01–04, RENT-06, AGR-03, AGR-05 (ledger), CHG-02–08 (except phone entry), DISC-01, DISC-02, CAL-01 and CAL-03 (first version), CHG-07 (screens) | S5 (first check) | Done |
| **11. Payments and receipts** | Record cash payments split across chosen months, receipt numbering, void only, payment history, receipt PDF (after the Nepali shaping check). | PAY-01–05, RENT-05, CHG-02 (verified), USR-03 | S4 | Not started |
| **12. Nepali and English** | Text dictionary for all screens, messages, receipts and reports; Nepali glossary confirmed; language switch. | GEN-05, LANG-01–03, SET-02, SET-01 (language key), PAY-04 (Nepali default) | — | In progress |
| **13. BS and AD calendar** | BS dates shown and picked by default, AD switch, conversions verified for BS 2070–2100, both calendars on papers. | CAL-01–04, GEN-06, RENT-06 (verified) | S5, S6 | Not started |
| **14. Offline phone use and sync** | Real phone screens working offline: dues, payment recording, reading entry, sync queue, desktop "needs review" list, sync status on both sides. | SYNC-01–08, CHG-03 (phone), CHG-09, GEN-05 and GEN-06 (phone), NOTIF-01 and NOTIF-02 (phone home) | S7 | Not started |
| **15. Dashboard, reminders, reports** | Dashboard, due-soon and overdue lists, monthly summary, the three report families, PDF and Excel exports. | DASH-01, NOTIF-01–03, REP-01–06, CHG-07 (reports) | — | Not started |
| **16. Testing, security, cleanup** | User-management screen, requirement-by-requirement audit, full regression run, security, logging and layering checks. | SET-03, QA-01, QA-02, GEN-07 (audit), SEC-01 and SEC-04 (audit), DB-03 and DB-04 (audit) | — | Not started |
| **17. Packaging, backup, handover** | Package the Windows app and APK, automatic daily backup and restore, firewall rule, all documents finished, handover written. | SET-04, SET-05, SET-01 (backup keys), DB-05 (verified), GEN-01 and GEN-02 (final builds) | S2 | In progress |

## Things each phase depends on (do not skip)

- Phase 8 needs Phase 5 (auth endpoints), Phase 6 (desktop settings/device UI shell) and Phase 7 (APK that can run the pairing screen). After Phase 8, the phone can log in and read only `/health` and its own state; real phone screens arrive in Phase 14.
- Phase 14 needs Phases 9–13 done, because sync copies their data and reuses their rules (dues, charges, readings, language, calendar).
- Phase 17 needs Phase 11 (backup of real data is defined there as DB-05; packaging completes it).

## Deferred items (not in any phase)

USR-06 roles, TEN-05 photos, RENT-07 refunds, NOTIF-04 push notifications, REP-07 expenses, CAL-05 Devanagari digits, CHG-10 slab tariffs / shared splitting. See REQUIREMENTS.md section 3.

## How to update this file

After each phase handover (see the handover protocol in IMPLEMENTATION_PLAYBOOK.md):
1. Agent 2 reports results and the Git commit.
2. Agent 1 reviews, runs the gate checklist, and changes the phase status here.
3. Any changed requirement is updated in REQUIREMENTS.md; any new decision goes to DECISIONS.md; the change is logged in CHANGELOG.md.
