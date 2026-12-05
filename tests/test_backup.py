"""Tests for server backup + settings import (bot/backup.py)."""
from types import SimpleNamespace

from bot.backup import build_backup, validate_import


def _role(name, position, color=0, permissions=0):
    return SimpleNamespace(
        name=name, position=position,
        color=SimpleNamespace(value=color),
        permissions=SimpleNamespace(value=permissions),
        hoist=False, mentionable=False)


def _channel(name, position, category=None):
    return SimpleNamespace(
        name=name, position=position, type="text", category=category,
        topic=None, nsfw=False, slowmode_delay=0)


def _guild():
    return SimpleNamespace(
        id=7, name="Test Server",
        roles=[_role("@everyone", 0), _role("Mods", 5, color=0xFF0000,
                                           permissions=8)],
        channels=[_channel("general", 0), _channel("rules", 1)])


def test_build_backup_shape():
    data = build_backup(_guild(), {"warn_decay_days": 30})
    assert data["version"] == 1
    assert data["guild_id"] == 7
    assert data["guild_name"] == "Test Server"
    assert [r["name"] for r in data["roles"]] == ["Mods", "@everyone"]
    assert data["roles"][0]["color"] == 0xFF0000
    assert data["roles"][0]["permissions"] == 8
    assert [c["name"] for c in data["channels"]] == ["general", "rules"]
    assert data["settings"] == {"warn_decay_days": 30}
    # Never any secrets or member data in a backup.
    blob = str(data).lower()
    assert "token" not in blob
    assert "member" not in blob
    assert "password" not in blob


def test_validate_import_happy_path():
    data = build_backup(_guild(), {"warn_decay_days": 30,
                                   "ghost_ping_warn": True})
    ok, error, cleaned = validate_import(data)
    assert ok is True
    assert error == ""
    assert cleaned == {"warn_decay_days": 30, "ghost_ping_warn": True}


def test_validate_import_rejects_bad_shapes():
    assert validate_import("nope")[0] is False
    assert validate_import({"version": 99, "settings": {}})[0] is False
    assert validate_import({"version": 1})[0] is False
    assert validate_import({"version": 1, "settings": {}})[0] is False
    assert validate_import({"version": 1,
                            "settings": {"unknown_key": 1}})[0] is False
    assert validate_import({"version": 1,
                            "settings": {"warn_decay_days": "soon"}})[0] is False
    assert validate_import({"version": 1,
                            "settings": {"warn_decay_days": -1}})[0] is False
    assert validate_import({"version": 1,
                            "settings": {"ghost_ping_window_seconds": 1}})[0] is False
    assert validate_import({"version": 1, "settings": {
        "escalation_ladder": [{"strikes": 1, "action": "explode"}]}})[0] is False


def test_validate_import_rejects_forbidden_keys():
    data = build_backup(_guild(), {})
    data["settings"]["token"] = "abc123"
    assert validate_import(data)[0] is False
    data = build_backup(_guild(), {})
    data["members"] = [{"id": 1}]
    assert validate_import(data)[0] is False


def test_validate_import_ignores_roles_and_channels():
    # Roles/channels in the file are ignored — import never touches them.
    data = build_backup(_guild(), {"warn_decay_days": 7})
    data["roles"] = [{"name": "Hacker", "permissions": 8}]
    ok, _, cleaned = validate_import(data)
    assert ok is True
    assert cleaned == {"warn_decay_days": 7}
