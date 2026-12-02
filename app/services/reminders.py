"""Reminder component: flags bills that are overdue or due soon."""
import calendar
from datetime import date


def due_date_for_month(due_day, year, month):
    """A due day of 31 in a 30-day month becomes the 30th, and so on."""
    last = calendar.monthrange(year, month)[1]
    return date(year, month, min(due_day, last))


def bill_alerts(bills, today, window_days=5):
    """Return alerts for unpaid bills, sorted soonest first.

    bills: objects with name, amount, due_day, is_paid
    status is "overdue" or "due_soon".
    """
    alerts = []
    for bill in bills:
        if bill.is_paid:
            continue
        due = due_date_for_month(bill.due_day, today.year, today.month)
        days_left = (due - today).days
        if days_left < 0:
            status = "overdue"
        elif days_left <= window_days:
            status = "due_soon"
        else:
            continue
        alerts.append({"name": bill.name, "amount": bill.amount, "due_date": due,
                       "days_left": days_left, "status": status})
    return sorted(alerts, key=lambda a: a["days_left"])
