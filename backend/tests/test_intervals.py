"""Scheduler interval logic."""

from datetime import datetime, timezone

from app.core.models.product_variant import ProductVariant
from app.scheduler.intervals import calculate_next_interval_minutes, compute_next_check_at


def test_priority_shortens_interval() -> None:
    low = ProductVariant(
        logical_product_id=1,
        variant_key="k",
        normalized_attributes={},
        site_mappings={},
        availability_status="in_stock",
        priority_score=10,
        check_interval_minutes=60,
        is_active=True,
    )
    high = ProductVariant(
        logical_product_id=1,
        variant_key="k",
        normalized_attributes={},
        site_mappings={},
        availability_status="in_stock",
        priority_score=90,
        check_interval_minutes=60,
        is_active=True,
    )
    assert calculate_next_interval_minutes(high) <= calculate_next_interval_minutes(low)


def test_next_check_is_future() -> None:
    variant = ProductVariant(
        logical_product_id=1,
        variant_key="k",
        normalized_attributes={},
        site_mappings={},
        availability_status="in_stock",
        priority_score=50,
        check_interval_minutes=60,
        is_active=True,
    )
    now = datetime.now(timezone.utc)
    nxt = compute_next_check_at(variant, from_time=now)
    assert nxt > now
