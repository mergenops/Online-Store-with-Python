"""Exact prices. Floats would lose cents when they are added up."""

from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from bson import Decimal128

CENT = Decimal("0.01")


def to_money(value: Any) -> Decimal:
    """Read a stored price, whether it is a Decimal128, a float or an integer."""
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def to_stored(value: Decimal) -> Decimal128:
    return Decimal128(to_money(value))
