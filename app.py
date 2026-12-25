
import os

from flask import Flask, render_template, redirect, url_for, session, flash

from database.db import init_db, close_db
from routes.auth import auth_bp
from routes.titles import titles_bp


def create_app():
    app = Flask(__name__)

    app.secret_key = os.environ.get(
        "SECRET_KEY",
        "change-this-secret-key-before-deployment"
    )

    app.teardown_appcontext(close_db)

    app.register_blueprint(auth_bp)
    app.register_blueprint(titles_bp)

    @app.route("/")
    def index():
        if "user_id" in session:
            return redirect(url_for("titles.catalog"))

        return render_template("index.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("Вы вышли из аккаунта.", "info")

        return redirect(url_for("index"))

    return app


app = create_app()


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
