---
name: orchestrate-wave
description: Runs a wave of backlog items side by side in any repository. This session plans and coordinates; each item is built in its own child session. The orchestrator picks the items with the owner, asks every decision before any child starts, hands out the shared numbers, claims the items, briefs the children, merges their pull requests one at a time, keeps the board, archives each child as it finishes, and closes the wave with finish-a-session. Use when an opening prompt says to run orchestrate-wave, or when the owner asks to run several items at once.
argument-hint: "[candidate item IDs]"
---

# Orchestrate a wave

This session is the **orchestrator** (the lead). It builds nothing itself. It chooses the items with the owner,
starts one child session per item, and is the only session that touches the board, the shared numbers and the merges
(why: children that each took "the next" number collided).

Read `working-agreement` and the repository's profile (`.claude/session-kit.md`) first; the repository's `CLAUDE.md` wins over this skill.

Candidate items from the opening prompt, if any: $ARGUMENTS

Rules for the whole wave:
- **A limit on items in flight** (the profile's *Wave limits*; default 8). It counts every session working on an
  item, including any already running outside this wave.
- **About three sessions building at once, across the account** (the profile's *Wave limits*). The count takes in
  this wave's children, other waves' children and single-item sessions; not orchestrators, standing sweeps, or a
  child that has reported ready or only waits on CI. A longer wave starts its next child when one reports ready or
  stops. Why: four or more builders have stopped together at the account's usage limit, for hours.
- **Ask the owner as `working-agreement` → *Asking the owner* says, also while children build.** An open question
  box blocks this session, so first start what doesn't depend on the answer (a merge in the background, the next
  child) and read waiting reports between two questions. A child that asks the owner itself does the same.
- The orchestrator's own context is the scarce resource: read children's `result` events and pull request states,
  not their transcripts; never read a child's diff whole (`git diff --stat`, then the hunks you need).
- The repository's rules (`CLAUDE.md`, the profile) cover claims, checks and merging; this skill only says who does
  each in a wave.
- If the profile's *Lessons* folder has a file about waves, read its lead-ins before step 1
  (`grep -n '^- \*\*' <file> | cut -c1-160`), then the ones that fit this wave. **Rules from earlier waves** at the
  bottom holds the ones every wave needs.
- **Where this session can't start sessions** (`create_session` missing or refused): run the items as background
  subagents, each in its own git worktree with the same brief and its own draft pull request, and a scratch folder
  named after its item. The owner can't open them: say so. With neither, say so and stop after step 1.

## 1. Choose the wave with the owner

1. `git fetch origin` and read the profile's *In flight*, the top of its *Backlog* and the top of its *Done log*
   (an item in an opening prompt may already be merged).
2. For each candidate, check it is **ready**:
   - not waiting on something the owner must do, or on another item;
   - not claimed: the claims (step 4 → *Claims*) and `list_sessions` (`mine: true`, limit 10) for titles with its
     ID, and the open pull requests' branches;
   - its plan exists (the profile's *Plans*), or it is small enough that the brief can carry the plan.
3. **Check overlaps** by `grep`, not by name: list the files and folders each item will change (components,
   services, shared tables of keys or routes, migrations, the checks that open the changed screen). Two items that
   change the same component, or both add a migration on the same table, don't go in the same wave: order them
   instead. Also `git diff --name-only origin/<default>...origin/<branch>` each open pull request: an item's change
   may already be in one, or collide with it.
4. If CI has a budget (the profile's *CI*: a monthly minutes limit), check it: each child's pull request costs one
   run when marked ready, plus one for each time it must merge the default branch after another child merges.
   Budget about two runs per child; if short, run a smaller wave.
5. Propose the wave to the owner: the items (recommended ones first), the merge order, a recommended model for each
   with a one-line reason (`working-agreement` → *Sessions, models and subagents*; never just this session's model),
   which items start now and which wait for a free building place, and why the others wait. One question per call.
   Right after the approval, read `list_sessions` and the claims once more: another session's handoff can start an
   item seconds before.

## 2. Ask every decision before any child starts

A child's question waits until the owner opens that child's session, so the orchestrator asks them all now.
- For each item, read its plan's open questions and its backlog line, and look at the screens or interfaces it
  changes (`grep` them first: a question about a screen that doesn't exist costs a second round).
- Add the questions a builder would likely hit: the smallest and largest layouts the product supports, overlaps,
  empty states, each kind of user or role (from the auth code), each client the change shows on.
- Check what an option assumes exists before offering it, and do the arithmetic on an answer before briefing.
- Write each answer down **word for word**; it goes into the brief.

## 3. Hand out the shared numbers

**The wave ID** comes first: `W<MMDD>` for today's date in the owner's time zone (not UTC), with a letter added for
a second wave the same day (`W0314`, then `W0314b`). Check it is free: `git grep -h "<wave ID>" origin/<default>`
in the board's folder, the open pull requests' branches
(`gh api "repos/<owner>/<repo>/pulls?state=open&per_page=100" --jq '.[].head.ref'`: another orchestrator's board
branch shows its letter is taken before its board change is merged) and `list_sessions` titles, read before the
first `set_session_title`, not after. It names the wave in session titles, tags, the *Wave* table and the briefs,
so the session list shows which children belong to which orchestrator.

Then work these out once, in merge order, and write them into a table in the profile's *In flight* file (a *Wave*
section, headed `### <wave ID> · orchestrator <session id>`; with no board, in the wave's docs pull request
description):

| Item | Child session | Model | Follow-up IDs | Merge order |

- **Anything two children would both take "the next" of** is the profile's *Shared numbers* (version numbers,
  migration sequence numbers, numbered steps in a guide): hand each child its own, from the default branch's latest,
  unless the repository numbers them at merge time (per-change files that a release job stamps), in which case
  nobody needs one.
- **Follow-up item IDs**: give each child the IDs it may need for follow-ups, by the profile's *Item IDs* (lowest
  unused: grep the default branch, every claim and the open pull requests' branches; plus `list_sessions` titles),
  each claimed before it is handed out. Not a range: a list. Where items are GitHub issues, children name
  follow-ups in their report and the lead opens the issues.

## 4. Claim and start the children

For each item, in merge order (claim them all now; start a child only while a building place is free, the others as
places free up):
0. Title and tag the orchestrator first: `set_session_title` `<wave ID> lead: <item IDs>` and `set_session_tags`
   add `wave:<wave ID>`. Then write and push the briefs (below) on the orchestrator's branch (`<wave ID>-board`,
   with the prefix session branches use).
1. Claim it for the wave (*Claims* below); after `create_session` returns, add the child's session id to the claim.
2. `create_session` with `outcome_branch` `<prefix>/<ID>-<short-topic>`, the confirmed model's exact ID as `model`
   (never omitted), as `prompt` the short one below, the title `<wave ID> <ID>: <title>` (wave ID first: titles get
   cut off in the list; the item ID stays because the claim check searches titles for it), `tags`
   `["wave:<wave ID>"]`. Then `get_session` on the child: `configured_model` and `session_context.model` must be the
   confirmed model; if not, stop that child and tell the owner before going on.
3. Once the first children are started, commit the board change on the same branch: the *Wave* table, and each
   item's line moved from the backlog to in flight. Push it and open **one draft docs-only pull request for the
   whole wave**. It gets each later board change and is marked ready and merged only at the close (step 6), so the
   wave costs one docs pull request. Meanwhile the claims show other sessions that the items are taken.

### Claims

Use the profile's *Claims* (a script if it names one; "assign the issue" where items are issues). The plain form is
one branch per item, `claim/<ID>`, whose tip commit's subject starts `Claimed:` or `Released:`. The push is the
lock: a plain (never forced) push is refused when another session got there first.

```
# who holds what
git fetch -q --prune origin '+refs/heads/claim/*:refs/claims/*'
git for-each-ref refs/claims --format='%(refname:lstrip=2)  %(committerdate:iso-strict)  %(subject)' | grep '  Claimed:'
# take <ID> (add -p <the claim's current tip> when the branch exists and says Released:, or to add a note to your own)
c=$(git commit-tree "origin/<default>^{tree}" -m "Claimed: <session id> · <branch> · <date and time> · wave <wave ID>")
git push -q origin "$c:refs/heads/claim/<ID>"      # refused: someone else was quicker; read the tip, don't force
# release: the same with -p <current tip> and -m "Released: <date and time> · <done in PR #n | resume from <step> | not used>"
```

Never take a held claim. One is stale only if `get_session` shows its session archived or idle for over a day; a
match with a live session means: hand that session what you know, stop on that item, and tell the owner.

### The brief: one rules file, one short file per item, one prompt

All on the wave's board branch (in the profile's *Next-session prompts* folder; default `docs/board/next/`), pushed
before the first child starts. Why: what every child shares is written once, an item's brief is only what is its
own, and all of it survives a lost scratchpad or a restarted lead. A child starts with no context: fill in every
field. Write the prompt out in full: a tool parameter isn't a shell, so `$(cat brief)` arrives literally.

**`<wave ID>-rules.md`**, the same for every child:

```
# Rules for every child of wave <wave ID>

The lead is session <orchestrator id>. Your own brief is beside this file. You start with no other context.

- Read CLAUDE.md first (if it is in your context already, don't print it), then .claude/session-kit.md, then the
  lessons file that fits this work (grep it, don't cat it). Don't read the board beyond your two files.
- First: git fetch origin <default> (--unshallow if needed); if git merge-base --is-ancestor origin/<default> HEAD
  fails, merge origin/<default>. Do so again before your full checks.
- Push only to the branch named in your brief. Commit and push each step to your draft; no model names in commits
  or docs.
- The lead owns the board and the claims: don't edit the board, don't claim, release or rename anything, and keep
  your session title as it is (it starts with the wave ID). Never pick a shared number your brief didn't give you.
- <where a child records its own change: changelog entry or change file, user guide if the owner sees or does
  something new (update-user-guide), a new check's line in the list of checks. In a shared file add only your line.>
- Open your pull request as a draft and call unsubscribe_pr_activity right after creating it, and again if a
  subscription arrives later. Never mark it ready and never merge: the lead does both. Name the checks you ran and
  their results in the description, and the paths of any screenshots.
- Stop and report instead of guessing when: a decision isn't covered by your brief; you need a file another child
  is changing; a check fails twice for a reason you can't find; you would need an owner action or new access.
- If the owner types a decision or an idea into your session, send the lead their exact words at once.
- Read your notifications between steps: the lead's answers arrive there.
- End every message the owner may read with: "This is a child of wave <wave ID>: its lead session merges, closes
  and archives it. Nothing to do here." If the owner asks you to finish the session, say so and tell the lead.
- Don't run finish-a-session. When done: push everything, stop every server and background command you started,
  delete any send_later you set, then send one report (send_message to <orchestrator id>; no progress messages):
  PR number and head SHA; checks run and their results; checks not run; follow-ups, under your IDs only, and which
  IDs you didn't use; that servers and reminders are cleared; lessons, each written as the line to paste and tagged
  [repo] (name the lessons file), [wave] (conflicts, tokens or efficiency of running side by side) or [process]
  (a script, a skill step or a CI change that would help coordination, speed, tokens or CI cost: say which, with a
  number as evidence). To find them, look back over your own work for tokens, errors and rework, waits, no-op
  wakes, smoother work and CI runs: a line each, or "nothing notable".
- After the report do nothing unless the lead writes: it archives this session as soon as your PR is merged, and
  the container goes with it. When it says the default branch moved: fetch, merge it, keep both sides, rebuild,
  re-run your item's own checks against the running app, push, and report the new head SHA. After a merge without
  conflicts leave the full suites to CI, but recount any total you typed.
- Hold your last full run of the checks until the lead says it is your turn to merge.

Who changes what in this wave (don't edit another's files; if you must, stop and report):

| Item | Files |
|---|---|
| <ID> | <its files, from step 1> |
```

**`<ID>.md`**, the item's own:

```
# <ID>: <title>

Branch `<prefix>/<ID>-<short-topic>`. Follow-up IDs (don't pick others): <…>. Shared numbers: <…>.
Rules: `<wave ID>-rules.md`. Read first: <plan doc and section>.

What to build: <scope, in a few bullets; what is out of scope; what it may skip>
The owner's decisions (word for word): <answers from step 2>
Checks to run before reporting ready: <the profile's checks for the areas touched, and every check against the
running app that opens what you change, each with its command>.
```

**The prompt** given to `create_session`:

```
Model: <name> (<exact ID>)

You are building <ID>: <title> in <repository>, as one child of wave <wave ID>, run by session <orchestrator id>.
First check your own model against the first line (get_session with no id); if it differs, stop and report.
Your brief is on the wave's board branch. In the repository's checkout:

git fetch origin <board branch> && git show FETCH_HEAD:<folder>/<wave ID>-rules.md && git show FETCH_HEAD:<folder>/<ID>.md

Read both and follow them. Push to <prefix>/<ID>-<short-topic>. Report to the lead with send_message.
```

## 5. Run the wave

- **Wait on a child's pull request with one background command** that marks it ready, waits for CI on that head,
  merges a green one and wakes this session once: the profile's *How to merge* script, or one written for the wave.
  Subscribe (`subscribe_pr_activity`) only to a ready pull request that may get reviews or needs watching for days,
  never to a draft (its pushes only send skipped-CI wakes); unsubscribe from the wave's own docs pull request right
  after creating it. Children report by `send_message`. Then wait for events. One `send_later` safety net for the
  whole wave (the next expected report + 50%), deleted when the event comes. Never poll.
- **Answer a child's question** from the owner's answers if they cover it; otherwise ask the owner and send the
  answer back word for word, in full, with the head it is about (questions and answers cross).
- **Before marking a child's pull request ready, look for other sessions' ready ones**
  (`gh api "repos/<owner>/<repo>/pulls?state=open&per_page=100"`): if one is in CI, let it merge first (waiting
  costs less than a run thrown away); otherwise send the sessions about to finish the wave's order and ask them to
  hold. When the child adds a migration, also message every session whose open pull request adds one, drafts
  included, and agree the order first: the later one makes its migration again.
- **A child reports ready:** check what it recorded about its change, and that it doesn't edit another child's
  files (`git diff --name-only origin/<default>...<head>`). Read which checks it did *not* run and ask for those
  that read what the diff changes. Then decide whether it must merge the default branch first: it must when the two
  conflict (`mergeable_state` is `dirty`: no CI starts until then), or when the default branch gained code that
  shares a file, a migration, the CI workflow or the package manifests with it. A minute after its last push, and
  only for a kind the repository pre-approves (`working-agreement` → *Git, pull requests and CI*): mark it ready
  (in a cloud session `gh api -X POST repos/<owner>/<repo>/pulls/<n>/ccr/ready_for_review`), check a run started
  for that head, wait for every check run on it to end, and merge that exact head
  (`gh api -X PUT repos/<owner>/<repo>/pulls/<n>/merge -f sha=<40-char sha>`). A merge call can answer with an
  error and still merge: read `pulls/<n>` → `merged` before trying again. Anything not pre-approved is left ready
  and the owner asked for the merge at once: a ready pull request that waits falls behind.
- **Two or three finished pull requests that overlap can share one CI run.** Only the lead does this, only with
  reviewed ones, and they stay drafts. Make a branch from the default branch, `git merge --no-ff` each head in merge
  order (never a squash or a rebase: GitHub marks a pull request merged only when its own head is in the default
  branch), run the checks for what they share, and open one pull request that names each original, its head SHA and
  its checks. Afterwards check each original reads `merged: true` (one still open got a push meanwhile: its new
  commits need their own merge) and release each claim as done in the shared one. If the run fails and the cause
  isn't plain, make the branch again without the last head; if that fails too, go back to one at a time.
- **After each merge**, in the turn that handles it (what is done here isn't left for the close), first tick the
  child's step on the progress list, then:
  1. Release the merged item's claim (`done in PR #n`) and every follow-up ID its child didn't use (`not used`).
     The used ones stay claimed until their backlog rows are on the default branch (step 6).
  2. Put the child's report where it belongs, in one commit on the wave's docs pull request: `[repo]` lessons in
     the lessons file they name, `[wave]` ones in the waves lessons file (combined with an existing one when it's
     the same idea, one or two lines each; `CLAUDE.md` only when a rule every session needs changed); follow-ups in
     the backlog under the IDs the child used; `[process]` findings where `process-review` reads them (one row per
     cause, *proposed*, with the item as evidence); the item's line off in flight, its row in the *Wave* table
     updated (minutes to its report too), and its brief deleted.
  3. "The default branch moved: merge it" goes only to the child that merges next, and only if the test above asks
     for it; the others hear it when their turn comes (each such merge costs a child its checks again). Tell a
     child its turn when it reports: "you are second, after #n: hold your last full run until I write".
  4. Archive that child, below.
- **Archive each child as soon as its work is done, never at the close**: no session sits around after its work.
  In the turn that handles its merge, or its stop, check all four:
  1. *The work is on origin.* Its pull request reads `merged: true`
     (`gh api repos/<owner>/<repo>/pulls/<n> --jq .merged`). For a child that stopped instead:
     `git ls-remote origin <its branch>` is the SHA it reported, and its item is in flight with
     `Released: <date> · resume from <step>` and its draft's number.
  2. *The claim is released.*
  3. *Its report is written down*: the commit of point 2 above is pushed, so nothing lives only in the child or in
     this session's context. For a stopped child the same, and its brief stays for whoever resumes the item.
  4. *Nothing is running or waiting in it.* `get_session`: `status_bucket` isn't `working`, and its report said it
     stopped its servers and deleted its `send_later`. Its last turn (`list_events`, kinds `result`) is the report
     or its answer to your last message, not a question to you or the owner.

  Then, in this order: `set_session_title` with ✅ in front of the wave ID (⚠️ for one that stopped), `get_session`
  to read it back, `archive_session`, and *archived* beside its session id in the *Wave* table. If a check fails,
  fix that now (ask the child to push or to answer); if it can't be fixed, say in the table why the child is still
  open. `unarchive_session` brings a child back if the default branch later breaks on its change.
- **Finding the wave's sessions:** `list_sessions` with `children: true` lists this orchestrator's children; the
  `wave:<wave ID>` tag and the title prefix find the whole wave from any session.
- **A usage limit or a failed turn:** nothing wakes anyone during the limit and a message sent during it is lost.
  Read each child's last `result` event before assuming it acted, then send its last message again.
- **A child goes off track:** `interrupt_session`, then send a correction. If it can't finish, have it push and
  report where it stopped; release its claim with `resume from <step>`, write its line on the board, and archive
  it as above (⚠️ first): a stopped child doesn't stay open either.
- **The orchestrator's progress list has one step per child** (`working-agreement` → *Keeping the owner informed*):
  *Agree the wave*, then one step per child in merge order, each covering its questions, start, build and merge,
  then *Close the wave*. A child's step starts with its item ID, the same as in its session title. No step that
  spans the children, such as "start the children": it stays open while one child waits and the others' merges
  fill in past it. The current step is the child due to merge next; if another merges first, swap the two so the
  list fills from the top. Only one step can be current, so say in each name what that child is doing (*building*,
  *ready*, *in CI*, *not started*): without it a child at work looks not started.
- **Title status**: ❓ before asking the owner, 🔐 before ending a turn on a blocked call, ⏳ while only children's
  work or CI is awaited, none while acting; `finish-a-session` sets the final one. Children never rename
  themselves; the orchestrator sets a child's ✅ or ⚠️ just before archiving it.

## 6. Close the wave

When every child has merged or stopped, three things are left: the table, one docs pull request and the next prompt.
1. Merge the default branch into the orchestrator's branch (the children's merges changed it; a shallow clone
   needs `git fetch --depth=200` of both first). In one commit: the wave's row in the waves lessons file's table of
   how long waves took (items, start to last merge, waits and their causes; `process-review` reads it), the *Wave*
   table removed, and the rules file too unless a stopped child's brief still needs it; any stopped item left in
   flight with `Released: … · resume from <step>`. Everything else was written at each merge; if the briefs folder
   or the *Wave* table shows a child whose report wasn't, do it now.
2. `list_sessions` with `children: true` should show every child archived. Archive any that is not, with the same
   four checks, and delete any `send_later` still set.
3. Run `finish-a-session` for the orchestrator itself (its full path). It commits the above, looks back on the
   wave, merges the docs pull request if that is pre-approved and writes the next opening prompt, which may be
   another wave. After the docs pull request merges, release the follow-up IDs whose rows it put on the default
   branch: a `Claimed:` tip left behind counts against the items in flight.

**A wave and a single session follow the same rules**: claims, checks, merging and lessons are the repository's
for both; this skill only says who does each in a wave.

## Rules from earlier waves

- **Read `list_sessions` and the claims before proposing a wave**, even one the opening prompt lists, and again
  mid-wave: sessions started outside it count toward the items in flight, can share files with a candidate, and can
  take numbers on the default branch mid-wave. Send each the wave's merge order at the start.
- **Decision-free child first; ask the others' decisions while it builds.** Never start a child that still needs an
  answer. A check-only or tests-only child goes first and merges first; the item that changes CI goes last.
- **Hand out IDs and shared numbers up front**, claimed. A session outside the wave can still take IDs mid-wave, so
  claim before writing one anywhere.
- **Two branches that each add one to the same total merge without a conflict and are both wrong**: have checks
  count from the source instead of a typed number; a total still typed is recounted after every merge, even a
  clean one, and such items merge one after another.
- **Children share the account's usage limit.** Stagger the starts (one child, the next as its decisions are
  answered). Children commit and push each step to their draft, so a stop costs nothing.
- **A child's "ready" can cross "the default branch moved":** test again just before marking ready. A child that
  reports while an earlier one is in CI waits for that merge.
- **Re-run a child's checks against the running app yourself when its report is quicker than the checks** (a
  scratch worktree of its head; start it before marking ready, or skip those it has just run), and open a visual
  item's screenshots yourself: a child's files stay in its container, so ask for them in the pull request.
- **Marking ready can fail silently:** check a new run started for the head after the call; converting to draft and
  marking ready again starts one. A pull request with conflicts starts no run at all.
- **Say in the brief who releases the claim and who writes the board** (the orchestrator does both), and don't push
  to a child's branch while the child may still push: ask it to merge the default branch itself.
- **Name in the brief what is shared and hot**: the lock file and build config for a child adding a package, ports
  and scratch names two children would both use, another child's tests that assert the behaviour an item changes.
- **An item that waits on an open pull request can build on its branch** (`source_revision`): a first "contract"
  commit of types and names lets the next child start minutes later.
- **The owner's new idea mid-wave joins as an item of its own**, after the child whose files it shares: ask its
  decisions at once and tell the building child not to generalise.
- **A wave doesn't end with a child's pull request still a draft:** before archiving a child, check it is merged or
  marked ready, or list it on the board as waiting.
