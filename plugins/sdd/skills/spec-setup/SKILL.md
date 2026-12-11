---
name: spec-setup
description: "Pick a model per sdd subagent and write agent files this harness can run."
argument-hint: "[claude-code|devin|codex|copilot|cursor]"
disable-model-invocation: true
triggers: [user]
allowed-tools: Read, Bash, AskUserQuestion
---

Harness rules: `<root>/shared/harness.md`. `<root>` = two levels above this file's directory. Read the rules first.
Path of this file unknown → find `<root>`: the directory that holds `skills/spec-setup/SKILL.md` and `shared/harness.md`.

Input: $ARGUMENTS

Script: `python3 <root>/skills/spec-setup/scripts/setup.py` (no `python3` → `python`). It lists models from the harness CLI and writes user-level agent files in the harness format.

## Steps

1. Harness. Input names one → use it. Else name the harness that runs you: `claude-code`, `devin`, `codex`, `copilot`, `cursor`. Unsure → ask.
   - Done when: one harness chosen.
2. List. Run `<script> list --harness <h>`. JSON: `models`, `source`, `plan_filtered`, and per agent `tier`, `recommended`, `current`.
   - `error` set → show it. Cursor → take slugs from your Task tool's `model` list. Else ask the user to type model IDs.
   - Done when: model list in hand.
3. Show. One table of every model: ID, label, cost or note, hidden flag. Then one line per agent: tier, recommended ID, reason.
   - Tier: `light` = read-only mapping (haiku, luna class). `medium` = writes code (sonnet, terra class). `inherit` = parent model.
   - `plan_filtered` false → say the user's plan can hold fewer models. True → say nothing about plans.
4. Ask. One question per agent, all in one call. Options: recommended ID first, ≤2 more IDs from the same tier, then `inherit`. Show `current` when set.
   - Done when: every agent has an ID or `inherit`.
5. Write. Run `<script> write --harness <h> --model <agent>=<id> ...`, one `--model` per agent.
   - Error names files `/spec-setup` did not write → ask: Replace (rerun with `--force`) | Stop.
   - Done when: script prints every file path.
6. Report. Show file paths and state path. Tell user: start a new session so the harness loads the agents. Cursor → the IDE loads `~/.cursor/agents`; the CLI uses built-in agents only.
