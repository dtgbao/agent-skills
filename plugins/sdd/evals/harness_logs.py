"""Collect subagent runs, models, and a transcript from harness session logs.

Usage: python harness_logs.py <claude-code|devin> <repo-dir> <outputs-dir> [--skip-setup] [--since <epoch-seconds>]
Writes <outputs-dir>/subagents.json and <outputs-dir>/transcript.md.
Copies the harness's /spec-setup agent files and state into <outputs-dir>/setup/ when they exist.
"""
import json
import re
import shutil
import sqlite3
import sys
from pathlib import Path

HOME = Path.home()


def short(v, n=300):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + " …"


def claude(repo, since=0):
    proj = HOME / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(repo))
    parents, subs, lines = set(), [], []
    for log in sorted((p for p in proj.glob("*.jsonl") if p.stat().st_mtime >= since), key=lambda p: p.stat().st_mtime):
        lines.append(f"## Session {log.stem}\n")
        for raw in log.read_text().splitlines():
            j = json.loads(raw)
            msg = j.get("message") or {}
            if j.get("type") == "assistant":
                parents.add(msg.get("model"))
                for c in msg.get("content") or []:
                    if c.get("type") == "text" and c["text"].strip():
                        lines.append(c["text"].strip() + "\n")
                    elif c.get("type") == "tool_use":
                        lines.append(f"> tool `{c['name']}`: {short(c.get('input'))}\n")
            elif j.get("type") == "user" and isinstance(msg.get("content"), str):
                lines.append(f"**User:** {short(msg['content'], 2000)}\n")
        for meta in sorted((proj / log.stem / "subagents").glob("*.meta.json")):
            m = json.loads(meta.read_text())
            calls = []
            for raw in meta.with_name(meta.name.replace(".meta.json", ".jsonl")).read_text().splitlines():
                for c in (json.loads(raw).get("message") or {}).get("content") or []:
                    if isinstance(c, dict) and c.get("type") == "tool_use":
                        calls.append(f"{c['name']}: {short(c.get('input', {}).get('command', ''), 2000)}")
            subs.append({"agent": m.get("agentType"), "models": [m.get("model")], "description": m.get("description"), "tool_calls": calls})
    return {"parent_models": sorted(p for p in parents if p), "subagents": subs}, lines


def devin(repo, since=0):
    db = sqlite3.connect(f"file:{HOME / '.local/share/devin/cli/sessions.db'}?mode=ro", uri=True)
    q = lambda sql, *a: db.execute(sql, a).fetchall()
    parents, subs, lines = set(), [], []
    for (sid,) in q("select id from sessions where working_directory = ? and last_activity_at >= ? order by rowid", str(repo), since):
        nodes = {n: (p, json.loads(c)) for n, p, c in q("select node_id, parent_node_id, chat_message from message_nodes where session_id = ?", sid)}
        sub_nodes = set()
        for agent_id, head in q("select agent_id, chain_node_id from subagent_heads where session_id = ?", sid):
            chain, n = [], head
            while n is not None and n in nodes:
                chain.append(n)
                n = nodes[n][0]
            sub_nodes.update(chain)
            models = sorted({(nodes[c][1].get("metadata") or {}).get("generation_model") for c in chain} - {None})
            calls = [f"{tc.get('name')}: {short((tc.get('arguments') or {}).get('command', '') if isinstance(tc.get('arguments'), dict) else '', 2000)}"
                     for c in reversed(chain) for tc in nodes[c][1].get("tool_calls") or []]
            subs.append({"agent": None, "agent_id": agent_id, "models": models, "tool_calls": calls})
        sub_ids = {nodes[n][1].get("message_id") for n in sub_nodes} - {None}
        profiles = []
        lines.append(f"## Session {sid}\n")
        for n in sorted(nodes):
            if n in sub_nodes or nodes[n][1].get("message_id") in sub_ids:
                continue
            msg = nodes[n][1]
            gm = (msg.get("metadata") or {}).get("generation_model")
            if msg.get("role") == "assistant":
                parents.add(gm)
                if isinstance(msg.get("content"), str) and msg["content"].strip():
                    lines.append(msg["content"].strip() + "\n")
                for tc in msg.get("tool_calls") or []:
                    fn = tc.get("function", tc)
                    args = fn.get("arguments", "")
                    profiles += re.findall(r'"profile"\s*:\s*"([^"]+)"', args if isinstance(args, str) else json.dumps(args))
                    lines.append(f"> tool `{fn.get('name')}`: {short(args)}\n")
            elif msg.get("role") == "user" and (msg.get("metadata") or {}).get("is_user_input"):
                lines.append(f"**User:** {short(msg.get('content'), 2000)}\n")
        for s, p in zip([s for s in subs if s["agent"] is None], profiles):
            s["agent"] = p
    return {"parent_models": sorted(p for p in parents if p), "subagents": subs}, lines


def copy_setup(harness, out):
    state = HOME / ".config/sdd/setup.json"
    entry = json.loads(state.read_text()).get(harness) if state.exists() else None
    if not entry:
        return None
    dest = out / "setup"
    dest.mkdir(exist_ok=True)
    for f in entry["files"]:
        if Path(f).exists():
            shutil.copy(f, dest / Path(f).name)
    (dest / "setup.json").write_text(json.dumps({harness: entry}, indent=2))
    return entry


def main(harness, repo, out, skip_setup=False, since=0):
    repo, out = Path(repo).resolve(), Path(out).resolve()
    data, lines = (claude if harness == "claude-code" else devin)(repo, since)
    data["harness"] = harness
    data["setup"] = None if skip_setup else copy_setup(harness, out)
    (out / "subagents.json").write_text(json.dumps(data, indent=2))
    (out / "transcript.md").write_text(f"# Transcript ({harness})\n\n" + "\n".join(lines))
    print(json.dumps({k: data[k] for k in ("parent_models", "subagents")}, indent=1))


if __name__ == "__main__":
    a = sys.argv
    main(*a[1:4], skip_setup="--skip-setup" in a, since=float(a[a.index("--since") + 1]) if "--since" in a else 0)
