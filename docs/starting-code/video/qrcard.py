"""QR code cards for the TV: a quiz code early on, a poll code near the end.

Put a qr.json in the workspace and every renderer adds the cards. Without one, nothing changes.
  {"cards":[{"url":"https://...","title":"Did you see that?","line":"Scan to play along",
             "at":["0:20","10:20"],"hold":40,"place":"right"}]}
at: when it appears, from the start. hold: seconds fully visible. place: left, center or right.
size: height of the code as a share of the screen, normally 0.37. Bigger reads from farther but covers the scoreboard.

  python3 qrcard.py check [timeline.md]     can phones read it, and does it cover a surprise?
"""
import json, re, sys
import cv2, numpy as np

FADE, SIZE = 1.5, .37
KEEP = {}      # places a card must never cover: name=(left, top, right, bottom)
DARK, CREAM, GOLD = (24, 30, 44), (214, 232, 242), (92, 164, 214)      # blue, green, red


def secs(s):
    m, _, r = str(s).rpartition(":")
    return int(m or 0) * 60 + float(r)


def draw(c, W, H):
    """The finished card and its transparency. Modules are whole pixels, so every edge is sharp."""
    import segno
    from PIL import Image, ImageDraw, ImageFont
    q = np.array([list(r) for r in segno.make(c["url"], error="m", micro=False).matrix], np.uint8)
    q = np.pad(q, 4)      # the empty border phones need
    k = max(1, int(c.get("size", SIZE) * H / len(q)))
    code = np.where(np.kron(q, np.ones((k, k), np.uint8))[..., None] > 0, np.uint8(DARK), np.uint8(CREAM))
    n, u = len(code), H / 1449
    pad = round(22 * u)
    font = lambda s: ImageFont.truetype("fonts/Graduate-Regular.ttf", s)

    def fit(text, big):
        s = round(big * u)
        while font(s).getlength(text) > n and s > 8:
            s -= 1
        return font(s)
    ft, fl = fit(c["title"], 44), fit(c.get("line", ""), 30)
    top = round(ft.size * 1.55)
    bot = round(fl.size * 1.7) if c.get("line") else 0
    im = Image.new("RGB", (n + 2 * pad, n + 2 * pad + top + bot), DARK[::-1])
    d = ImageDraw.Draw(im)
    x = im.width / 2
    d.text((x, pad * .7 + top / 2), c["title"], font=ft, fill=CREAM[::-1], anchor="mm")
    if bot:
        d.text((x, im.height - pad * .7 - bot / 2), c["line"], font=fl, fill=GOLD[::-1], anchor="mm")
    a = np.array(im)[..., ::-1].copy()
    a[pad + top:pad + top + n, pad:pad + n] = code
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), round(16 * u), fill=255)
    edge = Image.new("L", im.size, 0)
    ImageDraw.Draw(edge).rounded_rectangle((2, 2, im.width - 3, im.height - 3), round(15 * u), outline=255, width=max(1, round(2.5 * u)))
    e = np.array(edge)[..., None] / 255.
    return (a * (1 - e) + np.float32(GOLD) * e).astype(np.float32), np.array(m, np.float32)[..., None] / 255, q.shape[0]


