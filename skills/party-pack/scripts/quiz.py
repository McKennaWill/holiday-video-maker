"""Read quiz.json and timeline.md, and check every answer against the timeline."""
import hashlib
import json
import re
import unicodedata
from pathlib import Path

POINTS = {"easy": 1, "hard": 3}
KINDS = ("fact", "first", "last", "count", "never")
# Only words that carry no fact. "over" and "under" stay: they are facts.
SMALL = {"a", "an", "the", "is", "are"}
NUMBERS = dict(zip("zero one two three four five six seven eight nine ten".split(), range(11)))
ASKING = {"what", "where", "who", "which", "when", "how", "did", "doe", "do", "happen", "happened", "of", "these", "first", "last"}
TIME = re.compile(r"(?<![\d:])(?:\d{1,2}:)?\d{1,3}:[0-5]\d(?![\d:])")


def read_timeline(text):
    """[(seconds, sentence)] for everything that happens at a time: the engine's "What happens" table,
    a two-column table, or lines that start with a time. The QR card table and other prose are ignored."""
    rows, header, section = [], None, ""
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#"):
            section, header = plain(line), None
        elif "qr card" in section:
            continue
        elif line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if not any(TIME.fullmatch(c) for c in cells):
                header = header if set("".join(cells)) <= set("-: ") else [plain(c) for c in cells]
                continue
            at = next(c for c in cells if TIME.fullmatch(c))
            if header and "what happens" in header:
                sentence = cells[header.index("what happens")]
            else:
                sentence = max((c for c in cells if not TIME.search(c)), key=len, default="")
            if sentence:
                rows.append((seconds(at), sentence))
        else:
            m = re.match(r"(?:[-*]\s+)?\**((?:\d{1,2}:)?\d{1,3}:[0-5]\d)\**\s*(?:[-–—:|]\s*)?(\S.*)", line)
            if m:
                rows.append((seconds(m[1]), m[2].strip()))
    return rows


def read_always(text):
    """Things that are in the video without a time: screen messages and what moves all the time."""
    out, on = [], False
    for line in text.splitlines():
        if line.startswith("#"):
            on = any(k in plain(line) for k in ("on the screen", "all the time"))
        elif on and line.startswith("- "):
            out.append(line[2:].strip().strip('"'))
    return out


def seconds(stamp):
    t = 0
    for part in stamp.split(":"):
        t = t * 60 + int(part)
    return t


def plain(text):
    return "".join(c for c in unicodedata.normalize("NFKD", str(text)) if not unicodedata.combining(c)).casefold()


def words(text):
    out = []
    for w in re.findall(r"[a-z0-9]+", re.sub(r"['’]s\b", "", plain(text))):
        if len(w) > 3 and w.endswith("es") and w[:-2].endswith(("ch", "sh", "x", "ss")):
            w = w[:-2]
        elif len(w) > 2 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        if w not in SMALL:
            out.append(w)
    return set(out)


def load(folder):
    folder = Path(folder)
    quiz = json.loads((folder / "quiz.json").read_text(encoding="utf-8"))
    path = folder / quiz.get("timeline", "timeline.md")
    if not path.is_file():
        raise FileNotFoundError(f"No timeline at {path}. Make the video's timeline.md first; it is the only source of facts.")
    text = path.read_text(encoding="utf-8")
    quiz["rows"], quiz["always"] = read_timeline(text), read_always(text)
    quiz.setdefault("points", dict(POINTS))
    quiz.setdefault("poll", [])
    quiz.setdefault("url", "")
    quiz.setdefault("title", "Holiday quiz")
    quiz.setdefault("headline", "Did you see that?")
    scene = folder / "scene.json"
    scene = json.loads(scene.read_text(encoding="utf-8")) if scene.is_file() else {}
    quiz.setdefault("theme", scene.get("occasion", ""))
    # A countdown video is played once from the start. Every other video repeats, and guests join at any moment.
    quiz["repeats"] = not scene.get("countdown")
    said = re.search(r"(?:one round is|repeats every)\s+((?:\d{1,2}:)?\d{1,3}:[0-5]\d)", text, re.I)
    round_ = scene.get("loop") or (said and said[1]) or quiz.get("round")
    quiz["round"] = _seconds_of(round_) if quiz["repeats"] and round_ else 0
    if quiz["round"]:
        for q in quiz.get("recall", []):
            _name_the_round(q, quiz["round"])
    for f in quiz.get("find", []):
        f.setdefault("text", f.get("proof", ""))
    _spread(quiz.get("recall", []))
    return quiz


