"""Printable pages: guest sheets, host answers and the sign with the QR code."""
import html
import shutil
import subprocess
from pathlib import Path

import cards
import privacy
import themes
from quiz import proof_rows, rows_with

ASSETS = Path(__file__).resolve().parent.parent / "assets"
E = html.escape


def document(title, body, theme):
    css = (ASSETS / "print.css").read_text(encoding="utf-8")
    return (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{E(title)}</title>'
            f"<style>:root{{--mark:{themes.THEMES[theme]['light']['mark']};--head:{themes.THEMES[theme]['light']['head']}}}{css}</style></head><body>{body}</body></html>")


def art(theme):
    # Drawings are made for a colored header, so they keep it on paper.
    return f'<div class="badge">{themes.THEMES[theme]["art"]}</div>'


def when(rows):
    return ", ".join(cards.stamp(r[0]) for r in rows)


def build(quiz):
    """(guest sheets, host answers) as HTML."""
    privacy.check_list(quiz)
    theme = themes.pick(quiz["theme"])
    pts = quiz["points"]
    total = lambda xs: sum(pts[x["level"]] for x in xs)
    each = lambda level: f"{pts[level]} point{'s' * (pts[level] != 1)} each"
    team = '<p class="team">Name or team: ____________________</p>'
    find = sorted(quiz["find"], key=lambda f: f["text"])
    head = lambda h: f'<div class="top">{art(theme)}<h1>{E(h)}</h1>{team}</div>'

    guests = f'<section>{head("Search and find")}<p>Tick each thing when you spot it on the TV. The video repeats, so you can start at any time.</p>'
    for level in pts:
        guests += f"<h2>{level.title()}: {each(level)}</h2><div class=cols>" + "".join(
            f'<div class="tick"><i></i>{E(f["text"])}</div>' for f in find if f["level"] == level) + "</div>"
    guests += f'<p>My points: ______ out of {total(find)}</p></section>'
    guests += (f'<section>{head("What happened?")}<p>Play after the video. No peeking! Mark one answer for each.</p><div class=cols>'
               + "".join(f'<div class="q"><b>{n}. {E(q["q"])} <small>({q["level"]}, {pts[q["level"]]})</small></b>'
                         + "".join(f"<span>{E(o)}</span>" for o in q["options"]) + "</div>" for n, q in enumerate(quiz["recall"], 1))
               + f'</div><p>My points: ______ out of {total(quiz["recall"])}. The number after each question is what it is worth.</p></section>')
    if quiz["poll"]:
        guests += (f'<section>{head("Your vote")}<p>Hand this to your host when you are done.</p>'
                   '<div class="q big"><b>Which surprise did you like best?</b><p class="line"></p></div>'
                   + "".join(f'<div class="q big"><b>{E(p["q"])}</b>' + "".join(f"<span>{E(o)}</span>" for o in p["options"]) + "</div>"
                             for p in quiz["poll"]) + "</section>")

    by_time = sorted(quiz["find"], key=lambda f: rows_with(quiz["rows"], f["proof"])[0][0])
    host = ('<section><h1>Host answers</h1><p>Keep this away from the players. Times are from the start of each loop of the video.</p>'
            "<h2>Game 1: when to look</h2><table><tr><th>Time</th><th>What to spot</th><th>Level</th></tr>"
            + "".join(f'<tr><td>{when(rows_with(quiz["rows"], f["proof"]))}</td><td>{E(f["text"])}</td><td>{f["level"]}</td></tr>' for f in by_time)
            + "</table></section><section><h1>Host answers</h1><h2>Game 2</h2><table><tr><th>#</th><th>Question</th><th>Answer</th><th>Check in the video</th></tr>")
    for n, q in enumerate(quiz["recall"], 1):
        rows = proof_rows(quiz, q)
        if q.get("type") == "never":
            seen = "It never happens. The others are at " + when(rows)
        else:
            seen = "; ".join(f"{cards.stamp(t)} {s}" for t, s in rows)
        host += f'<tr><td>{n}</td><td>{E(q["q"])}</td><td><b>{E(q["answer"])}</b></td><td>{E(seen)}</td></tr>'
    host += (f'</table><h2>Scoring</h2><p>Game 1 is worth {total(quiz["find"])} points and Game 2 {total(quiz["recall"])}: '
             f'{total(quiz["find"] + quiz["recall"])} in all.</p></section>')

    guest_text = [quiz["title"], *(f["text"] for f in quiz["find"]),
                  *privacy.strings([[q["q"], q["options"]] for q in quiz["recall"]]),
                  *privacy.strings([[p["q"], p["options"]] for p in quiz["poll"]])]
    privacy.scan("the guest sheets", guest_text, quiz)
    return (document(quiz["title"] + " - guest sheets", guests, theme),
            document(quiz["title"] + " - host answers", host, theme))


def check_link(quiz, url):
    # Links hold long ID numbers, so only names, places and emails are looked for.
    privacy.scan("the link", [url], quiz, kinds=(privacy.EMAIL,))


def sign(quiz):
    theme = themes.pick(quiz["theme"])
    url = cards.check_url(quiz["url"])
    privacy.scan("the sign", [quiz["headline"], quiz["title"]], quiz)
    check_link(quiz, url)
    body = (f'<section class="sign">{art(theme)}<h1>{E(quiz["headline"])}</h1><p>Point your phone\'s camera here to play.</p>{cards.qr_svg(url)}'
            '<p><b>Game 1</b> while the video is on.<br><b>Game 2</b> when it is over. Then vote!</p>'
            f'<p class="url">{E(url)}</p></section>')
    return document(quiz["title"] + " - sign", body, theme)


def chrome():
    names = ("chromium", "chromium-browser", "google-chrome", "chrome")
    fixed = ("/opt/pw-browsers/chromium", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    return next((c for c in (*fixed, *map(shutil.which, names)) if c and Path(c).is_file()), None)


def pdf(page, dst):
    """Write page (HTML text) as a PDF at dst."""
    exe = chrome()
    if not exe:
        raise RuntimeError("No Chrome or Chromium found for the PDFs. Open the .html file beside it in any browser and print it.")
    src = dst.with_suffix(".html")
    src.write_text(page, encoding="utf-8")
    dst.unlink(missing_ok=True)
    subprocess.run([exe, "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={dst.resolve()}", src.resolve().as_uri()], check=True, capture_output=True, timeout=120)
    if not dst.is_file():
        raise RuntimeError(f"Chrome did not write {dst}")
    src.unlink()
