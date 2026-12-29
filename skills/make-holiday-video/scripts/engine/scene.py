"""scene.json: what may be in it, reading it, checking it, and writing timeline.md from it.

Only the Python standard library is used here, so anything may import this file.
Places are fractions of the picture, 0 to 1, from the top left. Times are "m:ss" or plain seconds.
"""
import copy, difflib, json, math, os, re

VERSION = 1

# ---------------------------------------------------------------- the words that may be used
REGIONS = {
    'fire':     'a fireplace, campfire or fire bowl. Flames already in the picture come alive; an empty one gets drawn flames',
    'candles':  'one or more candle flames (points), or a pumpkin or lantern with a candle inside',
    'lamp':     'a lamp or lantern whose light breathes very slowly',
    'lights':   'string lights: found in the picture, or drawn along a "path"',
    'skyline':  'buildings with windows that switch on and off now and then',
    'sky':      'open sky: "show" says what falls or shines there',
    'steam':    'steam from a mug or pot; "box" is where it rises, the bottom edge is the rim',
    'falling':  'something that falls through the whole picture or one part of it: "show" says what',
    'screen':   'a screen, sign or blank wall ("corners") that shows the messages and photos in "screen"',
    'object':   'something solid, such as a sofa: nothing is drawn, but surprises can hide behind it',
}
SHOWS = ['snow', 'rain', 'stars', 'leaves', 'petals', 'confetti', 'hearts', 'embers']
DO = {      # what each surprise needs, and what it may have as well
    'peek':          (['who', 'behind'], ['place', 'side', 'size', 'flip', 'show', 'light', 'tilt']),
    'sit':           (['who', 'place'], ['behind', 'size', 'flip', 'light', 'shadow']),
    'lie':           (['who', 'place'], ['behind', 'size', 'flip', 'light', 'shadow']),
    'wave':          (['who', 'place'], ['behind', 'size', 'flip', 'light', 'shadow']),
    'walk':          (['who', 'from', 'to'], ['behind', 'size', 'flip', 'light', 'shadow']),
    'fly':           (['who', 'from', 'to'], ['behind', 'where', 'size', 'flip', 'light']),
    'giant':         (['who'], ['where', 'behind', 'side', 'size', 'flip', 'place', 'light']),
    'fireworks':     (['where'], ['colors', 'big', 'quiet']),
    'shooting-star': (['where'], []),
    'confetti':      ([], ['where', 'colors', 'behind']),
    'leaves':        ([], ['where', 'colors', 'behind']),
    'petals':        ([], ['where', 'colors', 'behind']),
    'hearts':        ([], ['where', 'colors', 'behind']),
    'dance':         (['where'], []),
    'message':       (['text'], ['where', 'photo', 'frame']),
}
SPRITES = ('peek', 'sit', 'lie', 'wave', 'walk', 'fly', 'giant')
SIDES = ['top', 'left', 'right', 'bottom']
BEDS = {'fire': 'a soft fire with small crackles', 'embers': 'a low, quiet fire', 'rain': 'steady rain', 'wind': 'soft winter wind',
        'crickets': 'a summer night', 'waves': 'slow waves on a beach', 'bells': 'a slow music box, composed by this program', 'none': 'no background sound'}
PLACES = ['left', 'center', 'right']
KINDS = ['pet', 'toy', 'drawing', 'thing']
FONTS = ['friendly', 'classic', 'bold', 'whimsical', 'spooky']
SCREEN_STYLES = ['glow', 'led', 'chalk', 'paper', 'plain']
SIZES = {'4k': [3840, 2160], '1440p': [2560, 1440], '1080p': [1920, 1080], '720p': [1280, 720]}

TOP = ['version', 'title', 'occasion', 'picture', 'size', 'fps', 'loop', 'repeat_to', 'regions', 'cutouts', 'events', 'screen', 'sound',
       'cards', 'countdown', 'font', 'seed', 'notes']
REGION_KEYS = ['id', 'type', 'box', 'polygon', 'polygons', 'corners', 'points', 'path', 'front', 'auto_front', 'show', 'style', 'strength',
               'glow', 'important', 'soft', 'notes', 'colors', 'amount']
