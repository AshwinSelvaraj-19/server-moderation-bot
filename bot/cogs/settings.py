"""Per-guild settings command: /settings shows the current setup."""
import discord
from discord import app_commands
from discord.ext import commands

from bot import embeds
from bot.warns import DEFAULT_LADDER, describe_step


class SettingsCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="settings", description="Show this server's Heaven Moderation System settings")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def settings(self, interaction: discord.Interaction):
        guild = interaction.guild
        store = getattr(self.bot, "guild_settings", None)
        cfg = store.get_settings(guild.id) if store is not None else {}
        ladder = (store.get_escalation_ladder(guild.id) if store is not None
                  else DEFAULT_LADDER)
        ladder_lines = "\n".join(
            f"  {step['strikes']} strike(s) → {describe_step(step)}" for step in ladder)
        modlog_id = cfg.get("modlog_channel_id")
        modlog = f"<#{modlog_id}>" if modlog_id else "not set (SQLite only)"
        warn_limit = cfg.get("warn_limit")
        warn_limit_text = (str(warn_limit) if warn_limit is not None
                           else f"{self.bot.settings.warn_limit} (from .env)")
        antinuke = cfg.get("antinuke", {})
        thresholds = antinuke.get("thresholds", {})
        threshold_text = ", ".join(
            f"{event}: {n}" for event, n in thresholds.items()) or "defaults"
        log = cfg.get("log", {})
        log_text = ", ".join(
            f"{event} {'✅' if on else '❌'}" for event, on in log.items())
        quarantine_id = cfg.get("quarantine_role_id")
        quarantine = f"<@&{quarantine_id}>" if quarantine_id else "not created yet"
        lines = [
            f"**Modlog channel:** {modlog}",
            f"**Warn limit (legacy fallback):** {warn_limit_text}",
            f"**Escalation ladder:**\n{ladder_lines}",
            f"**Anti-nuke:** {'✅ enabled' if antinuke.get('enabled') else '❌ disabled'} "
            f"({threshold_text} in {antinuke.get('window_seconds', 30)}s)",
            f"**Logging:** {log_text}",
            f"**Quarantine role:** {quarantine}",
            "",
            "Per-guild settings are stored in SQLite and override "
            "`config/automod.json` / `.env` defaults.",
        ]
        await interaction.response.send_message(
            embed=embeds.info(f"⚙️ Settings for {guild.name}", "\n".join(lines)),
            ephemeral=True)
