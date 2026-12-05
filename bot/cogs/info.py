"""Info slash commands: /userinfo, /serverinfo, /help."""
import discord
from discord import app_commands
from discord.ext import commands

from bot import embeds

HELP_TEXT = """**Moderation**
`/ban` `/kick` `/timeout` `/untimeout` `/unban` — ban, kick, timeout, remove timeout, unban
`/warn` `/warnings` `/clearwarns` — warn system (auto-timeout at the warn limit)
`/purge` — bulk-delete messages (1–100)
`/slowmode` — set slowmode delay (0 = off)
`/lockdown` `/unlock` — lock / unlock the current channel
`/nick` — change a member's nickname
`/role` — add or remove a role

**Info**
`/userinfo` — details about a member
`/serverinfo` — details about this server
`/modlog` — recent moderation cases
`/automod` — AutoMod + raid protection status

**Terminal mode**
Run `python main.py` and use the terminal menus for the same actions
without Discord commands.

Need help? Join Heaven Society: https://discord.com/invite/vpEEbcHrHQ
"""


class InfoCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="userinfo", description="Show details about a member")
    @app_commands.describe(member="Member to look up (defaults to you)")
    async def userinfo(self, interaction: discord.Interaction,
                       member: discord.Member | None = None):
        member = member or interaction.user
        await interaction.response.send_message(
            embed=embeds.user_info_embed(member), ephemeral=True)

    @app_commands.command(name="serverinfo", description="Show details about this server")
    async def serverinfo(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            embed=embeds.server_info_embed(interaction.guild), ephemeral=True)

    @app_commands.command(name="help", description="Show all PhoenixGuard commands")
    async def help(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            embed=embeds.info("🛡️ PhoenixGuard — Help", HELP_TEXT), ephemeral=True)
