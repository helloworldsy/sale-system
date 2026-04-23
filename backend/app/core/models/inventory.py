"""Inventory ledger per variant / PO."""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models.base import Base, TimestampMixin


class Inventory(Base, TimestampMixin):
    """Stock quantities linked to a purchase order batch."""

    __tablename__ = "inventory"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    variant_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("product_variants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    purchase_order_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("purchase_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="in_transit")
    quantity_initial: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    quantity_available: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    quantity_locked: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    quantity_sold: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    storage_location: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    received_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    variant = relationship("ProductVariant", back_populates="inventory_batches")
    purchase_order = relationship("PurchaseOrder", back_populates="inventory_rows")
    listings = relationship("ChannelListing", back_populates="inventory")
