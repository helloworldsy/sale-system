"""Overseas purchase orders."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models.base import Base, TimestampMixin


class PurchaseOrder(Base, TimestampMixin):
    """Purchase record for procurement and cost traceability."""

    __tablename__ = "purchase_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    variant_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("product_variants.id", ondelete="SET NULL"), nullable=False, index=True
    )
    source_site: Mapped[str] = mapped_column(String(20), nullable=False)
    order_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    order_id_external: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    unit_cost_foreign: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    foreign_currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    exchange_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 6), nullable=True)
    unit_cost_cny: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    shipping_cost_cny: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    tax_cost_cny: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    other_cost_cny: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    total_unit_cost_cny: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    cost_breakdown: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ordered")
    tracking_number: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    estimated_arrival: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    actual_arrival: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cost_locked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    variant = relationship("ProductVariant", back_populates="purchase_orders")
    inventory_rows = relationship("Inventory", back_populates="purchase_order")
