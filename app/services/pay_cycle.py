"""Pay Cycle Engine.

Military members are paid on the 1st and the 15th of each month. When a payday
lands on a weekend or a federal holiday, pay posts on the business day before.
This module works out the real paydays and which pay period a date falls in.
"""
from datetime import date, timedelta


def _nth_weekday(year, month, weekday, n):
    """nth weekday of a month. weekday: Monday=0. n=-1 means the last one."""
    if n > 0:
        d = date(year, month, 1)
        d += timedelta(days=(weekday - d.weekday()) % 7)
        return d + timedelta(weeks=n - 1)
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    d = nxt - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def _observed(d):
    """Saturday holidays are observed Friday, Sunday holidays are observed Monday."""
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def federal_holidays(year):
    """Observed U.S. federal holidays that land in this calendar year."""
    days = [
        _observed(date(year, 1, 1)),        # New Year's Day
        _nth_weekday(year, 1, 0, 3),        # Martin Luther King Jr. Day
        _nth_weekday(year, 2, 0, 3),        # Washington's Birthday
        _nth_weekday(year, 5, 0, -1),       # Memorial Day
        _observed(date(year, 6, 19)),       # Juneteenth
        _observed(date(year, 7, 4)),        # Independence Day
        _nth_weekday(year, 9, 0, 1),        # Labor Day
        _nth_weekday(year, 10, 0, 2),       # Columbus Day
        _observed(date(year, 11, 11)),      # Veterans Day
        _nth_weekday(year, 11, 3, 4),       # Thanksgiving
        _observed(date(year, 12, 25)),      # Christmas
    ]
    # Next year's New Year's Day can be observed on Dec 31 of this year
    nyd_next = _observed(date(year + 1, 1, 1))
    if nyd_next.year == year:
        days.append(nyd_next)
    return {d for d in days if d.year == year}


def is_business_day(d):
    return d.weekday() < 5 and d not in federal_holidays(d.year)


def adjust_payday(d):
    """Move a scheduled payday back to the closest business day."""
    while not is_business_day(d):
        d -= timedelta(days=1)
    return d


def paydays_for_month(year, month):
    """Return (end_of_month_pay, mid_month_pay) actual dates for a month.

    The '1st' payday covers the prior month's second half; the '15th' covers the first half.
    """
    return adjust_payday(date(year, month, 1)), adjust_payday(date(year, month, 15))


def next_paydays(start, count=4):
    """The next `count` actual paydays on or after `start`, as (date, label) pairs."""
    results = []
    year, month = start.year, start.month
    while len(results) < count:
        first, fifteenth = paydays_for_month(year, month)
        for d, label in ((first, "End-of-month pay"), (fifteenth, "Mid-month pay")):
            if d >= start and len(results) < count:
                results.append((d, label))
        month += 1
        if month > 12:
            month, year = 1, year + 1
    results.sort()
    return results


def current_pay_period(today):
    """'mid' from the 15th payday to month end, else 'end' (funded by the 1st payday)."""
    _, mid = paydays_for_month(today.year, today.month)
    return "mid" if today >= mid else "end"
