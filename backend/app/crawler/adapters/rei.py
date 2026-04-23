"""REI product page adapter (JSON-LD first)."""

from app.crawler.adapters.base import BaseSiteAdapter
from app.crawler.parsers.jsonld_extractor import extract_product_from_html
from app.crawler.types import ParsedPage, RequestConfig, StrategyType


class ReiAdapter(BaseSiteAdapter):
    """REI static HTML adapter."""

    site_id = "rei"

    def detect_strategy(self, url: str) -> StrategyType:
        return StrategyType.STATIC

    def build_request(self, url: str, strategy: StrategyType) -> RequestConfig:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
            ),
            "Accept-Language": "en-US,en;q=0.9",
        }
        return RequestConfig(url=url, headers=headers, timeout_seconds=45.0)

    def parse_response(
        self, url: str, status_code: int, body: str, strategy: StrategyType
    ) -> ParsedPage:
        if status_code >= 400:
            raise ValueError(f"REI HTTP {status_code}")
        parsed = extract_product_from_html(body, default_currency="USD")
        if parsed is None:
            raise ValueError("REI: could not parse Product JSON-LD")
        if not parsed.brand or parsed.brand == "unknown":
            parsed = ParsedPage(
                canonical_name=parsed.canonical_name,
                brand="REI",
                variants=parsed.variants,
                category_hint=parsed.category_hint,
            )
        return parsed
