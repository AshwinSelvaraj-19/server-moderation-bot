"""Tests for AutoMod detectors (bot/automod.py) and raid detection (bot/raid.py).

Every detector gets a clean example and a violating example.
No Discord needed.
"""
from datetime import datetime, timedelta, timezone

from bot import automod
from bot.raid import RaidTracker, account_age_seconds, is_new_account, is_raid_suspect


# -- invite filter ----------------------------------------------------------
def test_invite_link_detected():
    assert automod.contains_invite("join us https://discord.gg/abc123") is True
    assert automod.contains_invite("https://discord.com/invite/xyz") is True
    assert automod.contains_invite("discord.gg/coolserver") is True


def test_invite_link_clean():
    assert automod.contains_invite("hello everyone, how are you?") is False
    assert automod.contains_invite("check https://example.com/page") is False
    assert automod.contains_invite("") is False


# -- bad words ---------------------------------------------------------------
def test_bad_word_detected():
    assert automod.contains_bad_word("you are a badword1", ["badword1"]) == "badword1"
    assert automod.contains_bad_word("BADWORD2 here", ["badword2"]) == "badword2"


def test_bad_word_clean():
    assert automod.contains_bad_word("have a nice day", ["badword1"]) is None
    # Substring inside another word must NOT match (word boundaries).
    assert automod.contains_bad_word("badword123 is fine", ["badword1"]) is None
    assert automod.contains_bad_word("", ["badword1"]) is None


# -- caps --------------------------------------------------------------------
def test_caps_spam_detected():
    assert automod.is_caps_spam("HELLO EVERYONE LISTEN NOW") is True
    assert automod.is_caps_spam("THIS IS VERY LOUD TEXT HERE") is True


def test_caps_spam_clean():
    assert automod.is_caps_spam("Hello everyone, how are you?") is False
    assert automod.is_caps_spam("SHORT") is False  # below min_length
    assert automod.is_caps_spam("NASA launched a rocket today") is False


# -- mass mentions -----------------------------------------------------------
def test_mass_mention_detected():
    msg = "<@111> <@222> <@333> <@444> <@555> <@666> hello"
    assert automod.is_mass_mention(msg, max_mentions=5) is True
    assert automod.is_mass_mention("@everyone @here @everyone @here @everyone @here",
                                   max_mentions=5) is True


def test_mass_mention_clean():
    assert automod.is_mass_mention("hey <@111> and <@222>", max_mentions=5) is False
    assert automod.is_mass_mention("no mentions here", max_mentions=5) is False


# -- link filter -------------------------------------------------------------
def test_link_detected():
    assert automod.contains_link("see https://example.com") is True
    assert automod.contains_link("visit www.example.com now") is True


def test_link_clean():
    assert automod.contains_link("no links in this message") is False


# -- spam tracker ------------------------------------------------------------
def test_spam_burst_detected():
    tracker = automod.SpamTracker(max_messages=5, window_seconds=5)
    results = [tracker.record(42, t) for t in (0, 1, 2, 3, 4, 4.5)]
    assert results[-1] is True  # 6th message inside 5s window = spam


def test_spam_clean_slow_messages():
    tracker = automod.SpamTracker(max_messages=5, window_seconds=5)
    # Messages spread 10s apart never burst.
    results = [tracker.record(42, float(t * 10)) for t in range(6)]
    assert all(r is False for r in results)


# -- check_message integration ----------------------------------------------
def test_check_message_clean():
    cfg = automod.load_config()
    violations = automod.check_message("Hello everyone, good morning!", cfg)
    assert violations == []


def test_check_message_flags_invite_and_caps():
    cfg = automod.load_config()
    violations = automod.check_message("JOIN MY SERVER discord.gg/abc AND HELLO EVERYONE NOW", cfg)
    rules = {v["rule"] for v in violations}
    assert "invite_link" in rules
    assert "caps" in rules


def test_check_message_disabled_config_is_clean():
    cfg = automod.load_config()
    cfg["enabled"] = False
    violations = automod.check_message("discord.gg/abc SPAM SPAM SPAM SPAM", cfg)
    assert violations == []


# -- raid protection ---------------------------------------------------------
def test_join_burst_detected():
    tracker = RaidTracker(join_threshold=5, window_seconds=30)
    results = [tracker.record_join(float(t)) for t in range(5)]
    assert results[-1] is True


def test_join_burst_clean():
    tracker = RaidTracker(join_threshold=5, window_seconds=30)
    results = [tracker.record_join(float(t * 60)) for t in range(5)]
    assert all(r is False for r in results)


def test_new_account_detection():
    now = datetime.now(timezone.utc)
    newborn = now - timedelta(hours=2)
    old = now - timedelta(days=365)
    assert is_new_account(newborn, min_age_days=7, now=now) is True
    assert is_new_account(old, min_age_days=7, now=now) is False
    assert account_age_seconds(newborn, now) < 86400


def test_raid_suspect_needs_burst_and_new_account():
    assert is_raid_suspect(True, True) is True
    assert is_raid_suspect(True, False) is False
    assert is_raid_suspect(False, True) is False
