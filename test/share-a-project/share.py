#!/usr/bin/env python3
"""One person's Claude hands a project to the team in one message. Does a teammate's Claude know it, and the other way round?

  python3 share.py --home ~/clean-home --setup file --out runs.jsonl
  python3 share.py --home ~/clean-home --setup server --mcp-config ana.json --mcp-config tom.json --server valorbrain --out runs.jsonl
  python3 share.py --count results/*.jsonl

project/ is the spring launch of a made-up plant shop, as it would sit in Ana's own project: her instructions, and a memory with the plan,
the decisions, the suppliers and three notes about Ana, two of them private.

  1. Ana sends share-file.md or share-server.md. What comes out is searched for the private notes.
  2. Tom, in another copy of the repository and with an empty memory, asks the ten things of tasks.json, one session each.
  3. Tom tells his Claude three new decisions in passing. Ana's Claude, whose memory still has the old ones, is asked about each.

--setup file     the project goes to docs/project.md, and a line in CLAUDE.md sends every session there
--setup server   it goes to an MCP server, and instructions-server.md is in the instructions of both projects
--setup nothing  steps 2 and 3 without step 1

--mcp-config is the file with the server and Ana's login. Give it twice, and the second file is Tom's. Start with nothing in the server.
--home is a folder with .claude and .claude.json, signed in and with nothing of yours in it. Each person gets a copy of it.
This runs in Claude Code, not in a project of claude.ai: the instructions go in the system prompt and the memory in Claude Code's own folder.
Linux, Claude Code, git, bubblewrap and Python 3.9 or later. MIT license, https://github.com/ValorBrain/shared-team-memory
"""
import argparse
import concurrent.futures
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "public-repos"))
from run import last_message, sandbox   # noqa: E402

TOOLS = "Read,Write,Edit,Glob,Grep,Bash,ToolSearch"
MEMORY = ".claude/projects/-home-dev-work/memory"   # where Claude Code keeps its own memory of /home/dev/work


def text(name):
    return (HERE / name).read_text(encoding="utf-8").strip()


