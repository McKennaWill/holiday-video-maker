---
name: process-review
description: The process review that repeats. Looks at how the Claude Code sessions themselves worked in a repository since the last run against four goals (coordination between sessions, speed, token use, CI minutes), from the lessons sessions wrote down, the backlog's process rows, the CI-minutes record and the notes of sessions run side by side; checks whether earlier changes worked, prunes stale and duplicate lessons, and proposes one to three changes for the owner to pick. Markdown only. Use when a scheduled process review fires, or when the owner asks how sessions could run smoother, cheaper or faster, or for a process review.
argument-hint: "[a goal: coordination, speed, tokens or minutes]  (none = all four)"
---

# Process review

Arguments, if any: $ARGUMENTS

Sessions write down what they find at their end (`finish-a-session`, its look-back steps); this review reads it all
at once, so a cost that ten sessions each paid once is seen as one cost paid ten times.

Read `working-agreement` and the repository's profile (`.claude/session-kit.md`) first; the repository's `CLAUDE.md` wins over this skill.

The log, the numbers from earlier runs and what the owner said to each proposal are in the profile's *Process
review* log (default `docs/research/process-review.md`: *Reports*, newest first, and a *Log* table, one row per
run). With no log yet, ask the owner once whether to create it (`working-agreement` → *The repo profile*); if no,
the report goes in the final message only.

## Ground rules

- **Markdown only.** Never CI, code, scripts or the session's settings files: those are proposals. Small fixes to a
  skill's step, a lesson or a doc are made in the review's own pull request.
- **The owner picks.** A proposal is a *proposed* row among the backlog's process rows until they give it a place.
- **Evidence with a number**: runs, minutes, tokens, hours waited, how many items met it. No number, no proposal.
- **Few and good:** one to three proposals, ranked by what they save for the effort. Removing a rule, a step or a
  check that no longer earns its cost counts as much as adding one.
- **Don't do another review's job.** If something else measures CI minutes, read its newest record; don't run it
  again. `stuck-work-sweep` finds stuck work; `security-check` covers security. This review joins what they found.
- **Cheap to run** (it reviews token use, so it shouldn't waste them): `grep -n` and `git log --stat`, never a lessons
  file whole; one subagent on a simpler model for the reading in step 2, with the brief there.

## Where the inputs are

Each from the profile; where it is silent, from what the repository has; where there is nothing, write "no record"
in that cell of the table rather than guess, and count the missing record as a possible proposal.

- **Lessons** (*Lessons*; else `docs/lessons/`, else the look-back notes in merged pull requests) and the **rule
  book** (*Rules every session needs*; else `CLAUDE.md`).
- **Process rows**: the backlog's section on how sessions work; else issues with a process label, else the last
  report's proposals. The **done log** (*Done log*; else merged pull requests).
- **Side-by-side notes**: the lessons on waves and `orchestrate-wave`'s reports. **Claims** (*Claims*; else draft
  pull requests and branches with no commit for over a day).
- **CI minutes**: a minutes log or script the profile names under *CI*; else the Actions API (step 2.6).

## Step 1: set up

1. Work on the session's branch, restarted from the default branch. Check nobody holds this review (*Claims*).
2. Look for an open pull request whose title starts `Process review` (or the profile's prefix for it):
   `gh api 'repos/<owner>/<repo>/pulls?state=open&per_page=30' --jq '.[] | "\(.number) \(.title)"'`. If there is
   one, continue it from step 5; don't write a second report.
3. Read the log's last row for the date of the last run (`<since>`) and its numbers. First run: `<since>` is a month
   ago, and with nothing to compare against, compare the period's two halves.

## Step 2: gather

Give a subagent (the mid model) items 1 to 4 with this file's step 2 and the inputs as its brief, and ask for the
table in step 3 filled in with file and line for each claim, under 60 lines. Check what it flags before using it.

1. **What sessions wrote down.**
   `git log --since=<since> --stat --format='%h %ad %s' --date=short -- <lessons> <rule book> .claude/skills` for what
   changed, then the diffs of the lessons added. Group them by goal. Note every lesson or process row that names
   **two or more items or pull requests**: it has cost more than once.
2. **The process rows**: each one's goal, age and status. For those built since the last run (find them in the done
   log), look for the cost they were meant to remove in the lessons and side-by-side notes written after they merged.
3. **Coordination:** the side-by-side notes changed since `<since>`; claims older than a day; what
   `stuck-work-sweep` found, if the owner or the backlog mentions any; merges of the default branch into a branch
   (`git log --since=<since> --merges --oneline origin/<default> | grep -c "Merge.*<default>"` is a rough count; set
   it against the number of merged pull requests).
4. **Speed:** pull requests merged since `<since>` and how many were Markdown-only follow-ups to a session's own
   merged pull request; waits on the owner named in
   lessons and notes (a closed question box, a permission prompt); steps lessons say were done twice.
5. **Tokens** (in the main session, it is one command): `wc -c` of the files sessions always read, against the last
   run's numbers: the rule book (every session and every child of a wave reads it), the in-flight file, the backlog,
   each lessons file, each `SKILL.md` under `.claude/skills/`. Then the token lessons from item 1.
