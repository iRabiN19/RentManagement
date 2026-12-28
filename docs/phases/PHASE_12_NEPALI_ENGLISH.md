# Phase 12 — Nepali and English Everywhere

Requirements: **GEN-05**, **LANG-01**, **LANG-02**, **LANG-03**, **SET-02**, **SET-01** (new key `language`), **PAY-04** (Nepali default receipts), **PAIR-05** (error messages in both languages), **GEN-06** (labels ready for the calendar switch).
Glossary check: the five rows marked **check** in GLOSSARY.md are confirmed by the owner before the Nepali catalogue is written (Q-01).
No new packages, no migration. Desktop and phone UI become bilingual in this phase; the BS/AD day picker and calendar switch arrive in Phase 13.
Estimated time: 10–14 hours.

---

## A. Phase overview

**What is built:** one text catalogue for the whole app, a language switch on every screen that works without restart, and bilingual error messages, receipts and phone screens.

Before coding — **confirm the glossary words (Q-01).** Ask the owner to confirm the five rows marked **check** in GLOSSARY.md. The agreed defaults:

| Concept | Default word | Alternative asked about |
|---|---|---|
| Landlord / property owner | घरबेटी | घरधनी (formal) |
| Unit | युनिट | इकाइ (formal) |
| Advance credit (paid ahead) | अग्रिम जम्मा | अग्रिम रकम |
| Occupied (unit) | भाडामा दिइएको | भरिएको |
| Record payment | भुक्तानी प्रविष्ट गर्नुहोस् | भुक्तानी लेख्नुहोस् (more everyday) |

If the owner chooses a different word, Agent 1 updates GLOSSARY.md first; then the catalogue uses the confirmed words.

Backend and shared core:
- **`rentcore/messages.py`** — the single catalogue: `MESSAGES = {key: {"en": "...", "ne": "..."}}`, plus `translate(key, lang="ne", **params) -> str` and `SUPPORTED_LANGS = ("ne", "en")`. Keys are stable, dot-named codes (`nav.settings`, `error.INVALID_CREDENTIALS`, `field.full_name`, `receipt.title`, `status.paid_with_discount`). `{name}` placeholders are filled with `str.format`. If a key is missing in the requested language, use English and log a warning `MISSING_TRANSLATION <key> <lang>`; if the key is missing in both, return the key text and log the warning. Unknown `lang` falls back to `"ne"` (default language).
- **Catalogue contents:** every visible string of desktop and phone (Phase 0–11 screens), every error code message (`error.<CODE>` for every code in the API error table), every field name used in validation messages (`field.<name>`), status words (`status.paid_with_discount`, `status.paid`, `status.partly_paid`, `status.overdue`, `status.unpaid`, `status.reading_pending`, `status.due_soon`), buttons, common words, the phone pairing/login/home/diagnostics strings, and the **receipt labels** moved out of `backend/app/pdf/receipt.py` into keys (`receipt.*`). Month names and weekday names are calendar data and stay in `rentcore.bs_calendar` (LANG-02: they are already there in both languages).
- **New setting `language`** — `"ne"` (default) or `"en"`; added to the settings whitelist and validation; returned by `GET /settings` and put with `PUT /settings`; included in the settings summary returned by login. Invalid value → 400 `INVALID_SETTING_VALUE` with `key`.
- **API localisation** — error bodies keep `code` and `params` (the contract); `message` is now filled from the catalogue with `translate(code, lang, **params)`. Language choice: `Accept-Language` header (`ne` or `en` prefix) → else the `language` setting → else `"ne"`. A code with no `error.<CODE>` key falls back to the existing English text and logs the warning. 422 validation errors use the same path with `field.<name>` messages.
- **Receipt PDF** — `backend/app/pdf/receipt.py` uses `translate("receipt.<x>", lang)` instead of its private label dict. Default stays `"ne"` (PAY-04); `?lang=en` gives all-English labels. No layout change.

Desktop (Flet):
- **`src/labels.py` becomes a thin wrapper** over `rentcore.messages`: `set_language("ne"|"en")`, `get_language()`, and `label(key, **params)` (same call shape the views already use, so views do not change). The current language lives in `AppState.language`, initial value = `settings.language` from login (default `"ne"`).
- **Language switch (one tap):** a small `नेपाली | English` segmented control in the shell header (visible on every page once logged in) and a "Language" dropdown in Settings → General. Also on the login and setup screens (one tap, stored as the setting after login / kept locally before login). Choosing a language: update the state, `PUT /settings {language}` when logged in, set the API client's `Accept-Language` header, and **re-render the current view immediately** (the existing `show(view)` pattern; no app restart).
- **Error messages** are shown from `label("error." + code, **params)`; if the key is absent, fall back to the server `message` (which is localised anyway).
- **Default:** a fresh install opens in Nepali (W-01). The chosen language is saved on the server, so desktop, receipts and reports follow it.
- The Nepali UI uses the catalogue words exactly as GLOSSARY.md defines (W-05, W-06, W-07, W-09, W-10); money stays `रु. 10,550` with Western digits and lakh grouping (W-02, W-03, W-11).

Phone (apps/mobile):
- **`src/labels.py` becomes a wrapper** over `rentcore.messages` with the existing `label(lang, key, **params)` (the screens keep their calls; the local EN/NE dicts are deleted).
- **Language switch:** one-tap `नेपाली | English` on the pair screen, LOGIN screen, home and diagnostics screens. The chosen language is stored in the phone's local `meta` table (`language`); default `"ne"`, or the server's `language` setting received in the login/claim settings summary when the user has not chosen yet. Switching re-renders the current screen without restart.
- The phone API client sends `Accept-Language` with every call, so pairing and login errors come back in the chosen language (PAIR-05); the screens render from `code` + `params` through the catalogue (LANG-03).

**Why this phase is necessary:** the owner's tenants and family use Nepali; the owner also reads English. Doing it once through one catalogue (shared by desktop, phone, receipts and later reports) means a word changes in one place (GLOSSARY.md → `messages.py`) and every screen follows.

