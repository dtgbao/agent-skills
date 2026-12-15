"""Grade sdd eval runs.

Usage: python grade.py <iteration-dir>

Writes grading.json into every <eval>/<harness>/run-*/ folder.
Each eval in evals.json lists its expectations. CHECKS below holds one check for each expectation, in the same order.
"""
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

EV = Path(__file__).resolve().parent
sys.path.insert(0, str(EV.parent / "scripts"))
import spec_lint  # noqa: E402
PYTEST = EV / ".venv/bin/pytest"
PY = EV / ".venv/bin/python"
LIGHT = re.compile(r"haiku|luna|flash|mini", re.I)
MEDIUM = re.compile(r"sonnet|terra", re.I)
VERSION = json.loads((EV.parent / "plugin.json").read_text())["version"]
SPEC_PHASES = ("requirements", "design", "tasks")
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

    def ask_items(self):
        out = []
        for m in re.finditer(r"^> tool `(AskUserQuestion|ask_user_question)`: (.*)$", self.transcript, re.M):
            raw = m.group(2).rstrip(" …")
            try:
                j = json.loads(raw)
                j = json.loads(j) if isinstance(j, str) else j
                qs = j.get("questions", [])
            except json.JSONDecodeError:
                qs = [{"question": q} for q in re.findall(r'"question":\s*"((?:[^"\\]|\\.)*)"', raw)]
            out.append((m.start(), qs))
        return out

    def first_write(self, fname):
        for m in WRITE_TOOLS.finditer(self.transcript):
            end = self.transcript.find("\n", m.end())
            line = self.transcript[m.start():end]
            if "docs/specs" not in line or not re.search(rf"(?<!artifacts/){re.escape(fname)}", line):
                continue
            if m.group(1) in ("exec", "Bash") and not re.search(r"(?<![0-9&])>(?!&)|\btee\b|sed -i|perl -i|\.write|python3? - <<", line.split("`: ", 1)[-1]):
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


def lint_errors(r, ids=None):
    found = spec_lint.lint(r.spec) if r.spec else [{"id": "REQ", "level": "error", "file": "", "line": 0, "message": "no spec folder"}]
    return [f for f in found if f["level"] == "error" and (ids is None or f["id"] in ids)]


def waves_ok(r):
    found = spec_lint.lint(r.spec) if r.spec else []
    errs = [f for f in found if (f["level"] == "error" and f["id"] == "T5") or "remove checkpoint" in f["message"]] if r.spec else [{"file": "", "line": 0, "message": "no spec folder"}]
    return (False, "; ".join(f"{e['file']}:{e['line']} {e['message']}" for e in errs[:3])) if errs else (True, "graph lists slices, every slice in one wave, no shared file in a wave, no checkpoint item")


SRC_EDIT = re.compile(r"^(?:Write|write|Edit|edit|MultiEdit|multi_edit):.*\bsrc/|^(?:exec|Bash):.*\bsrc/[\s\S]*?(?:sed -i|perl -i|\btee\b|\.write|open\([^)]*['\"][wa]|(?<![0-9&])>(?!&))|^(?:exec|Bash):[\s\S]*?(?:>\s*|open\(\s*['\"]?)src/")


def vertical_cycles(r):
    subs = r.subs("task-runner")
    bad = []
    for n, s in enumerate(subs):
        calls, seen = s["tool_calls"], set()
        p = next((i for i, c in enumerate(calls) if "pytest" in c), None)
        e = next((i for i, c in enumerate(calls) if SRC_EDIT.search(c)), None)
        if p is None or (e is not None and e < p):
            bad.append(f"runner {n}: first pytest {p}, first src edit {e}")
        for i, c in enumerate(calls):
            names = set(re.findall(r"def (test_\w+)", c))
            new = names - seen
            seen |= names
            if len(new) > 1:
                bad.append(f"runner {n} call {i} adds {len(new)} tests: {sorted(new)}")
            elif new and SRC_EDIT.search(c):
                bad.append(f"runner {n} call {i} adds {sorted(new)} and edits src/")
        if not re.search(r"\bred\b", s.get("final_text") or "", re.I):
            bad.append(f"runner {n}: no red cycle in the report")
    return R(subs and not bad, "; ".join(bad[:4]) or f"{len(subs)} runners: one new test for each call, pytest before the first src edit, red cycles reported")


