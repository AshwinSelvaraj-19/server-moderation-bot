"""Invite tracking — who invited whom, and /invites.

The cog snapshots each guild's invites when the bot starts, then on
every join it re-fetches and diffs the ``uses`` counts to find which
invite was used. Fetching invites needs the Manage Server permission;
when the bot lacks it, tracking is skipped silently (no error spam).
"""
import discord
from discord import app_commands
from discord.ext import commands

from bot import embeds
from bot.invites import InviteCache


class InviteCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cache = InviteCache()

    def _store(self):
        return getattr(self.bot, "invite_store", None)

    @commands.Cog.listener()
    async def on_ready(self):
        for guild in self.bot.guilds:
            try:
                invites = await guild.invites()
            except (discord.Forbidden, discord.HTTPException):
                continue
            self.cache.set(guild.id, invites)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        store = self._store()
        if store is None:
            return
        try:
            invites = await member.guild.invites()
        except (discord.Forbidden, discord.HTTPException):
            return
        used = self.cache.refresh(member.guild.id, invites)
        if used is None:
            return
        store.record_invite(member.guild.id, member.id,
                            used.get("inviter_id"), used.get("code"),
                            joined_at=member.joined_at.isoformat()
                            if member.joined_at else "")

    @app_commands.command(name="invites", description="Show who invited a member, and top inviters")
    @app_commands.describe(member="Member to look up (defaults to you)")
    async def invites(self, interaction: discord.Interaction,
                      member: discord.Member | None = None):
        store = self._store()
        if store is None:
            await interaction.response.send_message(
                embed=embeds.error("Invite tracking unavailable",
                                   "The invite store is not configured."),
                ephemeral=True)
            return
        member = member or interaction.user
        record = store.get_inviter(interaction.guild.id, member.id)
        count = store.count_for(interaction.guild.id, member.id)
        top = store.invite_counts(interaction.guild.id, limit=5)
        lines = []
        if record and record.get("inviter_id"):
            lines.append(f"**Invited by:** <@{record['inviter_id']}> "
                         f"(invite `{record.get('invite_code') or '?'}`)")
        else:
            lines.append("**Invited by:** unknown (invite not tracked — "
                         "the bot must be online with the Manage Server "
                         "permission when members join).")
        lines.append(f"**{member} has invited:** {count} member(s)")
        if top:
            lines.append("")
            lines.append("**Top inviters:**")
            for i, row in enumerate(top, 1):
                lines.append(f"{i}. <@{row['inviter_id']}> — {row['count']}")
        await interaction.response.send_message(
            embed=embeds.info(f"🔗 Invites — {member}", "\n".join(lines)),
            ephemeral=True)
