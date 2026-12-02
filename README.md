# BattleBudget

A budgeting web app built for military pay: an account register for deposits and debits,
1st and 15th paydays, bill reminders,
a snowball/avalanche debt payoff planner, and savings/TSP goals. Manual entry only.

## Stack
Python 3.14, Flask 3, Flask-SQLAlchemy, Flask-Login, SQLite, Jinja2, Bootstrap 5, pytest.

## Run it (VS Code, no activation needed)
1. Install Python 3.14 from python.org (check "Add python.exe to PATH") and the VS Code Python extension.
2. File > Open Folder > pick this `battlebudget` folder.
3. Ctrl+Shift+P > "Python: Create Environment" > Venv > check `requirements.txt`.
   VS Code builds the environment and installs everything.
4. Open `run.py` and click the Run Python File button (play arrow, top right).
5. Go to http://127.0.0.1:5000 and register an account.
6. Optional demo data: in the VS Code terminal run `python seed_demo.py`, then log in as `demo` / `password123`.

## Run the tests
Click the beaker (Testing) icon > Configure Python Tests > pytest > `tests` folder > Run All Tests.

## Layout
```
app/
  __init__.py        create_app() factory, registers blueprints
  extensions.py      db + login_manager
  models.py          User, PayProfile, Bill, Debt, SavingsGoal, Transaction
  auth/ main/ register/ bills/ debts/ goals/   controllers (Flask blueprints)
  services/          business logic, no Flask imports
    pay_cycle.py     PayCycleEngine     (done)
    debt_payoff.py   DebtPayoffCalculator: snowball + avalanche (done)
    register.py      Deposits, debits, running balance in whole cents (done)
    reminders.py     ReminderService    (done)
    savings.py       SavingsTracker     (placeholder)
  templates/  static/
tests/               pytest unit + route tests
docs/uml/            draw.io source files and PNG exports
```
