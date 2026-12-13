"""Run sdd evals in Claude Code and Devin, one CLI call for each user reply.

Usage: python run.py <iteration-dir> [--harness claude-code,devin] [--eval 1,3] [--jobs 4] [--keep-state]
                     [--claude-model sonnet] [--devin-model claude-sonnet-5.5]

Each run gets a fresh copy of the fixture with git history, then the overlays as one more commit.
Turn 0 sends the eval prompt. Each later turn sends the simulated-user script, until the stop rule holds.
An eval with a `stages` list runs one new session for each stage, in the same repo. A stage with a `when`
condition runs only if the condition holds: stale, todo_leaves or review_open.
Claude Code runs with --plugin-dir. Devin runs with the plugin installed locally.

Before the runs, the script backs up ~/.config/sdd and the user-level spec-* agent files.
After the runs, it restores them and removes the local Devin install.
Order: Devin eval 2 (no setup), then eval 1 in each harness, one at a time.
Then the Claude Code setup files are removed, so Claude Code tests the shipped plugin agents.
The Devin setup stays, because Devin skills stop at the setup gate without it.
"""
import argparse
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import logs

EV = Path(__file__).resolve().parent
PLUGIN = EV.parent
HOME = Path.home()
STATE = HOME / ".config/sdd"
AGENT_DIRS = {"claude-code": HOME / ".claude/agents", "devin": HOME / ".config/devin/agents"}
VENV_BIN = EV / ".venv/bin"
TURN_TIMEOUT = 1800
MODELS = {"claude-code": "sonnet", "devin": "claude-sonnet-5.5"}
REPLY = ("(Simulated user.) Reply to your last question with this script. "
         "Answer only what you asked. If you asked nothing, continue the work. Script: {script}")


class HarnessError(Exception):
    pass


def sh(cmd, cwd=None, check=True, **kw):
    return subprocess.run(cmd, cwd=cwd, check=check, capture_output=True, text=True, **kw)


