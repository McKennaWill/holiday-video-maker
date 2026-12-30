import pytest
import json, os, shutil
import cv2, numpy as np, pytest
from engine import inspect_, scene as S, signs
from engine.picture import Room
from engine.show import Show
diff = lambda a, b: float(np.abs(a.astype(int) - b).mean())


@pytest.mark.parametrize('name', ['halloween', 'winter', 'new-year'])
def test_loop_closes_and_every_frame_stands_alone(scene, name):
    s = scene(name); w = Show(s); a = w.frame(0); assert (a == w.frame(s['loop'])).all()
    if name != 'new-year': assert diff(a, w.frame(s['loop'] - 1 / 30)) < 3 * max(.15, diff(a, w.frame(1 / 30)))
    t = [e['start'] + 7 for e in s['events']]; one = [w.frame(x) for x in t]; v = Show(s); assert all((v.frame(x) == o).all() for x, o in reversed(list(zip(t, one))))


def test_something_moves_everywhere_it_should(scene):
    s = scene('winter'); w = Show(s); a, b = w.frame(5), w.frame(6.5)
    for i in ('hearth', 'sky', 'tree', 'cocoa'): (x0, y0, x1, y1), m = w.room.roi(i); assert np.abs(a[y0:y1, x0:x1].astype(int) - b[y0:y1, x0:x1]).max() > 14, i


def test_what_is_in_front_stays_in_front(scene):
    s = scene('winter'); w = Show(s); R = w.room; x, y = R.pt((.5875, .2)).astype(int); base = R.base[y - 40:y + 40, x - 2:x + 2]
    for t in (3, 40, 92, 95): assert diff(w.frame(t)[y - 40:y + 40, x - 2:x + 2], base) < 2.5      # the window bar, with snow and a giant cat behind it
    m = R.full('sky'); sky = R.base[..., 0].astype(int) - R.base[..., 2]; X, Y = R.pt((.44, .09)).astype(int); Z, Q = R.pt((.735, .40)).astype(int); dark = R.base[Y:Q, X:Z].max(2) < 45; assert dark.sum() > 100 and (m[Y:Q, X:Z][dark] < 128).mean() > .9      # branches


def test_peek_is_hidden_by_the_sofa(scene):
    s = scene('halloween'); w = Show(s); a, b = w.frame(20), Show(dict(s, events=[])).frame(20); m = w.room.full('sofa') == 255; assert (a[m] == b[m]).all(); assert np.abs(a.astype(int) - b).max() > 60


def test_flat_edges_clashes_and_covering_are_found(scene, rooms):
    im = cv2.imread(str(rooms / 'halloween' / 'cat.png'), -1); cv2.imwrite(str(rooms / 'halloween' / 'half.png'), im[:430]); c = [{'id': 'half', 'file': 'half.png', 'size': .2}]
    def f(**k): s = scene('halloween', cutouts=c, **k); r = S.Report(); inspect_.look(s, r, Show(s)); return r
    e = {'at': '0:10', 'do': 'sit', 'who': 'half', 'place': [.85, .8], 'for': 16, 'say': 'x'}; assert any('flat edge shows' in p for p in f(events=[e], cards=[]).problems)
    assert not f(events=[dict(e, do='peek', behind='sofa', place=[.6, .7], size=.3)], cards=[]).problems
    q = {'url': 'https://example.com/q', 'title': 'Hi', 'at': ['0:05'], 'hold': 30}; assert any('covers the "sit"' in p for p in f(events=[e], cards=[q]).problems); assert any('covers "sign"' in p + n for p in [''] for n in f(events=[], cards=[dict(q, size=.6)]).notes)


def test_qr_code_is_read_from_the_frame(scene):
    s = scene('halloween', size=[1920, 1080]); im = Show(s).frame(50.); assert 'https://example.com/quiz' in (cv2.QRCodeDetector().detectAndDecode(im[540:, 1300:])[0], cv2.QRCodeDetector().detectAndDecode(im)[0])


def test_countdown_tells_the_right_time(scene):
    s = scene('new-year'); w = Show(s); q = w.screens[0]; assert q.now(50.)[0] == ('clock', 'MIDNIGHT IN', '1:10') and q.now(60.)[0][2] == '1:00' or q.now(60.)[0][0] == 'text'
    assert q.now(110.)[0] == ('clock', '', '10') and q.now(119.99)[0] == ('clock', '', '1') and q.now(120.)[0] == ('text', 'Happy New Year!', '')
    s2 = scene('new-year', regions=[g for g in s['regions'] if g['id'] != 'tv'], screen=[]); a = Show(s2); assert diff(a.frame(100.)[:90, 330:630], a.frame(101.)[:90, 330:630]) > .5      # no screen: a board at the top


def test_everyone_can_count_along(scene, rooms):
    s = scene('new-year'); w = Show(s); x = Show(dict(s, countdown=dict(s['countdown'], big=False))); same = lambda t: diff(w.frame(t), x.frame(t)); assert same(109.) == 0 and same(140.) == 0      # only the last ten seconds and the greeting
    assert same(117.) > 3 and same(115.5) > 3 and same(123.) > 3 and diff(w.frame(115.5), w.frame(116.5)) > 3
    assert not S.check(dict(S.load(str(rooms / 'new-year')), events=[{'at': '2:00', 'do': d, 'for': 20, 'say': 'x'} | ({'where': 'sky'} if d == 'fireworks' else {}) for d in ('fireworks', 'confetti')]), files=False)[1].problems


