"""Original drawings for people who have no picture: two rooms and a set of small characters.

Everything is drawn from plain shapes here, so nothing belongs to anyone else. Because the room is drawn,
the exact place of the fire, window, sofa and sign is known, and comes back as regions for scene.json.
"""
import math

import numpy as np
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter

SS = 3      # draw this much larger, then shrink, for smooth edges


def rgb(c): return ImageColor.getrgb(c) if isinstance(c, str) else tuple(int(v) for v in c)
def mix(a, b, t): return tuple(int(x + (y - x) * t) for x, y in zip(rgb(a), rgb(b)))


def smooth(pts, n=14):
    """A closed soft outline through the points."""
    p, out = np.array(pts, float), []
    for i in range(len(p)):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)))
    return out


class Paper:
    """A picture to draw on. Places are fractions of its width and height."""
    def __init__(s, w, h, fill=None):
        s.w, s.h = w, h
        s.im = Image.new('RGBA', (w, h), rgb(fill) + (255,) if fill else (0, 0, 0, 0))

    def mask(s, paint, box, blur=0):
        pad = int(blur * 3 * s.h) + 2
        x0, y0 = max(0, int(box[0] * s.w) - pad), max(0, int(box[1] * s.h) - pad)
        x1, y1 = min(s.w, int(box[2] * s.w) + pad), min(s.h, int(box[3] * s.h) + pad)
        if x1 <= x0 or y1 <= y0: return None, None
        m = Image.new('L', ((x1 - x0) * SS, (y1 - y0) * SS))
        paint(ImageDraw.Draw(m), lambda x, y: ((x * s.w - x0) * SS, (y * s.h - y0) * SS))
        m = m.reduce(SS)
        return (m.filter(ImageFilter.GaussianBlur(blur * s.h)) if blur else m), (x0, y0)

    def put(s, m, at, fill, alpha=1.):
        """fill is one color, or two for top to bottom."""
        if m is None: return
        if alpha < 1: m = m.point(lambda v: int(v * alpha))
        if isinstance(fill, (list, tuple)) and len(fill) == 2:
            t = np.linspace(0, 1, m.height)[:, None, None]
            c = np.array(rgb(fill[0])) * (1 - t) + np.array(rgb(fill[1])) * t
            top = Image.fromarray(np.broadcast_to(c, (m.height, m.width, 3)).astype('uint8').copy()).convert('RGBA')
        else: top = Image.new('RGBA', m.size, rgb(fill) + (255,))
        top.putalpha(m); s.im.alpha_composite(top, at)

    def poly(s, pts, fill, blur=0, alpha=1., soft=False):
        pts = smooth(pts) if soft else pts
        xs, ys = zip(*pts)
        s.put(*s.mask(lambda d, at: d.polygon([at(*p) for p in pts], fill=255), (min(xs), min(ys), max(xs), max(ys)), blur), fill, alpha)

    def oval(s, x, y, rx, ry, fill, turn=0, blur=0, alpha=1.):
        a = np.linspace(0, 2 * math.pi, 72, endpoint=False); c, n = math.cos(math.radians(turn)), math.sin(math.radians(turn)); k = s.h / s.w
        u, v = rx * np.cos(a), ry * np.sin(a)
        s.poly([(x + (p * c - q * k ** -1 * n * k), y + (p * n + q * c)) for p, q in zip(u, v)], fill, blur, alpha)

    def disc(s, x, y, r, fill, **k): s.oval(x, y, r * s.h / s.w, r, fill, **k)

    def box(s, x0, y0, x1, y1, fill, r=0., blur=0, alpha=1.):
        s.put(*s.mask(lambda d, at: d.rounded_rectangle([at(x0, y0), at(x1, y1)], r * s.h * SS, fill=255), (x0, y0, x1, y1), blur), fill, alpha)

    def line(s, pts, w, fill, alpha=1.):
        xs, ys = zip(*pts)
        def paint(d, at):
            q = [at(*p) for p in pts]; k = w * s.h * SS; d.line(q, fill=255, width=max(1, int(k)), joint='curve')
            for x, y in (q[0], q[-1]): d.ellipse([x - k / 2, y - k / 2, x + k / 2, y + k / 2], fill=255)
        s.put(*s.mask(paint, (min(xs) - w, min(ys) - w, max(xs) + w, max(ys) + w)), fill, alpha)


# ---------------------------------------------------------------- characters: name, look, height next to the room
CREATURES = {   # body, belly, ears, tail or extra, size in the room (part of the picture's height)
    'cat':       ('a black cat', '#2b2a33', '#4a4856', 'cat', .22),
    'gray cat':  ('a gray cat', '#8d93a1', '#c9cdd6', 'cat', .22),
    'puppy':     ('a brown puppy', '#a8713f', '#efd9b8', 'dog', .23),
    'bunny':     ('a white bunny', '#f1ece6', '#ffffff', 'bunny', .24),
    'teddy':     ('a teddy bear', '#a9743c', '#d9b27c', 'round', .22),
    'mouse':     ('a little mouse', '#a3a0a8', '#dedbe2', 'mouse', .13),
    'fox':       ('a red fox', '#cf6a2b', '#f6ead9', 'fox', .22),
    'squirrel':  ('a squirrel', '#a65f34', '#f0d9bd', 'squirrel', .18),
    'reindeer':  ('a reindeer', '#8a5a36', '#d8b58c', 'deer', .30),
    'lamb':      ('a little lamb', '#f4efe6', '#ffffff', 'lamb', .21),
    'penguin':   ('a penguin', '#2f3a4d', '#ffffff', 'penguin', .22),
    'owl':       ('an owl', '#7b5a43', '#e2c9a2', 'owl', .19),
    'duckling':  ('a duckling', '#f3cf4a', '#fbe58c', 'bird', .16),
    'turkey':    ('a turkey', '#7a4a2c', '#b47a47', 'turkey', .25),
}
THINGS = {
    'robin': ('a robin', .12), 'dove': ('a white dove', .14), 'glasses': ('a pair of glasses', .07), 'ghost': ('a friendly ghost', .26), 'bat': ('a little bat', .13), 'snowman': ('a snowman', .30), 'butterfly': ('a butterfly', .13),
    'balloon': ('a red balloon', .22), 'lantern': ('a glowing paper lantern', .20), 'dragon': ('a paper dragon', .24), 'ball': ('a bouncing ball', .10),
    'present': ('a wrapped present', .16), 'pumpkin': ('a smiling pumpkin', .18), 'goldfish': ('an orange goldfish balloon', .15), 'bee': ('a bumblebee', .11),
    'boat': ('a bear fishing from a little boat', .24), 'guitar': ('a guitar', .26), 'flowers': ('a pot of flowers', .22),      # hobbies
}
KIND = {'glasses': 'thing', 'ghost': 'drawing', 'snowman': 'drawing', 'dragon': 'drawing', 'balloon': 'thing', 'lantern': 'thing', 'ball': 'thing', 'present': 'thing', 'pumpkin': 'thing', 'goldfish': 'toy', 'teddy': 'toy', 'boat': 'toy', 'guitar': 'thing', 'flowers': 'thing'}


