# sdd evals

These evals run the sdd skills in Claude Code and Devin on a small Python project. A script plays the user, and a grader checks the results.

## Files

| File | What it does |
|---|---|
| `evals.json` | The 17 evals: prompt, simulated-user script, stop rule and expectations. An eval with `stages` runs one session for each stage. |
| `fixtures/lending/` | The base project: a lending library package with one planted bug (a return on the due date costs one day of fee). |
| `fixtures/history.sh` | Builds the base project as dated commits. The commit messages hold the reasons that `spec-scout` must find, for example the reverted holds queue (#14). |
| `fixtures/overlays/` | Spec folders and code that an eval copies over the base project. `renewals-*` overlays stack on `renewals-approved`. `renewals-review-defects` holds three planted code defects. `renewals-review-clean` holds code with no planted defect. |
| `run.py` | Runs the evals, one CLI call for each user reply. |
| `logs.py` | Reads the session logs of the harness. Writes `transcript.md` and `subagents.json`. |
| `grade.py` | Checks each run against its expectations. Writes `grading.json`. It imports `../scripts/spec_lint.py` for the slice-wave check and the spec_lint expectation. |
| `benchmark.py` | Combines the gradings into `benchmark.json` and `benchmark.md`. |

## Evals

| # | Eval | Skill | Harness |
|---|---|---|---|
| 1 | setup | `spec-setup` | Claude Code, Devin |
| 2 | gate-no-setup | `spec-new` | Devin |
| 3 | new-tiny | `spec-new` | Claude Code, Devin |
| 4 | new-reqfirst-holds | `spec-new` (scout + brainstorm, Requirements-First) | Claude Code, Devin |
| 5 | new-designfirst-export | `spec-new` (Design-First) | Claude Code, Devin |
| 6 | new-bugfix-due-date | `spec-new` (Bugfix) | Claude Code, Devin |
| 7 | new-quickplan-search | `spec-new` (Quick Plan) | Claude Code, Devin |
| 8 | analyze-defects | `spec-analyze` | Claude Code, Devin |
| 9 | sync-req-added | `spec-sync` | Claude Code, Devin |
| 10 | sync-code-done | `spec-sync` | Claude Code, Devin |
| 11 | run-waves | `spec-run` (waves mode, one runner for each slice) | Claude Code, Devin |
| 12 | run-property-fail | `spec-run` | Claude Code, Devin |
| 13 | review-defects | `spec-review` | Claude Code, Devin |
| 14 | review-clean | `spec-review` | Claude Code, Devin |
| 15 | chain-quickplan-search | `spec-new` → `spec-run` → `spec-review` → fix loop | Claude Code, Devin |
| 16 | chain-review-fix-loop | `spec-review` → `spec-sync` → `spec-run` → delta `spec-review` | Claude Code, Devin |
| 17 | run-all | `spec-run` (mode question, all mode, one runner) | Claude Code, Devin |

## Run

Create the virtual environment one time:

```bash
python3 -m venv plugins/sdd/evals/.venv
plugins/sdd/evals/.venv/bin/pip install -r plugins/sdd/evals/requirements.txt
```

Run, grade and combine:

```bash
cd plugins/sdd/evals
python3 run.py iteration-1                       # all evals, both harnesses
python3 run.py iteration-1 --harness devin --eval 2,1,3
python3 run.py iteration-1 --harness devin --devin-model claude-sonnet-5-5-high
python3 grade.py iteration-1
python3 benchmark.py iteration-1
```

## What the runner changes on your machine

- Claude Code runs on `--claude-model` (default `sonnet`) and loads the plugin with `--plugin-dir`.
- Devin runs on `--devin-model` (default `claude-sonnet-5.5`). It loads the plugin with `devin plugins install ./plugins/sdd --local -y`. The runner removes it at the end.
- `benchmark.md` shows the parent models that ran. Check that column: Devin accepts a model UID that is not in `devin models list` and then runs a different model.
- The runner backs up `~/.config/sdd` and the user-level `spec-*` agent files, and restores them at the end. Use `--keep-state` to skip the restore.
- Order: Devin eval 2 runs first, with no setup. Then eval 1 runs in each harness. Then the runner removes the Claude Code setup files, so the other Claude Code runs use the plugin agents as they ship. Devin keeps its setup, because Devin skills stop at the setup gate without it. If you run a subset of the evals in Devin, add eval 1 to the subset.

## Stages

Eval 15 runs the workflow as a chain. Each stage is one command in a new session, in the same repo:

1. `spec-new` (Quick Plan) writes the spec.
2. `spec-run` runs the tasks.
3. `spec-review` reviews the code.
4. `spec-sync` runs only if a phase is `stale`.
5. `spec-run` runs only if a required leaf is open.
6. `spec-review` runs only if the `review` phase is not `approved`.

Eval 16 starts from code with planted defects, so its fix loop always runs: `spec-review`, `spec-sync`, `spec-run`, then the delta review.

`timing.json` lists the stages that ran.

Each run writes `<iteration>/eval-<id>-<name>/<harness>/run-1/` with `outputs/repo`, `transcript.md`, `subagents.json`, `changes.diff`, `turn-*.json` and `timing.json`. Iteration folders are gitignored.
