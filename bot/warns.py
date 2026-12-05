"""Persistent warn store (SQLite, stdlib only).

Unit-testable without Discord: every method takes plain ints/strings.
One row per warn; ``case_number`` is a per-guild incrementing number
shared with the modlog case log (see ``bot/cases.py`` — warns get their
own sequence so a warn's case number is stable for ``/warnings``).
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS warns (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    moderator_id INTEGER NOT NULL,
    reason TEXT NOT NULL DEFAULT 'No reason given',
    created_at TEXT NOT NULL,
    case_number INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_warns_guild_user ON warns (guild_id, user_id);
"""


class WarnStore:
    """SQLite-backed warn storage."""

    def __init__(self, db_path: str | Path = ":memory:"):
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self):
        self.conn.close()

    def add_warn(self, guild_id: int, user_id: int, moderator_id: int,
                 reason: str = "No reason given") -> dict:
        """Add a warn and return it as a dict (with case_number)."""
        now = datetime.now(timezone.utc).isoformat()
        cur = self.conn.execute(
            "SELECT COALESCE(MAX(case_number), 0) + 1 AS next_case "
            "FROM warns WHERE guild_id = ?",
            (guild_id,),
        )
        case_number = cur.fetchone()["next_case"]
        cur = self.conn.execute(
            "INSERT INTO warns (guild_id, user_id, moderator_id, reason, "
            "created_at, case_number) VALUES (?, ?, ?, ?, ?, ?)",
            (guild_id, user_id, moderator_id, reason, now, case_number),
        )
        self.conn.commit()
        return self.get_warn(cur.lastrowid)

    def get_warn(self, warn_id: int):
        row = self.conn.execute(
            "SELECT * FROM warns WHERE id = ?", (warn_id,)
        ).fetchone()
        return dict(row) if row else None

    def list_warnings(self, guild_id: int, user_id: int) -> list:
        """All warns for a user in a guild, oldest first."""
        rows = self.conn.execute(
            "SELECT * FROM warns WHERE guild_id = ? AND user_id = ? "
            "ORDER BY case_number ASC",
            (guild_id, user_id),
        ).fetchall()
        return [dict(r) for r in rows]

    def count_warnings(self, guild_id: int, user_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM warns WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        ).fetchone()
        return row["n"]

    def clear_warnings(self, guild_id: int, user_id: int) -> int:
        """Delete all warns for a user; returns how many were removed."""
        cur = self.conn.execute(
            "DELETE FROM warns WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        )
        self.conn.commit()
        return cur.rowcount

    def remove_warn(self, guild_id: int, case_number: int) -> bool:
        """Delete one warn by its case number; True if something was deleted."""
        cur = self.conn.execute(
            "DELETE FROM warns WHERE guild_id = ? AND case_number = ?",
            (guild_id, case_number),
        )
        self.conn.commit()
        return cur.rowcount > 0
