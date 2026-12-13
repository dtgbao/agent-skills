# bugfix.md

Write the criteria per `<root>/shared/ears.md`. Use the bugfix forms.

Done when:

- `spec_lint` passes for the `requirements` phase. See `<root>/shared/gate.md`.
- The repro steps are exact. They give the start state, the input and the observed result.
- Each Current item `1.n` has an Expected item `2.n` with the same condition.
- The Unchanged items cover each neighbor path that the user named or that the code shows.
- Each item has one observable assertion.

Skeleton:

```markdown
# Bugfix Requirements Document

## Introduction

<bug summary, impact, repro steps>

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN <condition> THEN the system <incorrect behavior>

### Expected Behavior (Correct)

2.1 WHEN <condition> THEN the system SHALL <correct behavior>

### Unchanged Behavior (Regression Prevention)

3.1 WHEN <condition> THEN the system SHALL CONTINUE TO <existing behavior>
```
