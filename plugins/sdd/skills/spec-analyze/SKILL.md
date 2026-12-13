---
name: spec-analyze
description: "Find gaps, conflicts and ambiguity in the requirements of a spec before the design starts."
argument-hint: "<spec-name>"
disable-model-invocation: true
triggers: [user]
allowed-tools: Read, Edit, Glob, Grep, AskUserQuestion, Task
---

Read the harness rules in `<root>/shared/harness.md` before you do other work. `<root>` is two levels above the folder of this file.
If you do not know the path of this file, find `<root>`. It is the folder that holds `skills/spec-analyze/SKILL.md` and `shared/harness.md`.
Run the setup gate in `<root>/shared/harness.md` before step 1.

Spec: $ARGUMENTS. If the user gives no name, list the folders in `docs/specs/` and ask which spec to use.

## Steps

1. **Read the spec.** Read `requirements.md` (or `bugfix.md`) and `.spec.json`. If `brief.md` exists, read it too.
   - Done when: you read the files and the state.
2. **Analyze.** Dispatch the `spec-analyst` subagent. Give it the path of the requirements file. The analyst does not report the items under `## Accepted Ambiguity`. If the brief exists, also give it the path of the brief. The subagent returns findings.
   - Done when: the subagent returns a list of findings or `NO FINDINGS`.
3. **Resolve the findings.** Go through the findings from high severity to low severity. Ask the user about each finding. Put related findings in one call, with a maximum of 4 in each call. Options: option A | option B | Dismiss (intentional) | Defer.
   - Done when: the user resolved, dismissed or deferred each finding.
4. **Apply the decisions.**
   - Edit the artifact as the chosen options say.
   - Add each deferred finding under `## Open Questions` at the end of the artifact.
   - Add each dismissed finding and its reason under `## Accepted Ambiguity` at the end of the artifact.
   - If the artifact was `approved`, set the later phases to `stale` per `<root>/shared/state.md`.
5. **Check again.** Dispatch `spec-analyst` again. Repeat steps 3 and 4 until it returns `NO FINDINGS` or only deferred findings stay. Do a maximum of 3 rounds.
6. **Record the last findings.** If round 3 changed the artifact, dispatch `spec-analyst` one more time. Do not edit the criteria. Add each new finding under `## Open Questions`. Tell the user the number of open questions.
   - Done when: no open finding stays, except deferred findings. Each finding that is not resolved is in the artifact.
