# Design Document: loan renewals

## Overview

`Library.renew` moves the due date of an Active Loan by `LOAN_DAYS`. It counts renewals on the `Loan` and refuses a renewal past `MAX_RENEWALS`.

**Key design decisions:**
- Count on the Loan: the count belongs to one loan, not to the member.
- Reuse `LoanError`: callers already handle it for checkout.

## Architecture

### Module Hierarchy

```diff
 src/lending/
 ├── catalog.py
 └── loans.py      # Loan.renewals, Library.renew, MAX_RENEWALS
```

### Flow

```mermaid
sequenceDiagram
  Kiosk->>Library: renew(loan_id, today)
  Library->>Library: get(loan_id)
  Library-->>Kiosk: Loan with new due date
```

## Components and Interfaces

### Library (`src/lending/loans.py`)

```diff
 class Library:
     def checkout(self, member_id: str, isbn: str, today: date) -> Loan
+    def renew(self, loan_id: int, today: date) -> Loan
     def return_book(self, loan_id: int, today: date) -> Decimal
```

_Requirements: 1.1, 1.2, 2.1, 2.2, 2.3, 2.4_

## Data Models

```diff
 @dataclass
 class Loan:
     due: date
     returned: date | None = None
     fee: Decimal = Decimal("0.00")
+    renewals: int = 0
```

`MAX_RENEWALS = 2` in `src/lending/loans.py`.

## Correctness Properties

### Property 1: Each on-time renewal adds 14 days

*For any* Active Loan and any k on-time renewals with k ≤ 2, the Library SHALL set the due date to the start date plus 14 × (k + 1) days.

**Generators:** start date: any date in 2020–2030. k: an integer 0–2. Each renewal date: any day from the start date to the current due date, including the due date.

**Validates: Requirements 1.1, 1.2**

### Property 2: The renewal count never passes 2

*For any* sequence of renewal attempts on one Loan, the Library SHALL keep the renewal count at 2 or less.

**Generators:** a list of 0–10 renewal dates. Each date: 0–20 days after the start date, so the list holds on-time and overdue dates.

**Validates: Requirements 2.1**

## Error Handling

- Unknown loan id: `Library.get` raises `LoanError`.
- Returned, overdue or over-limit loan: `renew` raises `LoanError` and changes nothing.

## Migration and Compatibility

| Change | Breaking | Migration step | Tests that keep the old behavior |
|---|---|---|---|
| `Library.renew(loan_id, today) -> Loan` is new on `Library` | no | none | `tests/test_loans.py` (checkout and return) |
| `Loan.renewals: int = 0` is a new field with a default | no | none | `tests/test_loans.py`, `test_renew_before_due_date` |

## Testing Strategy

pytest runs the tests. Hypothesis runs the property tests, 100 examples each. Each test passes `today`, so no test reads the clock.

### Unit tests

| Test | Input or start state | Expected result | Criteria |
|---|---|---|---|
| `test_renew_before_due_date` | Loan from 2026-03-01 (due 2026-03-15). Renew on 2026-03-10. | Due date 2026-03-29. Renewal count 1. | 1.1, 1.2 |
| `test_renew_on_due_date` | Loan due 2026-03-15. Renew on 2026-03-15. | Due date 2026-03-29. | 1.1 |
| `test_second_renewal` | Renew on 2026-03-15, then on 2026-03-29. | Due date 2026-04-12. Renewal count 2. | 1.1, 1.2 |

### Edge cases

| Test | Input or start state | Expected result | Criteria |
|---|---|---|---|
| `test_third_renewal_refused` | Loan with 2 Renewals. Renew on its due date. | `LoanError`. The due date does not change. | 2.1 |
| `test_overdue_renewal_refused` | Loan due 2026-03-15. Renew on 2026-03-16. | `LoanError`. The due date does not change. | 2.2 |
| `test_returned_loan_refused` | Loan returned on 2026-03-02. Renew on 2026-03-03. | `LoanError`. | 2.3 |
| `test_unknown_loan_refused` | Renew loan id 99. | `LoanError`. | 2.4 |

### Property tests

| Property | Test file | Iterations |
|---|---|---|
| Property 1: Each on-time renewal adds 14 days | `tests/test_renew_props.py` | 100 |
| Property 2: The renewal count never passes 2 | `tests/test_renew_limit_props.py` | 100 |
