# Phase 2 — Functions, modules, classes and errors lessons

Short runnable scripts that teach functions, modules, dataclasses and exceptions. They rebuild the Phase 1 bill calculator from these parts. Run every command from the repository root with `.venv` active.

## Files and how to run them

| File | What it does | Command |
|---|---|---|
| `functions.py` | `electricity_amount` with a default rate, `format_money`, keyword call and a local scope example. | `python lessons/phase2/functions.py` |
| `helpers.py` | Small module with `format_money(amount: int)`. No main guard; it is imported. | (imported by `use_helpers.py`) |
| `use_helpers.py` | Imports `format_money` from `helpers.py` and prints `Rs 10,550`. | `python lessons/phase2/use_helpers.py` |
| `errors.py` | Custom `ReadingTooLowError`, `electricity_units` and `safe_units` catching the error. | `python lessons/phase2/errors.py` |
| `classes.py` | `TenantBill` dataclass with defaults and a `total()` method. | `python lessons/phase2/classes.py` |
| `bill_v2.py` | The full bill for Sita and Hari using a dataclass, functions and one error case. | `python lessons/phase2/bill_v2.py` |
| `practice.py` | Five exercises with TODO comments; runs and prints TODO lines. | `python lessons/phase2/practice.py` |
| `answers.py` | Worked answers to the five exercises. | `python lessons/phase2/answers.py` |

## Import note

Run `use_helpers.py` from the repository root with the script path: `python lessons/phase2/use_helpers.py`. Python adds the script's own folder (`lessons/phase2`) to the import path, so `from helpers import format_money` works. Running from another folder as a bare module name, or copying only one file, can fail with `ModuleNotFoundError: No module named 'helpers'`.

## The five exercises

1. Write `format_money(amount: Decimal) -> str`: whole rupees without decimals, others with two decimals.
2. Write `month_balance(billed, discounts, paid) -> Decimal` returning `billed - discounts - paid`, all `Decimal`.
3. Write `check_allocation(amount, balance)`: raise `ValueError("amount must be positive")` when `amount <= 0` and `ValueError("amount exceeds balance")` when `amount > balance`; return `None` otherwise.
4. Define a dataclass `Payment` with `amount: Decimal`, `note: str = ""` and a method `is_blank_note() -> bool`.
5. Wrap exercise 3 in `try/except` and print the error message for `(Decimal("6000"), Decimal("5000"))` instead of crashing.

Money rule: create money from text with `Decimal("...")`, never from a float.
