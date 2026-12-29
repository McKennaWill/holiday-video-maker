"""Pictures for placing things: a grid, the regions as the program sees them, and first guesses."""
import json, os
import cv2, numpy as np
from .effects import blobs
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


def suggest(room):
    """First guesses at regions, as they would be written in scene.json. Always to be looked at, never trusted."""
    im = room.base; H, W = im.shape[:2]; f = im.astype(np.float32); o = []; fr = lambda x0, y0, x1, y1: [round(float(v), 3) for p in (room.frac(x0, y0), room.frac(x1, y1)) for v in p]
    k = 4; a = cv2.resize(im, (W // k, H // k), interpolation=cv2.INTER_AREA).astype(np.float32); hot = ((a[..., 2] > 205) & (a[..., 2] - a[..., 0] > 85) & (a[..., 1] > 70)).astype(np.uint8); white = (a.min(2) > 120) & (a[..., 2] > 225) & (a[..., 2] - a[..., 0] > 8) & (cv2.dilate(hot, np.ones((25, 25), np.uint8)) > 0); hot = hot | white.astype(np.uint8); raw = hot; hot = cv2.morphologyEx(hot, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(hot)
    for i in sorted(range(1, n), key=lambda i: -st[i][4])[:3]:
        x, y, w, h, ar = st[i]
        hull = cv2.convexHull(cv2.findContours((lab == i).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0][0])
        if ar > .0016 * hot.size and ar > .93 * cv2.contourArea(hull): continue      # flames are ragged; a lamp shade, a candle's glow and a shine on the floor are not
        if ar > .0016 * hot.size and raw[lab == i].mean() > .7 and h > .3 * w and y + h > H / k * .4: px, py = w * .35, h * .45; o.append({'id': 'fire' + (str(len(o) + 1) if o else ''), 'type': 'fire', 'box': fr(max(0, x - px) * k, max(0, y - py) * k, min(W, (x + w + px) * k), min(H, (y + h + h * .1) * k))})
    L = cv2.cvtColor(np.clip(a, 0, 255).astype(np.uint8), cv2.COLOR_BGR2LAB).astype(np.float32); e = np.abs(cv2.Laplacian(cv2.GaussianBlur(L[..., 0], (0, 0), 1.5), -1)); cool = (L[..., 2] < 134) & (e < 2.2); cool[int(H / k * .7):] = False; cool = cv2.morphologyEx(cool.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8)); n, lab, st, _ = cv2.connectedComponentsWithStats(cool); c = [i for i in range(1, n) if st[i][4] > .012 * cool.size and st[i][1] < H / k * .45]
    wall = max((st[i][4] for i in c), default=0)
    for i in sorted(c, key=lambda i: -st[i][4])[:4]:
        x, y, w, h, ar = st[i]
        if ar > .45 * w * h and ar < .5 * cool.size: o.append({'id': f'sky{sum(q["type"] == "sky" for q in o) + 1}', 'type': 'sky', 'box': fr(x * k, y * k, (x + w) * k, (y + h) * k), 'show': ['snow'], 'notes': 'only if this is a window or open sky'})
    room.scene['ids']['?'] = {'id': '?', 'type': 'object', 'box': [0, 0, 1, 1]}; room._m.pop('?', None); b = blobs(room, '?', 22 * H / 1080, 55); P = np.array([[q[0], q[1]] for q in b]) if b else np.zeros((0, 2)); m = np.zeros((H // 8, W // 8), np.uint8)
    for x, y in P: cv2.circle(m, (int(x / 8), int(y / 8)), max(3, W // 8 // 34), 255, -1)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    for i in range(1, n):
        q = [p for p, (x, y) in zip(b, P) if lab[min(H // 8 - 1, int(y / 8)), min(W // 8 - 1, int(x / 8))] == i]
        if len(q) >= 9: x, y, w, h, _ = st[i]; box_ = sum(p[5].mean() for p in q) / len(q) > .84; o.append({'id': f'{"windows" if box_ else "lights"}{i}', 'type': 'skyline' if box_ else 'lights', 'box': fr(x * 8, y * 8, (x + w) * 8, (y + h) * 8), 'notes': f'{len(q)} small bright spots'})
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); z = cv2.resize(g, (W // 2, H // 2), interpolation=cv2.INTER_AREA); ed = cv2.dilate(cv2.Canny(z, 14, 46), np.ones((3, 3), np.uint8)); got = []
    for c in cv2.findContours(255 - ed, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]:
        ar = cv2.contourArea(c); p = cv2.approxPolyDP(c, .03 * cv2.arcLength(c, True), True)
        if len(p) == 4 and .008 < ar / z.size < .2 and cv2.isContourConvex(p):
            q = p.reshape(-1, 2) * 2.; x0, y0 = q.min(0); x1, y1 = q.max(0); inside = im[int(y0 + (y1 - y0) * .2):int(y1 - (y1 - y0) * .2), int(x0 + (x1 - x0) * .2):int(x1 - (x1 - x0) * .2)]
            if inside.std() < 14 and 1 < (x1 - x0) / (y1 - y0) < 3.2: q = q[np.argsort(q[:, 1])]; t, d = q[:2][np.argsort(q[:2, 0])], q[2:][np.argsort(q[2:, 0])]; got.append((ar, [t[0], t[1], d[1], d[0]]))
    for ar, q in sorted(got, key=lambda v: -v[0])[:3]: o.append({'id': f'flat{sum(v["type"] == "screen" for v in o) + 1}', 'type': 'screen', 'corners': [[round(float(v), 3) for v in room.frac(*p)] for p in q], 'notes': 'a plain four-sided thing: only if it is a TV, sign or board'})
    def area(g): p = np.array(g.get('corners') or [g['box'][:2], g['box'][2:]]); return [*p.min(0), *p.max(0)]
    def same(a, b): a, b = area(a), area(b); i = max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1])); return i > .7 * ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - i)
    keep = []
    for g in reversed(o):      # the later guess of two for the same thing is the better one
        if not any(same(g, q) for q in keep): keep.append(g)
    def holds(a, b): a, b = area(a), area(b); return a[0] < (b[0] + b[2]) / 2 < a[2] and a[1] < (b[1] + b[3]) / 2 < a[3] and (a[2] - a[0]) * (a[3] - a[1]) > 2 * (b[2] - b[0]) * (b[3] - b[1])
    wall = [g for g in keep if g['type'] == 'sky' and any(q is not g and q['type'] in ('sky', 'screen') and holds(g, q) for q in keep)]      # a sky with a window or a TV in it is a wall
    return [g for g in keep[::-1] if not any(g is w for w in wall)]
