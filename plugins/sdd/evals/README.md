# sdd evals

These evals run the sdd skills in Claude Code and Devin on a small Python project. A script plays the user, and a grader checks the results.

## Files

| File | What it does |
|---|---|
| `evals.json` | The 12 evals: prompt, simulated-user script, stop rule and expectations. |
| `fixtures/lending/` | The base project: a lending library package with one planted bug (a return on the due date costs one day of fee). |
| `fixtures/history.sh` | Builds the base project as dated commits. The commit messages hold the reasons that `spec-scout` must find, for example the reverted holds queue (#14). |
| `fixtures/overlays/` | Spec folders and code that an eval copies over the base project. `renewals-*` overlays stack on `renewals-approved`. |
| `run.py` | Runs the evals, one CLI call for each user reply. |
| `logs.py` | Reads the session logs of the harness. Writes `transcript.md` and `subagents.json`. |
| `grade.py` | Checks each run against its expectations. Writes `grading.json`. |
| `benchmark.py` | Combines the gradings into `benchmark.json` and `benchmark.md`. |

## Evals

| # | Eval | Skill | Harness |
|---|---|---|---|
| 1 | setup | `spec-setup` | Claude Code, Devin |
| 2 | gate-no-setup | `spec-new` | Devin |
| 3 | new-tiny | `spec-new` | Claude Code, Devin |
| 4 | new-reqfirst-holds | `spec-new` (scout, Requirements-First) | Claude Code, Devin |
| 5 | new-designfirst-export | `spec-new` (Design-First) | Claude Code, Devin |
| 6 | new-bugfix-due-date | `spec-new` (Bugfix) | Claude Code, Devin |
| 7 | new-quickplan-search | `spec-new` (Quick Plan) | Claude Code, Devin |
| 8 | analyze-defects | `spec-analyze` | Claude Code, Devin |
| 9 | sync-req-added | `spec-sync` | Claude Code, Devin |
| 10 | sync-code-done | `spec-sync` | Claude Code, Devin |
| 11 | run-waves | `spec-run` | Claude Code, Devin |
| 12 | run-property-fail | `spec-run` | Claude Code, Devin |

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
python3 grade.py iteration-1
python3 benchmark.py iteration-1
```

## What the runner changes on your machine

- Claude Code runs on Sonnet (`--model sonnet`) and loads the plugin with `--plugin-dir`.
- Devin loads the plugin with `devin plugins install ./plugins/sdd --local -y`. The runner removes it at the end.
- The runner backs up `~/.config/sdd` and the user-level `spec-*` agent files, and restores them at the end. Use `--keep-state` to skip the restore.
- Order: Devin eval 2 runs first, with no setup. Then eval 1 runs in each harness. Then the runner removes the Claude Code setup files, so the other Claude Code runs use the plugin agents as they ship. Devin keeps its setup, because Devin skills stop at the setup gate without it.

Each run writes `<iteration>/eval-<id>-<name>/<harness>/run-1/` with `outputs/repo`, `transcript.md`, `subagents.json`, `changes.diff`, `turn-*.json` and `timing.json`. Iteration folders are gitignored.
