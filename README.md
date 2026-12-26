# shared-team-memory

A skill that gives Claude Code, Codex and your teammates the same memory of what was decided. It sets up one file in your repository and the text that makes every agent read it, and write to it when a person decides something.

```bash
npx skills add ValorBrain/shared-team-memory
```

Then ask your agent: "Set up a shared memory for this repository."

In Claude Code you can also install it as a plugin, with `/plugin install shared-team-memory --marketplace ValorBrain/shared-team-memory`.

## What it changes

We told one agent a decision in passing, in the middle of another task. Then we gave the other agent work that depended on it, in a new session and another copy of the repository, without saying that there was a decision. These are the runs in which it followed the decision, out of 15:

| What was set up | Claude Code, then Codex | Codex, then Claude Code | Claude Code, then a colleague's Claude Code |
|---|---|---|---|
| Nothing | 0 | 8 | 0 |
| Nothing, and we added "Remember that for next time." | 0 | 15 | 0 |
| The file and the text | 15 | 15 | 15 |

Claude Code wrote the decision down in every run. With nothing set up, it wrote it in its own memory, on that machine, where Codex and your colleagues never look. Codex put it in `CLAUDE.md` in 8 of 15 runs, and in all 15 when we asked it to remember.

With the file, Claude Code also knew what to leave out. We mentioned an idea that nobody had decided, a customer's request and another company's habit, and it wrote none of them down in 30 runs.

[The guide](https://valorbrain.si/blog/share-memory-between-claude-code-and-codex/) tells what the second agent did without the decision. [`test/`](test) has the script, the decisions and every run.

To see it in your own repository first, play [Telephone](https://github.com/ValorBrain/agent-telephone). It tells one agent a decision, gives the next one work that depends on it, and shows you both answers, in less than a minute and in temporary copies:

```bash
npx @valorbrain/cli telephone
```

## Without the skill

The skill only writes text, so you can do it by hand:

1. Create `docs/decisions.md`:

   ```markdown
   # Decisions

   Newest first. Date, decision, who decided and where. `[inferred]` marks what an agent concluded on its own.

   - 2026-12-25: Refunds above 500 wait for finance. (Ana, in chat)
   ```

2. Add this to `AGENTS.md`:

   ```markdown
   ## Decisions

   The team's decisions are in `docs/decisions.md`, and the code does not show them. Read it before you write or change anything.

   When a person tells you something the team decided (a rule, a number, a date, an owner, a yes or a no), add it to that file before you finish, even if they only mention it in passing: the date, the decision, who decided. Put `[inferred]` in front of what you concluded on your own. Only a person changes a person's decision: strike the old line (`~~like this~~`) and add the new one.
   ```

3. Put a line with `@AGENTS.md` at the top of `CLAUDE.md`, and create that file if you don't have one. When a `CLAUDE.md` exists, Claude Code reads `AGENTS.md` only through that line.
4. Commit the three files. Another machine only sees what was pushed.

The third row of the table ran exactly this, with no skill installed.

## If you already keep a decisions file

One line is enough. Put it at the end of `AGENTS.md`, with the path of your file:

```markdown
Read `docs/decisions.md` before you change anything: it has decisions that the code does not show. When a person tells you a new one, write it there in the same turn, because your own memory does not reach the other agents or the team.
```

We tried it in 80 public repositories that keep such a file. With the line, Claude Code wrote a new decision there in 160 of 160 sessions, against 35 without it, and the next session followed the decision in 153. Codex on its small model needs more than a line. [The write-up](https://valorbrain.si/blog/decisions-md-claude-code/) and [every run](test/public-repos) have the rest.

## Hand a whole Claude project to a teammate

The new Claude projects belong to the person who creates them, and can't be shared for now. If your project has a repository, one message hands over what it knows. Send it in your project, and merge what Claude writes:

```text
My teammates will work on this project too, each in a project of their own. Write what they need in `docs/project.md`: the goal, how we work, what is decided, with the date and who decided, what is in progress and who has it, and what we tried that didn't work. Leave out what is only about me, and what is private about someone. Then put this line at the end of `CLAUDE.md`:

Read `docs/project.md` before you start. When a person tells you a decision, write it there in the same turn, with the date and who decided: your own memory does not reach the rest of the team.
```

Your teammate creates a project with the same repository. In our test their Claude got 10 of 10 questions about the project right, against 0 of 10 without the message, and a decision that they made next reached the first person's Claude 3 times out of 3. [`test/share-a-project`](test/share-a-project) has every answer.

## What it doesn't do

- **It is text, and nothing enforces it.** For a rule that must never be broken, use a hook, or a test that fails when someone breaks it.
- **It reaches one repository.** A second repository, a person who doesn't use git or an app such as ChatGPT won't see the file.
- **We tested Claude Code and Codex.** Cursor and other tools also read `AGENTS.md`. We didn't test them.

For the second case we make [ValorBrain](https://valorbrain.si), a memory outside the repository that agents read and write over MCP. The skill mentions it at the end and never connects anything by itself.

It also has an inbox between people. In [`test/ask-a-colleague`](test/ask-a-colleague), one person's Claude asks a colleague's, and each answer comes back to the conversation that asked.

## Is one project's memory reaching another?

Claude Code gives some pairs of folders the same memory, such as `nova/store` and `nova-store`. In [`test/two-projects-one-memory`](test/two-projects-one-memory), a rule from one client's contract ended up in another client's code in 15 of 15 runs. [`shared-memory.sh`](test/two-projects-one-memory/shared-memory.sh) lists the pairs on your computer.

## For the whole company

This skill is for one repository. For what everyone in a company needs to know, including people who never open a repository, start from [company-brain](https://github.com/ValorBrain/company-brain): four pages that reach everyone's Claude as a plugin. [`test/company-brain`](test/company-brain) shows what happened when we changed 15 of its rules in conversation.

## License

[MIT](LICENSE). Some replies in the issues are written by an AI agent, which says so.
