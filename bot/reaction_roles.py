"""Reaction roles — bind an emoji on a message to a role (store + keys).

``/reactionrole`` binds (message, emoji) → role; the listeners grant
the role when a user reacts with that emoji and remove it when the
reaction is removed. Emoji matching is canonicalised so a binding
made with ``<:name:id>`` matches the same emoji coming back from a
raw reaction payload, and unicode emoji match by their character.
"""
import re
import sqlite3
from pathlib import Path

CUSTOM_EMOJI_RE = re.compile(r"^<(?P<animated>a)?:(?P<name>[A-Za-z0-9_]+):(?P<id>\d+)>$")

SCHEMA = """
CREATE TABLE IF NOT EXISTS reaction_roles (
    guild_id INTEGER NOT NULL,
    message_id INTEGER NOT NULL,
    emoji TEXT NOT NULL,
    role_id INTEGER NOT NULL,
    PRIMARY KEY (guild_id, message_id, emoji)
);
"""


def emoji_key(value) -> str:
    """Canonical key for an emoji, from a string or a PartialEmoji.

    Custom emoji → ``<:name:id>`` (or ``<a:name:id>`` when animated);
    unicode emoji → the character itself. Raises ValueError on
    anything that is not an emoji.
    """
    if value is None:
        raise ValueError("No emoji given")
    # discord.PartialEmoji (or a duck-typed equivalent).
    if hasattr(value, "is_custom_emoji"):
        if value.is_custom_emoji():
            name = getattr(value, "name", "") or ""
            emoji_id = getattr(value, "id", None)
            if not name or not emoji_id:
                raise ValueError("Custom emoji is missing a name or id")
            animated = "a" if getattr(value, "animated", False) else ""
            return f"<{animated}:{name}:{emoji_id}>"
        return str(value)
    text = str(value).strip()
    if not text:
        raise ValueError("Empty emoji")
    match = CUSTOM_EMOJI_RE.match(text)
    if match:
        animated = "a" if match.group("animated") else ""
        return f"<{animated}:{match.group('name')}:{match.group('id')}>"
    if len(text) == 1 or any(ord(ch) > 127 for ch in text):
        return text
    raise ValueError(f"Not an emoji: {text!r}")


def parse_custom_emoji(text: str) -> dict | None:
    """``{"name": ..., "id": ..., "animated": bool}`` for ``<:name:id>``."""
    match = CUSTOM_EMOJI_RE.match((text or "").strip())
    if not match:
        return None
    return {"name": match.group("name"), "id": int(match.group("id")),
            "animated": bool(match.group("animated"))}


class ReactionRoleStore:
    """SQLite-backed (message, emoji) → role bindings."""

    def __init__(self, db_path: str | Path = ":memory:"):
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self):
        self.conn.close()

    def bind(self, guild_id: int, message_id: int, emoji, role_id: int) -> dict:
        """Create/replace a binding; returns it as a dict."""
        key = emoji_key(emoji)
        self.conn.execute(
            "INSERT INTO reaction_roles (guild_id, message_id, emoji, role_id) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(guild_id, message_id, emoji) DO UPDATE SET "
            "role_id = excluded.role_id",
            (guild_id, message_id, key, int(role_id)),
        )
        self.conn.commit()
        return {"guild_id": guild_id, "message_id": message_id,
                "emoji": key, "role_id": int(role_id)}

    def unbind(self, guild_id: int, message_id: int, emoji) -> bool:
        """Remove a binding; True if one existed."""
        key = emoji_key(emoji)
        cur = self.conn.execute(
            "DELETE FROM reaction_roles WHERE guild_id = ? AND message_id = ? "
            "AND emoji = ?",
            (guild_id, message_id, key),
        )
        self.conn.commit()
        return cur.rowcount > 0

    def get_role(self, guild_id: int, message_id: int, emoji):
        """Role id bound to (message, emoji), or None."""
        try:
            key = emoji_key(emoji)
        except ValueError:
            return None
        row = self.conn.execute(
            "SELECT role_id FROM reaction_roles WHERE guild_id = ? "
            "AND message_id = ? AND emoji = ?",
            (guild_id, message_id, key),
        ).fetchone()
        return row["role_id"] if row else None

    def list_for_guild(self, guild_id: int) -> list:
        rows = self.conn.execute(
            "SELECT * FROM reaction_roles WHERE guild_id = ? "
            "ORDER BY message_id ASC, emoji ASC",
            (guild_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def list_for_message(self, guild_id: int, message_id: int) -> list:
        rows = self.conn.execute(
            "SELECT * FROM reaction_roles WHERE guild_id = ? AND message_id = ? "
            "ORDER BY emoji ASC",
            (guild_id, message_id),
        ).fetchall()
        return [dict(r) for r in rows]
