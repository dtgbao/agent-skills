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
- The Introduction has the sub-sections Business Context, Success Criteria, Constraints and Out of Scope. Discovery fills them per `<root>/shared/discovery.md` step 5.
  - Business Context says who gets the benefit and why the work starts now, in the words of the user.
  - Each Success Criteria line is observable: a number, a state or a demo. Each line has one or more criteria.
  - Each Constraints line from the record cites a sha or a PR, or starts with `Inference:` or `Silent:`.
  - Out of Scope has one or more items. Each item has a reason. No criterion covers an Out of Scope item.

Skeleton:

```markdown
# Requirements Document

## Introduction

<what the feature does and who uses it, 1 paragraph>

### Business Context

<who gets the benefit and why the work starts now>

### Success Criteria

- <observable result: a number, a state or a demo>

### Constraints

- <binding limit>
- <record constraint> — <sha | PR #n>

### Out of Scope

- <item> — <reason>

## Glossary

- **<Term>**: <definition>

## Requirements

### Requirement 1: <title>

**User Story:** As a <role>, I want <capability>, so that <benefit>.

#### Acceptance Criteria

1. WHEN <trigger>, THE <System> SHALL <response>.
2. IF <condition>, THEN THE <System> SHALL <response>.
```
