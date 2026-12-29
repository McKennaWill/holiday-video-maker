"""The room picture at the video's size, and the shape of every region on it. Colours are blue, green, red."""
import os, zlib
import cv2, numpy as np
from .scene import SceneError

sm = lambda x: (lambda c: c * c * (3 - 2 * c))(np.clip(x, 0., 1.))
def seed(*k): return zlib.crc32('|'.join(map(str, k)).encode())
def rng(*k): return np.random.default_rng(seed(*k))


def read(path, what='picture'):
    try: d = np.fromfile(path, np.uint8)
    except OSError: raise SceneError(f'The {what} "{os.path.basename(path)}" could not be opened.')
    im = cv2.imdecode(d, cv2.IMREAD_UNCHANGED | cv2.IMREAD_IGNORE_ORIENTATION if str(path).lower().endswith('.png') else cv2.IMREAD_COLOR) if len(d) else None
    if im is None: raise SceneError(f'The {what} "{os.path.basename(path)}" is not a picture this program can read. Save it as PNG or JPG (an iPhone HEIC photo must be exported as JPG first).')
    if im.dtype == np.uint16: im = (im >> 8).astype(np.uint8)
    if im.ndim == 2: im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
    return im


def write(path, im):
    ok, d = cv2.imencode(os.path.splitext(path)[1], im)
    if not ok: raise SceneError(f'Could not write {path}.')
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True); d.tofile(path)


def flicker(t, T, key, fast=1.):
    """A smooth restless wave around 0, about -1 to 1, that comes back to its start after T seconds."""
    r = _waves.get((T, key, fast))
    if r is None:
        q = rng('flicker', key); f = np.maximum(1, np.round(np.array([.13, .31, .74, 1.7, 3.1]) * fast * q.uniform(.75, 1.3, 5) * T)); r = _waves[(T, key, fast)] = (2 * np.pi * f / T, q.uniform(0, 6.28, 5), np.array([.3, .3, .25, .18, .12]))
    return float((np.sin(r[0] * t + r[1]) * r[2]).sum())
_waves = {}


