"""Strong + fuzzy matching for variants."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from rapidfuzz import fuzz
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.models.logical_product import LogicalProduct
from app.core.models.product_variant import ProductVariant

AUTO_MERGE_MIN = 90.0
REVIEW_MIN = 70.0


@dataclass
class MatchResult:
    """Outcome of comparing a variant to an existing logical product."""

    logical_product_id: int
    confidence: float
    tier: str


def _normalize_name(name: str) -> str:
    return " ".join(name.lower().split())


async def find_best_match(
    session: AsyncSession,
    brand: str,
    canonical_name: str,
    upc_ean: Optional[str],
    manufacturer_sku: Optional[str],
) -> Optional[MatchResult]:
    """Return best matching logical product if score exceeds thresholds."""

    if upc_ean:
        v_stmt = select(ProductVariant).where(ProductVariant.upc_ean == upc_ean)
        row = (await session.execute(v_stmt)).scalar_one_or_none()
        if row:
            return MatchResult(
                logical_product_id=row.logical_product_id,
                confidence=100.0,
                tier="strong_upc",
            )
    if manufacturer_sku:
        prefix = manufacturer_sku[:6]
        v_stmt = (
            select(ProductVariant)
            .where(
                ProductVariant.manufacturer_sku.isnot(None),
                ProductVariant.manufacturer_sku.like(f"{prefix}%"),
            )
            .order_by(ProductVariant.id)
            .limit(1)
        )
        row = (await session.execute(v_stmt)).scalars().first()
        if row:
            return MatchResult(
                logical_product_id=row.logical_product_id,
                confidence=95.0,
                tier="strong_sku_prefix",
            )

    stmt = (
        select(LogicalProduct)
        .where(LogicalProduct.brand.ilike(brand.strip()))
        .options(selectinload(LogicalProduct.variants))
    )
    candidates = list((await session.execute(stmt)).scalars().unique().all())
    target = _normalize_name(canonical_name)
    best: Optional[MatchResult] = None
    for lp in candidates:
        score = fuzz.token_set_ratio(target, _normalize_name(lp.canonical_name))
        if best is None or score > best.confidence:
            best = MatchResult(
                logical_product_id=lp.id,
                confidence=float(score),
                tier="semantic",
            )
    if best is None:
        return None
    return best


def should_auto_merge(confidence: float) -> bool:
    return confidence >= AUTO_MERGE_MIN


def needs_review(confidence: float) -> bool:
    return REVIEW_MIN <= confidence < AUTO_MERGE_MIN
