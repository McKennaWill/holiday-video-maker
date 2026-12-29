#!/usr/bin/env python3
"""The easy start: ideas, the starting picture, and a first scene.json for the video maker.

  python3 start.py ready WORK [--folder PATH]      can this place make the video, and can a big file be saved in PATH?
  python3 start.py list                           every occasion there are ideas for
  python3 start.py ideas OCCASION                 its three rooms, with the words for an image maker, and its surprises
  python3 start.py picture FILE WORK              checks the person's picture and saves it as WORK/room.png
  python3 start.py draw OCCASION WORK [--room den|porch]     no picture? draws a room, and writes its scene.json
  python3 start.py plan OCCASION WORK [--quiz] [--countdown] fills scene.json with a whole show
  python3 start.py character NAME WORK [--wearing glasses|hat] draws one more character, ready to use in a surprise

WORK is the folder for this video, never inside the plugin. Every command ends in ..._OK or ..._PROBLEM.
"""
import argparse, importlib.util, json, os, re, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PLUGIN = HERE.parents[2]
WORDS_FOR_ALL = ('Wide TV shape, 16:9, landscape, the largest size you can make. Like a photograph. Seen straight on from the front, a little above the floor. '
                 'Keep the wall, the sky or window and the floor open and uncluttered. Show the sofa, bench or table in front whole, not cut off by the edge. '
                 'No people, no animals, no writing, no logos, no border.')
SLOW = {'peek': 16, 'sit': 18, 'wave': 16, 'walk': 18, 'fly': 16, 'giant': 18, 'fireworks': 16, 'shooting-star': 12, 'message': 14, 'dance': 16}
QR_ROOM = 54      # a quiet stretch long enough for a QR code: 40 seconds, its fades, and a pause on each side


class Fix(Exception): pass


ALSO = {'mother': 'parents', 'mothers': 'parents', 'father': 'parents', 'fathers': 'parents', 'xmas': 'christmas', 'chinese': 'lunar', 'tet': 'lunar', 'eid': 'ramadan', 'muertos': 'dead', 'july': 'national', 'independence': 'national', 'super': 'game', 'football': 'game', 'wedding': 'anniversary', 'shower': 'baby'}      # other words for the same day


def occasion(name):
    known = sorted(p.stem for p in (HERE / 'occasions').glob('*.json')); key = re.sub(r'[^a-z]+', '-', name.lower()).strip('-')
    if key not in known:
        words = lambda x: {ALSO.get(w, w)[:6] for w in x.split('-') if len(w) > 2 and w not in ('day', 'the', 'new', 'eve', 'and', 'happy')}
        near = sorted((k for k in known if words(k) & words(key)), key=lambda k: (-len(words(k) & words(key)), len(words(k))))
        raise Fix(f'There are no ready ideas called "{name}". ' + (f'Did you mean {near[0]}? ' if near else '') + 'Use one of: ' + ', '.join(known) + '. For anything else use cozy-evening and change its words.')
    return json.loads((HERE / 'occasions' / f'{key}.json').read_text(encoding='utf-8'))


def folder(path, make=True):
    p = Path(path).resolve()
    if PLUGIN == p or PLUGIN in p.parents: raise Fix('The video needs its own folder outside the plugin, or an update would delete it.')
    if make: p.mkdir(parents=True, exist_ok=True)
    return p


def tools():
    """The video maker's own installer, so nobody installs anything by hand."""
    sys.path.insert(0, str(HERE.parent / 'scripts'))
    try: from engine import boot; return boot
    except ImportError: return None


def write(work, scene):
    part = work / 'scene.json.part'; part.write_text(json.dumps(scene, ensure_ascii=False, indent=1) + '\n', encoding='utf-8'); os.replace(part, work / 'scene.json')


