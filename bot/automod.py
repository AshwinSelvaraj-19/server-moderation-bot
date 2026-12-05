"""AutoMod detectors — pure functions, no Discord dependency.

Every detector takes plain values and returns ``True`` when the content
violates the rule. The ``AutoMod`` cog (``bot/cogs/automod_cog.py``)
wires these to real messages and applies the configured action
(delete + warn / timeout). Config lives in ``config/automod.json``.
"""
import json
import re
import unicodedata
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
    # Well-known phishing / scam domains seen in "free Nitro / gift" scams.
    # Add any domain your server keeps seeing; matching is by domain suffix.
    "scam_domains": {"enabled": True, "action": "delete", "domains": [
        "discord-nitro.com", "discord-gift.com", "discordapp-gift.com",
        "free-nitro.gg", "steamcommunity.xyz", "discordnitro-free.com",
    ]},
    "url_shorteners": {"enabled": True, "action": "delete", "domains": [
        "bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "ow.ly",
        "buff.ly", "cutt.ly", "rebrand.ly", "shorte.st", "adf.ly",
    ]},
    "zalgo": {"enabled": True, "max_combining": 10, "action": "delete"},
    "emoji_spam": {"enabled": True, "max_custom": 10, "max_ratio": 0.5,
                   "action": "delete"},
    "duplicate": {"enabled": True, "repeat": 3, "window_seconds": 10,
                  "action": "warn"},
}

# Unicode ranges that cover the common emoji blocks.
_EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F"
    "\u2190-\u21FF\u2300-\u23FF]",
)
_CUSTOM_EMOJI_RE = re.compile(r"<a?:\w+:\d+>")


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


def extract_domains(content: str) -> list:
    """Lowercased domains found in URLs in ``content`` (``www.`` stripped)."""
    domains = []
    for match in re.findall(r"https?://([^\s/]+)|www\.([^\s/]+)", content or "",
                            re.IGNORECASE):
        host = (match[0] or match[1]).lower().split(":")[0]
        if host.startswith("www."):
            host = host[4:]
        if host:
            domains.append(host)
    return domains


def _domain_matches(host: str, listed: str) -> bool:
    """True when ``host`` is ``listed`` or a subdomain of it."""
    listed = listed.lower().lstrip(".")
    return host == listed or host.endswith("." + listed)


def contains_scam_domain(content: str, domains) -> str | None:
    """Return the matched scam domain (as listed) or None when clean."""
    for host in extract_domains(content):
        for listed in domains or []:
            if _domain_matches(host, listed):
                return listed
    return None


def contains_shortened_url(content: str, shorteners) -> str | None:
    """Return the matched URL-shortener domain or None when clean."""
    for host in extract_domains(content):
        for listed in shorteners or []:
            if _domain_matches(host, listed):
                return listed
    return None


def combining_count(content: str) -> int:
    """Number of combining / diacritic marks in the text (Zalgo fuel)."""
    count = 0
    for ch in content or "":
        if unicodedata.category(ch) in ("Mn", "Me", "Mc"):
            count += 1
        elif "\u0300" <= ch <= "\u036f":
            count += 1
    return count


def is_zalgo(content: str, max_combining: int = 10) -> bool:
    """True when the text is drowned in combining marks (Zalgo text)."""
    text = content or ""
    marks = combining_count(text)
    if marks > max_combining:
        return True
    # A short message that is mostly combining marks is also Zalgo.
    if len(text) > 0 and marks >= 5 and marks / len(text) > 0.3:
        return True
    return False


def count_emoji(content: str) -> tuple:
    """(custom_emoji_count, unicode_emoji_count) in the text."""
    text = content or ""
    custom = len(_CUSTOM_EMOJI_RE.findall(text))
    stripped = _CUSTOM_EMOJI_RE.sub("", text)
    unicode_emoji = len(_EMOJI_RE.findall(stripped))
    return custom, unicode_emoji


def is_emoji_spam(content: str, max_custom: int = 10,
                  max_ratio: float = 0.5) -> bool:
    """True on > ``max_custom`` custom emoji, or when emoji make up more
    than ``max_ratio`` of the message's non-space characters (min 3 emoji).
    """
    text = content or ""
    custom, unicode_emoji = count_emoji(text)
    if custom > max_custom:
        return True
    total = custom + unicode_emoji
    visible = len(re.sub(r"\s", "", _CUSTOM_EMOJI_RE.sub("", text)))
    if total >= 3 and visible > 0 and total / visible > max_ratio:
        return True
    return False


class DuplicateTracker:
    """Per-user identical-message tracker (sliding window, pure logic)."""

    def __init__(self, repeat: int = 3, window_seconds: int = 10):
        self.repeat = repeat
        self.window_seconds = window_seconds
        self._history: dict[int, deque] = {}

    @staticmethod
    def _normalize(content: str) -> str:
        return (content or "").strip().lower()

    def record(self, user_id: int, content: str, timestamp: float) -> bool:
        """Record a message. Returns True when the user has now sent the
        same message ``repeat`` times inside the window (duplicate spam).
        """
        history = self._history.setdefault(user_id, deque())
        history.append((timestamp, self._normalize(content)))
        cutoff = timestamp - self.window_seconds
        while history and history[0][0] <= cutoff:
            history.popleft()
        normalized = self._normalize(content)
        return sum(1 for _, text in history if text == normalized) >= self.repeat

    def reset_user(self, user_id: int):
        self._history.pop(user_id, None)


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
                  user_id: int | None = None, timestamp: float | None = None,
                  duplicate_tracker: DuplicateTracker | None = None) -> list:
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

    scam = config.get("scam_domains", {})
    if scam.get("enabled"):
        hit = contains_scam_domain(content, scam.get("domains", []))
        if hit:
            violations.append({"rule": "scam_domain", "action": scam.get("action", "delete"),
                               "detail": hit})

    short = config.get("url_shorteners", {})
    if short.get("enabled"):
        hit = contains_shortened_url(content, short.get("domains", []))
        if hit:
            violations.append({"rule": "url_shortener", "action": short.get("action", "delete"),
                               "detail": hit})

    zalgo = config.get("zalgo", {})
    if zalgo.get("enabled") and is_zalgo(content, zalgo.get("max_combining", 10)):
        violations.append({"rule": "zalgo", "action": zalgo.get("action", "delete")})

    emoji = config.get("emoji_spam", {})
    if emoji.get("enabled") and is_emoji_spam(
            content, emoji.get("max_custom", 10), emoji.get("max_ratio", 0.5)):
        violations.append({"rule": "emoji_spam", "action": emoji.get("action", "delete")})

    dup = config.get("duplicate", {})
    if (dup.get("enabled") and duplicate_tracker is not None
            and user_id is not None and timestamp is not None):
        if duplicate_tracker.record(user_id, content, timestamp):
            violations.append({"rule": "duplicate", "action": dup.get("action", "warn")})

    return violations
