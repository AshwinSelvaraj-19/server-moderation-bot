"""Server backup + settings import (pure builders / validators).

``/backup`` exports roles, channels and the guild's settings as JSON.
It NEVER includes tokens, member data, or message content — the
builder only reads role/channel/settings attributes.

``/importsettings`` only ever applies guild-settings fields (never
roles or channels) and only after ``validate_import`` passes strict
shape checks. Both functions are pure and unit-testable.
"""
import copy

BACKUP_VERSION = 1

# Guild-settings keys /importsettings is allowed to apply, with the
# type each one must have. Anything else in the file is rejected.
ALLOWED_SETTINGS = {
    "modlog_channel_id": (int, type(None)),
    "warn_limit": (int, type(None)),
    "escalation_ladder": (list, type(None)),
    "antinuke": (dict,),
    "log": (dict,),
    "quarantine_role_id": (int, type(None)),
    "automod": (dict,),
    "warn_decay_days": (int,),
    "ghost_ping_warn": (bool,),
    "ghost_ping_window_seconds": (int,),
    "verification": (dict,),
}

# Keys that must never appear in a backup/import file.
FORBIDDEN_KEYS = {"token", "discord_bot_token", "bot_token", "password",
                  "secret", "members", "messages", "member_data"}


def _role_to_dict(role) -> dict:
    perms = getattr(role, "permissions", None)
    return {
        "name": getattr(role, "name", "?"),
        "color": getattr(getattr(role, "color", None), "value", 0),
        "permissions": getattr(perms, "value", 0) if perms is not None else 0,
        "position": getattr(role, "position", 0),
        "hoist": bool(getattr(role, "hoist", False)),
        "mentionable": bool(getattr(role, "mentionable", False)),
    }


def _channel_to_dict(channel) -> dict:
    return {
        "name": getattr(channel, "name", "?"),
        "type": str(getattr(channel, "type", "?")),
        "position": getattr(channel, "position", 0),
        "category_id": getattr(getattr(channel, "category", None), "id", None),
        "topic": getattr(channel, "topic", None),
        "nsfw": bool(getattr(channel, "nsfw", False)),
        "slowmode_delay": getattr(channel, "slowmode_delay", 0),
    }


def build_backup(guild, settings: dict) -> dict:
    """Build the backup dict for a guild (duck-typed ``guild``).

    Roles are sorted by position (highest first, as Discord shows
    them); channels by category then position. No tokens, no member
    data, no messages — ever.
    """
    roles = sorted(getattr(guild, "roles", []) or [],
                   key=lambda r: getattr(r, "position", 0), reverse=True)
    channels = sorted(getattr(guild, "channels", []) or [],
                      key=lambda c: (getattr(getattr(c, "category", None),
                                             "position", -1),
                                     getattr(c, "position", 0)))
    return {
        "version": BACKUP_VERSION,
        "app": "Heaven Moderation System",
        "guild_id": getattr(guild, "id", None),
        "guild_name": getattr(guild, "name", "?"),
        "roles": [_role_to_dict(r) for r in roles],
        "channels": [_channel_to_dict(c) for c in channels],
        "settings": copy.deepcopy(settings or {}),
    }


def _contains_forbidden_key(obj, depth: int = 0) -> str | None:
    """Name of a forbidden key found anywhere in ``obj``, or None."""
    if depth > 6:
        return None
    if isinstance(obj, dict):
        for key, value in obj.items():
            if str(key).lower() in FORBIDDEN_KEYS:
                return str(key)
            found = _contains_forbidden_key(value, depth + 1)
            if found:
                return found
    elif isinstance(obj, list):
        for value in obj:
            found = _contains_forbidden_key(value, depth + 1)
            if found:
                return found
    return None


def _valid_ladder(ladder) -> bool:
    if not isinstance(ladder, list) or not ladder:
        return False
    for step in ladder:
        if not isinstance(step, dict):
            return False
        if not isinstance(step.get("strikes"), int) or step["strikes"] < 1:
            return False
        if step.get("action") not in ("warn", "timeout", "kick", "ban"):
            return False
        if step["action"] == "timeout" and not isinstance(
                step.get("minutes"), int):
            return False
    return True


def validate_import(data) -> tuple[bool, str, dict]:
    """Strictly validate an imported settings file.

    Returns ``(ok, error_message, cleaned_settings)``. The cleaned
    settings contain ONLY allowlisted guild-settings keys with the
    right types — roles/channels in the file are ignored entirely
    (import never touches them).
    """
    if not isinstance(data, dict):
        return False, "File must contain a JSON object.", {}
    forbidden = _contains_forbidden_key(data)
    if forbidden:
        return False, f"File contains a forbidden key: {forbidden!r}.", {}
    if data.get("version") != BACKUP_VERSION:
        return False, (f"Unsupported backup version: "
                       f"{data.get('version')!r} (expected {BACKUP_VERSION})."), {}
    settings = data.get("settings")
    if not isinstance(settings, dict):
        return False, "File has no 'settings' object to import.", {}
    cleaned = {}
    for key, value in settings.items():
        if key not in ALLOWED_SETTINGS:
            return False, f"Unknown settings key: {key!r}.", {}
        if not isinstance(value, ALLOWED_SETTINGS[key]):
            return False, (f"Settings key {key!r} has the wrong type "
                           f"(got {type(value).__name__})."), {}
        if key == "warn_decay_days" and value < 0:
            return False, "warn_decay_days cannot be negative.", {}
        if key == "ghost_ping_window_seconds" and value < 5:
            return False, "ghost_ping_window_seconds must be at least 5.", {}
        if key == "escalation_ladder" and value is not None \
                and not _valid_ladder(value):
            return False, "escalation_ladder is malformed.", {}
        cleaned[key] = copy.deepcopy(value)
    if not cleaned:
        return False, "File contains no settings to import.", {}
    return True, "", cleaned
