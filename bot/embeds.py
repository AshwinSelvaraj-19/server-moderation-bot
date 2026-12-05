"""Embed helpers — one consistent look for every bot reply."""
import discord

COLOR_SUCCESS = discord.Color.green()
COLOR_ERROR = discord.Color.red()
COLOR_WARN = discord.Color.orange()
COLOR_INFO = discord.Color.blurple()
COLOR_MOD = discord.Color.from_rgb(255, 170, 0)  # Heaven Moderation System amber


def _base(title: str, description: str, color) -> discord.Embed:
    embed = discord.Embed(title=title, description=description, color=color)
    embed.set_footer(text="Heaven Moderation System • Free open-source moderation bot")
    return embed


def success(title: str, description: str) -> discord.Embed:
    return _base(f"✅ {title}", description, COLOR_SUCCESS)


def error(title: str, description: str) -> discord.Embed:
    return _base(f"❌ {title}", description, COLOR_ERROR)


def info(title: str, description: str) -> discord.Embed:
    return _base(title, description, COLOR_INFO)


def mod_action(action: str, target, moderator, reason: str,
               case_number: int | None = None) -> discord.Embed:
    """Standard embed for a moderation action (also used for modlog)."""
    embed = discord.Embed(title=f"🛡️ {action}", color=COLOR_MOD)
    embed.add_field(name="User", value=f"{target} (`{getattr(target, 'id', '?')}`)", inline=True)
    embed.add_field(name="Moderator", value=f"{moderator}", inline=True)
    embed.add_field(name="Reason", value=reason or "No reason given", inline=False)
    if case_number is not None:
        embed.add_field(name="Case", value=f"#{case_number}", inline=True)
    embed.set_footer(text="Heaven Moderation System • Free open-source moderation bot")
    return embed


def user_info_embed(member) -> discord.Embed:
    embed = discord.Embed(title=f"👤 {member}", color=COLOR_INFO)
    if getattr(member, "display_avatar", None):
        embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="ID", value=str(member.id), inline=True)
    embed.add_field(name="Bot", value="Yes" if member.bot else "No", inline=True)
    created = getattr(member, "created_at", None)
    if created:
        embed.add_field(name="Account created", value=created.strftime("%Y-%m-%d %H:%M UTC"), inline=True)
    joined = getattr(member, "joined_at", None)
    if joined:
        embed.add_field(name="Joined server", value=joined.strftime("%Y-%m-%d %H:%M UTC"), inline=True)
    roles = [r.mention for r in getattr(member, "roles", []) if r.name != "@everyone"]
    embed.add_field(name=f"Roles ({len(roles)})",
                    value=", ".join(roles[:15]) or "None", inline=False)
    top = getattr(member, "top_role", None)
    if top:
        embed.add_field(name="Top role", value=str(top), inline=True)
    embed.set_footer(text="Heaven Moderation System • Free open-source moderation bot")
    return embed


def server_info_embed(guild) -> discord.Embed:
    embed = discord.Embed(title=f"🏰 {guild.name}", color=COLOR_INFO)
    if getattr(guild, "icon", None):
        embed.set_thumbnail(url=guild.icon.url)
    embed.add_field(name="ID", value=str(guild.id), inline=True)
    embed.add_field(name="Owner", value=str(guild.owner), inline=True)
    embed.add_field(name="Members", value=str(getattr(guild, "member_count", "?")), inline=True)
    embed.add_field(name="Channels", value=str(len(getattr(guild, "channels", []))), inline=True)
    embed.add_field(name="Roles", value=str(len(getattr(guild, "roles", []))), inline=True)
    embed.add_field(name="Boosts", value=str(getattr(guild, "premium_subscription_count", 0)), inline=True)
    created = getattr(guild, "created_at", None)
    if created:
        embed.add_field(name="Created", value=created.strftime("%Y-%m-%d %H:%M UTC"), inline=True)
    embed.set_footer(text="Heaven Moderation System • Free open-source moderation bot")
    return embed
