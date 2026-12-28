# Phase 3 — Git, Project Structure, Shared Package and First Tests

Requirements: **GEN-04** (shared `rentcore` package), **QA-01** (automated tests start), **SEC-01** (secrets hygiene verified).
Estimated time: 5–7 hours.

---

## A. Phase overview

**What is built:**
- The real repository layout from ARCHITECTURE.md §3 starts here: a `packages/rentcore/` Python package (standard library only), installed into `.venv` in editable mode.
- `rentcore/money.py` — `to_money()` and `format_money()` (Rs / रु. prefix, Nepali lakh grouping, 2-decimal rule, explicit rounding).
- `rentcore/errors.py` — `RuleViolation` with a stable `code` and parameters.
- `rentcore/rules.py` — pure functions: `electricity_amount`, `bill_total`, `month_balance`, `month_status`, `check_allocation`.
- `packages/rentcore/tests/` — the project's first pytest suite covering every function, including edge cases.
- Root `pyproject.toml` (pytest settings), updated `requirements.txt` (pinned `pytest`, editable `rentcore`), updated README and DEVELOPMENT_SETUP (how to run tests), the Git habits for the rest of the project.

**Why this phase is necessary:** from Phase 4 onward, the backend and both apps import `rentcore`. Its rules must be correct before anything depends on them. Tests make that checkable in one command for the rest of the project. Doing the package layout now avoids moving files later.

**After this phase you can:** create, install and import a local Python package; write and run pytest tests; read a Git history; create a branch and merge it; and say what belongs in Git and what never does.

---

## B. Learning objectives

### 1. Package, module, import path

- **Meaning:** a package is a folder with `__init__.py`; modules are its `.py` files. After `pip install -e packages/rentcore`, any code can write `from rentcore.rules import electricity_amount`. `-e` means "editable": edits to the package files take effect at once, without reinstalling.
- **Where used:** `backend`, `apps/desktop` and `apps/mobile` all import `rentcore`.
- **Compare:** npm `npm link` or a workspace package in a monorepo; Composer path repository in Laravel. `from rentcore.rules import x` ≈ `import { x } from "@rent/rentcore/rules"`.
- **Complete example** (`pyproject.toml` of the package):

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "rentcore"
version = "0.1.0"
description = "Shared rules, money and date helpers for the Rent Management Application"
requires-python = ">=3.13"

[tool.setuptools.packages.find]
include = ["rentcore*"]
```

### 2. `pip`, versions and pinning

- **Meaning:** `pip install pytest==9.0.0` installs exactly that version. `pip show pytest` shows what is installed. `requirements.txt` records the exact set the project uses; `pip install -r requirements.txt` recreates it on any machine.
- **Where used:** every phase that adds a package adds one pinned line; `.venv` can be rebuilt from `requirements.txt`.
- **Compare:** `package.json` + `package-lock.json`; Composer `composer.json` + `composer.lock`. Pinning with `==` is like an exact version in `package.json` for a small, personal project.
- **Example:**

```text
# requirements.txt  (Phase 3 state)
-e ./packages/rentcore
pytest==<version printed by pip at install>
```

### 3. pytest: tests as functions

- **Meaning:** a test is a function named `test_...` with `assert` lines. `python -m pytest -q` finds and runs tests in `tests/` folders. `pytest.raises(SomeError)` checks that an error is raised. A failing assert shows both sides; read it from the bottom up.
- **Where used:** `packages/rentcore/tests/` now; `backend/tests/` from Phase 5.
- **Compare:** Jest/Vitest `test("...", () => expect(x).toBe(y))`; PHPUnit methods. pytest needs no `describe` blocks and no imports: `def test_x():` is enough.
- **Complete example** (a test for the helper you will meet in `money.py`):

```python
from decimal import Decimal

import pytest

from rentcore.money import format_money, to_money


def test_whole_rupees_have_no_decimals():
    assert format_money(Decimal("10550")) == "Rs 10,550"


def test_rupees_with_paisa_show_two_decimals():
    assert format_money(Decimal("10550.5")) == "Rs 10,550.50"


def test_nepali_lakh_grouping():
    assert format_money(Decimal("1250000")) == "Rs 12,50,000"


