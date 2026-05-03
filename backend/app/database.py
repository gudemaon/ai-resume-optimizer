import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List


DB_PATH = Path(__file__).resolve().parents[2] / "data" / "app.db"


def init_db() -> None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                job_title TEXT,
                total_score INTEGER,
                delivery_level TEXT,
                report_json TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        columns = {row[1] for row in conn.execute("PRAGMA table_info(reports)").fetchall()}
        if "delivery_level" not in columns:
            conn.execute("ALTER TABLE reports ADD COLUMN delivery_level TEXT DEFAULT ''")
        if "report_json" not in columns:
            conn.execute("ALTER TABLE reports ADD COLUMN report_json TEXT DEFAULT ''")


def save_report_summary(report: Dict[str, Any]) -> None:
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO reports (name, job_title, total_score, delivery_level, report_json) VALUES (?, ?, ?, ?, ?)",
            (
                report.get("resume", {}).get("name", ""),
                report.get("jd", {}).get("job_title", ""),
                report.get("score", {}).get("total_score", 0),
                report.get("delivery_level", ""),
                json.dumps(report, ensure_ascii=False),
            ),
        )


def list_report_summaries(limit: int = 5) -> List[Dict[str, Any]]:
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """
            SELECT id, name, job_title, total_score, delivery_level, created_at
            FROM reports
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


def clear_reports() -> int:
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("DELETE FROM reports")
        return cursor.rowcount


def get_report(report_id: int) -> Dict[str, Any] | None:
    init_db()
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT report_json FROM reports WHERE id = ?",
            (report_id,),
        ).fetchone()
    if not row or not row["report_json"]:
        return None
    try:
        return json.loads(row["report_json"])
    except json.JSONDecodeError:
        return None