def build_repo(ev, repo):
    if repo.exists():
        shutil.rmtree(repo)
    shutil.copytree(EV / "fixtures" / ev["fixture"], repo, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    sh([str(EV / "fixtures/history.sh"), str(repo)])
    if ev["overlays"]:
        for o in ev["overlays"]:
            shutil.copytree(EV / "fixtures/overlays" / o, repo, dirs_exist_ok=True)
        sh(["git", "add", "-A"], cwd=repo)
        sh(["git", "-c", "user.name=Linh Pham", "-c", "user.email=linh@kiosk.dev", "commit", "-q", "-m", "Add spec fixture"], cwd=repo)


def spec_state(repo):
    out = []
    for p in sorted((repo / "docs/specs").glob("*/.spec.json")):
        try:
            out.append(json.loads(p.read_text()))
        except json.JSONDecodeError:
            pass
    return out


def leaf_marks(repo, required_only=False):
    marks = {}
    for p in (repo / "docs/specs").glob("*/tasks.md"):
        for m in re.finditer(r"^\s*- \[(.)\](\*?) (\d+\.\d+)\b", p.read_text(), re.M):
            if not (required_only and m.group(2)):
                marks[m.group(3)] = m.group(1)
    return marks


def decisions(repo):
    out = []
    for p in (repo / "docs/specs").glob("*/review.md"):
        out += [d.lower() for d in re.findall(r"\*\*Decision:\*\*\s*`?(\w+)", p.read_text())]
    return out


WHEN = {
    "stale": lambda repo: any("stale" in st.get("phases", {}).values() for st in spec_state(repo)),
    "todo_leaves": lambda repo: " " in leaf_marks(repo, required_only=True).values(),
    "review_open": lambda repo: any(st.get("phases", {}).get("review") != "approved" for st in spec_state(repo)),
}


def stages(ev):
    return ev.get("stages") or [{k: ev[k] for k in ("prompt", "simulated_user", "stop")}]


def stopped(ev, harness, repo, final_text):
    s = ev["stop"]
    if s.get("setup_entry"):
        try:
            if json.loads((STATE / "setup.json").read_text()).get(harness):
                return True
        except (OSError, json.JSONDecodeError):
            pass
    if s.get("phase_approved"):
        states = spec_state(repo)
        ok = any(st.get("phases", {}).get(s["phase_approved"]) == "approved" for st in states)
        if s.get("no_stale"):
            ok = ok and all("stale" not in st.get("phases", {}).values() for st in states)
        if ok:
            return True
    if s.get("leaves_done"):
        marks = leaf_marks(repo)
        if all(marks.get(l) == "x" for l in s["leaves_done"]):
            return True
    if s.get("all_leaves_done"):
        marks = leaf_marks(repo, required_only=True)
        if marks and set(marks.values()) == {"x"}:
            return True
    if s.get("review_decided"):
        d = decisions(repo)
        if d and "open" not in d and {"fix", "spec"} & set(d):
            return True
    return not waiting(final_text)


def waiting(text):
    tail = text[-1500:]
    return bool(re.search(r"\?|\b(reply|choose|pick|select|answer|approve|options?|confirm|which|decide|decisions?|tell me|give me|let me know|waiting for|cancell?ed)\b", tail, re.I))


def devin_session(repo):
    db = sqlite3.connect(f"file:{HOME / '.local/share/devin/cli/sessions.db'}?mode=ro", uri=True)
    row = db.execute("select id from sessions where working_directory = ? order by created_at desc limit 1", (str(repo),)).fetchone()
    return row[0] if row else None


def turn(harness, repo, prompt, sid, out, n, env):
    if harness == "claude-code":
        cmd = ["claude", "-p", "--model", MODELS[harness], "--plugin-dir", str(PLUGIN), "--dangerously-skip-permissions", "--output-format", "json"]
        cmd += ["--resume", sid] if sid else []
        cmd += [prompt]
    else:
        cmd = ["devin", "--process-model", "in-process", "--permission-mode", "dangerous", "--model", MODELS[harness]]
        cmd += ["-r", sid] if sid else []
        cmd += ["-p", "--", prompt]
    try:
        r = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, timeout=TURN_TIMEOUT, env=env)
        raw, err, rc = r.stdout, r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        raw, err, rc = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""), "TIMEOUT", -1
    (out / f"turn-{n}.json").write_text(json.dumps({"prompt": prompt, "stdout": raw, "stderr": err[-4000:]}, indent=2, ensure_ascii=False))
    tokens = 0
    if harness == "claude-code":
        try:
            j = json.loads(raw)
            u = j.get("usage", {})
            tokens = sum(u.get(k, 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
            if j.get("is_error") and j.get("api_error_status"):
                raise HarnessError(f"{j.get('api_error_status')} {j.get('api_error')}: {j.get('result', '')}")
            return j.get("result", ""), j.get("session_id", sid), tokens
        except json.JSONDecodeError:
            return raw, sid, 0
    if not raw.strip() and rc:
        raise HarnessError(f"devin exit {rc}: {err[-300:]}")
    return raw, devin_session(repo), tokens


def run_one(ev, harness, iteration):
    name = f"eval-{ev['id']}-{ev['name']}"
    run = iteration / name / harness / "run-1"
    out = run / "outputs"
    repo = out / "repo"
    out.mkdir(parents=True, exist_ok=True)
    (iteration / name / "eval_metadata.json").write_text(json.dumps(ev, indent=2, ensure_ascii=False))
    build_repo(ev, repo)
    env = dict(os.environ, PATH=f"{VENV_BIN}:{os.environ['PATH']}")
    start = time.time()
    tokens, turns, final, error, ran = 0, 0, "", None, []
    for stage in stages(ev):
        if error or (stage.get("when") and not WHEN[stage["when"]](repo)):
            continue
        spec = next((st.get("name", "") for st in spec_state(repo)), "")
        prompt = stage["prompt"].replace("{harness}", harness).replace("{spec}", spec)
        reply = REPLY.format(script=stage["simulated_user"])
        sid, first = None, turns
        for n in range(stage["stop"].get("max_turns", 20)):
            try:
                final, sid, t = turn(harness, repo, prompt if n == 0 else reply, sid, out, turns, env)
            except HarnessError as e:
                error = str(e)
                break
            tokens += t
            turns += 1
            if stopped(stage, harness, repo, final) or not sid:
                break
        ran.append({"prompt": prompt, "first_turn": first, "turns": turns - first})
    end = time.time()
    (out / "final.txt").write_text(final)
    sh(["git", "add", "-A"], cwd=repo)
    diff = sh(["git", "diff", "--cached", "HEAD", "--", ".", ":(exclude)*__pycache__*", ":(exclude)*.pytest_cache*", ":(exclude).hypothesis"], cwd=repo).stdout
    (out / "changes.diff").write_text(diff)
    sh(["git", "reset", "-q"], cwd=repo)
    logs.collect(harness, repo, out, since=start - 5)
    setup = STATE / "setup.json"
    if ev["name"] == "setup" and setup.exists():
        entry = json.loads(setup.read_text()).get(harness)
        if entry:
            dest = out / "setup"
            dest.mkdir(exist_ok=True)
            (dest / "setup.json").write_text(json.dumps({harness: entry}, indent=2))
            for f in entry.get("files", []):
                if Path(f).exists():
                    shutil.copy(f, dest / Path(f).name)
    d = round(end - start, 1)
    (run / "timing.json").write_text(json.dumps({"total_tokens": tokens, "duration_ms": int(d * 1000), "total_duration_seconds": d, "turns": turns, "stages": ran, "harness_error": error}, indent=2))
    print(f"done {name} {harness}: {turns} turns, {d}s{' HARNESS ERROR: ' + error if error else ''}", flush=True)


def backup(iteration):
    b = iteration / "_state_backup"
    if b.exists():
        return
    b.mkdir(parents=True)
    if STATE.exists():
        shutil.copytree(STATE, b / "sdd")
    for h, d in AGENT_DIRS.items():
        for f in d.glob("spec-*.md"):
            (b / h).mkdir(exist_ok=True)
            shutil.copy(f, b / h / f.name)


def clear_setup(harness=None):
    p = STATE / "setup.json"
    if not p.exists():
        return
    state = json.loads(p.read_text())
    for h in [harness] if harness else list(state):
        entry = state.pop(h, None) or {}
        for f in entry.get("files", []):
            Path(f).unlink(missing_ok=True)
    p.write_text(json.dumps(state, indent=2) + "\n")


def restore(iteration):
    b = iteration / "_state_backup"
    clear_setup()
    shutil.rmtree(STATE, ignore_errors=True)
    if (b / "sdd").exists():
        shutil.copytree(b / "sdd", STATE)
    for h, d in AGENT_DIRS.items():
        for f in (b / h).glob("spec-*.md") if (b / h).exists() else []:
            shutil.copy(f, d / f.name)
    shutil.rmtree(b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("iteration")
    ap.add_argument("--harness", default="claude-code,devin")
    ap.add_argument("--eval", default="")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--keep-state", action="store_true", help="do not restore user state or remove the Devin install at the end")
    ap.add_argument("--claude-model", default=MODELS["claude-code"], help="model alias or full name for Claude Code")
    ap.add_argument("--devin-model", default=MODELS["devin"], help="model UID or family name for Devin")
    a = ap.parse_args()
    MODELS.update({"claude-code": a.claude_model, "devin": a.devin_model})
    iteration = Path(a.iteration).resolve()
    iteration.mkdir(parents=True, exist_ok=True)
    harnesses = a.harness.split(",")
    ids = {int(i) for i in a.eval.split(",") if i}
    evals = [e for e in json.loads((EV / "evals.json").read_text())["evals"] if not ids or e["id"] in ids]
    jobs = [(e, h) for e in evals for h in harnesses if h in e["harnesses"]]
    backup(iteration)
    if "devin" in harnesses:
        sh(["devin", "plugins", "install", str(PLUGIN), "--local", "-y"], check=False)
    try:
        first = [j for j in jobs if j[0]["name"] == "gate-no-setup"] + [j for j in jobs if j[0]["name"] == "setup"]
        for e, h in first:
            if e["name"] == "gate-no-setup":
                clear_setup(h)
            run_one(e, h, iteration)
        if any(e["name"] == "setup" and h == "claude-code" for e, h in first):
            clear_setup("claude-code")
        rest = [j for j in jobs if j not in first]
        if any(h == "devin" for _, h in rest) and not json.loads((STATE / "setup.json").read_text() if (STATE / "setup.json").exists() else "{}").get("devin"):
            sys.exit("Devin has no setup entry, so each Devin run stops at the setup gate. Add eval 1 to --eval, and read its transcript if it ran.")
        with ThreadPoolExecutor(a.jobs) as pool:
            for f in [pool.submit(run_one, e, h, iteration) for e, h in rest]:
                f.result()
    finally:
        if not a.keep_state:
            restore(iteration)
            if "devin" in harnesses:
                sh(["devin", "plugins", "remove", "sdd"], check=False)


if __name__ == "__main__":
    main()