# ---------------------------------------------------------------- is this a place that can do it?
def ready(a):
    work = folder(a.work); bad = []
    boot = tools()
    if boot and not boot.ready(again=False): bad.append('The drawing tools are not in place yet. See the line above.')
    if sys.version_info < (3, 10): bad.append(f'Python {sys.version.split()[0]} is too old. 3.10 or newer is needed.')
    free = shutil.disk_usage(work).free / 1e9; cores = len(os.sched_getaffinity(0)) if hasattr(os, 'sched_getaffinity') else os.cpu_count() or 1
    try: ram = os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 1e9
    except (AttributeError, ValueError, OSError): ram = None
    if free < 5: bad.append(f'Only {free:.1f} GB of space is free here. A video needs at least 5 GB while it is made, and 15 GB is comfortable. Use another folder or free some space.')      # the pieces, one round, and the finished file with every round in full
    print(f'{cores} processors, ' + (f'{ram:.0f} GB of memory, ' if ram else '') + f'{free:.0f} GB free in {work}')
    if free < 15 or (ram and ram < 7) or cores < 4: print('NOTE  This is a small machine. Use "size": "1080p", which still looks good on a TV and is about four times quicker than 4K.')
    print('NOTE  The finished file can be far larger than an ordinary chat hands over (30 MB). Work in a folder the person can open on their own computer, or agree on another way to give it to them first.')
    if a.folder and Path(a.folder).is_dir() and (room := shutil.disk_usage(a.folder).free / 1e9) < 2: bad.append(f'Only {room:.1f} GB of space is free in {a.folder}. The finished video needs about 1 GB there, and 2 GB to be safe. Free some space or use another folder.')
    if a.folder and not bad:      # the folder the finished video goes to, which may be on another computer
        t = Path(a.folder) / 'holiday-video-test.tmp'
        try:
            with open(t, 'wb') as f:
                for _ in range(100): f.write(os.urandom(1 << 20))
            if t.stat().st_size != 100 << 20: bad.append(f'A test file of 100 MB did not arrive whole in {a.folder}. Use another folder.')
            else: print(f'A test file of 100 MB was saved in {a.folder} and removed again.')
        except OSError as e: bad.append(f'A test file of 100 MB could not be saved in {a.folder} ({e.strerror}). Is the folder connected, and is the Claude app open on that computer?')
        finally: t.unlink(missing_ok=True)
    return bad


# ---------------------------------------------------------------- ideas
def listing(a):
    for p in sorted((HERE / 'occasions').glob('*.json')): d = json.loads(p.read_text(encoding='utf-8')); print(f'{d["id"]:16} {d["name"]}. {d["when"]}.')


def ideas(a):
    d = occasion(a.occasion); print(f'{d["name"]}. {d["when"]}.\nKEEP IN MIND  {d["care"]}')
    if d.get('ask'): print(f'ASK  {d["ask"]}')
    for i, r in enumerate(d['rooms'], 1): print(f'\nROOM {i}: {r["name"]}. {r["why"]}\nWORDS TO PASTE: {r["words"]}. {WORDS_FOR_ALL}')
    print('\nSURPRISES ("pet" is the family\'s own pet when there is one)')
    for e in d['surprises']: print(f'- {e["do"]}: ' + e['say'].format(who=e.get('who', ''), behind='sofa', where='window'))
    print('\nMESSAGES  ' + ' / '.join(d['messages']))


