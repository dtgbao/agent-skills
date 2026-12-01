# Requirements Document

## Introduction

Shoppers apply a coupon to reduce the Cart Subtotal. A Cart holds at most one Coupon. Two kinds exist: percent and fixed amount.

## Glossary

- **Cart**: `shop.cart.Cart`, the shopper's lines plus at most one applied Coupon.
- **Coupon**: record with `code` (str), `kind` (`percent` | `fixed`), `value` (Decimal).
- **Subtotal**: sum of `unit_price × qty` over Cart lines, Decimal.
- **Total**: Subtotal after the Coupon discount, Decimal, rounded half-up to 0.01.
- **InvalidCoupon**: exception raised for a Coupon that fails validation.

## Requirements

### Requirement 1: Percent coupon

**User Story:** As a shopper, I want a percent coupon, so that I pay a share of the price.

#### Acceptance Criteria

1. WHEN a percent Coupon with value 1–100 is applied, THE Cart SHALL set Total to Subtotal × (100 − value) / 100, rounded half-up to 0.01.
2. IF a percent Coupon value is outside 1–100, THEN THE Cart SHALL raise InvalidCoupon.

### Requirement 2: Fixed coupon

**User Story:** As a shopper, I want a fixed-amount coupon, so that I pay a set amount less.

#### Acceptance Criteria

1. WHEN a fixed Coupon with value > 0 is applied, THE Cart SHALL set Total to max(Subtotal − value, 0.00).
2. IF a fixed Coupon value is ≤ 0, THEN THE Cart SHALL raise InvalidCoupon.

### Requirement 3: One coupon per cart

**User Story:** As a store owner, I want one coupon per cart, so that discounts do not stack.

#### Acceptance Criteria

1. WHEN a Coupon is applied to a Cart that already holds a Coupon, THE Cart SHALL replace the old Coupon with the new Coupon.
2. WHEN `remove_coupon` is called, THE Cart SHALL set Total equal to Subtotal.