@pytest.mark.parametrize("raw,expected", [("10.005", "10.01"), ("10.004", "10.00")])
def test_rounding_is_half_up(raw, expected):
    assert to_money(Decimal(raw)) == Decimal(expected)
```

`@pytest.mark.parametrize` runs one test once per row — like looping cases into one `it.each` in Jest.

### 4. Arrange–Act–Assert and edge cases

- **Meaning:** each test has three parts: prepare inputs (arrange), call the function once (act), check the result (assert). For each rule test normal cases, limits (zero, exact balance) and wrong inputs (negative, over the limit).
- **Where used:** all tests in the project, including the sync tests in Phase 14.
- **Example:** `check_allocation` tests: exact balance allowed; one paisa over refused; zero refused; without change to anything (pure).

### 5. Git: history, branches, merge, undo

- **Meaning:** commits form a line of snapshots. A **branch** is a named line of work: `git switch -c practice-branch` creates and moves to it; commits stay on it; `git switch main` returns; `git merge practice-branch` brings the commits in. Undo tools: `git restore <file>` (discard unstaged edits in a file), `git revert <hash>` (make a new commit undoing an old one). `git reset --hard` throws work away — ask Agent 1 before using it.
- **Where used:** one commit per phase on the main branch is enough for the project; branches are useful for experiments and practised in section H.
- **Compare:** identical to any Git workflow; PHP/JS projects use the same commands.
- **Example (safe practice):**

```powershell
git switch -c practice-branch
# edit README.md (add a line), save
git add README.md
git commit -m "Practice: branch commit"
git switch main
git merge practice-branch
git log --oneline --graph -5
```

### 6. Secrets and history

- **Meaning:** `.env` stays ignored. `git check-ignore -v .env` shows which rule ignores a file. `git log --all -- .env` should show nothing. If a secret ever lands in a commit, the fix is to change the secret, not just delete the file.
- **Where used:** now and at every review from Phase 16.
- **Compare:** same in every language's projects; `.gitignore` is tool-agnostic.

---

## C. Prerequisites

- Phase 2 is **Done** (you can read a function, dataclass and `try/except`).
- `.venv` activates, `python scripts/check_env.py` prints ALL GOOD.
- `docs/phases/PHASE_03_GIT_STRUCTURE_TESTS.md` present (Agent 2 reads `F` and `B`).

---

## D. Environment preparation

| Step | Folder | Command | Note |
|---|---|---|---|
| 1 | any | Open VS Code in `<repo>`, terminal (Ctrl+`) | |
| 2 | `<repo>` | `.\.venv\Scripts\Activate.ps1` | if no `(.venv)` |
| 3 | `<repo>` | `python scripts/check_env.py` | ALL GOOD |
| 4 | `<repo>` | `pip show pytest` | expected: "WARNING: Package(s) not found" — Agent 2 installs it in this phase, pinned |
| 5 | `<repo>` | `New-Item -ItemType Directory -Force packages\rentcore` | create the package folder; Agent 2 fills files |

---

## E. Implementation prompt — copy to Agent 2

