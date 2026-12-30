"""When the QR codes show on screen, and that each code reads back to its link."""
import re
from urllib.parse import urlsplit

FADES = 3               # seconds of fading that come with the hold
BEFORE, AFTER = 4, 5    # quiet seconds kept around a surprise
EDGE = 8                # keep away from the loop's join
COUNTDOWN_CLEAR = 180   # no card in the last three minutes before midnight
AFTER_ZERO = 60         # nor in the first minute after it
HOLDS = (40, 30, 25, 20, 15)


class NoRoom(Exception):
    pass


def secs(value):
    t = 0.
    for part in str(value).split(":"):      # 45, "1:45" or "1:02:03", as the video maker reads them
        t = t * 60 + float(part)
    return int(t + .5)


def stamp(n):
    return f"{n // 60}:{n % 60:02d}"


def check_url(url):
    u = urlsplit(url or "")
    if u.scheme != "https" or "." not in u.netloc or re.search(r"\s", url):
        raise ValueError(f"A QR code needs a real https link that guests' phones can open, not {url!r}.")
    if len(url) > 200:
        raise ValueError("That link is too long for a code that reads from across a room. Use a shorter one.")
    return url


def busy(scene, loop):
    spans = [(0, EDGE), (loop - EDGE, loop)]
    for e in scene.get("events", []):
        a = secs(e["at"])
        lasts = secs(e.get("for", 12 if e.get("do") in ("fireworks", "confetti", "message") else 15))
        spans.append((a - BEFORE, a + lasts + AFTER))
    count = scene.get("countdown")
    if count:
        if not isinstance(count, dict) or not re.fullmatch(r"(\d+:)?\d+:\d\d", str(count.get("zero_at"))):
            raise NoRoom('I cannot tell when the countdown reaches zero. Give it as "countdown": {"zero_at": "m:ss"}.')
        spans.append((0, 30))      # the "press play at" card
        spans.append((secs(count["zero_at"]) - COUNTDOWN_CLEAR, secs(count["zero_at"]) + AFTER_ZERO))
    return spans


def gaps(scene, loop):
    end, out = 0, []
    for a, b in sorted(busy(scene, loop)):
        if a > end:
            out.append((int(end + .999), int(a)))
        end = max(end, b)
    return out


def plan(scene, url):
    """The scene.json cards: the quiz early in the loop, the poll late. Longest hold that fits."""
    check_url(url)
    loop = secs(scene.get("loop") or "10:00")
    free = gaps(scene, loop)
    for hold in HOLDS:
        need = hold + FADES
        fits = [(a, b) for a, b in free if b - a >= need]
        if not fits:
            continue
        quiz_at = fits[0][0]
        poll_at = fits[-1][1] - need
        if poll_at >= quiz_at + need + 30:
            break
    else:
        raise NoRoom("There is no quiet stretch of 18 seconds or more for both QR codes. "
                     "Move two surprises apart in scene.json, then run this again.")
    card = lambda link, title, line, at: {"url": link, "title": title, "line": line, "at": [stamp(at)], "hold": hold, "place": "right"}
    return [card(url, "Did you see that?", "Scan to play along", quiz_at),
            card(url + "#poll", "Tell us what you thought", "Scan to vote", poll_at)]


def qr_png(url, path):
    import segno
    segno.make(url, error="m", micro=False).save(str(path), scale=10, border=4)


def qr_svg(url):
    import segno
    svg = segno.make(url, error="m", micro=False).svg_inline(scale=8, border=4, dark="#000", light="#fff")
    return re.sub(r'width="(\d+)" height="(\d+)"', r'viewBox="0 0 \1 \2"', svg, count=1)


def decode(image):
    """Every link a camera would read in a picture (a path or a PIL image)."""
    import zxingcpp
    from PIL import Image
    im = image if hasattr(image, "size") else Image.open(image)
    return [r.text for r in zxingcpp.read_barcodes(im.convert("L"))]
