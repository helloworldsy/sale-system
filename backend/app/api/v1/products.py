"""Logical products API."""

from typing import Any, List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import DbSession, require_admin_token
from app.api.responses import ApiSuccess, ResponseMeta
from app.core.models.logical_product import LogicalProduct
from app.exceptions import NotFoundError

router = APIRouter(dependencies=[Depends(require_admin_token)])


class LifecycleUpdate(BaseModel):
    """Update lifecycle / monitoring status."""

    lifecycle_status: Optional[str] = None
    monitoring_status: Optional[str] = None


@router.get("")
async def list_products(
    session: DbSession,
    brand: Optional[str] = Query(default=None),
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0),
) -> dict[str, Any]:
    """List logical products."""

    count_stmt = select(func.count(LogicalProduct.id))
    if brand:
        count_stmt = count_stmt.where(LogicalProduct.brand.ilike(f"%{brand}%"))
    total = (await session.execute(count_stmt)).scalar() or 0

    stmt = select(LogicalProduct).options(selectinload(LogicalProduct.variants))
    if brand:
        stmt = stmt.where(LogicalProduct.brand.ilike(f"%{brand}%"))
    stmt = stmt.order_by(LogicalProduct.id.desc()).limit(limit).offset(offset)
    result = await session.execute(stmt)
    items: List[LogicalProduct] = list(result.scalars().unique().all())
    data = [
        {
            "id": p.id,
            "core_id": p.core_id,
            "canonical_name": p.canonical_name,
            "brand": p.brand,
            "lifecycle_status": p.lifecycle_status,
            "monitoring_status": p.monitoring_status,
            "variant_count": len(p.variants),
        }
        for p in items
    ]
    page = (offset // limit) + 1 if limit else 1
    return ApiSuccess(
        data=data,
        meta=ResponseMeta(page=page, page_size=limit, total=total),
    ).model_dump()


@router.get("/{product_id}")
async def get_product(product_id: int, session: DbSession) -> dict[str, Any]:
    """Get one logical product with variants."""

    stmt = (
        select(LogicalProduct)
        .options(selectinload(LogicalProduct.variants))
        .where(LogicalProduct.id == product_id)
    )
    result = await session.execute(stmt)
    product = result.scalar_one_or_none()
    if product is None:
        raise NotFoundError(detail={"product_id": product_id})
    data = {
        "id": product.id,
        "core_id": product.core_id,
        "canonical_name": product.canonical_name,
        "brand": product.brand,
        "family": product.family,
        "lifecycle_status": product.lifecycle_status,
        "monitoring_status": product.monitoring_status,
        "variants": [{"id": v.id, "variant_key": v.variant_key} for v in product.variants],
    }
    return ApiSuccess(data=data).model_dump()


@router.patch("/{product_id}")
async def patch_product(
    product_id: int, body: LifecycleUpdate, session: DbSession
) -> dict[str, Any]:
    """Update lifecycle or monitoring flags."""

    stmt = select(LogicalProduct).where(LogicalProduct.id == product_id)
    result = await session.execute(stmt)
    product = result.scalar_one_or_none()
    if product is None:
        raise NotFoundError(detail={"product_id": product_id})
    if body.lifecycle_status is not None:
        product.lifecycle_status = body.lifecycle_status
    if body.monitoring_status is not None:
        product.monitoring_status = body.monitoring_status
    await session.commit()
    return ApiSuccess(data={"id": product.id}).model_dump()
