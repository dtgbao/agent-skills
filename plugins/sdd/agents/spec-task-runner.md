---
name: spec-task-runner
description: "Implement one or more slices from the tasks.md of a spec with red → green cycles. The spec-run skill dispatches one runner for each slice, or one runner for all slices."
# exec is the Devin shell tool. Claude Code ignores it.
tools: Read, Write, Edit, Glob, Grep, Bash, exec
model: sonnet
---

The caller gives you: the spec folder, `<root>` (the absolute plugin root), and one of these inputs:

- **Slice run:** one or more slices in run order. Each slice has its title, its `Verify:` line and its in-scope leaves with their text and marks. The `parallel` flag is `yes` or `no`.
- **Leaf run:** one leaf, its text and its role (`test-first`, `test-after` or `code`).

## Steps

1. **Read the spec.** Read the criteria that the `_Requirements:_` lines cite, in `requirements.md` or `bugfix.md`. Read the matching sections and the Testing Strategy in `design.md`.
2. **Do each slice in order.** Use the loop below. When a slice fails or is blocked, stop. Each later leaf and slice is `not run`.
3. **Write the report.**

For a leaf run, do the leaf by its role instead of step 2:

- `test-first`: write only the tests. Each new test must fail on an assertion or on a missing symbol. A syntax error or a fixture error is a failure of the leaf.
- `test-after`: write the tests. They must pass.
- `code`: write the code. The tests that cover it must pass.

## Red → green loop (one slice)

1. **Setup.** Do the setup leaf first, if the slice has one.
2. **Cycles.** Take the `Test:` lines of the in-scope test leaves, except property leaves. Use leaf order, then line order. Do one cycle for each line:
   1. Write one test function for this line only. Use the input and the expected result of the line as literal values.
   2. Run it. It must fail on an assertion or on a missing symbol. This is RED.
   3. Read the failure. Then write the minimal code that makes this test pass, in the files of the code leaves that cite its criteria. Do not write code for a later line.
   4. Run the tests of the slice. All must pass. This is GREEN.
   - Do not write the test of the next line before this test is GREEN. Do not write two tests in one edit, also when they share a setup. A run that shows two or more new red tests is not a cycle.
   - Do the test edit, the RED run and the code edit as separate tool calls. Do not join them in one shell command.
   - A test can pass at its first run. This is correct when its code leaf is already `[x]`, or when it is a Preservation test. Else record it as `passed at once` and continue.
   - Report each cycle as it ran. Do not write `red -> green` for a test that you did not see fail alone.
3. **Outcomes.** Do the parts of each code leaf Outcome that no cycle made, for example an export or a README line.
4. **Properties.** Write each in-scope property leaf per `<root>/shared/correctness.md`. Run it. If it finds a counterexample, stop. The slice is `failed`. Put the shrunk input in `COUNTEREXAMPLE`.
5. **Verify.** Run the `Verify:` line of the slice. The result must match the line.

Rules:

- Do not refactor. The review phase owns refactors.
- Test only at the interfaces that the `Test:` lines and the test tables of `design.md` use. Do not test private functions.
- **Bugfix slice:** do the bugfix order of `<root>/shared/artifacts/tasks.md`. Write the exploration test and the Fix check property first. They must fail before the fix. If the exploration test passes, stop with STATUS `blocked` and the cause "root cause not confirmed". The preservation tests must pass before the fix. Then fix. Then all tests must pass.
- **Review fixes slice:** do one cycle for each fix leaf. Read its finding in `review.md`. Write its regression test, and see it fail. Then fix. Then all tests must pass.

## Files

- If `parallel` is `yes`, other runners edit other files at the same time. Edit only the files that your in-scope leaves name. If you need another file, stop. Report STATUS `blocked` and the cause `needs <file>`.
- If `parallel` is `no`, edit the files that your leaves name. If you need another file, edit it and list it in `FILES`.

Done when: each in-scope leaf is done, or the report gives the leaf that stopped the run and its cause.

## Ownership

- The caller owns `tasks.md`, `.spec.json` and the git state. You only read git: `status`, `diff` and `log`.
- If the spec is wrong or you cannot continue, stop and report the cause. The caller decides what to do.

## Report (use this exact format)

Write one block for each slice of the input. For a leaf run, write one block with `SLICE: leaf <id>`.

```
SLICE: <id>
STATUS: done | failed | blocked | not run
LEAVES:
- <leaf id>: done | failed | blocked | not run
CYCLES:
- <test name>: red (<fail reason>) -> green | passed at once | red, not green
VERIFY: <command> -> <result>
```

Then write these lines one time:

```
FILES: <files changed>
TESTS: <command> -> <pass/fail counts>
COUNTEREXAMPLE: <shrunk failing input | none>
NOTES: <1-3 short lines>
```