# ---------------------------------------------------------------- the person's picture
def picture(a):
    import numpy as np
    from PIL import Image, ImageOps
    work = folder(a.work)
    try: import pillow_heif; pillow_heif.register_heif_opener()
    except ImportError: pass
    try: im = ImageOps.exif_transpose(Image.open(a.file)).convert('RGB')
    except FileNotFoundError: raise Fix(f'There is no picture at {a.file}.')
    except Exception:
        if str(a.file).lower().endswith(('.heic', '.heif')): raise Fix('This is an iPhone picture this computer cannot open yet. Run: pip install pillow-heif, then try again. Or ask for it as a JPEG.')
        raise Fix('This file does not open as a picture. Ask the person to save it as a PNG or JPEG and send it again.')
    w, h = im.size; shape = w / h; bad, notes = [], []
    if shape < 1.2: bad.append('It is square or taller than wide, and a TV is wide. Ask the image maker: "Make the same picture again in a wide TV shape, 16:9." For a phone photo, turn the phone sideways.')
    if w < 1000: bad.append(f'It is only {w} dots wide, so it would look blurry on a TV. It was probably shrunk on the way: use the download button of the image maker, not a screenshot, and send it as a file.')
    elif w < 1800: notes.append(f'It is {w} dots wide. That works and will look a little soft on a big TV. Bigger is better if the image maker offers it. Use "size": "1080p".')
    g = np.asarray(im.convert('L').resize((480, max(1, round(480 / shape))), Image.LANCZOS), float)
    if g.std() < 12: bad.append('It is almost all one shade, so there is nothing to bring to life. Check that the right picture was sent.')
    elif g.mean() < 22: notes.append('It is very dark. A brighter version will look better on a TV in a lit room.')
    elif g.mean() > 200: notes.append('It is very bright. Fire, snow and lights show up best in an evening scene.')
    detail = np.asarray(im.convert('L').resize((min(w, 1920), round(min(w, 1920) / shape)), Image.LANCZOS), float); soft = np.abs(np.diff(detail, axis=1)); edge = np.percentile(soft, 99)
    if edge < 6 and g.std() >= 12: notes.append('It looks soft or blurred. If there is a sharper version, use that one.')
    if bad: raise Fix(*bad)
    want = 16 / 9
    if shape > want * 1.01: cut = round((w - h * want) / 2); im = im.crop((cut, 0, w - cut, h)); notes.append(f'It is wider than a TV, so {100 * 2 * cut / w:.0f}% was trimmed from the sides. Look at the result.')
    elif shape < want / 1.01:
        gone = h - w / want; top = round(gone * .4); im = im.crop((0, top, w, top + round(w / want))); notes.append(f'It is not quite as wide as a TV, so {100 * gone / h:.0f}% was trimmed from the top and bottom. Look at the result.')
    im.save(work / 'room.png'); print(f'Saved {im.width} by {im.height} as {work / "room.png"}')
    if not (work / 'scene.json').exists(): write(work, {'version': 1, 'picture': 'room.png', 'size': '1080p' if im.width < 1800 else '4k', 'regions': []}); print('A first scene.json is there too, with no places marked yet.')
    for n in notes: print('NOTE ', n)
    print('Now look at it yourself: is the sofa, bench or table whole? Is there open sky or a window? Any people, writing or logos?')


def draw_room(a):
    import draw
    d = occasion(a.occasion); work = folder(a.work); r = d['draw']; props = [p for p in r['props']]
    if (work / 'scene.json').exists() and not a.again: raise Fix('There is already a scene.json here. Use a new folder, or add --again to start this one over.')
    im, regions, spots = draw.room(a.room or r['room'], r['palette'], props); im.save(work / 'room.png')
    if 'lights' in spots and d['id'] != 'halloween' and not any(g['type'] == 'lights' for g in regions): regions.append({'id': 'string lights', 'type': 'lights', 'path': spots.pop('lights')})
    spots.pop('lights', None)
    write(work, {'version': 1, 'title': d['name'], 'occasion': d['id'], 'picture': 'room.png', 'size': [3840, 2160], 'fps': 30, 'loop': '10:00', 'repeat_to': '30:00', 'regions': regions, 'cutouts': [], 'events': [],
                 'notes': spots | {'about': 'seats, walk and air are places for characters, used by start.py plan'}})
    print(f'A drawn room and its scene.json are in {work}')


# ---------------------------------------------------------------- a whole show
def character(a):
    import draw
    names = sorted([*draw.CREATURES, *draw.THINGS]); name = a.name.lower().replace('-', ' '); work = folder(a.work, False); path = work / 'scene.json'
    if name not in names: raise Fix(f'There is no drawing called "{a.name}". Choose from: ' + ', '.join(names) + '.')
    if not path.is_file(): raise Fix('There is no scene.json here yet. Make the room first.')
    im, meta = draw.character(name, a.wearing); s = json.loads(path.read_text(encoding='utf-8'))
    if a.wearing and 'eyes' not in meta: raise Fix(f'{meta["name"][:1].upper() + meta["name"][1:]} has no face to put that on.')
    im.save(work / meta['file']); s['cutouts'] = [c for c in s.get('cutouts', []) if c.get('id') != meta['id']] + [meta]; write(work, s)
    print(f'Ready: use "who": "{meta["id"]}" in a surprise. It is called "{meta["name"]}".')


def stamp(t): return f'{int(t) // 60}:{int(t) % 60:02d}'


