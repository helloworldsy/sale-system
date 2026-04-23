"""Extract Product data from JSON-LD scripts."""

import json
import re
from decimal import Decimal
from typing import Any, Iterator, Optional

from bs4 import BeautifulSoup

from app.crawler.parsers.price_normalizer import parse_price
from app.crawler.types import NormalizedVariant, ParsedPage


def _iter_jsonld_objects(data: Any) -> Iterator[dict[str, Any]]:
    if isinstance(data, dict):
        yield data
        for v in data.values():
            yield from _iter_jsonld_objects(v)
    elif isinstance(data, list):
        for item in data:
            yield from _iter_jsonld_objects(item)


def _as_offers(offers: Any) -> list[dict[str, Any]]:
    if offers is None:
        return []
    if isinstance(offers, list):
        return [o for o in offers if isinstance(o, dict)]
    if isinstance(offers, dict):
        return [offers]
    return []


def extract_product_from_html(html: str, default_currency: str = "USD") -> Optional[ParsedPage]:
    """Parse first Product JSON-LD block on page."""

    soup = BeautifulSoup(html, "lxml")
    for script in soup.find_all("script", type="application/ld+json"):
        raw = script.string
        if not raw:
            continue
        text = raw.strip()
        if not text:
            continue
        try:
            payload = json.loads(text)
        except json.JSONDecodeError:
            continue
        for node in _iter_jsonld_objects(payload):
            types = node.get("@type")
            type_names: list[str] = []
            if isinstance(types, str):
                type_names = [types]
            elif isinstance(types, list):
                type_names = [str(t) for t in types]
            if "Product" not in type_names:
                continue
            name = str(node.get("name") or node.get("title") or "Unknown product")
            brand = ""
            brand_obj = node.get("brand")
            if isinstance(brand_obj, dict):
                brand = str(brand_obj.get("name") or "")
            elif isinstance(brand_obj, str):
                brand = brand_obj
            image = node.get("image")
            primary_image: Optional[str] = None
            if isinstance(image, str):
                primary_image = image
            elif isinstance(image, list) and image:
                primary_image = str(image[0])
            offers_list = _as_offers(node.get("offers"))
            variants: list[NormalizedVariant] = []
            if not offers_list:
                continue
            for offer in offers_list:
                price_raw = offer.get("price") or offer.get("lowPrice")
                currency = str(offer.get("priceCurrency") or default_currency)
                price_dec: Optional[Decimal] = None
                if isinstance(price_raw, (int, float)):
                    price_dec = Decimal(str(price_raw))
                elif isinstance(price_raw, str):
                    price_dec = parse_price(price_raw)
                if price_dec is None:
                    continue
                avail = str(offer.get("availability", "") or "")
                if "OutOfStock" in avail or "SoldOut" in avail:
                    availability = False
                elif "InStock" in avail or "LimitedAvailability" in avail or not avail:
                    availability = True
                else:
                    availability = False
                stock_status = "in_stock" if availability else "out_of_stock"
                sku = offer.get("sku") or node.get("sku")
                variants.append(
                    NormalizedVariant(
                        site_sku=str(sku) if sku else None,
                        title=name,
                        price=price_dec,
                        currency=currency,
                        availability=availability,
                        stock_status=stock_status,
                        original_price=None,
                        normalized_attributes={"json_ld_offer": True},
                        primary_image_url=primary_image,
                        raw={"offer": offer},
                    )
                )
            if not variants:
                continue
            return ParsedPage(
                canonical_name=name,
                brand=brand or "unknown",
                variants=variants,
                category_hint=None,
            )
    return None


def guess_brand_from_url(url: str) -> str:
    """Very small heuristic for display."""

    host = re.sub(r"^https?://", "", url).split("/")[0].lower()
    if "rei.com" in host:
        return "REI"
    if "backcountry.com" in host:
        return "Backcountry"
    return "unknown"
