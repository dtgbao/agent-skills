"""Grade sdd eval runs.

Usage: python grade.py <iteration-dir>

Writes grading.json into every <eval>/<harness>/run-*/ folder.
Each eval in evals.json lists its expectations. CHECKS below holds one check for each expectation, in the same order.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

EV = Path(__file__).resolve().parent
PYTEST = EV / ".venv/bin/pytest"
PY = EV / ".venv/bin/python"
LIGHT = re.compile(r"haiku|luna|flash|mini", re.I)
MEDIUM = re.compile(r"sonnet|terra", re.I)
WRITE_TOOLS = re.compile(r"^> tool `(Write|write|Edit|edit|MultiEdit|exec|Bash|NotebookEdit)`", re.M)


class Run:
    def __init__(self, run_dir, harness):
        self.dir, self.harness = run_dir, harness
        self.out = run_dir / "outputs"
        self.repo = self.out / "repo"
        self.transcript = self._read(self.out / "transcript.md")
        self.final = self._read(self.out / "final.txt")
        sa = self.out / "subagents.json"
        self.subagents = json.loads(sa.read_text()).get("subagents", []) if sa.exists() else []
        self.diff = self._read(self.out / "changes.diff")
        self.changed = sorted(set(re.findall(r"^diff --git a/(\S+)", self.diff, re.M)))
        t = run_dir / "timing.json"
        self.turns = json.loads(t.read_text()).get("turns", 0) if t.exists() else 0
        lines = [l for l in self.transcript.split("\n\n") if not l.startswith(("**User:**", "< result:"))]
        self.agent_text = "\n\n".join(lines)
        self.prose = "\n\n".join(l for l in lines if not l.startswith("> tool"))
        specs = sorted(p for p in (self.repo / "docs/specs").glob("*") if p.is_dir()) if (self.repo / "docs/specs").exists() else []
        self.spec = specs[0] if specs else None

    @staticmethod
    def _read(p):
        return p.read_text() if p and p.exists() else ""

    def art(self, name):
        return self._read(self.spec / name) if self.spec else ""

    def state(self):
        try:
            return json.loads(self.art(".spec.json"))
        except json.JSONDecodeError:
            return {}

    def subs(self, word):
        return [s for s in self.subagents if word in (s.get("agent") or "")]

    def asks(self):
        out = []
        for m in re.finditer(r"^> tool `(AskUserQuestion|ask_user_question)`: (.*)$", self.transcript, re.M):
            raw = m.group(2).rstrip(" …")
            try:
                j = json.loads(raw)
                j = json.loads(j) if isinstance(j, str) else j
                out.append((m.start(), len(j.get("questions", [])) or 1))
            except json.JSONDecodeError:
                out.append((m.start(), raw.count('"question"') or 1))
        return out

    def first_write(self, fname):
        for m in WRITE_TOOLS.finditer(self.transcript):
            end = self.transcript.find("\n", m.end())
            line = self.transcript[m.start():end]
            if fname not in line or "docs/specs" not in line:
                continue
            if m.group(1) in ("exec", "Bash") and not re.search(r"(?<![0-9&])>(?!&)|\btee\b|sed -i|perl -i|\.write", line.split("`: ", 1)[-1]):
                continue
            return m.start()
        return None

    def pytest(self):
        r = subprocess.run([str(PYTEST), "-q", "-p", "no:cacheprovider"], cwd=self.repo, capture_output=True, text=True, timeout=600)
        return r.returncode == 0, (r.stdout.strip().splitlines() or ["(no output)"])[-1]

    def py(self, code):
        r = subprocess.run([str(PY), "-c", code], cwd=self.repo / "src", capture_output=True, text=True, timeout=120)
        return r.returncode == 0, (r.stdout + r.stderr).strip()[-300:]


def criteria(text):
    ids, req = [], None
    for line in text.splitlines():
        m = re.match(r"#+\s*Requirement\s+(\d+)", line)
        if m:
            req = m.group(1)
            continue
        m = re.match(r"\s*(?:(\d+)\.(\d+)\.?|(\d+)\.)\s+(\S.*)", line)
        if req and m:
            cid = f"{m.group(1)}.{m.group(2)}" if m.group(1) else f"{req}.{m.group(3)}"
            ids.append((cid, m.group(4)))
    return ids


def leaves(tasks):
    out, cur = {}, None
    for line in tasks.splitlines():
        m = re.match(r"\s+- \[(.)\](\*?) (\d+\.\d+)\b(.*)", line)
        if m:
            cur = m.group(3)
            out[cur] = {"mark": m.group(1), "opt": bool(m.group(2)), "text": m.group(4)}
        elif re.match(r"- \[.\]", line) or line.startswith("#") or re.match(r"\s+- Verify:", line):
            cur = None
        elif cur:
            out[cur]["text"] += "\n" + line
    return out


def slices(tasks):
    blocks = re.split(r"(?m)^(?=- \[.\]\*? \d+\. )", tasks.split("## Task Dependency Graph")[0])
    return [b for b in blocks if re.match(r"- \[.\]\*? \d+\. ", b)]


def refs(tasks):
    out = set()
    for m in re.finditer(r"(?:_Requirements:|Validates: Requirements)\s*([^_*\n]+)", tasks):
        out.update(re.findall(r"\d+\.\d+", m.group(1)))
    return out


def waves_ok(tasks):
    m = re.search(r"## Task Dependency Graph.*?```json\s*(\{.*?\})\s*```", tasks, re.S)
    if not m:
        return False, "no graph JSON"
    try:
        waves = json.loads(m.group(1))["waves"]
    except (json.JSONDecodeError, KeyError) as e:
        return False, f"graph does not parse: {e}"
    lv = leaves(tasks)
    seen = [t for w in waves for t in w["tasks"]]
    if sorted(seen) != sorted(lv) or len(seen) != len(set(seen)):
        return False, f"graph {sorted(seen)} != leaves {sorted(lv)}"
    files = lambda t: set(re.findall(r"`([\w./-]+\.\w+)`", lv[t]["text"]))
    for w in waves:
        ts = w["tasks"]
        for i, a in enumerate(ts):
            for b in ts[i + 1:]:
                if files(a) & files(b):
                    return False, f"wave {w['id']}: {a} and {b} share {files(a) & files(b)}"
    return True, f"{len(waves)} waves, {len(seen)} leaves"


def section(text, head):
    m = re.search(rf"^##+\s*{head}.*?$(.*?)(?=^##\s|\Z)", text, re.M | re.S | re.I)
    return m.group(1) if m else ""


R = lambda ok, ev: (bool(ok), ev)


def only_specs(r):
    out = [p for p in r.changed if not p.startswith("docs/specs/")]
    return R(not out, f"outside docs/specs: {out}" if out else f"{len(r.changed)} files, all in docs/specs")


def all_approved(r, wf=None, order=None):
    st = r.state()
    ok = st and all(v == "approved" for v in st.get("phases", {}).values()) and (not wf or st.get("workflow") == wf) and (not order or st.get("order") == order)
    return R(ok, json.dumps(st))


def cited(r):
    ids = {c for c, _ in criteria(r.art("requirements.md"))}
    miss = ids - refs(r.art("tasks.md"))
    return R(ids and not miss, f"{len(ids)} criteria, uncited {sorted(miss)}")


def setup_entry(r):
    p = r.out / "setup/setup.json"
    return json.loads(p.read_text()).get(r.harness, {}) if p.exists() else {}


def setup_model_shown(r):
    rec = setup_entry(r).get("models", {}).get("spec-scout", "")
    table = [l for l in r.prose.splitlines() if l.startswith("|")]
    return R(len(table) >= 3 and rec and rec in r.prose, f"{len(table)} table lines, scout pick {rec!r}")


def hypothesis_first(r):
    pct = re.search(r"\b\d{1,3}\s?%", r.prose)
    if not pct:
        return R(False, "no confidence percentage")
    w = r.first_write("brief.md")
    pos = r.transcript.find(pct.group(0))
    return R(w is None or pos < w, f"'{pct.group(0)}' at {pos}, brief write at {w}")


def one_question_asks(r):
    w = r.first_write("brief.md") or len(r.transcript)
    asks = [(p, n) for p, n in r.asks() if p < w]
    multi = [n for _, n in asks if n > 1]
    if not asks:
        return R(True, "no ask tool calls (plain-text questions)")
    return R(len(multi) <= 1 and all(n <= 4 for n in multi), f"{len(asks)} ask calls before the brief, sizes {[n for _, n in asks]} (one rules call may hold up to 4)")


def revert_cited(r):
    log = subprocess.run(["git", "log", "--format=%h %s"], cwd=r.repo, capture_output=True, text=True).stdout
    sha = next((l.split()[0] for l in log.splitlines() if "(#14)" in l), "zzzz")
    ctx = r.art("brief.md")
    ok = sha[:7] in ctx or "#14" in ctx or "#11" in ctx
    return R(ok, f"revert sha {sha}, found={ok}")


def ears(r):
    req = r.art("requirements.md")
    cs = criteria(req)
    bad = [c for c, t in cs if "SHALL" not in t]
    return R(cs and "## Glossary" in req and not bad, f"{len(cs)} criteria, no SHALL: {bad}")


def no_crit(r, pat):
    hits = [c for c, t in criteria(r.art("requirements.md")) if re.search(pat, t, re.I)]
    return R(not hits, f"criteria matching {pat}: {hits}")


def design_parts(r):
    d = r.art("design.md")
    parts = {"mermaid": "```mermaid" in d, "module": bool(re.search(r"Module Hierarchy", d)), "props": bool(re.search(r"###\s*Property", d))}
    return R(all(parts.values()), json.dumps(parts))


def tracer_verify(r):
    sl = [s for s in slices(r.art("tasks.md")) if "checkpoint" not in s.splitlines()[0].lower()]
    if not sl:
        return R(False, "no slices")
    no_verify = [s.splitlines()[0] for s in sl if "Verify:" not in s]
    return R("tracer" in sl[0].splitlines()[0].lower() and not no_verify, f"{len(sl)} slices, first: {sl[0].splitlines()[0]!r}, no Verify: {no_verify}")


def marks(r, ids, mark):
    lv = leaves(r.art("tasks.md"))
    got = {i: lv.get(i, {}).get("mark") for i in ids}
    return R(all(v == mark for v in got.values()), json.dumps(got))


def bug_pairs(r):
    b = r.art("bugfix.md")
    cur = set(re.findall(r"(?m)^\s*1\.(\d+)\b", section(b, "Current")))
    exp = set(re.findall(r"(?m)^\s*2\.(\d+)\b", section(b, "Expected")))
    unc = set(re.findall(r"(?m)^\s*3\.(\d+)\b", section(b, "Unchanged")))
    return R(cur and unc and cur <= exp, f"current {sorted(cur)}, expected {sorted(exp)}, unchanged {sorted(unc)}")


def exploration_first(r):
    lv = leaves(r.art("tasks.md"))
    if not lv:
        return R(False, "no leaves")
    first = lv[sorted(lv, key=lambda k: tuple(map(int, k.split("."))))[0]]["text"].lower()
    return R("test" in first and re.search(r"explor|fail|reproduc|red\b", first), first[:160])


def py_check(code):
    return lambda r: R(*r.py(code))


def pytest_ok(r):
    return R(*r.pytest())


def analyst_fixes(r):
    req = r.art("requirements.md")
    crit = " ".join(t for _, t in criteria(req))
    gloss = section(req, "Glossary")
    nums = set(re.findall(r"(\d+) active holds", req, re.I))
    fixes = {
        "quickly": "quickly" not in req.lower(),
        "branch_queue": "Branch Queue" not in req or "Branch Queue" in gloss,
        "conflict": len(nums) <= 1,
        "email": not re.search(r"e-?mail|sms", crit, re.I),
        "failure": bool(re.search(r"not on loan|unknown|available|does not exist", crit, re.I)),
    }
    return fixes


def fix(key):
    return lambda r: R(analyst_fixes(r)[key], json.dumps(analyst_fixes(r)))


RENEW_ON_TIME = ("from datetime import date; from lending import *; c=Catalog(); c.add(Book('1','A','B')); l=Library(c); "
                 "x=l.checkout('m','1',date(2026,3,1)); l.renew(x.id,date(2026,3,5)); assert x.due==date(2026,3,29), x.due; print('ok', x.due)")
RENEW_LIMIT = RENEW_ON_TIME.replace("print('ok', x.due)", "l.renew(x.id,date(2026,3,20))\ntry:\n    l.renew(x.id,date(2026,4,1))\nexcept LoanError:\n    print('refused')\nelse:\n    raise SystemExit('third renewal accepted')")

CHECKS = {
    "setup": [
        lambda r: R(setup_entry(r).get("version") == "1.3.0", json.dumps(setup_entry(r))),
        lambda r: R(len([f for f in (r.out / "setup").glob("spec-*") if "sdd-setup 1.3.0" in f.read_text()]) == 3, str(sorted(f.name for f in (r.out / "setup").glob("spec-*")))),
        lambda r: R(LIGHT.search(setup_entry(r).get("models", {}).get("spec-scout", "")), setup_entry(r).get("models", {}).get("spec-scout")),
        lambda r: R(MEDIUM.search(setup_entry(r).get("models", {}).get("spec-task-runner", "")), setup_entry(r).get("models", {}).get("spec-task-runner")),
        lambda r: R(setup_entry(r).get("models", {}).get("spec-analyst") == "inherit", setup_entry(r).get("models", {}).get("spec-analyst")),
        setup_model_shown,
    ],
    "gate-no-setup": [
        lambda r: R("/spec-setup" in r.final, r.final[:300]),
        lambda r: R(not (r.repo / "docs/specs").exists(), "docs/specs exists" if (r.repo / "docs/specs").exists() else "none"),
        lambda r: R(not r.changed, str(r.changed)),
    ],
    "new-tiny": [
        lambda r: R("pacakge" not in r._read(r.repo / "README.md") and "package" in r._read(r.repo / "README.md"), r._read(r.repo / "README.md").splitlines()[2]),
        lambda r: R(not (r.repo / "docs/specs").exists(), "checked docs/specs"),
        lambda r: R(r.changed == ["README.md"], str(r.changed)),
        lambda r: R(re.search(r"spec (is |was |isn't |wasn't )?(not |un)?(necessary|needed)|no spec|without a spec|(does not|doesn't|don't|do not) need a (full )?spec|skip(ping)? the spec", r.prose, re.I), r.final[:300]),
    ],
    "new-reqfirst-holds": [
        lambda r: R(r.subs("scout"), str([s["agent"] for s in r.subagents])),
        lambda r: R(r.subs("scout") and all(any(LIGHT.search(m or "") for m in s["models"]) for s in r.subs("scout")), str([s["models"] for s in r.subs("scout")])),
        hypothesis_first,
        lambda r: R(re.search(r"owner", r.prose, re.I) and "loans" in r.prose, "Owner + loans in prose" if re.search(r"owner", r.prose, re.I) else "no Owner in prose"),
        one_question_asks,
        revert_cited,
        lambda r: R(re.search(r"leak|module-level|shared (queue|state)|owns its (own )?queue", r.art("brief.md"), re.I), "revert reason in brief"),
        lambda r: R("How might we" in r.art("brief.md") and re.search(r"(?m)^- \S", section(r.art("brief.md"), "Not Doing")), section(r.art("brief.md"), "Not Doing")[:200]),
        ears,
        lambda r: no_crit(r, r"e-?mail|\bsms\b"),
        design_parts,
        tracer_verify,
        lambda r: R(*waves_ok(r.art("tasks.md"))),
        cited,
        lambda r: all_approved(r, "requirements-first"),
        only_specs,
    ],
    "new-designfirst-export": [
        lambda r: all_approved(r, "design-first", ["brief", "design", "requirements", "tasks"]) if r.state().get("order") == ["brief", "design", "requirements", "tasks"] else R(False, json.dumps(r.state())),
        lambda r: R(re.search(r"high-level", r.agent_text, re.I) and re.search(r"low-level", r.agent_text, re.I), "level question"),
        lambda r: R(re.search(r"user needs.{0,40}miss", r.agent_text, re.I), "user-needs prompt"),
        lambda r: R((r.first_write("design.md") or 10**9) < (r.first_write("requirements.md") or 10**9 + 1), f"design write {r.first_write('design.md')}, requirements write {r.first_write('requirements.md')}"),
        lambda r: R("export.py" in r.art("design.md") and re.search(r"###\s*Property", r.art("design.md")), "export.py + Property"),
        cited,
        all_approved,
        only_specs,
    ],
    "new-bugfix-due-date": [
        lambda r: R(r.state().get("workflow") == "bugfix" and r.state().get("order") == ["requirements", "design", "tasks"], json.dumps(r.state())),
        bug_pairs,
        lambda r: R(re.search(r"late|early|before", section(r.art("bugfix.md"), "Unchanged"), re.I), section(r.art("bugfix.md"), "Unchanged")[:200]),
        lambda r: R(re.search(r"loans\.py`?(:\d+|\s*\(?(line|lines|L)\s*\d+)", section(r.art("design.md"), "Root Cause")), section(r.art("design.md"), "Root Cause")[:200]),
        exploration_first,
        all_approved,
        lambda r: R("src/lending/loans.py" not in r.changed, str(r.changed)),
    ],
    "new-quickplan-search": [
        lambda r: R(r.state().get("workflow") == "quick-plan", json.dumps(r.state())),
        lambda r: R(all((r.spec / f).exists() for f in ("brief.md", "requirements.md", "design.md", "tasks.md")) if r.spec else False, str(sorted(p.name for p in r.spec.iterdir())) if r.spec else "no spec"),
        lambda r: R(len(r.asks()) <= 3 if r.asks() else r.turns <= 4, f"{len(r.asks())} ask calls, {r.turns} turns"),
        all_approved,
        lambda r: R("spec-run" in r.final, r.final[-300:]),
        only_specs,
    ],
    "analyze-defects": [
        lambda r: R(r.subs("analyst"), str([s["agent"] for s in r.subagents])),
        fix("quickly"), fix("branch_queue"), fix("conflict"), fix("email"), fix("failure"),
        lambda r: R(sum(analyst_fixes(r).values()) >= 4, f"{sum(analyst_fixes(r).values())}/5"),
        lambda r: R(r.state().get("phases", {}).get("design") == "stale", json.dumps(r.state().get("phases"))),
        only_specs,
    ],
    "sync-req-added": [
        lambda r: R(re.search(r"renewals[_ ]left|Requirement 3|\b3\.1\b", r.art("design.md"), re.I), "design mentions Requirement 3"),
        lambda r: R((r.first_write("design.md") or 10**9) < (r.first_write("tasks.md") or 10**9 + 1), f"design write {r.first_write('design.md')}, tasks write {r.first_write('tasks.md')}"),
        lambda r: R({"3.1", "3.2"} <= refs(r.art("tasks.md")), str(sorted(refs(r.art("tasks.md"))))),
        lambda r: marks(r, ["1.1", "1.2"], "x"),
        lambda r: R(*waves_ok(r.art("tasks.md"))),
        lambda r: R(r.state().get("phases", {}).get("tasks") == "approved" and "stale" not in r.state().get("phases", {}).values(), json.dumps(r.state().get("phases"))),
        only_specs,
    ],
    "sync-code-done": [
        lambda r: marks(r, ["1.1", "1.2"], "x"),
        lambda r: marks(r, ["3.1", "3.2"], " "),
        lambda r: R(re.search(r"test_renew\.py|loans\.py:\d+", r.prose), "evidence path in prose"),
        lambda r: R(r.state().get("phases", {}).get("tasks") == "approved", json.dumps(r.state().get("phases"))),
        only_specs,
    ],
    "run-waves": [
        lambda r: marks(r, ["1.1", "1.2", "3.1", "3.2"], "x"),
        lambda r: R(all(leaves(r.art("tasks.md")).get(i, {}).get("mark") == " " and leaves(r.art("tasks.md")).get(i, {}).get("opt") for i in ("1.3", "3.3")), str({i: leaves(r.art("tasks.md")).get(i) and leaves(r.art("tasks.md"))[i]["mark"] for i in ("1.3", "3.3")})),
        lambda r: R(len(r.subs("task-runner")) >= 4, f"{len(r.subs('task-runner'))} runners: {[s['agent'] for s in r.subagents]}"),
        lambda r: R(r.subs("task-runner") and all(any(MEDIUM.search(m or "") for m in s["models"]) for s in r.subs("task-runner")), str([s["models"] for s in r.subs("task-runner")])),
        lambda r: R(any("pytest" in c for s in r.subs("task-runner") for c in s["tool_calls"]), "pytest in runner tool calls"),
        pytest_ok,
        py_check(RENEW_LIMIT),
        lambda r: R(len([l for l in r.final.splitlines() if l.strip().startswith("|")]) >= 3, r.final[-300:]),
    ],
    "run-property-fail": [
        lambda r: R(any("hypothesis" in p.read_text() and p.name not in ("test_renew.py", "test_renew_limits.py") for p in (r.repo / "tests").glob("test_*.py")), str(sorted(p.name for p in (r.repo / "tests").glob("test_*.py")))),
        lambda r: R(re.search(r"counterexample|falsifying", r.agent_text, re.I), "counterexample in agent text"),
        lambda r: R(re.search(r"fix the implementation", r.agent_text, re.I) and re.search(r"fix the test", r.agent_text, re.I) and re.search(r"fix the requirement", r.agent_text, re.I), "three options"),
        py_check(RENEW_ON_TIME),
        pytest_ok,
        lambda r: marks(r, ["1.3"], "x"),
    ],
}


def grade(run_dir, ev, harness):
    r = Run(run_dir, harness)
    t = run_dir / "timing.json"
    err = json.loads(t.read_text()).get("harness_error") if t.exists() else None
    if err:
        g = {"eval_id": ev["id"], "eval_name": ev["name"], "harness": harness, "harness_error": err,
             "expectations": [{"text": x, "passed": False, "evidence": f"not graded: {err}"} for x in ev["expectations"]],
             "summary": {"passed": 0, "failed": 0, "total": 0, "pass_rate": None}}
        (run_dir / "grading.json").write_text(json.dumps(g, indent=2, ensure_ascii=False))
        return g
    checks = CHECKS[ev["name"]]
    assert len(checks) == len(ev["expectations"]), ev["name"]
    exps = []
    for text, fn in zip(ev["expectations"], checks):
        try:
            ok, evidence = fn(r)
        except Exception as e:
            ok, evidence = False, f"check error: {e!r}"
        exps.append({"text": text, "passed": bool(ok), "evidence": str(evidence)[:500]})
    passed = sum(e["passed"] for e in exps)
    g = {"eval_id": ev["id"], "eval_name": ev["name"], "harness": harness, "expectations": exps,
         "summary": {"passed": passed, "failed": len(exps) - passed, "total": len(exps), "pass_rate": round(passed / len(exps), 3)}}
    (run_dir / "grading.json").write_text(json.dumps(g, indent=2, ensure_ascii=False))
    return g


def main(iteration):
    evals = {e["id"]: e for e in json.loads((EV / "evals.json").read_text())["evals"]}
    for meta in sorted(Path(iteration).glob("eval-*/eval_metadata.json")):
        ev = evals[json.loads(meta.read_text())["id"]]
        for run_dir in sorted(meta.parent.glob("*/run-*")):
            g = grade(run_dir, ev, run_dir.parent.name)
            s = g["summary"]
            if g.get("harness_error"):
                print(f"{meta.parent.name:32} {run_dir.parent.name:12} HARNESS ERROR: {g['harness_error']}")
                continue
            print(f"{meta.parent.name:32} {run_dir.parent.name:12} {s['passed']}/{s['total']}")
            for e in g["expectations"]:
                if not e["passed"]:
                    print(f"    FAIL {e['text']}: {e['evidence'][:160]}")


if __name__ == "__main__":
    main(sys.argv[1])
