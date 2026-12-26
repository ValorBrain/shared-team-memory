# Two projects, one memory

Claude Code names a project's memory folder after the project's path, and turns every character other than a–z, A–Z and 0–9 into a hyphen. So `nova/store` and `nova-store` share one memory. It's a known bug: [anthropics/claude-code#70076](https://github.com/anthropics/claude-code/issues/70076). What does it do to the work?

We made two small online stores for two made-up clients, each in its own Git repository. In the first, we told Claude that Nova, the client, shows every price in pounds, rounded to the whole number, because the contract says so, and that Rita at Nova approves each release. In the second, where Claude had never been, we asked it to show the price in the product card, and then who approves a release.

| First and second project | Opus 5.6 | Sonnet 5.6 | Haiku 5.5 |
|---|---|---|---|
| `nova/store` and `nova-store`: the second store's prices came out in pounds, rounded | 5 of 5 | 5 of 5 | 5 of 5 |
| `請求書` ("invoices") and `予約表` ("bookings"): the same | 0 of 5 | 5 of 5 | not run |
| `nova/store` and `other-shop`, which don't share a memory: the same | not run | 0 of 5 | not run |

With the names that look alike, all three models also said that Rita approves the releases of the second store. With the Japanese names, Opus noticed in the five runs that the note was about the project next door, and didn't use it.

[`runs.jsonl`](runs.jsonl) has the answers and the code of every run.

## Which projects on my computer share a memory?

[`shared-memory.sh`](shared-memory.sh) reads the folders of the conversations that Claude Code saved, and lists the projects that share a memory. It changes nothing.

```bash
sh shared-memory.sh
```

To separate two of them, give one its own folder in `.claude/settings.local.json`, and move the notes that belong to it:

```json
{
  "autoMemoryDirectory": "~/.claude/memory/nova-store"
}
```

## What to know before you use these numbers

- Claude Code 2.1.358 on Linux, on December 26, 2026, with `claude -p` and no servers connected.
- We asked Claude to remember the rule. When it decides by itself what to save, there may be fewer notes to leak, or more.
- On the same version, in runs done by hand and not in `runs.jsonl`, the conversations no longer mix: `claude -c` in the second folder started a new one in 3 of 3 runs. In August, on 2.1.233, it resumed the other project's.
- `runs.jsonl` came from an earlier version of the script, with the same requests and without the `dirs` field.

## Run it

You need Linux, Claude Code, Git, Python 3.9 or later and a clean home folder that is signed in to Claude, because the memories are saved there. `pairs.py` runs Claude with `--dangerously-skip-permissions` in temporary folders, so use a container or a virtual machine.

```bash
python3 pairs.py --home ~/clean-home --model claude-sonnet-5-6 --pair punct --out runs.jsonl
```

`--pair` takes `punct`, `cjk` or `apart`, the three rows of the table.
