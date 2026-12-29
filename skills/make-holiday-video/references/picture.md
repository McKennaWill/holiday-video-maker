# The starting picture

## Giving them the words
Send the WORDS TO PASTE line from `start.py ideas` in a copy box, all of it, changed to fit what they told you (their colors, a dog bed, a view of hills). Then:

> 1. Open Gemini, ChatGPT or any image maker, and paste this.
> 2. Not quite right? Just tell it: "wider", "no people", "bigger window".
> 3. Save it with the **download button**, not a screenshot. On a computer in Gemini: point at the picture and choose *Download full size*.
> 4. Send it to me here with the paperclip or plus button.

Image makers often return a square: "Make it again in a wide TV shape, 16:9" fixes that. Some let you pick the shape. Free versions make smaller pictures; those work, a little softer.

## What works well
Something **to hide behind** at the front (a sofa, bench or table, seen whole). **Open space** for things to appear: sky, a wide window, bare wall, clear floor. **A light that can move**: a fire, candles, string lights, a city at night. Evening rather than noon. Wide, large, sharp. No people, writing or logos.

Their own photo works the same way: phone sideways, standing back, lamps on, nobody in it.

## Sending it without shrinking
Send it straight into this chat. Do not pass it through a messaging app first: those often shrink pictures. From phone to computer use AirDrop, a cable, a shared drive, or email with "Actual size".

## Checking it
`start.py picture FILE WORK` tests shape, size, darkness and sharpness, and trims it to TV shape. Then **look at it yourself**. If something must be redone, lead with what is good and give the words to use:

> "I love the fireplace. The sofa is cut off at the bottom, so nobody can hide behind it. Could you ask it for: *the same room, with the whole sofa in view*?"

After two tries, offer to work with what there is, or to draw a room. Never make them feel they did it wrong.

## No picture at all
`start.py draw OCCASION WORK` draws a living room, or with `--room porch` a yard, in the holiday's colors, with its places already marked. It looks like a picture book, not a photo; say so.

## Marking places on their picture
`picture` has written a first `WORK/scene.json`. Look at the picture at full size and add `title`, `occasion` and `regions`, with ids in plain words because guests read them ("sofa", "window", "bookcase"). Mark at least one `object` to hide behind and the `sky` or window. Region types: `engine.md`. `holiday.py suggest` gives first guesses, often wrong ones; `holiday.py look` draws a grid of fractions over the picture, and `holiday.py look --regions` shows what you marked. Add where characters may stand, which `plan` reads:

```json
"notes": {"seats": [[0.33, 0.93]], "walk": [[-0.1, 0.97], [1.1, 0.97]], "air": [[-0.1, 0.3], [1.1, 0.22]]}
```
`seats` is where feet touch the floor, clear of furniture. `walk` is one line across the open floor. `air` is one line through open space, used only when no `sky` is marked: with one, flying things stay outside, seen through the glass. Leave out what the picture has no room for.

Check places with `still`, never by guessing twice.

## Pets
Ask for one photo per pet: whole body, sharp, good light, looking at the camera, ears and paws in the picture. Cut the pet out with `holiday.py cutout PHOTO` (its options are in `engine.md`), look at the edges at full size, add it to `cutouts`, and set its size against the furniture. Warm it to the room's light. If the photo ends at the chest, or will not cut cleanly, let that pet only `peek` from behind something, or ask for one more. A pet asleep in the photo can stay in the room all evening (`stay` in `engine.md`). No usable photo: a drawn cat, dog or bunny can stand in, if they agree.

## Other characters
`plan` adds drawn ones (owl, snowman, ghost and more; all original). They suit the drawn rooms best. With a photo-like room, someone who enjoyed the image maker can make one or two to match:

> *[A small snowman], whole body, facing the camera, soft evening light, like a photograph, on a plain flat bright green background, nothing else in the picture.*

Offer that once; never require it.
