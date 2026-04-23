"""Manual exchange rate management."""

from datetime import date
from decimal import Decimal
from typing import Any, List

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.api.deps import DbSession, require_admin_token
from app.api.responses import ApiSuccess, ResponseMeta
from app.core.models.exchange_rate import ExchangeRate

router = APIRouter(dependencies=[Depends(require_admin_token)])


class RateCreate(BaseModel):
    """Upsert a daily FX rate."""

    rate_date: date
    base_currency: str = Field(max_length=10)
    quote_currency: str = Field(default="CNY", max_length=10)
    rate: Decimal = Field(gt=0)
    source: str = Field(default="manual", max_length=50)


@router.get("")
async def list_rates(
    session: DbSession,
    limit: int = Query(default=90, le=365),
    offset: int = Query(default=0),
) -> dict[str, Any]:
    """Recent exchange rates."""

    total = (await session.execute(select(func.count(ExchangeRate.id)))).scalar() or 0
    stmt = select(ExchangeRate).order_by(ExchangeRate.rate_date.desc()).limit(limit).offset(offset)
    rows: List[ExchangeRate] = list((await session.execute(stmt)).scalars().all())
    data = [
        {
            "id": r.id,
            "rate_date": r.rate_date.isoformat(),
            "base_currency": r.base_currency,
            "quote_currency": r.quote_currency,
            "rate": str(r.rate),
            "source": r.source,
        }
        for r in rows
    ]
    page = (offset // limit) + 1 if limit else 1
    return ApiSuccess(
        data=data,
        meta=ResponseMeta(page=page, page_size=limit, total=total),
    ).model_dump()


@router.post("")
async def upsert_rate(body: RateCreate, session: DbSession) -> dict[str, Any]:
    """Create or replace rate for date + base currency."""

    stmt = select(ExchangeRate).where(
        ExchangeRate.rate_date == body.rate_date,
        ExchangeRate.base_currency == body.base_currency,
    )
    existing = (await session.execute(stmt)).scalar_one_or_none()
    if existing:
        existing.rate = body.rate
        existing.quote_currency = body.quote_currency
        existing.source = body.source
    else:
        session.add(
            ExchangeRate(
                rate_date=body.rate_date,
                base_currency=body.base_currency,
                quote_currency=body.quote_currency,
                rate=body.rate,
                source=body.source,
            )
        )
    await session.commit()
    return ApiSuccess(data={"saved": True}).model_dump()
