# Requirements Document

## Introduction

A member renews an active loan at a branch kiosk. The renewal moves the due date 14 days later. The Library refuses renewals that break the limits.


### Business Context

Desk staff spend the first hour of each day on renewal requests. Members at branch kiosks renew without a trip to the desk.

### Success Criteria

- A renewal on or before the due date moves the due date 14 days later.
- A third renewal is refused.

### Constraints

- Stdlib only.
- Callers pass the date in. The Library never reads the clock — 354efa2 (#4)

### Out of Scope

- Renewal fees — the branch policy has no fee for renewals.
- Holds that block renewals — holds do not exist.

## Glossary

- **Library**: the `Library` class that owns the loans of one branch.
- **Loan**: one book checked out to one member, with a due date.
- **Active Loan**: a Loan that the member did not return.
- **Renewal**: one call to `Library.renew` that the Library accepts.

## Requirements

### Requirement 1: Renew an on-time loan

**User Story:** As a member, I want to renew my loan, so that I can keep the book longer.

#### Acceptance Criteria

1. WHEN a member renews an Active Loan on or before its due date, THE Library SHALL move the due date 14 days later than the current due date.
2. WHEN the Library accepts a Renewal, THE Library SHALL increase the renewal count of the Loan by 1.

### Requirement 2: Refuse renewals outside the limits

**User Story:** As a branch lead, I want renewals to stay inside the policy, so that popular books come back.

#### Acceptance Criteria

1. IF a Loan already has 2 Renewals, THEN THE Library SHALL raise `LoanError` and keep the due date.
2. IF the renewal date is after the due date, THEN THE Library SHALL raise `LoanError` and keep the due date.
3. IF the Loan is returned, THEN THE Library SHALL raise `LoanError`.
4. IF the loan id is unknown, THEN THE Library SHALL raise `LoanError`.