**After this phase you can:** switch every desktop page and phone screen between Nepali and English with one tap (no restart); see errors, status words and receipts in both languages; trust that no raw key is shown; and know where every word comes from.

---

## B. Learning objectives

### 1. One catalogue, two languages

- **Meaning:** every text is looked up by a **stable key** (a code like `nav.settings` or `error.INVALID_CREDENTIALS`), not by an English sentence. The catalogue holds the same key twice: `"en"` and `"ne"`. Placeholders such as `{retry_after_seconds}` let one text carry numbers (`"Try again in {retry_after_seconds} seconds"`). Missing translations never crash: fall back to English and log a warning so the coverage test catches it.
- **Where used:** `packages/rentcore/rentcore/messages.py`; every app, the API error handler and the receipt PDF.
- **Compare:** Vue `vue-i18n` / Laravel `lang/*.json`; the key is like a translation ID, and the JSON files are like the `en`/`ne` halves of `MESSAGES`.
- **Example:**

```python
MESSAGES = {
    "nav.settings": {"en": "Settings", "ne": "सेटिङ"},
    "error.RATE_LIMITED": {
        "en": "Too many attempts. Try again in {retry_after_seconds} seconds",
        "ne": "धेरै पटक प्रयास भयो। {retry_after_seconds} सेकेन्डपछि फेरि प्रयास गर्नुहोस्",
    },
    "status.paid": {"en": "Paid", "ne": "तिरेको"},
}
```

### 2. A bilingual API keeps the contract in codes

- **Meaning:** the API's error body keeps `code` and `params`; only the human `message` is translated (from `Accept-Language`, else the setting). Apps should render errors from `code` + `params` through their own catalogue. That way a missing server message never blocks the UI, and the same code gives the same words on desktop and phone (LANG-03).
- **Where used:** the backend error handler; `api_client` in desktop and phone pass `Accept-Language`.
- **Compare:** Laravel's `App::setLocale()` from the request header and `__('errors.code')` in the response; the code stays the contract just like an API error code in your REST services.

### 3. Switching language without restart

- **Meaning:** the app keeps one `language` value in its state. Every label is read at render time. When the value changes, the current view is rebuilt (call the same `show(view)` builder again); nothing else reloads. The setting is stored so the next start uses it.
- **Where used:** desktop `AppState.language` + `show()`; phone `meta` + view rebuild; the server setting `language` for the default.
- **Compare:** a Vue `locale` ref in the store with computed labels; changing it re-renders components without a page reload.

### 4. Nepali in buttons, tables and PDFs

- **Meaning:** Nepali words are often longer than English ones, and Devanagari needs a font with those glyphs. Buttons and table cells must be allowed to grow (no fixed-width clipping); dialogs get a little more width; numbers, dates and amounts stay in Western digits (W-02); money is `रु. 10,550` and lakh-grouped (W-03, W-11). PDFs embed the Noto Sans Devanagari font from Phase 11; screens use the font proven in Phase 7.
- **Where used:** all desktop views, phone screens, receipt PDF.
- **Compare:** CSS with a web font and flexible buttons; the same rule of "no fixed pixel widths for text".

### 5. Testing translations

- **Meaning:** you cannot check every screen in two languages by hand every time. Two cheap automated tests do most of it: (a) the **catalogue check** — every key has non-empty `en` and `ne` and the same placeholder names in both; (b) the **key coverage check** — every literal key used in the app code exists in the catalogue, and every API error code has an `error.<CODE>` entry. Then a short manual sweep looks at layout.
- **Where used:** `packages/rentcore/tests/test_messages.py`, `backend/tests/test_message_coverage.py`.
- **Compare:** i18n lint rules in a JS project ("no missing keys", "no hard-coded strings").

---

## C. Prerequisites

- Phase 11 is **Done**: payments, receipts and the receipt PDF work; S4 passed; all screens exist; tests pass.
- The owner has confirmed the five glossary words (Q-01) and Agent 1 has updated GLOSSARY.md if any changed.
- `.venv` active; two-terminal dev start works; the phones are paired and can log in (Phase 8 screens).
- Backup: `python scripts/backup_dev.py`.

---

## D. Environment preparation

| Step | Folder | Command | Expected |
|---|---|---|---|
| 1 | `<repo>` | `.venv` active: `python scripts/check_env.py` | ALL GOOD |
| 2 | `<repo>` | `python -m pytest -q` | baseline passing |
| 3 | `<repo>` | `python scripts/backup_dev.py` | backup file printed |
| 4 | glossary | Confirm the five "check" words in GLOSSARY.md with the owner (Q-01) | Agent 1 records the answer; GLOSSARY.md updated first if needed |
| 5 | `<repo>` (terminal 1) | `python scripts/run_backend.py` | HTTPS 8443 ready |
| 6 | `apps/desktop` (terminal 2) | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens; login works |
| 7 | `apps/mobile` (optional now) | `flet build apk` when you want to check the phone screens (first build is slow; Phase 14 rebuilds anyway) | APK installs |

No new packages. No database change.

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 12 — Nepali and English everywhere)
Put every visible text in one shared catalogue (rentcore/messages.py) with en and ne entries, add the language setting and one-tap language switch on desktop and phone (no restart), localise API error messages via Accept-Language, move receipt labels into the catalogue, and verify there are no untranslated keys in either language on any screen.

Requirements covered: GEN-05, LANG-01, LANG-02, LANG-03, SET-02, SET-01 (language key), PAY-04 (Nepali default receipt), PAIR-05. No calendar/BS picker changes (Phase 13), no phone data screens or sync (Phase 14), no new business logic, no new packages, no migration.

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §6.1 (API conventions: Accept-Language, error body), §11.3 (language architecture), §14 risk S1 (phone font)
- docs/REQUIREMENTS.md: GEN-05, LANG-01..03, SET-01, SET-02, PAY-04, PAIR-05, SYNC-07, AGR-05, RENT-02
- docs/DECISIONS.md: W-01..W-11 (all wording rules), D-15, D-22, D-24, D-28, D-29, Q-01
- docs/GLOSSARY.md: all sections — it is the single word list; the five rows marked **check** are confirmed by the owner before you start
- docs/phases/PHASE_12_NEPALI_ENGLISH.md sections B and F