def cut_off(path):
    """Where the photo ended before the animal did: 'top' (no place hides that), 'low' for the bottom or a side (it can still look over something), or ''."""
    import numpy as np
    from PIL import Image
    try: a = np.asarray(Image.open(path).convert('RGBA'))[..., 3] > 128
    except OSError: return ''
    ys, xs = np.nonzero(a)
    if not len(ys): return ''
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; h, w = a.shape; k, j = max(2, h // 25), max(2, w // 25)
    cut = lambda e, near, least=.22: e.sum() > least * len(e) and e.sum() > .8 * near.sum()
    return 'top' if cut(a[0], a[k - 1]) else 'low' if cut(a[-1], a[-k], .3) or cut(a[:, 0], a[:, j - 1]) or cut(a[:, -1], a[:, -j]) else ''


def extent(g):
    """left, top, right, bottom of a region."""
    if 'box' in g: return g['box']
    pts = g.get('polygon') or g.get('corners') or [p for q in g.get('polygons', []) for p in q] or [[0, 0], [1, 1]]; xs, ys = zip(*pts); return min(xs), min(ys), max(xs), max(ys)


def plan(a):
    import draw
    d = occasion(a.occasion); work = folder(a.work, False); path = work / 'scene.json'
    if not path.is_file(): raise Fix('There is no scene.json here yet. For a drawn room run: start.py draw. For the person\'s own picture, write scene.json with "picture" and "regions" first.')
    s = json.loads(path.read_text(encoding='utf-8')); regions = s.get('regions', []); spots = s.get('notes') if isinstance(s.get('notes'), dict) else {}
    if s.get('events') and not a.again: raise Fix('This scene already has surprises. Add --again to plan it over; your changes to them will be lost.')
    of = lambda *k: [g['id'] for g in regions if g['type'] in k]; hide, sky, lights, screen = of('object'), of('sky'), of('lights'), of('screen')
    pets = [c for c in s.get('cutouts', []) if c.get('kind', 'pet') == 'pet' and not c.get('stay')]; used = {c['id']: c for c in s.get('cutouts', [])}; ends = {c['id']: cut_off(work / c.get('file', '')) for c in pets}; half = {i for i, x in ends.items() if x}; cropped = [c for c in pets if ends[c['id']] == 'top']; pets = [c for c in pets if c not in cropped]
    seats, walk, air = spots.get('seats') or [], spots.get('walk'), spots.get('air') or [[-.1, .3], [1.1, .22]]
    size = {g['id']: extent(g) for g in regions if g['type'] == 'object'}; wide = [h for h in hide if size[h][2] - size[h][0] >= .17]; hide = wide or hide      # a head needs something wider than itself
    todo, turn, left, mark = [], 0, [], {'seat': 0, 'hide': 0, 'way': 0}; times = {}
    for g in regions:
        if g['type'] == 'sky' and not g.get('show'): g['show'] = d['sky']
    for idea in d['surprises']:
        do = idea['do']; e = {'do': do}; words = {}
        if do == 'peek' and not hide or do in ('sit', 'wave') and not seats or do == 'walk' and not walk or do in ('fireworks', 'shooting-star', 'giant') and not sky or do == 'dance' and not lights or do == 'message' and not screen: left.append(idea['say'].format(who=idea.get('or', idea.get('who', '')), behind='', where='')); continue
        if 'who' in idea:
            able = [c for c in pets if do == 'peek' or c['id'] not in half]
            if idea['who'] == 'pet' and pets and not able: able, do = pets, 'peek' if hide else do; e['do'] = do; idea = idea | {'say': '{who} peeks over the {behind}'}
            if idea['who'] == 'pet' and pets: c = min(able, key=lambda c: (times.get(c['id'], 0), do == 'peek' and c['id'] not in half, pets.index(c))); times[c['id']] = times.get(c['id'], 0) + 1; turn += 1
            else:
                name = idea['or'] if idea['who'] == 'pet' else idea['who']; key = name.replace(' ', '-')
                if key not in used:
                    im, meta = draw.character(name); im.save(work / meta['file']); used[key] = meta
                c = used[key]
            if do == 'walk' and c in pets and seats: e['do'] = do = 'sit'; idea = idea | {'say': '{who} comes to sit with everyone'}      # the legs in a photo do not step, so it would slide over the floor
            if do == 'peek' and c.get('size') and wide: e['size'] = round(min(.34, c['size'] * 1.3), 3)      # only the head shows, so it needs to be larger
            e['who'] = c['id']; words['who'] = c.get('name', c['id'])
            if do == 'wave' and not c.get('arm'): e['do'] = 'sit'; idea = idea | {'say': '{who} comes to say hello'}      # a photo has no arm to wave
        if do == 'peek':
            n = mark['hide']; mark['hide'] += 1; e['behind'] = b = hide[n % len(hide)]; x0, y0, x1, _ = size[b];
            if y0 < .14: e['side'] = 'right' if x0 + x1 < 1 else 'left'      # its top is at the edge of the picture: look around it instead
            else: e['place'] = [round(x0 + (x1 - x0) * (.5, .28, .72)[n // len(hide) % 3], 3), y0]
            if not wide: e['size'] = round((x1 - x0) * .9, 3)
            words['behind'] = re.sub(r'[-_ ]*\d+$', '', e['behind']).replace('-', ' ')
        if do in ('sit', 'wave'): e['place'] = seats[mark['seat'] % len(seats)]; mark['seat'] += 1
        if do in ('walk', 'fly'):
            ends = walk if do == 'walk' else air
            if do == 'fly' and sky:      # outside: seen only through the glass, from one edge of it to the other
                e['where'] = sky[0]; x0, y0, x1, y1 = extent(next(g for g in regions if g['id'] == sky[0])); h = y1 - y0; e['size'] = z = round(min(c.get('size', .16), h * .45), 3)
                ends = [[round(x, 3), round(y0 + z * .8 + h * k, 3)] for x, k in ((max(-.5, x0 - z * .6), .1), (min(1.5, x1 + z * .6), 0))]      # the middle of the body, as high as it can bob, clear of hills and roofs
            e['from'], e['to'] = ends if mark['way'] % 2 == 0 else ends[::-1]; mark['way'] += 1
        if do == 'giant': e['where'] = sky[0]; _, y0, _, y1 = extent(next(g for g in regions if g['id'] == sky[0])); e['size'] = round(min(.5, 1.12 * (y1 - y0)), 3)      # the face, not only the chest
        if do in ('fireworks', 'shooting-star'): e['where'] = sky[0]
        if do == 'fireworks': e['quiet'] = True
        if do == 'dance': e['where'] = lights[0]
        words['where'] = re.sub(r'[-_ ]*\d+$', '', e.get('where', '')).replace('-', ' ')
        who = words.get('who', ''); text = idea['say']
        if text.startswith('A giant {who}'):
            if re.match(r'(a|an) ', who): words['who'] = re.sub(r'^(a|an) ', '', who)
            else: text = text.replace('A giant {who} appears', '{who}, as big as a giant, appears')
        if 'side' in e: text = re.sub(r'(looks over the top of|peeks over|peeks out from behind) the', 'looks around the side of the', text)
        if do == 'fly' and sky: text = text.replace(' across', ' past outside the {where}' if 'window' in words['where'] else ' across the {where}')
        say = text.format(**{'who': '', 'behind': '', **words}); e['say'] = say[:1].upper() + say[1:]
        if do == 'message': e['text'] = say.split(': ', 1)[1]
        e['for'] = SLOW.get(do, 16); todo.append(e)
    if len(todo) < 4: raise Fix('Only ' + str(len(todo)) + ' surprises fit this picture. Mark more in "regions" (an "object" to hide behind, the "sky" or window) and give "notes" the places "seats" and "walk".')
    todo = spread(todo)
    # the times: about half a minute of quiet between surprises, and room for two QR codes when there is a quiz
    if a.countdown: loop, zero = 900, 600
    else: loop, zero = next((m * 60 for m in (10, 6, 5, 3) if quiet(todo, m * 60, a.quiz) <= 38), 180), None
    first = 34 if zero else 10; gaps = [quiet(todo, loop, a.quiz)] * len(todo)
    if a.quiz and not zero: gaps[0] = gaps[-2] = QR_ROOM
    if zero:       # stop well before midnight, then celebrate
        before = [e for e in todo if e['do'] not in ('fireworks', 'confetti')]; room = (zero - 30 - first - sum(e['for'] for e in before)) / (len(before) - 1); gaps = [room] * len(before)
        if a.quiz: gaps = [(room * (len(before) - 1) - QR_ROOM) / (len(before) - 2)] * len(before); gaps[0] = QR_ROOM      # the code to vote comes after midnight
        todo = before
    t, events = first, []
    for e, gap in zip(todo, gaps):
        events.append({'at': stamp(t), 'do': e.pop('do'), **e}); t += e['for'] + gap
    if zero:
        fire = {'do': 'fireworks', 'for': 24, 'say': 'Fireworks light up the sky', 'where': sky[0] if sky else '', 'quiet': True}; paper = {'do': 'confetti', 'for': 24, 'say': 'Confetti falls'}
        if sky: events.append({'at': stamp(zero), **fire, 'big': True, 'for': 28})      # both at the stroke of midnight
        events.append({'at': stamp(zero), **paper}); t = zero + 52
        for i in range(5):
            events.append({'at': stamp(t), **(fire if sky and i % 2 == 0 else paper)}); t += 24 + (QR_ROOM if a.quiz and i == 1 else 24)
        s['countdown'] = {'zero_at': stamp(zero), 'clock': '12:00 AM'}
    s |= {'loop': stamp(loop), 'repeat_to': stamp(loop if zero else 1800), 'events': events, 'cutouts': list(used.values()), 'font': d['font'], 'sound': s.get('sound') or {'bed': d['bed'], 'songs': []}}
    if screen and not s.get('screen'): s['screen'] = [{'text': m} for m in (zero and d.get('before') or d['messages'])]
    s.setdefault('title', d['name']); s.setdefault('occasion', d['id']); s.setdefault('picture', 'room.png'); write(work, s)
    print(f'{len(events)} surprises in {stamp(loop)}, ' + ('played once.' if zero else f'repeated to {stamp(1800)}.'))
    if pets and turn == 0: print('NOTE  No surprise here uses a pet. Give one to ' + pets[0].get('name', pets[0]['id']) + '.')
    for c in cropped: print(f"NOTE  {c.get('name', c['id'])} is left out: the photo cuts off the top of the head. Ask for a photo with the ears and the whole face in it.")
    if left: print('NOTE  Left out, because this picture has no place marked for them: ' + '; '.join(x.strip() for x in left))
    print('Next: add the person\'s own jokes and traditions, then run the video maker\'s check.')


def quiet(todo, loop, quiz):
    """The pause between surprises when they are spread over the loop."""
    n = len(todo); busy = sum(e['for'] for e in todo)
    return (loop - busy - 2 * QR_ROOM) / (n - 2) if quiz else (loop - busy) / n


def spread(todo):
    """Never the same character twice in a row, not even where the loop starts over."""
    for i in range(len(todo)):
        if todo[i].get('who') and todo[i].get('who') == todo[i - 1].get('who'):
            for j in range(len(todo)):
                near = {todo[(i + k) % len(todo)].get('who') for k in (-1, 1)}; far = {todo[(j + k) % len(todo)].get('who') for k in (-1, 1)}
                if todo[j].get('who') not in near and todo[i]['who'] not in far: todo[i], todo[j] = todo[j], todo[i]; break
    return todo


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); q = p.add_subparsers(dest='cmd', required=True)
    c = q.add_parser('ready'); c.add_argument('work'); c.add_argument('--folder'); c.set_defaults(f=ready)
    c = q.add_parser('character'); c.add_argument('name'); c.add_argument('work'); c.add_argument('--wearing', choices=('glasses', 'hat')); c.set_defaults(f=character)
    q.add_parser('list').set_defaults(f=listing)
    c = q.add_parser('ideas'); c.add_argument('occasion'); c.set_defaults(f=ideas)
    c = q.add_parser('picture'); c.add_argument('file'); c.add_argument('work'); c.set_defaults(f=picture)
    c = q.add_parser('draw'); c.add_argument('occasion'); c.add_argument('work'); c.add_argument('--room', choices=('den', 'porch')); c.add_argument('--again', action='store_true'); c.set_defaults(f=draw_room)
    c = q.add_parser('plan'); c.add_argument('occasion'); c.add_argument('work'); c.add_argument('--quiz', action='store_true'); c.add_argument('--countdown', action='store_true'); c.add_argument('--again', action='store_true'); c.set_defaults(f=plan)
    a = p.parse_args()
    if a.cmd in ('picture', 'draw', 'plan', 'character') and not all(importlib.util.find_spec(m) for m in ('numpy', 'PIL')) and (boot := tools()) and not boot.ready(): print(f'{a.cmd.upper()}_PROBLEM'); return 1
    try: bad = a.f(a) or []
    except Fix as e: bad = e.args
    except ImportError as e: bad = [f'{e}. Run: pip install numpy pillow']
    for b in bad: print('FIX  ', b)
    print(f'{a.cmd.upper()}_{"PROBLEM" if bad else "OK"}'); return 1 if bad else 0


if __name__ == '__main__': sys.exit(main())
