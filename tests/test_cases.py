"""Tests for case read/update in the modlog case store (bot/cases.py)."""
from bot.cases import CaseStore


def test_get_case_by_number():
    store = CaseStore(":memory:")
    first = store.add_case(1, "Ban", 100, moderator_id=900, reason="Spam")
    second = store.add_case(1, "Kick", 101, moderator_id=900, reason="Rude")
    got = store.get_case(1, first["case_number"])
    assert got["action"] == "Ban"
    assert got["user_id"] == 100
    assert got["reason"] == "Spam"
    assert store.get_case(1, second["case_number"])["action"] == "Kick"
    assert store.get_case(1, 99) is None
    assert store.get_case(2, first["case_number"]) is None  # other guild
    store.close()


def test_update_reason():
    store = CaseStore(":memory:")
    case = store.add_case(1, "Warn", 100, moderator_id=900, reason="typo in reason")
    updated = store.update_reason(1, case["case_number"], "Corrected reason")
    assert updated is not None
    assert updated["reason"] == "Corrected reason"
    assert updated["action"] == "Warn"  # everything else untouched
    assert updated["case_number"] == case["case_number"]
    assert store.get_case(1, case["case_number"])["reason"] == "Corrected reason"
    store.close()


def test_update_reason_missing_case_returns_none():
    store = CaseStore(":memory:")
    assert store.update_reason(1, 42, "nope") is None
    store.close()


def test_recent_cases_still_work_after_update():
    store = CaseStore(":memory:")
    store.add_case(1, "Ban", 100, reason="a")
    second = store.add_case(1, "Kick", 101, reason="b")
    store.update_reason(1, second["case_number"], "b (edited)")
    recent = store.recent_cases(1, 10)
    assert recent[0]["reason"] == "b (edited)"
    assert recent[1]["reason"] == "a"
    store.close()
