"""Invite tracking — who invited whom (pure logic + SQLite store).

Discord does not tell the bot which invite a new member used, so the
cog snapshots the guild's invites on startup and, on every join,
re-fetches them and diffs the ``uses`` counts: the invite whose count
went up is the one the new member used.

All diffing works on plain objects with ``.code``, ``.uses`` and
``.inviter`` (``.id``), so it is unit-testable without Discord.
"""
import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS member_invites (
    guild_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    inviter_id INTEGER,
    invite_code TEXT,
    joined_at TEXT NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
"""


def snapshot_invites(invites) -> dict:
    """``{code: {"uses": n, "inviter_id": id}}`` for a list of invites."""
    snapshot = {}
    for invite in invites:
        inviter = getattr(invite, "inviter", None)
        snapshot[invite.code] = {
            "uses": int(getattr(invite, "uses", 0) or 0),
            "inviter_id": getattr(inviter, "id", None) if inviter else None,
        }
    return snapshot


def find_used_invite(old_snapshot: dict, new_invites) -> dict | None:
    """Which invite was used between two snapshots?

    Returns ``{"code": ..., "inviter_id": ..., "uses": ...}`` for the
    invite whose ``uses`` increased the most, or None when nothing
    changed (vanity URL / unknown invite / OAuth join).
    """
    best = None
    best_delta = 0
    for invite in new_invites:
        inviter = getattr(invite, "inviter", None)
        uses = int(getattr(invite, "uses", 0) or 0)
        old = old_snapshot.get(invite.code)
        old_uses = old["uses"] if old else 0
        delta = uses - old_uses
        # A brand-new invite that already has uses also counts.
        if delta > best_delta:
            best_delta = delta
            best = {
                "code": invite.code,
                "inviter_id": getattr(inviter, "id", None) if inviter else None,
                "uses": uses,
            }
    return best


class InviteStore:
    """SQLite-backed record of who invited each member."""

    def __init__(self, db_path: str | Path = ":memory:"):
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self):
        self.conn.close()

    def record_invite(self, guild_id: int, user_id: int,
                      inviter_id: int | None, invite_code: str | None,
                      joined_at: str = "") -> None:
        self.conn.execute(
            "INSERT INTO member_invites (guild_id, user_id, inviter_id, "
            "invite_code, joined_at) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(guild_id, user_id) DO UPDATE SET "
            "inviter_id = excluded.inviter_id, "
            "invite_code = excluded.invite_code, "
            "joined_at = excluded.joined_at",
            (guild_id, user_id, inviter_id, invite_code, joined_at),
        )
        self.conn.commit()

    def get_inviter(self, guild_id: int, user_id: int) -> dict | None:
        """``{"inviter_id": ..., "invite_code": ...}`` or None."""
        row = self.conn.execute(
            "SELECT inviter_id, invite_code FROM member_invites "
            "WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        ).fetchone()
        return dict(row) if row else None

    def count_for(self, guild_id: int, inviter_id: int) -> int:
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM member_invites "
            "WHERE guild_id = ? AND inviter_id = ?",
            (guild_id, inviter_id),
        ).fetchone()
        return row["n"]

    def invite_counts(self, guild_id: int, limit: int = 10) -> list:
        """Top inviters in a guild: ``[{"inviter_id": ..., "count": n}]``."""
        rows = self.conn.execute(
            "SELECT inviter_id, COUNT(*) AS count FROM member_invites "
            "WHERE guild_id = ? AND inviter_id IS NOT NULL "
            "GROUP BY inviter_id ORDER BY count DESC, inviter_id ASC LIMIT ?",
            (guild_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


class InviteCache:
    """Per-guild invite snapshots, keyed by guild id."""

    def __init__(self):
        self._snapshots: dict[int, dict] = {}

    def set(self, guild_id: int, invites) -> None:
        self._snapshots[guild_id] = snapshot_invites(invites)

    def refresh(self, guild_id: int, invites) -> dict | None:
        """Diff against the stored snapshot and store the new one.

        Returns the used invite (or None) and updates the snapshot
        either way, so the next join diffs against fresh data.
        """
        old = self._snapshots.get(guild_id, {})
        used = find_used_invite(old, invites)
        self._snapshots[guild_id] = snapshot_invites(invites)
        return used
