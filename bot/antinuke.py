"""Anti-nuke detection — pure logic, no Discord dependency.

``AntiNukeTracker`` counts destructive events per actor inside a sliding
window. When an actor hits a threshold (e.g. 3 channel deletes in 30s)
the event type is reported as tripped — the cog then alerts the modlog
and locks the server down. It never bans or strips roles by itself.

The server owner can never trip it (the cog skips the owner entirely).
"""
from collections import deque

# Event types the tracker understands.
EVENT_TYPES = (
    "channel_delete",
    "channel_create",
    "ban",
    "kick",
    "role_delete",
    "member_remove",
)

DEFAULT_THRESHOLDS = {
    "channel_delete": 3,
    "channel_create": 3,
    "ban": 3,
    "kick": 3,
    "role_delete": 3,
    "member_remove": 5,
}


class AntiNukeTracker:
    """Per-actor destructive-event counter with a sliding window."""

    def __init__(self, thresholds: dict | None = None, window_seconds: int = 30):
        merged = dict(DEFAULT_THRESHOLDS)
        merged.update(thresholds or {})
        self.thresholds = merged
        self.window_seconds = window_seconds
        # {(actor_id, event_type): deque[timestamp]}
        self._events: dict[tuple[int, str], deque] = {}

    def record(self, actor_id: int, event_type: str,
               timestamp: float) -> list:
        """Record one event. Returns the list of event types that have
        just tripped (usually empty, or ``[event_type]`` when the
        threshold is reached exactly — it does not re-trip on every
        further event, so one burst produces one alert per type).
        """
        if event_type not in EVENT_TYPES:
            raise ValueError(f"Unknown anti-nuke event type: {event_type!r}")
        key = (actor_id, event_type)
        history = self._events.setdefault(key, deque())
        history.append(timestamp)
        cutoff = timestamp - self.window_seconds
        while history and history[0] <= cutoff:
            history.popleft()
        threshold = self.thresholds.get(event_type, 3)
        if len(history) == threshold:
            return [event_type]
        return []

    def count(self, actor_id: int, event_type: str, now: float) -> int:
        """Events of this type by this actor still inside the window."""
        history = self._events.get((actor_id, event_type), deque())
        cutoff = now - self.window_seconds
        return sum(1 for ts in history if ts > cutoff)

    def counts(self, actor_id: int, now: float) -> dict:
        """All event counts for one actor still inside the window."""
        return {event: self.count(actor_id, event, now)
                for event in EVENT_TYPES
                if self.count(actor_id, event, now) > 0}

    def reset_actor(self, actor_id: int):
        """Forget everything recorded for one actor."""
        for key in [k for k in self._events if k[0] == actor_id]:
            del self._events[key]

    def reset(self):
        self._events.clear()
