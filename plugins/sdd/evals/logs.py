"""Read harness session logs for one eval run.

Usage: python logs.py <claude-code|devin> <repo-dir> <outputs-dir> [--since <epoch-seconds>]

Writes <outputs-dir>/transcript.md and <outputs-dir>/subagents.json.
subagents.json holds the parent models and, for each subagent, its agent name, models, tool calls and final text.
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

HOME = Path.home()
ASK_TOOLS = {"AskUserQuestion", "ask_user_question"}


def short(v, n=400):
    s = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + " …"


def tool_line(name, args):
    return f"> tool `{name}`: {short(args, 4000 if name in ASK_TOOLS else 400)}\n"


def claude(repo, since):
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
                        lines.append(tool_line(c["name"], c.get("input")))
            elif j.get("type") == "user":
                content = msg.get("content")
                if isinstance(content, str):
                    lines.append(f"**User:** {short(content, 3000)}\n")
                elif isinstance(content, list):
                    for c in content:
                        if isinstance(c, dict) and c.get("type") == "tool_result":
                            body = c.get("content")
                            text = body if isinstance(body, str) else " ".join(x.get("text", "") for x in body or [] if isinstance(x, dict))
                            lines.append(f"< result: {short(text, 600)}\n")
        for meta in sorted((proj / log.stem / "subagents").glob("*.meta.json")):
            m = json.loads(meta.read_text())
            calls, texts, models = [], [], set()
            for raw in meta.with_name(meta.name.replace(".meta.json", ".jsonl")).read_text().splitlines():
                msg = json.loads(raw).get("message") or {}
                if msg.get("model"):
                    models.add(msg["model"])
                for c in msg.get("content") or []:
                    if isinstance(c, dict) and c.get("type") == "tool_use":
                        calls.append(f"{c['name']}: {short(c.get('input', {}).get('command', '') or c.get('input'), 2000)}")
                    elif isinstance(c, dict) and c.get("type") == "text" and msg.get("role") == "assistant":
                        texts.append(c["text"])
            subs.append({"agent": m.get("agentType"), "models": sorted(models - {"<synthetic>"}) or [m.get("model")],
                         "description": m.get("description"), "tool_calls": calls, "final_text": texts[-1] if texts else ""})
    return {"parent_models": sorted(p for p in parents if p and p != "<synthetic>"), "subagents": subs}, lines


def devin(repo, since):
    db = sqlite3.connect(f"file:{HOME / '.local/share/devin/cli/sessions.db'}?mode=ro", uri=True)
    q = lambda sql, *a: db.execute(sql, a).fetchall()
    parents, subs, lines = set(), [], []
    for (sid,) in q("select id from sessions where working_directory = ? and last_activity_at >= ? order by rowid", str(repo), since):
        nodes = {n: (p, json.loads(c)) for n, p, c in q("select node_id, parent_node_id, chat_message from message_nodes where session_id = ?", sid)}
        session_subs = []
        for agent_id, head in q("select agent_id, chain_node_id from subagent_heads where session_id = ?", sid):
            chain, n = [], head
            while n is not None and n in nodes:
                chain.append(n)
                n = nodes[n][0]
            msgs = [nodes[c][1] for c in reversed(chain)]
            models = sorted({(m.get("metadata") or {}).get("generation_model") for m in msgs if m.get("role") == "assistant"} - {None})
            calls = []
            for m in msgs:
                for tc in m.get("tool_calls") or []:
                    fn = tc.get("function", tc)
                    args = fn.get("arguments", "")
                    try:
                        args = json.loads(args) if isinstance(args, str) else args
                    except json.JSONDecodeError:
                        pass
                    cmd = args.get("command", "") if isinstance(args, dict) else ""
                    calls.append(f"{fn.get('name')}: {short(cmd or args, 2000)}")
            texts = [m["content"] for m in msgs if m.get("role") == "assistant" and isinstance(m.get("content"), str) and m["content"].strip()]
            session_subs.append({"agent": None, "agent_id": agent_id, "models": models, "tool_calls": calls, "final_text": texts[-1] if texts else ""})
        (head,) = q("select main_chain_id from sessions where id = ?", sid)[0]
        main, n = [], head
        while n is not None and n in nodes:
            main.append(n)
            n = nodes[n][0]
        profiles = []
        lines.append(f"## Session {sid}\n")
        for n in reversed(main):
            msg = nodes[n][1]
            role = msg.get("role")
            if role == "assistant":
                parents.add((msg.get("metadata") or {}).get("generation_model"))
                if isinstance(msg.get("content"), str) and msg["content"].strip():
                    lines.append(msg["content"].strip() + "\n")
                for tc in msg.get("tool_calls") or []:
                    fn = tc.get("function", tc)
                    args = fn.get("arguments", "")
                    profiles += re.findall(r'"profile"\s*:\s*"([^"]+)"', args if isinstance(args, str) else json.dumps(args))
                    lines.append(tool_line(fn.get("name"), args))
            elif role == "user" and (msg.get("metadata") or {}).get("is_user_input"):
                lines.append(f"**User:** {short(msg.get('content'), 3000)}\n")
            elif role == "tool":
                lines.append(f"< result: {short(msg.get('content'), 600)}\n")
        for s, p in zip(session_subs, profiles):
            s["agent"] = p
        subs += session_subs
    return {"parent_models": sorted(p for p in parents if p), "subagents": subs}, lines


def collect(harness, repo, out, since=0.0):
    repo, out = Path(repo).resolve(), Path(out).resolve()
    data, lines = (claude if harness == "claude-code" else devin)(repo, since)
    data["harness"] = harness
    (out / "subagents.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))
    (out / "transcript.md").write_text(f"# Transcript ({harness})\n\n" + "\n".join(lines))
    return data


if __name__ == "__main__":
    a = sys.argv
    d = collect(a[1], a[2], a[3], float(a[a.index("--since") + 1]) if "--since" in a else 0.0)
    print(json.dumps({"parent_models": d["parent_models"], "subagents": [(s["agent"], s["models"]) for s in d["subagents"]]}, indent=1))
