"""Pages for security-office staff: dashboard, approve/reject claims, complete handovers."""
from flask import Blueprint, flash, redirect, render_template, request, url_for

from . import repository as repo
from .auth import staff_required

bp = Blueprint("staff", __name__, url_prefix="/staff")


def back():
    """Go back to the page the button was on (only pages of this site), else the Admin page."""
    target = request.form.get("next", "")
    if target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return redirect(target)
    return redirect(url_for("staff.dashboard"))


@bp.route("/")
@staff_required
def dashboard():
    items = repo.all_items()
    in_claim = {i["id"] for i in items if repo.has_active_match(i["id"])}
    return render_template("staff/dashboard.html", stats=repo.stats(), claims=repo.claims_waiting(),
                           items=items, in_claim=in_claim)


@bp.route("/item/<int:item_id>/found", methods=("POST",))
@staff_required
def mark_found(item_id):
    try:
        email = repo.mark_found(item_id)
        flash(f"Marked as found. An e-mail was sent to the owner ({email}).")
    except repo.FlowError as e:
        flash(str(e), "error")
    return back()


@bp.route("/item/<int:item_id>/received", methods=("POST",))
@staff_required
def mark_received(item_id):
    try:
        repo.mark_received(item_id)
        flash("Marked as received by the owner.")
    except repo.FlowError as e:
        flash(str(e), "error")
    return back()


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