```text
You are Agent 2 (implementation agent) for the Rent Management Application. You write and change files only. Agent 1 owns architecture, requirements and phase gates. Do the work in this prompt only.

## 1. Goal of this phase (Phase 3 — Git structure, shared package, first tests)
Create the real shared Python package packages/rentcore (standard library only, installed editable), the first automated tests for its money and rules, the project's pytest configuration, and the documentation updates listed below.

Requirements covered: GEN-04, QA-01 (starts), SEC-01 (verify only).

## 2. Read these first (do not edit them)
- docs/ARCHITECTURE.md: §3 (repository layout, dependency direction), §5.4 (ledger formula and status rules), §11.3 (money display rule: Rs in English, रु. in Nepali; Western digits; no decimals for whole rupees)
- docs/REQUIREMENTS.md: business rules 11–15; CHG-04; DB-02; W-03 (DECISIONS.md)
- docs/DECISIONS.md: D-13 (rentcore is stdlib-only), W-03
- docs/IMPLEMENTATION_PLAYBOOK.md: section 6 (versions and pinning), section 8
- docs/phases/PHASE_03_GIT_STRUCTURE_TESTS.md sections B and F (content the files must match)

Assumed state: Phases 0–2 Done. .venv active, Python 3.13. Repository has docs/, scripts/check_env.py, lessons/, requirements.txt (no packages yet). Git repository with commits for Phases 0–2; working tree clean.

## 3. Allowed dependencies (exact list, no others)
- pytest (new; install the latest stable into .venv with pip, then pin it with == in requirements.txt and report the exact version).
- setuptools and wheel may be upgraded only if `pip install -e ./packages/rentcore` fails without it; if you do, say so in the handover section 3.
rentcore itself must import only the Python standard library. No other packages.

## 4. Files to create or modify
Create:
- packages/rentcore/pyproject.toml — setuptools build, project name rentcore, version 0.1.0, requires-python >=3.13, package discovery limited to rentcore*.
- packages/rentcore/rentcore/__init__.py — docstring and __version__ = "0.1.0".
- packages/rentcore/rentcore/errors.py — class RuleViolation(ValueError) with attributes code: str and params: dict; __init__(self, code: str, **params) storing both and calling super().__init__(f"{code}: {params}" if params else code). One short docstring.
- packages/rentcore/rentcore/money.py — exactly these two public functions:
  - to_money(value: Decimal | int | str) -> Decimal: converts with Decimal(value) (str/int/Decimal only; refuse float with RuleViolation("float_money_not_allowed")), quantizes to Decimal("0.01") using ROUND_HALF_UP.
  - format_money(amount: Decimal | int | str, lang: str = "en") -> str: to_money first; "-" placed before the prefix for negatives; prefix "Rs" for lang "en", "रु." for lang "ne" (any other lang falls back to "en"); whole rupees print without decimals with Nepali lakh grouping — the last three digits form one group, then digits are grouped in pairs from the right (Rs 12,500; Rs 1,00,000; Rs 12,50,000) — otherwise two decimals with the same grouping (Rs 12,500.50; Rs 12,50,000.50). A private helper _group_lakh(digits: str) -> str does the grouping (or any equivalent pure function); do not use f"{n:,}" for money because it groups in threes. Examples: format_money(Decimal("9000")) == "Rs 9,000"; format_money(Decimal("-500")) == "-Rs 500"; format_money(Decimal("9000"), "ne") == "रु. 9,000"; format_money(Decimal("1250000")) == "Rs 12,50,000"; format_money(Decimal("1250000"), "ne") == "रु. 12,50,000".
- packages/rentcore/rentcore/rules.py — pure functions, no I/O, using money.to_money and errors.RuleViolation:
  - electricity_amount(previous: Decimal | int, new: Decimal | int, rate: Decimal | int | str) -> Decimal: units = Decimal(new) - Decimal(previous); units < 0 raises RuleViolation("new_reading_lower", previous=str(previous), new=str(new)); returns to_money(units * Decimal(rate)). Zero units returns Decimal("0.00").
  - bill_total(rent, electricity, water, waste, opening_applied=Decimal("0")) -> Decimal: sum, rounded with to_money.
  - month_balance(rent, electricity, water, waste, opening_applied, discounts, paid) -> Decimal: bill_total(...) - Decimal(discounts) - Decimal(paid), rounded with to_money.
  - month_status(billed, discounts, paid, is_overdue: bool) -> str: returns one of "paid", "overdue", "partly_paid", "unpaid". Rule: balance = billed - discounts - paid; balance < 0 raises RuleViolation("negative_balance"); balance == 0 → "paid"; elif is_overdue → "overdue"; elif paid > 0 → "partly_paid"; else "unpaid". (This ordering is the agreed rule; do not reorder.)
  - check_allocation(amount, balance) -> None: amount = Decimal(amount); balance = Decimal(balance); amount <= 0 raises RuleViolation("allocation_not_positive"); amount > balance raises RuleViolation("allocation_exceeds_balance", amount=str(amount), balance=str(balance)).
  All numeric parameters accept Decimal, int or numeric str and are converted with Decimal(...); a float input raises RuleViolation("float_money_not_allowed") through a small internal helper. Do not accept floats.
- packages/rentcore/tests/test_money.py, test_rules.py, test_errors.py — tests covering every behaviour below.
- docs/DEVELOPMENT_SETUP.md addition: how to install the package editable (`pip install -r requirements.txt`), how to run tests (`python -m pytest -q` from the repository root), and the installed versions line updated.
- docs/CHANGELOG.md: new entry at the top.
Modify:
- requirements.txt — add `-e ./packages/rentcore` and the pinned pytest line; no other packages.
- docs/TROUBLESHOOTING.md — rows for any error met and fixed.
- README.md — add "Run the tests: python -m pytest -q".
Do not modify: docs/REQUIREMENTS.md, ARCHITECTURE.md, DECISIONS.md, GLOSSARY.md, PHASE_PROGRESS.md, HANDOVER_PROTOCOL.md, IMPLEMENTATION_PLAYBOOK.md, PHONE_MOCKUPS.md, any file in docs/phases/, lessons/, scripts/check_env.py.

## 5. Behaviour details and test list
Tests to write (at least):
test_money.py
- whole rupees: 9000 → "Rs 9,000"; 0 → "Rs 0".
- Nepali lakh grouping (last three digits, then pairs of two): 999 → "Rs 999"; 1000 → "Rs 1,000"; 12345 → "Rs 12,345"; 99999 → "Rs 99,999"; 100000 → "Rs 1,00,000"; 123456 → "Rs 1,23,456"; 1234567 → "Rs 12,34,567"; 1250000 → "Rs 12,50,000"; 12500000 → "Rs 1,25,00,000".
- paisa: 12500.5 → "Rs 12,500.50"; 12500.556 → "Rs 12,500.56"; 1250000.5 → "Rs 12,50,000.50".
- rounding: to_money("10.005") == Decimal("10.01"); to_money("10.004") == Decimal("10.00"); to_money("-10.005") == Decimal("-10.01") (ROUND_HALF_UP rounds ties away from zero); format_money(Decimal("10.005")) == "Rs 10.01".
- negatives: format_money(Decimal("-500")) == "-Rs 500"; format_money(Decimal("-12500.5")) == "-Rs 12,500.50"; format_money(Decimal("-1250000")) == "-Rs 12,50,000".
- Nepali: format_money(Decimal("9000"), "ne") == "रु. 9,000"; format_money(Decimal("1250000"), "ne") == "रु. 12,50,000"; unknown lang falls back to English.
- float refused: to_money(0.1) raises RuleViolation with code "float_money_not_allowed"; format_money(0.1) too.
test_rules.py
- electricity: (1200, 1250, 15) → Decimal("750.00"); keyword use; rate 16 → 800.00; zero units → 0.00; lower reading raises RuleViolation code "new_reading_lower" with params previous/new; int, str and Decimal inputs all accepted; float input refused.
- bill_total and month_balance: Sita example 9000+750+500+300 = 10550.00; with opening_applied −500 → 10050.00; month_balance with discounts 1000 and paid 10000 → −450.00 (month_balance returns it and does not raise; month_status raises on a negative balance).
- month_status: paid (0 balance); partly_paid (paid 10000 of 10550); unpaid (paid 0, not overdue); overdue (paid 5000, overdue true); overdue wins over partly_paid; balance < 0 raises RuleViolation "negative_balance"; exact balance with discount counts paid.
- check_allocation: equal to balance OK; 1 paisa over raises "allocation_exceeds_balance" with params; zero and negative raise "allocation_not_positive"; returns None on success; accepts int/str/Decimal; float refused.
test_errors.py
- RuleViolation is a ValueError subclass; .code and .params stored; params empty by default; str() contains the code.
Use pytest.mark.parametrize where several inputs share one expectation.

Install and run:
- `pip install -e ./packages/rentcore` then update requirements.txt with the editable line and pinned pytest; confirm with `pip show rentcore` and `pip freeze`.
- `python -m pytest -q` from the repository root must discover the tests in packages/rentcore/tests. If pytest needs a path setting for discovery, add a minimal root pyproject.toml with [tool.pytest.ini_options] testpaths = ["packages/rentcore/tests"] (later phases will add paths to this list); do not add pytest plugins.
- Also confirm `python -c "from rentcore.rules import month_status; print(month_status(10550, 0, 10000, False))"` prints partly_paid.

## 6. Out of scope — do not build
backend/, apps/, database code, FastAPI, Flet, the bs_calendar, messages or formatting for anything beyond the two money functions (no translations of messages, no Nepali month names), datetime logic, floating point money anywhere, CI pipelines, linters/formatters unless already present, any package not listed in §3.

## 7. Checks performed by you before reporting
- Paste: `pip install -e ./packages/rentcore` result line and `pip show rentcore` summary; `pip freeze` lines for pytest.
- Paste the full `python -m pytest -q` output (must be all passed).
- Paste the one-line python -c result from §5.
- Complete a temporary experiment and undo it: create a branch `practice-branch`, add a blank line to README.md, commit "Practice: branch commit", switch back to main (`git switch main`), merge (`git merge practice-branch`), show `git log --oneline --graph -6`, then delete the branch (`git branch -d practice-branch`). Report the graph in the handover.
- Show `git check-ignore -v .env` output (must name the .gitignore rule) and `git log --all --oneline -- .env` (must be empty).
- Commit everything on main with message "Phase 3: rentcore package, money and rules with tests"; working tree clean.

## 8. Acceptance criteria (Agent 1 will check each)
- rentcore imports only the standard library; its public functions match §4 signatures and rules exactly.
- format_money examples from §4 all hold; to_money refuses floats; rounding it ROUND_HALF_UP.
- month_status follows the agreed order (paid, then overdue, then partly_paid, then unpaid) and raises for a negative balance.
- Test suite: every listed behaviour covered, all passing, run with `python -m pytest -q` from the repository root.
- requirements.txt contains only the editable rentcore line and the pinned pytest line; no unrelated package.
- README/DEVELOPMENT_SETUP/CHANGELOG updated; no Agent 1 document changed.
- The branch practice shows a merge commit in the graph and the branch is deleted; `.env` is ignored and never in history.
- Commit exists with the stated message; working tree clean.

## 9. Commands you may run
From the repository root with .venv active: `pip install -e ./packages/rentcore`, `pip install pytest==<ver>`, `pip show`, `pip freeze`, `python -m pytest -q`, `python -c "..."`, `git status/diff/add/commit/log/branch/switch/merge/check-ignore/grep`. No servers, no MySQL connections. Do not use `git reset --hard`, `git push`, or history rewriting.

## 10. Report back
Return the filled-in 10-point handover from docs/HANDOVER_PROTOCOL.md section A (all sections, "none" where it applies), with exact outputs pasted. Do not edit docs/PHASE_PROGRESS.md.

If any instruction conflicts with ARCHITECTURE.md or REQUIREMENTS.md, stop and report the conflict instead of guessing.
```

