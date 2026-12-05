"""Pure message filters for the advanced /purge subcommands.

``channel.purge(check=...)`` and the filtered-purge collector both use
these, so the matching rules are unit-testable without Discord.
"""
import re

URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
DISCORD_INVITE_RE = re.compile(r"discord(?:\.gg|\.com/invite)/\S+",
                               re.IGNORECASE)


def is_link_message(content: str) -> bool:
    """True if the message text contains a URL or a Discord invite link."""
    return bool(URL_RE.search(content or "") or
                DISCORD_INVITE_RE.search(content or ""))


def is_bot_message(author) -> bool:
    """True if the message author is a bot (duck-typed ``.bot``)."""
    return bool(getattr(author, "bot", False))


def is_from_user(author, user_id: int) -> bool:
    """True if the message author has the given Discord user id."""
    return getattr(author, "id", None) == user_id


def build_purge_check(kind: str, user_id: int | None = None):
    """Return a ``channel.purge(check=...)``-compatible predicate.

    ``kind`` is one of ``"all"``, ``"user"``, ``"links"``, ``"bots"``.
    ``user_id`` is required for ``"user"``.
    """
    if kind == "all":
        return lambda message: True
    if kind == "user":
        if user_id is None:
            raise ValueError("user_id is required for a user purge")
        return lambda message: is_from_user(message.author, user_id)
    if kind == "links":
        return lambda message: is_link_message(message.content)
    if kind == "bots":
        return lambda message: is_bot_message(message.author)
    raise ValueError(f"Unknown purge kind: {kind!r}")


def collect_purge_targets(messages, check, amount: int) -> list:
    """First ``amount`` messages from ``messages`` matching ``check``.

    Used by filtered purges: Discord's ``channel.purge(limit=N)`` only
    searches N messages, so the cog scans a wider window and deletes
    exactly the matching ones (up to ``amount``).
    """
    targets = []
    for message in messages:
        if len(targets) >= amount:
            break
        if check(message):
            targets.append(message)
    return targets
