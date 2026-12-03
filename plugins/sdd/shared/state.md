# Spec state

Spec dir: `docs/specs/<name>/`. State file: `docs/specs/<name>/.spec.json`.

```json
{
  "name": "<name>",
  "workflow": "requirements-first | design-first | bugfix | quick-plan",
  "order": ["brief", "requirements", "design", "tasks"],
  "phases": { "brief": "pending", "requirements": "pending", "design": "pending", "tasks": "pending" }
}
```

- `order`: requirements-first, quick-plan → `brief, requirements, design, tasks`. design-first → `brief, design, requirements, tasks`. bugfix → `requirements, design, tasks`.
- `phases`: one key per `order` entry.
- Phase files: `brief` → `brief.md`. `requirements` → `requirements.md`, or `bugfix.md` when workflow = bugfix. `design` → `design.md`. `tasks` → `tasks.md`.
- Spec with no `brief` phase → brief rules do not apply.
- Phase values: `pending` → `draft` → `approved`. `stale` = upstream edited after approval.
- `workflow` fixed for spec life. Change needed → new spec, copy content.
- Edit approved artifact → every later phase in `order` becomes `stale`. `/spec-sync` clears `stale`.
- Writers: spec skills only. Agents read.
