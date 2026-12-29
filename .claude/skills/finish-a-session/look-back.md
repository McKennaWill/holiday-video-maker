# Finish a session: the look back (step 3)

Part of `finish-a-session`; the step numbers are `SKILL.md`'s. Read all of it on the full path. A small session's
short look back reads only *3b* (`sed -n '/^### 3b/,$p'`), and only when it has something to file. A wave's child
reads only the points its brief names (`grep -n '^[a-j]) '`).

## 3. Reflect on the session: the ten points

Ground every point in evidence from this session (why: generic advice changes nothing): name the moment, for
example a command that failed and why, a step repeated, a large output that could have been narrowed, a
question that came too late. Two to four points per heading; write "nothing notable" rather than padding.

Four goals run through the headings, and `process-review` reads what this step writes for each: **coordination**
between sessions (g, h), **speed** (c, f, i), **token use** (a) and **CI cost** (j). Step 3b makes sure nothing
found for them stays in the conversation.

a) **Token usage**: what used the most context, and how to get the same result with less.
b) **The user's interactions with Claude**: where a request, answer or missing piece of context cost a round
   trip, and what would have avoided it.
   Also check focus: did the session drift onto tangents, or run past a natural break? Name where a new session
   or a subagent should have been suggested, and whether it was.
c) **Errors, failures and inefficiencies in Claude's actions**: failed commands, wrong assumptions, rework,
   and the check that would have caught each earlier.
d) **Scripts and tools worth keeping**: from step 1b (`SKILL.md`); say which were promoted and which were left,
   and why.
e) **Actions the user could take to be more productive**: settings, permissions, environment setup,
   owner actions that unblock work, things to batch for the next session.
f) **Pauses that could have been asynchronous**: every point where the work stopped to wait on the user (a
   permission prompt, an approval, a question asked mid-task, an irreversible step such as deleting or trashing).
   For each, name a way to keep going next time without waiting (why: the owner would rather not be interrupted
   by steps that can wait or are safe to pre-approve):
   - **Pre-approve it:** a safe, repeated action that a permission rule or a standing instruction could allow
     (propose the exact rule for the user to add; never add one yourself to get past a prompt).
   - **Do a reversible step instead:** e.g. rename an outdated external copy to its version plus "(deprecated)"
     rather than trash it, and leave the deletion to the owner.
   - **Batch it for later:** destructive clean-ups, owner checks and decisions that don't block the work go on
     the backlog's owner actions as one batch for the start of the next session or the end of the week, instead
     of stopping this one.
   Write "nothing notable" if the session never waited.
g) **Working side by side** (why: every wave should cost less and collide less than the last): anything that
   would reduce conflicts, token use or wasted runs when sessions run at the same time. This covers a collision
   with another session (a taken backlog ID, a conflicted board or docs section, a claim race), a merge of the
   default branch that cost a CI run, an overlap found late, a child that waited on a question, a usage limit,
   and a brief that lacked something. If this session was an orchestrator, include the children's `[wave]`
   lessons it hasn't written in yet. If it wasn't, ask whether its item could have run beside another one and
   what would have stopped that. Write "nothing notable" if nothing applies.
   **Keep the two processes in step:** a rule this session changed for single sessions (in `CLAUDE.md`, a
   repository's own copy of this skill or a lessons file) that a wave's child or orchestrator also follows is
   changed in the repository's wave rules and brief in the same pull request, and the other way round. Say which
   were changed together, or that the rule applies to only one.
h) **No-op wakes**: count the notifications, pull request events, check-ins and child progress messages this
   session got that needed no action (a draft's CI event with every job skipped, a subscription notice, a
   safety-net check-in after its event had arrived). For each, name the cause and whether it was avoidable; turn
   each avoidable cause into a lesson on CI and waiting, or into an adjustment of the rule or skill that caused
   it. Write "nothing notable" if there were none.
i) **Smoother and faster work**: where did the work take longer, or need more of the owner, than it should have?
   Look at the start (time spent finding the next step, setting up, re-reading what an earlier session knew), the
   middle (a slow check run too often, a manual step a script could do, a step done twice, a doc that was hard to
   find), and the end (the pull request, CI, the handoff, archiving). For each, name one concrete change: a
   script, a skill step, a check, a rule, a board habit or a better opening prompt. Always give at least one, or
   say why the session already ran smoothly.
