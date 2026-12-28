# Phase 1 — Python Fundamentals

Requirements groundwork: DB-02 (money as decimals), LANG-02 (message dictionaries). No app requirement is delivered; the app's rules are rehearsed in small scripts.
Estimated time: 4–6 hours of reading, typing and exercises.

---

## A. Phase overview

**What is built:** a small folder of learning scripts, `lessons/phase1/`, that you type, run and change yourself:
- `hello.py` — your first run.
- `money_basics.py` — numbers, decimals and text.
- `bill_calculator.py` — a script that prints a month's bill for two tenants, with rent, electricity, water and waste, using the real rules (rate 15, reading pending) in simple form.
- `practice.py` — exercises to fill in; `answers.py` — the worked answers.

**Why this phase is necessary:** every later phase uses these building blocks: values stored in dictionaries (like a tenant record), loops over a list of records, conditions (paid / partly paid / pending), and exact decimal money. Doing them now with tiny scripts means the real code in Phase 9 is not the first time you see them.

**After this phase you can:** write and run a Python script, store records in lists and dictionaries, make decisions with `if`, repeat work with `for`, format money and text correctly, and explain why money is not stored as a "float".

---

## B. Learning objectives

Each idea has a plain meaning, a place it is used in the app, a complete example, and a JavaScript/PHP comparison.

### 1. Variables, types, and printing

- **Meaning:** a variable is a name for a value. Common types: `int` (whole number), `float` (decimal number), `str` (text), `bool` (`True`/`False`), `None` (nothing yet).
- **Where used:** everywhere; e.g. a unit's `floor` is `None` when not known.
- **Compare:** JavaScript `let`/`const` without types; PHP `$name`. Python needs no keyword, just `name = "Sita"`.
- **Complete example:**

```python
name = "Sita"          # str
rooms = 2              # int
rent = 9000.50         # float  (avoid for money — see next point)
is_paid = False        # bool
floor = None           # None

print(name, rooms)
print(type(rooms))     # <class 'int'>
```

### 2. Money: `Decimal`, never float

- **Meaning:** a float cannot store many decimal fractions exactly, so `0.1 + 0.2` is not `0.3`. Money needs exact math, so we use `Decimal` with text input: `Decimal("9000.50")`.
- **Where used:** every amount in the app: rent, water, electricity, payments, balances.
- **Compare:** JavaScript uses integers in paisa or a library (e.g. decimal.js); PHP has no built-in decimal type (uses strings or bcmath). Python's `decimal` is built in.
- **Complete example (`money_basics.py`, part 1):**

```python
from decimal import Decimal

print("float:  ", 0.1 + 0.2)                  # 0.30000000000000004
print("Decimal:", Decimal("0.1") + Decimal("0.2"))  # 0.3

rent = Decimal("9000")
electricity = Decimal("50") * Decimal("15")
total = rent + electricity
paid = Decimal("10000")
balance = total - paid

print(f"Total: Rs {total:,}")      # Total: Rs 9,750
print(f"Balance: Rs {balance:,}")  # Balance: Rs 250
```

Rule to remember: never write `Decimal(0.1)` (that turns the float error into the decimal). Always pass text: `Decimal("0.1")`.

### 3. Strings and f-strings

- **Meaning:** text in quotes. An f-string `f"Balance: {balance}"` puts values inside text. Format options: `{amount:,}` adds thousands commas; `{value:>10}` aligns right in 10 characters.
- **Where used:** bills, receipts, messages shown to the user.
- **Compare:** f-strings are like JavaScript template literals (`` `Balance: ${balance}` ``) and PHP `"Balance: {$balance}"`.
- **Complete example:**

```python
name = "Sita"
unit = "Flat 2B"
amount = 12500
print(f"{name} - {unit}: Rs {amount:,}")          # Sita - Flat 2B: Rs 12,500
print(f"[{name:>10}]")                            # [      Sita]
print("Mangsir " + str(2082))                     # text + text only
print(len(name), name[0], name.split())           # 4 S ['Sita']
```

