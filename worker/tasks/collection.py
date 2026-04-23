"""Scheduled collection tasks."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import structlog
from sqlalchemy import select

from app.config import get_settings
from app.core.models.product_variant import ProductVariant
from app.core.services.collection import collect_variant
from app.db import AsyncSessionLocal
from celery_app import celery_app

logger = structlog.get_logger(__name__)


async def _collect_variant_async(variant_id: int) -> None:
    async with AsyncSessionLocal() as session:
        await collect_variant(session, variant_id)


@celery_app.task(
    name="tasks.collection.collect_variant",
    bind=True,
    max_retries=2,
    default_retry_delay=30,
)
def collect_variant_task(self, variant_id: int) -> str:
    """Collect a single variant (async pipeline inside worker)."""

    try:
        asyncio.run(_collect_variant_async(variant_id))
        return f"ok:{variant_id}"
    except Exception as exc:
        logger.error("collect_variant_failed", variant_id=variant_id, error=str(exc))
        raise self.retry(exc=exc)


async def _dispatch_due_variants() -> int:
    settings = get_settings()
    batch_size = max(1, settings.crawler_concurrency * 5)
    now = datetime.now(timezone.utc)
    async with AsyncSessionLocal() as session:
        stmt = (
            select(ProductVariant.id)
            .where(
                ProductVariant.is_active.is_(True),
                ProductVariant.next_check_at.isnot(None),
                ProductVariant.next_check_at <= now,
            )
            .order_by(ProductVariant.next_check_at.asc())
            .limit(batch_size)
        )
        ids = list((await session.execute(stmt)).scalars().all())
    for vid in ids:
        collect_variant_task.apply_async(args=[int(vid)])
    return len(ids)


@celery_app.task(name="tasks.collection.run_due_collections")
def run_due_collections() -> str:
    """Query due variants and fan out individual collection tasks."""

    count = asyncio.run(_dispatch_due_variants())
    return f"dispatched:{count}"
