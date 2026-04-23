"""Logical product (cross-site identity)."""

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models.base import Base, TimestampMixin


class LogicalProduct(Base, TimestampMixin):
    """Canonical product identity across retailers."""

    __tablename__ = "logical_products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    core_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    canonical_name: Mapped[str] = mapped_column(String(255), nullable=False)
    brand: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    family: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    generation: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    variant_type: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    category_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True
    )
    attributes_schema: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    primary_image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    metadata_: Mapped[dict[str, Any]] = mapped_column("metadata", JSONB, nullable=False, default=dict)
    first_seen_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    last_synced_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    monitoring_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="active"
    )
    lifecycle_status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="monitoring"
    )

    category = relationship("Category", back_populates="logical_products")
    variants = relationship(
        "ProductVariant", back_populates="logical_product", cascade="all, delete-orphan"
    )