def test_words_that_do_not_fit_or_cannot_be_written():
    assert signs.fit('Donaudampfschifffahrtsgesellschaft', 'bold', 40, 20) is None; assert signs.font('spooky', 30, 'Zoë ł')
    with pytest.raises(S.SceneError, match='Leave out'): signs.font('bold', 30, 'Hi \U0001fae9')


def test_every_region_and_surprise_draws(scene):
    box = [.05, .05, .4, .5]; G = [{'id': k, 'type': k, 'box': box} for k in ('fire', 'lamp', 'skyline', 'steam')] + [{'id': 'candles', 'type': 'candles', 'points': [[.3, .4], [.5, .3]]}, {'id': 'sky', 'type': 'sky', 'box': box, 'show': S.SHOWS}, {'id': 'falling', 'type': 'falling', 'show': S.SHOWS[:1]}, {'id': 'l', 'type': 'lights', 'path': [[.1, .2], [.9, .3]]}, {'id': 'screen', 'type': 'screen', 'box': [.6, .1, .9, .3]}, {'id': 'object', 'type': 'object', 'box': [.4, .6, .8, .9]}]
    need = {'who': 'cat', 'behind': 'object', 'place': [.6, .7], 'from': [-.1, .8], 'to': [1.1, .7], 'where': 'sky', 'text': 'Boo'}; E = [dict({'at': i * 9 + 1, 'for': 8, 'do': d, 'say': 'x'}, **{k: need[k] for k in S.DO[d][0]}) for i, d in enumerate(S.DO)]; next(e for e in E if e['do'] == 'dance')['where'] = 'l'
    s = scene('halloween', regions=G, events=E, cards=[]); w = Show(s); z = Show(scene('halloween', regions=G, events=[], cards=[]))
    for e in s['events']: assert np.abs(w.frame(e['start'] + 4.).astype(int) - z.frame(e['start'] + 4.)).max() > 20, e['do']


def test_a_pet_that_stays(scene):
    c = [{'id': 'dog', 'file': 'ghost.png', 'name': 'Biscuit', 'stay': {'do': 'lie', 'place': [.3, .95]}, 'eyes': [[.4, .37, .05], [.6, .37, .05]]}]; s = scene('halloween', cutouts=c, events=[], cards=[]); w = Show(s); assert (w.frame(0) == w.frame(s['loop'])).all() and 'Biscuit lies in the room' in S.timeline(s)


def test_paws_and_boxes_are_not_cut_edges():
    import cv2
    from engine.cutouts import flat_edges
    def art(draw): a = np.zeros((400, 300), np.uint8); draw(a); return np.dstack([a, a, a, a])
    paws = art(lambda a: (cv2.ellipse(a, (150, 200), (110, 180), 0, 0, 360, 255, -1), cv2.ellipse(a, (95, 380), (50, 20), 0, 0, 360, 255, -1), cv2.ellipse(a, (205, 380), (50, 20), 0, 0, 360, 255, -1)))
    chest = art(lambda a: cv2.ellipse(a, (150, 400), (130, 390), 0, 0, 360, 255, -1)); box = art(lambda a: cv2.rectangle(a, (20, 60), (280, 399), 255, -1))
    assert flat_edges(paws) == [] and flat_edges(chest) == ['bottom'] and flat_edges(box, 'thing') == [] and 'bottom' in flat_edges(box)


def test_quiet_fireworks_make_no_sound(scene):
    e = {'at': '0:10', 'do': 'fireworks', 'where': 'sky', 'for': 20, 'say': 'x'}; k = dict(cutouts=[], countdown=None)
    assert Show(scene('new-year', events=[e], **k)).booms() and not Show(scene('new-year', events=[dict(e, quiet=True)], **k)).booms()


def test_start_card_leaves_the_clock_in_view(scene):
    s = scene('new-year'); w = Show(s); x = Show(dict(s, countdown=dict(s['countdown'], start_card=False))); m = w.room.full('tv') > 128; a, b = w.frame(5), x.frame(5)
    assert (a[m] == b[m]).all() and diff(a, b) > 3


def test_a_lawn_does_not_turn_a_white_animal_green(scene):
    s = scene('halloween'); w = Show(s); R = w.room
    from engine.cutouts import Sprite
    for lawn in ((60, 120, 70), (30, 160, 40)):
        R.ambient[:] = np.float32(lawn) / 255; b, g, r = Sprite(R, s, s['events'][0]).tint; assert g < 1.03 * (b + r) / 2 and max(b, g, r) < 1.2 * min(b, g, r)
    R.ambient[:] = np.float32((50, 90, 160)) / 255; b, g, r = Sprite(R, s, s['events'][0]).tint; assert r > 1.1 * b      # by a fire it still turns warm


