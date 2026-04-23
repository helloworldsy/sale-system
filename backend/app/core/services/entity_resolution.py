"""Manual merge/split and candidate queue."""

from datetime import datetime, timezone
from typing import Optional

import structlog
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models.entity_match import EntityMatchCandidate
from app.core.models.logical_product import LogicalProduct
from app.core.models.product_variant import ProductVariant
from app.exceptions import NotFoundError, ValidationError
from app.matcher.engine import find_best_match, needs_review, should_auto_merge

logger = structlog.get_logger(__name__)


async def enqueue_match_review(
    session: AsyncSession,
    source_variant_id: int,
    target_logical_product_id: int,
    confidence: float,
    tier: str,
    detail: dict,
) -> EntityMatchCandidate:
    """Create a pending candidate row."""

    row = EntityMatchCandidate(
        source_variant_id=source_variant_id,
        target_logical_product_id=target_logical_product_id,
        target_variant_id=None,
        confidence_score=confidence,
        match_tier=tier,
        status="pending",
        detail=detail,
    )
    session.add(row)
    await session.flush()
    return row


async def align_new_variant(
    session: AsyncSession,
    variant_id: int,
) -> Optional[int]:
    """Run matcher; auto-link variant to existing logical product when confident."""

    variant = await session.get(ProductVariant, variant_id)
    if variant is None:
        raise NotFoundError(detail={"variant_id": variant_id})
    logical = await session.get(LogicalProduct, variant.logical_product_id)
    if logical is None:
        return None

    match = await find_best_match(
        session,
        logical.brand,
        logical.canonical_name,
        variant.upc_ean,
        variant.manufacturer_sku,
    )
    if match is None or match.logical_product_id == logical.id:
        return logical.id
    if should_auto_merge(match.confidence):
        variant.logical_product_id = match.logical_product_id
        await session.commit()
        logger.info(
            "auto_merged_variant",
            variant_id=variant_id,
            target_lp=match.logical_product_id,
            score=match.confidence,
        )
        return match.logical_product_id
    if needs_review(match.confidence):
        await enqueue_match_review(
            session,
            source_variant_id=variant_id,
            target_logical_product_id=match.logical_product_id,
            confidence=match.confidence,
            tier=match.tier,
            detail={"note": "pending_manual_review"},
        )
        await session.commit()
    return logical.id


async def merge_variants_to_logical(
    session: AsyncSession,
    variant_ids: list[int],
    target_logical_product_id: int,
) -> None:
    """Force-move variants onto a logical product."""

    if not variant_ids:
        raise ValidationError(message="Provide at least one variant id")
    for vid in variant_ids:
        v = await session.get(ProductVariant, vid)
        if v is None:
            raise NotFoundError(detail={"variant_id": vid})
        v.logical_product_id = target_logical_product_id
    await session.commit()


async def split_variant_to_new_logical(
    session: AsyncSession,
    variant_id: int,
    new_name: str,
) -> int:
    """Detach variant into a freshly created logical product."""

    variant = await session.get(ProductVariant, variant_id)
    if variant is None:
        raise NotFoundError(detail={"variant_id": variant_id})
    old_lp = await session.get(LogicalProduct, variant.logical_product_id)
    if old_lp is None:
        raise NotFoundError(detail={"logical_product": variant.logical_product_id})

    new_lp = LogicalProduct(
        core_id=f"split-{variant_id}-{int(datetime.now(timezone.utc).timestamp())}",
        canonical_name=new_name,
        brand=old_lp.brand,
        family=old_lp.family,
        generation=old_lp.generation,
        variant_type=old_lp.variant_type,
        category_id=old_lp.category_id,
        attributes_schema=old_lp.attributes_schema,
        description=old_lp.description,
        primary_image_url=old_lp.primary_image_url,
        metadata_={"split_from": old_lp.id},
        first_seen_at=datetime.now(timezone.utc),
        last_synced_at=datetime.now(timezone.utc),
        monitoring_status=old_lp.monitoring_status,
        lifecycle_status=old_lp.lifecycle_status,
    )
    session.add(new_lp)
    await session.flush()
    variant.logical_product_id = new_lp.id
    await session.commit()
    return new_lp.id


async def resolve_candidate(
    session: AsyncSession,
    candidate_id: int,
    accept: bool,
) -> None:
    """Approve or reject a pending match candidate."""

    row = await session.get(EntityMatchCandidate, candidate_id)
    if row is None:
        raise NotFoundError(detail={"candidate_id": candidate_id})
    if row.status != "pending":
        raise ValidationError(message="Candidate already resolved")
    if accept and row.target_logical_product_id:
        v = await session.get(ProductVariant, row.source_variant_id)
        if v:
            v.logical_product_id = row.target_logical_product_id
    row.status = "accepted" if accept else "rejected"
    row.resolved_at = datetime.now(timezone.utc)
    await session.commit()
