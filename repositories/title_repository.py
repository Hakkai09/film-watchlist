from database.db import get_db


def get_titles(user_id, filters):
    db = get_db()

    sql = "SELECT * FROM titles WHERE user_id = ?"
    params = [user_id]

    search = filters.get("q", "").strip()
    content_type = filters.get("type", "")
    genre = filters.get("genre", "")
    status = filters.get("status", "")
    min_rating = filters.get("min_rating", "")
    max_rating = filters.get("max_rating", "")

    if search:
        sql += " AND (title LIKE ? OR director LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%"] * 3)

    if content_type in ("Фильм", "Сериал"):
        sql += " AND content_type = ?"
        params.append(content_type)

    if genre:
        sql += " AND genre = ?"
        params.append(genre)

    if status in ("Запланировано", "Смотрю", "Просмотрено"):
        sql += " AND status = ?"
        params.append(status)

    if min_rating:
        try:
            sql += " AND rating >= ?"
            params.append(max(1, min(10, int(min_rating))))
        except ValueError:
            pass

    if max_rating:
        try:
            sql += " AND rating <= ?"
            params.append(max(1, min(10, int(max_rating))))
        except ValueError:
            pass

    sql += " ORDER BY created_at DESC, id DESC"

    return db.execute(sql, params).fetchall()


def get_genres(user_id):
    db = get_db()

    return db.execute(
        """
        SELECT DISTINCT genre
        FROM titles
        WHERE user_id = ?
          AND genre IS NOT NULL
          AND genre <> ''
        ORDER BY genre
        """,
        (user_id,)
    ).fetchall()


def get_title_counts(user_id):
    db = get_db()

    return db.execute(
        """
        SELECT
            COUNT(*) AS total,
            SUM(CASE WHEN status = 'Запланировано' THEN 1 ELSE 0 END) AS planned,
            SUM(CASE WHEN status = 'Смотрю' THEN 1 ELSE 0 END) AS watching,
            SUM(CASE WHEN status = 'Просмотрено' THEN 1 ELSE 0 END) AS watched
        FROM titles
        WHERE user_id = ?
        """,
        (user_id,)
    ).fetchone()


def get_title_by_id(title_id, user_id):
    db = get_db()

    return db.execute(
        "SELECT * FROM titles WHERE id = ? AND user_id = ?",
        (title_id, user_id)
    ).fetchone()


def create_title(values, user_id):
    db = get_db()

    db.execute(
        """
        INSERT INTO titles (
            title, content_type, release_year, genre, director,
            description, rating, status, seasons, user_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        values + (user_id,)
    )

    db.commit()


def update_title(title_id, user_id, values):
    db = get_db()

    db.execute(
        """
        UPDATE titles
        SET title = ?, content_type = ?, release_year = ?, genre = ?,
            director = ?, description = ?, rating = ?, status = ?, seasons = ?
        WHERE id = ? AND user_id = ?
        """,
        values + (title_id, user_id)
    )

    db.commit()


def delete_title(title_id, user_id):
    db = get_db()

    db.execute(
        "DELETE FROM titles WHERE id = ? AND user_id = ?",
        (title_id, user_id)
    )

    db.commit()