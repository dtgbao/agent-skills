---
name: spec-analyze
description: "Find gaps, conflicts, and ambiguity in a spec's requirements before design."
argument-hint: "<spec-name>"
disable-model-invocation: true
triggers: [user]
allowed-tools: Read, Edit, Glob, Grep, AskUserQuestion, Task
---

Harness rules: `<root>/shared/harness.md`. `<root>` = two levels above this file's directory. Read the rules first.
Path of this file unknown → find `<root>`: the directory that holds `skills/spec-analyze/SKILL.md` and `shared/harness.md`. Devin: `devin plugins info sdd`, line `source:`. Else search plugin caches (`~/.claude/plugins`, `~/.local/share/devin`, `~/.copilot/installed-plugins`, `~/.codex`, `~/.cursor`).

Spec: $ARGUMENTS. No name → list `docs/specs/*`, ask which.

## Steps

1. Load. Read `requirements.md` (or `bugfix.md`) + `.spec.json`.
   - Done when: file read, state read.
2. Analyze. Dispatch `spec-analyst` subagent with file path. Subagent returns findings.
   - Done when: findings list or `NO FINDINGS` returned.
3. Resolve. Walk findings high → low. Ask (group related, ≤4 per call): option A | option B | Defer.
   - Done when: every finding resolved or deferred.
4. Apply. Edit artifact per chosen options. Deferred → append under `## Open Questions`.
   Artifact was `approved` → mark later phases `stale` per `<root>/shared/state.md`.
5. Recheck. Dispatch `spec-analyst` again. Repeat steps 3–4 until `NO FINDINGS` or only deferred remain. Max 3 rounds.
   - Done when: no open non-deferred finding.
