# Votes: what really happens

No server of ours exists, so nothing arrives anywhere unless a person sends it.

**Default: guests send it themselves.** The Vote tab builds a short message (score, favorite surprise, votes). The guest taps **Copy my answers**, or **Send my answers** where the phone offers it, and presses Send in their own messages. Nothing to set up, nothing private on the page.

Other choices, one line each:
- **Your number or email on the page** (`"contact": {"sms": "+15550104477", "email": "..."}`): adds a button that opens a filled-in message to you; anyone with the link can see it, and some phones will not open it from inside the page, so copying stays.
- **A Google Form** (`"form": "https://forms.gle/..."`): answers collect in one place; you make the form once from `poll-form.txt` (about five minutes), before the preview, and the Vote tab links to it. Leave email collection and sign-in off so guests need no account.
- **Paper:** the last guest sheet is the vote; guests hand it to you.

Not offered: storage inside a Claude page (guests from outside without accounts cannot save anything there), and Claude cannot create a Google Form itself.

`contact` and `form` go in `quiz.json` **before** the page is published.