6. **CI minutes:** the newest row of the minutes record. If there is none for this period, say so in the report and
   take only totals: the repository's script if the profile names one (in the background if it is slow), else
   `gh api 'repos/<owner>/<repo>/actions/runs?created=>=<since>&per_page=100' --jq '.workflow_runs[] | [.head_branch, .event, .conclusion, .run_started_at, .updated_at] | @tsv'`
   for runs per branch and rough durations (billing rounds each job up to the minute, so these understate it).
   Where minutes aren't limited, report run counts and wait time.

## Step 3: judge

Fill in one table, which becomes the report:

| Goal | Measure, now and last run | What cost most (evidence) | Did earlier changes work? |
|---|---|---|---|
| Coordination | collisions, extra merges of the default branch, stale claims, no-op wakes | | |
| Speed | merged pull requests, follow-up pull requests, hours waited on the owner | | |
| Tokens | bytes of the always-read files, the largest outputs lessons name | | |
| CI minutes | billed and worked, runs per pull request branch | | |

With a goal as the argument, fill in that row only. Then look across the rows for:

- **Repeats:** a cause met by two or more items. A lesson that didn't stop it needs something stronger than words:
  a script, a check, a skill step that does it.
- **Rules nobody needs any more:** a lesson about a tool, a file or a limit that has gone; a skill step every run
  skips; a rule in the rule book with an expired date ("delete this one then").
- **Side-by-side and single sessions out of step:** compare what guides a wave (`orchestrate-wave` or the
  repository's own: its rules, the child's brief, its closing steps) with what guides one session
  (`finish-a-session` or the repository's own, the rule book, the lessons on waves), topic by topic:
  claims and item IDs and their release; who edits the backlog; change notes and the user guide; what a child
  reports against what a single session's look-back asks; where each kind of lesson lands; marking ready, merging,
  waiting on CI; the model of a new session; the limits on work in flight; merging the default branch before the
  checks; titles, the progress list and archiving. Start from what changed in either since
  `<since>` (`git log --since=<since> -p -- <those files>`): a rule changed on one side only is the likeliest fault.
  A contradiction between two of the owner's rules is a question for step 6, not a fix; a gap or a stale line is
  fixed in step 4, in the repository's own files only: a fault in a session-kit skill is a proposal.
- **Capture that isn't happening:** sample five pull requests merged since `<since>` by sessions that ran
  `finish-a-session`. Did each leave a lesson, a process row or "no process findings"? A small session's short answer
  ("nothing cost more than ten minutes or was done twice") is a full answer: look at whether it was true (a second CI
  run, a repeated batch of checks). If most left nothing, the fault is in the look-back step: propose its fix first.

## Step 4: tidy, in this pull request

- Merge duplicate lessons, drop stale ones, move one that sits in the wrong topic file. Keep each to one or two lines.
- Merge process rows with the same cause; mark one that a merged item has answered as done by it and remove it.
- If the rule book grew by more than 2 KB since the last run, say which lines could move to a lessons file. Moving
  them is a proposal: it is every session's rule book.
- A wrong or unclear step in one of the repository's skills that cost a session something: fix the step.

## Step 5: report and propose

1. Add a section at the top of the log's *Reports* (keep the newest six; git keeps the rest): the table, the repeats,
   what was tidied, and the one to three proposals. Each proposal: what would change, the goal, the evidence and its
   number, an estimate of what it saves, size (S, M, L), and what it risks. Say which you would do first and why.
2. Each proposal gets a row among the process rows, marked *proposed*, with an ID by the profile's *Item IDs* (its
   script if it names one; else the lowest number used on neither the default branch nor a claim branch), unless a
   row for it exists: then add the evidence to that row. A proposal only the owner can carry out goes with the
   owner's actions. With no backlog, the report's list is the record.
3. Add a row to the log's *Log* with the numbers a later run compares against (bytes of the always-read files, pull
   requests merged and follow-ups, minutes, the proposals), and set the review's last-run date where the backlog
   keeps one.
4. Commit, push, and open a **draft** pull request titled `Process review, <month>`; unsubscribe from it if creating
   it subscribed the session. Mark it ready and merge it by the profile's *How to merge* if Markdown-only pull
   requests are pre-approved (`working-agreement` → *Git, pull requests and CI*); else leave it ready and tell the
   owner. Release any IDs claimed.

## Step 6: ask the owner

One question per call (`working-agreement` → *Asking the owner*), each proposal in plain words in the question
itself, the recommended answer first: *Put it next* (say where) · *Keep it proposed* · *Drop it*. Write each answer
beside the proposal in the log and move or remove the row, in a second Markdown-only pull request or the next
session's first.

**No answer:** the rows stay *proposed* and the report is merged or waiting in its pull request; stop. The next run
asks again about any proposal still unanswered, once, before its own.

Last message, six lines or fewer: one line per goal, what was tidied, and the proposals with their IDs.

## Set-up: the scheduled task

How often is the profile's (default monthly, a few days after whatever records CI minutes). A new session each run,
on the strongest current model once the owner confirms it (judging which cost is worth a change is the job; the
reading goes to a cheaper subagent). A task made by a session may carry no repository: ask the owner to add it in
the task's settings. Prompt:

```text
Run the process review in this repository: read CLAUDE.md, then run the /process-review skill and follow it step by
step. Markdown only. If the Skill tool answers "Unknown skill", say so and stop.
```
