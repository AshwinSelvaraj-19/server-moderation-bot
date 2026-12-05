"""Support tickets — /ticket, /close, /tickets.

``/ticket`` opens a private channel (opener + moderators only) under
a "Tickets" category. ``/close`` writes a plain-text transcript of
the channel history to the modlog channel as a file attachment, logs
a case, then deletes the ticket channel.
"""
import io

import discord
from discord import app_commands
from discord.ext import commands

from bot import embeds
from bot.modlog import log_action
from bot.tickets import TICKET_CATEGORY_NAME, build_transcript, ticket_channel_name


def _moderator_roles(guild):
    """Roles allowed into ticket channels (moderation permissions)."""
    roles = []
    for role in guild.roles:
        perms = role.permissions
        if perms.manage_messages or perms.moderate_members or perms.ban_members \
                or perms.manage_guild:
            roles.append(role)
    return roles


class TicketCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def _store(self):
        return getattr(self.bot, "ticket_store", None)

    async def _get_category(self, guild):
        category = discord.utils.get(guild.categories,
                                     name=TICKET_CATEGORY_NAME)
        if category is None:
            try:
                category = await guild.create_category(TICKET_CATEGORY_NAME)
            except discord.Forbidden:
                return None
        return category

    @app_commands.command(name="ticket", description="Open a private support ticket")
    @app_commands.describe(reason="What do you need help with?")
    async def ticket(self, interaction: discord.Interaction,
                     reason: str = "No reason given"):
        store = self._store()
        if store is None:
            await interaction.response.send_message(
                embed=embeds.error("Tickets unavailable",
                                   "The ticket store is not configured."),
                ephemeral=True)
            return
        existing = store.get_open_ticket_for_user(interaction.guild.id,
                                                  interaction.user.id)
        if existing is not None:
            channel = interaction.guild.get_channel(existing["channel_id"])
            where = channel.mention if channel else f"ticket #{existing['id']}"
            await interaction.response.send_message(
                embed=embeds.info("Ticket already open",
                                  f"You already have an open ticket: {where}"),
                ephemeral=True)
            return
        category = await self._get_category(interaction.guild)
        if category is None:
            await interaction.response.send_message(
                embed=embeds.error("Ticket failed",
                                   "I don't have permission to create the "
                                   "Tickets category."),
                ephemeral=True)
            return
        # Reserve the ticket row first so the channel name gets its id.
        placeholder = store.open_ticket(interaction.guild.id, 0,
                                        interaction.user.id, reason)
        name = ticket_channel_name(interaction.user.name, placeholder["id"])
        overwrites = {
            interaction.guild.default_role:
                discord.PermissionOverwrite(view_channel=False),
            interaction.user:
                discord.PermissionOverwrite(view_channel=True,
                                          send_messages=True,
                                          read_message_history=True),
            interaction.guild.me:
                discord.PermissionOverwrite(view_channel=True,
                                          send_messages=True,
                                          manage_channels=True,
                                          read_message_history=True),
        }
        for role in _moderator_roles(interaction.guild):
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True,
                read_message_history=True)
        try:
            channel = await interaction.guild.create_text_channel(
                name, category=category, overwrites=overwrites,
                topic=f"Support ticket for {interaction.user} — {reason[:100]}")
        except discord.Forbidden:
            await interaction.response.send_message(
                embed=embeds.error("Ticket failed",
                                   "I don't have permission to create the "
                                   "ticket channel."),
                ephemeral=True)
            return
        # Point the placeholder row at the real channel.
        store.set_channel(placeholder["id"], channel.id)
        await channel.send(embed=embeds.info(
            f"🎫 Ticket #{placeholder['id']}",
            f"{interaction.user.mention} opened this ticket.\n"
            f"**Reason:** {reason}\n\nA moderator will be with you shortly. "
            "Use `/close` to close it when you are done."))
        await interaction.response.send_message(
            embed=embeds.success("Ticket opened",
                                 f"Your ticket is ready: {channel.mention}"),
            ephemeral=True)

    @app_commands.command(name="close", description="Close this ticket (transcript saved to the modlog)")
    @app_commands.describe(reason="Why the ticket is being closed")
    async def close(self, interaction: discord.Interaction,
                    reason: str = "No reason given"):
        store = self._store()
        if store is None:
            await interaction.response.send_message(
                embed=embeds.error("Tickets unavailable",
                                   "The ticket store is not configured."),
                ephemeral=True)
            return
        ticket = store.get_ticket_by_channel(interaction.channel.id)
        if ticket is None:
            await interaction.response.send_message(
                embed=embeds.error("Not a ticket",
                                   "This channel is not an open ticket."),
                ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True)
        messages = []
        try:
            async for msg in interaction.channel.history(limit=500,
                                                         oldest_first=True):
                messages.append({
                    "author": str(msg.author),
                    "created_at": msg.created_at.isoformat()
                    if msg.created_at else "",
                    "content": msg.content,
                    "attachments": [a.url for a in msg.attachments],
                })
        except discord.HTTPException:
            pass
        transcript = build_transcript(interaction.channel.name, messages)
        file = discord.File(io.BytesIO(transcript.encode("utf-8")),
                            filename=f"ticket-{ticket['id']}-transcript.txt")
        from bot.guild_settings import resolve_modlog_channel_id
        channel_id = resolve_modlog_channel_id(self.bot, interaction.guild.id)
        sent_to_modlog = False
        if channel_id:
            try:
                modlog_channel = interaction.guild.get_channel(channel_id)
                if modlog_channel is None:
                    modlog_channel = await self.bot.fetch_channel(channel_id)
                await modlog_channel.send(
                    content=(f"📄 Transcript for ticket #{ticket['id']} "
                             f"(<@{ticket['user_id']}>, closed by "
                             f"{interaction.user}): {reason}"),
                    file=file)
                sent_to_modlog = True
            except Exception:  # noqa: BLE001 — transcript must not block closing
                sent_to_modlog = False
        await log_action(self.bot, interaction.guild, "Ticket closed",
                         ticket["user_id"], interaction.user, interaction.user,
                         f"Ticket #{ticket['id']}: {reason}",
                         extra=f"{len(messages)} messages in transcript"
                         + (" — sent to modlog" if sent_to_modlog
                            else " — modlog channel not set"))
        store.close_ticket(ticket["id"])
        if not sent_to_modlog:
            await interaction.followup.send(
                content="Ticket closed. No modlog channel is set, so here is "
                        "the transcript:",
                file=discord.File(io.BytesIO(transcript.encode("utf-8")),
                                  filename=f"ticket-{ticket['id']}-transcript.txt"),
                ephemeral=True)
        try:
            await interaction.channel.delete(
                reason=f"Ticket #{ticket['id']} closed by {interaction.user}: {reason}")
        except discord.Forbidden:
            await interaction.followup.send(
                embed=embeds.error(
                    "Ticket closed, channel kept",
                    "I closed the ticket in the log but I don't have "
                    "permission to delete the channel — please delete it "
                    "manually."),
                ephemeral=True)

    @app_commands.command(name="tickets", description="List all open support tickets")
    @app_commands.checks.has_permissions(manage_messages=True)
    async def tickets(self, interaction: discord.Interaction):
        store = self._store()
        if store is None:
            await interaction.response.send_message(
                embed=embeds.error("Tickets unavailable",
                                   "The ticket store is not configured."),
                ephemeral=True)
            return
        open_tickets = store.list_open_tickets(interaction.guild.id)
        if not open_tickets:
            await interaction.response.send_message(
                embed=embeds.info("Open tickets", "No open tickets right now."),
                ephemeral=True)
            return
        lines = []
        for t in open_tickets:
            channel = interaction.guild.get_channel(t["channel_id"])
            where = channel.mention if channel else f"(channel {t['channel_id']} gone)"
            lines.append(f"**#{t['id']}** {where} — <@{t['user_id']}>: "
                         f"{t['reason'][:80]}")
        await interaction.response.send_message(
            embed=embeds.info(f"Open tickets ({len(open_tickets)})",
                              "\n".join(lines)),
            ephemeral=True)
