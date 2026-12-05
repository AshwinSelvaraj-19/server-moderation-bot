"""Tests for the shared permission + hierarchy checks (bot/checks.py).

Uses lightweight mock guild/member objects — no Discord connection.
These are the same rules the terminal operations and the slash
commands both enforce.
"""
from types import SimpleNamespace

from bot.checks import (can_moderate, check_guild_permission,
                        check_invoker_can_moderate, check_member_moderatable)


def _role(position):
    role = SimpleNamespace(name=f"role-{position}", position=position)
    # discord.Role comparison uses position; emulate with __ge__ via a class.
    return role


class FakeRole:
    def __init__(self, position):
        self.position = position
        self.name = f"role-{position}"

    def __ge__(self, other):
        return self.position >= other.position

    def __lt__(self, other):
        return self.position < other.position


class FakeMember:
    def __init__(self, member_id, top_position):
        self.id = member_id
        self.top_role = FakeRole(top_position)


def _guild(bot_top=10, owner_id=1, bot_id=2, ban=True, kick=True, timeout=True):
    perms = SimpleNamespace(ban_members=ban, kick_members=kick,
                            moderate_members=timeout, manage_messages=True,
                            manage_channels=True, manage_nicknames=True,
                            manage_roles=True)
    bot_member = FakeMember(bot_id, bot_top)
    bot_member.guild_permissions = perms
    owner = FakeMember(owner_id, 99)
    return SimpleNamespace(me=bot_member, owner=owner,
                           guild_permissions=perms)


def test_bot_missing_permission_blocks():
    guild = _guild(ban=False)
    ok, missing = check_guild_permission(guild, "ban_members")
    assert ok is False
    assert missing == "Ban Members"


def test_bot_has_permission_passes():
    guild = _guild()
    ok, missing = check_guild_permission(guild, "ban_members")
    assert ok is True
    assert missing is None


def test_cannot_moderate_owner():
    guild = _guild()
    ok, reason = check_member_moderatable(guild, guild.owner, "ban")
    assert ok is False
    assert "owner" in reason


def test_cannot_moderate_bot_itself():
    guild = _guild()
    ok, reason = check_member_moderatable(guild, guild.me, "ban")
    assert ok is False
    assert "bot itself" in reason


def test_cannot_moderate_higher_role():
    guild = _guild(bot_top=10)
    high = FakeMember(5, 50)
    ok, reason = check_member_moderatable(guild, high, "ban")
    assert ok is False
    assert "higher than or equal" in reason


def test_cannot_moderate_equal_role():
    guild = _guild(bot_top=10)
    equal = FakeMember(5, 10)
    ok, _ = check_member_moderatable(guild, equal, "kick")
    assert ok is False


def test_can_moderate_lower_role():
    guild = _guild(bot_top=10)
    low = FakeMember(5, 1)
    ok, reason = check_member_moderatable(guild, low, "ban")
    assert ok is True
    assert reason == "Can ban"


def test_can_moderate_combined_ok():
    guild = _guild()
    low = FakeMember(5, 1)
    ok, reason = can_moderate(guild, low, "ban_members", "ban")
    assert ok is True
    assert reason is None


def test_can_moderate_combined_blocks_on_permission():
    guild = _guild(ban=False)
    low = FakeMember(5, 1)
    ok, reason = can_moderate(guild, low, "ban_members", "ban")
    assert ok is False
    assert "Ban Members" in reason


def test_invoker_cannot_moderate_self():
    guild = _guild()
    invoker = FakeMember(7, 5)
    interaction = SimpleNamespace(user=invoker, guild=guild)
    ok, reason = check_invoker_can_moderate(interaction, invoker, "kick")
    assert ok is False
    assert "yourself" in reason


def test_invoker_cannot_moderate_higher_role():
    guild = _guild()
    invoker = FakeMember(7, 5)
    target = FakeMember(8, 9)
    interaction = SimpleNamespace(user=invoker, guild=guild)
    ok, _ = check_invoker_can_moderate(interaction, target, "kick")
    assert ok is False


def test_invoker_can_moderate_lower_role():
    guild = _guild()
    invoker = FakeMember(7, 9)
    target = FakeMember(8, 2)
    interaction = SimpleNamespace(user=invoker, guild=guild)
    ok, _ = check_invoker_can_moderate(interaction, target, "kick")
    assert ok is True
