"""Product category tree."""

from typing import Any, Optional

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.models.base import Base, TimestampMixin


class Category(Base, TimestampMixin):
    """Hierarchical category with optional attribute definitions."""

    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    parent_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True
    )
    attributes_def: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)

    parent = relationship("Category", remote_side=[id], backref="children")
    logical_products = relationship("LogicalProduct", back_populates="category")
