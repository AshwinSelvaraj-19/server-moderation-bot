"""AutoMod + raid-protection cog.

Wires the pure detectors in ``bot/automod.py`` and ``bot/raid.py`` to
real Discord events. Actions come from ``config/automod.json``:
``delete`` removes the message, ``warn`` also records a warn
(auto-timeout at the warn limit).
"""
import time
from datetime import timedelta

import discord
from discord import app_commands
from discord.ext import commands

from bot import automod, embeds
from bot.modlog import log_action
from bot.raid import RaidTracker, is_new_account, is_raid_suspect


class AutoModCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.config = automod.load_config(bot.settings.automod_config_path)
        spam_cfg = self.config.get("spam", {})
        self.spam = automod.SpamTracker(spam_cfg.get("messages", 5),
                                        spam_cfg.get("window_seconds", 5))
        raid_cfg = self.config.get("raid", {})
        self.raid = RaidTracker(raid_cfg.get("join_threshold", 5),
                                raid_cfg.get("window_seconds", 30))
        self._raid_alerted = False

    # -- message scanning -----------------------------------------------------
    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or message.guild is None:
            return
        if not self.config.get("enabled", True):
            return
        violations = automod.check_message(
            message.content, self.config, spam_tracker=self.spam,
            user_id=message.author.id, timestamp=time.time())
        if not violations:
            return
        await self._handle_violations(message, violations)

    async def _handle_violations(self, message, violations):
        rules = [v["rule"] for v in violations]
        actions = {v["action"] for v in violations}
        detail = ", ".join(rules)
        try:
            if "delete" in actions or "warn" in actions:
                await message.delete()
        except discord.HTTPException:
            pass
        if "warn" in actions:
            warn = self.bot.warn_store.add_warn(
                message.guild.id, message.author.id, self.bot.user.id,
                f"AutoMod: {detail}")
            total = self.bot.warn_store.count_warnings(message.guild.id,
                                                       message.author.id)
            if total >= self.bot.settings.warn_limit:
                try:
                    await message.author.timeout(
                        timedelta(minutes=60),
                        reason="AutoMod: reached warn limit")
                    detail += f" — auto-timeout (warn {total}/{self.bot.settings.warn_limit})"
                except discord.Forbidden:
                    pass
        await log_action(self.bot, message.guild, "AutoMod", message.author.id,
                         message.author, self.bot.user,
                         f"Triggered: {detail}")

    # -- raid protection ------------------------------------------------------
    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        raid_cfg = self.config.get("raid", {})
        if not raid_cfg.get("enabled", True):
            return
        burst = self.raid.record_join(time.time())
        new_acct = is_new_account(member.created_at,
                                  raid_cfg.get("min_account_age_days", 7))
        if is_raid_suspect(burst, new_acct) and not self._raid_alerted:
            self._raid_alerted = True
            await log_action(
                self.bot, member.guild, "Raid alert", member.id, member,
                self.bot.user,
                f"Join burst ({self.raid.recent_join_count} joins in "
                f"{raid_cfg.get('window_seconds', 30)}s) with new accounts. "
                f"Latest: {member} (account age < "
                f"{raid_cfg.get('min_account_age_days', 7)} days).")
            if raid_cfg.get("auto_lockdown"):
                await self._lock_all_text_channels(member.guild)
        elif not burst:
            self._raid_alerted = False

    async def _lock_all_text_channels(self, guild):
        from operations.server_management import ServerManagementOperations
        ops = ServerManagementOperations(self.bot, guild)
        for channel in guild.text_channels:
            await ops.set_lockdown(channel, locked=True)

    # -- status command -------------------------------------------------------
    @app_commands.command(name="automod", description="Show the current AutoMod + raid protection status")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def automod_status(self, interaction: discord.Interaction):
        cfg = self.config
        lines = [
            f"**Enabled:** {'✅' if cfg.get('enabled') else '❌'}",
            f"**Spam:** {cfg['spam']['messages']} msgs / {cfg['spam']['window_seconds']}s → {cfg['spam']['action']}",
            f"**Invite filter:** {'✅' if cfg['invite_filter']['enabled'] else '❌'} → {cfg['invite_filter']['action']}",
            f"**Bad words:** {'✅' if cfg['bad_words']['enabled'] else '❌'} ({len(cfg['bad_words']['words'])} words) → {cfg['bad_words']['action']}",
            f"**Caps:** {'✅' if cfg['caps']['enabled'] else '❌'} (≥{cfg['caps']['min_length']} chars, {int(cfg['caps']['ratio']*100)}% caps)",
            f"**Mass mention:** {'✅' if cfg['mass_mention']['enabled'] else '❌'} (>{cfg['mass_mention']['max_mentions']}) → {cfg['mass_mention']['action']}",
            f"**Link filter:** {'✅' if cfg['link_filter']['enabled'] else '❌'} → {cfg['link_filter']['action']}",
            f"**Raid protection:** {'✅' if cfg['raid']['enabled'] else '❌'} "
            f"({cfg['raid']['join_threshold']} joins / {cfg['raid']['window_seconds']}s, "
            f"min account age {cfg['raid']['min_account_age_days']}d, "
            f"auto-lockdown {'on' if cfg['raid']['auto_lockdown'] else 'off'})",
            f"**Warn limit:** {self.bot.settings.warn_limit} warns → 60-min auto-timeout",
        ]
        await interaction.response.send_message(
            embed=embeds.info("🛡️ AutoMod status",
                              "\n".join(lines) + "\n\nEdit `config/automod.json` to change rules, then restart the bot."),
            ephemeral=True)
