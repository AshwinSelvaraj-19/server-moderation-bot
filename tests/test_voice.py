"""Tests for voice moderation + /nuke (bot/cogs/moderation.py).

No live Discord: the commands run against fakes through their
``.callback`` entry points; only discord.py call shapes are exercised.
"""
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from bot.cases import CaseStore
from bot.cogs.moderation import (ModerationCog, clone_channel_kwargs,
                                 validate_nuke_confirm)
from bot.guild_settings import GuildSettingsStore
from bot.timers import TimerStore
from bot.warns import WarnStore


class _Role:
    def __init__(self, role_id, position):
        self.id = role_id
        self.position = position

    def __eq__(self, other):
        return isinstance(other, _Role) and self.id == other.id

    def __hash__(self):
        return hash(self.id)

    def __ge__(self, other):
        return self.position >= other.position

    def __lt__(self, other):
        return self.position < other.position


class _Perms:
    def __init__(self, **kwargs):
        for name in ("ban_members", "kick_members", "moderate_members",
                     "mute_members", "move_members", "manage_channels",
                     "manage_messages"):
            setattr(self, name, kwargs.get(name, True))


class _VoiceState:
    def __init__(self, channel):
        self.channel = channel


class _Member:
    def __init__(self, member_id, roles, guild, voice_channel=None):
        self.id = member_id
        self.name = f"user{member_id}"
        self.mention = f"<@{member_id}>"
        self.roles = list(roles)
        self.guild = guild
        self.voice = _VoiceState(voice_channel) if voice_channel else None
        self.edit = AsyncMock()
        self.move_to = AsyncMock()

    @property
    def top_role(self):
        return max(self.roles, key=lambda r: r.position)

    @property
    def guild_permissions(self):
        return _Perms()


class _Guild:
    def __init__(self):
        self.id = 7
        self.name = "Test Server"
        self.owner = _Member(1, [_Role(1, 100)], self)
        self.me = _Member(999, [_Role(2, 90)], self)
        self.create_text_channel = AsyncMock()

    def get_channel(self, channel_id):
        return None


def _bot():
    bot = SimpleNamespace()
    bot.guild_settings = GuildSettingsStore(":memory:")
    bot.warn_store = WarnStore(":memory:")
    bot.case_store = CaseStore(":memory:")
    bot.timer_store = TimerStore(":memory:")
    bot.user = SimpleNamespace(id=999)
    bot.logger = logging.getLogger("test")
    return bot


def _interaction(bot, guild, invoker):
    interaction = SimpleNamespace()
    interaction.guild = guild
    interaction.user = invoker
    interaction.channel = SimpleNamespace(name="general", id=42,
                                          mention="#general")
    interaction.response = SimpleNamespace(
        defer=AsyncMock(), send_message=AsyncMock())
    interaction.followup = SimpleNamespace(send=AsyncMock())
    return interaction


def _setup():
    bot = _bot()
    guild = _Guild()
    invoker = _Member(50, [_Role(3, 80)], guild)
    member = _Member(100, [_Role(4, 10)], guild, voice_channel=SimpleNamespace(id=5))
    cog = ModerationCog(bot)
    return bot, guild, invoker, member, cog


async def test_vmute_calls_member_edit_mute():
    bot, guild, invoker, member, cog = _setup()
    interaction = _interaction(bot, guild, invoker)
    await cog.vmute.callback(cog, interaction, member)
    member.edit.assert_awaited_once()
    assert member.edit.await_args.kwargs.get("mute") is True
    assert bot.case_store.count_cases(7) == 1


async def test_vunmute_vdeafen_vundeafen():
    bot, guild, invoker, member, cog = _setup()
    interaction = _interaction(bot, guild, invoker)
    await cog.vunmute.callback(cog, interaction, member)
    assert member.edit.await_args.kwargs.get("mute") is False
    await cog.vdeafen.callback(cog, interaction, member)
    assert member.edit.await_args.kwargs.get("deafen") is True
    await cog.vundeafen.callback(cog, interaction, member)
    assert member.edit.await_args.kwargs.get("deafen") is False


