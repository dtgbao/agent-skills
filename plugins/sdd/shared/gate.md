# Gate

A gate is a hard stop after one artifact. Do not write the next artifact until the gate passes.

1. **Show the artifact.** Show its path and one count line:

   | Artifact | Count line |
   |---|---|
   | brief | number of directions compared, number of Not Doing items |
   | requirements | number of requirements, number of criteria |
   | design | number of components, number of properties |
   | tasks | number of slices, number of leaves |
   | review | the verdict, the number of findings for each severity, the number of waived findings |

2. **Ask for a decision.** Options: Approve | Request changes. At the requirements gate, add a third option: Analyze first. This option runs the `/spec-analyze` steps.
3. **Apply changes.** If the user picks Request changes, ask what to change. Edit the artifact. Then go back to step 1.
4. **Reject a reply that is not a decision.** Examples: "whatever you think", "sounds good", "sure". Ask again with two concrete options. If the user does not reply, the artifact is not approved.
5. **Record the approval.** If the user picks Approve, set the phase to `approved` in `.spec.json`.

Done when: the phase of the artifact is `approved` in `.spec.json`.
