"""Dynamic monitoring interval with jitter (§7.3 simplified)."""

import random
from datetime import datetime, timedelta, timezone
from typing import Optional

from app.core.models.product_variant import ProductVariant


def calculate_next_interval_minutes(variant: ProductVariant, promotion_mode: bool = False) -> int:
    """Compute next check interval in minutes."""

    base = 60
    if variant.priority_score > 80:
        base = 10
    elif variant.priority_score > 50:
        base = 30

    if variant.availability_status == "low_stock":
        base = max(5, int(base * 0.7))
    if variant.availability_status == "out_of_stock":
        base = int(base * 2)

    if promotion_mode:
        base = max(5, int(base * 0.3))

    jitter = random.uniform(0.8, 1.2)
    minutes = int(max(5, min(base * jitter, 360)))
    return minutes


def compute_next_check_at(
    variant: ProductVariant,
    from_time: Optional[datetime] = None,
    promotion_mode: bool = False,
) -> datetime:
    """Return UTC timestamp for next collection."""

    start = from_time or datetime.now(timezone.utc)
    delta = timedelta(minutes=calculate_next_interval_minutes(variant, promotion_mode))
    return start + delta
