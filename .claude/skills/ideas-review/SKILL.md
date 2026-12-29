---
name: ideas-review
description: The ideas review that repeats. Takes one topic in turn from a table of the product's own parts and concerns (kept in the review's log; proposed for the owner to confirm on the first run), looks at the product as it is today, brings the owner a few ranked ideas, and adds only the ones they pick to the backlog. Keeps a log of whose turn it is and what the owner said to each idea, so nothing declined comes back as new. Markdown only. Use when a scheduled ideas review fires, or when the owner asks for ideas, for a topic by name, or what could be better in one part of the product.
argument-hint: "[a topic's number or name]  (none = the next topic in turn)"
---

# Ideas review

Arguments, if any: $ARGUMENTS

Read `working-agreement` and the repository's profile (`.claude/session-kit.md`) first; the repository's `CLAUDE.md` wins over this skill.

The topic table, whose turn it is and what the owner said to each idea are in the profile's *Ideas review* log
(default `docs/research/ideas-review.md`): *Topics*, a *Next topic* line, a *Log* table (date · topic · outcome) and
*Reports*, newest first. This file holds only the procedure.

## Ground rules

- **Markdown only.** No code, no mock-ups inside the product, no versions.
- **The owner picks.** Nothing reaches the backlog without their yes in this session.
- **Look before suggesting.** Every idea names what the product does today, seen in this run on the screen, at the
  command line or in the code. Something that already exists, is planned, or was declined isn't an idea.
- **Few and good:** three to six ideas, ranked. With fewer than three worth having, bring fewer and say so.
- **Removing counts.** An idea that takes away a setting, a step or a screen is worth as much as one that adds.
- **Everyone who uses it in mind** (the profile's *What it is, and who uses it*): the least practised and the least
  able among them, beside whoever set it up.
- Not this review's job: competitors and the backlog's order (`feature-review`), accessibility and visual faults
  (`ui-review`), security (`security-check`). A fault found on the way gets one line under *Noticed* in the report.

## Topics

The table lives in the log, not here, because it is the product's own:

| # | Topic | Ask of the product | Start in |
|---|---|---|---|
| n | a part of the product, or a concern across it | two or three questions that find what is missing, clumsy or no longer needed | the plans, code folders and guide sections to open first |

**First run, or a log with no table:** read the README, the user guide and the top-level layout of the code, then
propose five to eight topics and ask the owner to confirm them (one question; *Take these* first, *Change them: I'll
say how*). Draw them from:

- **each surface people meet** (an app per device, a site, a command line, an API), one topic each, or two for the
  one that carries most of the use: *worth coming back to* and *easier and more capable*. Can a newcomer use it
  unaided? Count the steps for the five most common jobs. What must people remember? What is missing here?
- **settings and configuration:** can each be found, understood and undone? Which could be merged, moved to where it
  is used, or removed?
- **defaults and assumptions:** for each default, who is it right for, and what happens to someone who never
  changes it? What does the product assume about its users, their time, language, devices or abilities?
- **feel** (where there is something to see): where does something happen and nothing shows it? Finishing, arriving
  and leaving, waiting, an empty screen, a first time. List what exists first; any motion must mean something, never
  hold the data back, and fall to something plain under *reduce motion*. Calming an effect that became noise counts.
- **anything else**, always last: setting up, trust, privacy, upkeep, a feature no longer worth its keep; start in
  the log's *Noticed* lines.

Write the confirmed table and `Next topic: 1` into the log (ask before creating the log: `working-agreement` → *The
repo profile*). A topic the owner adds later goes before *Anything else*; what they rule out for a topic stays in its row.

## Step 1: set up

1. Work on the session's branch, restarted from the default branch.
2. Look for an open pull request whose title starts `Ideas:`
   (`gh api 'repos/<owner>/<repo>/pulls?state=open&per_page=30' --jq '.[] | "\(.number) \(.title)"'`). If there is
   one, its questions are still unanswered: don't write a second report. Continue that one from step 4 on its
   branch, so reviews never pile up.
3. Choose the topic: the argument if there is one, else *Next topic* in the log. Read the log's earlier answers for it.

## Step 2: look

1. Run the product (the profile's *How to run it locally*, else the README) and look at the topic's own surfaces as
   their users meet them: each screen at the sizes it is used at (the smallest phone width and a wide window, for a
   web app), screenshots at scale 1; a command line by running its common jobs from a clean start. A topic about
   defaults or assumptions may need only the code and the guide. If it can't be run here, say so and work from the
   code and the guide.
2. `grep` the backlog, the in-flight and done records and the log for the topic's words, so nothing planned, built
   or declined comes back as new. A declined idea returns only if something changed: say what.
3. Search the web only when an idea depends on a fact from outside, such as what a platform can do.

## Step 3: write the report

Add a section at the top of the log's *Reports*, and keep the newest twelve. For each idea: **what someone would see
or do**, what happens today, who it helps, size (S, M, L), what it needs or risks, and whether a picture can carry
it. Rank by how much its users would notice for the effort, and say which one you would do first and why. Then
*Noticed*, if there is anything.

Commit, push, and open a **draft** pull request titled `Ideas: <topic>`; unsubscribe from it if creating it
subscribed the session.

## Step 4: ask the owner

One question per call (`working-agreement` → *Asking the owner*). Put each idea in plain words in the question
itself: the owner may see only the dialog.

1. "Which of these should go on the backlog?" Multi-select, up to four ideas a call, the best first.
2. Only when an idea picked can't be written down without it: one question to settle that.

## Step 5: file and finish

1. Each idea picked gets an ID by the profile's *Item IDs* (the repository's script if it names one; else the lowest
   number used neither on the default branch nor on a claim branch; an issue, where the backlog is issues) and one
   backlog line, in the section where it fits. Two or more that belong together get a short plan (the profile's
   *Plans*) listing what is still to settle. They still need an approved design before anything is built.
2. In the log: the owner's answer beside each idea (*picked <ID>*, *not now*, *declined*), a row in *Log*, and *Next
   topic* moved on by one (the last goes back to 1; a topic asked for by name doesn't change whose turn it is).
   Update the review's last-run date wherever the backlog keeps one.
3. Commit and push; mark the pull request ready and merge it as `working-agreement` → *Git, pull requests and CI*
   and the profile's *How to merge* say, if Markdown-only pull requests are pre-approved there; else leave it ready
   and tell the owner. Release any IDs claimed.
4. Last message, five lines or fewer: the topic, what was filed, and the next run's topic.

**No answer:** leave the draft open and stop. The next run picks it up in step 1.
