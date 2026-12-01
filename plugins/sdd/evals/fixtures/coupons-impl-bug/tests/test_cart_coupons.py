from decimal import Decimal

from shop.cart import Cart
from shop.coupons import Coupon


def _cart():
    c = Cart()
    c.add_item("A", Decimal("20.00"))
    return c


def test_replace_coupon():
    c = _cart()
    c.apply_coupon(Coupon("P10", "percent", Decimal("10")))
    c.apply_coupon(Coupon("F5", "fixed", Decimal("5")))
    assert c.total() == Decimal("15.00")


def test_remove_coupon():
    c = _cart()
    c.apply_coupon(Coupon("P10", "percent", Decimal("10")))
    c.remove_coupon()
    assert c.total() == c.subtotal()
