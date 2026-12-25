PRAGMA foreign_keys = ON;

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
    content_type TEXT NOT NULL
        CHECK(content_type IN ('Фильм', 'Сериал')),
    release_year INTEGER,
    genre TEXT,
    director TEXT,
    description TEXT,
    rating INTEGER
        CHECK(rating IS NULL OR rating BETWEEN 1 AND 10),
    status TEXT NOT NULL DEFAULT 'Запланировано'
        CHECK(status IN ('Запланировано', 'Смотрю', 'Просмотрено')),
    seasons INTEGER,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
);
-- Тестовый пользователь
INSERT OR IGNORE INTO users (username, email, password_hash)
VALUES (
    'demo',
    'demo@example.com',
    'scrypt:32768:8:1$REyrK7kvtDl99oUp$151a055f053f9c44b2ae5d9c75dda7cf1685b384b376fda699ef072e2c6c9fadaf70e7e04302944818ebdf905a8c528ae1799c04af04081e8899866540c477db'
);

-- Примеры фильмов и сериалов
INSERT INTO titles (
    user_id, title, content_type, release_year,
    genre, director, description, rating, status, seasons
)
SELECT
    id, 'Интерстеллар', 'Фильм', 2014,
    'Фантастика', 'Кристофер Нолан',
    'Путешествие через космос в поисках нового дома.',
    9, 'Просмотрено', NULL
FROM users
WHERE username = 'demo'
AND NOT EXISTS (
    SELECT 1 FROM titles
    WHERE user_id = users.id AND title = 'Интерстеллар'
);

INSERT INTO titles (
    user_id, title, content_type, release_year,
    genre, director, description, rating, status, seasons
)
SELECT
    id, 'Во все тяжкие', 'Сериал', 2008,
    'Драма', 'Винс Гиллиган',
    'История учителя химии.',
    10, 'Просмотрено', 5
FROM users
WHERE username = 'demo'
AND NOT EXISTS (
    SELECT 1 FROM titles
    WHERE user_id = users.id AND title = 'Во все тяжкие'
);

INSERT INTO titles (
    user_id, title, content_type, release_year,
    genre, director, description, rating, status, seasons
)
SELECT
    id, 'Начало', 'Фильм', 2010,
    'Фантастика', 'Кристофер Нолан',
    'История о проникновении в сны.',
    8, 'Запланировано', NULL
FROM users
WHERE username = 'demo'
AND NOT EXISTS (
    SELECT 1 FROM titles
    WHERE user_id = users.id AND title = 'Начало'
);