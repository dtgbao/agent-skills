#!/usr/bin/env python3
"""Pick a model per sdd subagent and write user-level agent files for one harness.

Usage:
  setup.py list  --harness <h>
  setup.py write --harness <h> --model <agent>=<id|inherit> ... [--force]

Harnesses: claude-code, devin, codex, copilot, cursor.
SDD_SETUP_HOME replaces the home directory for every path (tests).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HARNESSES = ("claude-code", "devin", "codex", "copilot", "cursor")
TIERS = {"haiku": "light", "sonnet": "medium"}
PREFER = {"light": ("haiku", "luna", "flash", "mini"), "medium": ("sonnet", "terra")}
CLAUDE_ALIASES = ("haiku", "sonnet", "opus", "fable")
DEVIN_TOOLS = {"Read": "read", "Glob": "glob", "Grep": "grep", "Bash": "exec", "Edit": "edit", "Write": "write"}
COPILOT_TOOLS = {"Read": "read", "Glob": "search", "Grep": "search", "Bash": "execute", "Edit": "edit", "Write": "edit"}
WRITE_TOOLS = {"Edit", "Write"}
STAMP = "sdd-setup"


class SetupError(Exception):
    pass


def home():
    return Path(os.environ.get("SDD_SETUP_HOME") or Path.home())


def state_path():
    return home() / ".config/sdd/setup.json"


def agent_dir(harness):
    h, test = home(), "SDD_SETUP_HOME" in os.environ
    if harness == "claude-code":
        return Path(os.environ["CLAUDE_CONFIG_DIR"]) / "agents" if os.environ.get("CLAUDE_CONFIG_DIR") and not test else h / ".claude/agents"
    if harness == "devin":
        return Path(os.environ["APPDATA"]) / "devin/agents" if os.name == "nt" and not test else h / ".config/devin/agents"
    if harness == "codex":
        return Path(os.environ["CODEX_HOME"]) / "agents" if os.environ.get("CODEX_HOME") and not test else h / ".codex/agents"
    return h / (".copilot/agents" if harness == "copilot" else ".cursor/agents")


def version():
    return json.loads((ROOT / "plugin.json").read_text())["version"]


def unquote(v):
    v = v.strip()
    return json.loads(v) if v.startswith('"') else v


def agents():
    out = []
    for p in sorted((ROOT / "agents").glob("*.md")):
        m = re.match(r"---\n(.*?)\n---\n(.*)", p.read_text(), re.S)
        if not m:
            raise SetupError(f"{p}: no frontmatter")
        meta = {k: unquote(v) for k, v in re.findall(r"^([\w-]+):[ \t]*(.*)$", m.group(1), re.M)}
        out.append({
            "name": meta["name"],
            "description": meta["description"],
            "tools": [t.strip() for t in meta.get("tools", "").split(",") if t.strip() in DEVIN_TOOLS],
            "tier": TIERS.get(meta.get("model", ""), "inherit"),
            "body": m.group(2).lstrip("\n"),
        })
    return out


def run(*cmd):
    exe = shutil.which(cmd[0])
    if not exe:
        raise SetupError(f"`{cmd[0]}` is not on PATH")
    r = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, timeout=120)
    if r.returncode:
        raise SetupError(f"`{' '.join(cmd)}` failed: {(r.stderr or r.stdout).strip()[:300]}")
    return r.stdout


def models_claude():
    return [{"id": a, "label": f"newest Claude {a.title()} (alias)"} for a in CLAUDE_ALIASES], "aliases; a full ID such as claude-sonnet-5-5 also works"


def models_devin():
    out = []
    for f in json.loads(run("devin", "models", "list", "--format", "json"))["families"]:
        v = next((v for v in f["variants"] if v["model_uid"] == f["family_uid"]), f["variants"][0] if f["variants"] else {})
        out.append({"id": f["slug"], "label": f["family_label"], "cost": v.get("cost_summary", "")})
    return out, "devin models list"


def models_codex():
    data = json.loads(run("codex", "debug", "models"))
    out = []
    for m in data.get("models", data):
        item = {"id": m["slug"], "label": m.get("display_name", m["slug"]), "note": m.get("description", "")}
        if m.get("visibility") not in (None, "list"):
            item["hidden"] = True
        out.append(item)
    return out, "codex debug models (your account's catalog)"


def models_copilot():
    text, ids, inside = run("copilot", "help", "config"), [], False
    for line in text.splitlines():
        if re.match(r"\s*`model`:", line):
            inside = True
        elif inside:
            m = re.match(r'\s*-\s*"([^"]+)"', line)
            if m:
                ids.append(m.group(1))
            elif ids:
                break
    if not ids:
        raise SetupError("no model list in `copilot help config`")
    return [{"id": i} for i in ids], "copilot help config (full catalog; your plan may hold fewer)"


def models_cursor():
    try:
        text, src = run("grok", "models"), "grok models"
    except SetupError:
        text, src = run("cursor-agent", "models"), "cursor-agent models"
    body = text.split("Available models:", 1)[-1]
    ids = [m.group(1) for m in re.finditer(r"^\s*(?:[*-]\s*)?([a-z0-9][\w.\-]*)(?:\s|$)", body, re.M | re.I)]
    if not ids:
        raise SetupError(f"no models in `{src}` output")
    return [{"id": i} for i in dict.fromkeys(ids)], f"{src}; Cursor CLI loads only built-in agents, the IDE loads ~/.cursor/agents"


LISTERS = {"claude-code": models_claude, "devin": models_devin, "codex": models_codex, "copilot": models_copilot, "cursor": models_cursor}


def ver_key(model_id):
    return tuple(int(n) for n in re.findall(r"\d+", model_id))


def recommend(models, tier):
    if tier == "inherit":
        return "inherit"
    ids = [m["id"] for m in models if not re.search(r"fast|preview", m["id"], re.I)]
    for kw in PREFER[tier]:
        hits = [i for i in ids if kw in i.lower()]
        if hits:
            return max(hits, key=ver_key)
    return "inherit"


def cmd_list(harness):
    current = load_state().get(harness, {}).get("models", {})
    out = {"harness": harness}
    try:
        models, out["source"] = LISTERS[harness]()
        out["models"], out["plan_filtered"] = models, harness != "copilot"
    except SetupError as e:
        models, out["error"] = [], str(e)
    out["agents"] = [{
        "name": a["name"],
        "tier": a["tier"],
        "recommended": recommend(models, a["tier"]) if models else None,
        "current": current.get(a["name"]),
    } for a in agents()]
    return out


def yaml_str(s):
    return json.dumps(s, ensure_ascii=False)


def frontmatter(lines, body):
    return "---\n" + "\n".join(lines) + "\n---\n\n" + body


def render(harness, a, model, stamp):
    ro = not WRITE_TOOLS & set(a["tools"])
    head = [f"# {stamp}", f"name: {a['name']}", f"description: {yaml_str(a['description'])}"]
    if harness == "claude-code":
        return f"{a['name']}.md", frontmatter(head + [f"tools: {', '.join(a['tools'])}", f"model: {model}"], a["body"])
    if harness == "devin":
        tools = dict.fromkeys(DEVIN_TOOLS[t] for t in a["tools"])
        lines = head + ["allowed-tools:"] + [f"  - {t}" for t in tools] + ([] if model == "inherit" else [f"model: {model}"])
        return f"{a['name']}.md", frontmatter(lines, a["body"])
    if harness == "copilot":
        tools = ", ".join(yaml_str(t) for t in dict.fromkeys(COPILOT_TOOLS[t] for t in a["tools"]))
        lines = head + [f"tools: [{tools}]"] + ([] if model == "inherit" else [f"model: {model}"])
        return f"{a['name']}.agent.md", frontmatter(lines, a["body"])
    if harness == "cursor":
        return f"{a['name']}.md", frontmatter(head + [f"model: {model}", f"readonly: {str(ro).lower()}"], a["body"])
    body = f"'''\n{a['body']}'''" if "'''" not in a["body"] else yaml_str(a["body"])
    lines = [f"# {stamp}", f"name = {yaml_str(a['name'])}", f"description = {yaml_str(a['description'])}"]
    lines += [] if model == "inherit" else [f"model = {yaml_str(model)}"]
    lines += [f'sandbox_mode = "{"read-only" if ro else "workspace-write"}"', f"developer_instructions = {body}"]
    return f"{a['name']}.toml", "\n".join(lines) + "\n"


def load_state():
    p = state_path()
    return json.loads(p.read_text()) if p.exists() else {}


def cmd_write(harness, picks, force):
    ver, all_agents = version(), agents()
    names = {a["name"] for a in all_agents}
    if unknown := set(picks) - names:
        raise SetupError(f"unknown agent(s): {', '.join(sorted(unknown))}; known: {', '.join(sorted(names))}")
    if missing := names - set(picks):
        raise SetupError(f"missing --model for: {', '.join(sorted(missing))}")
    stamp = f"{STAMP} {ver}: written by /spec-setup. Run it again after a plugin update."
    d = agent_dir(harness)
    files = [(d / name, text) for name, text in (render(harness, a, picks[a["name"]], stamp) for a in all_agents)]
    if not force:
        foreign = [str(p) for p, _ in files if p.exists() and STAMP not in p.read_text()[:400]]
        if foreign:
            raise SetupError(f"not written by /spec-setup, rerun with --force to replace: {', '.join(foreign)}")
    d.mkdir(parents=True, exist_ok=True)
    for p, text in files:
        p.write_text(text)
    state = load_state()
    state[harness] = {"version": ver, "models": picks, "files": [str(p) for p, _ in files]}
    state_path().parent.mkdir(parents=True, exist_ok=True)
    state_path().write_text(json.dumps(state, indent=2) + "\n")
    return {"harness": harness, "version": ver, "files": [str(p) for p, _ in files], "state": str(state_path())}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("list", "write"):
        p = sub.add_parser(name)
        p.add_argument("--harness", required=True, choices=HARNESSES)
        if name == "write":
            p.add_argument("--model", action="append", default=[], metavar="AGENT=ID", help="model ID, or inherit for the parent model")
            p.add_argument("--force", action="store_true", help="replace agent files that /spec-setup did not write")
    args = ap.parse_args()
    try:
        if args.cmd == "list":
            out = cmd_list(args.harness)
        else:
            picks = dict(m.split("=", 1) for m in args.model if "=" in m)
            out = cmd_write(args.harness, {k.strip(): v.strip() for k, v in picks.items()}, args.force)
    except SetupError as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        sys.exit(1)
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
