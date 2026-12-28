# Phase 2 — Functions, Modules, Classes and Errors

Requirements groundwork: GEN-04 (shared core package), DB-02 (decimal money). Still lesson code; the real `rentcore` package is created in Phase 3.
Estimated time: 5–7 hours of reading, typing and exercises.

---

## A. Phase overview

**What is built:** `lessons/phase2/` — the Phase 1 bill script rewritten properly:
- `functions.py` — small reusable functions: format money, compute electricity, build a bill total.
- `errors.py` — raising and catching errors with clear messages; a small custom error class.
- `classes.py` — records as classes: `TenantBill` holds one tenant's month; methods do its maths.
- `bill_v2.py` — the full example: Phase 1's output, now built from a class, functions and one error case.
- `practice.py`, `answers.py`, `README.md` — exercises (with answers) and how to run.

**Why this phase is necessary:** the app has the same calculation in several places (ledger screen, receipt, report, sync check). Written once as a function or method, it cannot disagree with itself. Error handling is how a rule like "new reading cannot be lower than the old one" stops bad data with a readable message. Classes are how one agreement, one bill, one tenant travel through the code as a single record.

**After this phase you can:** write functions with parameters and return values; split code across modules and import it; define a class (record) with methods; raise and catch errors with useful messages; and explain what a "pure function" is.

---

## B. Learning objectives

### 1. Functions: `def`, parameters, return

- **Meaning:** a named piece of code that takes inputs (parameters) and gives back a result (`return`). A function without `return` gives back `None`. Parameters can have defaults: `rate: Decimal = Decimal("15")`; callers can use keyword form: `electricity_amount(previous=1200, new=1250)`.
- **Where used:** every rule in the app becomes a small function: money formatting, electricity amount, balance, status, allocation check.
- **Compare:** JavaScript `function f(a, b) {}` or `const f = (a, b) => ...`; PHP `function f($a, $b) {}`. Python: `def f(a, b):` with the body indented. Default parameters work like JS defaults and PHP defaults. Keyword arguments are like named arguments in JS objects.
- **Complete example (`functions.py`, part 1):**

```python
from decimal import Decimal

RATE = Decimal("15")


def electricity_amount(previous: int, new: int, rate: Decimal = RATE) -> Decimal:
    """Return (new - previous) * rate. Raise ValueError if the reading went down."""
    units = new - previous
    if units < 0:
        raise ValueError("New reading cannot be lower than the previous reading")
    return Decimal(units) * rate


def format_money(amount: Decimal) -> str:
    if amount == amount.to_integral_value():
        return f"Rs {int(amount):,}"
    return f"Rs {amount:,.2f}"


print(electricity_amount(1200, 1250))                      # 750
print(electricity_amount(previous=1200, new=1250, rate=Decimal("16")))  # 800
print(format_money(Decimal("10550")))                      # Rs 10,550
print(format_money(Decimal("10550.5")))                    # Rs 10,550.50
```

### 2. Pure functions and why they matter

- **Meaning:** a pure function gives the same result for the same inputs and changes nothing outside itself. `electricity_amount(1200, 1250)` is pure. Printing is not pure (it changes the screen).
- **Where used:** `rentcore` keeps its rules pure, so the API, the desktop app, the phone app and the tests all call the same function and get the same answer.
- **Compare:** same idea in JS/PHP; no special syntax. Just a habit: calculate in a function, display outside it.

### 3. Scope: where names live

- **Meaning:** a name created inside a function exists only while that function runs (local). Names at the top of a file are module-level. A function can read an outside name but should take changing values as parameters.
- **Where used:** avoiding hidden global state such as a global "current rate".
- **Compare:** `let` inside a JS function / `$var` inside a PHP function. Same rule.

### 4. Modules and imports

- **Meaning:** any `.py` file is a module. `import money` (same folder) or `from money import format_money` brings names in. A folder of modules with `__init__.py` is a package. `if __name__ == "__main__":` runs code only when the file is run directly.
- **Where used:** `rentcore/money.py`, `rentcore/rules.py`, `backend/app/services/...` — one concern per module.
- **Compare:** JavaScript `import { formatMoney } from "./money.js"` / Node `require`; PHP `require`/`use` with namespaces. Python needs no `export`: anything without a leading underscore can be imported.
- **Complete example** (two files in the same folder):

