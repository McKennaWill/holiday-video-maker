"""Build the one-file phone page: two games, a poll and a score."""
import html
import json
from pathlib import Path

import cards
import privacy
import themes

ASSETS = Path(__file__).resolve().parent.parent / "assets"
E = html.escape

INTRO = "How much did you see? Two games and a quick vote."
FIND_HELP = "Tap each thing when you spot it on the TV."



def data(quiz):
    """What the page needs, and nothing else: no times and no proofs."""
    keep = lambda x, keys: {k: x[k] for k in keys if k in x}
    contact = quiz.get("contact") or {}
    return {"title": quiz["title"], "intro": quiz.get("intro", INTRO), "find_help": quiz.get("find_help", FIND_HELP),
            "points": quiz["points"], "repeats": quiz["repeats"],
            # Game 1 is listed A to Z, so its order says nothing about what happens when.
            "find": sorted((keep(f, ("id", "level", "text")) for f in quiz["find"]), key=lambda f: f["text"]),
            "recall": [keep(q, ("id", "level", "q", "options", "answer")) for q in quiz["recall"]],
            "poll": [keep(p, ("id", "q", "options")) for p in quiz["poll"]],
            "contact": {k: contact[k] for k in ("sms", "email") if contact.get(k)},
            "form": quiz.get("form") or ""}


def build(quiz):
    privacy.check_list(quiz)
    shown = data(quiz)
    public = {k: v for k, v in shown.items() if k not in ("contact", "form")}
    if shown["form"]:
        cards.check_url(shown["form"])
        privacy.scan("the form link", [shown["form"]], quiz, kinds=(privacy.EMAIL,))
    privacy.scan("the phone page", [*privacy.strings(public), quiz["headline"]], quiz)
    theme = themes.pick(quiz["theme"])
    page = (ASSETS / "page.html").read_text(encoding="utf-8")
    for key, value in (("THEMECSS", themes.css(theme)), ("ART", themes.THEMES[theme]["art"]),
                       ("TITLE", E(quiz["title"])), ("HEADLINE", E(quiz["headline"])),
                       ("DATA", json.dumps(shown, ensure_ascii=False).replace("<", "\\u003c"))):
        page = page.replace(f"__{key}__", value)
    return page
