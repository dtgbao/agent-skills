# Implementation Plan: coupons

## Overview

Coupon math first, then Cart wiring, then Cart tests.

## Tasks

- [ ] 1. Coupon model
  - [ ] 1.1 Create `src/shop/coupons.py` with `Coupon`, `InvalidCoupon`, `validate`, `discounted_total`; example tests in `tests/test_coupons.py`
    - _Requirements: 1.1, 1.2, 2.1, 2.2_
  - [ ]* 1.2 Property test in `tests/test_coupons_props.py`
    - **Property 1: Total stays within 0 and Subtotal**
    - **Validates: Requirements 1.1, 2.1**
    - _Requirements: 1.1, 2.1_

- [ ] 2. Cart integration
  - [ ] 2.1 Add `coupon` field, `apply_coupon`, `total` to `src/shop/cart.py`
    - _Requirements: 3.1_
  - [ ] 2.2 Example tests in `tests/test_cart_coupons.py`
    - _Requirements: 3.1, 3.2_
  - [ ] 2.3 Add `remove_coupon` to `src/shop/cart.py`
    - _Requirements: 3.2_

- [ ] 3. Checkpoint — run tests, ask user on questions

## Notes

- `*` = optional, skip for faster MVP
- Money in `Decimal`, never float.

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["1.2", "2.1"] },
    { "id": 2, "tasks": ["2.3"] },
    { "id": 3, "tasks": ["2.2"] }
  ]
}
```
