# Correctness (property-based tests)

A property is a rule that holds for all inputs that meet a precondition. An example test checks one case. A property test gives evidence, not proof.

## Steps

1. **Pick the framework.** Read the manifest: `package.json`, `pyproject.toml`, `Cargo.toml`, `go.mod` or `pom.xml`. Use this map:

   | Language | Framework |
   |---|---|
   | JavaScript, TypeScript | fast-check |
   | Python | Hypothesis |
   | Rust | proptest |
   | Go | rapid |
   | Java | jqwik |

   If no framework fits, ask the user. If the user declines, skip steps 2–4.
2. **Classify each criterion.** Use one class: invariant, round-trip, idempotence, metamorphic, model, error-condition or example-only. Example-only fits UI text, configuration and one-off behavior.
3. **Write the properties.** Write each property in `design.md` in the format of `<root>/shared/artifacts/design.md`. If two or more criteria share one rule, merge them into one property.
   - Give each property a `**Generators:**` line. Name the strategy and the range of each input. Include the boundary values in the range.
4. **Add a leaf for each property to `tasks.md`.**
   - Mark the leaf optional with `*`. In a bugfix spec, do not mark it.
   - Put the leaf in the same slice as the code that it tests, before that code leaf.
   - Copy the `Generators:` line from `design.md`. Add an `Assert:` line with the check.
   - The test file has the tag comment `Feature: <spec>, Property N: <title>`.
   - The test runs 100 or more iterations.
5. **Run the property tests.** The runner writes the property tests of a slice after its example cycles. A property test can pass at its first run. In a bugfix spec, the Fix check property fails before the fix. If a test fails after the code is done, report the shrunk counterexample. Then ask: Fix the implementation | Fix the test | Fix the requirement. Do not change the test until the user picks an option.

Done when: each criterion has a class, each property covers one or more criteria and has a `**Generators:**` line, and each property has a leaf.