---

## F. Code walkthrough

### `rentcore/money.py` (reference shape)

```python
"""Money helpers shared by the API, the desktop app and the phone app."""

from decimal import ROUND_HALF_UP, Decimal

from rentcore.errors import RuleViolation

CENT = Decimal("0.01")


def to_money(value: Decimal | int | str) -> Decimal:
    """Round a money value to two decimals, halves away from zero (ROUND_HALF_UP)."""
    if isinstance(value, float):
        raise RuleViolation("float_money_not_allowed")
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_UP)


def _group_lakh(digits: str) -> str:
    """Group whole-rupee digits the Nepali way: 1250000 -> '12,50,000'."""
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    parts: list[str] = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])


def format_money(amount: Decimal | int | str, lang: str = "en") -> str:
    """Return the display text for an amount, e.g. 'Rs 12,50,000' or 'रु. 12,500'."""
    value = to_money(amount)
    sign = "-" if value < 0 else ""
    value = abs(value)
    prefix = "रु." if lang == "ne" else "Rs"
    whole, _, paisa = f"{value:.2f}".partition(".")
    text = _group_lakh(whole)
    if paisa == "00":
        return f"{sign}{prefix} {text}"
    return f"{sign}{prefix} {text}.{paisa}"
```

Notes:
- `isinstance(value, float)` refuses floats **before** `Decimal(value)` converts the float error into the number. Try `to_money(0.1)` and read the error: the code is `float_money_not_allowed`.
- Nepali lakh grouping (W-11): the last three digits stay together, then every two digits get a comma (`1250000` → `12,50,000`, `100000` → `1,00,000`). English and Nepali use the same grouping; only the prefix differs. Do not use Python's `f"{n:,}"` for money: it groups in threes (Western style) and fails the lakh tests.
- `paisa == "00"` means the amount is whole rupees, so no decimals are printed (W-03).
- `quantize(CENT, rounding=ROUND_HALF_UP)` fixes one rounding rule for the whole project: what the receipt shows is what the ledger holds.

