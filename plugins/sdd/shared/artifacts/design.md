# design.md

Done when:

- `spec_lint` passes for the `design` phase. See `<root>/shared/gate.md`.
- Each criterion maps to one or more components or properties. Each component cites its criteria in a `_Requirements: x.y_` line.
- Each external dependency has an entry in Error Handling.
- Each component has an interface sketch: a signature or a type. If the design changes an existing interface or model, show the change as a `diff`.
- The design has one or more Mermaid diagrams.
- If the spec is for a new project, the design has a Project Hierarchy. If the spec is for a new feature or module, the design has a Module Hierarchy.
- If a Module Hierarchy exists, each component in Components and Interfaces is in it.
- Testing Strategy lists each property from `<root>/shared/correctness.md`.
- Each property has a `**Generators:**` line with the strategy and the range of each input.
- Each criterion has one or more rows in the test tables of Testing Strategy, or a property. Each row has a concrete input and a concrete expected result. The rows include each boundary value of the criterion. In a bugfix spec, this rule applies to the Expected and Unchanged items.
- Testing Strategy holds only the sub-sections that have tests. Omit a sub-section that has no test.
- If the Flow runs 2 or more components together, Testing Strategy has Integration tests. If you omit them, give the reason at the gate.
- If the design changes an existing public interface, stored data, configuration or a file format, the design has a Migration and Compatibility section. Each row says if the change is breaking. A breaking row has a migration step. Each row names the existing tests or the Testing Strategy rows that keep the old behavior. Omit the section when the design adds only new code.
- Each non-functional constraint has an owner component. Examples: latency, security, compliance.
- If the Directions step of `<root>/shared/discovery.md` ran, Key design decisions names the chosen direction with its reason. It has one `Rejected <direction>: <reason>` line for each other direction.
- Each binding constraint from discovery has an owner component.

## Testing Strategy sub-sections

Use these sub-sections in this order. Omit each sub-section that has no test.

| Sub-section | What a row tests | Column 2 |
|---|---|---|
| Unit tests | One component in isolation, on a normal input | The input or the start state |
| Edge cases | One component on an invalid, empty, boundary, duplicate or concurrent input | The input or the start state |
| Example-based tests | A user scenario of 2 or more steps, end to end | The steps |
| Integration tests | 2 or more components that run together | The components and the steps |
| Property tests | One property from Correctness Properties | Not a case table. Use the columns Property, Test file and Iterations. |

The four case tables use the columns `Test | <column 2> | Expected result | Criteria`. Each test leaf in `tasks.md` copies its rows as `Test:` lines.

## Visuals

- Pick the smallest view that makes the point clear. Use only the views that the design needs.
- Put each visual next to the short text that it supports.
- Show only the calls, files, props, states and boundaries that the design needs.
- If a shape exists and the design changes it, show a `diff` of that shape. If the shape is mostly new, or order and ownership are important, show the full block.

Use this table to pick a view:

| Point to make | View | Section |
|---|---|---|
| Project layout and the responsibility of each file | A shallow file tree with a `# responsibility` comment on each entry | Project Hierarchy |
| UI or module structure | A component or module tree with paths, state and boundaries | Module Hierarchy |
| How components interact, and the control or data flow | A Mermaid `flowchart` or `sequenceDiagram` | Flow |
| The order of calls at runtime | A call tree | Components, Fix |
| Logic or an algorithm | Pseudocode | Components |
| A target shape that a developer can copy | A full code block with the signature or type | Components, Data Models |
| A change to an existing interface or model | A `diff` of the signature, type or schema | Components, Data Models |

Examples, in order: a file tree, a component tree, a file tree `diff`, an interface `diff` and a model `diff`.

```text
src/
├── commands/       # parses user actions
├── sessions/       # owns session state
└── transport/      # sends API requests
```

```tsx
<SessionPage> (apps/web/src/routes/session.tsx)
  useSessionEvents()
  <SessionToolbar>
    <RunSkillButton> (packages/ui)
```

```diff
 src/
 ├── sessions/
+├── coupons/        # validates and applies codes
 └── transport/
```

```diff
 class Cart:
     def add(self, sku: str, qty: int) -> None
+    def apply_coupon(self, code: str) -> Discount
     def total(self) -> Decimal
```

