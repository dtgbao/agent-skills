# tasks.md

## Slices

Top-level group = **slice**: one behavior a user or caller can observe, built end to end through every layer it needs (data, logic, interface, tests). Title names the behavior: "Shopper applies a percent coupon", not "Coupon model".

- Slice 1 = **tracer bullet**: thinnest path that runs end to end. It holds setup (install, config) and the shared contracts (types, schema, interface) later slices build on.
- Order: tracer bullet, then highest risk or most unknown, then the rest.
- Every slice leaves the system working: its tests green, earlier slices still green.
- A layer change lives in the first slice that needs it.
- Example tests sit in the slice they cover. They are required. Only property leaves take `*`.
- Slice ends with `- Verify: <command> → <observable result>`. The result demos the slice behavior (a value, an output, a state), beyond "tests pass".
- Bugfix spec = one slice, leaves in Bugfix order.

## Sizing

- Leaf = one unit of work, ≤5 files.
- Split a leaf when: >5 files | title joins two behaviors with "and" | two independent subsystems.
- Slice >5 leaves → split into two slices by behavior.

## Format

- Two levels: `- [ ] N. <slice>` → `  - [ ] N.M <leaf>`.
- Optional leaf (property test): `- [ ]*`.
- Marks: `[ ]` todo, `[-]` running, `[x]` done.
- Leaf names files it touches. Leaf ends with `_Requirements: x.y, x.z_`.
- Property leaf carries `**Property N: <title>**` and `**Validates: Requirements x.y**` (see `<root>/shared/correctness.md`).
- Checkpoint = top-level task "Checkpoint — run tests, ask user on questions". One after the tracer bullet, one every 2–3 slices after it, one final. Never in graph.
- Last section `## Task Dependency Graph`: JSON `waves`.

## Wave rules

- Wave ids from `0`. Leaves only.
- Leaf sits in exactly one wave, strictly after every wave holding its dependencies.
- Same-wave leaves touch disjoint files. Leaves of different slices share a wave when their files are disjoint.
- Setup leaf first. Test leaf after the code leaf it covers.

Done when:
- every slice title names an observable behavior; every slice has a Verify line that demos its behavior
- slice 1 runs end to end by itself
- every leaf names its files, ≤5 files
- every criterion cited by ≥1 leaf
- every leaf in exactly one wave
- graph JSON parses

## Bugfix order

1. Exploration test: goes red on unfixed code, reproduces bug.
2. Preservation tests: go green on unfixed code, pin unchanged behavior.
3. Fix.
4. Rerun 1 and 2: both green.

Skeleton:

````markdown
# Implementation Plan: <feature>

## Overview

<slice order and why, 1 paragraph>

## Tasks

- [ ] 1. <behavior> (tracer bullet)
  - [ ] 1.1 <leaf>
    - <detail, files>
    - _Requirements: 1.1_
  - [ ] 1.2 <example test leaf>
    - _Requirements: 1.1_
  - [ ]* 1.3 <optional property test leaf>
    - _Requirements: 1.1_
  - Verify: `<command>` → <observable result>

- [ ] 2. Checkpoint — run tests, ask user on questions

- [ ] 3. <behavior>
  - [ ] 3.1 <leaf>
    - _Requirements: 2.1_
  - Verify: `<command>` → <observable result>

- [ ] 4. Checkpoint — run tests, ask user on questions

## Notes

- `*` = optional, skip for faster MVP
- <constraint worth remembering>

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "tasks": ["1.1"] },
    { "id": 1, "tasks": ["1.2", "1.3", "3.1"] }
  ]
}
```
````
