"""Info slash commands: /userinfo, /serverinfo, /help."""
import discord
from discord import app_commands
from discord.ext import commands

from bot import embeds

HELP_TEXT = """**Moderation**
`/ban` `/kick` `/timeout` `/untimeout` `/unban` — ban, kick, timeout, remove timeout, unban
`/tempban` — ban for a set time (auto-unban when it expires)
`/softban` — ban + immediate unban (wipes 7 days of messages)
`/quarantine` `/unquarantine` — strip roles / restore them
`/warn` `/warnings` `/clearwarns` `/escalation` — warn system with a strike ladder: 1st warn, 2nd timeout 10 min, 3rd timeout 1 h, 4th kick, 5th ban (warns decay after 90 days by default)
`/purge all|user|links|bots` — bulk-delete messages (1–100)
`/slowmode` — set slowmode delay (0 = off)
`/lockdown` `/unlock` — lock / unlock the current channel
`/nuke` — delete this channel and recreate it identically (confirm: yes)
`/nick` — change a member's nickname
`/role` — add or remove a role

**Voice moderation**
`/vmute` `/vunmute` `/vdeafen` `/vundeafen` — server mute/deafen in voice
`/disconnect` — disconnect a member from voice
`/move` — move a member to another voice channel

**Cases & info**
`/case` `/reason` — view a case / edit its reason
`/userinfo` — details about a member
`/serverinfo` — details about this server
`/modlog` — recent moderation cases
`/invites` — who invited a member, and top inviters
`/automod` — AutoMod + raid protection status
`/settings` — this server's settings (ladder, anti-nuke, logging, decay)

**Community**
`/verify-setup` — post a Verify button (button-based verification, no captcha)
`/ticket` `/close` `/tickets` — private support tickets with transcripts
`/reactionrole` `/reactionroles` `/reactionrole-remove` — emoji → role

**Backup**
`/backup` — export roles, channels and settings as JSON
`/importsettings` — import settings from a backup file (settings only)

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

    @app_commands.command(name="help", description="Show all Heaven Moderation System commands")
    async def help(self, interaction: discord.Interaction):
        await interaction.response.send_message(
            embed=embeds.info("🛡️ Heaven Moderation System — Help", HELP_TEXT), ephemeral=True)
