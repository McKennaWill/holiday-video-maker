import copy, json, re, shutil, subprocess, sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL / "scripts"))
import cards, pages, party, privacy, quiz as Q, sheets, themes      # noqa: E402

EXAMPLE = SKILL / "tests/example"
URL = "https://claude.ai/public/artifacts/00000000-0000-4000-8000-000000000000"


@pytest.fixture
def work(tmp_path):
    for f in EXAMPLE.iterdir():
        shutil.copy(f, tmp_path / f.name)
    return tmp_path


def load(work, edit=None):
    p = work / "quiz.json"
    if edit:
        data = json.loads(p.read_text())
        edit(data)
        p.write_text(json.dumps(data))
    return Q.load(work)


def problems(work, edit):
    return "\n".join(Q.check(load(work, edit)))


def item(data, i):
    return next(x for x in data["find"] + data["recall"] if x["id"] == i)


# ---------- the timeline is the only source of facts

def test_example_passes(work):
    assert Q.check(load(work)) == []


def test_timeline_read_from_table_or_list():
    for text in ("| When | What |\n|---|---|\n| 1:05 | A bat flies |\n", "- 1:05 A bat flies\n", "1:05 - A bat flies\n"):
        assert Q.read_timeline(text) == [(65, "A bat flies")]


def test_engine_timeline_gives_surprises_only():
    text = (EXAMPLE / "timeline.md").read_text() + "\n## QR cards\n\n| Time | Until | Title |\n|---|---|---|\n| 0:34 | 1:17 | Did you see that? |\n"
    rows = Q.read_timeline(text)
    assert rows[0] == (60, "A black cat named Noodle looks over the sofa") and len(rows) == 9
    assert "Happy Halloween" in Q.read_always(text) and "Stars in the sky" in Q.read_always(text)


def test_never_answer_cannot_be_something_always_there(work):
    assert "did happen" in problems(work, lambda d: item(d, "r-never").update(
        options=["Stars in the sky", "A bat flies across the window", "A witch rides her broom"], answer="Stars in the sky"))


def test_form_link_is_on_the_page(work):
    _, page = build(work, lambda d: d.update(form="https://forms.gle/abc123"))
    assert "https://forms.gle/abc123" in page
    with pytest.raises(ValueError):
        build(work, lambda d: d.update(form="javascript:alert(1)"))


ENGINE = SKILL.parent / "make-holiday-video/scripts"


@pytest.mark.skipif(not (ENGINE / "engine/scene.py").is_file(), reason="the video maker is not here yet")
def test_video_maker_accepts_our_cards_and_writes_this_timeline():
    sys.path.insert(0, str(ENGINE))
    from engine import scene as S
    s, r = S.check(SCENE, files=False)
    assert not r.problems and S.timeline(s) == (EXAMPLE / "timeline.md").read_text()
    s, r = S.check(SCENE | {"cards": cards.plan(SCENE, URL)}, files=False)
    assert not r.problems and not any("QR card" in n for n in r.notes), r.problems + r.notes


def test_header_prose_with_times_is_not_an_event():
    assert Q.read_timeline("The video is 30:00 long and repeats every 10:00.\n") == []


@pytest.mark.parametrize("edit,word", [
    (lambda d: item(d, "f-bat").update(proof="A dragon flies"), "not in the timeline"),
    (lambda d: item(d, "f-bat").update(text="A green bat flies"), "green"),
    (lambda d: item(d, "r-broom").update(answer="A bicycle"), "bicycle"),
    (lambda d: item(d, "r-yarn")["options"].append("orange yarn"), "also true"),
    (lambda d: item(d, "r-never").update(answer="A bat flies across the window"), "did happen"),
    (lambda d: item(d, "r-count").update(answer="3"), "2 times"),
    (lambda d: item(d, "r-witch").update(q="Where did the dentist go?"), "question"),
    (lambda d: item(d, "r-witch").update(options=["The moon", "The moon"]), "repeated"),
    (lambda d: item(d, "f-bat").update(id="f-spider"), "twice"),
    (lambda d: d.update(find=[x for x in d["find"] if x["level"] == "hard"]), "easy"),
    (lambda d: d.update(recall=[x for x in d["recall"] if x["level"] == "easy"]), "hard"),
])
def test_wrong_quizzes_are_refused(work, edit, word):
    assert word in problems(work, edit)


