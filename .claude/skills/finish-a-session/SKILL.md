---
name: finish-a-session
description: End-of-session wrap-up for any repository, so nothing is lost when the session is archived. Commits and pushes everything, scans for secrets, looks back for lessons, updates the board, releases the claim, waits for CI, merges what is pre-approved, writes the next session's opening prompt (one follow-on session, or a wave via orchestrate-wave) and asks the owner whether to start it and archive this session. A small session (one item, one pull request, nothing left open) takes a short path; a wave's lead and anything larger take the full one. Use when the user types /finish-a-session or asks to wrap up, hand off or archive a session, and on your own before marking the session's last pull request ready.
argument-hint: "[optional notes on what to wrap up]"
---

# Finish a session

Wrap up this session so it can be archived safely. Cloud sessions run in ephemeral containers: anything not
pushed to the remote, or saved in an external service, is lost when the session is archived. Work through the
steps in order. The goal is ONE final commit (or a small set of item commits) and at most ONE pull request,
not a trail of follow-ups.

Read `working-agreement` and the repository's profile (`.claude/session-kit.md`) first; the repository's `CLAUDE.md` wins over this skill.

**No wrap-up-only pull request** (why: each costs a CI run and a merge; such follow-ups were once 31 of a month's
79 merged pull requests). Run this skill *before* the session's last pull request
is marked ready, so the lessons and board changes ride in it. If it has already merged, open a new one only for
what must be on the default branch now (the board, when an item finished or another session may pick up the next
one); lessons that can wait go in the next session's opening prompt (`handoff.md` beside this file), and that
session commits them with its first pull request.

Extra notes from the user, if any: $ARGUMENTS

Ground rules (this runs at the end of long sessions, when context is largest): read diffs, `git status` and file
lists, not whole files; don't re-read what is in context, `CLAUDE.md` and the profile included; list CI runs one
at a time. Below, `<default>` is the profile's *Default branch* and `<owner>/<repo>` the repository.

## Short path or full path

**Short** when all of these hold:
- one item, one pull request, and the item is finished: nothing left open but CI, the merge and the next session;
- the owner has nothing to decide except what happens next, and the pull request is of a kind the profile's
  *Pre-approved merges* (or `CLAUDE.md`) covers;
- no document outside the repository (a shared drive, an artifact, another connector) and no cloud environment
  setting was changed;
- this session isn't a wave's lead (a wave's child doesn't run this skill at all).

The short path is this file alone, plus `handoff.md` when there is a next session. **Otherwise full:** also read
`full.md` and `look-back.md` now, beside this file. Decide before step 1 and again after it: if step 1 finds
something you can't settle yourself, or a line above no longer holds, switch to the full path. In doubt, full.
Every step below is for both paths unless it says so.

## 1. Capture everything

### 1a. Git state, completely (why: uncommitted, stashed or unpushed work is the commonest loss)

Run, and read the output:
```bash
git status --short --branch
git stash list
git log --oneline @{u}..HEAD 2>/dev/null || git log --oneline -10   # unpushed commits
git for-each-ref --format='%(refname:short)' refs/heads | while read b; do
  n=$(git rev-list --count "$b" --not --remotes 2>/dev/null); [ "$n" != 0 ] && echo "$b: $n commit(s) on no remote"; done
git fetch origin --quiet
```
- Every untracked file: decide keep (commit), ignore (add to `.gitignore` only if it will recur) or delete.
  Never leave it undecided.
- Every stash and every local branch with commits on no remote: look at it (`git stash show -p`), then apply and
  push it, or ask the user (that makes it the full path, step 2). Never drop one on your own.
- **Was this session's earlier pull request already merged?** (why: pushing onto a merged branch builds a pull
  request with stale history, and force-pushes are often refused). Check with
  `gh api "repos/<owner>/<repo>/pulls?head=<owner>:<branch>&state=all&per_page=1"`. If it was merged:
  ```bash
  git checkout -B <branch> origin/<default>      # after rebasing or cherry-picking any new commits onto it
  git merge-base --is-ancestor origin/<branch> HEAD && echo "plain push is a fast-forward"
  ```
  If the check fails, the remote branch has commits that aren't on the default branch: find out why before
  pushing; never force-push.
- If a pull request from this session is still open, the final push goes to it; do not open another.

### 1b. What is still running or lying about (why: git status can't see it, and it vanishes or keeps running after archiving)

- **Scheduled tasks and reminders**: cancel any this session created (`delete_trigger`) unless the user wants it
  kept; record why it stays in the final message. **Delete the ones that already fired too**: a spent one-time
  reminder stays in the account's list for ever. Use the ids `send_later` gave back, not a full listing.
- **Pull request subscriptions**: keep the one for the final pull request until CI finishes (step 6), then
  `unsubscribe_pr_activity`.
