import json, os, subprocess, sys
import pytest
from engine import scene as S
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = {'version': 1, 'picture': 'room.png', 'loop': '3:00', 'repeat_to': '6:00', 'regions': [{'id': 'sofa', 'type': 'object', 'box': [.4, .6, .8, .9]}, {'id': 'sky', 'type': 'sky', 'box': [.4, .1, .8, .4]}],
        'cutouts': [{'id': 'cat', 'file': 'cat.png'}], 'events': [{'at': '0:20', 'do': 'peek', 'who': 'cat', 'behind': 'sofa', 'for': 15, 'say': 'A cat looks over the sofa'}]}
def check(**k): return S.check(dict(json.loads(json.dumps(BASE)), **k), '.', files=False)
def ev(**k): return [dict(BASE['events'][0], **k)]


def test_good(): assert check()[1].problems == []


@pytest.mark.parametrize('change, says', [
    ({'evnts': []}, 'Did you mean "events"?'), ({'version': 2}, 'version 1'), ({'loop': 'ten'}, '"loop" must be a time'), ({'size': [3841, 2160]}, 'even numbers'), ({'size': 'huge'}, 'Choose from: 4k'),
    ({'events': ev(do='peak')}, 'Did you mean "peek"?'), ({'events': ev(behind='sofaa')}, 'Did you mean "sofa"?'), ({'events': ev(who='dog')}, 'no cutout has that id'), ({'events': ev(at='2:55')}, 'would jump. Start it by 2:45'), ({'events': ev(at='9:00')}, 'after the loop ends'), ({'events': ev(at='soon')}, 'must be a time'),
    ({'events': [{'at': '0:20', 'do': 'peek', 'who': 'cat'}]}, 'also needs "behind"'), ({'events': ev() + ev(at='0:30')}, 'Two surprises overlap'), ({'events': [{'at': '0:20', 'do': 'sit', 'who': 'cat', 'place': [800, 600]}]}, 'look like pixels'), ({'events': [{'at': '0:20', 'do': 'fireworks', 'where': 'sofa'}]}, 'must be a sky'),
    ({'regions': [{'id': 'a', 'type': 'fyre', 'box': [0, 0, 1, 1]}], 'events': []}, 'Did you mean "fire"?'), ({'regions': [{'id': 'a', 'type': 'fire', 'box': [.5, .5, .2, .8]}], 'events': []}, 'third number must be larger'), ({'regions': [{'id': 'a', 'type': 'sky', 'box': [.1, .1, .5, .5], 'show': ['sno']}], 'events': []}, 'Did you mean "snow"?'),
    ({'regions': [{'id': 'a', 'type': 'fire'}], 'events': []}, 'say where it is'), ({'cutouts': [{'id': 'cat', 'file': 'x.png', 'kind': 'person'}]}, 'untouched framed photo'), ({'cards': [{'url': 'LINK', 'at': ['0:40']}]}, 'not a web address yet'), ({'cards': [{'url': 'https://a.co/b', 'at': ['2:30']}]}, 'Start it by 2:17'),
    ({'cards': [{'url': 'https://a.co/b', 'at': ['0:40', '1:00']}]}, 'Two QR cards'), ({'screen': [{'text': 'hi'}]}, 'no region of type "screen"'), ({'countdown': {'zero_at': '5:00'}}, 'past the end'), ({'countdown': {'zero_at': '2:00', 'clock': 'noonish'}}, 'real time'), ({'sound': {'bed': 'fire place'}}, 'Choose from: fire'),
    ({'cutouts': [{'id': 'cat', 'file': 'x.png', 'stay': {'do': 'lie', 'place': [.3, .9]}}]}, 'two places at once')])
def test_plain_errors(change, says):
    r = check(**change)[1]; assert any(says in p for p in r.problems), r.problems


def test_missing_files_are_named(tmp_path):
    r = S.check(dict(BASE), str(tmp_path))[1]; assert any('"room.png" is not in the folder' in p for p in r.problems) and any('"cat.png"' in p for p in r.problems)


