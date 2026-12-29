import cv2, numpy as np, pytest
from engine import inspect_, scene as S, signs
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
        for q in both.c: q['glow'].draw(b, both.gl * .13 * float(flicker(t, s['loop'], q['key'], 1.5)))
        far = np.ones(a.shape[:2], bool)      # away from the flames themselves only the glow may show, never a square of the plain picture
        for q in both.c: x, y, h = int(q['x']), int(q['y']), int(q['h']); far[y - int(1.3 * h):y + int(.8 * h) + 1, x - int(.62 * h):x + int(.62 * h) + 1] = False
        assert np.abs(a.astype(int) - b)[far].max() < 7; moved = max(moved, np.abs(a.astype(int) - b)[~far].max())
    assert moved > 25


def test_moving_takes_any_kind_of_number():
    from engine.picture import warp
    y, x = np.mgrid[:20, :20]; a = np.random.default_rng(1).integers(0, 255, (20, 20, 3)).astype(np.uint8); assert (warp(a, x * np.float64(1), y * np.float64(1)) == a).all()
