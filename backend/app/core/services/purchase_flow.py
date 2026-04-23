"""Purchase orders and inventory intake."""

from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.models.inventory import Inventory
from app.core.models.purchase_order import PurchaseOrder
from app.core.services.cost_allocation import compute_unit_cost_cny
from app.exceptions import NotFoundError, ValidationError


async def create_purchase_order(
    session: AsyncSession,
    *,
    variant_id: int,
    source_site: str,
    quantity: int,
    unit_cost_foreign: Decimal,
    foreign_currency: str,
    exchange_rate: Decimal,
    shipping_cost_cny: Decimal = Decimal("0"),
    tax_cost_cny: Decimal = Decimal("0"),
    other_cost_cny: Decimal = Decimal("0"),
    order_id_external: Optional[str] = None,
    status: str = "ordered",
) -> PurchaseOrder:
    """Create PO with computed CNY unit cost."""

    if quantity <= 0:
        raise ValidationError(message="quantity must be positive")
    total_unit = compute_unit_cost_cny(
        unit_cost_foreign,
        exchange_rate,
        shipping_cost_cny,
        tax_cost_cny,
        other_cost_cny,
        quantity,
    )
    po = PurchaseOrder(
        variant_id=variant_id,
        source_site=source_site,
        order_date=date.today(),
        order_id_external=order_id_external,
        quantity=quantity,
        unit_cost_foreign=unit_cost_foreign,
        foreign_currency=foreign_currency,
        exchange_rate=exchange_rate,
        unit_cost_cny=unit_cost_foreign * exchange_rate,
        shipping_cost_cny=shipping_cost_cny,
        tax_cost_cny=tax_cost_cny,
        other_cost_cny=other_cost_cny,
        total_unit_cost_cny=total_unit,
        cost_breakdown={},
        status=status,
    )
    session.add(po)
    await session.flush()

    inv = Inventory(
        variant_id=variant_id,
        purchase_order_id=po.id,
        status="in_transit",
        quantity_initial=quantity,
        quantity_available=0,
        quantity_locked=0,
        quantity_sold=0,
    )
    session.add(inv)
    await session.commit()
    await session.refresh(po)
    return po


async def mark_inventory_arrived(
    session: AsyncSession,
    inventory_id: int,
    *,
    actual_shipping_cny: Optional[Decimal] = None,
    actual_tax_cny: Optional[Decimal] = None,
) -> Inventory:
    """Move inventory to in_stock and optionally lock final costs on PO."""

    inv = await session.get(Inventory, inventory_id)
    if inv is None:
        raise NotFoundError(detail={"inventory_id": inventory_id})
    po = await session.get(PurchaseOrder, inv.purchase_order_id)
    if po is None:
        raise NotFoundError(detail={"purchase_order_id": inv.purchase_order_id})

    if actual_shipping_cny is not None:
        po.shipping_cost_cny = actual_shipping_cny
    if actual_tax_cny is not None:
        po.tax_cost_cny = actual_tax_cny
    if po.unit_cost_foreign and po.exchange_rate:
        po.total_unit_cost_cny = compute_unit_cost_cny(
            po.unit_cost_foreign,
            po.exchange_rate,
            po.shipping_cost_cny or Decimal("0"),
            po.tax_cost_cny or Decimal("0"),
            po.other_cost_cny or Decimal("0"),
            max(po.quantity, 1),
        )
    po.cost_locked_at = datetime.now(timezone.utc)
    inv.status = "in_stock"
    inv.quantity_available = inv.quantity_initial
    inv.received_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(inv)
    return inv


async def lock_listing_stock(
    session: AsyncSession,
    inventory_id: int,
    quantity: int,
) -> None:
    """Reserve stock for a channel listing."""

    inv = await session.get(Inventory, inventory_id)
    if inv is None:
        raise NotFoundError(detail={"inventory_id": inventory_id})
    if inv.quantity_available < quantity:
        raise ValidationError(message="Insufficient available stock")
    inv.quantity_available -= quantity
    inv.quantity_locked += quantity
    await session.commit()


async def release_listing_stock(
    session: AsyncSession,
    inventory_id: int,
    quantity: int,
) -> None:
    """Return locked stock to available."""

    inv = await session.get(Inventory, inventory_id)
    if inv is None:
        raise NotFoundError(detail={"inventory_id": inventory_id})
    if inv.quantity_locked < quantity:
        raise ValidationError(message="Insufficient locked stock")
    inv.quantity_locked -= quantity
    inv.quantity_available += quantity
    await session.commit()


async def record_sale(
    session: AsyncSession,
    inventory_id: int,
    quantity: int,
) -> None:
    """Move locked units to sold."""

    inv = await session.get(Inventory, inventory_id)
    if inv is None:
        raise NotFoundError(detail={"inventory_id": inventory_id})
    if inv.quantity_locked < quantity:
        raise ValidationError(message="Insufficient locked stock for sale")
    inv.quantity_locked -= quantity
    inv.quantity_sold += quantity
    await session.commit()
