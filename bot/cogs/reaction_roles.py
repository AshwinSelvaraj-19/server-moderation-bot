"""Reaction roles — /reactionrole, /reactionroles, /reactionrole-remove.

Bind an emoji on a message to a role; reacting grants it, removing
the reaction removes it. Works for unicode emoji and custom emoji.
The raw-reaction listeners need no special intents.
"""
import discord
from discord import app_commands
from discord.ext import commands

from bot import embeds
from bot.reaction_roles import emoji_key


class ReactionRoleCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    def _store(self):
        return getattr(self.bot, "reaction_role_store", None)

    @app_commands.command(name="reactionrole",
                          description="Bind an emoji on a message to a role")
    @app_commands.describe(message_id="Message ID to watch for reactions",
                           channel="Channel the message is in (defaults to this one)",
                           emoji="Emoji to react with (unicode or custom)",
                           role="Role to grant for that reaction")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def reactionrole(self, interaction: discord.Interaction,
                           message_id: str, emoji: str, role: discord.Role,
                           channel: discord.TextChannel | None = None):
        store = self._store()
        if store is None:
            await interaction.response.send_message(
                embed=embeds.error("Reaction roles unavailable",
                                   "The reaction-role store is not configured."),
                ephemeral=True)
            return
        try:
            key = emoji_key(emoji)
        except ValueError as exc:
            await interaction.response.send_message(
                embed=embeds.error("Bad emoji", str(exc)), ephemeral=True)
            return
        channel = channel or interaction.channel
        try:
            message = await channel.fetch_message(int(message_id))
        except (ValueError, discord.NotFound):
            await interaction.response.send_message(
                embed=embeds.error("Message not found",
                                   "I could not find that message in that channel."),
                ephemeral=True)
            return
        except discord.Forbidden:
            await interaction.response.send_message(
                embed=embeds.error("Cannot read that channel",
                                   "I don't have permission to read messages there."),
                ephemeral=True)
            return
        if role >= interaction.guild.me.top_role:
            await interaction.response.send_message(
                embed=embeds.error(
                    "Role too high",
                    "That role is higher than or equal to my highest role — "
                    "I would not be able to grant it."),
                ephemeral=True)
            return
        store.bind(interaction.guild.id, message.id, key, role.id)
        try:
            await message.add_reaction(key)
        except discord.HTTPException:
            pass  # binding is still saved; users can react manually
        await interaction.response.send_message(
            embed=embeds.success(
                "Reaction role bound",
                f"Reacting {key} on [this message]({message.jump_url}) now "
                f"grants {role.mention}."),
            ephemeral=True)

    @app_commands.command(name="reactionroles", description="List all reaction-role bindings in this server")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def reactionroles(self, interaction: discord.Interaction):
        store = self._store()
        if store is None:
            await interaction.response.send_message(
                embed=embeds.error("Reaction roles unavailable",
                                   "The reaction-role store is not configured."),
                ephemeral=True)
            return
        bindings = store.list_for_guild(interaction.guild.id)
        if not bindings:
            await interaction.response.send_message(
                embed=embeds.info("Reaction roles",
                                  "No reaction roles are set up yet. Use "
                                  "`/reactionrole` to bind one."),
                ephemeral=True)
            return
        lines = [f"{b['emoji']} on message `{b['message_id']}` → "
                 f"<@&{b['role_id']}>" for b in bindings]
        await interaction.response.send_message(
            embed=embeds.info(f"Reaction roles ({len(bindings)})",
                              "\n".join(lines)),
            ephemeral=True)

    @app_commands.command(name="reactionrole-remove",
                          description="Remove a reaction-role binding")
    @app_commands.describe(message_id="Message ID the binding is on",
                           emoji="Emoji the binding uses")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def reactionrole_remove(self, interaction: discord.Interaction,
                                  message_id: str, emoji: str):
        store = self._store()
        if store is None:
            await interaction.response.send_message(
                embed=embeds.error("Reaction roles unavailable",
                                   "The reaction-role store is not configured."),
                ephemeral=True)
            return
        try:
            removed = store.unbind(interaction.guild.id, int(message_id), emoji)
        except ValueError as exc:
            await interaction.response.send_message(
                embed=embeds.error("Bad emoji", str(exc)), ephemeral=True)
            return
        if not removed:
            await interaction.response.send_message(
                embed=embeds.error("Not found",
                                   "No binding exists for that message + emoji."),
                ephemeral=True)
            return
        await interaction.response.send_message(
            embed=embeds.success("Reaction role removed",
                                 "That emoji no longer grants a role on that message."),
            ephemeral=True)

    # -- listeners -----------------------------------------------------------
    async def _apply_reaction(self, payload: discord.RawReactionActionEvent,
                              add: bool):
        if payload.guild_id is None or payload.user_id == self.bot.user.id:
            return
        store = self._store()
        if store is None:
            return
        role_id = store.get_role(payload.guild_id, payload.message_id,
                                 payload.emoji)
        if role_id is None:
            return
        guild = self.bot.get_guild(payload.guild_id)
        if guild is None:
            return
        role = guild.get_role(role_id)
        member = payload.member or guild.get_member(payload.user_id)
        if role is None or member is None or member.bot:
            return
        if role >= guild.me.top_role:
            return
        try:
            if add:
                await member.add_roles(role, reason="Reaction role")
            else:
                await member.remove_roles(role, reason="Reaction removed")
        except discord.HTTPException:
            pass

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        await self._apply_reaction(payload, add=True)

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload: discord.RawReactionActionEvent):
        await self._apply_reaction(payload, add=False)
