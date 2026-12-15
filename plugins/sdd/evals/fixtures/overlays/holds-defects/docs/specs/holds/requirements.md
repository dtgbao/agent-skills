# Requirements Document

## Introduction

A member places a hold on a book that is on loan. When the book comes back, the first member in the queue gets it reserved.


### Business Context

Members at branch kiosks complain that popular books go out again before they hear about them.

### Success Criteria

- When a held book is returned, only the first member in the queue can check it out for 3 days.

### Constraints

- Stdlib only.
- Callers pass the date in.
- Each Library owns its queue. Holds were reverted because a module-level queue leaked between branches — b647ff7 (#14)

### Out of Scope

- Email or SMS notices — the kiosks have no outbound mail.
- Holds across branches — each branch owns its queue.

## Glossary

- **Library**: the `Library` class that owns the loans of one branch.
- **Hold**: a request by one member to get one book next.
- **Member**: a person with a member id.

## Requirements

### Requirement 1: Place a hold

**User Story:** As a member, I want to place a hold on a book that is on loan, so that I get it next.

#### Acceptance Criteria

1. WHEN a Member places a Hold on a book that is on loan, THE Library SHALL add the Member to the end of the Branch Queue for that book.
2. IF a Member already has 2 active Holds, THEN THE Library SHALL raise `LoanError` for a new Hold.

### Requirement 2: Reserve a returned book

**User Story:** As a member, I want the returned book kept for me, so that nobody else takes it.

#### Acceptance Criteria

1. WHEN a book with a Hold is returned, THE Library SHALL reserve the book for the first Member in the Branch Queue for 3 days.
2. WHILE a book is reserved, WHEN another Member checks it out, THE Library SHALL raise `LoanError`.
3. WHEN a book with a Hold is returned, THE Library SHALL send an email to the first Member in the Branch Queue.
4. WHEN a reservation ends, THE Library SHALL release the book quickly.

### Requirement 3: Hold limits

**User Story:** As a branch lead, I want a clear limit on holds, so that one member cannot block many books.

#### Acceptance Criteria

1. WHEN a Member places a Hold, THE Library SHALL accept up to 5 active Holds for that Member.
