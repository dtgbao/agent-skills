# design.md

Done when:
- every criterion maps to ≥1 component or property (cite `_Requirements: x.y_` on component)
- every external dependency has Error Handling entry
- every component has interface sketch (signature or type); existing interface or model changes → `diff`
- ≥1 Mermaid diagram
- new project → Project Hierarchy present; new feature or module → Module Hierarchy present
- every component in Components and Interfaces appears in Module Hierarchy (when present)
- Testing Strategy lists every property from `<root>/shared/correctness.md`
- every non-functional constraint (latency, security, compliance) has an owner component
- brief exists → approach follows brief Direction; brief Constraint has an owner component

Visuals:
- Pick the smallest view that makes the point clear. Use only the views the design needs.
- Put each visual next to the short text it supports.
- Keep only the calls, files, props, states, and boundaries the design needs.
- Shape exists and changes → `diff` in that shape. Mostly new, or order and ownership matter → full block.

| Point                                 | View                                             | Section                 |
| ------------------------------------- | ------------------------------------------------ | ----------------------- |
| Project layout, file responsibility   | shallow file tree, `# responsibility` per entry  | Project Hierarchy       |
| UI or module structure                | component/module tree: path, state, boundaries   | Module Hierarchy        |
| Component interaction, control/data   | Mermaid `flowchart` or `sequenceDiagram`         | Flow                    |
| Runtime call order                    | call tree                                        | Components, Fix         |
| Logic or algorithm                    | pseudocode                                       | Components              |
| Copyable target shape                 | full code block (signature, type)                | Components, Data Models |
| Change to existing interface or model | `diff` of signature, type, or schema             | Components, Data Models |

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

<approach, 1 paragraph>

**Key design decisions:**
- <decision>: <reason>

## Architecture

### Project Hierarchy

<new project only: shallow file tree, `# responsibility` per entry>

### Module Hierarchy

<new feature or module: component or module tree with paths, state, boundaries; existing tree → `diff`>

### Flow

<mermaid diagram + request/data flow, numbered>

## Components and Interfaces

### <Component> (`<path>`)

<responsibility, interface sketch; new → full block, existing → `diff`>

_Requirements: x.y_

## Data Models

<schemas, env vars, types; new → full block, existing → `diff`>

## Correctness Properties

### Property N: <title>

*For any* <inputs with precondition>, <system> SHALL <invariant>.

**Validates: Requirements x.y**

## Error Handling

<per failure: cause, behavior, user-visible result>

## Testing Strategy

<unit, property, integration; library; iteration count>
```

Skeleton (bugfix) — replace middle sections:

```markdown
## Root Cause

<cause, evidence `file:line`>

## Fix

<change, affected components, constraints; shape changes → `diff` of call tree, component tree, file tree, interface, or model>

## Validation Properties

- Fix check: *for any* input where bug condition holds, <system> SHALL <expected>.
- Preservation: *for any* input where bug condition fails, <system> SHALL <unchanged>.

## Regression Strategy

<what pins existing behavior>
```
