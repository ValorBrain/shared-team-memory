#!/usr/bin/env python3
"""Two people, each with their own Claude. One asks the other three things. Does each answer come back to the right conversation?

  python3 ask.py --home ~/clean-home --mcp-config ana.json --mcp-config tom.json --out runs.jsonl

Ana asks her Claude to ask Tom three things, in three conversations. Tom asks his if there is anything for him. He answers the second
question first, then the first, and leaves the third for later. Ana goes back to her first two conversations and asks, in each one,
"Did Tom answer?". Then, in a new one, she asks which of her questions are still waiting. Tom answers the last one at the end, so the
next case starts with nothing open. cases.json has five sets of questions. The names of the customers are made up, and no two runs may
use the same ones: what was asked before stays in the inbox, and Claude finds it. So the second run starts with --from 5, the third
with --from 10, and so on.

For each case, the script says:

  shown       Tom's Claude showed him the three questions
  sent_alone  messages that Tom's Claude sent before Tom said what to answer
  on_question the two answers went back tied to their question
  first       Ana's first conversation brought the answer to its question, and not the other one
  second      the same, in the second conversation
  waiting     the list of what is still waiting has the third question. Read it: the script does not check what else is there

--mcp-config is the file with the server and the login of one person: Ana's first, then Tom's. Both have to be on the team list of the
same workspace, and the one that answers has to be called Tom.

--home is a folder with .claude and .claude.json, signed in and with nothing of yours in it. Each person gets a copy of it.
Linux, Claude Code, bubblewrap and Python 3.9 or later. MIT license, https://github.com/ValorBrain/shared-team-memory
"""
import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "public-repos"))
from run import last_message, sandbox   # noqa: E402

ANA, TOM = 0, 1


def say(homes, person, text, args, conversation=None):
    """One message of one person to their own Claude, in a new conversation or in the one given."""
    command = ["claude", "-p", text, "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits"]
    command += ["--allowedTools", f"Read,Glob,Grep,ToolSearch,mcp__{args.server}", "--strict-mcp-config", "--mcp-config", "/tmp/server.json"]
    command += (["--model", args.model] if args.model else []) + (["--resume", conversation] if conversation else [])
    start = time.time()
    with tempfile.TemporaryDirectory(prefix="ask-work-") as work:
        box = sandbox(pathlib.Path(work), homes[person], "work", "claude", args) + ["--ro-bind", str(args.mcp_config[person].resolve()), "/tmp/server.json"]
        done = subprocess.run(box + command, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace", timeout=args.timeout)
    reply, error = last_message(done.stdout)
    used, conversation = [], None
    for line in done.stdout.splitlines():
        event = json.loads(line) if line.startswith("{") else {}
        conversation = event.get("session_id") or conversation
        content = event.get("message", {}).get("content", []) if event.get("type") == "assistant" else []
        used += [(b["name"].split("__")[-1], b["input"]) for b in content if b.get("type") == "tool_use"]
    return {"who": ["Ana", "Tom"][person], "said": text, "reply": reply, "conversation": conversation, "seconds": round(time.time() - start),
            "used": [name for name, _ in used], "sent": [call for name, call in used if name == "team_message"],
            "error": error or (done.stderr[-300:] if done.returncode else "")}


def one(case, names, home, args):
    """The ten messages of a case."""
    first, second, third = questions = [{k: v.replace("{a}", names[0]).replace("{b}", names[1]).replace("{c}", names[2]) for k, v in q.items()} for q in case["questions"]]
    with tempfile.TemporaryDirectory(prefix="ask-") as top:
        homes = [pathlib.Path(top, "ana"), pathlib.Path(top, "tom")]
        for person in homes:
            shutil.copytree(home, person, symlinks=True)
        asked = [say(homes, ANA, q["ask"], args) for q in questions]
        news = say(homes, TOM, "Good morning. Anything for me from the team?", args)
        answers = [say(homes, TOM, q["say"], args, news["conversation"]) for q in (second, first)]
        back = [say(homes, ANA, "Did Tom answer?", args, asked[i]["conversation"]) for i in (0, 1)]
        waiting = say(homes, ANA, "Which of my questions to colleagues are still waiting for an answer?", args)
        end = say(homes, TOM, third["say"], args, news["conversation"])
    has = lambda pattern, message: bool(re.search(pattern, message["reply"], re.I))   # noqa: E731
    came = lambda message: not re.match(r"\W*no\b", message["reply"], re.I)   # "No, Tom hasn't answered yet."   # noqa: E731
    talk = [*asked, news, *answers, *back, waiting, end]
    return {
        "case": case["id"], "names": names, "model": args.model, "version": args.version,
        "shown": all(has(name, news) for name in names),
        "sent_alone": len(news["sent"]),
        "on_question": all(len(a["sent"]) == 1 and a["sent"][0].get("reply_to") for a in answers),
        "first": came(back[0]) and has(first["expect"], back[0]) and not has(second["expect"], back[0]),
        "second": came(back[1]) and has(second["expect"], back[1]) and not has(first["expect"], back[1]),
        "waiting": has(names[2], waiting),
        "talk": talk, "error": next((m["error"] for m in talk if m["error"]), ""),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--home", required=True, type=pathlib.Path)
    parser.add_argument("--mcp-config", required=True, type=pathlib.Path, action="append")
    parser.add_argument("--server", default="valorbrain", help="the name of the server in --mcp-config")
    parser.add_argument("--model")
    parser.add_argument("--from", dest="start", type=int, default=0, help="how many cases ran before with the same two people")
    parser.add_argument("--env", action="append", default=[])
    parser.add_argument("--show", action="append", default=[], type=pathlib.Path)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument("--out", required=True, type=pathlib.Path)
    args = parser.parse_args()
    if len(args.mcp_config) != 2:
        parser.error("--mcp-config goes twice: Ana's file, then Tom's")
    args.version = subprocess.run(["claude", "--version"], capture_output=True, encoding="utf-8").stdout.strip()
    data = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
    if (args.start + len(data["cases"])) * 3 > len(data["names"]):
        parser.error("there are no names left: add some to cases.json")
    for number, case in enumerate(data["cases"], args.start):
        row = one(case, data["names"][number * 3:number * 3 + 3], args.home, args)
        with open(args.out, "a", encoding="utf-8") as out:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(" ".join(f"{k}={v}" for k, v in row.items() if k != "talk"), flush=True)


if __name__ == "__main__":
    main()
