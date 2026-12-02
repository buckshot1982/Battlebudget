"""End-to-end checks for the Debts page and the snowball settings."""


def login(client):
    client.post("/register", data={"username": "jason", "password": "password123"})
    client.post("/login", data={"username": "jason", "password": "password123"})


def add(client, name, balance, apr, pay):
    return client.post("/debts/add", data={"name": name, "balance": balance, "apr": apr,
                                           "min_payment": pay, "due_day": "15"}, follow_redirects=True)


def test_add_debts_and_see_snowball_target(client):
    login(client)
    add(client, "OneMain Loan", "9692.48", "35.99", "397.40")
    r = add(client, "Quicksilver", "556.17", "4", "25")
    assert b"Current target" in r.data
    page = r.data.decode()
    target_block = page[page.index("Current target"):page.index("Current target") + 200]
    assert "Quicksilver" in target_block   # smallest balance is the target
    assert "Snowball" in page


def test_switch_to_avalanche_changes_target(client):
    login(client)
    add(client, "OneMain Loan", "9692.48", "35.99", "397.40")
    add(client, "Quicksilver", "556.17", "4", "25")
    r = client.post("/debts/settings", data={"payoff_method": "avalanche"}, follow_redirects=True)
    page = r.data.decode()
    target_block = page[page.index("Current target"):page.index("Current target") + 200]
    assert "OneMain Loan" in target_block


def test_extra_payment_saves_and_shortens_plan(client):
    login(client)
    add(client, "Visa", "3500", "22.9", "90")
    slow = client.get("/debts/").data.decode()
    client.post("/debts/settings", data={"extra_payment": "500"})
    fast = client.get("/debts/").data.decode()
    assert 'value="500.00"' in fast
    assert "vs. minimums only" in fast and "vs. minimums only" not in slow


def test_bad_input_is_rejected_and_duplicate_names_blocked(client):
    login(client)
    assert b"must be a number" in add(client, "Visa", "abc", "22", "90").data
    add(client, "Visa", "3500", "22.9", "90")
    assert b"already have a debt named" in add(client, "visa", "100", "1", "10").data


def test_edit_and_delete(client):
    login(client)
    add(client, "Visa", "3500", "22.9", "90")
    r = client.post("/debts/1/edit", data={"name": "Visa", "balance": "0", "apr": "22.9",
                                           "min_payment": "90"}, follow_redirects=True)
    assert b"Debt free!" in r.data
    r = client.post("/debts/1/delete", follow_redirects=True)
    assert b"No debts yet" in r.data