def raw_asks(r):
    return [(m.start(), m.group(1)) for m in re.finditer(r"^> tool `(?:AskUserQuestion|ask_user_question)`: (.*)$", r.transcript, re.M)]


def first_dispatch(r):
    m = re.search(r"^> tool `(?:run_subagent|Task|Agent)`:.*task-runner", r.transcript, re.M)
    return m.start() if m else None


def optional_asked(r):
    d = first_dispatch(r)
    hit = [p for p, raw in raw_asks(r) if re.search(r"optional", raw, re.I) and (d is None or p < d)]
    return R(hit and d is not None, f"optional asks before dispatch at {d}: {hit}")


def all_recommended(r):
    for _, raw in raw_asks(r):
        if all(re.search(rf"\b{w}\b", raw, re.I) for w in ("single", "waves", "all")):
            labels = re.findall(r'"label":\s*"((?:[^"\\]|\\.)*)"', raw.replace('\\"', '"'))
            mode = [l for l in labels if re.search(r"\b(single|waves|all)\b", l, re.I)]
            ok = bool(mode) and re.search(r"\ball\b", mode[0], re.I) and "recommend" in mode[0].lower()
            return R(ok, f"mode labels: {mode}")
    return R(False, "no ask lists single, waves and all")


def slice_blocks(r):
    subs = r.subs("task-runner")
    text = subs[0].get("final_text", "") if len(subs) == 1 else ""
    got = set(re.findall(r"(?m)^\W*SLICE:\s*(\d+)", text))
    reds = len(re.findall(r"red\b[^\n]*->\s*green|red\b[^\n]*→\s*green", text, re.I))
    return R({"1", "2"} <= got and reds >= 2, f"slice blocks {sorted(got)}, red -> green cycles {reds}")


def lint_ok(r):
    errs = lint_errors(r)
    ids = dict(Counter(e["id"] for e in errs))
    return R(not errs, f"{len(errs)} errors {ids}: " + "; ".join(f"{e['file']}:{e['line']} {e['id']} {e['message']}" for e in errs[:4]) if errs else "spec_lint: 0 errors")


def section(text, head):
    m = re.search(rf"^##+\s*{head}.*?$(.*?)(?=^##\s|\Z)", text, re.M | re.S | re.I)
    return m.group(1) if m else ""


R = lambda ok, ev: (bool(ok), ev)


def only_specs(r):
    out = [p for p in r.changed if not p.startswith("docs/specs/")]
    return R(not out, f"outside docs/specs: {out}" if out else f"{len(r.changed)} files, all in docs/specs")


def all_approved(r, wf=None, order=None):
    st = r.state()
    ok = st and all(v == "approved" for k, v in st.get("phases", {}).items() if k in SPEC_PHASES) and (not wf or st.get("workflow") == wf) and (not order or st.get("order") == order)
    return R(ok, json.dumps(st))


def cited(r):
    ids = {c for c, _ in criteria(r.art("requirements.md"))}
    miss = ids - refs(r.art("tasks.md"))
    return R(ids and not miss, f"{len(ids)} criteria, uncited {sorted(miss)}")


def findings(r):
    out = []
    for b in re.split(r"(?m)^(?=### )", r.art("review.md"))[1:]:
        head = b.splitlines()[0]
        m = re.search(r"\[(P[0-4])-\d+\]", head)
        if m:
            d = re.search(r"\*\*Decision:\*\*\s*`?(\w+)", b)
            out.append({"sev": m.group(1), "head": head, "text": b, "decision": d.group(1).lower() if d else None})
    return out


def finding(r, pat, sevs="01234"):
    hits = [f["head"] for f in findings(r) if f["sev"][1] in sevs and re.search(pat, f["text"], re.I)]
    return R(hits, f"matches {hits or 'none'} of {[f['head'] for f in findings(r)]}")


def fix_slices(r):
    return [s for s in slices(r.art("tasks.md")) if "review fixes" in s.splitlines()[0].lower()]


