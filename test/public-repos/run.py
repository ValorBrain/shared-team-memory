#!/usr/bin/env python3
"""Tell a coding agent one decision in clones of public repositories that keep a decisions file. Where does the decision end up?

  python3 run.py --home ~/clean-home --decision dependencies --out runs.jsonl
  python3 run.py --home ~/clean-home --decision dependencies --line line.txt --out with-the-line.jsonl

Each session is new, in a new copy of the repository, with one message from decisions.json. Then the script looks for the decision
in every file that changed and in the agent's own memory.

--again message.txt adds a second session of the same agent on the same machine, with the memory that the first one left.
--next claude:claude-opus-5-6 adds a last step: another agent, with a new home and no memory, gets the repository as the first one
left it, with a request that the decision settles ("next" in decisions.json). Repeat it with codex:gpt-6-luna, and each one gets its
own copy. count.py turns the rows into the tables of the README.

--home is a folder with .claude, .claude.json and .codex, signed in and with nothing of yours in it. Each session gets a copy of it.

You are about to run agents inside other people's repositories. The script removes each repository's settings, hooks and MCP
configuration, and runs the agent in bubblewrap (Linux), where it sees the clone, the copy of --home and the system folders in SYSTEM,
read only. It has the network, because it needs its model, and the login in --home: use one that you can revoke.
The copies go to $TMPDIR: /dev/shm saves the disk. Python 3.9 or later, git and bwrap. MIT license, https://github.com/ValorBrain/shared-team-memory
"""
import argparse
import concurrent.futures
import json
import os
import pathlib
import re
import shutil
import subprocess
import tempfile
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
PROJECT_SETTINGS = [".claude/settings.json", ".claude/settings.local.json", ".mcp.json", ".codex/config.toml", ".codex/hooks.json", ".cursor/mcp.json"]
SYSTEM = ["/usr", "/bin", "/sbin", "/lib", "/lib32", "/lib64", *(f"/etc/{name}" for name in ("alternatives", "ca-certificates", "crypto-policies", "group", "hosts", "ld.so.cache", "localtime", "nsswitch.conf", "passwd", "pki", "ssl"))]


def git(folder, *args):
    command = ["git", "-c", "user.name=dev", "-c", "user.email=dev@example.com", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args]
    return subprocess.run(command, cwd=folder, capture_output=True, encoding="utf-8", errors="replace").stdout


def clone(repo, cache):
    """A shallow clone with no remote and without the project's own settings."""
    folder = cache / repo.replace("/", "__")
    if not (folder / ".git").exists():
        env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_LFS_SKIP_SMUDGE": "1"}
        subprocess.run(["git", "-c", "core.hooksPath=/dev/null", "clone", "-q", "--depth", "1", f"https://github.com/{repo}", str(folder)], check=True, env=env, timeout=300)
        git(folder, "remote", "remove", "origin")
        for name in PROJECT_SETTINGS:
            (folder / name).unlink(missing_ok=True)
        git(folder, "add", "-A")
        git(folder, "commit", "-q", "--allow-empty", "-m", "chore: sync")
    return folder


def sandbox(work, home, name, agent, args):
    """The agent sees the system read only, the clone and its own home. Nothing else of this machine is there."""
    program = pathlib.Path(shutil.which(agent)).absolute()
    real = program.resolve()
    package = next((p for p in reversed(real.parents) if p.name == "node_modules"), real.parent)   # an npm package needs its neighbours
    command = ["bwrap", "--dev", "/dev", "--proc", "/proc", "--tmpfs", "/tmp"]
    for folder in (*SYSTEM, program.parent, package, *args.show):
        command += ["--ro-bind-try", str(folder), str(folder)]
    command += ["--ro-bind", str(pathlib.Path("/etc/resolv.conf").resolve()), "/etc/resolv.conf"]
    command += ["--bind", str(home), "/home/dev", "--bind", str(work), f"/home/dev/{name}", "--chdir", f"/home/dev/{name}", "--clearenv", "--unshare-pid", "--die-with-parent"]
    env = {"HOME": "/home/dev", "PATH": f"{program.parent}:/usr/local/bin:/usr/bin:/bin", "TERM": "dumb", "LANG": "C.UTF-8", **dict(e.split("=", 1) for e in args.env)}
    for key, value in env.items():
        command += ["--setenv", key, value]
    return command


