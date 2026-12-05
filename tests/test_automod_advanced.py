"""Tests for the advanced AutoMod detectors (bot/automod.py)."""
import json

from bot.automod import (DEFAULT_CONFIG, DuplicateTracker, check_message,
                         combining_count, contains_scam_domain,
                         contains_shortened_url, count_emoji, extract_domains,
                         is_emoji_spam, is_zalgo)


def _config():
    return json.loads(json.dumps(DEFAULT_CONFIG))


def test_extract_domains():
    assert extract_domains("see https://discord-nitro.com/gift and www.bit.ly/x") == [
        "discord-nitro.com", "bit.ly"]
    assert extract_domains("no links here") == []


def test_scam_domain_detection():
    domains = DEFAULT_CONFIG["scam_domains"]["domains"]
    assert contains_scam_domain("free nitro! https://discord-nitro.com/abc", domains) == "discord-nitro.com"
    # Subdomains of a listed scam domain also match.
    assert contains_scam_domain("https://gift.discord-gift.com/x", domains) == "discord-gift.com"
    assert contains_scam_domain("https://discord.com/invite/abc", domains) is None
    assert contains_scam_domain("hello world", domains) is None


def test_url_shortener_detection():
    shorteners = DEFAULT_CONFIG["url_shorteners"]["domains"]
    assert contains_shortened_url("link: https://bit.ly/abc123", shorteners) == "bit.ly"
    assert contains_shortened_url("https://tinyurl.com/xyz", shorteners) == "tinyurl.com"
    assert contains_shortened_url("https://example.com/page", shorteners) is None


def test_zalgo_detection():
    zalgo = "H" + "\u0301" * 15 + "e" + "\u0301" * 15 + "llo"
    assert combining_count(zalgo) == 30
    assert is_zalgo(zalgo) is True
    assert is_zalgo("Hello, how are you today?") is False
    assert is_zalgo("café résumé") is False  # a few accents are fine
    assert is_zalgo("a" + "\u0301" * 6) is True  # mostly combining marks


def test_emoji_spam_detection():
    custom = "".join(f"<:pepe{i}:123456{i}>" for i in range(11))
    assert count_emoji(custom)[0] == 11
    assert is_emoji_spam(custom) is True
    assert is_emoji_spam("😀😀😀😀😀") is True  # all emoji, no real text
    assert is_emoji_spam("Hello 😀 how are you doing today?") is False
    assert is_emoji_spam("<:pepe:123> <:pepe:124> hello") is False


def test_duplicate_tracker():
    tracker = DuplicateTracker(repeat=3, window_seconds=10)
    assert tracker.record(1, "hello everyone", 100.0) is False
    assert tracker.record(1, "hello everyone", 101.0) is False
    assert tracker.record(1, "hello everyone", 102.0) is True
    # Different content does not count.
    assert tracker.record(2, "different", 100.0) is False
    assert tracker.record(2, "different", 101.0) is False
    assert tracker.record(2, "other text", 102.0) is False
    # Outside the window the count restarts.
    assert tracker.record(1, "hello everyone", 200.0) is False


def test_check_message_flags_scam_and_shortener():
    cfg = _config()
    violations = check_message("get free nitro https://discord-nitro.com/gift", cfg)
    assert any(v["rule"] == "scam_domain" for v in violations)
    violations = check_message("check this https://bit.ly/abc", cfg)
    assert any(v["rule"] == "url_shortener" for v in violations)
    violations = check_message("check https://example.com/page", cfg)
    assert not any(v["rule"] in ("scam_domain", "url_shortener") for v in violations)


def test_check_message_flags_zalgo_and_emoji_spam():
    cfg = _config()
    zalgo = "H" + "\u0301" * 15 + "ello"
    assert any(v["rule"] == "zalgo" for v in check_message(zalgo, cfg))
    spam = "".join(f"<:e{i}:111{i}>" for i in range(11))
    assert any(v["rule"] == "emoji_spam" for v in check_message(spam, cfg))
    assert check_message("Just a normal message, nothing weird.", cfg) == []


def test_check_message_flags_duplicates():
    cfg = _config()
    tracker = DuplicateTracker()
    rules = []
    for ts in (100.0, 101.0, 102.0):
        rules = check_message("buy cheap coins now", cfg,
                              duplicate_tracker=tracker, user_id=5, timestamp=ts)
    assert any(v["rule"] == "duplicate" for v in rules)


def test_new_detectors_can_be_disabled():
    cfg = _config()
    cfg["scam_domains"]["enabled"] = False
    cfg["zalgo"]["enabled"] = False
    cfg["emoji_spam"]["enabled"] = False
    cfg["url_shorteners"]["enabled"] = False
    assert check_message("https://discord-nitro.com/gift", cfg) == []
    assert check_message("H" + "\u0301" * 15 + "ello", cfg) == []
