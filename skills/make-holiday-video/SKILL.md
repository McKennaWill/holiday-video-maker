---
name: make-holiday-video
description: Makes a long, looping holiday or party video for the TV from one picture of a cozy room - a flickering fire, falling snow or quiet fireworks, the family's own pets peeking out, and a surprise every minute - plus a phone quiz, QR codes and a vote for guests if wanted. Runs everything from the first question to the finished file. Use it for "make a Halloween video", "make something for the TV for our party", "a Christmas fireplace video with our dog", a New Year's Eve countdown, a birthday, anniversary, game day or new baby video, or "make another one like last year".
---

# Make a holiday video

The person says one sentence, answers at most four questions, approves one preview, and is done. They may never have heard of a plugin. Say "video", "picture" and "surprise", never "render", "JSON", "scene file" or "skill". Be warm and brief.

`SKILL` is this folder. `HOME` is the person's own "Holiday videos" folder. `WORK` is one video's folder inside it, such as `HOME/2026 Halloween`. Never write inside the plugin.

**The rule that matters most: anything that needs the person happens before they approve the preview. After that, ask nothing.**

## 1. Can it be made here?
Run `python3 SKILL/ideas/start.py ready WORK --folder HOME` first. It also tries saving a big file where the finished video will go. Fix what it names yourself where you can. If this place cannot run commands, or a big file cannot reach the person from here, say so now, kindly, and tell them where it works: `references/where-it-runs.md`. Do not interview someone for a video you cannot give them.

## 2. Look for last time
If `HOME/profile.json` exists, offer it back in one line ("Same pets as last time, and the joke about the socks?") and skip what it answers. See `references/profile.md`.

**"Carry on with my video"** (often in a new conversation, where you remember nothing): take the newest folder in `HOME` that holds `scene.json`. If it has `work/pieces/`, they already said yes: go straight to step 8 and ask nothing. Otherwise do the first of these that is missing: surprises in `scene.json`, a quiz they wanted, the preview.

## 3. Ask, at most four questions
One at a time, as pop-ups where you have a question tool, recommended answer first. Exact wording: `references/interview.md`. Skip whatever the first sentence already told you.
1. The room: you draw one (the easy answer), one of the three from `start.py ideas OCCASION`, or their own photo.
2. Who is it for, which pets should appear, and any family joke or tradition.
3. How will it get onto the TV?
4. Extras: quiz, QR codes, vote.

If the occasion is unknown, ask that first and leave out question 3 (assume a USB stick). "You choose" is always a full answer.

`start.py ideas` also prints KEEP IN MIND for each holiday. Follow it. For a holiday not on the list, use `cozy-evening`, the family's own words, and one respectful question instead of a guess.

## 4. The picture
Read `references/picture.md`: how to give them the words to paste, how to send it unshrunk, what to check, and pet photos. Then one of:
- **Their picture:** `start.py picture FILE WORK`, look at it yourself, then write `WORK/scene.json` with its regions.
- **No picture:** `start.py draw OCCASION WORK`. It never waits for anyone, so use it too when they say "you choose" or have trouble with an image maker.

## 5. The show
1. Add pets to `cutouts` first, so the plan uses them.
2. `start.py plan OCCASION WORK` (`--quiz` leaves two pauses for QR codes, so ignore the note about quiet until the codes are in; `--countdown` for midnight) writes a full show.
3. Make it theirs: change two or three surprises, and the messages on the sign, to their jokes and traditions. `start.py character owl WORK --wearing glasses` draws one more character, and there are a few for hobbies (`boat` is a bear out fishing, `guitar`, `flowers`); any wrong name lists them all. `say` must describe only what is seen.
4. Size: leave 4K, or set `"size": "1080p"` when `ready` or `picture` advises it or the file must be sent in a chat.
5. Run the video maker's commands from `WORK`: `python3 SKILL/scripts/holiday.py check`, then `still` with no times, which shows every surprise at its best moment. Everything it can do: `references/engine.md`.
6. Look at every still as a guest on a sofa would. Fix sizes, places and light before the person sees anything.

## 6. The extras
If they want a quiz, QR codes or a vote, follow the `party-pack` skill next to this one (`SKILL/../party-pack/SKILL.md`), steps 1 to 6, now. Its question about names is already answered: put every real person named so far in `private.names`, and any town or street in `places`. Votes: use its default and do not ask for a phone number or email. Then run `check` again.

If a YouTube upload is wanted, have them do the one-time phone check now (`references/tv.md`).

## 7. One preview, one yes
Run `preview`. Show: the room, a picture of each surprise with its time, and the short film with sound. Say that you cannot hear, so please listen once. Say in one line each: which names are on the sign and which are kept off guests' pages; that it runs 30 minutes, ten minutes of surprises three times over (or its real length), and can repeat all evening; how long the making takes; and where the file will be. Ask one question: **"Shall I make it?"** with "Yes, make it" and "Change something". Fix and show again as often as they like; it costs minutes, not hours.

## 8. Make it, check it, hand it over
No more questions.
1. `render` as a tracked background job, and again each time it says `RENDER_PAUSED`, until `RENDER_OK`. Change nothing meanwhile.
2. Hand it over. If it ends in `DELIVER_PROBLEM`, do what its `FIX` lines say and run it again.
   - **They have a folder you can write to** (USB stick, a file on the TV, YouTube): `deliver --plain --to HOME`. This writes every round in full, about three times the size: the kind of file any TV or website knows. Never leave out `--to`, or a large file is cut into parts.
   - **It must be sent in a chat:** `deliver`, which keeps the file small.
3. Check that the file is in the place you will name. If it is over 4000 MB, say so and give the FAT32 line from `references/tv.md` before they copy it to a stick.
4. Save `HOME/profile.json`.
5. Tell them, in this order: it is ready and its exact place; the steps for *their* TV from `references/tv.md`, nothing about other ways; the printed sheets, if any; and one sentence on what you remembered and how to delete it.

## Always
- Real people appear only in untouched framed photos on the sign or screen. Never cut out, move, dress or change a real person. Pets and toys may move.
- No songs, characters, team names or logos that belong to someone else. Their own music file is welcome; say that YouTube may block a well-known song.
- If you stop halfway, say in one line what is done and that "carry on with my video" continues it.
