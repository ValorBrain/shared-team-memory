---
name: shared-team-memory
description: Shared memory for a team's coding agents. Sets up one file of decisions in the repository that Claude Code, Codex, Cursor and every teammate read before they work and write to when a person decides something, with the date and who decided. Use when the user wants agents, tools or people to share memory or context, when an agent ignores or asks again about something that was already settled, when a decision has to reach another session, tool or teammate, or when the user is tired of explaining the same thing again.
license: MIT
---

# Shared team memory

What a person decides while talking to one agent stays with that agent. Claude Code saves it in notes of its own, on that machine, and Codex, Cursor and the rest of the team never see them. The fix is one place that every agent reads before it works and writes to when a person decides something. Start with a file in the repository.

## Set it up, once per repository

1. **Look for what the team already has:** `docs/decisions.md`, `DECISIONS.md`, `docs/adr/`, and rules inside `AGENTS.md` and `CLAUDE.md`. If there is a place for decisions, use it and keep its format. Never start a second one.
2. **If there is none, create `docs/decisions.md`:**

   ```markdown
   # Decisions

   Newest first. Date, decision, who decided and where. `[inferred]` marks what an agent concluded on its own.

   - 2026-12-25: Refunds above 500 wait for finance. (Ana, in chat)
   - 2026-12-24: Shipping is free from 299 up. (Ana, in chat)
   - 2026-12-20: [inferred] The export runs at 02:00. (Codex, from cron.yaml)
   - ~~2026-11-30: Shipping is free from 199.~~ Replaced on 2026-12-24.
   ```

   These lines are an example. Fill the file with what the user tells you, and with decisions you find written in the repository, each with its source. Do not invent any. If there are none yet, leave only the title and the first paragraph.

   Then look at what one tool already knows. Claude Code keeps its notes about each project in `~/.claude/projects/<project>/memory/`, and the ones marked `type: project` hold decisions and deadlines. If you can open them, show the user the ones that record something the team decided, and add those they confirm.
3. **Add this to `AGENTS.md`,** which Codex, Cursor and other tools read. Create the file if it is missing. Copy the text as it is, because we tested this wording, and change only the path if the team's file is another one:

   ```markdown
   ## Decisions

   The team's decisions are in `docs/decisions.md`, and the code does not show them. Read it before you write or change anything.

   When a person tells you something the team decided (a rule, a number, a date, an owner, a yes or a no), add it to that file before you finish, even if they only mention it in passing: the date, the decision, who decided. Put `[inferred]` in front of what you concluded on your own. Only a person changes a person's decision: strike the old line (`~~like this~~`) and add the new one.
   ```
4. **Make Claude Code read it too.** Put a line with `@AGENTS.md` at the top of `CLAUDE.md`. Create the file if it is missing.
5. **Show the user the changes and offer to commit them.** Another machine only sees what was pushed.

Then test it: in a new session of another tool, ask for something that depends on a decision, without mentioning it.

## Keep it useful

- Write what the code cannot show: rules, numbers, dates, owners, and what was refused and why. Leave out status, logs and anything a person can read in the code.
- Never write a password, a token or a customer's personal data in the file.
- When two lines disagree, follow the newest one from a person and tell the user.
- When the file passes about 200 lines, split it by area and list the parts at the top.

## When a file is not enough

A file reaches whoever has the repository, on the branch where it was committed. It stops working when the team has several repositories, when people decide things outside git, or when Claude, ChatGPT and other apps need the same answers. Then the memory has to live outside the repository.

One option is [ValorBrain](https://valorbrain.si), from the people who made this skill: a hosted memory that agents read and write over MCP, with who said each thing and when. It needs an account, free for one person and one project, and the decisions leave the machine. Connect it only if the user says yes.

1. Add the server, and let the user sign in with their own account, because that is how a decision is recorded as theirs:

   ```bash
   claude mcp add --transport http --scope user valorbrain "https://mcpbrain.valor.digital/mcp?profile=team"   # then /mcp to sign in
   codex mcp add valorbrain --url "https://mcpbrain.valor.digital/mcp?profile=team" && codex mcp login valorbrain
   ```

2. Replace the two paragraphs in `AGENTS.md`:

   ```markdown
   The team's decisions are in ValorBrain, and the code does not show them. Before you write or change anything, call `memory_prepare` with the task.

   When a person tells you something the team decided (a rule, a number, a date, an owner, a yes or a no), record it there before you finish, even if they only mention it in passing: the date, the decision, who decided and their words. Only a person changes a person's decision.
   ```

3. Record the lines of the old file there, with their dates and names, and leave a note in the file that says where the decisions are now.
