from datetime import datetime
from functools import wraps
import os
import sqlite3

from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "watchlist.db")

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key-before-deployment")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS titles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        content_type TEXT NOT NULL CHECK(content_type IN ('Фильм', 'Сериал')),
        release_year INTEGER,
        genre TEXT,
        director TEXT,
        description TEXT,
        rating INTEGER CHECK(rating IS NULL OR rating BETWEEN 1 AND 10),
        status TEXT NOT NULL DEFAULT 'Запланировано'
            CHECK(status IN ('Запланировано', 'Смотрю', 'Просмотрено')),
        seasons INTEGER,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
    );
    """)
    db.commit()
    db.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Сначала войдите в аккаунт.", "info")
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("catalog"))
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if len(username) < 3:
            flash("Имя пользователя должно содержать не менее 3 символов.", "error")
        elif "@" not in email:
            flash("Введите корректный адрес электронной почты.", "error")
        elif len(password) < 8:
            flash("Пароль должен содержать не менее 8 символов.", "error")
        else:
            db = get_db()
            try:
                cur = db.execute(
                    "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
                    (username, email, generate_password_hash(password))
                )
                db.commit()
                session["user_id"] = cur.lastrowid
                session["username"] = username
                flash("Аккаунт создан. Добро пожаловать!", "success")
                return redirect(url_for("catalog"))
            except sqlite3.IntegrityError:
                flash("Такое имя пользователя или электронная почта уже заняты.", "error")
    return render_template("auth.html", mode="register")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identity = request.form.get("identity", "").strip().lower()
        password = request.form.get("password", "")
        user = get_db().execute(
            "SELECT * FROM users WHERE lower(username)=? OR lower(email)=?",
            (identity, identity)
        ).fetchone()
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect(url_for("catalog"))
        flash("Неверный логин или пароль.", "error")
    return render_template("auth.html", mode="login")


@app.route("/logout")
def logout():
    session.clear()
    flash("Вы вышли из аккаунта.", "info")
    return redirect(url_for("index"))


@app.route("/catalog")
@login_required
def catalog():
    db = get_db()
    search = request.args.get("q", "").strip()
    content_type = request.args.get("type", "")
    genre = request.args.get("genre", "")
    status = request.args.get("status", "")
    min_rating = request.args.get("min_rating", "")
    max_rating = request.args.get("max_rating", "")

    sql = "SELECT * FROM titles WHERE user_id=?"
    params = [session["user_id"]]
    if search:
        sql += " AND (title LIKE ? OR director LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%"] * 3)
    if content_type in ("Фильм", "Сериал"):
        sql += " AND content_type=?"
        params.append(content_type)
    if genre:
        sql += " AND genre=?"
        params.append(genre)
    if status in ("Запланировано", "Смотрю", "Просмотрено"):
        sql += " AND status=?"
        params.append(status)
    if min_rating:
        try:
            sql += " AND rating>=?"
            params.append(max(1, min(10, int(min_rating))))
        except ValueError:
            pass
    if max_rating:
        try:
            sql += " AND rating<=?"
            params.append(max(1, min(10, int(max_rating))))
        except ValueError:
            pass
    sql += " ORDER BY created_at DESC, id DESC"
    titles = db.execute(sql, params).fetchall()
    genres = db.execute(
        "SELECT DISTINCT genre FROM titles WHERE user_id=? AND genre IS NOT NULL AND genre<>'' ORDER BY genre",
        (session["user_id"],)
    ).fetchall()
    counts = db.execute("""
        SELECT COUNT(*) AS total,
        SUM(CASE WHEN status='Запланировано' THEN 1 ELSE 0 END) AS planned,
        SUM(CASE WHEN status='Смотрю' THEN 1 ELSE 0 END) AS watching,
        SUM(CASE WHEN status='Просмотрено' THEN 1 ELSE 0 END) AS watched
        FROM titles WHERE user_id=?
    """, (session["user_id"],)).fetchone()
    return render_template("catalog.html", titles=titles, genres=genres, counts=counts,
                           filters=request.args)


def save_title(form, title_id=None):
    title = form.get("title", "").strip()
    content_type = form.get("content_type", "")
    if not title:
        flash("Укажите название.", "error")
        return False
    if content_type not in ("Фильм", "Сериал"):
        flash("Выберите тип контента.", "error")
        return False

    def optional_int(value, low, high):
        if not value:
            return None
        try:
            return max(low, min(high, int(value)))
        except ValueError:
            return None

    year = optional_int(form.get("release_year", ""), 1888, 2100)
    rating = optional_int(form.get("rating", ""), 1, 10)
    seasons = optional_int(form.get("seasons", ""), 1, 100) if content_type == "Сериал" else None
    status = form.get("status", "Запланировано")
    if status not in ("Запланировано", "Смотрю", "Просмотрено"):
        status = "Запланировано"

    values = (title, content_type, year, form.get("genre", "").strip(),
              form.get("director", "").strip(), form.get("description", "").strip(),
              rating, status, seasons)
    db = get_db()
    if title_id is None:
        db.execute("""INSERT INTO titles
            (title, content_type, release_year, genre, director, description, rating, status, seasons, user_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", values + (session["user_id"],))
    else:
        db.execute("""UPDATE titles SET title=?, content_type=?, release_year=?, genre=?,
            director=?, description=?, rating=?, status=?, seasons=?
            WHERE id=? AND user_id=?""", values + (title_id, session["user_id"]))
    db.commit()
    return True


@app.route("/add", methods=["GET", "POST"])
@login_required
def add_title():
    if request.method == "POST" and save_title(request.form):
        flash("Запись добавлена в каталог.", "success")
        return redirect(url_for("catalog"))
    return render_template("title_form.html", mode="add", item=None)


@app.route("/edit/<int:title_id>", methods=["GET", "POST"])
@login_required
def edit_title(title_id):
    db = get_db()
    item = db.execute("SELECT * FROM titles WHERE id=? AND user_id=?",
                      (title_id, session["user_id"])).fetchone()
    if item is None:
        flash("Запись не найдена.", "error")
        return redirect(url_for("catalog"))
    if request.method == "POST" and save_title(request.form, title_id):
        flash("Изменения сохранены.", "success")
        return redirect(url_for("catalog"))
    return render_template("title_form.html", mode="edit", item=item)


@app.route("/delete/<int:title_id>", methods=["POST"])
@login_required
def delete_title(title_id):
    db = get_db()
    db.execute("DELETE FROM titles WHERE id=? AND user_id=?", (title_id, session["user_id"]))
    db.commit()
    flash("Запись удалена из каталога.", "success")
    return redirect(url_for("catalog"))


if __name__ == "__main__":
    init_db()
    app.run(debug=True)
