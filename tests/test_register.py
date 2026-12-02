"""Deposit and debit register: unit tests for the math, route tests for the page."""
from datetime import date
from types import SimpleNamespace

import pytest

from app.services.register import RegisterError, dollars, running_balance, summary, to_cents


# ---------- money parsing and math ----------
@pytest.mark.parametrize("text, cents", [("25", 2500), ("25.9", 2590), ("25.99", 2599),
                                         ("$1,234.50", 123450), ("0.01", 1)])
def test_to_cents_accepts_normal_amounts(text, cents):
    assert to_cents(text) == cents


@pytest.mark.parametrize("text", ["", "abc", "-5", "0", "1.999", "12..3"])
def test_to_cents_rejects_bad_amounts(text):
    with pytest.raises(RegisterError):
        to_cents(text)


def test_cents_do_not_pick_up_float_errors():
    assert 0.10 + 0.20 != 0.30                      # the float problem
    assert to_cents("0.10") + to_cents("0.20") == to_cents("0.30")   # integer cents are exact


def test_dollars_formatting():
    assert dollars(123450) == "$1,234.50"
    assert dollars(-500) == "-$5.00"


def t(i, kind, cents, day):
    return SimpleNamespace(id=i, kind=kind, amount_cents=cents, txn_date=date(2026, 12, day))


def test_running_balance_adds_deposits_and_subtracts_debits():
    txns = [t(1, "deposit", 250000, 1), t(2, "debit", 12575, 2), t(3, "debit", 4999, 3)]
    rows = running_balance(txns)
    assert [r.balance_cents for r in rows] == [232426, 237425, 250000]   # newest first
    assert summary(txns) == {"deposits": 250000, "debits": 17574, "balance": 232426}


# ---------- the page ----------
def login(client):
    client.post("/register", data={"username": "jason", "password": "password123"})
    client.post("/login", data={"username": "jason", "password": "password123"})


def test_register_requires_login(client):
    r = client.get("/transactions/")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_deposit_then_debit_updates_balance(client):
    login(client)
    r = client.post("/transactions/add", data={"kind": "deposit", "amount": "2,500.00",
                                               "description": "Mid-month pay", "category": "Pay",
                                               "txn_date": "2026-12-01"}, follow_redirects=True)
    assert b"Deposit of $2,500.00 saved. New balance: $2,500.00." in r.data
    r = client.post("/transactions/add", data={"kind": "debit", "amount": "125.75",
                                               "description": "Commissary", "category": "Groceries",
                                               "txn_date": "2026-12-02"}, follow_redirects=True)
    assert b"Debit of $125.75 saved. New balance: $2,374.25." in r.data
    assert b'id="balance">$2,374.25' in r.data
    assert b"$2,374.25" in client.get("/dashboard").data


def test_bad_amount_is_rejected_and_nothing_saved(client):
    login(client)
    r = client.post("/transactions/add", data={"kind": "debit", "amount": "ten dollars",
                                               "description": "Gas"}, follow_redirects=True)
    assert b"Enter an amount like 25 or 25.99." in r.data
    assert b"No transactions yet" in r.data


def test_delete_transaction(client):
    login(client)
    client.post("/transactions/add", data={"kind": "deposit", "amount": "100", "description": "Refund"})
    r = client.post("/transactions/1/delete", follow_redirects=True)
    assert b"Deleted Refund." in r.data and b'id="balance">$0.00' in r.data


def test_users_cannot_see_or_delete_each_others_transactions(client):
    login(client)
    client.post("/transactions/add", data={"kind": "deposit", "amount": "100", "description": "Secret pay"})
    client.get("/logout")
    client.post("/register", data={"username": "other", "password": "password123"})
    client.post("/login", data={"username": "other", "password": "password123"})
    assert b"Secret pay" not in client.get("/transactions/").data
    r = client.post("/transactions/1/delete", follow_redirects=True)
    assert b"Transaction not found." in r.data
