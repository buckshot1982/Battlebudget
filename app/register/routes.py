"""Register controller: add a deposit or a debit and see the running balance."""
from datetime import date

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from ..extensions import db
from ..models import Transaction
from ..services.register import KINDS, RegisterError, dollars, running_balance, summary, to_cents

bp = Blueprint("register", __name__)

CATEGORIES = ["Pay", "Bills", "Debt payment", "Groceries", "Gas", "Dining out",
              "Shopping", "Savings", "Transfer", "Other"]


@bp.route("/")
@login_required
def index():
    txns = current_user.transactions
    return render_template("register/index.html", rows=running_balance(txns), totals=summary(txns),
                           categories=CATEGORIES, today=date.today().isoformat(), dollars=dollars)


@bp.route("/add", methods=["POST"])
@login_required
def add():
    kind = request.form.get("kind", "")
    try:
        if kind not in KINDS:
            raise RegisterError("Choose Deposit or Debit.")
        amount = to_cents(request.form.get("amount"))
        description = (request.form.get("description") or "").strip()
        if not description:
            raise RegisterError("Add a short description, like 'Mid-month pay' or 'Commissary'.")
        try:
            when = date.fromisoformat(request.form.get("txn_date") or date.today().isoformat())
        except ValueError:
            raise RegisterError("Pick a valid date.")
    except RegisterError as err:
        flash(str(err), "danger")
        return redirect(url_for("register.index"))

    category = request.form.get("category") or None
    db.session.add(Transaction(user_id=current_user.id, kind=kind, amount_cents=amount,
                               description=description[:80], category=category, txn_date=when))
    db.session.commit()
    word = "Deposit" if kind == "deposit" else "Debit"
    flash(f"{word} of {dollars(amount)} saved. New balance: {dollars(summary(current_user.transactions)['balance'])}.",
          "success")
    return redirect(url_for("register.index"))


@bp.route("/<int:txn_id>/delete", methods=["POST"])
@login_required
def delete(txn_id):
    txn = db.session.get(Transaction, txn_id)
    if txn is None or txn.user_id != current_user.id:   # users can only delete their own
        flash("Transaction not found.", "danger")
    else:
        db.session.delete(txn)
        db.session.commit()
        flash(f"Deleted {txn.description}.", "success")
    return redirect(url_for("register.index"))
