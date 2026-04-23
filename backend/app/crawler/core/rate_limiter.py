"""Simple asyncio-friendly rate limiter (token bucket)."""

import asyncio
import time
from typing import Optional


class AsyncRateLimiter:
    """Limit calls per minute."""

    def __init__(self, max_per_minute: int) -> None:
        self._max = max(1, max_per_minute)
        self._window_start = time.monotonic()
        self._count = 0
        self._lock = asyncio.Lock()

    async def acquire(self) -> None:
        """Wait until a slot is available."""

        async with self._lock:
            now = time.monotonic()
            if now - self._window_start >= 60:
                self._window_start = now
                self._count = 0
            if self._count >= self._max:
                sleep_for = 60 - (now - self._window_start)
                await asyncio.sleep(max(sleep_for, 0.05))
                self._window_start = time.monotonic()
                self._count = 0
            self._count += 1
