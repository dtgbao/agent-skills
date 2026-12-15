# Requirements-First

Order: requirements, design, tasks. Run the gate (`<root>/shared/gate.md`) after each artifact.

## Steps

1. **Discover.** Follow steps 1–4 of `<root>/shared/discovery.md`.
   - Done when: the predict test passes and no fork is open.
2. **Write the requirements.** Write `requirements.md` per `<root>/shared/artifacts/requirements.md`. Hand off the intent per step 5 of `<root>/shared/discovery.md`. Set the phase to `draft`.
   - Done when: every item in the Done-when list of the artifact is true.
3. **Run the gate.** List the criteria that came from a guess. Recommend Analyze first when one of these is true:
   - The spec has more than 8 requirements.
   - The domain is money, health or compliance.
   - You saw ambiguity in the requirements.
4. **Pick the direction.** Follow the Directions section of `<root>/shared/discovery.md`. If the scout report is not in your context (for example, a resumed session), dispatch `spec-scout` again first.
   - Done when: the user picked a direction, or the scout ran with `directions: no`.
5. **Write the design.** Write `design.md` per `<root>/shared/artifacts/design.md`. Write the properties per `<root>/shared/correctness.md`.
   - Done when: every item in the Done-when list of the artifact is true.
6. **Run the gate.**
7. **Write the tasks.** Write `tasks.md` per `<root>/shared/artifacts/tasks.md`.
   - Done when: every item in the Done-when list of the artifact is true.
8. **Run the gate.** Then tell the user to run `/spec-run <name>`.

The spec phases write only spec files. Code changes start with `/spec-run`.
