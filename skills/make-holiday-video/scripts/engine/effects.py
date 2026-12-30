"""What makes the picture feel alive. Each effect has draw(im, t), changes im in place, and is a pure function of t that repeats after T seconds."""
import os
import cv2, numpy as np
from .picture import bounds, clip, flicker, paste, rng, screen, seed, sm, warp

FIRE_N, FIRE_W, FIRE_H = 1200, 192, 224      # frames of flame made once and shared by every room


def flame_film(folder):
    """Flames, 40 seconds, joined end to start: heat carried up by a fast draught, drawn together into tongues and torn by swirls. Made once, then kept."""
    p = os.path.join(folder, f'flames-v4-{FIRE_N}.npy')
    if os.path.exists(p): return np.load(p, mmap_mode='r')
    os.makedirs(folder, exist_ok=True); r = rng('flames'); H, W = FIRE_H, FIRE_W; yy, xx = np.mgrid[:H, :W].astype(np.float32); up = (H - 1 - yy) / H; h = np.zeros((H, W), np.float32); X = 45; o = np.zeros((FIRE_N + X, H, W), np.uint8); n = 7; fx = W / 2 + np.linspace(-.35, .35, n) * W; ph = r.uniform(0, 6.28, (n, 3)); fr = r.uniform(.08, .75, (n, 3)); reach = r.uniform(.75, 1.1, n) * (1 - .35 * np.abs(np.linspace(-1, 1, n)))
    def swirl(k):      # a tile of smooth swirls that joins at every edge
        f = np.fft.fft2(r.normal(size=(256, 256))); q = np.hypot(np.fft.fftfreq(256)[:, None], np.fft.fftfreq(256)[None]) * 256; z = np.real(np.fft.ifft2(f * np.exp(-((q - k) / (k * .45)) ** 2))); return (z / z.std()).astype(np.float32)
    A, B, C = swirl(5), swirl(11), swirl(23); at = lambda n, dx, dy: warp(n, (xx + dx) % 255, (yy + dy) % 255); rise = 3.1 + 3.4 * up ** .7; edge = np.clip(np.minimum(xx, W - 1 - xx) / 14, 0, 1); wild = .25 + 1.5 * up ** .8
    for i in range(-60, FIRE_N + X):
        t = i / 30.; g = cv2.GaussianBlur(h, (0, 0), 7); gx = np.gradient(g, axis=1); ux = (at(A, 3 * t, 95 * t) * 1.15 + at(B, 70, 135 * t) * 1.05 + at(C, 20, 170 * t) * .5) * wild + np.clip(gx * 60, -2., 2.); uy = rise * (.72 + .55 * np.clip(g, 0, 1)) + at(B, 150, 120 * t + 60) * .9 * wild; h = warp(h, xx - ux, yy + uy)
        s = np.clip(.66 + .22 * np.sin(6.28 * fr * t + ph).sum(1), .08, 1.1) * reach; src = np.zeros_like(h)
        for j in range(n): src = np.maximum(src, s[j] * np.exp(-((xx - fx[j] - 6 * np.sin(1.3 * t + ph[j, 0])) / (11 + 9 * s[j])) ** 2 - (np.maximum(0, H - 9 - yy) / 5) ** 2))
        h = np.maximum(h - .0105 - .003 * h - .03 * np.clip(at(C, 40, 160 * t), 0, 2) * (.1 + up) * .5, src * 1.3) * edge; h = np.clip(h, 0, 1.12).astype(np.float32)
        if i >= 0: o[i] = np.clip(cv2.GaussianBlur(h, (0, 0), .8) * 226 * np.clip(up * 16 + .12, 0, 1), 0, 255)
    for k in range(X): z = float(sm((k + 1) / (X + 1))); o[k] = np.clip(o[k] * z + o[FIRE_N + k] * (1. - z), 0, 255)
    q = p + f'.{os.getpid()}.npy'; np.save(q, o[:FIRE_N]); os.replace(q, p); return np.load(p, mmap_mode='r')


def _palette():
    x = np.linspace(0, 1, 256); stops = [0, .09, .21, .37, .55, .76, .96]; c = np.float32([[0, 0, 0], [0, 2, 16], [2, 24, 120], [8, 82, 226], [38, 154, 255], [120, 218, 255], [205, 246, 255]]); return np.stack([np.interp(x, stops, c[:, i]) for i in range(3)], 1).astype(np.uint8).reshape(256, 1, 3)
FLAME = _palette()