Assumed state: Phases 0–11 Done. Desktop (apps/desktop) has labels.py with an EN dict and label(key, **params) (Phase 6); views (login, setup, shell, settings, devices, properties, tenants, agreements, dues, payments, dialogs, receipt open) call label("..."). Phone (apps/mobile) has labels.py with EN and NE dicts and label(lang, key, **params) for its pair/login/home/diagnostics screens and API client with an Accept-Language header if already added (check; add if missing). Backend error handler returns {"error": {"code", "params", "message"}} with English message text; settings whitelist has default_due_day_bs, remind_days, electricity_rate_per_unit, landlord_name/address/phone, backup_folder, backup_hour, allow_lan (no language key yet). Receipt PDF (backend/app/pdf/receipt.py) has a private labels dict with NE and EN, default lang "ne". rentcore has money.py, errors.py, rules.py, bs_calendar.py; no messages.py yet. GLOSSARY.md and DECISIONS.md are Agent 1 files — do not edit them.

## 3. Allowed dependencies (exact list, no others)
None new. rentcore.messages uses only the Python standard library (logging, string). Both apps import rentcore (desktop in the same .venv; phone includes rentcore as proven in Phase 7). Do not add i18n packages.

## 4. Files to create or modify

### Shared core
Create packages/rentcore/rentcore/messages.py:
- SUPPORTED_LANGS = ("ne", "en"); DEFAULT_LANG = "ne".
- MESSAGES: dict[str, dict[str, str]] with keys -> {"en": "...", "ne": "..."}; keys are dot-named stable codes grouped by prefix: app.*, common.* (save, cancel, close, back, search, add, edit, archive, yes, no, ok, confirm, ...), nav.* (dashboard, properties, tenants, dues, payments, reports, settings, devices, logout, ...), setup.*, login.*, settings.*, devices.*, pair.*, properties.*, tenants.*, agreements.*, dues.*, readings.*, discounts.*, rent_changes.*, payments.*, receipt.*, status.* (paid, paid_with_discount, partly_paid, overdue, unpaid, reading_pending, due_soon), error.<CODE> (one per API error code listed below), field.<name> (one per field name used in validation messages: name, address, label, unit_type, full_name, phone, monthly_rent, due_day_bs, deposit_amount, opening_amount, start_date_ad, start_date_bs, end_date_ad, end_date_bs, bs_year, bs_month, new_reading, amount, reason, note, payment_date_ad, payment_date_bs, allocations, username, password, display_name, old_password, new_password, electricity_start_reading, water_amount, waste_amount ...), phone.* (phone screens: pair view, TOFU panel, manual form, login view, home view, diagnostics, reconnect), report.* (titles/columns reserved for Phase 15: monthly collection report, outstanding dues list, tenant payment history, yearly summary, plus common column words; Phase 15 may add more).
- English values: use the existing English wording from apps/desktop/src/labels.py, apps/mobile/src/labels.py, backend/app/pdf/receipt.py and the API messages, so nothing gets worse in English. Nepali values: use GLOSSARY.md words exactly (section by section) — e.g. status words per W-07: तिरेको, आंशिक तिरेको, नतिरेको, म्याद नाघेको, तिर्नुपर्ने; paid_with_discount = छुटसहित तिरेको; receipt title = भाडा रसिद; receipt number = रसिद नम्बर; received by = रकम बुझ्ने; method Cash = नगद; void = अमान्य गर्नुहोस् / अमान्य; duplicate = प्रतिलिपि; landlord = घरबेटी; tenant = भाडावाल; property = सम्पत्ति; unit = युनिट; discount = छुट; month = महिना; buttons use the polite command form (...गर्नुहोस्, W-04); loanwords stay (बिल, मिटर रिडिङ, पासवर्ड, ड्यासबोर्ड, सेटिङ, ब्याकअप, सिंक, W-06). Use the five confirmed glossary "check" words (landlord, unit, occupied, advance credit, record payment) as Agent 1 states them (defaults as in GLOSSARY.md).
- Placeholders {name} must appear with the SAME names in both languages. Do not put HTML, Markdown or Python format specs beyond {name} inside values (no {x:,.2f} — money is formatted before it reaches a text).
- translate(key: str, lang: str = "ne", **params: object) -> str: normalise lang (startswith "ne" -> "ne"; startswith "en" -> "en"; anything else -> DEFAULT_LANG). Look up MESSAGES.get(key): missing -> logging.getLogger("rentcore.messages").warning("MISSING_TRANSLATION %s %s", key, lang) and return key. Entry missing or empty for lang -> log warning and use the "en" value. Format with params when present (str.format; leave unknown braces untouched is not needed — keys are tested). Export a helper all_keys() -> list[str] and missing_translations() -> list[tuple[key, lang]].
- Keep this module standard-library only (D-13/D-25).
Create packages/rentcore/tests/test_messages.py:
- every key has non-empty "en" and "ne" (missing_translations() == []); placeholder name sets equal between en and ne for every key (use string.Formatter().parse); no value equals its key; no value contains "MISSING_TRANSLATION"; values do not start or end with whitespace;
- translate fills params; unknown lang falls back to "ne"; missing key returns the key and logs a warning (use caplog); missing Nepali value falls back to English and logs (temporarily monkeypatch/duplicate an entry or pass a fake? do not mutate MESSAGES globally — test via a small internal helper or caplog on a copied dict through the function's optional... design translate to call a private _lookup(MESSAGES, key, lang) you can unit-test with a test dict);
- every status word key exists (status.paid, status.paid_with_discount, status.partly_paid, status.overdue, status.unpaid, status.reading_pending, status.due_soon).

### Backend
Create backend/app/i18n.py (or add to an existing util): request_lang(request) -> "ne"|"en": read header Accept-Language (first token before comma/semicolon; prefix ne/en), else the settings `language` value (read via the settings service with safe fallback), else "ne"; message_for(code: str, params: dict, lang: str, fallback: str = "") -> str: translate("error." + code, lang, **params) when the key exists, else fallback or the English text; validate_message(key, lang, **params) for 422 (field.<name>).
Modify the error handler(s) (Phase 5 location: FastAPI exception handlers in main.py or exception_handlers.py): every error response computes message from the code using the request language (the `message` field only; code and params unchanged). 422 validation errors: message built from field.<name> (first error's field; params {field}), keep code VALIDATION_ERROR and params as now. A code with no catalogue key logs the missing warning once and uses the current English message. Auth/claim/device-gate handlers included (they may not have the settings service available before auth — fall back to header or "ne").
Modify backend/app/services/settings.py (or wherever the whitelist lives): add key `language` (string, allowed values "ne" or "en", default "ne"); invalid -> 400 INVALID_SETTING_VALUE with params {key, reason}. GET /settings returns it (default when not stored). PUT /settings accepts it. Login response settings summary includes language (and whatever summary it already returns).
Modify backend/app/pdf/receipt.py: delete the private label dict; build labels via translate("receipt.<x>", lang) for every word (title, receipt no, date line, landlord, address, phone, tenant, property/unit, month, rent, electricity, electricity pending, water, waste, opening, advance applied, discount, paid now, balance, total paid, method, cash, received by, void, duplicate, note). Default lang "ne" (PAY-04); lang "en" all-English. Keep the layout, shaping helper, font and money formatting unchanged. Receipt content for the tests: same as Phase 11.
Create backend/tests/test_i18n.py:
- error message localised: cause a known error (e.g. POST /auth/login wrong password) with Accept-Language: ne -> message equals translate("error.INVALID_CREDENTIALS", "ne"); with Accept-Language: en -> English; with no header and settings language "en" -> English; with no header and default settings -> Nepali. Do this for one error per group: auth (INVALID_CREDENTIALS), settings (INVALID_SETTING_VALUE or UNKNOWN_SETTING), pairing/device gate (DEVICE_TOKEN_REQUIRED from a faked non-loopback request as in Phase 8 tests), a business error (ALLOCATION_EXCEEDS_BALANCE from a payment attempt) and a 422 VALIDATION_ERROR (message uses field.<name>, code stays VALIDATION_ERROR).
- pending: settings `language` default "ne"; PUT "en" -> saved and returned; PUT "xx" -> 400 INVALID_SETTING_VALUE; login settings summary includes language.
- receipt PDF: valid for lang=ne and lang=en (200, application/pdf, %PDF); unit-check that a small helper or the builder receives Nepali receipt words for ne and English words for en (expose the label lookup you use, e.g. receipt_labels(lang) -> dict, and test "title" equals "भाडा रसिद" for ne and "RENT RECEIPT" for en; money still formatted with rentcore.money.format_money and lakh grouping).
Create backend/tests/test_message_coverage.py:
- scan apps/desktop/src, apps/mobile/src and backend/app (and backend/app/pdf) .py files with a regex for label("..."), label(lang, "..."), translate("...", ...) and similar literal keys; every literal key found must exist in rentcore.messages.MESSAGES (dynamic keys such as "error." + code or f-strings are skipped by the regex; list them in an ALLOW list with a comment). Also walk the backend central error-code → status mapping table (import it) and assert `error.<CODE>` exists for every code (this covers the dynamic error keys), and that every error.<CODE> key in the catalogue is a real code in the table (no stale keys).
- The test must pass from the repo root with python -m pytest -q.
Modify docs: API_DOCUMENTATION.md (Accept-Language behaviour, messages localised, error shape unchanged; settings language key), DEVELOPMENT_SETUP.md (how to switch language, where the catalogue lives, how to add a word: GLOSSARY.md -> messages.py -> tests), TROUBLESHOOTING.md, CHANGELOG.md. No requirements.txt change. No new migration.

Error codes that must have error.<CODE> entries (collect the exact current list from the code and docs/API_DOCUMENTATION.md; this list is a checklist, not the source of truth): INVALID_CREDENTIALS, USER_DISABLED, RATE_LIMITED, NOT_AUTHENTICATED, SESSION_EXPIRED, WEAK_PASSWORD, WRONG_PASSWORD, USERNAME_TAKEN, USER_NOT_FOUND, CANNOT_DISABLE_SELF, SETUP_ALREADY_DONE, SETUP_LOCAL_ONLY, DEVICE_TOKEN_REQUIRED, DEVICE_REVOKED, PAIR_CODE_INVALID, PAIR_CODE_USED, PAIR_CODE_EXPIRED, LAN_DISABLED, LAN_NOT_BOUND, NO_LAN_ADDRESS, DEVICE_NOT_FOUND, UNKNOWN_SETTING, INVALID_SETTING_VALUE, VALIDATION_ERROR, INTERNAL_ERROR, BAD_RESPONSE (client-side code: keep in app dictionaries only if not an API code), PROPERTY_NOT_FOUND, PROPERTY_NAME_TAKEN, PROPERTY_HAS_ACTIVE_AGREEMENT, UNIT_NOT_FOUND, UNIT_LABEL_TAKEN, UNIT_OCCUPIED, UNIT_ARCHIVED, UNIT_HAS_ACTIVE_AGREEMENT, TENANT_NOT_FOUND, TENANT_ARCHIVED, TENANT_HAS_ACTIVE_AGREEMENT, AGREEMENT_NOT_FOUND, AGREEMENT_NOT_ACTIVE, ELECTRICITY_READING_REQUIRED, ELECTRICITY_NOT_ENABLED, ELECTRICITY_START_READING_MISSING, ELECTRICITY_HAS_READINGS, INVALID_OPENING_BALANCE, END_BEFORE_START, END_IN_FUTURE, BS_DATE_OUT_OF_RANGE, DUE_NOT_FOUND, READING_NOT_FOUND, READING_EXISTS, NEW_READING_LOWER, READING_MONTH_FUTURE, READING_MONTH_BEFORE_START, READING_MONTH_AFTER_END, CORRECTION_BREAKS_CHAIN, RENT_CHANGE_EXISTS, RENT_CHANGE_CONFLICT, RENT_CHANGE_BEFORE_START, DISCOUNT_NOT_FOUND, DISCOUNT_EXCEEDS_BALANCE, DISCOUNT_ALREADY_VOIDED, PAYMENT_NOT_FOUND, PAYMENT_DATE_IN_FUTURE, DUPLICATE_ALLOCATION, ALLOCATION_DUE_NOT_IN_AGREEMENT, ALLOCATION_NOT_POSITIVE, ALLOCATION_EXCEEDS_BALANCE, PAYMENT_ALREADY_VOIDED, ADVANCE_MONTH_NOT_FUTURE, ADVANCE_MONTH_TOO_FAR.

### Desktop (apps/desktop)
Modify src/labels.py: replace the EN dict with a wrapper over rentcore.messages: set_language(lang), get_language() (default "ne"), label(key, **params) -> translate(key, get_language(), **params); keep a tiny dict only for client-only codes if any (e.g. BAD_RESPONSE, ApiUnreachable text -> put them in the catalogue as error.BAD_RESPONSE / error.NETWORK instead). Do not rename label(). Views stay unchanged except where §4 adds the switch/header.
Modify src/state.py: AppState gets language: str = "ne" (and helper to read the language from the login settings summary).
Modify src/api_client.py: store lang (ne/en) on the client and send header Accept-Language on every request; method set_language(lang).
Modify src/views/shell_view.py (and login/setup views): add a one-tap language control (ft.SegmentedButton or two small TextButtons "नेपाली" | "English") in the header of every logged-in page; one tap: set AppState.language, labels.set_language, api_client.set_language, PUT /settings {"language": lang} (best effort; on failure show the mapped error but still switch the UI), then re-render the current view using the existing show(view) mechanism (no restart). On login and setup screens the control is present too (before login it only changes the local language; after login the server's saved value is loaded and used).
Modify src/views/login_view.py, src/views/setup_view.py, src/views/settings_view.py: Settings → General gets a "Language / भाषा" dropdown (नेपाली / English) that saves via PUT /settings and triggers the same re-render; login and setup show the toggle; after login set language from the returned settings summary (unless the user switched on the login screen — then save that choice to settings).
Check every view: all visible strings come from label("...") (replace any stray English literals found while translating — table headers, dialog titles, hint texts, placeholder texts, snackbar texts, status text mapping to status.<status>, error mapping to error.<CODE>, validation messages to field.<field> / validation keys). Empty-state texts, confirmation dialogs and tooltips included.
Behaviour: buttons and labels must not clip in Nepali (use wrapping/auto-width where the existing layout uses fixed widths; widen dialogs if needed); numbers, dates and money stay Western digits; table headers come from the catalogue.

### Phone (apps/mobile)
Modify src/labels.py: wrapper over rentcore.messages: label(lang, key, **params) -> translate(key, lang, **params) (keep the signature); delete the local EN/NE dicts.
Modify src/app.py and the views (pair_view, phone_login_view, phone_home_view, diagnostics, welcome): add the one-tap language control on each screen; language stored in the local meta table ("language"; default "ne" or the server setting received in claim/login response when the user has not chosen yet); switching saves meta and re-renders the current screen (no restart, no re-pairing, no logout). Phone API client: send Accept-Language on every request; read the settings summary language from the login/claim response to initialise.
Behaviour: errors shown from code via translate("error." + code, lang, **params); TOFU/fingerprint instructions, pair errors, diagnostics strings and home text all from the catalogue; no hard-coded Nepali/English strings left in phone views.

## 5. Out of scope — do not build
BS date picker, AD calendar switch, `calendar` setting, date display changes (Phase 13); phone dues/payments/reading screens, sync, review items (Phase 14); dashboard, reports, PDF/XLSX reports (Phase 15; report.* keys may be created now but no report code); new business logic or endpoint behaviour (only the language setting and localised messages); new packages or major UI redesigns; Devanagari digit switch (CAL-05 out of v1); editing GLOSSARY.md or DECISIONS.md (Agent 1 only); changing receipt layout or payment logic; changing error codes.

## 6. Tests and checks
- rentcore/tests/test_messages.py (as listed) and backend/tests/test_i18n.py and backend/tests/test_message_coverage.py (as listed); existing tests must still pass (where existing tests assert on English error `message` strings, keep them passing: default language is "ne" now, so either assert on `code` (preferred) or send Accept-Language: en in those tests — state what you changed; do not weaken code assertions).
- Desktop/mobile pure tests: if desktop or phone has pure tests for labels, update them to the catalogue wrapper; keep them passing.
- `python -m pytest -q` from the repo root: all pass; paste summary and new-test count.

Manual sweep (you do; paste one line per screen; do this in both languages):
- Desktop screens in Nepali then English (one tap in the header, no restart): login, setup (if reachable), shell/nav, Settings → General (language dropdown), Settings → Devices (QR dialog, device list), Properties (list, detail, add/edit/archive dialogs, start agreement form), Tenants (list, detail), Agreement detail (ledger, rent change, terminate dialog), Dues page (table headers, status words, totals, all dialogs: reading, correction, discount, void, rent change), Due detail, Payments (filters, list, record payment, payment detail, void dialog), receipt open snackbar. Record: any key shown raw (must be none), any clipped/overflowing text in Nepali (fix), any wrong word versus GLOSSARY.md (fix).
- Error messages: wrong password on login in Nepali and English; a refused payment over balance in both; a 422 (e.g. empty field through /docs or the form) in both; the rate-limit message with seconds in both.
- Receipt PDF: open one receipt in Nepali (default) and one in English — all labels from the catalogue; amounts `रु. 10,550` / `Rs 10,550` (lakh grouping for large amounts), Western digits; Devanagari shaped correctly; layout unchanged.
- Phone (build APK and install on a real phone; or at minimum PC `flet run` in apps/mobile and state which): pair screen (labels, TOFU panel, manual form errors), login screen, home screen, diagnostics; switch नेपाली/English one tap on each; close and reopen the app -> language remembered; pair/login still work after switching (no re-pair, no logout).
- Check: money stays `रु.` with Western digits in Nepali; dates unchanged (still AD/BS as they are today); status words match W-07 (तिरेको, आंशिक तिरेको, नतिरेको, म्याद नाघेको) and छुटसहित तिरेको for paid_with_discount.
- Update docs; commit with message "Phase 12: Nepali and English catalogue, language switch and localised messages"; working tree clean; no build output, .env or data committed. Paste the test summary, the coverage test result, the list of any keys added to the allow list, and the manual sweep result lines.

## 7. Acceptance criteria (Agent 1 will check each)
- One catalogue in rentcore/messages.py (stdlib only) holding all texts in en and ne with matching placeholders; translate() behaves per §4 (fallback + MISSING_TRANSLATION warning); tests pass; no missing translations.
- Language setting: whitelist, default "ne", validation, GET/PUT, login summary; invalid value refused with INVALID_SETTING_VALUE.
- API error `message` localised by Accept-Language else setting; code/params unchanged; 422 messages via field keys; every API error code has an error.<CODE> entry (coverage test).
- Receipt PDF uses the catalogue for all labels in ne and en; default ne; layout/shaping/money unchanged.
- Desktop: header one-tap switch and Settings language dropdown work without restart on every page; language is saved on the server and restored after restart/login; all visible strings through labels.py (no stray literals); Nepali text not clipped; status/error words from the catalogue.
- Phone: one-tap switch on pair/login/home/diagnostics, stored in meta, re-renders without restart, survives reopen; Accept-Language sent; all phone strings from the catalogue; APK still pairs and logs in.
- Manual sweep recorded in both languages on both apps; no raw key shown; words match GLOSSARY.md (including the confirmed check words); docs updated; no Agent 1 document changed; commit exists.
- Decisions recorded for Agent 1: the confirmed glossary words used (or "defaults confirmed"); where the phone takes its initial language from; any English tests adjusted to check `code` instead of `message`; any catalogue keys added to the coverage allow list; anything that could not be translated (should be none).

## 8. Out-of-scope edits
Do not change: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, docs/phases/*, lessons/*, scripts/*, migrations (any), business rules in backend services (except the settings whitelist and message building), rentcore money/rules/bs_calendar semantics, receipt layout, existing error codes, existing API request/response shapes (except adding the localised `message` text and the `language` setting), Phase 5–11 auth/pairing/payment behaviour.

## 9. Commands you may run
Repo root with .venv active: python -m pytest -q, python scripts/backup_dev.py, python scripts/run_backend.py [--lan] (stop before finishing), python scripts/check_env.py, git ... . apps/desktop: $env:RENTAPP_EXTERNAL_BACKEND="1"; flet run (stop before finishing). apps/mobile: flet run (PC) or flet build apk (report if you built). Do not touch rentdb; do not push or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections; "none" where it applies) with exact outputs: pytest summary and new-test count, coverage test result, glossary words confirmed, the manual sweep result lines for desktop and phone in both languages, any existing tests adjusted (and why), and any edge decision you had to make. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md (for example a glossary word change, or a string that cannot be translated without changing layout), stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### Where a word comes from

```
GLOSSARY.md (word list, owner-confirmed)  ──►  packages/rentcore/rentcore/messages.py
                                                 MESSAGES["payments.record"] = {"en": "...", "ne": "..."}
                                                        │
        ┌──────────────────────────────┬────────────────┴──────────────────┐
        ▼                              ▼                                   ▼
Desktop labels.label(key)        Phone labels.label(lang, key)       API error handler
(built from rentcore.messages)   (built from rentcore.messages)      message = translate("error."+code, lang)
        │                              │                                   │
        ▼                              ▼                                   ▼
Desktop screens (Flet)           Phone screens (Flet)                JSON error body {code, params, message}
                                                                      Receipt PDF (receipt.* keys via translate)
```

### The catalogue entry and the lookup rule

```python
# packages/rentcore/rentcore/messages.py (shape)
MESSAGES = {
    "payments.record": {"en": "Record payment", "ne": "भुक्तानी प्रविष्ट गर्नुहोस्"},
    "receipt.title": {"en": "RENT RECEIPT", "ne": "भाडा रसिद"},
    "error.RATE_LIMITED": {
        "en": "Too many attempts. Try again in {retry_after_seconds} seconds",
        "ne": "धेरै पटक प्रयास भयो। {retry_after_seconds} सेकेन्डपछि फेरि प्रयास गर्नुहोस्",
    },
    "status.paid_with_discount": {"en": "Paid with discount", "ne": "छुटसहित तिरेको"},
}

translate("status.paid_with_discount", "ne")            # "छुटसहित तिरेको"
translate("error.RATE_LIMITED", "en", retry_after_seconds=30)
# "Too many attempts. Try again in 30 seconds"
translate("payments.record", "ne")                       # "भुक्तानी प्रविष्ट गर्नुहोस्"
```

Lookup order: requested language → English (log `MISSING_TRANSLATION <key> <lang>`) → the key text itself (log `MISSING_TRANSLATION <key>`). The test `missing_translations() == []` makes the fallback path unreachable in normal use.

### How an error message is chosen on the server

```
Request POST /api/v1/auth/login  (Accept-Language: ne)
  -> handler raises/returns error code INVALID_CREDENTIALS, params {}
  -> request_lang(): Accept-Language "ne"  (else settings language, else "ne")
  -> message = translate("error.INVALID_CREDENTIALS", "ne")
  <- 401 {"error": {"code": "INVALID_CREDENTIALS", "params": {}, "message": "प्रयोगकर्ता नाम वा पासवर्ड मिलेन"}}
Desktop: labels.label("error.INVALID_CREDENTIALS") -> same words from the same catalogue.
Phone:   labels.label(lang, "error.INVALID_CREDENTIALS") -> same words.
```

The code and params are untouched, so nothing in the apps depends on the server's wording.

### Switching language on the desktop without restart

```
Header control:  [ नेपाली | English ]   (ft.SegmentedButton or two TextButtons)
  -> on change(lang):
        state.language = lang
        labels.set_language(lang)      # rentcore.messages via wrapper
        api_client.set_language(lang)  # Accept-Language header
        api_client.update_settings({"language": lang})   # saved on the server
        show(state.current_view)       # rebuild the same view in the new language
No page reload, no re-login; dialogs closed and reopened use the new language;
logout/login shows the saved language again (from the login settings summary).
```

### Adding or changing one word (the only workflow)

1. Agent 1 changes the word in GLOSSARY.md (owner-confirmed) — one row.
2. Agent 2 changes the same key in `MESSAGES` for both `en` and `ne`.
3. `python -m pytest -q` runs the catalogue tests (placeholder match, no missing translation) and the coverage test.
4. Printed receipts already given out do not change; the next receipt uses the new word (GLOSSARY §10).

### Nepali layout notes for the desktop

- Devanagari text is often longer: do not clip in fixed-width buttons or table cells; let buttons size to their label; give dialogs some extra width; allow wrapping in long hints.
- Keep numbers, dates and amounts in Western digits; money comes from `rentcore.money.format_money(value, lang)` (`रु. 10,550` / `Rs 10,550`; lakh grouping: `रु. 12,50,000`).
- Status words come from `status.<status>` keys; do not build status text from the API status string directly.
- Table headers and empty-state texts are labels too; search the views for quoted English literals when finishing.

**Safe to change yourself:** wording of a Nepali or English value (keep GLOSSARY.md words), spacing, dialog widths, column widths, ordering of buttons.
**Do not change without understanding:** key names (they are referenced in code and tests), the translate fallback + warning rule, the placeholder names, the error-code keys (`error.<CODE>`), the language-setting defaults, the receipt key names, and the fact that every visible string comes through the catalogue.

---

## G. Execution instructions

| Terminal | Folder | Command | Success |
|---|---|---|---|
| tests | `<repo>` | `python -m pytest -q` | all passed |
| 1 — backend | `<repo>` | `python scripts/run_backend.py` | HTTPS 8443 ready |
| 2 — desktop | `apps/desktop` | `$env:RENTAPP_EXTERNAL_BACKEND="1"; flet run` | window opens; login works |
| phone build (optional now) | `apps/mobile` | `flet build apk` → `build\apk\app-release.apk`; install | APK installs, opens |

Walk-through to repeat yourself:
1. Start backend + desktop. The login screen appears in **Nepali** by default (fresh settings). Tap **English** → the same screen switches at once; no restart. Log in. The language is now saved as English on the server.
2. Open Settings → General → Language → choose **नेपाली** → Save. The whole app switches immediately: navigation, Properties, Tenants, Dues, Payments, Settings, dialogs.
3. Walk every screen in Nepali, then switch to English and walk them again: no raw keys (like `payments.record`), no clipped words, no English words left in the Nepali UI (except proper names, month labels from data and money prefix rule), no Nepali words left in the English UI.
4. Wrong password on login in both languages → the message language matches the chosen language; in Nepali the text is the catalogue's Nepali text. Repeat a refused over-payment → Nepali message. Open `/docs` and send a bad body → the 422 message uses the field name key in Nepali (Accept-Language `ne` in the browser) or English.
5. Open a payment → Print receipt with the receipt language "ne" → Nepali labels (भाडा रसिद, रसिद नम्बर, रकम बुझ्ने, नगद, …); then with "en" → English labels (RENT RECEIPT, Receipt No, …). Amounts show `रु. 10,550` / `Rs 10,550`.
6. Status words: look at a partly paid month → `आंशिक तिरेको` in Nepali, "Partly paid" in English; a month with a full discount → `छुटसहित तिरेको`; an overdue month → `म्याद नाघेको`.
7. Phone: open the app → pair screen in Nepali → tap **English** → labels switch at once; wrong code → English error; switch back → Nepali error; log in → home in Nepali; reopen the app → language remembered; pairing and login still work.
8. Restart the backend and the desktop → the last chosen language is still active.

Stopping/restarting: Ctrl+C both terminals; start the backend first.

**Common errors and fixes**

| What you see | Cause | Fix |
|---|---|---|
| A raw key like `dues.status.paid` on screen | The key does not exist in the catalogue, or the label call uses a wrong name | Add the key to `MESSAGES` (both languages) or fix the call; the catalogue test + coverage test should have caught it — run `python -m pytest -q` |
| `MISSING_TRANSLATION` warning in the backend log | A message was requested without a Nepali value, or a code has no `error.<CODE>` key | Add the missing value; the catalogue test lists missing items via `missing_translations()` |
| Language switch changes only part of the screen | The view was not re-rendered from its builder, or some texts are literals inside handlers | Re-render the current view through `show(current_view)`; move literals into `labels.label(...)` |
| A test that checked an English `message` now fails (gets Nepali) | Default language is now Nepali | Assert on `code`/`params` instead, or send `Accept-Language: en` in that test (record which tests you changed) |
| Nepali text is cut off in a button or table cell | Fixed width or no wrapping | Let the control grow, wrap the text, or widen the dialog/column |
| Phone shows English after switching to Nepali | A view still imports the old local dict or is not rebuilt | Use the catalogue wrapper; rebuild the screen on switch; check the meta "language" value |
| Receipt still shows old English labels in Nepali mode | The PDF builder still uses the old dict or a wrong key prefix | Use `translate("receipt.<x>", lang)` everywhere in `backend/app/pdf/receipt.py` |
| Invalid `language` in `PUT /settings` | Value not "ne"/"en" | Send `"ne"` or `"en"`; the server answers 400 `INVALID_SETTING_VALUE` |

---

## H. Testing and verification checklist

**Automated**
- [ ] `python -m pytest -q` from `<repo>`: all pass; paste summary and new-test count.
- [ ] Catalogue test: every key has non-empty `en` and `ne`; placeholders match; fallback and warning tested; status keys present.
- [ ] Coverage test: every literal label/translate key in app code exists; every API error code in the central table has `error.<CODE>`; no stale error keys.
- [ ] i18n API tests: error messages in ne/en (auth, settings, business error, 422, device gate), `language` setting default/validation/save/login summary, receipt PDF in ne and en with the expected label words.

**Functional (desktop, both languages)**
- [ ] First start (or reset settings) shows Nepali; one-tap switch in the header works on every page without restart; Settings language dropdown works.
- [ ] Choice is saved on the server: restart backend and desktop → same language after login.
- [ ] Every screen in Nepali and English shows catalogue words only (no raw keys); no clipped text in Nepali; table headers, dialogs, tooltips, snackbars, empty-state texts included.
- [ ] Status words match W-07 and W-08 (`तिरेको`, `आंशिक तिरेको`, `नतिरेको`, `म्याद नाघेको`, `तिर्नुपर्ने`, `छुटसहित तिरेको`); money `रु. 10,550` / `Rs 10,550`, Western digits, lakh grouping.
- [ ] Receipt PDF in both languages: all labels from the catalogue, default `ne`; amounts and shaping unchanged.
- [ ] Error messages: wrong password, over-payment refusal, 422 field error, rate limit with seconds — correct language, shown from `code` + `params`.

**Functional (phone)**
- [ ] Pair screen, login, home, diagnostics in both languages with the one-tap switch; choice remembered after closing the app; no re-pairing or logout needed to switch; error messages in the chosen language; APK still pairs and logs in.

**Negative**
- [ ] `PUT /settings {"language": "fr"}` → 400 `INVALID_SETTING_VALUE`.
- [ ] Unknown key request path (a label key missing from the catalogue) shows the key text and logs `MISSING_TRANSLATION` (test, not in normal UI).
- [ ] An API error with `Accept-Language: xx` falls back to the setting or `"ne"`, never a blank message.

**Regression**
- [ ] Payments, dues, readings, discounts, receipts, properties, tenants, agreements, devices, pairing still work in both languages.
- [ ] `python scripts/check_env.py` ALL GOOD; `python scripts/backup_dev.py` works; take a backup after this phase.
- [ ] `git status` clean; Phase 12 commit present; no build output, `.env` or data committed.

---

## I. Completion gate

- [ ] Section H ticked with evidence (automated summary, coverage test result, manual sweep lines for desktop and phone in both languages).
- [ ] Handover has all 10 sections plus: the confirmed glossary words; phone initial-language source; tests adjusted from `message` to `code`/`Accept-Language`; allow-list keys; anything not translated (must be none).
- [ ] Agent 1 verifies: one catalogue in rentcore/messages.py (stdlib only); placeholder parity; no missing translations; every error code keyed; language setting default/validation; Accept-Language rule; receipt labels from the catalogue (default ne); desktop and phone switches re-render without restart and persist; no stray literals in views (spot check).
- [ ] GLOSSARY.md updated first if a word changed; no Agent 1 document edited by Agent 2.
- [ ] Local commit exists; Agent 1 verdict DONE; PHASE_PROGRESS updated; Q-01 closed in DECISIONS.md.
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. Why does the app look up texts by a key like `error.INVALID_CREDENTIALS` instead of using the English sentence as the key?
2. A Nepali value is missing for one key. What does `translate()` return, and how do you notice the problem?
3. How does the server choose the language of an error `message`, and what stays the same in the error body whatever the language?
4. Describe what happens on the desktop when you tap "English": list the steps from the tap to the rebuilt screen, and say where the choice is stored.
5. Where does the phone keep its language, and why does switching not need pairing or login again?
6. Two things to check when a Nepali label looks broken on screen or in the receipt PDF — what are they (layout and font)?
7. Which two automated tests catch most translation mistakes, and what does each one check?

Self-check answers:
1. Keys are stable and language-independent: the code that raises or shows a message never changes when wording changes, and both languages hang off the same key. Using the English sentence would break every call site when English is edited or a second language is added.
2. It returns the English value and logs `MISSING_TRANSLATION <key> <lang>`; the catalogue test fails on `missing_translations() != []`, so the problem is caught before release. If both languages are missing, it returns the key itself (visible as a raw key on screen and in tests).
3. From the `Accept-Language` header (ne/en), else the saved `language` setting, else `"ne"`; `code` and `params` stay exactly the same — only `message` is translated (and apps can ignore it and render from the catalogue).
4. The header control sets `state.language`; `labels.set_language` and `api_client.set_language` follow; `PUT /settings {"language": "en"}` saves it on the server (best effort); `show(current_view)` rebuilds the current view in the new language — no restart. On the next login the value comes back from the login settings summary. The phone keeps its own copy in the local `meta` table.
5. In the phone's local `meta` table (`language`), defaulting to `"ne"` or the server setting until the user chooses. Language is only display state; tokens and pairing are untouched, so the screen rebuilds without re-pairing or logging in.
6. Layout: longer Nepali words can be clipped by fixed widths or missing wrapping. Font: Devanagari needs a font with the right glyphs — bundled Noto Sans Devanagari (embedded in the PDF) and the font proven on the phone in Phase 7; missing shaping in a PDF moves the vowel signs and breaks conjuncts.
7. The catalogue test (every key has both languages, placeholders match, fallback works) and the coverage test (every literal key used in the app code exists, and every API error code has an `error.<CODE>` entry). Together they catch missing keys and typos before a human opens a screen.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** test summary and new-test count; coverage result; confirmed glossary words (Q-01 answer); manual sweep lines for desktop and phone in both languages; list of any existing tests adjusted; allow-list keys; anything still untranslated; receipt PDF visual check in both languages.

**Files to preserve and pass forward:** `packages/rentcore/rentcore/messages.py` + `test_messages.py`; `backend/app/i18n.py`; the error handler change; `backend/app/pdf/receipt.py` label changes; desktop `labels.py` wrapper, header language control and Settings language dropdown; phone `labels.py` wrapper and switch; `docs/API_DOCUMENTATION.md`, `docs/DEVELOPMENT_SETUP.md`; dev data.

**What Phase 13 needs from you:** month names and weekday names in both languages already in `bs_calendar` (data); the catalogue keys for dates and overdue wording (`common.*`, `dues.overdue_days`, `status.*`); the language switch pattern to reuse for the calendar switch (same re-render mechanism); the desktop shared date field component from Phase 9 to be replaced; the `GET /calendar/today` endpoint; both-language formatting in the receipt PDF. Phase 13 verifies the calendar against official data (spike S5), adds the BS day picker and the AD switch, and shows both calendars on papers.
