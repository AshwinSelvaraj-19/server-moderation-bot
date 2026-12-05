"""Support tickets / modmail (SQLite store + transcript builder).

``/ticket`` opens a private text channel only the opener and the
moderators can see; ``/close`` writes a plain-text transcript of the
channel history and deletes the channel. The transcript builder is a
pure function over plain message dicts, so it is unit-testable.
"""
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

TICKET_CATEGORY_NAME = "Tickets"

SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER NOT NULL,
    channel_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    reason TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL,
    closed_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_tickets_guild_status ON tickets (guild_id, status);
CREATE INDEX IF NOT EXISTS idx_tickets_channel ON tickets (channel_id);
"""


def build_transcript(channel_name: str, messages: list) -> str:
    """Plain-text transcript from message dicts.

    Each message: ``{"author": str, "created_at": str,
    "content": str, "attachments": [str, ...]}``. Returns the full
    transcript text (header + one line per message).
    """
    lines = [
        f"Heaven Moderation System — ticket transcript for #{channel_name}",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        f"Messages: {len(messages)}",
        "-" * 60,
    ]
    for msg in messages:
        when = (msg.get("created_at") or "")[:16].replace("T", " ")
        author = msg.get("author", "Unknown")
        content = msg.get("content") or "(no text)"
        lines.append(f"[{when}] {author}: {content}")
        for attachment in msg.get("attachments") or []:
            lines.append(f"[{when}] {author} attached: {attachment}")
    return "\n".join(lines) + "\n"


def ticket_channel_name(username: str, ticket_id: int) -> str:
    """Channel name for a new ticket (Discord-safe, lowercase)."""
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "-" for ch in
                   username.lower()).strip("-") or "user"
    return f"ticket-{safe}-{ticket_id}"


class TicketStore:
    """SQLite-backed ticket storage."""

    def __init__(self, db_path: str | Path = ":memory:"):
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self):
        self.conn.close()

    def open_ticket(self, guild_id: int, channel_id: int, user_id: int,
                    reason: str = "") -> dict:
        """Record a new open ticket; returns it as a dict."""
        now = datetime.now(timezone.utc).isoformat()
        cur = self.conn.execute(
            "INSERT INTO tickets (guild_id, channel_id, user_id, reason, "
            "status, created_at) VALUES (?, ?, ?, ?, 'open', ?)",
            (guild_id, channel_id, user_id, reason, now),
        )
        self.conn.commit()
        return self.get_ticket(cur.lastrowid)

    def get_ticket(self, ticket_id: int):
        row = self.conn.execute(
            "SELECT * FROM tickets WHERE id = ?", (ticket_id,)).fetchone()
        return dict(row) if row else None

    def set_channel(self, ticket_id: int, channel_id: int) -> None:
        """Point a ticket row at its real channel (after creation)."""
        self.conn.execute(
            "UPDATE tickets SET channel_id = ? WHERE id = ?",
            (channel_id, ticket_id))
        self.conn.commit()

    def get_ticket_by_channel(self, channel_id: int):
        """The open ticket for a channel, or None."""
        row = self.conn.execute(
            "SELECT * FROM tickets WHERE channel_id = ? AND status = 'open'",
            (channel_id,),
        ).fetchone()
        return dict(row) if row else None

    def get_open_ticket_for_user(self, guild_id: int, user_id: int):
        """A user's already-open ticket in a guild, or None."""
        row = self.conn.execute(
            "SELECT * FROM tickets WHERE guild_id = ? AND user_id = ? "
            "AND status = 'open' ORDER BY id DESC LIMIT 1",
            (guild_id, user_id),
        ).fetchone()
        return dict(row) if row else None

    def list_open_tickets(self, guild_id: int) -> list:
        rows = self.conn.execute(
            "SELECT * FROM tickets WHERE guild_id = ? AND status = 'open' "
            "ORDER BY id ASC",
            (guild_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def close_ticket(self, ticket_id: int) -> dict | None:
        """Mark a ticket closed; returns the updated ticket or None."""
        now = datetime.now(timezone.utc).isoformat()
        cur = self.conn.execute(
            "UPDATE tickets SET status = 'closed', closed_at = ? "
            "WHERE id = ? AND status = 'open'",
            (now, ticket_id),
        )
        self.conn.commit()
        if cur.rowcount == 0:
            return None
        return self.get_ticket(ticket_id)
