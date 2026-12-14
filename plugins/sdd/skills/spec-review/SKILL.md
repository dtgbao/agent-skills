---
name: spec-review
description: "Review the code of a spec after its tasks ran. Write review.md and send each finding back into the spec."
argument-hint: "<spec-name> [--base <ref>]"
disable-model-invocation: true
triggers: [user]
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion, Task
---

Read the harness rules in `<root>/shared/harness.md` before you do other work. `<root>` is two levels above the folder of this file.
If you do not know the path of this file, find `<root>`. It is the folder that holds `skills/spec-review/SKILL.md` and `shared/harness.md`.
Run the setup gate in `<root>/shared/harness.md` before step 1.

Arguments: $ARGUMENTS. If the user gives no name, list the folders in `docs/specs/` and ask which spec to use.

You are the orchestrator. You own `review.md`, `tasks.md`, the requirements file and `.spec.json`. The `spec-reviewer` subagents read the code and return findings. This skill writes only spec files. `/spec-run` makes each code fix.

## Steps

1. **Read the state.** Read `.spec.json` and `tasks.md`. If `phases` has no `review` key, add it per `<root>/shared/state.md`.
   - If the `tasks` phase is not `approved`, stop and tell the user to run `/spec-sync`.
   - If no leaf is `[x]`, stop and tell the user to run `/spec-run`.
   - The scope is the leaves marked `[x]`. If a leaf without `*` is `[ ]`, ask: Review the done leaves | Stop.
   - Done when: you have the list of the leaves in the scope.
2. **Pin the change.** The change is the code difference between the base and the working tree.
   - The base is the first of these that exists: the `--base` argument, the `base` field of `.spec.json`, the merge base of `HEAD` and the default branch. If none exists, ask the user for a commit.
   - Run `git rev-parse <base>`. Then run `git --no-pager diff --stat <base> -- . ':(exclude)docs/specs'` and `git ls-files --others --exclude-standard`. Spec files are not in the change.
   - If the base does not resolve, or the change is empty, stop. Tell the user the cause, and ask for `--base <ref>`.
   - If `.spec.json` has no `base` field, write the base SHA to it. Then each later round uses the same base.
   - The change is small when it has fewer than 150 changed source lines and fewer than 5 source files. Do not count tests, documents and lockfiles.
   - If `review.md` exists, this is a delta review. Its round is the round of that file plus 1. Keep the findings of that file for step 4. Else the round is 1.
   - Done when: you have the base SHA, the changed files, the size and the round.
3. **Dispatch the reviewers.** The axis files are `spec.md`, `standards.md` and `blast-radius.md` in `<root>/shared/review/`.
   - For a small change, dispatch one `spec-reviewer` with the three axis files.
   - Else dispatch one `spec-reviewer` for each axis file. Send all dispatches in ONE message, so the subagents run in parallel.
   - Give each reviewer: the spec folder, the base SHA, the leaf ids in the scope, its axis files and `<root>`.
   - Each reviewer starts from the code. The earlier findings stay with you.
   - Done when: each axis has a report with findings or `NO FINDINGS`.
4. **Write the report.** Write `review.md` per `<root>/shared/artifacts/review.md`. Set the `review` phase to `draft`.
   - If two findings name the same problem at the same lines, join them. Keep the higher severity and name the two axes.
   - Do the rate-up check of the artifact file.
   - In a delta review, compare each finding with the earlier findings. Compare the problem, not the title. Then apply the delta rules of the artifact file.
   - Show the path of the report and its Summary to the user.
   - Done when: every item in the Done-when list of the artifact is true.
5. **Resolve the findings.** Ask the user about each finding with the decision `open`, from high severity to low severity.
   - P0, P1 and P2: ask about each finding. Put a maximum of 4 findings in each call. Options: Fix | Waive. For Waive, the user gives a reason.
   - P3 and P4: ask one question for the group. Options: Fix all | Waive all | Pick.
   - For a finding with the route `spec`, show the proposed criterion in the question.
   - For a finding with the route `question`, ask its question. Give one option for each possible rule. If the answer agrees with the code, the decision is `waived: the user wants this behavior`. Else the route becomes `spec`, and the answer is the criterion.
   - Done when: the user gave a decision for each finding.
6. **Apply the decisions.**
   - Fix, route `code`: add one fix leaf to `tasks.md` per the Review fixes rules in `<root>/shared/artifacts/tasks.md`. The decision is `fix → leaf <N.M>`.
   - Fix, route `spec`: add the criterion to `requirements.md` or `bugfix.md` per `<root>/shared/ears.md`. The decision is `spec → criterion <N.M>`. Then set every later phase in `order` to `stale` per `<root>/shared/state.md`. `/spec-sync` adds the leaves for the new criterion.
   - Waive: the decision is `waived: <reason>`.
   - Write each decision in `review.md`. Then set the verdict again per the artifact file.
   - Done when: no finding has the decision `open`. The Review fixes slice is alone in the last wave, and the graph JSON parses.
7. **Close the round.**
   - If one or more findings have a `fix` or `spec` decision, tell the user the next commands in this sequence:
     1. `/spec-sync <name>`, only if a phase is `stale`.
     2. `/spec-run <name>`.
     3. `/spec-review <name>`, for the delta review.
   - Else run the gate per `<root>/shared/gate.md`. If the user picks Request changes, go back to step 5 for the findings that the user names.
   - Done when: the `review` phase is `approved`, or the user has the next command.
