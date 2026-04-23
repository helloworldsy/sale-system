"""Shared types for crawlers."""

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Any, Optional


class StrategyType(str, Enum):
    """Collection strategy for a URL."""

    API = "api"
    STATIC = "static"
    BROWSER = "browser"


@dataclass
class RequestConfig:
    """HTTP request parameters."""

    url: str
    headers: dict[str, str] = field(default_factory=dict)
    proxy: Optional[str] = None
    timeout_seconds: float = 30.0


@dataclass
class NormalizedVariant:
    """Unified variant row after adapter normalization."""

    site_sku: Optional[str]
    title: str
    price: Decimal
    currency: str
    availability: bool
    stock_status: str
    original_price: Optional[Decimal]
    normalized_attributes: dict[str, Any]
    primary_image_url: Optional[str]
    upc_ean: Optional[str] = None
    manufacturer_sku: Optional[str] = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class ParsedPage:
    """Product-level parse result."""

    canonical_name: str
    brand: str
    variants: list[NormalizedVariant]
    category_hint: Optional[str] = None
