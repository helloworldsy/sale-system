"""Unit tests for cost allocation logic."""

from decimal import Decimal

import pytest

from app.core.services.cost_allocation import allocate_by_weight, compute_unit_cost_cny


def test_compute_unit_cost_basic() -> None:
    result = compute_unit_cost_cny(
        unit_cost_foreign=Decimal("100"),
        exchange_rate=Decimal("7.25"),
        allocated_shipping=Decimal("50"),
        allocated_tax=Decimal("20"),
        allocated_other=Decimal("0"),
        quantity=2,
    )
    expected = (Decimal("100") * Decimal("7.25") + Decimal("70") / 2).quantize(Decimal("0.01"))
    assert result == expected


def test_compute_unit_cost_zero_quantity_raises() -> None:
    with pytest.raises(ValueError, match="quantity must be positive"):
        compute_unit_cost_cny(
            Decimal("100"), Decimal("7"), Decimal("0"), Decimal("0"), Decimal("0"), 0
        )


def test_allocate_by_weight_proportional() -> None:
    weights = [Decimal("2"), Decimal("3"), Decimal("5")]
    total = Decimal("100")
    result = allocate_by_weight(weights, total)
    assert len(result) == 3
    assert sum(result) == total
    assert result[0] == Decimal("20.00")
    assert result[1] == Decimal("30.00")


def test_allocate_by_weight_empty() -> None:
    assert allocate_by_weight([], Decimal("50")) == []


def test_allocate_by_weight_equal_when_zero_weights() -> None:
    result = allocate_by_weight([Decimal("0"), Decimal("0")], Decimal("100"))
    assert len(result) == 2
    assert all(r == Decimal("50.00") for r in result)
