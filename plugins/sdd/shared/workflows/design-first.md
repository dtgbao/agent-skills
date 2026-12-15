# Design-First

Order: design, requirements, tasks. Run the gate (`<root>/shared/gate.md`) after each artifact.

## Steps

1. **Discover.** Follow steps 1–4 of `<root>/shared/discovery.md`. If the user set the stack or the architecture, dispatch the scout with `directions: no`.
   - Done when: the predict test passes and no fork is open.
2. **Pick the level.** Ask: High-Level (architecture, flows, non-functional requirements) | Low-Level (interfaces, algorithms, pseudocode, data structures, non-functional properties).
3. **Read the context.** Read the existing architecture files and every constraint that discovery found. Then follow the Directions section of `<root>/shared/discovery.md`.
   - Done when: you read every constraint, and the user picked a direction or the scout ran with `directions: no`.
4. **Write the design.** Write `design.md` at the chosen level per `<root>/shared/artifacts/design.md`. Hand off the intent per the Design-First column of step 5 of `<root>/shared/discovery.md`. Leave out the Correctness Properties and the test tables of Testing Strategy until step 8.
   - Done when: every item in the Done-when list of the artifact is true, except the items about properties and criteria.
5. **Run the gate.** List the design decisions that came from a guess.
6. **Write the requirements.** Write `requirements.md` from discovery and the design per `<root>/shared/artifacts/requirements.md`. The scope is what the design supports. Fill the Introduction sub-sections from discovery. If discovery left one of them open, ask the user.
   - Done when: every component has one or more criteria, and every item in the Done-when list of the artifact is true.
7. **Run the gate.** Ask the user: "Which user needs does this architecture miss?"
8. **Add the properties and the test cases.** Add the properties to `design.md` per `<root>/shared/correctness.md`. Add the test tables of Testing Strategy for each criterion. This edit does not make the requirements phase stale.
   - Done when: every item in the Done-when list of `design.md` is true.
9. **Run the gate on `design.md` again.** Use its count line.
10. **Write the tasks.** Write `tasks.md` per `<root>/shared/artifacts/tasks.md`.
    - Done when: every item in the Done-when list of the artifact is true.
11. **Run the gate.** Then tell the user to run `/spec-run <name>`.

The spec phases write only spec files. Code changes start with `/spec-run`.
