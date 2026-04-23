"""Product variant (size/color instance)."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models.base import Base, TimestampMixin


class ProductVariant(Base, TimestampMixin):
    """Specific SKU / variant under a logical product."""

    __tablename__ = "product_variants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    logical_product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("logical_products.id", ondelete="CASCADE"), nullable=False, index=True
    )
    variant_key: Mapped[str] = mapped_column(String(100), nullable=False)
    normalized_attributes: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    size_normalized: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    color_normalized: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    site_mappings: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    current_best_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    current_best_site: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    availability_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="unknown"
    )
    priority_score: Mapped[int] = mapped_column(Integer, nullable=False, default=50)
    check_interval_minutes: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    last_check_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    next_check_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), index=True)
    last_price_change_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    upc_ean: Mapped[Optional[str]] = mapped_column(String(32), nullable=True, index=True)
    manufacturer_sku: Mapped[Optional[str]] = mapped_column(String(64), nullable=True, index=True)

    logical_product = relationship("LogicalProduct", back_populates="variants")
    urls = relationship(
        "VariantUrl", back_populates="variant", cascade="all, delete-orphan"
    )
    price_points = relationship("PriceHistory", back_populates="variant")
    purchase_orders = relationship("PurchaseOrder", back_populates="variant")
    inventory_batches = relationship("Inventory", back_populates="variant")
    channel_listings = relationship("ChannelListing", back_populates="variant")
