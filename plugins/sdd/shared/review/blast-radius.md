# Axis: blast radius

Question: what does the change break in other locations?

A list of callers is not the task, because grep gives that list. The task is to find the breakage that grep does not show.

## Steps

1. **State the flow.** Write the runtime flow of the changed code, from each entry point through each changed symbol. Each hop cites a `path:line`.
   - Your reader is a senior engineer who is new to this area.
   - A changed symbol is a symbol that the change adds, edits or removes. A symbol with the same signature and a new behavior is also a changed symbol. Examples: a new return value, a new error type, a new side effect.
   - Done when: each changed symbol is in the flow.
2. **Find the one fact.** Most changes that look dangerous are safe because of one fact. An example is "the new field has a default, so each existing constructor call still works". If the fact is true, it removes most risks at the same time. Use your time here, not on a long list of possible risks.
   - Take the fact to proof level 4 when one command can do it.
   - Done when: the fact is one sentence with a `path:line` and a proof level. Or you state that no single fact exists.
3. **Look where grep stops.** For each changed symbol, examine each contract that it touches:
   - Downstream: each changed return value, error and stored field, three hops to the callers of its callers.
   - Other layers: the callers in a different layer or language, the scripts, and the examples in documents.
   - Wire formats: paths, status codes, request fields, response fields and serialized names.
   - Stored data: the rows, documents, files and caches that existed before the change. Migrations.
   - Generated files: schemas, generated clients and lockfiles.
   - Authorization: each path that gets to the changed code.
   - Timing: startup, shutdown, scheduled jobs and async sequence.
   - Dependencies: the library source at the pinned version, and each change to the manifest.
   - Feature gates: the flags and the configuration that turn the changed code on or off.
   - Stated rules: documents, public content and existing tests. You can think that a behavior is wrong. Then search for text that says it is intentional.

   Each contract gets one verdict: breaks, safe with a reason, unproven, or not present. A `breaks` verdict is a finding. An `unproven` verdict goes on the NOT CHECKED line with its reason.
   - Done when: each contract type in the list has a verdict for each changed symbol that touches it.
4. **Read the record.** Find the reason for each existing rule that the change edits or removes. A rule is a check, a bound, a default or an error type.
   - Run `git log -L <start>,<end>:<file>` or `git blame <base> -- <file>` for the lines of the rule. Read the commit that added the rule. If `gh` works, read its PR.
   - Cite what the authors wrote. Mark each claim of your own as INFERENCE. Write SILENT if the record gives no reason.
   - If the change breaks a recorded reason, that is a finding. The RULE line cites the sha.
   - If the Constraints of the requirements Introduction cite a sha or a PR, check that the change obeys each one.
   - Done when: each edited or removed rule has a record line: cited, INFERENCE or SILENT.
5. **Run the existing tests.** Run the test files of each touched module and of each caller from step 3. A test that fails is a finding.
   - Done when: you have the command and the pass and fail counts.
