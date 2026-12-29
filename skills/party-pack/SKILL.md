---
name: party-pack
description: Makes the party extras for a holiday video - a phone quiz guests play without an account ("Did you see that?" and "What happened?"), a vote, QR codes on the TV and on a printed sign, and printable guest and answer sheets. Use it when the video maker is making a video, or for a video that already exists, such as "make a quiz for our Halloween video", "add a QR code", "print quiz sheets" or "make a poll for the party".
---

# Party pack

Talk in plain words. Nobody needs to hear "skill", "artifact", "render" or "JSON".

`SKILL` below is this folder. `WORK` is the video's working folder (never inside the plugin). Once: `pip install -r SKILL/requirements.txt` (tests also need `requirements-test.txt`).

**Everything that needs the person happens before they approve the preview.** The link is inside the QR codes in the video, so the page is published and shared first. After the render there is nothing left for them to do.

## Order when making a video

1. The video maker's `check` has written `WORK/timeline.md`.
2. Write `WORK/quiz.json` (below).
3. `python3 SKILL/scripts/party.py page WORK --out WORK/party`
4. Publish `WORK/party/index.html` (below) and get the person to share it.
5. `python3 SKILL/scripts/party.py kit WORK --out WORK/party --url LINK` - sheets, sign, and the two QR cards into `scene.json`.
6. Run the video maker's `check` again, then make the preview.
7. At delivery, send `guest-sheets.pdf`, `host-answers.pdf` and `sign.pdf`. Say: keep the answers away from players.

Every command ends in `CHECK_OK`, `PAGE_OK` or `KIT_OK`. A failure ends in `..._PROBLEM`, and each line starting `FIX` says what to change; change it and run again.

## For a video that already exists

- With its `scene.json` and `timeline.md`: the same steps, but stop after step 5. Codes go on the printed sign only, because putting one on screen means making the video again. Say so.
- With only a video file: take a picture every 3 seconds (`ffmpeg -i VIDEO -vf fps=1/3 frames/%04d.png`), look at them, and write `timeline.md` with one line per thing that happens: `1:45 A cat looks over the sofa`. If it repeats and you ask a count question, add `"round": "10:00"` (its length) to `quiz.json`. Write only what you saw. Show the list to the person and ask them to correct it before writing questions.

## What to ask

Ask as little as possible; inside the video maker, fold these into its questions.
- "Which real people's names should never appear where guests can see them?" Also the town or street if it has come up. "None" is fine.
- Only if they want votes to come to them in one tap: a phone number or email. Tell them anyone with the link can see it. Default: none.

## quiz.json

See `SKILL/tests/example/quiz.json` for a whole one.

```json
{"title": "Noodle's Halloween quiz", "headline": "Did you see that?", "url": "",
 "private": {"names": ["..."], "places": []},
 "contact": null,
 "find":   [{"id": "f-cat", "level": "easy", "proof": "A black cat looks over the sofa"}],
 "recall": [{"id": "r-yarn", "level": "easy", "q": "What did Noodle bat?", "options": ["A sock", "A ball of yarn"],
             "answer": "A ball of yarn", "proof": "Noodle bats a ball of yarn"}],
 "poll":   [{"id": "p-stars", "q": "How many stars?", "options": ["5 stars", "4 stars", "3 stars"]}]}
```

- `proof` is words copied from one line of `timeline.md`. **Use nothing you know from anywhere else**, including the picture or what you meant to animate.
- Both games need at least two `easy` and two `hard` items. Easy ones are for young children: short, one clear thing to see. Hard ones are for adults: counts, small details, the thing that did not happen.
- A `find` item shows its `proof` to guests. Add `"text"` only to shorten it, using words from that line.
- `recall` types: a plain question has `proof`, and its answer uses words from that line. `"type": "count"`: `"count"` is the words to count; for a repeating video "in any 10 minutes" (the round) is added to the question for you. `"type": "first"` or `"last"` (every option from a different line) is allowed **only for a countdown video**, played once from the start: in a repeating video guests arrive at any moment, so order has no fair answer. `"type": "never"`: one invented option, the rest from the timeline.
- Game 1 is open while the video plays, so the check refuses a list that answers Game 2. Leave a few surprises out of Game 1 and ask about those.
- Positions of right answers are mixed for you. Aim for 6 to 10 finds and 6 to 8 questions.
- Colors and drawing follow the occasion. `"theme"` overrides: winter, newyear, valentines, spring, summer, halloween, harvest, birthday, plain.

## Publish the page and share it

With the artifact tool, publish `WORK/party/index.html` as a new page (title = the quiz title, icon "quiz"). It starts private, and only the person can change that. Give them these steps, with the link:

> Open this link while signed in. Press **Share** at the top. Where it says **Only you**, choose **Anyone with the link**. Done.
> To test it, open the link in a private window (or on a phone where you are not signed in). You should see the quiz.

Wait for them to say it works. Then use that exact link in step 5.

- No "Anyone with the link" choice (some plans, or a work account whose owner has turned outside sharing off), or no way to publish: use `kit ... --no-link`. Guests play on paper, the video has no QR code, and you say why. Do not offer a free host that deletes pages after an hour.
- They already have their own website: they upload `index.html` there and give you the https link.
- Changed the quiz later? Publish to the **same** page so the link and the codes keep working, and ask them to open Share and confirm guests get the newest version.

## Votes

Read `SKILL/references/poll.md` before talking about votes. Default, with nothing to set up: the guest taps **Copy my answers** (or **Send** where the phone offers it) and pastes it into a message to the host. **Nothing is collected by itself. Never say it is.**

## Privacy

The build stops if a listed name or place, a street address, an email or a phone number would reach guests (the chosen contact is allowed on the page only). Do not work around a stop: reword. Pet names are fine. The check cannot know a name nobody listed, so read the questions once yourself. The host answer sheet is for the host.
