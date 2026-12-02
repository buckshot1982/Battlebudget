"""Load sample data for a demo:  python seed_demo.py

Creates the login  demo / password123  with sample debts and a $500 extra
payment, so the snowball plan has something to show. Safe to run again:
it deletes the old demo user first. Sample numbers only, not real accounts.
"""
from decimal import Decimal as D

from app import create_app
from app.extensions import db
from app.models import Debt, User

SAMPLE_DEBTS = [
    # name,           balance,  APR,    payment, due, note
    ("Store Card",    "556.17", "24.99", "25.00", 3, None),
    ("Visa",          "3475.28", "22.90", "95.00", 15, None),
    ("Car Loan",      "9692.48", "6.50", "397.40", 7, None),
    ("Personal Loan", "6682.69", "18.99", "176.00", 15, None),
    ("TSP Loan",      "2439.36", None,    "146.90", 1, "Payroll deduction"),
    ("Phone Plan",    None,      None,    "40.00", 20, "Balance not checked yet"),
]

app = create_app()
with app.app_context():
    old = User.query.filter_by(username="demo").first()
    if old:
        Debt.query.filter_by(user_id=old.id).delete()
        db.session.delete(old)
        db.session.commit()

    user = User(username="demo", payoff_method="snowball", extra_payment=D("500"))
    user.set_password("password123")
    db.session.add(user)
    db.session.flush()
    for name, bal, apr, pay, due, note in SAMPLE_DEBTS:
        db.session.add(Debt(user_id=user.id, name=name,
                            balance=D(bal) if bal else None, start_balance=D(bal) if bal else None,
                            apr=D(apr) if apr else D("0"), min_payment=D(pay), due_day=due, note=note))
    # Show some progress on the first card
    db.session.flush()
    Debt.query.filter_by(user_id=user.id, name="Store Card").first().balance = D("300.00")
    db.session.commit()
    print("Demo data loaded. Log in as  demo / password123")
