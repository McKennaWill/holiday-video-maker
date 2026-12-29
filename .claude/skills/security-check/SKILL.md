---
name: security-check
description: Defensive security check of the repository's own code - dependency audits, a code review of authentication, authorization per role, secrets, input handling, outbound requests and CI, a test per role boundary, and a probe of a local test instance only. Always writes an entry to the repository's security log; open findings stay private (a private draft security advisory where the repository is public). Use when the user types /security-check, when a scheduled task asks for it, or after a change to sign-in, roles, tokens or secrets.
argument-hint: "[optional: areas to focus on, or 'quick' for steps 0–2 only]"
---

# Security check

A defensive check of this repository's own code and a **local test instance only**. How often it runs is the
profile's *Security check* line; run it also after any change to sign-in, roles, tokens or secrets.

Read `working-agreement` and the repository's profile (`.claude/session-kit.md`) first; the repository's `CLAUDE.md` wins over this skill.

Notes from the user, if any: $ARGUMENTS

Ground rules:
- **Never point anything at a deployed system**: not the owner's production or staging, not a third party's
  service, no host other than `127.0.0.1`. Use a fresh local database or data directory. If the app can't be run
  locally, step 4 is skipped and the entry says so.
- **Don't download or run attack tools or frameworks**, however well known. The checks use the repository's own
  code, its package managers' audit commands, and scripts written in this session that read like ordinary tests.
- **Findings stay private** until fixed: never in an issue, a pull request comment or anywhere public, and never
  how to exploit one in a commit message (say "a finding in X"). Check the repository's `private` flag
  (`gh api repos/<owner>/<repo> --jq .private`; unreadable counts as public). **Private**: record open findings in
  the security log and the backlog. **Public** (its files are public too): each open finding goes in a draft
  security advisory on the repository (`gh api -X POST repos/<owner>/<repo>/security-advisories`; a draft is
  private to its administrators), and the log and backlog say only "1 open finding (advisory)"; the details go
  into the repository once the fix is merged. If this session can't write advisories, give the owner the text to
  paste in (Security → Advisories → New draft advisory).
- Read only what each step needs; give wide searches to a cheaper subagent and ask it for file:line results only.
- Fixes are code: tests first, the repository's normal rules, the owner's yes before merging. This skill finds and
  records; it fixes only what the user asks for in this session.

## Before step 0: can this session write the record?