def test_nonsense_never_crashes():
    for k in S.TOP:
        for v in (5, 'x', [], {}, [5], [None], [{}], [[]], True, -1, {'a': 1}, [{'id': 5, 'type': [], 'box': 'x', 'do': {}, 'at': [], 'where': 'z'}]):
            try: S.check(dict(json.loads(json.dumps(BASE)), **{k: v}), '.', files=False)
            except TypeError as e: raise AssertionError(f'{k} = {v!r}: {e}')


def test_quiet_and_cards_count():
    assert any('Quiet for more than 40' in n for n in check()[1].notes)
    e = [dict(BASE['events'][0], at=a) for a in ('0:10', '1:00', '1:50', '2:35')]; assert not any('Quiet' in n for n in check(events=e)[1].notes)


def test_timeline():
    s, r = check(events=ev(say='A cat | looks\nover')); t = S.timeline(s); assert '| 0:20 | 15 | cat | A cat / looks over | 3:20 |' in t and 'plays 2 times' in t


def test_repeats_and_countdown():
    assert check(repeat_to='7:00')[0]['repeats'] == 2; s, r = check(countdown={'zero_at': '2:00'}); assert s['repeats'] == 1 and not r.problems


def test_clock(): assert S.parse_clock('12:00 AM') == 0 and S.parse_clock('11:50 pm') == 85800 and S.parse_clock('23:50') == 85800 and S.parse_clock('13:00 PM') is None and S.say_clock(-600) == '11:50:00 PM'


def test_plan_example_is_right():
    t = open(os.path.join(HERE, '..', '..', '..', 'docs', 'plan.md'), encoding='utf-8').read(); d = json.loads(t.split('```json')[1].split('```')[0]); d['cards'] = []; d['screen'] = []; assert S.check(d, '.', files=False)[1].problems == []


def test_examples_and_their_timelines():
    for n in ('halloween', 'winter', 'new-year'):
        d = os.path.join(HERE, 'examples', n); s, r = S.check(S.load(d), d, files=False); assert not r.problems and not r.notes, (n, r.problems, r.notes)
        if n == 'halloween': assert open(os.path.join(d, 'timeline.md'), encoding='utf-8').read() == S.timeline(s)


def test_commands_speak_plainly(tmp_path):
    run = lambda *a: subprocess.run([sys.executable, os.path.join(HERE, 'holiday.py'), *a], cwd=tmp_path, capture_output=True, text=True)
    r = run('check'); assert r.returncode == 1 and 'There is no scene.json here' in r.stdout and r.stdout.endswith('CHECK_PROBLEM\n')
    (tmp_path / 'scene.json').write_text('{"a": 1,}'); assert 'typing mistake on line 1' in run('check').stdout; assert 'Did you mean "render"?' in run('rendr').stdout; assert 'deliver' in run('help').stdout
    (tmp_path / 'scene.json').write_text('{"picture": "a.png", "regions": [{"id": "s", "type": "sky", "box": [0, 0, 1, 1]}]}'); (tmp_path / 'a.png').write_bytes(b'not a picture'); r = run('check'); assert 'not a picture this program can read' in r.stdout and 'Traceback' not in r.stdout + r.stderr


def test_the_reference_page_names_every_word():
    from engine import scene as S
    t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'references', 'engine.md'), encoding='utf-8').read()
    words = [*S.REGIONS, *S.SHOWS, *S.DO, *S.BEDS, *S.FONTS, *S.SCREEN_STYLES, *S.SIZES, *S.KINDS, *S.TOP, *S.REGION_KEYS, *S.CUTOUT_KEYS, *S.CARD_KEYS, *S.COUNTDOWN_KEYS, *S.SCREEN_KEYS, *S.SOUND_KEYS, *[w for a, b in S.DO.values() for w in a + b]]
    assert not [w for w in dict.fromkeys(words) if f'`{w}`' not in t and f'"{w}"' not in t and f'`{w}:' not in t]


def test_no_placeholder_is_left_in_the_reference_page():
    t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'references', 'engine.md'), encoding='utf-8').read(); assert '@@' not in t and 'TODO' not in t
