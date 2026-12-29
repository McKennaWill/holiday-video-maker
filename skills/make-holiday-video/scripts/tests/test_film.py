import json, os, shutil, subprocess, sys, time
import cv2, numpy as np, pytest
from engine import cli, deliver, matte, media, render, scene as S, sound
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope='module')
def made(rooms, tmp_path_factory):
    """A tiny video, made from start to finish by the real commands: three pieces, played three times."""
    d = str(tmp_path_factory.mktemp('film') / 'my film'); shutil.copytree(rooms / 'halloween', d); q = S.load(d); q.update(size=[640, 360], fps=24, loop='0:45', repeat_to='2:15', cards=[], events=[dict(q['events'][0], at='0:02'), {'at': '0:28', 'do': 'fireworks', 'where': 'sky', 'for': 12, 'say': 'Fireworks'}]); json.dump(q, open(os.path.join(d, 'scene.json'), 'w'))
    run = lambda *a: subprocess.run([sys.executable, os.path.join(HERE, 'holiday.py'), *a], cwd=d, capture_output=True, text=True)
    return d, run


def test_stops_goes_on_and_delivers(made):
    d, run = made; r = run('deliver'); assert "isn't finished yet" in r.stdout and r.stdout.endswith('DELIVER_PROBLEM\n')
    s, _ = S.check(S.load(d), d); P = os.path.join(d, 'work', 'pieces'); os.makedirs(P); open(os.path.join(P, 'junk.lock'), 'w').close(); render.work(s, P, 30, time.time() - 1); assert not [f for f in os.listdir(P) if f.endswith('.mp4')]      # time is up: nothing is started
    r = run('render', '--workers', '2'); assert r.stdout.endswith('RENDER_OK\n') and 'TIME' in r.stdout, r.stdout + r.stderr; n = {f: os.path.getmtime(os.path.join(P, f)) for f in os.listdir(P)}; assert len(n) == 3
    r = run('deliver'); assert r.stdout.endswith('DELIVER_OK\n') and 'no jump' in r.stdout, r.stdout + r.stderr; f = os.path.join(d, 'finished', 'Halloween-at-Maple-House.mp4'); assert media.frames(f) == 135 * 24
    q = S.load(d); q['events'][0]['for'] = 14; json.dump(q, open(os.path.join(d, 'scene.json'), 'w')); assert 'Something was changed' in run('deliver').stdout
    r = run('render'); assert r.stdout.endswith('RENDER_OK\n'); m = {f: os.path.getmtime(os.path.join(P, f)) for f in os.listdir(P)}; assert len(m) == 3 and sum(m.get(k) == v for k, v in n.items()) == 2      # only the piece that changed was redrawn


def test_pictures_once_played_three_times(made, tmp_path):
    d, run = made; s, _ = S.check(S.load(d), d); a, b = str(tmp_path / 'a.mp4'), str(tmp_path / 'b.mp4'); src = os.path.join(d, 'work', 'once.mp4'); deliver.repeat(src, a, 3); bad, good = deliver.inspect(s, a); assert not bad and os.path.getsize(a) < os.path.getsize(src) * 1.05
    F, size, twice = deliver.deliver(s, True); md = lambda p: media.run('-v', 'error', '-i', p, '-map', '0:v', '-f', 'framemd5', '-').stdout.splitlines()[-3240:]; g = lambda p: [l.split(b',')[-1] for l in md(p)]; assert twice and g(a) == g(F[0]) and len(g(a)) == 3240
    F, size, twice = deliver.deliver(s, False, os.path.getsize(src) * 1.2); assert not twice and len(F) == 1


def test_faults_are_found(made, tmp_path):
    d, run = made; s, _ = S.check(S.load(d), d); src = os.path.join(d, 'work', 'once.mp4'); b = str(tmp_path / 'b.mp4'); media.run('-v', 'error', '-i', src, '-t', '40', '-an', '-c', 'copy', b); bad, _ = deliver.inspect(dict(s, repeats=1), b); assert any('seconds long' in x for x in bad) and any('sound is missing' in x for x in bad)
    media.run('-v', 'error', '-i', src, '-t', '45', '-c:v', 'copy', '-af', 'volume=0', b); assert any('silence' in x for x in deliver.inspect(dict(s, repeats=1), b)[0])


