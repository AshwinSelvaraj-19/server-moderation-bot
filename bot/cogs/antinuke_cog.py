"""Anti-nuke cog.

Wires the pure detector in ``bot/antinuke.py`` to real Discord events.
On a trip it alerts the modlog channel (embed naming the actor and the
counts) and locks down all text channels. It NEVER bans anyone and
never strips roles — alert + lockdown only. The server owner can never
trip it, and the bot's own actions are ignored.
"""
import time

import discord
from discord.ext import commands

from bot.antinuke import AntiNukeTracker, DEFAULT_THRESHOLDS
from bot.modlog import log_action

# Audit-log actions used to identify who performed a destructive event.
_AUDIT_ACTIONS = {
    "channel_delete": discord.AuditLogAction.channel_delete,
    "channel_create": discord.AuditLogAction.channel_create,
    "ban": discord.AuditLogAction.ban,
    "kick": discord.AuditLogAction.kick,
    "role_delete": discord.AuditLogAction.role_delete,
    "member_remove": discord.AuditLogAction.kick,
}

_ALERT_COOLDOWN = 120  # seconds per (guild, actor) before a repeat alert


class AntiNukeCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self._trackers: dict[int, AntiNukeTracker] = {}
        self._last_alert: dict[tuple[int, int], float] = {}

    def _tracker_for(self, guild_id: int) -> AntiNukeTracker:
        tracker = self._trackers.get(guild_id)
        if tracker is not None:
            return tracker
        cfg = {"enabled": True, "window_seconds": 30,
               "thresholds": dict(DEFAULT_THRESHOLDS)}
        store = getattr(self.bot, "guild_settings", None)
        if store is not None:
            cfg = store.antinuke_config(guild_id)
        tracker = AntiNukeTracker(cfg.get("thresholds"),
                                  cfg.get("window_seconds", 30))
        self._trackers[guild_id] = tracker
        return tracker

    def _enabled(self, guild_id: int) -> bool:
        store = getattr(self.bot, "guild_settings", None)
        if store is None:
            return True
        return bool(store.antinuke_config(guild_id).get("enabled", True))

    async def _recent_actor(self, guild, event_type: str):
        """Who performed this event, from the audit log (None if unknown).

        Only entries from the last 10 seconds count, so an old entry can
        never be blamed for a fresh event.
        """
        action = _AUDIT_ACTIONS.get(event_type)
        if action is None:
            return None
        try:
            async for entry in guild.audit_logs(action=action, limit=3):
                age = (discord.utils.utcnow() - entry.created_at).total_seconds()
                if age <= 10:
                    return entry.user
                break
        except (discord.Forbidden, discord.HTTPException):
            pass
        return None

    async def _handle_event(self, guild, event_type: str, actor):
        if guild is None or actor is None:
            return
        if not self._enabled(guild.id):
            return
        if actor == guild.owner or actor == guild.me or getattr(actor, "bot", False):
            return
        tracker = self._tracker_for(guild.id)
        tripped = tracker.record(actor.id, event_type, time.time())
        if not tripped:
            return
        key = (guild.id, actor.id)
        now = time.time()
        if now - self._last_alert.get(key, 0) < _ALERT_COOLDOWN:
            return
        self._last_alert[key] = now
        counts = tracker.counts(actor.id, now)
        detail = ", ".join(f"{event}: {n} in "
                           f"{tracker.window_seconds}s" for event, n in counts.items())
        await log_action(
            self.bot, guild, "Anti-nuke", actor.id, actor, self.bot.user,
            f"Possible nuke by {actor} — {detail}. "
            f"All text channels locked down (no ban, no roles stripped).")
        # Lock down every text channel.
        from operations.server_management import ServerManagementOperations
        ops = ServerManagementOperations(self.bot, guild)
        for channel in getattr(guild, "text_channels", []):
            await ops.set_lockdown(channel, locked=True)
        self.bot.logger.warning(f"Anti-nuke tripped in {guild.name} by {actor}: {detail}")

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel):
        actor = await self._recent_actor(channel.guild, "channel_delete")
        await self._handle_event(channel.guild, "channel_delete", actor)

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel):
        actor = await self._recent_actor(channel.guild, "channel_create")
        await self._handle_event(channel.guild, "channel_create", actor)

    @commands.Cog.listener()
    async def on_member_ban(self, guild, user):
        actor = await self._recent_actor(guild, "ban")
        await self._handle_event(guild, "ban", actor)

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        actor = await self._recent_actor(member.guild, "member_remove")
        # Plain leaves have no kick audit entry, so actor is None there.
        await self._handle_event(member.guild, "member_remove", actor)

    @commands.Cog.listener()
    async def on_guild_role_delete(self, role):
        actor = await self._recent_actor(role.guild, "role_delete")
        await self._handle_event(role.guild, "role_delete", actor)
