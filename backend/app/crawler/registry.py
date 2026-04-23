"""Resolve adapter from site id or URL host."""

from typing import Type
from urllib.parse import urlparse

from app.crawler.adapters.backcountry import BackcountryAdapter
from app.crawler.adapters.base import BaseSiteAdapter
from app.crawler.adapters.generic import GenericAdapter
from app.crawler.adapters.rei import ReiAdapter

_ADAPTER_BY_SITE: dict[str, Type[BaseSiteAdapter]] = {
    "rei": ReiAdapter,
    "backcountry": BackcountryAdapter,
    "generic": GenericAdapter,
}


def get_adapter_class_for_site(site_id: str) -> Type[BaseSiteAdapter]:
    """Return adapter class registered for site id."""

    if site_id in _ADAPTER_BY_SITE:
        return _ADAPTER_BY_SITE[site_id]
    return GenericAdapter


def infer_site_id_from_url(url: str) -> str:
    """Map hostname to configured site id when possible."""

    host = urlparse(url).netloc.lower()
    if "rei.com" in host:
        return "rei"
    if "backcountry.com" in host:
        return "backcountry"
    return "generic"
