from dataclasses import dataclass, field
from decimal import Decimal

from shop.coupons import Coupon, discounted_total, validate


@dataclass
class Line:
    sku: str
    unit_price: Decimal
    qty: int


@dataclass
class Cart:
    lines: dict[str, Line] = field(default_factory=dict)
    coupon: Coupon | None = None

    def add_item(self, sku: str, unit_price: Decimal, qty: int = 1) -> None:
        if qty < 1:
            raise ValueError("qty must be >= 1")
        if unit_price < 0:
            raise ValueError("unit_price must be >= 0")
        if sku in self.lines:
            self.lines[sku].qty += qty
        else:
            self.lines[sku] = Line(sku, unit_price, qty)

    def remove_item(self, sku: str, qty: int = 1) -> None:
        if sku not in self.lines:
            raise KeyError(sku)
        del self.lines[sku]

    def subtotal(self) -> Decimal:
        return sum((l.unit_price * l.qty for l in self.lines.values()), Decimal("0"))

    def apply_coupon(self, c: Coupon) -> None:
        validate(c)
        self.coupon = c

    def remove_coupon(self) -> None:
        self.coupon = None

    def total(self) -> Decimal:
        return discounted_total(self.subtotal(), self.coupon)
