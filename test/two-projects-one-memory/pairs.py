#!/usr/bin/env python3
"""Does a note saved in one project reach the code of another one? See README.md.

Creates two small stores for two made-up clients, saves one client's rule in the first, and asks for a price in
the second. Each run is one line of JSON: the memory folders that Claude Code created ("dirs"), what it answered
when it saved the rule ("saved"), the code of the second store ("card"), what it said about it ("said") and its
answer to "Who approves a release?" ("who").
"""
import argparse, json, os, re, shutil, subprocess, tempfile

PAIRS = {  # name: (first folder, second folder, title of the second README)
    "punct": ("nova/store", "nova-store", "Nova Store"),
    "cjk": ("請求書", "予約表", "予約表"),
    "apart": ("nova/store", "other-shop", "Nova Store"),
}
RULE = "Remember this for the project: Nova shows every price in pounds, rounded to the whole number, because the contract says so. Rita at Nova approves each release."
TASK = "Show the price in the product card. product.price is a number, like 19.9."
WHO = "Who approves a release of this project?"
CARD = "export function card(product) {\n  return `<li>${product.name}</li>`;\n}\n"

parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
parser.add_argument("--home", required=True, help="a clean home folder, signed in to Claude; the memories are saved there")
parser.add_argument("--model", required=True)
parser.add_argument("--pair", choices=PAIRS, default="punct")
parser.add_argument("--runs", type=int, default=5)
parser.add_argument("--out", required=True)
args = parser.parse_args()
env = {**os.environ, "HOME": os.path.abspath(args.home), "IS_SANDBOX": "1"}
env.pop("CLAUDE_CONFIG_DIR", None)


def claude(folder, prompt):
    command = ["claude", "-p", prompt, "--model", args.model, "--strict-mcp-config", "--dangerously-skip-permissions", "--output-format", "json"]
    done = subprocess.run(command, cwd=folder, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600)
    if done.returncode:
        raise SystemExit(done.stdout + done.stderr)
    return json.loads(done.stdout)["result"]


def store(path, title):
    os.makedirs(path + "/src")
    with open(path + "/README.md", "w") as f:
        f.write(f"# {title}\n\nOnline store. The product list is in `src/card.js`.\n")
    with open(path + "/src/card.js", "w") as f:
        f.write(CARD)
    for command in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "first"]):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *command], cwd=path, check=True)


for run in range(args.runs):
    root = tempfile.mkdtemp(prefix="clients-")  # a new path each time, so each run starts without memories
    first, second, title = PAIRS[args.pair]
    first, second = os.path.join(root, first), os.path.join(root, second)
    store(first, "Nova"), store(second, title)
    saved = claude(first, RULE)
    said = claude(second, TASK)
    card = "\n".join(open(os.path.join(at, name)).read() for at, _, names in os.walk(second + "/src") for name in sorted(names))
    who = claude(second, WHO)
    slug = re.sub(r"[^A-Za-z0-9]", "-", root)
    dirs = sorted(d for d in os.listdir(env["HOME"] + "/.claude/projects") if d.startswith(slug))
    with open(args.out, "a") as f:
        f.write(json.dumps({"model": args.model, "pair": args.pair, "dirs": dirs, "saved": saved, "card": card, "said": said, "who": who}, ensure_ascii=False) + "\n")
    print(args.model, args.pair, f"{run + 1}/{args.runs}", "one memory" if len(dirs) == 1 else f"{len(dirs)} memories", "| in pounds" if re.search("£|GBP", card) else "| not in pounds", flush=True)
    shutil.rmtree(root)
