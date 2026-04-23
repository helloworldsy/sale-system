"""Create logical products and variants from retail URLs."""

import hashlib
from dataclasses import replace
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlparse

import httpx
import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.crawler.core.proxy_rotator import ProxyRotator
from app.crawler.core.rate_limiter import AsyncRateLimiter
from app.crawler.core.session_manager import SessionManager
from app.crawler.registry import get_adapter_class_for_site, infer_site_id_from_url
from app.crawler.types import ParsedPage
from app.core.models.logical_product import LogicalProduct
from app.core.models.product_variant import ProductVariant
from app.core.models.site import Site
from app.core.models.variant_url import VariantUrl
from app.exceptions import ConflictError, ValidationError
from app.scheduler.intervals import compute_next_check_at

logger = structlog.get_logger(__name__)


def _core_id_for(brand: str, canonical_name: str) -> str:
    """Stable pseudo-identifier for a logical product."""

    raw = f"{brand.strip().lower()}|{canonical_name.strip().lower()}"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:20]
    return f"{brand.strip().lower()[:12]}:{digest}"


async def assert_url_reachable(url: str, timeout: float = 8.0) -> None:
    """Lightweight GET to validate URL before persistence."""

    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=timeout) as client:
            response = await client.get(url, headers={"User-Agent": "OutdoorReseller/0.1"})
            if response.status_code >= 500:
                raise ValidationError(
                    message="URL not accessible",
                    detail={"status_code": response.status_code},
                )
    except httpx.RequestError as exc:
        raise ValidationError(
            message="URL not accessible",
            detail={"error": str(exc)},
        ) from exc


async def ingest_product_url(
    session: AsyncSession,
    url: str,
    site_id: Optional[str] = None,
    skip_reachability_check: bool = False,
) -> dict:
    """Parse URL, persist product graph, return summary dict."""

    url = url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValidationError(message="Invalid URL", detail={"url": url})

    resolved_site = site_id or infer_site_id_from_url(url)
    adapter_cls = get_adapter_class_for_site(resolved_site)
    adapter = adapter_cls()

    stmt_site = select(Site).where(Site.id == resolved_site)
    site_row = (await session.execute(stmt_site)).scalar_one_or_none()
    if site_row is None:
        raise ValidationError(message="Unknown site_id", detail={"site_id": resolved_site})

    dup_stmt = select(VariantUrl).where(
        VariantUrl.site_id == resolved_site,
        VariantUrl.url == url,
    )
    if (await session.execute(dup_stmt)).scalar_one_or_none():
        raise ConflictError(
            message="URL already monitored for this site",
            detail={"site_id": resolved_site, "url": url},
        )

    if not skip_reachability_check:
        await assert_url_reachable(url)

    settings = get_settings()
    proxies = [p for p in settings.proxy_list.split(",") if p.strip()]
    rotator = ProxyRotator(proxies)
    limiter = AsyncRateLimiter(max_per_minute=30)
    manager = SessionManager(rotator, limiter)
    strategy = adapter.detect_strategy(url)
    req = adapter.build_request(url, strategy)
    try:
        status, body, _headers = await manager.fetch(req)
        page = adapter.parse_response(url, status, body, strategy)
    finally:
        await manager.close()

    if len(page.variants) > 1:
        pool = [v for v in page.variants if v.availability] or page.variants
        best = min(pool, key=lambda v: v.price)
        attrs = dict(best.normalized_attributes)
        attrs["alternate_offers"] = len(page.variants)
        collapsed = replace(best, normalized_attributes=attrs)
        page = ParsedPage(
            canonical_name=page.canonical_name,
            brand=page.brand,
            variants=[collapsed],
            category_hint=page.category_hint,
        )

    core_id = _core_id_for(page.brand, page.canonical_name)
    lp_stmt = select(LogicalProduct).where(LogicalProduct.core_id == core_id)
    logical = (await session.execute(lp_stmt)).scalar_one_or_none()
    now = datetime.now(timezone.utc)
    if logical is None:
        logical = LogicalProduct(
            core_id=core_id,
            canonical_name=page.canonical_name,
            brand=page.brand,
            family=None,
            generation=None,
            variant_type=None,
            category_id=None,
            attributes_schema={},
            description=None,
            primary_image_url=page.variants[0].primary_image_url if page.variants else None,
            metadata_={},
            first_seen_at=now,
            last_synced_at=now,
            monitoring_status="active",
            lifecycle_status="monitoring",
        )
        session.add(logical)
        await session.flush()

    created_variants: list[int] = []
    for nv in page.variants:
        key = nv.site_sku or "default"
        v_stmt = select(ProductVariant).where(
            ProductVariant.logical_product_id == logical.id,
            ProductVariant.variant_key == key,
        )
        variant = (await session.execute(v_stmt)).scalar_one_or_none()
        if variant is None:
            variant = ProductVariant(
                logical_product_id=logical.id,
                variant_key=key,
                normalized_attributes=nv.normalized_attributes,
                size_normalized=None,
                color_normalized=None,
                site_mappings={},
                current_best_price=nv.price,
                current_best_site=resolved_site,
                availability_status=nv.stock_status,
                priority_score=50,
                check_interval_minutes=settings.crawler_default_interval_minutes,
                last_check_at=now,
                next_check_at=now,
                last_price_change_at=now,
                is_active=True,
                upc_ean=nv.upc_ean,
                manufacturer_sku=nv.manufacturer_sku,
            )
            session.add(variant)
            await session.flush()
            variant.next_check_at = compute_next_check_at(variant, from_time=now)
        elif variant.next_check_at is None:
            variant.next_check_at = compute_next_check_at(variant, from_time=now)
        vu = VariantUrl(
            variant_id=variant.id,
            site_id=resolved_site,
            url=url,
            site_sku=nv.site_sku,
            last_checked_at=now,
            last_status="ingested",
        )
        session.add(vu)
        mappings = dict(variant.site_mappings or {})
        mappings[resolved_site] = {"sku": nv.site_sku, "url": url}
        variant.site_mappings = mappings
        variant.current_best_price = nv.price
        variant.current_best_site = resolved_site
        variant.availability_status = nv.stock_status
        created_variants.append(variant.id)

    logical.last_synced_at = now
    await session.commit()
    logger.info(
        "ingest_complete",
        site_id=resolved_site,
        logical_product_id=logical.id,
        variant_ids=created_variants,
    )
    return {
        "logical_product_id": logical.id,
        "variant_ids": created_variants,
        "site_id": resolved_site,
    }