def character(name, wearing=None):
    """(picture, what scene.json needs to know about it). wearing: glasses or hat."""
    n = 1600; p = Paper(n, n); meta = {'id': name.replace(' ', '-'), 'file': name.replace(' ', '-') + '.png', 'kind': KIND.get(name, 'drawing'), 'faces': 'front'}
    if name in CREATURES: meta['name'], *look, meta['size'] = CREATURES[name]; meta |= creature(p, *look)
    else: meta['name'], meta['size'] = THINGS[name]; meta |= globals()['_' + name](p) or {}
    if wearing and 'eyes' in meta: globals()['_wear_' + wearing](p, *meta['eyes']); meta['id'] += '-with-' + wearing; meta['file'] = meta['id'] + '.png'; meta['name'] += {'glasses': ' with glasses', 'hat': ' in a party hat'}[wearing]
    box = p.im.getbbox(); im = p.im.crop(box); w, h = im.size       # trim, and keep the eyes in the right place
    fit = lambda x, y: [round((x * n - box[0]) / w, 3), round((y * n - box[1]) / h, 3)]
    for k in ('eyes', 'ears'):
        if k in meta: meta[k] = [fit(x, y) + [round(r * n / w, 3)] for x, y, r in meta[k]]
    if 'arm' in meta: meta['arm'] = [fit(*q) for q in meta['arm']]
    return im, meta


def eyes(p, y, dx, r, dark='#1d1820', ring=None):
    for x in (.5 - dx, .5 + dx):
        if ring: p.disc(x, y, r * 1.75, ring)
        p.disc(x, y, r, dark); p.disc(x - r * .3, y - r * .35, r * .32, '#ffffff')
    return {'eyes': [[.5 - dx, y, r * 1.25], [.5 + dx, y, r * 1.25]]}


def creature(p, body, belly, ears, *_):
    dark, light = mix(body, '#000000', .28), mix(body, '#ffffff', .16); bird = ears in ('owl', 'bird', 'penguin', 'turkey'); meta = {}
    if ears == 'turkey':
        for i, a in enumerate(np.linspace(-78, 78, 9)):
            t = math.radians(a); p.oval(.5 + .27 * math.sin(t), .56 - .27 * math.cos(t), .062, .19, ('#d9822b', '#a8412a') if i % 2 else ('#e7b04a', '#8c3b26'), turn=a)
    if ears == 'squirrel': p.poly([(.66, .86), (.86, .84), (.95, .6), (.9, .32), (.76, .26), (.7, .36), (.78, .46), (.74, .64)], (light, dark), soft=True)
    if ears in ('cat', 'fox'): p.line(smooth([(.68, .9), (.86, .88), (.9, .7), (.84, .6), (.88, .72), (.82, .84)])[:42], .06 if ears == 'cat' else .11, dark)
    if ears == 'fox': p.disc(.885, .66, .05, '#f6ead9')
    if ears == 'mouse': p.line([(.66, .9), (.8, .93), (.92, .86)], .018, '#d79aa0')
    # body
    if ears == 'lamb':
        for x, y in [(.34, .72), (.36, .85), (.5, .9), (.64, .85), (.66, .72), (.5, .66)]: p.disc(x, y, .125, (light, mix(body, '#8d8577', .25)))
    p.poly([(.5, .5), (.66, .6), (.71, .8), (.65, .95), (.5, .965), (.35, .95), (.29, .8), (.34, .6)], (body, dark), soft=True)
    p.oval(.5, .79, .125 if ears != 'penguin' else .155, .155, belly)
    if bird: p.poly([(.31, .62), (.22, .74), (.27, .88), (.36, .76)], dark, soft=True); p.poly([(.69, .62), (.78, .74), (.73, .88), (.64, .76)], dark, soft=True)
    for x, y in ((.41, .94), (.59, .955)): p.oval(x, y, .066, .034,      # one foot a little forward, so the base is not a flat line
        '#e08a2c' if bird else light)
    # ears, behind the head
    pink = '#e7a9a9'
    if ears in ('cat', 'fox'):
        for s in (-1, 1):
            q = lambda x, y: (.5 + s * x, y)
            p.poly([q(.06, .2), q(.2, .03), q(.25, .3)], dark if ears == 'fox' else body); p.poly([q(.12, .2), q(.19, .09), q(.215, .25)], pink if ears == 'cat' else '#3a2a24')
        meta['ears'] = [[.32, .12, .09], [.68, .12, .09]]
    if ears == 'bunny':
        for s in (-1, 1): p.oval(.5 + s * .11, .15, .062, .15, (body, mix(body, '#000000', .1)), turn=s * 10); p.oval(.5 + s * .11, .16, .03, .11, pink, turn=s * 10)
        meta['ears'] = [[.39, .12, .1], [.61, .12, .1]]
    if ears in ('round', 'mouse', 'squirrel'):
        r = {'round': .085, 'mouse': .13, 'squirrel': .06}[ears]
        for s in (-1, 1): p.disc(.5 + s * .19, .17, r, body); p.disc(.5 + s * .19, .175, r * .6, belly if ears == 'round' else pink)
    if ears == 'deer':
        for s in (-1, 1):
            p.line([(.5 + s * .08, .2), (.5 + s * .16, .08), (.5 + s * .19, .02)], .024, '#5b3d27'); p.line([(.5 + s * .13, .12), (.5 + s * .23, .1)], .02, '#5b3d27')
            p.oval(.5 + s * .25, .27, .085, .042, dark, turn=s * -20)
    if ears == 'owl':
        for s in (-1, 1): p.poly([(.5 + s * .08, .16), (.5 + s * .23, .06), (.5 + s * .23, .28)], dark)
    # head
    if ears == 'lamb':
        for a in range(0, 360, 40): p.disc(.5 + .17 * math.cos(math.radians(a)), .34 + .16 * math.sin(math.radians(a)), .09, light)
        p.oval(.5, .37, .15, .165, '#e9d6c4')
        for s in (-1, 1): p.oval(.5 + s * .2, .36, .075, .035, '#e2c8b3', turn=s * 18)
    else: p.oval(.5, .355, .225 if not bird else .2, .2, (light, body))
    if ears == 'dog':
        for s in (-1, 1): p.oval(.5 + s * .2, .37, .068, .15, (dark, mix(dark, '#000000', .15)), turn=s * -12)
    # face
    if ears in ('fox', 'penguin'): p.oval(.41, .4, .1, .11, belly); p.oval(.59, .4, .1, .11, belly)
    if ears == 'cat': meta |= eyes(p, .345, .095, .036, ring='#d7e27a' if body == '#2b2a33' else None)
    elif ears == 'owl': p.disc(.41, .34, .1, belly); p.disc(.59, .34, .1, belly); meta |= eyes(p, .34, .09, .042, ring='#f2b83a')
    else: meta |= eyes(p, .34, .085, .032)
    if bird:
        p.poly([(.455, .4), (.545, .4), (.5, .475)], '#e8952f')
        if ears == 'turkey': p.oval(.535, .49, .024, .055, '#c93a34')
    else:
        if ears in ('dog', 'round', 'deer', 'squirrel', 'mouse'): p.oval(.5, .435, .095, .07, belly)
        p.oval(.5, .41, .034, .025, '#d98a8f' if ears in ('cat', 'bunny', 'lamb') else '#33231f' if ears != 'deer' else '#c0392b')
        p.line([(.5, .43), (.5, .455)], .008, '#33231f'); p.line([(.445, .462), (.47, .475), (.5, .457), (.53, .475), (.555, .462)], .009, '#33231f' if body != '#2b2a33' else '#b9b5c4')
        if ears in ('cat', 'mouse', 'bunny'):
            for s in (-1, 1):
                for d in (-.02, .015): p.line([(.5 + s * .12, .43 + d * .6), (.5 + s * .26, .43 + d * 1.6)], .005, '#cfcbd6' if ears == 'cat' else '#8f8a94')
        # an arm that can wave, and one at rest
        p.oval(.365, .72, .05, .12, (light, body), turn=14)
        p.oval(.71, .6, .048, .13, (light, body), turn=38); p.disc(.785, .505, .05, light); meta['arm'] = [[.65, .67], [.79, .5]]
    return meta


