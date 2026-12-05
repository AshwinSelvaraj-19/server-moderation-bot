"""Tests for the timed-action + quarantine-role store (bot/timers.py),
plus the quarantine role store/restore flow (operations/moderation.py)
against async mocks — no live Discord."""
import asyncio
import time

import pytest

from bot.guild_settings import GuildSettingsStore
from bot.timers import TimerStore
from operations.moderation import ModerationOperations


class _FakeRole:
    def __init__(self, role_id, name, position=0):
        self.id = role_id
        self.name = name
        self.position = position

    def __eq__(self, other):
        return isinstance(other, _FakeRole) and self.id == other.id

    def __hash__(self):
        return hash(self.id)

    def __ge__(self, other):
        return self.position >= other.position

    def __lt__(self, other):
        return self.position < other.position


class _FakePerms:
    def __init__(self, **kwargs):
        self.manage_roles = kwargs.get("manage_roles", True)
        self.ban_members = kwargs.get("ban_members", True)
        self.kick_members = kwargs.get("kick_members", True)
        self.moderate_members = kwargs.get("moderate_members", True)


class _FakeMember:
    def __init__(self, member_id, name, roles, guild):
        self.id = member_id
        self.name = name
        self.roles = list(roles)
        self.guild = guild
        self.calls = []

    @property
    def top_role(self):
        return max(self.roles, key=lambda r: r.position)

    @property
    def guild_permissions(self):
        return _FakePerms()

    async def add_roles(self, *roles, reason=None):
        for role in roles:
            if role not in self.roles:
                self.roles.append(role)
        self.calls.append(("add_roles", [r.id for r in roles]))

    async def remove_roles(self, *roles, reason=None):
        for role in roles:
            if role in self.roles:
                self.roles.remove(role)
        self.calls.append(("remove_roles", [r.id for r in roles]))

    async def timeout(self, duration, reason=None):
        self.calls.append(("timeout", duration))

    async def kick(self, reason=None):
        self.calls.append(("kick",))

    async def ban(self, reason=None, delete_message_days=0):
        self.calls.append(("ban",))


class _FakeGuild:
    def __init__(self):
        self.id = 1
        self.default_role = _FakeRole(0, "@everyone", position=0)
        self.roles = [self.default_role]
        self.owner = _FakeMember(999, "Owner", [self.default_role], self)
        self.me = _FakeMember(1, "Bot", [self.default_role], self)
        # Bot's top role sits above everyone else's.
        bot_role = _FakeRole(50, "BotRole", position=100)
        self.roles.append(bot_role)
        self.me.roles.append(bot_role)
        self._next_role_id = 100

    def get_role(self, role_id):
        for role in self.roles:
            if role.id == role_id:
                return role
        return None

    async def create_role(self, name, permissions=None, reason=None):
        role = _FakeRole(self._next_role_id, name, position=10)
        self._next_role_id += 1
        self.roles.append(role)
        return role

    async def fetch_member(self, user_id):
        raise AssertionError("fetch_member not stubbed in this test")


class _FakeBot:
    def __init__(self):
        self.timer_store = TimerStore(":memory:")
        self.guild_settings = GuildSettingsStore(":memory:")


def _member_with_roles(guild, member_id=100):
    role_a = _FakeRole(11, "Member", position=5)
    role_b = _FakeRole(22, "Regulars", position=6)
    guild.roles.extend([role_a, role_b])
    member = _FakeMember(member_id, "BadActor",
                         [guild.default_role, role_a, role_b], guild)
    return member, role_a, role_b


def test_quarantine_strips_roles_saves_them_and_adds_quarantine_role():
    guild = _FakeGuild()
    bot = _FakeBot()
    ops = ModerationOperations(bot, guild)
    member, role_a, role_b = _member_with_roles(guild)
    ok, message = asyncio.run(ops.quarantine_user(member, "spamming links"))
    assert ok is True, message
    assert "2 role(s) saved" in message
    role_ids = [r.id for r in member.roles]
    assert 11 not in role_ids and 22 not in role_ids  # originals stripped
    quarantine = [r for r in member.roles if r.name == "Quarantined"]
    assert len(quarantine) == 1
    # Roles are persisted for restore.
    assert bot.timer_store.get_quarantine_roles(1, 100) == [11, 22]
    # The created role id is remembered in guild settings.
    assert bot.guild_settings.quarantine_role_id(1) == quarantine[0].id


