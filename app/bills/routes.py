"""Bills controller (placeholder: full CRUD planned for Week 3)."""
from flask import Blueprint, render_template
from flask_login import current_user, login_required

bp = Blueprint("bills", __name__)


@bp.route("/")
@login_required
def index():
    return render_template("bills/index.html", bills=current_user.bills)

# TODO Week 3: add(), edit(bill_id), delete(bill_id), mark_paid(bill_id)
