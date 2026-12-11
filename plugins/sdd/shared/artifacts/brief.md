# brief.md

Done when:
- Problem = one "How might we …?" sentence
- every Intent line holds one fact in the user's words; Success is observable (number, state, or demo)
- Not Doing has ≥1 item, each with a reason
- every assumption has a check (how to prove it true or false)
- directions step ran → chosen direction with reason, every rejected direction with one-line reason
- Context = "Greenfield", or Owner and Flow filled; every Record line cites a sha or PR, or starts with `Inference:` or `Silent:`

Skeleton:

```markdown
# Brief: <feature>

## Problem

How might we <...>?

## Intent

- Outcome: <one line>
- Users: <who benefits>
- Why now: <what changed>
- Success: <observable result>
- Constraint: <binding limit>

## Context

<"Greenfield", or:>

- Owner: `<module path>` — <responsibility that holds the change>
- Flow: `<entry>` → `<call>` → ...
- Prior art: `<path>` — <what it solves> | none
- Record: <decision or constraint> — <sha | PR #n>

## Direction

<chosen direction and why, 1 paragraph>

- Rejected: <direction> — <reason>

## Assumptions

- <bet> — check: <how>

## Not Doing

- <item> — <reason>

## Open Questions

- <question>
```
