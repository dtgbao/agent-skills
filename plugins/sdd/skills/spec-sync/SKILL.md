---
name: spec-sync
description: "Sync tasks.md with edited requirements/design and with work already in the codebase."
argument-hint: "<spec-name>"
disable-model-invocation: true
triggers: [user]
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion
---

Harness rules: `<root>/shared/harness.md`. `<root>` = two levels above this file's directory. Read the rules first.
Path of this file unknown → find `<root>`: the directory that holds `skills/spec-sync/SKILL.md` and `shared/harness.md`. Devin: `devin plugins info sdd`, line `source:`. Else search plugin caches (`~/.claude/plugins`, `~/.local/share/devin`, `~/.copilot/installed-plugins`, `~/.codex`, `~/.cursor`).

Spec: $ARGUMENTS. No name → list `docs/specs/*`, ask which.

Flow: upstream artifact leads, downstream follows.
- Requirements-First, Quick Plan: requirements → design → tasks
- Design-First: design → requirements → tasks
- Bugfix: bugfix → design → tasks

## Steps

1. Load. Read `.spec.json` + three artifacts. List `stale` phases.
2. Upstream first. Stale `design` (feature) or stale `requirements` (design-first) → propose refinement of that artifact, gate (`<root>/shared/gate.md`), before tasks.
   - Done when: no stale phase upstream of `tasks`.
3. Coverage. Build matrix: criterion ids ↔ `_Requirements:_` refs ↔ design components.
   - Done when: every criterion, ref, component classified: covered | uncovered | orphan.
4. Evidence. For every unchecked leaf: files named exist? symbols exported? tests exist and pass (run those files only)? Classify `done` (all three) | `partial` | `todo`. Cite path per verdict.
   - Done when: every unchecked leaf classified with evidence.
5. Propose. Table: add leaf (uncovered criterion), edit leaf, remove leaf (orphan), tick leaf (`done`). Show diff. Ask: Apply all | Pick | Cancel.
6. Apply. Keep ticked leaves, user-edited text, `*` marks. Rebuild graph for changed leaves per `<root>/shared/artifacts/tasks.md`. Set `tasks` phase `approved`.
   - Done when: every criterion covered by ≥1 leaf or user declined; every leaf in exactly one wave.
