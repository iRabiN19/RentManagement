"""In-memory login throttle: 5 failures in 60 seconds per key."""

import math
import threading
import time
from collections.abc import Callable


class LoginThrottle:
    def __init__(
        self,
        max_failures: int = 5,
        window_seconds: int = 60,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self.clock = clock
        self._failures: dict[object, list[float]] = {}
        self._lock = threading.Lock()

    def _prune(self, key: object, now: float) -> list[float]:
        recent = [t for t in self._failures.get(key, []) if t > now - self.window_seconds]
        if recent:
            self._failures[key] = recent
        else:
            self._failures.pop(key, None)
        return recent

    def allow(self, key: object) -> bool:
        """Return True when the key has fewer than max_failures recent failures."""
        with self._lock:
            return len(self._prune(key, self.clock())) < self.max_failures

    def record_failure(self, key: object) -> None:
        """Remember one failed attempt for the key."""
        with self._lock:
            now = self.clock()
            recent = self._prune(key, now)
            recent.append(now)
            self._failures[key] = recent

    def reset(self, key: object) -> None:
        """Clear failures for the key (called after a successful login)."""
        with self._lock:
            self._failures.pop(key, None)

    def retry_after_seconds(self, key: object) -> int:
        """Seconds until the oldest recent failure leaves the window."""
        with self._lock:
            now = self.clock()
            recent = self._prune(key, now)
            if not recent:
                return 0
            return max(1, math.ceil(recent[0] + self.window_seconds - now))