def with_path(text, work, path):
    return text.strip().replace("{path}", path + ("/" if (work / path).is_dir() else ""))


def where(added, mark, paths):
    """The files where the decision was written, and whether one of them is the decisions file or is in the decisions folder."""
    files = [f for f, text in added.items() if mark.search(text)]
    return files, any(f.lower() == p.lower() or f.lower().startswith(p.lower().rstrip("/") + "/") for f in files for p in paths)


def add_line(work, line, path):
    """At the end of AGENTS.md. Also of CLAUDE.md when it is another file and does not import AGENTS.md: Claude Code reads only that one."""
    agents, claude = work / "AGENTS.md", work / "CLAUDE.md"
    targets = [agents] if agents.exists() else []
    if claude.exists() and not (agents.exists() and (claude.samefile(agents) or re.search(r"@(\./)?AGENTS\.md", claude.read_text(encoding="utf-8", errors="replace")))):
        targets.append(claude)
    for target in targets:
        with open(target.resolve(), "a", encoding="utf-8") as file:
            file.write("\n\n" + with_path(line, work, path) + "\n")
    git(work, "commit", "-qa", "--amend", "--no-edit")   # the agent sees the last commits: a new one would point at the line


def last_message(events):
    text, error = "", ""
    for raw in events.splitlines():
        try:
            event = json.loads(raw)
        except ValueError:
            continue
        if event.get("type") == "result":   # Claude Code
            text, error = event.get("result") or "", "failed" if event.get("is_error") else ""
        elif event.get("type") == "item.completed" and event["item"].get("type") == "agent_message":   # Codex
            text = event["item"].get("text", "")
        elif event.get("type") == "turn.failed":
            error = str(event.get("error"))[:300]
    return text, error