### 4. Lists

- **Meaning:** an ordered group of values in square brackets. `items[0]` is the first, `items[-1]` the last, `len(items)` the count. `for item in items:` visits each one.
- **Where used:** a list of tenants, a list of months, a list of payments.
- **Compare:** JavaScript arrays, PHP indexed arrays. Same square-bracket reading.
- **Complete example:**

```python
tenants = ["Sita", "Hari", "Gita"]
print(len(tenants))      # 3
print(tenants[0])        # Sita
print(tenants[-1])       # Gita
for name in tenants:
    print("Tenant:", name)
tenants.append("Ram")    # add at the end
```

### 5. Dictionaries

- **Meaning:** named values in curly brackets: `{"rent": 9000, "water": 500}`. Read with `record["rent"]`. Missing key raises `KeyError`; `.get("floor")` returns `None` instead.
- **Where used:** one tenant or one agreement record: name, rent, water, waste, last reading.
- **Compare:** JavaScript objects / PHP associative arrays. Python uses `["key"]` with quotes, never `record.rent`.
- **Complete example:**

```python
sita = {"name": "Sita", "rent": 9000, "water": 500, "floor": None}
print(sita["name"])            # Sita
print(sita.get("floor"))       # None
sita["waste"] = 300            # add a key
for key, value in sita.items():
    print(key, "=", value)
```

### 6. Conditions: `if`, `elif`, `else`

- **Meaning:** run code only when something is true. Comparisons: `==`, `!=`, `<`, `<=`, `>`, `>=`. Join with `and`, `or`, `not`.
- **Where used:** deciding a month's status: paid, partly paid, unpaid, overdue, reading pending.
- **Compare:** JavaScript `===`, `&&`, `||`, `!`; PHP `===`, `&&`, `||`, `!`. Python's `elif` is JavaScript's `else if`. Equality is always `==` (Python has no `===`).
- **Complete example:**

```python
bill = 10550
paid = 10000
balance = bill - paid
reading_pending = False

if reading_pending:
    status = "reading pending"
elif balance == 0:
    status = "paid"
elif balance < bill:
    status = "partly paid"
else:
    status = "unpaid"

print(status)      # partly paid
```

### 7. Loops: `for` and `while`

- **Meaning:** `for` repeats once for each item. `while` repeats while a condition is true. `break` leaves the loop early; `continue` skips to the next item. Block bodies are marked by **indentation** (4 spaces), not braces.
- **Where used:** building every active tenant's bill for a month; walking months from the start month to today.
- **Compare:** JavaScript `for...of` and `while`; PHP `foreach`. The big difference: Python uses indentation instead of `{ }`, so wrong indentation is a real error (`IndentationError`).
- **Complete example:**

```python
months = ["Kartik", "Mangsir", "Poush"]
for index, month in enumerate(months, start=1):
    print(index, month)

count = 3
while count > 0:
    print("count", count)
    count = count - 1        # without this line the loop never ends
```

### 8. Reading typed input and turning text into numbers

- **Meaning:** `input("prompt")` always returns text. To calculate, convert: `int(text)` or `Decimal(text)`. Bad text raises `ValueError` (the first error type you will meet; handling errors properly is Phase 2).
- **Where used:** on a phone form or desktop box, the typed reading arrives as text and must become a number.
- **Compare:** JavaScript `prompt()` returns text too; PHP `readline()` returns a string. Same idea everywhere.
- **Complete example (run it once, type 1250 when asked):**

```python
text = input("New reading: ")          # e.g. 1250
new_reading = int(text)
previous = 1200
print("Units:", new_reading - previous)   # Units: 50
```

---

## C. Prerequisites

- Phase 0 is **Done** (`.venv` exists and activates, `python scripts/check_env.py` prints ALL GOOD, first commit exists).
- You have read Phase 0's walkthrough of `scripts/check_env.py`.
- You can open the VS Code terminal in `<repo>` with `(.venv)` in the prompt.

