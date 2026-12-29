---
name: ui-review
description: The UI review that repeats. The light pass runs an accessibility scan and compares it with the last one, uses the screens whose files changed since by hand (narrow width, dark, 200% text, reduced motion, keyboard), checks new parts against the design rules, fixes up to five small clear faults and files the rest by severity. "full" reviews every screen as a wave, once the owner says yes. With no user interface in the repository it says so and stops. Use when a scheduled task asks for it, or when the owner asks for a UI, design or accessibility review.
argument-hint: "[full | a screen's name]  (none = the light pass)"
---

# UI review

Arguments, if any: $ARGUMENTS

Read `working-agreement` and the repository's profile (`.claude/session-kit.md`) first; the repository's `CLAUDE.md` wins over this skill.

The facts are the profile's *UI review* line: the log (*Last full pass*, a *Runs* table, *Reports*), the last scan
(default `last-scan.md` beside the log), the design rules, how often it runs, and the scan command if there is one.

## Ground rules

- **Use the screens; don't only scan them.** A scanner finds almost nothing once its first findings are fixed. The
  useful findings are forms three screens long, changes lost without a question, the keyboard's place lost, and
  text covered or cut.
- **Fix small, file the rest.** At most five fixes a run, all in one pull request, and only a fault that is
  certain, needs no design choice, and is a few lines with a test: a word cut off, a touch area too small, a
  missing name, a colour pair under its ratio. Anything that changes what a screen says, holds or how it is laid out is filed.
- **A finding needs evidence:** the screen, the size and theme, and what was measured or what happened. A guess isn't one.
- **Not twice.** Search the backlog, the work in flight, the done log and earlier reports for it first, and keep
  the exceptions the owner made (the scan's allow-list).
- **Not this review's job:** ideas and new features (`ideas-review`), competitors and the backlog's order (`feature-review`).
- **Spend little.** No subagents in a light pass. At most eight screens by hand, screenshots at scale 1 and only of
  what you need to see. Read a changed screen's diff, not the whole file.

## Step 1: set up

1. **Find the UI**: the profile's *The product*, else the manifests and source (a web front end, server
   templates, a mobile or desktop app). **If the repository has none (a library, a CLI, a service), say so in one
   line and stop.** If this session can't run or open it (no browser, a native app), do steps 3 and 6 from the
   code and the diffs alone, and put *not run: scan, by-hand pass* first in the report.
2. Work on the session's branch, restarted from the default branch. If an earlier run's pull request is open
   (title starting `UI review`), continue it instead of starting a second run.
3. Read the top of the log (*Last full pass*, the newest report). With no log this is the first run: ask before
   creating it (`working-agreement` → *The repo profile*) and choose the eight screens by use. Choose the pass:
   - the argument is `full`: go to *The full pass*;
   - the argument names a screen: do steps 3 to 7 for that screen only, without the scan;
   - otherwise the light pass. If the last full pass was 75 or more days ago, still do the light pass, and ask about
     the full one in step 7.

## Step 2: scan and compare (start it, and go on with step 3 meanwhile)

