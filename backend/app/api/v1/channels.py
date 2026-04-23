"""Channel listings and Xianyu content packages."""

from decimal import Decimal
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from app.api.deps import DbSession, require_admin_token
from app.api.responses import ApiSuccess, ResponseMeta
from app.channels.xianyu_content import (
    build_xianyu_package,
    package_to_json_dict,
    package_to_markdown,
)
from app.core.models.channel_listing import ChannelListing
from app.core.models.inventory import Inventory
from app.core.models.product_variant import ProductVariant
from app.core.models.purchase_order import PurchaseOrder
from app.exceptions import NotFoundError, ValidationError

router = APIRouter(dependencies=[Depends(require_admin_token)])


class XianyuPackageBody(BaseModel):
    """Generate listing content."""

    variant_id: int
    template: str = Field(default="professional")
    total_cost_cny: Optional[Decimal] = None


class ListingCreate(BaseModel):
    """Persist a draft listing."""

    variant_id: int
    inventory_id: Optional[int] = None
    channel_type: str = "xianyu"
    channel_account: str = "default"
    publish_data: dict[str, Any] = Field(default_factory=dict)
    listed_price: Optional[Decimal] = None
    floor_price: Optional[Decimal] = None


class ExternalIdBody(BaseModel):
    """Backfill channel item id after manual publish."""

    external_item_id: str


@router.post("/xianyu/package")
async def generate_xianyu_package(body: XianyuPackageBody, session: DbSession) -> dict[str, Any]:
    """Build title/description/tags for manual Xianyu publish."""

    stmt = (
        select(ProductVariant)
        .options(selectinload(ProductVariant.logical_product))
        .where(ProductVariant.id == body.variant_id)
    )
    variant = (await session.execute(stmt)).scalar_one_or_none()
    if variant is None:
        raise NotFoundError(detail={"variant_id": body.variant_id})
    logical = variant.logical_product
    size_hint = variant.size_normalized or variant.normalized_attributes.get("size")
    color_hint = variant.color_normalized or variant.normalized_attributes.get("color")
    total_cost = body.total_cost_cny
    if total_cost is None:
        po_stmt = (
            select(PurchaseOrder)
            .where(PurchaseOrder.variant_id == variant.id)
            .order_by(PurchaseOrder.id.desc())
            .limit(1)
        )
        po = (await session.execute(po_stmt)).scalar_one_or_none()
        if po and po.total_unit_cost_cny:
            total_cost = po.total_unit_cost_cny
    pkg = build_xianyu_package(
        brand=logical.brand,
        canonical_name=logical.canonical_name,
        size_hint=str(size_hint) if size_hint else None,
        color_hint=str(color_hint) if color_hint else None,
        primary_image_url=logical.primary_image_url,
        total_cost_cny=total_cost,
        template=body.template,
    )
    data = {
        "markdown": package_to_markdown(pkg),
        "json": package_to_json_dict(pkg),
    }
    return ApiSuccess(data=data).model_dump()


@router.post("/listings")
async def create_listing(body: ListingCreate, session: DbSession) -> dict[str, Any]:
    """Create draft listing row."""

    variant = await session.get(ProductVariant, body.variant_id)
    if variant is None:
        raise NotFoundError(detail={"variant_id": body.variant_id})
    if body.inventory_id is not None:
        inv = await session.get(Inventory, body.inventory_id)
        if inv is None or inv.variant_id != body.variant_id:
            raise ValidationError(message="inventory_id does not belong to variant")
    listing = ChannelListing(
        variant_id=body.variant_id,
        inventory_id=body.inventory_id,
        channel_type=body.channel_type,
        channel_account=body.channel_account,
        listing_status="draft",
        publish_data=body.publish_data,
        listed_price=body.listed_price,
        floor_price=body.floor_price,
    )
    session.add(listing)
    await session.commit()
    await session.refresh(listing)
    return ApiSuccess(data={"id": listing.id}).model_dump()


@router.get("/listings")
async def list_listings(
    session: DbSession,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0),
) -> dict[str, Any]:
    """List channel listings."""

    total = (await session.execute(select(func.count(ChannelListing.id)))).scalar() or 0
    stmt = select(ChannelListing).order_by(ChannelListing.id.desc()).limit(limit).offset(offset)
    rows: List[ChannelListing] = list((await session.execute(stmt)).scalars().all())
    data = [
        {
            "id": r.id,
            "variant_id": r.variant_id,
            "channel_type": r.channel_type,
            "listing_status": r.listing_status,
            "external_item_id": r.external_item_id,
        }
        for r in rows
    ]
    page = (offset // limit) + 1 if limit else 1
    return ApiSuccess(
        data=data,
        meta=ResponseMeta(page=page, page_size=limit, total=total),
    ).model_dump()


@router.patch("/listings/{listing_id}/external")
async def patch_external_id(
    listing_id: int, body: ExternalIdBody, session: DbSession
) -> dict[str, Any]:
    """Attach marketplace item id after manual publish."""

    listing = await session.get(ChannelListing, listing_id)
    if listing is None:
        raise NotFoundError(detail={"listing_id": listing_id})
    listing.external_item_id = body.external_item_id
    listing.listing_status = "published"
    await session.commit()
    return ApiSuccess(data={"id": listing.id}).model_dump()
