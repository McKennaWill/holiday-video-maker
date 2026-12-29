---
name: feature-review
description: The feature review that repeats. Compares what the product has shipped (last 1 and 3 months) and still has to build against the competitors in the repository's comparison document, brings the product's own column of the comparison up to date, runs a light news check on the competitors, re-reviews them in full every 3 months or when asked, flags blocked and stale backlog items, asks the owner one question about life with the product, and proposes a new backlog order for the owner to decide. On a first run with no comparison it asks the owner who the competitors are and builds one. Docs only. Use when a scheduled feature review fires, or when the owner asks for a feature review, a competitor re-review or help re-prioritising the backlog.
argument-hint: "[full]  (full = re-review the competitors now, whatever the date)"
---

# Feature review

Arguments, if any: $ARGUMENTS

Read `working-agreement` and the repository's profile (`.claude/session-kit.md`) first; the repository's `CLAUDE.md` wins over this skill.

The data lives in the repository, not here: the comparison (the profile's *Feature review* → comparison, default
`docs/research/competitor-comparison.md`), shipped work in the *Done log*, what's left in the *Backlog*, and this
review's log and reports in the *Feature review* log (default `docs/research/feature-review.md`: a **Last full
re-review** line, a *Log* table of date · light or full · outcome, and *Reports*, newest first). This file holds
only the procedure.

## Ground rules

- **Docs only.** The review changes Markdown and nothing else: no code, no CI, no versions.
- **The owner decides the order.** Write a *proposed* order and the reason for each move. Change the backlog's order,
  add or drop an item, or change a *Decision* cell in the comparison only after the owner says yes to it in this
  session (step 8). Facts can change without asking: our *Us* column, a competitor cell with a source, the
  checkpoint line.
- **Trust levels in the comparison:** "?" means *not found*, not *absent*; "(V)" means only the vendor says so; "†"
  means never checked. Every changed competitor cell gets a source added to the *Sources* section. Prices conflict
  between sellers, so treat them as a guide.
- **Spend little.** Read only what a step needs: the done log's headings in the time window, not the whole file. Web
  research goes to subagents on the mid model with a fixed list of products and a line limit (a research subagent
  costs about as much as a long turn, so one per step, not one per product). Use the plainest search mode first and
  a deeper one only for a cell it couldn't settle. Many vendor sites and help centres can't be fetched from a
  session: search restricted to the vendor's domain instead of fetching, and after one failed fetch don't try that
  host again.

## The comparison document

