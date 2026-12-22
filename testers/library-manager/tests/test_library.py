import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from library import Library, LibraryError  # noqa: E402

DAY = date(2026, 1, 1)


@pytest.fixture
def lib():
    library = Library()
    for member in ("asha", "ravi"):
        library.add_member(member)
    for n in range(1, 6):
        library.add_book(f"isbn{n}", f"Book {n}", "Some Author", copies=2)
    return library


def test_adding_an_existing_book_adds_to_its_copies(lib):
    lib.add_book("isbn1", "Book 1", "Some Author", copies=3)
    assert lib.books["isbn1"].copies == 5


def test_member_can_hold_three_books_but_not_four(lib):
    for n in (1, 2, 3):
        lib.borrow("asha", f"isbn{n}", DAY)
    with pytest.raises(LibraryError, match="limit"):
        lib.borrow("asha", "isbn4", DAY)


def test_last_copy_cannot_be_lent_twice(lib):
    lib.add_book("rare", "Rare Book", "Some Author", copies=1)
    lib.borrow("asha", "rare", DAY)
    with pytest.raises(LibraryError, match="copies"):
        lib.borrow("ravi", "rare", DAY)


def test_returned_book_leaves_the_members_loans(lib):
    lib.borrow("asha", "isbn1", DAY)
    lib.return_book("asha", "isbn1", DAY)
    assert lib.active_loans("asha") == []


def test_early_return_costs_nothing(lib):
    lib.borrow("asha", "isbn1", DAY)
    assert lib.return_book("asha", "isbn1", DAY + timedelta(days=4)) == 0


def test_search_ignores_upper_and_lower_case(lib):
    lib.add_book("hp1", "Harry Potter", "J. K. Rowling")
    assert [b.isbn for b in lib.search("harry potter")] == ["hp1"]
    assert [b.isbn for b in lib.search("ROWLING")] == ["hp1"]


def test_late_return_costs_five_rupees_a_day(lib):
    lib.borrow("asha", "isbn1", DAY)
    assert lib.return_book("asha", "isbn1", DAY + timedelta(days=20)) == 30


def test_due_day_itself_is_on_time(lib):
    loan = lib.borrow("asha", "isbn1", DAY)
    assert lib.is_on_time(loan, DAY + timedelta(days=14))
    assert not lib.is_on_time(loan, DAY + timedelta(days=15))


def test_same_member_cannot_borrow_the_same_book_twice(lib):
    lib.borrow("asha", "isbn1", DAY)
    with pytest.raises(LibraryError, match="already"):
        lib.borrow("asha", "isbn1", DAY)


def test_unknown_book_and_member_are_rejected(lib):
    with pytest.raises(LibraryError):
        lib.borrow("asha", "nope", DAY)
    with pytest.raises(LibraryError):
        lib.borrow("nobody", "isbn1", DAY)
