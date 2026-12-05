"""Shared permission + role-hierarchy checks.

Single source of truth used by BOTH the terminal operations
(``operations/moderation.py``) and the slash-command cogs
(``bot/cogs/moderation.py``). Every moderation action must go through
these helpers so the rules can never drift apart.

The helpers are written against duck-typed ``guild`` / ``member``
objects (only ``.me``, ``.owner``, ``.guild_permissions`` and
``.top_role`` are touched), so they are unit-testable with mocks.
"""
import discord


def check_guild_permission(guild, permission: str):
    """Return (True, None) if the bot itself has ``permission`` in ``guild``.

    ``permission`` is a ``discord.Permissions`` attribute name, e.g.
    ``"ban_members"``. Returns (False, human-readable name) otherwise.
    """
    perms = guild.me.guild_permissions
    if not getattr(perms, permission, False):
        return False, permission.replace("_", " ").title()
    return True, None


def check_member_moderatable(guild, member, action: str):
    """Role-hierarchy + protected-target check for one member.

    Returns (True, "Can <action>") or (False, reason). Assumes the bot's
    own guild permission was already checked.
    """
    if member == guild.owner:
        return False, "Member is the server owner."
    if member == guild.me:
        return False, "Cannot moderate the bot itself."
    if member.top_role >= guild.me.top_role:
        return False, "Member role is higher than or equal to the bot's highest role."
    return True, f"Can {action}"


def check_invoker_can_moderate(interaction, member, action: str):
    """Check the *human moderator* (slash-command invoker) may act.

    Discord-side permission gates (``@app_commands.checks``) already
    enforce the moderator's guild permission; this adds the hierarchy
    rule: a moderator cannot act on someone with a role equal to or
    above their own top role, and never on the server owner.
    """
    invoker = interaction.user
    if member == interaction.guild.owner:
        return False, "Member is the server owner."
    if member == interaction.guild.me:
        return False, "Cannot moderate the bot itself."
    if member == invoker:
        return False, "You cannot moderate yourself."
    if member.top_role >= invoker.top_role and invoker != interaction.guild.owner:
        return False, "That member's role is higher than or equal to yours."
    return True, f"Can {action}"


def can_moderate(guild, member, permission: str, action: str):
    """Combined bot-permission + hierarchy check.

    Returns (True, None) or (False, human-readable reason).
    """
    ok, missing = check_guild_permission(guild, permission)
    if not ok:
        return False, f"Bot does not have permission to perform this operation.\nRequired permission: {missing}"
    ok, reason = check_member_moderatable(guild, member, action)
    if not ok:
        return False, f"Cannot moderate this member.\nReason: {reason}"
    return True, None


# Discord permission flag each moderation action needs from the bot.
ACTION_PERMISSIONS = {
    "ban": "ban_members",
    "kick": "kick_members",
    "timeout": "moderate_members",
    "untimeout": "moderate_members",
    "unban": "ban_members",
    "purge": "manage_messages",
    "slowmode": "manage_channels",
    "lockdown": "manage_channels",
    "nick": "manage_nicknames",
    "role": "manage_roles",
}
