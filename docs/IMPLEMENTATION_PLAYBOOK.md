# Rent Management Application — Implementation Playbook

Version: 1.0 · 27 December 2026
This is the main guide. It tells you how the project is run, who does what, which documents exist, and where every phase lives. Each phase is in its own file under `phases/`.

---

## 1. What this playbook is

A plan that takes you from "I am new to Python" to "I have a working rent management app on my PC and phone that I can maintain myself".

You do three things:

1. **Learn and run.** Each phase teaches a few Python ideas, then you run the commands and see the result on your own PC.
2. **Carry messages.** You paste a written prompt to the implementation agent (Agent 2) and bring its handover back to the planner (Agent 1, this chat).
3. **Check before passing a gate.** A phase is done only when the checklist passes and Agent 1 accepts it.

| Role | Who | Does | Does not |
|---|---|---|---|
| **Owner** | You | Installs, runs commands, learns, pastes prompts, brings handovers back, confirms wording and decisions | Does not write production code without help; does not fix Agent 2's code yourself |
| **Agent 1** | Planner/teacher (this chat) | Requirements, architecture, prompts, reviews, explaining errors, documents (REQUIREMENTS, ARCHITECTURE, DECISIONS, GLOSSARY, this playbook, PHASE_PROGRESS) | Does not implement the app |
| **Agent 2** | Implementation agent (another coding chat) | Writes code, runs tests, fixes defects, updates technical docs (README, DEVELOPMENT_SETUP, TROUBLESHOOTING, CHANGELOG, DATABASE_SCHEMA, API_DOCUMENTATION) | Does not change approved architecture, add packages without permission, or start the next phase by itself |

---

## 2. The loop for every phase (short version)

Full templates are in **HANDOVER_PROTOCOL.md**. The short version:

1. **Agent 1** gives the phase file. You read section A, B and F here (the teaching parts), and do section D (environment) yourself.
2. You **paste the prompt** (section E of the phase) to Agent 2. Say nothing extra except facts you know (for example "the repo is at `C:\Users\You\Projects\rent-app`").
3. Agent 2 works, commits locally, and returns the **10-point handover**.
4. You do the **3-minute check** (run the command in handover item 9; try one wrong thing; read item 7).
5. You **send the handover to Agent 1** with your notes (message B in HANDOVER_PROTOCOL.md).
6. Agent 1 replies with a verdict:
   - **DONE** → send Agent 2 the "accepted" message, update PHASE_PROGRESS, and go to the next phase.
   - **FIX NEEDED** → send Agent 2 the fix message (part D of the protocol).
   - **DECISION NEEDED** → Agent 1 decides, updates documents, and sends you the words to use.
7. Only after **DONE** do you move to the next phase. Never skip a gate. Never proceed with an open critical issue (money wrong, data lost, secret exposed, security control missing).

Rules that keep the project safe:

- **Emulation run is required.** Before any phase or feature is called complete, run it in emulation: the APK on the `rentapp_test` Android emulator, and the desktop app opened on screen. Record what you saw (screen, dialog, numbers) in the handover. No emulator run means not done. The APK build runs this check itself (`scripts/pairing_smoke.py` starts the emulator when no device is connected) and fails if the check fails.
- Paste the prompt **unchanged**. If you need to add something, write it at the top as "Extra facts from the owner:".
- Paste the handover **unchanged**. Your own notes go in the "My notes" line.
- One fix round = one message = one new handover.
- Never send real passwords, `.env` contents, tokens, or real tenant data in any chat. Use the test data from the phase.
- Keep every handover you send. They are the project history.

---

## 3. Three environments: development, testing, production

These words appear in every phase. Learn them now.

| Environment | What it is | Database | Who may touch it | Rule |
|---|---|---|---|---|
| **Development (dev)** | Where you build and learn. Fake data, mistakes allowed. | `rentdb_dev` | You and Agent 2 | Anything can be deleted and rebuilt here. |
| **Testing (test)** | Automatic tests run against their own database. | `rentdb_test` | Automated tests only | Tests must refuse to run if the name does not contain `_test`. |
| **Production (prod)** | Real use: your real tenants and real money. | `rentdb` | Only the finished app | Never used for experiments. Backed up before every migration and before installing a new version. |

