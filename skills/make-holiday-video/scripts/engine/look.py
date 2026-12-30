"""Pictures for placing things: a grid, the regions as the program sees them, and first guesses."""
import json, os
import cv2, numpy as np
from .effects import blobs, burning
from .picture import Room, bounds, write

COLS = [(80, 200, 255), (255, 170, 60), (120, 255, 120), (230, 110, 255), (90, 120, 255), (255, 255, 90)]


def label(im, t, x, y, c=(255, 255, 255), z=.55):
    (w, h), b = cv2.getTextSize(t, cv2.FONT_HERSHEY_SIMPLEX, z, 1); x, y = int(np.clip(x, 0, max(0, im.shape[1] - w - 4))), int(np.clip(y, h + 4, im.shape[0] - 4)); cv2.rectangle(im, (x, y - h - 4), (x + w + 4, y + 4), (0, 0, 0), -1); cv2.putText(im, t, (x + 2, y), cv2.FONT_HERSHEY_SIMPLEX, z, c, 1, cv2.LINE_AA)


def grid(room, im, part=(0, 0, 1, 1), W=1600):
    """The picture, or one part of it enlarged, with lines named by their fractions."""
    a, b, c, d = part; p, q = np.clip(room.pt((a, b)), 0, [room.W - 2, room.H - 2]).astype(int), np.clip(room.pt((c, d)), 2, [room.W, room.H]).astype(int); im = im[p[1]:q[1], p[0]:q[0]]; k = W / im.shape[1]; im = cv2.resize(im, (W, round(im.shape[0] * k)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC); step = next(s for s in (.005, .01, .02, .05, .1) if max(c - a, d - b) / s <= 14); o = im.copy()
    for i in range(int(np.ceil(a / step)), int(c / step + 1e-6) + 1): x = int((room.pt((i * step, 0))[0] - p[0]) * k); cv2.line(o, (x, 0), (x, im.shape[0]), (255, 255, 255), 1)
    for i in range(int(np.ceil(b / step)), int(d / step + 1e-6) + 1): y = int((room.pt((0, i * step))[1] - p[1]) * k); cv2.line(o, (0, y), (W, y), (255, 255, 255), 1)
    im = cv2.addWeighted(o, .6, im, .4, 0); f = f'{{:.{3 if step < .01 else 2}f}}'
    for i in range(int(np.ceil(a / step)), int(c / step + 1e-6) + 1): label(im, f.format(i * step), int((room.pt((i * step, 0))[0] - p[0]) * k) + 1, 16, (120, 255, 255), .45)
    for i in range(int(np.ceil(b / step)), int(d / step + 1e-6) + 1): label(im, f.format(i * step), 0, int((room.pt((0, i * step))[1] - p[1]) * k) + 5, (120, 255, 255), .45)
    return im


def regions(s, w):
    """Every region tinted where it is really active, and every surprise at its best moment."""
    R = w.room; im = (R.base * .8).astype(np.uint8); names = []
    for e in w.sprites: t = e.e['start'] + e.e['long'] * .3; e.draw(im, t if not e.stay else 1.); b = e.seen(t if not e.stay else 1.)[0]; names.append((f'{e.e["who"]} {e.do} {e.e["at"]}', b[0], b[1] - 4, (255, 255, 255)))
    for i, g in enumerate(s['regions']):
        c = COLS[i % len(COLS)]
        if g['type'] == 'falling' and not any(q in g for q in ('box', 'polygon', 'polygons')): continue
        for p in R.shape(g): cv2.polylines(im, [np.round(p).astype(np.int32)], True, c, 2, cv2.LINE_AA)
        P = R.shape(g)
        if P: m = R.full(g['id'])[..., None] / 255. * .30; im = (im * (1 - m) + np.float32(c) * m).astype(np.uint8); names.append((f'{g["id"]} ({g["type"]})', P[0][:, 0].min(), P[0][:, 1].min() + 18, c))
        for p in [R.pt(q) for q in g.get('points', []) + g.get('path', [])]: cv2.circle(im, tuple(np.round(p).astype(int).tolist()), 6, c, 2, cv2.LINE_AA)
        if g.get('points') or g.get('path'): p = R.pt((g.get('points') or g.get('path'))[0]); names.append((f'{g["id"]} ({g["type"]})', p[0] + 8, p[1] - 8, c))
    for l in w.layers:
        if type(l).__name__ == 'Lights' and not l.drawn:
            for q in l.b: cv2.circle(im, (int(q[0] + q[2].shape[1] / 2), int(q[1] + q[2].shape[0] / 2)), 7, (255, 255, 255), 1, cv2.LINE_AA)
    for n in names: label(im, *n)
    return im


def dark_around(room, p):
    """How bright it is around a small bright spot, as a share of the spot itself."""
    x, y, w, h = map(int, p[4]); e = max(3, int(max(w, h) * .6)); return float(np.percentile(room.base[max(0, y - e):y + h + e, max(0, x - e):x + w + e].max(2), 30) / max(1., p[3].max()))


def join(pieces, W, H):
    """The tongues of one fire as one box. Boxes are [left, top, right, bottom]. Nearest pairs first; the gap is measured against the smaller tongue itself, never against what was joined before, and no fire grows past a share of the picture."""
    P = [list(map(int, p)) for p in pieces]; of = list(range(len(P))); box = {i: p for i, p in enumerate(P)}; pairs = []
    for i, p in enumerate(P):
        for j, q in enumerate(P[:i]):
            gap = max(p[0] - q[2], q[0] - p[2], p[1] - q[3], q[1] - p[3], 0)
            if gap <= .6 * min(p[3] - p[1], q[3] - q[1]): pairs.append((gap, j, i))
    for _, i, j in sorted(pairs):
        a, b = of[i], of[j]
        if a == b: continue
        p, q = box[a], box[b]; u = [min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3])]
        if u[2] - u[0] <= .3 * W and u[3] - u[1] <= .45 * H: box[a] = u; del box[b]; of = [a if o == b else o for o in of]
    return list(box.values())


