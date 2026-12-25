from functools import wraps

from flask import (
    Blueprint, render_template, request,
    redirect, url_for, session, flash
)

from repositories.title_repository import (
    get_titles,
    get_genres,
    get_title_counts,
    get_title_by_id,
    delete_title
)

from services.title_service import save_title


titles_bp = Blueprint("titles", __name__)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Сначала войдите в аккаунт.", "info")
            return redirect(url_for("auth.login"))

        return view(*args, **kwargs)

    return wrapped


@titles_bp.route("/catalog")
@login_required
def catalog():
    user_id = session["user_id"]

    titles = get_titles(user_id, request.args)
    genres = get_genres(user_id)
    counts = get_title_counts(user_id)

    return render_template(
        "catalog.html",
        titles=titles,
        genres=genres,
        counts=counts,
        filters=request.args
    )


@titles_bp.route("/add", methods=["GET", "POST"])
@login_required
def add_title():
    if request.method == "POST":
        success, error = save_title(request.form, session["user_id"])

        if success:
            flash("Запись добавлена в каталог.", "success")
            return redirect(url_for("titles.catalog"))

        flash(error, "error")

    return render_template("title_form.html", mode="add", item=None)


@titles_bp.route("/edit/<int:title_id>", methods=["GET", "POST"])
@login_required
def edit_title(title_id):
    user_id = session["user_id"]

    item = get_title_by_id(title_id, user_id)

    if item is None:
        flash("Запись не найдена.", "error")
        return redirect(url_for("titles.catalog"))

    if request.method == "POST":
        success, error = save_title(request.form, user_id, title_id)

        if success:
            flash("Изменения сохранены.", "success")
            return redirect(url_for("titles.catalog"))

        flash(error, "error")

    return render_template("title_form.html", mode="edit", item=item)


@titles_bp.route("/delete/<int:title_id>", methods=["POST"])
@login_required
def delete_title_route(title_id):
    delete_title(title_id, session["user_id"])

    flash("Запись удалена из каталога.", "success")
    return redirect(url_for("titles.catalog"))