"""Generic adapter: JSON-LD only, for unknown hosts."""

from urllib.parse import urlparse

from app.crawler.adapters.base import BaseSiteAdapter
from app.crawler.parsers.jsonld_extractor import extract_product_from_html, guess_brand_from_url
from app.crawler.types import NormalizedVariant, ParsedPage, RequestConfig, StrategyType


class GenericAdapter(BaseSiteAdapter):
    """Fallback parser using JSON-LD Product."""

    site_id = "generic"

    def detect_strategy(self, url: str) -> StrategyType:
        return StrategyType.STATIC

    def build_request(self, url: str, strategy: StrategyType) -> RequestConfig:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (compatible; OutdoorResellerBot/0.1; +https://example.local)"
            ),
        }
        return RequestConfig(url=url, headers=headers, timeout_seconds=45.0)

    def parse_response(
        self, url: str, status_code: int, body: str, strategy: StrategyType
    ) -> ParsedPage:
        if status_code >= 400:
            raise ValueError(f"Generic HTTP {status_code}")
        parsed = extract_product_from_html(body)
        if parsed is not None:
            brand = parsed.brand if parsed.brand != "unknown" else guess_brand_from_url(url)
            return ParsedPage(
                canonical_name=parsed.canonical_name,
                brand=brand,
                variants=parsed.variants,
                category_hint=parsed.category_hint,
            )
        host = urlparse(url).netloc
        placeholder = NormalizedVariant(
            site_sku=None,
            title=f"Unparsed product ({host})",
            price=0,
            currency="USD",
            availability=False,
            stock_status="unknown",
            original_price=None,
            normalized_attributes={},
            primary_image_url=None,
            raw={"note": "parse_failed"},
        )
        return ParsedPage(
            canonical_name=placeholder.title,
            brand=guess_brand_from_url(url),
            variants=[placeholder],
        )
