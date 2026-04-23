"""aiohttp client session helper."""

from typing import Optional

import aiohttp

from app.crawler.core.proxy_rotator import ProxyRotator
from app.crawler.core.rate_limiter import AsyncRateLimiter
from app.crawler.types import RequestConfig


class SessionManager:
    """Manage aiohttp session, proxy, and rate limits."""

    def __init__(
        self,
        proxy_rotator: ProxyRotator,
        rate_limiter: Optional[AsyncRateLimiter] = None,
    ) -> None:
        self._proxy_rotator = proxy_rotator
        self._rate_limiter = rate_limiter
        self._session: Optional[aiohttp.ClientSession] = None

    async def _ensure_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=60)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session

    async def close(self) -> None:
        if self._session and not self._session.closed:
            await self._session.close()

    async def fetch(self, config: RequestConfig) -> tuple[int, str, dict[str, str]]:
        """Perform GET request; return status, text, response headers subset."""

        if self._rate_limiter:
            await self._rate_limiter.acquire()
        session = await self._ensure_session()
        proxy = config.proxy or self._proxy_rotator.next_proxy()
        try:
            async with session.get(
                config.url,
                headers=config.headers,
                proxy=proxy,
                timeout=aiohttp.ClientTimeout(total=config.timeout_seconds),
            ) as response:
                text = await response.text()
                headers = {k: v for k, v in response.headers.items()}
                return response.status, text, headers
        except (aiohttp.ClientConnectionError, aiohttp.ServerTimeoutError, OSError):
            if proxy:
                self._proxy_rotator.mark_bad(proxy)
            raise
