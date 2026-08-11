import discord
from discord.ext import commands
import asyncio
import logging
from datetime import datetime

class PhoenixGuardBot(commands.Bot):
    def __init__(self, token):
        intents = discord.Intents.default()
        intents.guilds = True
        intents.members = True
        intents.message_content = False
        
        super().__init__(
            command_prefix='!',
            intents=intents,
            help_command=None
        )
        
        self.token = token
        self.ready_event = asyncio.Event()
        self.logger = self._setup_logger()
        
    def _setup_logger(self):
        logger = logging.getLogger('PhoenixGuard')
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        handler.setLevel(logging.INFO)
        formatter = logging.Formatter('[%(asctime)s] [%(levelname)s] %(message)s', datefmt='%H:%M:%S')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        return logger
        
    async def setup_hook(self):
        pass
        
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
