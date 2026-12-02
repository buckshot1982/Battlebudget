"""Savings and TSP goal tracker (placeholder, built out later in the schedule)."""
from decimal import Decimal


def progress_percent(current, target):
    """Percent of a goal reached, capped at 100."""
    if not target or Decimal(str(target)) <= 0:
        return 0
    return min(100, round(Decimal(str(current)) / Decimal(str(target)) * 100))