def test_parts_join_again(tmp_path):
    p = tmp_path / 'My-Film.mp4'; p.write_bytes(np.random.default_rng(1).bytes(40 << 20)); F = deliver.split(str(p), 24 << 20); assert [os.path.basename(f) for f in F] == ['My-Film.mp4.part1', 'My-Film.mp4.part2', 'My-Film.mp4.part3', 'JOIN-on-Windows.bat', 'JOIN-on-Mac.command']
    q = tmp_path / 'other place'; q.mkdir(); [shutil.move(f, q) for f in F]; r = subprocess.run(['sh', str(q / 'JOIN-on-Mac.command')], capture_output=True, text=True); assert 'Done' in r.stdout and (q / 'My-Film.mp4').read_bytes() == p.read_bytes(); os.remove(q / 'My-Film.mp4.part2'); assert 'missing' in subprocess.run(['sh', str(q / 'JOIN-on-Mac.command')], capture_output=True, text=True).stdout
    b = (q / 'JOIN-on-Windows.bat').read_bytes(); assert b.count(b'\r\n') == b.count(b'\n') and b'"My-Film.mp4.part1" + "My-Film.mp4.part2"' in b and str(40 << 20).encode() in b


@pytest.mark.parametrize('bed', [b for b in S.BEDS if b != 'none'])
def test_beds_close(bed):
    x = sound.BED[bed](sound.SR * 24, sound.rng(bed)); d = np.abs(np.diff(x, axis=0)); assert np.abs(x[0] - x[-1]).max() <= d.max() and np.abs(x).max() < .9 and x.std() > 1e-3


def test_song_and_booms(scene, rooms, tmp_path):
    p = str(rooms / 'halloween' / 'tune.wav'); media.run('-v', 'error', '-f', 'lavfi', '-i', 'sine=440:duration=20', p); s = scene('halloween', loop='1:00', repeat_to='2:00', events=[], cards=[], sound={'bed': 'embers', 'songs': ['tune.wav']}); w = sound.make(s, [(50., .25)], str(tmp_path / 'a.wav')); m = sound.measure(w); assert abs(m['long'] - 120) < .01 and m['peak'] < -1 and m['silent'] == 0
    q = scene('halloween', loop='1:00', repeat_to='1:00', events=[], cards=[], sound={'bed': 'embers'}); import wave; L = []
    for b in ([], [(30., .25)]):
        with wave.open(sound.make(q, b, str(tmp_path / 'b.wav'))) as f: L.append(np.frombuffer(f.readframes(f.getnframes()), '<i2').reshape(-1, 2) / 32768)
    d = np.abs(L[1] - L[0]).max(1); assert 30.3 < np.flatnonzero(d > .02)[0] / sound.SR < 30.6


def test_cutout_from_a_photo(rooms, tmp_path):
    import draw; pytest.importorskip('onnxruntime'); r = draw.room('winter')[:, 700:1700]; b = cv2.GaussianBlur(r, (0, 0), 2); c = draw.CUTS['dog'](); a = c[..., 3:] / 255.; b[300:1020, 280:760] = b[300:1020, 280:760] * (1 - a) + c[..., :3] * a; p = str(tmp_path / 'dog.jpg'); cv2.imwrite(p, b); o, v, n = matte.cut(p); im = cv2.imread(o, -1); ys, xs = np.nonzero(c[..., 3] > 128); assert im.shape[2] == 4 and abs(im.shape[0] - np.ptp(ys)) < 20 and abs(im.shape[1] - np.ptp(xs)) < 20 and im[5, 5, 3] < 40; assert .8 < (im[..., 3] > 128).sum() / (c[..., 3] > 128).sum() < 1.15
