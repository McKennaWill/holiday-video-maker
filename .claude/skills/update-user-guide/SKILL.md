---
name: update-user-guide
description: Keeps a repository's user guide in step with the product. When a pull request changes something a user sees or does (a feature or its wording, a setting, a setup, upgrade or backup step, something new to try), it updates the guide named in the repository's profile in that same pull request; nothing else touches the guide. With no guide in the profile it says so and stops. Use when building such a change, or when the owner asks to update the guide.
argument-hint: "[optional: what changed]"
---

# Update the user guide

The guide changes only when its reader would notice, in the pull request that makes the change.

Read `working-agreement` and the repository's profile (`.claude/session-kit.md`) first; the repository's `CLAUDE.md` wins over this skill.

Notes from the user, if any: $ARGUMENTS

## Is there a guide?

The profile's *User guide* line names it (a folder with one file per part, or one file). **With none there, say so
in one line and stop**: don't start a guide unasked. If the repository plainly has one the profile doesn't name
(`docs/guide/`, `docs/user-guide.md`), say that instead and offer to record it.

## Does this pull request need it?

**Yes** if it adds or changes something a user sees or does: a feature or its wording, a setting, a setup, upgrade
or backup step, an environment variable or option they set, or something new to try on their own devices.

**No** for refactors, tests, CI, development scripts, dependency updates and fixes that leave the behaviour the
guide describes as it was. A version bump alone never needs a guide change: the guide says "version x or later".

## Edit it, in the feature's own pull request

1. **Find the place before reading.** A guide can be large: `grep -n '^#'` for the section, then read only its
   lines. A feature goes with the features, a setup or upgrade step with setting up, a check step with the checks.
2. **Leave alone what a tool writes.** If a header, a version history table or step numbers are generated (a
   release script, a CI job, a change file per pull request), put the text where that tool reads it and never edit
   its output by hand.
3. **Feature text:** describe what the reader sees and does, in the guide's own plain style: no code names, no item
   or pull request numbers, times as "3:30 PM". Say what is limited or left for later where the reader might look for it.
4. **Something to try:** if the guide has check steps ("do this, you should see that"), add one for anything new
   the reader can try themselves, and edit an existing step where its result changed.
5. **What's new:** if the repository keeps a what's-new list for users, add one to four short lines in plain words,
   the most important first. A change nobody would notice gets none.
6. **No counts that go stale**: not the number of tests, screens or settings; say only that all tests should pass
   and which ones skip.
7. **Keep its structure:** the headings other parts link to, and links that work where the guide is read (the
   served page, not only the repository's file view). Run the guide's own test or build if it has one.
8. Commit the guide with the feature, or as a `docs:` commit in the same pull request. No copies elsewhere (a
   shared drive, a wiki): a second copy goes stale.

A guide-only fix (wrong wording, a missing step) is a docs pull request of its own, merged as the repository's
rule for such pull requests allows (`working-agreement` → *Git, pull requests and CI*).
