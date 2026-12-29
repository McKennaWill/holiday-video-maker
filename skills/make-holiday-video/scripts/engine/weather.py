"""Sky and falling things: snow, rain, stars, fireworks, leaves, petals, confetti."""
import cv2, numpy as np
from .effects import Glow, colour
from .picture import clip, flicker, paste, rng, screen, seed, sm


class Layer:
    """Draws small bright things inside a region at a comfortable size, then lays them in behind whatever is in front."""
    def __init__(s, room, i, h=900, fine=False):
        s.b, s.m = room.roi(i); x0, y0, x1, y1 = s.b; s.z = max(1., (y1 - y0) / h, room.H / 1300) if not fine else max(.5, (y1 - y0) / h); s.w, s.h = int((x1 - x0) / s.z), int((y1 - y0) / s.z); s.m3 = cv2.merge([s.m] * 3); s.U = room.H / 1080 / s.z
    def put(s, im, L):
        x0, y0, x1, y1 = s.b; L = cv2.resize(L, (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR) if L.shape[:2] != (y1 - y0, x1 - x0) else L; screen(im, cv2.multiply(L if L.ndim == 3 else cv2.merge([L] * 3), s.m3, scale=1 / 255.), x0, y0)


class Snow(Layer):
    def __init__(s, room, g, T, rain=False):
        super().__init__(room, g['id']); s.T, s.rain = T, rain; r = rng('snow', g['id'], rain); n = int((230 if not rain else 260) * g.get('amount', 1.) * min(2.2, max(.35, s.w / s.h))); d = np.sort(r.uniform(0, 1, n) ** 1.6); s.d = d; s.x = r.uniform(-.1, 1.1, n)
        sec = (15 - 9 * d) if not rain else (1.5 - .75 * d); s.n = np.maximum(1, np.round(T / (sec * r.uniform(.85, 1.2, n)))); s.p = r.uniform(0, 1, n); s.r = (.7 + 2.3 * d) * s.U * r.uniform(.8, 1.25, n); s.a = (70 + 150 * d) * r.uniform(.7, 1, n) * g.get('strength', 1.) * (1 if not rain else .55); s.s1 = np.maximum(1, np.round(T / r.uniform(5, 11, n))); s.q1 = r.uniform(0, 6.28, n); s.am = r.uniform(.006, .022, n) * (1 + d)
        s.near = d > .8
    def draw(s, im, t):
        t = t / s.T; y = ((s.p + s.n * t) % 1.) * 1.08 - .04; L = np.zeros((s.h, s.w), np.uint8); wind = .02 * np.sin(6.283 * max(1, round(s.T / 37)) * t); x = s.x + wind * (1 + s.d) + (s.am * np.sin(6.283 * s.s1 * t + s.q1) if not s.rain else .02 * y); X, Y = (x * s.w * 16).astype(int), (y * s.h * 16).astype(int)
        if s.rain:
            l = ((.018 + .045 * s.d) * s.h * 16).astype(int)
            for i in range(len(X)): cv2.line(L, (X[i], Y[i]), (X[i] + l[i] // 26, Y[i] + l[i]), int(min(255, s.a[i])), max(1, round(s.r[i] * .45)), cv2.LINE_AA, 4)
            L = cv2.GaussianBlur(L, (0, 0), .7)
        else:
            R = (s.r * 16).astype(int)
            for i in range(len(X)): cv2.circle(L, (X[i], Y[i]), R[i], int(min(255, s.a[i])), -1, cv2.LINE_AA, 4)
            L = cv2.GaussianBlur(L, (0, 0), .6 + .5 * s.U)
        s.put(im, L)


class Stars(Layer):
    def __init__(s, room, g, T):
        super().__init__(room, g['id']); s.T = T; r = rng('stars', g['id']); x0, y0, x1, y1 = s.b; b = room.base[y0:y1, x0:x1].max(2); s.s = []; n = int(90 * g.get('amount', 1.) * min(2, s.w / s.h))
        for _ in range(n * 5):
            x, y = r.uniform(0, 1), r.uniform(0, 1) ** 1.5; i, j = min(int(y * (y1 - y0)), y1 - y0 - 1), min(int(x * (x1 - x0)), x1 - x0 - 1)
            if s.m[i, j] < 250 or b[i, j] > 150 or len(s.s) >= n: continue
            big = r.random() ** 4; s.s.append((x0 + x * (x1 - x0), y0 + y * (y1 - y0), (.55 + 1.1 * big) * room.H / 1080, (95 + 150 * big) * (1 - .6 * y) * (1 - b[i, j] / 220), max(1, round(T / r.uniform(2.5, 9))) * 6.283 / T, r.uniform(0, 6.28), (255, 235, 220) if r.random() < .7 else (205, 232, 255)))
        s.k = g.get('strength', 1.)
    def draw(s, im, t):
        for x, y, r, a, w, p, c in s.s:
            R = int(r * 2 + 3); L = np.zeros((2 * R + 1, 2 * R + 1), np.uint8); cv2.circle(L, (int((R + x % 1) * 16), int((R + y % 1) * 16)), int(r * 16), int(np.clip(a * s.k * (.68 + .32 * np.sin(w * t + p)), 0, 255)), -1, cv2.LINE_AA, 4); L = cv2.GaussianBlur(L, (0, 0), max(.4, r * .5)); screen(im, (L[..., None] * (np.float32(c) / 255)), int(x) - R, int(y) - R)


class ShootingStars(Layer):
    def __init__(s, room, g, e):
        super().__init__(room, g['id']); r = rng('shoot', e['start'], g['id']); n = max(1, int(e['long'] // 5)); s.l = []; s.e = e
        for k in range(n): d = r.choice([-1, 1]); s.l.append((e['start'] + (k + .35) * e['long'] / n - .5, r.uniform(.25, .75) - d * .25, r.uniform(.06, .3), d * r.uniform(.4, .55), r.uniform(.12, .26), 1.5))
        s.sounds = []
    def draw(s, im, t):
        for t0, x, y, dx, dy, L in s.l:
            q = (t - t0) / L
            if not 0 < q < 1.25: continue
            o = np.zeros((s.h, s.w), np.uint8); asp = s.w / s.h; hd = min(1, q)
            for k in range(26):
                a, b = max(0, hd - k * .013), max(0, hd - (k + 1) * .013); P = lambda v: (int((x + dx * v) * s.w * 16), int((y + dy * v * min(1.6, asp)) * s.h * 16)); cv2.line(o, P(a), P(b), int(255 * (1 - k / 26) ** 1.5 * float(sm((1.25 - q) / .3))), max(1, round(2.6 * s.U * (1 - k / 30))), cv2.LINE_AA, 4)
            s.put(im, cv2.add(o, cv2.GaussianBlur(o, (0, 0), 3 * s.U)))


LIFE, RISE = 4.2, 1.5      # seconds a burst glows, and its rocket climbs before it
PALETTE = ['gold', 'orange', 'white', 'blue', 'green', 'red', 'purple']


class Fireworks(Layer):
    def __init__(s, room, g, e, T):
        super().__init__(room, g['id'], 760, True); s.e = e; r = rng('fireworks', e['start'], g['id'], room.scene['seed']); cols = [np.float32(colour(c)) for c in e.get('colors', PALETTE)]; m = cv2.resize(s.m, (160, 90), interpolation=cv2.INTER_AREA); ys, xs = np.nonzero(m[:56] > 200); s.bursts = []; last = []; where = rng('spots', e['start'], g['id'])      # two dice, so the times are the same at every size
        if not len(xs): ys, xs = np.array([30]), np.array([80])
        ys, xs = (ys + .5) * s.h / 90, (xs + .5) * s.w / 160
        big = e.get('big', False); every = (.75 if big else 1.9); t = e['start'] + RISE; end = e['end'] - LIFE
        while t < end or not s.bursts:
            c = where.integers(len(xs), size=24); far = [min((np.hypot(xs[i] - a, (ys[i] - b) * 1.4) for a, b in last), default=9e9) for i in c]; i = c[int(np.argmax(far))]; last = (last + [(xs[i], ys[i])])[-3:]
            s.bursts.append(dict(t=min(t, e['end'] - LIFE), x=float(xs[i]), y=float(ys[i]), r=s.h * r.uniform(.15, .25) * (1.25 if big else 1), col=cols[r.integers(len(cols))], kind=['peony', 'willow', 'ring'][r.choice(3, p=[.55, .3, .15])], seed=int(r.integers(1 << 30)))); t += every * r.uniform(.55, 1.45)
        x0, y0, x1, y1 = s.b; s.glow = [Glow(room, (x0 + x1) / 2, y1 + (room.H - y1) * .45, (x1 - x0) * .75, (room.H - y1) * .7 + 4, np.eye(3)[i] * 1.6, 255 - room.full(g['id'])) for i in range(3)]
        B = room.base[y0:y1, x0:x1]; sky = B[s.m > 200]; s.day = float(sky.mean()) / 255 if len(sky) else 0.; s.dim = 1 - float(np.clip(.26 / max(.01, s.day), .42, 1)); near = cv2.dilate(s.m, np.ones((2 * int(room.H / 300) + 1,) * 2, np.uint8)) * np.clip((B.mean(2) / 255 / max(.01, s.day) - .55) / .25, 0, 1); s.dark = cv2.merge([np.maximum(s.m, near).astype(np.uint8)] * 3)      # the bright rim of sky along a frame or a roof darkens too
        s.sounds = [] if e.get('quiet') else [(b['t'], b['r'] / s.h) for b in s.bursts]; s._v = {}
    def sparks(s, b):
        if b['seed'] in s._v: return s._v[b['seed']]
        q = rng(b['seed']); n = {'peony': 170, 'willow': 130, 'ring': 80}[b['kind']]
        if b['kind'] == 'ring': a = np.linspace(0, 6.283, n, False) + q.normal(0, .02, n); k, r = q.uniform(.35, .9), q.uniform(-.6, .6); v = np.c_[np.cos(a), np.sin(a) * k] @ np.array([[np.cos(r), np.sin(r)], [-np.sin(r), np.cos(r)]])
        else: z = q.uniform(-1, 1, n); a = q.uniform(0, 6.283, n); c = np.sqrt(1 - z * z); v = np.c_[c * np.cos(a), z]
        if len(s._v) > 24: s._v.clear()
        s._v[b['seed']] = o = (v * q.uniform(.88, 1.06, (n, 1)), q.uniform(.6, 1.15, n), q.uniform(0, 6.28, n)); return o
    def draw(s, im, t):
        x0, y0, x1, y1 = s.b; night = s.dim * float(sm((t - s.e['start']) / 3) * sm((s.e['end'] - t) / 3)) if s.e['start'] < t < s.e['end'] else 0.      # against a bright sky no spark shows, so night falls while they play
        if night > .004: q = im[y0:y1, x0:x1]; im[y0:y1, x0:x1] = cv2.multiply(q, cv2.subtract(255, cv2.convertScaleAbs(s.dark, alpha=night)), scale=1 / 255.)
        live = [b for b in s.bursts if -RISE < t - b['t'] < LIFE]
        if not live: return
        O = np.zeros((s.h, s.w, 3), np.float32); light = np.zeros(3)
        for b in live: s.one(O, b, t - b['t'])
        O = np.clip(O * (1 + .5 * s.day), 0, 255).astype(np.uint8)
        if s.day > .12: a = cv2.resize(O.max(2), (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR); a = cv2.multiply(a, s.m, scale=min(.9, 2.2 * s.day) / 255.); q = im[y0:y1, x0:x1]; im[y0:y1, x0:x1] = cv2.multiply(q, 255 - cv2.merge([a] * 3), scale=1 / 255.)      # a spark keeps its own colour instead of mixing with the blue
        s.put(im, O)
        for b in live:
            q = t - b['t']
            if q >= 0: light += b['col'] / 255 * min(1, q / .07) * np.exp(-q * 1.9) * (b['r'] / s.h / .2) ** 2
        for i in range(3): s.glow[i].draw(im, .30 * light[i] / (1 + .5 * light.max()))
    def one(s, O, b, q):
        R, X, Y, U = b['r'], b['x'], b['y'], s.U; c = b['col'] / 255
        if q < 0:
            p = 1 + q / RISE; L = np.zeros((s.h, s.w), np.uint8); H = s.h - Y
            for k in range(14): v = max(0, p - k * .012); u = 1 - (1 - v) ** 1.8; cv2.circle(L, (int((X + 4 * U * np.sin(v * 9 + b['seed'] % 6)) * 16), int((s.h - u * H) * 16)), int(1.5 * U * 16), int(140 * (1 - k / 14)), -1, cv2.LINE_AA, 4)
            O += (L * np.float32(.75 * sm(p / .2)))[..., None] * np.float32([.45, .75, 1.]); return
        v, life, ph = s.sparks(b); w = b['kind'] == 'willow'; drag, grav = (1.15, .16 * R) if w else (1.9, .085 * R); lf = LIFE * (1. if w else .86) * life; pos = lambda q: v * (R * (1 - np.exp(-drag * q)) / (1 - np.exp(-drag * LIFE))) + np.array([0, grav * q ** 1.7]); pad = int(R * (3.1 if w else 1.9) + 24); x0, y0 = int(X) - pad, int(Y) - pad; L = np.zeros((2 * pad, 2 * pad), np.uint8); tr, n = (.55 if w else .26), 6
        tw = (.62 + .38 * np.sin(ph + q * 13 * (1 + .3 * np.sin(ph)))) if q > 1.4 else 1.
        for k in range(n, 0, -1):      # oldest part of each tail first, so the bright tip stays on top
            P, Q = (np.round((pos(max(0, q - tr * j / n)) + [X - x0, Y - y0]) * 16).astype(int) for j in (k, k - 1)); g = np.clip(1 - q / lf, 0, 1) ** (.85 - .35 * min(1., s.day * 2)) * (1 - (k - 1) / n) ** 1.1 * 255 * tw; th = max(1, round((1.6 if k < 3 else 1.1) * U * (1 + .35 * s.day)))
            for i in np.flatnonzero(g > 5): cv2.line(L, tuple(map(int, P[i])), tuple(map(int, Q[i])), int(g[i]), th, cv2.LINE_AA, 4)
        young = .34 + .66 * float(sm(q / .75)); f = cv2.resize(L, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA).astype(np.float32); glow = cv2.resize(cv2.GaussianBlur(f, (0, 0), 3.5 * U), (2 * pad, 2 * pad)); L = L.astype(np.float32); core = np.clip((L - 150) / 105, 0, 1)[..., None] * young; age = float(sm(q / 2.6)); c = c * (1 - .35 * age) + np.float32([.12, .42, .9]) * .35 * age
        o = L[..., None] * (c * (1 - .55 * core) + .55 * core) + glow[..., None] * c * 1.7 * young
        if q < .35: yy, xx = np.mgrid[:2 * pad, :2 * pad].astype(np.float32); o += (np.exp(-((xx - pad) ** 2 + (yy - pad) ** 2) / (2 * (R * .33) ** 2)) * 110 * (1 - q / .35) ** 2)[..., None] * (c * .5 + .5)
        a, b0, c1, d = clip(x0, y0, x0 + 2 * pad, y0 + 2 * pad, s.w, s.h)
        if a < c1 and b0 < d: O[b0:d, a:c1] += o[b0 - y0:d - y0, a - x0:c1 - x0]


def _leaf(k):
    a = np.linspace(0, 2 * np.pi, 22, False)
    if k == 'confetti': return np.float32([[-1, -.6], [1, -.6], [1, .6], [-1, .6]])
    if k == 'petals': return np.c_[np.cos(a) * (.75 + .25 * np.cos(a)), np.sin(a) * .62]
    if k == 'hearts': return np.c_[16 * np.sin(a) ** 3, -(13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a))] / 16
    if k == 'leaves': t = np.linspace(0, 1, 13); w = np.sin(np.pi * t ** .8) * .5 * (1 + .16 * np.cos(t * 6 * np.pi)); return np.r_[np.c_[t * 2.2 - 1.1, w], np.c_[t * 2.2 - 1.1, -w][::-1]]
    return np.c_[np.cos(a), np.sin(a)] * .5
KINDS = {      # colours, size at 1080 lines, seconds to cross the picture, sway, how many
    'leaves': (['#c8562a', '#dd8a2c', '#a83a22', '#d9a441'], 21, 11, .05, 30), 'petals': (['#ffc4d4', '#ff9fbc', '#ffe3ea'], 12, 13, .045, 46), 'confetti': (['gold', 'red', 'blue', 'green', 'pink', 'white'], 10, 7.5, .03, 130),
    'hearts': (['#ff5a78', '#ff8aa4', '#e03a56'], 11, 12, .035, 30), 'snow': (['white'], 5, 14, .03, 90), 'embers': (['#ffb040', '#ff7a28'], 3.4, 12, .04, 34)}


class Falling:
    """Things that fall in front of the room. With an event they come and go once; as a region they never stop."""
    def __init__(s, room, kind, T, e=None, g=None, behind=None):
        g = g or {}; cols, z, sec, sway, n = KINDS[kind]; r = rng('fall', kind, e['start'] if e else g.get('id', '')); s.T, s.e, s.kind = T, e, kind; n = int(n * g.get('amount', 1.)); s.up = kind == 'embers'
        s.b = room.roi(g['id'])[0] if g.get('id') and any(k in g for k in ('box', 'polygon', 'polygons')) else (0, 0, room.W, room.H); s.mask = room.full(g['id']) if g.get('id') and s.b != (0, 0, room.W, room.H) else None
        if behind: s.mask = 255 - room.full(behind)
        cols = (e or g).get('colors', cols); s.c = [np.float32(colour(c)) for c in cols]; s.shape = _leaf(kind); U = room.H / 1080; s.near = np.sort(r.uniform(0, 1, n)); s.x = r.uniform(-.02, 1.02, n); sec = sec * r.uniform(.85, 1.25, n) * (1.15 - .4 * s.near)
        if e: L = e['long']; sec = np.minimum(sec, L * .62); s.t0 = e['start'] + r.uniform(0, 1, n) * (L - sec); s.sec = sec
        else: s.n = np.maximum(1, np.round(T / sec)); s.p = r.uniform(0, 1, n); s.sec = T / s.n
        s.size = z * U * (.6 + .85 * s.near) * r.uniform(.8, 1.2, n); s.sway = sway * r.uniform(.5, 1.4, n); s.f = np.round(r.uniform(1.6, 3.4, n)); s.ph = r.uniform(0, 6.28, n); s.spin = np.round(r.uniform(1, 3.4, n)) * r.choice([-1, 1], n); s.flip = np.round(r.uniform(2, 5, n)) * (2 if kind == 'confetti' else 1); s.ci = r.integers(0, len(s.c), n); s.day = float(np.clip(room.base[s.b[1]:s.b[3]:8, s.b[0]:s.b[2]:8].mean() / 255 * 1.6 - .25, 0, 1)); s.light = float(np.clip(.68 + .8 * room.ambient.mean() + .5 * s.day, .68, 1.06)); s.sounds = []; s.drift = r.uniform(.02, .16, n) if kind == 'leaves' else np.zeros(n)
    def draw(s, im, t):
        if s.e: q = (t - s.t0) / s.sec
        else: q = (t / s.T * s.n + s.p) % 1.
        x0, y0, x1, y1 = s.b; W, H = x1 - x0, y1 - y0
        for i in np.flatnonzero((q > 0) & (q < 1)):
            v = float(q[i]); z = s.size[i]; y = y0 - 2 * z + (H + 4 * z) * (v if not s.up else 1 - v); x = x0 + W * (s.x[i] + s.sway[i] * np.sin(6.283 * s.f[i] * v + s.ph[i]) + s.drift[i] * (v - .5)); a = s.spin[i] * 3.14 * v + s.ph[i] + .6 * np.sin(6.283 * s.f[i] * v + s.ph[i]); f = np.sin(6.283 * s.flip[i] * v + s.ph[i]); fl = np.sign(f) * max(.16, abs(f)) if s.kind in ('confetti', 'leaves', 'petals') else 1.
            P = s.shape * [z, z * fl]; ca, sa = np.cos(a), np.sin(a)
            if s.kind == 'hearts': ca, sa = np.cos(.5 * np.sin(a)), np.sin(.5 * np.sin(a))
            P = P @ np.array([[ca, sa], [-sa, ca]]); R = int(z * 1.4 + 3); xi, yi = int(np.floor(x)), int(np.floor(y)); m = np.zeros((2 * R + 1, 2 * R + 1), np.uint8); cv2.fillPoly(m, [np.round((P + [R + x - xi, R + y - yi]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); a0, b0, c0, d0 = clip(xi - R, yi - R, xi + R + 1, yi + R + 1, im.shape[1], im.shape[0])
            if a0 >= c0 or b0 >= d0: continue
            if s.kind in ('snow', 'embers'): m = cv2.GaussianBlur(m, (0, 0), max(.5, z * .22))
            m = m.astype(np.float32) / 255 * (min(1., v * 8, (1 - v) * 8) if s.up else .95)
            if s.mask is not None: k = s.mask[b0:d0, a0:c0]; m[b0 - yi + R:d0 - yi + R, a0 - xi + R:c0 - xi + R] *= k / 255.
            c = s.c[s.ci[i]] * (s.light * (.72 + .22 * s.day + (.28 - .22 * s.day) * f) if s.kind != 'embers' else 1.)
            if s.kind == 'embers': screen(im, m[..., None] * c, xi - R, yi - R)
            else: paste(im, c, m, xi - R, yi - R)
