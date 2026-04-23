"""Fetch retail pages and persist price observations."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Optional

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.crawler.core.proxy_rotator import ProxyRotator
from app.crawler.core.rate_limiter import AsyncRateLimiter
from app.crawler.core.session_manager import SessionManager
from app.crawler.registry import get_adapter_class_for_site
from app.core.models.price_history import PriceHistory
from app.core.models.product_variant import ProductVariant
from app.core.models.site import Site
from app.core.models.variant_url import VariantUrl
from app.exceptions import NotFoundError
from app.scheduler.intervals import compute_next_check_at

logger = structlog.get_logger(__name__)


async def collect_variant(
    session: AsyncSession,
    variant_id: int,
    promotion_mode: bool = False,
) -> dict:
    """Run collection for all URLs of a variant; return summary."""

    stmt = (
        select(ProductVariant)
        .options(selectinload(ProductVariant.urls).selectinload(VariantUrl.site))
        .where(ProductVariant.id == variant_id)
    )
    result = await session.execute(stmt)
    variant = result.scalar_one_or_none()
    if variant is None:
        raise NotFoundError(detail={"variant_id": variant_id})
    if not variant.urls:
        raise NotFoundError(
            message="Variant has no monitored URLs",
            detail={"variant_id": variant_id},
        )

    settings = get_settings()
    proxies = [p for p in settings.proxy_list.split(",") if p.strip()]
    rotator = ProxyRotator(proxies)

    DEFAULT_RATE_LIMIT = 45
    site_limiters: dict[str, AsyncRateLimiter] = {}

    def _limiter_for_site(site_obj: Optional[Site]) -> AsyncRateLimiter:
        sid = site_obj.id if site_obj else "__default__"
        if sid not in site_limiters:
            rpm = DEFAULT_RATE_LIMIT
            if site_obj and site_obj.rate_limits:
                rpm = int(site_obj.rate_limits.get("max_per_minute", DEFAULT_RATE_LIMIT))
            site_limiters[sid] = AsyncRateLimiter(max_per_minute=rpm)
        return site_limiters[sid]

    manager = SessionManager(rotator)
    base_time = datetime.now(timezone.utc)
    best_price: Optional[Decimal] = None
    best_site: Optional[str] = None

    try:
        for index, vu in enumerate(variant.urls):
            now = base_time + timedelta(microseconds=index)
            site_id = vu.site_id
            site_obj = vu.site
            manager._rate_limiter = _limiter_for_site(site_obj)
            adapter_cls = get_adapter_class_for_site(site_id)
            adapter = adapter_cls()
            strategy = adapter.detect_strategy(vu.url)
            req = adapter.build_request(vu.url, strategy)
            req.proxy = rotator.next_proxy()
            status, body, _ = await manager.fetch(req)
            page = adapter.parse_response(vu.url, status, body, strategy)
            if not page.variants:
                continue
            nv = page.variants[0]
            ph = PriceHistory(
                time=now,
                variant_id=variant.id,
                site_id=site_id,
                price=nv.price,
                original_price=nv.original_price,
                currency=nv.currency,
                availability=nv.availability,
                stock_status=nv.stock_status,
                discount_info={},
                raw_response={"title": nv.title, "url": vu.url},
            )
            session.add(ph)
            vu.last_checked_at = now
            vu.last_status = "ok"
            site_row = await session.get(Site, site_id)
            if site_row:
                site_row.last_success_at = now
            if best_price is None or nv.price < best_price:
                best_price = nv.price
                best_site = site_id
            if nv.price != variant.current_best_price:
                variant.last_price_change_at = now
    finally:
        await manager.close()

    if best_price is not None:
        variant.current_best_price = best_price
        variant.current_best_site = best_site
    variant.last_check_at = base_time
    variant.next_check_at = compute_next_check_at(
        variant, from_time=base_time, promotion_mode=promotion_mode
    )
    variant.check_interval_minutes = max(
        5,
        int((variant.next_check_at - base_time).total_seconds() // 60) or 5,
    )

    from app.alerts.engine import evaluate_alerts_for_variant

    await evaluate_alerts_for_variant(session, variant.id)
    await session.commit()

    logger.info("collect_variant_done", variant_id=variant_id)
    return {"variant_id": variant_id, "best_price": str(best_price) if best_price else None}
