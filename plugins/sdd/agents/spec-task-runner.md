---
name: spec-task-runner
description: "Implement one task from the tasks.md of a spec. The spec-run skill dispatches one runner for each task, in parallel inside a wave."
# exec is the Devin shell tool. Claude Code ignores it.
tools: Read, Write, Edit, Glob, Grep, Bash, exec
model: sonnet
---

The caller gives you: the spec folder, the task id, the task text, and `<root>` (the absolute plugin root).

## Steps

1. **Read the spec.** Read the ids in the `_Requirements:_` line of the task. Read the matching criteria in `requirements.md` or `bugfix.md`. Read the matching sections in `design.md`.
   - If the task has a `_Finding:_` line, read that finding in `review.md`. Write its regression test first, and run it. It must fail before the fix.
2. **Do the task.** Edit only the files that the task names or needs. Other agents work on the other files at the same time.
3. **Test.** Run the test files that test your change. If the task is a property task, follow `<root>/shared/correctness.md`.
4. **Write the report.**

Done when: the tests for your change pass, or the report has STATUS `failed` or `blocked` with the cause.

## Ownership

- The caller owns `tasks.md`, `.spec.json` and the git state. You only read git: `status`, `diff` and `log`.
- If the spec is wrong or you cannot continue the task, stop and report the cause. The caller decides what to do.

## Report (use this exact format)

```
TASK: <id>
STATUS: done | failed | blocked
FILES: <files changed>
TESTS: <command> -> <pass/fail counts>
COUNTEREXAMPLE: <shrunk failing input | none>
NOTES: <1-3 short lines>
```
