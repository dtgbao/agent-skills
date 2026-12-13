import pytest

from lending import Book, Catalog


def test_add_and_find():
    c = Catalog()
    c.add(Book("111", "Dune", "Herbert"))
    assert c.find("111").title == "Dune"
    assert c.find("999") is None
    assert len(c) == 1


def test_duplicate_isbn_rejected():
    c = Catalog()
    c.add(Book("111", "Dune", "Herbert"))
    with pytest.raises(ValueError):
        c.add(Book("111", "Dune", "Herbert"))
