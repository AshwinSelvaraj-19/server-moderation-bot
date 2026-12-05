"""Tests for the anti-nuke detector (bot/antinuke.py). Pure logic."""
import pytest

from bot.antinuke import AntiNukeTracker, DEFAULT_THRESHOLDS


def test_clean_stream_never_trips():
    tracker = AntiNukeTracker()
    assert tracker.record(1, "channel_delete", 100.0) == []
    assert tracker.record(1, "channel_delete", 101.0) == []
    assert tracker.record(2, "ban", 100.0) == []


def test_three_channel_deletes_trip():
    tracker = AntiNukeTracker()
    assert tracker.record(7, "channel_delete", 100.0) == []
    assert tracker.record(7, "channel_delete", 101.0) == []
    assert tracker.record(7, "channel_delete", 102.0) == ["channel_delete"]


def test_trip_fires_once_per_burst():
    tracker = AntiNukeTracker()
    tracker.record(7, "ban", 100.0)
    tracker.record(7, "ban", 101.0)
    assert tracker.record(7, "ban", 102.0) == ["ban"]
    # 4th ban in the same burst does not re-trip.
    assert tracker.record(7, "ban", 103.0) == []


def test_window_expiry_resets_the_count():
    tracker = AntiNukeTracker(window_seconds=30)
    tracker.record(7, "channel_delete", 100.0)
    tracker.record(7, "channel_delete", 101.0)
    # 31s later the first two are outside the window.
    assert tracker.record(7, "channel_delete", 132.0) == []
    assert tracker.count(7, "channel_delete", 132.0) == 1


def test_actors_are_tracked_independently():
    tracker = AntiNukeTracker()
    for ts in (100.0, 101.0):
        tracker.record(1, "role_delete", ts)
        tracker.record(2, "role_delete", ts)
    assert tracker.record(1, "role_delete", 102.0) == ["role_delete"]
    assert tracker.record(2, "role_delete", 102.0) == ["role_delete"]


def test_event_types_are_independent():
    tracker = AntiNukeTracker()
    tracker.record(7, "channel_delete", 100.0)
    tracker.record(7, "channel_delete", 101.0)
    # A ban does not count towards channel deletes.
    assert tracker.record(7, "ban", 102.0) == []
    assert tracker.count(7, "channel_delete", 102.0) == 2


def test_custom_thresholds():
    tracker = AntiNukeTracker(thresholds={"ban": 2})
    assert tracker.record(7, "ban", 100.0) == []
    assert tracker.record(7, "ban", 101.0) == ["ban"]
    # Untouched defaults still apply.
    assert tracker.thresholds["channel_delete"] == 3


def test_unknown_event_type_rejected():
    tracker = AntiNukeTracker()
    with pytest.raises(ValueError):
        tracker.record(7, "explode_server", 100.0)


def test_counts_and_reset_actor():
    tracker = AntiNukeTracker()
    tracker.record(7, "kick", 100.0)
    tracker.record(7, "kick", 101.0)
    assert tracker.counts(7, 101.0) == {"kick": 2}
    tracker.reset_actor(7)
    assert tracker.counts(7, 101.0) == {}


def test_default_thresholds():
    assert DEFAULT_THRESHOLDS["channel_delete"] == 3
    assert DEFAULT_THRESHOLDS["ban"] == 3
    assert DEFAULT_THRESHOLDS["role_delete"] == 3
