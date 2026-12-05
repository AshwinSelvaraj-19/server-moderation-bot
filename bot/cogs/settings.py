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
        decay = cfg.get("warn_decay_days", 90)
        decay_text = (f"{decay} days" if decay else "never (warns never decay)")
        ghost_warn = "✅ on" if cfg.get("ghost_ping_warn") else "❌ off"
        ghost_window = cfg.get("ghost_ping_window_seconds", 60)
        verification = cfg.get("verification", {})
        if verification.get("verified_role_id"):
            verify_text = (f"<#{verification.get('channel_id')}> → "
                           f"<@&{verification.get('verified_role_id')}>")
        else:
            verify_text = "not set up (run /verify-setup)"
        lines = [
            f"**Modlog channel:** {modlog}",
            f"**Warn limit (legacy fallback):** {warn_limit_text}",
            f"**Warn decay:** {decay_text}",
            f"**Ghost-ping warn:** {ghost_warn} (window {ghost_window}s)",
            f"**Verification:** {verify_text}",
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