def load(W, H, T, demo=False, path="qr.json"):
    out = []
    for i, c in enumerate(json.load(open(path, encoding="utf-8"))["cards"]):
        if demo:      # the 30-second preview shows each card once
            c = c | {"at": [2 + 13 * i], "hold": 8}
        a, m, n = draw(c, W, H)
        h, w = a.shape[:2]
        g = round(H * .015)
        assert h + 2 * g <= H and w + 2 * g <= W, f"the card is too big: {c['title']}"
        x = {"left": g, "center": (W - w) // 2, "right": W - w - g}[c.get("place", "right")]
        for s in map(secs, c["at"]):
            e = s + c.get("hold", 40) + 2 * FADE
            assert 0 <= s and e <= T, f"{c['title']} at {s:.0f} s runs past the end, so the loop would jump"
            out.append(dict(s=s, e=e, a=a, m=m, x=x, y=H - h - g, n=n, c=c))
    out.sort(key=lambda o: o["s"])
    for p, q in zip(out, out[1:]):
        assert p["e"] < q["s"], f"two cards at once near {q['s']:.0f} s"
    return out


def put(im, cards, t):
    for o in cards:
        if o["s"] < t < o["e"]:
            z = min(1., (t - o["s"]) / FADE, (o["e"] - t) / FADE)
            z = z * z * (3 - 2 * z)
            h, w = o["a"].shape[:2]
            r = np.s_[o["y"]:o["y"] + h, o["x"]:o["x"] + w]
            m = o["m"] * z
            im[r] = (im[r] * (1 - m) + o["a"] * m + .5).astype(np.uint8)
    return im


def wrap(frame, W, H, T, demo=False):
    cards = load(W, H, T, demo)
    return lambda t: put(frame(t), cards, t % T)


def readable(card, H, inches, feet):
    """Would a phone's camera preview read it? 1920 pixels across a 66 degree view, plus blur, noise and a side angle."""
    tall = inches * .49      # height of a 16:9 screen
    px = card.shape[0] / H * tall * 1920 / (2 * feet * 12 * np.tan(np.radians(33)))
    s = px / card.shape[0]
    im = cv2.resize(card.astype(np.uint8), None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    h, w = im.shape[:2]
    bg = np.full((h + 120, w + 120, 3), 40, np.uint8)
    q = np.float32([[60, 60], [60 + w * .94, 60 + h * .05], [60 + w * .94, 60 + h * .95], [60, 60 + h]])
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), q)
    bg = cv2.warpPerspective(im, M, bg.shape[1::-1], bg, borderMode=cv2.BORDER_TRANSPARENT)
    bg = cv2.GaussianBlur(bg, (0, 0), .6).astype(np.float32) + np.random.default_rng(1).normal(0, 5, bg.shape)
    bg = np.clip(bg, 0, 255).astype(np.uint8)
    for z in (3, 2, 4, 1):      # this reader sometimes misses an easy code at one zoom, which a phone would not
        try:
            s = cv2.QRCodeDetector().detectAndDecode(cv2.resize(bg, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC))[0]
        except cv2.error:
            s = ""
        if s:
            return s
    return ""


def check(timeline=None, W=3840, H=2160):
    conf = json.load(open("qr.json", encoding="utf-8"))
    cards, bad = load(W, H, conf.get("length", 1800)), 0
    for c in conf["cards"]:
        o = next(o for o in cards if o["c"]["url"] == c["url"])
        u = W / 2576
        for k, (x0, y0, x1, y1) in KEEP.items():
            if o["x"] < x1 * u and o["x"] + o["a"].shape[1] > x0 * u and o["y"] < y1 * u and o["y"] + o["a"].shape[0] > y0 * u:
                print(f"  COVERS the {k}: make the card smaller or move it")
                bad = 1
        side = c.get("size", SIZE)
        print(f"{c['title']}: code about {side * 55 * .49:.0f} inches tall on a 55-inch TV")
        for tv in (43, 55, 65):
            far = [f for f in range(4, 21) if readable(o["a"], H, tv, f) == c["url"]]
            reach = next((f - 1 for f in range(4, 22) if f not in far), 21)
            print(f"  {tv}-inch TV: read up to about {reach} feet in the simulation")
            bad |= tv == 55 and reach < 9
    if timeline:
        for l in open(timeline, encoding="utf-8"):
            if l.startswith("|") and l.count("|") >= 3:
                for t in re.findall(r"\b\d{1,2}:\d\d\b", l.split("|")[1]):
                    for o in cards:
                        if o["s"] - 15 < secs(t) < o["e"]:
                            print(f"  CLASH {t} {l.split('|')[2].strip()} (card from {o['s'] / 60:.2f} min, {o['c'].get('place', 'right')})")
                            bad = 1
    print("QR_CHECK_" + ("PROBLEM" if bad else "OK"))
    return bad


if __name__ == "__main__":
    if sys.argv[1:2] != ["check"]:
        sys.exit(__doc__)
    sys.exit(check(*sys.argv[2:3]))
