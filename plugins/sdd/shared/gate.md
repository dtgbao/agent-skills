# Gate

A gate is a hard stop after one artifact. Do not write the next artifact until the gate passes.

1. **Lint the artifact.** For `requirements`, `bugfix`, `design` and `tasks`, run:

   ```bash
   python3 <root>/scripts/spec_lint.py docs/specs/<name> --phase <requirements|design|tasks>
   ```

   - Use `--phase requirements` for `bugfix.md`.
   - Each output line is one finding: `<file>:<line> <id> <message>`. Fix each error finding in the artifact. Then run the script again.
   - Do not show the artifact while the script exits with code 1. Fix each `warning:` finding, or give the reason in one line.
   - An `info:` finding needs no action. It names the optional parts that the artifact omits, with their conditions. Add a part only when its condition is true. Do not add a part only to remove an info finding.
   - If `python3` cannot run, check the Done-when list of the artifact by hand. Tell the user that the lint did not run.
   - Done when: the script exits with code 0.
2. **Show the artifact.** Show its path, one count line and the lint result (`spec_lint: 0 errors, <n> warnings, <n> info`):

   | Artifact | Count line |
   |---|---|
   | requirements | number of requirements, number of criteria |
   | design | number of components, number of properties |
   | tasks | number of slices, number of leaves |
   | review | the verdict, the number of findings for each severity, the number of waived findings |

   At the first gate of a spec, also list each guess from discovery. A guess is a criterion id, or a design decision in Design-First. Ask each open question of discovery here.

3. **Ask for a decision.** Options: Approve | Request changes. At the requirements gate, add a third option: Analyze first. This option runs the `/spec-analyze` steps.
4. **Apply changes.** If the user picks Request changes, ask what to change. Edit the artifact. Then go back to step 1.
5. **Reject a reply that is not a decision.** Examples: "whatever you think", "sounds good", "sure". Ask again with two concrete options. If the user does not reply, the artifact is not approved.
6. **Record the approval.** If the user picks Approve, set the phase to `approved` in `.spec.json`.

Done when: the phase of the artifact is `approved` in `.spec.json`.
