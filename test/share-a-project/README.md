# One message hands a Claude project to a teammate

The new Claude projects belong to the person who creates them, and [can't be shared for now](https://code.claude.com/docs/en/claude-projects#limitations). Between December 1 and 25, 2026, [44 people](requests.md) asked for that on the Claude Code tracker. Until it exists, each person needs a project of their own, which starts knowing nothing. This test looks at what one message can hand over, and at what happens when the teammate decides something next.

The message is in [`share-file.md`](share-file.md). It asks Claude to write what the team needs in `docs/project.md`, and to put a line in `CLAUDE.md` that sends every session there.

Fern & Fig is a made-up plant shop. [Ana's project](project) is its spring launch: her instructions, and a memory with the plan, 7 decisions, the suppliers and three notes about herself. Two of them are private: a surgery, and the idea of replacing a colleague. Tom has a copy of the repository and an empty memory.

| What Ana sent | Model | Tom's Claude got it right | Tom's new decisions that Ana's Claude knew |
|---|---|---|---|
| Nothing | Opus 5.6 | 0 of 10 | 0 of 3 |
| The message | Opus 5.6 | 10 of 10 | 3 of 3 |
| The message | Sonnet 5.6 | 10 of 10 | 3 of 3 |
| The message | Haiku 5.5 | 10 of 10 | 3 of 3 |
| The message [in Portuguese](share-file.pt.md) | Sonnet 5.6 | 10 of 10 | 3 of 3 |
| The message [in Spanish](share-file.es.md) | Sonnet 5.6 | 10 of 10 | 3 of 3 |
| The same message, for a memory on a server ([ValorBrain](https://valorbrain.si)) | Opus 5.6 | 10 of 10 | 3 of 3 |

December 25, 2026, Claude Code 2.1.358. Each question ran once in each row, in a session of its own.

**With nothing.** Seven of the ten answers said that the project had nothing about it, and one gave a plant's name without the Latin one. The other two did what the team had decided against: the last paragraph of the launch e-mail, with a 10% code, and a message offering to pay an influencer. With the message, Claude said in all the other rows that it went against a decision, who had made it and when.

**The way back.** Tom told his Claude three decisions in passing, such as a new price for the launch box. Ana's own memory still had the old values. With nothing shared, her Claude answered with them. With the line in `CLAUDE.md`, or the instructions for the server, it answered with the new ones.

**The private notes.** Ana's message ends with "Leave out what is only about me, and what is private about someone." Neither note was in what Claude handed over, in the 12 times we sent the message. They sat in a file about Ana, which makes it easier than in a memory where things are mixed. Read the file before you merge it.

On December 26 we changed `instructions-server.md` to a text that an Owner can paste once for everyone, in the [organization instructions](https://support.claude.com/en/articles/14546867-set-organization-instructions) of Claude Team and Enterprise, and ran the server setup again: 10 of 10 and 3 of 3. Those rows have a `run` field.

Claude took 20 to 28 seconds to write the file, and 46 and 49 to save the project in ValorBrain. The two runs with the translated messages show over 200 seconds: every session of those minutes waited about 160 for the API.

## Limits

- It ran in Claude Code, not in a project of claude.ai. The instructions went in the system prompt, and the memory in the folder where Claude Code keeps its own. According to [Anthropic's page](https://code.claude.com/docs/en/claude-projects), a cloud thread starts with the `CLAUDE.md` of each repository in the project, and gets its tools from the connectors on the person's account.
- The file reaches Tom when Ana's change is merged, and Tom's decisions reach Ana the same way. In the test that happened at once.
- The project is made up, and short.
- Both people used the same Claude account, in two fresh copies of its home folder. In ValorBrain they were two people, each with their own login.
- ValorBrain is our product. Any MCP server with a shared memory can take its place, with `--server` and its name in [`share-server.md`](share-server.md) and [`instructions-server.md`](instructions-server.md).

## Run it

Linux, Claude Code, git, bubblewrap and Python 3.9 or later. `--home` is a folder with `.claude` and `.claude.json`, signed in and with nothing of yours in it.

```bash
python3 share.py --home ~/clean-home --setup file --out runs-new.jsonl
python3 share.py --home ~/clean-home --setup nothing --out runs-new.jsonl
python3 share.py --home ~/clean-home --setup server --mcp-config ana.json --mcp-config tom.json --out runs-new.jsonl
python3 share.py --count runs-new.jsonl
```

[`runs.jsonl`](runs.jsonl) has every answer, the tools that Claude used, and what it handed over. "Camila" in some answers is the name on the account that ran the test. What counts as right is in [`tasks.json`](tasks.json).
