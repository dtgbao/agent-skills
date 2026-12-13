# Brief: holds

## Problem

How might we let a member get a popular book next, after the current borrower returns it?

## Intent

- Outcome: a member places a hold on a book that is on loan. When the book comes back, the first member in the queue of that branch gets it reserved.
- Users: members at branch kiosks.
- Why now: members complain that popular books go out again before they hear about them.
- Success: when a held book is returned, only the first member in the queue can check it out for 3 days.
- Constraint: stdlib only. Callers pass the date in. Each Library owns its queue.

## Context

- Owner: `src/lending/loans.py` — `Library` owns loan state.
- Flow: `Library.place_hold` → `Library.is_on_loan`
- Prior art: none
- Record: holds were reverted because a module-level queue leaked between branches — b647ff7 (#14)

## Direction

Keep the queue on the `Library` instance, keyed by ISBN.

## Assumptions

- A member holds 2 books or fewer at one time — check: ask the branch leads.

## Not Doing

- Email or SMS notices — the kiosks have no outbound mail.
- Holds across branches — each branch owns its queue.

## Open Questions

- none
