"""PhoenixGuard bot client — discord.py commands.Bot with slash commands.

Loads all cogs in ``setup_hook`` and syncs app commands (to one guild
when GUILD_ID is set, otherwise globally).
"""
import discord
from discord.ext import commands
import asyncio
import logging

from config.settings import settings
from bot.cases import CaseStore
from bot.warns import WarnStore


class PhoenixGuardBot(commands.Bot):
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
        # Shared persistent stores (one SQLite file, two tables).
        self.warn_store = WarnStore(self.settings.db_path)
        self.case_store = CaseStore(self.settings.db_path)

    def _setup_logger(self):
        logger = logging.getLogger('PhoenixGuard')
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

        await self.add_cog(ModerationCog(self))
        await self.add_cog(AutoModCog(self))
        await self.add_cog(InfoCog(self))
        await self.add_cog(WelcomeCog(self))

        if self.settings.guild_id:
            guild = discord.Object(id=self.settings.guild_id)
            self.tree.copy_global_to(guild=guild)
            await self.tree.sync(guild=guild)
            self.logger.info(f"Slash commands synced to guild {self.settings.guild_id}")
        else:
            await self.tree.sync()
            self.logger.info("Slash commands synced globally")

    async def on_ready(self):
        self.logger.info(f"Connected as {self.user}")
        self.ready_event.set()

    async def on_connect(self):
        self.logger.info("Discord connection established")

    async def on_resumed(self):
        self.logger.info("Discord connection resumed")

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
