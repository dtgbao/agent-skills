# Quick Plan

One pass. Ask the questions first. There are no gates between the artifacts.

## Steps

1. **Ask the questions.**
   - Run steps 1 and 2 of `<root>/shared/discovery.md`.
   - Then ask a maximum of 4 questions in each call, and use a maximum of 2 calls.
   - Ask about these gaps: success, not doing, constraint, edge cases, stack. Skip each gap that the prompt answers.
   - For each question, give your guess as the first option, with its reason.
   - Done when: each ambiguity that changes the design has an answer or an assumption. Put each assumption under Assumptions in the brief.
2. **Write all artifacts.** Write them in this order without a stop: `brief.md`, `requirements.md`, `design.md`, `tasks.md`.
   - The formats are in `<root>/shared/artifacts/`. Write the properties per `<root>/shared/correctness.md`.
   - Set the phase of each of the four artifacts to `draft`.
   - Done when: the four files exist, and every item in the Done-when list of each artifact is true.
3. **Ask for one decision.** Options: Approve all | Analyze requirements | Refine. If the user picks Approve all, set the phase of each of the four artifacts to `approved`. Then tell the user to run `/spec-run <name>`.

If the domain is new to you or the risk is high, recommend Requirements-First.
