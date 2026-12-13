# review.md

Done when:

- The header gives the base, the head, the leaves in the scope and the round.
- The Not checked line lists each check that the reviewers did not do, with its reason.
- Each finding has one severity that passed the rate-up check.
- Each finding has an Axis, a Description, an Impact, a Proof, a Recommended Fix and a Decision.
- Each Description cites a `path:line`.
- The Summary has one item for each finding.
- The verdict follows the Verdict rules.

## Severity

| Severity | Status | Use for |
|---|---|---|
| 🔴 **P0 - Critical** | Must fix | Data loss. A security vulnerability. A breaking change to a public interface without a migration. The build or the test suite fails. |
| 🟠 **P1 - High** | Must fix, or waive with a reason | A functional bug: a main flow fails or gives a wrong result. A criterion that is missing or wrong. Data that a different path overwrites. |
| 🟡 **P2 - Medium** | Fix recommended | A secondary flow fails. A wrong state while the user can continue. A criterion that is partial. A missed case that gives a wrong result. |
| 🔵 **P3 - Low** | Optional | Scope creep, dead code, changed behavior without a test, a possible smell, dependency hygiene. |
| ⚪ **P4 - Nit** | Optional | Names, style and typos that tooling does not enforce. |

- A functional bug stays P1 when a workaround exists.
- A finding in a module outside the change is P2 or higher.
- **Rate-up check:** compare each P2, P3 and P4 finding with the P0 and P1 rows. If a row matches, raise the finding to that severity.

## Verdict

The verdict counts each finding whose decision is not `waived`.

- 🛑 Changes Required: one or more P0 or P1 findings.
- ⚠️ Conditionally Approved: one or more P2 findings, and no P0 or P1.
- ✅ Approved: only P3 and P4 findings, or none.

## Format

- **Header:** the `Head` is the commit SHA of `HEAD`. Add `+ uncommitted` if the working tree has changes.
- **Summary:** the heading is the verdict. Below it, write one list item for each finding, in the sequence P0 to P4: `- <mark> [<ID>] [<word>] <title>`. The mark and the word come from the Severity table. If the report has no findings, write "No findings." below the heading.
- **Findings:** put them in the sequence P0 to P4. Number them in each severity: `[P1-1]`, `[P1-2]`. The title in the heading is the same as in the Summary.
- **Axis:** `Spec`, `Standards` or `Blast radius`. A joined finding names two axes.
- **Description:** 2 sentences or fewer. Say what goes wrong, its trigger and the decisive `path:line`. Give the rule that it breaks as a clause.
- **Impact:** one sentence. Say the consequence for the user or the system.
- **Proof:** the proof level from the reviewer. At level 4 or 5, add the command and its output, in 10 lines or fewer.
- **Recommended Fix:** depends on the route of the finding.
  - `code`: one `diff` block for each hunk. Each block starts with `// <path>:<start>-<end>`. Use `-` for the current lines and `+` for the fix. Show 15 lines or fewer.
  - `spec`: the new criterion in a code block.
  - `question`: the question for the user.
- **Decision:** one of these values.

  | Value | Meaning |
  |---|---|
  | `open` | The user gave no decision. |
  | `fix → leaf <N.M>` | A fix leaf in `tasks.md` fixes the code. |
  | `spec → criterion <N.M>` | A new criterion covers the missed case. |
  | `waived: <reason>` | The user accepts the finding as it is. |

- **Delta review:** a delta review compares with the report of the earlier round.
  - Add ` · New` to the Summary item of each finding that the earlier report did not hold.
  - Copy the `waived` decision of each earlier finding that the new report holds.
  - Add ` · Waived` to the Summary item of each waived finding.
  - List each earlier finding that the new report does not hold on the `Resolved:` line of the header.

Skeleton:

````markdown
# Review: <spec>

Base: `<sha>` · Head: `<sha>[ + uncommitted]` · Leaves: <ids> · Round: <n>
Not checked: <check — reason> | none
Resolved: <title of each earlier finding that is gone> | none

## 🛑 Changes Required

- 🟠 [P1-1] [High] <title> · New
- 🟡 [P2-1] [Medium] <title>

### 🟠 [P1-1] [High] <title>

- **Axis:** Spec
- **Description:** <what goes wrong, its trigger, the decisive `path:line` and the rule>
- **Impact:** <one sentence>
- **Proof:** level 4: `<command>` → <result>
- **Recommended Fix:**
```diff
// <path>:<start>-<end>
-<current line>
+<fixed line>
```
- **Decision:** open
````
