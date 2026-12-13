# Design-First

Order: brief, design, requirements, tasks. Run the gate (`<root>/shared/gate.md`) after each artifact.

## Steps

1. **Discover.** Follow `<root>/shared/discovery.md`. If the user set the stack or the architecture, skip the Directions step of discovery.
   - Done when: the `brief` phase is `approved`.
2. **Pick the level.** Ask: High-Level (architecture, flows, non-functional requirements) | Low-Level (interfaces, algorithms, pseudocode).
3. **Read the context.** Read the existing architecture files and every constraint that the brief names.
   - Done when: you read every named constraint.
4. **Write the design.** Write `design.md` at the chosen level per `<root>/shared/artifacts/design.md`. Keep the Correctness Properties section empty until step 8.
   - Done when: every item in the Done-when list of the artifact is true, except the items about properties.
5. **Run the gate.**
6. **Write the requirements.** Write `requirements.md` from the brief and the design per `<root>/shared/artifacts/requirements.md`. The scope is what the design supports.
   - Done when: every component has one or more criteria, and every item in the Done-when list of the artifact is true.
7. **Run the gate.** Ask the user: "Which user needs does this architecture miss?"
8. **Add properties and write the tasks.** Add the properties to `design.md` per `<root>/shared/correctness.md`. Write `tasks.md` per `<root>/shared/artifacts/tasks.md`.
9. **Run the gate.** Then tell the user to run `/spec-run <name>`.

The spec phases write only spec files. Code changes start with `/spec-run`.
