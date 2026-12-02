"""Pages for security-office staff: dashboard, approve/reject claims, complete handovers."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from . import repository as repo
from .auth import staff_required

bp = Blueprint("staff", __name__, url_prefix="/staff")


@bp.route("/")
@staff_required
def dashboard():
    return render_template("staff/dashboard.html", stats=repo.stats(), claims=repo.claims_waiting(),
                           items=repo.all_items())


@bp.route("/match/<int:match_id>/approve", methods=("POST",))
@staff_required
def approve(match_id):
    try:
        repo.approve(match_id)
        flash("Claim approved. The owner can now see their handover code.")
    except repo.FlowError as e:
        flash(str(e), "error")
    return redirect(url_for("staff.dashboard"))


@bp.route("/match/<int:match_id>/reject", methods=("POST",))
@staff_required
def reject(match_id):
    try:
        repo.reject(match_id)
        flash("Claim rejected.")
    except repo.FlowError as e:
        flash(str(e), "error")
    return redirect(url_for("staff.dashboard"))


@bp.route("/match/<int:match_id>/handover", methods=("POST",))
@staff_required
def handover(match_id):
    try:
        repo.complete_handover(match_id, request.form.get("code", ""))
        flash("Handover complete. The item is marked as returned.")
    except repo.FlowError as e:
        flash(str(e), "error")
    return redirect(url_for("staff.dashboard"))
