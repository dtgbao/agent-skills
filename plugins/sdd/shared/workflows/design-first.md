# Design-First

Order: brief → design → requirements → tasks. Gate after each (`<root>/shared/gate.md`).

## Steps

1. Discover per `<root>/shared/discovery.md`. Stack or architecture the user fixed = fixed approach: skip its Directions step.
   - Done when: `brief` phase `approved`.
2. Level. Ask: High-Level (architecture, flows, NFRs) | Low-Level (interfaces, algorithms, pseudocode).
3. Context. Read existing architecture files and every constraint the brief names.
   - Done when: every named constraint read.
4. Draft `design.md` at chosen level per `<root>/shared/artifacts/design.md`. Properties list stays empty until step 6.
   - Done when: artifact's Done-when list holds, minus properties.
5. Gate.
6. Derive `requirements.md` from brief + design per `<root>/shared/artifacts/requirements.md`. Scope = what design supports.
   - Done when: every component has ≥1 criterion, artifact's Done-when list holds.
7. Gate. Prompt user: "Which user needs does this architecture miss?"
8. Add properties to `design.md` per `<root>/shared/correctness.md`. Draft `tasks.md` per `<root>/shared/artifacts/tasks.md`.
9. Gate. Then tell user: `/spec-run <name>`.

Spec phases write specs only. Code waits for `/spec-run`.