### `rentcore/rules.py` — the decision order in `month_status`

```
balance < 0                      → RuleViolation("negative_balance")
balance == 0                     → "paid"
balance > 0 and is_overdue       → "overdue"
balance > 0, paid > 0            → "partly_paid"
otherwise                        → "unpaid"
```

Why this order: a fully paid month is never overdue (paid beats overdue); an overdue month shows as overdue even when partly paid (money is owed late); a partly paid month that is not yet late shows `partly_paid`. `is_overdue` is computed by the caller from the due date (needs the calendar, Phase 10); `month_status` stays pure.

### `rentcore/errors.py`

```python
"""Error types shared by the API and both apps."""


class RuleViolation(ValueError):
    """A business rule was broken. `code` is stable; `params` hold display values."""

    def __init__(self, code: str, **params: object) -> None:
        self.code = code
        self.params = params
        super().__init__(f"{code}: {params}" if params else code)
```

Why a custom class: the API layer (Phase 5 and later) catches `RuleViolation`, turns `code` + `params` into the standard JSON error, and both apps look the code up in the message catalogue. The `code` strings are part of the design; do not rename them casually.

**Files and data flow in one line:** UI/API calls `rentcore.rules.month_status(...)` → rules call `money.to_money(...)` → any broken rule raises `RuleViolation(code, params)` → the caller decides how to show it.

