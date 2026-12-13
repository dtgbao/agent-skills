# Design-First

Order: brief, design, requirements, tasks. Run the gate (`<root>/shared/gate.md`) after each artifact.

## Steps

1. **Discover.** Follow `<root>/shared/discovery.md`. If the user set the stack or the architecture, dispatch the scout with `directions: no`.
   - Done when: the `brief` phase is `approved`.
2. **Pick the level.** Ask: High-Level (architecture, flows, non-functional requirements) | Low-Level (interfaces, algorithms, pseudocode, data structures, non-functional properties).
3. **Read the context.** Read the existing architecture files and every constraint that the brief names.
   - Done when: you read every named constraint.
4. **Write the design.** Write `design.md` at the chosen level per `<root>/shared/artifacts/design.md`. Leave out the Correctness Properties and the test tables of Testing Strategy until step 8.
   - Done when: every item in the Done-when list of the artifact is true, except the items about properties and criteria.
5. **Run the gate.**
6. **Write the requirements.** Write `requirements.md` from the brief and the design per `<root>/shared/artifacts/requirements.md`. The scope is what the design supports.
   - Done when: every component has one or more criteria, and every item in the Done-when list of the artifact is true.
7. **Run the gate.** Ask the user: "Which user needs does this architecture miss?"
8. **Add the properties and the test cases.** Add the properties to `design.md` per `<root>/shared/correctness.md`. Add the test tables of Testing Strategy for each criterion. This edit does not make the requirements phase stale.
   - Done when: every item in the Done-when list of `design.md` is true.
9. **Run the gate on `design.md` again.** Use its count line.
10. **Write the tasks.** Write `tasks.md` per `<root>/shared/artifacts/tasks.md`.
    - Done when: every item in the Done-when list of the artifact is true.
11. **Run the gate.** Then tell the user to run `/spec-run <name>`.

The spec phases write only spec files. Code changes start with `/spec-run`.