CUTOUT_KEYS = ['id', 'file', 'name', 'kind', 'size', 'faces', 'eyes', 'ears', 'arm', 'tail', 'stay', 'notes']
EVENT_KEYS = ['at', 'do', 'for', 'say', 'who', 'notes']
CARD_KEYS = ['url', 'title', 'line', 'at', 'hold', 'place', 'size', 'notes']
COUNTDOWN_KEYS = ['zero_at', 'clock', 'label', 'after', 'start_card', 'notes', 'where', 'big']
SCREEN_KEYS = ['text', 'photo', 'caption', 'frame', 'for', 'notes']
SOUND_KEYS = ['bed', 'songs', 'bed_volume', 'song_volume', 'booms', 'notes']

DEFAULTS = {'version': 1, 'title': 'Holiday video', 'occasion': '', 'size': [3840, 2160], 'fps': 30, 'loop': '10:00', 'repeat_to': '30:00', 'regions': [],
            'cutouts': [], 'events': [], 'screen': [], 'sound': {'bed': 'fire', 'songs': []}, 'cards': [], 'countdown': None, 'font': 'friendly', 'seed': 1}
CARD_FADE = 1.5          # seconds a card takes to appear, and to go
QUIET = 40               # longest quiet stretch, in seconds, that guests put up with
SHORT = 12               # a surprise shorter than this is missed


class SceneError(Exception):
    """A problem to show as it is, in plain words."""


def secs(v):
    """"1:45", "1:02:03", "45" or 105 as seconds. None when it is not a time."""
    if isinstance(v, bool): return None
    if isinstance(v, (int, float)): return float(v) if math.isfinite(v) else None
    if not isinstance(v, str) or not re.fullmatch(r'(\d+:)?(\d+:)?\d+(\.\d+)?', v.strip()): return None
    t = 0.
    for p in v.strip().split(':'): t = t * 60 + float(p)
    return t


def clock(t):
    t = int(round(t)); h, m, s = t // 3600, t // 60 % 60, t % 60
    return f'{h}:{m:02d}:{s:02d}' if h else f'{m}:{s:02d}'


def number(v): return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
def is_point(p): return isinstance(p, (list, tuple)) and len(p) == 2 and all(map(number, p))
def is_poly(p): return isinstance(p, (list, tuple)) and len(p) >= 3 and all(map(is_point, p))
def is_box(b): return isinstance(b, (list, tuple)) and len(b) == 4 and all(map(number, b))


def guess(word, words):
    m = difflib.get_close_matches(str(word).lower(), [str(w) for w in words], 1, .55)
    return f' Did you mean "{m[0]}"?' if m else ''


class Report:
    """problems must be fixed before a video can be made. notes are worth a look."""
    def __init__(s): s.problems, s.notes = [], []
    def bad(s, m):
        if m not in s.problems: s.problems.append(m)
    def note(s, m):
        if m not in s.notes: s.notes.append(m)


def event_label(e, i): return f'Surprise {i + 1} ("{e.get("do", "?")}" at {e.get("at", "?")})' if isinstance(e, dict) else f'Surprise {i + 1}'


def load(path):
    """The scene as written, or a SceneError in plain words."""
    if os.path.isdir(path): path = os.path.join(path, 'scene.json')
    if not os.path.exists(path): raise SceneError(f'There is no scene.json here ({os.path.abspath(path)}). Run this from the folder that holds it, or add --scene and its path.')
    try:
        with open(path, encoding='utf-8-sig') as f: d = json.load(f)
    except json.JSONDecodeError as e: raise SceneError(f'scene.json has a typing mistake on line {e.lineno}, near character {e.colno}: {e.msg}. Look for a missing comma or quote there.')
    except UnicodeDecodeError: raise SceneError('scene.json is not saved as plain text (UTF-8). Save it again as UTF-8.')
    if not isinstance(d, dict): raise SceneError('scene.json must be one { ... } with names inside.')
    return d


