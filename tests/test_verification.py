"""Tests for button-based verification (bot/cogs/verification.py).

No live Discord: the button callback runs against fakes, the config
validation and embed builder are pure.
"""
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from bot.cases import CaseStore
from bot.cogs.verification import (VERIFY_BUTTON_ID, VerifyView,
                                   build_verify_embed,
                                   validate_verification_config)
from bot.guild_settings import GuildSettingsStore
from bot.warns import WarnStore


class _Role:
    def __init__(self, role_id, name="Role", position=0):
        self.id = role_id
        self.name = name
        self.position = position

    def __eq__(self, other):
        return isinstance(other, _Role) and self.id == other.id

    def __hash__(self):
        return hash(self.id)


class _Member:
    def __init__(self, member_id, roles):
        self.id = member_id
        self.name = f"user{member_id}"
        self.mention = f"<@{member_id}>"
        self.roles = list(roles)
        self.added = []
        self.removed = []

    async def add_roles(self, *roles, reason=None):
        for role in roles:
            if role not in self.roles:
                self.roles.append(role)
        self.added.extend(r.id for r in roles)

    async def remove_roles(self, *roles, reason=None):
        for role in roles:
            if role in self.roles:
                self.roles.remove(role)
        self.removed.extend(r.id for r in roles)


class _Guild:
    def __init__(self, roles):
        self.id = 7
        self.name = "Test Server"
        self._roles = {r.id: r for r in roles}
        self.me = _Member(999, [])

    def get_role(self, role_id):
        return self._roles.get(role_id)

    def get_channel(self, channel_id):
        return None


def _bot():
    bot = SimpleNamespace()
    bot.guild_settings = GuildSettingsStore(":memory:")
    bot.warn_store = WarnStore(":memory:")
    bot.case_store = CaseStore(":memory:")
    bot.user = SimpleNamespace(id=999)
    return bot


def _interaction(bot, guild, member):
    interaction = SimpleNamespace()
    interaction.guild = guild
    interaction.user = member
    interaction.response = SimpleNamespace(send_message=AsyncMock())
    return interaction


def test_validate_verification_config():
    assert validate_verification_config(None, 5) is not None
    assert validate_verification_config(10, None) is not None
    assert validate_verification_config(10, 5) is None


def test_build_verify_embed():
    embed = build_verify_embed("My Server")
    assert "My Server" in embed.description
    assert "Verify" in embed.title


def test_button_id_is_stable():
    # The persistent view must keep one stable custom_id across restarts.
    assert VERIFY_BUTTON_ID == "hms_verify_button"
    view = VerifyView(_bot())
    assert view.timeout is None
    assert view.verify_button.custom_id == VERIFY_BUTTON_ID


async def test_verify_button_grants_role_and_removes_unverified():
    bot = _bot()
    verified = _Role(10, "Verified")
    unverified = _Role(11, "Unverified")
    guild = _Guild([verified, unverified])
    member = _Member(100, [unverified])
    bot.guild_settings.update_settings(7, {"verification": {
        "channel_id": 50, "verified_role_id": 10,
        "unverified_role_id": 11, "message_id": 60}})
    view = VerifyView(bot)
    interaction = _interaction(bot, guild, member)
    await view.verify_button.callback(interaction)
    assert 10 in member.added
    assert 11 in member.removed
    assert verified in member.roles
    assert unverified not in member.roles
    # A modlog case was recorded.
    assert bot.case_store.count_cases(7) == 1


async def test_verify_button_already_verified():
    bot = _bot()
    verified = _Role(10, "Verified")
    guild = _Guild([verified])
    member = _Member(100, [verified])
    bot.guild_settings.update_settings(7, {"verification": {
        "channel_id": 50, "verified_role_id": 10,
        "unverified_role_id": None, "message_id": 60}})
    view = VerifyView(bot)
    interaction = _interaction(bot, guild, member)
    await view.verify_button.callback(interaction)
    assert member.added == []
    sent = interaction.response.send_message.await_args.kwargs["embed"]
    assert "Already verified" in sent.title


async def test_verify_button_without_setup():
    bot = _bot()
    guild = _Guild([])
    member = _Member(100, [])
    view = VerifyView(bot)
    interaction = _interaction(bot, guild, member)
    await view.verify_button.callback(interaction)
    assert member.added == []
    sent = interaction.response.send_message.await_args.kwargs["embed"]
    assert "not set up" in sent.title.lower()


async def test_verify_button_missing_role():
    bot = _bot()
    guild = _Guild([])
    member = _Member(100, [])
    bot.guild_settings.update_settings(7, {"verification": {
        "channel_id": 50, "verified_role_id": 10,
        "unverified_role_id": None, "message_id": 60}})
    view = VerifyView(bot)
    interaction = _interaction(bot, guild, member)
    await view.verify_button.callback(interaction)
    assert member.added == []
    sent = interaction.response.send_message.await_args.kwargs["embed"]
    assert "no longer exists" in sent.description
