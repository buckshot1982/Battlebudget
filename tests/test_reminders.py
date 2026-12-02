from datetime import date
from types import SimpleNamespace as Bill

from app.services.reminders import bill_alerts, due_date_for_month


def test_short_month_due_day():
    assert due_date_for_month(31, 2027, 2) == date(2027, 2, 28)


def test_alerts_overdue_and_due_soon():
    bills = [
        Bill(name="Rent", amount=1500, due_day=1, is_paid=False),
        Bill(name="Phone", amount=90, due_day=7, is_paid=False),
        Bill(name="Gym", amount=30, due_day=20, is_paid=False),
        Bill(name="Car", amount=250, due_day=5, is_paid=True),
    ]
    alerts = bill_alerts(bills, date(2026, 11, 4), window_days=5)
    assert [(a["name"], a["status"]) for a in alerts] == [("Rent", "overdue"), ("Phone", "due_soon")]
