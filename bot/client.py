"""Heaven Moderation System bot client — discord.py commands.Bot with slash commands.

Loads all cogs in ``setup_hook`` and syncs app commands (to one guild
when GUILD_ID is set, otherwise globally). Owns the shared persistent
stores (warns, cases, timers, per-guild settings) and the background
task that fires due timed actions (e.g. tempban expiries).
"""
import asyncio
import time

import discord
from discord.ext import commands
import logging

from config.settings import settings
from bot.cases import CaseStore
from bot.guild_settings import GuildSettingsStore
from bot.invites import InviteStore
from bot.reaction_roles import ReactionRoleStore
from bot.tickets import TicketStore
from bot.timers import TimerStore
from bot.warns import WarnStore


class HeavenModerationBot(commands.Bot):
    def __init__(self, token, bot_settings=None):
        self.settings = bot_settings or settings
        intents = discord.Intents.default()
        intents.guilds = True
        intents.members = True
        intents.message_content = True  # required for AutoMod message scanning

        super().__init__(
            command_prefix=self.settings.prefix,
            intents=intents,
            help_command=None,
        )

        self.token = token
        self.ready_event = asyncio.Event()
        self.logger = self._setup_logger()
        # Shared persistent stores (one SQLite file, several tables).
        self.warn_store = WarnStore(self.settings.db_path)
        self.case_store = CaseStore(self.settings.db_path)
        self.timer_store = TimerStore(self.settings.db_path)
        self.guild_settings = GuildSettingsStore(self.settings.db_path)
        self.ticket_store = TicketStore(self.settings.db_path)
        self.invite_store = InviteStore(self.settings.db_path)
        self.reaction_role_store = ReactionRoleStore(self.settings.db_path)
        self._timer_task = None
        self._timers_processed_on_ready = False
        self._last_decay_sweep = 0.0

    def _setup_logger(self):
        logger = logging.getLogger('HeavenModeration')
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        handler.setLevel(logging.INFO)
        formatter = logging.Formatter('[%(asctime)s] [%(levelname)s] %(message)s', datefmt='%H:%M:%S')
        handler.setFormatter(formatter)
        if not logger.handlers:
            logger.addHandler(handler)
        return logger

    async def setup_hook(self):
        from bot.cogs.moderation import ModerationCog
        from bot.cogs.automod_cog import AutoModCog
        from bot.cogs.info import InfoCog
        from bot.cogs.welcome import WelcomeCog
        from bot.cogs.antinuke_cog import AntiNukeCog
        from bot.cogs.logging import LoggingCog
        from bot.cogs.settings import SettingsCog
        from bot.cogs.verification import VerificationCog, VerifyView
        from bot.cogs.tickets import TicketCog
        from bot.cogs.invites import InviteCog
        from bot.cogs.reaction_roles import ReactionRoleCog
        from bot.cogs.purge import PurgeCog
        from bot.cogs.backup_cog import BackupCog

        await self.add_cog(ModerationCog(self))
        await self.add_cog(AutoModCog(self))
        await self.add_cog(InfoCog(self))
        await self.add_cog(WelcomeCog(self))
        await self.add_cog(AntiNukeCog(self))
        await self.add_cog(LoggingCog(self))
        await self.add_cog(SettingsCog(self))
        await self.add_cog(VerificationCog(self))
        await self.add_cog(TicketCog(self))
        await self.add_cog(InviteCog(self))
        await self.add_cog(ReactionRoleCog(self))
        await self.add_cog(PurgeCog(self))
        await self.add_cog(BackupCog(self))
        # Persistent Verify button — survives restarts.
        self.add_view(VerifyView(self))

        # Background task: fire due timed actions (tempban expiries, ...).
        self._timer_task = asyncio.create_task(self._timer_loop())

        if self.settings.guild_id:
            guild = discord.Object(id=self.settings.guild_id)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            self.logger.info(f"Slash commands synced to guild {self.settings.guild_id}")
        else:
            await self.tree.sync()
            self.logger.info("Slash commands synced globally")

    async def _timer_loop(self):
        """Every 60s: fire due timed actions; once a day, sweep decayed warns."""
        try:
            while True:
                await asyncio.sleep(60)
                await self.process_due_timers()
                await self.sweep_warn_decay()
        except asyncio.CancelledError:
            pass

    async def sweep_warn_decay(self, now: float | None = None):
        """Delete warns that decayed, once per day per guild.

        Safe to call often — it only sweeps when 24h have passed since
        the last sweep. Returns the total number removed this call.
        """
        now = time.time() if now is None else now
        if now - self._last_decay_sweep < 86400:
            return 0
        self._last_decay_sweep = now
        removed_total = 0
        for guild in self.get_guilds():
            days = self.guild_settings.warn_decay_days(guild.id)
            if days and days > 0:
                removed = self.warn_store.sweep_expired(guild.id, days)
                if removed:
                    removed_total += removed
                    self.logger.info(
                        f"Swept {removed} decayed warn(s) in {guild.name}")
        return removed_total

    async def process_due_timers(self, now: float | None = None):
        """Fire all due timers. Safe to call on startup — this is what
        catches tempbans that expired while the bot was offline."""
        from bot.modlog import log_action
        due = self.timer_store.due_timers(now)
        for timer in due:
            try:
                if timer["action"] == "unban":
                    guild = self.get_guild(timer["guild_id"])
                    if guild is None:
                        try:
                            guild = await self.fetch_guild(timer["guild_id"])
                        except discord.HTTPException:
                            guild = None
                    if guild is not None:
                        user = await self.fetch_user(timer["user_id"])
                        try:
                            await guild.unban(user, reason="Tempban expired")
                        except discord.NotFound:
                            pass  # already unbanned — just clear the timer
                        await log_action(
                            self, guild, "Tempban expired", timer["user_id"],
                            user, self.user,
                            timer["reason"] or "Tempban duration elapsed")
                    else:
                        self.logger.warning(
                            f"Could not find guild {timer['guild_id']} for due timer "
                            f"{timer['id']} — dropping it")
                else:
                    self.logger.warning(f"Unknown timer action {timer['action']!r} — dropping it")
            except Exception as exc:  # noqa: BLE001 — one bad timer must not stop the rest
                self.logger.warning(f"Failed to process timer {timer['id']}: {exc}")
            finally:
                self.timer_store.remove_timer(timer["id"])

    async def on_ready(self):
        self.logger.info(f"Connected as {self.user}")
        self.ready_event.set()
        if not self._timers_processed_on_ready:
            self._timers_processed_on_ready = True
            # Catch anything that expired while offline, right away.
            await self.process_due_timers()

    async def on_connect(self):
        self.logger.info("Discord connection established")

    async def on_resumed(self):
        self.logger.info("Discord connection resumed")

    async def close(self):
        if self._timer_task is not None:
            self._timer_task.cancel()
        await super().close()

    async def wait_until_ready(self):
        await self.ready_event.wait()

    def get_guilds(self):
        return list(self.guilds)

    def get_guild_by_index(self, index):
        guilds = self.get_guilds()
        if 0 <= index < len(guilds):
            return guilds[index]
        return None

    def get_guild_count(self):
        return len(self.guilds)
