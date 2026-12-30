"""Surprises made from cutouts: they breathe, blink, twitch an ear, and stay behind what stands in front of them."""
import os
import cv2, numpy as np
from .picture import bounds, clip, flicker, paste, read, rng, sm, warp
from .scene import SceneError

SIZE = {'peek': .2, 'sit': .2, 'lie': .14, 'wave': .22, 'walk': .2, 'fly': .16, 'giant': .8}      # height as a share of the picture's, when nobody says
_art = {}


def art(scene, c):
    """The cutout, trimmed to what can be seen: colour, transparency, and where its own marks (eyes, ears) are now."""
    k = os.path.join(scene['folder'], c['file'])
    if k in _art: im, box = _art[k]
    else:
        im = read(k, 'cutout')
        if im.shape[2] < 4 or im[..., 3].min() > 250: raise SceneError(f'The cutout "{c["file"]}" has no see-through background, so a square would show. Run: holiday.py cutout {c["file"]}')
        x0, y0, x1, y1 = bounds((im[..., 3] > 12).astype(np.uint8)); H, W = im.shape[:2]; solid = np.flatnonzero((im[..., 3] > 128).sum(1) > max(1, .012 * (x1 - x0))); y1 = min(y1, int(solid[-1]) + 1) if len(solid) else y1      # it stands on its paws, not on the faint haze a cut leaves under them
        im = im[y0:y1, x0:x1].copy(); n = max(2, (y1 - y0) // 8); g = np.linspace(0, 1, n)[:, None] ** .5; q = im[-n:, :, 3].astype(np.float32); im[-n:, :, 3] = (q * (1 - g) + np.clip((q - 70) / 150, 0, 1) * 255 * g).astype(np.uint8); box = (x0 / W, y0 / H, (x1 - x0) / W, (y1 - y0) / H); _art[k] = im, box
    f = lambda p: [(p[0] - box[0]) / box[2], (p[1] - box[1]) / box[3]] + ([p[2] / box[3]] if len(p) > 2 else [])
    return im, {k: [f(p) for p in c[k]] for k in ('eyes', 'ears', 'arm', 'tail') if c.get(k)}


def flat_edges(im, kind='pet'):
    """Which sides of a cutout are cut straight off, as when a photo ends at the chest. Paws and feet are rounded, so they get wider just above the floor; a cut is as wide there as at the edge. A box or a toy may have a flat bottom."""
    a = im[..., 3] > 128; h, w = a.shape; o = []; k = max(2, h // 25); j = max(2, w // 25)
    for n, e, up, l in (('bottom', a[-max(1, h // 120)], a[-k], w), ('left', a[:, 0], a[:, j - 1], h), ('right', a[:, -1], a[:, -j], h), ('top', a[0], a[k - 1], w)):
        if e.sum() > (.30 if n == 'bottom' else .22) * l and e.sum() > .8 * up.sum() and not (n == 'bottom' and kind != 'pet'): o.append(n)
    return o


class Sprite:
    def __init__(s, room, scene, e, fires=()):
        s.room, s.e, s.fires, s.T = room, e, fires, scene['loop']; c = scene['cuts'][e['who']]; s.c = c; im, s.mark = art(scene, c); d = s.do = e['do']; s.sounds = []; H, W = room.H, room.W; s.stay = e.get('stay', False)
        size = e.get('size', c.get('size', SIZE[d]) if d != 'giant' else None); s.region = room.roi(e['where']) if e.get('where') else None
        if size is None: size = 1.05 * (s.region[0][3] - s.region[0][1]) / room.ky if s.region else SIZE['giant']
        if d == 'giant' and s.region and e.get('side', 'bottom') in ('top', 'bottom'): size = min(size, .9 * (s.region[0][2] - s.region[0][0]) * im.shape[0] / im.shape[1] / room.ky)      # a wide one, such as a fish, fits between the sides of the window
        s.h = max(8, size * room.ky); s.w = s.h * im.shape[1] / im.shape[0]
        flip = e.get('flip', False); way = c.get('faces')
        if d in ('walk', 'fly') and 'flip' not in e and way in ('left', 'right'): flip = (e['to'][0] > e['from'][0]) != (way == 'right')
        s.flip = flip; w, h = max(4, round(s.w)), max(4, round(s.h)); s.w, s.h = w, h
        a = im[..., 3:].astype(np.float32) / 255; p = np.dstack([im[..., :3] * a, a * 255]); z = h / im.shape[0]; p = cv2.resize(p, (w, h), interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_CUBIC); s.enlarged = z
        if flip: p = p[:, ::-1].copy(); s.mark = {k: [[1 - q[0]] + q[1:] for q in v] for k, v in s.mark.items()}
        s.p = np.clip(p, 0, 255).astype(np.float32); s.r = rng('sprite', e['who'], round(e['start'], 2)); s.pad = int(h * .16) + 4; s.p = cv2.copyMakeBorder(s.p, s.pad, s.pad, s.pad, s.pad, cv2.BORDER_CONSTANT); s.yy, s.xx = np.mgrid[:s.p.shape[0], :s.p.shape[1]].astype(np.float32); s.edges = flat_edges(im, c.get('kind', 'pet'))
        s.hide = None; b = e.get('behind')
        if b: s.hide = room.full(b)
        s.side = e.get('side', 'bottom' if d == 'giant' else 'top'); s.edge = None
        if d == 'peek': s.place_peek(b, e)
        if d == 'giant': s.place_giant(e)
        # light: as bright and as warm as the room around it
        x, y = s.where(e['start'] + e['long'] / 2)[:2]; A = room.near(x, y - (s.h * .4 if d != 'giant' else 0)); lum = float(A @ [.11, .59, .3]); k = e.get('light', 1.) * float(np.clip(.64 + .72 * lum, .64, 1.06)); c = np.clip(1 + .5 * (A / max(.02, lum) - 1), .88, 1.12); c[1] = min(c[1], (c[0] + c[2]) / 2 + .015); s.tint = k * c / float(c @ [.11, .59, .3])      # a hint of the room's colour, and never green: a white rabbit on a lawn stays white
        s.blinks = s.moments(3.2, 6.5, .9); s.twitch = s.moments(5, 11, 1.4)

    def moments(s, lo, hi, first):
        o, t, end = [], s.e['start'] + first, s.e['end'] - .5
        while t < end: o.append(t); t += s.r.uniform(lo, hi)
        return o

    # ---- where it is
    def place_peek(s, b, e):
        m = s.hide; x0, y0, x1, y1 = bounds(m); s.obj = (x0, y0, x1, y1); on = m > 128; s.sh = e.get('show', .55 if s.side in ('top', 'bottom') else .66)
        if s.side in ('top', 'bottom'):
            x = s.room.pt(e['place'])[0] if 'place' in e else (x0 + x1) / 2; a, c = int(max(x0, x - s.w * .3)), int(min(x1, x + s.w * .3) + 1); q = on[:, a:max(a + 1, c)]; ys = (np.argmax(q, 0) if s.side == 'top' else m.shape[0] - np.argmax(q[::-1], 0))[q.any(0)]
            if not len(ys): raise SceneError(f'The peek at {e["at"]}: "{b}" is not at that place. Move "place" so it is on the edge of "{b}", or choose another "side": top, left, right or bottom.')
            s.edge = float(np.median(ys)); s.ax = x
            s.hide = (np.maximum.accumulate(m, 0) if s.side == 'top' else np.maximum.accumulate(m[::-1], 0)[::-1])
        else:
            y = s.room.pt(e['place'])[1] if 'place' in e else y1 - (y1 - y0) * .1; a, c = int(np.clip(y - s.h * .95, y0, y1 - 2)), int(np.clip(y - s.h * .45, y0 + 1, y1)); q = on[a:max(a + 1, c)]; xs = (np.argmax(q, 1) if s.side == 'left' else m.shape[1] - np.argmax(q[:, ::-1], 1))[q.any(1)]
            if not len(xs): raise SceneError(f'The peek at {e["at"]}: "{b}" is not at that height. Move "place" so it is on the edge of "{b}", or choose another "side": top, left, right or bottom.')
            s.edge = float(np.median(xs)); s.ay = y; s.hide = np.maximum.accumulate(m, 1) if s.side == 'left' else np.maximum.accumulate(m[:, ::-1], 1)[:, ::-1]
    def place_giant(s, e):
        s.box = s.region[0] if s.region else (0, 0, s.room.W, s.room.H); x0, y0, x1, y1 = s.box; s.ax = s.room.pt(e['place'])[0] if 'place' in e else (x0 + x1) / 2; s.ay = s.room.pt(e['place'])[1] if 'place' in e else y1
        whole = s.region and s.w > 1.2 * s.h and 'bottom' not in s.edges; s.rise = 1 + .35 * max(0., (y1 - y0) / s.h - 1) if whole else .82      # a whole wide one swims up into the sky, others stand behind the sill
        if s.region and s.side in ('top', 'bottom'): s.ax = float(np.clip(s.ax, min(x0 + s.w * .54, (x0 + x1) / 2), max(x1 - s.w * .54, (x0 + x1) / 2)))

    def where(s, t):
        """Feet (middle of the bottom edge) in pixels, turn in degrees, how visible, stretch."""
        e, d = s.e, s.do; q, L = t - e['start'], e['long']; h, w = s.h, s.w; U = s.room.H / 1080
        if s.stay: x, y = s.room.pt(e['place']); return x, y, 0., 1.
        if d in ('peek', 'giant'):
            sl = 1.5 if d == 'giant' else 1.; up = float(sm(q / (2.3 * sl)) * sm((L - q) / (1.9 * sl))); mid = L * .52      # comes up, ducks for a moment, looks again
            if L >= 11 and d == 'peek': up *= 1 - .62 * float(sm((q - mid + 1.1) / .8) * sm((mid + 1.3 - q) / .9))
            bob = .012 * h * np.sin(q * 1.3) * up; turn = (e.get('tilt', 0) + 4 * np.sin(q * .62 + .5)) * up
            if d == 'giant':
                x0, y0, x1, y1 = s.box; sh = s.rise
                if s.side in ('left', 'right'): z = -1 if s.side == 'left' else 1; x = (x0 if z < 0 else x1) + z * (w * .5 - w * .78 * up); return x, min(s.ay, y1) + h * .06 + bob, turn, 1.
                if s.side == 'top': return s.ax, y0 + h * sh * up + bob, turn, 1.
                return s.ax, y1 + h - h * sh * up + bob, turn, 1.
            if s.side == 'top': return s.ax, s.edge + h - h * s.sh * up + bob + h * .02 * (1 - up), turn, 1.
            if s.side == 'bottom': return s.ax, s.edge + h * s.sh * up + bob, turn, 1.
            z = -1 if s.side == 'left' else 1; return s.edge + z * (w * s.sh * up - w * .5), s.ay + bob * .4, turn + z * 7 * up, 1.
        fade = float(sm(q / 2.4) * sm((L - q) / 2.4))      # slow, so nobody pops in
        if d in ('sit', 'lie', 'wave'): x, y = s.room.pt(e['place']); return x, y, (0. if d != 'wave' or 'arm' in s.mark else 5 * np.sin(q * 3.1) * fade), fade
        a, b = s.room.pt(e['from']), s.room.pt(e['to']); u = q / L
        inside = lambda p: 0 < p[0] < s.room.W and 0 < p[1] < s.room.H
        f = 1.
        if inside(a) and not s.covered(a): f *= float(sm(q / 1.2))
        if inside(b) and not s.covered(b): f *= float(sm((L - q) / 1.2))
        p = a + (b - a) * u
        if d == 'walk': step = q * 2 * np.pi * .85; return p[0], p[1] - abs(np.sin(step)) * h * .022, 1.7 * np.sin(step), f
        return p[0], p[1] + h * .5 + h * .22 * np.sin(q * 1.15) + h * .07 * np.sin(q * 2.7), 5 * np.cos(q * 1.15) + 3 * np.sin(q * .8), f
    def covered(s, p):
        if s.hide is None: return False
        x, y = int(p[0]), int(p[1] - s.h * .4); return 0 <= x < s.room.W and 0 <= y < s.room.H and s.hide[y, x] > 128

    def on(s, t): return s.stay or s.e['start'] < t < s.e['end']

    # ---- how it moves inside its own outline
    def warp(s, t):
        """Where each pixel of the cutout comes from."""
        q = t - s.e['start']; h, w, P = s.h, s.w, s.pad; X, Y = s.xx, s.yy; n = max(1, round(s.T / (4.6 if s.do == 'lie' or s.stay else 3.7))); br = np.sin(2 * np.pi * n * t / s.T); up = np.clip((P + h - Y) / h, 0, 1.2); body = np.exp(-((up - .38) / .3) ** 2)
        amp = .016 if s.do in ('lie',) or s.stay else .011; Y = Y + amp * h * br * np.clip(up, 0, 1) ** 1.3 * .8; X = X + (X - P - w / 2) * (-.013 * br * body)
        if s.do in ('peek', 'giant', 'sit', 'wave') or s.stay: X = X + .012 * h * np.sin(2 * np.pi * max(1, round(s.T / 7.3)) * t / s.T) * np.clip(up - .45, 0, 1)      # the head drifts a little
        for i, (cx, cy, r) in enumerate(s.mark.get('eyes', [])):
            k = max((float(sm((t - b) / .16) * sm((b + .56 - t) / .26)) for b in s.blinks if 0 < t - b < .56), default=0.)
            if k > 0:
                x, y, r = P + cx * w, P + cy * h, r * h * 1.25; dx, dy = (X - x) / (r * 1.25), (Y - y) / r; inn = np.clip((1.12 - np.hypot(dx, dy)) * 6, 0, 1); lid = np.clip((-1 + 1.66 * k - dy) * 5, 0, 1); Y = Y * (1 - inn * lid) + (y - r * 1.32 + (dy + 1) * r * .12) * inn * lid
        def turn(X, Y, jx, jy, tx, ty, deg):
            L = max(2., np.hypot(tx - jx, ty - jy)); ux, uy = (tx - jx) / L, (ty - jy) / L; al = (X - jx) * ux + (Y - jy) * uy; ac = np.abs(-(X - jx) * uy + (Y - jy) * ux); m = sm((al / L + .05) / .4) * sm((1.45 - al / L) / .25) * sm((.62 - ac / L) / .22); a = np.radians(deg) * m; c, d = np.cos(a), np.sin(a); return jx + (X - jx) * c + (Y - jy) * d, jy - (X - jx) * d + (Y - jy) * c
        for i, (cx, cy, r) in enumerate(s.mark.get('ears', [])):
            k = max((float(np.sin(np.pi * np.clip((t - b) / .42, 0, 1)) * np.sin(9.4 * (t - b) / .42)) for b in s.twitch[i % 2::2] if 0 < t - b < .42), default=0.)
            if k: x, y, r = P + cx * w, P + cy * h, r * h; X, Y = turn(X, Y, x, y + r, x, y - r, 11 * k * (1 if cx > .5 else -1))
        if 'tail' in s.mark: (a, b), (c, d) = s.mark['tail']; X, Y = turn(X, Y, P + a * w, P + b * h, P + c * w, P + d * h, 9 * flicker(t, s.T, 'tail' + s.e['who'], 1.1))
        if 'arm' in s.mark and s.do == 'wave': (a, b), (c, d) = s.mark['arm']; k = float(sm((q - 1.2) / 1) * sm((s.e['long'] - 1.6 - q) / 1)); X, Y = turn(X, Y, P + a * w, P + b * h, P + c * w, P + d * h, k * (14 + 17 * np.sin(q * 4.4)) * (1 if c > a else -1))
        return X, Y

    def layer(s, t):
        """The cutout as it looks now: colour times transparency, transparency, and its corner on the frame."""
        x, y, deg, vis = s.where(t); X, Y = s.xx, s.yy; H, W = X.shape; fx, fy = s.pad + s.w / 2, s.pad + s.h; xi, yi = int(np.floor(x - fx)), int(np.floor(y - fy)); dx, dy = x - fx - xi, y - fy - yi; mx, my = s.warp(t)
        if deg or dx or dy: a = np.radians(deg); c, d = np.cos(a), np.sin(a); ux, uy = X - fx - dx, Y - fy - dy; sx, sy = fx + ux * c + uy * d, fy - ux * d + uy * c; mx, my = warp(mx.astype(np.float32), sx.astype(np.float32), sy.astype(np.float32), cv2.BORDER_REPLICATE), warp(my.astype(np.float32), sx.astype(np.float32), sy.astype(np.float32), cv2.BORDER_REPLICATE)
        o = warp(s.p, mx.astype(np.float32), my.astype(np.float32)); return o[..., :3], o[..., 3] / 255 * vis, xi, yi, vis

    def draw(s, im, t):
        if not s.on(t): return
        col, al, x0, y0, vis = s.layer(t); H, W = im.shape[:2]; h, w = al.shape; a, b, c, d = clip(x0, y0, x0 + w, y0 + h, W, H); clear = np.ones((h, w), np.float32)
        if a >= c or b >= d: return
        r = np.s_[b - y0:d - y0, a - x0:c - x0]
        if s.hide is not None: clear[r] = 1 - s.hide[b:d, a:c] / 255.
        if s.region is not None and s.do in ('giant', 'fly'):
            full = s.room.full(s.e['where']); k = np.zeros_like(clear); k[r] = full[b:d, a:c] / 255.; clear *= k
        s.shadow(im, t, al, x0, y0, clear, vis); warm = 1.
        for f in s.fires:      # firelight reaches whoever is near it
            bx = f.box; q = np.hypot(x0 + w / 2 - (bx[0] + bx[2]) / 2, y0 + h / 2 - (bx[1] + bx[3]) / 2) / (H * .55); near = float(np.exp(-q * q)); face = np.clip(.5 + (1 if bx[0] + bx[2] > 2 * x0 + w else -1) * min(1., abs(x0 + w / 2 - (bx[0] + bx[2]) / 2) / s.w) * (s.xx[:1] - w / 2) / s.w, 0, 1)[..., None]; warm = warm + near * (np.float32([.02, .07, .13]) * f.level(t) + (face - .5) * np.float32([.22, .46, .66]))      # brighter on the side that faces it
        hh, ww = s.room.ambient.shape[:2]; gx = cv2.resize(s.room.ambient, None, fx=1, fy=1); y1, y2, x1, x2 = (int(np.clip(v, 0, m - 1)) for v, m in ((b / H * hh, hh), (d / H * hh, hh), (a / W * ww, ww), (c / W * ww, ww))); g = gx[y1:y2 + 1, x1:x2 + 1].mean(2); g = np.clip(g / max(.02, g.mean()), .72, 1.3) ** .7; g = cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR)
        if s.do in ('sit', 'lie', 'wave', 'walk') or s.stay: g = g * (1 - .34 * np.exp(-np.clip(s.pad + s.h - s.yy, 0, None) / (.055 * s.h)))      # little light reaches the fur next to the floor
        m = clear * vis; k = (al * clear)[..., None]; q = im[b:d, a:c]; col = col * (g * m)[..., None] * (s.tint * warm).astype(np.float32); im[b:d, a:c] = np.clip(q * (1 - k[r]) + col[r] + .5, 0, 255).astype(np.uint8)

    def shadow(s, im, t, al, x0, y0, clear, vis):
        k = s.e.get('shadow', 1.) * vis; h, w = al.shape; z = 4; H, W = im.shape[:2]
        if k <= 0 or s.do == 'giant': return
        if s.do in ('sit', 'lie', 'wave', 'walk') or s.stay:      # a dark, soft patch under it, darkest where it touches
            x, y = s.where(t)[:2]; col = al[s.pad + int(s.h * .8):s.pad + int(s.h)].max(0); on = np.flatnonzero(col > .4); rx = max(4., (on[-1] - on[0]) / 2 if len(on) else s.w / 2); cx = x0 + (on[0] + on[-1]) / 2 if len(on) else x; y = s.room.pt(s.e['place'])[1] if 'place' in s.e else y; ry = rx * .2; y = y - ry * .75; cx += sum(np.sign(cx - (f.box[0] + f.box[2]) / 2) * rx * .3 * np.exp(-((cx - (f.box[0] + f.box[2]) / 2) / (H * .55)) ** 2) for f in s.fires); a, b, c, d = clip(cx - rx * 1.7, y - ry * 2.2, cx + rx * 1.7, y + ry * 2.8, W, H)
            if a >= c or b >= d: return
            yy, xx = np.ogrid[b:d, a:c]; q = np.hypot((xx - cx) / rx, (yy - y) / ry); v = .5 * np.exp(-(q / 1.05) ** 2 * 1.4) + .22 * np.exp(-(q / .6) ** 2)
            if s.hide is not None: v = v * (1 - s.hide[b:d, a:c] / 255.)
            im[b:d, a:c] = (im[b:d, a:c] * (1 - np.clip(v * k, 0, .8))[..., None]).astype(np.uint8); s.touch(im, al, x0, y0, k); return
        if s.do == 'fly' and s.region is not None: return
        m = cv2.resize(al * 1., (w // z, h // z), interpolation=cv2.INTER_AREA); m = cv2.copyMakeBorder(m, 8, 8, 8, 8, cv2.BORDER_CONSTANT); m = cv2.GaussianBlur(m, (0, 0), max(1., s.h * (.03 if s.do == 'peek' else .06) / z)); m = cv2.resize(m, ((w // z + 16) * z, (h // z + 16) * z)); X, Y = x0 - 8 * z + int(s.h * .035), y0 - 8 * z + int(s.h * .03); a, b, c, d = clip(X, Y, X + m.shape[1], Y + m.shape[0], W, H)
        if a >= c or b >= d: return
        v = m[b - Y:d - Y, a - X:c - X] * (.30 if s.do == 'peek' else .16) * k
        if s.hide is not None: v = v * (1 - s.hide[b:d, a:c] / 255.)
        im[b:d, a:c] = (im[b:d, a:c] * (1 - v)[..., None]).astype(np.uint8)

    def touch(s, im, al, x0, y0, k):
        """The thin dark line where paws press on the floor. Without it a cutout seems to float."""
        h, w = al.shape; H, W = im.shape[:2]; on = al > .5; low = np.where(on.any(0), h - 1 - np.argmax(on[::-1], 0), -9999); floor = low.max(); near = np.clip(1 - (floor - low) / (.05 * s.h), 0, 1).astype(np.float32)
        if floor < 0: return
        r = max(1.2, s.h * .012); near = cv2.GaussianBlur(near[None], (0, 0), r)[0]; low = cv2.GaussianBlur(np.where(low < 0, floor, low).astype(np.float32)[None], (0, 0), r)[0]; e = int(4 * r); a, b, c, d = clip(x0, y0 + floor - int(.05 * s.h) - e, x0 + w, y0 + floor + e, W, H)
        if a >= c or b >= d: return
        q = (np.arange(b, d)[:, None] - y0 - low[None, a - x0:c - x0] - r * .3) / r; v = .62 * k * near[None, a - x0:c - x0] * np.exp(-np.maximum(q, q * .4) ** 2)
        if s.hide is not None: v = v * (1 - s.hide[b:d, a:c] / 255.)
        im[b:d, a:c] = (im[b:d, a:c] * (1 - v)[..., None]).astype(np.uint8)

    def seen(s, t):
        """(box on the frame, share of the cutout that can be seen, flat cut edges that show)."""
        _, al, x0, y0, _ = s.layer(t); h, w = al.shape; H, W = s.room.H, s.room.W; a, b, c, d = clip(x0, y0, x0 + w, y0 + h, W, H); k = np.zeros_like(al)
        if a < c and b < d:
            r = np.s_[b - y0:d - y0, a - x0:c - x0]; k[r] = 1
            if s.hide is not None: k[r] *= 1 - s.hide[b:d, a:c] / 255.
            if s.region is not None and s.do in ('giant', 'fly'): k[r] *= s.room.full(s.e['where'])[b:d, a:c] / 255.
        v = (al * k > .5); bad = []; P = s.pad; z = max(3, int(s.h * .04))
        flip = {'left': 'right', 'right': 'left'} if s.flip else {}
        for n in s.edges:
            n = flip.get(n, n); q = {'bottom': np.s_[P + s.h - z:P + s.h + z], 'top': np.s_[P - z:P + z], 'left': np.s_[:, P - z:P + z], 'right': np.s_[:, P + s.w - z:P + s.w + z]}[n]
            if v[q].sum() > .25 * max(1, (al[q] > .5).sum()): bad.append(n)
        bx = bounds(v.astype(np.uint8)); return (x0 + bx[0], y0 + bx[1], x0 + bx[2], y0 + bx[3]), float(v.sum() / max(1, (al > .5).sum())), bad