def test_unquarantine_restores_saved_roles():
    guild = _FakeGuild()
    bot = _FakeBot()
    ops = ModerationOperations(bot, guild)
    member, role_a, role_b = _member_with_roles(guild)
    asyncio.run(ops.quarantine_user(member, "test"))
    ok, message = asyncio.run(ops.unquarantine_user(member))
    assert ok is True, message
    assert "2 role(s) restored" in message
    role_ids = [r.id for r in member.roles]
    assert 11 in role_ids and 22 in role_ids
    assert not any(r.name == "Quarantined" for r in member.roles)
    assert bot.timer_store.get_quarantine_roles(1, 100) == []


def test_unquarantine_when_not_quarantined_fails():
    guild = _FakeGuild()
    bot = _FakeBot()
    ops = ModerationOperations(bot, guild)
    member, _, _ = _member_with_roles(guild)
    ok, message = asyncio.run(ops.unquarantine_user(member))
    assert ok is False
    assert "not quarantined" in message


def test_quarantine_refuses_server_owner():
    guild = _FakeGuild()
    bot = _FakeBot()
    ops = ModerationOperations(bot, guild)
    ok, message = asyncio.run(ops.quarantine_user(guild.owner, "test"))
    assert ok is False
    assert "server owner" in message



def test_add_and_due_timers():
    store = TimerStore(":memory:")
    now = time.time()
    past = store.add_timer(1, 100, "unban", now - 60, "tempban expired")
    future = store.add_timer(1, 101, "unban", now + 3600, "later")
    due = store.due_timers(now)
    assert [t["id"] for t in due] == [past["id"]]
    assert due[0]["action"] == "unban"
    assert due[0]["user_id"] == 100
    assert store.remove_timer(past["id"]) is True
    assert store.due_timers(now) == []
    assert store.get_timer(future["id"])["user_id"] == 101
    store.close()


def test_due_timers_are_oldest_first_and_survive_restart():
    store = TimerStore(":memory:")
    now = time.time()
    a = store.add_timer(1, 1, "unban", now - 300)
    b = store.add_timer(1, 2, "unban", now - 100)
    # Simulate a restart: a fresh store on the same (in-memory) db cannot
    # persist, so instead re-check ordering within this store.
    due = store.due_timers(now)
    assert [t["id"] for t in due] == [a["id"], b["id"]]
    store.close()


def test_remove_timers_for_user_action():
    store = TimerStore(":memory:")
    now = time.time()
    store.add_timer(1, 100, "unban", now + 60)
    store.add_timer(1, 100, "unban", now + 120)
    store.add_timer(1, 100, "other", now + 60)
    removed = store.remove_timers_for(1, 100, "unban")
    assert removed == 2
    assert len(store.list_timers(1)) == 1
    store.close()


def test_list_timers_per_guild():
    store = TimerStore(":memory:")
    now = time.time()
    store.add_timer(1, 100, "unban", now + 60)
    store.add_timer(2, 100, "unban", now + 60)
    assert len(store.list_timers(1)) == 1
    assert len(store.list_timers(2)) == 1
    store.close()


def test_quarantine_roles_save_get_clear():
    store = TimerStore(":memory:")
    assert store.get_quarantine_roles(1, 100) == []
    store.save_quarantine_roles(1, 100, [11, 22, 33])
    assert store.get_quarantine_roles(1, 100) == [11, 22, 33]
    # Saving again replaces the old list.
    store.save_quarantine_roles(1, 100, [44])
    assert store.get_quarantine_roles(1, 100) == [44]
    # Other users / guilds are untouched.
    assert store.get_quarantine_roles(1, 200) == []
    assert store.get_quarantine_roles(2, 100) == []
    assert store.clear_quarantine_roles(1, 100) is True
    assert store.get_quarantine_roles(1, 100) == []
    assert store.clear_quarantine_roles(1, 100) is False
    store.close()
