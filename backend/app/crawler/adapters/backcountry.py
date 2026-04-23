"""Backcountry product page adapter."""

from app.crawler.adapters.base import BaseSiteAdapter
from app.crawler.parsers.jsonld_extractor import extract_product_from_html
from app.crawler.types import ParsedPage, RequestConfig, StrategyType


class BackcountryAdapter(BaseSiteAdapter):
    """Backcountry static HTML adapter."""

    site_id = "backcountry"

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
            raise ValueError(f"Backcountry HTTP {status_code}")
        parsed = extract_product_from_html(body, default_currency="USD")
        if parsed is None:
            raise ValueError("Backcountry: could not parse Product JSON-LD")
        return parsed