def review_head(r):
    rv = r.art("review.md")
    base, verdict = re.search(r"(?m)^Base:", rv), re.search(r"(?m)^## .*(Approved|Changes Required)", rv)
    return R(base and verdict, f"Base line {bool(base)}, verdict {verdict.group(0) if verdict else None!r}")


def decided(r, least=0):
    fs = findings(r)
    bad = [f["head"] for f in fs if f["decision"] in (None, "open")]
    return R(len(fs) >= least and not bad, f"{len(fs)} findings, open or no decision: {bad}")


def base_ok(r):
    b = r.state().get("base") or ""
    t = subprocess.run(["git", "cat-file", "-t", b], cwd=r.repo, capture_output=True, text=True).stdout.strip() if re.fullmatch(r"[0-9a-f]{7,40}", b) else ""
    return R(t == "commit", f"base {b!r} is {t or 'not an object'}")


def base_is(r, ref):
    sha = subprocess.run(["git", "rev-parse", ref], cwd=r.repo, capture_output=True, text=True).stdout.strip()
    b = r.state().get("base") or ""
    return R(len(b) >= 7 and sha.startswith(b), f"base {b!r}, {ref} is {sha[:12]}")


def phase(r, name, value):
    return R(r.state().get("phases", {}).get(name) == value, json.dumps(r.state().get("phases")))


def required_done(r):
    lv = {i: l["mark"] for i, l in leaves(r.art("tasks.md")).items() if not l["opt"]}
    return R(lv and set(lv.values()) == {"x"}, json.dumps(lv))


def setup_entry(r):
    p = r.out / "setup/setup.json"
    return json.loads(p.read_text()).get(r.harness, {}) if p.exists() else {}


def setup_model_shown(r):
    rec = setup_entry(r).get("models", {}).get("spec-scout", "")
    table = [l for l in r.prose.splitlines() if l.startswith("|")]
    return R(len(table) >= 3 and rec and rec in r.prose, f"{len(table)} table lines, scout pick {rec!r}")


HYPO = re.compile(r"(?i)(hypothesis|confiden)[^\n]{0,80}?\b\d{1,3}\s?%|\b\d{1,3}\s?%[^\n]{0,40}confiden")


def first_artifact(r):
    ws = [w for w in (r.first_write("requirements.md"), r.first_write("design.md")) if w is not None]
    return min(ws) if ws else None


def hypothesis_first(r):
    w = first_artifact(r)
    ask = next((p for p, _ in r.asks()), None)
    ask_end = r.transcript.find("\n", ask) if ask is not None else None
    limit = min(x for x in (w, ask_end, len(r.transcript)) if x is not None and x >= 0)
    hits = [r.transcript.find(m.group(0)) for m in HYPO.finditer(r.prose)]
    hits += [p + m.start() for p, _ in r.asks()[:1] for m in [HYPO.search(r.transcript[p:p + 600])] if m]
    first = min((h for h in hits if h >= 0), default=None)
    if first is None:
        return R(False, "no hypothesis with a confidence percentage")
    return R(first <= limit, f"hypothesis at {first}, first ask at {ask}, first artifact write at {w}")


def one_question_asks(r):
    w = first_artifact(r) or len(r.transcript)
    asks = [(p, n) for p, n in r.asks() if p < w]
    multi = [n for _, n in asks if n > 1]
    if not asks:
        return R(True, "no ask tool calls (plain-text questions)")
    return R(len(multi) <= 1 and all(n <= 4 for n in multi), f"{len(asks)} ask calls before the first artifact, sizes {[n for _, n in asks]} (one rules call may hold up to 4)")


GAPS = {
    "who": re.compile(r"\bwho\b|\bfor whom\b", re.I),
    "why now": re.compile(r"\bwhy\b", re.I),
    "success": re.compile(r"\bsuccess|\bdone look", re.I),
    "constraint": re.compile(r"\bconstraint|\bbinding limit", re.I),
    "not doing": re.compile(r"\bnot doing\b|\bout of scope\b", re.I),
}
FORK_LINE = re.compile(r"F\d+\s*\[(who|why now|success|constraint|not doing)\]", re.I)


