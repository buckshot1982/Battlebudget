from decimal import Decimal

import pytest

from app.services.debt_payoff import DebtInput, PayoffError, avalanche_order, plan_avalanche


def debts():
    return [
        DebtInput("Car loan", Decimal("8000"), Decimal("6.5"), Decimal("250")),
        DebtInput("Store card", Decimal("1200"), Decimal("29.99"), Decimal("40")),
        DebtInput("Visa", Decimal("3500"), Decimal("22.9"), Decimal("90")),
    ]


def test_avalanche_orders_by_highest_apr():
    assert [d.name for d in avalanche_order(debts())] == ["Store card", "Visa", "Car loan"]


def test_highest_apr_is_paid_off_first():
    plan = plan_avalanche(debts(), Decimal("700"))
    assert plan.payoff_order[0][0] == "Store card"
    assert plan.schedule[-1]["balances"] == {"Store card": 0, "Visa": 0, "Car loan": 0}


def test_extra_money_shortens_the_plan():
    slow = plan_avalanche(debts(), Decimal("380"))
    fast = plan_avalanche(debts(), Decimal("800"))
    assert fast.months < slow.months
    assert fast.total_interest < slow.total_interest


def test_budget_below_minimums_is_rejected():
    with pytest.raises(PayoffError):
        plan_avalanche(debts(), Decimal("300"))


def test_empty_list_is_rejected():
    with pytest.raises(PayoffError):
        plan_avalanche([], Decimal("500"))


# ---------------- Snowball ----------------
from types import SimpleNamespace  # noqa: E402

from app.services.debt_payoff import month_to_date, plan_payoff, plan_snowball, snowball_order  # noqa: E402
from datetime import date  # noqa: E402


def test_snowball_orders_by_smallest_balance():
    assert [d.name for d in snowball_order(debts())] == ["Store card", "Visa", "Car loan"]


def test_snowball_pays_smallest_first_even_with_lower_apr():
    mix = [
        DebtInput("Big high APR", Decimal("5000"), Decimal("29.99"), Decimal("150")),
        DebtInput("Small low APR", Decimal("500"), Decimal("4"), Decimal("25")),
    ]
    assert plan_snowball(mix, Decimal("400")).payoff_order[0][0] == "Small low APR"
    assert plan_avalanche(mix, Decimal("400")).payoff_order[0][0] == "Big high APR"


def test_paid_off_minimum_rolls_into_next_debt():
    plan = plan_payoff(debts(), Decimal("100"), "snowball")
    first_done = plan.payoff_order[0][1]
    after = plan.schedule[first_done]            # the month after the first payoff
    assert after["paid"] == plan.monthly_budget  # full budget still used, nothing lost
    assert after["target"] == "Visa"


def test_extra_is_added_on_top_of_minimums():
    plan = plan_payoff(debts(), Decimal("100"), "snowball")
    assert plan.monthly_budget == Decimal("480")   # 250 + 40 + 90 + 100


def test_unknown_balance_and_missing_apr_are_handled():
    rows = [
        SimpleNamespace(name="TSP Loan", balance=Decimal("2439.36"), apr=None, min_payment=Decimal("146.90")),
        SimpleNamespace(name="GameStop Pro", balance=None, apr=None, min_payment=Decimal("0")),
    ]
    plan = plan_payoff(rows, Decimal("0"))
    assert plan.unknown == ["GameStop Pro"]
    assert plan.total_interest == 0
    assert plan.months == 17


def test_month_to_date_rolls_over_the_year():
    assert month_to_date(2, date(2026, 11, 25)) == date(2027, 1, 1)
