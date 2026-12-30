# The video maker: everything scene.json can do

For Claude. Read this when you write or change a `scene.json`, place something on a new picture, or run the video maker. The person never needs to see it.

- [Run it](#run-it) · [A first scene](#a-first-scene) · [Placing things on a new picture](#placing-things-on-a-new-picture) · [Regions](#regions) · [Cutouts](#cutouts) · [Surprises](#surprises) · [Screen](#screen) · [QR cards](#qr-cards) · [Countdown](#countdown) · [Sound](#sound) · [The whole video](#the-whole-video) · [Times and sizes](#times-and-sizes) · [Limits](#limits) · [Where everything comes from](#where-everything-comes-from)

## Run it
From the folder that holds `scene.json` and its pictures. Never work inside the plugin.
```
python3 SKILL/scripts/holiday.py check              is it right? writes timeline.md
python3 SKILL/scripts/holiday.py still 0:20 1:50    those moments, in stills/, all together on stills/sheet.jpg
python3 SKILL/scripts/holiday.py preview            a short film of every surprise, with sound
python3 SKILL/scripts/holiday.py render             the video
python3 SKILL/scripts/holiday.py deliver            checks the finished file and says what to do next
```
The first run gets the drawing tools by itself (`setup` does only that). It needs the internet once.

**Read the last line.** `CHECK_OK`, `STILL_OK`, `PREVIEW_OK`, `RENDER_OK`, `DELIVER_OK`: go on. `..._PROBLEM`: do what each `FIX` line says. `NOTE` lines are worth a look but stop nothing. `SEND` names the files the person should get.

**render** draws in 20-second pieces and keeps them. Run it as a tracked background job with a time limit of two hours (`timeout: 7200000`); the usual limit of 30 minutes would cut it off. It stops by itself after 100 minutes with `RENDER_PAUSED`: run the same command again. The same goes after a crash or a restart. After a change, only the pieces that look different are drawn again.
Settings: `--minutes 25` for shorter passes, `--workers 2` to leave room for other work, `--quality 23` for a smaller file (19 is standard; higher is smaller).

**deliver** checks the finished file, writes it to `finished/`, and prints its size.

| Add | What it does |
|---|---|
| `--to FOLDER` | Puts it straight in a folder the person chose, in one piece. Files already there are never covered up: a second one gets `-2` in its name |
| `--limit 30` | The largest file, in MB, that can be handed over from here. Normally 380, for a cloud session. An ordinary chat takes much less |
| `--smaller` | Makes one smaller, less sharp file that fits the limit, instead of parts. It says so when the limit is too low |
| `--plain` | Writes every round in full, if a TV does not play the file properly |

Over the limit, it first stores one round of pictures and plays it several times (the sound is complete). If that is still too big, it is cut in parts, with `JOIN-on-Windows.bat` and `JOIN-on-Mac.command` to put them together by a double-click.

## A first scene
`holiday.py example halloween FOLDER` (or `winter`, `new-year`) makes a complete folder to try or copy from. Smallest useful scene:
```json
{"version": 1, "title": "Our evening", "picture": "room.png",
 "regions": [{"id": "hearth", "type": "fire", "box": [0.05, 0.6, 0.2, 0.8]},
             {"id": "sofa", "type": "object", "polygon": [[0.42, 0.66], [0.75, 0.66], [0.78, 0.92], [0.4, 0.92]]}],
 "cutouts": [{"id": "cat", "file": "cat.png", "name": "a black cat"}],
 "events": [{"at": "1:45", "do": "peek", "who": "cat", "behind": "sofa", "for": 16, "say": "A black cat looks over the sofa"}],
 "sound": {"bed": "fire"}}
```
Places are fractions of the picture from the top left, `[across, down]`, 0 to 1. Boxes are `[left, top, right, bottom]`. Times are `"m:ss"`. `notes` may be added anywhere and is ignored.

## Placing things on a new picture
1. `suggest` prints first guesses and draws them on `stills/suggested.jpg`. It finds burning fires, burning candles, skies, lit windows and TVs, and is still often wrong. An empty dark fireplace is usually taken for a screen. A `NOTE` that there may be a small fire somewhere means: look there, and draw its box by hand if it is one. A window with an orange dusk is often missed.
2. `look` draws the picture with a grid of fractions. `look 0.4,0.1,0.75,0.55` enlarges that part, so you can read a place to about 0.002. Zoom in for every edge something hides behind.
3. Write the regions, then `look --regions` to see them on the picture. Look at every one.
4. `still` at a moment in each surprise. Look at the whole sheet first, at the size a TV has across a room, then at one with `--full`.

**What stands in front stays in front.** For a sky, thin branches, window bars and buildings are found by their color, and nothing is drawn over them. The moon and the sun count as sky. Where that fails, name what is in front: `"front": ["sofa", [0.58, 0.1, 0.59, 0.5]]` takes region ids, boxes and polygons, in any region. `"auto_front": false` turns the color search off.

## Regions
Every region has an `id`, a `type` and a shape: `box`, `polygon`, or `polygons` for several pieces.

| Type | What it does | Its own settings |
|---|---|---|
| `fire` | Flames, and firelight on the room. Flames in the picture come alive; an empty hearth gets drawn ones | `style` `alive` or `draw`, `glow` |
| `candles` | Flickering flames at `points`, or every flame already burning in a `box`. Candles that are not lit need `points` | `style` `alive`, `draw` or `glow` (for a pumpkin or lantern with a candle inside), `glow`, `amount` (flame size) |
| `lamp` | A slow, barely visible breathing of the light. `box` around the shade, or `points` | `amount` (reach) |
| `lights` | String lights twinkle: found in a `box`, given as `points`, or drawn along a `path` | `colors`, `amount` (how close together, for a `path`) |
| `skyline` | Windows in buildings go on and off now and then | `amount` |
| `sky` | `show`: any of `snow` `rain` `stars` `leaves` `petals` `confetti` `hearts` `embers`. May be an empty list, only to give fireworks a place | `amount`, `auto_front` |
| `steam` | Steam from a mug or pot. The bottom of the `box` is the rim | |
| `falling` | The same `show` words, inside the room. Without a shape: the whole picture | `amount`, `colors` |
| `screen` | A TV, sign or board for messages and photos. `corners`: top left, top right, bottom right, bottom left | `style`, see [Screen](#screen) |
| `object` | Draws nothing. Something solid to hide behind | |

All of them: `strength` (1 is normal, 0 to 3), `front`, `soft` (blur of the edge, as a share of the height), `important: true` (get a warning when a QR card covers it).
For a fire that burns in the picture, draw the box loosely around it: only the flames move, while embers, logs and stones stay still. If a small flame beside the big one stands still in the preview, give it a small fire box of its own. For an empty hearth, make the box as wide as the logs and as tall as the flames should be, with the bottom on the logs.
Fireworks need dark to show. Against a bright or blue evening sky, night falls in the sky region while they play, and the evening comes back afterwards.

## Cutouts
A PNG with a see-through background.
```json
{"id": "dog", "file": "dog.png", "name": "Biscuit the dog", "kind": "pet", "size": 0.26,
 "eyes": [[0.4, 0.26, 0.03], [0.6, 0.26, 0.03]], "ears": [[0.25, 0.3, 0.12]], "tail": [[0.68, 0.9], [0.95, 0.83]]}
```
- `size`: height as a share of the picture's height. Compare with the furniture: a seated cat reaches about two thirds of a sofa's height. A surprise may have its own `size`.
- `name` is what guests' questions call it.
- `kind`: `pet` (the default), `toy`, `drawing` or `thing`. **There is no `person`.** Real people appear only in untouched framed photos on a screen.
- `faces` (`left`, `right`, `front`): turns it the right way when it walks or flies.
- Marks, as fractions of the cutout picture. `eyes` and `ears`: `[across, down, radius]`, for blinking and twitching. `tail` and `arm`: where it joins the body, then the tip. An `arm` makes `wave` a real wave; without one the whole figure sways. Leave a mark out when unsure: a blink in the wrong place looks worse than none.
- `stay`: always in the room, such as `{"do": "lie", "place": [0.3, 0.9]}`. It breathes and blinks. It can't also do surprises.

### From a photo of a pet
`cutout pet.jpg` cuts it out on this computer, free, and saves `pet-cutout.png` and a picture to check. **Look at the check picture.** If something is missing or extra: `--box left,top,right,bottom` around the pet, `--keep x,y` on a part that was lost, `--drop x,y` on something to remove (both may be repeated).

If it still looks bad, ask for another photo, in these words: *"A clear photo with the whole pet in it, paws and tail included, not too dark, in front of something plain and a different color. Sitting or lying down, taken from its own height."*
A photo cut off at the chest works only for `peek`, or behind something: `check` refuses it where the cut would show.

## Surprises
Every one has `at`, `do`, `for` (seconds) and `say`: the plain sentence that guests' quiz questions are made from. Describe only what is really seen.

| `do` | Needs | May have |
|---|---|---|
| `peek` | `who`, `behind` | `side` (`top`, `left`, `right`, `bottom`), `place` (where along the edge), `show` (how much comes out, 0 to 1), `tilt` |
| `sit`, `lie`, `wave` | `who`, `place` | `behind`, `shadow` |
| `walk` | `who`, `from`, `to` | `behind`, `shadow` |
| `fly` | `who`, `from`, `to` | `behind`, `where` (only inside that region, such as the sky) |
| `giant` | `who` | `where` (looks in through that window; a wide one, such as a fish, is made to fit between its sides), `side`, `place`, `behind` |
| `fireworks` | `where` (a sky or skyline) | `big`, `quiet` (no sound), `colors` |
| `shooting-star` | `where` | |
| `confetti`, `leaves`, `petals`, `hearts` | | `where`, `behind`, `colors` |
| `dance` | `where` (a `lights` region) | |
| `message` | `text` | `photo`, `frame`, `where`. Interrupts the screen |

- `place`, `from` and `to` are the middle of the feet. They may lie outside the picture: `[-0.1, 0.98]` comes in from the left.
- With a cutout: `size`, `flip`, `light` (1 is matched to the room; 1.2 is brighter).
- `sit` and `lie` need something under them. A soft shadow is drawn there, with a dark line where the paws touch. Near a `fire`, the side that faces it is lit.
- Choose `size` by what is true for that spot: compare with the furniture beside it. A pet far back in the room is small, and that looks right. To make it easier to see, move it nearer, not larger.
- 15 to 20 seconds each, one at a time, never more than 40 seconds of quiet. `check` says where it breaks this.
- Colors: names such as `gold`, `red`, `silver`, `teal`, or codes such as `#ff8800`.

## Screen
`"screen"` is a list shown in order, over and over: `{"text": "Happy Halloween", "for": 12}` or `{"photo": "us.jpg", "caption": "Last summer"}`. Photos get a thin light frame and are otherwise left as they are. A photo that already has an even border keeps only its own; `"frame": false` leaves the frame off, for example when the region is a picture frame on the wall.
Styles of the region: `glow` (bright on dark, the default), `led`, `chalk`, `paper`, `plain` (only the words, on what is in the picture). Short words: two to four at a time can be read from a couch.

## QR cards
The list is called `cards`. The party pack fills it in.
```json
{"url": "https://...", "title": "Did you see that?", "line": "Scan to play along", "at": ["0:35"], "hold": 40, "place": "right"}
```
`place`: `left`, `center` or `right`, always at the bottom. `size` is the code's height as a share of the picture (0.37). `check` reads every code from a test picture of a 55-inch TV seen from the couch. Hold it 40 seconds, not during a surprise. The link must exist before the render.

## Countdown
```json
"loop": "15:00", "countdown": {"zero_at": "10:00", "clock": "12:00 AM", "label": "MIDNIGHT IN", "after": ["Happy New Year!"]}
```
`zero_at` is the big moment in the video; `clock` is the real time then. The screen region counts down (`where` picks one of several). The video plays once and is not repeated.
For the first 14 seconds a card says "Pause now. Press play when your phone says 11:50:05 PM". It always names the right time for the second it is paused at, so a slow start can't make midnight late. `"start_card": false` leaves it out.
The last ten seconds are also counted down in big numbers in the middle of the picture, then the first `after` message is shown there (`"big": false` leaves both out). The board or screen that shows the same words waits until the greeting is gone. Put `fireworks` with `"big": true` exactly at `zero_at`. `confetti` may fall at the same time. Look at a still of every whole minute, of 0:10 before, and of the moment itself. Tell the person: turn off the screen saver, and start in good time.

## Sound
```json
"sound": {"bed": "fire", "songs": ["our-song.mp3"], "bed_volume": 1, "song_volume": 1, "booms": true}
```
`bed` is one or a list: `fire`, `embers` (quieter fire), `rain`, `wind`, `crickets`, `waves`, `bells` (a slow music box), `none`. Songs are the person's own files. They play in order, over and over, made equally loud, with the bed underneath. Fireworks boom softly a moment after the light; `booms: false` stops that.
**Claude can't hear.** The program measures loudness and checks that the loop has no click. Say so, and ask the person to listen to the preview once.

## The whole video
`title` (names the file), `occasion`, `picture`, `size` (`[3840, 2160]`, or `"4k"`, `"1440p"`, `"1080p"`, `"720p"`), `fps` (30), `loop` (`"10:00"`: how much is really drawn), `repeat_to` (`"30:00"`), `font` (`friendly`, `classic`, `bold`, `whimsical`, `spooky`), `seed` (another number: other snowflakes and sparks).
A picture of another shape is cropped to fit. A smaller one is enlarged and gets a `NOTE`.

## Times and sizes
Measured on a cloud machine with 4 processors and 15 GB of memory, with nothing else running:

| What | Time | File |
|---|---|---|
| 4K, 10 minutes drawn and played 3 times (30:00): `render` | 12 minutes | |
| The same: `deliver` | under half a minute | 302 MB |
| The same: `deliver --smaller --limit 30` | 5 minutes | about 30 MB, 720p, softer |
| 1080p, 3 minutes drawn and played twice (6:00): `render` | a bit over a minute | 52 MB |
| `preview` of 4 surprises | 12 seconds | |
| `still`, one moment | 1 to 3 seconds | |

One 4K worker needs about 1.2 GB of memory. The program picks how many run at once. The first fire on a new computer takes 10 seconds extra.

`check` and `render` give an estimate for the computer they run on. Pass that on, not these numbers.

## Limits
- One surprise at a time, and one still picture: the camera does not move.
- A walking cutout glides with a gentle bob. Its legs do not step, so let it pass behind or in front of something, not alone across an open floor.
- A cutout can't turn its head or open its mouth.
- Hair and whiskers from a photo come out a little soft.
- Playing one stored round several times was tested in four players on a computer, not on real TVs. `deliver --plain` is the way out.

## Where everything comes from
Nothing here needs a fee or a credit in the video.

| What | Where from |
|---|---|
| Every bed (`fire`, `embers`, `rain`, `wind`, `crickets`, `waves`, `bells`) and the fireworks' booms | Computed by `scripts/engine/sound.py` from noise and plain tones. Nothing is recorded or sampled. The music box picks its own notes from a five-note scale, so the tune belongs to nobody |
| Songs | Only the person's own files. They must have the right to use them. YouTube may block a well-known song |
| Example rooms, animals and photo | Drawn by `scripts/examples/draw.py`. Made-up names |
| The photo-like room the tests use (`tools/test-data/` in the repository, not in the plugin file) | A made-up room, modelled and rendered for this project in Blender. No downloaded models or pictures in it |
| Fonts: Fredoka, DM Serif Display, Alfa Slab One, Creepster | SIL Open Font License 1.1; licenses in `scripts/fonts/` |
| Font: Mountains of Christmas | Apache License 2.0; license in `scripts/fonts/` |
| `scripts/models/u2netp.onnx`, which finds the pet in a photo | U²-Net (small version), Apache License 2.0. Runs on this computer; photos are not sent anywhere |

## Optional: straight to YouTube
`scripts/youtube_upload.py` puts a finished file on the person's own channel, unlisted, with nobody at the keyboard. `python3 SKILL/scripts/youtube_upload.py --help` explains it. It takes a Google sign-in app of their own, which is fiddly to set up, so offer it only to someone who asks. `login` must happen **before** the preview is approved. For everyone else a USB stick or an upload by hand is easier.
