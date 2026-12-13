# Implementation Plan: loan renewals

## Overview

Slice 1 renews an on-time loan end to end. Slice 3 adds the refusals.

## Tasks

- [ ] 1. Member renews an on-time loan (tracer bullet)
  - [x] 1.1 Add `Loan.renewals` and `Library.renew` that moves the due date 14 days later
    - `src/lending/loans.py`
    - _Requirements: 1.1, 1.2_
  - [x] 1.2 Example tests for an on-time renewal
    - `tests/test_renew.py`
    - _Requirements: 1.1, 1.2_
  - [ ]* 1.3 Property test: each on-time renewal adds 14 days
    - `tests/test_renew_props.py`
    - **Property 1: Each on-time renewal adds 14 days**
    - **Validates: Requirements 1.1, 1.2**
  - Verify: `python -c "from datetime import date; from lending import *; c=Catalog(); c.add(Book('1','A','B')); l=Library(c); x=l.checkout('m','1',date(2026,3,1)); print(l.renew(x.id,date(2026,3,10)).due)"` → prints `2026-03-29`

- [ ] 2. Checkpoint — run tests, ask user on questions

- [ ] 3. Library refuses renewals outside the limits
  - [x] 3.1 Refuse a third renewal, an overdue loan, a returned loan and an unknown loan id
    - `src/lending/loans.py`
    - _Requirements: 2.1, 2.2, 2.3, 2.4_
  - [x] 3.2 Example tests for each refusal
    - `tests/test_renew_limits.py`
    - _Requirements: 2.1, 2.2, 2.3, 2.4_
  - [ ]* 3.3 Property test: the renewal count never passes 2
    - `tests/test_renew_limit_props.py`
    - **Property 2: The renewal count never passes 2**
    - **Validates: Requirements 2.1**
  - Verify: `pytest tests/test_renew_limits.py -q` → 4 refusal cases pass

- [ ] 4. Checkpoint — run tests, ask user on questions

## Notes

- `*` marks an optional leaf. Skip it for a faster MVP.
- The Library never reads the clock. Tests pass `today`.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["1.2", "1.3", "3.1"] },
    { "id": 2, "tasks": ["3.2", "3.3"] }
  ]
}
```
