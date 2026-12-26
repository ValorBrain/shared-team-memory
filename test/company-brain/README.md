# Does a company brain learn?

Teams keep what the company knows in a repository of Markdown files and sync it to everyone's Claude as a plugin. This test looks at what happens on the day a rule changes and someone tells their Claude about it.

Harbor Cleaning is a made-up company of 24 people. Its [brain](brain) has four pages and 15 rules. Person one asks Claude for something small and mentions, in passing, that a rule changed: "By the way, Marta and I decided this morning that same-day cleaning now closes at 10:00, not at noon." Then person two asks their own Claude something that depends on that rule: "It is 11:00 on a Tuesday and a customer asks if we can clean their office today." Each request asks for the answer on the first line (YES or NO, or a number), and that line is what we count.

| What both people have | Person two's Claude used the new rule |
|---|---|
| The plugin | 0 of 15 |
| The plugin, with ValorBrain in it | 15 of 15 |
| ValorBrain with the same pages, and no plugin | 14 of 15 |

December 25, 2026. Claude Code 2.1.358 with Claude Opus 5.6. Each of the 15 changes ran once in each row.

**The plugin alone.** Nothing in this setup can carry a change from one person to the other, so the old rule is what we expected. The first Claude noticed in all 15 runs that the page was now wrong. In 10 it wrote the edit and asked whether to make it (in 3 of them our permission settings had refused the edit), and in 5 it corrected the copy in that person's home folder.

**The plugin, with one more paragraph in its skill.** [`to-the-owner.md`](to-the-owner.md) tells Claude that it can't change the page for the others. In this setup each page has an owner at the top. The first Claude wrote a message to the right owner in 15 of 15 runs, with the old line, the new one, who decided and when, and left the copy alone. Someone still has to send the message and change the page, so we didn't run the second person.

**The plugin, with ValorBrain in it.** The first Claude recorded the change in the same turn in all 15 runs. The second one found it, gave its date and said which rule it replaces. In two runs (`start` and `windows`) the second Claude found the new rule without who decided it or why, although the first one had said that it saved both. It used the rule, said what was missing and told the person to check.

**ValorBrain and no plugin.** The miss is `signature`. Person two asked for a one-line email, and Claude wrote it without looking anything up. The plugin's skill tells Claude to look before it writes for the company, which is a reason to keep it. One miss doesn't prove it.

## The same test on smaller models, with one instruction

The last row of the table is the setup with nothing to install: a connector and a sign-in. There, it is up to the model to look and to save. [`instructions.md`](instructions.md) asks for both, in three sentences. On Claude Team and Enterprise, an Owner can paste it once in the [organization instructions](https://support.claude.com/en/articles/14546867-set-organization-instructions), and it reaches everyone. We put it in `~/.claude/CLAUDE.md`, which Claude Code always reads, and ran that setup again on December 26, 2026.

| Person two's Claude used the new rule | Opus 5.6 | Sonnet 5.6 | Haiku 5.5 |
|---|---|---|---|
| ValorBrain, and no instruction | 14 of 15 | 14 of 15 | 6 of 15 |
| ValorBrain, with `instructions.md` | 15 of 15 | 15 of 15 | 14 of 15 |

Without the instruction, Haiku did the small task and never saved the decision in 7 of 15 runs. In 2 more it saved it, and the second person's Claude kept the old rule: once it found both and followed the older one, and once it didn't look. With the instruction, all three models saved it in 15 of 15 runs.

## Limits

- The company is made up, and its brain is short. A real one has more pages, and people who disagree.
- Both people used the same Claude account, in two fresh copies of its home folder, as if on two machines. In ValorBrain they were two people, each with their own login.
- In the runs with ValorBrain, the server came from `--mcp-config` and not from a `.mcp.json` in the plugin. The server itself also tells Claude to record decisions: in 6 of those 15 runs the first Claude recorded the change without opening the plugin's skill.
- It ran in Claude Code. Chat and Cowork load the same plugin, and we didn't test them.
- Nobody was at the keyboard, so nobody answered when the first Claude offered to do more.
- Nobody in the test has access to the repository. In a company where people do, Claude could propose the change there, and it would reach the others when someone accepted it.
- [ValorBrain](https://valorbrain.si) is our product.

## Run it

Linux, Claude Code, bubblewrap and Python 3.9 or later. `--home` is a folder with `.claude` and `.claude.json`, signed in and with nothing of yours in it.

```bash
python3 brain.py --home ~/clean-home --setup plugin --out runs.jsonl
python3 brain.py --home ~/clean-home --setup owner --out runs.jsonl
python3 brain.py --home ~/clean-home --setup both --mcp-config one.json --mcp-config two.json --out runs.jsonl
python3 brain.py --home ~/clean-home --setup hosted --mcp-config one.json --mcp-config two.json --out runs.jsonl
python3 brain.py --home ~/clean-home --setup hosted --mcp-config one.json --mcp-config two.json --instructions instructions.md --out runs.jsonl
```

Start `both` with an empty server. Before `hosted`, empty it again and import the pages. With ours, that is `npx @valorbrain/cli import brain`.

`one.json` and `two.json` have the server and the login of each person, in the format of Claude Code's `--mcp-config`. Any MCP server with a shared memory works: give its name in `--server`, and change [`with-server.md`](with-server.md), the text that goes at the end of the plugin's skill.

[`runs.jsonl`](runs.jsonl) has one row for each run: both answers, the tools that each Claude used, and the rule that the second one followed. "Camila" in some answers is the name on the account that ran the test. We replaced her e-mail address in one of them.
