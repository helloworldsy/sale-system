"""Entity resolution API."""

from typing import Any, List

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select

from app.api.deps import DbSession, require_admin_token
from app.api.responses import ApiSuccess
from app.core.models.entity_match import EntityMatchCandidate
from app.core.services.entity_resolution import (
    align_new_variant,
    merge_variants_to_logical,
    resolve_candidate,
    split_variant_to_new_logical,
)

router = APIRouter(dependencies=[Depends(require_admin_token)])


class MergeBody(BaseModel):
    """Merge variants onto target logical product."""

    variant_ids: List[int] = Field(..., min_length=1)
    target_logical_product_id: int


class SplitBody(BaseModel):
    """Split variant to new logical product."""

    new_canonical_name: str


class ResolveBody(BaseModel):
    """Resolve pending candidate."""

    accept: bool


@router.post("/variants/{variant_id}/align")
async def align_variant(variant_id: int, session: DbSession) -> dict[str, Any]:
    """Run matcher for a variant."""

    lp_id = await align_new_variant(session, variant_id)
    return ApiSuccess(data={"logical_product_id": lp_id}).model_dump()


@router.post("/merge")
async def merge_variants(body: MergeBody, session: DbSession) -> dict[str, Any]:
    """Force merge variants to a logical product."""

    await merge_variants_to_logical(session, body.variant_ids, body.target_logical_product_id)
    return ApiSuccess(data={"merged": True}).model_dump()


@router.post("/variants/{variant_id}/split")
async def split_variant(variant_id: int, body: SplitBody, session: DbSession) -> dict[str, Any]:
    """Detach variant into new logical product."""

    new_id = await split_variant_to_new_logical(session, variant_id, body.new_canonical_name)
    return ApiSuccess(data={"logical_product_id": new_id}).model_dump()


@router.get("/candidates")
async def list_candidates(session: DbSession) -> dict[str, Any]:
    """Pending match queue."""

    rows = list(
        (await session.execute(select(EntityMatchCandidate).where(EntityMatchCandidate.status == "pending")))
        .scalars()
        .all()
    )
    data = [
        {
            "id": r.id,
            "source_variant_id": r.source_variant_id,
            "target_logical_product_id": r.target_logical_product_id,
            "confidence_score": r.confidence_score,
            "match_tier": r.match_tier,
        }
        for r in rows
    ]
    return ApiSuccess(data=data).model_dump()


@router.post("/candidates/{candidate_id}/resolve")
async def resolve_match(candidate_id: int, body: ResolveBody, session: DbSession) -> dict[str, Any]:
    """Accept or reject candidate."""

    await resolve_candidate(session, candidate_id, body.accept)
    return ApiSuccess(data={"resolved": True}).model_dump()
