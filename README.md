# Holiday Video Maker

Turn one picture of a cozy room into a video for your TV that plays all evening. The fire flickers, snow falls, and about once a minute something happens: your cat looks over the sofa, an owl turns up, a shooting star goes by. Guests start watching for the next one. You can add a quiz they play on their phones. The video runs for 30 minutes and can repeat all evening. A New Year's Eve video plays once, up to midnight and a little past it.

![A drawn living room with a fire, a birthday cake and a puppy looking over the sofa](docs/example.jpg)

It works inside **Claude**, an AI helper you talk to in plain words. You don't edit anything. You answer a few questions and say yes.

## What you need
- A paid Claude plan (Pro or higher) and the free **Claude app on a computer**, Windows or Mac, from [claude.ai/download](https://claude.ai/download). An ordinary Claude chat, a phone by itself, or the free plan can plan the video but can't make it.
- Nothing else to buy or sign up for. It can draw the room itself.
- About 5 GB of free space on the computer.
- **Your time: about 10 minutes.** Then it works by itself, usually for less than an hour. An older computer can need a few. Leave the computer plugged in, awake and with the lid open. Start it the day before, so there is time to try it on the TV.
- Nice to have: one good photo of each pet, with its whole head in the picture. Drop it into the conversation when it asks about pets.

## Three steps to start
**1. Add it to Claude (once).** What you were sent is a *plugin*: a small add-on that teaches Claude to do this. Open the Claude app, then **Customize**, **Plugins**, **Add**. Then do one of these:
- *You were sent a file* (`holiday-video-maker.plugin`): choose **Upload plugin** and pick the file.
- *You were sent a link*: choose **Add marketplace**, paste the link, then press **Install**. If it asks you to connect GitHub or says it can't open the link, ask for the file instead. That always works.

**2. Give it a folder.** Make a folder called "Holiday videos". In the Claude app, open **Cowork** (the part of the app where Claude can work with files on your computer), start a new task and choose that folder for it. Your video will appear there. Keep the Claude app open until it does.

**3. Say what you want.** For example:

> Make a Halloween video.

That's all. It asks up to four questions, one at a time, and shows you the video once before it makes it. "You choose" is always a good answer.

## What happens next
1. **You choose a room.** The easiest is to let it draw one, like a picture book. For one that looks like a photo, use a picture of your own living room, or paste the words it gives you into a picture maker such as Gemini or ChatGPT.
2. **You tell it about your pets and family jokes**, how you'll play it on the TV, and whether you want a quiz.
3. **You see a preview** in the conversation: a short film with every surprise and the sound. Ask for changes until you like it.
4. **You say yes, and you're done.** It makes the video, checks it, and tells you how to play it on your TV.

With a quiz there is one more thing before the preview: you share its page, two clicks. Your guests point their phone camera at the code on the TV and play in the browser. They need the internet, but no app and no account.

## Things you can say
- "Make a birthday video for my grandmother. She loves owls."
- "Make a New Year's Eve video with a countdown to midnight."
- "Make a Diwali video with our two cats."
- "Make a quiz for the video we made."
- "Same as last year, but with snow."
- "The dog is too big." "Slower, please." "No spiders."

There are ideas ready for more than twenty holidays and family days, from Hanukkah and Lunar New Year to game day and a new baby.

## When something goes wrong
| What you see | What to do |
|---|---|
| It says it can't make videos here | You're in an ordinary chat, or on a phone. Open the Claude app on a computer, choose **Cowork**, and try again. |
| Nothing special happens when you ask | Start a new conversation. Still nothing? Look in **Customize**, **Plugins**, and check that Holiday Video Maker is there and switched on. |
| There is no **Upload plugin** | At work, whoever runs your Claude account may have turned it off. Use your own account. |
| The picture is "too small" or "too square" | Use the picture maker's download button, not a screenshot. Ask it for "a wide TV shape, 16:9". Or say "draw one for me". |
| It stopped halfway, or the computer went to sleep | Say "carry on with my video". Finished parts are kept. |
| It says you've reached your limit | Wait until the time it shows, then say "carry on with my video". |
| The file won't fit on the USB stick, or the TV won't play it | Tell Claude exactly what the TV or computer says. It can make another version. |
| Anything else | Say what you see, in your own words. That's enough. |

## Your privacy
- Your photos and video stay in your folder and in your conversation with Claude. This add-on has no server and sends nothing to its maker.
- What it learns, such as your pets' names, goes into one small file, `profile.json`, in your "Holiday videos" folder. Delete that file and it forgets.
- If you add a quiz, *you* decide to share its page. Real names are kept off it.
- People in your photos are never changed or moved. Only pets, toys and drawings are.

## For whoever shares this
- **The file** works for anyone who can't use the link. Make it with `python3 tools/pack.py`; it appears in `dist/`.
- The link works for everyone: `https://github.com/McKennaWill/holiday-video-maker`.
- Tests, none of which are needed to use it:
  - `python3 -m unittest discover -s tools`
  - `python3 -m unittest discover -s skills/make-holiday-video/ideas`
  - `python3 -m pytest skills/make-holiday-video/scripts/tests` and `python3 -m pytest skills/party-pack/tests`, with each part's requirements and `pytest` installed
- How the parts fit together: `docs/plan.md`.

## License
Free to use, change and share, under the [MIT License](LICENSE). The fonts and the tool that cuts out pets come from other people under their own free licenses, listed at the end of `skills/make-holiday-video/references/engine.md`.