```python
# helpers.py
def format_money(amount: int) -> str:
    return f"Rs {amount:,}"
```

```python
# use_helpers.py
from helpers import format_money

if __name__ == "__main__":
    print(format_money(10550))     # Rs 10,550
```

### 5. Classes, objects, attributes, methods (`@dataclass`)

- **Meaning:** a class is a blueprint for a record; an object is one filled-in copy. Attributes hold data (`name`, `rent`); methods are functions that work on that object (`bill.total()`). `@dataclass` writes the setup code (`__init__`, printing, equality) for you from the attribute list.
- **Where used:** SQLAlchemy models in Phase 4 are classes; request/response shapes in Phase 5; but the app's own rules mostly use plain functions and a few dataclasses.
- **Compare:** TypeScript `class TenantBill { constructor(public name: string) {} }` with typed fields; Python dataclass is the same with less typing: `@dataclass class TenantBill: name: str`.
- **Complete example (`classes.py`, part 1):**

```python
from dataclasses import dataclass
from decimal import Decimal


@dataclass
class TenantBill:
    name: str
    unit: str
    rent: Decimal
    water: Decimal = Decimal("0")
    waste: Decimal = Decimal("0")

    def total(self) -> Decimal:
        return self.rent + self.water + self.waste


sita = TenantBill("Sita", "Flat 2B", Decimal("9000"), Decimal("500"), Decimal("300"))
print(sita.name)        # Sita
print(sita.total())     # 9800
print(sita)             # TenantBill(name='Sita', unit='Flat 2B', rent=Decimal('9000'), ...)
```

### 6. Errors: raising, catching, custom error classes

- **Meaning:** when something is wrong, `raise ValueError("message")` stops normal flow and sends the error to the caller. The caller can catch it with `try: ... except ValueError as error: ...` and show a message instead of crashing. A custom class `class ReadingTooLowError(ValueError): ...` names the failure so callers can catch exactly that one.
- **Where used:** every business rule raises a named error with a stable code; the API turns it into a JSON error, the screens show it in Nepali or English.
- **Compare:** JavaScript `throw new Error("...")` and `try { } catch (e) { }`; PHP `throw new Exception(...)` and `try/catch`. Python adds `raise ... from ...` for chained causes (not needed yet).
- **Complete example (`errors.py`, part 1):**

```python
class ReadingTooLowError(ValueError):
    """New meter reading is lower than the previous reading."""


def electricity_units(previous: int, new: int) -> int:
    units = new - previous
    if units < 0:
        raise ReadingTooLowError(f"new {new} is lower than previous {previous}")
    return units


def safe_units(previous: int, new: int) -> int | None:
    try:
        return electricity_units(previous, new)
    except ReadingTooLowError as error:
        print("Cannot use this reading:", error)
        return None


print(safe_units(1200, 1250))    # 50
print(safe_units(1200, 1190))    # Cannot use this reading: new 1190 is lower than previous 1200
                                 # None
```

### 7. Type hints

- **Meaning:** `def f(amount: Decimal) -> str:` documents what goes in and what comes out. Python does not enforce them at runtime, but editors and tests read them, and people do.
- **Compare:** TypeScript types that are optional and not checked when the program runs. Same syntax feel.
- **Where used:** all new functions in `rentcore` and the backend.

---

## C. Prerequisites

- Phase 1 is **Done**.
- You can explain: lists vs dictionaries, `if/elif/else`, loops, `Decimal("...")` from text.
- The Phase 1 lessons still run (`python lessons/phase1/bill_calculator.py`).

---

## D. Environment preparation

Nothing to install.