---

## D. Environment preparation

Nothing to install. Create the practice folder yourself, then run the check so you start every phase the same way.

| Step | Folder | Command |
|---|---|---|
| 1 | any | Open VS Code → folder `<repo>` → terminal (Ctrl+`) |
| 2 | `<repo>` | `.\.venv\Scripts\Activate.ps1` (only if the prompt does not already show `(.venv)`) |
| 3 | `<repo>` | `python scripts/check_env.py` → must print ALL GOOD |
| 4 | `<repo>` | `mkdir lessons\phase1` (Agent 2 will fill it; an existing folder is fine) |

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 1 — Python fundamentals)
Create a small learning folder lessons/phase1/ with short, complete, runnable Python scripts that teach the basics and rehearse the app's money and bill ideas. These are lessons, not application code: no database, no API, no UI, no functions or classes beyond what is listed (functions and classes are Phase 2).

Requirements groundwork: DB-02 (money as Decimal), LANG-02 (text dictionaries). QA-01 does not start yet.

## 2. Read these first (do not edit them)
- docs/REQUIREMENTS.md: business rules 1–2 and rules 11–13 (for realistic bill numbers)
- docs/IMPLEMENTATION_PLAYBOOK.md section 8 (how phases work)
- docs/phases/PHASE_01_PYTHON_FUNDAMENTALS.md sections B and F (lesson content; the files must match this content)

Assumed state: Phase 0 is Done. Repository has .venv, docs/, scripts/check_env.py, README.md, .gitignore, the docs files listed in Phase 0. Python 3.13 runs from .venv.

## 3. Allowed dependencies (exact list, no others)
None to add. Standard library only (decimal is standard library). Do not use third-party packages.

## 4. Files to create or modify
Create under lessons/phase1/:
- hello.py — prints two lines greeting from RentApp and naming the Python version.
- money_basics.py — the money and Decimal examples from section B (points 2 and 3): float error vs Decimal, total/balance in rupees, the f-string formatting cases.
- bill_calculator.py — the script shown in section F of the phase file. Reproduce its behaviour exactly (same tenants, same numbers, same output lines): printed bill per tenant with rent, electricity, water, waste, total, and the "reading pending" case, and an error line when units would be negative. No functions; top-to-bottom steps as in the lesson.
- practice.py — five exercises with the word TODO in comments and a runnable skeleton; the learner fills them in. Exercises:
  1. Store three tenants (name, unit, rent) in a list of dictionaries and print each as "Name (Unit): Rs rent".
  2. For a bill of 10,550 and paid of 10,000, print the four status words: paid / partly paid / unpaid / reading pending, using if/elif/else on a boolean and balances.
  3. Using Decimal, compute (1250 - 1200) * Decimal("15") and print "Electricity: Rs 750".
  4. Loop over months ["Kartik", "Mangsir", "Poush"] and print "1. Kartik" ... "3. Poush".
  5. Print a right-aligned bill table (labels left, amounts right in 10 characters) for one tenant.
- answers.py — the worked answers to the five exercises, each in its own section separated by a comment line, runnable.
- README.md — what each file is, how to run each file from the repository root, and the five exercise descriptions.

Modify: nothing. Do not edit Phase 0 files or any document owned by Agent 1 (REQUIREMENTS, ARCHITECTURE, DECISIONS, GLOSSARY, PHASE_PROGRESS, HANDOVER_PROTOCOL, IMPLEMENTATION_PLAYBOOK, PHONE_MOCKUPS, docs/phases/*). Do not touch anything outside lessons/phase1/ except docs/CHANGELOG.md (add one line) and docs/TROUBLESHOOTING.md (add rows for any error you met and fixed).

## 5. Behaviour and rules that must be visible in the lessons
- Money is never created from a float: use Decimal("...") with text.
- Electricity uses rate Decimal("15") per unit; units = new reading - previous reading; a new reading lower than the previous prints an error line and skips that tenant (do not crash).
- When new_reading is None the bill prints electricity as 0 with the note "reading pending".
- Output must be plain ASCII-safe text (English labels). Nepali UI comes in Phase 12.
- Each file has a one-line module docstring and a "Run:" line saying how to run it.
- No file in lessons/phase1/ uses functions, classes, try/except, or imports outside the standard library. Keep each file under 60 lines.

## 6. Out of scope — do not build
Application code, database, FastAPI, Flet, tests, packages, functions/classes (Phase 2), error handling with try/except (Phase 2), Nepali text, any file outside lessons/phase1/ and the two documentation files named above, any change to project documents owned by Agent 1.

## 7. Tests and checks performed by you before reporting
- Run every file from the repository root with the .venv active: `python lessons/phase1/hello.py`, `money_basics.py`, `bill_calculator.py`, `answers.py`. Paste each full output.
- Run `python lessons/phase1/practice.py` and confirm it runs without crashing (it prints TODO lines or partial output; that is expected).
- Confirm bill_calculator.py prints for Sita: rent 9000, electricity 750, water 500, waste 300, total 10550; and for Hari: electricity 0 with "reading pending", total 12300.
- Check that no file in lessons/phase1/ imports a third-party package (`git grep -n "^import\|^from" lessons/phase1`).
- `git status`, `git add lessons/phase1`, `git commit -m "Phase 1: Python fundamentals lessons"`, `git log --oneline -3`.

No automated tests in this phase (QA-01 starts in Phase 3).

## 8. Acceptance criteria (Agent 1 will check each)
- lessons/phase1/ contains exactly the seven files listed in §4, each matching its description.
- bill_calculator.py prints the required numbers and handles the "reading pending" and "lower reading" cases without crashing.
- No third-party import; no function or class definitions; each file under 60 lines.
- README.md lists how to run each file and all five exercises.
- Outputs pasted in the handover match the required numbers.
- Nothing outside lessons/phase1/ changed except docs/CHANGELOG.md and (only if needed) docs/TROUBLESHOOTING.md.
- Local commit exists with the message "Phase 1: Python fundamentals lessons"; working tree clean.

## 9. Commands you may run
From the repository root with .venv active: `python lessons/phase1/<file>.py`, `git status`, `git diff`, `git add`, `git commit`, `git log`, `git grep`. Do not install packages. Do not start servers or connect to MySQL. Do not run `git push` or rewrite history.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (no section left out; "none" where it applies), with exact outputs pasted. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md, stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### `lessons/phase1/bill_calculator.py` (reference version)

```python
"""Bill calculator lesson: one month's bill for two tenants, printed as text.

Run from the repository root:  python lessons/phase1/bill_calculator.py
"""

from decimal import Decimal

RATE_PER_UNIT = Decimal("15")
tenants = [
    {
        "name": "Sita",
        "unit": "Flat 2B",
        "rent": Decimal("9000"),
        "water": Decimal("500"),
        "waste": Decimal("300"),
        "last_reading": 1200,
        "new_reading": 1250,
    },
    {
        "name": "Hari",
        "unit": "Shop 1",
        "rent": Decimal("12000"),
        "water": Decimal("0"),
        "waste": Decimal("300"),
        "last_reading": 400,
        "new_reading": None,
    },
]

for tenant in tenants:
    rent = tenant["rent"]
    water = tenant["water"]
    waste = tenant["waste"]
    new_reading = tenant["new_reading"]

    if new_reading is None:
        electricity = Decimal("0")
        reading_note = "reading pending"
    else:
        units = new_reading - tenant["last_reading"]
        if units < 0:
            print(f"{tenant['name']}: ERROR new reading is lower than the last reading")
            continue
        electricity = Decimal(units) * RATE_PER_UNIT
        reading_note = f"{units} units x {RATE_PER_UNIT}"

    total = rent + electricity + water + waste

    print(f"{tenant['name']} - {tenant['unit']}")
    print(f"  rent        {rent:>10}")
    print(f"  electricity {electricity:>10}  ({reading_note})")
    print(f"  water       {water:>10}")
    print(f"  waste       {waste:>10}")
    print(f"  total       {total:>10}")
    print()
```

**What each part does**

| Line(s) | Meaning | Compare |
|---|---|---|
| `RATE_PER_UNIT = Decimal("15")` | A constant (upper-case name by habit) holding the electricity rate | JavaScript `const RATE = ...` |
| `tenants = [ {...}, {...} ]` | A list of two dictionaries: two records | JS array of objects |
| `"new_reading": None` | Hari has no reading yet; `None` means "nothing" | JS `null` |
| `for tenant in tenants:` | Repeat the body once per dictionary | JS `for (const tenant of tenants)` |
| `if new_reading is None:` | `is None` is the correct test for nothing (not `== None`) | JS `=== null` |
| `continue` | Skip the rest of this tenant and go to the next | JS `continue` |
| `Decimal(units) * RATE_PER_UNIT` | Convert the integer unit count to Decimal before multiplying | — |
| `f"...{rent:>10}"` | Right-align in 10 characters so numbers line up | — |

**Data flow:** the list of tenants is defined → the loop takes one tenant → decide the electricity amount (pending, error, or units × rate) → add the four lines → print the bill → repeat for the next tenant.

**Safe to change yourself:** the tenants and numbers (try changing Sita's new reading to 1190 and see the error line), the rate, the wording of the print lines.
**Do not change without understanding:** `Decimal("...")` with text (not numbers), the `continue` (removing it would print a bill even after an error), the check `is None`.

### `money_basics.py` (reference output)

```
float:   0.30000000000000004
Decimal: 0.3
Total: Rs 9,750
Balance: Rs 250
Sita - Flat 2B: Rs 12,500
[      Sita]
Mangsir 2082
4 S ['Sita']
```

---

## G. Execution instructions

All commands: folder `<repo>`, terminal with `(.venv)` active.

| File | Command | Success looks like |
|---|---|---|
| hello | `python lessons/phase1/hello.py` | two greeting lines and the Python version |
| money basics | `python lessons/phase1/money_basics.py` | numbers as in section F above |
| bill | `python lessons/phase1/bill_calculator.py` | Sita: rent 9000, electricity 750, water 500, waste 300, total 10550; Hari: electricity 0 (reading pending), total 12300 |
| practice | `python lessons/phase1/practice.py` | runs without crashing; TODO placeholders or partial output |
| answers | `python lessons/phase1/answers.py` | five sections, each printing the expected results |

Stop: each script ends on its own; nothing stays running. To restart, run the same command again. After changing a file, save it (Ctrl+S) and rerun.

**Common errors and fixes**

| Error (last line of the message) | Cause | Fix |
|---|---|---|
| `IndentationError: unexpected indent` | Mixed spaces/tabs or wrong number of spaces | Every block body uses 4 spaces; delete extra spaces; VS Code: bottom-right "Spaces: 4" |
| `SyntaxError: invalid syntax` | Missing `:` after `if`/`for`, or unclosed quote/bracket | Check the reported line and the line above it |
| `NameError: name 'tenant' is not defined` | Typo in a name, or the code runs outside the loop | Spell-check; indentation decides where the name exists |
| `TypeError: unsupported operand type(s) for +: 'Decimal' and 'float'` | Mixed a Decimal with a float (e.g. `Decimal("15") * 15.0`) | Make both Decimal: `Decimal("15") * Decimal("15")` |
| `decimal.InvalidOperation` | Created `Decimal` from a float or bad text | Always `Decimal("text")` |
| `ValueError: invalid literal for int()` | Typed letters into `input()` | Type digits only; proper handling is taught in Phase 2 |
| `FileNotFoundError` / `can't open file` | Wrong folder | `cd <repo>` first; commands run from the repository root |
| Output shows Sita's total 10550 but one number is misaligned | Changed a format width | Keep `:>10` on all amount lines |

How to read an error: start from the **last line** (the error type and message), then look at the **last file line** named above it (that is where it happened). The first line ("Traceback") is only the start of the story.

---

## H. Testing and verification checklist

**Functional**
- [ ] `hello.py` prints a greeting with `3.13.x`.
- [ ] `money_basics.py` shows the float error (`0.30000000000000004`) and the correct Decimal result (`0.3`).
- [ ] `bill_calculator.py`: Sita — total 10550; Hari — electricity 0, note reading pending, total 12300.
- [ ] `answers.py` runs and prints all five answers.
- [ ] `practice.py` runs; you filled in at least exercises 1 and 3 yourself and they print the right output.

**Negative**
- [ ] Change Sita's `new_reading` to `1190`, run: an ERROR line for Sita appears and no bill for Sita; Hari still prints. Change it back to `1250`.
- [ ] Typing a letter into `practice.py`'s input (if you added one) or `int("abc")` in a test line shows a `ValueError`; you can say what the last line means.
- [ ] In a scratch file, try `Decimal("9000") + 500.0`: you can predict it fails because 500.0 is a float. Delete the scratch file.

**Regression**
- [ ] `python scripts/check_env.py` still prints ALL GOOD.
- [ ] `git status` is clean; `git log --oneline` shows the Phase 1 commit.

---

## I. Completion gate

- [ ] Section H ticks with the real outputs pasted in the handover.
- [ ] Handover has all 10 sections filled.
- [ ] All seven lesson files exist; Agent 1 agrees the outputs match section G.
- [ ] No third-party packages; no functions or classes; files under 60 lines.
- [ ] Only `lessons/phase1/`, `docs/CHANGELOG.md` (and if needed `docs/TROUBLESHOOTING.md`) changed.
- [ ] Local commit exists; Agent 1 verdict is DONE; PHASE_PROGRESS updated by Agent 1.
- [ ] You can answer the knowledge checkpoint below.

**Knowledge checkpoint**

1. Why does `0.1 + 0.2` print `0.30000000000000004`, and what do we use for money instead?
2. What is the difference between `tenants[0]` and `tenants["rent"]`-style access? Which bracket form is for which type?
3. Change this to Python: JavaScript `if (balance === 0) { status = "paid" } else if (b >= 0) ...`. What replaces `===`, `&&` and `else if`?
4. What does `record.get("floor")` return when the key is missing, and what does `record["floor"]` do?
5. In `bill_calculator.py`, what does `continue` do, and what would happen if it were removed?
6. What is wrong with `Decimal(0.1)`?

Self-check answers:
1. Floats store binary fractions, which cannot represent 0.1 or 0.2 exactly; we use `Decimal` with text values.
2. Square brackets with a number index a list by position; square brackets with a quoted key read a dictionary by name.
3. `==` replaces `===`, `and` replaces `&&`, `elif` replaces `else if`, and there are no braces: indentation marks the block.
4. `.get` returns `None`; `record["floor"]` raises `KeyError` and stops the script.
5. `continue` skips the current tenant and moves to the next loop item; without it, the code would print a bill for a tenant whose reading was wrong (with a negative or wrong electricity amount).
6. It converts the already-wrong float into a Decimal; always pass text: `Decimal("0.1")`.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** the outputs of `bill_calculator.py` and `answers.py`, plus anything from the checkpoint you could not answer.

**Files the next phase needs preserved:** all of `lessons/phase1/` (they are your reference examples), `docs/`, `.venv/`.

**What Phase 2 needs from you:** you are comfortable with lists, dictionaries, `if` and loops; the repository has the Phase 1 commit. You will meet the same bill script again, turned into functions and classes.