def test_first_game_must_not_give_away_the_second(work):
    def edit(d):
        d["find"].append({"id": "f-yarn", "level": "hard", "proof": "Noodle bats a ball of orange yarn across the rug"})
    assert "gives away" in problems(work, edit)


def test_answers_are_spread_across_positions(work):
    page = load(work)
    spots = [r["options"].index(r["answer"]) for r in page["recall"] if r.get("type") != "count"]
    assert max(spots.count(s) for s in set(spots)) <= len(spots) / 2


# ---------- privacy

def build(work, edit=None):
    q = load(work, edit)
    assert Q.check(q) == []
    return q, pages.build(q)


@pytest.mark.parametrize("leak", ["Marigold", "marigold fennimore", "Barnaby's", "Puddlewick", "Bárnaby",
                                  "host@example.com", "555-010-4477", "12 Acorn Street"])
def test_private_things_stop_the_build(work, leak):
    with pytest.raises(privacy.Leak):
        build(work, lambda d: d["poll"].append({"id": "p-x", "q": f"Thank {leak}?", "options": ["a", "b"]}))


def test_names_list_is_required(work):
    with pytest.raises(privacy.Leak, match="private"):
        build(work, lambda d: d.pop("private"))


def test_chosen_contact_is_allowed_on_the_page_only(work):
    q, page = build(work, lambda d: d.update(contact={"email": "host@example.com", "sms": "+15550104477"}))
    assert "host@example.com" in page
    guests, _ = sheets.build(q | {"url": URL})
    assert "host@example.com" not in guests


# ---------- the page

def test_page_has_no_times_no_proofs_and_loads_nothing(work):
    _, page = build(work)
    data = json.loads(re.search(r'id="data">(.*?)</script>', page, re.S).group(1))
    assert not any(k in x for x in data["find"] + data["recall"] for k in ("proof", "count"))
    assert not re.search(r"\b\d{1,2}:\d\d\b", json.dumps(data))
    assert not re.search(r'(src|href)="https?:|url\(https?:|<img', page)
    assert '<meta name="claude:search"' in page and "Marigold" not in page


def test_every_theme_is_readable_and_drawn():
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
        return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]

    def ratio(a, b):
        hi, lo = sorted((lum(a), lum(b)), reverse=True)
        return (hi + .05) / (lo + .05)

    assert set(themes.THEMES) == {"winter", "newyear", "valentines", "spring", "summer", "halloween", "harvest", "birthday", "plain"}
    for name, t in themes.THEMES.items():
        assert "<svg" in t["art"]
        for mode in ("light", "dark"):
            c = t[mode]
            for fg, bg, least in (("ink", "bg", 7), ("ink", "card", 7), ("onaccent", "accent", 4.5),
                                  ("onhead", "head", 4.5), ("line", "bg", 3), ("line", "card", 3), ("mark", "bg", 4.5)):
                assert ratio(c[fg], c[bg]) >= least, f"{name} {mode}: {fg} on {bg} {ratio(c[fg], c[bg]):.1f}"


@pytest.mark.parametrize("occasion,theme", [("halloween", "halloween"), ("Christmas", "winter"), ("New Year's Eve", "newyear"),
                                             ("thanksgiving", "harvest"), ("birthday party", "birthday"), ("Tuesday", "plain")])
def test_theme_follows_the_occasion(occasion, theme):
    assert themes.pick(occasion) == theme


# ---------- QR cards

SCENE = json.loads((EXAMPLE / "scene.json").read_text())


def spans(cs):
    return [(cards.secs(a), cards.secs(a) + c["hold"] + 3) for c in cs for a in c["at"]]


def test_cards_miss_every_surprise():
    cs = cards.plan(SCENE, URL)
    assert [c["url"] for c in cs] == [URL, URL + "#poll"]
    for s, e in spans(cs):
        assert 0 <= s and e <= 600
        for ev in SCENE["events"]:
            a = cards.secs(ev["at"])
            assert e <= a or s >= a + ev["for"], (s, e, ev)
    (a, b), (c, d) = spans(cs)
    assert b < c


def test_cards_stay_clear_of_a_countdown():
    scene = copy.deepcopy(SCENE) | {"countdown": {"zero_at": "8:00", "clock": "12:00 AM"}}
    for s, e in spans(cards.plan(scene, URL)):
        assert e <= 8 * 60 - 180 or s >= 8 * 60 + 60