def test_the_moon_is_sky_and_a_bar_is_not(scene):
    s = scene('halloween'); R = Show(s).room; m = R.full('sky'); x, y = R.pt((.66, .20)).astype(int); assert (m[y - 8:y + 8, x - 8:x + 8] > 250).all()      # something may fly past in front of it
    x, y = R.pt((.5875, .2)).astype(int); assert (m[y - 8:y + 8, x] < 10).all()


def test_plain_words_for_a_silent_video_and_a_peek_past_the_edge(scene, rooms):
    raw = dict(S.load(str(rooms / 'halloween')), sound={'bed': 'none'}); s, r = S.check(raw, str(rooms / 'halloween')); assert any('no sound' in n for n in r.notes)
    raw = S.load(str(rooms / 'halloween')); raw['regions'].append({'id': 'wall', 'type': 'object', 'box': [.8, 0, 1, .9]}); raw['events'] = [dict(raw['events'][0], behind='wall', side='top')]; s, r = S.check(raw, str(rooms / 'halloween')); inspect_.look(s, r, Show(s, [960, 540])); assert any('another "side"' in p for p in r.problems)


def test_stills_without_times_catch_the_shooting_star(scene, monkeypatch):
    from engine import cli, render
    s = scene('halloween', cutouts=[], events=[{'at': '1:58', 'do': 'shooting-star', 'where': 'sky', 'for': 12, 'say': 'x'}]); got = []; monkeypatch.setattr(cli, 'good', lambda a: (s, None)); monkeypatch.setattr(render, 'stills', lambda s, t, f: got.extend(t))
    import types; cli.still(types.SimpleNamespace(times=[], every=None, full=False)); w = Show(s); assert np.abs(w.frame(got[0]).astype(int) - Show(dict(s, events=[])).frame(got[0])).max() > 60


def photo_hearth(d, flames):
    """A hearth as in a photo: brown walls lit by the fire, and flames so bright that their middle is white."""
    im = np.full((540, 960, 3), (20, 45, 70), np.uint8); cv2.rectangle(im, (300, 150), (660, 450), (12, 60, 120), -1)
    if flames:
        for r, c in ((1., (60, 140, 250)), (.86, (170, 215, 255)), (.7, (250, 253, 255))): cv2.fillPoly(im, [np.int32([[480 - 110 * r, 430], [400 + 20 / r, 330], [480, 430 - 230 * r], [560 - 20 / r, 330], [480 + 110 * r, 430]])], c)
    cv2.imwrite(str(d / 'p.png'), cv2.GaussianBlur(im, (0, 0), 2)); s, r = S.check({'picture': 'p.png', 'size': [960, 540], 'loop': '1:00', 'regions': [{'id': 'fire', 'type': 'fire', 'box': [.3125, .278, .6875, .833], 'glow': 0}], 'events': []}, str(d)); assert not r.problems, r.problems; return s


def test_a_photographed_fire_moves_without_smearing_the_hearth(tmp_path):
    from engine.effects import flame_mask
    s = photo_hearth(tmp_path, True); w = Show(s); m = np.zeros((540, 960), np.float32); m[150:450, 300:660] = flame_mask(w.room.base[150:450, 300:660].astype(np.float32)); assert m[400, 480] > .9 and m[200, 330] < .05      # the white middle is flame, the lit wall is not
    f = [w.frame(t).astype(int) for t in (3, 3.4, 20)]; assert diff(f[0][250:430, 420:540], f[1][250:430, 420:540]) > 2; wall = cv2.dilate(m, np.ones((61, 61))) == 0; wall[:150] = wall[450:] = False; wall[:, :304] = wall[:, 656:] = False; assert wall.sum() > 5000
    for g in f: assert np.abs(g - w.room.base)[wall].mean() < 6; assert g[395:420, 460:500].mean() > 200      # as bright as it was, no holes


def test_an_empty_hearth_gets_drawn_flames(tmp_path):
    w = Show(photo_hearth(tmp_path, False)); assert (w.frame(3)[330:445, 400:560, 2].astype(int) - w.room.base[330:445, 400:560, 2]).max() > 80


def test_a_lit_candle_in_a_photo_flickers(tmp_path):
    im = np.full((540, 960, 3), 40, np.uint8); cv2.rectangle(im, (470, 300), (490, 400), (200, 220, 230), -1); cv2.ellipse(im, (480, 285), (7, 15), 0, 0, 360, (120, 220, 255), -1); cv2.imwrite(str(tmp_path / 'p.png'), cv2.GaussianBlur(im, (0, 0), 1.2))
    s, r = S.check({'picture': 'p.png', 'size': [960, 540], 'loop': '1:00', 'regions': [{'id': 'c', 'type': 'candles', 'points': [[.5, .528]]}], 'events': []}, str(tmp_path)); assert not r.problems, r.problems; w = Show(s); assert np.abs(w.frame(2).astype(int) - w.frame(2.6)).max() > 8