Every run leaves an entry in the security log (the profile's *Security check* path; default
`docs/security/checks.md`, created with the owner's yes), whatever happens. Why: a scheduled run once had no
repository attached, checked nothing, and left nothing behind but a chat message. So first:

- The repository is checked out (`git rev-parse --show-toplevel`) and `git fetch origin <default branch>` works. If
  not, attach it with push access where the session can, and clone it.
- **If it still can't be reached, nothing was checked: say so in the first line of the reply ("NOT RUN: <why>") and
  notify the owner if a tool for that exists.** Don't call it a run, and don't describe findings as "none": nothing
  was looked at.
- If the repository is there but a later step can't run (no database, a package registry out of reach), carry on:
  the entry says which steps were skipped and why. A run cut short still writes its entry (step 5) with what it has.

## 0. Since last time

Read the last entry in the log. List what changed since its commit: `git log --oneline <commit>..origin/<default>`
and `git diff --stat <commit>..origin/<default>`. With no earlier entry this is the first run: walk the whole
checklist. Find the stack and the security-relevant code from the repository itself (manifests, the CI workflow,
where routes are mapped, sign-in and sessions, where tokens and keys are stored, where the app calls out), and
give extra attention to changed files there. Re-check every open finding.

## 1. Dependency audit

For each ecosystem the manifests show, run its audit: for example `npm audit --omit=dev` (then `npm audit`;
dev-only findings are lower priority), `dotnet list package --vulnerable --include-transitive`, `pip-audit`,
`cargo audit`, `govulncheck ./...`. Use only an audit tool that is already installed or is the package manager's own.
Note outdated packages with known fixes; major-version jumps go in the backlog, not this session.

## 2. Code review

Run `/security-review` on the changes since last time if the session has it. It compares the branch with
`origin/HEAD`, which a cloud clone may lack; if it refuses to start, review those changes by hand and say so in the
entry. Spend the rest on this checklist, across the whole codebase where an item is short to check:

1. **Every entry point has an authorization rule.** List the mapped routes, handlers, jobs and message consumers
   (grep the framework's mapping calls) and check each requires a role or is deliberately anonymous (health, first
   setup, sign-in, static files). The anonymous ones should be a short list pinned by a test; anything anonymous
   that isn't on it is a finding.
2. **Each role reads and writes only what it needs.** Take the roles from the auth code, least privileged first
   (a device or service credential, a restricted account, a member, an admin). Nothing that writes, or reads other
   people's private data, is open to a role that doesn't need it; a per-user resource checks the owner, not only the role.
3. **Privileged writes are checked on the server**, not only hidden in the UI: accounts and roles, connections to
   outside services, settings, anything destructive.
4. **Authentication and sessions.** Cookie flags (`HttpOnly`, `Secure` behind HTTPS, `SameSite`) or the token's
   lifetime and storage; sign-in rate limit and lockout; a session re-checked after a role change, removal or
   sign-out; one-time codes (setup, pairing, reset, invitation) that expire and can't be reused; any recovery path.
5. **Secrets and tokens.** Stored protected at rest, never logged (also not in error text or request traces),
   never sent to a client that doesn't need them; nothing secret in config files, example env files, CI logs or the
   period's git history.
6. **Input and output.** Queries or shell commands built from strings; HTML or Markdown rendered from user text;
   file paths and uploads from user input; deserialization of untrusted data; error responses without stack traces.
7. **Outbound requests.** List every place the app fetches an address a person supplied: each goes through one
   guard that refuses private and loopback addresses at connect time, not only when the address is saved. Calls to
   a named service go only to that service's hosts. A fetch that skips the guard, or a new one off the list, is a finding.
8. **Trust at the edge.** Forwarded headers trusted only from the proxies the deployment needs; CORS and allowed
   origins no wider than needed; debug and admin endpoints off outside development.
9. **CI and supply chain.** Workflow tokens with least permission; no secrets reachable from a fork's pull request
   (`pull_request_target`, a workflow that runs untrusted code with secrets); third-party actions pinned; lockfiles
   committed; install or build scripts that fetch and run remote code.

## 3. Role-boundary tests

For each gap found in step 2, and for any boundary not yet covered, write a failing test first in the repository's
own suite, beside the tests it extends: anonymous → every protected entry point; each role → what the next role up
may do; one user → another's resource; a removed or demoted account's old session; an expired or reused one-time
code. Prefer a sweep over the list of entry points to a test per endpoint: it covers a new endpoint the day it is
added. A test that passes is coverage kept for good; a test that fails is a finding (fix only with the user's
yes). Run the whole suite, not only the new tests.

Skip this step and step 4 when the arguments say `quick`.

## 4. Probe a local test instance

Only if the repository runs something that listens. Start it as the profile's *How to run it locally* says, on
`127.0.0.1` with a fresh database. With `curl` and, where the session has a browser, a short script kept in the
scratchpad (not committed unless the user asks), check from outside:
- Response headers: `Content-Security-Policy`, `X-Content-Type-Options`, `Referrer-Policy`, frame options, HSTS
  when HTTPS is on; no server or version leaks.
- Unauthenticated requests to each protected endpoint answer 401 or 403 in the app's standard error shape. Probe
  after any first-run setup: before it an app may answer every call the same way, which proves nothing.
- The sign-in limit trips after the configured number of attempts and recovers.
- The least privileged credential can't call a write endpoint; a signed-out session's cookie or token, sent again
  by hand, no longer works.
- The profile's checks against the running app still pass afterwards (the probe didn't break anything).
Stop what this session started when done.

## 5. Record (always, also when nothing was found)

A run without an entry on the default branch didn't happen as far as the next run and the owner can tell. Do all
of this before the final reply, also when every step passed, when steps were skipped, or when the run is cut short:

1. Add an entry at the top of the log: date (US Central), the commit checked, the version if the project has one,
   then one line per step (*Since last check*, *1 Dependencies*, *2 Code review*, *3 Boundary tests*, *4 Local
   probe*, *Open findings*, *Skipped*), "none" where a step found none, and what was skipped and why. Severity:
   **high**, someone without the right role can read or change users' data or secrets; **medium**, a defence is
   missing but there is no direct path; **low**, hardening. Re-list findings still open from earlier entries with
   their status.
2. Add each new finding to the profile's backlog as one line and mark fixed ones (public repository: only the
   advisory reference, see Ground rules; with no backlog, the log entry is the record).
3. If the backlog or profile keeps a "last run" date for this check, set it in the same commit as the entry, never
   without one: a date there must always have an entry under it. In a wave, the orchestrator owns the board
   (`orchestrate-wave`): give it the lines and the date instead.
4. Commit the Markdown alone on a branch from the default branch, push, open a draft pull request, and merge it only
   if such a pull request is pre-approved (`working-agreement` → *Git, pull requests and CI*); otherwise mark it
   ready and tell the owner. New tests go in a second pull request (tests only) under the rule for code. Fixes wait
   for the owner's yes.
5. **Check the record landed** when merged: `git fetch origin <default>` and
   `git show origin/<default>:<log> | grep -n "^## <the entry's date>"` prints the entry's heading. If the push, the
   pull request or the merge failed, or the merge waits on the owner, say so in the first line of the reply; if
   nothing could be pushed, put the entry's text in the reply so the owner can paste it in.

Report to the user: where the record is (the pull request), findings by severity, tests added, what was skipped
and why, and when the next check is due.
