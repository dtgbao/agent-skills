# design.md

Done when:

- Each criterion maps to one or more components or properties. Each component cites its criteria in a `_Requirements: x.y_` line.
- Each external dependency has an entry in Error Handling.
- Each component has an interface sketch: a signature or a type. If the design changes an existing interface or model, show the change as a `diff`.
- The design has one or more Mermaid diagrams.
- If the spec is for a new project, the design has a Project Hierarchy. If the spec is for a new feature or module, the design has a Module Hierarchy.
- If a Module Hierarchy exists, each component in Components and Interfaces is in it.
- Testing Strategy lists each property from `<root>/shared/correctness.md`.
- Each non-functional constraint has an owner component. Examples: latency, security, compliance.
- If a brief exists, the approach follows the Direction of the brief. The Constraint of the brief has an owner component.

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

## Data Models

<schemas, environment variables and types. For a new shape, show the full block. For an existing shape, show a `diff`.>

## Correctness Properties

### Property N: <title>

*For any* <inputs with precondition>, <system> SHALL <invariant>.

**Validates: Requirements x.y**

## Error Handling

<for each failure: the cause, the behavior and the result that the user sees>

## Testing Strategy

<unit, property and integration tests, the test library, and the iteration count>
```

Skeleton (bugfix). These sections replace the middle sections of the feature skeleton:

```markdown
## Root Cause

<the cause and the evidence as `file:line`>

## Fix

<the change, the affected components and the constraints. If a shape changes, show a `diff` of the call tree, component tree, file tree, interface or model.>

## Validation Properties

- Fix check: *for any* input where bug condition holds, <system> SHALL <expected>.
- Preservation: *for any* input where bug condition fails, <system> SHALL <unchanged>.

## Regression Strategy

<the tests that keep the existing behavior>
```
