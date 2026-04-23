"""Site configuration."""

from datetime import datetime
from typing import Any, Optional

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models.base import Base, TimestampMixin


class Site(Base, TimestampMixin):
    """Retail site adapter configuration."""

    __tablename__ = "sites"

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    domain: Mapped[str] = mapped_column(String(100), nullable=False)
    base_url: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")
    timezone: Mapped[str] = mapped_column(String(50), nullable=False, default="UTC")
    adapter_class: Mapped[str] = mapped_column(String(100), nullable=False)
    request_config: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    anti_detection_config: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    rate_limits: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    health_score: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    last_success_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))

    variant_urls = relationship("VariantUrl", back_populates="site")
