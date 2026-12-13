# brief.md

Done when:

- The Problem section is one "How might we …?" sentence.
- Each Intent line holds one fact in the words of the user.
- The Success line is observable: a number, a state or a demo.
- Not Doing has one or more items. Each item has a reason.
- Each assumption has a check that shows it true or false.
- If the Compare directions step of discovery ran, the brief shows the chosen direction with its reason. It also shows each rejected direction with a one-line reason.
- Context is "Greenfield", or it has an Owner line and a Flow line.
- Each Record line cites a sha or a PR, or starts with `Inference:` or `Silent:`.

Skeleton:

```markdown
# Brief: <feature>

## Problem

How might we <...>?

## Intent

- Outcome: <one line>
- Users: <who gets the benefit>
- Why now: <what changed>
- Success: <observable result>
- Constraint: <binding limit>

## Context

<"Greenfield", or:>

- Owner: `<module path>` — <the responsibility that holds the change>
- Flow: `<entry>` → `<call>` → ...
- Prior art: `<path>` — <what it solves> | none
- Record: <decision or constraint> — <sha | PR #n>

## Direction

<the chosen direction and the reason, 1 paragraph>

- Rejected: <direction> — <reason>

## Assumptions

- <bet> — check: <how to check it>

## Not Doing

- <item> — <reason>

## Open Questions

- <question>
```
