# requirements.md

Write the criteria per `<root>/shared/ears.md`.

Done when:

- `spec_lint` passes for the `requirements` phase. See `<root>/shared/gate.md`.
- Each requirement has one or more criteria. The criteria have the numbers `N.M`.
- Each criterion matches one EARS pattern. It states one behavior and has one observable assertion.
- Each system term and each actor term is in the Glossary.
- Each input has a bound or a format: length, range or type.
- Each happy-path criterion has one or more failure or edge criteria. Examples: invalid input, a dependency is down, empty input, concurrent calls.
- No criterion uses an adjective without a measure. Examples of such adjectives: "fast", "secure", "user-friendly".
- If a brief exists, these rules also apply:
  - The scope is the Outcome of the brief.
  - Each Success line has one or more criteria.
  - No criterion covers a Not Doing item.

Skeleton:

```markdown
# Requirements Document

## Introduction

<what the feature does and who uses it, 1 paragraph. If a brief exists, use its Problem and Users.>

## Glossary

- **<Term>**: <definition>

## Requirements

### Requirement 1: <title>

**User Story:** As a <role>, I want <capability>, so that <benefit>.

#### Acceptance Criteria

1. WHEN <trigger>, THE <System> SHALL <response>.
2. IF <condition>, THEN THE <System> SHALL <response>.
```
