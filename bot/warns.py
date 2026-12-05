"""Persistent warn store (SQLite, stdlib only).

Unit-testable without Discord: every method takes plain ints/strings.
One row per warn; ``case_number`` is a per-guild incrementing number
shared with the modlog case log (see ``bot/cases.py`` — warns get their
own sequence so a warn's case number is stable for ``/warnings``).
"""
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Strike escalation ladder — applied when a member is warned.
# Each step is what happens when the member's total strike count reaches
# that number. Strikes beyond the last step repeat the last step (ban).
# Per-guild ladders (bot/guild_settings.py) override this default.
DEFAULT_LADDER = [
    {"strikes": 1, "action": "warn"},
    {"strikes": 2, "action": "timeout", "minutes": 10},
    {"strikes": 3, "action": "timeout", "minutes": 60},
    {"strikes": 4, "action": "kick"},
    {"strikes": 5, "action": "ban"},
]


def escalation_action(strikes: int, ladder=None) -> dict | None:
    """The ladder step for a given strike count (None when 0 strikes).

    Returns a copy of the step dict, e.g. ``{"action": "timeout",
    "minutes": 10}``. Counts above the last step return the last step.
    """
    if strikes < 1:
        return None
    steps = sorted(ladder or DEFAULT_LADDER, key=lambda s: s["strikes"])
    if not steps:
        return None
    step = steps[0]
    for candidate in steps:
        if strikes >= candidate["strikes"]:
            step = candidate
        else:
            break
    return dict(step)


def next_escalation_action(strikes: int, ladder=None) -> dict | None:
    """The step that will apply on the member's *next* strike."""
    return escalation_action(strikes + 1, ladder)


def describe_step(step: dict | None) -> str:
    """Human-readable description of a ladder step."""
    if step is None:
        return "no action"
    action = step.get("action", "warn")
    if action == "warn":
        return "warn only"
    if action == "timeout":
        return f"timeout for {step.get('minutes', 60)} minutes"
    if action == "kick":
        return "kick"
    if action == "ban":
        return "ban"
    return action


async def apply_escalation(bot, guild, member, strikes: int, ladder=None,
                           actor=None) -> str:
    """Apply the ladder step for ``strikes`` to ``member`` in Discord.

    Returns a human-readable summary of what happened (or why nothing
    could be applied). Warn-only steps and 0 strikes apply nothing.
    The action is also written to the modlog as an "Escalation" case.
    """
    step = escalation_action(strikes, ladder)
    if step is None or step.get("action") == "warn":
        return "Warn recorded — no further action at this strike."
    action = step["action"]
    reason = f"Strike escalation ({strikes} strikes): {describe_step(step)}"
    try:
        if action == "timeout":
            await member.timeout(timedelta(minutes=int(step.get("minutes", 60))),
                                 reason=reason)
        elif action == "kick":
            await member.kick(reason=reason)
        elif action == "ban":
            await member.ban(reason=reason, delete_message_days=0)
        else:
            return f"Unknown escalation action: {action!r} — nothing applied."
    except Exception as exc:  # noqa: BLE001 — missing permission must not crash /warn
        return (f"Escalation ({describe_step(step)}) could not be applied: {exc}")
    try:
        from bot.modlog import log_action
        await log_action(bot, guild, f"Escalation: {action.title()}", member.id,
                         member, actor or getattr(bot, "user", None),
                         f"{strikes} strikes — {describe_step(step)}")
    except Exception:  # noqa: BLE001 — logging must never break escalation
        pass
    return f"⚠️ Escalation applied: {describe_step(step)}."


def is_warn_expired(created_at: str, decay_days: int,
                    now: datetime | None = None) -> bool:
    """True if a warn created at ``created_at`` (ISO timestamp) is older
    than ``decay_days``. ``decay_days <= 0`` means warns never expire."""
    if not decay_days or decay_days <= 0:
        return False
    try:
        created = datetime.fromisoformat(created_at)
    except (TypeError, ValueError):
        return False
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    return (now - created) > timedelta(days=decay_days)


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

    def list_warnings(self, guild_id: int, user_id: int,
                      decay_days: int = 0,
                      now: datetime | None = None) -> list:
        """All warns for a user in a guild, oldest first.

        With ``decay_days > 0``, warns older than that many days are
        hidden (they have decayed). ``decay_days=0`` (default) never
        hides anything, preserving the pre-decay behaviour.
        """
        rows = self.conn.execute(
            "SELECT * FROM warns WHERE guild_id = ? AND user_id = ? "
            "ORDER BY case_number ASC",
            (guild_id, user_id),
        ).fetchall()
        warns = [dict(r) for r in rows]
        if decay_days and decay_days > 0:
            warns = [w for w in warns
                     if not is_warn_expired(w["created_at"], decay_days, now)]
        return warns

    def count_warnings(self, guild_id: int, user_id: int,
                       decay_days: int = 0,
                       now: datetime | None = None) -> int:
        """Active (non-decayed) warn count for a user."""
        if decay_days and decay_days > 0:
            return len(self.list_warnings(guild_id, user_id, decay_days, now))
        row = self.conn.execute(
            "SELECT COUNT(*) AS n FROM warns WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        ).fetchone()
        return row["n"]

    def expired_warnings(self, guild_id: int, decay_days: int,
                         now: datetime | None = None) -> list:
        """Warns in a guild that have decayed (for display / sweeping)."""
        rows = self.conn.execute(
            "SELECT * FROM warns WHERE guild_id = ? ORDER BY case_number ASC",
            (guild_id,),
        ).fetchall()
        return [dict(r) for r in rows
                if is_warn_expired(r["created_at"], decay_days, now)]

    def sweep_expired(self, guild_id: int, decay_days: int,
                      now: datetime | None = None) -> int:
        """Permanently delete decayed warns for a guild.

        Returns how many were removed. ``decay_days <= 0`` removes nothing.
        """
        if not decay_days or decay_days <= 0:
            return 0
        expired = self.expired_warnings(guild_id, decay_days, now)
        if not expired:
            return 0
        ids = [w["id"] for w in expired]
        placeholders = ",".join("?" for _ in ids)
        cur = self.conn.execute(
            f"DELETE FROM warns WHERE id IN ({placeholders})", ids)
        self.conn.commit()
        return cur.rowcount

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