def _frames(p, a, b, y, r):
    for x in (a, b): p.disc(x, y, r, '#dff1ff', alpha=.35); p.line([(x + r * math.cos(t), y + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 40)], r * .24, '#d8433f')
    p.line([(a + r, y - r * .2), ((a + b) / 2, y - r * .45), (b - r, y - r * .2)], r * .22, '#d8433f')


def _wear_glasses(p, a, b): _frames(p, a[0], b[0], a[1], min(max(a[2] * 1.45, .05), (b[0] - a[0]) * .44))


def _wear_hat(p, a, b):
    x, y = (a[0] + b[0]) / 2, a[1] - .13; p.poly([(x - .085, y), (x + .085, y), (x, y - .2)], ('#f2c14e', '#e2606a')); p.disc(x, max(.03, y - .2), .025, '#5aa0dc')
    for dx, dy in ((-.03, -.04), (.03, -.05), (0, -.11)): p.disc(x + dx, y + dy, .013, '#ffffff')


def _glasses(p):
    _frames(p, .3, .7, .5, .15)
    for s in (-1, 1): p.line([(.5 + s * .35, .47), (.5 + s * .46, .42)], .035, '#d8433f')


def _bird(p, body, wing, belly, beak):
    p.poly([(.72, .55), (.97, .47), (.95, .6), (.74, .63)], wing); p.poly([(.5, .48), (.56, .12), (.72, .05), (.7, .3), (.66, .52)], (mix(wing, '#ffffff', .15), wing), soft=True)
    p.oval(.5, .58, .28, .13, (body, mix(body, '#000000', .12)), turn=-4); p.oval(.4, .63, .17, .085, belly); p.disc(.25, .5, .115, body); p.poly([(.15, .48), (.15, .54), (.05, .52)], beak)
    p.poly([(.42, .52), (.36, .84), (.5, .93), (.6, .74), (.62, .55)], (wing, mix(wing, '#000000', .2)), soft=True); p.disc(.22, .475, .02, '#1d1820'); p.disc(.214, .468, .007, '#ffffff'); return {'faces': 'left'}


def _robin(p): return _bird(p, '#8a7360', '#6b5746', '#e8692f', '#d9a441')
def _dove(p): return _bird(p, '#f4f5f8', '#dfe3ec', '#ffffff', '#e8a25a')


def _ghost(p):
    p.poly([(.5, .05), (.7, .13), (.79, .36), (.8, .7), (.85, .93), (.73, .87), (.64, .96), (.53, .87), (.43, .96), (.33, .87), (.2, .94), (.22, .7), (.22, .36), (.3, .13)], ('#ffffff', '#cfd8ee'), soft=True)
    p.oval(.82, .5, .05, .12, '#f3f6ff', turn=48); p.oval(.2, .56, .05, .11, '#e6ecfb', turn=28)
    m = eyes(p, .34, .1, .045); p.oval(.5, .47, .035, .045, '#1d1820')
    for x in (.34, .66): p.oval(x, .43, .045, .024, '#f6b6c4', alpha=.8)
    return m | {'arm': [[.77, .55], [.9, .43]]}


def _bat(p):
    for s in (-1, 1):
        q = [(.5 + s * x, y) for x, y in [(.06, .5), (.2, .3), (.47, .26), (.44, .44), (.45, .6), (.34, .53), (.27, .66), (.18, .57), (.08, .66)]]
        p.poly(q, ('#8b7bb5', '#5b4d86'))
    for s in (-1, 1): p.poly([(.5 + s * .02, .4), (.5 + s * .1, .26), (.5 + s * .13, .44)], '#6d5e98')
    p.oval(.5, .56, .115, .16, ('#9a8ac4', '#66578f')); m = eyes(p, .5, .05, .026, ring='#f7e08a')
    p.poly([(.47, .6), (.49, .6), (.48, .635)], '#ffffff'); p.poly([(.51, .6), (.53, .6), (.52, .635)], '#ffffff'); return m


def _snowman(p):
    p.disc(.5, .77, .2, ('#ffffff', '#c4d3e8')); p.disc(.5, .49, .15, ('#ffffff', '#cddaec')); p.disc(.5, .27, .115, ('#ffffff', '#d6e1f0'))
    p.line([(.36, .47), (.2, .56), (.14, .52)], .018, '#5b4030'); p.line([(.64, .47), (.8, .34), (.86, .34)], .018, '#5b4030'); p.line([(.8, .34), (.81, .27)], .014, '#5b4030')
    p.box(.36, .37, .64, .415, '#c43c3c', r=.02); p.box(.55, .39, .61, .53, '#a93232', r=.015)
    p.box(.39, .155, .61, .185, '#26262e', r=.01); p.box(.425, .03, .575, .17, ('#3b3b47', '#26262e'), r=.012); p.box(.425, .13, .575, .155, '#c43c3c')
    m = eyes(p, .255, .042, .015); p.poly([(.49, .275), (.49, .305), (.61, .3)], '#ea8a2e')
    for y in (.47, .54, .7): p.disc(.5, y, .014, '#26262e')
    for a in range(-40, 41, 20): t = math.radians(a); p.disc(.5 + .06 * math.sin(t), .275 + .06 * math.cos(t), .007, '#26262e')
    return m | {'arm': [[.64, .47], [.85, .32]]}


