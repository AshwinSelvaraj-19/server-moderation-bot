"""Tests for invite tracking (bot/invites.py): diff logic + store."""
from types import SimpleNamespace

from bot.invites import (InviteCache, InviteStore, find_used_invite,
                         snapshot_invites)


def _invite(code, uses, inviter_id=None):
    inviter = SimpleNamespace(id=inviter_id) if inviter_id else None
    return SimpleNamespace(code=code, uses=uses, inviter=inviter)


def test_snapshot_invites():
    snap = snapshot_invites([_invite("abc", 3, 10), _invite("def", 0, None)])
    assert snap == {"abc": {"uses": 3, "inviter_id": 10},
                    "def": {"uses": 0, "inviter_id": None}}


def test_find_used_invite():
    old = {"abc": {"uses": 3, "inviter_id": 10},
           "def": {"uses": 1, "inviter_id": 20}}
    new = [_invite("abc", 4, 10), _invite("def", 1, 20)]
    used = find_used_invite(old, new)
    assert used == {"code": "abc", "inviter_id": 10, "uses": 4}
    # Nothing changed: vanity URL / OAuth join.
    assert find_used_invite(old, [_invite("abc", 3, 10)]) is None
    # Brand-new invite that already has uses counts too.
    used = find_used_invite(old, [_invite("abc", 3, 10),
                                   _invite("new", 2, 30)])
    assert used["code"] == "new"
    # Biggest increase wins when several moved.
    used = find_used_invite(old, [_invite("abc", 5, 10),
                                   _invite("def", 2, 20)])
    assert used["code"] == "abc"


def test_invite_cache_refresh():
    cache = InviteCache()
    cache.set(1, [_invite("abc", 3, 10)])
    used = cache.refresh(1, [_invite("abc", 4, 10)])
    assert used["code"] == "abc"
    # Second refresh with no change finds nothing.
    assert cache.refresh(1, [_invite("abc", 4, 10)]) is None


def test_invite_store():
    store = InviteStore(":memory:")
    store.record_invite(1, 100, 10, "abc", "2026-12-06")
    assert store.get_inviter(1, 100) == {"inviter_id": 10,
                                         "invite_code": "abc"}
    assert store.count_for(1, 10) == 1
    store.record_invite(1, 101, 10, "abc", "2026-12-06")
    store.record_invite(1, 102, 20, "def", "2026-12-06")
    assert store.count_for(1, 10) == 2
    top = store.invite_counts(1)
    assert top[0] == {"inviter_id": 10, "count": 2}
    assert top[1] == {"inviter_id": 20, "count": 1}
    assert store.get_inviter(1, 999) is None
    assert store.count_for(1, 999) == 0
    # Re-recording a member updates their inviter.
    store.record_invite(1, 100, 20, "def", "2026-12-07")
    assert store.get_inviter(1, 100)["inviter_id"] == 20
    store.close()
