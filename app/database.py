import sqlite3
import os
from app.config import DB_PATH

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS words (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    word            TEXT NOT NULL UNIQUE COLLATE NOCASE,
    phonetic        TEXT DEFAULT '',
    part_of_speech  TEXT DEFAULT '',
    definition      TEXT NOT NULL DEFAULT '',
    example         TEXT DEFAULT '',
    level           TEXT NOT NULL CHECK(level IN ('CET4','CET6','POSTGRAD')),
    created_at      TEXT DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS idx_words_level ON words(level);
CREATE INDEX IF NOT EXISTS idx_words_word  ON words(word);

CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    username        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at      TEXT DEFAULT (datetime('now','localtime')),
    last_active_at  TEXT DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS user_words (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    word_id         INTEGER NOT NULL REFERENCES words(id),
    easiness_factor REAL NOT NULL DEFAULT 2.5,
    interval_days   INTEGER NOT NULL DEFAULT 0,
    repetitions     INTEGER NOT NULL DEFAULT 0,
    next_review     TEXT NOT NULL DEFAULT '',
    last_review     TEXT DEFAULT NULL,
    last_quality    INTEGER DEFAULT NULL,
    is_learned      INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT DEFAULT (datetime('now','localtime')),
    UNIQUE(user_id, word_id)
);
CREATE INDEX IF NOT EXISTS idx_user_words_next_review ON user_words(user_id, next_review);
CREATE INDEX IF NOT EXISTS idx_user_words_learned   ON user_words(user_id, is_learned);

CREATE TABLE IF NOT EXISTS daily_plans (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id             INTEGER NOT NULL REFERENCES users(id),
    plan_date           TEXT NOT NULL,
    new_words_planned   INTEGER NOT NULL DEFAULT 0,
    review_words_planned INTEGER NOT NULL DEFAULT 0,
    new_words_done      INTEGER NOT NULL DEFAULT 0,
    review_words_done   INTEGER NOT NULL DEFAULT 0,
    is_completed        INTEGER NOT NULL DEFAULT 0,
    created_at          TEXT DEFAULT (datetime('now','localtime')),
    UNIQUE(user_id, plan_date)
);
CREATE INDEX IF NOT EXISTS idx_daily_plans_user_date ON daily_plans(user_id, plan_date);

CREATE TABLE IF NOT EXISTS articles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    content     TEXT NOT NULL,
    source      TEXT DEFAULT '',
    difficulty  TEXT DEFAULT 'CET4' CHECK(difficulty IN ('CET4','CET6','POSTGRAD')),
    is_seeded   INTEGER NOT NULL DEFAULT 1,
    created_at  TEXT DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS article_words (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id INTEGER NOT NULL REFERENCES articles(id),
    word_id    INTEGER NOT NULL REFERENCES words(id),
    context    TEXT DEFAULT '',
    UNIQUE(article_id, word_id)
);
CREATE INDEX IF NOT EXISTS idx_article_words_article ON article_words(article_id);
CREATE INDEX IF NOT EXISTS idx_article_words_word    ON article_words(word_id);

CREATE TABLE IF NOT EXISTS comprehension_questions (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id    INTEGER NOT NULL REFERENCES articles(id),
    question      TEXT NOT NULL,
    options       TEXT NOT NULL,
    correct_index INTEGER NOT NULL,
    created_at    TEXT DEFAULT (datetime('now','localtime'))
);

CREATE TABLE IF NOT EXISTS reading_progress (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id             INTEGER NOT NULL REFERENCES users(id),
    article_id          INTEGER NOT NULL REFERENCES articles(id),
    started_at          TEXT DEFAULT (datetime('now','localtime')),
    completed_at        TEXT DEFAULT NULL,
    comprehension_score REAL DEFAULT NULL,
    UNIQUE(user_id, article_id)
);

CREATE TABLE IF NOT EXISTS word_clicks (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    article_id INTEGER NOT NULL REFERENCES articles(id),
    word_id    INTEGER NOT NULL REFERENCES words(id),
    clicked_at TEXT DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS idx_word_clicks_user ON word_clicks(user_id);

CREATE TABLE IF NOT EXISTS review_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    word_id         INTEGER NOT NULL REFERENCES words(id),
    quality         INTEGER NOT NULL CHECK(quality BETWEEN 1 AND 4),
    ef_before       REAL,
    ef_after        REAL,
    interval_before INTEGER,
    interval_after  INTEGER,
    reps_before     INTEGER,
    reps_after      INTEGER,
    word_type       TEXT NOT NULL DEFAULT 'review' CHECK(word_type IN ('new','review')),
    reviewed_at     TEXT DEFAULT (datetime('now','localtime'))
);
CREATE INDEX IF NOT EXISTS idx_review_log_user ON review_log(user_id, reviewed_at);
"""


def get_connection() -> sqlite3.Connection:
    db = sqlite3.connect(str(DB_PATH))
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA foreign_keys=ON")
    return db


def init_db() -> None:
    os.makedirs(DB_PATH.parent, exist_ok=True)
    db = get_connection()
    try:
        db.executescript(SCHEMA_SQL)
        db.commit()
    finally:
        db.close()