1. Build the app and start it locally on a fresh database (the profile's *How to run it locally*).
2. Run the scan in the background, its output (JSON if it can) to a file in the scratchpad:
   - the profile's scan command, if it names one;
   - else, if the session has a browser, a Playwright script in the scratchpad that opens each screen and state
     (signed out, each role, an open form, an empty list, an error) at each size and text setting the app supports,
     and runs axe-core on it (`@axe-core/playwright`). A scan of the first page alone proves little. Offer to keep
     the script in the repository;
   - else no scan: say so in the report.
   A large app scans faster in parts side by side, each with its own server and database.
3. Compare with the last scan, screen by screen and rule by rule: new, more, fewer and gone faults, new screens,
   screens no longer scanned, screens not reached. Look at each:
   - **a new fault:** open its screenshot and its element. If the engine's version changed, it may be a new rule;
   - **not reached, or no longer scanned:** usually a renamed button. Repair the state in the scan script; it counts
     as one of the five fixes.
4. A Content-Security-Policy violation in the browser's console is a finding too.

## Step 3: what changed

1. The last scan's file records its commit. The checkout may be shallow, so fetch it first:

   ```bash
   git cat-file -e <commit> 2>/dev/null || git fetch --depth=1 origin <commit>
   git diff --stat <commit> origin/<default> -- <the UI's source folders> ':!*.test.*'
   ```

2. Turn the files into screens a person would name ("the sign-up form"). A shared part or a stylesheet counts as
   the screens it shows on most. Choose at most eight: first what someone relies on (health,
   safety, money, a deadline), then the screens used daily, then the biggest changes. List what was left out.
3. A changed screen with no state in the scan script gets one, as a fix.
4. Diff the stylesheets or theme files for new colours, sizes and parts, and compare each with the design rules
   (with none, with the same part elsewhere in the app). A part that is right but not described gets its section
   there; one that repeats an existing part another way is a finding.

## Step 4: use the changed screens by hand

While the scan runs, start another instance on its own port and database, and drive it with a Playwright script
in the scratchpad. Give it real-looking data: long names, a full list, an empty list. For each screen **do its job
from start to finish**, then:

| Look at | How | What goes wrong there |
|---|---|---|
| Narrow | 360 × 800, touch | Anything past the edge (measure the container's own `scrollWidth`), touch areas under 24 px, or 44 px for a main control |
| Length | the form's `scrollHeight` over the viewport's | A form of more than about two screens; the thing used most is below the fold |
| Dark | `colorScheme: 'dark'` and the app's own theme setting | A colour that doesn't follow the theme; text on a tint under 4.5:1 |
| 200% text | the root font at 200% before the page loads | Words cut or overlapping. Count the letters that can be read, not only whether the text wraps |
| Reduced motion | `reducedMotion: 'reduce'` | An animation still running (`document.getAnimations()`), or something that only shows by moving |
| Keyboard | Tab, Enter, Space, Escape and the arrows; no mouse | Focus lost to the top after an action, a dialog that Tab leaves, no visible ring, Escape that loses typing |
| Lost changes | type, then close, go back or click outside | Work gone without a question |
| What a refusal says | an empty or wrong value, the server stopped | No message, a message far from its field, or no way on |
| Other surfaces | each size and input the app is built for (a wall screen, a remote's arrows) | Titles cut to a few letters, focus lost or in an odd order, text too small at the real distance |

Measure a frame or two after an action, and each text node's own rectangles (a range over the element lets hidden
screen-reader text in). Look at the screenshots: a word broken in two overflows nothing, and a pass over zero
elements proves nothing.

## Step 5: fix the small ones

Choose at most five by the rule above. For each: a test that fails first, the fix, then the screen again. If one
grows past a few lines, stop, undo it and file it. A fix makes this a code pull request, with the profile's checks.

## Step 6: write it up

1. **File** what isn't fixed, by severity, in the profile's backlog (IDs and claims as the profile says):

   | Level | Means | Goes |
   |---|---|---|
   | Critical | Someone can't do the task: no keyboard or screen-reader path, unreadable text, a trap | Top of the backlog, ahead of features |
   | Serious | The scanner's impact *serious*, or a WCAG AA failure with a workaround | Near the top, grouped by shared part |
   | Moderate | Hard but possible; inconsistent with the design rules | Later, grouped per screen |
   | Minor | Polish, best-practice rules | One line for all |

2. **Report** at the top of the log's *Reports*, newest six kept: the scan (states, what changed), the screens used
   by hand and those left out, the findings (screen, evidence, severity, *fixed* or its ID), and what was not
   tested (a real screen reader, as a rule).
3. **Save the scan** as the last scan: when, the commit, the engine's version, then a line per screen with its
   faults (rule, impact, elements). After a fix, commit and scan again first, so the saved one is the app as it
   will be. Never save a partial scan over a whole one: the rest would look gone next time.
4. Add a row to the log's *Runs*, and set the review's "last run" where the backlog keeps one.
5. Commit, push, open a draft pull request titled `UI review <date>`, and merge it only as
   `working-agreement` → *Git, pull requests and CI* allows; otherwise mark it ready and tell the owner.

## Step 7: end

- Ask the owner only about a finding that needs their choice, one question at a time, and only if it is critical
  or serious. The others wait in the backlog.
- If the last full pass is 75 or more days ago, ask: *Start the full pass now* (recommended) · *Next time* · *Skip
  this quarter*. Never start it without an answer.
- Last message, five lines or fewer: what the scan said, how many screens were used, what was fixed, what was filed
  with the worst first, and when the next pass is.

With nothing found, still save the scan and add the row: the next pass counts from it.

## The full pass

Every three months, or when the owner asks. It is a wave of sessions and costs a lot of the usage limit, so the
owner says yes first (asking for `/ui-review full` is that yes).

1. Do steps 1 to 3 of the light pass: the sessions start from today's scan and the list of what changed.
2. Split the app into three to seven groups of screens, the design rules being the first. File one backlog item
   per group. Each brief says: read the group's last review file and what was fixed since; do step 4 above over the
   whole group, not only what changed; say for each old finding *fixed*, *still open* or *back*; add the new ones;
   write the result in the group's own review file beside the log, with a dated row under *Runs*. The same
   five-fix rule holds for each session.
3. The design-rules group goes first and alone: the others compare with what it writes. Then run the rest with
   `orchestrate-wave`, two or three at a time: their fixes meet in the shared stylesheets.
4. When all have merged, scan once more, save it, set *Last full pass* in the log, and report as in step 6.
