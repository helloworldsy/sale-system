"""Channel listing (e.g. Xianyu)."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models.base import Base, TimestampMixin


class ChannelListing(Base, TimestampMixin):
    """Listing metadata and publish payload for a sales channel."""

    __tablename__ = "channel_listings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    variant_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("product_variants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    inventory_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("inventory.id", ondelete="SET NULL"), nullable=True
    )
    channel_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    channel_account: Mapped[str] = mapped_column(String(50), nullable=False, default="default")
    external_item_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    listing_status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    publish_data: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    listed_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    floor_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    ended_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    stats_snapshot: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    last_synced_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    variant = relationship("ProductVariant", back_populates="channel_listings")
    inventory = relationship("Inventory", back_populates="listings")
