# tasks.md

## Slices

A **slice** is a top-level group. It builds one behavior that a user or a caller can observe. It goes end to end through each layer that it needs: data, logic, interface and tests. The title names the behavior. Write "Shopper applies a percent coupon", not "Coupon model".

- Slice 1 is the **tracer bullet**. It is the thinnest path that runs end to end. It holds the setup (install, configuration) and the shared contracts (types, schema, interface) that later slices use.
- Order the slices like this: the tracer bullet first, then the slice with the highest risk or the most unknowns, then the other slices.
- Each slice leaves the system in a working state. Its tests pass, and the tests of earlier slices still pass.
- Put each layer change in the first slice that needs it.
- Put each test in the slice that it covers. Each slice must have its tests. Only property leaves get the `*` mark.
- In each slice, the setup leaf comes first, then the test leaves, then the code leaves.
- One `spec-task-runner` does a slice as red → green cycles. It writes the test for one `Test:` line and sees it fail. Then it writes the minimal code that makes it pass. Then it goes to the next line. So put the simplest happy-path case first in each test leaf.
- Put an integration test leaf in the slice that completes its flow. Do not add a separate test slice at the end.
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
- Each leaf has an `Outcome:` line. It names what exists after the leaf: a symbol, a behavior or a test.
- Each leaf names the files that it touches. Each leaf ends with `_Requirements: x.y, x.z_`.
- A test leaf title starts with its test type and the word "test": `Unit tests: …`, `Edge case tests: …`, `Example-based tests: …`, `Integration tests: …`, `Property test: …`, `Exploration test: …` or `Preservation tests: …`. A setup leaf title starts with `Setup:`. It installs a tool or adds configuration. A migration leaf title starts with `Migration:`. It does the migration step of one breaking row in Migration and Compatibility of `design.md`. A leaf with a different title is a code leaf.
- Each test leaf, except a property leaf, has one `Test: <input, start state or steps> → <expected result>` line for each case. Copy the cases from the matching test table in Testing Strategy of `design.md`.
- A property leaf has `**Property N: <title>**`, `Generators: <strategy and range for each input>`, `Assert: <check>` and `**Validates: Requirements x.y**`. See `<root>/shared/correctness.md`.
- Number the slices 1, 2, 3 with no gap. `tasks.md` has no checkpoint item. `/spec-run` runs one final check after the last slice.
- The last section is `## Task Dependency Graph`. It holds JSON with a `waves` list.

## Wave rules

A wave holds slices, not leaves. One runner does a whole slice, so the order of the leaves inside a slice is not in the graph.

- Wave ids start at `0`. Each wave has a `slices` list of slice ids.
- Each slice is in exactly one wave.
- The tracer bullet is alone in wave 0. Later slices use its contracts.
- A slice is never in an earlier wave than a slice above it in `tasks.md`.
- Slices in the same wave touch different files. The files of a slice are the files of all its leaves. Name each shared file in the leaf that edits it, for example `__init__.py`, `conftest.py`, the manifest or `README.md`.
- If a slice uses the code of another slice, put it in a later wave.
- The setup leaf comes first in its slice. A test leaf does not cover a setup leaf. A test leaf comes before the code leaf that it covers.
- A test leaf covers each code leaf of its slice that cites one of its criteria.

Done when:

- `spec_lint` passes for the `tasks` phase. See `<root>/shared/gate.md`.
- Each slice title names an observable behavior. Each slice has a Verify line that shows its behavior.
- Slice 1 runs end to end without other slices.
- Each leaf names its files, and it touches 5 files or fewer.
- One or more leaves cite each criterion.
- In each slice, each test leaf comes before the code leaf that it covers.
- Each test leaf, except a property leaf, has the `Test:` lines of its rows in the test tables of `design.md`.
- Each property leaf has a `Generators:` line and an `Assert:` line.
- Each slice is in exactly one wave. Slices in the same wave touch different files. The tracer bullet is alone in wave 0.
- Each breaking row in Migration and Compatibility of `design.md` has a `Migration:` leaf.
- The graph JSON parses.

## Review fixes

`/spec-review` adds one fix leaf for each finding that the user decides to fix in the code. A Review fixes slice follows only the rules of this section and the wave rules.

- Put the fix leaves of one review round in a new last slice: `- [ ] N. Review fixes (round <n>)`.
- One fix leaf fixes one finding: `- [ ] N.M Fix [<finding id>]: <finding title>`.
- The leaf names the files that it touches and one regression test: the test file and the test name. The regression test fails before the fix.
- The leaf ends with `_Finding: <finding id>_`. If a criterion states the rule, add `_Requirements: x.y_`.
- The slice ends with a `Verify:` line that shows the fixed behavior.
- Put the Review fixes slice alone in a new last wave of the graph.

## Bugfix order

1. Exploration test and the Fix check property test: they fail on the code before the fix. They show the bug.
2. Preservation tests and the Preservation property test: they pass on the code before the fix. They keep the unchanged behavior.
3. Fix.
4. Run the tests from items 1 and 2 again. All pass.

In a bugfix spec, the property leaves do not get the `*` mark.

Skeleton:

````markdown
# Implementation Plan: <feature>

## Overview

<the slice order and the reason, 1 paragraph>

## Tasks

- [ ] 1. <behavior> (tracer bullet)
  - [ ] 1.1 Unit tests: <behavior>
    - Outcome: <test names>
    - `<test file>`
    - Test: <input or start state> → <expected result>
    - Test: <boundary input> → <expected result>
    - _Requirements: 1.1_
  - [ ]* 1.2 Property test: <title>
    - Outcome: <test name>
    - **Property 1: <title>**
    - Generators: <strategy and range for each input>
    - Assert: <check>
    - `<test file>`
    - **Validates: Requirements 1.1**
  - [ ] 1.3 <code leaf>
    - Outcome: <symbol or behavior that exists after the leaf>
    - `<source file>`
    - _Requirements: 1.1_
  - Verify: `<command>` → <observable result>

- [ ] 2. <behavior>
  - [ ] 2.1 Edge case tests: <behavior>
    - Outcome: <test names>
    - `<test file>`
    - Test: <input or start state> → <expected result>
    - _Requirements: 2.1_
  - [ ] 2.2 <code leaf>
    - Outcome: <symbol or behavior>
    - `<source file>`
    - _Requirements: 2.1_
  - Verify: `<command>` → <observable result>

## Notes

- `*` marks an optional leaf. `/spec-run` asks if it runs.
- <a constraint to remember>

## Task Dependency Graph

```json
{
  "waves": [
    { "id": 0, "slices": ["1"] },
    { "id": 1, "slices": ["2"] }
  ]
}
```
````