async def test_disconnect_moves_to_none():
    bot, guild, invoker, member, cog = _setup()
    interaction = _interaction(bot, guild, invoker)
    await cog.disconnect.callback(cog, interaction, member)
    member.move_to.assert_awaited_once()
    assert member.move_to.await_args.args[0] is None
    assert "Disconnected by" in member.move_to.await_args.kwargs["reason"]
    assert bot.case_store.count_cases(7) == 1


async def test_move_moves_to_channel():
    bot, guild, invoker, member, cog = _setup()
    interaction = _interaction(bot, guild, invoker)
    target = SimpleNamespace(id=9, name="lounge", mention="#lounge")
    await cog.move.callback(cog, interaction, member, target)
    member.move_to.assert_awaited_once()
    assert member.move_to.await_args.args[0] is target


async def test_voice_command_refuses_member_not_in_voice():
    bot, guild, invoker, member, cog = _setup()
    member.voice = None
    interaction = _interaction(bot, guild, invoker)
    await cog.vmute.callback(cog, interaction, member)
    member.edit.assert_not_awaited()
    sent = interaction.response.send_message.await_args.kwargs["embed"]
    assert "not in a voice channel" in sent.description


async def test_voice_command_refuses_higher_role():
    bot, guild, invoker, member, cog = _setup()
    member.roles = [_Role(5, 85)]  # above the invoker's top role (80)
    interaction = _interaction(bot, guild, invoker)
    await cog.vmute.callback(cog, interaction, member)
    member.edit.assert_not_awaited()


def test_validate_nuke_confirm():
    assert validate_nuke_confirm("yes") is True
    assert validate_nuke_confirm("YES") is True
    assert validate_nuke_confirm("  yes  ") is True
    assert validate_nuke_confirm("no") is False
    assert validate_nuke_confirm("") is False
    assert validate_nuke_confirm(None) is False
    assert validate_nuke_confirm("yess") is False


def test_clone_channel_kwargs():
    channel = SimpleNamespace(
        name="general", topic="Chat here",
        category=SimpleNamespace(id=3), position=2,
        slowmode_delay=5, nsfw=False,
        overwrites={"role": "overwrite"},
        default_auto_archive_duration=1440)
    kwargs = clone_channel_kwargs(channel)
    assert kwargs["name"] == "general"
    assert kwargs["topic"] == "Chat here"
    assert kwargs["category"].id == 3
    assert kwargs["position"] == 2
    assert kwargs["slowmode_delay"] == 5
    assert kwargs["overwrites"] == {"role": "overwrite"}
    assert kwargs["default_auto_archive_duration"] == 1440


async def test_nuke_requires_confirm_yes():
    bot, guild, invoker, member, cog = _setup()
    interaction = _interaction(bot, guild, invoker)
    await cog.nuke.callback(cog, interaction, confirm="no")
    guild.create_text_channel.assert_not_awaited()
    sent = interaction.response.send_message.await_args.kwargs["embed"]
    assert "confirm: yes" in sent.description


async def test_nuke_creates_then_deletes():
    bot, guild, invoker, member, cog = _setup()
    new_channel = SimpleNamespace(id=77, name="general", mention="#general",
                                  send=AsyncMock())
    guild.create_text_channel.return_value = new_channel
    old_channel = SimpleNamespace(
        name="general", topic=None, category=None, position=0,
        slowmode_delay=0, nsfw=False, overwrites={},
        default_auto_archive_duration=None,
        delete=AsyncMock())
    interaction = _interaction(bot, guild, invoker)
    interaction.channel = old_channel
    await cog.nuke.callback(cog, interaction, confirm="yes")
    guild.create_text_channel.assert_awaited_once()
    assert guild.create_text_channel.await_args.kwargs["name"] == "general"
    old_channel.delete.assert_awaited_once()
    new_channel.send.assert_awaited_once()
    assert bot.case_store.count_cases(7) == 1
