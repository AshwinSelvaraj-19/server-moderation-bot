"""Server backup + settings import — /backup, /importsettings.

``/backup`` exports roles, channels and guild settings as a JSON file.
It never includes tokens, member data, or messages (enforced by
``bot/backup.py``). ``/importsettings`` validates the file strictly
and applies ONLY guild-settings fields — never roles or channels.
"""
import io
import json

import discord
from discord import app_commands
from discord.ext import commands

from bot import embeds
from bot.backup import build_backup, validate_import
from bot.modlog import log_action


class BackupCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="backup",
                          description="Export roles, channels and settings as a JSON file")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def backup(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        store = getattr(self.bot, "guild_settings", None)
        settings = (store.get_settings(interaction.guild.id)
                    if store is not None else {})
        data = build_backup(interaction.guild, settings)
        blob = json.dumps(data, indent=2).encode("utf-8")
        file = discord.File(io.BytesIO(blob),
                            filename=f"{interaction.guild.name}-backup.json")
        await log_action(self.bot, interaction.guild, "Backup",
                         interaction.user.id, interaction.user, interaction.user,
                         f"Exported {len(data['roles'])} roles, "
                         f"{len(data['channels'])} channels, settings")
        await interaction.followup.send(
            content=(f"📦 Backup for **{interaction.guild.name}** — "
                     f"{len(data['roles'])} roles, {len(data['channels'])} "
                     "channels, guild settings. Keep it safe: it contains "
                     "your server layout (no tokens, no member data)."),
            file=file, ephemeral=True)

    @app_commands.command(name="importsettings",
                          description="Import guild settings from a backup JSON file (settings only)")
    @app_commands.describe(file="A Heaven Moderation System backup JSON file")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def importsettings(self, interaction: discord.Interaction,
                             file: discord.Attachment):
        await interaction.response.defer(ephemeral=True)
        if not file.filename.lower().endswith(".json"):
            await interaction.followup.send(
                embed=embeds.error("Not a JSON file",
                                   "Attach a `.json` backup file from `/backup`."),
                ephemeral=True)
            return
        try:
            raw = await file.read()
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            await interaction.followup.send(
                embed=embeds.error("Unreadable file",
                                   "That file is not valid JSON."),
                ephemeral=True)
            return
        ok, error, cleaned = validate_import(data)
        if not ok:
            await interaction.followup.send(
                embed=embeds.error("Import rejected", error), ephemeral=True)
            return
        store = getattr(self.bot, "guild_settings", None)
        if store is None:
            await interaction.followup.send(
                embed=embeds.error("Settings unavailable",
                                   "The guild-settings store is not configured."),
                ephemeral=True)
            return
        store.update_settings(interaction.guild.id, cleaned)
        await log_action(self.bot, interaction.guild, "Settings imported",
                         interaction.user.id, interaction.user, interaction.user,
                         f"Imported {len(cleaned)} settings field(s) from "
                         f"{file.filename}")
        applied = ", ".join(sorted(cleaned))
        await interaction.followup.send(
            embed=embeds.success(
                "Settings imported",
                f"Applied {len(cleaned)} field(s): {applied}\n\n"
                "Roles and channels in the file were ignored on purpose — "
                "import only ever changes settings."),
            ephemeral=True)