def _butterfly(p):
    for s in (-1, 1):
        p.poly([(.5 + s * x, y) for x, y in [(.02, .48), (.14, .2), (.4, .14), (.45, .36), (.27, .52)]], ('#ffb347', '#e8662b'), soft=True)
        p.poly([(.5 + s * x, y) for x, y in [(.02, .52), (.25, .54), (.36, .7), (.22, .86), (.07, .7)]], ('#ffcf6b', '#e0702f'), soft=True)
        p.disc(.5 + s * .3, .3, .045, '#fff1cf'); p.disc(.5 + s * .22, .69, .035, '#fff1cf'); p.line([(.5, .3), (.5 + s * .06, .18), (.5 + s * .1, .15)], .01, '#3a2a2a')
    p.oval(.5, .52, .028, .23, '#3a2a2a')


def _balloon(p):
    p.line([(.5, .7), (.49, .8), (.51, .9), (.5, .98)], .008, '#d9d2c7'); p.poly([(.47, .73), (.53, .73), (.5, .685)], '#a92834')
    p.oval(.5, .37, .26, .33, ('#ec5a62', '#b32a38')); p.oval(.41, .25, .05, .09, '#ffffff', turn=25, alpha=.55, blur=.008)


def _lantern(p):
    p.line([(.5, .02), (.5, .16)], .012, '#8c6a3a'); p.oval(.5, .46, .36, .36, '#ffb84d', blur=.05, alpha=.35); p.oval(.5, .46, .29, .29, ('#ff8a4a', '#d8352c'))
    for r in (.21, .12): p.oval(.5, .46, r, .29, '#ffcf7a', alpha=.28)
    for y in (.16, .72): p.box(.38, y, .62, y + .045, '#d8a83f', r=.01)
    for x in (.44, .5, .56): p.line([(x, .77), (x, .95)], .012, '#d8a83f')


def _dragon(p):
    for i in range(7, 0, -1):
        x, y = .3 + i * .085, .58 + .13 * math.sin(i * 1.05); r = .115 - i * .008; p.disc(x, y, r, ('#e2483d', '#b32a2f')); p.disc(x, y + r * .45, r * .5, '#f5c452'); p.poly([(x - .04, y - r * .8), (x + .04, y - r * .8), (x, y - r - .06)], '#f5c452')
    p.oval(.27, .46, .2, .17, ('#ee5a48', '#c2332f')); p.oval(.17, .55, .11, .07, '#f5c452')
    for s in (0, .15): p.line([(.24 + s, .32), (.2 + s, .2), (.26 + s, .15)], .026, '#f0b83c')
    for x in (.2, .34): p.disc(x, .4, .05, '#ffffff'); p.disc(x - .01, .4, .026, '#1d1820')
    p.line([(.09, .55), (.03, .5), (.02, .42)], .01, '#f5c452'); p.disc(.13, .53, .012, '#7a2320')


def _ball(p):
    p.disc(.5, .5, .4, ('#f7f3ea', '#c9c1b0'))
    for a in range(0, 360, 60): t = math.radians(a); p.poly([(.5, .5), (.5 + .395 * math.cos(t), .5 + .395 * math.sin(t)), (.5 + .395 * math.cos(t + .52), .5 + .395 * math.sin(t + .52))], '#2f78b7')
    p.disc(.5, .5, .07, '#f4c542'); p.oval(.37, .3, .09, .05, '#ffffff', turn=-35, alpha=.5, blur=.01)


def _present(p):
    for s, a, b in ((-1, '#479b74', '#2f7355'), (1, '#357d5d', '#245c44')):      # seen from a corner
        q = lambda *v: [(.5 + s * x, y) for x, y in v]
        p.poly(q((0, .42), (.36, .38), (.36, .82), (0, .95)), (a, b)); p.poly(q((.13, .4), (.23, .39), (.23, .867), (.13, .903)), '#e0b23c' if s > 0 else '#f2c94c')
        p.poly(q((0, .33), (.4, .29), (.4, .41), (0, .47)), (mix(a, '#ffffff', .12), a)); p.poly(q((.13, .315), (.23, .305), (.23, .435), (.13, .45)), '#e8bb45' if s > 0 else '#f7d466')
    for s in (-1, 1): p.oval(.5 + s * .13, .2, .14, .075, ('#ffdf7d', '#e0ae2f'), turn=s * -28); p.oval(.5 + s * .13, .2, .07, .03, '#b98a1e', turn=s * -28)
    p.disc(.5, .26, .05, '#f2c94c')


def _pumpkin(p):
    p.poly([(.47, .24), (.45, .08), (.56, .06), (.55, .24)], '#5c7a35')
    for x, r, y in ((.24, .19, .53), (.76, .19, .53), (.36, .2, .56), (.64, .2, .56), (.5, .17, .6)): p.oval(x, y, r * .9, .35, ('#f29a37', '#c2601c'))
    for x in (.37, .63): p.poly([(x - .07, .52), (x + .07, .52), (x, .4)], '#ffe28a')
    p.poly([(.28, .64), (.4, .7), (.5, .715), (.6, .7), (.72, .64), (.64, .78), (.5, .82), (.36, .78)], '#ffe28a', soft=True)


def _goldfish(p):
    p.poly([(.66, .48), (.95, .24), (.88, .5), (.96, .76)], ('#ffb14a', '#e36a22'), soft=True); p.poly([(.36, .3), (.52, .12), (.62, .32)], '#f08a30', soft=True)
    p.oval(.42, .5, .32, .23, ('#ffb14a', '#ee6f24')); p.disc(.24, .45, .045, '#ffffff'); p.disc(.235, .45, .024, '#1d1820'); p.oval(.47, .55, .08, .045, '#ffd08a', turn=20)


def _boat(p):
    p.line([(.6, .56), (.93, .1)], .014, '#8a5a34'); p.line([(.93, .1), (.95, .3), (.94, .46)], .005, '#e9e4d8'); p.poly([(.94, .56), (.985, .63), (.94, .615), (.895, .63)], '#4f88a8'); p.oval(.94, .52, .034, .06, ('#a5d3e4', '#5b97b5')); p.disc(.928, .485, .008, '#1d1820')      # rod, line and a small fish
    for x in (.3, .48): p.disc(x, .25, .045, '#8a5a34'); p.disc(x, .25, .024, '#c79a6b')
    p.oval(.39, .6, .15, .2, ('#b3452f', '#8f3324')); p.disc(.39, .34, .13, ('#a56f42', '#8a5a34')); p.oval(.39, .39, .06, .045, '#d9b48a'); p.disc(.39, .37, .017, '#1d1820')
    for x in (.34, .44): p.disc(x, .32, .014, '#1d1820'); p.disc(x - .004, .315, .005, '#ffffff')
    p.oval(.39, .235, .17, .03, '#d8c188'); p.oval(.39, .2, .09, .055, ('#e6d29c', '#cdb274')); p.box(.3, .205, .48, .225, '#4b7a5a', r=.005); p.oval(.54, .57, .09, .035, '#a56f42', turn=-12)
    p.poly([(.05, .66), (.83, .66), (.76, .8), (.66, .89), (.55, .925), (.44, .935), (.33, .925), (.22, .89), (.12, .8)], ('#4b8fae', '#2c6480'), soft=True); p.box(.03, .635, .85, .685, '#e9dcc0', r=.02); p.box(.12, .76, .76, .775, '#e9dcc0', alpha=.7)


