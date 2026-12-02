"""Dashboard controller. Pulls from the Pay Cycle Engine, Reminder component,
Debt Payoff Calculator, and Savings tracker (see the sequence diagram)."""
from datetime import date

from flask import Blueprint, current_app, redirect, render_template, url_for
from flask_login import current_user, login_required

from ..services import pay_cycle, register, reminders, savings
from ..debts.routes import build_plans
from ..services.debt_payoff import PayoffError, month_to_date

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    return redirect(url_for("main.dashboard"))


@bp.route("/dashboard")
@login_required
def dashboard():
    today = date.today()
    window = current_app.config["REMINDER_WINDOW_DAYS"]

    paydays = pay_cycle.next_paydays(today, count=4)
    period = pay_cycle.current_pay_period(today)
    alerts = reminders.bill_alerts(current_user.bills, today, window)

    try:
        payoff = build_plans(current_user)[0]   # uses the method + extra $ from the Debts page
    except PayoffError:
        payoff = None

    txns = current_user.transactions
    register_rows = register.running_balance(txns)[:3]
    register_totals = register.summary(txns)

    goals = [(g, savings.progress_percent(g.current_amount, g.target_amount)) for g in current_user.goals]

    return render_template("main/dashboard.html", paydays=paydays, period=period,
                           alerts=alerts, payoff=payoff, goals=goals,
                           register_rows=register_rows, register_totals=register_totals,
                           dollars=register.dollars,
                           month_to_date=month_to_date)
