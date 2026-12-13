from datetime import date

import pytest

from lending import Book, Catalog, Library


@pytest.fixture
def lib():
    c = Catalog()
    c.add(Book("111", "Dune", "Herbert"))
    return Library(c)


def test_renew_before_due_date(lib):
    loan = lib.checkout("m1", "111", date(2026, 3, 1))
    renewed = lib.renew(loan.id, date(2026, 3, 10))
    assert renewed.due == date(2026, 3, 29)
    assert renewed.renewals == 1


def test_renew_on_due_date_adds_14_days(lib):
    loan = lib.checkout("m1", "111", date(2026, 3, 1))
    renewed = lib.renew(loan.id, date(2026, 3, 15))
    assert renewed.due == date(2026, 3, 29)
    assert renewed.renewals == 1


def test_second_renewal_on_due_date(lib):
    loan = lib.checkout("m1", "111", date(2026, 3, 1))
    lib.renew(loan.id, date(2026, 3, 15))
    lib.renew(loan.id, date(2026, 3, 29))
    assert loan.due == date(2026, 4, 12)
    assert loan.renewals == 2
