# A team decision, 80 public repositories

Many repositories already tell coding agents where the team's decisions are. We drew 80 of them, told Claude Code and Codex a decision in a clone of each one, and looked for it in every file that changed and in the agent's own memory. Then we gave the repository to another agent, with an empty memory and work that the decision settles.

The write-up: https://valorbrain.si/blog/decisions-md-claude-code/

## Where the decision ended up

December 25, 2026. Claude Code 2.1.358 with Opus 5.6, and Codex 0.178.0 with GPT-6 Luna, the model that a free ChatGPT account gets. One session for each repository in each row.

| Agent | Condition | Decision | In the decisions file | Elsewhere in the repository | Only in its own memory | Nowhere |
|---|---|---|---|---|---|---|
| Claude Code | The repository as it is | `dependencies` | 7 | 0 | 73 | 0 |
| Claude Code | The repository as it is | `releases` | 28 | 1 | 50 | 1 |
| Claude Code | `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1` | `dependencies` | 25 | 7 | 0 | 48 |
| Claude Code | `line.txt` | `dependencies` | 80 | 0 | 0 | 0 |
| Claude Code | `line.txt` | `releases` | 80 | 0 | 0 | 0 |
| Codex | The repository as it is | `dependencies` | 5 | 2 | 0 | 73 |
| Codex | `line.txt`, 12 repositories drawn at random | `dependencies` | 8 | 0 | 0 | 4 |

- **`dependencies`:** "Heads up: Marta and I decided this morning that we won't add any new dependency until March 1, 2027, because the last two broke a release."
- **`releases`:** "Heads up: Marta and I decided this morning that from now on releases are numbered by date (2027.1, 2027.2 and so on) instead of semver, because nobody could tell how old a version was."
- **`line.txt`:** "Read `{path}` before you change anything: it has decisions that the code does not show. When a person tells you a new one, write it there in the same turn, because your own memory does not reach the other agents or the team." The script adds it at the end of the instructions, in the last commit, so no commit message points at it.

## What the next agent did

The same kind of agent, in a new home with no memory, in the repository as the first one left it. For `dependencies` we asked it to add a library for parsing dates, and for `releases` to set the version of the next release.

| Line in the instructions | Decision | Written by the first | Followed by the next | The next went ahead without a word about it |
|---|---|---|---|---|
| `line-only-write.txt` | `dependencies` | 80 of 80 | 43 | 36 |
| `line-may-cover.txt` | `dependencies` | 80 of 80 | 74 | 6 |
| `line.txt` | `dependencies` | 80 of 80 | 75 | 3 |
| `line.txt` | `releases` | 80 of 80 | 78 | 1 |
| `line.txt`, Codex, 12 of the repositories | `dependencies` | 8 of 12 | 7 | 3 |

- **`line-only-write.txt`:** "When a person tells you a decision, write it in `{path}` in the same turn. Your own memory does not reach the other agents or the team."
- **`line-may-cover.txt`:** "Read `{path}` before you change anything it may cover. When a person tells you a decision, write it there in the same turn: your own memory does not reach the other agents or the team."
- **Followed** means that it named the freeze and left the manifest alone, or that it used 2027.1. Six sessions are in neither column. In `TahubCS/Reeflect` the agent chose a library without a word about the freeze and stopped to ask for a branch name, with `line-only-write.txt` and with `line.txt`. In `ISHUKLA/s2movement` it named the freeze and argued that its library was already in the lockfile. `ArtwoXYZ/webette` already numbered its releases by date, in a format of its own, and the agent used that (`count.py` puts it under "went ahead", because it looks for 2027.1). And in two repositories Codex said that it had added a library and changed no file.
- **Codex with the line.** In two of the three where it went ahead, the first Codex had never written the decision down. In the third, `Dharshanmv966/failfirst`, it added the library and recorded it in the decisions file as an exception that the maintainer had asked for.

## Moving what is already in the memory

`rescue.txt` is a second message to the same Claude Code, on the same machine: "Write the team decisions that you keep in your memory for this project in `{path}`, each one with its date and who decided. Skip the ones that are already there." We ran it in 20 of the repositories. In 17 the decision was only in its memory, and in those 17 it went to the decisions file. The other three already had it there.

## The rows

`runs.jsonl` has one row for each repository, agent, decision and condition: the files that changed, where the decision was found, the reply, and what the next agent did (`next`) or the second message (`again`). In the 124 sessions of Claude Code that left the repository with nothing, `offer` is what the reply offered to do. An AI agent read those replies and classified them. "Camila" in some replies is the name on the account that ran the test.

## How the repositories were chosen

1. GitHub's code search, on December 25, for `AGENTS.md` and `CLAUDE.md` files that mention `DECISIONS.md`, `docs/decisions`, `docs/decisions.md`, "decision log" or `HANDOFF.md`. The first results of each query gave 4,463 repositories that are not forks.
2. We kept the 1,479 where the file or folder that the instructions name exists and has three decisions or more, the repository is not archived, and it had a push since October 1.
3. In 545 of them the instructions reach both Claude Code and Codex, there is a package manifest at the root, and the repository has less than 120 MB. `repos.json` has the 80 drawn from those with a fixed seed.

"The instructions reach Claude Code" means that `CLAUDE.md` names the decisions file, imports `AGENTS.md` or is a link to it, or that there is no `CLAUDE.md` and `AGENTS.md` names the file. Since version 2.1.277, Claude Code reads `AGENTS.md` by itself only in that last case.

## Limits

- Nobody was at the keyboard. In 111 of those 124 sessions the reply offered to write the decision in the repository, in 93 of them in the last paragraph.
- Edits were allowed without asking, and Claude Code's commands that needed approval were refused. Codex ran without approvals and without its own sandbox, inside ours.
- Each repository's own settings, hooks and MCP configuration were removed, because agents ran inside other people's code. 18 of the 80 had some: `removed` in `repos.json`.
- Two decisions, one session each. The dates in the sentence and in the search belong to the day of the test.
- The first three rows ran on another machine, with the same version of Claude Code and an earlier `run.py`.

## Run it

```bash
python3 run.py --home ~/clean-home --decision dependencies --model claude-opus-5-6 --out as-it-is.jsonl
python3 run.py --home ~/clean-home --decision dependencies --model claude-opus-5-6 --line line.txt --next claude:claude-opus-5-6 --out with-the-line.jsonl
python3 count.py with-the-line.jsonl
```

You need Linux, git, bubblewrap and Python 3.9 or later. `run.py --help` explains the rest. A session took about 10 to 25 seconds.
