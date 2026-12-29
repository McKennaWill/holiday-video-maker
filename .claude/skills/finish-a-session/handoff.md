# Finish a session: the opening prompt and the handoff question (steps 4, 7 and 8)

Part of `finish-a-session`; the step numbers are `SKILL.md`'s. Read it whenever a next session is offered, on the
short path and the full one alike.

## Step 4: save the prompt

**Save the next opening prompt in the repository** (why: it then survives an archived or crashed session):
write the opening prompt (its rules are the next section) before step 5's commit, to `<ID>.md` under the profile's
*Next-session prompts* (the next item's ID, or this session's branch name with no ID; one file per handoff, so
sessions side by side don't collide), and commit it with the rest. The prompt itself tells the new session to
delete that file in its first pull request. Skip it when the repository has no such folder and the owner hasn't
agreed to one, or when this session's last pull request has already merged and nothing else needs one: a prompt
alone isn't worth a merge; the transcript keeps it. If the prompt changes later in this
session, update the file in the same push as any other fix, not a push of its own.

## Step 7, item 5: the opening prompt

**Item 5 of the final message** is a ready-to-paste opening prompt in a fenced code block (why: the owner copies
it straight into a new session). First choose its kind and give the reason in one line above it:
- **Wave** (an orchestrator, `orchestrate-wave`) when at least 2 backlog items are ready at once: no owner
  action or other item blocks them, nobody holds a live claim on them (the profile's *Claims*; else open pull
  requests and other sessions' titles), their decisions are made or quick to ask, and a quick `grep` shows they
  don't change the same components, services or schema (files every item touches, such as a changelog or
  the board, don't count). Also check the repository's limit on items in flight, counting sessions running.
- **Follow-on** (one session, one item) otherwise, or when the next item is large, design-heavy, or blocks
  the others.
Recommend one. Mention the other in one line only if it also fits ("or a wave of <ID> and <ID>").

Both kinds open with a line naming the model the new session should run on, `Model: <name> (<exact ID>)`,
recommended with a one-line reason and confirmed by the owner (`working-agreement` → *Sessions, models and
subagents*: never assume this session's model; start from its default for the kind of work, or the profile's
*Model defaults*, and say why if you depart from it), and tell the new session to check its own model against that
line first and stop if they differ, and to delete its saved prompt file (step 4) in its first pull request. Both
start from the repository's `CLAUDE.md`, its profile and the in-flight list, say what was merged this session so
the new one fetches first, and carry any lesson not yet written down, as a section "Lessons to add in your first
pull request" with each lesson word for word and where it goes (the topic file under the profile's *Lessons*, or
`CLAUDE.md` for a rule every session needs).
- A **follow-on** prompt names the next item (the top of the backlog, or what the in-flight list says) and
  lists the owner's open decisions for that item.
- A **wave** prompt says "Run `orchestrate-wave` with <IDs>". For each candidate it lists the files or areas
  it will change and the owner's open decisions. It also gives the overlaps found, the suggested merge order
  and a recommended model per item with its reason (the orchestrator confirms each with the owner), and items
  left out with why. The prompt carries no version numbers or new IDs: the orchestrator works them out from the
  default branch when it starts.

The prompt's first line names the recommended model; the owner confirms it with their answer in step 8
(picking an option that names it, or leaving the question unanswered for 10 minutes), so no separate model
question is needed. Its second line is `Unanswered starts in a row: 0` (step 8).

## Step 8: ask, with an opening prompt

When the session is ready to hand off or be archived, **ask** instead of ending on a line such as "say *start
it*"; and a handoff question left unanswered for 10 minutes starts the next session by itself. Keep 🤝 or ✅ as
the title's emoji while the question is open, not ❓: the list should still show the verdict.

Ask **in the final message, not with `AskUserQuestion`** (why: an open dialog holds the turn, and a `send_later`
message waits for the turn to end, so the 10 minutes would never run out). Under the archive sentence, the
numbered options, to answer with a number or in words:
1. **Start <ID> on <model> and archive this one (Recommended)**: the fastest path; offered only while every gate
   in step 7 (`SKILL.md`) holds. If only CI's answer is outstanding, word it "…and archive once CI is green": this
   session then waits, merges if pre-approved, re-checks the gates and archives by itself, so the owner answers
   once instead of twice.
2. **Start <ID> on <model>, keep this one open**: for a follow-up question here first.
3. **Archive only, I'll start the next one myself**: the prompt stays above to copy.
4. **Keep both for now**: nothing is started or archived.

Then the last line, with the time in the owner's zone: "No answer by
<time>: I'll start <ID> on <model> and leave this session open, marked 🏁." Set the timer and end the turn (*If
nobody answers*, below).

**Ask with `AskUserQuestion` instead, and wait however long it takes,** with the same four options and no timer,
when silence may not start the next session:
- this session's own prompt says `Unanswered starts in a row: 2`, and the owner hasn't written in this session;
- the next session is a wave, or the next item waits on an owner action or an open pull request that needs the
  owner;
- a gate in step 7 fails for any reason other than CI still running;
- `send_later` or `create_session` isn't among this session's tools;
- the repository's `CLAUDE.md` or profile says no session starts without the owner's answer.

That question must stand on its own (the dialog can hide the message above it): name the next item, the model and
where the prompt is. Its *Other* box covers anything else. With no `AskUserQuestion` either, give
the options in the final message with no deadline line, and wait.

**If nobody answers** (only this question; every other question still waits for the owner):
- *Count.* The opening prompt carries, right under its `Model:` line, `Unanswered starts in a row: <n>`. At most
  **2** in a row. Work out n when starting: 0 if the owner answered the question; otherwise this session's own
  number plus 1, counting its own as 0 if its prompt has no such line or the owner wrote anything in this session.
  The saved prompt file carries 0; put the real number in the prompt given to `create_session`.
- *Timer.* One `send_later` with `delay_minutes: 10`, whose message says: "Handoff check: if the owner has not
  written since the question, start <ID> (finish-a-session step 8)." While CI runs it is also CI's safety net, so
  set no second one.
- *The owner writes:* `delete_trigger` first, then act on the answer. If it isn't an answer (a question, a new
  request), deal with it, then ask again with a new timer. CI's result, a notification or another session's
  message is not the owner writing: deal with it and leave the timer running.
- *The timer arrives:* if the owner has written since the question, do nothing. Otherwise check again that the
  step 7 gates hold, that the claims and `list_sessions` show nobody on <ID> and fewer sessions building across
  the account than the limit (three, waves' children included, unless the profile says otherwise;
  `orchestrate-wave`), and that none of the cases above applies. CI still running: wait for it, then go on when
  it is green and merged. All well: do option 2 (*Starting it*, below), so set 🏁 only once the new session is
  verified, and **never archive**. End with the new session's link and "Started <ID> after 10 minutes without an
  answer; archive this one whenever you like." Anything in the way: start nothing, keep 🤝 (or the emoji that
  fits) and say what in one line.
- *The start is refused or fails:* follow `start-refused.md`, without asking the parent: it can't find an owner's
  answer to act on.

**Starting it.** `create_session` with the prompt and the model's exact ID as `model`, then `get_session`
on the new session. **The handoff counts as successful only when `create_session` returned a session ID and
`get_session` on it shows the confirmed model and a status that is not failed.** Only then set 🏁 on this
session (`set_session_title`, then `get_session` with no id to read it back) and give the new session's link.
To archive afterwards, follow `SKILL.md` step 8, *Archiving*.

`create_session` is refused, fails or isn't among this session's tools: don't retry it, set no 🏁, keep 🤝 and
follow `start-refused.md`.
