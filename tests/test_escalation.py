"""Tests for the strike escalation ladder (bot/warns.py). No Discord needed,
except apply_escalation, which runs against small async fakes."""
import asyncio

import pytest

from bot.warns import (DEFAULT_LADDER, apply_escalation, describe_step,
                       escalation_action, next_escalation_action)


def test_ladder_steps():
    assert escalation_action(0) is None
    assert escalation_action(1)["action"] == "warn"
    assert escalation_action(2) == {"strikes": 2, "action": "timeout", "minutes": 10}
    assert escalation_action(3) == {"strikes": 3, "action": "timeout", "minutes": 60}
    assert escalation_action(4)["action"] == "kick"
    assert escalation_action(5)["action"] == "ban"


def test_strikes_above_ladder_repeat_last_step():
    assert escalation_action(6)["action"] == "ban"
    assert escalation_action(99)["action"] == "ban"


def test_next_escalation():
    assert next_escalation_action(0)["action"] == "warn"
    assert next_escalation_action(1)["action"] == "timeout"
    assert next_escalation_action(1)["minutes"] == 10
    assert next_escalation_action(2)["minutes"] == 60
    assert next_escalation_action(4)["action"] == "ban"
    assert next_escalation_action(5)["action"] == "ban"


def test_custom_ladder():
    ladder = [{"strikes": 1, "action": "warn"},
              {"strikes": 2, "action": "kick"}]
    assert escalation_action(2, ladder)["action"] == "kick"
    assert escalation_action(3, ladder)["action"] == "kick"
    assert escalation_action(1, ladder)["action"] == "warn"


def test_describe_step():
    assert describe_step(None) == "no action"
    assert describe_step({"action": "warn"}) == "warn only"
    assert describe_step({"action": "timeout", "minutes": 10}) == "timeout for 10 minutes"
    assert describe_step({"action": "kick"}) == "kick"
    assert describe_step({"action": "ban"}) == "ban"


def test_default_ladder_has_five_steps():
    assert len(DEFAULT_LADDER) == 5
    assert [s["strikes"] for s in DEFAULT_LADDER] == [1, 2, 3, 4, 5]


class _FakeMember:
    def __init__(self):
        self.id = 100
        self.calls = []

    async def timeout(self, duration, reason=None):
        self.calls.append(("timeout", duration))

    async def kick(self, reason=None):
        self.calls.append(("kick",))

    async def ban(self, reason=None, delete_message_days=0):
        self.calls.append(("ban",))


class _FakeBot:
    def __init__(self):
        from bot.cases import CaseStore
        self.case_store = CaseStore(":memory:")
        self.user = None


class _FakeGuild:
    id = 1


def test_apply_escalation_warn_only_does_nothing():
    member = _FakeMember()
    result = asyncio.run(apply_escalation(_FakeBot(), _FakeGuild(), member, 1))
    assert member.calls == []
    assert "no further action" in result


def test_apply_escalation_timeout_and_kick_and_ban():
    member = _FakeMember()
    asyncio.run(apply_escalation(_FakeBot(), _FakeGuild(), member, 2))
    assert member.calls[0][0] == "timeout"
    assert member.calls[0][1].total_seconds() == 600
    member.calls.clear()
    asyncio.run(apply_escalation(_FakeBot(), _FakeGuild(), member, 4))
    assert member.calls == [("kick",)]
    member.calls.clear()
    asyncio.run(apply_escalation(_FakeBot(), _FakeGuild(), member, 5))
    assert member.calls == [("ban",)]


def test_apply_escalation_zero_strikes():
    member = _FakeMember()
    result = asyncio.run(apply_escalation(_FakeBot(), _FakeGuild(), member, 0))
    assert member.calls == []
    assert "no further action" in result
