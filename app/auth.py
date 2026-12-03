"""Register, log in and log out."""
import functools
import secrets
import sqlite3

from flask import (Blueprint, abort, current_app, flash, g, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash

from .db import create_user, get_db

bp = Blueprint("auth", __name__, url_prefix="/auth")

UNIVERSITY_DOMAIN = "istinye.edu.tr"


def csrf_token():
    """A random token stored in the session and put in every form (protects against CSRF attacks)."""
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)
    return session["csrf_token"]


@bp.app_context_processor
def inject_csrf():
    return {"csrf_token": csrf_token}


@bp.app_context_processor
def inject_unread():
    """Number shown on the bell icon in the navigation bar."""
    from .repository import unread_count
    user = g.get("user")
    return {"unread": unread_count(user["id"]) if user else 0}


@bp.before_app_request
def check_csrf():
    if request.method == "POST" and current_app.config.get("CSRF_ENABLED", True):
        sent = request.form.get("csrf_token", "")
        if not sent or not secrets.compare_digest(sent, session.get("csrf_token", "")):
            abort(400)


@bp.before_app_request
def load_logged_in_user():
    user_id = session.get("user_id")
    g.user = None
    if user_id is not None:
        g.user = get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def login_required(view):
    @functools.wraps(view)
    def wrapped(**kwargs):
        if g.user is None:
            flash("Log in to continue.")
            return redirect(url_for("auth.login", next=request.path))
        return view(**kwargs)
    return wrapped


def staff_required(view):
    @functools.wraps(view)
    @login_required
    def wrapped(**kwargs):
        if g.user["role"] != "staff":
            abort(403)
        return view(**kwargs)
    return wrapped


@bp.route("/register", methods=("GET", "POST"))
def register():
    form = {"full_name": "", "email": ""}
    if request.method == "POST":
        form = request.form
        full_name = form.get("full_name", "").strip()
        email = form.get("email", "").strip().lower()
        password = form.get("password", "")
        error = None
        if not full_name:
            error = "Enter your full name."
        elif not email.endswith(UNIVERSITY_DOMAIN):
            error = f"Use your university e-mail (ending in {UNIVERSITY_DOMAIN})."
        elif len(password) < 8:
            error = "Use a password with at least 8 characters."
        if error is None:
            try:
                user_id = create_user(full_name, email, password)
            except sqlite3.IntegrityError:
                error = "An account with this e-mail already exists. Log in instead."
            else:
                session.clear()
                session["user_id"] = user_id
                flash("Account created. You are logged in.")
                return redirect(url_for("index"))
        flash(error, "error")
    return render_template("auth/register.html", form=form)


@bp.route("/login", methods=("GET", "POST"))
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
        if user is None or not check_password_hash(user["password_hash"], password):
            flash("The e-mail or password is wrong.", "error")
        else:
            session.clear()
            session["user_id"] = user["id"]
            next_url = request.args.get("next", "")
            if not next_url.startswith("/") or next_url.startswith("//"):
                next_url = url_for("staff.dashboard") if user["role"] == "staff" else url_for("index")
            return redirect(next_url)
    return render_template("auth/login.html")


@bp.route("/logout", methods=("POST",))
def logout():
    session.clear()
    flash("You are logged out.")
    return redirect(url_for("index"))
