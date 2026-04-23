"""HTTP middleware: trace_id, security headers, rate limiting, and request logging."""

import time
import uuid
from typing import Callable, Optional

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

logger = structlog.get_logger(__name__)


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Set baseline security headers on every response."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Response]
    ) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin"
        )
        response.headers.setdefault(
            "Permissions-Policy",
            "camera=(), microphone=(), geolocation=()",
        )
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Sliding-window rate limiting backed by Redis.

    Falls back to pass-through if Redis is unavailable.
    """

    WINDOW_SECONDS = 60
    MAX_REQUESTS = 120

    def __init__(self, app, redis_url: Optional[str] = None) -> None:  # type: ignore[override]
        super().__init__(app)
        self._redis = None
        self._redis_url = redis_url

    async def _get_redis(self):  # type: ignore[no-untyped-def]
        if self._redis is None and self._redis_url:
            try:
                from redis.asyncio import Redis

                self._redis = Redis.from_url(self._redis_url, decode_responses=True)
            except Exception:
                logger.warning("rate_limit_redis_unavailable")
        return self._redis

    def _client_key(self, request: Request) -> str:
        forwarded = request.headers.get("X-Forwarded-For", "")
        ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")
        return f"rl:{ip}"

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Response]
    ) -> Response:
        if request.url.path in ("/health", "/api/v1/system/health"):
            return await call_next(request)

        redis = await self._get_redis()
        if redis is not None:
            key = self._client_key(request)
            try:
                pipe = redis.pipeline()
                pipe.incr(key)
                pipe.ttl(key)
                count, ttl = await pipe.execute()
                if ttl == -1:
                    await redis.expire(key, self.WINDOW_SECONDS)
                if count > self.MAX_REQUESTS:
                    return JSONResponse(
                        status_code=429,
                        content={"code": 4290, "message": "Too many requests", "detail": {}},
                    )
            except Exception:
                pass

        return await call_next(request)


class TraceIdMiddleware(BaseHTTPMiddleware):
    """Attach trace_id to context and response headers."""

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Response]
    ) -> Response:
        trace_id = request.headers.get("X-Trace-Id") or str(uuid.uuid4())
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(trace_id=trace_id)
        start = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            response.headers["X-Trace-Id"] = trace_id
            return response
        finally:
            elapsed_ms = (time.perf_counter() - start) * 1000
            logger.info(
                "request_completed",
                method=request.method,
                path=request.url.path,
                status_code=status_code,
                elapsed_ms=round(elapsed_ms, 2),
            )
            structlog.contextvars.clear_contextvars()
