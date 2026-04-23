"""Price history API."""

from typing import Any, List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select

from app.api.deps import DbSession, require_admin_token
from app.api.responses import ApiSuccess
from app.core.models.price_history import PriceHistory

router = APIRouter(dependencies=[Depends(require_admin_token)])


@router.get("/variants/{variant_id}")
async def price_history_for_variant(
    variant_id: int,
    session: DbSession,
    site_id: Optional[str] = Query(default=None),
    limit: int = Query(default=100, le=500),
) -> dict[str, Any]:
    """Return recent price points for a variant."""

    stmt = select(PriceHistory).where(PriceHistory.variant_id == variant_id)
    if site_id:
        stmt = stmt.where(PriceHistory.site_id == site_id)
    stmt = stmt.order_by(PriceHistory.time.desc()).limit(limit)
    rows: List[PriceHistory] = list((await session.execute(stmt)).scalars().all())
    data = [
        {
            "time": r.time.isoformat(),
            "site_id": r.site_id,
            "price": str(r.price),
            "currency": r.currency,
            "availability": r.availability,
            "stock_status": r.stock_status,
        }
        for r in rows
    ]
    return ApiSuccess(data=data).model_dump()
