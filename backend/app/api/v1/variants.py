"""Variant CRUD and URL ingest."""

from typing import Any, List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload
from starlette.responses import JSONResponse

from app.api.deps import DbSession, require_admin_token
from app.api.responses import ApiSuccess, ResponseMeta
from app.core.models.product_variant import ProductVariant
from app.core.services.variant_ingest import ingest_product_url
from app.exceptions import NotFoundError

router = APIRouter(dependencies=[Depends(require_admin_token)])


class IngestUrlBody(BaseModel):
    """Payload for monitoring a product URL."""

    url: HttpUrl
    site_id: Optional[str] = Field(default=None, max_length=20)
    skip_reachability_check: bool = False


@router.post("/ingest-url")
async def ingest_url(body: IngestUrlBody, session: DbSession) -> dict[str, Any]:
    """Add a product URL, parse, and persist variants."""

    summary = await ingest_product_url(
        session,
        str(body.url),
        site_id=body.site_id,
        skip_reachability_check=body.skip_reachability_check,
    )
    return ApiSuccess(data=summary).model_dump()


@router.get("")
async def list_variants(
    session: DbSession,
    active_only: bool = Query(default=True),
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0),
) -> dict[str, Any]:
    """List variants with pagination."""

    count_stmt = select(func.count(ProductVariant.id))
    if active_only:
        count_stmt = count_stmt.where(ProductVariant.is_active.is_(True))
    total = (await session.execute(count_stmt)).scalar() or 0

    stmt = select(ProductVariant).options(selectinload(ProductVariant.logical_product))
    if active_only:
        stmt = stmt.where(ProductVariant.is_active.is_(True))
    stmt = stmt.order_by(ProductVariant.id.desc()).limit(limit).offset(offset)
    rows: List[ProductVariant] = list((await session.execute(stmt)).scalars().all())
    data = [
        {
            "id": v.id,
            "logical_product_id": v.logical_product_id,
            "variant_key": v.variant_key,
            "current_best_price": str(v.current_best_price) if v.current_best_price else None,
            "current_best_site": v.current_best_site,
            "availability_status": v.availability_status,
            "next_check_at": v.next_check_at.isoformat() if v.next_check_at else None,
            "canonical_name": v.logical_product.canonical_name,
        }
        for v in rows
    ]
    page = (offset // limit) + 1 if limit else 1
    return ApiSuccess(
        data=data,
        meta=ResponseMeta(page=page, page_size=limit, total=total),
    ).model_dump()


@router.get("/{variant_id}")
async def get_variant(variant_id: int, session: DbSession) -> dict[str, Any]:
    """Get variant detail."""

    stmt = (
        select(ProductVariant)
        .options(
            selectinload(ProductVariant.logical_product),
            selectinload(ProductVariant.urls),
        )
        .where(ProductVariant.id == variant_id)
    )
    v = (await session.execute(stmt)).scalar_one_or_none()
    if v is None:
        raise NotFoundError(detail={"variant_id": variant_id})
    data = {
        "id": v.id,
        "logical_product_id": v.logical_product_id,
        "variant_key": v.variant_key,
        "current_best_price": str(v.current_best_price) if v.current_best_price else None,
        "site_mappings": v.site_mappings,
        "urls": [{"site_id": u.site_id, "url": u.url} for u in v.urls],
        "canonical_name": v.logical_product.canonical_name,
    }
    return ApiSuccess(data=data).model_dump()


@router.post("/{variant_id}/collect")
async def trigger_collect(variant_id: int, session: DbSession) -> JSONResponse:
    """Dispatch collection to Celery worker and return immediately."""

    variant = await session.get(ProductVariant, variant_id)
    if variant is None:
        raise NotFoundError(detail={"variant_id": variant_id})

    from worker.celery_app import celery_app

    task = celery_app.send_task(
        "tasks.collection.collect_variant",
        args=[variant_id],
    )
    return JSONResponse(
        status_code=202,
        content=ApiSuccess(
            data={"task_id": task.id, "variant_id": variant_id, "status": "dispatched"},
        ).model_dump(),
    )