def firebox(im, W, H):
    """Flames inside a dark opening, also when pale lit stone touches them: start from what is as hot as flame, and look at what lies between the tongues. In a firebox that is a deep orange glow; between candles, lamps and lit stones it is not. Gives boxes in pixels, and the places of small far fires that could also be a lamp."""
    a = cv2.resize(im, (960, round(960 * H / W)), interpolation=cv2.INTER_AREA).astype(np.float32); z = W / 960; B, G, R = a[..., 0], a[..., 1], a[..., 2]; heat = np.minimum(R, G * 1.7); bright = (heat > 236) & (R - B > 18); deep = (R > 45) & (R < 200) & (B < .38 * R) & (G < .62 * R) & ~bright; hot = (bright & (cv2.blur(deep.astype(np.float32), (25, 25)) > .25)).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(hot, np.ones((9, 9), np.uint8))); big, small = [], []
    for i in range(1, n):
        ys, xs = np.nonzero((lab == i) & (hot > 0)); x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1; w, h = x1 - x0, y1 - y0; e = max(3, h // 5); part = np.s_[max(0, y0 - e):y1, max(0, x0 - e):x1 + e]; rest = ~bright[part]
        if y1 < a.shape[0] * .3 or len(xs) < 12 or not rest.any() or w > 288 or h > 243: continue
        foot = a[y1:y1 + max(3, h // 2), x0:x1].reshape(-1, 3); foot = np.median(foot, 0) if len(foot) else np.zeros(3)
        if foot[2] > 105 and foot[0] > .55 * foot[2]: continue      # pale wax: a candle
        glow = deep[part][rest].mean(); tongues = max(int((np.diff(np.pad(r, 1).astype(int)) == 1).sum()) for r in hot[y0:y1, x0:x1])
        if h >= 14 and w >= 12 and tongues >= 3 and glow > .5: big.append([int(v * z) for v in (x0, y0, x1, y1)])
    rim = (R > 140) & (R - B > 55) & (B < .5 * R) & ~bright; n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(bright.astype(np.uint8), np.ones((5, 5), np.uint8)))
    for i in range(1, n):      # far away: a few bright pixels with orange right beside them and nothing like it around
        x, y, w, h, _ = st[i]; q = int((bright & (lab == i))[y:y + h, x:x + w].sum())
        if q < 8 or y < a.shape[0] * .3 or not 7 < h < 40 or not .4 * h < w < 50: continue
        e = 14; far = np.s_[max(0, y - e):y + h + e, max(0, x - e):x + w + e]; around = rim[far].sum() + bright[far].sum(); here = np.s_[max(0, y - 2):y + h + 2, max(0, x - 2):x + w + 2]; close = rim[here].sum() + bright[here].sum(); foot = np.median(a[y + h:y + h + max(3, h // 2), x:x + w].reshape(-1, 3), 0) if y + h < a.shape[0] else np.zeros(3)
        if rim[here].sum() > .15 * q and around - close < .15 * close and not (foot[2] > 105 and foot[0] > .55 * foot[2]): small.append(((x + w / 2) * z, (y + h / 2) * z))
    return big, small


def suggest(room, notes=None):
    """First guesses at regions, as they would be written in scene.json. Always to be looked at, never trusted."""
    im = room.base; H, W = im.shape[:2]; f = im.astype(np.float32); o = []; fr = lambda x0, y0, x1, y1: [round(float(v), 3) for p in (room.frac(x0, y0), room.frac(x1, y1)) for v in p]
    room.scene['ids']['?'] = {'id': '?', 'type': 'object', 'box': [0, 0, 1, 1]}; room._m.pop('?', None);
    k = 4; a = cv2.resize(im, (W // k, H // k), interpolation=cv2.INTER_AREA).astype(np.float32)
    core = ((a[..., 2] > 200) & (a[..., 1] > 110) & ((a[..., 2] - a[..., 0] > 40) | (a.min(2) > 225))).astype(np.uint8); warm = ((a[..., 2] > 150) & (a[..., 2] - a[..., 0] > 55)).astype(np.uint8); z = max(3, H // k // 45) | 1; n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.morphologyEx(core, cv2.MORPH_CLOSE, np.ones((z, z), np.uint8))); fires = []
    m_, shape, t_, _ = cv2.connectedComponentsWithStats((np.minimum(a[..., 2], a[..., 1] * 1.22) > 226).astype(np.uint8)); solid = [0.] * m_
    for i in range(1, m_):
        if t_[i][4] > .001 * core.size: c = max(cv2.findContours((shape == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea); solid[i] = cv2.contourArea(c) / max(1., cv2.contourArea(cv2.convexHull(c)))
    for i in sorted(range(1, n), key=lambda i: -st[i][4]):      # flames: hot in the middle, orange at the rim, and ragged. A lampshade or a lit window has a smooth outline
        x, y, w, h, ar = st[i]
        if ar < .0004 * core.size or h < .45 * w or y + h < H / k * .3 or max(w, h) > .5 * H / k: continue
        me = (lab == i).astype(np.uint8); c = max(cv2.findContours(me, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea); ragged = cv2.contourArea(c) / max(1., cv2.contourArea(cv2.convexHull(c))); rim = (cv2.dilate(me, np.ones((z, z), np.uint8)) - me) > 0; spread = float(a[..., 0][me > 0].std()); heat = np.minimum(a[..., 2], a[..., 1] * 1.22)[me > 0]
        q = np.bincount(shape[me > 0], minlength=len(solid)); q[0] = 0; big = int(q.argmax())
        if q[big] > .4 * q.sum() > 0 and solid[big] > .93: continue      # a lampshade: the bright shape has a smooth outline, also in front of something orange
        if (heat > 214).mean() < .17: continue      # orange cloth and lit stone are warm, but nowhere as bright as flame
        if warm[rim].mean() > (.2 if spread < 25 else .1) and (ragged < .86 and spread > 14 or spread > 25 and ar > .002 * core.size): ys, xs = np.nonzero(me); q = heat > 214; fires.append([int(np.percentile(xs[q], 1)) - 1, int(np.percentile(ys[q], 1)) - 1, int(np.percentile(xs[q], 99)) + 2, int(np.percentile(ys[q], 99)) + 2])      # as large as its bright part, not the lit stone it touches
    can = burning(room, '?'); fires = [q for q in fires if not any(q[0] * k - 4 < x < q[2] * k + 4 and q[1] * k - 4 < y < q[3] * k for x, y, _ in can) or q[3] - q[1] > .09 * H / k]      # a candle and its wax are not a hearth
    fires = join(fires, W / k, H / k); big, small = firebox(im, W, H); hit = lambda p, q: p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3]; big = [[v / k for v in q] for q in big]; fires += [q for q in big if not any(hit(q, p) for p in fires)]
    small = [(x, y) for x, y in small if not any(hit((x / k - 8, y / k - 8, x / k + 8, y / k + 8), q) for q in fires) and not any(abs(x - c[0]) < 2 * c[2] and abs(y - c[1]) < 2 * c[2] for c in can)]
    if notes is not None: notes += ['There may be a small fire near [{:.3f}, {:.3f}]. If you see one there, draw its box by hand.'.format(*room.frac(x, y)) for x, y in small[:3]]
    for x0, y0, x1, y1 in sorted((q for q in fires if q[3] - q[1] > .05 * H / k or q in big), key=lambda q: -(q[2] - q[0]) * (q[3] - q[1]))[:4]:
        w, h = x1 - x0, y1 - y0; o.append({'id': 'fire' + (str(len(o) + 1) if o else ''), 'type': 'fire', 'box': fr(max(0, x0 - w * .15) * k, max(0, y0 - h * .4) * k, min(W, (x1 + w * .15) * k), min(H, (y1 + h * .1) * k))})
    near = lambda x, y: any(q[0] * k - .8 * (q[2] - q[0]) * k < x < q[2] * k + .8 * (q[2] - q[0]) * k and q[1] * k - (q[3] - q[1]) * k < y < q[3] * k + .8 * (q[3] - q[1]) * k for q in fires)
    L = cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32); e = np.abs(cv2.Laplacian(cv2.GaussianBlur(L[..., 0], (0, 0), 1.5), -1)); cool = (L[..., 2] < 134) & (e < 2.2); cool[int(H / k * .7):] = False; cool = cv2.morphologyEx(cool.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(cool); st = [[*map(int, q), L[lab == i].mean(0)] for i, q in enumerate(st) if i and q[4] > .002 * cool.size and q[1] < H / k * .45]; i = 0
    while i < len(st):      # the panes of one window
        p = st[i]; j = next((j for j in range(i) if max(p[0], st[j][0]) - min(p[0] + p[2], st[j][0] + st[j][2]) < .025 * W / k and max(p[1], st[j][1]) - min(p[1] + p[3], st[j][1] + st[j][3]) < .025 * W / k and np.abs(p[5] - st[j][5]).max() < 34 and min(p[5][0], st[j][5][0]) > 70), None)
        if j is None: i += 1; continue
        q = st[j]; x, y = min(p[0], q[0]), min(p[1], q[1]); st[j] = [x, y, max(p[0] + p[2], q[0] + q[2]) - x, max(p[1] + p[3], q[1] + q[3]) - y, p[4] + q[4], (p[5] * p[4] + q[5] * q[4]) / (p[4] + q[4])]; st.pop(i); i = 0
    c = [i for i in range(len(st)) if st[i][4] > .012 * cool.size]
    for i in sorted(c, key=lambda i: -st[i][4])[:4]:
        x, y, w, h, ar, _ = st[i]
        if ar > .45 * w * h and ar < .5 * cool.size: o.append({'id': f'sky{sum(q["type"] == "sky" for q in o) + 1}', 'type': 'sky', 'box': fr(x * k, y * k, (x + w) * k, (y + h) * k), 'show': ['snow'], 'notes': 'only if this is a window or open sky'})
    b = [q for q in blobs(room, '?', 22 * H / 1080, 55) if not near(q[0], q[1])]; can = [q for q in can if not near(q[0], q[1])]; P = np.array([[q[0], q[1]] for q in b]) if b else np.zeros((0, 2)); m = np.zeros((H // 8, W // 8), np.uint8)
    for x, y in P: cv2.circle(m, (int(x / 8), int(y / 8)), max(3, W // 8 // 34), 255, -1)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    for i in range(1, n):
        q = [p for p, (x, y) in zip(b, P) if lab[min(H // 8 - 1, int(y / 8)), min(W // 8 - 1, int(x / 8))] == i]
        if len(q) >= 9 and st[i][2] * st[i][3] < .28 * m.size and np.median([p[3].max() for p in q]) > 150:
            x, y, w, h, _ = st[i]; box_ = sum(p[5].mean() for p in q) / len(q) > .84
            if not box_ and np.median([dark_around(room, p) for p in q]) > .6: continue      # pale book spines and patterns: a light stands out from the dark around it
            o.append({'id': f'{"windows" if box_ else "lights"}{i}', 'type': 'skyline' if box_ else 'lights', 'box': fr(x * 8, y * 8, (x + w) * 8, (y + h) * 8), 'notes': f'{len(q)} small bright spots'})
    for g_ in o:
        if g_['type'] == 'skyline': can = [q for q in can if not (g_['box'][0] <= room.frac(q[0], q[1])[0] <= g_['box'][2] and g_['box'][1] <= room.frac(q[0], q[1])[1] <= g_['box'][3])]      # lit windows far away are upright and bright too
    if 0 < len(can) <= 24: o.append({'id': 'candles', 'type': 'candles', 'points': [[round(float(v), 4) for v in room.frac(q[0], q[1])] for q in can], 'notes': f'{len(can)} small upright flames'})
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); z = cv2.resize(g, (W // 2, H // 2), interpolation=cv2.INTER_AREA); ed = cv2.dilate(cv2.Canny(z, 14, 46), np.ones((3, 3), np.uint8)); got = []
    for c in cv2.findContours(255 - ed, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]:
        ar = cv2.contourArea(c); p = cv2.approxPolyDP(c, .03 * cv2.arcLength(c, True), True)
        if len(p) == 4 and .008 < ar / z.size < .2 and cv2.isContourConvex(p):
            q = p.reshape(-1, 2) * 2.; x0, y0 = q.min(0); x1, y1 = q.max(0); inside = im[int(y0 + (y1 - y0) * .2):int(y1 - (y1 - y0) * .2), int(x0 + (x1 - x0) * .2):int(x1 - (x1 - x0) * .2)]
            if inside.std() < 14 and 1 < (x1 - x0) / (y1 - y0) < 3.2: q = q[np.argsort(q[:, 1])]; t, d = q[:2][np.argsort(q[:2, 0])], q[2:][np.argsort(q[2:, 0])]; got.append((ar, [t[0], t[1], d[1], d[0]]))
    for ar, q in sorted(got, key=lambda v: -v[0])[:3]: o.append({'id': f'flat{sum(v["type"] == "screen" for v in o) + 1}', 'type': 'screen', 'corners': [[round(float(v), 3) for v in room.frac(*p)] for p in q], 'notes': 'a plain four-sided thing: only if it is a TV, sign or board'})
    def area(g): p = np.array(g.get('corners') or g.get('points') or [g['box'][:2], g['box'][2:]]); return [*p.min(0), *p.max(0)]
    def same(a, b): a, b = area(a), area(b); i = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1])); return i > .7 * ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)
    keep = []
    for g in reversed(o):      # the later guess of two for the same thing is the better one
        if not any(same(g, q) for q in keep): keep.append(g)
    def holds(a, b): a, b = area(a), area(b); return a[0] < (b[0] + b[2]) / 2 < a[2] and a[1] < (b[1] + b[3]) / 2 < a[3] and (a[2] - a[0]) * (a[3] - a[1]) > 2 * (b[2] - b[0]) * (b[3] - b[1])
    wall = [g for g in keep if g['type'] == 'sky' and any(q is not g and q['type'] in ('sky', 'screen') and holds(g, q) for q in keep)]      # a sky with a window or a TV in it is a wall
    def inside(a, b): a, b = area(a), area(b); return all(b[i] - .012 < a[i] for i in (0, 1)) and all(a[i] < b[i] + .012 for i in (2, 3))
    wall = [g for g in wall if not any(q['type'] == 'screen' and inside(q, g) and area(q)[2] - area(q)[0] > .7 * (area(g)[2] - area(g)[0]) for q in keep)] + [g for g in keep if g['type'] == 'sky' and any(q['type'] == 'screen' and inside(g, q) for q in keep)]      # and a sky inside a TV is the dark TV
    return [g for g in keep[::-1] if not any(g is w for w in wall)]
