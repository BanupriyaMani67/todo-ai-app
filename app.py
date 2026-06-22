"""
app.py
------
This is the Flask backend. It is a REST API that:
  - Stores tasks in a SQLite database file (tasks.db) -- created automatically.
  - Lets the frontend Create, Read, Update, and Delete tasks (CRUD).
  - Automatically guesses a category (Work/Personal/Urgent) for every
    new task using the Naive Bayes classifier in classifier.py.

Run this file with:  python app.py
Then open your browser to: http://127.0.0.1:5000
"""

import sqlite3
from flask import Flask, jsonify, request, render_template, g

from classifier import task_classifier

app = Flask(__name__)

DATABASE = "tasks.db"


# -------------------------------------------------
# DATABASE HELPERS
# -------------------------------------------------
def get_db():
    """Open (or reuse) a database connection for the current request."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row  # lets us access columns by name
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    """Automatically close the DB connection when the request ends."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the tasks table if it doesn't already exist.
    This runs once when the app starts."""
    conn = sqlite3.connect(DATABASE)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            text TEXT NOT NULL,
            category TEXT NOT NULL,
            done INTEGER NOT NULL DEFAULT 0,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()


def row_to_dict(row):
    """Convert a sqlite3.Row into a plain dictionary (for JSON output)."""
    return {
        "id": row["id"],
        "text": row["text"],
        "category": row["category"],
        "done": bool(row["done"]),
        "created_at": row["created_at"],
    }


# -------------------------------------------------
# FRONTEND ROUTE
# -------------------------------------------------
@app.route("/")
def index():
    """Serves the main HTML page (templates/index.html)."""
    return render_template("index.html")


# -------------------------------------------------
# REST API ROUTES (CRUD)
# -------------------------------------------------

@app.route("/api/tasks", methods=["GET"])
def get_tasks():
    """READ: return every task in the database, newest first."""
    db = get_db()
    rows = db.execute("SELECT * FROM tasks ORDER BY id DESC").fetchall()
    tasks = [row_to_dict(r) for r in rows]
    return jsonify(tasks)


@app.route("/api/tasks", methods=["POST"])
def create_task():
    """CREATE: add a new task. The category is predicted automatically
    by the ML classifier unless the user manually picked one."""
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()

    if not text:
        return jsonify({"error": "Task text cannot be empty"}), 400

    # If the frontend sent a category explicitly (e.g. user override),
    # use it. Otherwise, let the ML model predict it.
    category = data.get("category")
    if not category or category == "Auto":
        category = task_classifier.predict(text)

    db = get_db()
    cursor = db.execute(
        "INSERT INTO tasks (text, category, done) VALUES (?, ?, 0)",
        (text, category),
    )
    db.commit()

    new_row = db.execute(
        "SELECT * FROM tasks WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    return jsonify(row_to_dict(new_row)), 201


@app.route("/api/tasks/<int:task_id>", methods=["PUT"])
def update_task(task_id):
    """UPDATE: edit a task's text/category, or toggle it done/undone.
    Re-runs the classifier if the text changed and category wasn't
    explicitly provided."""
    data = request.get_json(silent=True) or {}
    db = get_db()

    row = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        return jsonify({"error": "Task not found"}), 404

    text = data.get("text", row["text"])
    done = data.get("done", row["done"])

    if "category" in data and data["category"]:
        category = data["category"]
    elif "text" in data and data["text"] != row["text"]:
        # text changed -> re-classify automatically
        category = task_classifier.predict(text)
    else:
        category = row["category"]

    db.execute(
        "UPDATE tasks SET text = ?, category = ?, done = ? WHERE id = ?",
        (text, category, int(bool(done)), task_id),
    )
    db.commit()

    updated_row = db.execute(
        "SELECT * FROM tasks WHERE id = ?", (task_id,)
    ).fetchone()
    return jsonify(row_to_dict(updated_row))


@app.route("/api/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    """DELETE: remove a task by id."""
    db = get_db()
    row = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    if row is None:
        return jsonify({"error": "Task not found"}), 404

    db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
    db.commit()
    return jsonify({"message": "Task deleted", "id": task_id})


@app.route("/api/classify", methods=["POST"])
def classify_preview():
    """Helper endpoint: lets the frontend preview what category the
    ML model would assign, before the task is even saved (used for the
    live preview badge as you type)."""
    data = request.get_json(silent=True) or {}
    text = (data.get("text") or "").strip()
    if not text:
        return jsonify({"category": None})
    category = task_classifier.predict(text)
    return jsonify({"category": category})


# -------------------------------------------------
# ENTRY POINT
# -------------------------------------------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
