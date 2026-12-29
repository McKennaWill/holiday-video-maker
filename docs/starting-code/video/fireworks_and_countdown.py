"""Fireworks, countdown scoreboard and confetti. Reusable: New Year's Eve, July 4, wins.
Kept as a module (import celebrate), so its names cannot clash with render2.py or eggs.py.
Everything is a pure function of time t, like the rest of the program: any piece renders alone, in any order.
Positions are display units (2576 x 1449); multiply by U for output pixels. Colours are blue, green, red."""
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
U = 3840 / 2576
GOLD, ORANGE, CREAM = (70, 170, 255), (20, 105, 255), (190, 225, 255)
BLUE, GREEN, RED, VIOLET = (255, 150, 70), (90, 230, 90), (60, 60, 255), (255, 90, 190)
sm = lambda x: (lambda c: c * c * (3 - 2 * c))(np.clip(x, 0, 1))
LIFE, RISE = 4.2, 1.5            # seconds a burst glows, and its rocket climbs before it

# ---------------------------------------------------------------- fireworks
SPOTS = [(1250, 430), (1360, 350), (1475, 425), (1590, 330), (1720, 400), (1850, 320), (1985, 390), (2090, 300), (2205, 370), (2430, 300)]      # open sky below the roof beam
def burst(t, x, y, r, col, kind='peony', seed=0): return dict(t=float(t), x=x, y=y, r=r, col=col, kind=kind, seed=int(seed))

def show(a, b, every, seed, size=(62, 100), cols=(GOLD, ORANGE, CREAM), kinds=('peony', 'willow', 'ring')):
    """Bursts from a to b, about `every` seconds apart, never two running in the same place."""
    q = np.random.default_rng(seed); o = []; t = a; last = []
    while t < b:
        free = [i for i in range(len(SPOTS)) if i not in last]; i = int(q.choice(free)); last = (last + [i])[-3:]; x, y = SPOTS[i]
        o.append(burst(t, x + q.uniform(-35, 35), y + q.uniform(-25, 25), q.uniform(*size), cols[q.integers(len(cols))], kinds[q.integers(len(kinds))], q.integers(1 << 30)))
        t += every * q.uniform(.55, 1.45)
    return o

def _sparks(b):
    q = np.random.default_rng(b['seed']); n = {'peony': 190, 'willow': 150, 'ring': 80}[b['kind']]
    if b['kind'] == 'ring':
        a = np.linspace(0, 2 * np.pi, n, False) + q.normal(0, .02, n); k = q.uniform(.35, .9); r = q.uniform(-.6, .6); v = np.c_[np.cos(a), np.sin(a) * k]
        v = v @ np.array([[np.cos(r), np.sin(r)], [-np.sin(r), np.cos(r)]])
    else:      # even directions on a ball, seen flat: bright rim, full middle
        z = q.uniform(-1, 1, n); a = q.uniform(0, 2 * np.pi, n); s = np.sqrt(1 - z * z); v = np.c_[s * np.cos(a), z]
    return v * q.uniform(.88, 1.06, (n, 1)), q.uniform(.6, 1.15, n), q.uniform(0, 6.28, n)

