"""Purchase order API."""

from decimal import Decimal
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.api.deps import DbSession, require_admin_token
from app.api.responses import ApiSuccess, ResponseMeta
from app.core.models.purchase_order import PurchaseOrder
from app.core.services.purchase_flow import create_purchase_order
from app.exceptions import NotFoundError

router = APIRouter(dependencies=[Depends(require_admin_token)])


class PurchaseCreate(BaseModel):
    """Create purchase order."""

    variant_id: int
    source_site: str = Field(max_length=50)
    quantity: int = Field(ge=1, le=9999)
    unit_cost_foreign: Decimal = Field(ge=0, decimal_places=2)
    foreign_currency: str = Field(default="USD", max_length=10)
    exchange_rate: Decimal = Field(gt=0)
    shipping_cost_cny: Decimal = Field(default=Decimal("0"), ge=0)
    tax_cost_cny: Decimal = Field(default=Decimal("0"), ge=0)
    other_cost_cny: Decimal = Field(default=Decimal("0"), ge=0)
    order_id_external: Optional[str] = Field(default=None, max_length=200)


@router.get("")
async def list_purchases(
    session: DbSession,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0),
) -> dict[str, Any]:
    """List recent purchase orders."""

    total = (await session.execute(select(func.count(PurchaseOrder.id)))).scalar() or 0
    stmt = select(PurchaseOrder).order_by(PurchaseOrder.id.desc()).limit(limit).offset(offset)
    rows: List[PurchaseOrder] = list((await session.execute(stmt)).scalars().all())
    data = [
        {
            "id": r.id,
            "variant_id": r.variant_id,
            "status": r.status,
            "quantity": r.quantity,
            "total_unit_cost_cny": str(r.total_unit_cost_cny) if r.total_unit_cost_cny else None,
        }
        for r in rows
    ]
    page = (offset // limit) + 1 if limit else 1
    return ApiSuccess(
        data=data,
        meta=ResponseMeta(page=page, page_size=limit, total=total),
    ).model_dump()


@router.post("")
async def create_purchase(body: PurchaseCreate, session: DbSession) -> dict[str, Any]:
    """Record a new purchase."""

    po = await create_purchase_order(
        session,
        variant_id=body.variant_id,
        source_site=body.source_site,
        quantity=body.quantity,
        unit_cost_foreign=body.unit_cost_foreign,
        foreign_currency=body.foreign_currency,
        exchange_rate=body.exchange_rate,
        shipping_cost_cny=body.shipping_cost_cny,
        tax_cost_cny=body.tax_cost_cny,
        other_cost_cny=body.other_cost_cny,
        order_id_external=body.order_id_external,
    )
    return ApiSuccess(data={"id": po.id}).model_dump()


@router.get("/{purchase_id}")
async def get_purchase(purchase_id: int, session: DbSession) -> dict[str, Any]:
    """Fetch purchase order."""

    po = await session.get(PurchaseOrder, purchase_id)
    if po is None:
        raise NotFoundError(detail={"purchase_id": purchase_id})
    data = {
        "id": po.id,
        "variant_id": po.variant_id,
        "status": po.status,
        "quantity": po.quantity,
        "unit_cost_foreign": str(po.unit_cost_foreign) if po.unit_cost_foreign else None,
        "foreign_currency": po.foreign_currency,
        "exchange_rate": str(po.exchange_rate) if po.exchange_rate else None,
        "total_unit_cost_cny": str(po.total_unit_cost_cny) if po.total_unit_cost_cny else None,
        "order_date": po.order_date.isoformat() if po.order_date else None,
    }
    return ApiSuccess(data=data).model_dump()
