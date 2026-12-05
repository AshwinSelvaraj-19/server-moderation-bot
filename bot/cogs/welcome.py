"""Welcome / goodbye messages.

Configured in ``config/automod.json`` under ``"welcome"``:
``enabled``, ``channel_id`` (null = server's system channel),
``message`` and ``goodbye_message``. Placeholders: ``{user}``,
``{server}`` and ``{count}`` (member count).
"""
import discord
from discord.ext import commands


class WelcomeCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def _welcome_config(self):
        from bot import automod
        cfg = automod.load_config(self.bot.settings.automod_config_path)
        return cfg.get("welcome", {})

    def _channel_for(self, guild, cfg):
        channel_id = cfg.get("channel_id")
        if channel_id:
            channel = guild.get_channel(channel_id)
            if channel:
                return channel
        return guild.system_channel

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        cfg = self._welcome_config()
        if not cfg.get("enabled"):
            return
        channel = self._channel_for(member.guild, cfg)
        if channel is None:
            return
        text = cfg.get("message", "Welcome to {server}, {user}!").format(
            user=member.mention, server=member.guild.name,
            count=member.guild.member_count)
        try:
            await channel.send(text)
        except discord.HTTPException:
            pass

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        cfg = self._welcome_config()
        if not cfg.get("enabled"):
            return
        channel = self._channel_for(member.guild, cfg)
        if channel is None:
            return
        text = cfg.get("goodbye_message", "{user} has left {server}.").format(
            user=str(member), server=member.guild.name,
            count=member.guild.member_count)
        try:
            await channel.send(text)
        except discord.HTTPException:
            pass