def _seconds_of(value):
    return int(value) if isinstance(value, (int, float)) else seconds(str(value).split(".")[0])


def in_words(n):
    """600 as "10 minutes", 150 as "2 minutes 30 seconds"."""
    parts = [f"{v} {unit}{'s' * (v != 1)}" for v, unit in ((n // 60, "minute"), (n % 60, "second")) if v]
    return " ".join(parts)


def _name_the_round(q, length):
    """A count is only fair for one round: someone who watched three rounds saw three times as many."""
    phrase = f"in any {in_words(length)}"
    if q.get("type") == "count" and phrase not in q.get("q", "").lower():
        q["q"] = f"{q.get('q', '').rstrip().rstrip('?')} {phrase}?"


def _spread(questions):
    """Move each right answer so the positions take turns. Counts stay in number order."""
    turn = None
    for q in questions:
        opts, ans = q.get("options", []), q.get("answer")
        if q.get("type") == "count" or ans not in opts:
            continue
        if turn is None:
            turn = hashlib.sha256(q["id"].encode()).digest()[0]
        rest = [o for o in opts if o != ans]
        rest.insert(turn % len(opts), ans)
        q["options"] = rest
        turn += 1


def rows_with(rows, phrase):
    """Rows that hold this exact phrase, ignoring capitals."""
    p = plain(phrase).strip()
    return [r for r in rows if p and re.search(rf"(?<!\w){re.escape(p)}(?!\w)", plain(r[1]))]


def rows_saying(rows, text):
    """Rows that hold every word of a short description."""
    w = words(text)
    return [r for r in rows if w and w <= words(r[1])]


def number(text):
    t = plain(text).strip()
    return int(t) if t.isdigit() else NUMBERS.get(t)


def proof_rows(quiz, q):
    """The timeline rows behind a question's right answer."""
    rows, kind = quiz["rows"], q.get("type", "fact")
    if kind == "fact":
        return rows_with(rows, q.get("proof", ""))
    if kind == "count":
        return rows_with(rows, q.get("count", ""))
    picks = [q["answer"]] if kind in ("first", "last") else [o for o in q["options"] if o != q["answer"]]
    return [r for o in picks for r in rows_saying(rows, o)[:1]]


def check(quiz):
    """A list of problems, each saying what to change. Empty means every answer is backed by the timeline."""
    bad = []
    rows, find, recall = quiz["rows"], quiz.get("find", []), quiz.get("recall", [])
    if not rows:
        return ["No timed rows found in timeline.md, so nothing can be checked."]
    ids = [x.get("id") for x in find + recall + quiz["poll"]]
    bad += [f"id used twice: {i}" for i in sorted({str(i) for i in ids if ids.count(i) > 1})]
    for name, group in (("Game 1", find), ("Game 2", recall)):
        for level in ("easy", "hard"):
            if sum(x.get("level") == level for x in group) < 2:
                bad.append(f"{name} needs at least two {level} items, so children and adults both get some")
    for x in find + recall:
        if x.get("level") not in quiz["points"]:
            bad.append(f"{x.get('id')}: level must be easy or hard")

    for f in find:
        hits = rows_with(rows, f.get("proof", ""))
        if not hits:
            bad.append(f"{f['id']}: not in the timeline: {f.get('proof')!r}. Copy the words of one row.")
            continue
        extra = words(f["text"]) - words(" ".join(r[1] for r in hits)) - {"something", "someone"}
        if extra:
            bad.append(f"{f['id']}: the timeline does not say {', '.join(sorted(extra))}. Use its words.")

    for q in recall:
        i, kind, opts, ans = q.get("id"), q.get("type", "fact"), q.get("options", []), q.get("answer")
        if kind not in KINDS:
            bad.append(f"{i}: type must be one of {', '.join(KINDS)}")
            continue
        if opts.count(ans) != 1 or len({plain(o) for o in opts}) != len(opts) or len(opts) < 2:
            bad.append(f"{i}: the answer must appear exactly once, with no repeated options")
            continue
        others = [o for o in opts if o != ans]
        if kind == "fact":
            hits = rows_with(rows, q.get("proof", ""))
            if not hits:
                bad.append(f"{i}: not in the timeline: {q.get('proof')!r}. Copy the words of one row.")
                continue
            said = set().union(*(words(r[1]) for r in hits))
            if not words(ans) <= said:
                bad.append(f"{i}: the answer {ans!r} is not what the timeline says: {hits[0][1]!r}")
            bad += [f"{i}: the wrong option {o!r} is also true in that row" for o in others if words(o) <= said]
            if not (words(q.get("q", "")) - ASKING) & said:
                bad.append(f"{i}: the question shares no word with its proof row, so it may be about something else")
        elif kind in ("first", "last") and quiz["repeats"]:
            bad.append(f"{i}: the video repeats and guests arrive at any moment, so there is no fair answer to which happened {kind}. "
                       "Ask something else; only a countdown video, played once from the start, can have this.")
        elif kind in ("first", "last"):
            found = {o: rows_saying(rows, o) for o in opts}
            lost = [o for o, r in found.items() if not r]
            if lost:
                bad.append(f"{i}: not in the timeline: {', '.join(map(repr, lost))}")
                continue
            vague = [o for o, r in found.items() if len(r) > 1]
            if vague:
                bad.append(f"{i}: matches more than one row, say more: {', '.join(map(repr, vague))}")
                continue
            pick = (min if kind == "first" else max)(opts, key=lambda o: found[o][0][0])
            if pick != ans or len({r[0][0] for r in found.values()}) != len(opts):
                bad.append(f"{i}: by the timeline, {pick!r} happened {kind}")
            if kind not in words(q.get("q", "")):
                bad.append(f"{i}: the question must ask which happened {kind}")
        elif kind == "count" and quiz["repeats"] and not quiz["round"]:
            bad.append(f'{i}: add "round": the length of the video before it starts over, such as "round": "10:00", to quiz.json')
        elif kind == "count":
            n = len(rows_with(rows, q.get("count", "")))
            if not n or number(ans) != n:
                bad.append(f"{i}: {q.get('count')!r} is in the timeline {n} times, not {ans}")
        else:
            said = set().union(*(words(r[1]) for r in rows), *(words(a) for a in quiz["always"]))
            if rows_saying(rows, ans) or words(ans) <= said:
                bad.append(f"{i}: {ans!r} did happen, or uses only words the timeline uses. Invent something clearly absent.")
            bad += [f"{i}: the option {o!r} is not in the timeline" for o in others if not rows_saying(rows, o)]
            if not words(q.get("q", "")) & {"not", "never"}:
                bad.append(f"{i}: the question must say it asks what did NOT happen")

    # Game 1 is open while the video plays, so it must not answer Game 2.
    shown = [words(f["text"]) for f in find] + [words(quiz["headline"])]
    for n, q in enumerate(recall):
        kind = q.get("type", "fact")
        if kind == "fact":
            secret = words(q.get("answer", "")) - words(q.get("q", ""))
            earlier = [words(p.get("q", "")) for p in recall[:n]]
            if secret and any(secret <= s for s in shown + earlier):
                bad.append(f"{q['id']}: Game 1 or an earlier question gives away the answer {q['answer']!r}. Drop one of them.")
        elif kind == "never":
            seen = [o for o in q.get("options", []) if o != q.get("answer") and any(rows_saying(rows, o) and words(o) & s == words(o) for s in shown)]
            if len(seen) > 1:
                bad.append(f"{q['id']}: Game 1 gives away this answer by listing {len(seen)} of the true options. List at most one.")
        elif kind == "count":
            key = words(q.get("count", ""))
            if sum(key <= s for s in shown) > 1:
                bad.append(f"{q['id']}: Game 1 gives away the count of {q.get('count')!r}. Name it in at most one item.")

    for p in quiz["poll"]:
        if len(p.get("options", [])) < 2 or not p.get("q"):
            bad.append(f"{p.get('id')}: a poll question needs a question and at least two options")
    return bad
