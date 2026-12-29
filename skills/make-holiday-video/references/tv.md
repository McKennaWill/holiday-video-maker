# Getting it onto the TV

Give only the steps for the way they chose. Use the real file name and size.

**Which file:** for a USB stick, a file on the TV, or YouTube, make it with `deliver --plain --to HOME`: every round is written in full, so nothing can go wrong with the repeats. Plain `deliver` may store the pictures once and play them three times. That is a third of the size and right for sending in a chat, but no real TV has been tried with it. If `deliver` says the pictures "are stored once" and the person will use a stick, tell them to try it to the end the day before, or make the video in 1080p, which is usually small enough to be written in full.

## USB stick (the default)
> 1. Put a USB stick into your computer. It needs more room than the video: **[size]**.
> 2. Copy **[file]** onto it. Wait until it finishes, then eject it.
> 3. Put the stick into the side or back of the TV. Pick **USB** or **Media Player** from the TV's inputs. On a Roku TV, open the free **Roku Media Player** channel.
> 4. Choose the video. For an all-evening loop, turn on **Repeat** in the player's options.
> 5. Try it the day before the party.

- **"The file is too big for the stick"** (or `deliver` shows over 4000 MB): the stick is in an old format (FAT32) that stops at 4 GB. A 30-minute video is normally far below that. For a longer one, make the 1080p version, or change the stick. Reformatting erases the stick, so first copy anything on it. Choose **NTFS** for a Roku; **exFAT** for most Samsung, LG and Sony TVs. Roku does not read exFAT.
- **The TV says it cannot play it:** if the file came from a chat, make it again with `deliver --plain` (in a chat it may come in parts, with a joiner). If it was already plain, make the 1080p version: set `"size": "1080p"`, then `render` and `deliver` again. You can do either without asking.
- **A menu bar or screen saver appears:** most go away by themselves; turn off the screen saver in the TV's settings.

## YouTube, by hand
Before the preview is approved, once: *"Open **youtube.com/verify** on a computer and enter the code it sends to your phone. Without that, YouTube only takes videos up to 15 minutes."*

> 1. On a computer, open **studio.youtube.com** and choose **Create**, then **Upload videos**. Pick **[file]**.
> 2. Give it a name. For "made for kids", answer truthfully; a party video for all ages is usually "No".
> 3. If asked about realistic changed or AI-made content, and your room looks like a photo, say yes.
> 4. Under **Visibility** choose **Unlisted**: only people with the link can see it.
> 5. On the TV, open YouTube with the same account and look under your videos. It may look blurry for some hours until YouTube finishes the sharp version, so upload the day before.

Anyone who has the link can pass it on. Do not put real names or your address in the title. A song you do not own may get the video muted or blocked.

**Do not offer automatic upload.** A helper exists for someone who asks for it by name (last section of `engine.md`), and its sign-in must be done before the preview is approved. But each family would need its own Google developer project, a consent screen and saved keys: longer and harder than the five clicks above, and Google ends the sign-in after 7 days while such a project is in "Testing".

## From a phone or computer
> **Google TV or Chromecast:** in Chrome on the computer, press Ctrl+O (Command+O on a Mac) and open the video. Then the three-dot menu, **Cast, save, and share**, **Cast**, and your TV.
> **Apple TV or a TV with AirPlay:** play the video on the iPhone, iPad or Mac, press the AirPlay symbol, and choose the TV.
> Both must be on the same Wi-Fi, and the phone or computer must stay on and awake all evening.

For a long party the USB stick is steadier. An HDMI cable from a laptop works too.

## A countdown
> Press play at exactly **[time]** on New Year's Eve. The first screen reminds you. Test it once earlier: start it and check that it looks right. Streaming adds a delay of some seconds, so use the USB stick.
