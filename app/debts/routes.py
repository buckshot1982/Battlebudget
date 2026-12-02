"""Debts controller: add, edit, and delete debts, and show the snowball plan."""
from decimal import Decimal, InvalidOperation

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Debt
from ..services.debt_payoff import METHODS, PayoffError, month_to_date, plan_payoff

bp = Blueprint("debts", __name__)


def _money(field, required=False):
    """Read a dollar amount from the form. Blank returns None unless required."""
    raw = (request.form.get(field) or "").replace("$", "").replace(",", "").strip()
    if raw == "":
        if required:
            raise ValueError(f"{field.replace('_', ' ').capitalize()} is required.")
        return None
    try:
        value = Decimal(raw).quantize(Decimal("0.01"))
    except InvalidOperation:
        raise ValueError(f"{field.replace('_', ' ').capitalize()} must be a number.")
    if value < 0:
        raise ValueError(f"{field.replace('_', ' ').capitalize()} cannot be negative.")
    return value


def _fill(debt):
    """Copy form values onto a Debt. Raises ValueError with a friendly message."""
    name = (request.form.get("name") or "").strip()
    if not name:
        raise ValueError("Debt name is required.")
    # The plan tracks debts by name, so each name must be unique for this user
    if any(d.name.lower() == name.lower() and d.id != debt.id for d in current_user.debts):
        raise ValueError(f"You already have a debt named {name}.")
    debt.name = name[:80]
    debt.balance = _money("balance")
    debt.apr = _money("apr") or Decimal("0")
    debt.min_payment = _money("min_payment", required=True)
    due = (request.form.get("due_day") or "").strip()
    if due and not (due.isdigit() and 1 <= int(due) <= 31):
        raise ValueError("Due day must be 1 to 31.")
    debt.due_day = int(due) if due else None
    debt.note = (request.form.get("note") or "").strip()[:120] or None
    # Remember the starting balance the first time one is entered, for the % paid bar
    if debt.balance is not None and (debt.start_balance is None or debt.balance > debt.start_balance):
        debt.start_balance = debt.balance


def _own_debt(debt_id):
    debt = db.session.get(Debt, debt_id)
    if debt is None or debt.user_id != current_user.id:
        return None
    return debt


def build_plans(user):
    """Return (plan, other_plan, minimum_only_plan) for the user's settings.

    other_plan is the opposite method, so the page can compare them.
    minimum_only_plan shows what happens with no extra, to show interest saved.
    """
    if not user.debts:
        return None, None, None
    method = user.payoff_method if user.payoff_method in METHODS else "snowball"
    other = "avalanche" if method == "snowball" else "snowball"
    extra = user.extra_payment or Decimal("0")
    plan = plan_payoff(user.debts, extra, method)
    try:
        other_plan = plan_payoff(user.debts, extra, other)
    except PayoffError:
        other_plan = None
    try:
        min_plan = plan_payoff(user.debts, 0, method) if extra > 0 else None
    except PayoffError:
        min_plan = None   # minimums alone never pay it off within 50 years
    return plan, other_plan, min_plan


@bp.route("/")
@login_required
def index():
    plan = other_plan = min_plan = None
    try:
        plan, other_plan, min_plan = build_plans(current_user)
    except PayoffError as err:
        flash(str(err), "warning")

    debts = list(current_user.debts)
    if plan:
        # Show debts in attack order, then paid-off ones, then unknown balances
        rank = {name: i for i, name in enumerate(plan.order)}
        debts.sort(key=lambda d: (
            2 if d.balance is None else (1 if d.is_paid_off else 0),
            rank.get(d.name, 999),
        ))
    total = sum((d.balance or 0) for d in debts)
    total_min = sum((d.min_payment for d in debts if d.balance is not None and not d.is_paid_off), Decimal("0"))
    return render_template("debts/index.html", debts=debts, plan=plan, other_plan=other_plan,
                           min_plan=min_plan, total=total, total_min=total_min,
                           month_to_date=month_to_date)


@bp.route("/settings", methods=["POST"])
@login_required
def settings():
    method = request.form.get("payoff_method", current_user.payoff_method)
    if method in METHODS:
        current_user.payoff_method = method
    if "extra_payment" in request.form:
        try:
            current_user.extra_payment = _money("extra_payment") or Decimal("0")
        except ValueError as err:
            flash(str(err), "danger")
            return redirect(url_for("debts.index"))
    db.session.commit()
    return redirect(url_for("debts.index"))


@bp.route("/add", methods=["POST"])
@login_required
def add():
    debt = Debt(user_id=current_user.id)
    try:
        _fill(debt)
    except ValueError as err:
        flash(str(err), "danger")
        return redirect(url_for("debts.index"))
    db.session.add(debt)
    db.session.commit()
    flash(f"Added {debt.name}.", "success")
    return redirect(url_for("debts.index"))


@bp.route("/<int:debt_id>/edit", methods=["GET", "POST"])
@login_required
def edit(debt_id):
    debt = _own_debt(debt_id)
    if debt is None:
        flash("Debt not found.", "danger")
        return redirect(url_for("debts.index"))
    if request.method == "POST":
        try:
            _fill(debt)
        except ValueError as err:
            db.session.rollback()
            flash(str(err), "danger")
            return redirect(url_for("debts.edit", debt_id=debt_id))
        db.session.commit()
        flash(f"Updated {debt.name}.", "success")
        return redirect(url_for("debts.index"))
    return render_template("debts/edit.html", debt=debt)


@bp.route("/<int:debt_id>/delete", methods=["POST"])
@login_required
def delete(debt_id):
    debt = _own_debt(debt_id)
    if debt is not None:
        db.session.delete(debt)
        db.session.commit()
        flash(f"Deleted {debt.name}.", "success")
    return redirect(url_for("debts.index"))
