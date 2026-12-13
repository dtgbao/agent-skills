# Implementation Plan: loan renewals

## Overview

Slice 1 renews an on-time loan end to end. Slice 3 adds the refusals. In each slice, the tests come first and fail. Then the code makes them pass.

## Tasks

- [ ] 1. Member renews an on-time loan (tracer bullet)
  - [ ] 1.1 Unit tests: on-time renewal
    - Outcome: the unit tests of Requirement 1. They fail before 1.3.
    - `tests/test_renew.py`
    - Test: Loan from 2026-03-01 (due 2026-03-15). Renew on 2026-03-10. → Due date 2026-03-29. Renewal count 1.
    - Test: Loan due 2026-03-15. Renew on 2026-03-15. → Due date 2026-03-29.
    - Test: Renew on 2026-03-15, then on 2026-03-29. → Due date 2026-04-12. Renewal count 2.
    - _Requirements: 1.1, 1.2_
  - [ ]* 1.2 Property test: each on-time renewal adds 14 days
    - Outcome: `test_renewal_adds_14_days`. It fails before 1.3.
    - **Property 1: Each on-time renewal adds 14 days**
    - Generators: start date in 2020–2030. k renewals, 0–2. Each renewal date from the start date to the current due date.
    - Assert: the due date equals the start date plus 14 × (k + 1) days.
    - `tests/test_renew_props.py`
    - **Validates: Requirements 1.1, 1.2**
  - [ ] 1.3 Add `Loan.renewals` and `Library.renew` that moves the due date 14 days later
    - Outcome: `Library.renew(loan_id, today)` returns the Loan with the new due date.
    - `src/lending/loans.py`
    - _Requirements: 1.1, 1.2_
  - Verify: `python -c "from datetime import date; from lending import *; c=Catalog(); c.add(Book('1','A','B')); l=Library(c); x=l.checkout('m','1',date(2026,3,1)); print(l.renew(x.id,date(2026,3,10)).due)"` → prints `2026-03-29`

- [ ] 2. Checkpoint — run tests, ask user on questions

- [ ] 3. Library refuses renewals outside the limits
  - [ ] 3.1 Edge case tests: each refusal
    - Outcome: the edge case tests of Requirement 2. They fail before 3.3.
    - `tests/test_renew_limits.py`
    - Test: Loan with 2 Renewals. Renew on its due date. → `LoanError`. The due date does not change.
    - Test: Loan due 2026-03-15. Renew on 2026-03-16. → `LoanError`. The due date does not change.
    - Test: Loan returned on 2026-03-02. Renew on 2026-03-03. → `LoanError`.
    - Test: Renew loan id 99. → `LoanError`.
    - _Requirements: 2.1, 2.2, 2.3, 2.4_
  - [ ]* 3.2 Property test: the renewal count never passes 2
    - Outcome: `test_renewal_count_max_2`. It fails before 3.3.
    - **Property 2: The renewal count never passes 2**
    - Generators: a list of 0–10 renewal dates, each 0–20 days after the start date.
    - Assert: after each attempt, the renewal count is 2 or less.
    - `tests/test_renew_limit_props.py`
    - **Validates: Requirements 2.1**
  - [ ] 3.3 Refuse a third renewal, an overdue loan, a returned loan and an unknown loan id
    - Outcome: `Library.renew` raises `LoanError` for each refusal and keeps the due date.
    - `src/lending/loans.py`
    - _Requirements: 2.1, 2.2, 2.3, 2.4_
  - Verify: `pytest tests/test_renew_limits.py -q` → 4 refusal cases pass

- [ ] 4. Checkpoint — run tests, ask user on questions

## Notes

- `*` marks an optional leaf. Skip it for a faster MVP.
- The Library never reads the clock. Tests pass `today`.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1", "1.2", "3.1", "3.2"] },
    { "id": 1, "tasks": ["1.3"] },
    { "id": 2, "tasks": ["3.3"] }
  ]
}
```
