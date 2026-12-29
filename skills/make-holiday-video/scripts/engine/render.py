"""Stills, the preview, and the whole video in pieces that can be drawn in any order, stopped, and picked up again."""
import glob, hashlib, json, math, os, re, shutil, subprocess, sys, time
import cv2, numpy as np
from . import media, sound
from .scene import CARD_FADE, SceneError, clock
from .show import Show, cache

PIECE = 20                 # seconds in a piece
LIMIT = 380 * 10 ** 6      # the largest file a chat can hand over
HERE = os.path.dirname(os.path.abspath(__file__))


def out(*a): print(*a, flush=True)
def name(s): return re.sub(r'[^\w]+', '-', s['title'], flags=re.A).strip('-') or 'Holiday-Video'
def long(t): return 'under a minute' if t < 50 else f'about {max(1, round(t / 60))} minute{"s" if round(t / 60) > 1 else ""}' if t < 5400 else f'about {t / 3600:.1f} hours'


def memory():
    """Free memory in GB."""
    try:
        with open('/proc/meminfo') as f: free = int(re.search(r'MemAvailable:\s+(\d+)', f.read())[1]) / 2 ** 20
        for p in ('/sys/fs/cgroup/memory.max',):      # a container may allow less than the machine has
            if os.path.exists(p):
                v = open(p).read().strip()
                if v != 'max': free = min(free, (int(v) - int(open('/sys/fs/cgroup/memory.current').read())) / 2 ** 30)
        return free
    except (OSError, TypeError, ValueError): pass
    try:
        if sys.platform == 'darwin': return int(subprocess.check_output(['sysctl', '-n', 'hw.memsize'])) / 2 ** 30 * .6
        import ctypes
        class M(ctypes.Structure): _fields_ = [('n', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ('total', 'free', 'tp', 'fp', 'tv', 'fv', 'x')]
        m = M(); m.n = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.free / 2 ** 30
    except Exception: return 8.


def processors():
    try: return len(os.sched_getaffinity(0))
    except AttributeError: return os.cpu_count() or 2


def workers(s):
    need = .35 + 1.25 * s['size'][0] * s['size'][1] / 8294400      # GB for one worker, with its encoder; measured
    return max(1, min(processors(), int(memory() * .85 / need), 16))


# ---------------------------------------------------------------- what a piece depends on
def _hash(*parts):
    h = hashlib.sha256()
    for p in parts: h.update(json.dumps(p, sort_keys=True, default=str).encode())
    return h.hexdigest()[:16]


def _file(p):
    with open(p, 'rb') as f: return hashlib.sha256(f.read()).hexdigest()


def pieces(s):
    """(first picture, how many, file name) for one round. The name changes only when something seen in that piece changes, so a small edit redraws little."""
    code = [_file(p) for p in sorted(glob.glob(os.path.join(HERE, '*.py'))) if os.path.basename(p) not in ('cli.py', 'deliver.py', 'look.py', 'matte.py', 'sound.py', 'inspect_.py', 'render.py')]; d = s['folder']; f = lambda n: _file(os.path.join(d, n)); cuts = {c['id']: (c, f(c['file'])) for c in s['cutouts']}; still = {k: s[k] for k in ('size', 'fps', 'loop', 'regions', 'screen', 'font', 'seed', 'countdown')}
    base = _hash(code, still, f(s['picture']), [f(m['photo']) for m in s['screen'] if m.get('photo')], s['stays'], [cuts[e['who']] for e in s['stays']]); n, N = PIECE * s['fps'], int(s['loop'] * s['fps']); o = []
    for a in range(0, N, n):
        m = min(n, N - a); t0, t1 = a / s['fps'], (a + m) / s['fps']; ev = [e for e in s['events'] if e['start'] < t1 and e['end'] > t0]; cd = [{k: v for k, v in c.items() if k != 'starts'} | {'on': [t for t in c['starts'] if t < t1 and t + c['hold'] + 2 * CARD_FADE > t0]} for c in s['cards']]
        o.append((a, m, _hash(base, a, m, ev, [cuts[e['who']] for e in ev if e.get('who')], [f(e['photo']) for e in ev if e.get('photo')], [c for c in cd if c['on']]) + '.mp4'))
    return o


# ---------------------------------------------------------------- pictures to look at
def at_width(s, w): k = min(1., w / s['size'][0]); return [int(v * k) // 2 * 2 for v in s['size']]


def stills(s, times, full=False):
    w = Show(s, None if full else at_width(s, 1920)); o = []; os.makedirs(os.path.join(s['folder'], 'stills'), exist_ok=True)
    for t in times:
        im = w.frame(t); p = os.path.join(s['folder'], 'stills', clock(t).replace(':', '-') + (f'-{round(t % 1 * 100):02d}' if t % 1 else '') + '.jpg'); cv2.imencode('.jpg', im, [cv2.IMWRITE_JPEG_QUALITY, 93])[1].tofile(p); o.append(p); out(p)
    if len(o) > 1:      # everything on one sheet, to look at once
        n = math.ceil(math.sqrt(len(o))); W = 1920 // n if n > 1 else 960; T = []
        for p, t in zip(o, times): im = cv2.imdecode(np.fromfile(p, np.uint8), 1); im = cv2.resize(im, (W, W * im.shape[0] // im.shape[1]), interpolation=cv2.INTER_AREA); cv2.rectangle(im, (0, 0), (86, 24), (0, 0, 0), -1); cv2.putText(im, clock(t), (6, 18), cv2.FONT_HERSHEY_SIMPLEX, .58, (255, 255, 255), 1, cv2.LINE_AA); T.append(im)
        while len(T) % n: T.append(np.zeros_like(T[0]))
        p = os.path.join(s['folder'], 'stills', 'sheet.jpg'); cv2.imencode('.jpg', np.vstack([np.hstack(T[i:i + n]) for i in range(0, len(T), n)]), [cv2.IMWRITE_JPEG_QUALITY, 92])[1].tofile(p); out(f'All of them on one sheet: {p}')
    return w


def moments(s, most=60.):
    """The stretches worth showing in a preview: the start, each surprise, each card, and the big moment."""
    T = s['loop']; c = [(0., 4.)]
    for e in s['events']: k = min(6. if e['long'] >= 6 else e['long'], e['long']); c.append((e['start'] + (.4 if e['do'] not in ('walk', 'fly') else (e['long'] - k) / 2), k))
    for a in s['cards']:
        if a['starts']: c.append((a['starts'][0] + .2, 4.))
    if s['countdown']: z = s['countdown']['zero']; c.append((max(0, z - 4), 8.))
    k = min(1., most / sum(q[1] for q in c)); c = sorted((a, max(1.5, L * k)) for a, L in c); o = []
    for a, L in c:
        a, L = round(a, 1), round(min(L, T - a), 1)
        if o and a < o[-1][0] + o[-1][1]: o[-1] = (o[-1][0], round(max(o[-1][1], a + L - o[-1][0]), 1))
        elif L > .5: o.append((a, L))
    return o


def preview(s, path=None):
    W, H = at_width(s, 1280); w = Show(s, [W, H]); fps = s['fps'] if s['fps'] <= 30 else s['fps'] // 2; d = os.path.join(s['folder'], 'work'); os.makedirs(d, exist_ok=True); path = path or os.path.join(s['folder'], f'{name(s)}-preview.mp4'); M = moments(s); T0 = time.time()
    p, q = os.path.join(d, 'preview.mp4'), os.path.join(d, 'preview.wav'); full = sound.make(dict(s, repeats=1), w.booms(), os.path.join(d, 'round.wav')); e = media.encoder(p, W, H, fps, 20, threads=max(1, processors() - 1)); import wave
    with wave.open(full) as f, wave.open(q, 'wb') as g:
        g.setparams(f.getparams()); z = np.linspace(0, 1, 2400)[:, None]
        for a, L in M:
            for i in range(round(L * fps)):
                im = w.frame(a + i / fps); t = clock(a); cv2.putText(im, t, (14, H - 16), cv2.FONT_HERSHEY_SIMPLEX, .6, (0, 0, 0), 4, cv2.LINE_AA); cv2.putText(im, t, (14, H - 16), cv2.FONT_HERSHEY_SIMPLEX, .6, (235, 235, 235), 1, cv2.LINE_AA); e.stdin.write(im.tobytes())
            f.setpos(int(a * sound.SR)); x = np.frombuffer(f.readframes(round(L * sound.SR)), '<i2').reshape(-1, 2).astype(np.float32); x[:2400] *= z; x[-2400:] *= z[::-1]; g.writeframes(x.astype('<i2').tobytes())
    finish(e); media.run('-v', 'error', '-i', p, '-i', q, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', path)
    for x in (p, q, full): os.remove(x)
    return path, sum(L for _, L in M), time.time() - T0, w


def finish(e):
    e.stdin.close(); r = e.stderr.read().decode('utf-8', 'replace')
    if e.wait(): raise SceneError('The video tool stopped: ' + r.strip()[-400:])


# ---------------------------------------------------------------- the whole video
class Lock:
    """Held while a render runs, and let go by the computer itself if the program is stopped."""
    def __init__(s, p): s.p = p
    def __enter__(s):
        s.f = open(s.p, 'a+')
        try:
            if os.name == 'nt': import msvcrt; s.f.seek(0); msvcrt.locking(s.f.fileno(), msvcrt.LK_NBLCK, 1)
            else: import fcntl; fcntl.flock(s.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: s.f.close(); raise SceneError('This video is already being made by another run. Wait for that one to finish.')
        return s
    def __exit__(s, *a): s.f.close()


def draw_piece(w, s, a, m, path, crf):
    tmp = path[:-4] + f'.{os.getpid()}.part.mp4'; e = media.encoder(tmp, w.W, w.H, s['fps'], crf)
    try:
        for i in range(a, a + m): e.stdin.write(w.frame(i / s['fps']).tobytes())
    except BrokenPipeError: pass
    finish(e); n = media.frames(tmp)
    if n != m: raise SceneError(f'A piece came out with {n} pictures instead of {m}. Is the disk full?')
    os.replace(tmp, path)


def work(s, d, crf, until):
    """One worker: takes the next piece nobody has, until there are none or time is up."""
    todo = [p for p in pieces(s) if not os.path.exists(os.path.join(d, p[2]))]; w = None; parent = os.getppid()
    for a, m, f in todo:
        p = os.path.join(d, f)
        if os.path.exists(p): continue
        if time.time() > until or (os.name != 'nt' and os.getppid() != parent) or os.path.exists(os.path.join(d, 'stop')): break
        try: os.close(os.open(p + '.lock', os.O_CREAT | os.O_EXCL))
        except FileExistsError: continue
        if not os.path.exists(p):
            w = w or Show(s); t = time.time(); draw_piece(w, s, a, m, p, crf); out(json.dumps({'piece': a // (PIECE * s['fps']), 'frames': m, 'took': time.time() - t}))
        os.remove(p + '.lock')


def estimate(s, left, n, w=None):
    """Seconds to draw the pictures that are left, from drawing and encoding a few here, busy moments included."""
    w = w or Show(s); T, fps = s['loop'], s['fps']; import tempfile
    busy = [e['start'] + e['long'] * .4 for e in s['events']]; share = min(1., sum(e['long'] for e in s['events']) / T)
    def cost(ts):
        if not ts: return 0.
        with tempfile.TemporaryDirectory() as d:
            t = time.time(); e = media.encoder(os.path.join(d, 'x.mp4'), w.W, w.H, fps)
            for a in ts:
                for i in range(8): e.stdin.write(w.frame(a + i / fps).tobytes())
            finish(e); return (time.time() - t) / len(ts) / 8
    a, b = cost([T * .013, T * .37]), cost(busy[:: max(1, len(busy) // 4)][:4]); one = (a * (1 - share) + (b or a) * share) * .75      # the first picture of each stretch costs more than the rest
    return one * left / n * (1 + .26 * (n - 1))      # processors share memory, so each is slower beside others. Measured: 12 minutes for ten in 4K, four at a time


def render(s, minutes=100, n=None, crf=19, scene_path='scene.json'):
    d = os.path.join(s['folder'], 'work', 'pieces'); os.makedirs(d, exist_ok=True); T0 = time.time()
    with Lock(os.path.join(s['folder'], 'work', 'lock')):
        for f in glob.glob(os.path.join(d, '*.lock')) + glob.glob(os.path.join(d, '*.part.mp4')): os.remove(f)
        P = pieces(s); have = lambda: [p for p in P if os.path.exists(os.path.join(d, p[2]))]; left = sum(p[1] for p in P) - sum(p[1] for p in have()); n = n or workers(s); n = max(1, min(n, len(P) - len(have()) or 1)); W, H = s['size']
        w = None
        if left:
            w = Show(s); free = shutil.disk_usage(d).free; rate = (12 if W * H > 4e6 else 6) * 1e6 / 8 * s['loop']
            if free < rate * 2.5: raise SceneError(f'The disk has only {free / 2 ** 30:.1f} GB free, and this video needs up to {rate * 2.5 / 2 ** 30:.1f}. Delete something large, or set "size" to "1080p".')
            t = estimate(s, left, n, w); out(f'{clock(s["loop"])} to draw at {W}x{H}, {s["fps"]} pictures a second' + (f' ({len(have())} of {len(P)} pieces are already done)' if have() else '') + f'. {n} at a time.\nTIME  {long(t + 20)} for the drawing' + (f'. That is more than one pass of {minutes} minutes, so this will pause {math.ceil(t / 60 / minutes) - 1} time(s): run the same command again each time.' if t / 60 > minutes else '.'))
            code = os.path.join(os.path.dirname(HERE), 'holiday.py'); ps = [subprocess.Popen([sys.executable, code, 'worker', '--scene', scene_path, '--until', str(T0 + minutes * 60), '--quality', str(crf)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for _ in range(n)]
            import threading; said = [[] for _ in ps]; done = [len(have())]; len0 = done[0]; t1 = time.time(); spoke = [0.]
            def listen(p, o):
                for l in p.stdout:
                    l = l.decode('utf-8', 'replace').rstrip(); o.append(l)
                    if l.startswith('{"piece"'):
                        done[0] += 1; k = len(P) - done[0]
                        if not k or (done[0] - len0 >= n and time.time() - spoke[0] > 60): spoke[0] = time.time(); f = sum(p[1] for p in have()) - (sum(p[1] for p in P) - left); out(f'{time.strftime("%H:%M")}  {done[0]} of {len(P)} pieces' + (f', {long((time.time() - t1) / max(1, f) * (left - f))} to go' if k else ''))
            th = [threading.Thread(target=listen, args=a, daemon=True) for a in zip(ps, said)]; [t.start() for t in th]
            try: [p.wait() for p in ps]
            except BaseException: [p.terminate() for p in ps]; raise
            [t.join() for t in th]
            for p, o in zip(ps, said):
                if p.returncode: raise SceneError('A worker stopped: ' + (' '.join(o[-3:])[-500:] or f'code {p.returncode}. If it keeps happening there may be too little memory: add --workers {max(1, n - 1)}') + '. What is finished is kept; run render again.')
        if len(have()) < len(P): out(f'{len(have())} of {len(P)} pieces are done and kept. Run the same command again to carry on.'); return None
        return join(s, d, P, w or Show(dict(s, cards=[]), at_width(s, 1280)), T0)


def join(s, d, P, w, T0):
    out('Joining the pieces and making the sound.'); W = os.path.join(s['folder'], 'work'); L = os.path.join(W, 'list.txt'); booms = w if isinstance(w, list) else w.booms()
    with open(L, 'w', encoding='utf-8') as f: f.writelines(f"file 'pieces/{p[2]}'\n" for p in P)
    loop, wav = os.path.join(W, 'round.mp4'), os.path.join(W, 'sound.wav'); media.run('-v', 'error', '-f', 'concat', '-safe', 0, '-i', L, '-c', 'copy', '-video_track_timescale', int(s['fps'] * 512), loop); sound.make(s, booms, wav); m = sound.measure(wav); o = os.path.join(W, 'once.mp4')      # pictures once, sound for the whole length
    media.run('-v', 'error', '-i', loop, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-metadata', f'title={s["title"]}', o); save(os.path.join(W, 'made.json'), {'sound': m, 'key': [p[2] for p in P], 'repeats': s['repeats'], 'loop': s['loop'], 'soundkey': sound_key(s)}); os.remove(wav); os.remove(loop); keep = {p[2] for p in P}
    for f in glob.glob(os.path.join(d, '*.mp4')):      # pieces from before a change are of no more use
        if os.path.basename(f) not in keep: os.remove(f)
    out(f'Took {long(time.time() - T0)} this time.'); return o


def save(p, d):
    with open(p + '.part', 'w', encoding='utf-8') as f: json.dump(d, f)
    os.replace(p + '.part', p)


def sound_key(s): return _hash(s['sound'], s['repeats'], s['title'], s['seed'], [_file(os.path.join(s['folder'], p)) for p in s['sound']['songs']], _file(os.path.join(HERE, 'sound.py')))
