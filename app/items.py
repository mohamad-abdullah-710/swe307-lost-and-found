"""Pages for students: home, report lost/found items, search, my reports, claim a match."""
from datetime import date

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from . import repository as repo
from .auth import login_required

bp = Blueprint("items", __name__, url_prefix="/items")


QUICK_CATEGORIES = ["Phone", "Wallet", "Keys", "ID card", "Headphones", "Bag"]


def home():
    recent = repo.search_found()[:6]
    return render_template("index.html", recent=recent, stats=repo.stats(), quick=QUICK_CATEGORIES)


@bp.route("/report/<kind>", methods=("GET", "POST"))
@login_required
def report(kind):
    if kind not in ("lost", "found"):
        abort(404)
    # A quick button on the home page can pre-select the category (?category=Phone).
    preset = request.args.get("category", "")
    form = {"title": "", "category": preset if preset in repo.CATEGORIES else "", "color": "", "location": "",
            "event_date": date.today().isoformat(), "description": ""}
    if request.method == "POST":
        form = request.form
        error = None
        if not form.get("title", "").strip():
            error = "Give the item a short name, for example 'Black leather wallet'."
        elif form.get("category") not in repo.CATEGORIES:
            error = "Choose a category."
        elif form.get("color") not in repo.COLORS:
            error = "Choose a color."
        elif form.get("location") not in repo.LOCATIONS:
            error = "Choose where it was lost or found."
        else:
            try:
                day = date.fromisoformat(form.get("event_date", ""))
            except ValueError:
                day = None
            if day is None:
                error = "Enter a valid date."
            elif day > date.today():
                error = "The date cannot be in the future."
        if error is None:
            item_id = repo.create_item(kind, form["title"], form["category"], form["color"],
                                       form["location"], form["event_date"], form.get("description", ""),
                                       g.user["id"])
            if kind == "lost":
                flash("Lost item reported. We will show you any matching found items below.")
            else:
                flash("Thank you. Please bring the item to the security office at the main gate.")
            return redirect(url_for("items.detail", item_id=item_id))
        flash(error, "error")
    return render_template("items/report.html", kind=kind, form=form, today=date.today().isoformat(),
                           categories=repo.CATEGORIES, colors=repo.COLORS, locations=repo.LOCATIONS)


@bp.route("/<int:item_id>")
@login_required
def detail(item_id):
    item = repo.get_item(item_id)
    if item is None:
        abort(404)
    is_owner = item["reporter_id"] == g.user["id"]
    # Privacy (KVKK): lost reports are only visible to their reporter and to staff.
    if item["kind"] == "lost" and not is_owner and g.user["role"] != "staff":
        abort(403)
    matches = repo.matches_for_lost(item_id) if item["kind"] == "lost" else []
    in_claim = g.user["role"] == "staff" and repo.has_active_match(item_id)
    return render_template("items/detail.html", item=item, is_owner=is_owner, matches=matches,
                           in_claim=in_claim)


@bp.route("/search")
def search():
    query = request.args.get("q", "")
    category = request.args.get("category", "")
    results = repo.search_found(query, category)
    return render_template("items/search.html", results=results, q=query, category=category,
                           categories=repo.CATEGORIES)


@bp.route("/notifications")
@login_required
def notifications():
    notes = repo.notifications_for(g.user["id"])
    repo.mark_all_read(g.user["id"])
    return render_template("items/notifications.html", notes=notes)


@bp.route("/mine")
@login_required
def mine():
    return render_template("items/mine.html", items=repo.items_by_reporter(g.user["id"]))


@bp.route("/match/<int:match_id>/claim", methods=("POST",))
@login_required
def claim(match_id):
    match = repo.get_match(match_id)
    if match is None:
        abort(404)
    try:
        repo.claim(match_id, g.user["id"], request.form.get("proof", ""))
        flash("Claim sent. The security office will check your proof and give you a handover code.")
    except repo.FlowError as e:
        flash(str(e), "error")
    return redirect(url_for("items.detail", item_id=match["lost_id"]))


@bp.route("/match/<int:match_id>/not-mine", methods=("POST",))
@login_required
def not_mine(match_id):
    match = repo.get_match(match_id)
    if match is None:
        abort(404)
    if repo.get_item(match["lost_id"])["reporter_id"] != g.user["id"]:
        abort(403)
    try:
        repo.reject(match_id)
        flash("Removed. We will keep looking for your item.")
    except repo.FlowError as e:
        flash(str(e), "error")
    return redirect(url_for("items.detail", item_id=match["lost_id"]))


@bp.route("/<int:item_id>/close", methods=("POST",))
@login_required
def close(item_id):
    try:
        repo.close_item(item_id, g.user["id"])
        flash("Report closed.")
    except repo.FlowError as e:
        flash(str(e), "error")
    return redirect(url_for("items.detail", item_id=item_id))
