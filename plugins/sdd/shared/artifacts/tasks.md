# tasks.md

## Slices

A **slice** is a top-level group. It builds one behavior that a user or a caller can observe. It goes end to end through each layer that it needs: data, logic, interface and tests. The title names the behavior. Write "Shopper applies a percent coupon", not "Coupon model".

- Slice 1 is the **tracer bullet**. It is the thinnest path that runs end to end. It holds the setup (install, configuration) and the shared contracts (types, schema, interface) that later slices use.
- Order the slices like this: the tracer bullet first, then the slice with the highest risk or the most unknowns, then the other slices.
- Each slice leaves the system in a working state. Its tests pass, and the tests of earlier slices still pass.
- Put each layer change in the first slice that needs it.
- Put each example test in the slice that it covers. Each slice must have its example tests. Only property leaves get the `*` mark.
- Each slice ends with the line `- Verify: <command> → <observable result>`. The result shows the behavior of the slice: a value, an output or a state. "Tests pass" is not enough.
- A bugfix spec has one slice. Its leaves follow the bugfix order.

## Sizing

- A leaf is one unit of work. It touches 5 files or fewer.
- Split a leaf when one of these is true:
  - It touches more than 5 files.
  - Its title joins two behaviors with "and".
  - It touches two independent subsystems.
- If a slice has more than 5 leaves, split it into two slices by behavior.

## Format

- Use two levels: `- [ ] N. <slice>`, then `  - [ ] N.M <leaf>`.
- An optional leaf (a property test) uses `- [ ]*`.
- The marks are: `[ ]` todo, `[-]` running, `[x]` done.
- Each leaf names the files that it touches. Each leaf ends with `_Requirements: x.y, x.z_`.
- A property leaf has `**Property N: <title>**` and `**Validates: Requirements x.y**`. See `<root>/shared/correctness.md`.
- A checkpoint is the top-level item "Checkpoint — run tests, ask user on questions". Put one checkpoint after the tracer bullet, one after every 2–3 slices, and one at the end. Checkpoints are never in the graph.
- The last section is `## Task Dependency Graph`. It holds JSON with a `waves` list.

## Wave rules

- Wave ids start at `0`. Waves hold only leaves.
- Each leaf is in exactly one wave. That wave comes after every wave that holds a dependency of the leaf.
- Leaves in the same wave touch different files. Leaves of different slices share a wave when they touch different files.
- The setup leaf comes first. A test leaf comes after the code leaf that it covers.

Done when:

- Each slice title names an observable behavior. Each slice has a Verify line that shows its behavior.
- Slice 1 runs end to end without other slices.
- Each leaf names its files, and it touches 5 files or fewer.
- One or more leaves cite each criterion.
- Each leaf is in exactly one wave.
- The graph JSON parses.

## Review fixes

`/spec-review` adds one fix leaf for each finding that the user decides to fix in the code. A Review fixes slice follows only the rules of this section and the wave rules.

- Put the fix leaves of one review round in a new last slice: `- [ ] N. Review fixes (round <n>)`.
- One fix leaf fixes one finding: `- [ ] N.M Fix [<finding id>]: <finding title>`.
- The leaf names the files that it touches and one regression test: the test file and the test name. The regression test fails before the fix.
- The leaf ends with `_Finding: <finding id>_`. If a criterion states the rule, add `_Requirements: x.y_`.
- The slice ends with a `Verify:` line that shows the fixed behavior.
- Add each fix leaf to the graph. Fix leaves that touch the same file go in different waves.

## Bugfix order

1. Exploration test: it fails on the code before the fix. It shows the bug.
2. Preservation tests: they pass on the code before the fix. They keep the unchanged behavior.
3. Fix.
4. Run the tests from items 1 and 2 again. Both pass.

Skeleton:

````markdown
# Implementation Plan: <feature>

## Overview

<the slice order and the reason, 1 paragraph>

## Tasks

- [ ] 1. <behavior> (tracer bullet)
  - [ ] 1.1 <leaf>
    - <details and files>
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

- `*` marks an optional leaf. Skip it for a faster MVP.
- <a constraint to remember>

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
