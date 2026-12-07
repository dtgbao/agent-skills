# Spec-Driven Development

```
feature:  brief.md → requirements.md → design.md → tasks.md → run   (Design-First swaps requirements and design)
bugfix:   bugfix.md → design.md → tasks.md → run
```

Specs live in `docs/specs/<name>/`. Commit them with code.

## Install

```text
/plugin install sdd@bao-plugins          # Claude Code
copilot plugin install sdd@bao-plugins  # GitHub Copilot
```

Cursor, Codex, and Devin: see the root [README](../../README.md).

## Skills

| Skill          | Arguments                                              | Does                                                                                                                   |
| -------------- | ------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------- |
| `spec-new`     | `[idea]`                                               | Pick workflow (Requirements-First, Design-First, Bugfix, Quick Plan), interview to a brief, draft artifacts, gate each |
| `spec-analyze` | `<name>`                                               | Cross-requirement review: conflicts, ambiguity, missing edge/failure cases, scope vs. brief                            |
| `spec-sync`    | `<name>`                                               | Align `tasks.md` with edited upstream artifacts + code already written                                                 |
| `spec-run`     | `<name> [task-id] [--mode single\|waves] [--optional]` | Run tasks: one at a time, or parallel waves via subagents; run each slice's Verify command                             |

All four skills are user-invoked only. Invoke them per harness:

| Harness            | Example                      |
| ------------------ | ---------------------------- |
| Claude Code, Devin | `/sdd:spec-new coupon codes` |
| Copilot, Cursor    | `/spec-new coupon codes`     |
| Codex              | `$spec-new coupon codes`     |

## Layout

```
plugin.json                                   Agent Plugins manifest (Codex, Copilot, Cursor)
.claude-plugin/plugin.json                    Claude Code manifest (Devin reads it too)
skills/spec-{new,analyze,sync,run}/
  SKILL.md                                    user-invoked, zero context load
  agents/openai.yaml                          Codex: no implicit invocation
agents/spec-task-runner.md                    one task per dispatch
agents/spec-analyst.md                        read-only requirements review
shared/                                       plain files, any skill points at them
  harness.md                                  root path, input, ask, dispatch rules
  discovery.md                                interview + directions → brief.md (feature workflows)
  state.md  gate.md  ears.md  correctness.md
  workflows/  artifacts/
evals/                                        eval prompts, fixtures, grader
```

## Portability

| Concern              | Rule                                                                                                                    |
| -------------------- | ----------------------------------------------------------------------------------------------------------------------- |
| File paths           | `<root>` = two levels above each `SKILL.md`. No `${CLAUDE_PLUGIN_ROOT}`: only Claude Code substitutes it in skill text. |
| Subagents            | Named agent (Claude Code, Devin) → general subagent with the agent file as prompt (Codex, Copilot, Cursor) → inline.    |
| Questions            | Structured question tool when present, else a plain-text question.                                                      |
| Arguments            | `$ARGUMENTS` when the harness substitutes it, else the text typed with the command.                                     |
| User-only invocation | `disable-model-invocation` (Claude Code, Cursor, Copilot), `triggers: [user]` (Devin), `agents/openai.yaml` (Codex).    |

> **Known issue (Copilot CLI 1.0.109):** `disable-model-invocation: true` hides the skill completely, also from `/spec-new`. See [github/copilot-cli#4438](https://github.com/github/copilot-cli/issues/4438). The skills stay user-only. Copilot cannot run them until upstream fixes this.

## Design notes

- Skills are user-invoked only: no description sits in context.
- Shared reference lives outside the skill system, so skills reach it without descriptions.
- Each workflow file loads only on its branch.
- Every step ends on a checkable Done-when line.
- Discovery asks one question per call, each with a guess. It stops when the agent can predict the next three answers.
- `brief.md` holds intent and a Not Doing list. Requirements and design check scope against it.
- `design.md` shows a project hierarchy for a new project and a module hierarchy for a new feature or module. Visuals follow the smallest-view rules in `shared/artifacts/design.md`.
- Tasks are vertical slices: tracer bullet first, then highest risk. Each slice runs end to end and ends on a Verify line.
- Subagents see one task or one document. Later steps stay out of their view.

## Test locally

```bash
claude plugin validate ./plugins/sdd
claude --plugin-dir ./plugins/sdd
```

Evals: `evals/evals.json` holds prompts and scripted user answers. Run each eval on a copy of its fixture in `evals/iteration-<N>/eval-<id>-<name>/<config>/run-1/outputs/repo`, then grade:

```bash
plugins/sdd/evals/.venv/bin/python plugins/sdd/evals/grade.py plugins/sdd/evals/iteration-<N>
```
