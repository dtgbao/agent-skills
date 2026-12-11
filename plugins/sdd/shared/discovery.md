# Discovery

Goal: user and agent share one picture of what to build before any requirement exists. Output: `brief.md`.

**Predict test**: you can predict the user's answers to the next three intent questions you would ask. Pass = shared understanding of intent.

Intent = who, why now, success, binding constraint, not doing, direction. Detail rules (bounds, formats, rounding, edge behavior) are not intent; step 5 batches them.

**Scout report** = code facts: owner, flow, prior art, the record. Ask the user for intent. Take code facts from the report.

## Steps

1. Context. Read prompt, pasted docs, files it names, manifest. Idea touches existing code → dispatch `spec-scout` per `<root>/shared/harness.md` with idea text, named files, `<root>`. Else state "greenfield".
   - Done when: every named file read; scout report in hand, or "greenfield" stated.
2. Hypothesis. Write one sentence: what the user wants, and why. Add confidence 0–100%. Below 70% → name what is missing. Show both, plus the scout's OWNER, every RECORD constraint, and OPEN.
   - User corrects the map → the correction is a code fact. It replaces the report line.
   - Done when: hypothesis and confidence shown to user.
3. Interview. Ask one intent question per call: each answer reshapes the next question. Gap order: who, why now, success, binding constraint, not doing. Skip gaps the prompt or scout report fills.
   - Question = one gap. Options: your **guess** first, with its reason; then 1–2 alternatives.
   - RECORD constraint fits the gap → it is the guess; cite its sha or PR as the reason.
   - After each answer: one line with updated hypothesis and confidence.
   - "Should want" answer (buzzword, convention, "best practice", "I should probably") → ask: "If you did not have to justify this to anyone, what would you want?"
   - User says skip → go to step 6. Unfilled gaps go under Open Questions.
   - 6 questions and confidence not rising → stop. Say what is missing. Ask: Reframe the idea | Continue.
   - Done when: predict test passes (zero questions when it passes at step 2).
4. Directions. User or code fixes the approach → skip to step 5. Else:
   1. Diverge. 4–6 variations, one lens each, one reason each. Lenses: simplest version, inversion, audience shift, constraint removed, combine with existing code (start from PRIOR ART), 10x scale.
   2. Converge. Cluster into 2–3 directions. Per direction: user value, hardest part, bet (unchecked assumption), killer (what makes it fail). Direction the record shows was tried and dropped → its cited reason is the killer.
   3. Recommend one, with reason. Call a weak direction weak. Ask: one option per direction.
   - Done when: user picked one direction.
5. Rules. Pick ≤4 open rules whose answer changes a component or the Success line. Ask them in one call, guess first. Other open rules → brief Assumptions with your guess.
   - A rule refines a behavior already in Outcome. Added behavior (new method, new input, new state) goes to Open Questions.
   - Rule the code already fixes (a MODULES convention) → assumption citing `file:line`. Ask only to break the convention.
   - Done when: ≤4 rules asked; every other open rule listed as an assumption.
6. Brief. Draft `brief.md` per `<root>/shared/artifacts/brief.md`. Use the user's words. Fill Context from the scout report and map corrections. Set phase `draft`. Gate per `<root>/shared/gate.md`.
   - Done when: phase `brief` = `approved`.
