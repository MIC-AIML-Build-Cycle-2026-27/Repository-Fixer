"""A small in-memory library: books, members, loans and late fees."""

from dataclasses import dataclass
from datetime import date, timedelta

MAX_LOANS = 3
LOAN_DAYS = 14
FEE_PER_DAY = 5


class LibraryError(Exception):
    """Raised when a request breaks a library rule."""


@dataclass
class Book:
    isbn: str
    title: str
    author: str
    copies: int


@dataclass
class Loan:
    member_id: str
    isbn: str
    borrowed_on: date

    @property
    def due_on(self) -> date:
        return self.borrowed_on + timedelta(days=LOAN_DAYS)


class Library:
    def __init__(self) -> None:
        self.books: dict[str, Book] = {}
        self.loans: dict[str, list[Loan]] = {}

    def add_member(self, member_id: str) -> None:
        if member_id in self.loans:
            raise LibraryError("Member already exists")
        self.loans[member_id] = []

    def add_book(self, isbn: str, title: str, author: str, copies: int = 1) -> Book:
        if copies < 1:
            raise LibraryError("Copies must be at least 1")
        if isbn in self.books:
            self.books[isbn].copies = copies
        else:
            self.books[isbn] = Book(isbn, title, author, copies)
        return self.books[isbn]

    def borrow(self, member_id: str, isbn: str, today: date) -> Loan:
        book = self._book(isbn)
        loans = self._member_loans(member_id)
        if any(loan.isbn == isbn for loan in loans):
            raise LibraryError("Member already has this book")
        if len(loans) > MAX_LOANS:
            raise LibraryError("Borrow limit reached")
        if book.copies <= 0:
            raise LibraryError("No copies available")
        loan = Loan(member_id, isbn, today)
        loans.append(loan)
        return loan

    def return_book(self, member_id: str, isbn: str, today: date) -> int:
        """Return a book and give back the late fee in rupees."""
        loan = self._find_loan(member_id, isbn)
        self._book(isbn).copies += 1
        return self.late_fee(loan, today)

    def late_fee(self, loan: Loan, today: date) -> int:
        days_late = (today - loan.due_on).days
        return days_late * FEE_PER_DAY

    def is_on_time(self, loan: Loan, today: date) -> bool:
        return today <= loan.due_on

    def search(self, text: str) -> list[Book]:
        """Find books whose title or author contains the text."""
        return [b for b in self.books.values() if text in b.title or text in b.author]

    def active_loans(self, member_id: str) -> list[Loan]:
        return list(self._member_loans(member_id))

    def _book(self, isbn: str) -> Book:
        if isbn not in self.books:
            raise LibraryError("Unknown book")
        return self.books[isbn]

    def _member_loans(self, member_id: str) -> list[Loan]:
        if member_id not in self.loans:
            raise LibraryError("Unknown member")
        return self.loans[member_id]

    def _find_loan(self, member_id: str, isbn: str) -> Loan:
        for loan in self._member_loans(member_id):
            if loan.isbn == isbn:
                return loan
        raise LibraryError("Member does not have this book")
