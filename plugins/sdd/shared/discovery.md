# Discovery

Goal: the user and the agent share one picture of what to build before any requirement exists. The output is `brief.md`.

## Definitions

- **Intent**: who the users are, why the work starts now, what success looks like, the binding constraint, what is not in scope, and the direction. Detail rules are not intent. Examples of detail rules: bounds, formats, rounding, edge behavior. Step 5 collects the detail rules.
- **Predict test**: you can predict the answers of the user to the next three intent questions that you would ask. If the test passes, you and the user share the intent.
- **Scout report**: the code facts from `spec-scout`: the owner, the flow, prior art and the record. Take code facts from the scout report. Ask the user only for intent.

## Steps

1. **Read the context.**
   - Read the prompt, the pasted documents, the files that the prompt names, and the manifest.
   - If the idea touches existing code, dispatch `spec-scout` per `<root>/shared/harness.md`. Give it the idea text, the named files and `<root>`.
   - If the idea does not touch existing code, write "greenfield".
   - Done when: you read every named file, and you have the scout report or you wrote "greenfield".
2. **Show your hypothesis.**
   - Write one sentence that says what the user wants and why.
   - Add your confidence as a percentage from 0% to 100%. If the confidence is below 70%, name the missing facts.
   - Show the hypothesis and the confidence to the user. Also show the OWNER line, every RECORD constraint and the OPEN line from the scout report.
   - If the user corrects the map, the correction is a code fact. It replaces the line in the scout report.
   - Done when: the user sees the hypothesis and the confidence.
3. **Interview the user.**
   - Ask one intent question in each call. Each answer changes the next question.
   - Ask about the gaps in this order: who, why now, success, binding constraint, not doing. Skip a gap when the prompt or the scout report fills it.
   - Each question covers one gap. Give your **guess** as the first option, with its reason. Then give one or two other options.
   - If a RECORD constraint fits the gap, use it as the guess. Give its sha or PR as the reason.
   - After each answer, write one line with the updated hypothesis and confidence.
   - Some answers state what the user thinks they should want. Examples: a buzzword, a convention, "best practice", "I should probably". For such an answer, ask: "If you did not have to justify this to anyone, what would you want?"
   - If the user says skip, go to step 6. Put the open gaps under Open Questions.
   - If you asked 6 questions and the confidence does not go up, stop the interview. Say which facts are missing. Ask: Reframe the idea | Continue.
   - Done when: the predict test passes. If it passes at step 2, ask zero questions.
4. **Compare directions.** If the user or the code sets the approach, go to step 5. Else do these steps:
   1. Diverge. Write 4–6 variations. Each variation uses one lens and has one reason. The lenses are: simplest version, inversion, audience shift, constraint removed, combine with existing code (start from PRIOR ART), and 10x scale.
   2. Converge. Group the variations into 2–3 directions. For each direction, write the user value, the hardest part, the bet (an assumption that nobody checked), and the killer (what makes it fail). If the record shows that the team tried and dropped a direction, the cited reason is its killer.
   3. Recommend. Recommend one direction and give the reason. If a direction is weak, say that it is weak. Ask the user to pick. Give one option for each direction.
   - Done when: the user picked one direction.
5. **Ask about rules.**
   - Pick a maximum of 4 open rules. Pick only rules whose answer changes a component or the Success line.
   - Ask these rules in one call. Give your guess as the first option.
   - Put each other open rule under Assumptions in the brief, with your guess.
   - A rule refines a behavior that Outcome already has. If an answer adds a behavior (a new method, a new input or a new state), put it under Open Questions.
   - If the code already sets a rule (a MODULES convention), write it as an assumption that cites `file:line`. Ask only if the user wants to break the convention.
   - Done when: you asked 4 rules or fewer, and every other open rule is an assumption.
6. **Write the brief.**
   - Write `brief.md` per `<root>/shared/artifacts/brief.md`. Use the words of the user.
   - Fill Context from the scout report and from the corrections of the user.
   - Set the `brief` phase to `draft`. Then run the gate per `<root>/shared/gate.md`.
   - Done when: the `brief` phase is `approved`.
