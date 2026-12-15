# Axis: spec

Question: does the change do what the spec asks, and only that?

## Steps

1. **Give a verdict to each criterion.** Do this for each criterion that a leaf in the scope cites. The verdicts are:

   | Verdict | Meaning |
   |---|---|
   | met | The code does it, and a test can fail on its assertion. |
   | partial | The code does it, but no test can fail on its assertion. Or the code does only a part of it. |
   | missing | No code does it. |
   | wrong | The code does a different thing. |

   - Cite the code line and the test for each verdict. Read the test body: a test name is not evidence.
   - Each verdict that is not `met` is a finding.
   - Done when: each criterion in the scope has a verdict with a `path:line`, or with "no code".
2. **Find scope creep.** Map each behavior in the change to a criterion, a design component or a leaf.
   - A behavior that maps to nothing is a finding.
   - A behavior that is in the Out of Scope list of the requirements Introduction is a finding.
   - Done when: each new function, branch, parameter and state in the change has a map entry or a finding.
3. **Compare with the design.** Compare each interface, model and Error Handling entry in `design.md` with the code. A difference is a finding.
   - Done when: each component in the design that the scope touches has a verdict.
4. **Find missed cases.** For each new or changed behavior, test each case type against the code:
   - empty input
   - boundary value
   - invalid input
   - duplicate call
   - wrong state (for example: closed, deleted, expired)
   - concurrent call
   - dependency failure

   If a text states the rule for the case, and the code breaks it, the route is `code`. If no text states the rule, the route is `spec`. A case that cannot occur in this code is not a finding.
   - Done when: each new or changed behavior has a result for each case type: handled, finding or cannot occur.
5. **Check a bugfix spec.** Do this step only if the spec has a `bugfix.md`.
   - Each Current item does not occur now. The exploration test shows this.
   - Each Unchanged item holds. The preservation tests show this.
   - Done when: each Current item and each Unchanged item has a verdict with its test.