class Room:
    """base is the picture filling the whole frame. pt() turns a place on the picture into pixels."""
    def __init__(s, scene, size=None):
        s.scene = scene; s.W, s.H = size or scene['size']; im = read(os.path.join(scene['folder'], scene['picture']))[..., :3]; h, w = im.shape[:2]; s.source = (w, h)
        k = max(s.W / w, s.H / h); s.kx, s.ky = w * k, h * k; s.ox, s.oy = (s.kx - s.W) / 2, (s.ky - s.H) / 2      # fill the frame, trim the extra evenly
        M = np.float32([[k, 0, -s.ox + (k - 1) / 2], [0, k, -s.oy + (k - 1) / 2]])
        if k < 1: im = cv2.resize(im, (round(s.kx), round(s.ky)), interpolation=cv2.INTER_AREA); M = np.float32([[1, 0, -s.ox], [0, 1, -s.oy]])
        s.base = cv2.warpAffine(im, M, (s.W, s.H), flags=cv2.INTER_LANCZOS4 if k > 1.02 else cv2.INTER_LINEAR if abs(k - 1) > .001 else cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE)
        if k > 1.3: b = cv2.GaussianBlur(s.base, (0, 0), k * .8); s.base = cv2.addWeighted(s.base, 1.35, b, -.35, 0)      # an enlarged picture looks soft on a TV
        s.trim = (s.ox / s.kx, s.oy / s.ky); s._m = {}
        a = cv2.resize(s.base, (64, 36), interpolation=cv2.INTER_AREA).astype(np.float32); s.ambient = cv2.GaussianBlur(a, (0, 0), 2.2) / 255      # soft map of the light in the room

    def pt(s, p): return np.array([p[0] * s.kx - s.ox, p[1] * s.ky - s.oy])
    def frac(s, x, y): return (x + s.ox) / s.kx, (y + s.oy) / s.ky
    def shape(s, g):
        """The region's outlines in pixels."""
        P = [s.pt(p) for p in ([])]
        if 'polygons' in g: P = [np.array([s.pt(p) for p in q]) for q in g['polygons']]
        elif 'polygon' in g: P = [np.array([s.pt(p) for p in g['polygon']])]
        elif 'corners' in g: P = [np.array([s.pt(p) for p in g['corners']])]
        elif 'box' in g: a, b, c, d = g['box']; P = [np.array([s.pt(p) for p in ((a, b), (c, b), (c, d), (a, d))])]
        return P

    def _paint(s, polys): 
        m = np.zeros((s.H, s.W), np.uint8)
        for p in polys: cv2.fillPoly(m, [np.round(p * 16).astype(np.int32)], 255, cv2.LINE_AA, 4)
        return m

    def full(s, i):
        """Mask of region i over the whole frame, 0 to 255, with everything in front of it cut out."""
        if i in s._m: return s._m[i]
        g = s.scene['ids'][i]; P = s.shape(g); m = s._paint(P) if P else np.full((s.H, s.W), 255, np.uint8); soft = g.get('soft', .0006 if g['type'] != 'steam' else .004) * s.H
        for f in g.get('front', []):
            if isinstance(f, str): n = s._paint(s.shape(s.scene['ids'][f]))
            elif len(f) == 4 and not isinstance(f[0], (list, tuple)): n = s._paint(s.shape({'box': f}))
            else: n = s._paint(s.shape({'polygon': f}))
            m = cv2.min(m, 255 - n)
        if g['type'] == 'sky' and g.get('auto_front', True): m = cv2.min(m, s._open_sky(m))
        if soft > .3: m = cv2.GaussianBlur(m, (0, 0), soft)
        s._m[i] = m; return m

    def _open_sky(s, m):
        """Inside the sky's outline, only what looks like sky: smooth, and reached from the top without crossing an edge. Branches, bars and roofs stay in front."""
        x0, y0, x1, y1 = bounds(m); k = min(1., 900 / max(x1 - x0, y1 - y0)); w, h = max(8, int((x1 - x0) * k)), max(8, int((y1 - y0) * k)); a = cv2.resize(s.base[y0:y1, x0:x1], (w, h), interpolation=cv2.INTER_AREA); q = cv2.resize(m[y0:y1, x0:x1], (w, h), interpolation=cv2.INTER_AREA) > 128
        L = cv2.cvtColor(a, cv2.COLOR_BGR2LAB).astype(np.float32); n = max(5, h // 14) | 1; sky = np.zeros((h, w, 3), np.float32); last = None
        for y in range(0, h, n):      # the sky's own colour, band by band: what is common there and close to the band above
            b = L[y:y + n][q[y:y + n]]
            if len(b) > 8:
                if last is not None: d = np.abs(b - last).sum(1); near = b[d < 34]; c = np.median(near, 0) if len(near) > 8 else last
                else: c = np.median(b, 0)
                last = c if last is None else last * .3 + c * .7
            if last is not None: sky[y:y + n] = last
        sky = cv2.GaussianBlur(sky, (0, 0), n * .7); d = np.abs(L - sky) @ np.float32([1, 1.2, 1.2]); lim = float(np.clip(13 + 4.5 * np.median(d[q]), 15, 44)); ok = np.where(q, np.clip((lim - d) / (lim * .35), 0, 1), 0).astype(np.float32)
        z = np.ones((max(3, h // 80),) * 2, np.uint8); ok = np.minimum(ok, cv2.dilate(cv2.morphologyEx(ok, cv2.MORPH_OPEN, z), np.ones((3, 3), np.uint8))); n, lab, st, _ = cv2.connectedComponentsWithStats((ok > .3).astype(np.uint8)); small = [k for k in range(1, n) if st[k][3] < h * .035 or st[k][4] < h * w * .0006]; ok[np.isin(lab, small)] = 0      # slivers along an edge are not sky
        n, lab, st, _ = cv2.connectedComponentsWithStats(((ok < .5) & q).astype(np.uint8))      # the moon and the sun are sky too: bright, round and whole
        for k in range(1, n):
            x, y, c, r, ar = st[k]; here = lab[y:y + r, x:x + c] == k; hull = cv2.convexHull(cv2.findNonZero(here.astype(np.uint8)))
            if min(c, r) > .04 * h and max(c, r) < .5 * h and .8 < c / r < 1.25 and cv2.contourArea(hull) > .7 * c * r and ar > .85 * cv2.contourArea(hull) and np.median(L[y:y + r, x:x + c, 0][here]) > np.median(sky[y:y + r, x:x + c, 0][here]) + 18: cv2.fillConvexPoly(ok, hull + [x, y], 1.); cv2.polylines(ok, [hull + [x, y]], True, 1., 5)
        if ok[q].mean() < .25: return m      # not a plain sky: trust the outline
        o = np.zeros_like(m); o[y0:y1, x0:x1] = np.clip(cv2.resize(ok, (x1 - x0, y1 - y0), interpolation=cv2.INTER_CUBIC) * 255, 0, 255).astype(np.uint8); return o

    def roi(s, i, pad=0):
        """Bounding box and mask of a region."""
        m = s.full(i); x0, y0, x1, y1 = bounds(m); x0, y0, x1, y1 = max(0, x0 - pad), max(0, y0 - pad), min(s.W, x1 + pad), min(s.H, y1 + pad); return (x0, y0, x1, y1), m[y0:y1, x0:x1]

    def near(s, x, y, r=.05):
        """Average light around a place, blue green red from 0 to 1."""
        h, w = s.ambient.shape[:2]; i, j = int(np.clip(y / s.H * h, 0, h - 1)), int(np.clip(x / s.W * w, 0, w - 1)); return s.ambient[max(0, i - 2):i + 3, max(0, j - 2):j + 3].mean((0, 1))


def warp(im, x, y, border=cv2.BORDER_CONSTANT):
    """Moves the dots of a picture. OpenCV only takes float32 maps, and one 64-bit number in a sum makes a map float64, so every move goes through here."""
    return cv2.remap(im, np.asarray(x, np.float32), np.asarray(y, np.float32), cv2.INTER_LINEAR, borderMode=border)


def bounds(m):
    ys, xs = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
    return (int(xs[0]), int(ys[0]), int(xs[-1]) + 1, int(ys[-1]) + 1) if len(ys) else (0, 0, 2, 2)


def clip(x0, y0, x1, y1, W, H): return max(0, int(x0)), max(0, int(y0)), min(W, int(x1)), min(H, int(y1))


def screen(im, light, x0, y0):
    """Adds light (blue, green, red picture) at a corner. Bright places never burn out."""
    h, w = light.shape[:2]; a, b, c, d = clip(x0, y0, x0 + w, y0 + h, im.shape[1], im.shape[0])
    if a >= c or b >= d: return
    q = im[b:d, a:c]; l = light[b - y0:d - y0, a - x0:c - x0]; l = l if l.dtype == np.uint8 else np.clip(l, 0, 255).astype(np.uint8)
    im[b:d, a:c] = cv2.add(q, cv2.multiply(255 - q, l, scale=1 / 255.))


def paste(im, col, al, x0, y0):
    """Lays a picture with transparency (0 to 1, one channel) at a corner."""
    h, w = al.shape[:2]; a, b, c, d = clip(x0, y0, x0 + w, y0 + h, im.shape[1], im.shape[0])
    if a >= c or b >= d: return
    q = im[b:d, a:c]; m = al[b - y0:d - y0, a - x0:c - x0]; k = col[b - y0:d - y0, a - x0:c - x0] if col.ndim == 3 else np.broadcast_to(np.float32(col), m.shape + (3,)); m = cv2.merge([m] * 3).astype(np.float32)
    im[b:d, a:c] = np.clip(q * (1 - m) + k * m + .5, 0, 255).astype(np.uint8)
