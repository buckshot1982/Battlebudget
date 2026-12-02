"""Data layer: SQLAlchemy models stored in SQLite.

Only the Application Layer touches these models. Templates never query the database.
"""
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    # Debt plan settings (Debts page)
    payoff_method = db.Column(db.String(10), default="snowball", nullable=False)  # or "avalanche"
    extra_payment = db.Column(db.Numeric(10, 2), default=0, nullable=False)       # $ per month on top of minimums

    pay_profile = db.relationship("PayProfile", backref="user", uselist=False)
    bills = db.relationship("Bill", backref="user", lazy=True)
    debts = db.relationship("Debt", backref="user", lazy=True)
    goals = db.relationship("SavingsGoal", backref="user", lazy=True)
    transactions = db.relationship("Transaction", backref="user", lazy=True,
                                   cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


class PayProfile(db.Model):
    """Net pay split across the two military paydays, plus allotments."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    mid_month_net = db.Column(db.Numeric(10, 2), default=0)   # paid on the 15th
    end_month_net = db.Column(db.Numeric(10, 2), default=0)   # paid on the 1st
    allotments_total = db.Column(db.Numeric(10, 2), default=0)


class Bill(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    name = db.Column(db.String(80), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    due_day = db.Column(db.Integer, nullable=False)          # 1 to 31
    is_paid = db.Column(db.Boolean, default=False)           # reset each cycle
    pay_period = db.Column(db.String(10), default="mid")     # "mid" or "end"


class Debt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    name = db.Column(db.String(80), nullable=False)
    balance = db.Column(db.Numeric(10, 2), nullable=True)    # blank = not known yet; left out of the plan
    apr = db.Column(db.Numeric(5, 2), default=0)             # percent, e.g. 24.99; blank counts as 0
    min_payment = db.Column(db.Numeric(10, 2), nullable=False)
    due_day = db.Column(db.Integer, nullable=True)           # 1 to 31
    start_balance = db.Column(db.Numeric(10, 2), nullable=True)  # balance when first added, for % paid
    note = db.Column(db.String(120), nullable=True)

    @property
    def is_paid_off(self):
        return self.balance is not None and self.balance <= 0

    @property
    def percent_paid(self):
        if self.balance is None or not self.start_balance or self.start_balance <= 0:
            return None
        pct = 100 - (float(self.balance) / float(self.start_balance)) * 100
        return max(0, min(100, round(pct)))


class SavingsGoal(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    name = db.Column(db.String(80), nullable=False)          # e.g. "Emergency fund", "TSP"
    target_amount = db.Column(db.Numeric(10, 2), nullable=False)
    current_amount = db.Column(db.Numeric(10, 2), default=0)
    is_tsp = db.Column(db.Boolean, default=False)


class Transaction(db.Model):
    """One line in the account register: a deposit (money in) or a debit (money out).

    Money is stored as whole cents in an INTEGER column. SQLite saves DECIMAL as a
    floating-point number, where 0.10 + 0.20 = 0.30000000000000004. Whole cents
    never round wrong: 10 + 20 = 30.
    """
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    kind = db.Column(db.String(7), nullable=False)             # "deposit" or "debit"
    amount_cents = db.Column(db.Integer, nullable=False)       # always positive; kind sets the sign
    description = db.Column(db.String(80), nullable=False)
    category = db.Column(db.String(30), nullable=True)         # e.g. Pay, Groceries, Gas
    txn_date = db.Column(db.Date, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    __table_args__ = (
        db.CheckConstraint("kind IN ('deposit', 'debit')", name="ck_txn_kind"),
        db.CheckConstraint("amount_cents > 0", name="ck_txn_amount_positive"),
    )

    @property
    def signed_cents(self):
        return self.amount_cents if self.kind == "deposit" else -self.amount_cents
