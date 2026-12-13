# Axis: standards

Question: does the change follow the rules of this repository?

## Steps

1. **Find the sources.** A source is a file that says how to write code in this repository.
   - Look for `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `CODING_STANDARDS.md` and the convention documents in `docs/`.
   - Read the linter and formatter configuration. Tooling enforces those rules, so they are not in this review.
   - The existing code of each touched module is also a source. It shows the conventions for names, errors, types and tests.
   - Done when: you have the list of sources, or you wrote "no documented standards".
2. **Check the documented standards.** Compare each changed file with each source.
   - A finding cites the source file and the rule.
   - For a module convention, cite two existing examples in that module.
   - Done when: you checked each changed file against each source.
3. **Check the smell baseline.** Compare each changed file with each smell in the table.
   - The repository overrides the baseline. If a source approves a pattern, that pattern is not a smell.
   - A smell is a judgement call. Its title starts with "Possible", and its severity is P3 or P4.
   - Done when: you checked each changed file against each smell.

| Smell | What it is | Fix |
|---|---|---|
| Mysterious Name | A name does not show what the function, variable or type does or holds. | Give it a new name. |
| Duplicated Code | The same logic is in two or more hunks or files of the change. | Extract the shared logic, and call it from each location. |
| Feature Envy | A method uses the data of a different object more than its own data. | Move the method to the object that owns the data. |
| Data Clumps | The same few fields or parameters go together in many locations. | Put them into one type. |
| Primitive Obsession | A primitive or a string holds a domain concept. | Give the concept its own small type. |
| Repeated Switches | The same `switch` or `if` chain on one type is in two or more locations. | Use polymorphism, or one map that each location shares. |
| Shotgun Surgery | One logical change needs small edits in many files. | Put the code that changes together into one module. |
| Divergent Change | One module changes for two or more different reasons. | Divide the module, one reason for each part. |
| Speculative Generality | An abstraction, a parameter or a hook serves a need that the spec does not have. | Remove it. |
| Message Chains | The caller depends on a long chain such as `a.b().c().d()`. | Put the chain behind one method on the first object. |
| Middle Man | A class or function only delegates to a different one. | Remove it, and call the target directly. |
| Refused Bequest | A subclass ignores or overrides most of what it inherits. | Use composition. |