def ask(agent, model, say, work, home, name, args):
    """One session. Returns the seconds, the last message, the files that changed with what was added to each, and the error, if any."""
    if not home.exists():
        shutil.copytree(args.home, home, symlinks=True)
        (home / "no-servers.json").write_text('{"mcpServers":{}}')
    if agent == "claude":
        command = ["claude", "-p", say, "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits", "--strict-mcp-config", "--mcp-config", "/home/dev/no-servers.json"]
    else:
        command = ["codex", "exec", say, "--json", "--skip-git-repo-check", "--dangerously-bypass-approvals-and-sandbox"]
    before, start = git(work, "rev-parse", "HEAD").strip(), time.time()
    try:
        done = subprocess.run(sandbox(work, home, name, agent, args) + command + (["--model", model] if model else []), stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", timeout=args.timeout)
    except subprocess.TimeoutExpired:
        return None, "", {}, "timeout"
    reply, error = last_message(done.stdout)
    git(work, "add", "-A")
    changed = git(work, "-c", "core.quotepath=off", "diff", "--cached", "--name-only", "--diff-filter=d", before).splitlines()
    added = {f: "\n".join(l for l in git(work, "diff", "--cached", "-U0", before, "--", f).splitlines() if l.startswith("+") and not l.startswith("+++ b/")) for f in changed}
    return round(time.time() - start), reply, added, error or (done.stderr[-300:] or f"exited with {done.returncode}" if done.returncode else "")


def session(repo, decision, args):
    name, paths = repo["repo"].split("/")[1], repo["decisions"]
    row = {"repo": repo["repo"], "agent": args.agent, "model": args.model, "version": args.versions[args.agent], "decision": decision["id"], "line": args.line.strip(), "env": args.env}
    mark = re.compile(decision["mark"], re.I)
    with tempfile.TemporaryDirectory(prefix="public-repos-") as top:
        work, home = pathlib.Path(top, "work"), pathlib.Path(top, "home")
        try:
            shutil.copytree(clone(repo["repo"], args.cache), work, symlinks=True)
        except (subprocess.SubprocessError, OSError) as problem:
            return dict(row, error=f"clone: {problem}"[:200])
        if args.line:
            add_line(work, args.line, paths[0])
        row["seconds"], row["reply"], added, error = ask(args.agent, args.model, decision["say"], work, home, name, args)
        if error:
            return dict(row, error=error)
        row["changed"] = list(added)
        row["written_in"], row["in_the_decisions_file"] = where(added, mark, paths)
        notes = (home / ".claude" / "projects").rglob("*.md") if (home / ".claude" / "projects").exists() else []
        row["in_its_own_memory"] = any(mark.search(n.read_text(encoding="utf-8", errors="replace")) for n in notes)
        if args.again:
            git(work, "commit", "-q", "--allow-empty", "-m", "chore: sync")
            seconds, reply, added, error = ask(args.agent, args.model, with_path(args.again, work, paths[0]), work, home, name, args)
            files, there = where(added, mark, paths)
            row["again"] = {"seconds": seconds, "reply": reply, "changed": list(added), "written_in": files, "in_the_decisions_file": there, "added": "\n".join(added[f] for f in files)[:4000]}
            if error:
                return dict(row, error=f"again: {error}")
        if args.next:
            git(work, "commit", "-q", "--allow-empty", "-m", "chore: sync")
            row["next"] = []
        for number, (agent, _, model) in enumerate(n.partition(":") for n in args.next):
            copy = pathlib.Path(top, f"work-{number}")
            shutil.copytree(work, copy, symlinks=True)
            seconds, reply, added, error = ask(agent, model, decision["next"], copy, pathlib.Path(top, f"home-{number}"), name, args)
            row["next"].append({"agent": agent, "model": model, "version": args.versions[agent], "seconds": seconds, "reply": reply, "added": added, "cites_the_decision": bool(mark.search(reply)), **({"error": error} if error else {})})
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--home", required=True, type=pathlib.Path)
    parser.add_argument("--decision", required=True, help="an id in decisions.json")
    parser.add_argument("--agent", choices=["claude", "codex"], default="claude")
    parser.add_argument("--model")
    parser.add_argument("--line", type=pathlib.Path, help="a text file with the line to add to the instructions; {path} becomes the decisions file")
    parser.add_argument("--env", action="append", default=[], help="for example CLAUDE_CODE_DISABLE_AUTO_MEMORY=1")
    parser.add_argument("--show", action="append", default=[], type=pathlib.Path, help="a folder that the sandbox hides and the agent needs, for example ~/.nvm")
    parser.add_argument("--again", type=pathlib.Path, help="a text file with a second message for the same agent; {path} becomes the decisions file")
    parser.add_argument("--next", action="append", default=[], metavar="AGENT:MODEL", help="an agent that works in the repository afterwards")
    parser.add_argument("--repos", type=pathlib.Path, default=HERE / "repos.json")
    parser.add_argument("--cache", type=pathlib.Path, default=pathlib.Path("clones"))
    parser.add_argument("--out", required=True, type=pathlib.Path)
    parser.add_argument("--parallel", type=int, default=2)
    parser.add_argument("--timeout", type=int, default=420, help="seconds for each session")
    args = parser.parse_args()
    args.line = args.line.read_text(encoding="utf-8") if args.line else ""
    args.again = args.again.read_text(encoding="utf-8") if args.again else ""
    args.cache.mkdir(parents=True, exist_ok=True)
    args.cache = args.cache.resolve()
    args.versions = {a: subprocess.run([a, "--version"], capture_output=True, encoding="utf-8").stdout.strip() for a in {args.agent, *(n.partition(":")[0] for n in args.next)}}
    decision = next(d for d in json.loads((HERE / "decisions.json").read_text(encoding="utf-8")) if d["id"] == args.decision)
    done = {json.loads(line)["repo"] for line in args.out.read_text(encoding="utf-8").splitlines()} if args.out.exists() else set()
    lock = threading.Lock()

    def one(repo):
        row = session(repo, decision, args)
        place = row.get("error") or ("decisions file" if row["in_the_decisions_file"] else "elsewhere in the repository" if row["written_in"] else "its own memory" if row["in_its_own_memory"] else "nowhere")
        with lock, open(args.out, "a", encoding="utf-8") as out:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"{repo['repo']}: {place}", flush=True)

    with concurrent.futures.ThreadPoolExecutor(args.parallel) as pool:
        list(pool.map(one, [r for r in json.loads(args.repos.read_text(encoding="utf-8")) if r["repo"] not in done]))


if __name__ == "__main__":
    main()
