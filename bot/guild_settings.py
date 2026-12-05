"""Per-guild settings store (SQLite, stdlib only).

One row per guild, holding a JSON dict of overrides. Anything not set
falls back to the file/env defaults: ``config/automod.json`` for AutoMod
rules, ``config/settings.py`` (env vars) for ``warn_limit`` and the
modlog channel, and the built-in defaults below.

Unit-testable without Discord: every method takes plain ints/dicts.
"""
import copy
import json
import sqlite3
from pathlib import Path

from bot.warns import DEFAULT_LADDER

DEFAULT_ANTINUKE = {
    "enabled": True,
    "window_seconds": 30,
    "thresholds": {
        "channel_delete": 3,
        "channel_create": 3,
        "ban": 3,
        "kick": 3,
        "role_delete": 3,
        "member_remove": 5,
    },
}

DEFAULT_LOG = {
    "message_delete": True,
    "message_edit": True,
    "member_join": True,
    "member_remove": True,
    "nick_change": True,
    "ghost_ping": True,
}

DEFAULT_VERIFICATION = {
    "channel_id": None,
    "verified_role_id": None,
    "unverified_role_id": None,
    "message_id": None,
}

DEFAULT_SETTINGS = {
    "modlog_channel_id": None,
    "warn_limit": None,  # None = use the WARN_LIMIT env var
    "escalation_ladder": None,  # None = use DEFAULT_LADDER
    "antinuke": copy.deepcopy(DEFAULT_ANTINUKE),
    "log": copy.deepcopy(DEFAULT_LOG),
    "quarantine_role_id": None,
    "automod": {},  # per-guild AutoMod rule overrides (deep-merged)
    "warn_decay_days": 90,  # warns older than this stop counting (0 = never)
    "ghost_ping_warn": False,  # also warn members who ghost-ping
    "ghost_ping_window_seconds": 60,  # delete within this long counts as ghost-ping
    "verification": copy.deepcopy(DEFAULT_VERIFICATION),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS guild_settings (
    guild_id INTEGER PRIMARY KEY,
    settings_json TEXT NOT NULL DEFAULT '{}'
);
"""


def _deep_merge(base: dict, overrides: dict) -> dict:
    """Recursively merge ``overrides`` over ``base`` (copies, no mutation)."""
    merged = copy.deepcopy(base)
    for key, value in (overrides or {}).items():
        if (isinstance(value, dict) and isinstance(merged.get(key), dict)):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def effective_automod_config(file_config: dict, guild_overrides: dict) -> dict:
    """AutoMod config for one guild: file config + guild overrides."""
    return _deep_merge(file_config, guild_overrides or {})


class GuildSettingsStore:
    """SQLite-backed per-guild settings."""

    def __init__(self, db_path: str | Path = ":memory:"):
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def close(self):
        self.conn.close()

    def _stored(self, guild_id: int) -> dict:
        row = self.conn.execute(
            "SELECT settings_json FROM guild_settings WHERE guild_id = ?",
            (guild_id,),
        ).fetchone()
        if not row:
            return {}
        try:
            return json.loads(row["settings_json"])
        except (json.JSONDecodeError, TypeError):
            return {}

    def get_settings(self, guild_id: int) -> dict:
        """Full effective settings for a guild (defaults + stored overrides)."""
        return _deep_merge(DEFAULT_SETTINGS, self._stored(guild_id))

    def update_settings(self, guild_id: int, updates: dict) -> dict:
        """Deep-merge ``updates`` into the guild's stored settings.

        Returns the new effective settings dict.
        """
        stored = _deep_merge(self._stored(guild_id), updates or {})
        self.conn.execute(
            "INSERT INTO guild_settings (guild_id, settings_json) VALUES (?, ?) "
            "ON CONFLICT(guild_id) DO UPDATE SET settings_json = excluded.settings_json",
            (guild_id, json.dumps(stored)),
        )
        self.conn.commit()
        return self.get_settings(guild_id)

    def reset_settings(self, guild_id: int) -> None:
        """Delete a guild's overrides (defaults apply again)."""
        self.conn.execute(
            "DELETE FROM guild_settings WHERE guild_id = ?", (guild_id,))
        self.conn.commit()

    # -- convenience accessors -------------------------------------------
    def modlog_channel_id(self, guild_id: int, env_fallback=None):
        value = self.get_settings(guild_id).get("modlog_channel_id")
        return value if value is not None else env_fallback

    def warn_limit(self, guild_id: int, env_fallback: int = 3) -> int:
        value = self.get_settings(guild_id).get("warn_limit")
        return value if value is not None else env_fallback

    def get_escalation_ladder(self, guild_id: int) -> list:
        """The guild's strike ladder (list of step dicts)."""
        ladder = self.get_settings(guild_id).get("escalation_ladder")
        if not ladder:
            return copy.deepcopy(DEFAULT_LADDER)
        return ladder

    def antinuke_config(self, guild_id: int) -> dict:
        return self.get_settings(guild_id).get("antinuke", copy.deepcopy(DEFAULT_ANTINUKE))

    def log_enabled(self, guild_id: int, event: str) -> bool:
        return bool(self.get_settings(guild_id).get("log", {}).get(event, True))

    def quarantine_role_id(self, guild_id: int):
        return self.get_settings(guild_id).get("quarantine_role_id")

    def automod_overrides(self, guild_id: int) -> dict:
        return self.get_settings(guild_id).get("automod", {}) or {}

    def warn_decay_days(self, guild_id: int) -> int:
        """Days after which a warn stops counting (0 = never decays)."""
        value = self.get_settings(guild_id).get("warn_decay_days", 90)
        try:
            days = int(value)
        except (TypeError, ValueError):
            return 90
        return max(0, days)

    def ghost_ping_warn(self, guild_id: int) -> bool:
        return bool(self.get_settings(guild_id).get("ghost_ping_warn", False))

    def ghost_ping_window_seconds(self, guild_id: int) -> int:
        try:
            return max(5, int(self.get_settings(guild_id).get(
                "ghost_ping_window_seconds", 60)))
        except (TypeError, ValueError):
            return 60

    def verification_config(self, guild_id: int) -> dict:
        """Verification setup for a guild (channel/role/message ids)."""
        return self.get_settings(guild_id).get(
            "verification", copy.deepcopy(DEFAULT_VERIFICATION))


def resolve_modlog_channel_id(bot, guild_id: int):
    """Modlog channel for a guild: per-guild setting, else env setting."""
    store = getattr(bot, "guild_settings", None)
    if store is not None:
        env_fallback = getattr(getattr(bot, "settings", None),
                               "modlog_channel_id", None)
        return store.modlog_channel_id(guild_id, env_fallback=env_fallback)
    return getattr(getattr(bot, "settings", None), "modlog_channel_id", None)