def check(raw, folder='.', files=True):
    """(scene with every default filled in and times in seconds, Report). The scene is only safe to draw when there are no problems."""
    r = Report(); s = copy.deepcopy(DEFAULTS); s.update({k: v for k, v in raw.items() if v is not None or k == 'countdown'})

    def words(d, allowed, where):
        for k in d:
            if k not in allowed: r.bad(f'{where}: "{k}" is not a word I know.{guess(k, allowed)} Allowed here: {", ".join(allowed)}.')

    def one_of(v, allowed, where):
        if v in allowed: return True
        r.bad(f'{where}: "{v}" is not one of the choices.{guess(v, allowed)} Choose from: {", ".join(allowed)}.'); return False

    def num(d, k, lo, hi, where):
        if k in d and d[k] is not None and not (number(d[k]) and lo <= d[k] <= hi): r.bad(f'{where}: "{k}" must be a number from {lo:g} to {hi:g}, not {d[k]!r}.'); d[k] = lo

    def place(pts, where, edge=0.):
        for p in pts:
            if not (-edge <= p[0] <= 1 + edge and -edge <= p[1] <= 1 + edge):
                big = max(abs(p[0]), abs(p[1])) > 2
                r.bad(f'{where}: the place [{p[0]:g}, {p[1]:g}] is outside the picture. ' + ('These look like pixels. Divide by the picture\'s width and height, to get fractions from 0 to 1.' if big else 'Places run from 0 to 1.')); return False
        return True

    def known(v, d): return isinstance(v, str) and v in d

    def there(name, where, what):
        if not isinstance(name, str) or not name.strip(): r.bad(f'{where}: {what} needs a file name.'); return
        if files and not os.path.isfile(os.path.join(folder, name)): r.bad(f'{where}: the file "{name}" is not in the folder. Put it next to scene.json, or correct the name.')

    def listed(k):
        v = s[k]
        if not isinstance(v, list): r.bad(f'"{k}" must be a list: [ ... ].'); s[k] = v = []
        for i, x in enumerate(v):
            if not isinstance(x, dict): r.bad(f'"{k}", item {i + 1}: must be {{ ... }}.')
        s[k] = [x for x in v if isinstance(x, dict)]; return s[k]

    # the whole video
    words(raw, TOP, 'scene.json')
    if s['version'] != VERSION: r.bad(f'"version" is {s["version"]!r}, and this video maker reads version {VERSION}. Set it to {VERSION}.')
    if 'picture' not in raw: r.bad('"picture" is missing: name the room picture, for example "picture": "room.png".')
    else: there(raw['picture'], '"picture"', 'the room picture')
    z = s['size']
    if isinstance(z, str):
        if one_of(z.lower(), list(SIZES), '"size"'): z = SIZES[z.lower()]
    if not (isinstance(z, list) and len(z) == 2 and all(isinstance(v, int) and not isinstance(v, bool) and v % 2 == 0 and 240 <= v <= 4320 or v == 7680 for v in z)):
        if not isinstance(z, str): r.bad('"size" must be two even numbers such as [3840, 2160] (4K) or [1920, 1080].')
        z = [1920, 1080]
    s['size'] = list(z)
    if s['fps'] not in (24, 25, 30, 50, 60): r.bad('"fps" must be 24, 25, 30, 50 or 60. 30 is right for almost everyone.'); s['fps'] = 30
    for k, lo, hi in (('loop', 10, 3600), ('repeat_to', 10, 4 * 3600)):
        t = secs(s[k])
        if t is None or not lo <= t <= hi: r.bad(f'"{k}" must be a time such as "{DEFAULTS[k]}", from {clock(lo)} to {clock(hi)}.'); t = secs(DEFAULTS[k])
        s[k] = t
    T = s['loop']
    if abs(T - round(T)) > 1e-9: r.bad('"loop" must be a whole number of seconds.'); T = s['loop'] = float(round(T))
    if s['countdown'] and s['repeat_to'] != T:
        if 'repeat_to' in raw: r.note('A countdown can only happen once, so the video is not repeated: "repeat_to" is ignored.')
        s['repeat_to'] = T
    n = s['repeat_to'] / T
    if n < 1 or abs(n - round(n)) > 1e-9:
        n = max(1, round(n)); r.note(f'The video repeats a whole number of times, so it will be {clock(n * T)} long, not {clock(s["repeat_to"])}.'); s['repeat_to'] = n * T
    s['repeats'] = int(round(n))
    one_of(s['font'], FONTS, '"font"')

    # regions
    ids = {}
    for i, g in enumerate(listed('regions')):
        w = f'Region "{g.get("id", i + 1)}"'; words(g, REGION_KEYS, w); g.setdefault('id', f'region{i + 1}'); kind = g.get('type')
        if not isinstance(g['id'], str): r.bad(f'{w}: "id" must be a word in quotes.'); g['id'] = str(g['id'])
        if g['id'] in ids: r.bad(f'Two regions are called "{g["id"]}". Give each its own id.')
        ids[g['id']] = g
        if not one_of(kind, list(REGIONS), f'{w}, "type"'): kind = g['type'] = 'object'
        shapes = [k for k in ('box', 'polygon', 'polygons', 'corners', 'points', 'path') if k in g]
        for k in shapes:
            v = g[k]
            if k == 'box':
                if not is_box(v): r.bad(f'{w}: "box" is [left, top, right, bottom], four fractions such as [0.05, 0.6, 0.2, 0.8].'); g.pop(k); continue
                if v[2] <= v[0] or v[3] <= v[1]: r.bad(f'{w}: "box" is [left, top, right, bottom], so the third number must be larger than the first, and the fourth larger than the second.'); g.pop(k); continue
                place([v[:2], v[2:]], w)
            elif k in ('polygon', 'corners'):
                if not is_poly(v): r.bad(f'{w}: "{k}" is a list of at least three points, such as [[0.4, 0.1], [0.9, 0.1], [0.9, 0.4]].'); g.pop(k); continue
                if k == 'corners' and len(v) != 4: r.bad(f'{w}: "corners" is four points: top left, top right, bottom right, bottom left.'); g.pop(k); continue
                place(v, w)
            elif k == 'polygons':
                if not (isinstance(v, list) and v and all(map(is_poly, v))): r.bad(f'{w}: "polygons" is a list of polygons, each a list of points.'); g.pop(k); continue
                place([p for q in v for p in q], w)
            else:
                if not (isinstance(v, list) and v and all(map(is_point, v))): r.bad(f'{w}: "{k}" is a list of points, such as [[0.31, 0.52], [0.36, 0.52]].'); g.pop(k); continue
                place(v, w)
        area = any(k in g for k in ('box', 'polygon', 'polygons', 'corners'))
        need = {'screen': ('corners', 'box'), 'lights': ('box', 'polygon', 'polygons', 'points', 'path'), 'candles': ('points', 'box', 'polygon', 'polygons'), 'lamp': ('box', 'polygon', 'polygons', 'points')}
        if kind in need:
            if not any(k in g for k in need[kind]): r.bad(f'{w}: a "{kind}" region needs one of: {", ".join(need[kind])}.')
        elif kind != 'falling' and not area: r.bad(f'{w}: say where it is, with "box" or "polygon".')
        if kind in ('sky', 'falling'):
            sh = g.get('show', ['snow'] if kind == 'falling' else []); sh = [sh] if isinstance(sh, str) else sh; g['show'] = sh if isinstance(sh, list) else []
            for x in g['show']: one_of(x, SHOWS, f'{w}, "show"')
        elif 'show' in g: r.bad(f'{w}: "show" is only for "sky" and "falling" regions.')
        if 'style' in g:
            if kind == 'screen': one_of(g['style'], SCREEN_STYLES, f'{w}, "style"')
            elif kind == 'fire': one_of(g['style'], ['alive', 'draw'], f'{w}, "style"')
            elif kind == 'candles': one_of(g['style'], ['alive', 'draw', 'glow'], f'{w}, "style"')
            else: r.bad(f'{w}: "style" is only for fire, candles and screen regions.')
        num(g, 'strength', 0, 3, w); num(g, 'glow', 0, 3, w); num(g, 'soft', 0, .1, w); num(g, 'amount', .1, 4, w)
        for k in ('important', 'auto_front'):
            if k in g and not isinstance(g[k], bool): r.bad(f'{w}: "{k}" must be true or false.')
        if 'front' in g:
            f = g['front']
            if isinstance(f, str) or is_box(f) or is_poly(f): g['front'] = f = [f]
            if not (isinstance(f, list) and all(isinstance(x, str) or is_box(x) or is_poly(x) for x in f)): r.bad(f'{w}: "front" lists what stands in front: region ids, boxes or polygons.'); g['front'] = []
    for g in s['regions']:
        for x in g.get('front', []):
            if isinstance(x, str) and x not in ids: r.bad(f'Region "{g["id"]}": "front" names "{x}", but no region has that id.{guess(x, ids)}')
    of = lambda *k: [i for i, g in ids.items() if g['type'] in k]

    # cutouts
    cuts = {}
    for i, c in enumerate(listed('cutouts')):
        w = f'Cutout "{c.get("id", i + 1)}"'; words(c, CUTOUT_KEYS, w); c.setdefault('id', f'cutout{i + 1}'); c['id'] = str(c['id'])
        if c['id'] in cuts: r.bad(f'Two cutouts are called "{c["id"]}". Give each its own id.')
        cuts[c['id']] = c; there(c.get('file'), w, 'it'); c.setdefault('name', str(c['id'])); c.setdefault('kind', 'pet')
        if c['kind'] == 'person': r.bad(f'{w}: real people are not cut out and moved around. Show them in an untouched framed photo instead: add {{"photo": "file.jpg"}} to "screen".')
        else: one_of(c['kind'], KINDS, f'{w}, "kind"')
        num(c, 'size', .01, 1.5, w)
        if 'faces' in c: one_of(c['faces'], ['left', 'right', 'front'], f'{w}, "faces"')
        for k, n in (('eyes', 3), ('ears', 3)):
            if k in c and not (isinstance(c[k], list) and all(isinstance(e, list) and len(e) == n and all(map(number, e)) for e in c[k])): r.bad(f'{w}: "{k}" is a list of [across, down, radius], as fractions of the cutout picture, such as [[0.42, 0.21, 0.03]].'); c.pop(k)
        for k in ('arm', 'tail'):
            if k in c and not (isinstance(c[k], list) and len(c[k]) == 2 and all(map(is_point, c[k]))): r.bad(f'{w}: "{k}" is two points on the cutout picture: where it joins the body, then its tip.'); c.pop(k)

    # surprises
    ev = listed('events')
    for i, e in enumerate(ev):
        w = event_label(e, i); d = e.get('do'); d = d.replace('_', '-') if isinstance(d, str) else d; e['do'] = d
        t = secs(e.get('at')); L = secs(e.get('for', 12 if d in ('fireworks', 'confetti', 'message') else 15))
        if t is None: r.bad(f'{w}: "at" must be a time such as "1:45".')
        if L is None or L <= 0: r.bad(f'{w}: "for" is how many seconds it lasts, such as 15.'); L = 15.
        e['start'], e['long'] = t if t is not None else 0., L; e['end'] = e['start'] + L
        if not one_of(d, list(DO), f'{w}, "do"'): e['bad'] = True; continue
        need, may = DO[d]; words(e, EVENT_KEYS + need + may + ['start', 'long', 'end', 'bad'], w)
        for k in need:
            if k not in e: r.bad(f'{w}: "{d}" also needs "{k}".' + (f' Regions: {", ".join(ids) or "none yet"}.' if k in ('behind', 'where') else '')); e['bad'] = True
        if e['start'] >= T: r.bad(f'{w}: it starts after the loop ends at {clock(T)}. Move it earlier, or make "loop" longer.')
        elif e['end'] > T: r.bad(f'{w}: it would still be going at {clock(T)}, where the loop starts over, and would jump. Start it by {clock(math.floor(T - L))}.')
        if d in SPRITES and 'who' in e and not known(e['who'], cuts): r.bad(f'{w}: "who" is "{e["who"]}", but no cutout has that id.{guess(e["who"], cuts)}'); e['bad'] = True
        if 'behind' in e and not known(e['behind'], ids): r.bad(f'{w}: "behind" is "{e["behind"]}", but no region has that id.{guess(e["behind"], ids)} Add one for it, for example {{"id": "{e["behind"]}", "type": "object", "polygon": [...]}}.'); e['bad'] = True
        if 'where' in e:
            if not known(e['where'], ids): r.bad(f'{w}: "where" is "{e["where"]}", but no region has that id.{guess(e["where"], ids)}'); e['bad'] = True
            elif d in ('fireworks', 'shooting-star') and ids[e['where']]['type'] not in ('sky', 'skyline'): r.bad(f'{w}: "where" must be a sky region.')
            elif d == 'dance' and ids[e['where']]['type'] != 'lights': r.bad(f'{w}: "where" must be a "lights" region.')
        if d == 'message' and not of('screen'): r.bad(f'{w}: there is no "screen" region to show it on. Add one.')
        if d == 'message' and 'photo' in e: there(e['photo'], w, '"photo"')
        if not isinstance(e.get('frame', True), bool): r.bad(f'{w}: "frame" is true or false.')
        for k in ('place', 'from', 'to'):
            if k in e:
                if not is_point(e[k]): r.bad(f'{w}: "{k}" is one point, [across, down], such as [0.4, 0.8].'); e['bad'] = True
                elif not place([e[k]], f'{w}, "{k}"', .35 if k != 'place' else 0.): e['bad'] = True
        if 'side' in e: one_of(e['side'], SIDES, f'{w}, "side"')
        num(e, 'size', .01, 1.5, w); num(e, 'show', .05, 1, w); num(e, 'light', .2, 2, w); num(e, 'tilt', -45, 45, w); num(e, 'shadow', 0, 2, w)
        if 'say' in e and not (isinstance(e['say'], str) and e['say'].strip()): r.bad(f'{w}: "say" must be a sentence.'); e.pop('say')
        if 'say' not in e and not e.get('bad') and d != 'message': r.note(f'{w} has no "say", so guests\' questions will use: "{sentence(e, cuts)}".')
        if L < SHORT and d in SPRITES: r.note(f'{w} lasts {L:g} seconds. Guests miss anything under {SHORT}. 15 to 20 is better.')

    # pets that are in the room all the time
    s['stays'] = []
    for c in s['cutouts']:
        g = c.get('stay')
        if g is None: continue
        w = f'Cutout "{c["id"]}", "stay"'
        if not isinstance(g, dict): r.bad(f'{w}: must be {{"do": "lie", "place": [0.3, 0.9]}}.'); continue
        words(g, ['do', 'say', 'notes'] + DO['lie'][0][1:] + DO['lie'][1], w); g.setdefault('do', 'lie'); one_of(g['do'], ['lie', 'sit'], w)
        if not is_point(g.get('place')): r.bad(f'{w}: "place" is one point, [across, down], such as [0.3, 0.9].'); continue
        place([g['place']], w); num(g, 'size', .01, 1.5, w)
        if 'behind' in g and not known(g['behind'], ids): r.bad(f'{w}: "behind" is "{g["behind"]}", but no region has that id.{guess(g["behind"], ids)}'); continue
        if any(e.get('who') == c['id'] for e in ev): r.bad(f'"{c["id"]}" stays in the room all the time and also does a surprise, so it would be in two places at once. Take out one of them.')
        s['stays'].append(dict(g, who=c['id'], start=0., long=T, end=T, at='', stay=True))

    # one at a time
    order = sorted((e for e in ev if e.get('start') is not None), key=lambda e: e['start'])
    for a, b in zip(order, order[1:]):
        if b['start'] < a['end'] - 1e-6 and {a['do'], b['do']} != {'fireworks', 'confetti'}:      # those two belong together at midnight
            r.bad(f'Two surprises overlap: "{a["do"]}" at {clock(a["start"])} lasts until {clock(a["end"])}, but "{b["do"]}" starts at {clock(b["start"])}. Guests can only watch one. Move the second to {clock(math.ceil(a["end"]) + 10)} or later.')

    # the screen
    for i, m in enumerate(listed('screen')):
        w = f'Screen item {i + 1}'; words(m, SCREEN_KEYS, w)
        if not (m.get('text') or m.get('photo')): r.bad(f'{w}: give it a "text" or a "photo".')
        if m.get('photo'): there(m['photo'], w, '"photo"')
        if not isinstance(m.get('frame', True), bool): r.bad(f'{w}: "frame" is true or false.')
        m['for'] = secs(m.get('for', 12)) or 12.
    if s['screen'] and not of('screen'): r.bad('There are messages in "screen", but no region of type "screen" to show them on. Add one with "corners", or empty the list.')
    if of('screen') and not s['screen'] and not s['countdown']: r.note('There is a screen region but nothing in "screen", so it stays as it is in the picture.')

    # sound
    sd = s['sound'] if isinstance(s['sound'], dict) else {}
    if not isinstance(s['sound'], dict): r.bad('"sound" must be {"bed": "fire", "songs": []}.')
    words(sd, SOUND_KEYS, '"sound"'); s['sound'] = sd = {'bed': 'fire', 'songs': [], 'booms': True} | sd
    b = sd['bed']; sd['bed'] = b = [b] if isinstance(b, str) else b if isinstance(b, list) else [str(b)]
    for x in b: one_of(x, list(BEDS), '"sound", "bed"')
    if not isinstance(sd['songs'], list): r.bad('"songs" must be a list of file names.'); sd['songs'] = []
    for x in sd['songs']: there(x, '"songs"', 'each song')
    if all(x == 'none' for x in b) and not sd['songs']: r.note('There is no sound: "bed" is "none" and there are no songs. If that is not on purpose, choose a "bed" such as "fire".')
    num(sd, 'bed_volume', 0, 2, '"sound"'); num(sd, 'song_volume', 0, 2, '"sound"')

    # QR cards
    shown = []
    for i, c in enumerate(listed('cards')):
        w = f'QR card "{c.get("title", i + 1)}"'; words(c, CARD_KEYS, w); u = c.get('url')
        if not isinstance(u, str) or not re.match(r'https?://[^\s/]+\.[^\s]+$', u): r.bad(f'{w}: "url" is {u!r}, which is not a web address yet. Put in the real link (https://...), or take the card out of "cards".')
        elif len(u) > 200: r.note(f'{w}: the link is {len(u)} characters long, which makes a dense code that is hard to scan. Use a shorter link.')
        c.setdefault('title', 'Scan me'); c.setdefault('line', ''); c.setdefault('place', 'right'); one_of(c['place'], PLACES, f'{w}, "place"')
        num(c, 'size', .15, .7, w); num(c, 'hold', 5, 600, w); hold = c['hold'] = float(c.get('hold', 40))
        at = c.get('at'); at = at if isinstance(at, list) else [at]; c['starts'] = []
        if hold < 25: r.note(f'{w} shows for {hold:g} seconds. People need about 40 to find a phone and scan.')
        for a in at:
            t = secs(a)
            if t is None: r.bad(f'{w}: "at" is a list of times such as ["0:35"].'); continue
            end = t + hold + 2 * CARD_FADE
            if end > T: r.bad(f'{w}: at {clock(t)} it would still be up at {clock(T)}, where the loop starts over. Start it by {clock(math.floor(T - hold - 2 * CARD_FADE))}.')
            c['starts'].append(t); shown.append((t, end, c['title'], c))
    shown.sort(key=lambda q: q[0])
    for a, b in zip(shown, shown[1:]):
        if b[0] < a[1]: r.bad(f'Two QR cards are up at once near {clock(b[0])}. Move the second to {clock(math.ceil(a[1]) + 1)} or later.')
    s['shown'] = [q[:3] for q in shown]
    for a, b, title, _ in shown:
        for e in order:
            if a < e['end'] and e['start'] < b and e['do'] in SPRITES: r.note(f'The QR card "{title}" is up from {clock(a)} to {clock(b)}, during the "{e["do"]}" at {clock(e["start"])}. People looking for a phone will miss it.')

    # no long quiet stretches. A QR card gives people something to do, so it counts
    if order:
        busy = sorted([(e['start'], e['end']) for e in order] + [q[:2] for q in shown]); gaps = []; end = busy[0][1]
        for a, b in busy[1:]:
            gaps.append((end, a)); end = max(end, b)
        if not s['countdown']: gaps.append((end, busy[0][0] + T))
        long = [(a, b) for a, b in gaps if b - a > QUIET + .5]
        if long:
            show = ', '.join(f'{clock(a)} to {clock(b)}' if b <= T else f'{clock(a)} to the end and on to {clock(b - T)}' for a, b in long[:6]) + (f' and {len(long) - 6} more' if len(long) > 6 else '')
            r.note(f'Quiet for more than {QUIET} seconds: {show}. Guests stop watching. Add a surprise there.')
    else: r.note('There are no surprises yet, so guests have nothing to spot.')

    # countdown
    c = s['countdown']
    if c is not None:
        if not isinstance(c, dict): r.bad('"countdown" must be null, or {"zero_at": "10:00", "clock": "12:00 AM"}.'); s['countdown'] = None
        else:
            words(c, COUNTDOWN_KEYS, '"countdown"'); z = secs(c.get('zero_at'))
            if z is None: r.bad('"countdown": "zero_at" says where in the video the big moment is, such as "10:00".'); z = 60.
            if z % 60: r.note(f'The big moment is at {clock(z)} in the file. A whole minute is much easier to line up with a real clock.')
            if z >= T: r.bad(f'"countdown": the big moment at {clock(z)} is past the end of the video. Make "loop" longer than that, for example {clock(z + 300)}.')
            c['zero'] = z; c.setdefault('clock', '12:00 AM'); c.setdefault('label', 'MIDNIGHT IN'); c.setdefault('start_card', True); c.setdefault('big', True)
            if parse_clock(c['clock']) is None: r.bad('"countdown": "clock" is the real time of the big moment, such as "12:00 AM".'); c['clock'] = '12:00 AM'
            a = c.get('after', ['Happy New Year!']); c['after'] = [a] if isinstance(a, str) else a
            if 'where' in c and c['where'] not in of('screen'): r.bad('"countdown": "where" must name a screen region.')
            for e in order:
                if e['do'] in SPRITES and e['start'] < z + 5 and e['end'] > z - 15: r.note(f'The "{e["do"]}" at {clock(e["start"])} competes with the big moment at {clock(z)}. Keep the last seconds clear.')
    s['folder'] = os.path.abspath(folder); s['ids'] = ids; s['cuts'] = cuts
    return s, r


