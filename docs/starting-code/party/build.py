#!/usr/bin/env python3
"""Check a holiday quiz against its timeline, then build the phone page and the printable sheets.

  python3 build.py QUIZ_FOLDER --out DIR          check everything, write index.html (and the PDFs once "url" is set)
  python3 build.py QUIZ_FOLDER --check            check only
"""
import argparse, html, json, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
E = html.escape


def check(quiz, folder):
    """Return a list of problems. Every fact must be found, word for word, in the timeline."""
    bad, tl = [], (folder / quiz["timeline"]).resolve()
    if not tl.is_file():
        return [f"timeline not found: {tl}"]
    lines = tl.read_text(encoding="utf-8").splitlines()
    text = "\n".join(lines)
    ids = [x["id"] for x in quiz["find"] + quiz["recall"]]
    bad += [f"id used twice: {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for x in quiz["find"] + quiz["recall"]:
        if x["level"] not in quiz["points"]:
            bad.append(f"{x['id']}: unknown level {x['level']}")
        if x["key"] not in text:
            bad.append(f"{x['id']}: not in the timeline: {x['key']}")
    for f in quiz["find"]:      # each time must be on a timeline row that holds the same fact, and none may be left out
        rows = [l for l in lines if f["key"] in l]
        real = {t for l in rows for t in re.findall(r"\b\d{1,2}:\d\d\b", l.split("|")[1] if l.startswith("|") else "")}
        if real != set(f["when"]):
            bad.append(f"{f['id']}: times {f['when']} but the timeline says {sorted(real)}")
    for q in quiz["recall"]:
        if q["options"].count(q["answer"]) != 1 or len(set(q["options"])) != len(q["options"]):
            bad.append(f"{q['id']}: the answer must appear exactly once, with no repeated options")
        if not q.get("check"):
            bad.append(f"{q['id']}: say how the host can check it in the video")
    spots = [q["options"].index(q["answer"]) for q in quiz["recall"] if q["answer"] in q["options"]]
    if spots and max(spots.count(s) for s in spots) > len(spots) / 2:
        bad.append("more than half the right answers are in the same position")
    return bad


def private(name, page, quiz):
    """Stop if a page that guests can open holds a blocked name, an email address or a picture file."""
    hits = [w for w in quiz["blocked_words"] if re.search(rf"\b{re.escape(w)}\b", page, re.I)]
    hits += re.findall(r"[\w.+-]+@[\w-]+\.\w+", page.replace("css2?family", ""))
    hits += re.findall(r"<img|data:image", page)
    if hits:
        sys.exit(f"STOP: {name} holds something private: {', '.join(hits)}")


def build_page(quiz, name):
    strip = lambda x, keep: {k: x[k] for k in keep if k in x}      # leave out times, sources and the blocked list
    data = {k: quiz[k] for k in ("intro", "find_help", "points", "loop_minutes")} | {
        "name": name,
        "find": [strip(f, ("id", "level", "text")) for f in quiz["find"]],
        "recall": [strip(q, ("id", "level", "q", "options", "answer", "was", "note")) for q in quiz["recall"]]}
    page = (HERE / "assets/page.html").read_text(encoding="utf-8")
    for k, v in (("TITLE", E(quiz["title"])), ("SEARCH", E(quiz["search"])), ("HEADLINE", E(quiz["headline"])),
                 ("DATA", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))):
        page = page.replace(f"__{k}__", v)
    return page


def sheet(title, body):
    css = (HERE / "assets/print.css").read_text(encoding="utf-8")
    return (f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>{E(title)}</title><link rel="stylesheet" '
            'href="https://fonts.googleapis.com/css2?family=Graduate&family=Nunito+Sans:wght@400;700&display=swap">'
            f"<style>{css}</style><body>{body}</body></html>")


