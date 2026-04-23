"""Base adapter interface."""

from abc import ABC, abstractmethod
from typing import Optional

from app.crawler.types import NormalizedVariant, ParsedPage, RequestConfig, StrategyType


class BaseSiteAdapter(ABC):
    """Contract for per-site parsers."""

    site_id: str

    @abstractmethod
    def detect_strategy(self, url: str) -> StrategyType:
        """Pick collection strategy for URL."""

    @abstractmethod
    def build_request(self, url: str, strategy: StrategyType) -> RequestConfig:
        """Build HTTP request for static/API fetch."""

    @abstractmethod
    def parse_response(
        self, url: str, status_code: int, body: str, strategy: StrategyType
    ) -> ParsedPage:
        """Parse HTML/JSON body into structured product data."""

    def extract_pagination(self, parsed: ParsedPage) -> Optional[str]:
        """Optional next page URL for search results."""

        return None

    def normalize_variant(self, variant: NormalizedVariant) -> NormalizedVariant:
        """Hook for site-specific cleanup."""

        return variant
