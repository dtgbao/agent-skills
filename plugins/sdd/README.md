# Spec-Driven Development

The `sdd` plugin writes a spec before any code. The user approves each spec file at a gate. Then the plugin runs the tasks of the spec and reviews the code.

```text
feature:  requirements.md → design.md → tasks.md → run → review.md   (Design-First writes design.md before requirements.md)
bugfix:   bugfix.md → design.md → tasks.md → run → review.md
```

Specs live in `docs/specs/<name>/`. Commit them with the code.

## Install

```text
/plugin install sdd@bao-plugins          # Claude Code
copilot plugin install sdd@bao-plugins  # GitHub Copilot
```

For Cursor, Codex and Devin, see the root [README](../../README.md).

In all harnesses except Claude Code, run `/spec-setup` one time after you install the plugin. Run it again after each plugin update. Until you run it, `spec-new`, `spec-analyze`, `spec-run` and `spec-review` stop at the setup gate.

## Skills

| Skill | Arguments | What it does |
|---|---|---|
| `spec-new` | `[idea]` | Picks a workflow (Requirements-First, Design-First, Bugfix or Quick Plan). Interviews the user to a shared intent. Writes each artifact and stops at a gate after each one. |
| `spec-analyze` | `<name>` | Reviews all requirements together. Finds conflicts, ambiguity, missing edge and failure cases, and scope that does not match the Introduction. |
| `spec-sync` | `<name>` | Makes `tasks.md` agree with edited upstream artifacts and with code that already exists. |
| `spec-run` | `<name> [task-id] [--mode single\|waves\|all] [--optional\|--no-optional]` | Runs the slices one at a time, in parallel waves, or all in one runner. Each runner does red → green cycles. Runs the `Verify:` line of each slice, then one final check. |
| `spec-review` | `<name> [--base <ref>]` | Reviews the code change of the spec on three axes: spec, standards and blast radius. Writes `review.md`. Each finding becomes a fix leaf, a new criterion or a waiver. |
| `spec-setup` | `[harness]` | Lets the user pick a model for each subagent from the model list of the harness. Writes user-level agent files in the format of the harness. |

Only the user can start these six skills. The command form depends on the harness:

| Harness | Example |
|---|---|
| Claude Code, Devin | `/sdd:spec-new coupon codes` |
| Copilot, Cursor | `/spec-new coupon codes` |
| Codex | `$spec-new coupon codes` |

## Terms

| Term | Meaning |
|---|---|
| artifact | One spec file: `requirements.md`, `bugfix.md`, `design.md`, `tasks.md` or `review.md`. |
| phase | The state of one artifact in `.spec.json`: `pending`, `draft`, `approved` or `stale`. |
| gate | A hard stop after one artifact. The user approves it or asks for changes. |
| slice | A top-level group in `tasks.md`. It builds one observable behavior end to end. |
| leaf (task) | One unit of work inside a slice, with the id `N.M`. |
| wave | A set of slices that touch different files and can run at the same time. |
| change | The code difference that `spec-review` reviews: the base compared to the working tree, without the spec files. |
| finding | One defect in `review.md`, with a severity, a route and a decision. |

The full list is in [`shared/harness.md`](shared/harness.md).

## Layout

```text
plugin.json                                   Agent Plugins manifest (Codex, Copilot, Cursor)
.claude-plugin/plugin.json                    Claude Code manifest (Devin reads it too)
skills/spec-{new,analyze,sync,run,review,setup}/
  SKILL.md                                    user-invoked, so no description loads into context
  agents/openai.yaml                          stops implicit invocation in Codex
skills/spec-setup/scripts/setup.py            lists harness models, writes agent files and ~/.config/sdd/setup.json
scripts/spec_lint.py                          checks the structure of a spec before each gate (stdlib only)
scripts/test_spec_lint.py                     unit tests for spec_lint.py (pytest, run from evals/.venv)
agents/spec-task-runner.md                    does one or more slices for each dispatch, with red → green cycles
agents/spec-analyst.md                        reviews requirements, read-only
agents/spec-scout.md                          maps code and its record, brainstorms forks, read-only
agents/spec-reviewer.md                       reviews the code change on one or more axes, read-only
shared/                                       plain files that the skills read
  harness.md                                  terms, root path, input, ask, dispatch and setup gate rules
  discovery.md                                scout, hypothesis, fork interview, hand-off table and directions
  state.md  gate.md  ears.md  correctness.md
  workflows/  artifacts/
  review/                                     one file for each review axis: spec, standards, blast radius
evals/                                        eval cases, fixture, runner and grader
```