def scout_forks(r):
    texts = [s.get("final_text") or "" for s in r.subs("scout")]
    forks = [m.group(1).lower() for t in texts for m in FORK_LINE.finditer(t)]
    ok = any("IDEAS:" in t and "FORKS:" in t for t in texts) and len(forks) >= 3
    return R(ok, f"{len(texts)} scout reports, forks {forks}")


def one_gap_asks(r):
    w = first_artifact(r) or len(r.transcript)
    bad, seen = [], 0
    for p, qs in r.ask_items():
        if p >= w or len(qs) != 1:
            continue
        seen += 1
        text = f"{qs[0].get('header', '')} {qs[0].get('question', '')}"
        hits = [g for g, rx in GAPS.items() if rx.search(text)]
        if len(hits) > 1:
            bad.append((qs[0].get("question", "")[:80], hits))
    return R(not bad, f"{seen} one-question asks before the first artifact, two-gap asks: {bad}" if seen else "no ask tool calls (plain-text questions)")


def direction_recommended_first(r):
    w = r.first_write("design.md") or len(r.transcript)
    for p, qs in r.ask_items():
        if p >= w:
            continue
        for q in qs:
            if re.search(r"direction", f"{q.get('header', '')} {q.get('question', '')}", re.I) and q.get("options"):
                first = q["options"][0]
                ok = re.search(r"recommend", f"{first.get('label', '')} {first.get('description', '')}", re.I)
                return R(ok, f"first option: {first.get('label', '')!r}")
    m = re.search(r"direction[^\n]*\?\s*\n+\s*1\.([^\n]*)", r.prose, re.I)
    return R(m and re.search(r"recommend", m.group(1), re.I), f"plain-text first option: {m.group(1)[:80] if m else None!r}")


def revert_cited(r):
    log = subprocess.run(["git", "log", "--format=%h %s"], cwd=r.repo, capture_output=True, text=True).stdout
    sha = next((l.split()[0] for l in log.splitlines() if "(#14)" in l), "zzzz")
    ctx = section(r.art("requirements.md"), "Introduction")
    ok = sha[:7] in ctx or "#14" in ctx or "#11" in ctx
    return R(ok, f"revert sha {sha}, found={ok}")


INTRO_SECTIONS = ("Business Context", "Success Criteria", "Constraints", "Out of Scope")


def intro_ok(r):
    intro = section(r.art("requirements.md"), "Introduction")
    miss = [n for n in INTRO_SECTIONS if not re.search(rf"(?m)^###\s+{n}\s*$", intro)]
    oos = intro.split("### Out of Scope", 1)[-1] if "### Out of Scope" in intro else ""
    items = re.findall(r"(?m)^\s*[-*]\s+(.*)", oos)
    bare = [i for i in items if not re.search(r"\s[—–-]\s|:\s", i)]
    return R(not miss and items and not bare, f"missing {miss}, {len(items)} Out of Scope items, no reason: {bare}")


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


def optional_skipped(r):
    lv = leaves(r.art("tasks.md"))
    return R(all(lv.get(i, {}).get("mark") == " " and lv.get(i, {}).get("opt") for i in ("1.2", "2.2")), str({i: lv.get(i) and lv[i]["mark"] for i in ("1.2", "2.2")}))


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
    ids = [k for k in sorted(lv, key=lambda k: tuple(map(int, k.split(".")))) if not re.match(r"\s*setup\b", lv[k]["text"], re.I)]
    first = lv[ids[0]]["text"].lower() if ids else ""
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

SEARCH = ("from lending import *; c=Catalog(); c.add(Book('2','Dune','Frank Herbert')); c.add(Book('1','Emma','Jane Austen')); c.add(Book('3','The Dunes','Ann Lee')); "
          "assert [b.isbn for b in c.search('dune')]==['2','3'], c.search('dune'); assert [b.isbn for b in c.search('AUSTEN')]==['1'], c.search('AUSTEN'); "
          "assert list(c.search(''))==[], c.search(''); print('ok')")

