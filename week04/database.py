import sqlite3
from contextlib import closing
from pathlib import Path


DB_PATH = Path(__file__).resolve().with_name("todos.db")
COLORS = ("lemon", "lilac", "sky", "peach", "mint")


def init_db():
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS todos (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL CHECK (length(trim(title)) > 0)
            );
            CREATE TABLE IF NOT EXISTS todo_details (
                todo_id INTEGER PRIMARY KEY REFERENCES todos(id) ON DELETE CASCADE,
                completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
                color TEXT
            );
        """)


def board_item(row):
    todo_id, title, completed, color = row
    return {
        "id": todo_id, "title": title, "completed": bool(completed),
        "color": color or COLORS[(todo_id - 1) % len(COLORS)]
    }


def add_todo(title, color=None):
    with closing(sqlite3.connect(DB_PATH)) as db:
        cursor = db.execute("INSERT INTO todos (title) VALUES (?)", (title,))
        todo_id = cursor.lastrowid
        if color is not None:
            db.execute("INSERT INTO todo_details (todo_id, color) VALUES (?, ?)",
                       (todo_id, color))
        db.commit()
        if color is None:
            return {"id": todo_id, "title": title}
        return board_item((todo_id, title, False, color))


# LEFT JOIN 保留在添加网页之前创建的待办。
BOARD_QUERY = """
    SELECT t.id, t.title, d.completed, d.color
    FROM todos AS t LEFT JOIN todo_details AS d ON t.id = d.todo_id
"""


def list_todos(keyword=None, board=False):
    query = BOARD_QUERY if board else "SELECT id, title FROM todos"
    params = ()
    if keyword is not None:
        query += " WHERE instr(lower(title), lower(?)) > 0"
        params = (keyword,)
    with closing(sqlite3.connect(DB_PATH)) as db:
        rows = db.execute(query + " ORDER BY id", params)
        if board:
            return [board_item(row) for row in rows]
        return [{"id": row[0], "title": row[1]} for row in rows]


def update_todo(todo_id, changes):
    with closing(sqlite3.connect(DB_PATH)) as db:
        # 只改指定字段，改标题时不覆盖另一窗口刚更新的完成状态。
        db.execute("BEGIN IMMEDIATE")
        if not db.execute("SELECT 1 FROM todos WHERE id = ?", (todo_id,)).fetchone():
            return None
        if "title" in changes:
            db.execute("UPDATE todos SET title = ? WHERE id = ?", (changes["title"], todo_id))
        db.execute("INSERT OR IGNORE INTO todo_details (todo_id) VALUES (?)", (todo_id,))
        db.execute("""
            UPDATE todo_details
            SET completed = COALESCE(?, completed), color = COALESCE(?, color)
            WHERE todo_id = ?
        """, (changes.get("completed"), changes.get("color"), todo_id))
        row = db.execute(BOARD_QUERY + " WHERE t.id = ?", (todo_id,)).fetchone()
        db.commit()
        return board_item(row)


def delete_todo(todo_id):
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.execute("PRAGMA foreign_keys = ON")
        cursor = db.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
        db.commit()
        return cursor.rowcount == 1
