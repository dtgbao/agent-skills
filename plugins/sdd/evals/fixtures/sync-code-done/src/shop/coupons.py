from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import Literal

CENT = Decimal("0.01")


class InvalidCoupon(ValueError):
    pass


@dataclass(frozen=True)
class Coupon:
    code: str
    kind: Literal["percent", "fixed"]
    value: Decimal


def validate(c: Coupon) -> None:
    if c.kind == "percent" and not (1 <= c.value <= 100):
        raise InvalidCoupon(f"percent value out of range: {c.value}")
    if c.kind == "fixed" and c.value <= 0:
        raise InvalidCoupon(f"fixed value must be > 0: {c.value}")
    if c.kind not in ("percent", "fixed"):
        raise InvalidCoupon(f"unknown kind: {c.kind}")


def discounted_total(subtotal: Decimal, c: Coupon | None) -> Decimal:
    if c is None:
        return subtotal.quantize(CENT, ROUND_HALF_UP)
    if c.kind == "percent":
        t = subtotal * (100 - c.value) / 100
    else:
        t = max(subtotal - c.value, Decimal("0"))
    return t.quantize(CENT, ROUND_HALF_UP)