**Safe to change yourself:** print formats, docstrings, adding more cases to existing rules **with** new tests.
**Do not change without understanding:** rounding mode, refusal of floats, the status order, error code names, and the ledger formula (ARCHITECTURE.md §5.4).

---

## G. Execution instructions

| Step | Folder | Command | Success looks like |
|---|---|---|---|
| Install the package (done by Agent 2; you can repeat it safely) | `<repo>` | `pip install -e ./packages/rentcore` | `Successfully installed rentcore-0.1.0` |
| Check the package is visible | `<repo>` | `pip show rentcore` | name, version 0.1.0, location path |
| Run all tests | `<repo>` | `python -m pytest -q` | `N passed` and nothing red |
| Run one test with full view | `<repo>` | `python -m pytest packages/rentcore/tests/test_rules.py -v` | each test name followed by `PASSED` |
| Try a rule in one line | `<repo>` | `python -c "from rentcore.rules import month_status; print(month_status(10550, 0, 10000, False))"` | `partly_paid` |
| Try a refused input | `<repo>` | `python -c "from rentcore.money import format_money; print(format_money(0.1))"` | error traceback ending with `RuleViolation: float_money_not_allowed` |
| See Git history | `<repo>` | `git log --oneline --graph -8` | your commits, with the merge commit from the branch practice |

There is nothing to stop or restart in this phase; each command ends by itself.

**Common errors and fixes**

| Error (last line) | Cause | Fix |
|---|---|---|
| `ModuleNotFoundError: No module named 'rentcore'` | Package not installed in the active `.venv`, or terminal not activated | `.\.venv\Scripts\Activate.ps1`, then `pip install -e ./packages/rentcore` |
| `error: Microsoft Visual C++ 14.0 ... required` during install | pip tried to build something from source (should not happen for rentcore) | Stop and report; check you ran `pip install -e ./packages/rentcore` from `<repo>` and the package is pure Python |
| `ValueError: ... is not a valid ...` or `InvalidOperation` in a test | A test passes a float or non-numeric text | Money inputs must be Decimal, int or numeric str |
| `pytest: no tests ran` | Wrong folder, or test files not named `test_*.py` | Run from `<repo>`; files must be named `test_*.py`, functions `test_*` |
| `ImportError: cannot import name 'month_status' from 'rentcore.rules'` | Typo, or installed copy is stale | Check the name; `-e` install means edits apply at once, so check the file |
| Test fails showing `assert 'Rs 10,550.00' == 'Rs 10,550'` | Whole-rupee rule not applied or changed | Read the rule in section F; fix code, not the test |
| Test fails showing `assert 'Rs 12,50,000' == 'Rs 1,250,000'` | Western thousands grouping used (`f"{n:,}"`) instead of Nepali lakh grouping | Use `_group_lakh` as in section F; fix code, not the test |
| `fatal: a branch named 'practice-branch' already exists` | Leftover branch | `git switch main` then `git branch -d practice-branch`, retry |

