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
1. Named agent `<agent>` or `sdd:<agent>` (Claude Code, Devin).
2. General subagent (Codex, Copilot, Cursor). Prompt = body of `<root>/agents/<agent>.md` + caller inputs.
3. No subagent tool → do the work yourself per that file, one item at a time. Keep its report format.

Every dispatch passes `<root>` as an absolute path.
