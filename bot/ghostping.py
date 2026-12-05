"""Anti-ghost-ping detection (pure, no Discord needed).

A ghost ping is a message that pings users/roles and is deleted
shortly after being sent — the pinged people get the notification
but the message is gone. The logging cog records every message that
mentions someone, then checks on deletion whether it was a ghost ping.

Times are plain epoch seconds so the tracker is unit-testable.
"""

DEFAULT_WINDOW_SECONDS = 60


def extract_mentions(message) -> dict:
    """Mention ids in a message (duck-typed discord.Message).

    Returns ``{"users": [...], "roles": [...], "everyone": bool}``.
    """
    users = [getattr(u, "id", None) for u in
             getattr(message, "mentions", []) or []]
    roles = [getattr(r, "id", None) for r in
             getattr(message, "role_mentions", []) or []]
    return {
        "users": [u for u in users if u is not None],
        "roles": [r for r in roles if r is not None],
        "everyone": bool(getattr(message, "mention_everyone", False)),
    }


def has_mentions(mentions: dict) -> bool:
    """True if the message pinged anyone/anything."""
    return bool(mentions.get("users") or mentions.get("roles") or
                mentions.get("everyone"))


def detect_ghost_ping(sent_at: float, deleted_at: float,
                      mentions: dict, window_seconds: int = DEFAULT_WINDOW_SECONDS,
                      author_is_bot: bool = False) -> dict | None:
    """Decide whether a deleted message was a ghost ping.

    Returns a dict with the details, or None when it was not a ghost
    ping (no mentions, bot author, or deleted after the window closed).
    """
    if author_is_bot:
        return None
    if not has_mentions(mentions):
        return None
    if deleted_at - sent_at > window_seconds:
        return None
    if deleted_at < sent_at:
        return None
    return {
        "users": mentions.get("users", []),
        "roles": mentions.get("roles", []),
        "everyone": mentions.get("everyone", False),
        "age_seconds": round(deleted_at - sent_at, 1),
    }


class GhostPingTracker:
    """Remembers recent messages that mentioned someone.

    ``record()`` on every message with mentions, ``check_delete()``
    when a message is deleted. Entries older than the window are
    pruned lazily on every call so memory stays bounded.
    """

    def __init__(self, window_seconds: int = DEFAULT_WINDOW_SECONDS):
        self.window_seconds = window_seconds
        self._messages: dict[int, dict] = {}

    def record(self, message_id: int, author_id: int, author_is_bot: bool,
               mentions: dict, content: str, sent_at: float,
               channel_id: int | None = None) -> None:
        if not has_mentions(mentions):
            return
        self._messages[message_id] = {
            "author_id": author_id,
            "author_is_bot": author_is_bot,
            "mentions": mentions,
            "content": content or "",
            "sent_at": sent_at,
            "channel_id": channel_id,
        }
        self._prune(sent_at)

    def check_delete(self, message_id: int, deleted_at: float,
                     window_seconds: int | None = None) -> dict | None:
        """Ghost-ping details for a deleted message, or None.

        The entry is consumed either way — a message can only be
        deleted (and reported) once.
        """
        entry = self._messages.pop(message_id, None)
        if entry is None:
            return None
        window = (self.window_seconds if window_seconds is None
                  else window_seconds)
        result = detect_ghost_ping(entry["sent_at"], deleted_at,
                                   entry["mentions"], window,
                                   entry["author_is_bot"])
        if result is None:
            return None
        result["author_id"] = entry["author_id"]
        result["content"] = entry["content"]
        result["channel_id"] = entry["channel_id"]
        return result

    def _prune(self, now: float) -> None:
        cutoff = now - self.window_seconds - 60
        stale = [mid for mid, e in self._messages.items()
                 if e["sent_at"] < cutoff]
        for mid in stale:
            del self._messages[mid]