def lit(scene, n=2):
    """The halloween room with n burning candles close together, painted into the picture."""
    s = scene('halloween', cutouts=[], events=[], screen=[], cards=[], regions=[{'id': 'c', 'type': 'candles', 'points': [[.58 + .018 * i, .62] for i in range(n)]}]); R = Show(s).room; a = R.base
    for i in range(n):
        x, y = R.pt((.58 + .018 * i, .62)).astype(int); cv2.rectangle(a, (x - 4, y + 8), (x + 4, y + 40), (190, 215, 225), -1); cv2.ellipse(a, (int(x), int(y)), (4, 9), 0, 0, 360, (150, 225, 255), -1, cv2.LINE_AA)
    return s, R


def test_burning_candles_side_by_side(scene):
    from engine.effects import Candles
    from engine.picture import flicker
    s, R = lit(scene); g = s['regions'][0]; both = Candles(R, g, s['loop']); assert [q['st'] for q in both.c] == ['alive'] * 2; moved = 0
    for t in np.arange(0, 9, .7):
        a = R.base.copy(); both.draw(a, t); b = R.base.copy()
        for q in both.c: q['glow'].draw(b, both.gl * q['one'] * .13 * float(flicker(t, s['loop'], q['key'], 1.5)))
        far = np.ones(a.shape[:2], bool)      # away from the flames themselves only the glow may show, never a square of the plain picture
        for q in both.c: x, y, h = int(q['x']), int(q['y']), int(q['h']); far[y - int(1.3 * h):y + int(.8 * h) + 1, x - int(.62 * h):x + int(.62 * h) + 1] = False
        assert np.abs(a.astype(int) - b)[far].max() < 7; moved = max(moved, np.abs(a.astype(int) - b)[~far].max())
    assert moved > 25


def test_moving_takes_any_kind_of_number():
    from engine.picture import warp
    y, x = np.mgrid[:20, :20]; a = np.random.default_rng(1).integers(0, 255, (20, 20, 3)).astype(np.uint8); assert (warp(a, x * np.float64(1), y * np.float64(1)) == a).all()


TOOLS = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'tools'))      # the repository's; the packed plugin has no such folder


@pytest.fixture
def real(tmp_path):
    """A photo-like room (rendered for this project): a stone hearth, burning candles and shiny brass on the mantel, an evening sky."""
    if not os.path.exists(os.path.join(TOOLS, 'pack.py')): pytest.skip('the test picture is only in the repository, not in the packed plugin')
    for n, q in (('photo-like-room', 'room'), ('photo-like-bookcase', 'bookcase')): shutil.copy(os.path.join(TOOLS, 'test-data', n + '.webp'), tmp_path / (q + '.webp'))
    def f(**k):
        d = dict(picture='room.webp', size=[960, 540], loop='1:00', regions=[], events=[], **{}); d.update(k); json.dump(d, open(tmp_path / 'scene.json', 'w')); s, r = S.check(S.load(str(tmp_path)), str(tmp_path)); assert not r.problems, r.problems; return s
    return f


def test_suggest_in_a_photo(real):
    from engine.look import suggest
    s = real(); g = suggest(Room(s, [1920, 1080])); by = lambda k: [q for q in g if q['type'] == k]
    assert len(by('fire')) == 1; x0, y0, x1, y1 = by('fire')[0]['box']; assert x0 < .17 and x1 > .25 and .5 < y0 < .62 and .74 < y1 < .85      # the burning fire, once
    assert len(by('candles')) == 1 and len(by('candles')[0]['points']) == 4 and not by('lights'); assert len(by('sky')) == 1 and .5 < by('sky')[0]['box'][0] < .56      # not stones as lights, not the dark TV as sky


def test_only_flames_are_candles(real):
    from engine.effects import Candles, burning
    s = real(regions=[{'id': 'm', 'type': 'candles', 'box': [.05, .34, .36, .45]}, {'id': 'brass', 'type': 'candles', 'box': [.17, .38, .31, .45]}])
    for size in ([960, 540], [1920, 1080], [3840, 2160]):
        R = Room(s, size); assert len(burning(R, 'm')) == 4, size; assert not burning(R, 'brass'), size
    assert Candles(R, s['regions'][1], 60.).n == 0 and any('no flame' in m for m in Show(s, [1280, 720]).notes)


def test_only_flame_moves_in_a_burning_fire(real):
    s = real(regions=[{'id': 'f', 'type': 'fire', 'box': [.13, .55, .29, .775], 'glow': 0}]); w = Show(s, [1920, 1080]); F = w.fires[0]; assert F.alive; X = [int(v) for v in (.165 * 1920, .735 * 1080, .27 * 1920, .757 * 1080)]; top = [int(v) for v in (.17 * 1920, .62 * 1080, .25 * 1920, .69 * 1080)]; F.k = 0.; F.sp = []
    a = [w.room.base.copy() for _ in range(6)]
    for i, q in enumerate(a): F.draw(q, 3 + i * .31)
    part = lambda q, b: q[b[1]:b[3], b[0]:b[2]].astype(np.float32); move = lambda b: np.mean([np.abs(part(a[i], b) - part(a[i + 1], b)).mean() for i in range(5)])
    assert move(top) > 4 and move(X) < .25 * move(top)      # tall flames dance, embers stay


