# Design Document: coupons

## Overview

Pure coupon math lives in `shop.coupons`. `Cart` stores one Coupon and delegates Total to `discounted_total`.

**Key design decisions:**
- Pure function for discount math: easy property tests.
- Decimal everywhere, `ROUND_HALF_UP` to 0.01: no float drift.

## Architecture

```mermaid
flowchart LR
  Shopper -->|apply_coupon| Cart
  Cart -->|validate| Coupons[shop.coupons]
  Cart -->|total| Coupons
```

1. Shopper calls `Cart.apply_coupon(coupon)`.
2. Cart calls `validate(coupon)`; on success stores it, replacing any old Coupon.
3. `Cart.total()` returns `discounted_total(subtotal(), coupon)`.

## Components and Interfaces

### Coupons (`src/shop/coupons.py`)

```python
@dataclass(frozen=True)
class Coupon: code: str; kind: Literal["percent", "fixed"]; value: Decimal
class InvalidCoupon(ValueError): ...
def validate(c: Coupon) -> None
def discounted_total(subtotal: Decimal, c: Coupon | None) -> Decimal
```

_Requirements: 1.1, 1.2, 2.1, 2.2_

### Cart (`src/shop/cart.py`)

```python
def apply_coupon(self, c: Coupon) -> None
def remove_coupon(self) -> None
def total(self) -> Decimal
```

_Requirements: 3.1, 3.2_

## Data Models

`Cart.coupon: Coupon | None = None`.

## Correctness Properties

### Property 1: Total stays within 0 and Subtotal

*For any* Subtotal ≥ 0 and valid Coupon, `discounted_total` SHALL return a value t with 0 ≤ t ≤ Subtotal.

**Validates: Requirements 1.1, 2.1**

## Error Handling

- Invalid Coupon value: `validate` raises InvalidCoupon; Cart keeps its old Coupon.

## Testing Strategy

- Unit: example tests per criterion with pytest.
- Property: Property 1 with Hypothesis, ≥100 examples.
