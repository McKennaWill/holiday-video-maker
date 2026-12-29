# The repo profile: `.claude/session-kit.md`

One Markdown file per repository with the facts the session-kit skills need. Every key is optional. A skill that
needs a missing one looks where the repository already says it, then uses the default below, and offers to record
it at its end (`SKILL.md` → *The repo profile*). Copy the block, fill in what is known, delete the rest.

```markdown
# Session kit profile

## Work
- Backlog: docs/board/backlog.md            <!-- a file, or "GitHub issues" (with a label, if one marks them) -->
- In flight: docs/board/in-flight.md         <!-- or "GitHub issues labelled in-progress", or "none" -->
- Done log: docs/board/done.md               <!-- or "closed issues", or "none" -->
- Next-session prompts: docs/board/next/     <!-- one <ID>.md per saved opening prompt -->
- Plans: docs/plans/
- Item IDs: T-<n>, lowest unused             <!-- or "issue numbers" -->
- Claims: a `claim/<ID>` branch whose tip commit says Claimed: or Released:   <!-- or "assign the issue", or a script -->
- Process rows: <the backlog section or issue label for proposed changes to how sessions work>
- Owner actions: <the backlog section or label for things only the owner can do>
- Shared numbers: <what two sessions would both take "the next" of, or "numbered at merge">
- Wave limits: 8 items in flight, 3 builders at once

## Checks and merging
- Default branch: main
- Checks before a pull request: <one command, or a list>
- Checks against the running app: <commands, or "none">
- Pre-approved merges: none                  <!-- e.g. "Markdown-only PRs", "any PR with green CI and the app checks" -->
- How to merge: <a script, or "gh api -X PUT repos/<owner>/<repo>/pulls/<n>/merge -f sha=<sha>">
- CI: starts on ready PRs only? typical run time? a monthly minutes limit? a minutes log or script?
- Stuck work sweep: <a script, if any; times of day; limits if not 45 min green, 90 min red, 6 h draft, 3 h idle>

## What sessions learn
- Lessons: docs/lessons/                     <!-- one file per topic -->
- Rules every session needs: CLAUDE.md

## Reviews (each: its log, and how often)
- Process review: docs/research/process-review.md, monthly
- Security check: docs/security/checks.md, monthly
- Feature review: docs/research/feature-review.md, comparison in docs/research/competitor-comparison.md, fortnightly
- Ideas review: docs/research/ideas-review.md, weekly
- UI review: docs/reviews/ui-review-log.md, last scan in docs/reviews/last-scan.md, design rules in docs/design-system.md, scan command <if any>, monthly

## The product
- What it is, and who uses it: <one line>
- How to run it locally: <commands>
- User guide: docs/guide/                    <!-- or one file, or "none" -->
- Model defaults: <only where they differ from the working agreement>
```

## Defaults when the profile and the repository are silent

| Fact | Default |
|---|---|
| Default branch | `git symbolic-ref --short refs/remotes/origin/HEAD`, else `main` |
| Repository | `git remote get-url origin` (owner and name) |
| Backlog, in flight, done | GitHub issues if the repository uses them; else none: say so, and don't create one unasked |
| Item IDs | issue numbers; with no tracker, a short slug for the work |
| Claims | none: check open pull requests and, where the session can, other sessions' titles for the same work |
| Checks | what CI runs (read the workflow), else the manifest's lint, typecheck, test and build scripts |
| Pre-approved merges | none: every merge is the owner's |
| Lessons | `docs/lessons/` once the owner says yes; until then, in the final message and the next prompt |
| Review logs | the paths in the block above, once the owner says yes |
| User guide | none |
