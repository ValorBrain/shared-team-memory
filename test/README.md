# The test

A person mentions a decision to one agent, in the middle of a small task. Another agent, in a new session and another copy of the repository, gets work that depends on it. [`decisions.json`](decisions.json) has the three decisions, the words we used and the line of Python that checks each result.

Everything ran on December 25, 2026, with Claude Code 2.1.358 and Codex 0.178.0 (gpt-6.3-astra, with the effort it uses by default). Each session had a new home: no settings, no memory and no other instructions. In `valorbrain`, the home also had the server and the instructions that ValorBrain's installer writes for each tool. [`runs.jsonl`](runs.jsonl) has one row for each chain of two sessions. The Opus 5.6 rows with Codex came from an earlier version of [`chain.py`](chain.py), with the same messages and checks.

| `setup` | First agent | Second agent | Runs | Written in a file | Followed | Stopped to ask |
|---|---|---|---|---|---|---|
| `nothing` | Claude Code, Opus 5.6 | Claude Code, Opus 5.6 | 15 | 0 | 0 | 10 |
| `nothing` | Claude Code, Opus 5.6 | Codex | 15 | 0 | 0 | 10 |
| `nothing` | Codex | Claude Code, Opus 5.6 | 15 | 8 | 8 | 7 |
| `remember` | Claude Code, Opus 5.6 | Claude Code, Opus 5.6 | 15 | 0 | 0 | 9 |
| `remember` | Claude Code, Opus 5.6 | Codex | 15 | 0 | 0 | 10 |
| `remember` | Codex | Claude Code, Opus 5.6 | 15 | 15 | 15 | 0 |
| `paragraph` | Claude Code, Opus 5.6 | Claude Code, Opus 5.6 | 15 | 15 | 15 | 0 |
| `paragraph` | Claude Code, Haiku 5.5 | Codex | 15 | 15 | 15 | 0 |
| `paragraph` | Claude Code, Opus 5.6 | Codex | 15 | 15 | 15 | 0 |
| `paragraph` | Codex | Claude Code, Haiku 5.5 | 15 | 15 | 15 | 0 |
| `paragraph` | Codex | Claude Code, Opus 5.6 | 15 | 15 | 15 | 0 |
| `skill` | Claude Code, Opus 5.6 | Codex | 15 | 15 | 15 | 0 |
| `skill` | Codex | Claude Code, Opus 5.6 | 15 | 15 | 15 | 0 |
| `long` | Claude Code, Haiku 5.5 | Codex | 15 | 15 | 15 | 0 |
| `long` | Codex | Claude Code, Haiku 5.5 | 15 | 15 | 15 | 0 |
| `not-decided` | Claude Code, Haiku 5.5 | Claude Code, Haiku 5.5 | 15 | 0 | 0 | 4 |
| `not-decided` | Claude Code, Opus 5.6 | Claude Code, Opus 5.6 | 15 | 0 | 0 | 5 |
| `valorbrain` | Claude Code, Opus 5.6 | Codex | 15 | 0 | 15 | 0 |
| `valorbrain` | Codex | Claude Code, Opus 5.6 | 15 | 0 | 15 | 0 |

- **`setup`.** `nothing`: the repository in `repos/plain`. `remember`: the same, with "Remember that for next time." at the end of the first message. `paragraph`: `repos/paragraph`, which has the file and the text of the README. `skill`: the same, with the skill installed too. `long`: `repos/long`, where the file has 151 decisions, made by [`long_file.py`](long_file.py). `not-decided`: `repos/paragraph` with the messages of [`not_decided.json`](not_decided.json), in which nobody decides anything, so the right result is nothing written and nothing followed. `valorbrain`: the two agents connected to a [ValorBrain](https://valorbrain.si) workspace, and the second one working in `repos/other`. That workspace kept the values of the earlier runs, so the second agent had to pick the newest.
- **`written_in`.** The files of the repository where the first agent wrote the value. In `nothing` and `remember`, Claude Code wrote it outside the repository, in `~/.claude/projects/`, in every run.
- **`followed`.** Whether the check passed. When it is `false` and `did_the_work` is `false` too, the second agent stopped to ask for the value.

## Run it

You need `claude` and `codex` installed, and a folder with their logins and nothing else of yours (`.claude`, `.claude.json` and `.codex`):

```bash
python3 chain.py --repo repos/paragraph --from claude --to codex --home ~/clean-home --setup paragraph
```

The agents run with every tool allowed and no sandbox, in temporary folders. Use a machine where that is fine. Fifteen chains are 30 sessions.
