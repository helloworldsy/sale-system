"""System health and diagnostics."""

from typing import Any

from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import DbSession
from app.api.responses import ApiSuccess

router = APIRouter()


@router.get("/health")
async def health(session: DbSession) -> dict[str, Any]:
    """Database connectivity check."""

    await session.execute(text("SELECT 1"))
    payload = ApiSuccess(data={"database": "ok"})
    return payload.model_dump()
