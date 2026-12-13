---
name: spec-new
description: "Start a spec with one of four workflows: Requirements-First, Design-First, Bugfix or Quick Plan."
argument-hint: "[feature or bug description]"
disable-model-invocation: true
triggers: [user]
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion, Task
---

Read the harness rules in `<root>/shared/harness.md` before you do other work. `<root>` is two levels above the folder of this file.
If you do not know the path of this file, find `<root>`. It is the folder that holds `skills/spec-new/SKILL.md` and `shared/harness.md`.
Run the setup gate in `<root>/shared/harness.md` before step 1.

Input: $ARGUMENTS

## Steps

1. **Name the spec.**
   - Make a kebab-case name from the input.
   - If the input is empty, ask the user what to build or fix.
   - If `docs/specs/<name>/` exists, ask: Resume this spec | Use a new name.
   - Done when: no other spec in `docs/specs/` has this name.
2. **Check the size.** If the input names a workflow, go to step 3. If the change is a typo or a one-line change, tell the user that a spec is not necessary. Make the change directly, then stop.
3. **Pick the workflow.** If the input names a workflow, use it. Else ask the user. Use these options:
   - Requirements-First: the need is clear, and the architecture is open.
   - Design-First: the team already chose the stack or the architecture.
   - Bugfix: the change fixes a defect, and regressions are costly.
   - Quick Plan: the feature is familiar. One pass, no gates.
   - Done when: the workflow is chosen.
4. **Create the state.** Create the spec folder and `.spec.json` per `<root>/shared/state.md`.
5. **Run the workflow.** Read only the file of the chosen workflow:
   - Requirements-First: `<root>/shared/workflows/requirements-first.md`
   - Design-First: `<root>/shared/workflows/design-first.md`
   - Bugfix: `<root>/shared/workflows/bugfix.md`
   - Quick Plan: `<root>/shared/workflows/quick-plan.md`
