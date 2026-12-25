from database.db import get_db


def create_user(username, email, password_hash):
    db = get_db()

    cursor = db.execute(
        """
        INSERT INTO users (username, email, password_hash)
        VALUES (?, ?, ?)
        """,
        (username, email, password_hash)
    )

    db.commit()

    return cursor.lastrowid


def get_user_by_identity(identity):
    db = get_db()

    return db.execute(
        """
        SELECT *
        FROM users
        WHERE lower(username) = ? OR lower(email) = ?
        """,
        (identity, identity)
    ).fetchone()