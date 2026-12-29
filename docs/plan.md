# The plan

For people making their own holiday video. Nobody using it needs to know what a skill, a repository or a render is.

Nothing in this repository may come from a real family: no names, pets, photos, places, team logos or songs with rights attached. Examples use made-up people and pets. This applies to the git history too.

## What "one click" means
1. **Install once**: add one repository link, or open one plugin file.
2. **Say one sentence**: "Make a Halloween video."
3. **Answer at most five questions**, each with a recommended answer. "You choose" is always allowed.
4. **Approve one preview.**
5. Nothing more. Render, checks, delivery, quiz page and signs follow without a person. Anything that needs a person (a sign-in, a poll form, a share setting) is asked for before the preview is approved, never after the render.

A finished video is the default even if every optional part is declined.

## The contract between the parts (shareable edition)
One plugin with two skills: `make-holiday-video` (the front door, which also runs the party pack) and `party-pack` (usable by itself for an existing video).

**`scene.json`** describes a whole video. Places are fractions of the picture, 0 to 1, from the top left. Times are `"m:ss"`.
```json
{"version": 1, "title": "Halloween at our place", "occasion": "halloween",
 "picture": "room.png", "size": [3840, 2160], "fps": 30, "loop": "10:00", "repeat_to": "30:00",
 "regions": [{"id": "hearth", "type": "fire", "box": [0.05, 0.6, 0.2, 0.8]},
             {"id": "sky", "type": "sky", "polygon": [[0.4, 0.1], [0.95, 0.1], [0.95, 0.4], [0.4, 0.45]], "show": ["snow"]},
             {"id": "sofa", "type": "object", "polygon": [[0.42, 0.66], [0.75, 0.66], [0.78, 0.92], [0.4, 0.92]]}],
 "cutouts": [{"id": "cat", "file": "cat.png", "name": "a black cat"}],
 "events": [{"at": "1:45", "do": "peek", "who": "cat", "behind": "sofa", "for": 15, "say": "A cat looks over the sofa"}],
 "screen": [{"text": "Happy Halloween"}],
 "sound": {"bed": "fire", "songs": []},
 "cards": [{"url": "LINK", "title": "Did you see that?", "line": "Scan to play along", "at": ["0:35"], "hold": 40, "place": "right"}],
 "countdown": null}
```
- The engine owns the format, its checker and the list of region types and effects. An unknown word is an error that names the allowed ones.
- A region of type `object` draws nothing. It is something solid to hide behind, so `behind` always names a region.
- Region types, surprises and their settings: `skills/make-holiday-video/references/engine.md`. A whole example with its `timeline.md`: `skills/make-holiday-video/scripts/examples/halloween/`.
- `say` is the plain sentence for guests. From it the engine writes **`timeline.md`**, the only source of facts for the quiz.
- `cards` holds the QR codes. The party pack writes them; the engine draws them.
- `profile.json` (people, pets, jokes, taste, past videos) belongs to the front door. It lives with the user's own files, never in the plugin.

**Commands**, the same for every room, run from a working folder outside the plugin:
`check` (is it valid, does anything clash) · `still TIME...` · `preview` · `render` (continues where it stopped, in passes under two hours) · `deliver` (checks the finished file and says exactly what to do next).
They are run as `python3 <plugin>/skills/make-holiday-video/scripts/holiday.py check`. `check` writes `timeline.md`: a table `| Time | Seconds | Who | What happens | Again at |`, then what is there all the time, the screen messages and the QR card times.
Each ends with one clear word on its own last line: `CHECK_OK`, `STILL_OK`, `PREVIEW_OK`, `RENDER_OK` (or `RENDER_PAUSED`: run it again), `DELIVER_OK`. A failure ends with `..._PROBLEM`, and each line starting `FIX` says what to do about it. Lines starting `NOTE` don't stop anything.

## Who owns what
| Part | Folders | Notes |
|---|---|---|
| Video maker (engine) | `skills/make-holiday-video/scripts/`, `skills/make-holiday-video/references/engine.md` | Owns `scene.json`, its checker and the five commands |
| Easy start (front door) | `skills/make-holiday-video/SKILL.md`, the other `references/`, `ideas/`, `README.md`, `.claude-plugin/` | Interview, picture prompts, starter ideas, install, profile |
| Party pack | `skills/party-pack/` | Quiz, poll, QR codes, sheets |

`docs/starting-code/` holds working code from an earlier private project, already cleaned. Use it as a starting point, adapt it to the contract, and delete each piece once its replacement works. Its coordinates belong to one particular picture: never carry them over.

## Lessons already paid for
- Check at real viewing size. Details that look fine enlarged vanish on a TV across the room.
- Slow and varied. Nearly everything was too fast the first time. Neighboring things that move in step look fake.
- Guests said surprises went by too quickly: 15 to 20 seconds each, with quiet stretches under 40 seconds.
- One surprise at a time, and the same pet is never in two places.
- A pet cutout must match the room's light, sit on something, cast a soft shadow, and be the right size next to the furniture. Any flat cut edge needs hiding behind something.
- Every frame is a pure function of time, so pieces can be drawn alone and joined, and the loop closes exactly.
- Real people appear only in untouched framed photos. Never alter a real person's face or body.
- Never change code during a render. One heavy job at a time: a 4K worker uses about 2.5 GB.
- A 30-minute 4K video took about three hours on four processors. Drawing a shorter loop once and repeating it without redrawing is much faster.
- A cloud machine sleeps a few minutes after a turn ends unless a tracked background job is running. Render in passes under two hours.
- The chat can't send files over 400 MiB.
- Claude can't hear the sound. Measure it, and ask the person to listen.
- A QR code must exist before the render, and needs size: one on a small on-screen sign can't be scanned from a couch.
- Countdown: put midnight at a round time in the file, show a "press play at 11:50" card first, and look at the clock at every whole minute.
