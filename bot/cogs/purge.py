"""Advanced purge — /purge all | user | links | bots.

``/purge all <amount>`` is the original bulk delete (1–100 messages).
The filtered subcommands scan a wider window and delete up to
``amount`` matching messages, using the pure filters in
``bot/purge_filters.py``.
"""
import discord
from discord import app_commands
from discord.ext import commands

from bot import embeds
from bot.modlog import log_action
from bot.purge_filters import build_purge_check, collect_purge_targets

MAX_SCAN = 500  # how far back a filtered purge looks for matches


class PurgeCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    purge = app_commands.Group(name="purge",
                               description="Bulk-delete messages")

    async def _run_purge(self, interaction: discord.Interaction, kind: str,
                         amount: int, user: discord.Member | None,
                         label: str):
        if amount < 1 or amount > 100:
            await interaction.response.send_message(
                embed=embeds.error("Bad amount",
                                   "Amount must be between 1 and 100."),
                ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        check = build_purge_check(kind, user.id if user else None)
        try:
            if kind == "all":
                deleted = await interaction.channel.purge(limit=amount,
                                                          check=check)
                count = len(deleted)
            else:
                messages = []
                async for msg in interaction.channel.history(limit=MAX_SCAN):
                    messages.append(msg)
                    if len(messages) >= MAX_SCAN:
                        break
                targets = collect_purge_targets(messages, check, amount)
                if not targets:
                    await interaction.followup.send(
                        embed=embeds.info("Purge complete",
                                          f"No {label} messages found in the "
                                          f"last {MAX_SCAN} messages."),
                        ephemeral=True)
                    return
                try:
                    await interaction.channel.delete_messages(targets)
                except discord.HTTPException:
                    for msg in targets:
                        try:
                            await msg.delete()
                        except discord.HTTPException:
                            pass
                count = len(targets)
        except discord.Forbidden:
            await interaction.followup.send(embed=embeds.error(
                "Purge failed", "I don't have Manage Messages permission here."),
                ephemeral=True)
            return
        await log_action(self.bot, interaction.guild, "Purge",
                         interaction.user.id, interaction.user,
                         interaction.user,
                         f"Purged {count} {label} message(s) in "
                         f"#{interaction.channel.name}")
        await interaction.followup.send(
            embed=embeds.success("Purge complete",
                                 f"Deleted {count} {label} message(s)."),
            ephemeral=True)

    @purge.command(name="all", description="Bulk-delete recent messages (1-100)")
    @app_commands.describe(amount="How many messages to delete (1-100)")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def purge_all(self, interaction: discord.Interaction, amount: int = 10):
        await self._run_purge(interaction, "all", amount, None, "")

    @purge.command(name="user", description="Delete a member's recent messages")
    @app_commands.describe(member="Whose messages to delete",
                           amount="How many of their messages to delete (1-100)")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def purge_user(self, interaction: discord.Interaction,
                         member: discord.Member, amount: int = 10):
        await self._run_purge(interaction, "user", amount, member,
                              f"from {member.mention}")

    @purge.command(name="links", description="Delete recent messages containing links")
    @app_commands.describe(amount="How many link messages to delete (1-100)")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def purge_links(self, interaction: discord.Interaction, amount: int = 10):
        await self._run_purge(interaction, "links", amount, None, "link")

    @purge.command(name="bots", description="Delete recent messages sent by bots")
    @app_commands.describe(amount="How many bot messages to delete (1-100)")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def purge_bots(self, interaction: discord.Interaction, amount: int = 10):
        await self._run_purge(interaction, "bots", amount, None, "bot")