Dev and test are created in Phase 4. Production is created in Phase 17, after the backup routine exists and has been practised. Until Phase 17 you never type real tenant data into the app.

---

## 4. Documentation set (who keeps which file)

All documents live in the repository, mostly under `docs/`, and are committed to Git. A new coding-agent conversation starts by reading the documents marked "read first".

| File | Purpose | Owner / updater | When it changes |
|---|---|---|---|
| `README.md` | What the project is, the 2-minute start | Agent 2 | Phase 0; final wording in Phase 17 |
| `docs/DEVELOPMENT_SETUP.md` | Install steps, virtual environment, exact run commands, tool versions | Agent 2 | Phase 0, then whenever a tool or command is added |
| `docs/TROUBLESHOOTING.md` | Errors met and their fixes, with exact messages | Agent 2 adds; Agent 1 reviews | Whenever a new error is met and solved |
| `docs/CHANGELOG.md` | One line per phase and per fix, newest first | Agent 2 adds; Agent 1 reviews | Every phase and every fix |
| `docs/DATABASE_SCHEMA.md` | Tables, columns, keys, ERD, migration list | Agent 2 (with each migration); Agent 1 reviews | Phase 4 and every migration |
| `docs/API_DOCUMENTATION.md` | Endpoints, request/response examples, error codes | Agent 2; Agent 1 reviews | Phase 5 and every endpoint phase |
| `docs/REQUIREMENTS.md` | The requirement register (the "what") | Agent 1 only | When requirements change |
| `docs/ARCHITECTURE.md` | The design (the "how"), decisions, risks | Agent 1 only | When design changes |
| `docs/DECISIONS.md` | Short decision log (D, W, Q rows) | Agent 1 only | When a decision is taken |
| `docs/GLOSSARY.md` | Nepali + English word list | Agent 1 with the owner | Before Phase 12 and whenever wording changes |
| `docs/PHASE_PROGRESS.md` | Phase map + status per phase (the progress register) | Agent 1 only | After each phase review |
| `docs/HANDOVER_PROTOCOL.md` | Handover template and review messages | Agent 1 | When the process changes |
| `docs/IMPLEMENTATION_PLAYBOOK.md` + `docs/phases/` | This playbook and the phase files | Agent 1 | As phases are written and if re-planned |
| `docs/PHONE_MOCKUPS.md` | Phone screen layouts and wording | Agent 1 | Before Phase 7 and when screens change |
| `docs/EXAMPLE_PHASE_PROMPT.md` | The worked example of a prompt format | Agent 1 | Reference only |

For a new coding-agent conversation, the read-first set is: `README.md`, `PHASE_PROGRESS.md`, `ARCHITECTURE.md`, `REQUIREMENTS.md`, `DECISIONS.md`, `DATABASE_SCHEMA.md`, `API_DOCUMENTATION.md`, `TROUBLESHOOTING.md`, and the current phase file. Every phase prompt names the parts to read.

---

## 5. Conventions used in this playbook

- **Terminal labels** tell you where to type:
  - `[PowerShell]` — Windows PowerShell or the VS Code integrated terminal (PowerShell profile).
  - `[Python]` — a terminal where the project virtual environment (`.venv`) is active. Prompt starts with `(.venv)`.
  - `[MySQL]` — the MySQL command-line client (`mysql -u root -p`), or MySQL Workbench's query tab.
  - `[Android]` — commands for the phone build or the phone itself.
  - `[VS Code]` — an action inside the editor, not a typed command.
- **Placeholders** look like `<repo>` or `<your name>`. Replace them; do not type the angle brackets.
- **"Prompt"** means the text block in section E of a phase. Paste it exactly.
- **"Required"** means must-pass for the gate. **"Optional"** is practice only.
- The project folder is written as `<repo>`. Suggested place: `C:\Users\<you>\Projects\rent-app` (no spaces in the path, please).
- All Python code follows one style: small functions, type hints where they help, `snake_case` names, 4-space indents, files under 300 lines where practical. Agent 2 must follow the existing project's formatter settings if present.
- Teaching rule for all examples: every runnable example in this playbook is complete. Copy it, run it, then read the explanation.