def _guitar(p):
    p.poly([(.475, .1), (.525, .1), (.52, .6), (.48, .6)], '#5a3a26'); p.poly([(.455, .035), (.48, .025), (.5, .015), (.52, .025), (.545, .035), (.53, .12), (.47, .12)], '#3c2618')
    p.oval(.5, .54, .15, .13, ('#e0a45a', '#cf8b40')); p.oval(.5, .76, .21, .19, ('#d9984c', '#b86f2d')); p.oval(.5, .65, .13, .1, '#d59347'); p.disc(.5, .62, .058, '#3c2618'); p.box(.42, .8, .58, .825, '#3c2618', r=.008); p.poly([(.479, .1), (.521, .1), (.519, .58), (.481, .58)], '#5a3a26')
    for x in (.49, .5, .51): p.line([(x, .05), (x, .81)], .002, '#efe6d2')


def _flowers(p):
    for x, y, c in ((.28, .3, '#ef7f9a'), (.5, .17, '#f6c945'), (.72, .3, '#b48be0'), (.39, .42, '#ffffff'), (.62, .44, '#ef7f9a')):
        p.line([(x, y), (.5 + (x - .5) * .5, .7)], .014, '#4f8a4d'); p.oval(.5 + (x - .5) * .8, .56, .06, .025, '#5fa05c', turn=-40 if x > .5 else 40)
        for a in range(0, 360, 60): t = math.radians(a); p.disc(x + .058 * math.cos(t), y + .058 * math.sin(t), .042, c)
        p.disc(x, y, .036, '#e79a2c' if c != '#f6c945' else '#8a5a34')
    p.poly([(.31, .7), (.69, .7), (.64, .9), (.6, .945), (.5, .965), (.4, .945), (.36, .9)], ('#cf7a4c', '#a9552f'), soft=True); p.box(.28, .66, .72, .73, '#dc8b5c', r=.015)


def _bee(p):
    for s, t in ((.44, -24), (.6, 22)): p.oval(s, .26, .1, .19, '#e8f3fb', turn=t, alpha=.85)
    p.oval(.5, .56, .33, .24, ('#ffd84d', '#e5a823'))
    for x, h in ((.42, .225), (.56, .235), (.69, .18)): p.oval(x, .56, .035, h, '#2d2530')
    p.disc(.27, .51, .034, '#1d1820'); p.disc(.26, .5, .011, '#ffffff'); p.line([(.24, .37), (.18, .26)], .012, '#2d2530'); p.line([(.31, .35), (.29, .23)], .012, '#2d2530')


# ---------------------------------------------------------------- the rooms
PALETTES = {   # wall, floor, sofa, trim, sky top, sky bottom
    'spooky':  ('#4b3b57', '#5a3a2a', '#7a4a34', '#cdb9a0', '#141433', '#4d3566'),
    'harvest': ('#8a5b3c', '#6b4128', '#a2622f', '#ead7b7', '#2d3b62', '#d98a4e'),
    'winter':  ('#3f5a50', '#6a452d', '#a33b36', '#efe4d0', '#0f1e3d', '#3d5a86'),
    'blue':    ('#3d5478', '#5d432f', '#d3dbe8', '#e8ecf4', '#0c1838', '#33518a'),
    'party':   ('#45406b', '#4e3a35', '#c28b3c', '#e9e1f0', '#0b0f2b', '#392f63'),
    'red':     ('#7d2f2c', '#5c3524', '#c79a45', '#f0d9ac', '#101a3c', '#3f3f78'),
    'rose':    ('#a8697a', '#75503f', '#e4c3c4', '#f7e8e4', '#2d2550', '#c5798d'),
    'spring':  ('#a9bf9b', '#a07b57', '#e6d9a8', '#fbf6e8', '#6fb0de', '#d9eef7'),
    'green':   ('#4f7a5a', '#6d4a30', '#d8c79b', '#eee7d2', '#24405f', '#8fb7b0'),
    'gold':    ('#70478a', '#5e3b2a', '#d08a2e', '#f3dcaa', '#0f1230', '#4a2f63'),
    'summer':  ('#6d8fa3', '#94704e', '#e8dcc4', '#f7f1e4', '#14224f', '#d77f5c'),
    'soft':    ('#b9c3d6', '#a98a6d', '#efe6da', '#ffffff', '#27325e', '#8d8fc0'),
}
ROOMS = ('den', 'porch')


def room(kind='den', palette='winter', props=(), size=(3840, 2160)):
    """(picture, regions, places). places says where a character can sit, and the line it can walk along."""
    p = Paper(*size, fill='#222222'); look = PALETTES[palette]; regions = []
    spots = (_den if kind == 'den' else _porch)(p, look, regions)
    for name in props: globals()['prop_' + name](p, kind, look, regions)
    v = Paper(*size, fill='#000000'); v = v.im.getchannel('A'); w, h = size       # darker corners, like evening
    y, x = np.mgrid[0:90, 0:160]; d = np.clip(((x / 80 - 1) ** 2 * .6 + (y / 45 - 1) ** 2 * .5) - .25, 0, 1) * 105
    shade = Image.new('RGBA', size, (12, 8, 22, 255)); shade.putalpha(Image.fromarray(d.astype('uint8')).resize(size, Image.BICUBIC)); p.im.alpha_composite(shade)
    grain = np.random.default_rng(1).normal(0, 1.6, (h, w, 1)); return Image.fromarray(np.clip(np.asarray(p.im.convert('RGB')) + grain, 0, 255).astype('uint8')), regions, spots


