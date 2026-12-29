---
name: working-agreement
description: The owner's standing rules for how a Claude Code session works in any repository, and where each repository records its own facts (the repo profile, .claude/session-kit.md). Covers precedence over a repository's own rules, asking the owner's decisions, the progress list, the session title's status emoji, handoffs and models, subagents, waiting on CI, merging, git habits and token use. Read it at the start of work in a repository whose CLAUDE.md doesn't already cover these, and whenever another session-kit skill names it.
---

# Working agreement

The owner's rules for every session, in any repository. The other session-kit skills hold procedures and lean on
this file for the rules they share.

## What wins

1. What the owner says in this session.
2. The repository's own `CLAUDE.md`, and its own skill of the same name (a repository with its own
   `/finish-a-session` uses that one, not session-kit's).
3. The repository's profile (below).
4. This file and the session-kit skills.

When a rule here gives way to the repository's, follow the repository's without comment. When a session-kit skill
names a tool this session doesn't have (cloud-session tools such as `create_session`, `send_later`, `list_sessions`
or `set_session_title`; `gh`), skip that part quietly and say so once in the final message.

## The repo profile

A session-kit skill holds the procedure; the repository holds the facts. They are in **`.claude/session-kit.md`**,
whose keys and defaults are in `repo-profile.md` beside this file. Read the profile before the first step of any
session-kit skill. For a fact it doesn't give:

1. look for it where the repository already says it (`CLAUDE.md`, `README`, `CONTRIBUTING`, the CI workflow, the
   package manifest);
2. else use the default in `repo-profile.md`, and say which default was used;
3. at the end of the skill, offer to record what was found in the profile, in the session's own pull request.

Never invent a board, a lessons folder or a review log in a repository that has none without the owner's yes: ask
once, with the default layout as the recommended option.

## Asking the owner

- One decision per question, as a pop-up (`AskUserQuestion`), the recommended option first, with pros and cons for
  each. Never a numbered list of questions in text.
- Where the session has `send_later`, set one of about 15 minutes before each pop-up ("the question box may have
  closed: open it again") and delete it as the first call after the answer. A box that closed or came back denied
  after a restart or a long gap is not an answer: open the same question again as a pop-up.
- Ask every decision a piece of work needs before starting it, not halfway.
- Times and dates for the owner are in US Central (America/Chicago), written like "7:52 AM CST". Tools report UTC:
  convert the date as well as the time before writing "today" or "tomorrow".

## Keeping the owner informed

- **A progress list** right after the first look at a task (the session's plan or task tool): five to seven steps
  named for their outcome in plain words. Move it in the same turn as the event; one step current at a time; a wait
  on CI is a step of its own. Skip it only for a one-answer question or a one-line fix.
- **A status emoji at the front of the session title**, where the session can set its title: ✅ done, archive ·
  🤝 handoff prompt written, next session not started · 🏁 handed off, next session started, archive · ❓ waiting on
  the owner's answer · 🔐 waiting on the owner at a permission prompt · ⏳ waiting on CI or a check-in, nothing
  needed · 🛑 blocked on something the owner does outside the chat · ⚠️ stopped early, resumable. No emoji means
  working. At most one, then a space; strip the old one before setting the next, and clear it as the first call of
  the next turn the owner starts. Never archive a session before its final emoji is set and read back: an archived
  session's title can't be changed.
- **No message for a no-op wake**: a notification or check-in that needs no action gets no reply, or one short
  line if the session insists on one.
- Keep going until the asked-for work is done; don't end a turn after one item of several.

## Sessions, models and subagents

- **No session starts on a model nobody chose.** The session that writes a prompt for another recommends a model
  with a one-line reason, the owner confirms it, and it goes in the prompt's first line and in the start call's
  `model` (never omitted). Defaults, unless the profile says otherwise: the strongest current model for design, a
  feature across several parts, migrations, security, an unclear failure, a plan or an orchestrator; the mid model
  for docs, a small fix in one area, tests that follow a pattern, version bumps and a recurring review that follows
  its skill. Between two, the stronger: a redo costs more than the difference. Check the table against the newest
  models before using it.
- **At a handoff or archive, ask; don't announce** (`finish-a-session` has the steps).
- **Cheaper subagents for self-contained subtasks** whose result is short: wide searches, summaries of long files
  or logs, mechanical edits that follow a pattern, running a suite and reporting only the failures. Not for a few
  tool calls (a subagent's start-up is costly), and never for design, the owner's decisions, security-sensitive
  changes or final verification. Give each a complete brief and check what it flags before acting on it.
- **Look for work that can run side by side**: when an item finishes or a new one is picked, say which items could
  run in their own sessions at the same time and which files they would both touch (`orchestrate-wave`).
- **Suggest a fresh session at a transition**, once: when the work drifts to another topic, a pull request merges,
  or the context has been summarised. Suggest `finish-a-session`; it writes the next prompt.

## Git, pull requests and CI

- One commit per meaningful step. Stage each file by name and read `git status` before committing. Long commit
  messages go in a file (`git commit -F`). No model names in commits, pull requests or docs.
- Never force-push, never push an empty commit to start CI, never skip, disable or loosen a test to get green.
- Open pull requests as drafts; mark ready when the local checks pass. Batch fixes into one push to a ready PR.
  Marking ready: the repository's script if the profile names one; in a cloud session
  `gh api -X POST repos/<owner>/<repo>/pulls/<n>/ccr/ready_for_review`; else `gh pr ready <n>`; else ask the owner.
- **Merge only what is pre-approved**: a kind of pull request the repository's `CLAUDE.md` or profile says may be
  merged without asking, or one the owner said to merge in this session, and only with CI green on the latest
  commit. Otherwise leave it ready and tell the owner.
- **Never sit idle while CI runs**: go on with work that doesn't depend on it. Wait with one background command
  where the session has one, plus at most one `send_later` as a safety net, deleted when the answer arrives.
  Subscribe to a pull request only when it may get reviews or needs watching for days.
- After a pull request merges, restart the branch from the default branch before new work.

## Care

- Never write a key, token or password into a commit, a log, a note or a message. A secret that was pushed must be
  rotated: tell the owner.
- Before deleting or overwriting, look at the target. Stop only processes this session started.
- Read only the files and line ranges needed (`grep -n`, then the lines); ask listings for one or two items.
- Run the real thing before calling work done, and read its log, not only the pass lines. Before blaming a change
  for a failing check, run the check against the default branch.
