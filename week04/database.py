import sqlite3
from contextlib import closing
from pathlib import Path


DB_PATH = Path(__file__).resolve().with_name("todos.db")


def init_db():
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL CHECK (length(trim(title)) > 0)
            )
        """)
        db.commit()


def add_todo(title):
    with closing(sqlite3.connect(DB_PATH)) as db:
        cursor = db.execute("INSERT INTO todos (title) VALUES (?)", (title,))
        db.commit()
        return {"id": cursor.lastrowid, "title": title}


def list_todos():
    with closing(sqlite3.connect(DB_PATH)) as db:
        rows = db.execute("SELECT id, title FROM todos ORDER BY id")
        return [{"id": row[0], "title": row[1]} for row in rows]
