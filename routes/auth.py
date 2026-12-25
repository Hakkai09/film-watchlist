from flask import Blueprint, render_template, request, redirect, url_for, session, flash

from services.auth_service import register_user, authenticate_user


auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        user_id, error = register_user(
            request.form.get("username", ""),
            request.form.get("email", ""),
            request.form.get("password", "")
        )

        if error:
            flash(error, "error")
        else:
            session["user_id"] = user_id
            session["username"] = request.form.get("username", "").strip()
            flash("Аккаунт создан. Добро пожаловать!", "success")
            return redirect(url_for("titles.catalog"))

    return render_template("auth.html", mode="register")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identity = request.form.get("identity", "")
        password = request.form.get("password", "")

        user = authenticate_user(identity, password)

        if user:
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("titles.catalog"))

        flash("Неверный логин или пароль.", "error")

    return render_template("auth.html", mode="login")