def build_sheets(quiz):
    import segno
    p, pts = quiz["points"], lambda l: f"{quiz['points'][l]} point{'s' * (quiz['points'][l] != 1)} each"
    total = lambda xs: sum(p[x["level"]] for x in xs)
    num = {q["id"]: i for i, q in enumerate(quiz["recall"], 1)}
    team = '<p class="team">Name or team: ______________________</p>'
    qr = segno.make(quiz["url"], error="m", micro=False).svg_inline(scale=8, border=4)
    qr = re.sub(r'width="(\d+)" height="(\d+)"', r'viewBox="0 0 \1 \2"', qr, count=1)
    guests = (f'<section class="sign"><h1>{E(quiz["headline"])}</h1><p>Point your phone\'s camera here to play<br>the {E(quiz["title"])}.</p>{qr}'
              f'<p>Game 1 while the video is on.<br>Game 2 when it\'s over.</p><p class="url">{E(quiz["url"])}</p></section>')
    guests += (f'<section><div class="top"><h1>Search and find</h1>{team}</div><p>{E(quiz["find_help"].replace("Tap", "Tick"))} '
               f'The video repeats every {quiz["loop_minutes"]} minutes, so you can start any time.</p>')
    for l in p:
        guests += f'<h2>{l.title()}: {pts(l)}</h2><div class="cols">' + "".join(
            f'<div class="tick"><i></i>{E(f["text"])}</div>' for f in quiz["find"] if f["level"] == l) + "</div>"
    guests += f'<p>My points: ______ out of {total(quiz["find"])}</p></section>'
    guests += (f'<section><div class="top"><h1>What happened?</h1>{team}</div><p>Play after the video. No peeking at the TV! Mark one answer for each.</p><div class="cols" style="margin-top:9pt">'
               + "".join(f'<div class="q"><b>{num[q["id"]]}. {E(q["q"])} ({q["level"].title()}, {p[q["level"]]})</b>'
                         + "".join(f"<span>{E(o)}</span>" for o in q["options"]) + "</div>" for q in quiz["recall"])
               + f'</div><p>My points: ______ out of {total(quiz["recall"])}. The number after each question is what it is worth.</p></section>')
    host = (f'<section><h1>Host answers</h1><p>Keep this away from the players. Times are from the start of the video, which repeats every {quiz["loop_minutes"]} minutes.</p>'
            '<h2>Game 1: when to look</h2><table><tr><th>Surprise</th><th>Level</th><th>Time</th></tr>'
            + "".join(f'<tr><td>{E(f["text"])}</td><td>{f["level"].title()}</td><td>{", ".join(f["when"])}</td></tr>'
                      for f in sorted(quiz["find"], key=lambda f: tuple(map(int, f["when"][0].split(":"))))) + "</table></section>")
    host += ('<section><h1>Host answers</h1><h2>Game 2</h2><table><tr><th>#</th><th>Question</th><th>Answer</th><th>Check in the video</th></tr>'
             + "".join(f'<tr><td>{num[q["id"]]}</td><td>{E(q["q"])}</td><td><b>{E(q["answer"])}</b></td><td>{E(q["check"])}</td></tr>' for q in quiz["recall"])
             + f'</table><h2>Scoring</h2><p>Game 1 is worth {total(quiz["find"])} points and Game 2 {total(quiz["recall"])}, '
             f'{total(quiz["find"] + quiz["recall"])} in all.</p></section>')
    return sheet("Guest sheets", guests), sheet("Host answers", host)


def pdf(src, dst):
    exe = next((c for c in ("/opt/pw-browsers/chromium", *map(shutil.which, ("google-chrome", "chromium", "chromium-browser", "chrome")))
                if c and Path(c).exists()), None)
    if not exe:
        sys.exit(f"No Chrome found for the PDFs. Open {src} in any browser and print it instead.")
    dst.unlink(missing_ok=True)
    subprocess.run([exe, "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=8000",
                    f"--print-to-pdf={dst}", src.as_uri()], check=True, capture_output=True, timeout=120)
    if not dst.is_file():
        sys.exit(f"Chrome did not write {dst}")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("folder", type=Path); a.add_argument("--out", type=Path); a.add_argument("--check", action="store_true")
    a = a.parse_args()
    folder = a.folder.resolve()
    quiz = json.loads((folder / "quiz.json").read_text(encoding="utf-8"))
    if problems := check(quiz, folder):
        sys.exit("PROBLEMS\n- " + "\n- ".join(problems))
    page = build_page(quiz, folder.name)
    private("the phone page", page, quiz)
    print(f"CHECK_OK {len(quiz['find'])} things to find, {len(quiz['recall'])} questions, all in the timeline")
    if a.check:
        return
    if not a.out:
        sys.exit("Say where to build with --out DIR")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "index.html").write_text(page, encoding="utf-8")
    print("wrote", a.out / "index.html")
    if not quiz["url"]:
        print('No PDFs yet: publish index.html, put its link in "url" in quiz.json, and run this again.')
        return
    guests, host = build_sheets(quiz)
    private("the guest sheets", guests, quiz)
    for name, text in (("guest-sheets", guests), ("host-answers", host)):
        src = a.out / f"{name}.html"
        src.write_text(text, encoding="utf-8")
        pdf(src.resolve(), (a.out / f"{name}.pdf").resolve())
        print("wrote", a.out / f"{name}.pdf")


if __name__ == "__main__":
    main()
