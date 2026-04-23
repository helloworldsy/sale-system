"""Allocate batch shipping/tax across line items."""

from decimal import Decimal
from typing import Iterable, List


def allocate_by_weight(
    line_weights: List[Decimal],
    total_amount: Decimal,
) -> List[Decimal]:
    """Proportional allocation by weight; last line absorbs rounding remainder."""

    if not line_weights:
        return []
    total_w = sum(line_weights, start=Decimal("0"))
    if total_w <= 0:
        n = len(line_weights)
        share = (total_amount / Decimal(n)).quantize(Decimal("0.01")) if n else Decimal("0")
        return [share] * n
    raw = [(w / total_w) * total_amount for w in line_weights]
    rounded = [r.quantize(Decimal("0.01")) for r in raw]
    diff = total_amount - sum(rounded, start=Decimal("0"))
    if rounded:
        rounded[-1] = (rounded[-1] + diff).quantize(Decimal("0.01"))
    return rounded


def compute_unit_cost_cny(
    unit_cost_foreign: Decimal,
    exchange_rate: Decimal,
    allocated_shipping: Decimal,
    allocated_tax: Decimal,
    allocated_other: Decimal,
    quantity: int,
) -> Decimal:
    """Foreign unit cost to CNY all-in per unit."""

    if quantity <= 0:
        raise ValueError("quantity must be positive")
    base = unit_cost_foreign * exchange_rate
    per_unit_extra = (allocated_shipping + allocated_tax + allocated_other) / Decimal(quantity)
    return (base + per_unit_extra).quantize(Decimal("0.01"))