class Glow:
    """Light thrown on the room around something. Made from the picture itself, so dark things stay dark."""
    def __init__(s, room, x, y, rx, ry, col, mask=None):
        s.b = clip(x - 2.1 * rx, y - 2.1 * ry, x + 2.1 * rx, y + 2.1 * ry, room.W, room.H); a, b, c, d = s.b; yy, xx = np.ogrid[b:d, a:c]; q = np.exp(-((xx - x) / rx) ** 2 - ((yy - y) / ry) ** 2).astype(np.float32); e = np.exp(-2.1 ** 2); q = np.clip((q - e) / (1 - e), 0, 1)
        if mask is not None: q = q * (mask[b:d, a:c] / 255.)
        s.im = np.clip((room.base[b:d, a:c] * .8 + 10.) * q[..., None] * np.float32(col), 0, 255).astype(np.uint8)
    def draw(s, im, k):
        if abs(k) < .004: return
        a, b, c, d = s.b; q = im[b:d, a:c]; cv2.addWeighted(q, 1., s.im, float(k), 0., q)


def flame_mask(f):
    """How much of each pixel is flame, 0 to 1. Flames are the bright warm part and the white-hot middle they enclose; a hearth wall that only glows is not, nor is a stray speck."""
    Y = f @ np.float32([.05, .5, .45]); lo, hi = np.percentile(Y, [20, 98]); lo = max(lo, 12.); m = np.clip((Y - lo - .3 * (hi - lo)) / (.22 * (hi - lo) + 1), 0, 1) * np.clip((f[..., 2] - f[..., 0] - 30) / 50, 0, 1) * (f[..., 2] > 110)
    m = m.astype(np.float32); on = (m > .3).astype(np.uint8); z = max(3, f.shape[0] // 10) | 1; shut = cv2.morphologyEx(cv2.copyMakeBorder(on, z, z, z, z, cv2.BORDER_CONSTANT), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (z, z)))[z:-z, z:-z].copy(); cs, _ = cv2.findContours(shut, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); full = np.zeros_like(on); big = max((cv2.contourArea(c) for c in cs), default=0)
    cv2.drawContours(full, [c for c in cs if cv2.contourArea(c) >= max(4, .03 * big)], -1, 1, -1); return np.maximum(m * (cv2.dilate(full, np.ones((5, 5), np.uint8)) > 0), cv2.GaussianBlur((full * ((on > 0) | (Y > 190))).astype(np.float32), (0, 0), 1) * full)


def small_flames(f, every, tall, big):
    """The short flames beside the big ones: upright, as hot as the big flame, and standing above its foot. Embers lie lower, logs and lit stones are wide."""
    h = every.shape[0]; heat = np.minimum(f[..., 2], f[..., 1] * 1.22); hot = float(np.median(heat[tall > 0])); foot = big[1] + big[3]; o = np.zeros_like(every)
    rest = every & (1 - cv2.morphologyEx(every, cv2.MORPH_OPEN, np.ones((1, max(5, int(big[3] * .45))), np.uint8))); rest[tall > 0] = 0; n, lab, st, _ = cv2.connectedComponentsWithStats(rest, connectivity=4)
    for i in range(1, n):
        x, y, a, b, ar = st[i]; me = lab == i
        if b > max(4, .07 * big[3]) and b > .9 * a and ar > .3 * a * b and y + .6 * b < foot - .08 * big[3] and np.percentile(heat[me], 75) > hot - 14: o[me] = 1
    return o


class Fire:
    def __init__(s, room, g, T, film):
        s.T, s.film = T, film; (x0, y0, x1, y1), m = room.roi(g['id']); s.id = g['id']; s.k = g.get('strength', 1.); w, h = x1 - x0, y1 - y0; s.off = rng('fire', g['id']).uniform(0, FIRE_N); s.cycles = max(1, round(T / 46)); s.mean = np.asarray(film[::4, FIRE_H // 3:]).mean((1, 2)); s.mean = s.mean / s.mean.mean() - 1
        p = room.base[y0:y1, x0:x1]; f = p.astype(np.float32); ev = lambda k: np.clip(np.minimum(np.arange(k) + .5, k - np.arange(k) - .5) / (.07 * k), 0, 1).astype(np.float32); ev = ev(h)[:, None] * ev(w)[None]; hot = flame_mask(f) * (m / 255.); s.alive = g.get('style', 'alive' if (hot > .5).mean() > .03 else 'draw') == 'alive'
        cx, by = (x0 + x1) / 2, y1
        if s.alive:      # only flame moves: what is yellow or white hot, and what burns close around it. Embers, glowing logs and lit stones stay where they are
            core = ((f[..., 2] > 205) & (f[..., 1] > .66 * f[..., 2]) & ((f[..., 2] - f[..., 0] > 12) | (f.min(2) > 215)) & (m > 128)).astype(np.uint8); z = max(1, h // 160); core = cv2.morphologyEx(core, cv2.MORPH_OPEN, np.ones((z, z), np.uint8)); every = core; tall = cv2.morphologyEx(core, cv2.MORPH_OPEN, np.ones((max(3, int(h * .15)), 1), np.uint8)); core = tall if tall.any() else core      # a flame is tall; the lit hearth stone below it is a flat strip
            n, lab, st, _ = cv2.connectedComponentsWithStats(core); top = max((st[i][4] for i in range(1, n)), default=0)
            big = max(range(1, n), key=lambda i: st[i][4], default=0); foot = st[big][1] + .85 * st[big][3]; keep = [i for i in range(1, n) if st[i][4] > .03 * top and st[i][1] < foot and (st[i][3] > .75 * st[i][2] or st[i][3] > .3 * h)]; core = np.isin(lab, keep).astype(np.uint8) if keep else core * 0
            few = small_flames(f, every, core, st[big]) if keep else core; white = np.clip((f[..., 1] - 150) / 60, 0, 1) * ((core | few) > 0)
            r = max(3, int(h * .05)); near = lambda c, r: cv2.GaussianBlur(cv2.dilate(c, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))).astype(np.float32), (0, 0), r / 3); hot = np.maximum(hot, white) * np.maximum(near(core, r), near(few, max(2, h // 64)))      # a small flame has a small margin: the stone beside it is close
        if s.alive and (hot > .4).any():      # split the picture into its flames and the hearth without them
            hx0, hy0, hx1, hy1 = bounds((hot > .4).astype(np.uint8)); cx = x0 + (hx0 + hx1) / 2; by = y0 + hy1; s.fw = (hx1 - hx0) * 1.12; s.fh = (hy1 - hy0) * 1.25; z = max(1., h / 360); q = cv2.resize(p, (int(w / z), int(h / z)), interpolation=cv2.INTER_AREA); n = (cv2.resize(hot, q.shape[1::-1], interpolation=cv2.INTER_AREA) > .16).astype(np.uint8); n = cv2.dilate(n, np.ones((5, 5), np.uint8))
            qf = q.astype(np.float32); keep = 1. - n.astype(np.float32); soft = lambda x: cv2.GaussianBlur(x, (0, 0), max(3., q.shape[0] * .14)); back = soft(qf * keep[..., None]) / (soft(keep) + 1e-3)[..., None]; a = cv2.GaussianBlur(n.astype(np.float32), (0, 0), 2); s.L = np.maximum(qf - back, 0) * (a * cv2.resize(ev, a.shape[::-1]))[..., None]; s.B = back[..., 2:]; big = lambda x: cv2.resize(x, (w, h), interpolation=cv2.INTER_LINEAR); A = (big(a) * ev)[..., None];      # nothing may end in a straight line at the edge of the box
            s.still = np.clip(f * (1 - A) + np.minimum(f, big(back)) * A, 0, 255).astype(np.uint8)
            H, W = s.L.shape[:2]; s.yy, s.xx = np.mgrid[:H, :W].astype(np.float32); s.up = np.clip((hy1 / z - s.yy) / max(8, (hy1 - hy0) / z), 0, 1.3); r = rng('swirl', g['id'])
            t = np.zeros((128, 128), np.float32)      # drifting swirls, joined at every edge
            for q in range(26): kx, ky = r.integers(-4, 5), r.integers(-4, 5); t += np.cos(2 * np.pi * (kx * np.arange(128)[None] + ky * np.arange(128)[:, None]) / 128 + r.uniform(0, 6.28)).astype(np.float32) / (1 + np.hypot(kx, ky))
            s.noise = t / t.std()
        else: s.alive = False; s.fw, s.fh = w * .96, h * .98
        s.box = (x0, y0, x1, y1); s.m = s.fm = m;
        if s.alive: near = cv2.GaussianBlur(cv2.dilate(a, np.ones((3, 3), np.uint8), iterations=max(2, int(H * .03))), (0, 0), max(1., H * .03)); s.fm = np.uint8(m * np.clip(cv2.resize(near, (w, h)), 0, 1) * ev)
        s.fx, s.fy = int(cx - s.fw / 2), int(by - s.fh); s.sz = (max(8, int(s.fw)), max(8, int(s.fh)))
        gl = g.get('glow', 1.); s.gl = gl; s.glow = Glow(room, cx, by - h * .35, w * 1.05, h * 1.25, (.42, .92, 1.5))
        q = rng('sparks', g['id']); s.sp = [(q.uniform(0, T), q.uniform(.15, .85), q.uniform(1.6, 3.4), q.uniform(-1, 1), q.uniform(0, 6)) for _ in range(int(T / 2.6))]

    def level(s, t): i = (t / s.T * s.cycles * len(s.mean) + s.off / 4) % len(s.mean); j = int(i); return float(s.mean[j] * (1 - i + j) + s.mean[(j + 1) % len(s.mean)] * (i - j)) * .75 + .22 * flicker(t, s.T, s.id)

    def flames(s, t):
        i = (t / s.T * s.cycles * FIRE_N + s.off) % FIRE_N; j = int(i); q = cv2.addWeighted(s.film[j % FIRE_N], 1 - (i - j), s.film[(j + 1) % FIRE_N], i - j, 0); return q

    def draw(s, im, t):
        lv = s.level(t); x0, y0, x1, y1 = s.box; s.glow.draw(im, s.gl * s.k * ((.20 * lv) if s.alive else (.42 + .22 * lv)))
        if s.alive:
            C = 1.7; n = max(1, round(s.T / C)); o = 0.; w, h = s.xx.shape[1], s.xx.shape[0]; ro = max(1, round(s.T / 7)) * 128 * t / s.T; sx = warp(s.noise, (s.xx * .55 + 11) % 127, (s.yy * .4 + ro) % 127); sy = warp(s.noise, (s.xx * .4 + 60) % 127, (s.yy * .5 + ro * 2 + 31) % 127)
            for k in (0, .5):      # two copies rise in turn, each faint when it jumps back
                f = (t / s.T * n + k) % 1; a = 1 - abs(2 * f - 1); rise = (f - .5) * .26 * h * np.minimum(1, s.up * 1.2); o = o + a * warp(s.L, s.xx + sx * (.8 + 3.2 * s.up) * h / 180, s.yy + rise + sy * 1.6 * s.up * h / 180)
            v = np.clip((o[..., 2:] + s.B) / 255., 0, 1); o = o * np.concatenate([v ** 2.6, v ** .8, np.ones_like(v)], 2)      # thin flames are orange, only the thick heart is white
            L = cv2.resize(np.clip(o * (1.02 + .13 * lv), 0, 255).astype(np.uint8), (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR); q = cv2.add(s.still, L); m = s.m
            if m.min() < 255: r = im[y0:y1, x0:x1]; a = cv2.merge([m] * 3); q = cv2.add(cv2.multiply(q, a, scale=1 / 255.), cv2.multiply(r, 255 - a, scale=1 / 255.))
            im[y0:y1, x0:x1] = q
        f = cv2.resize(s.flames(t), s.sz, interpolation=cv2.INTER_CUBIC); L = cv2.applyColorMap(f, FLAME)
        k = s.k * (.5 if s.alive else 1.)
        if abs(k - 1) > .01: L = cv2.convertScaleAbs(L, alpha=min(k, 1.6))
        a, b, c, d = clip(s.fx, s.fy, s.fx + s.sz[0], s.fy + s.sz[1], im.shape[1], im.shape[0]); a, b, c, d = max(a, x0), max(b, y0), min(c, x1), min(d, y1)
        if a < c and b < d: L = L[b - s.fy:d - s.fy, a - s.fx:c - s.fx]; m = s.fm[b - y0:d - y0, a - x0:c - x0]; screen(im, cv2.multiply(L, cv2.merge([m] * 3), scale=1 / 255.) if m.min() < 255 else L, a, b)
        for at, x, life, dr, ph in s.sp:
            q = (t - at) % s.T
            if q < life:
                u = q / life; px = s.fx + s.sz[0] * (x + .06 * dr * u + .02 * np.sin(5 * u + ph)); py = s.fy + s.sz[1] * (.8 - .85 * u ** .8); r = max(1., s.sz[1] * .004) * (1 - .5 * u); i, j = int(px), int(py)
                if x0 + 4 < i < x1 - 4 and y0 + 4 < j < y1 - 4: R = int(r * 3 + 3); L = np.zeros((2 * R + 1, 2 * R + 1, 3), np.uint8); cv2.circle(L, (int((R + px - i) * 16), int((R + py - j) * 16)), int(r * 16), (60, 165, 255), -1, cv2.LINE_AA, 4); screen(im, cv2.convertScaleAbs(L, alpha=float(sm((1 - u) * 2.5)) * (.7 + .3 * np.sin(q * 21 + ph))), i - R, j - R)


def blobs(room, i, big, want):
    """Small bright spots in a region: (x, y, radius, colour). want: how much brighter than what is around them."""
    (x0, y0, x1, y1), m = room.roi(i); a = room.base[y0:y1, x0:x1]; v = a.max(2); z = max(3, int(big * 2)) | 1; top = cv2.morphologyEx(v, cv2.MORPH_TOPHAT, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (z, z))); top[m < 128] = 0
    n, lab, st, ce = cv2.connectedComponentsWithStats((top > want).astype(np.uint8)); o = []
    for k in range(1, n):
        x, y, w, h, ar = st[k]
        if max(w, h) > big * 1.2 or ar < max(2, (big * .09) ** 2) or ar < .35 * w * h: continue
        q = lab[y:y + h, x:x + w] == k
        if v[y:y + h, x:x + w][q].max() < 110: continue
        o.append((x0 + ce[k][0], y0 + ce[k][1], max(w, h) / 2, a[y:y + h, x:x + w][q].mean(0), (x0 + x, y0 + y, w, h), q))
    return o


def burning(room, i):
    """Candle flames in a region: small, upright, white or yellow hot, and much brighter than what is beside them. Shiny metal and lit walls are not. Gives (x, y, height)."""
    (x0, y0, x1, y1), m = room.roi(i); a = room.base[y0:y1, x0:x1].astype(np.float32); U = room.H / 1080; a[m < 128] = 0; heat = np.minimum(a[..., 2], a[..., 1] * 1.22); o = []
    for lim in (250, 240, 228, 214):
        n, lab, st, ce = cv2.connectedComponentsWithStats((heat >= lim).astype(np.uint8))
        for k in range(1, n):
            x, y, w, h, ar = st[k]
            if not 5 * U < h < 75 * U or not 1.15 * w < h < 6 * w or not .5 * w * h < ar < .88 * w * h or any(abs(x0 + ce[k][0] - q[0]) < 12 * U and abs(y0 + ce[k][1] - q[1]) < 55 * U for q in o): continue
            e = max(2, int(w * .8)); j = y + h // 2; L = heat[max(0, j - 1):j + 2, max(0, x - e - 1):max(1, x - e + 1)]; R = heat[max(0, j - 1):j + 2, x + w + e - 1:x + w + e + 1]; T = heat[max(0, y - e - 1):max(1, y - e + 1), x + w // 2]
            if max(L.mean() if L.size else 0, R.mean() if R.size else 0, T.mean() if T.size else 0) < lim - 32: o.append((x0 + ce[k][0], y0 + ce[k][1], float(h)))
    return o


class Lights:
    """String lights: each one brightens and dims by itself."""
    def __init__(s, room, g, T, dances=()):
        s.T, s.dances, s.k = T, dances, g.get('strength', 1.); U = room.H / 1080; r = rng('lights', g['id'], room.scene['seed']); b = []; cols = [(110, 205, 255), (80, 90, 255), (255, 190, 100), (130, 255, 140)] if not g.get('colors') else [colour(c) for c in g['colors']]
        if 'points' in g: b = [(*room.pt(p), 4 * U, np.float32(cols[i % len(cols)])) for i, p in enumerate(g['points'])]
        if 'path' in g:
            P = np.array([room.pt(p) for p in g['path']]); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = max(2, int(L[-1] / (34 * U / g.get('amount', 1.)))); d = np.linspace(0, L[-1], n * 6); w = np.c_[np.interp(d, L, P[:, 0]), np.interp(d, L, P[:, 1])]; w[:, 1] += np.abs(np.sin(np.arange(len(w)) / 6 * np.pi / 4)) * 9 * U
            cv2.polylines(room.base, [np.round(w * 16).astype(np.int32)], False, (22, 34, 26), max(1, round(1.6 * U)), cv2.LINE_AA, 4)
            for i in range(n): x, y = w[i * 6]; b.append((x, y + 4 * U, 4.4 * U, np.float32(cols[i % len(cols)])))
        s.drawn = bool(b)
        if not b: b = [q[:4] for q in sorted(blobs(room, g['id'], 26 * U, 38), key=lambda q: -q[3].max())[:400]]
        s.b = []
        for i, (x, y, rad, c) in enumerate(b):
            R = int(rad * 5 + 4); xi, yi = int(x), int(y); q = np.hypot(*np.meshgrid(np.arange(-R, R + 1) - (x - xi), np.arange(-R, R + 1) - (y - yi))) / rad; c = np.float32(c) / max(1, np.max(c)); core = np.clip(1.5 - q, 0, 1); L = np.exp(-(q / 1.9) ** 2)[..., None] * c * 150 + (core * 105)[..., None] * (.55 * c + .45) * (1 if s.drawn else .4); L *= np.clip((5 - q) * 1.2, 0, 1)[..., None]
            p = max(1, round(T / r.uniform(2.6, 7.5))) * 2 * np.pi / T; s.b.append((xi - R, yi - R, L.astype(np.float32), p, r.uniform(0, 6.28), max(1, round(T / r.uniform(9, 21))) * 2 * np.pi / T, r.uniform(0, 6.28), np.clip(1.6 - q * .55, 0, 1).astype(np.float32)[..., None], x))
        s.n = len(s.b); s.span = (min((q[-1] for q in s.b), default=0), max((q[-1] for q in s.b), default=1) + 1)
    def draw(s, im, t):
        dn = max((float(sm((t - a) / 1.5) * sm((b - t) / 1.5)) for a, b in s.dances if a < t < b), default=0.)
        for i, (x, y, L, p, ph, p2, ph2, D, px) in enumerate(s.b):
            k = .5 + .33 * np.sin(p * t + ph) + .17 * np.sin(p2 * t + ph2)
            if dn: k = k * (1 - dn) + dn * (1.5 * max(0., np.sin(2 * np.pi * ((px - s.span[0]) / (s.span[1] - s.span[0]) * 2.5 - t * .45))) ** 2)
            k = (.12 + .95 * k) * s.k
            if not s.drawn and k < .75:      # a light in the picture can only look dimmer by darkening it
                h, w = D.shape[:2]; a, b, c, d = clip(x, y, x + w, y + h, im.shape[1], im.shape[0]); im[b:d, a:c] = (im[b:d, a:c] * (1 - .62 * (.75 - k) * D[b - y:d - y, a - x:c - x])).astype(np.uint8)
            screen(im, L * (k if s.drawn else k * .7), x, y)


def colour(c):
    """A colour name or #rrggbb as blue, green, red."""
    names = {'red': '#e03a30', 'orange': '#f28c28', 'gold': '#ffc24a', 'yellow': '#ffe066', 'green': '#3fbf5f', 'blue': '#4a90ff', 'purple': '#a35bff', 'pink': '#ff7ab8', 'white': '#fff4e6', 'silver': '#d5dce6', 'black': '#22222a', 'brown': '#8a5a34', 'warm': '#ffcd78', 'teal': '#35c4c0'}
    c = names.get(str(c).lower(), str(c)); from .scene import SceneError
    try: v = int(c.lstrip('#'), 16); assert len(c.lstrip('#')) == 6
    except (ValueError, AssertionError): raise SceneError(f'"{c}" is not a colour I know. Use one of {", ".join(names)}, or a code such as #ff8800.')
    return (v & 255, v >> 8 & 255, v >> 16)


class Candles:
    """Candle flames that sway a little, each with its own light."""
    def __init__(s, room, g, T):
        s.T = T; U = room.H / 1080; am = g.get('amount', 1.); s.k, s.gl = g.get('strength', 1.), g.get('glow', 1.); s.c = []
        P = [room.pt(p) for p in g['points']] if 'points' in g else [q[:2] for q in burning(room, g['id'])][:60]; s.n = len(P)
        for i, (x, y) in enumerate(P):
            h = 30 * U * am; xi, yi = int(x), int(y); st = g.get('style')
            if not st and 'points' not in g: st = 'alive'
            if not st: a, b, c, d = clip(x - 5 * U, y - 9 * U, x + 5 * U, y + 9 * U, room.W, room.H); st = 'alive' if a < c and b < d and np.percentile(room.base[b:d, a:c].max(2), 80) > 205 else 'draw'
            near = sum(np.hypot(x - u, y - v) < h * 3.5 for u, v in P)      # a row of candles shares its light, or it would burn out the picture
            q = dict(st=st, one=near ** -.75, key=f'{g["id"]}{i}', glow=Glow(room, x, y - h * .3, h * 3.6, h * 3.2, (.36, .85, 1.4)), x=x, y=y, h=h)
            if st == 'glow': r = int(h * 1.5); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; q['core'] = (np.exp(-(np.hypot(xx, yy) / (h * .62)) ** 2)[..., None] * np.float32([40, 128, 235])).astype(np.float32) * np.clip(room.base[max(0, yi - r):yi + r + 1, max(0, xi - r):xi + r + 1].max(2) / 200. - .35, 0, 1)[..., None] if r < xi < room.W - r and r < yi < room.H - r else None; q['r'] = r
            if st == 'alive':
                a, b, c, d = clip(x - h * .8, y - h * 1.3, x + h * .8, y + h * .8, room.W, room.H); q['b'] = (a, b, c, d); q['p'] = room.base[b:d, a:c].copy(); yy, xx = np.mgrid[:d - b, :c - a].astype(np.float32); hot = (np.minimum(q['p'][..., 2], q['p'][..., 1] * 1.22) > 205).astype(np.uint8); n, lab, bo, _ = cv2.connectedComponentsWithStats(hot)
                k = min((k for k in range(1, n) if bo[k][3] > .12 * h and bo[k][2] < .75 * h), key=lambda k: np.hypot(bo[k][0] + bo[k][2] / 2 - (x - a), bo[k][1] + bo[k][3] / 2 - (y - b)), default=0); u, v_, w, t_ = bo[k][:4] if k else (int(x - a - h * .16), int(y - b - h * .35), int(h * .32), int(h * .6)); t_ = min(t_, int(3.2 * w) + 1); low = v_ + t_; up = np.clip((low - yy) / h, 0, 1.4); r = max(1.2, w * .22)      # one flame, by itself: what hangs or stands beside it stays still
                e = np.clip(1.2 - np.maximum(0, np.abs(xx - u - w / 2 + .5) - w / 2) / r, 0, 1) * np.clip(1.5 - np.maximum(0, v_ - yy) / (h * .25), 0, 1) * np.clip(np.minimum(np.minimum(xx, c - a - 1 - xx), np.minimum(yy, d - b - 1 - yy)) / 2, 0, 1); q['m'] = (xx, yy, up * e)
            s.c.append(q)
    def draw(s, im, t):
        for q in s.c:
            f = flicker(t, s.T, q['key'], 1.5); g = flicker(t, s.T, q['key'] + 'sway', .8); h = q['h']; q['glow'].draw(im, s.gl * q['one'] * ((.13 * f) if q['st'] == 'alive' else (.34 + .13 * f)))
            if q['st'] == 'glow':
                if q['core'] is not None: screen(im, q['core'] * (.42 + .3 * f) * s.k, int(q['x']) - q['r'], int(q['y']) - q['r'])
            elif q['st'] == 'alive': a, b, c, d = q['b']; xx, yy, up = q['m']; v = warp(q['p'], xx + up * up * g * h * .16, yy + up * f * h * .07, cv2.BORDER_REPLICATE); r = im[b:d, a:c]; im[b:d, a:c] = cv2.subtract(cv2.add(r, cv2.subtract(v, q['p'])), cv2.subtract(q['p'], v))      # only what moved, so a neighbour's light stays
            else:
                Z = 2; w, H = int(h * 1.2) * Z, int(h * 1.6) * Z; L = np.zeros((H, w, 3), np.uint8); v = np.linspace(0, 1, 18)
                for k, c in ((1., (24, 96, 220)), (.78, (60, 178, 255)), (.5, (170, 238, 255))):
                    hh = h * Z * k * (1 + .10 * f); ww = h * Z * .19 * k; e = ww * np.sin(np.pi * np.clip(v * .94 + .06, 0, 1) ** .62); mid = w / 2 + g * h * Z * .15 * v ** 1.7; y = H * .94 - hh * v; P = np.r_[np.c_[mid - e, y], np.c_[mid + e, y][::-1]]; cv2.fillPoly(L, [np.round(P * 16).astype(np.int32)], c, cv2.LINE_AA, 4)
                L = cv2.resize(cv2.GaussianBlur(L, (0, 0), h * .035 * Z), (w // Z, H // Z), interpolation=cv2.INTER_AREA); screen(im, cv2.convertScaleAbs(L, alpha=s.k), int(q['x'] - w / Z / 2), int(q['y'] - H / Z * .94))


class Lamp:
    def __init__(s, room, g, T):
        s.T, s.id = T, g['id']; P = [room.pt(p) for p in g['points']] if 'points' in g else []; r = .1 * room.H * g.get('amount', 1.)
        if not P: a, b, c, d = room.roi(g['id'])[0]; P = [((a + c) / 2, (b + d) / 2)]; r = max(c - a, d - b)
        s.g = [Glow(room, x, y, r * 1.5, r * 1.5, (.5, .85, 1.15)) for x, y in P]; s.k = g.get('strength', 1.)
    def draw(s, im, t):
        for i, g in enumerate(s.g): g.draw(im, s.k * .11 * flicker(t, s.T, f'{s.id}{i}', .45))


class Skyline:
    """Lit windows in the picture go dark and come back, each at its own time."""
    def __init__(s, room, g, T):
        s.T = T; U = room.H / 1080; r = rng('windows', g['id']); b = blobs(room, g['id'], 24 * U, 45) or blobs(room, g['id'], 60 * U, 45); s.n = len(b); s.w = []
        if not b: return
        (x0, y0, x1, y1), m = room.roi(g['id'], 4); n = np.zeros((y1 - y0, x1 - x0), np.uint8)
        for q in b: x, y, w, h = q[4]; cv2.rectangle(n, (x - x0 - 1, y - y0 - 1), (x + w - x0, y + h - y0), 255, -1)
        off = cv2.inpaint(room.base[y0:y1, x0:x1], n, 3, cv2.INPAINT_TELEA)
        for q in b:
            if r.random() > .8 * min(1, g.get('amount', 1.)): continue      # some stay on all night
            x, y, w, h = q[4]; a, c, d, e = clip(x - 1, y - 1, x + w + 1, y + h + 1, room.W, room.H); per = T / max(1, round(T / r.uniform(45, 160))); s.w.append((a, c, d, e, off[c - y0:e - y0, a - x0:d - x0].copy(), per, r.uniform(0, per), r.uniform(.12, .5) * per))
    def draw(s, im, t):
        for a, b, c, d, o, per, ph, dark in s.w:
            q = (t + ph) % per; k = float(np.clip(q / .5, 0, 1) * np.clip((dark - q) / .5, 0, 1))
            if k > 0: r = im[b:d, a:c]; cv2.addWeighted(r, 1 - k, o, k, 0, r)


class Steam:
    def __init__(s, room, g, T):
        s.T = T; (x0, y0, x1, y1), m = room.roi(g['id']); s.b = (x0, y0, x1, y1); s.k = g.get('strength', 1.); r = rng('steam', g['id']); N = 128; f = np.fft.fft2(r.normal(size=(N, N))); k = np.hypot(np.fft.fftfreq(N)[:, None] * N * .7, np.fft.fftfreq(N)[None] * N); n = np.real(np.fft.ifft2(f / (1 + (k / 3.2) ** 2.4))); s.n = ((n - n.mean()) / n.std()).astype(np.float32); s.n2 = np.roll(s.n[::-1], 40, 1)
        s.h, s.w = 144, max(32, int(144 * (x1 - x0) / (y1 - y0))); yy, xx = np.mgrid[:s.h, :s.w].astype(np.float32); s.v = 1 - yy / s.h; s.x = (xx / s.w - .5); s.yy = yy; s.m = cv2.resize(m, (s.w, s.h), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; s.up = max(1, round(T / 9)); s.up2 = max(1, round(T / 6.4)); s.id = g['id']
        s.lit = np.float32(room.near((x0 + x1) / 2, (y0 + y1) / 2)); s.c = np.clip(150 + 90 * s.lit / max(.05, s.lit.max()), 0, 245)
    def draw(s, im, t):
        N = 128; v = s.v; sway = .10 * v * flicker(t, s.T, s.id, .5); x = s.x - sway; wide = .09 + .30 * v; P = lambda n, u, sc: warp(n, (x / wide * 13 + 64) % (N - 1), (s.yy * sc + u * N * t / s.T) % (N - 1))
        a = np.clip(.38 + .5 * P(s.n, s.up, .5) * .8 + .4 * P(s.n2, s.up2, .7) * .8, 0, 1.2) * np.exp(-(x / wide) ** 2 * 2.2) * sm(v / .12) * (1 - v) ** 1.1 * s.m * .36 * s.k; x0, y0, x1, y1 = s.b; a = cv2.resize(a.astype(np.float32), (x1 - x0, y1 - y0), interpolation=cv2.INTER_LINEAR); paste(im, s.c, np.clip(a, 0, 1), x0, y0)
