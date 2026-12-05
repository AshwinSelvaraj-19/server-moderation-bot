"""Raid protection — pure join-burst + new-account detection.

``RaidTracker`` is pure logic (timestamps + account ages, no Discord
objects) so it is unit-testable. The ``AutoMod`` cog wires it to
``on_member_join`` and applies the configured response: alert the
modlog channel and, when enabled, lock the server down.
"""
from collections import deque
from datetime import datetime, timezone


class RaidTracker:
    """Detect join bursts: N joins inside a sliding window."""

    def __init__(self, join_threshold: int = 5, window_seconds: int = 30):
        self.join_threshold = join_threshold
        self.window_seconds = window_seconds
        self._joins: deque = deque()

    def record_join(self, timestamp: float) -> bool:
        """Record a join at ``timestamp`` (epoch seconds). Returns True
        when the burst threshold is now met (raid suspected)."""
        self._joins.append(timestamp)
        cutoff = timestamp - self.window_seconds
        while self._joins and self._joins[0] <= cutoff:
            self._joins.popleft()
        return len(self._joins) >= self.join_threshold

    @property
    def recent_join_count(self) -> int:
        return len(self._joins)

    def reset(self):
        self._joins.clear()


def account_age_seconds(created_at: datetime, now: datetime | None = None) -> float:
    """Age of a Discord account in seconds."""
    now = now or datetime.now(timezone.utc)
    created = created_at if created_at.tzinfo else created_at.replace(tzinfo=timezone.utc)
    return (now - created).total_seconds()


def is_new_account(created_at: datetime, min_age_days: int = 7,
                   now: datetime | None = None) -> bool:
    """True when the account is younger than ``min_age_days``."""
    return account_age_seconds(created_at, now) < min_age_days * 86400


def is_raid_suspect(join_burst: bool, new_account: bool) -> bool:
    """A join is raid-suspicious when it is part of a burst AND the
    account is brand new. Either signal alone only warrants a watch."""
    return join_burst and new_account
