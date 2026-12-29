# Finish a session: the full path's extra steps

Part of `finish-a-session`. Read it when `SKILL.md`'s test says **full**; the step numbers are `SKILL.md`'s, and each
section here is done together with the step of the same number there. Read `look-back.md` whole for step 3.

## Step 1: more to capture

- **Cloud environment changes** (`get_environment`): note any hosts, variables or setup script the session
  added. Anything the next session relies on must be written in the repository's docs.
- **Documents published outside the repository** (a shared drive, artifacts, other connectors): link each from
  the repository's docs that cover it, and note any external copy that is now out of date with its source in the
  repository (for example a guide whose source file changed this session). Update it or put it on the board.
- **Several pull requests:** check each one's state as step 1a does for one, and unsubscribe from every one this
  session subscribed to.

## Step 2: close out open items with the user, in one batch

From step 1 and the session's history, collect every decision the session can't make alone: untracked or
stashed work, external copies to update, scheduled tasks to keep, unfinished items, plan decisions.

Always include (why: these decide the shape of the final step):
- **Open a pull request?** Follow the repository's convention for the default; if one from this session is open,
  the question is moot.
- **Merge after CI is green?** Only for a pull request that the profile's *Pre-approved merges* (or `CLAUDE.md`)
  doesn't cover: a standing pre-approval is the owner's answer, so don't ask again, but check first that the diff
  really is only that kind and that the checks the pre-approval names passed. Recommended default: no. Merging
  needs the owner's explicit answer in this session; never merge on your own initiative, and never read a
  previous session's answer as consent.

Ask them one question per `AskUserQuestion` call, one after the other, the recommended option first and marked
"(Recommended)", each with its reminder (`working-agreement` → *Asking the owner*), so a box closed by a restart
is opened again. If `AskUserQuestion` isn't available, ask them as one numbered list in a single message and wait.

Then act on the answers: finish the small items now; anything left goes on the board (step 4) with its
owner and what it waits on. Nothing open should exist only in the conversation.

## Step 4: more for the board

- Items finished but not merged stay in progress with "waits on: merge of PR #n" (why: "done" means on the
  default branch, where future sessions find it).
- Items started and not finished stay in progress, saying where they stopped. Release the claim too, with
  "resume from <step>" as its reason, and write "Released: <date> · resume from <step>" on the item, so another
  session may take it.
- New items and open decisions from steps 1 and 2 go in the backlog, with owner and what they wait on.
- Update anything else the repository keeps in step with the work, using what `CLAUDE.md` says (for example a
  plan's status line or a "where the work stands" table). Change only the lines that moved.

## Step 7, item 4: recommendations for the user

From reflection points b, e and i: two to four, at least one on smoothing or speeding the work.
