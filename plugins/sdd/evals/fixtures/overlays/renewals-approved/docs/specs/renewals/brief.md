# Brief: loan renewals

## Problem

How might we let a member keep a book longer without a trip to the desk?

## Intent

- Outcome: a member renews an active loan at the kiosk, and the due date moves 14 days later.
- Users: members at branch kiosks.
- Why now: desk staff spend the first hour of each day on renewal requests.
- Success: a renewal on or before the due date moves the due date 14 days later. A third renewal is refused.
- Constraint: stdlib only. Callers pass the date in.

## Context

- Owner: `src/lending/loans.py` — `Library` owns the loan state.
- Flow: `Library.renew` → `Library.get` → `Loan.due`
- Prior art: `Library.checkout` — sets the first due date with `LOAN_DAYS`.
- Record: the Library never reads the clock — 354efa2 (#4)

## Direction

Add `Library.renew(loan_id, today)` next to `checkout`. It reuses `LOAN_DAYS` and the `LoanError` pattern.

## Assumptions

- Members renew online at most twice — check: ask the branch leads.

## Not Doing

- Renewal fees — the branch policy has no fee for renewals.
- Holds that block renewals — holds do not exist.

## Open Questions

- none
