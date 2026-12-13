from datetime import date
from decimal import Decimal

import pytest

from lending import Book, Catalog, Library, LoanError

D = date(2026, 3, 1)


@pytest.fixture
def lib():
    c = Catalog()
    for i in range(1, 6):
        c.add(Book(f"{i}{i}{i}", f"Book {i}", "Author"))
    return Library(c)


def test_checkout_sets_due_date(lib):
    loan = lib.checkout("m1", "111", D)
    assert loan.due == date(2026, 3, 15)
    assert lib.is_on_loan("111")


def test_unknown_isbn(lib):
    with pytest.raises(LoanError):
        lib.checkout("m1", "999", D)


def test_book_on_loan(lib):
    lib.checkout("m1", "111", D)
    with pytest.raises(LoanError):
        lib.checkout("m2", "111", D)


def test_loan_limit(lib):
    for isbn in ("111", "222", "333"):
        lib.checkout("m1", isbn, D)
    with pytest.raises(LoanError):
        lib.checkout("m1", "444", D)


def test_early_return_is_free(lib):
    loan = lib.checkout("m1", "111", D)
    assert lib.return_book(loan.id, date(2026, 3, 10)) == Decimal("0.00")


def test_late_return_fee(lib):
    loan = lib.checkout("m1", "111", D)
    assert lib.return_book(loan.id, date(2026, 3, 18)) == Decimal("0.75")


def test_double_return(lib):
    loan = lib.checkout("m1", "111", D)
    lib.return_book(loan.id, date(2026, 3, 10))
    with pytest.raises(LoanError):
        lib.return_book(loan.id, date(2026, 3, 11))