It has, in this order: a checkpoint line ("Full re-review <date>. Our column checked on <date>, <default branch> at
PR #n"); the trust note and a legend (✅ has it · ◐ partly · ❌ doesn't · ? not found · n/a); **The products at a
glance** (what each is, price, subscription, main complaints); **Other products the list missed**; the **feature
comparison**, in numbered sections of numbered rows (`3.5`), one column per competitor, then *Us*, *Decision* (the
owner's: **Now**, **Later**, **Gap OK**) and *Plan*; **Where we're ahead**; **Gaps, with a suggested starting
point**; **Sources**. A competitor of another kind (one that sets the bar for a single part of the product) gets a
section of its own.

**First run, with no comparison:** ask the owner who the competitors are, before any research (one question: name
two or three you found from the README and one search as the recommended option, with *I'll name them* beside it),
and whether to create the comparison and the log at the default paths (`working-agreement` → *The repo profile*).
Then build it: the rows from the product's own features (the user guide, the README) plus what the competitors sell
that it lacks, the competitor cells by step 5's subagents, *Decision* empty for the owner. That run is a full one;
its step 8 asks the owner to fill in *Decision* for the rows where we lack what most competitors have.

## Step 1: set up

1. `git fetch origin <default branch>` and work on the session's branch, restarted from it.
2. Look for an unfinished earlier run: an open pull request whose title starts `Feature review`
   (`gh api 'repos/<owner>/<repo>/pulls?state=open&per_page=30' --jq '.[] | "\(.number) \(.title)"'`).
   If there is one, tell the owner and ask whether to finish it or replace it. Don't run two reviews side by side.
3. Read the log: its **Log** and the **Last full re-review** line. Today's run is **full** if the argument is `full`,
   if the last full re-review was 90 or more days ago, or if the last run's news check said *re-review soon*.
   Otherwise it is **light**. Say which, and why, in one line.
4. Read what is being built right now (the profile's *In flight*; else open pull requests), so the proposal doesn't
   move it.

## Step 2: what we shipped (last 1 and 3 months)

1. List what closed, by date, from the done log (its dated headings; else
   `gh api 'repos/<owner>/<repo>/pulls?state=closed&sort=updated&direction=desc&per_page=100' --jq '.[] | select(.merged_at) | "\(.merged_at[:10]) #\(.number) \(.title)"'`,
   leaving out docs, tests and chores). Keep those within 90 days of today and mark which are within 30 days.
2. For each item, find its comparison rows: `grep -n` its ID in the comparison, then the feature's words if the ID
   isn't there. Read the close-out's lines only when the heading doesn't say enough.
3. Write two short lists for the report, **Last month** and **Months 2–3**. Each line gives the date, the ID, the
   title, the comparison rows it moved (or "no row") and the pull request. Then add one count: how many *Now* and
   *Later* rows closed in the 90 days.

## Step 3: bring our column up to date (every run)

For each row whose *Us* cell no longer matches what shipped:

- Update the *Us* cell (✅ ◐ ❌, then a few words on what we have).
- In *Plan*, write `done <date> (<ID>, PR #n)`. Leave the *Decision* cell as the owner wrote it.
- If a shipped item has no row but competitors sell the feature, add a row in its section, number it next in that
  section, mark the competitors "?" unless the research already says, and list it in the report as *new row*.
- Update **Where we're ahead** and **Gaps** when a gap closed: strike it through with the date, don't delete it.
- Update the checkpoint line: "Our column checked on <date> (<default branch> at PR #n)".

## Step 4: news check (every run, light)

One subagent on the mid model, with this brief written out in full, the names filled in from the comparison (every
product in *at a glance*, *Other products the list missed* and the sections of their own):

> For each of these products: <list>. Run one or two web searches each for news from <date of last run> to today:
> new features, new versions or devices, price or subscription changes, products discontinued. For <products with a
> section of their own>, read their release notes or blog for what the section covers. Also run two searches per
> kind of product for *new* ones launched in that time: <the kinds, in the words a buyer would search>. Report a
> table: product · what changed · date · source URL · vendor-only (V) or independent. Write "nothing found" for a
> product with nothing. Report no more than 40 lines and don't guess.

Then:

- If a finding changes a cell in the comparison, update the cell, add the source, and note it in the report.
- If it adds a feature we don't have, it's a *candidate*. List it in the report under **New from competitors** with a
  suggestion (Now / Later / Gap OK). Never put it in the backlog without the owner.
- If a lot changed (a new product our users would consider, or a competitor making a whole section standard), write
  *re-review soon: <why>* in the log. The next run then becomes a full one, or the owner can ask for one now.

## Step 5: full re-review (every 3 months, or on request)

Skip this step on a light run, except for a section that has no sources yet or still has cells marked †: a light
run re-checks that section alone (item 3).

1. Split the feature comparison's main sections across two or three subagents on the mid model. Each gets its rows
   pasted in, the legend, the trust rules above and the instruction: "For each competitor cell, check it against
   current vendor pages, help centres and this year's reviews; report only cells that should change, as row ·
   product · old · new · source URL · (V) or independent. Mark '?' if not found. Report no more than 60 lines."
2. One more subagent (or the first, if it has room) re-checks **The products at a glance** (prices, subscriptions,
   main complaints) and **Other products the list missed**. Ask it whether any of those, or a product from the news
   check, belongs in the main table now, with a one-line reason.
3. Each section for a competitor of another kind gets a subagent (or shares one that has room) the same way: every
   cell, the price, and any ideas file the section points to. Ask it also whether another product now sets the bar
   for that part of ours, and for one the section lacks that our users would weigh against us, each with a one-line
   reason.
4. Apply the changes with their sources. Update the checkpoint line: "Full re-review <date>".
5. **Gaps you accepted:** list every row whose *Decision* is **Gap OK**, with what changed since (a competitor added
   it, more competitors have it now, or our own situation changed). These go to the owner in step 8.
6. Update **Last full re-review** in the log.

## Step 6: what's left, blocked and stale

1. **Outstanding:** the backlog's next and later rows, plus comparison rows marked **Now** or **Later** that aren't
   done and have no backlog line (those are a gap in the backlog: say so).
2. **Blocked:** each item that says it needs another item or something from the owner. Give the date it was first
   blocked: `git log --reverse --format=%as -S '<ID or a unique phrase>' -- <backlog> | head -1` (for issues, the
   date of the comment or label). Before quoting a need, check the done log, because it may already be met.
3. **Stale:** backlog lines that have sat for over 60 days without moving or changing (the same `git log -S` date;
   an issue's `updated_at`). For each one, suggest one of: keep, move up, rewrite smaller, or park.
4. **Parked items:** if the backlog has a parked section with a date to look again, on or after that date ask the
   owner about those rows in step 8 (move back, drop or leave, grouped by area), apply the answers and set the next
   date.
5. Recurring work isn't part of the order. Mention one only if it is overdue, and before calling it overdue check
   its scheduled task's last run where the session can list them: a last-run date written in the backlog can be stale.

## Step 7: propose an order

Write a proposed order for what comes next and the top of what comes later (at most 10 lines). Each line gives the
ID, the title, the move (↑ ↓ new = same) and one reason. Weigh, in this order:

1. What the product's users would notice most, including the owner's answer to the question in step 8, if this is a
   re-run.
2. Parity: a feature most competitors now have (count them from the comparison) that we lack.
3. Effort (the backlog's size, if it gives one), and whether it unblocks other items.
4. Blocked items can't be next. Say what would unblock them, such as the owner's action.
5. Things the owner already declined (the done log and the comparison's *Decision* cells) stay down unless something
   changed. Say what changed.

Then suggest which of the top items could run side by side in their own sessions (`orchestrate-wave`). Watch for
overlaps: files every pull request of one kind touches, such as a version line or a changelog.

## Step 8: write it up, then ask the owner

1. **Report.** Add a section at the top of the log's *Reports* (newest first) with these headings: *Run* (date,
   light or full, default branch at PR #n) · *Shipped* (step 2) · *Comparison changes* (steps 3–5) · *New from
   competitors* · *Blocked and stale* · *Proposed order* · *Questions for the owner* · *Owner's answers* (filled in
   later in this step). Keep only the newest six reports, since git keeps the rest.
2. **Log.** Add a row: date · light or full · the one-line outcome. Update the review's last-run date wherever the
   backlog keeps one.
3. Commit (stage each file by name), push, and open a **draft** pull request titled `Feature review <date>`. Its
   body is a short summary of the report with a link to the section. Unsubscribe from it if creating it subscribed
   the session: a draft's notices are wakes that need nothing.
4. **Ask, one question per call** (`working-agreement` → *Asking the owner*):
   1. Always, first: "Anything in the last <time since the last run> that annoyed you, or that you wished <the
      product> did?" Options: *Nothing this time* (recommended only when nothing new shipped) · *Type it under Other
      (the box below)*. Record the answer word for word. If an answer comes back with no text (an "I'll type it"
      option picked and nothing typed costs a round trip), ask for it in plain text.
   2. The proposed order: *Take the proposed order* (recommended) · *Keep the current order* · *Change it: I'll say
      how*. If the answer to question 1 changes the proposal, revise the proposal first and say so.
   3. Each **New from competitors** candidate the review suggests as **Now** gets one question: *Add to later*
      (recommended) · *Add to next* · *Gap OK*. Group the rest into a single multi-select question.
   4. Full runs only: one multi-select question listing the **Gap OK** rows that changed (step 5.5), asking "Which
      of these should we reconsider?"
   5. A stale item the review suggests parking or dropping: one question each.
5. Apply only what the owner said yes to: reorder the backlog, add lines (each with an ID by the profile's *Item
   IDs*: the repository's script if it names one; else the lowest number used neither on the default branch nor on a
   claim branch), and change *Decision* cells to the owner's words with the date. Fill in *Owner's answers*. An
   answer that describes a new feature gets a backlog line only if the owner said to add it. Otherwise it goes in
   the report.
6. Commit and push in one go. Check every changed file is Markdown (`git diff --name-only origin/<default>...HEAD`),
   then mark the pull request ready about a minute after the last push (marking ready straight after a push can
   skip CI) and merge it as `working-agreement` → *Git, pull requests and CI* and the profile's *How to merge* say,
   if Markdown-only pull requests are pre-approved there; else leave it ready and tell the owner.
7. If the owner doesn't answer: the draft pull request keeps the report safe. Leave it open. The next run finds it
   in step 1.2.
8. Last message: in five lines or fewer, what shipped, what changed in the comparison, the order the owner chose,
   and the date of the next full re-review.
