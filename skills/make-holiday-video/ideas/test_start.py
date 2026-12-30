"""The ideas are complete, a room and a show can be made for every occasion, and bad pictures are explained kindly."""
import contextlib, io, json, os, re, shutil, sys, tempfile, unittest
from pathlib import Path
from unittest import mock

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent; sys.path[:0] = [str(HERE), str(HERE.parent / 'scripts')]
import draw, start
try: from engine import scene as engine
except ImportError: engine = None      # the video maker is not merged yet

ALL = sorted(p.stem for p in (HERE / 'occasions').glob('*.json')); SMALL = (480, 270)


def run(*args):
    out = io.StringIO()
    with mock.patch.object(sys, 'argv', ['start.py', *map(str, args)]), contextlib.redirect_stdout(out): code = start.main()
    return code, out.getvalue()


class Ideas(unittest.TestCase):
    def test_each_is_complete(s):
        s.assertGreaterEqual(len(ALL), 20)
        for o in ALL:
            with s.subTest(o):
                d = start.occasion(o); s.assertEqual(d['id'], o); s.assertEqual(len(d['rooms']), 3); s.assertGreaterEqual(len(d['surprises']), 10); s.assertTrue(d['care']); s.assertIn(d['bed'], ('fire', 'embers', 'rain', 'wind', 'crickets', 'waves', 'bells'))      # never silent
                s.assertNotRegex(json.dumps(d['surprises']), 'floor|room')      # it may be a garden
                s.assertIn(d['draw']['palette'], draw.PALETTES); s.assertIn(d['draw']['room'], draw.ROOMS); s.assertLessEqual(set(d['draw']['props']), set(draw.PROPS))
                for e in d['surprises']:
                    who = e.get('or') if e.get('who') == 'pet' else e.get('who')
                    if who: s.assertTrue(who in draw.CREATURES or who in draw.THINGS, who)
                    if e['do'] in ('fireworks', 'message', 'dance', 'shooting-star', 'confetti', 'petals', 'leaves', 'hearts'): s.assertNotIn('who', e)
                    else: s.assertTrue(who)

    def test_characters_have_no_flat_edges(s):
        import numpy as np
        for n in [*draw.CREATURES, *draw.THINGS]:      # the video maker refuses a cutout that looks cut off
            with s.subTest(n):
                a = np.asarray(draw.character(n)[0])[..., 3] > 128; ys, xs = np.nonzero(a); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; h, w = a.shape
                s.assertLess(a[-max(1, h // 120)].sum(), .29 * w)
                for edge, long in ((a[:, 0], h), (a[:, -1], h), (a[0], w)): s.assertLess(edge.sum(), .21 * long)

    def test_unknown_is_helped(s): code, out = run('ideas', 'new years'); s.assertEqual(code, 1); s.assertIn('new-year', out); s.assertIn('IDEAS_PROBLEM', out)


class Show(unittest.TestCase):
    def setUp(s): s.w = Path(tempfile.mkdtemp()); s.addCleanup(shutil.rmtree, s.w)

    def pet(s, i, cut=False):
        im = Image.new('RGBA', (100, 100)); q = ImageDraw.Draw(im); q.ellipse((10, 5, 90, 95), 'brown'); q.rectangle((45, 90, 55, 99), 'brown')      # a round pet with a leg
        if cut: im = im.crop((0, 0, 100, 60))
        im.save(s.w / f'{i}.png')

    def make(s, o, *more, pets=(), room=()):
        real = draw.room
        with mock.patch.object(draw, 'room', lambda *a, **k: real(*a, size=SMALL)): code, out = run('draw', o, s.w, *room)
        s.assertEqual(code, 0, out); p = s.w / 'scene.json'; d = json.loads(p.read_text())
        for i in pets: s.pet(i); d['cutouts'].append({'id': i, 'file': f'{i}.png', 'name': i.title(), 'size': .2})
        p.write_text(json.dumps(d)); code, out = run('plan', o, s.w, *more); s.assertEqual(code, 0, out); return json.loads(p.read_text())

    def check(s, d):
        if not engine: return []
        _, r = engine.check(d, str(s.w)); s.assertEqual(r.problems, []); return r.notes

    def test_every_occasion_makes_a_valid_show(s):
        for o, room in [(o, r) for o in ALL for r in ('den', 'porch')]:
            with s.subTest(o, room=room):
                for f in s.w.iterdir(): f.unlink()
                d = s.make(o, room=('--room', room)); size = {g['id']: start.extent(g) for g in d['regions']}
                for e in d['events']:
                    if e['do'] == 'peek': b = size[e['behind']]; s.assertGreaterEqual(b[2] - b[0], .17, e['say'])      # wide enough to hide behind
                s.assertGreaterEqual(len(d['events']), 10); s.assertFalse([n for n in s.check(d) if 'Quiet for more' in n])
                who = [e.get('who') for e in d['events']]; s.assertFalse([a for a, b in zip(who, who[1:] + who[:1]) if a and a == b])
                for e in d['events']: s.assertNotRegex(e['say'], r'[{}]|  |giant an? ')

    def test_pets_star(s): d = s.make('christmas', pets=('biscuit', 'pickle')); s.check(d); s.assertLessEqual({'biscuit', 'pickle'}, {e.get('who') for e in d['events']}); s.assertTrue(any('Biscuit' in e['say'] for e in d['events']))

    def test_sleeping_pet_stays_asleep(s):
        s.make('christmas', pets=('biscuit', 'pickle')); p = s.w / 'scene.json'; d = json.loads(p.read_text()); d['cutouts'] = [c | ({'stay': {'do': 'lie', 'place': [.3, .9]}} if c['id'] == 'pickle' else {}) for c in d['cutouts']]; p.write_text(json.dumps(d))
        run('plan', 'christmas', s.w, '--again'); d = json.loads(p.read_text()); s.check(d); s.assertNotIn('pickle', {e.get('who') for e in d['events']}); s.assertIn('pickle', [c['id'] for c in d['cutouts']])

    def test_room_for_two_codes(s):
        d = s.make('halloween', '--quiz'); t = [(start_s(e['at']), start_s(e['at']) + e['for']) for e in d['events']]; s.assertGreaterEqual(sum(b[0] - a[1] >= 52 for a, b in zip(t, t[1:])), 2)

    def test_countdown(s): d = s.make('new-year', '--countdown'); s.assertFalse([n for n in s.check(d) if 'competes' in n or 'Quiet for more' in n]); s.assertEqual(d['countdown']['zero_at'], '10:00'); s.assertEqual(d['repeat_to'], d['loop'])

    def test_a_day_we_do_not_know_is_not_mistaken_for_another(s):
        near = lambda x: re.search(r'Did you mean ([\w-]+)', run('ideas', x)[1]); s.assertIsNone(near('Pancake Day'))
        for x, y in (("New Year's Eve", 'new-year'), ("Mother's Day", 'parents-day'), ('Eid', 'ramadan-eid'), ("St Patrick's Day", 'st-patricks'), ('Chinese New Year', 'lunar-new-year')): s.assertEqual(near(x)[1], y)

    def test_midnight_is_a_real_moment(s):
        d = s.make('new-year', '--countdown', '--quiz'); at = lambda t: {e['do'] for e in d['events'] if e['at'] == t}; s.assertEqual(at('10:00'), {'fireworks', 'confetti'}); s.assertTrue(any(e.get('big') for e in d['events'])); s.assertNotIn('Happy New Year', [m['text'] for m in d['screen']])
        t = [(start_s(e['at']), start_s(e['at']) + e['for']) for e in d['events']]; wide = [a[1] for a, b in zip(t, t[1:]) if b[0] - a[1] >= 52]; s.assertEqual(len(wide), 2); s.assertLess(wide[0], 420); s.assertGreater(wide[1], 660); s.check(d)

    def test_words_fit_a_pet_from_a_photo(s):
        d = s.make('new-year', pets=('pickle',)); say = [e['say'] for e in d['events'] if e.get('who') == 'pickle']; s.assertFalse([x for x in say if 'waves' in x or 'A giant' in x], say); s.assertTrue(any('as big as a giant' in x for x in say)); s.assertNotIn(('walk', 'pickle'), [(e['do'], e.get('who')) for e in d['events']])

    def test_a_pet_cut_off_at_the_chest_only_peeks(s):
        s.make('christmas', pets=('biscuit',)); p = s.w / 'scene.json'; d = json.loads(p.read_text()); s.pet('pickle'); s.pet('biscuit', cut=True)
        s.assertEqual(start.cut_off(s.w / 'biscuit.png'), 'low'); s.assertEqual(start.cut_off(s.w / 'pickle.png'), ''); d['cutouts'] = [{'id': i, 'file': f'{i}.png', 'name': i.title(), 'size': .2} for i in ('pickle', 'biscuit')]; p.write_text(json.dumps(d)); code, out = run('plan', 'christmas', s.w, '--again'); s.assertEqual(code, 0, out)
        ev = json.loads(p.read_text())['events']; do = {e['do'] for e in ev if e.get('who') == 'biscuit'}; s.assertEqual(do, {'peek'}); s.assertTrue({e['do'] for e in ev if e.get('who') == 'pickle'})
        Image.open(s.w / 'biscuit.png').transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(s.w / 'biscuit.png'); s.assertEqual(start.cut_off(s.w / 'biscuit.png'), 'top'); code, out = run('plan', 'christmas', s.w, '--again'); s.assertEqual(code, 0, out); s.assertIn('Biscuit is left out', out); s.assertNotIn('biscuit', [e.get('who') for e in json.loads(p.read_text())['events']])

    def test_one_more_character(s):
        s.make('birthday'); code, out = run('character', 'owl', s.w, '--wearing', 'glasses'); s.assertEqual(code, 0, out); d = json.loads((s.w / 'scene.json').read_text()); s.assertTrue((s.w / 'owl-with-glasses.png').exists())
        d['events'][0].update(who='owl-with-glasses'); s.check(d); code, out = run('character', 'unicorn', s.w); s.assertEqual(code, 1); s.assertIn('owl', out); s.assertEqual(run('character', 'balloon', s.w, '--wearing', 'hat')[0], 1)

    def test_tall_things_are_looked_around(s):
        Image.new('RGB', (1920, 1080), '#456').save(s.w / 'room.png'); (s.w / 'scene.json').write_text(json.dumps({'picture': 'room.png', 'regions': [{'id': 'tree', 'type': 'object', 'box': [0, 0, .3, .9]}, {'id': 'sky', 'type': 'sky', 'box': [.3, 0, 1, .4]}]}))
        code, out = run('plan', 'halloween', s.w); s.assertEqual(code, 0, out); d = json.loads((s.w / 'scene.json').read_text()); s.check(d); e = next(e for e in d['events'] if e['do'] == 'peek'); s.assertEqual(e['side'], 'right'); s.assertIn('around the side of the tree', e['say'])

    def test_flying_things_stay_outside(s):
        top = s.w; s.addCleanup(setattr, s, 'w', top)
        for occ, room in (('halloween', 'den'), ('easter', 'porch')):
            with s.subTest(occ):
                s.w = w = top / occ; run('draw', occ, w, '--room', room); code, out = run('plan', occ, w); s.assertEqual(code, 0, out); d = json.loads((w / 'scene.json').read_text()); s.check(d)
                sky = next(g for g in d['regions'] if g['type'] == 'sky'); x0, y0, x1, y1 = start.extent(sky); flights = [e for e in d['events'] if e['do'] == 'fly']; s.assertTrue(flights)
                for e in flights:
                    s.assertEqual(e['where'], sky['id']); a, b = sorted((e['from'][0], e['to'][0])); s.assertLess(a, x0); s.assertGreater(b, x1); s.assertIn(sky['id'], e['say'])
                    for p in (e['from'], e['to']): s.assertGreater(p[1] - e['size'] * .8, y0 - .001); s.assertLess(p[1] + e['size'] * .8, y1)

    def test_full_disks_are_noticed(s):
        real = shutil.disk_usage; low = lambda gb, where: lambda p: real(p)._replace(free=int(gb * 1e9) if str(p) == str(where) else 10 ** 11); out = s.w / 'out'; out.mkdir(); w = s.w.resolve() / 'work'
        for gb, where in ((4.5, w), (1.5, out)):
            with s.subTest(gb), mock.patch.object(shutil, 'disk_usage', low(gb, where)): code, text = run('ready', w, '--folder', out); s.assertEqual(code, 1, text); s.assertIn('space is free', text); s.assertEqual(list(out.iterdir()), [])

    def test_saving_test_leaves_nothing(s): code, out = run('ready', s.w, '--folder', s.w); s.assertIn('was saved', out); s.assertEqual(list(s.w.iterdir()), [])
    def test_does_not_overwrite(s): s.make('halloween'); s.assertEqual(run('draw', 'halloween', s.w)[0], 1); s.assertEqual(run('plan', 'halloween', s.w)[0], 1)
    def test_never_inside_the_plugin(s): code, out = run('draw', 'halloween', HERE / 'x'); s.assertEqual(code, 1); s.assertFalse((HERE / 'x').exists())

    def test_bare_picture_says_what_to_mark(s):
        (s.w / 'scene.json').write_text('{"regions": []}'); code, out = run('plan', 'halloween', s.w); s.assertEqual(code, 1); s.assertIn('object', out)


def start_s(v): m, x = v.split(':'); return int(m) * 60 + int(x)


class Picture(unittest.TestCase):
    def setUp(s): s.w = Path(tempfile.mkdtemp()); s.addCleanup(shutil.rmtree, s.w)

    def send(s, size, name='p.png'):
        im = Image.new('RGB', size, '#334'); d = ImageDraw.Draw(im)
        for i in range(0, size[0], 60): d.rectangle([i, size[1] // 3, i + 25, size[1]], fill='#c96')
        im.save(s.w / name); return run('picture', s.w / name, s.w / 'v')

    def test_good(s): code, out = s.send((3840, 2160)); s.assertEqual(code, 0); s.assertNotIn('NOTE', out)
    def test_trimmed(s):
        code, out = s.send((1536, 1024)); s.assertEqual(code, 0, out); s.assertIn('trimmed', out)
        with Image.open(s.w / 'v/room.png') as im: s.assertAlmostEqual(im.width / im.height, 16 / 9, 2)
        s.assertEqual(json.loads((s.w / 'v/scene.json').read_text())['size'], '1080p')
    def test_square(s): code, out = s.send((2048, 2048)); s.assertEqual(code, 1); s.assertIn('16:9', out)
    def test_shrunk(s): code, out = s.send((640, 360)); s.assertEqual(code, 1); s.assertIn('download', out)
    def test_not_a_picture(s): (s.w / 'a.png').write_text('hi'); code, out = run('picture', s.w / 'a.png', s.w / 'v'); s.assertEqual(code, 1); s.assertIn('PNG or JPEG', out)
    def test_sideways_phone_photo(s): im = Image.new('RGB', (900, 1600), '#987'); ImageDraw.Draw(im).rectangle([0, 0, 400, 1600], fill='#123'); e = Image.Exif(); e[274] = 6; im.save(s.w / 'a.jpg', exif=e); s.assertEqual(run('picture', s.w / 'a.jpg', s.w / 'v')[0], 0)


if __name__ == '__main__': unittest.main()
