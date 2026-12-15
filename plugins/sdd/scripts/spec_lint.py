#!/usr/bin/env python3
"""Check the structure of an sdd spec folder. Stdlib only.

Usage: spec_lint.py <spec-dir> [--phase requirements|design|tasks] [--json]

The `requirements` phase reads `bugfix.md` when the spec is a bugfix spec.
Without --phase, the script checks each phase whose file exists.

Output: one finding per line, `<file>:<line> <id> <message>`. A warning has `warning:` before the message. An info finding has `info:`.
Levels: an error fails the lint. A warning needs a fix or a reason at the gate. An info finding names an optional part and its condition. It needs no action.
Exit code: 1 if one or more error findings exist, 2 for a usage error, else 0.

The ids are the gap ids of the sdd templates:
  EARS, B2 (criterion forms)    B-PAIR (bugfix items)       REQ (requirement structure)
  D0 (design sections)          D1 (test tables)            D2 (properties)
  D3 (integration tests)        B4 (bugfix design)          TRACE (unknown or missing criterion ids)
  T1 (test before code)         T2 (property before code)   T3 (Test: lines)
  T4 (property leaf fields)     T5 (graph and slice waves)        T6 (leaf outcome)
  B1 (bugfix task order)        LEAF (files, size, Verify)  COVER (criteria and properties in tasks)
  D4 (migration and compatibility)  OPT (optional parts that the artifact omits, info only)
  INTRO (Introduction sub-sections of a feature requirements.md)
"""

import argparse
import json
import re
import sys
from pathlib import Path

PHASES = ("requirements", "design", "tasks")
INTRO_SECTIONS = ("Business Context", "Success Criteria", "Constraints", "Out of Scope")
REASON = re.compile(r"\s[—–-]\s|:\s")
FILE_EXT = r"(?:py|pyi|js|mjs|cjs|jsx|ts|tsx|vue|svelte|go|rs|java|kt|rb|php|cs|swift|c|h|cpp|sql|sh|md|json|toml|txt|cfg|ini|ya?ml|css|scss|html|lock)"
FILE_RE = re.compile(rf"`([\w@./-]*?[\w-]+\.{FILE_EXT})`")
ID_RE = re.compile(r"(?<![\d.])\d+\.\d+(?![\d.])")
VERB = r"(?:(?:Add|Write|Create)\s+(?:an?\s+|the\s+)?)?"
TEST_TITLE = re.compile(
    rf"^{VERB}(?:unit\s+|example\s+|property\s+|integration\s+|exploration\s+|preservation\s+|fix[- ]check\s+|regression\s+)*tests?\b|^{VERB}(?:Unit|Edge|Example|Property|Integration|Exploration|Preservation|Fix[- ]check|Regression)\b[^:]*?\btests?\b",
    re.IGNORECASE,
)
SHAPE_LINE = re.compile(
    r"^\s*(?:(?:export|public|async|pub)\s+)*(?:def|class|interface|type|enum|struct|function|fn|func)\s|^\s*@dataclass|^\s*[A-Za-z_]\w*\??\s*:\s*[\w\[\]|. \"'=-]+$|\b(?:CREATE|ALTER|DROP)\s+(?:TABLE|INDEX|COLUMN)|^\s*[A-Z][A-Z0-9_]+\s*="
)
CASE_SECTION = re.compile(
    r"^(Unit tests?|Edge cases?|Example(-based)? tests?|Integration tests?)\b", re.IGNORECASE
)
TEST_FILE = re.compile(
    r"(^|/)(tests?|__tests__|spec)/|(^|/)test_[^/]+$|[._-](test|spec)\.\w+$|_test\.\w+$"
)
ARROW = re.compile(r"→|->")
CASE_LINE = re.compile(r"^\s*-?\s*Test:\s*\S.*(?:→|->)\s*\S")


