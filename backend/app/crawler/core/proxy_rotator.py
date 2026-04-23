"""Round-robin proxy list with basic health flags."""

import itertools
import random
from threading import Lock
from typing import Iterator, Optional


class ProxyRotator:
    """Rotate through configured proxies."""

    def __init__(self, proxies: list[str]) -> None:
        cleaned = [p.strip() for p in proxies if p.strip()]
        self._proxies = cleaned
        self._cycle: Optional[Iterator[str]] = None
        self._lock = Lock()
        self._bad: set[str] = set()

    def _iter(self) -> Iterator[str]:
        if not self._proxies:
            while True:
                yield ""
        usable = [p for p in self._proxies if p not in self._bad]
        if not usable:
            self._bad.clear()
            usable = list(self._proxies)
        random.shuffle(usable)
        return itertools.cycle(usable)

    def next_proxy(self) -> Optional[str]:
        """Return next proxy URL or None if direct connection."""

        with self._lock:
            if self._cycle is None:
                self._cycle = self._iter()
            value = next(self._cycle)
            return value or None

    def mark_bad(self, proxy: Optional[str]) -> None:
        """Temporarily skip a failing proxy."""

        if proxy:
            with self._lock:
                self._bad.add(proxy)
