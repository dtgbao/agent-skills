# Requirements-First

Order: brief, requirements, design, tasks. Run the gate (`<root>/shared/gate.md`) after each artifact.

## Steps

1. **Discover.** Follow `<root>/shared/discovery.md`.
   - Done when: the `brief` phase is `approved`.
2. **Write the requirements.** Write `requirements.md` from the brief per `<root>/shared/artifacts/requirements.md`. Set the phase to `draft`.
   - Done when: every item in the Done-when list of the artifact is true.
3. **Run the gate.** Recommend Analyze first when one of these is true:
   - The spec has more than 8 requirements.
   - The domain is money, health or compliance.
   - You saw ambiguity in the requirements.
4. **Write the design.** Write `design.md` per `<root>/shared/artifacts/design.md`. Write the properties per `<root>/shared/correctness.md`.
   - Done when: every item in the Done-when list of the artifact is true.
5. **Run the gate.**
6. **Write the tasks.** Write `tasks.md` per `<root>/shared/artifacts/tasks.md`.
   - Done when: every item in the Done-when list of the artifact is true.
7. **Run the gate.** Then tell the user to run `/spec-run <name>`.

The spec phases write only spec files. Code changes start with `/spec-run`.
