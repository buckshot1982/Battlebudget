"""Savings and TSP goals controller (placeholder: Week 4)."""
from flask import Blueprint, render_template
from flask_login import current_user, login_required

bp = Blueprint("goals", __name__)


@bp.route("/")
@login_required
def index():
    return render_template("goals/index.html", goals=current_user.goals)
