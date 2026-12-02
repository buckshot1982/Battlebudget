"""Account register: turns deposits and debits into a running balance.

All math is done in whole cents (integers), so balances never pick up
floating-point rounding errors.
"""
import re
from dataclasses import dataclass

KINDS = ("deposit", "debit")
MAX_CENTS = 100_000_000_00   # $100 million cap to catch typos
_MONEY = re.compile(r"^\d+(\.\d{1,2})?$")


class RegisterError(ValueError):
    """Bad input for a transaction."""


def to_cents(text):
    """'1,234.5' -> 123450. Rejects blanks, letters, negatives, and 3+ decimals."""
    raw = (text or "").replace("$", "").replace(",", "").strip()
    if not _MONEY.match(raw):
        raise RegisterError("Enter an amount like 25 or 25.99.")
    dollars, _, cents = raw.partition(".")
    value = int(dollars) * 100 + int((cents + "00")[:2])
    if value <= 0:
        raise RegisterError("Amount must be more than $0.00.")
    if value > MAX_CENTS:
        raise RegisterError("Amount is too large.")
    return value


def dollars(cents):
    """123450 -> '$1,234.50' and -500 -> '-$5.00'."""
    sign = "-" if cents < 0 else ""
    cents = abs(cents)
    return f"{sign}${cents // 100:,}.{cents % 100:02d}"


@dataclass
class RegisterRow:
    txn: object
    balance_cents: int   # balance right after this transaction


def running_balance(transactions):
    """Oldest first, add deposits and subtract debits. Returns rows newest first."""
    ordered = sorted(transactions, key=lambda t: (t.txn_date, t.id or 0))
    balance, rows = 0, []
    for t in ordered:
        balance += t.amount_cents if t.kind == "deposit" else -t.amount_cents
        rows.append(RegisterRow(t, balance))
    return list(reversed(rows))


def summary(transactions):
    deposits = sum(t.amount_cents for t in transactions if t.kind == "deposit")
    debits = sum(t.amount_cents for t in transactions if t.kind == "debit")
    return {"deposits": deposits, "debits": debits, "balance": deposits - debits}
