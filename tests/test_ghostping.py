"""Tests for anti-ghost-ping detection (bot/ghostping.py)."""
from types import SimpleNamespace

from bot.ghostping import (GhostPingTracker, detect_ghost_ping,
                           extract_mentions, has_mentions)


def _mentions(users=None, roles=None, everyone=False):
    return {"users": users or [], "roles": roles or [],
            "everyone": everyone}


def test_extract_mentions():
    msg = SimpleNamespace(
        mentions=[SimpleNamespace(id=1), SimpleNamespace(id=2)],
        role_mentions=[SimpleNamespace(id=9)],
        mention_everyone=True)
    assert extract_mentions(msg) == {"users": [1, 2], "roles": [9],
                                     "everyone": True}
    assert extract_mentions(SimpleNamespace(mentions=[], role_mentions=[],
                                            mention_everyone=False)) == {
        "users": [], "roles": [], "everyone": False}


def test_has_mentions():
    assert has_mentions(_mentions(users=[1])) is True
    assert has_mentions(_mentions(roles=[2])) is True
    assert has_mentions(_mentions(everyone=True)) is True
    assert has_mentions(_mentions()) is False


def test_detect_ghost_ping():
    m = _mentions(users=[2])
    result = detect_ghost_ping(1000.0, 1010.0, m, window_seconds=60)
    assert result is not None
    assert result["users"] == [2]
    assert result["age_seconds"] == 10.0
    # Deleted after the window closed: not a ghost ping.
    assert detect_ghost_ping(1000.0, 1061.0, m, window_seconds=60) is None
    # No mentions: not a ghost ping.
    assert detect_ghost_ping(1000.0, 1010.0, _mentions(),
                             window_seconds=60) is None
    # Bot author: not a ghost ping.
    assert detect_ghost_ping(1000.0, 1010.0, m, window_seconds=60,
                             author_is_bot=True) is None
    # Exactly at the window edge still counts.
    assert detect_ghost_ping(1000.0, 1060.0, m, window_seconds=60) is not None


def test_tracker_records_and_reports_once():
    tracker = GhostPingTracker(window_seconds=60)
    tracker.record(11, author_id=5, author_is_bot=False,
                   mentions=_mentions(users=[2]), content="hey <@2>",
                   sent_at=1000.0, channel_id=77)
    tracker.record(12, author_id=5, author_is_bot=False,
                   mentions=_mentions(), content="no ping",
                   sent_at=1000.0)
    assert tracker.check_delete(11, 1010.0)["author_id"] == 5
    # A message can only be reported once.
    assert tracker.check_delete(11, 1011.0) is None
    # Messages without mentions are never reported.
    assert tracker.check_delete(12, 1010.0) is None
    # Unknown message ids are not ghost pings.
    assert tracker.check_delete(999, 1010.0) is None


def test_tracker_respects_custom_window():
    tracker = GhostPingTracker(window_seconds=60)
    tracker.record(11, author_id=5, author_is_bot=False,
                   mentions=_mentions(users=[2]), content="hey",
                   sent_at=1000.0)
    assert tracker.check_delete(11, 2000.0, window_seconds=30) is None