def parse_clock(v):
    """"11:50 PM" or "23:50" as seconds after midnight."""
    m = re.fullmatch(r'\s*(\d{1,2}):(\d\d)(?::(\d\d))?\s*([AaPp])?\.?[Mm]?\.?\s*', str(v))
    if not m: return None
    h = int(m[1])
    if m[4]:
        if not 1 <= h <= 12: return None
        h = h % 12 + (12 if m[4] in 'pP' else 0)
    return None if h > 23 or int(m[2]) > 59 else h * 3600 + int(m[2]) * 60 + int(m[3] or 0)


def say_clock(t, seconds=True):
    t = int(t) % 86400; h, m, s = t // 3600, t // 60 % 60, t % 60
    return f'{h % 12 or 12}:{m:02d}' + (f':{s:02d}' if seconds else '') + (' PM' if h >= 12 else ' AM')


def sentence(e, cuts):
    """What happens, in words, when nobody wrote it."""
    if e.get('say'): return e['say'].strip()
    who = cuts.get(e.get('who'), {}).get('name', e.get('who', 'something')); who = who[:1].upper() + who[1:]; b = f' the {e["behind"]}' if e.get('behind') else ''
    return {'peek': f'{who} peeks out from behind{b}', 'sit': f'{who} sits down in the room', 'lie': f'{who} takes a nap', 'wave': f'{who} waves', 'walk': f'{who} walks past',
            'fly': f'{who} flies past', 'giant': f'{who} looks in, as big as a giant', 'fireworks': 'Fireworks go off', 'shooting-star': 'A shooting star crosses the sky',
            'confetti': 'Confetti falls', 'leaves': 'Leaves blow through', 'petals': 'Petals float down', 'hearts': 'Hearts float down', 'dance': 'The string lights dance',
            'message': f'The screen says: {e.get("text", "")}'}[e['do']]


