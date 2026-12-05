"""Tests for the persistent warn store (bot/warns.py). No Discord needed."""
from bot.warns import WarnStore


def test_add_and_list_warns():
    store = WarnStore(":memory:")
    w1 = store.add_warn(1, 100, 900, "Spamming")
    w2 = store.add_warn(1, 100, 901, "Rude")
    assert w1["case_number"] == 1
    assert w2["case_number"] == 2
    warns = store.list_warnings(1, 100)
    assert len(warns) == 2
    assert warns[0]["reason"] == "Spamming"
    assert warns[1]["moderator_id"] == 901
    store.close()


def test_case_numbers_are_per_guild():
    store = WarnStore(":memory:")
    a = store.add_warn(1, 100, 900, "x")
    b = store.add_warn(2, 100, 900, "y")
    assert a["case_number"] == 1
    assert b["case_number"] == 1  # separate sequence per guild
    store.close()


def test_count_and_clear():
    store = WarnStore(":memory:")
    store.add_warn(1, 100, 900, "a")
    store.add_warn(1, 100, 900, "b")
    store.add_warn(1, 200, 900, "c")
    assert store.count_warnings(1, 100) == 2
    assert store.count_warnings(1, 200) == 1
    assert store.count_warnings(1, 999) == 0
    removed = store.clear_warnings(1, 100)
    assert removed == 2
    assert store.count_warnings(1, 100) == 0
    assert store.count_warnings(1, 200) == 1  # other user untouched
    store.close()


def test_remove_single_warn_by_case():
    store = WarnStore(":memory:")
    store.add_warn(1, 100, 900, "a")
    store.add_warn(1, 100, 900, "b")
    assert store.remove_warn(1, 1) is True
    assert store.remove_warn(1, 99) is False
    assert store.count_warnings(1, 100) == 1
    store.close()


def test_warn_limit_threshold_logic():
    """3 warns (default WARN_LIMIT) is the auto-timeout trigger."""
    store = WarnStore(":memory:")
    for i in range(3):
        store.add_warn(1, 100, 900, f"warn {i}")
    assert store.count_warnings(1, 100) >= 3
    store.close()
