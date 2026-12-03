# Discovery

Goal: user and agent share one picture of what to build before any requirement exists. Output: `brief.md`.

**Predict test**: you can predict the user's answers to the next three intent questions you would ask. Pass = shared understanding of intent.

Intent = who, why now, success, binding constraint, not doing, direction. Detail rules (bounds, formats, rounding, edge behavior) are not intent; step 5 batches them.

## Steps

1. Context. Read prompt, pasted docs, files it names, manifest, code the idea touches (modules, prior art, conventions).
   - Done when: every named file read; touched modules listed, or "greenfield" stated.
2. Hypothesis. Write one sentence: what the user wants, and why. Add confidence 0–100%. Below 70% → name what is missing. Show both.
   - Done when: hypothesis and confidence shown to user.
3. Interview. Ask one intent question per call: each answer reshapes the next question. Gap order: who, why now, success, binding constraint, not doing. Skip gaps the prompt fills.
   - Question = one gap. Options: your **guess** first, with its reason; then 1–2 alternatives.
   - After each answer: one line with updated hypothesis and confidence.
   - "Should want" answer (buzzword, convention, "best practice", "I should probably") → ask: "If you did not have to justify this to anyone, what would you want?"
   - User says skip → go to step 6. Unfilled gaps go under Open Questions.
   - 6 questions and confidence not rising → stop. Say what is missing. Ask: Reframe the idea | Continue.
   - Done when: predict test passes (zero questions when it passes at step 2).
4. Directions. User or code fixes the approach → skip to step 5. Else:
   1. Diverge. 4–6 variations, one lens each, one reason each. Lenses: simplest version, inversion, audience shift, constraint removed, combine with existing code, 10x scale.
   2. Converge. Cluster into 2–3 directions. Per direction: user value, hardest part, bet (unchecked assumption), killer (what makes it fail).
   3. Recommend one, with reason. Call a weak direction weak. Ask: one option per direction.
   - Done when: user picked one direction.
5. Rules. Pick ≤4 open rules whose answer changes a component or the Success line. Ask them in one call, guess first. Other open rules → brief Assumptions with your guess.
   - A rule refines a behavior already in Outcome. Added behavior (new method, new input, new state) goes to Open Questions.
   - Done when: ≤4 rules asked; every other open rule listed as an assumption.
6. Brief. Draft `brief.md` per `<root>/shared/artifacts/brief.md`. Use the user's words. Set phase `draft`. Gate per `<root>/shared/gate.md`.
   - Done when: phase `brief` = `approved`.
