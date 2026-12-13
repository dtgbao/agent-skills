from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from itertools import count

from .catalog import Catalog

LOAN_DAYS = 14
MAX_LOANS = 3
MAX_RENEWALS = 2
DAILY_FEE = Decimal("0.25")


class LoanError(Exception):
    pass


@dataclass
class Loan:
    id: int
    member_id: str
    isbn: str
    start: date
    due: date
    returned: date | None = None
    fee: Decimal = Decimal("0.00")
    renewals: int = 0


def late_fee(due: date, returned: date) -> Decimal:
    days_late = (returned - due).days
    if days_late < 0:
        return Decimal("0.00")
    return (DAILY_FEE * max(days_late, 1)).quantize(Decimal("0.01"))


class Library:
    """Loans of one branch. Callers pass `today`. The library never reads the clock."""

    def __init__(self, catalog: Catalog) -> None:
        self.catalog = catalog
        self._loans: dict[int, Loan] = {}
        self._ids = count(1)

    def get(self, loan_id: int) -> Loan:
        loan = self._loans.get(loan_id)
        if loan is None:
            raise LoanError(f"unknown loan: {loan_id}")
        return loan

    def active_loans(self, member_id: str) -> list[Loan]:
        return [l for l in self._loans.values() if l.member_id == member_id and l.returned is None]

    def is_on_loan(self, isbn: str) -> bool:
        return any(l.isbn == isbn and l.returned is None for l in self._loans.values())

    def checkout(self, member_id: str, isbn: str, today: date) -> Loan:
        if self.catalog.find(isbn) is None:
            raise LoanError(f"unknown isbn: {isbn}")
        if self.is_on_loan(isbn):
            raise LoanError(f"book is on loan: {isbn}")
        if len(self.active_loans(member_id)) >= MAX_LOANS:
            raise LoanError(f"loan limit reached: {member_id}")
        loan = Loan(next(self._ids), member_id, isbn, today, today + timedelta(days=LOAN_DAYS))
        self._loans[loan.id] = loan
        return loan

    def renew(self, loan_id: int, today: date) -> Loan:
        loan = self.get(loan_id)
        if loan.returned is not None:
            raise LoanError(f"loan already returned: {loan_id}")
        if today > loan.due:
            raise LoanError(f"loan is overdue: {loan_id}")
        if loan.renewals >= MAX_RENEWALS:
            raise LoanError(f"renewal limit reached: {loan_id}")
        loan.due = loan.due + timedelta(days=LOAN_DAYS)
        loan.renewals += 1
        return loan

    def return_book(self, loan_id: int, today: date) -> Decimal:
        loan = self.get(loan_id)
        if loan.returned is not None:
            raise LoanError(f"loan already returned: {loan_id}")
        loan.returned = today
        loan.fee = late_fee(loan.due, today)
        return loan.fee
