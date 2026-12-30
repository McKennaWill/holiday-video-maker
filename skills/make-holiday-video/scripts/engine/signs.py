"""Words and pictures: the screen in the room, the countdown, and the QR cards."""
import glob, math, os
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from .picture import bounds, read, sm
from .scene import CARD_FADE, SceneError, clock, parse_clock, say_clock

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'fonts')
INK, LAMP, DARK, CREAM, GOLD = (255, 244, 224), (255, 190, 60), (44, 30, 24), (242, 232, 214), (214, 164, 92)      # red, green, blue
_f = {}


def spare_fonts():
    """Fonts on this computer that know more letters than the ones that come with the program."""
    want = ['DejaVuSans-Bold.ttf', 'NotoSans-Bold.ttf', 'arialbd.ttf', 'Arial Bold.ttf', 'Arial Unicode.ttf', 'LiberationSans-Bold.ttf', 'NotoSansCJK-Bold.ttc', 'msyhbd.ttc', 'PingFang.ttc', 'ipag.ttf', 'FreeSansBold.ttf']; o = []
    for d in ('/usr/share/fonts', '/Library/Fonts', '/System/Library/Fonts', os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts'), os.path.expanduser('~/.local/share/fonts')):
        if os.path.isdir(d): o += [p for w in want for p in glob.glob(os.path.join(d, '**', w), recursive=True)]
    return o


def font(name, size, text=''):
    """The chosen font, or the first other one that can write every letter of the text."""
    size = max(6, int(size)); k = (name, frozenset(text))
    if k not in _f:
        def knows(p):
            f = ImageFont.truetype(p, 40); g = lambda c: bytes(f.getmask(c)) + repr(f.getmask(c).size).encode(); no = g('\U0010fffe'); return all(c.isspace() or g(c) != no for c in set(text))
        p = os.path.join(HERE, name + '.woff2')
        if not os.path.exists(p): raise SceneError(f'The font "{name}" is missing from the plugin ({p}). Install the plugin again.')
        _f[k] = p if knows(p) else next((q for q in spare_fonts() if knows(q)), None)
        if _f[k] is None: p2 = [c for c in dict.fromkeys(text) if not c.isspace()]; raise SceneError(f'No font on this computer can write everything in "{text}" (often it is an emoji). Leave out: {" ".join(c for c in p2 if ord(c) > 0x24f) or text}')
    k2 = (_f[k], size)
    if k2 not in _f: _f[k2] = ImageFont.truetype(_f[k], size)
    return _f[k2]


def fit(text, name, w, h, big=10 ** 6, small=8):
    """The largest size, on one to four lines, that fits. Returns font, lines, and its size."""
    best = None; words = text.split(); d = ImageDraw.Draw(Image.new('L', (8, 8)))
    for n in range(1, min(4, len(words)) + 1):
        lo, hi = small, int(min(big, h * 1.2)) + 1; got = None
        while lo <= hi:
            z = (lo + hi) // 2; f = font(name, z, text); L = wrap(words, f, w, n)
            if L and len(L) * z * 1.16 <= h * 1.02: got = (f, L, z); lo = z + 1
            else: hi = z - 1
        if got and (best is None or got[2] > best[2] * 1.04): best = got
    return best


def wrap(words, f, w, n):
    L, c = [], ''
    for q in words:
        t = f'{c} {q}'.strip()
        if f.getlength(t) <= w: c = t
        elif not c: return None
        else: L.append(c); c = q
        if f.getlength(c) > w: return None
    L.append(c); return L if len(L) <= n else None


def write_in(d, text, name, box, fill, big=10 ** 6):
    """Text centred in a box, as large as fits. False when it cannot fit."""
    x0, y0, x1, y1 = box; q = fit(text, name, x1 - x0, y1 - y0, big)
    if not q: return 0
    f, L, z = q; y = (y0 + y1) / 2 - (len(L) - 1) * z * .58
    for l in L: d.text(((x0 + x1) / 2, y), l, font=f, fill=fill, anchor='mm'); y += z * 1.16
    return z


def framed(p):
    """True when a photo already has a border of its own: one even colour all the way round, unlike the picture just inside it."""
    h, w = p.shape[:2]; k = max(2, round(min(h, w) * .012)); q = p.astype(np.float32); S = [q[:k].reshape(-1, 3), q[-k:].reshape(-1, 3), q[:, :k].reshape(-1, 3), q[:, -k:].reshape(-1, 3)]; c = np.median(np.concatenate(S), 0)
    return all(np.abs(a - c).max(1).mean() < 9 and (np.abs(a - c).max(1) > 30).mean() < .02 for a in S) and float((np.abs(q[h // 6:-h // 6, w // 6:-w // 6] - c).max(2) > 30).mean()) > .5


class Screen:
    """A flat thing in the room that shows messages, photos and the countdown, seen from the same angle as the thing itself."""
    def __init__(s, room, g, scene, messages=()):
        s.room, s.g, s.sc, s.T, s.msgs = room, g, scene, scene['loop'], messages; b = g.get('corners') or (lambda q: [[q[0], q[1]], [q[2], q[1]], [q[2], q[3]], [q[0], q[3]]])(g['box']); s.q = np.float32([room.pt(p) for p in b]); L = lambda i, j: float(np.hypot(*(s.q[i] - s.q[j])))
        s.w, s.h = int(max(L(0, 1), L(3, 2))), int(max(L(0, 3), L(1, 2))); s.box, s.m = room.roi(g['id']); s.style = g.get('style', 'glow'); s.k = g.get('strength', 1.); s.font = scene['font']; s.c = {}; s.small = []; x0, y0, x1, y1 = s.box; Z = 2 if s.h < 420 else 1; s.Z = Z
        s.M = cv2.getPerspectiveTransform(np.float32([[0, 0], [s.w * Z, 0], [s.w * Z, s.h * Z], [0, s.h * Z]]), s.q - np.float32([x0, y0])); it = scene['screen']; s.items = it; tot = sum(m['for'] for m in it) or 1
        s.n = max(1, round(s.T / tot)); s.per = s.T / s.n; s.at = np.cumsum([0] + [m['for'] for m in it]) / tot * s.per; s.cd = scene['countdown'] if scene['countdown'] and scene['countdown'].get('where', g['id']) == g['id'] else None; s.sounds = []

    def face(s, key):
        """A finished face in the shape it has on the frame: colour, and how solid it is."""
        if key in s.c: return s.c[key]
        kind, a, b = key; w, h, st = s.w * s.Z, s.h * s.Z, s.style; ph = kind in ('photo', 'bare'); bg = {'glow': (16, 12, 18), 'led': (8, 7, 10), 'paper': (244, 236, 218)}.get(st); al = 1. if bg or ph else 0.
        if ph:
            p = read(os.path.join(s.sc['folder'], a), 'photo')[..., 2::-1]; im = Image.fromarray(p); bare = kind == 'bare' or framed(p); m = 0 if bare else round(min(w, h) * .05); cap = round(h * .15) if b else 0; z = min((w - 2 * m) / im.width, (h - 2 * m - cap) / im.height); im = im.resize((max(1, round(im.width * z)), max(1, round(im.height * z))), Image.LANCZOS)      # the whole photo, never cropped or changed
            o = Image.new('RGB', (w, h), (30, 22, 18)); x, y = (w - im.width) // 2, (h - cap - im.height) // 2; d = ImageDraw.Draw(o); r = 0 if bare else max(2, round(m * .45)); bare or d.rectangle((x - r, y - r, x + im.width + r - 1, y + im.height + r - 1), fill=(240, 232, 216)); o.paste(im, (x, y))
            if b: s.need(write_in(d, b, s.font, (m, h - cap - m * .3, w - m, h - m * .4), INK), b)
            A = np.ones((h, w), np.float32); C = np.array(o)
        else:
            o = Image.new('RGB', (w, h), bg or (0, 0, 0)); d = ImageDraw.Draw(o); m = round(min(w, h) * .09); ink = {'paper': (62, 34, 26), 'chalk': (238, 238, 228), 'plain': (255, 250, 238)}.get(st, INK)
            if kind == 'clock':
                if a: write_in(d, a, s.font, (m, h * .07, w - m, h * .33), ink); s.need(write_in(d, b, 'bold', (m, h * .34, w - m, h * .95), LAMP), b)
                else: s.need(write_in(d, b, 'bold', (m, m * .5, w - m, h - m * .5), LAMP), b)
            else: s.need(write_in(d, a, s.font, (m, m, w - m, h - m), ink), a)
            C = np.array(o); A = np.ones((h, w), np.float32) if bg else C.max(2).astype(np.float32) / 255
            if not bg:
                if st == 'chalk': n = np.random.default_rng(3).normal(0, 1, (h // 3 + 1, w // 3 + 1)).astype(np.float32); A = A * np.clip(.86 + .16 * cv2.resize(n, (w, h)), .3, 1)
                C = np.broadcast_to(np.uint8(ink), C.shape).copy()
            if st == 'led':
                z = max(3, round(h / 74)); yy, xx = np.mgrid[:h, :w] % z - (z - 1) / 2; dot = np.clip(1.25 - np.hypot(xx, yy) / (z * .5), .12, 1)[..., None]; C = cv2.resize(cv2.resize(C, (w // z, h // z), interpolation=cv2.INTER_AREA), (w, h), interpolation=cv2.INTER_NEAREST); C = np.clip(C * dot * 1.25, 0, 255).astype(np.uint8)
            if st in ('glow', 'led'): f = cv2.GaussianBlur(cv2.resize(C, (max(2, w // 8), max(2, h // 8)), interpolation=cv2.INTER_AREA), (0, 0), max(1, h / 90)); C = cv2.add(C, cv2.convertScaleAbs(cv2.resize(f, (w, h)), alpha=.45))
        x0, y0, x1, y1 = s.box; sz = (x1 - x0, y1 - y0); C = cv2.warpPerspective(C[..., ::-1].copy(), s.M, sz, flags=cv2.INTER_AREA if s.Z > 1 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); A = cv2.warpPerspective(A.astype(np.float32), s.M, sz, flags=cv2.INTER_LINEAR) * (s.m / 255.); lum = float(s.room.ambient.mean())
        if st == 'paper' or ph and st in ('paper', 'chalk', 'plain'): C = np.clip(C * min(1., .5 + lum), 0, 255).astype(np.uint8)
        if len(s.c) > 40: s.c.clear()
        s.c[key] = o = (C.astype(np.float32), A[..., None].astype(np.float32)); return o
    def need(s, z, text):
        if z / s.Z < s.room.H * .022: s.small.append(text)

    def key(s, m): return ('photo' if m.get('frame', True) else 'bare', m['photo'], m.get('caption') or m.get('text') or '') if m.get('photo') else ('text', m['text'], '')
    def now(s, t):
        """What it shows at t, what comes next, and how far the change has got."""
        for e in s.msgs:
            if e['start'] <= t < e['end']: k = s.key(e); return k, k, 0.
        c = s.cd
        if c:
            left = math.ceil(c['zero'] - t - 1e-6)
            if left > 60 and int(t // 10) % 3 == 2 and t > 30 and s.items and left > 75: k = s.key(s.items[int(t // 30) % len(s.items)]); return k, k, 0.
            if left > 60: k = ('clock', c['label'], clock(left))
            elif left > 0: k = ('clock', '', clock(left) if left > 10 else str(left))
            else: a = c['after'] or ['']; k = ('text', a[int((t - c['zero']) // 8) % len(a)], '')
            return k, k, 0.
        if not s.items: return None
        q = t % s.per; i = int(np.searchsorted(s.at, q, 'right')) - 1; i = min(i, len(s.items) - 1); a = s.key(s.items[i]); b = s.key(s.items[(i + 1) % len(s.items)]); return a, b, float(sm((q - s.at[i + 1] + 1.) / 1.))
    def draw(s, im, t):
        q = s.now(t)
        if not q: return
        a, b, z = q
        if z > 0 and a != b and not (a[0] in ('photo', 'bare') and b[0] in ('photo', 'bare')): e = ('text', ' ', ''); a, b, z = (a, e, 2 * z) if z < .5 else (e, b, 2 * z - 1)      # the old words leave before the new ones come
        C, A = s.face(a)
        if z > 0 and a != b: D, B = s.face(b); K = A * (1 - z) + B * z; C = (C * A * (1 - z) + D * B * z) / np.maximum(K, 1e-4); A = K
        x0, y0, x1, y1 = s.box; r = im[y0:y1, x0:x1]; A = A * min(1., s.k) * (1. if any(e['start'] <= t < e['end'] for e in s.msgs) else beside_greeting(s.cd, t)); im[y0:y1, x0:x1] = np.clip(r * (1 - A) + C * A + .5, 0, 255).astype(np.uint8)


class Board:
    """The countdown at the top of the picture, for a room that has no screen."""
    def __init__(s, room, scene): s.room, s.c, s.font, s.m, s.sounds = room, scene['countdown'], scene['font'], {}, []
    def draw(s, im, t):
        c = s.c; left = math.ceil(c['zero'] - t - 1e-6); H, W = im.shape[:2]
        f = beside_greeting(c, t); n = c['zero'] - t
        if c['big'] and 0 < n < 11.2: f = float(sm((n - 10.2) / 1.))      # the big numbers stand right below it
        if f <= 0: return
        k = (c['label'], clock(left)) if left > 60 else ('', clock(left) if left > 10 else str(left)) if left > 0 else ((c['after'] or [''])[int((t - c['zero']) // 8) % max(1, len(c['after']))], None)
        if k not in s.m:
            if len(s.m) > 30: s.m.clear()
            w, h = int(W * .30), int(H * .17); o = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(o); d.rounded_rectangle((2, 2, w - 3, h - 3), h // 6, fill=(16, 12, 18, 205), outline=GOLD + (255,), width=max(2, h // 60)); g = h * .1
            if k[1] is None: write_in(d, k[0], s.font, (g * 2, g, w - g * 2, h - g), LAMP)
            elif k[0]: write_in(d, k[0], s.font, (g * 2, g, w - g * 2, h * .36), INK); write_in(d, k[1], 'bold', (g * 2, h * .36, w - g * 2, h - g), LAMP)
            else: write_in(d, k[1], 'bold', (g * 2, g, w - g * 2, h - g), LAMP)
            s.m[k] = np.array(o).astype(np.float32)
        lay(im, s.m[k], (W - s.m[k].shape[1]) // 2, int(H * .02), f)


def lay(im, o, x, y, k):
    h, w = o.shape[:2]; r = im[y:y + h, x:x + w]; m = o[..., 3:] / 255 * k; im[y:y + h, x:x + w] = np.clip(r * (1 - m) + o[..., 2::-1] * m + .5, 0, 255).astype(np.uint8)


class StartCard:
    """How to line the video up with a real clock. Wherever it is paused, it names the matching time, so a slow start can't make the big moment late."""
    LONG = 14.
    def __init__(s, room, scene): c = scene['countdown']; s.room, s.first, s.font, s.m, s.sounds = room, parse_clock(c['clock']) - c['zero'], scene['font'], {}, []; s.at = s.clear(scene, c)
    def clear(s, scene, c):
        """The middle, or the nearest place that leaves the countdown clock in view."""
        g = scene['ids'].get(c.get('where')) or next((g for g in scene['regions'] if g['type'] == 'screen'), None)
        if not g: return .27, .33
        p = np.array(g['corners']) if 'corners' in g else np.reshape(g['box'], (2, 2)); (l, t), (r, b) = p.min(0), p.max(0)
        over = lambda q: max(0, min(q[0] + .46, r) - max(q[0], l)) * max(0, min(q[1] + .30, b) - max(q[1], t))
        return min([(x, y) for x in (.27, .03, .51) for y in (.33, .06, .64)], key=lambda q: (round(over(q), 4), abs(q[0] - .27) + abs(q[1] - .33)))
    def draw(s, im, t):
        if not 0 <= t < s.LONG: return
        i = int(t); H, W = im.shape[:2]
        if i not in s.m:
            w, h = int(W * .46), int(H * .30); o = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(o); d.rounded_rectangle((2, 2, w - 3, h - 3), h // 12, fill=(14, 10, 12, 235), outline=LAMP + (255,), width=max(2, h // 90)); g = w * .06
            write_in(d, 'PAUSE NOW', s.font, (g, h * .06, w - g, h * .27), INK); write_in(d, 'PRESS PLAY WHEN YOUR PHONE SAYS', 'friendly', (g, h * .29, w - g, h * .44), INK); write_in(d, say_clock(s.first + i), 'bold', (g, h * .46, w - g, h * .92), LAMP); s.m[i] = np.array(o).astype(np.float32)
        o = s.m[i]; lay(im, o, int(W * s.at[0]), int(H * s.at[1]), float(sm((s.LONG - t) / 1.2)))


def beside_greeting(c, t):
    """How visible the board is: it waits while its own words are across the whole picture, then comes back softly."""
    return float(sm((t - c['zero'] - Finale.HELLO + 1.4) / 1.2)) if c and c['big'] and c['after'] and 0 <= t - c['zero'] < Finale.HELLO else 1.


class Finale:
    """The last ten seconds and the greeting, large across the picture: the screen in the room is too small for everyone to count along."""
    HELLO = 9.
    def __init__(s, room, scene): s.room, s.c, s.font, s.m, s.sounds = room, scene['countdown'], scene['font'], {}, []
    def words(s, text, digit):
        H, W = s.room.H, s.room.W; w, h = int(W * (.36 if digit else .84)), int(H * (.52 if digit else .30)); o = Image.new('L', (w, h), 0); write_in(ImageDraw.Draw(o), text, 'bold' if digit else s.font, (w * .06, h * .06, w * .94, h * .94), 255)
        a = np.array(o).astype(np.float32); z = max(1., H / 90); dark = np.clip(cv2.GaussianBlur(a, (0, 0), z) * 1.5, 0, 255) * .72      # a soft shadow keeps it readable on any picture
        full = a + dark * (1 - a / 255); return np.dstack([np.full_like(a, v) * a / np.maximum(full, 1) for v in LAMP] + [full])
    def draw(s, im, t):
        left = s.c['zero'] - t; H, W = im.shape[:2]
        if .18 < left <= 10.18:      # it fades in just before its second, so on the second it is there
            v = left - .18; k = str(math.ceil(v - 1e-6)); u = math.ceil(v - 1e-6) - v; f = float(sm(u / .18) * sm((1 - u) / .22)); y = .10
        elif -s.HELLO < left <= 0 and s.c['after']: k = s.c['after'][0]; f = float(sm(-left / .5) * sm((s.HELLO + left) / 1.4)); y = .20
        else: return
        if k not in s.m: s.m[k] = s.words(k, left > 0)
        lay(im, s.m[k], (W - s.m[k].shape[1]) // 2, int(H * y), f)


SIZE = .37
def qr(url):
    import segno
    return np.pad(np.array([list(r) for r in segno.make(url, error='m', micro=False).matrix], np.uint8), 4)      # with the empty border phones need


def card(c, H, name):
    """The finished card with rounded corners. Each square of the code is a whole number of pixels, so every edge is sharp."""
    q = qr(c['url']); k = max(1, int(c.get('size', SIZE) * H / len(q))); code = np.where(np.kron(q, np.ones((k, k), np.uint8))[..., None] > 0, np.uint8(DARK), np.uint8(CREAM)); n, u = len(code), H / 1449; pad = round(24 * u); ft = fit(c['title'], name, n, 60 * u * 2, 58 * u); fl = fit(c['line'], 'friendly', n, 44 * u * 2, 40 * u) if c['line'] else None
    if not ft or (c['line'] and not fl): raise SceneError(f'The QR card "{c["title"]}": the words are too long for the card. Use fewer.')
    top, bot = round(len(ft[1]) * ft[2] * 1.16 + 14 * u), round(len(fl[1]) * fl[2] * 1.16 + 14 * u) if fl else 0; w, h = n + 2 * pad, n + 2 * pad + top + bot; o = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(o); d.rounded_rectangle((0, 0, w - 1, h - 1), round(18 * u), fill=DARK + (255,), outline=GOLD + (255,), width=max(1, round(2.5 * u)))
    write_in(d, c['title'], name, (pad, pad * .6, w - pad, pad * .6 + top), CREAM, ft[2]); o.paste(Image.fromarray(code), (pad, pad + top))
    if fl: write_in(d, c['line'], 'friendly', (pad, h - pad * .6 - bot, w - pad, h - pad * .6), GOLD, fl[2])
    return np.array(o).astype(np.float32)


class Cards:
    def __init__(s, room, scene):
        s.c = []; s.sounds = []; H, W = room.H, room.W; g = round(H * .02)
        for c in scene['cards']:
            a = card(c, H, scene['font']); h, w = a.shape[:2]
            if h + 2 * g > H or w + 2 * g > W: raise SceneError(f'The QR card "{c["title"]}" is too big for the picture. Give it a smaller "size", such as 0.37.')
            x = {'left': g, 'center': (W - w) // 2, 'right': W - w - g}[c['place']]
            for t in c['starts']: s.c.append((t, t + c['hold'] + 2 * CARD_FADE, a, x, H - h - g, c))
    def draw(s, im, t):
        for a, b, o, x, y, _ in s.c:
            if a < t < b: lay(im, o, x, y, float(sm(min((t - a) / CARD_FADE, (b - t) / CARD_FADE))))


def readable(o, url, H, inches, feet):
    """Would a phone read it from that far? A camera preview 1920 pixels across 66 degrees, with blur, noise and a slight angle."""
    a = o[..., 2::-1].astype(np.uint8); z = inches * .49 / H * 1920 / (2 * feet * 12 * np.tan(np.radians(33))); im = cv2.resize(a, None, fx=z, fy=z, interpolation=cv2.INTER_AREA); h, w = im.shape[:2]; bg = np.full((h + 60, w + 60, 3), 40, np.uint8); M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), np.float32([[30, 30], [30 + w * .95, 30 + h * .04], [30 + w * .95, 30 + h * .96], [30, 30 + h]])); bg = cv2.warpPerspective(im, M, bg.shape[1::-1], bg, borderMode=cv2.BORDER_TRANSPARENT); bg = np.clip(cv2.GaussianBlur(bg, (0, 0), .6) + np.random.default_rng(1).normal(0, 5, bg.shape), 0, 255).astype(np.uint8)
    for k in (3, 2, 4, 1):      # this reader sometimes misses an easy code at one zoom, which a phone would not
        try:
            if cv2.QRCodeDetector().detectAndDecode(cv2.resize(bg, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC))[0] == url: return True
        except cv2.error: pass
    return False
