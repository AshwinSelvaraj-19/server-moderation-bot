"""Server logging cog — message deletes/edits, joins/leaves, nick changes.

Every event goes to the modlog channel as an embed (per-guild channel
from guild settings, else the env default). Each event type is
toggleable per guild in the guild settings (``log`` section).
Message content is NEVER written to SQLite — Discord channel only.

Also runs anti-ghost-ping: messages that ping users/roles are
remembered briefly, and if one is deleted within the guild's window
(default 60s) a ghost-ping alert goes to the modlog — plus a warn
when the guild's ``ghost_ping_warn`` setting is on.
"""
import time

import discord
from discord.ext import commands

from bot.ghostping import GhostPingTracker, extract_mentions
from bot.guild_settings import resolve_modlog_channel_id
from bot.warns import apply_escalation

MAX_CONTENT = 1000


def _truncate(text: str) -> str:
    text = text or ""
    if len(text) > MAX_CONTENT:
        return text[:MAX_CONTENT] + f"… (truncated, {len(text)} chars total)"
    return text or "(no text)"


class LoggingCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.ghost_pings = GhostPingTracker()

    def _ghost_window(self, guild_id: int) -> int:
        store = getattr(self.bot, "guild_settings", None)
        if store is not None:
            return store.ghost_ping_window_seconds(guild_id)
        return 60

    def _ghost_warn_on(self, guild_id: int) -> bool:
        store = getattr(self.bot, "guild_settings", None)
        if store is not None:
            return store.ghost_ping_warn(guild_id)
        return False

    async def _handle_ghost_ping(self, message):
        """Alert (and maybe warn) when a ping message was deleted fast.

        Returns True when it was a ghost ping.
        """
        if not self._enabled(message.guild, "ghost_ping"):
            return False
        ghost = self.ghost_pings.check_delete(
            message.id, time.time(),
            window_seconds=self._ghost_window(message.guild.id))
        if ghost is None:
            return False
        pinged = []
        pinged.extend(f"<@{uid}>" for uid in ghost["users"])
        pinged.extend(f"<@&{rid}>" for rid in ghost["roles"])
        if ghost["everyone"]:
            pinged.append("@everyone/@here")
        embed = self._base("👻 Ghost ping", discord.Color.purple())
        embed.add_field(name="Author",
                        value=f"{message.author} (`{message.author.id}`)",
                        inline=True)
        embed.add_field(name="Channel", value=message.channel.mention,
                        inline=True)
        embed.add_field(name="Pinged", value=", ".join(pinged) or "—",
                        inline=False)
        embed.add_field(name="Content", value=_truncate(ghost["content"]),
                        inline=False)
        embed.add_field(name="Deleted after",
                        value=f"{ghost['age_seconds']}s", inline=True)
        await self._send(message.guild, embed)
        if self._ghost_warn_on(message.guild.id):
            warn = self.bot.warn_store.add_warn(
                message.guild.id, message.author.id, self.bot.user.id,
                "Ghost ping (deleted a message that pinged people)")
            total = self.bot.warn_store.count_warnings(
                message.guild.id, message.author.id)
            store = getattr(self.bot, "guild_settings", None)
            ladder = (store.get_escalation_ladder(message.guild.id)
                      if store is not None else None)
            await apply_escalation(self.bot, message.guild, message.author,
                                   total, ladder, actor=self.bot.user)
            try:
                from bot.modlog import log_action
                await log_action(self.bot, message.guild, "Warn",
                                 message.author.id, message.author,
                                 self.bot.user, "Ghost ping")
            except Exception:  # noqa: BLE001 — logging must never break
                pass
        return True

    def _enabled(self, guild, event: str) -> bool:
        store = getattr(self.bot, "guild_settings", None)
        if store is None:
            return True
        return store.log_enabled(guild.id, event)

    async def _send(self, guild, embed: discord.Embed):
        channel_id = resolve_modlog_channel_id(self.bot, guild.id)
        if not channel_id:
            return
        try:
            channel = guild.get_channel(channel_id)
            if channel is None:
                channel = await self.bot.fetch_channel(channel_id)
            await channel.send(embed=embed)
        except Exception as exc:  # noqa: BLE001 — logging must never break the bot
            self.bot.logger.warning(f"Could not send log embed: {exc}")

    @staticmethod
    def _base(title: str, color) -> discord.Embed:
        embed = discord.Embed(title=title, color=color)
        embed.set_footer(text="Heaven Moderation System • Server log")
        return embed

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.guild is None or message.author.bot:
            return
        mentions = extract_mentions(message)
        if mentions["users"] or mentions["roles"] or mentions["everyone"]:
            self.ghost_pings.record(
                message.id, message.author.id, False, mentions,
                message.content, time.time(),
                channel_id=getattr(message.channel, "id", None))

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        if message.guild is None or message.author.bot:
            return
        await self._handle_ghost_ping(message)
        if not self._enabled(message.guild, "message_delete"):
            return
        embed = self._base("🗑️ Message deleted", discord.Color.orange())
        embed.add_field(name="Author", value=f"{message.author} (`{message.author.id}`)",
                        inline=True)
        embed.add_field(name="Channel", value=message.channel.mention, inline=True)
        embed.add_field(name="Content", value=_truncate(message.content), inline=False)
        if message.attachments:
            embed.add_field(name="Attachments", value=str(len(message.attachments)),
                            inline=True)
        await self._send(message.guild, embed)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        if before.guild is None or before.author.bot:
            return
        if before.content == after.content:
            return
        if not self._enabled(before.guild, "message_edit"):
            return
        embed = self._base("✏️ Message edited", discord.Color.blue())
        embed.add_field(name="Author", value=f"{before.author} (`{before.author.id}`)",
                        inline=True)
        embed.add_field(name="Channel", value=before.channel.mention, inline=True)
        embed.add_field(name="Before", value=_truncate(before.content), inline=False)
        embed.add_field(name="After", value=_truncate(after.content), inline=False)
        await self._send(before.guild, embed)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        if not self._enabled(member.guild, "member_join"):
            return
        age_days = (discord.utils.utcnow() - member.created_at).days
        embed = self._base("📥 Member joined", discord.Color.green())
        embed.add_field(name="Member", value=f"{member} (`{member.id}`)", inline=True)
        embed.add_field(name="Account age", value=f"{age_days} day(s)", inline=True)
        embed.add_field(name="Member count", value=str(member.guild.member_count),
                        inline=True)
        embed.add_field(name="Account created",
                        value=member.created_at.strftime("%Y-%m-%d %H:%M UTC"), inline=True)
        await self._send(member.guild, embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        if not self._enabled(member.guild, "member_remove"):
            return
        age_days = (discord.utils.utcnow() - member.created_at).days
        embed = self._base("📤 Member left", discord.Color.red())
        embed.add_field(name="Member", value=f"{member} (`{member.id}`)", inline=True)
        embed.add_field(name="Account age", value=f"{age_days} day(s)", inline=True)
        joined = getattr(member, "joined_at", None)
        if joined:
            embed.add_field(name="Was a member for",
                            value=f"{(discord.utils.utcnow() - joined).days} day(s)",
                            inline=True)
        await self._send(member.guild, embed)

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        if before.nick == after.nick:
            return
        if not self._enabled(after.guild, "nick_change"):
            return
        embed = self._base("🏷️ Nickname changed", discord.Color.blurple())
        embed.add_field(name="Member", value=f"{after} (`{after.id}`)", inline=True)
        embed.add_field(name="Before", value=before.nick or before.name, inline=True)
        embed.add_field(name="After", value=after.nick or after.name, inline=True)
        await self._send(after.guild, embed)