def _draw(b, s, shape_only=False):
    """One burst, s seconds after it opens (negative while the rocket climbs). Returns picture and its corner."""
    R = b['r'] * U; pad = int(R * 1.75 + 30); X, Y = b['x'] * U, b['y'] * U; x0, y0 = int(X) - pad, int(Y) - pad
    if s < 0:
        h = int(230 * U); im = np.zeros((h + 40, 80), np.uint8); p = 1 + s / RISE; up = 1 - (1 - p) ** 1.8; q = np.random.default_rng(b['seed'])
        for k in range(14):
            pk = max(0, p - k * .012); uk = 1 - (1 - pk) ** 1.8
            cv2.circle(im, (int((40 + 5 * np.sin(pk * 9 + b['seed'] % 6)) * 16), int((h - uk * h + 12) * 16)), int(1.5 * 16), int(150 * (1 - k / 14) * (.75 + .25 * q.random())), -1, cv2.LINE_AA, 4)
        L = im.astype(np.float32) * float(sm(p / .2)) * .75
        return L[..., None] * np.float32([.45, .75, 1.]), int(X) - 40, int(Y) - 12
    v, life, ph = _sparks(b); willow = b['kind'] == 'willow'; drag, grav = (1.15, 15) if willow else (1.9, 8); lf = LIFE * (1. if willow else .86) * life
    pos = lambda q: v * (R * (1 - np.exp(-drag * q)) / (1 - np.exp(-drag * LIFE)))[..., None] + np.c_[np.zeros(len(v)), grav * U * q ** 1.7]
    im = np.zeros((2 * pad, 2 * pad), np.uint8); trail = .55 if willow else .26; n = 7
    for k in range(n, 0, -1):      # oldest part of each tail first, so the bright tip stays on top
        q0, q1 = np.maximum(0, s - trail * k / n), np.maximum(0, s - trail * (k - 1) / n); P, Q = pos(np.full(len(v), q0)), pos(np.full(len(v), q1))
        g = np.clip(1 - s / lf, 0, 1) ** .85 * (1 - (k - 1) / n) ** 1.1 * 255
        if s > 1.4: g = g * (.62 + .38 * np.sin(ph + s * 13 * (1 + .3 * np.sin(ph))))      # late crackle, each spark on its own
        for (ax, ay), (bx, by), c in zip(P + [X - x0, Y - y0], Q + [X - x0, Y - y0], g):
            if c > 5: cv2.line(im, (int(ax * 16), int(ay * 16)), (int(bx * 16), int(by * 16)), int(c), 3 if k < 3 else 2, cv2.LINE_AA, 4)
    young = .34 + .66 * float(sm(s / .75)); L = cv2.GaussianBlur(im, (0, 0), 1.5 - .7 * float(sm(s / .6))).astype(np.float32) * 1.12; f = cv2.resize(L, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA); glow = cv2.resize(cv2.GaussianBlur(f, (0, 0), 5), (2 * pad, 2 * pad))
    core = np.clip((L - 150) / 105, 0, 1)[..., None] * young; c = np.float32(b['col']) / 255; age = float(sm(s / 2.6))
    c = c * (1 - .35 * age) + np.float32([.12, .42, .9]) * .35 * age      # cools toward ember
    o = L[..., None] * (c * (1 - .55 * core) + .55 * core) + glow[..., None] * c * 1.5 * young      # colour first, white-hot only at the tips
    if s < .35:
        yy, xx = np.mgrid[:2 * pad, :2 * pad].astype(np.float32); o += (np.exp(-((xx - pad) ** 2 + (yy - pad) ** 2) / (2 * (R * .33) ** 2)) * 120 * (1 - s / .35) ** 2)[..., None] * (c * .5 + .5)
    e = np.minimum(np.arange(2 * pad), np.arange(2 * pad)[::-1]) / 24.; e = np.clip(e, 0, 1); return o * (e[:, None] * e[None])[..., None], x0, y0

def fireworks(im, t, bursts, mask=None, gain=1.1):
    """Call before the outdoor screen and snow. mask = M, the outdoors, so timbers and trees stay in front."""
    H, W = im.shape[:2]
    for b in bursts:
        s = t - b['t']
        if not -RISE < s < LIFE: continue
        o, x0, y0 = _draw(b, s); h, w = o.shape[:2]; a0, b0, a1, b1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
        if a0 >= a1 or b0 >= b1: continue
        o = o[b0 - y0:b1 - y0, a0 - x0:a1 - x0] * gain; r = np.s_[b0:b1, a0:a1]
        if mask is not None: o = o * mask[r][..., None]
        im[r] += o * (1 - np.clip(im[r], 0, 255) / 300)

_glow = {}
def flash(t, bursts):      # colour and strength of the light the show throws into the room now
    c = np.zeros(3, np.float32)
    for b in bursts:
        s = t - b['t']
        if 0 <= s < 2.6: c += np.float32(b['col']) / 255 * (min(1, s / .07) * np.exp(-s * 1.9)) * (b['r'] / 90) ** 2
    return c / (1 + .35 * float(c.max()))
def room_light(im, t, bursts, mask, amount=.06):
    """Soft light on the floor and glass edges. Call after indoor items are drawn. Fades out well before the frame's edge."""
    c = flash(t, bursts)
    if c.max() < .01: return
    H, W = im.shape[:2]
    if (H, W) not in _glow:
        y, x = np.mgrid[0:H:8, 0:W:8].astype(np.float32) / U; g = np.exp(-(((x - 1650) / 520) ** 2 + ((y - 1130) / 170) ** 2) / 2) + .5 * np.exp(-(((x - 1650) / 620) ** 2 + ((y - 520) / 420) ** 2) / 2)
        _glow[(H, W)] = (cv2.resize(g, (W, H)) * (1 - mask))[..., None]
    im *= 1 + _glow[(H, W)] * c * amount * 4

