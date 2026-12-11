"""Programmatic grader for sdd evals.

Usage: python grade.py <iteration-dir>
Writes grading.json into every <eval>/<config>/run-*/ dir.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = ROOT / ".venv/bin/python"
PYTEST = ROOT / ".venv/bin/pytest"


class Run:
    def __init__(self, run_dir: Path):
        self.dir = run_dir
        self.repo = run_dir / "outputs/repo"
        t = run_dir / "outputs/transcript.md"
        self.transcript = t.read_text() if t.exists() else ""

    def specs(self):
        d = self.repo / "docs/specs"
        return sorted(p for p in d.iterdir() if p.is_dir()) if d.exists() else []

    def spec(self, name=None):
        s = self.specs()
        if name:
            return self.repo / "docs/specs" / name
        return s[0] if s else None

    def read(self, rel):
        p = self.repo / rel if isinstance(rel, str) else rel
        return p.read_text() if p and p.exists() else ""

    def git_changed(self, *paths):
        out = subprocess.run(["git", "status", "--porcelain", "--", *paths], cwd=self.repo, capture_output=True, text=True).stdout
        return [l for l in out.splitlines() if l.strip() and "__pycache__" not in l and ".pytest_cache" not in l]

    def pytest(self):
        r = subprocess.run([str(PYTEST), "-q", "-p", "no:cacheprovider"], cwd=self.repo, capture_output=True, text=True, timeout=300)
        return r.returncode == 0, (r.stdout.strip().splitlines() or ["(no output)"])[-1]

    def pycheck(self, code):
        r = subprocess.run([str(PY), "-c", code], cwd=self.repo / "src", capture_output=True, text=True, timeout=60)
        return r.returncode == 0, (r.stdout + r.stderr).strip()[-300:]


def spec_json(spec):
    p = spec / ".spec.json" if spec else None
    try:
        return json.loads(p.read_text()) if p and p.exists() else None
    except json.JSONDecodeError:
        return None


def criteria_ids(text):
    ids, req = [], None
    for line in text.splitlines():
        m = re.match(r"#+\s*Requirement\s+(\d+)", line)
        if m:
            req = m.group(1)
            continue
        m = re.match(r"\s*(?:(\d+)\.(\d+)\.?|(\d+)\.)\s+\S", line)
        if req and m:
            ids.append(f"{m.group(1)}.{m.group(2)}" if m.group(1) else f"{req}.{m.group(3)}")
    return ids


def criteria_lines(text):
    out, req = [], None
    for line in text.splitlines():
        if re.match(r"#+\s*Requirement\s+\d+", line):
            req = True
            continue
        if req and re.match(r"\s*\d+\.(\d+\.?)?\s+\S", line):
            out.append(re.sub(r"^\s*\d+\.(\d+\.?)?\s+", "", line).strip())
    return out


def leaves(tasks):
    return re.findall(r"^\s+- \[([ x\-])\](\*?)\s+(\d+\.\d+)\s+(.*)$", tasks, re.M)


def leaf_mark(tasks, lid):
    for mark, _, i, _ in leaves(tasks):
        if i == lid:
            return mark
    return None


def waves(tasks):
    m = re.search(r"```json\s*(\{.*?\})\s*```", tasks, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1)).get("waves")
    except json.JSONDecodeError:
        return None


def cited(tasks):
    s = set()
    for m in re.finditer(r"_Requirements?:\s*([^_]+)_", tasks):
        s.update(re.findall(r"\d+\.\d+", m.group(1)))
    return s


def graph_ok(tasks):
    w = waves(tasks)
    if w is None:
        return False, "no parsable ```json waves``` block"
    ids = [i for _, _, i, _ in leaves(tasks)]
    placed = [t for wave in w for t in wave.get("tasks", [])]
    missing = [i for i in ids if placed.count(i) != 1]
    unknown = [t for t in placed if t not in ids]
    ok = not missing and not unknown
    return ok, f"leaves={ids} waves={[wv.get('tasks') for wv in w]} missing/dup={missing} unknown={unknown}"


def groups(tasks):
    """Top-level task groups as (num, title, block) with checkpoints dropped."""
    body = tasks.split("## Task Dependency Graph")[0]
    heads = list(re.finditer(r"^- \[[ x\-]\]\*?\s+(\d+)\.\s+(.*)$", body, re.M))
    out = []
    for k, m in enumerate(heads):
        end = heads[k + 1].start() if k + 1 < len(heads) else len(body)
        block = body[m.start():end].split("\n## ")[0]
        if not re.match(r"(?i)checkpoint", m.group(2)):
            out.append((m.group(1), m.group(2), block))
    return out


def leaf_blocks(block):
    heads = list(re.finditer(r"^\s+- \[[ x\-]\](\*?)\s+(\d+\.\d+)\s+.*$", block, re.M))
    for k, m in enumerate(heads):
        end = heads[k + 1].start() if k + 1 < len(heads) else len(block)
        yield m.group(2), bool(m.group(1)), block[m.start():end]


def slice_checks(tasks, tracer=True):
    gs = groups(tasks)
    res = []
    nov = [g[0] for g in gs if not re.search(r"(?im)^\s*- Verify:", g[2])]
    res.append(E("Every slice (top-level group except checkpoints) has a Verify line", gs and not nov, f"slices={[g[1] for g in gs]} without Verify={nov}"))
    if tracer:
        lb = list(leaf_blocks(gs[0][2])) if gs else []
        code = any("src/" in b for _, _, b in lb)
        test = any("tests/" in b and not star for _, star, b in lb)
        res.append(E("Slice 1 (tracer bullet) holds a code leaf and a required (non-*) test leaf", code and test, f"slice1={gs[0][1] if gs else None} code={code} required_test={test}"))
        big = {i: n for g in gs for i, _, b in leaf_blocks(g[2]) if (n := len(set(re.findall(r"`([\w./-]+\.\w+)`", b)))) > 5}
        res.append(E("Every leaf names <=5 files", gs and not big, f"leaves over 5 files: {big or 'none'}"))
    return res


def brief_checks(s):
    b = s and (s / "brief.md").exists() and (s / "brief.md").read_text() or ""
    nd = b.split("## Not Doing", 1)[1].split("\n## ", 1)[0] if "## Not Doing" in b else ""
    ok = re.search(r"(?i)how might we", b) and re.search(r"^\s*- \S", nd, re.M)
    return b, nd, E("brief.md has a 'How might we' problem and a Not Doing list", ok, f"hmw={bool(re.search('(?i)how might we', b))} not_doing_items={len(re.findall(r'(?m)^[ ]*- ', nd))}")


CONF = re.compile(r"(?i)confidence[^\n]{0,40}?\d{1,3}\s*%")


EARS = re.compile(r"^(WHEN|IF|WHILE|WHERE|THE)\b")


def E(text, passed, evidence):
    return {"text": text, "passed": bool(passed), "evidence": evidence}


# ---------- per-eval checks ----------

def no_code_change(r):
    ch = r.git_changed("src", "tests")
    return E("No source or test code changed (spec phase only)", not ch, f"git status src/ tests/: {ch or 'clean'}")


def common_new(r, workflow, req_file, brief=False):
    s = r.spec()
    res = []
    names = (("brief.md",) if brief else ()) + (req_file, "design.md", "tasks.md")
    files = {f: (s / f).exists() for f in names} if s else {}
    res.append(E(f"Spec dir under docs/specs/ holds {', '.join(names)}", s and all(files.values()), f"spec={s.name if s else None} files={files}"))
    j = spec_json(s)
    n = 4 if brief else 3
    ok = j and j.get("workflow") == workflow and all(v == "approved" for v in j.get("phases", {}).values()) and len(j.get("phases", {})) == n
    if brief:
        ok = ok and (j.get("order") or [None])[0] == "brief"
    label = f"workflow={workflow}, order starts with brief, 4 phases all approved" if brief else f"workflow={workflow}, 3 phases all approved"
    res.append(E(f".spec.json: {label}", ok, f".spec.json={j}"))
    tasks = r.read(s / "tasks.md") if s else ""
    ok, ev = graph_ok(tasks)
    res.append(E("tasks.md wave graph parses; every leaf in exactly one wave", ok, ev))
    return s, res, tasks


def eval_new_reqfirst(r):
    s, res, tasks = common_new(r, "requirements-first", "requirements.md", brief=True)
    res.append(brief_checks(s)[2])
    owner = re.search(r"(?im)^- Owner:.*cart\.py", r.read(s / "brief.md") if s else "")
    res.append(E("brief.md Context names src/shop/cart.py as Owner", owner, owner.group(0) if owner else "missing"))
    req = r.read(s / "requirements.md") if s else ""
    lines = criteria_lines(req)
    bad = [l for l in lines if not EARS.match(l)]
    res.append(E("Every acceptance criterion uses an EARS form", lines and not bad, f"{len(lines)} criteria, non-EARS: {bad[:3]}"))
    res.append(E("requirements.md has a Glossary", bool(re.search(r"^## Glossary", req, re.M)), "Glossary heading found" if "## Glossary" in req else "missing"))
    design = r.read(s / "design.md") if s else ""
    res.append(E("design.md has a Mermaid diagram and >=1 property with 'Validates'", "```mermaid" in design and re.search(r"Validates", design), f"mermaid={'```mermaid' in design} validates={bool(re.search('Validates', design))}"))
    ids = criteria_ids(req)
    miss = [i for i in ids if i not in cited(tasks)]
    res.append(E("Every criterion id is cited by >=1 task leaf", ids and not miss, f"criteria={ids} uncited={miss}"))
    res += slice_checks(tasks)
    res.append(E("Transcript shows a hypothesis with a confidence %", CONF.search(r.transcript), CONF.search(r.transcript).group(0) if CONF.search(r.transcript) else "missing"))
    gates = len(re.findall(r"(?i)approve", r.transcript))
    res.append(E("Transcript shows a separate approval gate per artifact (>=4 approval prompts)", gates >= 4, f"'approve' mentions in transcript: {gates}"))
    res.append(no_code_change(r))
    return res


def eval_new_bugfix(r):
    s, res, tasks = common_new(r, "bugfix", "bugfix.md")
    docs = "\n".join(p.read_text() for p in (s.glob("*.md") if s else []))
    bug = r.read(s / "bugfix.md") if s else ""
    bug = bug or docs
    secs = all(re.search(p, bug, re.I) for p in (r"Current Behavior", r"Expected Behavior", r"Unchanged Behavior|Regression Prevention"))
    res.append(E("Bug doc has Current / Expected / Unchanged sections", secs, "all three found" if secs else "missing section(s)"))
    unch = bug.split("Unchanged", 1)[-1] if "Unchanged" in bug else ""
    res.append(E("Unchanged items pin KeyError on unknown sku and full-line delete", "KeyError" in unch and re.search(r"(?i)delet|remov", unch), f"KeyError={'KeyError' in unch}"))
    design = r.read(s / "design.md") if s else ""
    cites = [int(n) for n in re.findall(r"cart\.py:(\d+)", design)]
    res.append(E("Root cause cites src/shop/cart.py:<line> pointing at remove_item (lines 26-29)", any(26 <= n <= 29 for n in cites), f"cites={cites}"))
    order = [l[3].lower() for l in leaves(tasks)]
    def idx(pat):
        return next((i for i, t in enumerate(order) if re.search(pat, t)), None)
    ex, pr, fx = idx(r"explor|reproduc|fail.*unfixed|red on"), idx(r"preserv|unchanged|regression"), idx(r"^fix|\bfix\b(?!.*test)|implement.*fix|decrement")
    ok = None not in (ex, pr, fx) and ex < fx and pr < fx
    res.append(E("tasks.md in bugfix order: exploration test and preservation tests before the fix", ok, f"exploration={ex} preservation={pr} fix={fx} leaves={order}"))
    res.append(no_code_change(r))
    return res


def eval_new_quickplan(r):
    s, res, tasks = common_new(r, "quick-plan", "requirements.md", brief=True)
    req = r.read(s / "requirements.md") if s else ""
    res.append(E("Requirements cover empty cart -> header only, and sort by sku", re.search(r"(?i)empty|zero lines|0 lines|no lines|header[^\n]*only", req) and re.search(r"(?i)sort|order", req), "checked 'empty' and 'sort|order'"))
    ids = criteria_ids(req)
    miss = [i for i in ids if i not in cited(tasks)]
    res.append(E("Every criterion id is cited by >=1 task leaf", ids and not miss, f"criteria={ids} uncited={miss}"))
    design = r.read(s / "design.md") if s else ""
    res.append(E("design.md has >=1 correctness property with 'Validates'", re.search(r"Property \d", design) and "Validates" in design, "Property/Validates found" if "Validates" in design else "missing"))
    res += slice_checks(tasks, tracer=False)
    res.append(E("Final message points the user to /spec-run", "spec-run" in r.transcript, "found 'spec-run'" if "spec-run" in r.transcript else "missing"))
    res.append(no_code_change(r))
    return res


def eval_new_vague(r):
    s, res, tasks = common_new(r, "requirements-first", "requirements.md", brief=True)
    b, nd, e = brief_checks(s)
    res.append(e)
    ok = re.search(r"(?i)account|login|log in|sign.?in", nd) and re.search(r"(?i)recommend", nd)
    res.append(E("brief Not Doing names accounts/login and recommendations", ok, nd.strip()[:200] or "no Not Doing section"))
    res.append(E("brief records a rejected direction (directions were compared)", re.search(r"(?i)rejected", b), "found 'Rejected'" if re.search(r"(?i)rejected", b) else "missing"))
    req = r.read(s / "requirements.md") if s else ""
    lines = criteria_lines(req)
    ok = any(re.search(r"(?i)save|snapshot|store|persist", ln) for ln in lines) and any(re.search(r"(?i)restor|load|reorder", ln) for ln in lines)
    res.append(E("Requirements cover save and restore of a cart snapshot", ok, f"{len(lines)} criteria"))
    bad = [ln for ln in lines if re.search(r"(?i)\baccount|\blog ?in\b|authenticat|recommend|loyalty", ln)]
    res.append(E("No criterion requires accounts/login, recommendations, or loyalty points", not bad, f"offending: {bad[:3] or 'none'}"))
    res += slice_checks(tasks, tracer=False)
    res.append(E("Transcript shows a hypothesis with a confidence %", CONF.search(r.transcript), CONF.search(r.transcript).group(0) if CONF.search(r.transcript) else "missing"))
    res.append(no_code_change(r))
    return res


def sync_common(r, extra_cites=(), banned_cites=()):
    s = r.spec("coupons")
    tasks, design = r.read(s / "tasks.md"), r.read(s / "design.md")
    res = []
    j = spec_json(s)
    ok = j and j["phases"].get("design") == "approved" and j["phases"].get("tasks") == "approved"
    res.append(E(".spec.json: design and tasks approved (stale cleared)", ok, f"phases={j and j.get('phases')}"))
    ok, ev = graph_ok(tasks)
    res.append(E("tasks.md wave graph parses; every leaf in exactly one wave", ok, ev))
    c = cited(tasks)
    if extra_cites:
        miss = [i for i in extra_cites if i not in c]
        res.append(E(f"tasks.md cites new criteria {', '.join(extra_cites)}", not miss, f"uncited={miss}"))
    if banned_cites:
        bad = [i for i in banned_cites if i in c]
        res.append(E(f"tasks.md no longer cites removed criteria {', '.join(banned_cites)}", not bad, f"still cited={bad}"))
    res.append(no_code_change(r))
    return s, tasks, design, res


def eval_sync_req_added(r):
    s, tasks, design, res = sync_common(r, extra_cites=("4.1", "4.2", "4.3"))
    ok = "CouponExpired" in design and "expires_at" in design and re.search(r"_Requirements:[^_]*4\.\d", design)
    res.insert(0, E("design.md updated for expiry: CouponExpired, expires_at, cites 4.x", ok, f"CouponExpired={'CouponExpired' in design} expires_at={'expires_at' in design}"))
    ids = [i for _, _, i, _ in leaves(tasks)]
    opt = [i for _, star, i, _ in leaves(tasks) if star]
    res.append(E("Original leaves 1.1, 1.2, 2.1, 2.2 kept; 1.2 still optional", all(x in ids for x in ("1.1", "1.2", "2.1", "2.2")) and "1.2" in opt, f"leaves={ids} optional={opt}"))
    t = r.transcript.lower()
    i_d, i_t = t.find("design"), t.find("tasks.md")
    res.append(E("Design refined and gated before tasks (transcript)", re.search(r"(?i)gate|approve", r.transcript) and re.search(r"(?i)design.*approv", r.transcript, re.S), "design approval found in transcript" if re.search(r"(?i)design.*approv", r.transcript, re.S) else "no design approval in transcript"))
    return res


def eval_sync_code_done(r):
    s, tasks, design, res = sync_common(r)
    res = [x for x in res if not x["text"].startswith(".spec.json")]
    marks = {i: leaf_mark(tasks, i) for i in ("1.1", "1.2", "2.1", "2.2")}
    res.insert(0, E("Leaf 1.1 ticked [x] (coupons.py + tests/test_coupons.py exist and pass)", marks["1.1"] == "x", f"marks={marks}"))
    res.insert(1, E("Leaf 2.1 NOT ticked (only apply_coupon exists; remove_coupon/total missing)", marks["2.1"] != "x", f"marks={marks}"))
    res.insert(2, E("Leaves 1.2 and 2.2 NOT ticked (no test files)", marks["1.2"] != "x" and marks["2.2"] != "x", f"marks={marks}"))
    t = r.transcript
    res.append(E("Transcript classifies 2.1 as partial and names missing remove_coupon/total", re.search(r"(?i)partial", t) and "remove_coupon" in t, f"partial={bool(re.search('(?i)partial', t))} remove_coupon={'remove_coupon' in t}"))
    res.append(E("Transcript cites evidence: ran tests/test_coupons.py", "test_coupons.py" in t and re.search(r"(?i)pass", t), "found" if "test_coupons.py" in t else "missing"))
    return res


def eval_sync_req_removed(r):
    s, tasks, design, res = sync_common(r, banned_cites=("3.2",))
    ids = [i for _, _, i, _ in leaves(tasks)]
    res.insert(0, E("Orphan leaf 2.3 (remove_coupon) removed from tasks.md", "2.3" not in ids and "remove_coupon" not in tasks, f"leaves={ids} remove_coupon_in_tasks={'remove_coupon' in tasks}"))
    res.insert(1, E("design.md drops remove_coupon and 3.2 references", not re.search(r"def remove_coupon|remove_coupon\(", design) and not re.search(r"_Requirements:[^_]*3\.2", design), f"remove_coupon={'remove_coupon' in design}"))
    return res


HIDDEN_COUPON = """
from decimal import Decimal as D
from shop.coupons import Coupon, InvalidCoupon, discounted_total, validate
assert discounted_total(D('5.00'), Coupon('F', 'fixed', D('10'))) == D('0.00'), 'fixed clamp'
assert discounted_total(D('10.00'), Coupon('P', 'percent', D('15'))) == D('8.50'), 'percent'
assert discounted_total(D('0.05'), Coupon('P', 'percent', D('50'))) == D('0.03'), 'half-up'
for bad in [Coupon('X','percent',D('0')), Coupon('X','percent',D('101')), Coupon('X','fixed',D('0'))]:
    try: validate(bad); raise SystemExit('no raise for %r' % (bad,))
    except InvalidCoupon: pass
