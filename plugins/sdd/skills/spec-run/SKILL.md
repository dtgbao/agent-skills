---
name: spec-run
description: "Run the slices of a spec: one at a time, in parallel waves, or all in one runner."
argument-hint: "<spec-name> [task-id] [--mode single|waves|all] [--optional|--no-optional]"
disable-model-invocation: true
triggers: [user]
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, AskUserQuestion, Task
---

Read the harness rules in `<root>/shared/harness.md` before you do other work. `<root>` is two levels above the folder of this file.
If you do not know the path of this file, find `<root>`. It is the folder that holds `skills/spec-run/SKILL.md` and `shared/harness.md`.
Run the setup gate in `<root>/shared/harness.md` before step 1.

Arguments: $ARGUMENTS

You are the orchestrator. You own `tasks.md` and `.spec.json`. The `spec-task-runner` subagents own the code.

## Steps

1. **Read the state.** Read `.spec.json`. If the `tasks` phase is not `approved`, stop and tell the user to run `/spec-sync`.
   - If `.spec.json` has no `base` field, write it per `<root>/shared/state.md`. Use the output of `git rev-parse HEAD`.
2. **Check the graph.** Run `spec_lint` for the `tasks` phase per `<root>/shared/gate.md`. If it exits with code 1, show the error findings. Stop and tell the user to run `/spec-sync`.
3. **Find the scope.** The scope is the leaves marked `[ ]`. Leaves marked `[x]` stay out of the scope. A slice is in the scope when one or more of its leaves are in the scope. Ignore checkpoint items of an old `tasks.md`.
   - If the arguments give a task id, the scope is that leaf only, also when it is a `*` leaf. The mode is `single`.
   - Optional leaves: if the arguments give `--optional`, keep the `*` leaves. If they give `--no-optional`, remove them. Else, if the scope has `*` leaves, ask the optional question (step 4).
   - Done when: you know the in-scope leaves and slices, or you know which questions to ask.
4. **Ask the run questions.** Put the questions that apply in ONE ask call. If no question applies, go to step 5.
   - **Mode**, when the arguments give no `--mode` and no task id. Count the in-scope slices (S), leaves (L) and waves (W). Give each option a reason with these numbers. Put the recommended option first and add "(Recommended)" to its label.
     - Recommend `waves` when a wave has 2 or more in-scope slices. Reason: "<n> slices can run in parallel".
     - Else recommend `all` when S is 4 or less and L is 20 or less. Reason: "1 runner for S slices and L leaves. The graph has no parallel work".
     - Else recommend `waves`. Reason: "a fresh context for each of the S slices".
     - The reasons of the options: `single`: "you approve each slice before it runs. 1 runner for each slice". `waves`: "1 runner for each slice, W waves. Slices in one wave run in parallel". `all`: "1 runner and 1 context for S slices and L leaves. Cheapest. The context grows with each slice".
   - **Optional leaves**, per step 3. List the id and title of each `*` leaf. Options: Skip optional | Include optional.
   - Done when: the mode and the scope are known.
5. **Run the slices.** In every mode, give each runner the spec folder, `<root>` and its input per `<root>/agents/spec-task-runner.md`. Before a dispatch, mark each leaf of its input `[-]`.

   **single**: for each in-scope slice in wave order:
   1. Show the slice and its in-scope leaves. Ask: Run | Skip | Stop.
   2. Dispatch one `spec-task-runner` with that slice. `parallel` is `no`.
   - For a task id, dispatch one runner for the leaf, with the role of the leaf (see below).

   **waves**: for each wave in id order:
   1. Dispatch one `spec-task-runner` for each in-scope slice of the wave. Send all dispatches in ONE message, so the subagents run in parallel. `parallel` is `yes` when the wave has 2 or more in-scope slices. Else it is `no`.
   2. After a wave with 2 or more runners, compare the `FILES` of each report with the files that the leaves of its slice name. If a report has an extra file, or two reports have the same file, run the full test suite. Show the overlap and the result. Ask: Continue | Stop.
   3. If a report says `blocked` with `needs <file>`, add the file to the leaf that needs it. Run `spec_lint` again. If two slices of the wave now share a file, move the later slice to a new wave after this wave. Then run that slice again.

   **all**: dispatch one `spec-task-runner` with all in-scope slices in wave order. `parallel` is `no`.

   After each report:
   - Mark each leaf by its `LEAVES` line: `done` → `[x]`. `failed`, `blocked` or `not run` → `[ ]`.
   - If a slice failed or is blocked, show its block. Ask: Retry failed (a new runner from the failed slice) | Skip failed | Stop.
   - If a report holds a counterexample, follow step 5 of `<root>/shared/correctness.md`.

   The role of a leaf, only for a task-id run:
   - `test-first`: a test leaf, and one or more code leaves that it covers are not `[x]`. The new tests must fail.
   - `test-after`: a test leaf, and each code leaf that it covers is `[x]`. The new tests must pass.
   - A test leaf with "Preservation" in its title or in its property title is always `test-after`. Its tests pass on the code before the fix.
   - `code`: each other leaf. The tests that cover it must pass.
6. **Run the final check.** After the last runner, run the test and typecheck scripts from the manifest, and each `Verify:` line of the slices that this run completed.
   - After a task-id run, the tests of a `test-first` leaf whose code leaf is not `[x]` fail by design. Do not count those fails.
   - If a command fails, show the output and ask the user what to do.
7. **Report.** Show a table with these columns: slice, leaf, status, cycles, counterexample. In the cycles column, give the count of `red -> green` cycles and name each `passed at once` test. Then write one line with the result of the final check.
   - If this run marked a leaf `[x]`, set the `review` phase to `pending` per `<root>/shared/state.md`. Then tell the user to run `/spec-review <name>`.
   - Done when: each leaf in the scope is `[x]`, or the table lists it with a reason.