- **Background processes and throwaway data** (`jobs`, `ps -eo pid,etime,args`, or the session's task tools):
  stop the servers, watchers and databases this session started; remove throwaway data directories.
- **Scratchpad and temporary folders** (`ls -lat`): a script or note is worth promoting into the repository only
  if the session actually ran it and it worked, and a future session would use it again. It goes where the
  repository keeps its scripts, with usage at the top, and on any list the repository keeps of them (a checks
  index, a CI job's list). Leave everything else.

### 1c. Secret scan before anything is committed (why: once pushed, a secret is exposed even if deleted later)

Check the full diff and every new file:
```bash
git diff origin/<default>...HEAD --stat; git diff --stat; git status --short
git ls-files --others --exclude-standard | grep -Ei '(^|/)\.env|\.pem$|\.key$|\.p12$|\.pfx$|credentials|secret|token' || true
git diff origin/<default>...HEAD | grep -nEi '(api[_-]?key|secret|token|password|passwd|bearer|private key|client_secret)\s*[:=]' | cut -c1-200 || true
git diff HEAD | grep -nEi '(api[_-]?key|secret|token|password|passwd|bearer|private key|client_secret)\s*[:=]' | cut -c1-200 || true
```
An untracked file isn't in either diff: read it, or `git add` it first and run the last line again.
Read each hit. Placeholders and test fixtures are fine; real keys, tokens, passwords, personal data (real
names, emails, addresses, phone numbers) are not. Never commit them: remove them, move them to the
environment or a secret store, and tell the user if one was already pushed (it must be rotated).

## 2. Close out open items with the user

Full path only: `full.md`. On the short path there is nothing to ask before step 8.

## 3. Look back

**Short path:** one question, answered from this session: *what cost more than ten minutes or was done twice?* Only
that is written down. Give each answer one landing by the table in `look-back.md` → *3b*
(`sed -n '/^### 3b/,$p'`); a rule changed for single sessions that waves also follow changes in the repository's
wave rules too. With no answer, read nothing more and write "Look back:
nothing cost more than ten minutes or was done twice" in the final message.

**Full path:** the ten points a to j and step 3b, in `look-back.md`.

## 4. Update the board

The profile's *Backlog*, *In flight* and *Done log*, by the repository's own rules. With GitHub issues, the same
moves are a comment, a label and a close (`gh api repos/<owner>/<repo>/issues/<n>…`). With no board, this step's
content goes in the final message and the next prompt.
- The finished item comes off the in-flight list, and its 3–5 line close-out goes where the repository writes
  close-outs. Never edit by hand a file the repository's automation writes (a stamped changelog, versions).
- Release the claim as the profile's *Claims* says (its script, unassigning the issue). For claim branches with
  no script (sessions often can't delete branches):
  ```bash
  git fetch -q origin "+refs/heads/claim/<ID>:refs/claims/<ID>"
  c=$(git commit-tree "origin/<default>^{tree}" -p refs/claims/<ID> -m "Released: <date and time> · done in PR #<n>")
  git push -q origin "$c:refs/heads/claim/<ID>"
  ```
- Follow-ups go in the backlog, each under an ID taken as the profile's *Item IDs* says, claimed first.
- A next session: write its opening prompt now and save it under the profile's *Next-session prompts*
  (`handoff.md`), so it rides in this commit.

If this session changed something users see or do and the profile's *User guide* doesn't describe it yet, run
`update-user-guide` before step 5.

Full path: `full.md` has the cases for unfinished items and open decisions.

## 5. Commit and push

- Run the profile's *Checks before a pull request* for every area this session touched, and its *Checks against
  the running app* for what changed. Docs-only changes need only the checks the repository runs on docs. If a
  check fails, fix the cause; never skip or disable a test to get green.
- Stage each file explicitly and read `git status` before each commit (why: `git add -A` sweeps in
  unrelated files). One commit for the wrap-up, with only the attribution lines the repository allows.
- Push with a plain `git push -u origin <branch>`. Never force-push.
- Pull request: if one from this session is open, the push updates it. Otherwise open one, as a draft, only for
  what must be on the default branch now (see the top of this skill); lessons alone go in the next session's
  prompt instead.

## 6. Validate with CI, and merge what is approved

- **Ask step 8's question while CI runs, not after** (why: the owner answers once instead of waiting to be asked):
  once the pull request is ready and the CI wait is started, give step 7's final message with the prompt and step
  8's question at once, with option 1 worded "…and archive once CI is green". On green, merge if pre-approved,
  re-check step 7's gates, then start, set 🏁 and archive as answered. On red, fix it first; ask again only if the
  fix changes what was asked (a new item, a new model) or a gate can't be met.
- Wait with one background command and one `send_later` safety net (`working-agreement` → *Git, pull requests and
  CI*): the script the profile's *How to merge* names, if it waits too; else a loop on
  `gh api repos/<owner>/<repo>/commits/<sha>/check-runs` until every run has a conclusion. Mark the pull request
  ready about a minute after its last push (why: sooner, CI can start on the older commit). Where the profile
  says a kind of pull request starts no run (often docs-only), no run counts as green for that kind only.
- If CI fails: read only the failing job's log, find and fix the cause, run the same check locally, commit,
  push, and wait again. Never skip, disable or loosen a test to get green.
- Merge only a pull request of a kind the profile or `CLAUDE.md` pre-approves (check that the diff really is only
  that kind), or one the owner said to merge in this session
  (`full.md`, step 2), and only with CI green on the final commit. Use the profile's *How to merge*; else
  `gh api -X PUT repos/<owner>/<repo>/pulls/<n>/merge -f sha=<40-char sha>`. The call can answer with a server
  error and still merge: read `pulls/<n>` → `merged` before trying again. If the default branch gained code this
  pull request's CI never saw, merge it in and let CI run again, unless the repository's script decides
  otherwise. Where a run starts on the merge commit, check it is green too.
- If the session subscribed to the pull request, unsubscribe once CI is settled (step 1b).

## 7. Report the outcome, gated

The process ends with one sentence, word for word, as the **very last sentence** of the session:

> **The finish-a-session effort is complete and the session can be safely archived.**

(why: the user archives on the strength of this sentence, and looks for it at the end, not in the middle.)

Write it **only when all of these hold**:
- the working tree is clean (`git status --short` is empty) and there are no stashes with needed work;
- everything is pushed (`git log @{u}..HEAD` is empty), and no local branch has needed commits on no remote;
- CI is green on the final commit (and on the merge commit, if a merge was made and it started a run);
- the claim is released (read it back: the claim branch's tip, the issue's assignee, the script's status);
- nothing needed is left in the scratchpad or temporary folders;
- the progress list matches the work: every step done, or taken off with the reason said (`working-agreement` →
  *Keeping the owner informed*);
- no scheduled task, subscription or background job remains unaccounted for (step 8's 10-minute timer is
  accounted for).

Otherwise, end instead with "It is **not** yet safe to archive this session.", after a list of exactly what
blocks it and what will unblock each.

Right before the final message, set the session title's status emoji (`working-agreement` → *Keeping the owner
informed*), so the owner sees the verdict in the session list: 🤝 with the archive sentence and an opening prompt
(🏁 once step 8 started the next session and `get_session` confirmed it), ✅ with the archive sentence and no
prompt, 🛑 with the "not yet safe" sentence when an owner action unblocks it, ⏳ when only CI's answer is awaited,
⚠️ when the session stopped early and released its claim. Strip any status emoji already there first; set it
again if a later reply changes the verdict.

The final message, short, in this order:
1. What was captured: commits (hashes), pull request link and CI status, merge (if any), external items and their
   state.
2. Board changes: items moved and added.
3. The look back: each lesson with its file, any rule changed in `CLAUDE.md`, and each process proposal or owner
   action filed, with its ID and goal (coordination, speed, tokens, CI cost); or that there was nothing, with the
   reason.
4. Full path only: recommendations for the user (`full.md`).
5. The next session's opening prompt, if there is one (`handoff.md`).
6. Last, on its own line: the archive sentence above, or the "not yet safe" sentence. Only step 8's question
   follows it: the options and the deadline line in the same message, or a tool call where step 8 says so.

## 8. Ask what happens next, never just announce it

**With an opening prompt** (🤝): read `handoff.md` and ask as it says (four options in the final message, a
10-minute timer, at most 2 unanswered starts in a row, the pop-up instead for a wave and the other cases it lists).
It also has how to start the session, and `start-refused.md` what to do when that is refused.

**With no opening prompt** (✅), with `AskUserQuestion` and no timer: **Archive this session (Recommended)** /
**Keep it open**.

**Archiving**, the order is fixed: (1) the handoff verified as `handoff.md` says, if one was asked for, (2) 🏁 (or
✅ with no handoff) set with `set_session_title` and read back with `get_session`, (3) re-check step 7's gates,
(4) give the new session's link, if any, and the archive sentence, (5) `archive_session` on this session
(`get_session` with no id gives it) as the very last call. Never call `archive_session` while the title lacks its
final emoji: an archived session is read-only and its title can't be fixed afterwards (one archived with 🤝 still
on it shows its handoff as unfinished for ever). If a gate fails at (3), don't archive: say what blocks it
and end with the "not yet safe" sentence.

If anything happens after the final message (a hook reports an unpushed commit, a late CI result, a user
question), deal with it, re-check the gates, and end that reply with the archive sentence again (or the "not
yet safe" sentence) and, if the answer is still open, the step 8 question again, so the last thing the owner sees
is always the current verdict and one choice.