```diff
 @dataclass
 class Order:
     id: str
     items: list[LineItem]
+    coupon_code: str | None = None
```

Skeleton (feature):

```markdown
# Design Document: <feature>

## Overview

<the approach, 1 paragraph>

**Key design decisions:**
- <decision>: <reason>
- Rejected <direction>: <reason>

## Architecture

### Project Hierarchy

<new project only: a shallow file tree with a `# responsibility` comment on each entry>

### Module Hierarchy

<new feature or module: a component or module tree with paths, state and boundaries. For an existing tree, show a `diff`.>

### Flow

<a Mermaid diagram and the numbered request or data flow>

## Components and Interfaces

### <Component> (`<path>`)

<the responsibility and the interface sketch. For a new interface, show the full block. For an existing interface, show a `diff`.>

_Requirements: x.y_

## <Cross-component flow> (optional)

<only for a flow that spans 2 or more components: authentication, storage, caching, routing or a data flow pattern. Use one section for each flow. Show it with the smallest view from the Visuals table. Cite its criteria in a `_Requirements: x.y_` line.>

## Data Models

<schemas, environment variables and types. For a new shape, show the full block. For an existing shape, show a `diff`.>

## Correctness Properties

### Property N: <title>

*For any* <inputs with precondition>, <system> SHALL <invariant>.

**Generators:** <strategy and range for each input>

**Validates: Requirements x.y**

## Error Handling

<for each failure: the cause, the behavior and the result that the user sees>

## Migration and Compatibility

<only when the design changes an existing public interface, stored data, configuration or a file format>

| Change | Breaking | Migration step | Tests that keep the old behavior |
|---|---|---|---|
| <`signature`, schema or format before → after> | no | none | `<existing test>`, <Testing Strategy row> |
| <change> | yes | <the step that moves callers or data> | `<existing test>`, <Testing Strategy row> |

## Testing Strategy

<the test library and the runner. Omit each sub-section below that has no test.>

### Unit tests

| Test | Input or start state | Expected result | Criteria |
|---|---|---|---|
| <test name> | <concrete input> | <concrete result> | 1.1 |

### Edge cases

| Test | Input or start state | Expected result | Criteria |
|---|---|---|---|
| <test name> | <invalid, empty, boundary, duplicate or concurrent input> | <concrete result> | 1.2 |

### Example-based tests

| Test | Steps | Expected result | Criteria |
|---|---|---|---|
| <scenario name> | <step 1>, <step 2>, <step 3> | <concrete result> | 1.1, 2.1 |

### Integration tests

| Test | Components and steps | Expected result | Criteria |
|---|---|---|---|
| <test name> | <component A> → <component B>: <steps> | <concrete result> | 1.1 |

### Property tests

| Property | Test file | Iterations |
|---|---|---|
| Property 1: <title> | `<test file>` | 100 |
```

Skeleton (bugfix). Root Cause and Fix replace Architecture, Components and Interfaces, and Data Models. Validation Properties replaces Correctness Properties. Regression Strategy comes before Testing Strategy. Keep Overview, Error Handling and Testing Strategy. Keep Migration and Compatibility when the fix changes an existing public interface, stored data, configuration or a file format.

```markdown
## Root Cause

<the hypothesized cause and the evidence as `file:line`>

**Confirmed by:** `<exploration test name>` fails on the code before the fix with <the expected failure>.

## Fix

<the change, the affected components and the constraints. If a shape changes, show a `diff` of the call tree, component tree, file tree, interface or model.>

## Validation Properties

### Property 1: Fix check

*For any* input where the bug condition holds, <system> SHALL <expected>.

**Generators:** <strategy and range that produce the bug condition>

**Validates: Requirements 2.x**

### Property 2: Preservation

*For any* input where the bug condition does not hold, <system> SHALL <unchanged>.

**Generators:** <strategy and range that avoid the bug condition>

**Validates: Requirements 3.x**

### Property 3: <invariant> (optional)

<add Property 3 and later for each invariant that the fix must keep. Example: a fee is never negative. Use the same format.>

## Regression Strategy

<the tests that keep the existing behavior>
```
