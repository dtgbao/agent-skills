---
name: spec-sync
description: "Make tasks.md agree with the edited requirements or design, and with code that already exists."
argument-hint: "<spec-name>"
disable-model-invocation: true
triggers: [user]
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion
---

Read the harness rules in `<root>/shared/harness.md` before you do other work. `<root>` is two levels above the folder of this file.
If you do not know the path of this file, find `<root>`. It is the folder that holds `skills/spec-sync/SKILL.md` and `shared/harness.md`.

Spec: $ARGUMENTS. If the user gives no name, list the folders in `docs/specs/` and ask which spec to use.

The upstream artifact leads, and the downstream artifact follows. The flow is the `order` field in `.spec.json` (see `<root>/shared/state.md`):

- Requirements-First and Quick Plan: brief, requirements, design, tasks.
- Design-First: brief, design, requirements, tasks.
- Bugfix: bugfix, design, tasks.

The `review` phase is last in each flow. `/spec-review` owns `review.md`.

## Steps

1. **Read the spec.** Read `.spec.json` and each artifact in `order`. List the `stale` phases.
2. **Fix the upstream phases first.** For each `stale` phase before `tasks`, in `order`, do these steps:
   1. Propose changes to its artifact so that it agrees with the artifact above it. Each item in the Done-when list of the artifact template must stay true. Example: a new criterion gets rows in the test tables of `design.md`.
   2. Run the gate per `<root>/shared/gate.md`.
   - Do this before you change the tasks.
   - Done when: no phase before `tasks` is `stale`.
3. **Build the coverage matrix.** Map the criterion ids to the `_Requirements:_` references and to the design components.
   - Done when: each criterion, reference and component has one class: covered, uncovered or orphan.
4. **Find the evidence.** For each leaf that is not marked done, check three things:
   1. Do the files that the leaf names exist?
   2. Does the code export the symbols?
   3. Do the tests exist, and do they pass? Run only those test files.
   - If all three are true, the leaf is `done`. If only some are true, the leaf is `partial`. If none are true, the leaf is `todo`.
   - Cite a path for each verdict.
   - Done when: each leaf that is not done has a class and evidence.
5. **Propose the changes.** Show a table of the changes:
   - For each uncovered criterion, add a test leaf and a code leaf. The test leaf comes before the code leaf. Copy its `Test:` lines from the test tables of `design.md`.
   - Edit a leaf that does not agree with the artifacts.
   - Remove each orphan leaf. A leaf in a `Review fixes` slice cites a finding in `review.md`, so it is not an orphan.
   - Mark each `done` leaf with `[x]`.
   - If the graph lists leaf ids or `tasks.md` has checkpoint items, it is from sdd 1.x. Rebuild the graph with slice ids, and remove the checkpoint items.
   - Show the diff. Ask: Apply all | Pick | Cancel.
6. **Apply the changes.**
   - Keep the leaves marked `[x]`, the text that the user edited, and the `*` marks.
   - Put a new leaf in the slice whose behavior it extends. If the leaf adds a new behavior, make a new slice.
   - Build the graph again for the changed slices. The slice, sizing and wave rules are in `<root>/shared/artifacts/tasks.md`.
   - Renumber the slices to 1, 2, 3 with no gap only when no leaf of a renumbered slice is `[x]`. Else keep the ids.
   - Run `spec_lint` for the `tasks` phase per `<root>/shared/gate.md`. Fix each error finding.
   - Set the `tasks` phase to `approved`. If the `review` phase is `stale`, set it to `pending`.
   - Done when: one or more leaves cover each criterion, or the user declined the change. Each slice is in exactly one wave.
