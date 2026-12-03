"""Smart Lost-and-Found Management System - SWE307 Term Project.

Design pattern: Application Factory. create_app() builds a fresh app, so tests can make
their own app with a temporary database.
"""
import os

from flask import Flask, render_template


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        # The secret key comes from an environment variable; a random one is used if it is missing.
        SECRET_KEY=os.environ.get("LOSTFOUND_SECRET_KEY") or os.urandom(32),
        DATABASE=os.path.join(app.instance_path, "lostfound.sqlite"),
    )
    if test_config:
        app.config.update(test_config)

    os.makedirs(app.instance_path, exist_ok=True)

    from . import db
    db.init_app(app)

    # Create the tables automatically the first time the app starts.
    if not os.path.exists(app.config["DATABASE"]):
        with app.app_context():
            db.init_db()
    else:
        with app.app_context():
            db.upgrade_db()

    from . import auth, items, staff
    app.register_blueprint(auth.bp)
    app.register_blueprint(items.bp)
    app.register_blueprint(staff.bp)

    app.add_url_rule("/", endpoint="index", view_func=items.home)

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("error.html", title="Page not found",
                               message="This page does not exist. Check the address or go back to the home page."), 404

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("error.html", title="Not allowed",
                               message="You do not have permission to open this page."), 403

    return app
