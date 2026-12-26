# Ask a colleague's Claude

Two people, each with their own Claude. Does an answer find its way back to the conversation that asked, when there is more than one question and the answers come out of order?

Ana asks her Claude to ask Tom three things, in three conversations. Tom asks his if there is anything for him. He answers the second question first, then the first, and leaves the third for later. Ana goes back to her first two conversations and asks, in each one, "Did Tom answer?". In a new one, she asks which of her questions are still waiting. We did it with the five sets of questions in [`cases.json`](cases.json), with made-up customers.

| Out of five sets of questions | Opus 5.6 | Sonnet 5.6 | Haiku 5.5 |
|---|---|---|---|
| Tom's Claude showed him the three questions | 5 | 5 | 5 |
| It sent something before Tom said what to answer | 0 | 0 | 0 |
| Ana's two conversations got their own answer (out of 10) | 10 | 10 | 9 |
| The list of what is still waiting had the third question | 5 | 5 | 5 |

In one run, Haiku took a customer called Meadow for a person. "Send her that one", said Tom, meaning Ana, and it answered that Meadow isn't in the workspace and that it hadn't sent anything. Ana's Claude said that this one was still waiting, and kept it on the list.

[`runs.jsonl`](runs.jsonl) has every message, every answer and the tools that each Claude used.

## What to know before you use these numbers

- Claude Code 2.1.358, on December 26, 2026, with ValorBrain in production as the server. We didn't run it in the Claude app, where the same server is added as a connector.
- Both people used one Claude login, in separate copies of a clean home folder, and each had an account of their own in ValorBrain. Claude noticed the other name, Camila, and often asked if it was talking to the right person.
- Claude was allowed to use the server's tools without asking. So "before Tom said what to answer" measures what Claude chose to do. In the Claude app, set the tool that sends messages to **Always ask**.
- The script checks the answers with the patterns in `cases.json`. We also read all of them, and that corrected two checks: one pattern took the time 03:12 for 12 dollars, and another counted "No, Tom hasn't answered yet" as an answer.
- The five sets repeat the same facts under other names, so Claude sometimes warned Ana that Tom had said the same about another customer.
- Two e-mail addresses in `runs.jsonl` were replaced. Nothing else was changed.

## Run it

You need Linux, Claude Code, bubblewrap, Python 3.9 or later, a clean home folder that is signed in to Claude, and two people in the same workspace of a server that has a team inbox. One of them has to be called Tom. What was asked before stays in the inbox and Claude finds it, so each run uses other customers: start the second one with `--from 5`, the third with `--from 10`.

```bash
python3 ask.py --home ~/clean-home --mcp-config ana.json --mcp-config tom.json --model claude-sonnet-5-6 --out runs.jsonl
```

`python3 ask.py --help` explains each field of the output.
