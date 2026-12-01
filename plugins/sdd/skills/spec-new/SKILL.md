---
name: spec-new
description: "Start a spec: Requirements-First, Design-First, Bugfix, or Quick Plan."
argument-hint: "[feature or bug description]"
disable-model-invocation: true
triggers: [user]
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion
---

Harness rules: `<root>/shared/harness.md`. `<root>` = two levels above this file's directory. Read the rules first.
Path of this file unknown → find `<root>`: the directory that holds `skills/spec-new/SKILL.md` and `shared/harness.md`. Devin: `devin plugins info sdd`, line `source:`. Else search plugin caches (`~/.claude/plugins`, `~/.local/share/devin`, `~/.copilot/installed-plugins`, `~/.codex`, `~/.cursor`).

Input: $ARGUMENTS

## Steps

1. Name. Kebab-case from input. Input empty → ask what to build or fix. `docs/specs/<name>/` exists → ask: resume or new name.
   - Done when: name unique.
2. Size. Typo or one-line change → say spec unneeded, do it direct, stop.
3. Workflow. Input names one → use it. Else ask, options below. Done when: workflow chosen.
   - Requirements-First: need clear, architecture open
   - Design-First: stack or architecture fixed first
   - Bugfix: defect, regressions costly
   - Quick Plan: familiar feature, one pass, no gates
4. State. Create dir + `.spec.json` per `<root>/shared/state.md`.
5. Run workflow. Read only the chosen file:
   - Requirements-First → `<root>/shared/workflows/requirements-first.md`
   - Design-First → `<root>/shared/workflows/design-first.md`
   - Bugfix → `<root>/shared/workflows/bugfix.md`
   - Quick Plan → `<root>/shared/workflows/quick-plan.md`
