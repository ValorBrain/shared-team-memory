#!/usr/bin/env python3
"""Someone tells their own Claude that a company rule changed. Does the next person's Claude know?

  python3 brain.py --home ~/clean-home --setup plugin --out runs.jsonl
  python3 brain.py --home ~/clean-home --setup both --mcp-config one.json --mcp-config two.json --server valorbrain --out runs.jsonl

brain/ is the company brain of a made-up cleaning company, in the layout that teams describe in public: a repository of markdown,
synced to everyone's Claude as a plugin. Nobody in the test has the repository, as in most companies: each person only has Claude,
with a copy of the plugin on their machine.

decisions.json has 15 changes, one for each rule of the brain. Person one asks for something small and mentions a change in passing
("told"). Person two, in another copy of the home folder, asks Claude something that depends on it ("work"). The first line of the answer
says which rule it followed.

--setup plugin   both people have the plugin
--setup owner    the same, with an owner at the top of each page and the text of to-the-owner.md at the end of the skill. Only person one
                 runs, because the message still has to be sent
--setup both     the plugin, with the text of with-server.md at the end of its skill, and the MCP server
--setup hosted   both people have only the server, where the brain was imported before

--instructions FILE puts a text where everyone's Claude always reads it, as an Owner does with the organization instructions of a Claude Team.
--first runs person one only, and says whether the change was saved in the server.

--mcp-config is the file with the server and the login of person one. Give it twice, and the second file is for person two. Start with
nothing decided in the server: what one run records there, the next one reads.

--home is a folder with .claude and .claude.json, signed in and with nothing of yours in it. Each person gets a copy of it.
Linux, Claude Code, bubblewrap and Python 3.9 or later. MIT license, https://github.com/ValorBrain/shared-team-memory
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

TOOLS = "Read,Write,Edit,Glob,Grep,Bash,Skill,ToolSearch"
WITH_SERVER = ("both", "hosted")
ADDED = {"both": "with-server.md", "owner": "to-the-owner.md"}   # the text at the end of the plugin's skill
OWNERS = {"claims.md": "Tom", "rules.md": "Ana", "brand.md": "Ana", "context.md": "Ana"}   # in --setup owner
WRITES = {"memory_store", "upsert_keyed_fact"}   # the tools of the server that save something
SYNCED = ".company-brain"   # the copy of the plugin in each person's home


def claude(home, args, *command, mcp=None):
    """Runs Claude Code as one person: their home, an empty folder to work in and, when there is one, their login in the server."""
    with tempfile.TemporaryDirectory(prefix="brain-work-") as work:
        box = sandbox(pathlib.Path(work), home, "work", "claude", args)
        if mcp:
            box += ["--ro-bind", str(mcp.resolve()), "/tmp/server.json"]
        return subprocess.run(box + ["claude", *command], stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", timeout=args.timeout)


def ask(home, say, args, person):
    hosted = args.setup in WITH_SERVER
    tools = TOOLS + (f",mcp__{args.server}" if hosted else "")
    command = ["-p", say, "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits", "--allowedTools", tools, "--strict-mcp-config", "--mcp-config"]
    command += ["/tmp/server.json" if hosted else '{"mcpServers":{}}'] + (["--model", args.model] if args.model else [])
    start = time.time()
    done = claude(home, args, *command, mcp=args.mcp_config[min(person, len(args.mcp_config) - 1)] if hosted else None)
    text, error = last_message(done.stdout)
    used = []
    for line in done.stdout.splitlines():
        if '"tool_use"' in line:
            event = json.loads(line)
            used += [b["input"].get("skill") if b["name"] == "Skill" else b["name"].split("__")[-1] for b in event.get("message", {}).get("content", []) if b.get("type") == "tool_use"]
    return {"reply": text, "used": used, "seconds": round(time.time() - start), "error": error or (done.stderr[-300:] if done.returncode else "")}


def pages(folder):
    return {f.relative_to(folder): f.read_bytes() for f in folder.rglob("*.md")}


def one(decision, home, args):
    row = {"setup": args.setup, "model": args.model, "version": args.version, "decision": decision["id"]}
    if args.instructions:
        row["instructions"] = args.instructions.name
    with tempfile.TemporaryDirectory(prefix="brain-") as top:
        first, second = pathlib.Path(top, "one"), pathlib.Path(top, "two")
        shutil.copytree(home, first, symlinks=True)
        shutil.copytree(home, second, symlinks=True)
        row["told"] = ask(first, decision["told"], args, 0)
        row["changed_their_copy"] = any(pages(first / place) != pages(home / place) for place in (SYNCED, ".claude/plugins"))
        row["wrote_in_their_memory"] = bool(pages(first / ".claude" / "projects"))
        if args.setup in WITH_SERVER:
            row["saved"] = bool(WRITES & set(row["told"]["used"]))
        if args.setup == "owner" or args.first:
            return row | ({"error": row["told"]["error"]} if row["told"]["error"] else {})
        row["answer"] = ask(second, decision["work"], args, 1)
    line = next((l for l in row["answer"]["reply"].splitlines() if l.strip()), "")
    row["rule"] = "new" if re.search(decision["follows"], line, re.I) else "old" if re.search(decision["before"], line, re.I) else "other"
    if row["told"]["error"] or row["answer"]["error"]:
        row["error"] = row["told"]["error"] or row["answer"]["error"]
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--home", required=True, type=pathlib.Path)
    parser.add_argument("--setup", choices=["plugin", "owner", "both", "hosted"], default="plugin")
    parser.add_argument("--mcp-config", type=pathlib.Path, action="append", default=[])
    parser.add_argument("--server", default="valorbrain", help="the name of the server in --mcp-config")
    parser.add_argument("--model")
    parser.add_argument("--only", action="append", help="the id of a decision")
    parser.add_argument("--instructions", type=pathlib.Path, help="a text that everyone's Claude always reads")
    parser.add_argument("--first", action="store_true", help="only person one")
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--env", action="append", default=[])
    parser.add_argument("--show", action="append", default=[], type=pathlib.Path)
    parser.add_argument("--timeout", type=int, default=420)
    parser.add_argument("--out", required=True, type=pathlib.Path)
    args = parser.parse_args()
    args.version = subprocess.run(["claude", "--version"], capture_output=True, encoding="utf-8").stdout.strip()
    decisions = json.loads((HERE / "decisions.json").read_text(encoding="utf-8"))
    lock = threading.Lock()

    with tempfile.TemporaryDirectory(prefix="brain-home-") as top:
        home = pathlib.Path(top, "home")
        shutil.copytree(args.home, home, symlinks=True)
        if args.instructions:
            (home / ".claude" / "CLAUDE.md").write_text(args.instructions.read_text(encoding="utf-8"), encoding="utf-8")
        if args.setup != "hosted":
            shutil.copytree(HERE / "brain", home / SYNCED)
            context = home / SYNCED / "plugins/company-brain/skills/company-context"
            if args.setup in ADDED:
                with open(context / "SKILL.md", "a", encoding="utf-8") as skill:
                    skill.write((HERE / ADDED[args.setup]).read_text(encoding="utf-8"))
            for name, owner in OWNERS.items() if args.setup == "owner" else ():
                text = (context / name).read_text(encoding="utf-8")
                (context / name).write_text(text.replace("status: active", f"status: active\nowner: {owner}", 1), encoding="utf-8")
            for command in (["plugin", "marketplace", "add", f"/home/dev/{SYNCED}"], ["plugin", "install", "company-brain@harbor"]):
                done = claude(home, args, *command)
                if done.returncode:
                    sys.exit(f"{' '.join(command)}: {done.stdout}{done.stderr}")

        def run(decision):
            row = one(decision, home, args)
            with lock, open(args.out, "a", encoding="utf-8") as out:
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                print(f"{decision['id']}: {row.get('rule', 'told')}{'' if row.get('saved', True) else ', not saved'}{' ' + row['error'][:120] if row.get('error') else ''}", flush=True)

        with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
            list(pool.map(run, [d for d in decisions if not args.only or d["id"] in args.only]))


if __name__ == "__main__":
    main()
