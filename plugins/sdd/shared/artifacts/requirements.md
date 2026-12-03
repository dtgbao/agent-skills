# requirements.md

Criteria in `<root>/shared/ears.md`.

Done when:
- every requirement has ≥1 criterion, numbered `N.M`
- every criterion matches one EARS pattern, one behavior, one observable assertion
- every system/actor term appears in Glossary
- every input has bound or format (length, range, type)
- every happy-path criterion has ≥1 failure or edge criterion (invalid input, dependency down, empty, concurrent)
- zero unmeasured adjectives ("fast", "secure", "user-friendly")
- brief exists → scope = brief Outcome; every Success line has ≥1 criterion; zero criteria for Not Doing items

Skeleton:

```markdown
# Requirements Document

## Introduction

<what feature does, who uses it, 1 paragraph; brief exists → its Problem and Users>

## Glossary

- **<Term>**: <definition>

## Requirements

### Requirement 1: <title>

**User Story:** As a <role>, I want <capability>, so that <benefit>.

#### Acceptance Criteria

1. WHEN <trigger>, THE <System> SHALL <response>.
2. IF <condition>, THEN THE <System> SHALL <response>.
```
