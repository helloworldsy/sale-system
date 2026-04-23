"""Site configuration API."""

from typing import Any, List

from fastapi import APIRouter, Depends
from sqlalchemy import select

from app.api.deps import DbSession, require_admin_token
from app.api.responses import ApiSuccess
from app.core.models.site import Site

router = APIRouter(dependencies=[Depends(require_admin_token)])


@router.get("")
async def list_sites(session: DbSession) -> dict[str, Any]:
    """List configured retail sites."""

    result = await session.execute(select(Site).order_by(Site.id))
    sites: List[Site] = list(result.scalars().all())
    data = [
        {
            "id": s.id,
            "name": s.name,
            "domain": s.domain,
            "is_active": s.is_active,
            "health_score": s.health_score,
            "adapter_class": s.adapter_class,
        }
        for s in sites
    ]
    return ApiSuccess(data=data).model_dump()