class Lint:
    def __init__(self, spec):
        self.spec = Path(spec)
        self.findings = []
        try:
            self.state = json.loads((self.spec / ".spec.json").read_text())
        except (OSError, json.JSONDecodeError):
            self.state = {}
        self.bugfix = self.state.get("workflow") == "bugfix" or (
            (self.spec / "bugfix.md").exists()
            and not (self.spec / "requirements.md").exists()
        )
        self.req_file = "bugfix.md" if self.bugfix else "requirements.md"

    def add(self, file, line, gid, msg, level="error"):
        self.findings.append(
            {"file": file, "line": line, "id": gid, "level": level, "message": msg}
        )

    def read(self, name):
        p = self.spec / name
        return p.read_text().splitlines() if p.exists() else None

    # ---------- shared parsing ----------

    @staticmethod
    def unfenced(lines):
        fence = False
        for i, line in enumerate(lines, 1):
            if line.lstrip().startswith(("```", "~~~")):
                fence = not fence
                continue
            if not fence:
                yield i, line

    def criteria(self):
        """Return {id: (line, text)}, plus the ids that a design and tasks must cover."""
        lines = self.read(self.req_file)
        if lines is None:
            return None, None
        out = {}
        if self.bugfix:
            for i, line in self.unfenced(lines):
                m = re.match(r"^\s*(?:[-*]\s*)?\**([123])\.(\d+)\**\.?\s+(\S.*)", line)
                if m:
                    out[f"{m.group(1)}.{m.group(2)}"] = (i, m.group(3).strip())
            cover = {c for c in out if c[0] in "23"}
            return out, cover
        req = None
        for i, line in self.unfenced(lines):
            m = re.match(r"^#{2,4}\s*Requirement\s+(\d+)", line)
            if m:
                req = m.group(1)
                continue
            if re.match(r"^##\s", line):
                req = None
                continue
            m = re.match(r"^\s*(?:(\d+)\.(\d+)\.?|(\d+)\.)\s+(\S.*)", line)
            if req and m:
                cid = (
                    f"{m.group(1)}.{m.group(2)}"
                    if m.group(1)
                    else f"{req}.{m.group(3)}"
                )
                out[cid] = (i, m.group(4).strip())
        return out, set(out)

    @staticmethod
    def sections(lines, level=2):
        """Return [(title, start_line, [(line_no, text)])] for headings of this level."""
        out, cur = [], None
        head = re.compile(rf"^{'#' * level}\s+(.*)")
        fence = False
        for i, line in enumerate(lines, 1):
            if line.lstrip().startswith(("```", "~~~")):
                fence = not fence
            m = None if fence else head.match(line)
            if m:
                cur = (m.group(1).strip(), i, [])
                out.append(cur)
            elif cur and (fence or not re.match(rf"^#{{1,{level - 1}}}\s", line)):
                cur[2].append((i, line))
            elif not fence and re.match(rf"^#{{1,{level - 1}}}\s", line):
                cur = None
        return out

    @staticmethod
    def subsections(body):
        """Split the (line_no, text) body of a section at '### ' headings."""
        out, cur, fence = [], None, False
        for i, line in body:
            if line.lstrip().startswith(("```", "~~~")):
                fence = not fence
            m = None if fence else re.match(r"^###\s+(.*)", line)
            if m:
                cur = (m.group(1).strip(), i, [])
                out.append(cur)
            elif cur:
                cur[2].append((i, line))
        return out

    @staticmethod
    def find(secs, pat):
        return next((s for s in secs if re.search(pat, s[0], re.IGNORECASE)), None)

    def unknown_ids(self, file, line, text, known):
        for cid in ID_RE.findall(text):
            if cid not in known:
                self.add(
                    file,
                    line,
                    "TRACE",
                    f"cites criterion {cid}, which does not exist in {self.req_file}",
                )

    # ---------- requirements ----------

    def lint_requirements(self):
        f = self.req_file
        lines = self.read(f)
        if lines is None:
            self.add(f, 1, "REQ", f"{f} does not exist")
            return
        crit, _ = self.criteria()
        if self.bugfix:
            secs = self.sections(lines, 3)
            forms = {
                "1": (
                    "Current",
                    re.compile(r"^\**WHEN\b.+\bTHEN\b"),
                    "WHEN <condition> THEN the system <incorrect behavior>",
                ),
                "2": (
                    "Expected",
                    re.compile(r"^\**WHEN\b.+\bTHEN\b.+\bSHALL\b"),
                    "WHEN <condition> THEN the system SHALL <correct behavior>",
                ),
                "3": (
                    "Unchanged",
                    re.compile(r"^\**WHEN\b.+\bTHEN\b.+\bSHALL CONTINUE TO\b"),
                    "WHEN <condition> THEN the system SHALL CONTINUE TO <existing behavior>",
                ),
            }
            for key, (name, _, _) in forms.items():
                if not self.find(secs, name):
                    self.add(f, 1, "B-PAIR", f"no '### {name} Behavior' section")
                elif not [c for c in crit if c.startswith(key + ".")]:
                    self.add(
                        f,
                        self.find(secs, name)[1],
                        "B-PAIR",
                        f"the {name} section has no item {key}.n",
                    )
            for cid, (line, text) in crit.items():
                name, pat, form = forms[cid[0]]
                if not pat.search(text):
                    self.add(
                        f,
                        line,
                        "B2",
                        f"{name} item {cid} does not match the form '{form}'",
                    )
            for cid in crit:
                if cid.startswith("1.") and "2." + cid[2:] not in crit:
                    self.add(
                        f,
                        crit[cid][0],
                        "B-PAIR",
                        f"Current item {cid} has no Expected item 2.{cid[2:]}",
                    )
            return
        self.intro(lines, f)
        if not any(re.match(r"^##\s+Glossary", l) for l in lines):
            self.add(f, 1, "REQ", "no '## Glossary' section")
        reqs = [
            (i, m.group(1))
            for i, l in self.unfenced(lines)
            if (m := re.match(r"^#{2,4}\s*Requirement\s+(\d+)", l))
        ]
        if not reqs:
            self.add(f, 1, "REQ", "no '### Requirement N' heading")
        for i, n in reqs:
            if not any(c.split(".")[0] == n for c in crit):
                self.add(f, i, "REQ", f"Requirement {n} has no numbered criterion")
        for cid, (line, text) in crit.items():
            t = text.lstrip("*_ ")
            if not re.match(r"^(WHEN|WHILE|IF|WHERE|THE)\b", t) or not re.search(
                r"\bSHALL\b", t
            ):
                self.add(
                    f,
                    line,
                    "EARS",
                    f"criterion {cid} does not match an EARS pattern (WHEN|WHILE|IF|WHERE|THE … SHALL)",
                )
            elif t.startswith("IF") and not re.search(r"\bTHEN\b", t):
                self.add(f, line, "EARS", f"criterion {cid} uses IF without THEN")

    def intro(self, lines, f):
        """Warn when the Introduction lacks a discovery sub-section. An sdd 2.x spec with brief.md is exempt."""
        if (self.spec / "brief.md").exists():
            return
        body = list(self.unfenced(lines))
        start = next((n for n, (_, l) in enumerate(body) if re.match(r"^##\s+Introduction\b", l)), None)
        if start is None:
            self.add(f, 1, "INTRO", "no '## Introduction' section", "warning")
            return
        subs, cur = {}, None
        for i, l in body[start + 1 :]:
            if re.match(r"^##\s", l):
                break
            if m := re.match(r"^###\s+(.+?)\s*$", l):
                cur = subs[m.group(1).lower()] = {"line": i, "text": []}
            elif cur is not None and l.strip():
                cur["text"].append((i, l))
        head = body[start][0]
        for name in INTRO_SECTIONS:
            sub = subs.get(name.lower())
            if sub is None:
                self.add(f, head, "INTRO", f"no '### {name}' under Introduction", "warning")
            elif not sub["text"]:
                self.add(f, sub["line"], "INTRO", f"'### {name}' is empty", "warning")
        for i, l in subs.get("out of scope", {}).get("text", []):
            if (m := re.match(r"^\s*[-*]\s+(.*)", l)) and not REASON.search(m.group(1)):
                self.add(f, i, "INTRO", "Out of Scope item has no reason", "warning")

    # ---------- design ----------

    def properties(self, lines):
        """Return {n: {"line", "title", "text", "validates"}} for '### Property N' blocks."""
        out, cur = {}, None
        for i, line in self.unfenced(lines):
            m = re.match(r"^###\s+Property\s+(\d+)\s*[:.-]?\s*(.*)", line)
            if m:
                cur = out[m.group(1)] = {
                    "line": i,
                    "title": m.group(2).strip(),
                    "text": "",
                }
                continue
            if re.match(r"^#{1,3}\s", line):
                cur = None
            elif cur is not None:
                cur["text"] += line + "\n"
        for p in out.values():
            v = re.search(
                r"Validates:?\**\s*Requirements?\s*([^\n*_]+)", p["text"], re.IGNORECASE
            )
            p["validates"] = set(ID_RE.findall(v.group(1))) if v else set()
        return out

    def migration(self, lines):
        """Return (section or None, rows, changes_existing). changes_existing: a diff block changes a shape that is not a file tree."""
        changes, block, fence = False, [], None
        for line in lines:
            if line.lstrip().startswith("```"):
                if fence is None:
                    fence = line.strip()[3:].strip().lower()
                    block = []
                else:
                    if fence == "diff" and any(
                        re.match(r"^[+-](?![+-])", l)
                        and SHAPE_LINE.search(l[1:])
                        and not re.search(r"[├└│]", l)
                        for l in block
                    ):
                        changes = True
                    fence = None
                continue
            if fence is not None:
                block.append(line)
        sec = self.find(self.sections(lines, 2), r"^Migration")
        return sec, (self.table_rows(sec[2]) if sec else []), changes

    @staticmethod
    def table_rows(body):
        rows = [
            (i, [c.strip() for c in l.strip().strip("|").split("|")])
            for i, l in body
            if l.strip().startswith("|")
        ]
        return (
            [
                (i, r)
                for i, r in rows[1:]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in r)
            ]
            if rows
            else []
        )

    def lint_design(self):
        f = "design.md"
        lines = self.read(f)
        if lines is None:
            self.add(f, 1, "D0", "design.md does not exist")
            return
        crit, cover = self.criteria()
        known = set(crit or {})
        h2 = self.sections(lines, 2)
        props = self.properties(lines)
        text = "\n".join(lines)
        if "```mermaid" not in text:
            self.add(f, 1, "D0", "the design has no Mermaid diagram")
        ts = self.find(h2, r"^Testing Strategy")
        if not ts:
            self.add(f, 1, "D0", "no '## Testing Strategy' section")
        mc, mrows, changes = self.migration(lines)
        if changes and not mc:
            self.add(
                f,
                1,
                "D4",
                "a diff changes an existing interface or model, and the design has no '## Migration and Compatibility' section. Add it, or give the reason at the gate",
                "warning",
            )
        if mc and not mrows:
            self.add(
                f,
                mc[1],
                "D4",
                "Migration and Compatibility has no row. Add rows, or remove the section",
            )
        for line, r in mrows:
            if len(r) < 4:
                self.add(
                    f,
                    line,
                    "D4",
                    "a Migration and Compatibility row needs 4 cells: Change | Breaking | Migration step | Tests that keep the old behavior",
                )
                continue
            if not re.match(r"^(yes|no)\b", r[1], re.IGNORECASE):
                self.add(
                    f,
                    line,
                    "D4",
                    f"change '{r[0]}': the Breaking cell must be yes or no",
                )
            elif r[1].lower().startswith("yes") and (
                not r[2] or r[2].lower() in ("none", "-", "n/a") or r[2].startswith("<")
            ):
                self.add(
                    f, line, "D4", f"breaking change '{r[0]}' has no migration step"
                )
            if not r[3] or r[3].startswith("<"):
                self.add(
                    f,
                    line,
                    "D4",
                    f"change '{r[0]}' names no test that keeps the old behavior",
                )
        if self.bugfix:
            rc = self.find(h2, r"^Root Cause")
            if not rc:
                self.add(f, 1, "B4", "no '## Root Cause' section")
            elif not re.search(r"[\w/.-]+\.\w+`?:\d+", "\n".join(l for _, l in rc[2])):
                self.add(f, rc[1], "B4", "Root Cause cites no file:line")
            if rc and not re.search(r"Confirmed by:", "\n".join(l for _, l in rc[2])):
                self.add(
                    f,
                    rc[1],
                    "B4",
                    "Root Cause has no '**Confirmed by:** <exploration test>' line",
                )
            if not self.find(h2, r"^Fix\b"):
                self.add(f, 1, "B4", "no '## Fix' section")
            vp = self.find(h2, r"^Validation Properties")
            if not vp:
                self.add(f, 1, "B4", "no '## Validation Properties' section")
            if self.find(h2, r"^Correctness Properties"):
                self.add(
                    f,
                    self.find(h2, r"^Correctness Properties")[1],
                    "B4",
                    "a bugfix design uses Validation Properties, not Correctness Properties",
                )
            titles = " ".join(p["title"] for p in props.values()).lower()
            for need in ("fix check", "preservation"):
                if need not in titles:
                    self.add(
                        f,
                        vp[1] if vp else 1,
                        "B4",
                        f"no '### Property N: {need.title()}' block",
                    )
        elif crit is not None and not props:
            self.add(f, 1, "D2", "the design has no '### Property N' block", "warning")
        for n, p in props.items():
            if not re.search(r"\bfor any\b", p["text"], re.IGNORECASE):
                self.add(
                    f, p["line"], "D2", f"Property {n} has no '*For any*' statement"
                )
            if not re.search(r"Generators:", p["text"]):
                self.add(
                    f, p["line"], "D2", f"Property {n} has no '**Generators:**' line"
                )
            if not p["validates"]:
                self.add(
                    f,
                    p["line"],
                    "D2",
                    f"Property {n} has no '**Validates: Requirements x.y**' line",
                )
            elif crit is not None:
                self.unknown_ids(f, p["line"], " ".join(p["validates"]), known)
        if crit is not None:
            for i, line in self.unfenced(lines):
                m = re.search(r"_Requirements:\s*([^_\n]+)_?", line)
                if m:
                    self.unknown_ids(f, i, m.group(1), known)
        if not ts:
            return
        h3 = self.subsections(ts[2])
        ts_text = "\n".join(l for _, l in ts[2])
        for n in props:
            if not re.search(rf"Property\s+{n}\b", ts_text):
                self.add(f, ts[1], "D2", f"Testing Strategy does not list Property {n}")
        cases = [sec for sec in h3 if CASE_SECTION.match(sec[0])]
        for title, line, body in h3:
            if not CASE_SECTION.match(title) and not re.match(
                r"^Property tests?", title, re.IGNORECASE
            ):
                self.add(
                    f,
                    line,
                    "D1",
                    f"'### {title}' is not a Testing Strategy sub-section. Use: Unit tests, Edge cases, Example-based tests, Integration tests, Property tests",
                    "warning",
                )
        h2_comp = self.find(h2, r"^Components")
        n_comp = len(self.subsections(h2_comp[2])) if h2_comp else 0
        if (
            not self.bugfix
            and n_comp >= 2
            and not any(re.match(r"^Integration", t, re.IGNORECASE) for t, _, _ in cases)
        ):
            self.add(
                f,
                ts[1],
                "D3",
                f"the design has {n_comp} components and no '### Integration tests' table. Add one, or give the reason at the gate",
                "warning",
            )
        tested = set()
        for title, sline, body in cases:
            rows = self.table_rows(body)
            if not rows:
                self.add(
                    f,
                    sline,
                    "D1",
                    f"'### {title}' has no test row. Add rows, or remove the sub-section",
                )
            for line, r in rows:
                if len(r) < 4:
                    self.add(
                        f,
                        line,
                        "D1",
                        f"a '{title}' row needs 4 cells: Test | Input, steps or components | Expected result | Criteria",
                    )
                    continue
                if not r[1] or not r[2] or r[1].startswith("<") or r[2].startswith("<"):
                    self.add(
                        f,
                        line,
                        "D1",
                        f"test '{r[0]}' has no concrete input or expected result",
                    )
                ids = set(ID_RE.findall(r[-1]))
                if not ids:
                    self.add(f, line, "D1", f"test '{r[0]}' cites no criterion")
                if crit is not None:
                    self.unknown_ids(f, line, r[-1], known)
                tested |= ids
        self.optional_info(f, ts, h2, cases, mc, changes, props, n_comp)
        if crit is None:
            return
        if not cases:
            self.add(
                f,
                ts[1],
                "D1",
                "Testing Strategy has no test table. Add Unit tests, Edge cases, Example-based tests or Integration tests",
            )
        for p in props.values():
            tested |= p["validates"]
        for cid in sorted(cover - tested, key=lambda c: tuple(map(int, c.split(".")))):
            self.add(
                f,
                ts[1],
                "D1",
                f"criterion {cid} has no row in a test table and no property",
            )

    STANDARD_H2 = re.compile(
        r"^(Overview|Architecture|Components|Data Models|Correctness Properties|Error Handling|Migration|Testing Strategy|Root Cause|Fix\b|Validation Properties|Regression Strategy|Open Questions|Accepted Ambiguity)",
        re.IGNORECASE,
    )

    def optional_info(self, f, ts, h2, cases, mc, changes, props, n_comp):
        """Add one OPT info line that names the optional parts that the design omits, with their conditions."""
        have = {
            m.group(1).lower() for t, _, _ in cases if (m := re.match(r"^(\w+)", t))
        }
        crit, _ = self.criteria()
        unwanted = [
            c for c, (_, t) in (crit or {}).items() if t.lstrip("*_ ").startswith("IF")
        ]
        parts = []
        if "edge" not in have:
            parts.append(
                f"Edge cases ({len(unwanted)} criteria use IF: {', '.join(unwanted[:4])})"
                if unwanted
                else "Edge cases (invalid, empty, boundary, duplicate or concurrent input)"
            )
        if "example" not in have:
            parts.append("Example-based tests (a user scenario of 2 or more steps)")
        if "integration" not in have and (self.bugfix or n_comp < 2):
            parts.append("Integration tests (2 or more components that run together)")
        if not mc and not changes:
            parts.append(
                "Migration and Compatibility (a change to an existing interface, stored data, configuration or file format)"
            )
        if self.bugfix:
            if not any(int(n) >= 3 for n in props):
                parts.append("Property 3+ (an invariant that the fix must keep)")
        elif n_comp >= 2 and not any(not self.STANDARD_H2.match(t) for t, _, _ in h2):
            parts.append(
                f"a cross-component flow section (a flow over 2 or more of the {n_comp} components: auth, storage, caching, routing)"
            )
        if parts:
            self.add(
                f,
                ts[1],
                "OPT",
                "omitted optional parts: "
                + "; ".join(parts)
                + ". Add a part only when its condition is true",
                "info",
            )

    # ---------- tasks ----------

    def leaves(self, lines):
        """Return (slices, leaves). A slice: {id, title, line, leaves, verify}. A leaf: {id, title, line, opt, text, slice}."""
        slices, leaves, cur_slice, cur_leaf = [], {}, None, None
        for i, line in self.unfenced(lines):
            if re.match(r"^##\s+Task Dependency Graph", line):
                break
            m = re.match(r"^- \[(.)\](\*?)\s+(\d+)\.\s+(.*)", line)
            if m:
                slice_leaves: list = []
                cur_slice = {
                    "id": m.group(3),
                    "title": m.group(4).strip(),
                    "line": i,
                    "leaves": slice_leaves,
                    "verify": None,
                }
                slices.append(cur_slice)
                cur_leaf = None
                continue
            m = re.match(r"^\s+- \[(.)\](\*?)\s+(\d+\.\d+)\s+(.*)", line)
            if m and cur_slice:
                title = re.sub(r"^\*\*|\*\*$", "", m.group(4).strip())
                cur_leaf = {
                    "id": m.group(3),
                    "title": title,
                    "line": i,
                    "opt": bool(m.group(2)),
                    "mark": m.group(1),
                    "text": "",
                    "slice": cur_slice,
                }
                if m.group(3) in leaves:
                    self.add("tasks.md", i, "T5", f"leaf id {m.group(3)} appears twice")
                leaves[m.group(3)] = cur_leaf
                slice_leaves.append(cur_leaf)
                continue
            if re.match(r"^\s+- Verify:", line) and cur_slice:
                cur_slice["verify"] = (i, line)
                cur_leaf = None
                continue
            if re.match(r"^#", line):
                cur_slice = cur_leaf = None
                continue
            if cur_leaf is not None:
                cur_leaf["text"] += line + "\n"
        for lf in leaves.values():
            body = lf["text"]
            lf["files"] = {
                f
                for l in body.splitlines()
                if not re.match(r"^\s*-?\s*(Test|Assert|Generators|Outcome):", l)
                for f in FILE_RE.findall(l)
            }
            lf["files"] |= set(FILE_RE.findall(lf["title"]))
            req = re.findall(
                r"(?:_Requirements:|Validates:?\**\s*Requirements?)\s*([^_*\n]+)",
                body + "\n" + lf["title"],
                re.IGNORECASE,
            )
            lf["reqs"] = {c for r in req for c in ID_RE.findall(r)}
            lf["prop"] = re.search(r"\*\*Property\s+(\d+)", body + lf["title"])
            only_tests = lf["files"] and all(TEST_FILE.search(x) for x in lf["files"])
            lf["kind"] = (
                "setup"
                if re.match(r"^Setup\b", lf["title"], re.IGNORECASE)
                else "test"
                if (lf["prop"] or TEST_TITLE.match(lf["title"]) or only_tests)
                else "code"
            )
        return slices, leaves

    def graph(self, lines, f):
        text = "\n".join(lines)
        m = re.search(
            r"##\s+Task Dependency Graph.*?```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL
        )
        line = next(
            (
                i
                for i, l in enumerate(lines, 1)
                if re.match(r"^##\s+Task Dependency Graph", l)
            ),
            len(lines),
        )
        if not m:
            self.add(f, line, "T5", "no '## Task Dependency Graph' JSON block")
            return None, line
        try:
            waves = json.loads(m.group(1))["waves"]
            out = []
            for w in waves:
                if "slices" not in w:
                    self.add(
                        f,
                        line,
                        "T5",
                        f"wave {w.get('id')} lists leaves. List slice ids in 'slices'. Run /spec-sync to rebuild the graph"
                        if "tasks" in w
                        else f"wave {w.get('id')} has no 'slices' list",
                    )
                    return None, line
                out.append((str(w["id"]), [str(s) for s in w["slices"]]))
            return out, line
        except (json.JSONDecodeError, KeyError, TypeError, AttributeError) as e:
            self.add(f, line, "T5", f"the graph JSON does not parse: {e}")
            return None, line

    def lint_tasks(self):
        f = "tasks.md"
        lines = self.read(f)
        if lines is None:
            self.add(f, 1, "T5", "tasks.md does not exist")
            return
        crit, cover = self.criteria()
        known = set(crit or {})
        slices, leaves = self.leaves(lines)
        work = [s for s in slices if not re.search(r"checkpoint", s["title"], re.IGNORECASE)]
        if not work:
            self.add(f, 1, "LEAF", "tasks.md has no slice")
            return
        if not self.bugfix and not re.search(r"tracer", work[0]["title"], re.IGNORECASE):
            self.add(
                f,
                work[0]["line"],
                "LEAF",
                "slice 1 is not marked as the tracer bullet",
                "warning",
            )
        for s in slices:
            if re.search(r"checkpoint", s["title"], re.IGNORECASE):
                self.add(
                    f,
                    s["line"],
                    "LEAF",
                    f"remove checkpoint {s['id']}. /spec-run runs one final check",
                    "warning",
                )
                continue
            if not s["leaves"]:
                self.add(f, s["line"], "LEAF", f"slice {s['id']} has no leaf")
            if not s["verify"]:
                self.add(
                    f,
                    s["line"],
                    "LEAF",
                    f"slice {s['id']} has no '- Verify: <command> → <observable result>' line",
                )
            elif not ARROW.search(s["verify"][1]):
                self.add(
                    f,
                    s["verify"][0],
                    "LEAF",
                    f"the Verify line of slice {s['id']} has no '→ <observable result>'",
                )
        fix_slices = {
            s["id"] for s in slices if re.search(r"review fixes", s["title"], re.IGNORECASE)
        }
        for lf in leaves.values():
            fixleaf = lf["slice"]["id"] in fix_slices
            if not lf["files"]:
                self.add(f, lf["line"], "LEAF", f"leaf {lf['id']} names no file")
            elif len(lf["files"]) > 5:
                self.add(
                    f,
                    lf["line"],
                    "LEAF",
                    f"leaf {lf['id']} touches {len(lf['files'])} files. The limit is 5",
                )
            if fixleaf:
                if "_Finding:" not in lf["text"]:
                    self.add(
                        f,
                        lf["line"],
                        "TRACE",
                        f"fix leaf {lf['id']} has no '_Finding: <id>_' line",
                    )
            elif not lf["reqs"]:
                self.add(
                    f,
                    lf["line"],
                    "TRACE",
                    f"leaf {lf['id']} has no '_Requirements: x.y_' line",
                )
            if crit is not None:
                self.unknown_ids(f, lf["line"], " ".join(sorted(lf["reqs"])), known)
            if not fixleaf and not re.search(r"(?m)^\s*-?\s*Outcome:", lf["text"]):
                self.add(
                    f,
                    lf["line"],
                    "T6",
                    f"leaf {lf['id']} has no 'Outcome:' line",
                    "warning",
                )
            if lf["kind"] != "test":
                continue
            if lf["prop"]:
                for field in ("Generators:", "Assert:"):
                    if not re.search(rf"(?m)^\s*-?\s*\**{field}", lf["text"]):
                        self.add(
                            f,
                            lf["line"],
                            "T4",
                            f"property leaf {lf['id']} has no '{field}' line",
                        )
            elif TEST_TITLE.match(lf["title"]) and not any(
                CASE_LINE.match(l) for l in lf["text"].splitlines()
            ):
                self.add(
                    f,
                    lf["line"],
                    "T3",
                    f"test leaf {lf['id']} has no 'Test: <input> → <expected result>' line",
                )
            if self.bugfix and lf["opt"]:
                self.add(
                    f,
                    lf["line"],
                    "B1",
                    f"bugfix test leaf {lf['id']} has the '*' mark. In a bugfix spec, test leaves are required",
                )
        for s in work:
            if s["id"] in fix_slices:
                continue
            ls = s["leaves"]
            if self.bugfix:
                code = [l for l in ls if l["kind"] == "code"]
                for t in (l for l in ls if l["kind"] == "test"):
                    if code and ls.index(t) > ls.index(code[0]):
                        self.add(
                            f,
                            t["line"],
                            "B1",
                            f"test leaf {t['id']} comes after the fix leaf {code[0]['id']}",
                        )
            for a, t in enumerate(ls):
                before = [
                    c["id"]
                    for c in ls[:a]
                    if t["kind"] == "test"
                    and c["kind"] == "code"
                    and t["reqs"] & c["reqs"]
                ]
                if before:
                    self.add(
                        f,
                        t["line"],
                        "T2" if t["prop"] else "T1",
                        f"test leaf {t['id']} comes after code leaf {', '.join(before)}, which it covers",
                    )
        waves, gline = self.graph(lines, f)
        if waves is not None:
            ids = {s["id"]: s for s in work}
            files = {
                sid: set().union(*(l["files"] for l in s["leaves"]))
                for sid, s in ids.items()
            }
            where = {}
            for n, (wid, ss) in enumerate(waves):
                for sid in ss:
                    if sid not in ids:
                        self.add(f, gline, "T5", f"wave {wid} holds {sid}, which is not a slice")
                    elif sid in where:
                        self.add(
                            f,
                            gline,
                            "T5",
                            f"slice {sid} is in wave {waves[where[sid]][0]} and wave {wid}",
                        )
                    else:
                        where[sid] = n
                known = [s for s in dict.fromkeys(ss) if s in ids]
                for i, a in enumerate(known):
                    for b in known[i + 1 :]:
                        if files[a] & files[b]:
                            self.add(
                                f,
                                gline,
                                "T5",
                                f"wave {wid}: slices {a} and {b} both touch {', '.join(sorted(files[a] & files[b]))}",
                            )
            for sid, s in ids.items():
                if sid not in where:
                    self.add(f, s["line"], "T5", f"slice {sid} is in no wave")
            placed = [s["id"] for s in work if s["id"] in where]
            for a, b in zip(placed, placed[1:]):
                if where[b] < where[a]:
                    self.add(
                        f,
                        ids[b]["line"],
                        "T5",
                        f"slice {b} is in an earlier wave than slice {a}, which comes before it",
                    )
            first = work[0]["id"]
            if first in where and (
                where[first] != 0 or len(set(waves[where[first]][1])) > 1
            ):
                self.add(
                    f,
                    gline,
                    "T5",
                    f"the tracer bullet (slice {first}) is not alone in the first wave",
                )
            for sid in sorted(fix_slices & where.keys()):
                n = where[sid]
                if len(set(waves[n][1])) > 1 or any(
                    where[o] > n for o in where if o not in fix_slices
                ):
                    self.add(
                        f,
                        gline,
                        "T5",
                        f"the Review fixes slice {sid} is not alone in the last wave",
                    )
        if crit is not None:
            cited = {c for lf in leaves.values() for c in lf["reqs"]}
            for cid in sorted(
                cover - cited, key=lambda c: tuple(map(int, c.split(".")))
            ):
                self.add(f, 1, "COVER", f"no leaf cites criterion {cid}")
        design = self.read("design.md")
        if design is not None:
            breaking = [
                r
                for _, r in self.migration(design)[1]
                if len(r) >= 2 and r[1].lower().startswith("yes")
            ]
            migrations = [
                lf
                for lf in leaves.values()
                if re.match(r"^Migration\b", lf["title"], re.IGNORECASE)
            ]
            if len(migrations) < len(breaking):
                self.add(
                    f,
                    1,
                    "D4",
                    f"design.md has {len(breaking)} breaking changes and tasks.md has {len(migrations)} 'Migration:' leaves",
                )
            have = {lf["prop"].group(1) for lf in leaves.values() if lf["prop"]}
            for n in self.properties(design):
                if n not in have:
                    self.add(
                        f, 1, "COVER", f"Property {n} of design.md has no property leaf"
                    )

    def run(self, phase=None):
        if not self.spec.is_dir():
            self.add(str(self.spec), 0, "REQ", "the spec folder does not exist")
            return self.findings
        files = {
            "requirements": self.req_file,
            "design": "design.md",
            "tasks": "tasks.md",
        }
        for ph in (
            [phase] if phase else [p for p in PHASES if (self.spec / files[p]).exists()]
        ):
            getattr(self, f"lint_{ph}")()
        return self.findings


def lint(spec, phase=None):
    """Return the findings for one spec folder. Each finding is a dict: file, line, id, level, message."""
    return Lint(spec).run(phase)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Check the structure of an sdd spec folder."
    )
    ap.add_argument("spec_dir")
    ap.add_argument("--phase", choices=PHASES)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    found = lint(a.spec_dir, a.phase)
    count = {
        lv: sum(x["level"] == lv for x in found) for lv in ("error", "warning", "info")
    }
    if a.json:
        print(
            json.dumps(
                {
                    "errors": count["error"],
                    "warnings": count["warning"],
                    "info": count["info"],
                    "findings": found,
                },
                indent=2,
            )
        )
    else:
        for x in found:
            tag = "" if x["level"] == "error" else x["level"] + ": "
            print(f"{x['file']}:{x['line']} {x['id']} {tag}{x['message']}")
        print(
            f"spec_lint: {count['error']} errors, {count['warning']} warnings, {count['info']} info"
        )
    errors = count["error"]
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
