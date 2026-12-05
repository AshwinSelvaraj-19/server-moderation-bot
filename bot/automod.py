"""AutoMod detectors — pure functions, no Discord dependency.

Every detector takes plain values and returns ``True`` when the content
violates the rule. The ``AutoMod`` cog (``bot/cogs/automod_cog.py``)
wires these to real messages and applies the configured action
(delete + warn / timeout). Config lives in ``config/automod.json``.
"""
import json
import re
from collections import deque
from pathlib import Path

INVITE_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(?:discord\.gg|discord\.com/invite|discordapp\.com/invite)/\S+",
    re.IGNORECASE,
)
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)

DEFAULT_CONFIG = {
    "enabled": True,
    "spam": {"enabled": True, "messages": 5, "window_seconds": 5, "action": "warn"},
    "invite_filter": {"enabled": True, "action": "delete"},
    "bad_words": {"enabled": True, "words": ["badword1", "badword2"], "action": "delete"},
    "caps": {"enabled": True, "min_length": 10, "ratio": 0.7, "action": "delete"},
    "mass_mention": {"enabled": True, "max_mentions": 5, "action": "warn"},
    "link_filter": {"enabled": False, "action": "delete"},
}


def load_config(path: str | Path | None = None) -> dict:
    """Load ``config/automod.json``; fall back to defaults when missing."""
    if path is None:
        path = Path(__file__).resolve().parent.parent / "config" / "automod.json"
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return json.loads(json.dumps(DEFAULT_CONFIG))
    merged = json.loads(json.dumps(DEFAULT_CONFIG))
    for key, value in data.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key].update(value)
        else:
            merged[key] = value
    return merged


def contains_invite(content: str) -> bool:
    """True when the message contains a Discord invite link."""
    return bool(INVITE_RE.search(content or ""))


def contains_link(content: str) -> bool:
    """True when the message contains any URL."""
    return bool(URL_RE.search(content or ""))


def contains_bad_word(content: str, words) -> str | None:
    """Return the first matched bad word (case-insensitive, word-boundary),
    or None when clean. Returns the matched word as written in the list."""
    text = content or ""
    for word in words or []:
        if not word:
            continue
        if re.search(r"\b" + re.escape(word) + r"\b", text, re.IGNORECASE):
            return word
    return None


def caps_ratio(content: str) -> float:
    """Fraction of letters that are uppercase (0.0 when no letters)."""
    letters = [c for c in (content or "") if c.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for c in letters if c.isupper()) / len(letters)


def is_caps_spam(content: str, min_length: int = 10, ratio: float = 0.7) -> bool:
    """True when a long-enough message is mostly caps."""
    text = content or ""
    if len(text) < min_length:
        return False
    return caps_ratio(text) >= ratio


def is_mass_mention(content: str, max_mentions: int = 5) -> bool:
    """True when the message mentions more users/roles than allowed.

    Counts raw ``<@...`` / ``<@&...`` pings plus ``@everyone``/``@here``.
    """
    text = content or ""
    pings = len(re.findall(r"<@!?\d+>|<@&\d+>", text))
    pings += text.count("@everyone") + text.count("@here")
    return pings > max_mentions


class SpamTracker:
    """Per-user message-burst tracker (sliding window, pure logic)."""

    def __init__(self, max_messages: int = 5, window_seconds: int = 5):
        self.max_messages = max_messages
        self.window_seconds = window_seconds
        self._history: dict[int, deque] = {}

    def record(self, user_id: int, timestamp: float) -> bool:
        """Record a message at ``timestamp`` (seconds). Returns True when
        the user has now exceeded the burst limit (i.e. is spamming)."""
        history = self._history.setdefault(user_id, deque())
        history.append(timestamp)
        cutoff = timestamp - self.window_seconds
        while history and history[0] <= cutoff:
            history.popleft()
        return len(history) > self.max_messages

    def reset_user(self, user_id: int):
        self._history.pop(user_id, None)


def check_message(content: str, config: dict, spam_tracker: SpamTracker | None = None,
                  user_id: int | None = None, timestamp: float | None = None) -> list:
    """Run every enabled detector over one message.

    Returns a list of violation dicts: ``{"rule": ..., "action": ...}``.
    Empty list means the message is clean.
    """
    violations = []
    if not config.get("enabled", True):
        return violations

    spam = config.get("spam", {})
    if (spam.get("enabled") and spam_tracker is not None
            and user_id is not None and timestamp is not None):
        if spam_tracker.record(user_id, timestamp):
            violations.append({"rule": "spam", "action": spam.get("action", "warn")})

    invite = config.get("invite_filter", {})
    if invite.get("enabled") and contains_invite(content):
        violations.append({"rule": "invite_link", "action": invite.get("action", "delete")})

    bad = config.get("bad_words", {})
    if bad.get("enabled"):
        hit = contains_bad_word(content, bad.get("words", []))
        if hit:
            violations.append({"rule": "bad_word", "action": bad.get("action", "delete"),
                               "detail": hit})

    caps = config.get("caps", {})
    if caps.get("enabled") and is_caps_spam(
            content, caps.get("min_length", 10), caps.get("ratio", 0.7)):
        violations.append({"rule": "caps", "action": caps.get("action", "delete")})

    mention = config.get("mass_mention", {})
    if mention.get("enabled") and is_mass_mention(content, mention.get("max_mentions", 5)):
        violations.append({"rule": "mass_mention", "action": mention.get("action", "warn")})

    link = config.get("link_filter", {})
    if link.get("enabled") and contains_link(content):
        violations.append({"rule": "link", "action": link.get("action", "delete")})

    return violations