j) **CI cost**: list the CI runs this session started, from its pushes to a ready pull request, marking one
   ready, a merge of the default branch, a re-run or a change to the workflow. For each beyond one run per pull
   request, name its cause and whether it was avoidable (a fix pushed alone that could have been batched, a merge
   of the default branch that brought only docs, a red run a local check would have caught, a wrap-up pull
   request). Also name any job that ran for a change that couldn't affect it. The run list of this session's own
   pull requests is enough; don't total the account's usage for this. An orchestrator counts its children's pull
   requests too: it marks them ready and merges them, so nobody else does. Write "nothing notable" for a
   docs-only session or one run per pull request.

Where it goes (why: lessons only help if a future session reads them, and every session pays to read them):
- Lessons that should change future sessions' behaviour (mostly from a and c, some from b): merge into the topic
  file it fits under the profile's *Lessons* (one file per topic: a part of the code, tests, CI and merging, git
  and sessions, the environment, working side by side), in the section it fits. Combine with an existing lesson
  when it is the same idea, drop lessons that are stale or no longer true, and keep each to one or two lines with
  a bold lead-in and the item's ID. With no lessons folder and no yes from the owner to start one, the lessons go
  in the final message and the next prompt.
  **`CLAUDE.md` gets a line only when a rule every session needs changed** (why: it is loaded into every session
  and every wave child, and it grows back within a week of being cut): then edit the rule itself, and add a line
  to its index of lessons only for a new topic file.
- Recommendations for the user (e, and b where it is about the user): the final message only.
- Pauses (f): an alternative the owner has agreed goes into `CLAUDE.md` or the profile; a proposed permission
  rule or a new way of working goes in the final message for the owner to decide; deferred clean-ups go on the
  backlog's owner actions, grouped as one batch.
- Working side by side (g): into the lessons file on working side by side, with the same rules (combine, drop
  stale ones, one or two lines each), not into `CLAUDE.md`. A lesson that would change a step of
  `orchestrate-wave` or of this skill itself goes into the repository's own copy if it has one; else it is a
  lesson plus a recommendation in the final message (a session can't edit the plugin's skills).
- Smoother work (i): a lesson that changes how sessions work goes into the lessons file on git and sessions (or
  the topic file it fits), and a small fix to a repository's own skill or doc goes in this pull request. A
  change to a `CLAUDE.md` rule, a new skill or a new script is a recommendation in the final message (item 4)
  **and a *proposed* row among the backlog's process proposals** (step 3b): the owner decides, and it isn't built
  before they do unless it fits in this pull request.
- CI cost (j): an avoidable run's lesson goes into the lessons file on CI and merging; a change to the workflow
  or its scripts is a *proposed* row, never a change made in a wrap-up.
- Lessons don't go on the board; the work a lesson asks for does (step 3b).

### 3b. File every process finding

Why: a way to coordinate better, work faster, or spend fewer tokens or less CI was often seen, said once in a
final message and lost when the session was archived. Before step 4, go through every point of a, c, f, g, h, i
and j that named a change, and give each exactly one landing:

| The change is | It lands as |
|---|---|
| A habit a future session can follow by reading it | A lesson in its topic file (above) |
| A small fix to a doc, a check's entry or a repository's own skill step | That fix, in this pull request |
| Work of its own: a script, a new skill or skill step that needs thought, a `CLAUDE.md` rule, a CI change, a board habit | A row among the backlog's process proposals (its own section or label; default: a *How we work* section) |
| Something only the owner can do (a setting, a permission rule, a scheduled task's prompt) | A row among the backlog's owner actions, or one more line on a row already there |

Rules for a process-proposal row:
- Its ID is taken the way the profile's *Item IDs* and *Claims* say, and the claim released once the row is on
  the default branch.
- One line: what would change, which goal it serves (**coordination**, **speed**, **tokens** or **CI cost**), the
  evidence with a number where there is one (*two extra CI runs*, *~40k tokens*, *a 5-hour wait*), a size, and
  *proposed* with the date. The owner or `process-review` turns *proposed* into a place in the queue; nobody
  builds a proposed row before then, except a fix small enough for the session's own pull request.
- `grep -n` the proposals and the lessons for the cause first. If a row has it, add this session's item ID and
  evidence to that row instead of writing a second. **If a lesson already has it, the lesson didn't prevent it:**
  add the ID to the lesson and file a row for something stronger than words (a script, a check, a skill step that
  does it). `process-review` counts the IDs on a row or lesson as how often it has cost.
- A wave's child session doesn't edit the board: it sends its findings in its report, marked `[process]`, and the
  orchestrator files them.
- With no backlog and no yes from the owner to start one, the rows go in the final message and the next prompt,
  each still with its goal and evidence.

Then check: no point reads only "noted", "worth considering" or "next time"; each has a file and a line. The
final message (`SKILL.md` step 7, item 3) lists the rows and lessons by goal.
