# Where it works

Making a video takes Python, ffmpeg (the video maker fetches it if it is missing), about 5 GB of space, and some time: a 30-minute video in 4K took about 12 minutes to draw on 4 processors. An older computer can need a few hours; `check` gives the estimate for the one in use. More numbers: "Times and sizes" in `engine.md`. Then that file must reach the person. Checked against Claude's official pages on December 29, 2026; menus change, so follow what the screen shows.

| Place | Makes the video? | Notes |
|---|---|---|
| **Cowork, with the Claude Desktop app and a folder connected** | **Yes: best for most people** | Pro, Max, Ultra; Team and Enterprise where the owner allows it. The work runs on Claude's computers and continues if theirs sleeps. Saving into their folder needs the desktop app open. How large a machine it gets, and the largest file it can save, are not published: `ready` measures the first; try the second with a test file. |
| **Code tab in the desktop app, set to Local** | **Yes** | Uses their own computer, which must stay on and awake. Needs Python installed. The file is simply there. Best for very large files. |
| **Claude Code in a terminal** | **Yes** | The same, for people who use one. |
| **Claude Code in the cloud (web, or Code on the phone)** | **Yes, with care** | About 4 processors, 16 GB of memory, 30 GB of space. It has no folder of theirs, so the file is sent in the conversation: `deliver` splits anything over 380 MB into parts with a joiner. Choose 1080p, which usually stays in one piece with every round written in full. |
| **Cowork on the web or phone, no computer connected** | Partly | Good for questions, pictures and approving. The file needs a connected folder. |
| **Ordinary chat** | **No** | Tasks are kept short and files stop at 30 MB. Plan and draw the room there, then finish in Cowork. |
| **Free plan** | Only through ordinary chat, so **no** | Can add the plugin, but not make the video. |

## Saying no kindly
> "I can plan your video here, but making it takes a stronger place than this chat. Open the Claude app on your computer, choose Cowork, connect a folder, and say the same sentence. I'll take it from there."

## Before a long job
`ready WORK --folder PATH` saves a 100 MB test file where the finished video will go, checks it, and removes it. If that fails, solve it before the interview. Afterwards compare the size of the finished copy.

## Adding it
**Customize > Plugins > Add**, then either **Add marketplace** and the repository's link, then **Install**; or **Upload plugin** and the single file (`holiday-video-maker.plugin`). In Claude Code: `/plugin install holiday-video-maker --marketplace OWNER/REPOSITORY` (older versions: `/plugin marketplace add LINK`, then `/plugin install holiday-video-maker@holiday-video-maker`); for one session from the file: `claude --plugin-dir FILE` (rename it to end in `.zip`).
- A private repository needs their GitHub account connected and access given to them. The single file does not.
- On Team and Enterprise, no **Upload plugin** in the menu means an owner has turned it off.
- Added on a computer, it is there on the phone too, in conversations with the same account. Adding it from the phone is not documented.
- In Claude Code on the web, add it on the plugins page and start a new session.
- One official page says "Add from GitHub isn't supported" in the newer combined Claude experience, while others describe **Add marketplace** with a link. If the link is refused, use the file.

## Official pages
claude.com/docs/plugins/overview · claude.com/docs/plugins/platform-support · claude.com/docs/cowork/guide/plugins · claude.com/docs/cowork/overview · support.claude.com: articles 13345190, 15520349, 13364135 (Cowork), 12111783 (files, 30 MB) · code.claude.com/docs/en: discover-plugins, plugin-marketplaces, plugins-reference, desktop, cloud-environments
