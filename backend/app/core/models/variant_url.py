"""Per-site URL attached to a variant."""

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models.base import Base, TimestampMixin


class VariantUrl(Base, TimestampMixin):
    """Monitored URL for a variant on a specific site."""

    __tablename__ = "variant_urls"
    __table_args__ = (UniqueConstraint("site_id", "url", name="uq_variant_urls_site_url"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    variant_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("product_variants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    site_id: Mapped[str] = mapped_column(
        String(20), ForeignKey("sites.id", ondelete="CASCADE"), nullable=False, index=True
    )
    url: Mapped[str] = mapped_column(String(2000), nullable=False)
    site_sku: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    last_checked_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_status: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)

    variant = relationship("ProductVariant", back_populates="urls")
    site = relationship("Site", back_populates="variant_urls")
