"""Persistent modlog case store (SQLite, stdlib only).

Every moderation action — slash command, terminal action, or AutoMod
action — writes one case row here AND (when a modlog channel is
configured) an embed to that channel via ``bot/modlog.py``.
Unit-testable without Discord.
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS cases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER NOT NULL,
    case_number INTEGER NOT NULL,
    action TEXT NOT NULL,
    user_id INTEGER NOT NULL,
    moderator_id INTEGER,
    reason TEXT NOT NULL DEFAULT 'No reason given',
    created_at TEXT NOT NULL,
    extra TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_cases_guild ON cases (guild_id, case_number);
CREATE INDEX IF NOT EXISTS idx_cases_guild_user ON cases (guild_id, user_id);
"""


class CaseStore:
    """SQLite-backed moderation case log."""

    def __init__(self, db_path: str | Path = ":memory:"):
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self):
        self.conn.close()

    def add_case(self, guild_id: int, action: str, user_id: int,
                 moderator_id: int | None = None,
                 reason: str = "No reason given", extra: str = "") -> dict:
        """Append a case; returns it as a dict with its case_number."""
        now = datetime.now(timezone.utc).isoformat()
        cur = self.conn.execute(
            "SELECT COALESCE(MAX(case_number), 0) + 1 AS next_case "
            "FROM cases WHERE guild_id = ?",
            (guild_id,),
        )
        case_number = cur.fetchone()["next_case"]
        cur = self.conn.execute(
            "INSERT INTO cases (guild_id, case_number, action, user_id, "
            "moderator_id, reason, created_at, extra) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (guild_id, case_number, action, user_id, moderator_id,
             reason, now, extra),
        )
        self.conn.commit()
        row = self.conn.execute(
            "SELECT * FROM cases WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
        return dict(row)

    def recent_cases(self, guild_id: int, limit: int = 10) -> list:
        """Most recent cases for a guild, newest first."""
        rows = self.conn.execute(
            "SELECT * FROM cases WHERE guild_id = ? "
            "ORDER BY case_number DESC LIMIT ?",
            (guild_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]

    def user_cases(self, guild_id: int, user_id: int, limit: int = 10) -> list:
        rows = self.conn.execute(
            "SELECT * FROM cases WHERE guild_id = ? AND user_id = ? "
            "ORDER BY case_number DESC LIMIT ?",
            (guild_id, user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_case(self, guild_id: int, case_number: int):
        """One case by its per-guild case number, or None."""
        row = self.conn.execute(
            "SELECT * FROM cases WHERE guild_id = ? AND case_number = ?",
            (guild_id, case_number),
        ).fetchone()
        return dict(row) if row else None

    def update_reason(self, guild_id: int, case_number: int,
                      new_reason: str):
        """Change a case's stored reason; returns the updated case or None."""
        cur = self.conn.execute(
            "UPDATE cases SET reason = ? WHERE guild_id = ? AND case_number = ?",
            (new_reason, guild_id, case_number),
        )
        self.conn.commit()
        if cur.rowcount == 0:
            return None
        return self.get_case(guild_id, case_number)

    def count_cases(self, guild_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM cases WHERE guild_id = ?", (guild_id,)
        ).fetchone()
        return row["n"]