def timeline(s):
    """timeline.md: the only source of facts for the quiz. Say nothing here that is not in the scene."""
    T, n = s['loop'], s['repeats']; cell = lambda x: re.sub(r'\s+', ' ', str(x)).replace('|', '/').strip()
    o = [f'# Timeline: {cell(s["title"])}', '', f'Video length: {clock(T * n)}. ' + (f'One round is {clock(T)} and plays {n} times, so everything happens {n} times.' if n > 1 else 'Everything happens once.'),
         'Written by the video maker from scene.json. Do not edit: run `check` again instead.', '', '## Surprises', '', '| Time | Seconds | Who | What happens | Again at |', '|---|---|---|---|---|']
    for e in sorted(s['events'], key=lambda e: e['start']):
        who = s['cuts'].get(e.get('who'), {}).get('name', '-'); again = ', '.join(clock(e['start'] + k * T) for k in range(1, n)) or '-'
        o.append(f'| {clock(e["start"])} | {e["long"]:g} | {cell(who)} | {cell(sentence(e, s["cuts"]))} | {again} |')
    c = s['countdown']
    if c: o += ['', '## Countdown', '', f'- {clock(c["zero"])}: the countdown reaches zero ({cell(c["clock"])} on a real clock).'] + [f'- Afterwards the screen says: {cell(a)}' for a in c['after']]
    if s['screen']: o += ['', '## On the screen, in this order, over and over', ''] + [f'- "{cell(m["text"])}"' if m.get('text') else f'- A framed photo' + (f': {cell(m["caption"])}' if m.get('caption') else '') for m in s['screen']]
    say = {'fire': 'A fire burns', 'candles': 'Candles flicker', 'lamp': 'A lamp glows', 'lights': 'String lights twinkle', 'skyline': 'Windows in the buildings switch on and off', 'steam': 'Steam rises'}
    al = [say[g['type']] for g in s['regions'] if g['type'] in say] + [f'{x.capitalize()} in the {"sky" if g["type"] == "sky" else "room"}' for g in s['regions'] if g['type'] in ('sky', 'falling') for x in g['show']]
    al = [e.get('say') or f'{s["cuts"][e["who"]]["name"]} {"lies" if e["do"] == "lie" else "sits"} in the room' for e in s['stays']] + al
    if al: o += ['', '## There all the time', ''] + [f'- {x}' for x in dict.fromkeys(al)]
    if s['shown']: o += ['', '## QR cards', '', '| Time | Until | Title |', '|---|---|---|'] + [f'| {clock(a)} | {clock(b)} | {cell(t)} |' for a, b, t in s['shown']]
    return '\n'.join(o) + '\n'
