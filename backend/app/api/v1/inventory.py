"""Inventory API."""

from decimal import Decimal
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import DbSession, require_admin_token
from app.api.responses import ApiSuccess, ResponseMeta
from app.core.models.inventory import Inventory
from app.core.services.purchase_flow import (
    mark_inventory_arrived,
    record_sale,
    release_listing_stock,
    lock_listing_stock,
)

router = APIRouter(dependencies=[Depends(require_admin_token)])


class ArriveBody(BaseModel):
    """Actual landed costs."""

    actual_shipping_cny: Optional[Decimal] = None
    actual_tax_cny: Optional[Decimal] = None


class LockBody(BaseModel):
    """Lock stock for listing."""

    quantity: int = Field(ge=1)


@router.get("")
async def list_inventory(
    session: DbSession,
    limit: int = Query(default=100, le=200),
    offset: int = Query(default=0),
) -> dict[str, Any]:
    """List inventory rows."""

    total = (await session.execute(select(func.count(Inventory.id)))).scalar() or 0
    stmt = (
        select(Inventory)
        .options(selectinload(Inventory.variant))
        .order_by(Inventory.id.desc())
        .limit(limit)
        .offset(offset)
    )
    rows: List[Inventory] = list((await session.execute(stmt)).scalars().all())
    data = [
        {
            "id": r.id,
            "variant_id": r.variant_id,
            "purchase_order_id": r.purchase_order_id,
            "status": r.status,
            "quantity_available": r.quantity_available,
            "quantity_locked": r.quantity_locked,
            "quantity_sold": r.quantity_sold,
        }
        for r in rows
    ]
    page = (offset // limit) + 1 if limit else 1
    return ApiSuccess(
        data=data,
        meta=ResponseMeta(page=page, page_size=limit, total=total),
    ).model_dump()


@router.post("/{inventory_id}/arrive")
async def arrive_inventory(inventory_id: int, body: ArriveBody, session: DbSession) -> dict[str, Any]:
    """Mark inbound stock as available."""

    inv = await mark_inventory_arrived(
        session,
        inventory_id,
        actual_shipping_cny=body.actual_shipping_cny,
        actual_tax_cny=body.actual_tax_cny,
    )
    return ApiSuccess(data={"id": inv.id, "status": inv.status}).model_dump()


@router.post("/{inventory_id}/lock")
async def lock_stock(inventory_id: int, body: LockBody, session: DbSession) -> dict[str, Any]:
    """Reserve stock for listing."""

    await lock_listing_stock(session, inventory_id, body.quantity)
    return ApiSuccess(data={"locked": True}).model_dump()


@router.post("/{inventory_id}/release")
async def release_stock(inventory_id: int, body: LockBody, session: DbSession) -> dict[str, Any]:
    """Release locked stock."""

    await release_listing_stock(session, inventory_id, body.quantity)
    return ApiSuccess(data={"released": True}).model_dump()


@router.post("/{inventory_id}/sell")
async def sell_stock(inventory_id: int, body: LockBody, session: DbSession) -> dict[str, Any]:
    """Record sale from locked pool."""

    await record_sale(session, inventory_id, body.quantity)
    return ApiSuccess(data={"sold": True}).model_dump()
