"""Moderation slash commands.

Every command reuses the permission + hierarchy checks from
``bot/checks.py`` (the same helpers the terminal operations use),
replies with an embed, and writes a case to the modlog
(SQLite + modlog channel via ``bot/modlog.py``).
"""
import time
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands

from bot import embeds
from bot.checks import can_moderate, check_invoker_can_moderate
from bot.modlog import log_action
from bot.warns import (apply_escalation, describe_step, escalation_action,
                       next_escalation_action)
from operations.moderation import ModerationOperations


async def _deny(interaction, reason: str):
    await interaction.response.send_message(
        embed=embeds.error("Cannot do that", reason), ephemeral=True)


def validate_nuke_confirm(confirm) -> bool:
    """Only the literal word "yes" (any case, surrounding spaces ok) nukes."""
    return isinstance(confirm, str) and confirm.strip().lower() == "yes"


def clone_channel_kwargs(channel) -> dict:
    """Kwargs to recreate ``channel`` identically (duck-typed channel).

    Used by /nuke: the new channel is created first, then the old one
    is deleted, so a failure never leaves the server without the channel.
    """
    overwrites = {}
    for target, overwrite in getattr(channel, "overwrites", {}).items():
        overwrites[target] = overwrite
    return {
        "name": channel.name,
        "topic": getattr(channel, "topic", None),
        "category": getattr(channel, "category", None),
        "position": getattr(channel, "position", 0),
        "slowmode_delay": getattr(channel, "slowmode_delay", 0),
        "nsfw": bool(getattr(channel, "nsfw", False)),
        "overwrites": overwrites,
        "default_auto_archive_duration": getattr(
            channel, "default_auto_archive_duration", None),
    }


class ModerationCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def _guard(self, interaction, member, action: str, permission: str) -> bool:
        """Bot permission + hierarchy + invoker hierarchy. True = proceed."""
        ok, reason = can_moderate(interaction.guild, member, permission, action)
        if not ok:
            await _deny(interaction, reason)
            return False
        ok, reason = check_invoker_can_moderate(interaction, member, action)
        if not ok:
            await _deny(interaction, reason)
            return False
        return True

    # -- ban / kick / timeout -------------------------------------------------
    @app_commands.command(name="ban", description="Ban a member from the server")
    @app_commands.describe(member="Member to ban", reason="Why they are being banned",
                           delete_days="Days of their messages to delete (0-7)")
    @app_commands.checks.has_permissions(ban_members=True)
    async def ban(self, interaction: discord.Interaction, member: discord.Member,
                  reason: str = "No reason given", delete_days: int = 0):
        if not await self._guard(interaction, member, "ban", "ban_members"):
            return
        delete_days = max(0, min(7, delete_days))
        await interaction.response.defer(ephemeral=True)
        try:
            await member.ban(reason=f"{interaction.user}: {reason}",
                             delete_message_days=delete_days)
        except discord.Forbidden:
            await interaction.followup.send(embed=embeds.error(
                "Ban failed", "I don't have permission to ban that member."), ephemeral=True)
            return
        case = await log_action(self.bot, interaction.guild, "Ban", member.id,
                                member, interaction.user, reason)
        await interaction.followup.send(
            embed=embeds.mod_action("Ban", member, interaction.user, reason,
                                    case_number=case["case_number"]), ephemeral=True)

    @app_commands.command(name="kick", description="Kick a member from the server")
    @app_commands.describe(member="Member to kick", reason="Why they are being kicked")
    @app_commands.checks.has_permissions(kick_members=True)
    async def kick(self, interaction: discord.Interaction, member: discord.Member,
                   reason: str = "No reason given"):
        if not await self._guard(interaction, member, "kick", "kick_members"):
            return
        await interaction.response.defer(ephemeral=True)
        try:
            await member.kick(reason=f"{interaction.user}: {reason}")
        except discord.Forbidden:
            await interaction.followup.send(embed=embeds.error(
                "Kick failed", "I don't have permission to kick that member."), ephemeral=True)
            return
        case = await log_action(self.bot, interaction.guild, "Kick", member.id,
                                member, interaction.user, reason)
        await interaction.followup.send(
            embed=embeds.mod_action("Kick", member, interaction.user, reason,
                                    case_number=case["case_number"]), ephemeral=True)

    @app_commands.command(name="timeout", description="Timeout a member (mute them for a while)")
    @app_commands.describe(member="Member to timeout", minutes="Timeout length in minutes (max 40320 = 28 days)",
                           reason="Why they are being timed out")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def timeout(self, interaction: discord.Interaction, member: discord.Member,
                      minutes: int = 10, reason: str = "No reason given"):
        if not await self._guard(interaction, member, "timeout", "moderate_members"):
            return
        if minutes < 1 or minutes > 40320:
            await _deny(interaction, "Timeout must be between 1 and 40320 minutes (28 days max).")
            return
        await interaction.response.defer(ephemeral=True)
        try:
            await member.timeout(timedelta(minutes=minutes),
                                 reason=f"{interaction.user}: {reason}")
        except discord.Forbidden:
            await interaction.followup.send(embed=embeds.error(
                "Timeout failed", "I don't have permission to timeout that member."), ephemeral=True)
            return
        case = await log_action(self.bot, interaction.guild, "Timeout", member.id,
                                member, interaction.user, reason,
                                extra=f"Duration: {minutes} minutes")
        await interaction.followup.send(
            embed=embeds.mod_action("Timeout", member, interaction.user,
                                    f"{reason} ({minutes} min)",
                                    case_number=case["case_number"]), ephemeral=True)

    @app_commands.command(name="untimeout", description="Remove a member's timeout")
    @app_commands.describe(member="Member to remove the timeout from")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def untimeout(self, interaction: discord.Interaction, member: discord.Member):
        if not await self._guard(interaction, member, "untimeout", "moderate_members"):
            return
        await interaction.response.defer(ephemeral=True)
        try:
            await member.timeout(None, reason=f"Timeout removed by {interaction.user}")
        except discord.Forbidden:
            await interaction.followup.send(embed=embeds.error(
                "Untimeout failed", "I don't have permission to do that."), ephemeral=True)
            return
        case = await log_action(self.bot, interaction.guild, "Untimeout", member.id,
                                member, interaction.user, "Timeout removed")
        await interaction.followup.send(
            embed=embeds.mod_action("Untimeout", member, interaction.user,
                                    "Timeout removed", case_number=case["case_number"]),
            ephemeral=True)

    @app_commands.command(name="unban", description="Unban a user by their Discord ID")
    @app_commands.describe(user_id="Discord user ID to unban", reason="Why they are being unbanned")
    @app_commands.checks.has_permissions(ban_members=True)
    async def unban(self, interaction: discord.Interaction, user_id: str,
                    reason: str = "No reason given"):
        from bot.checks import check_guild_permission
        ok, missing = check_guild_permission(interaction.guild, "ban_members")
        if not ok:
            await _deny(interaction, f"Bot does not have permission.\nRequired permission: {missing}")
            return
        await interaction.response.defer(ephemeral=True)
        try:
            user = await self.bot.fetch_user(int(user_id))
            await interaction.guild.unban(user, reason=f"{interaction.user}: {reason}")
        except ValueError:
            await interaction.followup.send(embed=embeds.error(
                "Unban failed", "That is not a valid user ID."), ephemeral=True)
            return
        except discord.NotFound:
            await interaction.followup.send(embed=embeds.error(
                "Unban failed", "User not found, or they are not banned."), ephemeral=True)
            return
        except discord.Forbidden:
            await interaction.followup.send(embed=embeds.error(
                "Unban failed", "I don't have permission to unban."), ephemeral=True)
            return
        case = await log_action(self.bot, interaction.guild, "Unban", int(user_id),
                                user, interaction.user, reason)
        await interaction.followup.send(
            embed=embeds.mod_action("Unban", user, interaction.user, reason,
                                    case_number=case["case_number"]), ephemeral=True)

    # -- warns ----------------------------------------------------------------
    def _ladder(self, guild_id: int):
        """This guild's strike escalation ladder (per-guild or default)."""
        store = getattr(self.bot, "guild_settings", None)
        if store is not None:
            return store.get_escalation_ladder(guild_id)
        from bot.warns import DEFAULT_LADDER
        return DEFAULT_LADDER

    def _decay_days(self, guild_id: int) -> int:
        """Warn decay for this guild (0 = warns never decay)."""
        store = getattr(self.bot, "guild_settings", None)
        if store is not None:
            return store.warn_decay_days(guild_id)
        return 90

    @app_commands.command(name="warn", description="Warn a member (strike escalation ladder applies)")
    @app_commands.describe(member="Member to warn", reason="Why they are being warned")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def warn(self, interaction: discord.Interaction, member: discord.Member,
                   reason: str = "No reason given"):
        if member == interaction.guild.owner or member == interaction.guild.me:
            await _deny(interaction, "That member cannot be warned.")
            return
        ok, why = check_invoker_can_moderate(interaction, member, "warn")
        if not ok:
            await _deny(interaction, why)
            return
        await interaction.response.defer(ephemeral=True)
        ladder = self._ladder(interaction.guild.id)
        decay = self._decay_days(interaction.guild.id)
        warn = self.bot.warn_store.add_warn(interaction.guild.id, member.id,
                                            interaction.user.id, reason)
        total = self.bot.warn_store.count_warnings(
            interaction.guild.id, member.id, decay_days=decay)
        case = await log_action(self.bot, interaction.guild, "Warn", member.id,
                                member, interaction.user, reason,
                                extra=f"Warn #{warn['case_number']} — total strikes: {total}")
        step = escalation_action(total, ladder)
        description = (f"{member.mention} has been warned.\n"
                       f"**Reason:** {reason}\n"
                       f"**Strikes:** {total} (this strike: {describe_step(step)})")
        escalation = await apply_escalation(self.bot, interaction.guild, member,
                                            total, ladder, actor=interaction.user)
        description += f"\n\n{escalation}"
        nxt = next_escalation_action(total, ladder)
        if nxt is not None:
            description += f"\nNext strike: {describe_step(nxt)}."
        await interaction.followup.send(
            embed=embeds.mod_action("Warn", member, interaction.user, description,
                                    case_number=case["case_number"]), ephemeral=True)

    @app_commands.command(name="escalation", description="Show a member's strikes and the next escalation step")
    @app_commands.describe(member="Member to look up")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def escalation(self, interaction: discord.Interaction, member: discord.Member):
        ladder = self._ladder(interaction.guild.id)
        decay = self._decay_days(interaction.guild.id)
        total = self.bot.warn_store.count_warnings(
            interaction.guild.id, member.id, decay_days=decay)
        lines = [f"**Strikes:** {total}"]
        for step in sorted(ladder, key=lambda s: s["strikes"]):
            marker = "➡️ " if step["strikes"] == total + 1 else "   "
            done = "✅" if step["strikes"] <= total else "  "
            lines.append(f"{marker}{done} {step['strikes']} strike(s) → "
                         f"{describe_step(step)}")
        nxt = next_escalation_action(total, ladder)
        lines.append(f"\nNext strike: {describe_step(nxt)}." if nxt else
                     "\nAlready at the top of the ladder.")
        await interaction.response.send_message(
            embed=embeds.info(f"📈 Escalation for {member}", "\n".join(lines)),
            ephemeral=True)

    @app_commands.command(name="warnings", description="Show a member's warnings")
    @app_commands.describe(member="Member whose warnings to show")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def warnings(self, interaction: discord.Interaction, member: discord.Member):
        decay = self._decay_days(interaction.guild.id)
        warns = self.bot.warn_store.list_warnings(
            interaction.guild.id, member.id, decay_days=decay)
        if not warns:
            note = (f" (warns decay after {decay} days)"
                    if decay else " (warns never decay)")
            await interaction.response.send_message(
                embed=embeds.info("Warnings",
                                  f"{member.mention} has no active warnings{note}."),
                ephemeral=True)
            return
        lines = [f"**#{w['case_number']}** — {w['reason']} "
                 f"(<@{w['moderator_id']}>, {w['created_at'][:10]})" for w in warns]
        await interaction.response.send_message(
            embed=embeds.info(f"Warnings for {member} ({len(warns)})",
                              "\n".join(lines)), ephemeral=True)

    @app_commands.command(name="clearwarns", description="Clear all warnings for a member")
    @app_commands.describe(member="Member whose warnings to clear")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def clearwarns(self, interaction: discord.Interaction, member: discord.Member):
        removed = self.bot.warn_store.clear_warnings(interaction.guild.id, member.id)
        if removed:
            await log_action(self.bot, interaction.guild, "Clear warns", member.id,
                             member, interaction.user, f"Cleared {removed} warning(s)")
        await interaction.response.send_message(
            embed=embeds.success("Warnings cleared",
                                 f"Removed {removed} warning(s) for {member.mention}."),
            ephemeral=True)

    # -- channel moderation ---------------------------------------------------
    @app_commands.command(name="slowmode", description="Set slowmode delay on this channel (0 to turn off)")
    @app_commands.describe(seconds="Delay in seconds (0-21600)")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def slowmode(self, interaction: discord.Interaction, seconds: int = 5):
        if seconds < 0 or seconds > 21600:
            await _deny(interaction, "Slowmode must be between 0 and 21600 seconds.")
            return
        await interaction.response.defer(ephemeral=True)
        try:
            await interaction.channel.edit(slowmode_delay=seconds)
        except discord.Forbidden:
            await interaction.followup.send(embed=embeds.error(
                "Slowmode failed", "I don't have Manage Channels permission here."), ephemeral=True)
            return
        state = f"Slowmode set to {seconds}s" if seconds else "Slowmode turned off"
        await log_action(self.bot, interaction.guild, "Slowmode", interaction.user.id,
                         interaction.user, interaction.user,
                         f"{state} in #{interaction.channel.name}")
        await interaction.followup.send(
            embed=embeds.success("Slowmode", f"{state} in {interaction.channel.mention}."),
            ephemeral=True)

    @app_commands.command(name="lockdown", description="Lock this channel (nobody can send messages)")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def lockdown(self, interaction: discord.Interaction):
        from operations.server_management import ServerManagementOperations
        ops = ServerManagementOperations(self.bot, interaction.guild)
        ok, msg = await ops.set_lockdown(interaction.channel, locked=True)
        if not ok:
            await _deny(interaction, msg)
            return
        await log_action(self.bot, interaction.guild, "Lockdown", interaction.user.id,
                         interaction.user, interaction.user,
                         f"Locked #{interaction.channel.name}")
        await interaction.response.send_message(
            embed=embeds.success("Lockdown", f"🔒 {interaction.channel.mention} is locked down."))

    @app_commands.command(name="unlock", description="Unlock this channel")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def unlock(self, interaction: discord.Interaction):
        from operations.server_management import ServerManagementOperations
        ops = ServerManagementOperations(self.bot, interaction.guild)
        ok, msg = await ops.set_lockdown(interaction.channel, locked=False)
        if not ok:
            await _deny(interaction, msg)
            return
        await log_action(self.bot, interaction.guild, "Unlock", interaction.user.id,
                         interaction.user, interaction.user,
                         f"Unlocked #{interaction.channel.name}")
        await interaction.response.send_message(
            embed=embeds.success("Unlock", f"🔓 {interaction.channel.mention} is unlocked."))

    # -- member management ----------------------------------------------------
    @app_commands.command(name="nick", description="Change a member's nickname")
    @app_commands.describe(member="Member to rename", nickname="New nickname (empty to reset)")
    @app_commands.checks.has_permissions(manage_nicknames=True)
    async def nick(self, interaction: discord.Interaction, member: discord.Member,
                   nickname: str = ""):
        if not await self._guard(interaction, member, "nick", "manage_nicknames"):
            return
        await interaction.response.defer(ephemeral=True)
        try:
            await member.edit(nick=nickname or None, reason=f"By {interaction.user}")
        except discord.Forbidden:
            await interaction.followup.send(embed=embeds.error(
                "Nickname failed", "I don't have permission to change that nickname."), ephemeral=True)
            return
        await log_action(self.bot, interaction.guild, "Nickname", member.id,
                         member, interaction.user, f"Nickname set to: {nickname or '(reset)'}")
        await interaction.followup.send(
            embed=embeds.success("Nickname updated",
                                 f"{member.mention}'s nickname is now **{nickname or member.name}**."),
            ephemeral=True)

    @app_commands.command(name="role", description="Add or remove a role from a member")
    @app_commands.describe(member="Member to update", role="Role to add or remove",
                           action="Add the role or remove it")
    @app_commands.checks.has_permissions(manage_roles=True)
    @app_commands.choices(action=[
        app_commands.Choice(name="add", value="add"),
        app_commands.Choice(name="remove", value="remove"),
    ])
    async def role(self, interaction: discord.Interaction, member: discord.Member,
                   role: discord.Role, action: str):
        if member == interaction.guild.owner:
            await _deny(interaction, "Cannot change the server owner's roles.")
            return
        if role >= interaction.guild.me.top_role:
            await _deny(interaction, "That role is higher than or equal to my highest role.")
            return
        if role >= interaction.user.top_role and interaction.user != interaction.guild.owner:
            await _deny(interaction, "That role is higher than or equal to your highest role.")
            return
        await interaction.response.defer(ephemeral=True)
        try:
            if action == "add":
                await member.add_roles(role, reason=f"By {interaction.user}")
            else:
                await member.remove_roles(role, reason=f"By {interaction.user}")
        except discord.Forbidden:
            await interaction.followup.send(embed=embeds.error(
                "Role update failed", "I don't have permission to manage that role."), ephemeral=True)
            return
        verb = "added to" if action == "add" else "removed from"
        await log_action(self.bot, interaction.guild, f"Role {action}", member.id,
                         member, interaction.user, f"Role {role.name} {verb} {member}")
        await interaction.followup.send(
            embed=embeds.success("Role updated",
                                 f"Role {role.mention} {verb} {member.mention}."),
            ephemeral=True)

    # -- voice moderation -----------------------------------------------------
    async def _voice_guard(self, interaction, member, action: str,
                           permission: str) -> bool:
        """Hierarchy/permission check + the member must be in a voice channel."""
        if not await self._guard(interaction, member, action, permission):
            return False
        if getattr(member, "voice", None) is None:
            await _deny(interaction, f"{member.mention} is not in a voice channel.")
            return False
        return True

    async def _voice_edit(self, interaction, member, action: str, label: str,
                          **kwargs):
        """Apply one voice edit (mute/deafen/move) and log it as a case."""
        await interaction.response.defer(ephemeral=True)
        try:
            await member.edit(reason=f"{interaction.user}: {label}", **kwargs)
        except discord.Forbidden:
            await interaction.followup.send(embed=embeds.error(
                f"{label} failed", "I don't have permission to do that."),
                ephemeral=True)
            return
        case = await log_action(self.bot, interaction.guild, action, member.id,
                                member, interaction.user, label)
        await interaction.followup.send(
            embed=embeds.mod_action(action, member, interaction.user, label,
                                    case_number=case["case_number"]),
            ephemeral=True)

    @app_commands.command(name="vmute", description="Server-mute a member in voice")
    @app_commands.describe(member="Member to server-mute")
    @app_commands.checks.has_permissions(mute_members=True)
    async def vmute(self, interaction: discord.Interaction, member: discord.Member):
        if not await self._voice_guard(interaction, member, "vmute", "mute_members"):
            return
        await self._voice_edit(interaction, member, "Voice mute",
                               "Server-muted in voice", mute=True)

    @app_commands.command(name="vunmute", description="Server-unmute a member in voice")
    @app_commands.describe(member="Member to server-unmute")
    @app_commands.checks.has_permissions(mute_members=True)
    async def vunmute(self, interaction: discord.Interaction, member: discord.Member):
        if not await self._voice_guard(interaction, member, "vunmute", "mute_members"):
            return
        await self._voice_edit(interaction, member, "Voice unmute",
                               "Server-unmuted in voice", mute=False)

    @app_commands.command(name="vdeafen", description="Server-deafen a member in voice")
    @app_commands.describe(member="Member to server-deafen")
    @app_commands.checks.has_permissions(mute_members=True)
    async def vdeafen(self, interaction: discord.Interaction, member: discord.Member):
        if not await self._voice_guard(interaction, member, "vdeafen", "mute_members"):
            return
        await self._voice_edit(interaction, member, "Voice deafen",
                               "Server-deafened in voice", deafen=True)

    @app_commands.command(name="vundeafen", description="Server-undeafen a member in voice")
    @app_commands.describe(member="Member to server-undeafen")
    @app_commands.checks.has_permissions(mute_members=True)
    async def vundeafen(self, interaction: discord.Interaction, member: discord.Member):
        if not await self._voice_guard(interaction, member, "vundeafen", "mute_members"):
            return
        await self._voice_edit(interaction, member, "Voice undeafen",
                               "Server-undeafened in voice", deafen=False)

    @app_commands.command(name="disconnect", description="Disconnect a member from voice")
    @app_commands.describe(member="Member to disconnect from voice")
    @app_commands.checks.has_permissions(move_members=True)
    async def disconnect(self, interaction: discord.Interaction,
                         member: discord.Member):
        if not await self._voice_guard(interaction, member, "disconnect",
                                       "move_members"):
            return
        await interaction.response.defer(ephemeral=True)
        try:
            await member.move_to(None, reason=f"Disconnected by {interaction.user}")
        except discord.Forbidden:
            await interaction.followup.send(embed=embeds.error(
                "Disconnect failed", "I don't have permission to do that."),
                ephemeral=True)
            return
        case = await log_action(self.bot, interaction.guild, "Voice disconnect",
                                member.id, member, interaction.user,
                                "Disconnected from voice")
        await interaction.followup.send(
            embed=embeds.mod_action("Voice disconnect", member,
                                    interaction.user, "Disconnected from voice",
                                    case_number=case["case_number"]),
            ephemeral=True)

    @app_commands.command(name="move", description="Move a member to another voice channel")
    @app_commands.describe(member="Member to move",
                           channel="Voice channel to move them to")
    @app_commands.checks.has_permissions(move_members=True)
    async def move(self, interaction: discord.Interaction, member: discord.Member,
                   channel: discord.VoiceChannel):
        if not await self._voice_guard(interaction, member, "move", "move_members"):
            return
        await interaction.response.defer(ephemeral=True)
        try:
            await member.move_to(channel, reason=f"Moved by {interaction.user}")
        except discord.Forbidden:
            await interaction.followup.send(embed=embeds.error(
                "Move failed", "I don't have permission to do that."),
                ephemeral=True)
            return
        case = await log_action(self.bot, interaction.guild, "Voice move",
                                member.id, member, interaction.user,
                                f"Moved to #{channel.name}")
        await interaction.followup.send(
            embed=embeds.mod_action("Voice move", member, interaction.user,
                                    f"Moved to {channel.mention}",
                                    case_number=case["case_number"]),
            ephemeral=True)

    # -- channel nuke ---------------------------------------------------------
    @app_commands.command(name="nuke", description="Delete this channel and recreate it identically (confirm: yes)")
    @app_commands.describe(confirm="Type exactly: yes")
    @app_commands.checks.has_permissions(manage_channels=True)
    async def nuke(self, interaction: discord.Interaction, confirm: str):
        if not validate_nuke_confirm(confirm):
            await _deny(interaction,
                        "This deletes the channel. To confirm, run the command "
                        "again with `confirm: yes`.")
            return
        channel = interaction.channel
        await interaction.response.defer(ephemeral=True)
        kwargs = clone_channel_kwargs(channel)
        try:
            new_channel = await interaction.guild.create_text_channel(**kwargs)
        except discord.Forbidden:
            await interaction.followup.send(embed=embeds.error(
                "Nuke failed", "I don't have permission to create channels here."),
                ephemeral=True)
            return
        await log_action(self.bot, interaction.guild, "Channel nuke",
                         interaction.user.id, interaction.user, interaction.user,
                         f"Nuked #{channel.name} — recreated as {new_channel.mention}")
        try:
            await channel.delete(reason=f"Nuked by {interaction.user}")
        except discord.Forbidden:
            await interaction.followup.send(
                embed=embeds.error(
                    "Nuke half-done",
                    f"I created {new_channel.mention} but I don't have "
                    "permission to delete the old channel — please delete it "
                    "manually."),
                ephemeral=True)
            return
        await new_channel.send(embed=embeds.info(
            "💥 Channel nuked",
            f"This channel was recreated by {interaction.user.mention}. "
            "Previous messages are gone."))
        await interaction.followup.send(
            embed=embeds.success("Channel nuked",
                                 f"Recreated as {new_channel.mention}."),
            ephemeral=True)

    # -- tempban / softban / quarantine --------------------------------------
    @app_commands.command(name="tempban", description="Ban a member temporarily (auto-unban when it expires)")
    @app_commands.describe(member="Member to tempban", minutes="Ban length in minutes (max 40320 = 28 days)",
                           reason="Why they are being tempbanned")
    @app_commands.checks.has_permissions(ban_members=True)
    async def tempban(self, interaction: discord.Interaction, member: discord.Member,
                      minutes: int = 60, reason: str = "No reason given"):
        if not await self._guard(interaction, member, "ban", "ban_members"):
            return
        if minutes < 1 or minutes > 40320:
            await _deny(interaction, "Duration must be between 1 and 40320 minutes (28 days max).")
            return
        await interaction.response.defer(ephemeral=True)
        ops = ModerationOperations(self.bot, interaction.guild)
        ok, message = await ops.tempban_user(member.id, minutes, reason)
        if not ok:
            await interaction.followup.send(embed=embeds.error("Tempban failed", message),
                                            ephemeral=True)
            return
        case = await log_action(self.bot, interaction.guild, "Tempban", member.id,
                                member, interaction.user, reason,
                                extra=f"Duration: {minutes} minutes — auto-unban scheduled")
        await interaction.followup.send(
            embed=embeds.mod_action("Tempban", member, interaction.user,
                                    f"{reason} ({minutes} min, auto-unban)",
                                    case_number=case["case_number"]), ephemeral=True)

    @app_commands.command(name="softban", description="Ban then immediately unban (kicks + wipes 7 days of messages)")
    @app_commands.describe(member="Member to softban", reason="Why they are being softbanned")
    @app_commands.checks.has_permissions(ban_members=True)
    async def softban(self, interaction: discord.Interaction, member: discord.Member,
                      reason: str = "No reason given"):
        if not await self._guard(interaction, member, "ban", "ban_members"):
            return
        await interaction.response.defer(ephemeral=True)
        ops = ModerationOperations(self.bot, interaction.guild)
        ok, message = await ops.softban_user(member.id, reason)
        if not ok:
            await interaction.followup.send(embed=embeds.error("Softban failed", message),
                                            ephemeral=True)
            return
        case = await log_action(self.bot, interaction.guild, "Softban", member.id,
                                member, interaction.user, reason,
                                extra="Ban + immediate unban, 7 days of messages deleted")
        await interaction.followup.send(
            embed=embeds.mod_action("Softban", member, interaction.user, reason,
                                    case_number=case["case_number"]), ephemeral=True)

    @app_commands.command(name="quarantine", description="Strip a member's roles and give them the Quarantined role")
    @app_commands.describe(member="Member to quarantine", reason="Why they are being quarantined")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def quarantine(self, interaction: discord.Interaction, member: discord.Member,
                         reason: str = "No reason given"):
        if not await self._guard(interaction, member, "quarantine", "manage_roles"):
            return
        await interaction.response.defer(ephemeral=True)
        ops = ModerationOperations(self.bot, interaction.guild)
        ok, message = await ops.quarantine_user(member, reason)
        if not ok:
            await interaction.followup.send(embed=embeds.error("Quarantine failed", message),
                                            ephemeral=True)
            return
        case = await log_action(self.bot, interaction.guild, "Quarantine", member.id,
                                member, interaction.user, reason, extra=message)
        await interaction.followup.send(
            embed=embeds.mod_action("Quarantine", member, interaction.user, message,
                                    case_number=case["case_number"]), ephemeral=True)

    @app_commands.command(name="unquarantine", description="Restore a quarantined member's original roles")
    @app_commands.describe(member="Member to unquarantine")
    @app_commands.checks.has_permissions(manage_roles=True)
    async def unquarantine(self, interaction: discord.Interaction, member: discord.Member):
        if not await self._guard(interaction, member, "quarantine", "manage_roles"):
            return
        await interaction.response.defer(ephemeral=True)
        ops = ModerationOperations(self.bot, interaction.guild)
        ok, message = await ops.unquarantine_user(member)
        if not ok:
            await interaction.followup.send(embed=embeds.error("Unquarantine failed", message),
                                            ephemeral=True)
            return
        case = await log_action(self.bot, interaction.guild, "Unquarantine", member.id,
                                member, interaction.user, message)
        await interaction.followup.send(
            embed=embeds.mod_action("Unquarantine", member, interaction.user, message,
                                    case_number=case["case_number"]), ephemeral=True)

    # -- case management ------------------------------------------------------
    @app_commands.command(name="case", description="View one moderation case by its number")
    @app_commands.describe(case_number="Case number (see /modlog)")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def case(self, interaction: discord.Interaction, case_number: int):
        case = self.bot.case_store.get_case(interaction.guild.id, case_number)
        if case is None:
            await interaction.response.send_message(
                embed=embeds.error("Case not found", f"No case #{case_number} in this server."),
                ephemeral=True)
            return
        lines = [
            f"**Action:** {case['action']}",
            f"**User:** <@{case['user_id']}> (`{case['user_id']}`)",
            f"**Moderator:** <@{case['moderator_id']}>" if case['moderator_id'] else "**Moderator:** —",
            f"**Reason:** {case['reason']}",
            f"**Recorded:** {case['created_at'][:19].replace('T', ' ')} UTC",
        ]
        if case['extra']:
            lines.append(f"**Details:** {case['extra']}")
        await interaction.response.send_message(
            embed=embeds.info(f"📋 Case #{case['case_number']}", "\n".join(lines)),
            ephemeral=True)

    @app_commands.command(name="reason", description="Edit the stored reason of a moderation case")
    @app_commands.describe(case_number="Case number (see /modlog)", new_reason="The corrected reason")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def reason(self, interaction: discord.Interaction, case_number: int,
                     new_reason: str):
        updated = self.bot.case_store.update_reason(
            interaction.guild.id, case_number, new_reason)
        if updated is None:
            await interaction.response.send_message(
                embed=embeds.error("Case not found", f"No case #{case_number} in this server."),
                ephemeral=True)
            return
        await interaction.response.send_message(
            embed=embeds.success("Reason updated",
                                 f"Case #{case_number} ({updated['action']}) now says:\n"
                                 f"**{new_reason}**"),
            ephemeral=True)

    # -- modlog ---------------------------------------------------------------
    @app_commands.command(name="modlog", description="Show recent moderation cases")
    @app_commands.describe(limit="How many recent cases to show (1-25)")
    @app_commands.checks.has_permissions(moderate_members=True)
    async def modlog(self, interaction: discord.Interaction, limit: int = 10):
        limit = max(1, min(25, limit))
        cases = self.bot.case_store.recent_cases(interaction.guild.id, limit)
        if not cases:
            await interaction.response.send_message(
                embed=embeds.info("Modlog", "No moderation cases recorded yet."), ephemeral=True)
            return
        lines = [f"**#{c['case_number']}** {c['action']} — <@{c['user_id']}> "
                 f"({c['reason'][:80]})" for c in cases]
        await interaction.response.send_message(
            embed=embeds.info(f"Recent cases ({len(cases)})", "\n".join(lines)),
            ephemeral=True)

    @commands.Cog.listener()
    async def on_app_command_error(self, interaction: discord.Interaction,
                                   error: app_commands.AppCommandError):
        if isinstance(error, app_commands.MissingPermissions):
            msg = "You don't have permission to use this command."
        elif isinstance(error, app_commands.BotMissingPermissions):
            msg = f"I'm missing permissions: {', '.join(error.missing_permissions)}."
        else:
            msg = f"Something went wrong: {error}"
        try:
            if interaction.response.is_done():
                await interaction.followup.send(embed=embeds.error("Error", msg), ephemeral=True)
            else:
                await interaction.response.send_message(embed=embeds.error("Error", msg), ephemeral=True)
        except discord.HTTPException:
            pass