def test_fireworks_show_on_an_evening_sky(real):
    from engine.weather import Fireworks
    s = real(regions=[{'id': 'sky', 'type': 'sky', 'box': [.53, .215, .805, .52], 'show': []}], events=[{'at': '0:10', 'do': 'fireworks', 'where': 'sky', 'for': 30, 'say': 'x'}]); w = Show(s, [1920, 1080])
    F = Fireworks(w.room, s['ids']['sky'], s['events'][0], s['loop']); x0, y0, x1, y1 = F.b; k = []
    for b in F.bursts[1:6]:
        im = w.room.base.copy(); F.draw(im, b['t'] + .9); q = im[y0:y1, x0:x1].max(2).astype(float); k.append(np.percentile(q, 99.5) - np.median(q[F.m > 200]))
    assert np.median(k) > 90, k; assert (F.m > 200).any(); im = w.room.base.copy(); F.draw(im, 9.); assert (im == w.room.base).all(); F.draw(im, 40.); assert (im == w.room.base).all()      # the evening comes back


def test_haze_under_the_paws_is_not_the_floor(real, tmp_path):
    from engine import cutouts as C
    a = np.zeros((400, 300, 4), np.uint8); a[..., :3] = 170; cv2.ellipse(a, (150, 180), (90, 150), 0, 0, 360, (150, 170, 190, 255), -1); cv2.ellipse(a, (150, 350), (140, 30), 0, 0, 360, (120, 120, 120, 40), -1); cv2.ellipse(a, (150, 180), (90, 150), 0, 0, 360, (150, 170, 190, 255), -1); cv2.imwrite(str(tmp_path / 'pet.png'), a)
    im, _ = C.art({'folder': str(tmp_path)}, {'file': 'pet.png'}); assert abs(im.shape[0] - 300) < 8 and im[-1, :, 3].max() > 128 and im[-3:, :40, 3].max() == 0
    s = real(cutouts=[{'id': 'p', 'file': 'pet.png'}], events=[{'at': '0:10', 'do': 'sit', 'who': 'p', 'place': [.6, .95], 'size': .3, 'for': 20, 'say': 'x'}]); w = Show(s, [1920, 1080]); p = w.sprites[0]; im = w.room.base.copy(); p.draw(im, 20.); x, y = int(.6 * 1920), int(.95 * 1080); k = lambda r: float((im[r].astype(float).mean() + 1) / (w.room.base[r].mean() + 1))
    assert k(np.s_[y + 1:y + 4, x - 12:x + 12]) < .72 < k(np.s_[y + 45:y + 50, x - 12:x + 12])      # dark right under it, soft further away


def test_a_framed_photo_gets_no_second_frame(real, tmp_path):
    from engine.signs import framed
    r = np.random.default_rng(2); a = cv2.resize(r.integers(30, 220, (9, 16, 3)).astype(np.uint8), (640, 360), interpolation=cv2.INTER_CUBIC); b = cv2.copyMakeBorder(a, 24, 24, 24, 24, cv2.BORDER_CONSTANT, value=(20, 40, 70)); assert not framed(a) and framed(b)
    cv2.imwrite(str(tmp_path / 'a.png'), a); cv2.imwrite(str(tmp_path / 'b.png'), b); s = real(regions=[{'id': 'tv', 'type': 'screen', 'box': [.3, .3, .7, .7]}], screen=[{'photo': 'a.png'}, {'photo': 'a.png', 'frame': False}, {'photo': 'b.png'}]); q = Show(s, [1280, 720]).screens[0]; cream = [int((np.abs(q.face(q.key(m))[0] - [216, 232, 240]).max(-1) < 12).sum()) for m in s['screen']]
    assert cream[0] > 1500 and cream[1] < 60 and cream[2] < 60, cream


