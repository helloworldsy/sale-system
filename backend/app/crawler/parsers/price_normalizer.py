"""Normalize price strings to Decimal."""

from decimal import Decimal, InvalidOperation
from typing import Optional
import re


_PRICE_RE = re.compile(r"[\d.,]+")


def parse_price(value: Optional[str]) -> Optional[Decimal]:
    """Extract a decimal price from messy text."""

    if value is None:
        return None
    text = value.strip()
    if not text:
        return None
    match = _PRICE_RE.search(text.replace(",", ""))
    if not match:
        return None
    try:
        return Decimal(match.group(0).replace(",", ""))
    except InvalidOperation:
        return None
