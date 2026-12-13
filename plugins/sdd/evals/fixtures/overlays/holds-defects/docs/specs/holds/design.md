# Design Document: holds

## Overview

The `Library` keeps a queue of member ids for each ISBN. `return_book` reserves the book for the first member in the queue.

**Key design decisions:**
- Queue on the instance: the revert in b647ff7 (#14) showed that a module-level queue leaks between branches.

## Architecture

### Module Hierarchy

```diff
 src/lending/
 └── loans.py      # Library._holds, Library.place_hold, reservation check in checkout
```

### Flow

```mermaid
sequenceDiagram
  Kiosk->>Library: place_hold(member_id, isbn, today)
  Kiosk->>Library: return_book(loan_id, today)
  Library->>Library: reserve for first member
```

## Components and Interfaces

### Library (`src/lending/loans.py`)

```diff
 class Library:
+    def place_hold(self, member_id: str, isbn: str, today: date) -> int
     def checkout(self, member_id: str, isbn: str, today: date) -> Loan
```

_Requirements: 1.1, 1.2, 2.1, 2.2, 2.3, 2.4, 3.1_

## Data Models

`Library._holds: dict[str, deque[str]]` and `Library._reserved: dict[str, tuple[str, date]]`.

## Correctness Properties

### Property 1: The queue keeps the order of holds

*For any* sequence of holds on one book, the Library SHALL reserve the book for members in the order of their holds.

**Validates: Requirements 1.1, 2.1**

## Error Handling

- Too many holds: `place_hold` raises `LoanError`.

## Testing Strategy

Example tests with pytest. Property tests with Hypothesis, 100 examples each.