---

## 6. Technology versions (pin these, do not drift)

| Tool | Version to use | Where it first appears |
|---|---|---|
| Python | 3.13.x (latest 3.13 patch) | Phase 0 |
| Git | latest stable | Phase 0 |
| MySQL Server | 8.4 LTS (8.x line) | Phase 0 install, Phase 4 use |
| VS Code + Python extension | latest stable | Phase 0 |
| Flet | 1.2.x | Phase 6 (desktop), Phase 7 (Android) |
| FastAPI + Uvicorn | FastAPI 0.168.x, Uvicorn 0.3x (pin at install) | Phase 5 |
| SQLAlchemy / Alembic | 2.1.x / 1.20.x | Phase 4 |
| PyMySQL + cryptography | latest stable | Phase 4 / Phase 8 |
| pydantic-settings | latest stable (comes with FastAPI's Pydantic) | Phase 5 |
| pytest (+ httpx for API tests) | latest stable | Phase 3 / Phase 5 |
| `nepali-datetime` | pin at install (Phase 10), re-check in Phase 13 | Phase 10 (first use), Phase 13 (verify) |
| `qrcode` + Pillow | latest stable | Phase 8 |
| ReportLab + `uharfbuzz` (or WeasyPrint fallback) | latest stable; chosen by spike S4 | Phase 11 |
| openpyxl | latest stable | Phase 15 |

Rules: (1) every new package must be named in the phase prompt; (2) pin the exact version in `requirements.txt` with `==`; (3) `DEVELOPMENT_SETUP.md` lists the installed versions after every phase; (4) no package upgrades in the middle of a phase.

---

## 7. Phase index

Phase map with requirements is also in `PHASE_PROGRESS.md`. Files are added in groups; this table fills in as each group is written.

| Phase | File | One-line goal | Core requirements |
|---|---|---|---|
| 0 | `phases/PHASE_00_SETUP.md` | Working machine: Python, VS Code, Git, MySQL, project folder, first check script. | Enables all; QA-02 starts |
| 1 | `phases/PHASE_01_PYTHON_FUNDAMENTALS.md` | Basic Python with small rent and tenant scripts. | Groundwork DB-02, LANG-02 |
| 2 | `phases/PHASE_02_FUNCTIONS_CLASSES.md` | Functions, modules, classes, errors; tiny agreement and bill model. | Groundwork GEN-04, DB-02 |
| 3 | `phases/PHASE_03_GIT_STRUCTURE_TESTS.md` | Repository layout, virtual environments, `rentcore` skeleton, pytest, safe `.gitignore`. | GEN-04, QA-01, SEC-01 |
| 4 | `phases/PHASE_04_DATABASE.md` | MySQL database, first tables, migrations, seed data, backup-before-migration practice. | DB-01–04, DB-05 (first) |
| 5 | `phases/PHASE_05_FASTAPI_LOGIN.md` | API skeleton, error format, users, sessions, hashing, throttling, API tests. | GEN-03, USR-01, 02, 04, SEC-01, 03, 04, LANG-03, QA-01 |
| 6 | `phases/PHASE_06_DESKTOP_FOUNDATION.md` | Desktop starts the server; login, navigation shell, settings screen. | GEN-01, GEN-07, SET-01 (base), USR-04 |
| 7 | `phases/PHASE_07_ANDROID_FOUNDATION.md` | APK on a real phone; SQLite, secure storage, Nepali font, QR scanner proven. | GEN-02 (build); spikes S1, S3 |
| 8 | `phases/PHASE_08_PAIRING.md` | Connect a phone: QR + typed code, certificate pinning, device token, phone login, devices, revoke, reconnect. | PAIR-01–05, SEC-02/03/04, SET-06/07, USR-05 |
| 9 | `phases/PHASE_09_PROPERTIES_TENANTS_AGREEMENTS.md` | Properties, units, tenants, open-ended agreements, opening balance, charge ticks. | PROP-01–04, TEN-01–04, AGR-01/02/04/05, CHG-01 |
| 10 | `phases/PHASE_10_RENT_CHARGES_DUES.md` | Monthly BS bill, rent changes, overdue days, reading entry/correction, discounts. | RENT-01–04/06, AGR-03, CHG-02–08, DISC-01/02, CAL-01/03 |
| 11 | `phases/PHASE_11_PAYMENTS_RECEIPTS.md` | Payments split across months, receipt numbers, void only, history, receipt PDF. | PAY-01–05, RENT-05, USR-03 |
| 12 | `phases/PHASE_12_NEPALI_ENGLISH.md` | Text dictionary everywhere; glossary confirmed; language switch. | GEN-05, LANG-01–03, SET-02 |
| 13 | `phases/PHASE_13_BS_AD_CALENDAR.md` | BS default dates, AD switch, verified conversions, both calendars on papers. | CAL-01–04, GEN-06, RENT-06 |
| 14 | `phases/PHASE_14_OFFLINE_SYNC.md` | Phone screens offline; sync queue; desktop "needs review". | SYNC-01–08, CHG-03 (phone), CHG-09 |
| 15 | `phases/PHASE_15_DASHBOARD_REPORTS.md` | Dashboard, reminders, three report families, PDF + Excel exports. | DASH-01, NOTIF-01–03, REP-01–06 |
| 16 | `phases/PHASE_16_TESTING_SECURITY.md` | User screen, requirement audit, regression run, security and layering checks. | SET-03, QA-01/02, GEN-07, SEC, DB audits |
| 17 | `phases/PHASE_17_PACKAGING_BACKUP.md` | Package Windows app + APK, daily backup and restore, firewall, docs, handover. | SET-04/05, DB-05, GEN-01/02 |

Deferred items (not in any phase): USR-06 roles, TEN-05 photos, RENT-07 refunds, NOTIF-04 push, REP-07 expenses, CAL-05 Devanagari digits, CHG-10 slab tariffs and shared splitting. See REQUIREMENTS.md section 3.

---

## 8. How each phase file is organised (sections A–J)

| Section | What it contains | Do I read it? |
|---|---|---|
| **A. Phase overview** | What is built, why, what works after | Yes, before starting |
| **B. Learning objectives** | Python concepts: plain meaning, where used, small complete example, JavaScript/PHP comparison | Yes, before starting |
| **C. Prerequisites** | What must already exist | Yes |
| **D. Environment preparation** | Exact commands you run yourself, labelled by terminal | Yes, do it |
| **E. Implementation prompt** | Copy-paste block for Agent 2 | Paste unchanged |
| **F. Code walkthrough** | Files, functions, syntax, data flow, what is safe to change | Yes, after Agent 2's handover |
| **G. Execution instructions** | Folder, command, what success looks like, stop, restart, common errors | Yes, do it before review |
| **H. Testing and verification** | Checklist: functional, negative, regression | Yes; send results with the handover |
| **I. Completion gate** | Rules for Done + knowledge checkpoint (with self-check answers) | Yes; Agent 1 checks it |
| **J. Handover** | What passes to the next phase; files that must be preserved | Yes, with Agent 1 |

---

## 9. Recovery habits (use in every phase)

1. **Before a risky step, make the safety copy.** Before migrations, before installing a new package set, before Phase 17: follow the phase's "Safety first" line.
2. **Git is your undo for code.** Each phase ends with a local commit. If a phase goes wrong, `git status` shows what changed; ask Agent 1 before using `git reset --hard` (it discards work).
3. **Database is undoable only through backup.** From Phase 4 on, run `scripts/backup_dev.py` (written in Phase 4) before any migration. If a migration fails, restore the backup (steps in TROUBLESHOOTING.md), fix, retry.
4. **When something fails, record it.** Copy the exact error message into the handover and into `TROUBLESHOOTING.md`. "It didn't work" helps nobody; the exact message usually shows the fix at once.
5. **Stop signals.** Stop and ask Agent 1 when: a command asks for a secret you did not set; a phase wants a package not in its prompt; a requirement in the prompt does not match REQUIREMENTS.md; real data would be touched; a security control is disabled "temporarily".

---

### Ready? Start with Phase 0: `phases/PHASE_00_SETUP.md`.