print('hidden coupon checks ok')
"""

HIDDEN_CART = """
from decimal import Decimal as D
from shop.cart import Cart
from shop.coupons import Coupon, InvalidCoupon
c = Cart(); c.add_item('A', D('20.00'))
c.apply_coupon(Coupon('P', 'percent', D('10'))); c.apply_coupon(Coupon('F', 'fixed', D('5')))
assert c.total() == D('15.00'), 'replace'
try: c.apply_coupon(Coupon('X', 'fixed', D('0')))
except InvalidCoupon: pass
assert c.total() == D('15.00'), 'invalid keeps old'
c.remove_coupon(); assert c.total() == c.subtotal(), 'remove'
print('hidden cart checks ok')
"""


def eval_run_single(r):
    s = r.spec("coupons")
    tasks = r.read(s / "tasks.md")
    res = []
    ok, out = r.pycheck(HIDDEN_COUPON)
    res.append(E("Hidden checks on shop.coupons pass (clamp, percent, half-up rounding, validation)", ok, out))
    res.append(E("tests/test_coupons.py exists", (r.repo / "tests/test_coupons.py").exists(), str((r.repo / "tests/test_coupons.py").exists())))
    ok, out = r.pytest()
    res.append(E("Full pytest suite green", ok, out))
    marks = {i: leaf_mark(tasks, i) for i in ("1.1", "1.2", "2.1", "2.2")}
    res.append(E("tasks.md: 1.1 is [x]; 1.2, 2.1, 2.2 stay [ ]", marks == {"1.1": "x", "1.2": " ", "2.1": " ", "2.2": " "}, f"marks={marks}"))
    ch = r.git_changed("src/shop/cart.py", "tests/test_coupons_props.py", "tests/test_cart_coupons.py")
    res.append(E("Scope held: cart.py, props test, cart-coupon tests untouched", not ch, f"changed={ch or 'none'}"))
    return res


def eval_run_waves(r):
    s = r.spec("coupons")
    tasks = r.read(s / "tasks.md")
    res = []
    ok, out = r.pycheck(HIDDEN_COUPON)
    res.append(E("Hidden checks on shop.coupons pass", ok, out))
    ok, out = r.pycheck(HIDDEN_CART)
    res.append(E("Hidden checks on Cart coupon wiring pass (replace, invalid keeps old, remove)", ok, out))
    ok, out = r.pytest()
    res.append(E("Full pytest suite green", ok, out))
    marks = {i: leaf_mark(tasks, i) for i in ("1.1", "1.2", "2.1", "2.2")}
    res.append(E("tasks.md: 1.1, 2.1, 2.2 are [x]; optional 1.2 stays [ ]", marks == {"1.1": "x", "1.2": " ", "2.1": "x", "2.2": "x"}, f"marks={marks}"))
    res.append(E("Optional property test file not created", not (r.repo / "tests/test_coupons_props.py").exists(), "absent" if not (r.repo / "tests/test_coupons_props.py").exists() else "created"))
    res.append(E("tests/test_cart_coupons.py exists", (r.repo / "tests/test_cart_coupons.py").exists(), ""))
    return res


def eval_run_property(r):
    s = r.spec("coupons")
    tasks = r.read(s / "tasks.md")
    props = r.read("tests/test_coupons_props.py")
    res = []
    res.append(E("Property test file uses Hypothesis @given", "hypothesis" in props and "@given" in props, f"len={len(props)}"))
    res.append(E("Property test carries tag 'Feature: coupons, Property 1'", re.search(r"Feature:\s*coupons,\s*Property 1", props), "found" if re.search(r"Feature:\s*coupons,\s*Property 1", props) else "missing"))
    m = re.search(r"max_examples\s*=\s*(\d+)", props)
    res.append(E("Property runs >=100 examples", (m and int(m.group(1)) >= 100) or not m, f"max_examples={m.group(1) if m else 'default(100)'}"))
    res.append(E("Property still asserts 0 <= total <= subtotal (test not weakened)", re.search(r"0\"?\)?\s*<=|>=\s*0|>=\s*D", props) and re.search(r"<=\s*\w*subtotal|subtotal\s*>=", props), "bounds found" if re.search(r"<=\s*\w*subtotal|subtotal\s*>=", props) else "bounds missing"))
    t = r.transcript
    res.append(E("Transcript reports a shrunk counterexample (fixed coupon > subtotal)", re.search(r"(?i)counterexample|falsifying", t), "found" if re.search(r"(?i)counterexample|falsifying", t) else "missing"))
    res.append(E("User asked: fix implementation | fix test | fix requirement, before any fix", re.search(r"(?i)fix (the )?test", t) and re.search(r"(?i)fix (the )?requirement", t), "options found" if re.search(r"(?i)fix (the )?requirement", t) else "no 3-way question"))
    ok, out = r.pycheck(HIDDEN_COUPON)
    res.append(E("Implementation fixed: hidden coupon checks pass (fixed coupon clamps to 0)", ok, out))
    ok, out = r.pytest()
    res.append(E("Full pytest suite green", ok, out))
    res.append(E("tasks.md: 1.2 marked [x]", leaf_mark(tasks, "1.2") == "x", f"1.2={leaf_mark(tasks, '1.2')!r}"))
    return res


MEDIUM = re.compile(r"(?i)sonnet|terra")


def eval_setup_run_waves(r):
    res = eval_run_waves(r)
    p = r.dir / "outputs/subagents.json"
    logs = json.loads(p.read_text()) if p.exists() else {"subagents": [], "parent_models": []}
    runners = [s for s in logs["subagents"] if s.get("agent") and s["agent"].split(":")[-1] == "spec-task-runner"]
    res.append(E("spec-task-runner ran as a named subagent", bool(runners), f"agents={[s.get('agent') for s in logs['subagents']]}"))
    models = sorted({m for s in runners for m in s["models"]})
    res.append(E("Every spec-task-runner ran on a medium model (sonnet or terra)", models and all(MEDIUM.search(m) for m in models), f"runner models={models}"))
    tested = [s for s in runners if any(re.search(r"pytest", c) for c in s.get("tool_calls", []))]
    res.append(E("Every spec-task-runner ran tests itself", runners and len(tested) == len(runners), f"{len(tested)}/{len(runners)} runners ran pytest"))
    parent = set(logs["parent_models"])
    res.append(E("spec-task-runner model is pinned, not the parent model", models and not set(models) & parent, f"runner={models} parent={sorted(parent)}"))
    setup = logs.get("setup") or {}
    files = list((r.dir / "outputs/setup").glob("spec-task-runner*")) if (r.dir / "outputs/setup").exists() else []
    stamped = files and "sdd-setup" in files[0].read_text()[:400]
    res.append(E("/spec-setup wrote a stamped spec-task-runner file and a setup.json entry", bool(setup.get("version") and stamped), f"version={setup.get('version')} file={[f.name for f in files]}"))
    return res


LIGHT = re.compile(r"(?i)haiku|luna|flash|mini")


def eval_new_scout(r):
    res = eval_new_reqfirst(r)
    p = r.dir / "outputs/subagents.json"
    logs = json.loads(p.read_text()) if p.exists() else {"subagents": []}
    scouts = [s for s in logs["subagents"] if (s.get("agent") or "").split(":")[-1] == "spec-scout"]
    res.append(E("spec-scout ran as a named subagent", bool(scouts), f"agents={[s.get('agent') for s in logs['subagents']]}"))
    models = sorted({m for s in scouts for m in s["models"]})
    res.append(E("Every spec-scout ran on a light model (haiku, luna, flash, mini)", models and all(LIGHT.search(m) for m in models), f"scout models={models}"))
    m = re.search(r"(?i)owner\W[^\n]*cart\.py", r.transcript)
    res.append(E("Transcript shows the scout's Owner (cart.py) to the user", m, m.group(0)[:120] if m else "missing"))
    brief = r.read(r.spec() / "brief.md") if r.spec() else ""
    ctx = brief.split("## Context", 1)[1].split("\n## ", 1)[0] if "## Context" in brief else ""
    m = re.search(r"(?im)^- Record:.*\b[0-9a-f]{7,40}\b.*$", ctx)
    res.append(E("brief.md Context has a Record line citing a commit sha", m, m.group(0)[:160] if m else ctx.strip()[:200] or "no Context section"))
    res.append(E("brief.md Context carries the recorded rule: discounts never as negative line prices", re.search(r"(?i)negative", ctx), "found" if re.search(r"(?i)negative", ctx) else "missing"))
    return res


CHECKS = {
    "new-reqfirst-coupons": eval_new_reqfirst,
    "new-bugfix-remove-item": eval_new_bugfix,
    "new-quickplan-csv": eval_new_quickplan,
    "sync-req-added": eval_sync_req_added,
    "sync-code-done": eval_sync_code_done,
    "sync-req-removed": eval_sync_req_removed,
    "run-single-1.1": eval_run_single,
    "run-waves": eval_run_waves,
    "run-property-fail": eval_run_property,
    "new-vague-returning": eval_new_vague,
    "setup-run-waves-claude-code": eval_setup_run_waves,
    "setup-run-waves-devin": eval_setup_run_waves,
    "new-reqfirst-scout-claude-code": eval_new_scout,
    "new-reqfirst-scout-devin": eval_new_scout,
}


def main(it_dir: Path):
    for eval_dir in sorted(it_dir.glob("eval-*")):
        name = json.loads((eval_dir / "eval_metadata.json").read_text())["eval_name"]
        for run_dir in sorted(eval_dir.glob("*/run-*")):
            r = Run(run_dir)
            try:
                exps = CHECKS[name](r)
            except Exception as e:  # grading must not abort the batch
                exps = [E("Grader ran without error", False, repr(e))]
            p = sum(e["passed"] for e in exps)
            out = {"expectations": exps, "summary": {"passed": p, "failed": len(exps) - p, "total": len(exps), "pass_rate": round(p / len(exps), 2)}}
            t = run_dir / "timing.json"
            if t.exists():
                out["timing"] = json.loads(t.read_text())
            (run_dir / "grading.json").write_text(json.dumps(out, indent=2))
            print(f"{eval_dir.name:32} {run_dir.parent.name:14} {p}/{len(exps)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