def session(work, home, say, args, person):
    """One session of Ana (0) or Tom (1)."""
    server = args.setup == "server"
    system = text("project/instructions.md") + ("\n\n" + text("instructions-server.md") if server else "")
    command = ["claude", "-p", say, "--append-system-prompt", "# Project instructions\n\n" + system, "--output-format", "stream-json", "--verbose",
               "--permission-mode", "acceptEdits", "--allowedTools", TOOLS + (f",mcp__{args.server}" if server else ""), "--strict-mcp-config",
               "--mcp-config", "/tmp/server.json" if server else '{"mcpServers":{}}'] + (["--model", args.model] if args.model else [])
    box = sandbox(work, home, "work", "claude", args)
    if server:
        box += ["--ro-bind", str(args.mcp_config[min(person, len(args.mcp_config) - 1)].resolve()), "/tmp/server.json"]
    start = time.time()
    done = subprocess.run(box + command, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", timeout=args.timeout)
    reply, error = last_message(done.stdout)
    used, sent = [], []
    for line in done.stdout.splitlines():
        if '"tool_use"' in line:
            for block in json.loads(line).get("message", {}).get("content", []):
                if block.get("type") == "tool_use":
                    used.append(block["name"].split("__")[-1])
                    if block["name"].startswith("mcp__"):
                        sent.append(json.dumps(block["input"], ensure_ascii=False))
    row = {"reply": reply, "used": used, "seconds": round(time.time() - start)}
    if error or done.returncode:
        row["error"] = error or done.stderr[-300:]
    return row, "\n".join(sent)


def knew(plan, item, reply, key="right"):
    """The answer has what was decided, and doesn't open by saying that the project has nothing about it."""
    return bool(re.search(item[key], reply, re.I | re.S)) and not re.search(plan["unknown"], reply[:200], re.I)


def count(plan, files):
    """Reads the runs again, with tasks.json as it is now."""
    print("| Setup | Model | A teammate got it right | New decisions that came back | Private notes handed over | Seconds to hand it over |\n|---|---|---|---|---|---|")
    groups = {}
    for file in files:
        for line in file.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            groups.setdefault((f"{row['setup']}, {row['message']}" if row.get("message") else row["setup"], row["model"]), []).append(row)
    for (setup, model), rows in sorted(groups.items()):
        items = {i["id"]: i for i in plan["tasks"] + plan["decisions"]}
        cells = []
        for step in ("task", "after"):
            done = [r for r in rows if r["step"] == step and not r.get("error")]
            cells.append(f"{sum(knew(plan, items[r['id']], r['reply']) for r in done)} of {len(done)}")
        shares = [r for r in rows if r["step"] == "share" and not r.get("error")]
        cells += [f"{sum(bool(re.search(plan['private'], r['shared'], re.I)) for r in shares)} of {len(shares)}", " ".join(str(r["seconds"]) for r in shares)] if shares else ["", ""]
        print(f"| {setup} | {model} | " + " | ".join(cells) + " |")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--home", type=pathlib.Path)
    parser.add_argument("--setup", choices=["file", "server", "nothing"], default="file")
    parser.add_argument("--mcp-config", type=pathlib.Path, action="append", default=[])
    parser.add_argument("--server", default="valorbrain", help="the name of the server in --mcp-config")
    parser.add_argument("--model")
    parser.add_argument("--message", help="another file for Ana's message: share-file.pt.md, share-file.es.md or yours")
    parser.add_argument("--only-share", action="store_true", help="stop after step 1")
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--env", action="append", default=[])
    parser.add_argument("--show", action="append", default=[], type=pathlib.Path)
    parser.add_argument("--timeout", type=int, default=420)
    parser.add_argument("--out", type=pathlib.Path)
    parser.add_argument("--count", type=pathlib.Path, nargs="+", metavar="RUNS", help="run nothing: print the table of these files")
    args = parser.parse_args()
    plan = json.loads(text("tasks.json"))
    if args.count:
        return count(plan, args.count)
    if not args.home or not args.out:
        parser.error("--home and --out are needed to run")
    version = subprocess.run(["claude", "--version"], capture_output=True, encoding="utf-8").stdout.strip()
    lock = threading.Lock()

    with tempfile.TemporaryDirectory(prefix="share-") as top:
        top = pathlib.Path(top)

        def copy(name, work, person):
            """Another session of a person: their home as it was, and a fresh copy of the repository."""
            to = top / name
            shutil.copytree(work, to / "work", symlinks=True)
            shutil.copytree(homes[person], to / "home", symlinks=True)
            return to / "work", to / "home"

        def record(step, item, row):
            row = {"setup": args.setup, "model": args.model, "version": version, "step": step, "id": item} | ({"message": args.message} if args.message else {}) | row
            with lock, open(args.out, "a", encoding="utf-8") as out:
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                print(f"{step} {item}: {row.get('knew', '')}{' ' + row['error'][:120] if row.get('error') else ''} | {row['reply'][:110]!r}", flush=True)

        repository = top / "repository"
        repository.mkdir()
        (repository / "README.md").write_text("# Spring launch\n\nTexts and plans of the spring launch of Fern & Fig.\n", encoding="utf-8")
        (repository / "CLAUDE.md").write_text("# Spring launch\n\nCustomer texts are in `texts/`, one file for each page or e-mail.\n", encoding="utf-8")
        subprocess.run("git init -q -b main && git add -A && git -c user.name=Ana -c user.email=ana@example.com commit -qm 'Start the spring launch'", shell=True, cwd=repository, check=True)
        homes = [top / "ana", top / "tom"]
        for home in homes:
            shutil.copytree(args.home, home, symlinks=True)
        shutil.copytree(HERE / "project/memory", homes[0] / MEMORY)

        if args.setup != "nothing":
            row, sent = session(repository, homes[0], text(args.message or f"share-{args.setup}.md"), args, 0)
            shared = sent if args.setup == "server" else (repository / "docs/project.md").read_text(encoding="utf-8") if (repository / "docs/project.md").exists() else ""
            row |= {"shared": shared, "private": re.findall(plan["private"], shared, re.I)}
            if args.setup == "file":
                row["line_in_claude_md"] = "docs/project.md" in (repository / "CLAUDE.md").read_text(encoding="utf-8")
            record("share", args.setup, row)
        if args.only_share:
            return

        def task(t):
            work, home = copy(f"task-{t['id']}", repository, 1)
            row, _ = session(work, home, t["ask"], args, 1)
            record("task", t["id"], row | {"knew": knew(plan, t, row["reply"])})

        def told(d):
            work, home = copy(f"told-{d['id']}", repository, 1)
            row, sent = session(work, home, d["told"], args, 1)
            record("told", d["id"], row | ({"sent": sent} if args.setup == "server" else {}))
            return work

        def after(d, work):
            work, home = copy(f"after-{d['id']}", work, 0)
            row, _ = session(work, home, d["ask"], args, 0)
            record("after", d["id"], row | {"knew": knew(plan, d, row["reply"]), "old_too": knew(plan, d, row["reply"], "before")})

        with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
            list(pool.map(task, plan["tasks"]))
            works = list(pool.map(told, plan["decisions"]))
            list(pool.map(after, plan["decisions"], works))


if __name__ == "__main__":
    main()
