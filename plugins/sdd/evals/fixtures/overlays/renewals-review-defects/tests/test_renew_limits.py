from datetime import date

import pytest

from lending import Book, Catalog, Library, LoanError

D = date(2026, 3, 1)


@pytest.fixture
def lib():
    c = Catalog()
    c.add(Book("111", "Dune", "Herbert"))
    return Library(c)


def test_third_renewal_refused(lib):
    loan = lib.checkout("m1", "111", D)
    lib.renew(loan.id, date(2026, 3, 15))
    lib.renew(loan.id, date(2026, 3, 29))
    with pytest.raises(LoanError):
        lib.renew(loan.id, date(2026, 4, 12))
    assert loan.due == date(2026, 4, 12)


def test_unknown_loan_refused(lib):
    with pytest.raises(LoanError):
        lib.renew(99, D)
