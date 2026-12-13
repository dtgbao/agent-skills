# Discovery

Goal: the user and the agent share one picture of what to build before any requirement exists. The output is `brief.md`.

## Definitions

- **Intent**: who the users are, why the work starts now, what success looks like, the binding constraint, what is not in scope, and the direction. Detail rules are not intent. Examples of detail rules: bounds, formats, rounding, edge behavior. Step 5 collects the detail rules.
- **Predict test**: you can predict the answers of the user to the next three intent questions that you would ask. If the test passes, you and the user share the intent.
- **Scout report**: the report from `spec-scout`. It has two blocks:
  - FACTS: the owner, the flow, prior art and the record. Take code facts only from FACTS.
  - IDEAS: readings, variations, forks and Not Doing items. IDEAS are candidates, not facts.
- **Fork**: one intent decision where the readings split. A fork covers one gap: who, why now, success, constraint or not doing. Step 4 adds the direction fork.
- **Closed fork**: a fork that one of these settles: an answer of the user, the prompt, a FACTS line, or a skip of the user.

## Steps

1. **Read the context.**
   - Read the prompt, the pasted documents, the files that the prompt names, and the manifest.
   - Dispatch `spec-scout` per `<root>/shared/harness.md`. Give it the idea text, the named files, `<root>` and two flags:
     - `greenfield: yes` if the idea does not touch existing code. Else `greenfield: no`.
     - `directions: no` if the user or the code already sets the approach. Else `directions: yes`.
   - Done when: you read every named file, and you have the scout report.
2. **Show your hypothesis.**
   - Pick the reading that fits the prompt best. Write one sentence that says what the user wants and why.
   - Add your confidence as a percentage from 0% to 100%. If the confidence is below 70%, name the missing facts.
   - Show the hypothesis and the confidence to the user. Also show the OWNER line, every RECORD constraint and the OPEN line from FACTS.
   - Write all of this as text before your first ask call. Also start the question text of the first ask call with `Hypothesis (<n>%): <sentence>`.
   - If the user corrects the map, the correction is a code fact. It replaces the line in FACTS.
   - Done when: the user sees the hypothesis and the confidence.
3. **Interview the user.**
   - Ask about the open forks in this gap order: who, why now, success, constraint, not doing. Ask one fork in each call. Do not put two gaps in one question.
   - Give your **guess** as the first option, with its reason. The guess is the lean of the fork. If a RECORD constraint fits the fork, use it as the guess, and give its sha or PR as the reason. Then give the other options of the fork.
   - After each answer, do these steps:
     1. Write one line with the updated hypothesis and confidence.
     2. Close each fork that the answer settles.
     3. If the answer opens a new decision, add a fork for it.
     4. If the answer rules out every reading, write a new reading from the answer. Then write 4–6 new variations with the lenses in `<root>/agents/spec-scout.md` step 3.
   - Some answers state what the user thinks they should want. Examples: a buzzword, a convention, "best practice", "I should probably". For such an answer, ask: "If you did not have to justify this to anyone, what would you want?"
   - If the user says skip, close each open fork. Put its lean under Assumptions in the brief. If the lean changes Outcome, put the fork under Open Questions. Then go to step 4.
   - If you asked 6 questions and the confidence does not go up, stop the interview. Say which facts are missing. Ask: Reframe the idea | Continue.
   - Done when: the predict test passes and no fork is open. If both are true at step 2, ask zero questions.
4. **Compare directions.** If the scout ran with `directions: no`, go to step 5. Else do these steps:
   1. Group the variations into 2–3 directions. You can add a variation that the closed forks suggest.
   2. For each direction, write the user value, the hardest part, the bet (an assumption that nobody checked), and the killer (what makes it fail). If the record shows that the team tried and dropped a direction, the cited reason is its killer.
   3. Show the directions as a table. Recommend one direction and give the reason. If a direction is weak, say that it is weak.
   4. Ask the direction fork. Give one option for each direction. The recommended direction is the first option.
   - Ask the direction fork also when an earlier reply tells you to pick. A reply that gives the pick to you is not a decision.
   - Done when: the user picked one direction in reply to the direction fork.
5. **Ask about rules.**
   - Pick a maximum of 4 open rules. Pick only rules whose answer changes a component or the Success line.
   - Ask these rules in one call. Give your guess as the first option.
   - Put each other open rule under Assumptions in the brief, with your guess.
   - A rule refines a behavior that Outcome already has. If an answer adds a behavior (a new method, a new input or a new state), put it under Open Questions.
   - If the code already sets a rule (a MODULES convention), write it as an assumption that cites `file:line`. Ask only if the user wants to break the convention.
   - Done when: you asked 4 rules or fewer, and every other open rule is an assumption.
6. **Write the brief.**
   - Write `brief.md` per `<root>/shared/artifacts/brief.md`. Use the words of the user.
   - Fill Context from FACTS and from the corrections of the user. Fill Not Doing from the closed not-doing forks and the NOT DOING items that the user did not reject.
   - Set the `brief` phase to `draft`. Then run the gate per `<root>/shared/gate.md`.
   - Done when: the `brief` phase is `approved`.