def test_cards_say_so_when_there_is_no_room():
    scene = copy.deepcopy(SCENE) | {"events": [{"at": f"{i // 4}:{i % 4 * 15:02d}", "for": 15} for i in range(40)]}
    with pytest.raises(cards.NoRoom):
        cards.plan(scene, URL)


def test_unknown_countdown_is_not_guessed():
    with pytest.raises(cards.NoRoom, match="countdown"):
        cards.plan(SCENE | {"countdown": {"when": "soon"}}, URL)


def test_code_decodes_back(tmp_path):
    for link in (URL, URL + "#poll"):
        cards.qr_png(link, tmp_path / "q.png")
        assert cards.decode(tmp_path / "q.png") == [link]


@pytest.mark.parametrize("bad", ["", "LINK", "http://x.test", "file:///tmp/index.html", "https://example.com/" + "a" * 300])
def test_useless_links_are_refused(bad):
    with pytest.raises(ValueError):
        cards.check_url(bad)


# ---------- the whole command

def run(*args):
    return subprocess.run([sys.executable, str(SKILL / "scripts/party.py"), *map(str, args)], capture_output=True, text=True)


def test_kit_end_to_end(work, tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    r = run("kit", work, "--out", out, "--url", URL)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.strip().endswith("KIT_OK")
    for f in ("index.html", "guest-sheets.pdf", "host-answers.pdf", "sign.pdf", "qr-quiz.png", "qr-poll.png", "poll-form.txt"):
        assert (out / f).stat().st_size > 200, f
    assert json.loads((work / "quiz.json").read_text())["url"] == URL
    scene = json.loads((work / "scene.json").read_text())
    assert [c["url"] for c in scene["cards"]] == [URL, URL + "#poll"]
    from pypdf import PdfReader
    text = lambda f: " ".join(p.extract_text() for p in PdfReader(out / f).pages)
    assert "Noodle" in text("guest-sheets.pdf") and "1:55" in text("host-answers.pdf")
    assert "1:55" not in text("guest-sheets.pdf")
    assert len(PdfReader(out / "sign.pdf").pages) == 1
    # running it again changes nothing
    assert run("kit", work, "--out", out).returncode == 0
    assert json.loads((work / "scene.json").read_text()) == scene


def test_kit_without_a_link_still_makes_paper_games(work, tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    r = run("kit", work, "--out", out, "--no-link")
    assert r.returncode == 0, r.stdout + r.stderr
    assert (out / "guest-sheets.pdf").exists() and not (out / "sign.pdf").exists()
    assert json.loads((work / "scene.json").read_text())["cards"] == []


def test_failure_says_what_to_do(work, tmp_path_factory):
    load(work, lambda d: item(d, "r-count").update(answer="3"))
    r = run("check", work)
    assert r.returncode == 1
    lines = r.stdout.strip().splitlines()
    assert lines[-1] == "CHECK_PROBLEM" and any(l.startswith("FIX ") and "2 times" in l for l in lines)


@pytest.mark.parametrize("args,word", [(("kit",), "KIT_PROBLEM"), (("page",), "PAGE_PROBLEM")])
def test_every_failure_ends_the_same_way(tmp_path, args, word):
    r = run(*args, tmp_path, "--out", tmp_path / "out")
    assert r.returncode == 1 and r.stdout.strip().splitlines()[-1] == word and "FIX " in r.stdout


def test_link_with_an_id_passes_but_a_named_link_does_not(work):
    q = load(work)
    sheets.check_link(q, URL)
    with pytest.raises(privacy.Leak):
        sheets.check_link(q, "https://fennimore.example.com/quiz")


# ---------- order questions and counts in a video that repeats

def order_question(kind, answer):
    return {"id": "r-order", "level": "hard", "type": kind, "q": f"Which of these happened {kind}?",
            "options": ["A witch rides her broom", "A bat flies across the window", "An owl hoots"], "answer": answer}


def countdown(work):
    p = work / "scene.json"
    p.write_text(json.dumps(json.loads(p.read_text()) | {"countdown": {"zero_at": "9:00", "clock": "12:00 AM"}}))


@pytest.mark.parametrize("kind", ["first", "last"])
def test_order_questions_are_refused_when_the_video_repeats(work, kind):
    found = problems(work, lambda d: d["recall"].append(order_question(kind, "A bat flies across the window")))
    assert "r-order" in found and "repeats" in found and "countdown" in found


@pytest.mark.parametrize("kind,right,wrong", [("first", "A bat flies across the window", "An owl hoots"),
                                              ("last", "An owl hoots", "A witch rides her broom")])
def test_order_questions_work_with_a_countdown(work, kind, right, wrong):
    countdown(work)
    q = load(work, lambda d: d["recall"].append(order_question(kind, right)))
    assert not [p for p in Q.check(q) if p.startswith("r-order")]
    assert f"happened {kind}" in problems(work, lambda d: d["recall"][-1].update(answer=wrong))


def question(quiz, i):
    return next(x for x in quiz["recall"] if x["id"] == i)["q"]


def test_count_questions_name_the_round(work):
    assert question(load(work), "r-count") == "How many times did Noodle show up in any 10 minutes?"
    q = load(work, lambda d: item(d, "r-count").update(q="In any 10 minutes, how many times did Noodle show up?"))
    assert question(q, "r-count").count("10 minutes") == 1


def test_count_questions_stay_as_written_with_a_countdown(work):
    countdown(work)
    assert question(load(work), "r-count") == "How many times did Noodle show up?"


def test_round_length_comes_from_the_timeline_or_is_asked_for(work):
    (work / "scene.json").unlink()
    assert "in any 10 minutes" in question(load(work), "r-count")
    (work / "timeline.md").write_text("\n".join(f"{t // 60}:{t % 60:02d} {s}" for t, s in Q.read_timeline((work / "timeline.md").read_text())))
    assert '"round"' in problems(work, lambda d: None)
    assert "in any 2 minutes 30 seconds" in question(load(work, lambda d: d.update(round="2:30")), "r-count")


def test_countdown_pages_do_not_say_the_video_repeats(work):
    assert "video repeats" in sheets.build(load(work))[0]
    countdown(work)
    q = load(work)
    guests, host = sheets.build(q)
    assert "repeats" not in guests and "loop" not in host and pages.data(q)["repeats"] is False


@pytest.mark.parametrize("finds,asks", [(5, 7), (10, 8)])
def test_guest_sheets_are_large_and_one_page_each(work, tmp_path, finds, asks):
    q = load(work)
    lines = [r[1] for r in q["rows"]]
    q["find"] = [{"id": f"f{i}", "level": "easy" if i < finds // 2 else "hard", "text": s, "proof": s} for i, s in enumerate((lines * 2)[:finds])]
    q["recall"] = [dict(q["recall"][i % len(q["recall"])], id=f"r{i}") for i in range(asks)]
    guests, _ = sheets.build(q)
    sheets.pdf(guests, tmp_path / "g.pdf", pages=3)
    from pypdf import PdfReader
    sizes = []
    for page in PdfReader(tmp_path / "g.pdf").pages:
        page.extract_text(visitor_text=lambda t, cm, tm, font, size: sizes.append((t.strip(), abs(size * tm[0] * cm[0]))))
    assert len(PdfReader(tmp_path / "g.pdf").pages) == 3
    body = [s for t, s in sizes if t.startswith(("A ", "Noodle bats", "Her broom"))]
    assert body and min(body) >= 14


def test_sign_code_fills_the_page(work, tmp_path):
    q = load(work) | {"url": URL}
    sheets.pdf(sheets.sign(q), tmp_path / "s.pdf")
    import pypdfium2
    image = pypdfium2.PdfDocument(str(tmp_path / "s.pdf"))[0].render(scale=1).to_pil().convert("L")
    import zxingcpp
    p = zxingcpp.read_barcodes(image)[0].position
    assert (p.top_right.x - p.top_left.x) / image.width >= .6


def test_qr_code_maker_is_fetched_by_the_video_makers_installer(monkeypatch):
    asked = []; monkeypatch.setattr(party.importlib.util, "find_spec", lambda name: None)
    engine = type(sys)("engine"); engine.boot = type(sys)("boot"); engine.boot.ready = lambda: asked.append(1) or True
    monkeypatch.setitem(sys.modules, "engine", engine); assert party.installed() and asked == [1]
    engine.boot.ready = lambda: False; assert not party.installed()      # no internet: it stops, and the installer has said why