# ---------------------------------------------------------------- scoreboard countdown
START, MIDNIGHT, END = 0., 600., 900.      # started at 11:50:00 PM, so midnight is at 10:00 in the file
BW, BH = 664, 212
def _face(lines, bg, size=2):
    im = Image.new('RGB', (BW * 2, BH * 2), bg); d = ImageDraw.Draw(im); d.rectangle((14, 14, BW * 2 - 15, BH * 2 - 15), outline=(255, 240, 215), width=6)
    for s, z, y, c in lines:
        f = lambda z: ImageFont.truetype('fonts/Graduate-Regular.ttf', z)
        while d.textlength(s, font=f(z)) > BW * 2 - 110: z -= 3
        d.text((BW, y), s, font=f(z), fill=c, anchor='mm')
    return cv2.resize(np.array(im)[..., ::-1], (BW, BH), interpolation=cv2.INTER_AREA).astype(np.float32)
_memo = {}
PHOTOS = []      # photos for the big screen, BW x BH each
def face(*k):
    if k not in _memo:
        if len(_memo) > 80: _memo.clear()
        _memo[k] = _face(*k)
    return _memo[k]
INK, LAMP, BURNT, NIGHT = (255, 244, 224), (255, 190, 60), (120, 48, 0), (12, 10, 14)
CHAT = [("GOODBYE", "OLD YEAR"), ("HELLO", "NEW YEAR")]
def countdown_board(t):
    """What the scoreboard shows at t. Draw it through the same LED pattern and perspective as the other messages."""
    left = int(np.ceil(MIDNIGHT - t - 1e-6))
    if left >= 60:     # a running clock all the way through, so anyone can check it against a phone
        k = int(t // 10)
        if k % 3 == 2 and 30 < t and left > 75 and PHOTOS and k // 3 % 2: return PHOTOS[k // 6 % len(PHOTOS)]
        if k % 3 == 2 and 30 < t and left > 75: a, b = CHAT[(k // 3) % len(CHAT)]; return face(((a, 124, 140, INK), (b, 124, 295, INK)), BURNT)
        return face((("MIDNIGHT IN", 84, 95, INK), (f'{left // 60}:{left % 60:02d}', 230, 270, LAMP)), NIGHT)
    if left > 10: return face(((f'0:{left:02d}', 330, 212, LAMP),), NIGHT)
    if left > 0: return face(((str(left), 380, 212, (255, 70, 40) if left <= 3 else LAMP),), NIGHT)
    s = t - MIDNIGHT
    if s < 12: return face((('2027', 350, 212, INK if int(s / .75) % 2 == 0 else LAMP),), BURNT)
    k = int((s - 12) // 10)
    if PHOTOS and k % 3 == 2: return PHOTOS[k // 3 % len(PHOTOS)]
    return face((("HAPPY NEW YEAR", 122, 140, INK), ("Y'ALL!", 150, 290, LAMP)), BURNT) if k % 3 == 0 else face((('2027', 350, 212, LAMP),), BURNT)

CARD = 12.      # seconds the start card shows
def start_card(im, t, x=1288, y=430):
    """How to line the video up with the real clock. Wherever it is paused, the card names the matching time, so an ad or a slow
    start can't make midnight late: pause on the card, then press play when the phone reaches the time shown."""
    if not 0 <= t < CARD: return
    a = float(sm((CARD - t) / 1.2)); s = int(t); k = ('card', s)
    if k not in _memo:
        w, h = 1500, 520; p = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(p); d.rounded_rectangle((4, 4, w - 5, h - 5), 40, fill=(14, 10, 8, 225), outline=(255, 190, 60, 255), width=5)
        for q, z, v, c in (("PAUSE NOW", 92, 95, INK), ("PRESS PLAY WHEN YOUR PHONE SAYS", 60, 205, INK), (f'11:50:{s:02d} PM', 190, 365, LAMP)): d.text((w // 2, v), q, font=ImageFont.truetype('fonts/Graduate-Regular.ttf', z), fill=c, anchor='mm')
        _memo[k] = np.array(p).astype(np.float32)
    o = _memo[k]; h, w = o.shape[:2]; x0, y0 = int(x * U - w / 2), int(y * U - h / 2); m = o[..., 3:] / 255 * a; r = np.s_[y0:y0 + h, x0:x0 + w]; im[r] = im[r] * (1 - m) + o[..., 2::-1] * m

# ---------------------------------------------------------------- confetti: falls once, settles, stays
class Confetti:
    def __init__(s, t0, n=420, seed=5, area=(180, 2420), floor=(1180, 1440), cols=(GOLD, ORANGE, CREAM, (40, 40, 44)), land=None):
        q = np.random.default_rng(seed); s.t0 = t0; s.n = n; s.near = q.uniform(0, 1, n) ** 1.3; s.x = q.uniform(*area, n); s.end = floor[0] + (floor[1] - floor[0]) * s.near
        if land is not None:      # settle only on level surfaces: [(polygon, share of the pieces)], never on `land_not` boxes
            polys, avoid = land; w = np.array([p[1] for p in polys], float); w /= w.sum(); X, Y = [], []
            while len(X) < n:
                P = np.float32(polys[q.choice(len(polys), p=w)][0]); x, y = q.uniform(P[:, 0].min(), P[:, 0].max()), q.uniform(P[:, 1].min(), P[:, 1].max())
                if cv2.pointPolygonTest(P.reshape(-1, 1, 2), (float(x), float(y)), False) > 0 and not any(a < x < c and b < y < d for a, b, c, d in avoid): X.append(x); Y.append(y)
            s.x, s.end = np.array(X), np.array(Y); s.near = np.clip((s.end - 1050) / 390, 0, 1)
        s.delay = q.uniform(0, 6, n); s.v = q.uniform(120, 185, n) * (.8 + .5 * s.near); s.sw = q.uniform(14, 46, n); s.f = q.uniform(.25, .6, n); s.p = q.uniform(0, 6.28, n)
        s.spin = q.uniform(1.6, 4.5, n) * q.choice([-1, 1], n); s.rot = q.uniform(0, 6.28, n); s.w = q.uniform(3.2, 6., n) * (.7 + .8 * s.near); s.asp = q.uniform(.45, .8, n); s.c = [cols[i] for i in q.integers(0, len(cols), n)]
    def __call__(s, im, t, light=.62, hold=None):
        q = t - s.t0 - s.delay
        if t < s.t0: return
        keep = 1. if hold is None else float(sm((s.t0 + hold - t) / 8))      # optional slow fade
        if keep <= 0: return
        for i in np.argsort(s.near):
            if q[i] <= 0: continue
            y = -20 + s.v[i] * q[i]; down = y >= s.end[i]; tt = min(q[i], (s.end[i] + 20) / s.v[i]); y = min(y, s.end[i])
            x = s.x[i] + s.sw[i] * (np.sin(6.28 * s.f[i] * tt + s.p[i]) - np.sin(6.28 * s.f[i] * (s.end[i] + 20) / s.v[i] + s.p[i])); a = s.rot[i] + s.spin[i] * .5 * tt; flat = .38 if down else abs(np.cos(s.spin[i] * tt + s.p[i])) * .9 + .1
            w, h = s.w[i] * U, s.w[i] * s.asp[i] * U; ca, sa = np.cos(a), np.sin(a)
            P = np.array([[x * U + (ca * dx * w - sa * dy * h), y * U + (sa * dx * w + ca * dy * h) * flat] for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
            x0, y0 = np.floor(P.min(0)).astype(int) - 2; x1, y1 = np.ceil(P.max(0)).astype(int) + 3; x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, im.shape[1]), min(y1, im.shape[0])
            if x0 >= x1 or y0 >= y1: continue
            m = np.zeros((y1 - y0, x1 - x0), np.uint8); cv2.fillConvexPoly(m, np.round((P - [x0, y0]) * 16).astype(np.int32), 255, cv2.LINE_AA, 4)
            sh = light * (.55 if down else .6 + .55 * abs(np.sin(s.spin[i] * tt + s.p[i]))); r = np.s_[y0:y1, x0:x1]; m = (m.astype(np.float32) / 255 * keep)[..., None]; im[r] = im[r] * (1 - m) + np.float32(s.c[i]) * sh * m

# ---------------------------------------------------------------- the two New Year's shows
def loop_show():      # 30-minute evening loop: three short, far-off flurries, clear of both ends
    return sum((show(a, a + d, 3.2, sd, (46, 78)) for a, d, sd in ((330, 26, 1), (905, 30, 2), (1490, 26, 3))), [])
def midnight_show():      # nothing before midnight steals the moment; then big, easing off; quiet before the file ends
    A = (GOLD, ORANGE, CREAM, BLUE, GREEN, RED, VIOLET); f = [burst(MIDNIGHT + .15 + i * .16, x, y, 135, c, 'peony', 90 + i) for i, ((x, y), c) in enumerate(zip(SPOTS[::2], (GOLD, ORANGE, CREAM, ORANGE, GOLD)))]
    f += [burst(MIDNIGHT + 1.15 + i * .2, x, y, 120, c, 'willow' if i % 2 else 'peony', 190 + i) for i, ((x, y), c) in enumerate(zip(SPOTS[1::2], (RED, GOLD, BLUE, CREAM, GREEN)))]
    return f + show(MIDNIGHT + 2.6, MIDNIGHT + 50, .5, 11, (85, 140), A) + show(MIDNIGHT + 52, MIDNIGHT + 120, 1.5, 12, (65, 110), A) + show(MIDNIGHT + 124, MIDNIGHT + 215, 4.5, 13, (55, 90))
