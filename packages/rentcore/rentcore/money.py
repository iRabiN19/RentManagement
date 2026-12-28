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