---

## H. Testing and verification checklist

**Functional**
- [ ] `python -m pytest -q` from `<repo>`: all tests pass (paste the count line in the handover).
- [ ] `python -c` one-liner prints `partly_paid`.
- [ ] `format_money(Decimal("9000"))` → `Rs 9,000`; with `"ne"` → `रु. 9,000`; `format_money(Decimal("-500"))` → `-Rs 500`.
- [ ] `format_money(Decimal("1250000"))` → `Rs 12,50,000`; with `"ne"` → `रु. 12,50,000`; `format_money(Decimal("1250000.5"))` → `Rs 12,50,000.50`.
- [ ] `pip show rentcore` lists version 0.1.0; `pip freeze | Select-String rentcore` shows the editable path.
- [ ] `requirements.txt` has exactly the editable rentcore line and the pinned pytest line.

**Negative**
- [ ] `python -c "from rentcore.money import format_money; print(format_money(0.1))"` raises `RuleViolation: float_money_not_allowed`.
- [ ] In a Python one-liner, `check_allocation(Decimal("5000.01"), Decimal("5000"))` raises `RuleViolation: allocation_exceeds_balance: ...`.
- [ ] `python -c "from rentcore.rules import month_status; print(month_status(10550, 0, 10551, False))"` raises `RuleViolation: negative_balance: ...`.
- [ ] `git check-ignore -v .env` names a rule; `git log --all --oneline -- .env` prints nothing.

**Regression**
- [ ] `python scripts/check_env.py` still ALL GOOD.
- [ ] `python lessons/phase1/bill_calculator.py` and `python lessons/phase2/bill_v2.py` still run unchanged.
- [ ] `git status` clean; Phase 3 commit visible; branch practice merged and branch deleted (`git branch` shows only main or your main branch name).

**Git practice (do it yourself once)**: create a branch `my-practice`, add one line to `README.md`, commit, switch back, merge, view the graph, delete the branch. Report in the handover that you did it.

---

## I. Completion gate

- [ ] Section H ticks with real outputs.
- [ ] Handover has all 10 sections; test output pasted in full.
- [ ] Agent 1 agrees the rules in `rules.py` match ARCHITECTURE.md §5.4 and the test list is covered.
- [ ] No package beyond the allowed list; requirements.txt pinned.
- [ ] Only the files listed in prompt §4 changed; no Agent 1 document touched.
- [ ] Local commit exists; Agent 1 verdict DONE; PHASE_PROGRESS updated by Agent 1.
- [ ] You can answer the knowledge checkpoint and did the Git branch practice.

**Knowledge checkpoint**

1. What does `pip install -e ./packages/rentcore` do, and why `-e`?
2. Where does `from rentcore.rules import month_status` find the module, and why does it work from `backend/` later?
3. What are the three parts of a good test?
4. Why does `month_status` check "paid" before "overdue"?
5. What is the difference between `git restore <file>` and `git reset --hard`?
6. If the same rule were copied into the desktop app and the backend, what could go wrong, and how does `rentcore` prevent it?

Self-check answers:
1. It installs the local package into `.venv` and links it to the source folder, so edits take effect immediately without reinstalling.
2. Python looks in installed packages in the active `.venv`; rentcore is installed there (editable), so every code folder that uses the same `.venv` can import it.
3. Arrange (prepare inputs), act (call the function once), assert (check the result).
4. A month that is fully paid is not overdue; without the order, a late-but-now-paid month would still show overdue.
5. `git restore` discards uncommitted changes in a file; `git reset --hard` discards all uncommitted changes and moves the branch pointer, so commits can be lost.
6. The two copies could disagree and show different balances; with one shared `rentcore` both call the same function.

---

## J. Handover to the next phase

**Send to Agent 1 with the handover:** the full pytest output, the installed pytest version, the output of `git check-ignore -v .env`, and the Git graph after the branch practice.

**Files to preserve:** `packages/rentcore/` (code and tests), `requirements.txt`, `pyproject.toml` (if created), `docs/`, `.venv/`, the commit history.

**What Phase 4 needs from you:** `rentcore` installed and tests passing; you understand a test function and the rule order in `month_status`. Phase 4 adds MySQL, SQLAlchemy models and Alembic migrations.
