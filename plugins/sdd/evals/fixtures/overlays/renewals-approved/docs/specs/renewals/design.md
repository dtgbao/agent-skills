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

**Validates: Requirements 1.1, 1.2**

### Property 2: The renewal count never passes 2

*For any* sequence of renewal attempts on one Loan, the Library SHALL keep the renewal count at 2 or less.

**Validates: Requirements 2.1**

## Error Handling

- Unknown loan id: `Library.get` raises `LoanError`.
- Returned, overdue or over-limit loan: `renew` raises `LoanError` and changes nothing.

## Testing Strategy

Example tests with pytest. Property tests with Hypothesis, 100 examples each.