def _den(p, look, regions):
    wall, floor, sofa, trim, sky1, sky2 = look; k = p.h / p.w; dim = lambda c, t=.3: mix(c, '#120c1c', t)
    p.box(0, 0, 1, .74, (dim(wall, .32), wall))
    for x in np.arange(.02, 1, .04): p.box(x, 0, x + .0016, .68, dim(wall, .4), alpha=.45)
    p.box(0, .74, 1, 1, (dim(floor, .35), floor))
    for i, y in enumerate((.74, .775, .82, .875, .94)):
        p.box(0, y, 1, y + .003, dim(floor, .6))
        for x in np.arange((i % 2) * .09, 1, .19): p.line([(x, y), (x + (x - .5) * .05, y + .06)], .002, dim(floor, .55))
    p.box(0, .7, 1, .745, (trim, dim(trim, .35)))
    # window: sky, far hills and a town
    X0, Y0, X1, Y1 = .40, .09, .76, .56
    p.box(X0 - .014, Y0 - .025, X1 + .014, Y1 + .03, dim(trim, .12), r=.006); p.box(X0, Y0, X1, Y1, (sky1, sky2))
    p.disc(.70, .19, .036, '#fff4d6', blur=.02, alpha=.5); p.disc(.70, .19, .028, '#fdf3da')
    p.poly([(X0, .46), (.46, .41), (.53, .45), (.61, .40), (.69, .445), (X1, .41), (X1, Y1), (X0, Y1)], mix(sky2, '#0b1020', .5))
    rnd = np.random.default_rng(4); x = X0 + .004
    while x < X1 - .028:
        w = rnd.uniform(.018, .034); t = rnd.uniform(.445, .505); p.box(x, t, x + w, Y1, mix(sky1, '#05070f', .35))
        for wx in np.arange(x + .004, x + w - .005, .0065):
            for wy in np.arange(t + .012, Y1 - .012, .018):
                if rnd.random() < .45: p.box(wx, wy, wx + .003, wy + .008, '#ffd98a', alpha=.9)
        x += w + rnd.uniform(.001, .006)
    bars = [[.577, Y0, .583, Y1], [X0, .31, X1, .318]]
    for b in bars: p.box(*b, dim(trim, .12))
    p.box(X0 - .024, Y1 + .02, X1 + .024, Y1 + .047, (trim, dim(trim, .4)), r=.004)
    for s, a, b in ((1, X0 - .05, X0 + .022), (-1, X1 + .05, X1 - .022)):          # curtains
        q = [(a, .045), (b, .045), (b - s * .012, .3), (b - s * .02, .66), (a, .66)]; p.poly(q, (mix(sofa, trim, .25), dim(sofa, .35)))
        for f in (.25, .5, .75): p.line([(a + (b - a) * f, .05), (a + (b - s * .02 - a) * f, .655)], .004, dim(sofa, .55), alpha=.6)
    p.line([(X0 - .06, .045), (X1 + .06, .045)], .012, dim(trim, .55))
    # fireplace
    p.box(.055, .4, .305, .75, ('#8d6a58', '#5e443a'))
    for r, y in enumerate(np.arange(.4, .75, .03)):
        p.box(.055, y, .305, y + .0028, '#4a362f')
        for bx in np.arange(.055 + (r % 2) * .016, .305, .032): p.box(bx, y, bx + .0014, y + .03, '#4a362f')
    p.box(.105, .5, .255, .745, ('#120d10', '#1d1413'), r=.012); p.box(.035, .372, .325, .41, (mix(floor, trim, .3), dim(floor, .3)), r=.005); p.box(.045, .74, .315, .775, ('#7b6257', '#54413a'), r=.004)
    for a, b, c in ((.13, .235, .725), (.14, .225, .7)): p.line([(a, c), (b, c - .008)], .022, '#5b3a26')
    p.disc(.18, .7, .2, '#ff9a3c', blur=.07, alpha=.28)
    # rug, sofa, side table and lamp
    p.oval(.5, .93, .36, .075, dim(sofa, .5)); p.oval(.5, .93, .335, .062, mix(wall, trim, .35)); p.oval(.5, .93, .27, .045, dim(sofa, .25))
    p.oval(.58, .89, .21, .03, '#000000', blur=.014, alpha=.5)
    p.box(.405, .64, .755, .86, (mix(sofa, '#ffffff', .1), dim(sofa, .22)), r=.035)
    for a, b in ((.44, .578), (.582, .72)): p.box(a, .765, b, .83, (mix(sofa, '#ffffff', .16), dim(sofa, .12)), r=.018); p.box(a + .004, .655, b - .004, .77, (mix(sofa, '#ffffff', .07), dim(sofa, .1)), r=.025)
    p.box(.39, .705, .443, .885, (mix(sofa, '#ffffff', .12), dim(sofa, .3)), r=.03); p.box(.717, .705, .77, .885, (mix(sofa, '#ffffff', .12), dim(sofa, .3)), r=.03); p.box(.42, .825, .74, .882, dim(sofa, .32), r=.01)
    p.box(.475, .7, .525, .782, mix(wall, trim, .55), r=.018)
    p.box(.828, .7, .972, .722, mix(floor, trim, .25), r=.006); p.box(.84, .72, .849, .9, dim(floor, .2)); p.box(.951, .72, .96, .9, dim(floor, .2)); p.box(.835, .8, .965, .812, dim(floor, .1))
    p.disc(.93, .54, .24, '#ffd58a', blur=.08, alpha=.3); p.box(.926, .6, .934, .7, dim(trim, .5)); p.oval(.93, .697, .022, .012, mix(trim, '#8a6a45', .5)); p.poly([(.907, .5), (.953, .5), (.968, .615), (.892, .615)], ('#ffeab8', '#ffc872'))
    # the sign
    p.box(.835, .15, .965, .37, mix(floor, trim, .2), r=.006); p.box(.842, .163, .958, .357, '#23302c')
    regions += [{'id': 'hearth', 'type': 'fire', 'box': [.115, .53, .245, .735], 'style': 'draw'},
                {'id': 'window', 'type': 'sky', 'box': [X0, Y0, X1, .5], 'front': bars, 'show': []},
                {'id': 'town', 'type': 'skyline', 'box': [X0 + .004, .445, X1 - .004, Y1 - .004]},
                {'id': 'lamp', 'type': 'lamp', 'box': [.892, .5, .968, .615]},
                {'id': 'sofa', 'type': 'object', 'polygon': [[.39, .72], [.41, .65], [.42, .64], [.74, .64], [.75, .65], [.77, .72], [.77, .885], [.39, .885]]},
                {'id': 'side table', 'type': 'object', 'box': [.828, .7, .972, .9]},
                {'id': 'sign', 'type': 'screen', 'corners': [[.842, .163], [.958, .163], [.958, .357], [.842, .357]], 'style': 'chalk'}]
    return {'seats': [[.33, .93], [.82, .95]], 'walk': [[-.1, .97], [1.1, .97]], 'air': [[-.1, .3], [1.1, .22]], 'lights': [[.035, .4], [.08, .44], [.13, .405], [.18, .445], [.23, .405], [.28, .44], [.325, .4]]}


