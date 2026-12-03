---
name: spec-sync
description: "Sync tasks.md with edited requirements/design and with work already in the codebase."
argument-hint: "<spec-name>"
disable-model-invocation: true
triggers: [user]
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion
---

Harness rules: `<root>/shared/harness.md`. `<root>` = two levels above this file's directory. Read the rules first.
Path of this file unknown → find `<root>`: the directory that holds `skills/spec-sync/SKILL.md` and `shared/harness.md`.

Spec: $ARGUMENTS. No name → list `docs/specs/*`, ask which.

Upstream artifact leads, downstream follows. Flow = `order` in `.spec.json` (`<root>/shared/state.md`):

- Requirements-First, Quick Plan: brief → requirements → design → tasks
- Design-First: brief → design → requirements → tasks
- Bugfix: bugfix → design → tasks

## Steps

1. Load. Read `.spec.json` + every artifact in `order`. List `stale` phases.
2. Upstream first. Every stale phase before `tasks`, in `order` → propose refinement of that artifact from the one above it, gate (`<root>/shared/gate.md`), before tasks.
   - Done when: no stale phase upstream of `tasks`.
3. Coverage. Build matrix: criterion ids ↔ `_Requirements:_` refs ↔ design components.
   - Done when: every criterion, ref, component classified: covered | uncovered | orphan.
4. Evidence. For every unchecked leaf: files named exist? symbols exported? tests exist and pass (run those files only)? Classify `done` (all three) | `partial` | `todo`. Cite path per verdict.
   - Done when: every unchecked leaf classified with evidence.
5. Propose. Table: add leaf (uncovered criterion), edit leaf, remove leaf (orphan), tick leaf (`done`). Show diff. Ask: Apply all | Pick | Cancel.
6. Apply. Keep ticked leaves, user-edited text, `*` marks. New leaf joins the slice whose behavior it extends; new behavior → new slice. Rebuild graph for changed leaves. Slice, sizing, wave rules: `<root>/shared/artifacts/tasks.md`. Set `tasks` phase `approved`.
   - Done when: every criterion covered by ≥1 leaf or user declined; every leaf in exactly one wave.
