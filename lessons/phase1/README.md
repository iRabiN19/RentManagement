# Phase 1 — Python fundamentals lessons

Small scripts that teach the Python basics we use in RentApp. They are lessons, not application code. Run every file from the repository root with `.venv` active.

## Files and how to run them

| File | What it does | Command |
|---|---|---|
| `hello.py` | Prints a greeting from RentApp and the Python version. | `python lessons/phase1/hello.py` |
| `money_basics.py` | Shows the float error, exact `Decimal` money, and f-string formatting. | `python lessons/phase1/money_basics.py` |
| `bill_calculator.py` | Prints one month's bill for Sita and Hari, with electricity rate 15 and the "reading pending" case. | `python lessons/phase1/bill_calculator.py` |
| `practice.py` | Five exercises to fill in yourself. It runs now and prints TODO lines. | `python lessons/phase1/practice.py` |
| `answers.py` | The worked answers to the five exercises. | `python lessons/phase1/answers.py` |

## The five exercises

1. Store three tenants (name, unit, rent) in a list of dictionaries and print each as `Name (Unit): Rs rent`.
2. For a bill of 10,550 and paid of 10,000, print the four status words: paid, partly paid, unpaid, reading pending, using `if/elif/else` on a boolean and balances.
3. Using `Decimal`, compute `(1250 - 1200) * Decimal("15")` and print `Electricity: Rs 750`.
4. Loop over months `["Kartik", "Mangsir", "Poush"]` and print `1. Kartik` ... `3. Poush`.
5. Print a right-aligned bill table (labels left, amounts right in 10 characters) for one tenant.

Money rule used in every lesson: create money from text, `Decimal("9000")`, never from a float.
