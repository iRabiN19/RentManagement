"""Errors lesson: a custom error class and catching it safely.

Run from the repository root:  python lessons/phase2/errors.py
"""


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


print(safe_units(1200, 1250))
print(safe_units(1200, 1190))
