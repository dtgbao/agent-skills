---
name: spec-run
description: "Run the tasks in the tasks.md of a spec, one at a time or in parallel waves."
argument-hint: "<spec-name> [task-id] [--mode single|waves] [--optional]"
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
2. **Pick the mode.**
   - If the arguments give `--mode`, use it.
   - If the arguments give a task id, use `single`.
   - Else ask: single (approve each task) | waves (all tasks, in parallel).
3. **Find the scope.** The scope is the leaves marked `[ ]`. Remove the `*` leaves, unless the arguments give `--optional`. Leaves marked `[x]` stay out of the scope.
4. **Check the graph.** Run `spec_lint` for the `tasks` phase per `<root>/shared/gate.md`. If it exits with code 1, show the error findings. Stop and tell the user to run `/spec-sync`.
5. **Run the tasks.**

   In **single** mode, do these steps for each leaf in wave order:
   1. Show the leaf. Ask: Run | Skip | Stop.
   2. Mark the leaf `[-]`. Dispatch one `spec-task-runner`. Give it the role of the leaf (see below).
   3. If the report says `done`, mark the leaf `[x]`. Else show the report.

   In **waves** mode, do these steps for each wave in id order:
   1. The leaves to run are the leaves of the wave that are in the scope. Mark each one `[-]`.
   2. Dispatch one `spec-task-runner` for each leaf, with the role of the leaf. Send all dispatches in ONE message, so the subagents run in parallel.
   3. Read the reports. If a report says `done`, mark the leaf `[x]`. If a report says `failed` or `blocked`, mark the leaf `[ ]` again.
   4. If a leaf failed, ask: Retry failed | Skip failed (the leaves that depend on them are also skipped) | Stop.

   The role of a leaf:
   - `test-first`: a test leaf, and one or more code leaves that it covers are not `[x]`. The new tests must fail.
   - `test-after`: a test leaf, and each code leaf that it covers is `[x]`. The new tests must pass.
   - A test leaf with "Preservation" in its title or in its property title is always `test-after`. Its tests pass on the code before the fix.
   - `code`: each other leaf. The tests that cover it must pass.

   In **both** modes, after each leaf or wave:
   - If all leaves of a slice that are in the scope are `[x]`, and the slice has a `Verify:` line, run that command.
   - If all slices before a checkpoint are complete, run the test and typecheck scripts from the manifest. The tests of a `test-first` leaf whose code leaf is not `[x]` fail by design. Do not count those fails.
   - If a command fails, show the output and ask the user what to do.
6. **Handle a property failure.** If a report holds a counterexample, follow step 5 of `<root>/shared/correctness.md`.
7. **Report.** Show a table with these columns: leaf, status, tests, counterexample.
   - If this run marked a leaf `[x]`, set the `review` phase to `pending` per `<root>/shared/state.md`. Then tell the user to run `/spec-review <name>`.
   - Done when: each leaf in the scope is `[x]`, or the table lists it with a reason.
