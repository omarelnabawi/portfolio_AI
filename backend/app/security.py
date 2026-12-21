"""Small in-memory protections for a public endpoint backed by paid / quota-limited API keys."""
from __future__ import annotations

import time
from collections import defaultdict, deque
from datetime import date


class SlidingWindowLimiter:
    def __init__(self, per_minute: int, window: float = 60.0):
        self.per_minute, self.window = per_minute, window
        self.hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, now: float | None = None) -> float:
        """Return 0 if allowed (and record it), else seconds until the caller may retry."""
        now = time.monotonic() if now is None else now
        q = self.hits[key]
        while q and now - q[0] >= self.window:
            q.popleft()
        if len(q) >= self.per_minute:
            return self.window - (now - q[0])
        q.append(now)
        return 0.0


class DailyCap:
    def __init__(self, cap: int):
        self.cap, self.day, self.count = cap, date.today(), 0

    def allow(self, today: date | None = None) -> bool:
        today = today or date.today()
        if today != self.day:
            self.day, self.count = today, 0
        if self.count >= self.cap:
            return False
        self.count += 1
        return True
