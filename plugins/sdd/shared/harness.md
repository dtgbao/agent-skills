# Harness

Rules for every harness: Claude Code, Codex, Copilot, Cursor, Devin. Skills and agents follow them.

## Root

`<root>` = plugin root. It holds `agents/`, `shared/`, `skills/`.
- In a skill: two levels above the `SKILL.md` directory (`<root>/skills/<skill>/SKILL.md`).
- In a subagent: the caller gives `<root>` as an absolute path.
- Resolve `<root>` to an absolute path before you read a file.

## Input

`$ARGUMENTS` = text after the skill command. Harness leaves `$ARGUMENTS` as literal text → use the text the user typed with the command.

## Ask

"Ask" = use the structured question tool (Claude Code: `AskUserQuestion`; Devin: `ask_user_question`). Give the listed options as choices.
No such tool → write the question and numbered options as plain text. Stop. Wait for the reply.

## Dispatch

"Dispatch `<agent>`" = run one subagent with the prompt in `<root>/agents/<agent>.md`. Use the first method that works:
1. Named agent `<agent>` (written by `/spec-setup`), or `sdd:<agent>` (plugin agent, Claude Code).
2. General subagent. Prompt = body of `<root>/agents/<agent>.md` + caller inputs. Omit `model`: the subagent runs on the parent model.
3. No subagent tool → do the work yourself per that file, one item at a time. Keep its report format.

Every dispatch passes `<root>` as an absolute path.

## Model

Plugin agent files hold a tier alias: `haiku` = light, `sonnet` = medium, none = parent model. Only Claude Code resolves the alias in an agent file. Devin maps it to an old model or the parent model. Other harnesses get valid model IDs only from `/spec-setup`.

## Setup gate

A skill that dispatches runs this gate before its step 1. Harness key: `claude-code`, `devin`, `codex`, `copilot`, `cursor`.

Read `~/.config/sdd/setup.json`. Find the entry for this harness. Compare its `version` with `<root>/plugin.json` version.

- Claude Code: no entry or same `version` → pass. Other `version` → tell user once: "Agent files are from sdd <version>. Run `/spec-setup`." Then pass.
- Other harness: same `version` → pass. No entry, other `version`, or file unreadable → stop before any work. Tell user: "sdd needs `/spec-setup` in this harness (<no setup | agent files from sdd <version>>). Run `/spec-setup`, start a new session, then run this command again."
