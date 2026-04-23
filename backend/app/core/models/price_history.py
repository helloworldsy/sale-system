"""Time-series price snapshots."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, PrimaryKeyConstraint, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models.base import Base


class PriceHistory(Base):
    """One price observation for a variant at a site."""

    __tablename__ = "price_history"
    __table_args__ = (
        PrimaryKeyConstraint("time", "variant_id", "site_id", name="pk_price_history"),
    )

    time: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    variant_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("product_variants.id", ondelete="CASCADE"), primary_key=True
    )
    site_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    original_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    availability: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    stock_status: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    discount_info: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    raw_response: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    variant = relationship("ProductVariant", back_populates="price_points")
