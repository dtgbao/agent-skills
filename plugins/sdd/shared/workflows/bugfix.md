# Bugfix

Order: bugfix, design, tasks. Run the gate (`<root>/shared/gate.md`) after each artifact.

## Steps

1. **Get the facts.** You need four facts: the exact repro steps, the current result, the expected result, and the behavior that must not change. If a fact is missing, ask for it. Ask a maximum of 4 questions.
   - Done when: you have all four facts.
2. **Write the bug analysis.** Write `bugfix.md` per `<root>/shared/artifacts/bugfix.md`. Set the phase to `draft`.
   - Done when: every item in the Done-when list of the artifact is true.
3. **Run the gate.**
4. **Find the root cause.** Follow the repro steps through the code. The root cause cites `file:line`.
   - Done when: the root cause explains every Current item, and it names the exploration test that confirms it.
5. **Write the design.** Write `design.md` with the bugfix skeleton per `<root>/shared/artifacts/design.md`.
   - Done when: every item in the Done-when list of the artifact is true.
6. **Run the gate.**
7. **Write the tasks.** Write `tasks.md` in the bugfix order per `<root>/shared/artifacts/tasks.md`.
   - Done when: every item in the Done-when list of the artifact is true.
8. **Run the gate.** Then tell the user to run `/spec-run <name>`.

If the root cause shows that the fix needs large new functionality, stop. Recommend a separate feature spec.
