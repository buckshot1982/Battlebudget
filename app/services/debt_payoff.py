"""Debt Payoff Calculator: snowball (default) or avalanche.

How the plan works, month by month:
  1. Interest is added to every open balance.
  2. Every debt gets its minimum payment.
  3. The extra money goes to the current target debt.
       Snowball  = smallest balance first (quick wins).
       Avalanche = highest APR first (least interest).
  4. When a debt hits zero, its minimum payment "rolls" into the extra money
     for the next debt. That rollover is what makes the snowball grow.

The monthly budget stays the same the whole time: total minimums + extra.
Debts with no balance entered are left out of the plan and listed as unknown.
"""
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

MAX_MONTHS = 600  # 50-year safety cap so a bad plan can never loop forever
CENT = Decimal("0.01")
ZERO = Decimal("0")
METHODS = ("snowball", "avalanche")


class PayoffError(ValueError):
    """Raised when the inputs cannot produce a valid plan."""


@dataclass
class DebtInput:
    name: str
    balance: Decimal
    apr: Decimal          # percent, e.g. Decimal("24.99")
    min_payment: Decimal


@dataclass
class PayoffResult:
    months: int
    total_interest: Decimal
    total_paid: Decimal
    method: str = "avalanche"
    monthly_budget: Decimal = ZERO
    payoff_order: list = field(default_factory=list)   # [(name, month_paid_off)]
    schedule: list = field(default_factory=list)       # one dict per month
    order: list = field(default_factory=list)          # names in attack order
    unknown: list = field(default_factory=list)        # names with no balance entered

    @property
    def target(self):
        """The debt the extra money goes to right now."""
        return self.order[0] if self.order else None

    def payoff_month(self, name):
        for n, m in self.payoff_order:
            if n == name:
                return m
        return None


def _money(x):
    return Decimal(str(x if x is not None else 0)).quantize(CENT, rounding=ROUND_HALF_UP)


def _clean(debts):
    """Copy any debt-like objects into DebtInput. Missing APR counts as 0%."""
    return [DebtInput(d.name, _money(d.balance), Decimal(str(d.apr or 0)), _money(d.min_payment))
            for d in debts]


def validate(debts, monthly_budget):
    if not debts:
        raise PayoffError("Add at least one debt.")
    for d in debts:
        if d.balance < 0 or d.apr < 0 or d.min_payment < 0:
            raise PayoffError(f"{d.name}: values cannot be negative.")
    total_min = sum(d.min_payment for d in debts)
    if monthly_budget < total_min:
        raise PayoffError(
            f"Monthly budget ${monthly_budget} is less than the total minimums ${total_min}."
        )


def snowball_order(debts):
    """Smallest balance first. Ties go to the higher APR."""
    return sorted(debts, key=lambda d: (d.balance, -d.apr))


def avalanche_order(debts):
    """Highest APR first. Ties go to the smaller balance so it clears sooner."""
    return sorted(debts, key=lambda d: (-d.apr, d.balance))


def order_debts(debts, method):
    if method not in METHODS:
        raise PayoffError(f"Unknown payoff method: {method}")
    return snowball_order(debts) if method == "snowball" else avalanche_order(debts)


def _run(debts, monthly_budget, method):
    monthly_budget = _money(monthly_budget)
    debts = _clean(debts)
    validate(debts, monthly_budget)

    ordered = order_debts(debts, method)
    balances = {d.name: d.balance for d in ordered}
    result = PayoffResult(months=0, total_interest=ZERO, total_paid=ZERO, method=method,
                          monthly_budget=monthly_budget,
                          order=[d.name for d in ordered if d.balance > 0])
    finished = {d.name for d in ordered if d.balance == 0}

    month = 0
    while any(b > 0 for b in balances.values()):
        month += 1
        if month > MAX_MONTHS:
            raise PayoffError("Plan runs past 50 years. Raise the extra payment or check the APRs.")

        # 1) Interest accrues on every open balance
        interest_this_month = ZERO
        for d in ordered:
            if balances[d.name] > 0:
                interest = _money(balances[d.name] * d.apr / Decimal("1200"))
                balances[d.name] += interest
                interest_this_month += interest

        # 2) Pay minimums (never more than what is owed)
        available = monthly_budget
        payments = {}
        for d in ordered:
            pay = min(d.min_payment, balances[d.name])
            balances[d.name] -= pay
            payments[d.name] = pay
            available -= pay

        # 3) Everything left (extra + freed-up minimums) goes down the list in order
        target = None
        for d in ordered:
            if available <= 0:
                break
            if balances[d.name] > 0:
                target = target or d.name
                extra = min(available, balances[d.name])
                balances[d.name] -= extra
                payments[d.name] += extra
                available -= extra

        # 4) Record debts that reached zero this month
        for d in ordered:
            if balances[d.name] == 0 and d.name not in finished:
                finished.add(d.name)
                result.payoff_order.append((d.name, month))

        paid = sum(payments.values())
        result.total_interest += interest_this_month
        result.total_paid += paid
        result.schedule.append({
            "month": month,
            "target": target,
            "interest": interest_this_month,
            "paid": paid,
            "payments": payments,
            "balances": dict(balances),
            "remaining": sum(balances.values()),
        })

    result.months = month
    return result


def plan_payoff(debts, extra, method="snowball"):
    """Build a plan from the user's debts and their extra dollars per month.

    Budget = every minimum payment + extra. Debts with a balance of None
    (not entered yet) are skipped and returned in result.unknown.
    """
    debts = list(debts)
    unknown = [d.name for d in debts if d.balance is None]
    known = [d for d in debts if d.balance is not None]
    if not known:
        raise PayoffError("Add at least one debt with a balance.")
    open_debts = [d for d in known if _money(d.balance) > 0]
    budget = sum((_money(d.min_payment) for d in open_debts), ZERO) + _money(extra)
    if _money(extra) < 0:
        raise PayoffError("Extra payment cannot be negative.")
    if not open_debts:
        result = PayoffResult(months=0, total_interest=ZERO, total_paid=ZERO, method=method)
    else:
        result = _run(open_debts, budget, method)
    result.unknown = unknown
    return result


def plan_snowball(debts, monthly_budget):
    """Month-by-month snowball plan for a fixed monthly budget."""
    return _run(debts, monthly_budget, "snowball")


def plan_avalanche(debts, monthly_budget):
    """Month-by-month avalanche plan for a fixed monthly budget."""
    return _run(debts, monthly_budget, "avalanche")


def month_to_date(month_number, start=None):
    """Month 1 = next month. Returns the first day of that calendar month."""
    start = start or date.today()
    total = start.year * 12 + (start.month - 1) + month_number
    return date(total // 12, total % 12 + 1, 1)
