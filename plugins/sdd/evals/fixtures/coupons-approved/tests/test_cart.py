from decimal import Decimal

import pytest

from shop.cart import Cart


def test_add_merges_same_sku():
    c = Cart()
    c.add_item("A", Decimal("2.50"), 2)
    c.add_item("A", Decimal("2.50"), 1)
    assert c.lines["A"].qty == 3


def test_subtotal():
    c = Cart()
    c.add_item("A", Decimal("2.50"), 2)
    c.add_item("B", Decimal("1.00"))
    assert c.subtotal() == Decimal("6.00")


def test_remove_full_line():
    c = Cart()
    c.add_item("A", Decimal("1.00"), 1)
    c.remove_item("A", 1)
    assert "A" not in c.lines


def test_remove_unknown_raises():
    with pytest.raises(KeyError):
        Cart().remove_item("Z")


def test_add_rejects_zero_qty():
    with pytest.raises(ValueError):
        Cart().add_item("A", Decimal("1"), 0)
