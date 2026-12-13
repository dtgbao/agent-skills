# Spec-Driven Development

The `sdd` plugin writes a spec before any code. The user approves each spec file at a gate. Then the plugin runs the tasks of the spec.

```text
feature:  brief.md → requirements.md → design.md → tasks.md → run   (Design-First writes design.md before requirements.md)
bugfix:   bugfix.md → design.md → tasks.md → run
```

Specs live in `docs/specs/<name>/`. Commit them with the code.

## Install

```text
/plugin install sdd@bao-plugins          # Claude Code
copilot plugin install sdd@bao-plugins  # GitHub Copilot
```

For Cursor, Codex and Devin, see the root [README](../../README.md).

In all harnesses except Claude Code, run `/spec-setup` one time after you install the plugin. Run it again after each plugin update. Until you run it, `spec-new`, `spec-analyze` and `spec-run` stop at the setup gate.

## Skills

| Skill | Arguments | What it does |
|---|---|---|
| `spec-new` | `[idea]` | Picks a workflow (Requirements-First, Design-First, Bugfix or Quick Plan). Interviews the user to a brief. Writes each artifact and stops at a gate after each one. |
| `spec-analyze` | `<name>` | Reviews all requirements together. Finds conflicts, ambiguity, missing edge and failure cases, and scope that does not match the brief. |
| `spec-sync` | `<name>` | Makes `tasks.md` agree with edited upstream artifacts and with code that already exists. |
| `spec-run` | `<name> [task-id] [--mode single\|waves] [--optional]` | Runs tasks one at a time, or in parallel waves with subagents. Runs the `Verify:` command of each slice. |
| `spec-setup` | `[harness]` | Lets the user pick a model for each subagent from the model list of the harness. Writes user-level agent files in the format of the harness. |

Only the user can start these five skills. The command form depends on the harness:

| Harness | Example |
|---|---|
| Claude Code, Devin | `/sdd:spec-new coupon codes` |
| Copilot, Cursor | `/spec-new coupon codes` |
| Codex | `$spec-new coupon codes` |

## Terms

| Term | Meaning |
|---|---|
| artifact | One spec file: `brief.md`, `requirements.md`, `bugfix.md`, `design.md` or `tasks.md`. |
| phase | The state of one artifact in `.spec.json`: `pending`, `draft`, `approved` or `stale`. |
| gate | A hard stop after one artifact. The user approves it or asks for changes. |
| slice | A top-level group in `tasks.md`. It builds one observable behavior end to end. |
| leaf (task) | One unit of work inside a slice, with the id `N.M`. |
| wave | A set of leaves that touch different files and can run at the same time. |

The full list is in [`shared/harness.md`](shared/harness.md).

## Layout

```text
plugin.json                                   Agent Plugins manifest (Codex, Copilot, Cursor)
.claude-plugin/plugin.json                    Claude Code manifest (Devin reads it too)
skills/spec-{new,analyze,sync,run,setup}/
  SKILL.md                                    user-invoked, so no description loads into context
  agents/openai.yaml                          stops implicit invocation in Codex
skills/spec-setup/scripts/setup.py            lists harness models, writes agent files and ~/.config/sdd/setup.json
agents/spec-task-runner.md                    does one task for each dispatch
agents/spec-analyst.md                        reviews requirements, read-only
agents/spec-scout.md                          maps code and its record for discovery, read-only
shared/                                       plain files that the skills read
  harness.md                                  terms, root path, input, ask, dispatch and setup gate rules
  discovery.md                                scout, hypothesis, interview and directions, then brief.md
  state.md  gate.md  ears.md  correctness.md
  workflows/  artifacts/
evals/                                        eval cases, fixture, runner and grader
```

## Portability

| Concern | Rule |
|---|---|
| File paths | `<root>` is two levels above each `SKILL.md`. The skills do not use `${CLAUDE_PLUGIN_ROOT}`, because only Claude Code puts a value in it in skill text. |
| Subagents | The skill tries a named agent first. `/spec-setup` writes named agents in each harness, and Claude Code and Devin also load the plugin agents. Next it tries a general subagent with the agent file as its prompt. Last, the skill does the work itself. |
| Subagent model | The plugin agent files hold a tier alias: `haiku` for the scout, `sonnet` for the task runner. Only Claude Code changes the alias to a model. All other harnesses need `/spec-setup` first. |
| Questions | The skill uses the structured question tool when the harness has one. Else it writes the question as plain text. |
| Arguments | The skill uses `$ARGUMENTS` when the harness puts a value in it. Else it uses the text typed with the command. |
| User-only invocation | `disable-model-invocation` (Claude Code, Cursor, Copilot), `triggers: [user]` (Devin), `agents/openai.yaml` (Codex). |

> **Copilot CLI:** Version 1.0.109 hid user-only skills, also from `/spec-new` ([github/copilot-cli#4438](https://github.com/github/copilot-cli/issues/4438)). Version 1.0.124 runs them, and `/sdd:spec-setup` passed in tests. Copilot asks for path access before a skill reads `~/.config/sdd/setup.json`.

## Design notes

- Only the user can start the skills, so no skill description sits in the context.
- The shared files live outside the skill system. The skills read them without a description.
- Each workflow file loads only when the user picks that workflow.
- Each step ends on a Done-when line. The agent can test that line.
- When the idea touches existing code, discovery dispatches `spec-scout` first. The scout maps the owner, the flow and prior art. It reads the record (commits, PRs) to find why the code is the way it is. Code facts come from the scout report. The interview asks the user only about intent.
- Discovery shows a hypothesis with a confidence percentage. The user accepts or corrects the scout map.
- Discovery asks one question in each call, and each question has a guess. The interview stops when the agent can predict the next three answers.
- `brief.md` holds the intent and a Not Doing list. The requirements and the design check their scope against it.
- `design.md` shows a project hierarchy for a new project and a module hierarchy for a new feature or module. The visuals follow the smallest-view rules in `shared/artifacts/design.md`.
- The tasks are vertical slices. The tracer bullet comes first, then the slice with the highest risk. Each slice runs end to end and ends on a `Verify:` line.
- A subagent sees one task or one document. It does not see the later steps.
- Model IDs are different in each harness, and each harness knows only its own IDs. `/spec-setup` lists the models from the harness CLI. It recommends a light model for `spec-scout` and a medium model for `spec-task-runner`. It writes agent files with a version stamp.
- Setup gate: outside Claude Code, `spec-new`, `spec-analyze` and `spec-run` stop until `/spec-setup` ran for the installed plugin version. Claude Code runs the plugin agents as they ship.

## Test locally

```bash
claude plugin validate ./plugins/sdd
claude --plugin-dir ./plugins/sdd
```

The evals run the skills in Claude Code and Devin, then grade the results. See [`evals/README.md`](evals/README.md).
