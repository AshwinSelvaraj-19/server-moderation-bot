"""Timed moderation actions + quarantine role storage (SQLite, stdlib only).

``TimerStore`` persists actions that must happen later — e.g. unbanning a
tempbanned member when their ban expires — so they still fire after a
restart (the bot processes due timers on startup and every minute).
It also stores a quarantined member's original roles so
``/unquarantine`` can restore them exactly.

Unit-testable without Discord: timestamps are plain epoch seconds.
"""
import json
import sqlite3
import time
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS timers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    action TEXT NOT NULL,
    expires_at REAL NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_timers_expires ON timers (expires_at);
CREATE TABLE IF NOT EXISTS quarantine_roles (
    guild_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    role_ids TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
"""


class TimerStore:
    """SQLite-backed store for due actions and quarantined members' roles."""

    def __init__(self, db_path: str | Path = ":memory:"):
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self):
        self.conn.close()

    # -- timed actions ----------------------------------------------------
    def add_timer(self, guild_id: int, user_id: int, action: str,
                  expires_at: float, reason: str = "") -> dict:
        """Schedule ``action`` for ``user_id`` at ``expires_at`` (epoch secs)."""
        now = datetime.now(timezone.utc).isoformat()
        cur = self.conn.execute(
            "INSERT INTO timers (guild_id, user_id, action, expires_at, "
            "reason, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (guild_id, user_id, action, float(expires_at), reason, now),
        )
        self.conn.commit()
        return self.get_timer(cur.lastrowid)

    def get_timer(self, timer_id: int):
        row = self.conn.execute(
            "SELECT * FROM timers WHERE id = ?", (timer_id,)).fetchone()
        return dict(row) if row else None

    def due_timers(self, now: float | None = None) -> list:
        """All timers whose expiry has passed, oldest first."""
        now = time.time() if now is None else now
        rows = self.conn.execute(
            "SELECT * FROM timers WHERE expires_at <= ? ORDER BY expires_at ASC",
            (now,),
        ).fetchall()
        return [dict(r) for r in rows]

    def list_timers(self, guild_id: int) -> list:
        rows = self.conn.execute(
            "SELECT * FROM timers WHERE guild_id = ? ORDER BY expires_at ASC",
            (guild_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def remove_timer(self, timer_id: int) -> bool:
        cur = self.conn.execute(
            "DELETE FROM timers WHERE id = ?", (timer_id,))
        self.conn.commit()
        return cur.rowcount > 0

    def remove_timers_for(self, guild_id: int, user_id: int, action: str) -> int:
        """Delete matching timers (e.g. manual unban cancels a tempban)."""
        cur = self.conn.execute(
            "DELETE FROM timers WHERE guild_id = ? AND user_id = ? AND action = ?",
            (guild_id, user_id, action),
        )
        self.conn.commit()
        return cur.rowcount

    # -- quarantine role storage ------------------------------------------
    def save_quarantine_roles(self, guild_id: int, user_id: int,
                              role_ids) -> None:
        """Remember a member's roles before quarantine (replaces any old row)."""
        now = datetime.now(timezone.utc).isoformat()
        self.conn.execute(
            "INSERT INTO quarantine_roles (guild_id, user_id, role_ids, created_at) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(guild_id, user_id) DO UPDATE SET "
            "role_ids = excluded.role_ids, created_at = excluded.created_at",
            (guild_id, user_id, json.dumps([int(r) for r in role_ids]), now),
        )
        self.conn.commit()

    def get_quarantine_roles(self, guild_id: int, user_id: int) -> list:
        """The role IDs saved for a quarantined member (empty list if none)."""
        row = self.conn.execute(
            "SELECT role_ids FROM quarantine_roles WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        ).fetchone()
        if not row:
            return []
        try:
            return [int(r) for r in json.loads(row["role_ids"])]
        except (json.JSONDecodeError, TypeError, ValueError):
            return []

    def clear_quarantine_roles(self, guild_id: int, user_id: int) -> bool:
        cur = self.conn.execute(
            "DELETE FROM quarantine_roles WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        )
        self.conn.commit()
        return cur.rowcount > 0
