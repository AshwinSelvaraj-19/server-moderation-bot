"""Tests for warn decay (bot/warns.py).

Warns older than ``warn_decay_days`` stop counting toward strikes
and are removed by the daily sweep. ``decay_days=0`` never decays.
"""
from datetime import datetime, timedelta, timezone

from bot.warns import WarnStore, is_warn_expired

NOW = datetime(2026, 12, 6, 12, 0, tzinfo=timezone.utc)


def _old(days: int) -> str:
    return (NOW - timedelta(days=days)).isoformat()


def test_is_warn_expired():
    assert is_warn_expired(_old(100), 90, NOW) is True
    assert is_warn_expired(_old(89), 90, NOW) is False
    assert is_warn_expired(_old(90), 90, NOW) is False  # exactly at the edge
    assert is_warn_expired(_old(1000), 0, NOW) is False  # 0 = never
    assert is_warn_expired(_old(1000), -5, NOW) is False
    assert is_warn_expired("not-a-date", 90, NOW) is False


def test_list_and_count_hide_decayed_warns():
    store = WarnStore(":memory:")
    store.add_warn(1, 100, 900, "fresh")
    # Backdate one warn to 100 days ago via SQL (add_warn always uses now).
    store.conn.execute(
        "UPDATE warns SET created_at = ? WHERE reason = 'fresh'",
        (_old(100),))
    store.conn.commit()
    store.add_warn(1, 100, 900, "recent")
    assert store.count_warnings(1, 100) == 2  # no decay by default
    assert store.count_warnings(1, 100, decay_days=90, now=NOW) == 1
    warns = store.list_warnings(1, 100, decay_days=90, now=NOW)
    assert [w["reason"] for w in warns] == ["recent"]
    store.close()


def test_sweep_expired_removes_only_decayed():
    store = WarnStore(":memory:")
    store.add_warn(1, 100, 900, "old")
    store.add_warn(1, 100, 900, "new")
    store.add_warn(1, 200, 900, "other user old")
    store.conn.execute(
        "UPDATE warns SET created_at = ? WHERE reason IN ('old', 'other user old')",
        (_old(100),))
    store.conn.commit()
    assert store.sweep_expired(1, 90, NOW) == 2
    assert store.count_warnings(1, 100) == 1
    assert store.count_warnings(1, 200) == 0
    assert store.sweep_expired(1, 90, NOW) == 0  # nothing left to sweep
    assert store.sweep_expired(1, 0, NOW) == 0  # 0 = never decay
    store.close()


def test_sweep_expired_is_per_guild():
    store = WarnStore(":memory:")
    store.add_warn(1, 100, 900, "g1 old")
    store.add_warn(2, 100, 900, "g2 old")
    store.conn.execute("UPDATE warns SET created_at = ?", (_old(100),))
    store.conn.commit()
    assert store.sweep_expired(1, 90, NOW) == 1
    assert store.count_warnings(2, 100) == 1
    store.close()
