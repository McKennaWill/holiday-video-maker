"""Draws the example rooms and cutouts, so the plugin ships no pictures. Everything here is made up."""
import cv2, numpy as np
W, H, Q = 1920, 1080, 2      # drawn twice as large, then made smaller for smooth edges


class Paint:
    def __init__(s, w=W, h=H): s.w, s.h = w, h; s.im = np.zeros((h * Q, w * Q, 3), np.float32); s.yy, s.xx = np.mgrid[:h * Q, :w * Q].astype(np.float32); s.xx /= w * Q; s.yy /= h * Q
    def pts(s, p): return np.round(np.float32(p) * [s.w * Q, s.h * Q] * 16).astype(np.int32)
    def mask(s, *polys, blur=0):
        m = np.zeros(s.im.shape[:2], np.uint8)
        for p in polys: cv2.fillPoly(m, [s.pts(p)], 255, cv2.LINE_AA, 4)
        m = m.astype(np.float32) / 255; return cv2.GaussianBlur(m, (0, 0), blur * Q) if blur else m
    def fill(s, m, c, grain=0, seed=0):      # colour is red, green, blue, or a whole picture
        c = np.float32(c)[..., ::-1] if np.ndim(c) == 1 else c; s.im += (c - s.im) * m[..., None]
        if grain: s.im += (np.random.default_rng(seed).normal(0, grain, s.im.shape[:2]).astype(np.float32) * m)[..., None]
    def poly(s, p, c, grain=0, seed=0):      # touches only the part of the picture it covers
        q = np.float32(p) * [s.w * Q, s.h * Q]; a, b = np.maximum(0, np.floor(q.min(0)) - 2).astype(int); d, e = np.minimum([s.w * Q, s.h * Q], np.ceil(q.max(0)) + 3).astype(int)
        if a >= d or b >= e: return
        m = np.zeros((e - b, d - a), np.uint8); cv2.fillPoly(m, [np.round((q - [a, b]) * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); s.part(b, e, a, d, m.astype(np.float32) / 255, c, grain, seed)
    def part(s, b, e, a, d, m, c, grain=0, seed=0):
        r = s.im[b:e, a:d]; r += (np.float32(c)[..., ::-1] - r) * m[..., None]
        if grain: r += (np.random.default_rng(seed).normal(0, grain, r.shape[:2]).astype(np.float32) * m)[..., None]
    def box(s, a, b, c, d, col, **k): s.poly([[a, b], [c, b], [c, d], [a, d]], col, **k)
    def oval(s, x, y, rx, ry, c, k=1.):
        W, H = s.w * Q, s.h * Q; a, b, d, e = max(0, int((x - rx) * W) - 2), max(0, int((y - ry) * H) - 2), min(W, int((x + rx) * W) + 3), min(H, int((y + ry) * H) + 3)
        if a < d and b < e: v = np.hypot((s.xx[b:e, a:d] - x) / rx, (s.yy[b:e, a:d] - y) / ry); s.part(b, e, a, d, np.clip((1 - v) * min(rx * W, ry * H), 0, 1) * k, c)
    def shade(s, m, k): s.im *= (1 + (k - 1) * m)[..., None]
    def glow(s, x, y, rx, ry, c, a): s.im += (np.exp(-((s.xx - x) / rx) ** 2 - ((s.yy - y) / ry) ** 2) * a)[..., None] * np.float32(c)[::-1]
    def done(s): return np.clip(cv2.resize(s.im, (s.w, s.h), interpolation=cv2.INTER_AREA), 0, 255).astype(np.uint8)


def flames(p, x0, x1, base, top, seed=3):
    r = np.random.default_rng(seed)
    for c, k, n in (((235, 90, 20), 1., 11), ((255, 160, 40), .72, 9), ((255, 226, 130), .42, 7)):
        ps = []
        for i in range(n):
            x = x0 + (x1 - x0) * (i + .5) / n; w = (x1 - x0) / n * 1.1; h = (base - top) * k * r.uniform(.55, 1) * (1 - .5 * abs(2 * i / (n - 1) - 1)); q = np.linspace(0, 1, 14); s = r.uniform(-.4, .4)
            l = [[x - w * (1 - t) ** .7 * (.6 + .5 * t) + s * w * np.sin(3 * t), base - h * t] for t in q]; rr = [[x + w * (1 - t) ** .7 * (.6 + .5 * t) + s * w * np.sin(3 * t), base - h * t] for t in q[::-1]]; ps.append(l + rr)
        p.fill(p.mask(*ps, blur=4), c)


def room(kind):
    """halloween: an unlit hearth and dusk over a town. winter: a lit fire, branches outside, string lights, cocoa. newyear: a skyline and a big screen."""
    p = Paint(); r = np.random.default_rng(11)
    wall, trim, floor, sofa = {'halloween': ((74, 58, 72), (44, 32, 34), (84, 56, 40), (112, 58, 40)), 'winter': ((112, 82, 58), (74, 48, 32), (112, 74, 48), (56, 78, 74)), 'newyear': ((56, 60, 80), (30, 32, 44), (66, 56, 58), (92, 84, 104))}[kind]
    p.box(0, 0, 1, .74, wall, grain=2); p.box(0, .72, 1, .745, trim); p.box(0, .745, 1, 1, floor, grain=3)
    if kind == 'winter':
        for y in np.arange(.02, .72, .06): p.box(0, y, 1, y + .004, [c * .72 for c in wall])
    for i in range(9):      # floor boards run toward the far wall
        x = .5 + (i - 4) * .16; b = .5 + (i - 4) * .3; p.poly([[x, .745], [x + .0012, .745], [b + .003, 1], [b, 1]], [c * .7 for c in floor])
    # window
    a, t, b, d = .44, .09, .735, .53
    sky = {'halloween': ((38, 28, 72), (196, 98, 62)), 'winter': ((44, 66, 108), (150, 168, 196)), 'newyear': ((10, 14, 38), (58, 50, 88))}[kind]
    v = np.clip((p.yy - t) / (d - t), 0, 1)[..., None]; g = np.float32(sky[0])[::-1] * (1 - v) + np.float32(sky[1])[::-1] * v
    p.box(a - .012, t - .02, b + .012, d + .022, trim); m = p.mask([[a, t], [b, t], [b, d], [a, d]]); p.fill(m, g)
    if kind == 'halloween': p.oval(.66, .2, .02, .036, (250, 236, 200))
    if kind == 'winter':
        for i in range(12): x = a + .03 * i - .02; h = r.uniform(.1, .2); p.fill(m * p.mask([[x - .03, d], [x + .015, d - h], [x + .06, d]]), (38, 56, 60))
        p.fill(m * p.mask([[a, .49], [b, .475], [b, d], [a, d]], blur=3), (196, 208, 226))
        def branch(x, y, an, L, w):
            X, Y = x + L * np.cos(an) * .5625, y + L * np.sin(an); twigs.append([[x - w, y], [x + w, y], [X + w * .6, Y], [X - w * .6, Y]])
            if L > .03:
                for s in (-1, 1): branch(X, Y, an + s * r.uniform(.3, .7), L * r.uniform(.6, .8), w * .62)
        twigs = []; branch(.47, d, -1.35, .15, .0045); wood = np.zeros_like(m)
        for q in twigs: cv2.fillPoly(wood, [p.pts(q)], 1., cv2.LINE_8, 4)
        p.fill(m * cv2.GaussianBlur(wood, (0, 0), .8), (34, 26, 24))
    else:
        for i in range(16 if kind == 'newyear' else 13):
            n = 16 if kind == 'newyear' else 13; w = (b - a) / n; x = a + i * w; h = r.uniform(.06, .24 if kind == 'newyear' else .11); c = r.uniform(.7, 1.2); p.box(x, d - h, x + w * r.uniform(.85, 1), d, [q * c for q in ((24, 24, 40) if kind == 'newyear' else (34, 24, 38))])
            for yy in np.arange(d - h + .012, d - .012, .018):
                for xx in np.arange(x + .003, x + w * .8, .0052):
                    if r.random() < .5: p.box(xx, yy, xx + .0026, yy + .008, (255, 206, 120) if r.random() < .8 else (190, 214, 255))
    p.box((a + b) / 2 - .0045, t, (a + b) / 2 + .0045, d, trim)
    if kind != 'newyear': p.box(a, .3, b, .307, trim)
    # hearth
    if kind != 'newyear':
        brick = (104, 60, 48) if kind == 'halloween' else (128, 122, 114); p.box(.045, .5, .28, .8, brick, grain=5)
        for j, y in enumerate(np.arange(.5, .8, .03)):
            p.box(.045, y, .28, y + .0025, [c * .66 for c in brick])
            for x in np.arange(.045 + (j % 2) * .013, .28, .026): p.box(x, y, x + .0014, y + .03, [c * .66 for c in brick])
        p.box(.03, .47, .295, .505, trim); p.box(.077, .565, .247, .8, (16, 12, 12)); p.box(.05, .79, .275, .815, [c * .8 for c in brick])
        for x0, x1, y in ((.1, .22, .778), (.115, .235, .757)): p.box(x0, y, x1, y + .022, (58, 38, 26)); p.oval(x1, y + .011, .005, .011, (110, 78, 50))
        if kind == 'winter': flames(p, .108, .222, .772, .6); p.glow(.165, .7, .13, .24, (255, 140, 50), .34)
    if kind == 'halloween':
        for x in (.055, .275):
            p.oval(x, .44, .021, .034, (206, 96, 24)); p.oval(x - .01, .44, .009, .033, (222, 112, 34)); p.oval(x + .01, .44, .009, .033, (186, 82, 20)); p.box(x - .002, .395, x + .003, .412, (62, 74, 36))
            for q in (-.008, .008): p.poly([[x + q - .0045, .438], [x + q, .426], [x + q + .0045, .438]], (255, 208, 90))
            p.poly([[x - .012, .449], [x + .012, .449], [x + .006, .459], [x - .006, .459]], (255, 208, 90))
    if kind == 'winter':      # tree with small lights, and a table with a mug
        for i in range(5): y = .22 + i * .1; w = .025 + i * .017; p.poly([[.87, y - .07], [.87 + w, y + .08], [.87 - w, y + .08]], (22 + 4 * i, 58 + 4 * i, 38))
        p.box(.863, .7, .877, .77, (60, 40, 28))
        for i in range(60):
            y = r.uniform(.22, .69); w = .02 + (y - .2) * .16; x = .87 + r.uniform(-w, w); p.oval(x, y, .0022, .004, [(255, 206, 110), (255, 90, 70), (110, 200, 255), (130, 255, 150)][i % 4])
        p.box(.28, .8, .40, .815, (92, 60, 40)); p.box(.288, .815, .294, .95, (70, 46, 30)); p.box(.386, .815, .392, .95, (70, 46, 30)); p.box(.325, .762, .35, .8, (186, 52, 46)); p.oval(.3375, .762, .0125, .005, (70, 40, 28))
    if kind == 'halloween': p.box(.794, .17, .956, .41, (92, 62, 40)); p.box(.80, .18, .95, .40, (32, 38, 36), grain=2)
    if kind == 'newyear':
        p.box(.05, .12, .37, .46, (14, 14, 18)); p.box(.055, .13, .365, .45, (26, 28, 36)); p.box(.08, .66, .34, .8, (52, 40, 42))
        p.box(.868, .42, .872, .78, (30, 28, 30)); p.poly([[.845, .42], [.857, .31], [.883, .31], [.895, .42]], (250, 214, 150)); p.glow(.87, .4, .09, .2, (255, 190, 110), .3)
    # sofa, drawn last because it stands in front
    p.shade(p.mask([[.39, .9], [.79, .9], [.8, .96], [.38, .96]], blur=10), .45); dk = [c * .72 for c in sofa]
    p.poly([[.42, .66], [.75, .66], [.78, .92], [.40, .92]], dk, grain=3); p.poly([[.425, .67], [.58, .67], [.58, .8], [.42, .8]], sofa, grain=3); p.poly([[.588, .67], [.745, .67], [.755, .8], [.588, .8]], sofa, grain=3)
    p.poly([[.415, .8], [.762, .8], [.768, .86], [.41, .86]], [c * 1.12 for c in sofa], grain=3)
    if kind != 'newyear': p.shade(p.mask([[0, 0], [1, 0], [1, 1], [0, 1]]) * np.clip(np.hypot(p.xx - .5, p.yy - .5) * 1.1, 0, 1), .62)
    return p.done()


def sprite(w, h, draw):
    """Colour picture with a clean transparent edge."""
    p = Paint(w, h); al = draw(p); a = cv2.resize(al, (w, h), interpolation=cv2.INTER_AREA); return np.dstack([p.done(), np.clip(a * 255, 0, 255).astype(np.uint8)])


def animal(coat, eye, ears):
    def draw(p):
        lo, hi = [c * .6 for c in coat], [c * 1.35 + 8 for c in coat]; o = np.zeros(p.im.shape[:2], np.float32)
        def part(x, y, rx, ry, c, turn=0.):
            nonlocal o
            X, Y = (p.xx - x) * p.w, (p.yy - y) * p.h; c0, s0 = np.cos(turn), np.sin(turn); d = np.hypot((X * c0 + Y * s0) / (rx * p.w), (-X * s0 + Y * c0) / (ry * p.h)); m = np.clip((1 - d) * min(rx * p.w, ry * p.h) * Q, 0, 1)
            lit = np.clip(.75 - d * .5 - (p.xx - x) / rx * .18 - (p.yy - y) / ry * .22, 0, 1)[..., None]; p.fill(m, np.float32(lo)[::-1] * (1 - lit) + np.float32(c)[::-1] * lit); o = np.maximum(o, m)
        part(.8, .87, .17, .05, hi, -.5); part(.5, .72, .27, .27, hi); part(.38, .9, .1, .085, hi); part(.62, .9, .1, .085, hi)
        for s in (-1, 1):
            if ears == 'up':
                m = p.mask([[.5 + s * .06, .19], [.5 + s * .2, .035], [.5 + s * .245, .25]]); p.fill(m, coat); o = np.maximum(o, m); p.fill(p.mask([[.5 + s * .12, .17], [.5 + s * .19, .08], [.5 + s * .21, .2]], blur=2), (150, 96, 96))
        part(.5, .28, .25, .185, hi)
        if ears != 'up':
            for s in (-1, 1): part(.5 + s * .25, .3, .075, .15, [c * .8 for c in coat], s * -.25)
            part(.5, .345, .12, .075, (236, 220, 196))
        for s in (-1, 1): x = .5 + s * .1; p.oval(x, .265, .043, .027, eye); p.oval(x, .265, .014 if ears == 'up' else .026, .024, (8, 8, 10)); p.oval(x - .012, .257, .008, .006, (255, 255, 255))
        p.poly([[.475, .325], [.525, .325], [.5, .343]], (170, 100, 100) if ears == 'up' else (24, 20, 22)); return o
    return sprite(480, 720, draw)


def ghost():
    def draw(p):
        th = np.linspace(np.pi, 2 * np.pi, 40); top = [[.5 + .33 * np.cos(a), .4 + .32 * np.sin(a)] for a in th]; x = np.linspace(.86, .14, 60); hem = [[q, .9 + .045 * np.sin(q * 25)] for q in x]
        o = p.mask(top + hem, [[.2, .45], [.04, .56], [.06, .64], [.24, .6]], [[.8, .45], [.96, .4], [.97, .48], [.78, .6]], blur=3); k = np.clip(1 - np.hypot(p.xx - .4, (p.yy - .35) * .8) * 1.1, .3, 1)[..., None]; p.im[:] = np.float32((255, 246, 238)) * (.62 + .38 * k)
        for q in (.4, .6): p.oval(q, .37, .042, .05, (36, 32, 48))
        p.oval(.5, .5, .035, .035, (60, 52, 74)); return o * np.clip(1.25 - p.yy * .45, 0, .95)
    return sprite(520, 640, draw)


CUTS = {'cat': lambda: animal((44, 42, 50), (150, 220, 90), 'up'), 'dog': lambda: animal((176, 122, 66), (70, 42, 26), 'down'), 'ghost': ghost}


def photo():
    """A made-up framed photo: hills and a sun."""
    p = Paint(900, 600); v = p.yy[..., None]; p.im[:] = np.float32((236, 190, 130)) * (1 - v) + np.float32((150, 196, 250)) * v; p.oval(.7, .35, .07, .105, (255, 240, 190))
    for i, c in enumerate(((120, 140, 150), (84, 120, 104), (52, 88, 62))): x = np.linspace(0, 1, 80); p.poly([[q, .55 + i * .12 + .06 * np.sin(q * (5 + 2 * i) + i * 2)] for q in x] + [[1, 1], [0, 1]], c)
    return p.done()
