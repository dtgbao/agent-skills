---
name: spec-setup
description: "Pick a model for each sdd subagent and write agent files that this harness can run."
argument-hint: "[claude-code|devin|codex|copilot|cursor]"
disable-model-invocation: true
triggers: [user]
allowed-tools: Read, Bash, AskUserQuestion
---

Read the harness rules in `<root>/shared/harness.md` before you do other work. `<root>` is two levels above the folder of this file.
If you do not know the path of this file, find `<root>`. It is the folder that holds `skills/spec-setup/SKILL.md` and `shared/harness.md`.

Input: $ARGUMENTS

The script is `python3 <root>/skills/spec-setup/scripts/setup.py`. If `python3` does not exist, use `python`. The script lists the models from the harness CLI. It writes user-level agent files in the format of the harness.

## Steps

1. **Pick the harness.**
   - If the input names a harness, use it.
   - Else name the harness that runs you: `claude-code`, `devin`, `codex`, `copilot` or `cursor`.
   - If you are not sure, ask the user.
   - Done when: one harness is chosen.
2. **List the models.** Run `<script> list --harness <h>`. The JSON output has `models`, `source` and `plan_filtered`. For each agent, it has `tier`, `recommended` and `current`.
   - If the output has an `error` field, show the error. In Cursor, take the model slugs from the `model` list of your Task tool. In other harnesses, ask the user to type the model IDs.
   - Done when: you have the list of models.
3. **Show the models.**
   - Show one table of all models. The columns are: ID, label, cost or note, and the hidden flag.
   - Then show one line for each agent: the tier, the recommended ID and the reason.
   - The tiers are `light`, `medium` and `inherit`. `light` is for read-only mapping and brainstorm (haiku or luna class). `medium` is for agents that write code (sonnet or terra class). `inherit` is the model that the harness picks.
   - Tell the user what `inherit` gives in this harness. Claude Code uses the parent model. Devin uses its default subagent model. To control the model, pick a model ID.
   - If `plan_filtered` is false, tell the user that their plan can have fewer models. If it is true, say nothing about plans.
4. **Ask for the models.** Ask one question for each agent, all in one call.
   - The options are: the recommended ID first, a maximum of 2 more IDs from the same tier, then `inherit`.
   - If an agent has a `current` value, show it.
   - Done when: each agent has a model ID or `inherit`.
5. **Write the agent files.** Run `<script> write --harness <h> --model <agent>=<id> ...`. Give one `--model` for each agent.
   - If the error names files that `/spec-setup` did not write, ask: Replace (run again with `--force`) | Stop.
   - Done when: the script prints the path of each file.
6. **Report.**
   - Show the file paths and the state path.
   - Tell the user to start a new session, so that the harness loads the agents.
   - In Cursor, tell the user that the IDE loads `~/.cursor/agents`, and that the CLI uses only its built-in agents.
