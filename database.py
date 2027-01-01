"""Save every run in a small SQLite file, so there is always an audit trail."""

import json
import sqlite3
from datetime import datetime, timedelta, timezone

DB_FILE = "runs.db"
INDIA = timezone(timedelta(hours=5, minutes=30))


def connect():
    db = sqlite3.connect(DB_FILE)
    db.row_factory = sqlite3.Row
    db.execute("""
        CREATE TABLE IF NOT EXISTS runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            workspace TEXT, case_id TEXT, attempt INTEGER, created TEXT,
            status TEXT, waiting_on TEXT, vendor TEXT, findings TEXT,
            subject TEXT, message TEXT, note TEXT, reviewer TEXT DEFAULT ''
        )""")
    return db


def load_runs(workspace):
    """All runs in this workspace, newest first."""
    db = connect()
    rows = db.execute("SELECT * FROM runs WHERE workspace = ? ORDER BY id DESC",
                      (workspace,)).fetchall()
    db.close()
    runs = []
    for row in rows:
        run = dict(row)
        run["vendor"] = json.loads(run["vendor"])
        run["findings"] = json.loads(run["findings"])
        runs.append(run)
    return runs


def save_run(workspace, run):
    db = connect()
    db.execute(
        "INSERT INTO runs (workspace, case_id, attempt, created, status, waiting_on, "
        "vendor, findings, subject, message, note) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (workspace, run["case_id"], run["attempt"],
         datetime.now(INDIA).strftime("%d %b %Y, %H:%M"),
         run["status"], run["waiting_on"], json.dumps(run["vendor"]),
         json.dumps(run["findings"]), run["subject"], run["message"], run["note"]))
    db.commit()
    db.close()


def save_review(run_id, status, waiting_on, words, reviewer_text, subject, message):
    """Record what a person decided. The automatic findings are never changed."""
    when = datetime.now(INDIA).strftime("%d %b %Y, %H:%M")
    db = connect()
    db.execute("UPDATE runs SET status = ?, waiting_on = ?, reviewer = ?, "
               "subject = ?, message = ? WHERE id = ?",
               (status, waiting_on, f"{words} by a reviewer on {when}: {reviewer_text}",
                subject, message, run_id))
    db.commit()
    db.close()


def clear(workspace):
    db = connect()
    db.execute("DELETE FROM runs WHERE workspace = ?", (workspace,))
    db.commit()
    db.close()