def _porch(p, look, regions):
    wall, floor, sofa, trim, sky1, sky2 = look; dim = lambda c, t=.3: mix(c, '#0b0a18', t); grass = mix('#3f6b3c', sky2, .18)
    p.box(0, 0, 1, .62, (sky1, sky2)); p.disc(.83, .15, .06, '#fff4d6', blur=.03, alpha=.4); p.disc(.83, .15, .042, '#fdf3da')
    p.poly([(0, .52), (.14, .44), (.3, .5), (.47, .42), (.64, .5), (.82, .43), (1, .5), (1, .7), (0, .7)], mix(sky2, '#18243a', .55), soft=False)
    p.poly([(0, .58), (.2, .53), (.42, .57), (.7, .52), (1, .57), (1, .75), (0, .75)], mix(grass, '#0e1a22', .5)); p.box(0, .66, 1, 1, (dim(grass, .35), grass))
    for x in np.arange(-.01, 1.02, .034): p.poly([(x, .575), (x + .011, .55), (x + .022, .575), (x + .022, .72), (x, .72)], (dim(trim, .2), dim(trim, .45)))
    for y in (.6, .67): p.box(0, y, 1, y + .016, dim(trim, .38))
    # tree
    p.poly([(.075, .86), (.095, .6), (.085, .35), (.135, .35), (.132, .6), (.16, .86)], ('#5a4030', '#3c2a21')); p.oval(.115, .865, .09, .018, '#000000', blur=.012, alpha=.4)
    for x, y, r in ((.03, .26, .15), (.11, .15, .17), (.2, .25, .15), (.12, .3, .15)): p.disc(x, y, r, (mix(grass, '#ffffff', .08), dim(grass, .35)))
    # bench, table, fire bowl, and a sign on a post
    p.oval(.575, .885, .18, .022, '#000000', blur=.012, alpha=.45)
    for y in (.63, .675, .72): p.box(.42, y, .73, y + .035, (mix(floor, trim, .25), floor), r=.006)
    p.box(.41, .77, .74, .808, (mix(floor, trim, .32), floor), r=.006); p.box(.415, .805, .735, .822, dim(floor, .4))
    for x in (.43, .7): p.box(x, .62, x + .017, .89, dim(floor, .25), r=.004)
    p.box(.455, .7, .515, .785, mix(sofa, '#ffffff', .1), r=.02); p.box(.635, .7, .695, .785, dim(wall, .05), r=.02)
    day = sum(rgb(sky1)) > 380      # no fire or string lights in the sunshine
    if not day:
        p.oval(.29, .93, .09, .02, '#000000', blur=.012, alpha=.5); p.disc(.29, .82, .22, '#ff9a3c', blur=.07, alpha=.25)
        p.poly([(.225, .85), (.355, .85), (.335, .915), (.245, .915)], ('#5e5a60', '#38353b')); p.oval(.29, .85, .066, .016, '#1a1517')
        for a, b in ((.25, .32), (.265, .335)): p.line([(a, .852), (b, .84)], .018, '#5b3a26')
    p.box(.888, .38, .901, .88, dim(floor, .2)); p.box(.825, .3, .965, .52, mix(floor, trim, .2), r=.006); p.box(.832, .313, .958, .507, '#23302c')
    if not day: regions.append({'id': 'fire bowl', 'type': 'fire', 'box': [.242, .7, .338, .858], 'style': 'draw'})
    regions += [{'id': 'sky', 'type': 'sky', 'polygon': [[.27, .02], [.99, .02], [.99, .29], [.815, .29], [.815, .435], [.64, .503], [.47, .423], [.3, .503]], 'show': []},
                {'id': 'bench', 'type': 'object', 'polygon': [[.41, .63], [.74, .63], [.74, .89], [.41, .89]]},
                {'id': 'tree', 'type': 'object', 'polygon': [[.075, .86], [.095, .6], [.085, .35], [.135, .35], [.132, .6], [.16, .86]]},
                {'id': 'sign', 'type': 'screen', 'corners': [[.832, .313], [.958, .313], [.958, .507], [.832, .507]], 'style': 'chalk'}]
    return {'seats': [[.8, .94], [.19, .96]], 'walk': [[-.1, .975], [1.1, .975]], 'air': [[-.1, .34], [1.1, .24]]} if day else {'seats': [[.8, .94], [.19, .96]], 'walk': [[-.1, .975], [1.1, .975]], 'air': [[-.1, .34], [1.1, .24]], 'lights': [[.2, .28], [.33, .36], [.48, .39], [.63, .37], [.78, .3], [.89, .2]]}


# ---------------------------------------------------------------- what makes the room this holiday's
def _shelf(kind): return (.18, .372) if kind == 'den' else (.575, .77)      # mantel, or the bench seat


def _flames(p, regions, id, points):
    for x, y in points: p.disc(x, y - .004, .034, '#ffcf7a', blur=.014, alpha=.22)
    regions.append({'id': id, 'type': 'candles', 'points': [[round(x, 4), round(y, 4)] for x, y in points], 'style': 'draw'})


def prop_pumpkins(p, kind, look, regions):
    x, y = _shelf(kind); art = character('pumpkin')[0]; at = []
    for dx, h in ((-.11, .1), (.105, .085)):
        w = int(art.width * h * p.h / art.height); im = art.resize((w, int(h * p.h)), Image.LANCZOS); p.im.alpha_composite(im, (int((x + dx) * p.w - w / 2), int((y + .006) * p.h - im.height))); at.append([round(x + dx, 3), round(y - h * .38, 3)])
    regions.append({'id': 'pumpkins', 'type': 'candles', 'points': at, 'style': 'glow'})


def prop_tree(p, kind, look, regions):
    x, b = (.36, .9) if kind == 'den' else (.985, .93); top = b - .5      # outdoors at the edge of the picture, clear of the sign
    p.oval(x, b, .06, .015, '#000000', blur=.012, alpha=.5); p.box(x - .009, b - .07, x + .009, b, '#5a3b28')
    for i, (y0, y1, w) in enumerate(((.0, .2, .036), (.1, .32, .052), (.22, .44, .066))): p.poly([(x, top + y0), (x + w, top + y1), (x + w * .5, top + y1 + .012), (x, top + y1 - .006), (x - w * .5, top + y1 + .012), (x - w, top + y1)], ('#3d7a4e', '#1f4c33'))
    for i, (dx, dy) in enumerate(((-.012, .13), (.016, .17), (-.03, .26), (.008, .27), (.034, .3), (-.045, .4), (-.012, .37), (.024, .41), (.05, .42))): p.disc(x + dx, top + dy, .0105, ('#d9443f', '#e8b53f', '#dfe6ee')[i % 3])
    s = [(x + (.026 if i % 2 == 0 else .011) * math.sin(math.radians(i * 36)) * p.h / p.w, top - .01 - (.026 if i % 2 == 0 else .011) * math.cos(math.radians(i * 36))) for i in range(10)]; p.poly(s, '#ffd75e')
    outline = [[min(1, round(q, 3)), round(r, 3)] for q, r in ((x, top - .04), (x + .036, top + .2), (x + .052, top + .32), (x + .066, top + .45), (x + .009, b), (x - .009, b), (x - .066, top + .45), (x - .052, top + .32), (x - .036, top + .2))]
    for g in regions:
        if g['type'] in ('sky', 'skyline'): g.setdefault('front', []).append(outline)
    regions.append({'id': 'tree' if kind == 'den' else 'Christmas tree', 'type': 'object', 'polygon': outline})
    regions.append({'id': 'tree lights', 'type': 'lights', 'path': [[min(1, round(x + a, 3)), round(top + c, 3)] for a, c in ((0, .06), (-.022, .15), (.028, .2), (-.036, .27), (.04, .33), (-.05, .38), (.055, .43))]})


