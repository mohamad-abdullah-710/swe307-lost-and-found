"""Database connection helpers and command-line commands."""
import sqlite3

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash


def get_db():
    """Return one SQLite connection per request."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    with current_app.open_resource("schema.sql") as f:
        db.executescript(f.read().decode("utf-8"))


def upgrade_db():
    """Add tables that are newer than an existing database file (keeps all data)."""
    db = get_db()
    db.execute(
        """CREATE TABLE IF NOT EXISTS notifications (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               user_id INTEGER NOT NULL REFERENCES users (id),
               item_id INTEGER REFERENCES items (id),
               message TEXT NOT NULL,
               is_read INTEGER NOT NULL DEFAULT 0,
               created_at TEXT NOT NULL DEFAULT (datetime('now')))"""
    )
    db.commit()


def create_user(full_name, email, password, role="student"):
    db = get_db()
    cur = db.execute(
        "INSERT INTO users (full_name, email, password_hash, role) VALUES (?, ?, ?, ?)",
        (full_name.strip(), email.strip().lower(), generate_password_hash(password), role),
    )
    db.commit()
    return cur.lastrowid


@click.command("init-db")
def init_db_command():
    """Delete all data and create empty tables."""
    init_db()
    click.echo("Database created.")


@click.command("create-staff")
@click.option("--name", prompt="Staff full name")
@click.option("--email", prompt="Staff e-mail")
@click.password_option()
def create_staff_command(name, email, password):
    """Create a security-office staff account (the password is typed, never stored in code)."""
    create_user(name, email, password, role="staff")
    click.echo(f"Staff account created for {email}.")


@click.command("seed-demo")
@click.password_option(help="Password for all demo accounts (typed by you, never stored in code).")
def seed_demo_command(password):
    """Reset the database and fill it with demo data for the presentation."""
    from datetime import date, timedelta

    from . import repository as repo

    init_db()
    staff = create_user("Security Office", "security@istinye.edu.tr", password, role="staff")
    ali = create_user("Demo Student One", "student1@stu.istinye.edu.tr", password)
    ayse = create_user("Demo Student Two", "student2@stu.istinye.edu.tr", password)
    today = date.today()
    d = lambda n: (today - timedelta(days=n)).isoformat()  # noqa: E731

    repo.create_item("found", "Black leather wallet", "Wallet", "Black", "Library", d(1),
                     "Found under a desk on the 2nd floor.", ayse)
    repo.create_item("found", "Blue water bottle", "Water bottle", "Blue", "Sports centre", d(2),
                     "Metal bottle with stickers.", staff)
    repo.create_item("found", "Silver laptop charger", "Other", "Silver", "Lab building", d(3), "", staff)
    repo.create_item("found", "Grey hoodie", "Clothing", "Grey", "Cafeteria", d(0), "Size M.", ayse)
    repo.create_item("lost", "My black wallet", "Wallet", "Black", "Library", d(2),
                     "Brown stitching on the edge.", ali)
    repo.create_item("lost", "AirPods case", "Headphones", "White", "Lecture hall A", d(4), "", ali)
    click.echo("Demo data created: 1 staff account, 2 student accounts, 6 reports.")
    click.echo("Accounts: security@istinye.edu.tr, student1@stu.istinye.edu.tr, student2@stu.istinye.edu.tr")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
    app.cli.add_command(create_staff_command)
    app.cli.add_command(seed_demo_command)