def cluttered(real):
    """The photo-like room with orange clothes on the wall, a shelf of candles, firelit stones, and a second, smaller fire on the right."""
    R = Room(real(), [1920, 1080]); a = R.base; r = np.random.default_rng(5); fire = a[640:815, 310:530].copy()
    for x, y, w, h in ((742, 520, 60, 150), (810, 540, 55, 170), (744, 700, 120, 60)):      # cloth with folds: bright orange, never flame-bright
        c = np.zeros((h, w, 3), np.float32) + (45, 125, 226); c *= (.9 + .12 * np.sin(np.arange(w) / 5))[None, :, None]; a[y:y + h, x:x + w] = np.clip(c + r.normal(0, 9, (h, w, 1)), 0, 255)
        a[y:y + h // 3, x:x + w // 4] = (60, 40, 30)
    for i in range(7):      # a shelf of candles between the hearth and the clothes
        x, y = 600 + i * 22, 745 + (i % 3) * 9; cv2.rectangle(a, (x - 6, y + 9), (x + 6, y + 50), (120, 185, 225), -1); cv2.ellipse(a, (x, y), (4, 9), 0, 0, 360, (170, 235, 255), -1, cv2.LINE_AA)
    for i in range(16):      # stones that catch the firelight
        x, y = int(r.integers(20, 700)), int(r.integers(830, 1000)); cv2.ellipse(a, (x, y), (int(r.integers(18, 40)), int(r.integers(14, 30))), float(r.integers(0, 90)), 0, 360, (90, 150, 215), -1, cv2.LINE_AA); cv2.circle(a, (x, y), 6, (130, 190, 240), -1, cv2.LINE_AA)
    a[880:880 + 140, 1500:1500 + 176] = np.maximum(a[880:1020, 1500:1676], cv2.resize(fire, (176, 140), interpolation=cv2.INTER_AREA)); return R


def test_suggest_keeps_fires_apart_from_orange_things(real):
    from engine.look import suggest
    R = cluttered(real); F = [q['box'] for q in suggest(R) if q['type'] == 'fire']; assert len(F) == 2, F
    F.sort(); a, b = F; assert .08 < a[0] < .17 and .25 < a[2] < .33 and .5 < a[1] < .62 and a[3] < .86, a; assert .74 < b[0] < .81 and .84 < b[2] < .92 and .7 < b[1] < .87, b


def test_joining_never_runs_away():
    from engine.look import join
    assert join([[0, 0, 10, 20], [12, 0, 22, 20], [24, 0, 34, 20], [200, 0, 210, 20]], 400, 300) == [[0, 0, 34, 20], [200, 0, 210, 20]]
    r = np.random.default_rng(1)
    for n in range(60):      # any number of pieces, in any order
        P = [[int(x), int(y), int(x + w), int(y + h)] for x, y, w, h in zip(r.integers(0, 380, n), r.integers(0, 220, n), r.integers(3, 30, n), r.integers(5, 40, n))]; o = join(P, 480, 270)
        assert all(any(q[0] <= p[0] and q[1] <= p[1] and q[2] >= p[2] and q[3] >= p[3] for q in o) for p in P) and all(q[2] - q[0] <= .3 * 480 and q[3] - q[1] <= .45 * 270 for q in o)


@pytest.mark.parametrize('level', [.2, .27, .35, .5, .65])
def test_every_evening_gets_equally_dark_for_fireworks(real, level):
    from engine.weather import Fireworks
    s = real(regions=[{'id': 'sky', 'type': 'sky', 'box': [.53, .215, .805, .52], 'show': [], 'auto_front': False}], events=[{'at': '0:10', 'do': 'fireworks', 'where': 'sky', 'for': 30, 'say': 'x'}]); R = Room(s, [1280, 720]); x0, y0, x1, y1 = R.roi('sky')[0]; c = np.array([1.35, 1., .65]); R.base[y0 - 4:y1 + 4, x0 - 4:x1 + 4] = np.clip(255 * level * c, 0, 255); F = Fireworks(R, s['ids']['sky'], s['events'][0], s['loop']); F.bursts = []
    def dark(t): im = R.base.copy(); F.draw(im, t); return float(im[y0 + 8:y1 - 8, x0 + 8:x1 - 8].mean()) / 255
    was = dark(5.); assert abs(dark(25.) - .15) < .012; k = [dark(10 + i / 10) for i in range(41)]; assert all(p >= q - 1e-6 for p, q in zip(k, k[1:])) and max(p - q for p, q in zip(k, k[1:])) < .05      # it falls smoothly
    assert abs(dark(10.) - was) < .003 and abs(dark(40.) - was) < .003 and dark(38.5) > .16


def test_only_the_flame_sways_not_what_hangs_beside_it(scene):
    from engine.effects import Candles
    s, R = lit(scene, 1); g = s['regions'][0]; x, y = R.pt((.58, .62)).astype(int)
    for d in (-9, 9): cv2.line(R.base, (int(x) + d, int(y) - 22), (int(x) + d, int(y) + 14), (200, 215, 225), 1)      # chains
    c = Candles(R, dict(g, glow=0), s['loop']); assert c.c[0]['st'] == 'alive'; F = []
    for t in np.arange(0, 9, .5): a = R.base.copy(); c.draw(a, t); F.append(np.abs(a.astype(int) - R.base).max(2))
    F = np.max(F, 0); beside = np.r_[F[y - 22:y + 14, x - 11:x - 7].ravel(), F[y - 22:y + 14, x + 8:x + 12].ravel()]; assert beside.max() < 12 and F[y - 10:y + 6, x - 5:x + 6].max() > 25


def test_suggest_a_lamp_by_a_bookcase_is_no_fire(real):
    from engine.look import suggest
    g = suggest(Room(real(picture='bookcase.webp'), [1920, 1080])); by = lambda k: [q for q in g if q['type'] == k]
    assert len(by('fire')) == 1 and by('fire')[0]['box'][2] < .3 and not by('lights') and len(by('sky')) == 1; assert len(by('candles')[0]['points']) == 7      # four small ones on the mantel, three large ones near the camera


@pytest.mark.parametrize('light', [1., 1.06, 1.12, 1.2])
def test_firelight_never_shows_the_edge_of_its_box(real, tmp_path, light):
    s = real(); cv2.imwrite(str(tmp_path / 'b.png'), np.clip(cv2.imread(str(tmp_path / 'room.webp')) * light, 0, 255).astype(np.uint8)); s = real(picture='b.png', regions=[{'id': 'f', 'type': 'fire', 'box': [.16, .59, .275, .765], 'glow': 0}])
    w = Show(s, [1920, 1080]); F = w.fires[0]; x0, y0, x1, y1 = F.box; assert F.alive      # a well lit hearth stone reaches into the box
    for t in (3, 11.5, 40):
        d = w.room.base.copy(); F.draw(d, t); d = np.abs(d.astype(int) - w.room.base).max(2); step = [float(np.percentile(q, 90)) for q in (d[y1 - 3, x0:x1], d[y0 + 2, x0:x1], d[y0:y1, x0 + 2], d[y0:y1, x1 - 3])]; assert max(step) < 10, step


def test_the_big_greeting_has_no_double(scene):
    s = scene('new-year'); c = s['countdown']; assert c['big'] and c['after']; w = Show(s); z = c['zero']; from engine.signs import Finale
    q = next((q for q in w.screens if q.cd), None) or next(q for q in w.layers if type(q).__name__ == 'Board'); k = lambda t: (lambda im: (q.draw(im, t), diff(im, w.room.base))[1])(w.room.base.copy())
    assert k(z - 5) > 0 and k(z + .1) == k(z + 5) == 0 and 0 < k(z + Finale.HELLO - .9) < k(z + Finale.HELLO + 1)      # the board waits, then comes back softly


def test_a_wide_giant_fits_the_window(real, tmp_path):
    a = np.zeros((300, 700, 4), np.uint8); cv2.ellipse(a, (350, 150), (345, 145), 0, 0, 360, (40, 140, 240, 255), -1); cv2.imwrite(str(tmp_path / 'fish.png'), a)
    for e in ({}, {'size': .5}, {'place': [.56, .5]}):
        s = real(cutouts=[{'id': 'p', 'file': 'fish.png', 'kind': 'toy'}], regions=[{'id': 'sky', 'type': 'sky', 'box': [.53, .22, .8, .52], 'show': [], 'auto_front': False}], events=[dict({'at': '0:10', 'do': 'giant', 'who': 'p', 'where': 'sky', 'for': 20, 'say': 'x'}, **e)]); w = Show(s, [1280, 720]); p = w.sprites[0]; x0, _, x1, _ = p.region[0]
        for t in (15, 18, 25): b = p.seen(t)[0]; assert b[0] > x0 + 2 and b[2] < x1 - 2, (e, b, x0, x1) and b[3] < p.region[0][3] - 2


def test_a_board_steps_aside_for_the_big_numbers(scene):
    s = scene('new-year'); s = scene('new-year', regions=[g for g in s['regions'] if g['id'] != 'tv'], screen=[]); w = Show(s); z = s['countdown']['zero']; q = next(q for q in w.layers if type(q).__name__ == 'Board')
    def k(t): im = w.room.base.copy(); q.draw(im, t); return diff(im, w.room.base)
    assert k(z - 12) > k(z - 10.7) > 0 and not any(k(z + t) for t in (-10.1, -5, -.1, 0, 4)) and k(z + 9) > 0


def hearth():
    """A painted room with what real photos have: a firebox in pale lit stone, thin tongues of flame, candles above, a small fire far away on a green field."""
    r=np.random.default_rng(5); H,W=1080,1920; im=np.zeros((H,W,3),np.float32); im[:]=(38,52,70); im[int(.6*H):int(.72*H),int(.45*W):int(.75*W)]=(48,92,62)
    for y in range(int(.62*H),int(.87*H),44):      # stones, joined by light
        for x in range(0,int(.27*W),70): c=np.float32((91,146,222))*r.uniform(.84,1.09); cv2.rectangle(im,(x,y),(x+66,y+41),[float(v) for v in c],-1)
    x0,y0,x1,y1=[int(v) for v in (.06*W,.65*H,.14*W,.77*H)]; g=np.linspace(.5,1.7,y1-y0)[:,None,None]; im[y0:y1,x0:x1]=np.float32((14,31,84))*g
    for x,h,w in ((140,46,7),(158,74,9),(172,52,6),(191,82,10),(207,60,7),(222,70,9),(238,40,6)):
        for q in range(h): u=q/h; xx=x+5*np.sin(u*5+x); b=w*(1-u)**.7+1.2; y=y1-10-q; im[y,int(xx-b*1.9):int(xx+b*1.9)]=np.maximum(im[y,int(xx-b*1.9):int(xx+b*1.9)],(42,95,200)); im[y,int(xx-b):int(xx+b)]=(187-60*u,225-40*u,255)
    for x in (90,250,400): cv2.rectangle(im,(x-9,560),(x+9,620),(150,185,205),-1); cv2.ellipse(im,(x,543),(6,14),0,0,360,(190,235,255),-1)
    for x,h in ((1086,20),(1092,26),(1100,18)): cv2.ellipse(im,(x,720-h//2),(6,h//2),0,0,360,(185,225,252),-1); cv2.ellipse(im,(x,722),(6,5),0,0,360,(40,100,215),-1)
    im=cv2.GaussianBlur(im,(0,0),1.1)+r.normal(0,3,(H,W,1)); return np.clip(im,0,255).astype(np.uint8)


@pytest.mark.parametrize('light', [.93, 1., 1.05])
def test_suggest_a_firebox_in_lit_stone_and_a_far_fire(real, tmp_path, light):
    from engine.look import suggest
    cv2.imwrite(str(tmp_path / 'h.png'), np.clip(hearth() * light, 0, 255).astype(np.uint8)); n = []; g = suggest(Room(real(picture='h.png'), [1920, 1080]), n); f = [q['box'] for q in g if q['type'] == 'fire']; c = [q['points'] for q in g if q['type'] == 'candles']
    assert len(f) == 1; x0, y0, x1, y1 = f[0]; assert .03 < x0 < .075 and .13 < x1 < .18 and .6 < y0 < .7 and .75 < y1 < .82, f      # the opening, not the stone around it
    assert len(c) == 1 and len(c[0]) == 3 and all(p[1] < .55 for p in c[0]), c; assert light < 1 or len(n) == 1 and '0.570, 0.65' in n[0], n


def test_suggest_a_lampshade_before_an_orange_curtain_is_no_fire(real, tmp_path):
    from engine.look import suggest
    a = cv2.resize(cv2.imread(str(tmp_path / 'room.webp')), (1920, 1080)); cv2.rectangle(a, (1220, 330), (1420, 560), (40, 110, 215), -1); cv2.fillPoly(a, [np.array([[1270, 390], [1350, 390], [1375, 470], [1245, 470]])], (223, 237, 249)); cv2.imwrite(str(tmp_path / 's.png'), a); n = []
    f = [q['box'] for q in suggest(Room(real(picture='s.png'), [1920, 1080]), n) if q['type'] == 'fire']; assert len(f) == 1 and f[0][2] < .3 and not n, (f, n)


@pytest.mark.parametrize('box', [[.16, .59, .275, .765], [.13, .55, .29, .775], [.12, .5, .3, .8]])
def test_small_flames_beside_the_big_one_move_too(real, tmp_path, box):
    a = cv2.resize(cv2.imread(str(tmp_path / 'room.webp')), (1920, 1080)).astype(np.float32); few = [(507, 742, 26, 7), (521, 742, 20, 6), (498, 700, 24, 6)]
    for x, foot, h, w in few:
        for q in range(h):
            b = w * (1 - q / h) ** .8 + .8; p = a[foot - q]; p[int(x - b * 1.6):int(x + b * 1.6)] = np.maximum(p[int(x - b * 1.6):int(x + b * 1.6)], (60, 120, 215)); p[int(x - b):int(x + b)] = (195, 222, 252)
    cv2.imwrite(str(tmp_path / 's.png'), np.uint8(np.clip(cv2.GaussianBlur(a, (0, 0), .8), 0, 255))); w = Show(real(picture='s.png', regions=[{'id': 'f', 'type': 'fire', 'box': box, 'glow': 0}]), [1920, 1080]); F = w.fires[0]; F.k = 0.; F.sp = []; I = [w.room.base.copy() for _ in range(6)]
    for i, q in enumerate(I): F.draw(q, 3 + i * .31)
    move = lambda x0, y0, x1, y1: float(np.mean([np.abs(I[i][y0:y1, x0:x1].astype(np.float32) - I[i + 1][y0:y1, x0:x1]).mean() for i in range(5)])); m = [move(x - w_, y - h, x + w_, y - 2) for x, y, h, w_ in few]
    assert min(m) > 8, m; assert move(316, 793, 518, 817) < 4 and move(316, 822, 518, 838) < .5 and move(538, 600, 575, 780) < .5      # embers, hearth stone, and the wall of stones close beside them


@pytest.mark.parametrize('style', ['glow', 'chalk', 'paper'])
def test_one_message_leaves_before_the_next_comes(scene, style):
    s = scene('halloween'); g = next(g for g in s['regions'] if g['type'] == 'screen'); s = scene('halloween', regions=[dict(q, style=style) if q['id'] == g['id'] else q for q in S.load(s['folder'])['regions']], screen=[{'text': 'IIII', 'for': 10}, {'text': 'OOOO', 'for': 10}]); w = Show(s); q = w.screens[0]
    def at(t): im = np.zeros_like(w.room.base); q.draw(im, t); return im.astype(np.float32)
    t = np.arange(8.9, 10.1, .02); z = [q.now(v)[2] for v in t]; none = at(t[int(np.argmin(np.abs(np.array(z) - .5)))]); a, b = at(5.), at(15.); A, C = np.abs(a - none).max(2) > 40, np.abs(b - none).max(2) > 40; only_a, only_b = A & ~C, C & ~A; assert only_a.sum() > 20 and only_b.sum() > 20
    d = lambda im, k: float(np.abs(im - none).max(2)[k].mean()); share = lambda im, k, own, other: (d(im, k) - d(other, k)) / (d(own, k) - d(other, k))      # how much of a word is there, beyond the glow of the other
    for v in t: im = at(v); assert min(share(im, only_a, a, b), share(im, only_b, b, a)) < .06, v