## Portability

| Concern | Rule |
|---|---|
| File paths | `<root>` is two levels above each `SKILL.md`. The skills do not use `${CLAUDE_PLUGIN_ROOT}`, because only Claude Code puts a value in it in skill text. |
| Subagents | The skill tries a named agent first. `/spec-setup` writes named agents in each harness, and Claude Code and Devin also load the plugin agents. Next it tries a general subagent with the agent file as its prompt. Last, the skill does the work itself. |
| Subagent model | The plugin agent files hold a tier alias: `haiku` for the scout, `sonnet` for the task runner. Only Claude Code changes the alias to a model. All other harnesses need `/spec-setup` first. The analyst and the reviewer have no alias, so the harness picks their model. Claude Code uses the parent model. Devin uses its default subagent model. A model ID from `/spec-setup` overrides this. |
| Questions | The skill uses the structured question tool when the harness has one. Else it writes the question as plain text. |
| Arguments | The skill uses `$ARGUMENTS` when the harness puts a value in it. Else it uses the text typed with the command. |
| User-only invocation | `disable-model-invocation` (Claude Code, Cursor, Copilot), `triggers: [user]` (Devin), `agents/openai.yaml` (Codex). |

> **Copilot CLI:** Version 1.0.109 hid user-only skills, also from `/spec-new` ([github/copilot-cli#4438](https://github.com/github/copilot-cli/issues/4438)). Version 1.0.124 runs them, and `/sdd:spec-setup` passed in tests. Copilot asks for path access before a skill reads `~/.config/sdd/setup.json`.

## Design notes

- Only the user can start the skills, so no skill description sits in the context.
- The shared files live outside the skill system. The skills read them without a description.
- Each workflow file loads only when the user picks that workflow.
- Each step ends on a Done-when line. The agent can test that line.
- Each gate runs `scripts/spec_lint.py` before it shows the artifact. The script checks the structure that a script can check: EARS forms, Introduction sub-sections, test cases, property generators, test order, waves and traceability. It prints one finding per line with the gap id, for example `tasks.md:16 T1 test leaf 1.3 comes after code leaf 1.2`. The agent fixes each error finding before the user sees the gate. A warning needs a fix or a reason at the gate. One `info:` line names the optional parts that the artifact omits, with their conditions, and needs no action. The evals use the same checks.
- Discovery dispatches `spec-scout` first, on a light model. The report has two blocks:
  - FACTS: the owner, the flow and prior art. The scout reads the record (commits, PRs) to find why the code is the way it is. It also searches the full log for each noun of the idea, so it finds code that the team removed. A greenfield idea has no FACTS.
  - IDEAS: 2–4 readings of the intent, 4–6 variations, and 3–8 forks. A fork is one intent decision where the readings split. Each fork has one gap and a lean.
- The scout brainstorms in a fresh context, before the main agent has a hypothesis. So the hypothesis of the main agent does not anchor the ideas.
- Code facts come only from FACTS. The interview asks the user only about intent.
- Discovery shows a hypothesis with a confidence percentage. The user accepts or changes the scout map.
- The interview asks one fork in each call. The lean of the fork is the guess. Each answer can close forks and open new ones. If an answer rules out every reading, the main agent writes new variations.
- The interview stops when no fork is open and the agent can predict the next three answers.
- Discovery writes no file and has no gate. Kiro has no brief, so sdd has none. The intent goes into the Introduction of `requirements.md`: `### Business Context`, `### Success Criteria`, `### Constraints` and `### Out of Scope`. The design and the review check their scope against these sub-sections. The user approves the intent at the gate of the first artifact. That gate also lists each criterion that came from a guess.
- At the design step, the main agent groups the variations into 2–3 directions. It knows the approved intent at that point. It recommends one direction, and the user picks one. `design.md` Key design decisions records the pick and each rejected direction.
- `design.md` shows a project hierarchy for a new project and a module hierarchy for a new feature or module. The visuals follow the smallest-view rules in `shared/artifacts/design.md`.
- The tasks are vertical slices. The tracer bullet comes first, then the slice with the highest risk. Each slice runs end to end and ends on a `Verify:` line.
- The tasks are test-first. In each slice, the test leaves come before the code leaves. One `spec-task-runner` owns a whole slice and does red → green cycles: it writes the test for one `Test:` line, sees it fail, then writes the minimal code that makes it pass. It does not refactor. The review phase owns refactors.
- The graph holds waves of slices. The tracer bullet is alone in wave 0. Slices in one wave touch different files. `tasks.md` has no checkpoint items. `spec-run` runs one final check after the last runner: the full test suite, the typecheck and each `Verify:` line.
- `spec-run` has three modes. `single` asks before each slice. `waves` runs one runner for each slice, in parallel inside a wave. `all` runs one runner for the whole scope. Without `--mode`, it asks, with a reason for each mode and a recommended mode. It also asks if the optional (`*`) leaves run, unless `--optional` or `--no-optional` decides.
- In a wave with two or more runners, each runner edits only the files that its leaves name. If it needs another file, it stops, and `spec-run` adds the file and runs the slice again. After the wave, `spec-run` compares the changed files of the runners and runs the full suite on an overlap.
- Testing Strategy in `design.md` has the Kiro sub-sections: Unit tests, Edge cases, Example-based tests, Integration tests and Property tests. It omits a sub-section that has no test. Each case table has concrete inputs, expected results and criteria. Each property has a generator line. The test leaves copy their `Test:` lines from those tables.
- `design.md` can add an optional section for a flow that spans components, such as authentication, storage or caching. A bugfix design names the exploration test that confirms the root cause, and it can add Property 3+ for invariants that the fix must keep.
- When the design changes an existing public interface, stored data, configuration or a file format, `design.md` has a Migration and Compatibility table. Each row says if the change is breaking, gives the migration step and names the tests that keep the old behavior. Each breaking row gets a `Migration:` leaf in `tasks.md`.
- A subagent sees one slice, one scope of slices or one document. It does not see the later steps.
- `spec-review` is a separate command, so the reviewer starts in a context that did not write the code. `spec-run` records the commit before the first task as `base`. The change is the base compared to the working tree.
- The review has three axes, and each axis file loads only in the reviewer. The spec axis gives a verdict to each criterion. The standards axis uses the repository rules and a baseline of 12 code smells. The blast radius axis looks for breakage that a symbol search does not show.
- Each finding needs a rule, a `path:line` and a proof level. A finding at level 4 has a command that ran on the real code.
- Each finding has a route. A code defect becomes a fix leaf in a `Review fixes` slice of `tasks.md`. A case that the spec missed becomes a new criterion, and `spec-sync` adds its leaves. The next `spec-review` is a delta review.
- Model IDs are different in each harness, and each harness knows only its own IDs. `/spec-setup` lists the models from the harness CLI. It recommends a light model for `spec-scout` and a medium model for `spec-task-runner`. It writes agent files with a version stamp.
- Setup gate: outside Claude Code, `spec-new`, `spec-analyze`, `spec-run` and `spec-review` stop until `/spec-setup` ran for the installed plugin version. Claude Code runs the plugin agents as they ship.

## Test locally

```bash
claude plugin validate ./plugins/sdd
claude --plugin-dir ./plugins/sdd
python3 plugins/sdd/scripts/spec_lint.py docs/specs/<name>   # one spec, all phases
```

The evals run the skills in Claude Code and Devin, then grade the results. See [`evals/README.md`](evals/README.md).
