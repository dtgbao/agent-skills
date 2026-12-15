# Spec state

The spec folder is `docs/specs/<name>/`. The state file is `docs/specs/<name>/.spec.json`.

```json
{
  "name": "<name>",
  "workflow": "requirements-first | design-first | bugfix | quick-plan",
  "order": ["requirements", "design", "tasks", "review"],
  "phases": { "requirements": "pending", "design": "pending", "tasks": "pending", "review": "pending" }
}
```

## Order

The `order` field lists the phases in the sequence that the workflow writes them:

| Workflow | `order` |
|---|---|
| `requirements-first` | `requirements, design, tasks, review` |
| `quick-plan` | `requirements, design, tasks, review` |
| `design-first` | `design, requirements, tasks, review` |
| `bugfix` | `requirements, design, tasks, review` |

`phases` has one key for each entry in `order`.

A spec from an earlier sdd version can have no `review` entry. The skill that needs the entry adds `review` at the end of `order`, with the phase `pending`.

## Phase files

| Phase | File |
|---|---|
| `requirements` | `requirements.md`. If the workflow is `bugfix`, the file is `bugfix.md`. |
| `design` | `design.md` |
| `tasks` | `tasks.md` |
| `review` | `review.md` |

A spec from sdd 2.x or earlier can have a `brief` phase and a `brief.md` file. Leave them as they are. Read `brief.md` as extra intent. New specs have no `brief` phase.

## Phase values

- A phase starts as `pending`. It becomes `draft` when a skill writes the artifact. It becomes `approved` when the user approves it at the gate.
- `stale` means that someone changed an upstream artifact after the user approved this phase.
- If you edit an approved artifact, set every later phase in `order` to `stale`. Only `/spec-sync` clears `stale`.

## Review phase

The `review` phase shows if the code of the spec has a current review.

| Value | Meaning | The skill that sets it |
|---|---|---|
| `pending` | The code has no review, or the code changed after the last review. | `/spec-run`, when it marks a leaf `[x]`. `/spec-sync`, when it clears `stale`. |
| `draft` | `review.md` exists, and the review round is open. | `/spec-review` |
| `approved` | The user approved `review.md` at the gate. No finding waits for a fix. | `/spec-review` |
| `stale` | An upstream artifact changed after the review. | The skill that edits the artifact |

## Base

`base` is a top-level field: `"base": "<commit SHA>"`. It is the commit SHA of `HEAD` before the first task of the spec ran. A new `.spec.json` has no `base` field. `/spec-run` adds it before the first task. `/spec-review` reads it to find the change, and adds it if the field is absent. If the folder is not a git repository, the field stays absent.

## Rules

- The `workflow` value does not change during the life of the spec. If the user needs a different workflow, make a new spec and copy the content.
- Only the spec skills write `.spec.json`. Agents only read it.
