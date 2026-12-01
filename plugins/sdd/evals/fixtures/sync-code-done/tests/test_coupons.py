from decimal import Decimal

import pytest

from shop.coupons import Coupon, InvalidCoupon, discounted_total, validate


def test_percent():
    assert discounted_total(Decimal("10.00"), Coupon("P10", "percent", Decimal("10"))) == Decimal("9.00")


def test_fixed():
    assert discounted_total(Decimal("10.00"), Coupon("F3", "fixed", Decimal("3"))) == Decimal("7.00")


@pytest.mark.parametrize("v", [Decimal("0"), Decimal("101")])
def test_percent_out_of_range(v):
    with pytest.raises(InvalidCoupon):
        validate(Coupon("X", "percent", v))


def test_fixed_non_positive():
    with pytest.raises(InvalidCoupon):
        validate(Coupon("X", "fixed", Decimal("0")))
