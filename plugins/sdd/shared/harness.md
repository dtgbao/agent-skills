# Harness

These rules apply in every harness: Claude Code, Codex, Copilot, Cursor and Devin. All skills and agents in this plugin follow them.

## Terms

Each term has one meaning in every sdd file.

| Term | Meaning |
|---|---|
| spec | The folder `docs/specs/<name>/` and the artifacts in it. |
| artifact | One spec file: `brief.md`, `requirements.md`, `bugfix.md`, `design.md`, `tasks.md` or `review.md`. |
| phase | The state of one artifact in `.spec.json`: `pending`, `draft`, `approved` or `stale`. |
| gate | A hard stop after one artifact. The user approves the artifact or asks for changes. The rules are in `<root>/shared/gate.md`. |
| criterion | One numbered acceptance criterion (`N.M`) in `requirements.md` or `bugfix.md`. |
| slice | A top-level group in `tasks.md`. It builds one behavior end to end. |
| leaf | A child item of a slice in `tasks.md`. One leaf is one unit of work. |
| task | A leaf. The task id is the leaf id `N.M`. |
| wave | A set of slices that can run at the same time. The waves are in the `## Task Dependency Graph` JSON. |
| final check | The full test suite, the typecheck and each `Verify:` line, after the last runner of a `/spec-run`. |
| scout report | The report that the `spec-scout` agent returns. Its FACTS block holds the code facts for discovery. Its IDEAS block holds readings, variations and forks. |
| fork | One intent decision in discovery where the readings split. The rules are in `<root>/shared/discovery.md`. |
| change | The code difference that `/spec-review` reviews: the base compared to the working tree, without the spec files. |
| axis | One point of view of a review: spec, standards or blast radius. The rules are in `<root>/shared/review/`. |
| finding | One defect in `review.md`. It has a severity, a route and a decision. |
| ask | Put a question to the user. The method is in the Ask section. |
| dispatch | Run a subagent. The method is in the Dispatch section. |
| `<root>` | The plugin root folder. The method to find it is in the Root section. |

## Root

`<root>` is the plugin root. It holds the folders `agents/`, `shared/` and `skills/`.

- In a skill, `<root>` is two levels above the folder of the `SKILL.md` file. The path is `<root>/skills/<skill>/SKILL.md`.
- In a subagent, the caller gives `<root>` as an absolute path.
- Change `<root>` to an absolute path before you read a file.

## Input

`$ARGUMENTS` is the text that the user types after the skill command. If the harness shows `$ARGUMENTS` as literal text, use the text that the user typed with the command.

## Ask

To ask, use the structured question tool of the harness. In Claude Code, this tool is `AskUserQuestion`. In Devin, this tool is `ask_user_question`. Give the listed options as the choices.

If the harness has no question tool, or the tool returns no answer, do these steps:

1. Write the question and the options as a numbered list in plain text.
2. Stop.
3. Wait for the reply of the user.

## Dispatch

To dispatch `<agent>`, run one subagent with the instructions in `<root>/agents/<agent>.md`. A dispatch step is an explicit request from the user to run that subagent. Use the first method that works:

1. Run the named agent `<agent>`, which `/spec-setup` writes. In Claude Code, you can also run the plugin agent `sdd:<agent>`. In Devin, the named agent is the subagent profile `<agent>`.
2. Run a general subagent. Its prompt is the body of `<root>/agents/<agent>.md` plus the inputs from the caller. Do not set `model`. The harness then picks the model.
3. Only if the harness has no subagent tool, do the work yourself. Follow the agent file and do one item at a time. Use the report format of the agent file.

Every dispatch gives `<root>` to the subagent as an absolute path.

## Model

Each plugin agent file holds a tier alias in its `model` field:

- `haiku` is the light tier.
- `sonnet` is the medium tier.
- No `model` field means that the harness picks the model. Claude Code uses the parent model. Devin uses its default subagent model.

Only Claude Code changes the alias in an agent file to a model. Devin changes it to an old model or to the parent model. Other harnesses get valid model IDs only from `/spec-setup`.

## Setup gate

A skill that dispatches a subagent runs this gate before its step 1. The harness keys are `claude-code`, `devin`, `codex`, `copilot` and `cursor`.

1. Read `~/.config/sdd/setup.json`.
2. Find the entry for this harness.
3. Compare the `version` of that entry with the `version` in `<root>/plugin.json`.

In Claude Code:

- If there is no entry, or the two versions are the same, the gate passes.
- If the versions are different, tell the user one time: "Agent files are from sdd <version>. Run `/spec-setup`." Then the gate passes.

In all other harnesses:

- If the two versions are the same, the gate passes.
- If there is no entry, the versions are different, or you cannot read the file, stop before you do any work. Tell the user: "sdd needs `/spec-setup` in this harness (<no setup | agent files from sdd <version>>). Run `/spec-setup`, start a new session, then run this command again."
