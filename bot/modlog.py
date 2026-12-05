"""Modlog delivery — write a case to SQLite AND to the modlog channel.

Call ``log_action(bot, guild, ...)`` after any moderation action.
When no modlog channel is configured the case is still stored in
SQLite, so ``/modlog`` and the terminal "View modlog" menu always work.
"""
from bot import embeds
from bot.cases import CaseStore


async def log_action(bot, guild, action: str, user_id: int, target,
                     moderator, reason: str, extra: str = "",
                     case_store: CaseStore | None = None) -> dict:
    """Store the case and (best-effort) post its embed to the modlog channel.

    Returns the stored case dict.
    """
    store = case_store or getattr(bot, "case_store", None) or CaseStore(":memory:")
    case = store.add_case(
        guild_id=guild.id, action=action, user_id=user_id,
        moderator_id=getattr(moderator, "id", None),
        reason=reason, extra=extra,
    )
    # Per-guild modlog channel (guild settings) wins over the env default.
    from bot.guild_settings import resolve_modlog_channel_id
    channel_id = resolve_modlog_channel_id(bot, guild.id)
    if channel_id:
        try:
            channel = guild.get_channel(channel_id) or await bot.fetch_channel(channel_id)
            embed = embeds.mod_action(action, target, moderator, reason,
                                      case_number=case["case_number"])
            if extra:
                embed.add_field(name="Details", value=extra[:1000], inline=False)
            await channel.send(embed=embed)
        except Exception as exc:  # noqa: BLE001 — modlog must never break moderation
            bot.logger.warning(f"Could not send to modlog channel: {exc}")
    return case
