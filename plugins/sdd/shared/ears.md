# EARS criteria

Write each criterion in one of these patterns. The subject of each criterion is a term from the Glossary.

| Pattern | Form |
|---|---|
| Ubiquitous | THE <System> SHALL <response> |
| Event | WHEN <trigger>, THE <System> SHALL <response> |
| State | WHILE <state>, THE <System> SHALL <response> |
| Unwanted | IF <condition>, THEN THE <System> SHALL <response> |
| Optional | WHERE <feature included>, THE <System> SHALL <response> |
| Complex | WHILE <state>, WHEN <trigger>, THE <System> SHALL <response> |

A bugfix spec uses these forms:

| Section | Form |
|---|---|
| Current | WHEN <condition> THEN the system <incorrect behavior> |
| Expected | WHEN <condition> THEN the system SHALL <correct behavior> |
| Unchanged | WHEN <condition> THEN the system SHALL CONTINUE TO <existing behavior> |

Rules:

- Each criterion states one behavior.
- Each criterion has one observable assertion. A test can fail on that assertion.
- Each number has a unit and a bound. Examples: "within 2 seconds", "1–50 characters".
