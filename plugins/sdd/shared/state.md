# Spec state

The spec folder is `docs/specs/<name>/`. The state file is `docs/specs/<name>/.spec.json`.

```json
{
  "name": "<name>",
  "workflow": "requirements-first | design-first | bugfix | quick-plan",
  "order": ["brief", "requirements", "design", "tasks"],
  "phases": { "brief": "pending", "requirements": "pending", "design": "pending", "tasks": "pending" }
}
```

## Order

The `order` field lists the phases in the sequence that the workflow writes them:

| Workflow | `order` |
|---|---|
| `requirements-first` | `brief, requirements, design, tasks` |
| `quick-plan` | `brief, requirements, design, tasks` |
| `design-first` | `brief, design, requirements, tasks` |
| `bugfix` | `requirements, design, tasks` |

`phases` has one key for each entry in `order`.

## Phase files

| Phase | File |
|---|---|
| `brief` | `brief.md` |
| `requirements` | `requirements.md`. If the workflow is `bugfix`, the file is `bugfix.md`. |
| `design` | `design.md` |
| `tasks` | `tasks.md` |

If a spec has no `brief` phase, the brief rules do not apply to it.

## Phase values

- A phase starts as `pending`. It becomes `draft` when a skill writes the artifact. It becomes `approved` when the user approves it at the gate.
- `stale` means that someone changed an upstream artifact after the user approved this phase.
- If you edit an approved artifact, set every later phase in `order` to `stale`. Only `/spec-sync` clears `stale`.

## Rules

- The `workflow` value does not change during the life of the spec. If the user needs a different workflow, make a new spec and copy the content.
- Only the spec skills write `.spec.json`. Agents only read it.
