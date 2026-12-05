"""Button-based member verification (no captcha, no external solver).

``/verify-setup`` posts a message with a "Verify" button in a channel
and records which role it grants. Clicking the button gives the
member the verified role (and removes the unverified role, when one
is configured). The view is persistent (``timeout=None`` + a stable
``custom_id``) and re-registered in ``setup_hook``, so it survives
restarts.

Hiding normal channels from unverified members is a server setup
step, not something the bot can do by itself: deny ``@everyone`` the
"View Channel" permission on normal channels and allow it for the
verified role. The README documents this.
"""
import discord
from discord import app_commands
from discord.ext import commands

from bot import embeds

VERIFY_BUTTON_ID = "hms_verify_button"


def build_verify_embed(guild_name: str) -> discord.Embed:
    """The embed posted with the Verify button."""
    embed = discord.Embed(
        title="✅ Verify yourself",
        description=(f"Welcome to **{guild_name}**!\n\n"
                     "Click the **Verify** button below to confirm you are "
                     "a real member and unlock the server."),
        color=discord.Color.green())
    embed.set_footer(text="Heaven Moderation System • Verification")
    return embed


def validate_verification_config(channel_id, verified_role_id) -> str | None:
    """Error message when a verify setup is incomplete, else None."""
    if not channel_id:
        return "No verification channel is configured — run /verify-setup first."
    if not verified_role_id:
        return "No verified role is configured — run /verify-setup first."
    return None


class VerifyView(discord.ui.View):
    """Persistent Verify button view (one instance, registered on startup)."""

    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="✅ Verify", style=discord.ButtonStyle.green,
                       custom_id=VERIFY_BUTTON_ID)
    async def verify_button(self, interaction: discord.Interaction,
                            button: discord.ui.Button):
        store = getattr(self.bot, "guild_settings", None)
        cfg = (store.verification_config(interaction.guild.id)
               if store is not None else {})
        error = validate_verification_config(cfg.get("channel_id"),
                                             cfg.get("verified_role_id"))
        if error:
            await interaction.response.send_message(
                embed=embeds.error("Verification not set up", error),
                ephemeral=True)
            return
        member = interaction.user
        verified_role = interaction.guild.get_role(cfg["verified_role_id"])
        if verified_role is None:
            await interaction.response.send_message(
                embed=embeds.error(
                    "Verification failed",
                    "The configured verified role no longer exists. "
                    "Ask a moderator to run /verify-setup again."),
                ephemeral=True)
            return
        if verified_role in getattr(member, "roles", []):
            await interaction.response.send_message(
                embed=embeds.info("Already verified",
                                  "You already have the verified role."),
                ephemeral=True)
            return
        try:
            await member.add_roles(verified_role,
                                   reason="Member verified via Verify button")
            unverified_id = cfg.get("unverified_role_id")
            if unverified_id:
                unverified_role = interaction.guild.get_role(unverified_id)
                if unverified_role is not None and unverified_role in member.roles:
                    await member.remove_roles(
                        unverified_role, reason="Member verified")
        except discord.Forbidden:
            await interaction.response.send_message(
                embed=embeds.error(
                    "Verification failed",
                    "I don't have permission to give you the verified role. "
                    "Ask a moderator to move my role above the verified role."),
                ephemeral=True)
            return
        try:
            from bot.modlog import log_action
            await log_action(self.bot, interaction.guild, "Verified",
                             member.id, member, member,
                             "Verified via the Verify button")
        except Exception:  # noqa: BLE001 — logging must never break verification
            pass
        await interaction.response.send_message(
            embed=embeds.success(
                "You're verified! 🎉",
                f"Welcome to **{interaction.guild.name}**, {member.mention} — "
                "the server is now open to you."),
            ephemeral=True)


class VerificationCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="verify-setup",
                          description="Post a Verify button and set which role it grants")
    @app_commands.describe(channel="Channel to post the verification message in",
                           role="Role members get when they click Verify",
                           unverified_role="Role to remove on verify (optional)")
    @app_commands.checks.has_permissions(manage_guild=True)
    async def verify_setup(self, interaction: discord.Interaction,
                           channel: discord.TextChannel | None = None,
                           role: discord.Role | None = None,
                           unverified_role: discord.Role | None = None):
        channel = channel or interaction.channel
        if role is None:
            await interaction.response.send_message(
                embed=embeds.error(
                    "Missing role",
                    "Tell me which role to grant: `/verify-setup role:@Verified`"),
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
        store = getattr(self.bot, "guild_settings", None)
        view = VerifyView(self.bot)
        try:
            message = await channel.send(embed=build_verify_embed(
                interaction.guild.name), view=view)
        except discord.Forbidden:
            await interaction.response.send_message(
                embed=embeds.error(
                    "Cannot post there",
                    "I don't have permission to send messages in that channel."),
                ephemeral=True)
            return
        if store is not None:
            store.update_settings(interaction.guild.id, {"verification": {
                "channel_id": channel.id,
                "verified_role_id": role.id,
                "unverified_role_id": (unverified_role.id
                                       if unverified_role else None),
                "message_id": message.id,
            }})
        await interaction.response.send_message(
            embed=embeds.success(
                "Verification is live",
                f"Posted the Verify button in {channel.mention} — members "
                f"who click it get {role.mention}"
                + (f" and lose {unverified_role.mention}." if unverified_role
                   else ".")
                + "\n\nTip: deny `@everyone` the **View Channel** permission "
                  "on your normal channels and allow it for the verified "
                  "role, so unverified members only see the verification "
                  "channel."),
            ephemeral=True)
