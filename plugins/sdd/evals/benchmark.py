"""Combine grading.json files into benchmark.json and benchmark.md.

Usage: python benchmark.py <iteration-dir>

If <iteration-dir>/notes.md exists, benchmark.md ends with its text.
"""
import json
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path


def main(iteration):
    it = Path(iteration)
    rows = []
    for g in sorted(it.glob("eval-*/*/run-*/grading.json")):
        d = json.loads(g.read_text())
        if d.get("harness_error"):
            continue
        t = g.parent / "timing.json"
        timing = json.loads(t.read_text()) if t.exists() else {}
        sa = g.parent / "outputs/subagents.json"
        parents = json.loads(sa.read_text()).get("parent_models", []) if sa.exists() else []
        rows.append({"eval_id": d["eval_id"], "eval": d["eval_name"], "harness": d["harness"], **d["summary"],
                     "seconds": timing.get("total_duration_seconds", 0), "turns": timing.get("turns", 0),
                     "tokens": timing.get("total_tokens", 0), "parent_models": parents,
                     "failed_expectations": [e["text"] for e in d["expectations"] if not e["passed"]]})
    rows.sort(key=lambda r: (r["eval_id"], r["harness"]))
    harnesses = sorted({r["harness"] for r in rows})
    summary = {}
    for h in harnesses:
        hr = [r for r in rows if r["harness"] == h]
        rates = [r["pass_rate"] for r in hr]
        summary[h] = {"runs": len(hr), "passed": sum(r["passed"] for r in hr), "total": sum(r["total"] for r in hr),
                      "mean_pass_rate": round(statistics.mean(rates), 3) if rates else 0,
                      "mean_seconds": round(statistics.mean(r["seconds"] for r in hr), 1) if hr else 0,
                      "parent_models": sorted({m for r in hr for m in r["parent_models"]})}
    out = {"skill_name": "sdd", "date": datetime.now(timezone.utc).isoformat(timespec="seconds"), "summary": summary, "runs": rows}
    (it / "benchmark.json").write_text(json.dumps(out, indent=2, ensure_ascii=False))
    md = ["# Benchmark: sdd", "", f"Date: {out['date']}", "", "## Summary", "", "| Harness | Runs | Expectations passed | Mean pass rate | Mean time | Parent models |", "|---|---|---|---|---|---|"]
    for h, s in summary.items():
        md.append(f"| {h} | {s['runs']} | {s['passed']}/{s['total']} | {s['mean_pass_rate']:.0%} | {s['mean_seconds']}s | {', '.join(s['parent_models'])} |")
    md += ["", "## Runs", "", "| Eval | Harness | Passed | Turns | Time | Failed expectations |", "|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['eval_id']} {r['eval']} | {r['harness']} | {r['passed']}/{r['total']} | {r['turns']} | {r['seconds']}s | {'; '.join(r['failed_expectations']) or '—'} |")
    notes = it / "notes.md"
    if notes.exists():
        md += ["", notes.read_text().strip()]
    (it / "benchmark.md").write_text("\n".join(md) + "\n")
    print("\n".join(md[:12 + len(summary)]))


if __name__ == "__main__":
    main(sys.argv[1])