| Step | Folder | Command |
|---|---|---|
| 1 | any | Open VS Code → folder `<repo>` → terminal (Ctrl+`) |
| 2 | `<repo>` | `.\.venv\Scripts\Activate.ps1` if the prompt lacks `(.venv)` |
| 3 | `<repo>` | `python scripts/check_env.py` → ALL GOOD |
| 4 | `<repo>` | `mkdir lessons\phase2` |

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 2 — Functions, modules, classes, errors)
Create lessons/phase2/ with short runnable scripts that teach functions, modules, dataclasses and exceptions, ending with the bill calculator rebuilt from these parts. These are lessons: no database, no API, no UI, no third-party packages, and no files outside lessons/phase2/ except two documentation files named below.

Requirements groundwork: GEN-04, DB-02.

## 2. Read these first (do not edit them)
- docs/phases/PHASE_02_FUNCTIONS_CLASSES.md sections B and F (lesson content; files must match this content)
- docs/REQUIREMENTS.md business rules 11–13 (realistic bill numbers)

Assumed state: Phases 0 and 1 are Done. lessons/phase1/ exists. .venv activates; Python 3.13 runs.

## 3. Allowed dependencies (exact list, no others)
None to add. Standard library only (decimal, dataclasses).

## 4. Files to create or modify
Create under lessons/phase2/:
- functions.py — examples from section B points 1 and 4: electricity_amount (previous, new, rate default Decimal("15"); raises ValueError when units < 0), format_money, keyword-argument call, a two-module import example provided as helpers.py + use_helpers.py (separate files), and a short "scope" example showing a local variable.
- helpers.py, use_helpers.py — the two-file import example from section B point 4, runnable as `python lessons/phase2/use_helpers.py` from the repository root (the import must work from that working directory; keep both files in lessons/phase2/ and do not rely on changing sys.path — if a plain same-folder import does not work when run as a script path, explain in README.md how to run it correctly and make it work).
- errors.py — the custom ReadingTooLowError(ValueError), electricity_units, safe_units example from section B point 6, runnable.
- classes.py — the TenantBill dataclass example from section B point 5 with total(), water and waste defaults, printing an instance.
- bill_v2.py — the reference script in section F of the phase file. Reproduce its behaviour exactly: same tenants, same numbers, same output lines (Sita total Rs 10,550; Hari electricity 0 with "reading pending", total Rs 12,300). Must use the TenantBill dataclass, a ReadingTooLowError exception raised in a method, a function for printing, and if __name__ == "__main__".
- practice.py — five exercises with TODO comments and a runnable skeleton:
  1. Write a function format_money(amount: Decimal) -> str that prints whole rupees without decimals and others with two decimals.
  2. Write a function month_balance(billed, discounts, paid) -> Decimal returning billed - discounts - paid, all Decimal.
  3. Write a function check_allocation(amount, balance) that raises ValueError("amount must be positive") for amount <= 0 and ValueError("amount exceeds balance") for amount > balance, and returns None otherwise.
  4. Define a dataclass Payment with fields amount: Decimal, note: str = "" and a method is_blank_note() -> bool.
  5. Wrap exercise 3 in a try/except and print the error message instead of crashing for input (Decimal("6000"), Decimal("5000")).
- answers.py — worked answers for the five exercises, sections separated by comment lines, runnable.
- README.md — what each file is, how to run each file from the repository root, the five exercises.

Modify: docs/CHANGELOG.md (one line) and docs/TROUBLESHOOTING.md (rows for any error met and fixed). Do not edit any other document, especially not files owned by Agent 1 (REQUIREMENTS, ARCHITECTURE, DECISIONS, GLOSSARY, PHASE_PROGRESS, HANDOVER_PROTOCOL, IMPLEMENTATION_PLAYBOOK, PHONE_MOCKUPS, other phase files) and do not change anything in lessons/phase1/, scripts/, docs/ except the two named files.

## 5. Rules that must be visible in the lessons
- Money uses Decimal("...") from text; never Decimal(float).
- Electricity rate Decimal("15") per unit; units = new - previous; a lower new reading raises the named error; print_bill catches it and prints an ERROR line, then continues with the next bill.
- No third-party imports, no database, no files other than those listed. Each file has a module docstring with a "Run:" line. Keep each lesson file (except bill_v2.py) under 60 lines; bill_v2.py under 90 lines.
- Use type hints on function signatures and dataclass fields.
- English, ASCII-safe print output.
- requests: none.

## 6. Out of scope — do not build
Application or database code, FastAPI, Flet, tests, packages, the real rentcore package (Phase 3), Nepali text, logging, any file outside lessons/phase2/ plus the two documentation files above, any change to Agent 1 documents.

## 7. Tests and checks performed by you before reporting
- From the repository root with .venv active, run and paste full outputs: `python lessons/phase2/functions.py`, `helpers.py` (if it has a main guard; otherwise say so), `use_helpers.py`, `errors.py`, `classes.py`, `bill_v2.py`, `answers.py`.
- Run `python lessons/phase2/practice.py` and confirm it does not crash.
- Confirm bill_v2.py output: Sita — electricity 750, total Rs 10,550; Hari — electricity 0 (reading pending), total Rs 12,300.
- Negative check: in bill_v2.py temporarily set Sita's new_reading to 1190 (or run a one-off Python line that constructs TenantBill with new_reading=1190 and calls print_bill), confirm the ERROR line appears and Hari still prints; restore the file and confirm with git diff that nothing changed.
- Check imports: `git grep -n "^import\|^from" lessons/phase2` shows only standard library modules plus helpers.
- `git add lessons/phase2 docs/CHANGELOG.md docs/TROUBLESHOOTING.md` (only changed files), commit with message "Phase 2: functions, classes and errors lessons", then `git log --oneline -3`.

No automated tests in this phase (QA-01 starts in Phase 3).

## 8. Acceptance criteria (Agent 1 will check each)
- lessons/phase2/ contains exactly the files listed in §4 (functions.py, helpers.py, use_helpers.py, errors.py, classes.py, bill_v2.py, practice.py, answers.py, README.md) and each matches its description.
- bill_v2.py prints the required numbers and handles the lower-reading error without crashing; it uses a dataclass, a method, a custom exception, a catch, and a main guard.
- No third-party import. Type hints present. Size limits respected.
- Outputs in the handover match the required numbers; the negative check was done and the file restored.
- Only lessons/phase2/, docs/CHANGELOG.md and (if needed) docs/TROUBLESHOOTING.md changed.
- Local commit exists with the stated message; working tree clean.

## 9. Commands you may run
From the repository root with .venv active: `python lessons/phase2/<file>.py`, `git status`, `git diff`, `git add`, `git commit`, `git log`, `git grep`. Do not install packages, start servers, or connect to MySQL. Do not run `git push` or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections, "none" where it applies), with exact outputs pasted. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md, stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### `lessons/phase2/bill_v2.py` (reference version)

```python
"""Bill version 2: Phase 1's bill built from a class, functions and one error case.

Run from the repository root:  python lessons/phase2/bill_v2.py
"""

from dataclasses import dataclass
from decimal import Decimal

RATE_PER_UNIT = Decimal("15")


class ReadingTooLowError(ValueError):
    """Raised when the new meter reading is lower than the previous one."""


@dataclass
class TenantBill:
    name: str
    unit: str
    rent: Decimal
    water: Decimal
    waste: Decimal
    last_reading: int
    new_reading: int | None = None

    def electricity(self) -> Decimal:
        if self.new_reading is None:
            return Decimal("0")
        units = self.new_reading - self.last_reading
        if units < 0:
            raise ReadingTooLowError(
                f"{self.name}: new reading {self.new_reading} is lower than {self.last_reading}"
            )
        return Decimal(units) * RATE_PER_UNIT

    def total(self) -> Decimal:
        return self.rent + self.electricity() + self.water + self.waste

    def reading_note(self) -> str:
        if self.new_reading is None:
            return "reading pending"
        return f"{self.new_reading - self.last_reading} units x {RATE_PER_UNIT}"


def format_money(amount: Decimal) -> str:
    """Format an amount with thousands commas: 10550 -> 'Rs 10,550'."""
    if amount == amount.to_integral_value():
        return f"Rs {int(amount):,}"
    return f"Rs {amount:,.2f}"


def print_bill(bill: TenantBill) -> None:
    try:
        electricity = bill.electricity()
    except ReadingTooLowError as error:
        print(f"ERROR: {error}")
        return
    print(f"{bill.name} - {bill.unit}")
    print(f"  rent        {format_money(bill.rent):>12}")
    print(f"  electricity {format_money(electricity):>12}  ({bill.reading_note()})")
    print(f"  water       {format_money(bill.water):>12}")
    print(f"  waste       {format_money(bill.waste):>12}")
    print(f"  total       {format_money(bill.total()):>12}")
    print()


def main() -> None:
    bills = [
        TenantBill("Sita", "Flat 2B", Decimal("9000"), Decimal("500"), Decimal("300"), 1200, 1250),
        TenantBill("Hari", "Shop 1", Decimal("12000"), Decimal("0"), Decimal("300"), 400),
    ]
    for bill in bills:
        print_bill(bill)


if __name__ == "__main__":
    main()
```

**Expected output**

```
Sita - Flat 2B
  rent              Rs 9,000
  electricity         Rs 750  (50 units x 15)
  water               Rs 500
  waste               Rs 300
  total            Rs 10,550

Hari - Shop 1
  rent             Rs 12,000
  electricity           Rs 0  (reading pending)
  water                 Rs 0
  waste               Rs 300
  total            Rs 12,300
```

**What to notice**

| Piece | Meaning | Compare |
|---|---|---|
| `@dataclass` + fields with types | Generates `__init__` and `__repr__`; `new_reading: int \| None = None` is optional | TypeScript class with a constructor that assigns fields |
| `def electricity(self) -> Decimal:` | A method: `self` is the object it was called on | JS `this` |
| `raise ReadingTooLowError(...)` | Stops the method and hands the error to the caller | `throw new Error(...)` |
| `except ReadingTooLowError as error:` | Catches only this error type; other errors still crash loudly (good) | `catch (e)` with an `instanceof` check |
| `bill.total()` calls `self.electricity()` | A method may call another method; rule code lives in one place | — |
| `if __name__ == "__main__": main()` | Only run when executed directly | `if (require.main === module)` |

**Data flow:** `main()` builds two `TenantBill` objects → `print_bill` asks the object for its electricity → the object either returns a Decimal, returns 0 (pending), or raises → `print_bill` catches the raise, prints ERROR, and returns → the details are printed with `format_money` → loop ends.

**Safe to change:** the tenants' numbers, the rate, the printed labels.
**Do not change without understanding:** `RATE_PER_UNIT` as a module constant (a calculation must not read a global that changes), the catch that returns early (without it the bill would print with missing electricity), and `new_reading` staying optional (`None`).

---

## G. Execution instructions

Folder `<repo>`, terminal with `(.venv)`.

| File | Command | Success looks like |
|---|---|---|
| functions | `python lessons/phase2/functions.py` | prints 750, 800, Rs 10,550, Rs 10,550.50 (and scope/import demos) |
| import example | `python lessons/phase2/use_helpers.py` | Rs 10,550 |
| errors | `python lessons/phase2/errors.py` | prints 50, then the "Cannot use this reading..." line, then None |
| classes | `python lessons/phase2/classes.py` | Sita, 9800, and the dataclass repr |
| bill v2 | `python lessons/phase2/bill_v2.py` | output exactly as in section F |
| practice / answers | `python lessons/phase2/practice.py` / `answers.py` | practice runs; answers prints five results |

**Common errors and fixes**

| Error (last line) | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'helpers'` | Ran from a different folder or started Python (e.g. `python -i`, or VS Code "Run") without the script's folder on the path | Run from `<repo>` with the script path: `python lessons/phase2/use_helpers.py`. If it persists, read the note in `lessons/phase2/README.md`; the working-directory rule is: run scripts from `<repo>` |
| `TypeError: TenantBill.__init__() missing 3 required positional arguments` | Fewer arguments than required fields | Fields after the first three (`water`, `waste`, ...) have no default in `bill_v2.py`; pass all of them |
| `AttributeError: 'TenantBill' object has no attribute 'totl'` | Typo in a method name | Names must match exactly |
| `NameError: name 'ReadingTooLowError' is not defined` | Class defined below the place it is used, or in another file | Define before use; import if in another file |
| `ReadingTooLowError: Sita: new reading 1190 is lower than 1200` shown as a full red traceback | The error was raised and nobody caught it (e.g. you called `bill.electricity()` directly) | Notice the last line names the error; catch it with `try/except` where it should be handled, not everywhere |
| `IndentationError` | Body not indented 4 spaces under `def`/`class`/`try` | Fix indentation; methods are indented one level inside the class, their bodies two levels |

Reading a traceback (practice now): last line = error name and message; the line above starting `File "...", line N` is where it happened; inside a class, `in electricity` is the method name.

---

## H. Testing and verification checklist

**Functional**
- [ ] `functions.py` prints 750 (default rate) and 800 (rate passed as keyword).
- [ ] `errors.py` prints `50`, then `Cannot use this reading: new 1190 is lower than previous 1200`, then `None`.
- [ ] `classes.py` prints the totals and the dataclass repr.
- [ ] `bill_v2.py` prints Sita total `Rs 10,550` and Hari `Rs 12,300` with `(reading pending)`.
- [ ] `answers.py` prints all five exercise answers.
- [ ] You completed at least exercises 1 and 3 in `practice.py` yourself.

**Negative**
- [ ] In a scratch copy or by editing then restoring, set Sita's `new_reading` to `1190`: output shows one `ERROR: Sita: ...` line and Hari's full bill. File is restored (`git diff` empty).
- [ ] In a Python prompt (`python -i` or a scratch file), call `format_money(Decimal("12500.555"))` and write down whether it prints `Rs 12,500.56` or `Rs 12,500.55`. The lesson relies on Python's default formatting, which rounds some values differently; the project rule (ROUND_HALF_UP) is set in Phase 3's `rentcore.money`. Phase 3 also changes the grouping from thousands (`Rs 1,250,000`) to Nepali lakh grouping (`Rs 12,50,000`); the lesson keeps the simple `{amount:,}` form on purpose. Mention the result in your report.
- [ ] `git grep -n "passlib\|bcrypt\|requests" lessons/phase2` returns nothing (no third-party use).

**Regression**
- [ ] `python lessons/phase1/bill_calculator.py` still runs and gives the same numbers.
- [ ] `python scripts/check_env.py` still prints ALL GOOD.
- [ ] `git status` clean; Phase 2 commit present in `git log --oneline`.

---

## I. Completion gate

- [ ] Section H ticks with real outputs pasted in the handover.
- [ ] Handover has all 10 sections filled.
- [ ] All nine files exist; outputs match section F/G; the negative check was done and the file restored.
- [ ] No third-party imports; type hints present; file sizes within limits.
- [ ] Only `lessons/phase2/`, `docs/CHANGELOG.md`, and if needed `docs/TROUBLESHOOTING.md` changed.
- [ ] Local commit exists; Agent 1 verdict DONE; PHASE_PROGRESS updated by Agent 1.
- [ ] You can answer the knowledge checkpoint.

**Knowledge checkpoint**

1. What is the difference between a parameter with a default value and a required parameter?
2. What does a function return if it has no `return` statement?
3. What is `self` inside a method, and what does the caller write?
4. Why is catching `ReadingTooLowError` in `print_bill` better than catching every error there?
5. What does `if __name__ == "__main__":` do when `bill_v2.py` is imported by another file?
6. What is a pure function, and why does the project want its rules to be pure?

Self-check answers:
1. A default parameter may be left out by the caller (the default is used); a required one must be given. In a dataclass the same is true for fields with a default value.
2. `None`.
3. `self` is the object the method was called on; the caller writes `bill.total()` and does not type `self`.
4. Catching only the expected error lets real bugs crash loudly and show their message; a broad catch would hide them as "errors" in the bill.
5. When imported, `__name__` is the module name (not `"__main__"`), so `main()` does not run; the importing file decides what to call.
6. A pure function depends only on its parameters and changes nothing outside; pure rules give one answer in the server, apps and tests, which keeps the ledger consistent.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** `bill_v2.py` output, the rounding result for `format_money(Decimal("12500.555"))`, and any checkpoint answer you could not give.

**Files to preserve:** all of `lessons/phase1/` and `lessons/phase2/`, docs, `.venv`.

**What Phase 3 needs from you:** comfortable reading a function, a dataclass and a `try/except`; the repository has the Phase 2 commit. In Phase 3 this same code moves into the real shared package `rentcore`, under Git and automated tests.
