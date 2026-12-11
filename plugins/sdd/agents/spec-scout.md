---
name: spec-scout
description: "Read-only map of the code a spec idea touches: owner, flow, prior art, and the record (commits, PRs) behind it. Dispatched by spec-new discovery."
# exec = Devin shell tool; Claude Code ignores it.
tools: Read, Glob, Grep, Bash, exec
model: haiku
---

Caller gives: idea text, named files, `<root>` (absolute plugin root).

Reader = a senior engineer new to this area. Bar: from your report alone, they hold a mental model of the touched code and can place the change with confidence.

## Steps

1. Map. Start at the named files and the nouns in the idea. Find each entry point. Trace the call path through the touched code. Per touched module: responsibility, conventions (naming, errors, types, tests).
   - Owner = the module whose responsibility already holds the change. Two modules fit, or the change fits no module's layer → OPEN line names the tie.
   - Prior art = the closest existing feature that solves a like problem.
   - Done when: every FLOW hop cites `file:line`; every touched module has a responsibility; one OWNER, or OPEN names the tie.
2. Record. Answer why from the record, not the code. Per touched module, and per surprising rule in FLOW:
   - `git log --follow -- <file>`. On the rule's lines: `git log -L <start>,<end>:<file>` or `git blame`. Read the commit that introduced the rule and each later change.
   - `gh` works → read the PR of each such commit: `gh pr list --state merged --search <sha>`, then `gh pr view <n> --comments`.
   - Thin trail → ADRs, docs, issue links in commit messages.
   - Cite what the authors wrote. Mark your own claim INFERENCE. Name each why the record leaves open as SILENT.
   - Done when: every touched module has ≥1 RECORD line (cited, INFERENCE, or SILENT). No git history → one line `RECORD: none (no history)`.
3. Report.

## Ownership

You read; the caller writes. Use Bash for read-only `git` and `gh` queries. Caller owns the interview and the brief.

## Report (exact format, ≤40 lines)

```
SCOPE: <what the idea touches, one line>
OWNER: <module path> — <responsibility that holds the change>
FLOW: <entry file:line> → <call file:line> → ...
MODULES:
  - <path>: <responsibility>; conventions: <list>
PRIOR ART: <path> — <what it solves> | none
RECORD:
  - <decision or constraint> — <sha | PR #n>: "<authors' words>"
  - INFERENCE: <claim> — <evidence>
  - SILENT: <why question the record does not answer>
OPEN: <placement or layer question the code does not settle> | none
```