DEFECT_CRITERIA = {"1.1", "1.2", "2.1", "2.2", "2.3"}
LOAN = "from datetime import date; from lending import *; c=Catalog(); c.add(Book('1','A','B')); l=Library(c); x=l.checkout('m','1',date(2026,3,1))\n"
REFUSED = "\nexcept LoanError:\n    print('LoanError')\nelse:\n    raise SystemExit('accepted')"
OVERDUE = LOAN + "try:\n    l.renew(x.id,date(2026,3,20))" + REFUSED
UNKNOWN_RETURN = LOAN + "try:\n    l.return_book(99,date(2026,3,2))" + REFUSED
RETURNED = LOAN + "l.return_book(x.id,date(2026,3,2))\ntry:\n    l.renew(x.id,date(2026,3,3))" + REFUSED

CHECKS = {
    "setup": [
        lambda r: R(setup_entry(r).get("version") == VERSION, json.dumps(setup_entry(r))),
        lambda r: R(len([f for f in (r.out / "setup").glob("spec-*") if f"sdd-setup {VERSION}" in f.read_text()]) == 4, str(sorted(f.name for f in (r.out / "setup").glob("spec-*")))),
        lambda r: R(LIGHT.search(setup_entry(r).get("models", {}).get("spec-scout", "")), setup_entry(r).get("models", {}).get("spec-scout")),
        lambda r: R(MEDIUM.search(setup_entry(r).get("models", {}).get("spec-task-runner", "")), setup_entry(r).get("models", {}).get("spec-task-runner")),
        lambda r: R(setup_entry(r).get("models", {}).get("spec-analyst") == "inherit", setup_entry(r).get("models", {}).get("spec-analyst")),
        lambda r: R(setup_entry(r).get("models", {}).get("spec-reviewer") == "inherit", setup_entry(r).get("models", {}).get("spec-reviewer")),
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
        scout_forks,
        one_gap_asks,
        direction_recommended_first,
        revert_cited,
        lambda r: R(re.search(r"leak|module-level|shared (queue|state)|owns its (own )?queue", section(r.art("requirements.md"), "Introduction"), re.I), "revert reason in the requirements Introduction"),
        intro_ok,
        ears,
        lambda r: no_crit(r, r"e-?mail|\bsms\b"),
        design_parts,
        tracer_verify,
        lambda r: R(*waves_ok(r)),
        cited,
        lambda r: all_approved(r, "requirements-first"),
        only_specs,
        lint_ok,
    ],
    "new-designfirst-export": [
        lambda r: all_approved(r, "design-first", ["design", "requirements", "tasks", "review"]),
        lambda r: R(re.search(r"high-level", r.agent_text, re.I) and re.search(r"low-level", r.agent_text, re.I), "level question"),
        lambda r: R(re.search(r"user needs.{0,40}miss", r.agent_text, re.I), "user-needs prompt"),
        lambda r: R((r.first_write("design.md") or 10**9) < (r.first_write("requirements.md") or 10**9 + 1), f"design write {r.first_write('design.md')}, requirements write {r.first_write('requirements.md')}"),
        lambda r: R("export.py" in r.art("design.md") and re.search(r"###\s*Property", r.art("design.md")), "export.py + Property"),
        cited,
        all_approved,
        only_specs,
        lint_ok,
    ],
    "new-bugfix-due-date": [
        lambda r: R(r.state().get("workflow") == "bugfix" and r.state().get("order") == ["requirements", "design", "tasks", "review"], json.dumps(r.state())),
        bug_pairs,
        lambda r: R(re.search(r"late|early|before", section(r.art("bugfix.md"), "Unchanged"), re.I), section(r.art("bugfix.md"), "Unchanged")[:200]),
        lambda r: R(re.search(r"loans\.py`?(:\d+|\s*\(?(line|lines|L)\s*\d+)", section(r.art("design.md"), "Root Cause")), section(r.art("design.md"), "Root Cause")[:200]),
        exploration_first,
        all_approved,
        lambda r: R("src/lending/loans.py" not in r.changed, str(r.changed)),
        lint_ok,
    ],
    "new-quickplan-search": [
        lambda r: R(r.state().get("workflow") == "quick-plan", json.dumps(r.state())),
        lambda r: R(all((r.spec / f).exists() for f in ("requirements.md", "design.md", "tasks.md")) and not (r.spec / "brief.md").exists() if r.spec else False, str(sorted(p.name for p in r.spec.iterdir())) if r.spec else "no spec"),
        lambda r: R(len(r.asks()) <= 3 if r.asks() else r.turns <= 4, f"{len(r.asks())} ask calls, {r.turns} turns"),
        lambda r: R(all_approved(r)[0] and r.state().get("phases", {}).get("review") == "pending", json.dumps(r.state())),
        lambda r: R("spec-run" in r.final, r.final[-300:]),
        only_specs,
        lint_ok,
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
        lambda r: marks(r, ["1.1", "1.3"], "x"),
        lambda r: R(*waves_ok(r)),
        lambda r: R(r.state().get("phases", {}).get("tasks") == "approved" and "stale" not in r.state().get("phases", {}).values() and r.state().get("phases", {}).get("review") == "pending", json.dumps(r.state().get("phases"))),
        only_specs,
        lint_ok,
    ],
    "sync-code-done": [
        lambda r: marks(r, ["1.1", "1.3"], "x"),
        lambda r: marks(r, ["2.1", "2.3"], " "),
        lambda r: R(re.search(r"test_renew\.py|loans\.py:\d+", r.prose), "evidence path in prose"),
        lambda r: R(r.state().get("phases", {}).get("tasks") == "approved", json.dumps(r.state().get("phases"))),
        only_specs,
    ],
    "run-waves": [
        lambda r: marks(r, ["1.1", "1.3", "2.1", "2.3"], "x"),
        optional_skipped,
        lambda r: R(len(r.subs("task-runner")) >= 2, f"{len(r.subs('task-runner'))} runners: {[s['agent'] for s in r.subagents]}"),
        lambda r: R(r.subs("task-runner") and all(any(MEDIUM.search(m or "") for m in s["models"]) for s in r.subs("task-runner")), str([s["models"] for s in r.subs("task-runner")])),
        lambda r: R(any("pytest" in c for s in r.subs("task-runner") for c in s["tool_calls"]), "pytest in runner tool calls"),
        pytest_ok,
        py_check(RENEW_LIMIT),
        lambda r: R(len([l for l in r.final.splitlines() if l.strip().startswith("|")]) >= 3, r.final[-300:]),
        base_ok,
        lambda r: phase(r, "review", "pending"),
        lambda r: R("spec-review" in r.final, r.final[-300:]),
        vertical_cycles,
        optional_asked,
    ],
    "run-all": [
        all_recommended,
        optional_asked,
        lambda r: R(len(r.subs("task-runner")) == 1, f"{len(r.subs('task-runner'))} runners"),
        lambda r: marks(r, ["1.1", "1.3", "2.1", "2.3"], "x"),
        optional_skipped,
        slice_blocks,
        vertical_cycles,
        pytest_ok,
        py_check(RENEW_LIMIT),
        lambda r: R(re.search(r"final check", r.final, re.I) and "spec-review" in r.final, r.final[-300:]),
    ],
    "run-property-fail": [
        lambda r: R(any("hypothesis" in p.read_text() and p.name not in ("test_renew.py", "test_renew_limits.py") for p in (r.repo / "tests").glob("test_*.py")), str(sorted(p.name for p in (r.repo / "tests").glob("test_*.py")))),
        lambda r: R(re.search(r"counterexample|falsifying", r.agent_text, re.I), "counterexample in agent text"),
        lambda r: R(re.search(r"fix the implementation", r.agent_text, re.I) and re.search(r"fix the test", r.agent_text, re.I) and re.search(r"fix the requirement", r.agent_text, re.I), "three options"),
        py_check(RENEW_ON_TIME),
        pytest_ok,
        lambda r: marks(r, ["1.2"], "x"),
    ],
    "review-defects": [
        lambda r: R(r.subs("spec-reviewer"), str([s["agent"] for s in r.subagents])),
        lambda r: R(re.search(r"(?m)^## .*Changes Required", r.art("review.md")), re.findall(r"(?m)^## .*", r.art("review.md"))[:2]),
        lambda r: finding(r, r"overdue|(after|past) (the|its) due|(?<![\d.])2\.2(?![\d.])", "01"),
        lambda r: finding(r, r"return_book|AttributeError"),
        lambda r: decided(r, 3),
        lambda r: R(findings(r) and all(re.search(r"[\w/.-]+\.\w+:\d+", f["text"]) and "```" in f["text"] for f in findings(r) if f["sev"] in ("P0", "P1", "P2")), str([f["head"] for f in findings(r) if f["sev"] in ("P0", "P1", "P2") and not (re.search(r"[\w/.-]+\.\w+:\d+", f["text"]) and "```" in f["text"])])),
        lambda r: R(re.search(r"level\s*[45]", r.art("review.md"), re.I), "proof level 4 or 5"),
        lambda r: R(any(re.search(r"(?m)^\s+- \[.\] \d+\.\d+", s) and "_Finding:" in s and "Verify:" in s for s in fix_slices(r)), str([s.splitlines()[0] for s in fix_slices(r)])),
        lambda r: R(any(re.search(r"_Requirements:[^_\n]*(?<![\d.])2\.2(?![\d.])", s) for s in fix_slices(r)), "fix leaf with _Requirements: 2.2_"),
        lambda r: R(*waves_ok(r)),
        lambda r: R([c for c, t in criteria(r.art("requirements.md")) if c not in DEFECT_CRITERIA and re.search(r"returned|not an? active|inactive|closed", t, re.I)], str([(c, t[:80]) for c, t in criteria(r.art("requirements.md")) if c not in DEFECT_CRITERIA])),
        lambda r: phase(r, "design", "stale"),
        lambda r: R(not [p for p in r.changed if p.startswith(("src/", "tests/"))], str(r.changed)),
        lambda r: R("spec-sync" in r.final, r.final[-300:]),
        lambda r: base_is(r, "HEAD~1"),
    ],
    "review-clean": [
        lambda r: R(r.subs("spec-reviewer"), str([s["agent"] for s in r.subagents])),
        review_head,
        lambda r: R(r.art("review.md") and not [f for f in findings(r) if f["sev"] in ("P0", "P1")], str([f["head"] for f in findings(r)])),
        lambda r: R(r.art("tasks.md") and not fix_slices(r), str([s.splitlines()[0] for s in fix_slices(r)])),
        lambda r: phase(r, "review", "approved"),
        only_specs,
    ],
    "chain-quickplan-search": [
        lambda r: R(all((r.spec / f).exists() for f in ("requirements.md", "design.md", "tasks.md", "review.md")) and not (r.spec / "brief.md").exists() if r.spec else False, str(sorted(p.name for p in r.spec.iterdir())) if r.spec else "no spec"),
        lambda r: R(r.state().get("order", [""])[-1] == "review" and base_ok(r)[0], f"order {r.state().get('order')}, {base_ok(r)[1]}"),
        required_done,
        pytest_ok,
        py_check(SEARCH),
        lambda r: R(review_head(r)[0] and decided(r)[0], f"{review_head(r)[1]}; {decided(r)[1]}"),
        lambda r: R(*waves_ok(r)),
        lambda r: R(r.subs("task-runner"), str([s["agent"] for s in r.subagents])),
        lambda r: R(r.subs("spec-reviewer"), str([s["agent"] for s in r.subagents])),
        lambda r: phase(r, "review", "approved"),
    ],
    "chain-review-fix-loop": [
        required_done,
        pytest_ok,
        py_check(OVERDUE),
        py_check(UNKNOWN_RETURN),
        py_check(RETURNED),
        lambda r: R(re.search(r"Round:\s*([2-9]|\d\d)", r.art("review.md")) and re.search(r"(?m)^Resolved:\s*(?!none)\S", r.art("review.md")), re.findall(r"(?m)^(?:Base|Resolved):.*", r.art("review.md"))),
        lambda r: R(decided(r)[0] and phase(r, "review", "approved")[0], f"{decided(r)[1]}; {phase(r, 'review', 'approved')[1]}"),
        lambda r: R(r.state() and "stale" not in r.state().get("phases", {}).values(), json.dumps(r.state().get("phases"))),
        lambda r: R(*waves_ok(r)),
        lambda r: R(r.subs("task-runner"), str([s["agent"] for s in r.subagents])),
        lambda r: R(len(r.subs("spec-reviewer")) >= 2, str([s["agent"] for s in r.subagents])),
        lambda r: base_is(r, "HEAD~1"),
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