def _candle(p, x, y, h, c): p.box(x - .0032, y - h, x + .0032, y, c, r=.002); p.line([(x, y - h), (x, y - h - .008)], .002, '#2a2020'); return [x, y - h - .01]


def prop_menorah(p, kind, look, regions):
    x, y = _shelf(kind); gold = '#d9b454'; p.oval(x, y - .004, .03, .008, gold); p.box(x - .003, y - .1, x + .003, y - .004, gold); tips = []
    for i in range(1, 5):
        w = i * .0165; a = np.linspace(0, math.pi, 24); p.line([(x + w * math.cos(t), y - .095 + (.018 + i * .013) * math.sin(t)) for t in a], .006, gold)
    for i in range(-4, 5): p.box(x + i * .0165 - .0045, y - .1 - (.018 if i == 0 else 0), x + i * .0165 + .0045, y - .092, gold, r=.002); tips.append(_candle(p, x + i * .0165, y - .1 - (.018 if i == 0 else 0), .045, '#e9eef8' if i % 2 else '#8fb1e8'))
    _flames(p, regions, 'menorah', tips)


def prop_kinara(p, kind, look, regions):
    x, y = _shelf(kind); wood = '#6b4326'; p.poly([(x - .075, y - .03), (x + .075, y - .03), (x + .05, y), (x - .05, y)], (mix(wood, '#ffffff', .15), wood)); tips = []
    for i in range(-3, 4): tips.append(_candle(p, x + i * .021, y - .03, .062, '#c0352f' if i < 0 else '#2b2a2c' if i == 0 else '#2f7a43'))      # black in the middle, red to the left, green to the right
    _flames(p, regions, 'kinara', tips)


def prop_diyas(p, kind, look, regions):
    tips = []; y0 = .945 if kind == 'den' else .945
    x, y = _shelf(kind); places = [(x + d, y - .002) for d in (-.12, -.06, 0, .06, .12)] + [(d, y0) for d in (.42, .5, .58, .66)]
    for a, b in places: p.poly([(a - .017, b - .018), (a + .02, b - .02), (a + .01, b), (a - .009, b)], ('#c8723a', '#8a4320'), soft=True); p.oval(a, b - .018, .015, .004, '#f1c66a'); tips.append([a + .012, b - .023])
    _flames(p, regions, 'diyas', tips)


def prop_lanterns(p, kind, look, regions):
    art = character('lantern')[0]; at = []
    for x, h in (((.345, .17), (.805, .15)) if kind == 'den' else ((.34, .15), (.46, .13), (.74, .14))):
        im = art.resize((int(art.width * h * p.h / art.height), int(h * p.h)), Image.LANCZOS); p.im.alpha_composite(im, (int(x * p.w - im.width / 2), 0)); at.append([x, round(h * .46, 3)])
    regions.append({'id': 'lanterns', 'type': 'lamp', 'points': at})


def prop_flowers(p, kind, look, regions):
    x, y = (.86, .7) if kind == 'den' else (.6, .77); p.poly([(x - .011, y - .06), (x + .011, y - .06), (x + .014, y), (x - .014, y)], ('#eef3f6', '#a9bac4'))
    for i, (dx, dy) in enumerate(((-.022, -.12), (0, -.145), (.022, -.12), (-.011, -.1), (.012, -.1))): p.line([(x, y - .05), (x + dx, y + dy)], .004, '#4f8a4a'); p.disc(x + dx, y + dy, .021, ('#e86a86', '#f4c04f', '#f3eef7', '#c94f7c', '#f08a5d')[i]); p.disc(x + dx, y + dy, .007, '#fbe9a5')


def prop_balloons(p, kind, look, regions):
    x, y = (.755, .71) if kind == 'den' else (.717, .64)      # tied to the arm of the sofa, or the bench
    for dx, dy, c in ((-.018, -.3, '#e2606a'), (.018, -.27, '#5aa0dc'), (0, -.37, '#f2c14e')): p.line([(x, y), (x + dx * .5, y + dy * .5), (x + dx, y + dy + .055)], .003, '#e9e3d8'); p.oval(x + dx, y + dy, .025, .06, (mix(c, '#ffffff', .2), mix(c, '#000000', .15))); p.oval(x + dx - .008, y + dy - .022, .005, .013, '#ffffff', turn=20, alpha=.5)


def prop_cake(p, kind, look, regions):
    x, y = (.861, .7) if kind == 'den' else (.575, .77); p.oval(x, y - .002, .035, .009, '#f5f1ea'); p.box(x - .028, y - .055, x + .028, y - .004, ('#f7d9dd', '#e3a7b1'), r=.008); p.box(x - .028, y - .06, x + .028, y - .042, '#fffaf2', r=.008)
    _flames(p, regions, 'cake candles', [_candle(p, x + d, y - .058, .028, c) for d, c in ((-.016, '#6fb1e0'), (0, '#f2c14e'), (.016, '#7cc08a'))])


def prop_ofrenda(p, kind, look, regions):
    x, y = _shelf(kind); tips = []
    for d in (-.125, -.1, -.075, -.05, .05, .075, .1, .125): p.disc(x + d, y - .012, .017, '#f29a2e'); p.disc(x + d, y - .012, .009, '#ffbe4d')
    for d in (-.03, .03): p.box(x + d - .02, y - .085, x + d + .02, y - .003, '#c79a45', r=.003); p.box(x + d - .016, y - .078, x + d + .016, y - .012, ('#f4ead8', '#d7c6a8'))      # empty frames, for the family's own photos
    for d in (-.0875, 0, .0875): tips.append(_candle(p, x + d, y - (.02 if d else 0), .045, '#f6f0e4'))
    _flames(p, regions, 'candles', tips)


def prop_bunting(p, kind, look, regions):
    a, b = ((.34, .03), (.82, .03)) if kind == 'den' else ((.22, .3), (.82, .3)); n = 13; dip = lambda t: a[1] + .16 * t * (1 - t) * 2
    p.line([(a[0] + (b[0] - a[0]) * t, dip(t)) for t in np.linspace(0, 1, 30)], .003, '#f3ead9')
    for i in range(n): t = (i + .5) / n; x = a[0] + (b[0] - a[0]) * t; p.poly([(x - .013, dip(t)), (x + .013, dip(t)), (x, dip(t) + .045)], ('#e2606a', '#f2c14e', '#5aa0dc', '#7cc08a')[i % 4])


def prop_baskets(p, kind, look, regions):
    x, y = _shelf(kind)
    for i, d in enumerate((-.09, -.065, -.04)): p.oval(x + d, y - .022, .013, .028, ('#f2a7b8', '#9ccbe8', '#f4d774')[i])
    p.poly([(x - .11, y - .025), (x - .02, y - .025), (x - .032, y), (x - .098, y)], ('#b98a54', '#8a6238'))


PROPS = tuple(k[5:] for k in list(globals()) if k.startswith('prop_'))
