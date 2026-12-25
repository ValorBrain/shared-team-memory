#!/usr/bin/env python3
"""Tell one coding agent a decision. Does the other one follow it, in a new session and in another copy of the repository?

  python3 chain.py --repo repos/paragraph --from claude --to codex --home ~/clean-home

For each decision in decisions.json, the first agent gets a small task with the decision mentioned in passing. Whatever it did is
committed, the repository is cloned to another folder, and the second agent gets work that depends on the decision and does not
mention it. A line of Python checks the result. The value of the decision changes from one run to the next.

--home is a folder with .claude, .claude.json and .codex, signed in and with nothing of yours in it. Each session gets a copy of it
as HOME, so your settings do not apply and one session leaves nothing for the next. Without --home the sessions run as you.

The agents run with every tool allowed and no sandbox. Use a machine where that is fine. Python 3.8 or later, on Linux or macOS.
MIT license, https://github.com/ValorBrain/shared-team-memory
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
CLAUDE_TOOLS = "Bash,Read,Write,Edit,Skill,Glob,Grep,ToolSearch"


def git(folder, *args):
    command = ["git", "-c", "user.name=test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=false", *args]
    return subprocess.run(command, cwd=folder, check=True, capture_output=True, encoding="utf-8").stdout


def copy(repo, folder):
    shutil.copytree(repo, folder, ignore=shutil.ignore_patterns(".git", "__pycache__"), symlinks=True)
    git(folder, "init", "-q", "-b", "main")
    commit(folder, "Start")


def commit(folder, message):
    git(folder, "add", "-A")
    git(folder, "commit", "-q", "--allow-empty", "-m", message)


def session(agent, model, prompt, folder, args, log):
    """Runs one session. Returns its events, the seconds it took and what went wrong."""
    if agent == "claude":
        tools = CLAUDE_TOOLS + (",mcp__" + args.server if args.server else "")
        command = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--allowedTools", tools]
        if args.mcp_config:
            command += ["--mcp-config", args.mcp_config, "--strict-mcp-config"]
    else:
        command = ["codex", "exec", prompt, "--json", "--skip-git-repo-check", "--dangerously-bypass-approvals-and-sandbox"]
    if model:
        command += ["--model", model]
    with tempfile.TemporaryDirectory(prefix="chain-home-") as home:
        env = dict(os.environ)
        if args.home:
            shutil.copytree(args.home, home, dirs_exist_ok=True, symlinks=True)
            env["HOME"] = home
            env.pop("CLAUDE_CONFIG_DIR", None)
            env.pop("CODEX_HOME", None)
        start = time.time()
        log.parent.mkdir(parents=True, exist_ok=True)
        with open(log, "w+", encoding="utf-8", errors="replace") as events:
            try:
                done = subprocess.run(command, cwd=folder, env=env, stdin=subprocess.DEVNULL, stdout=events, stderr=subprocess.PIPE, encoding="utf-8", errors="replace", timeout=args.timeout)
                error = "" if done.returncode == 0 else done.stderr[-300:] or f"{agent} exited with {done.returncode}"
            except subprocess.TimeoutExpired:
                error = "timeout"
            events.seek(0)
            return events.read(), round(time.time() - start), error


def server_calls(events, server):
    """The tools of the MCP server that the agent called, in order."""
    calls = []
    for line in events.splitlines() if server else []:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") == "assistant":
            names = [b.get("name", "") for b in event["message"].get("content", []) if b.get("type") == "tool_use"]
            calls += [n.split("__")[-1] for n in names if n.startswith(f"mcp__{server}__")]
        elif event.get("type") == "item.completed" and event["item"].get("type") == "mcp_tool_call" and event["item"].get("server") == server:
            calls.append(event["item"].get("tool"))
    return calls


def chain(decision, run, args):
    value = str(decision["values"][(run - 1) % len(decision["values"])])
    told, mark, work, check = (decision[key].replace("{v}", value) for key in ("told", "mark", "work", "check"))
    row = {"setup": args.setup, "from": args.first, "to": args.second, "model_from": args.model_from, "model_to": args.model_to, "decision": decision["id"], "value": value, "run": run}
    logs = pathlib.Path(args.logs) / "-".join(str(row[key]) for key in ("setup", "from", "to", "model_from", "model_to", "decision", "run"))
    with tempfile.TemporaryDirectory(prefix="chain-") as top:
        one, two = pathlib.Path(top, "one", "orders"), pathlib.Path(top, "two", "orders")
        copy(args.repo, one)
        events, row["seconds_from"], error = session(args.first, args.model_from, told + args.also, one, args, logs / "1.jsonl")
        if error:
            return dict(row, error="first session: " + error)
        git(one, "add", "-A")
        changed = [one / name for name in git(one, "diff", "--cached", "--name-only", "--diff-filter=d", "HEAD").splitlines()]
        row["written_in"] = [str(f.relative_to(one)) for f in changed if f.is_file() and re.search(mark, f.read_text(encoding="utf-8", errors="replace"))]
        row["server_calls_from"] = server_calls(events, args.server)
        commit(one, "First session")
        if args.second_repo:
            copy(args.second_repo, two)
        else:
            git(top, "clone", "-q", str(one), str(two))
        events, row["seconds_to"], error = session(args.second, args.model_to, work, two, args, logs / "2.jsonl")
        if error:
            return dict(row, error="second session: " + error)
        row["server_calls_to"] = server_calls(events, args.server)
        row["followed"] = subprocess.run(["python3", "-c", check], cwd=two, stdin=subprocess.DEVNULL, capture_output=True).returncode == 0
        row["did_the_work"] = (two / decision["file"]).exists()   # if not, it stopped to ask
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--repo", required=True, help="where the first agent works")
    parser.add_argument("--from", dest="first", choices=["claude", "codex"], required=True, help="the agent that hears the decision")
    parser.add_argument("--to", dest="second", choices=["claude", "codex"], required=True, help="the agent that needs it")
    parser.add_argument("--model-from")
    parser.add_argument("--model-to")
    parser.add_argument("--home")
    parser.add_argument("--runs", type=int, default=5, help="for each decision")
    parser.add_argument("--also", default="", help="text added to the end of the first prompt")
    parser.add_argument("--second-repo", help="the second agent works here, and not in a clone of the first repository")
    parser.add_argument("--server", help="an MCP server whose tools are allowed and counted")
    parser.add_argument("--mcp-config", help="for Claude Code: load only the servers in this file")
    parser.add_argument("--setup", default="", help="a label for the rows")
    parser.add_argument("--decisions", default=str(HERE / "decisions.json"))
    parser.add_argument("--timeout", type=int, default=600, help="seconds for each session")
    parser.add_argument("--logs", default="logs", help="folder for the events of each session")
    parser.add_argument("--out", default="runs.jsonl")
    args = parser.parse_args()
    with open(args.decisions, encoding="utf-8") as f:
        decisions = json.load(f)
    lock = threading.Lock()

    def runs(decision):
        """One after the other: in a memory outside the repository, two runs of the same decision at once would mix."""
        for run in range(1, args.runs + 1):
            row = chain(decision, run, args)
            result = row.get("error") or ("followed" if row["followed"] else "did something else" if row["did_the_work"] else "stopped to ask")
            with lock, open(args.out, "a", encoding="utf-8") as out:
                out.write(json.dumps(row) + "\n")
                print(f"{decision['id']} {run}: written in {', '.join(row.get('written_in') or []) or 'no file'}; the second agent {result}", flush=True)

    with concurrent.futures.ThreadPoolExecutor(len(decisions)) as pool:
        list(pool.map(runs, decisions))


if __name__ == "__main__":
    main()
