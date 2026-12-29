#!/usr/bin/env python3
"""The party pack: quiz page, poll, QR codes and printable sheets for one holiday video.

  python3 party.py check WORK                        every answer against timeline.md, and the privacy check
  python3 party.py page  WORK --out DIR              the phone page only (publish this to get the link)
  python3 party.py kit   WORK --out DIR --url LINK   everything, and the QR cards into scene.json
  python3 party.py kit   WORK --out DIR --no-link    paper games only, when there is no link for guests

WORK holds quiz.json, timeline.md and (for a new video) scene.json.
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cards, pages, privacy, sheets      # noqa: E402
import quiz as Q                          # noqa: E402


def save(path, data):
    path.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


class Fix(Exception):
    """One or more things to change, each a sentence."""


def checked(work):
    quiz = Q.load(work)
    if problems := Q.check(quiz):
        raise Fix(*problems)
    pages.build(quiz)          # both privacy checks run here, before anything is written
    sheets.build(quiz)
    return quiz


def installed():
    """Gets the QR code maker by itself, with the video maker's own installer, so nobody runs pip by hand."""
    if importlib.util.find_spec("segno"):
        return True
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "make-holiday-video" / "scripts"))
    try:
        from engine import boot
    except ImportError:
        return True      # used without the video maker: the import error below says what to install
    return boot.ready()


def poll_form(quiz):
    lines = ["GOOGLE FORM, ready to paste (forms.google.com > Blank form)", "",
             f"Title: {quiz['title']}: your vote", "",
             "Question 1 (Short answer): Which surprise did you like best?"]
    for n, p in enumerate(quiz["poll"], 2):
        lines += ["", f"Question {n} (Multiple choice): {p['q']}", *(f"  {o}" for o in p["options"])]
    lines += ["", "Then: Publish, set responders to 'Anyone with the link', copy the link.",
              "Leave 'Collect email addresses' off, so guests need no account."]
    return "\n".join(lines) + "\n"


def place_cards(work, url):
    """Write the two cards into scene.json, keeping any other cards. Returns what to tell the user."""
    path = work / "scene.json"
    if not path.is_file():
        return "No scene.json here, so the codes go on the printed sign only (adding them to a video means rendering it again)."
    scene = json.loads(path.read_text(encoding="utf-8"))
    ours = ("Did you see that?", "Tell us what you thought")
    others = [c for c in scene.get("cards", []) if c.get("title") not in ours]
    if not url:
        scene["cards"] = others
        save(path, scene)
        return "No link, so the video has no QR codes."
    made = cards.plan(scene, url)
    scene["cards"] = others + made
    save(path, scene)
    return "Cards in scene.json: " + ", ".join(f"{c['title']} at {c['at'][0]} for {c['hold']} s" for c in made)


def kit(work, out, url):
    quiz = Q.load(work)
    if url is not None:
        quiz["url"] = url
    link = quiz["url"]
    if url != "" and not link:
        raise Fix("No link yet. Publish the page from `party.py page`, then pass --url LINK (or --no-link for paper only).")
    if link:
        cards.check_url(link)
    if problems := Q.check(quiz):
        raise Fix(*problems)
    page = pages.build(quiz)
    guests, host = sheets.build(quiz)
    sign = sheets.sign(quiz) if link else None
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    (out / "poll-form.txt").write_text(poll_form(quiz), encoding="utf-8")
    sheets.pdf(guests, out / "guest-sheets.pdf", pages=3 if quiz["poll"] else 2)
    sheets.pdf(host, out / "host-answers.pdf")
    if link:
        sheets.pdf(sign, out / "sign.pdf")
        for name, target in (("qr-quiz", link), ("qr-poll", link + "#poll")):
            cards.qr_png(target, out / f"{name}.png")
            if cards.decode(out / f"{name}.png") != [target]:
                raise Fix(f"The code {name} did not read back to {target}. Do not use it.")
        check_sign(out / "sign.pdf", link)
    else:
        for old in ("sign.pdf", "qr-quiz.png", "qr-poll.png"):
            (out / old).unlink(missing_ok=True)
    told = place_cards(work, link)
    raw = json.loads((work / "quiz.json").read_text(encoding="utf-8"))
    save(work / "quiz.json", raw | {"url": link})
    print(f"{len(quiz['find'])} things to find, {len(quiz['recall'])} questions, all backed by the timeline")
    if link:
        print("Each QR code reads back to its link, the printed one too")
    print(told)
    print("Files in", out)


def check_sign(path, link):
    """Read the code off the finished PDF page, the way a camera would."""
    import pypdfium2
    image = pypdfium2.PdfDocument(str(path))[0].render(scale=2).to_pil()
    if cards.decode(image) != [link]:
        raise Fix(f"The code on {path.name} did not read back to {link}. Do not print it.")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("command", choices=("check", "page", "kit"))
    a.add_argument("work", type=Path)
    a.add_argument("--out", type=Path)
    link = a.add_mutually_exclusive_group()
    link.add_argument("--url")
    link.add_argument("--no-link", action="store_true")
    a = a.parse_args()
    if a.command != "check" and not a.out:
        sys.exit("Say where to build with --out DIR")
    if a.command == "kit" and not a.no_link and not installed():
        print("KIT_PROBLEM")
        sys.exit(1)
    try:
        if a.command == "kit":
            kit(a.work, a.out, "" if a.no_link else a.url)
        else:
            quiz = checked(a.work)
            if a.command == "page":
                a.out.mkdir(parents=True, exist_ok=True)
                (a.out / "index.html").write_text(pages.build(quiz), encoding="utf-8")
                print("Wrote", a.out / "index.html")
            else:
                print(f"{len(quiz['find'])} things to find, {len(quiz['recall'])} questions, all backed by the timeline")
    except Exception as e:      # every failure ends the same way as the video maker's commands
        if isinstance(e, ImportError):
            fixes = [f"{e}. Run: pip install -r {Path(__file__).resolve().parent.parent / 'requirements.txt'}"]
        else:
            fixes = e.args if isinstance(e, Fix) else [str(e) or type(e).__name__]
        for line in fixes:
            print("FIX  ", line)
        print(f"{a.command.upper()}_PROBLEM")
        sys.exit(1)
    print(f"{a.command.upper()}_OK")


if __name__ == "__main__":
    main()
