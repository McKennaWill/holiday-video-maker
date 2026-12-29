"""Checks the finished video itself, and puts it in a form that can be handed over."""
import glob, json, os, re, shutil, struct
import cv2, numpy as np
from . import media
from .render import LIMIT, name, out, pieces, sound_key
from .scene import SceneError, clock


# ---------------------------------------------------------------- one round of pictures, listed several times
def boxes(b, a=0, z=None):
    z = len(b) if z is None else z
    while a < z:
        n, k = struct.unpack('>I4s', b[a:a + 8]); h = 8
        if n == 1: n = struct.unpack('>Q', b[a + 8:a + 16])[0]; h = 16
        if n < h: raise SceneError('The video file is damaged. Run render again.')
        yield k, a, a + h, a + n; a += n


def box(k, b): return struct.pack('>I4s', len(b) + 8, k) + b


def _table(b, fmt, skip=8):      # version and flags, a count, then rows
    n = struct.unpack('>I', b[skip - 4:skip])[0]; return np.frombuffer(b[skip:skip + n * struct.calcsize('>' + fmt)], '>u4').reshape(n, -1)


def repeat(src, dst, n):
    """Writes a video whose pictures play n times, while the file holds them once. The index of an MP4 may point at the same pictures again; the sound is really there for the whole length."""
    size = os.path.getsize(src); top = {}
    with open(src, 'rb') as f:
        a = 0
        while a < size:
            f.seek(a); h = f.read(16); L, k = struct.unpack('>I4s', h[:8])
            if L == 1: L = struct.unpack('>Q', h[8:16])[0]
            if L < 8: raise SceneError('The video file is damaged. Run render again.')
            top[k] = (a, L); a += L
        f.seek(top[b'ftyp'][0]); ft = f.read(top[b'ftyp'][1]); f.seek(top[b'moov'][0]); mv = f.read(top[b'moov'][1])
    if top[b'moov'][0] < top[b'mdat'][0]: raise SceneError('Unexpected order in the video file.')
    scale = {}
    def walk(b, a, z, video, shift):
        o = b''
        for k, s, i, e in boxes(b, a, z):
            q = b[i:e]
            if k == b'trak': v = b'vide' in q[:q.find(b'minf')][-400:]; o += box(k, walk(b, i, e, v, shift)); continue
            if k in (b'moov', b'mdia', b'minf', b'stbl', b'edts'): o += box(k, walk(b, i, e, video, shift)); continue
            if video and n > 1:
                if k == b'tkhd': assert q[0] == 0; q = q[:20] + struct.pack('>I', struct.unpack('>I', q[20:24])[0] * n) + q[24:]
                elif k == b'mdhd': assert q[0] == 0; q = q[:16] + struct.pack('>I', struct.unpack('>I', q[16:20])[0] * n) + q[20:]
                elif k == b'elst':
                    c = struct.unpack('>I', q[4:8])[0]; r = bytearray(q); w = 12 if q[0] == 0 else 20; p = 8 + (c - 1) * w; f = '>I' if q[0] == 0 else '>Q'; m = struct.calcsize(f); r[p:p + m] = struct.pack(f, struct.unpack(f, q[p:p + m])[0] * n); q = bytes(r)
                elif k in (b'stts', b'ctts'): t = np.tile(_table(q, 'II'), (n, 1)); q = q[:4] + struct.pack('>I', len(t)) + t.tobytes()
                elif k == b'stss': t = _table(q, 'I'); t = np.concatenate([t + j * walk.count for j in range(n)]).astype('>u4'); q = q[:4] + struct.pack('>I', len(t)) + t.tobytes()
                elif k == b'stsz':
                    u, c = struct.unpack('>II', q[4:12]); q = q[:8] + struct.pack('>I', c * n) + q[12:] * n
                elif k == b'stsc': t = _table(q, 'III'); t = np.concatenate([t + np.array([j * walk.chunks, 0, 0]) for j in range(n)]).astype('>u4'); q = q[:4] + struct.pack('>I', len(t)) + t.tobytes()
                elif k in (b'sdtp',): q = q[:4] + q[4:] * n
                elif k in (b'sgpd', b'sbgp'): continue
            if k == b'stco': t = _table(q, 'I').astype(np.int64) + shift; t = np.tile(t, (n if video else 1, 1)); big = t.max() >= 2 ** 32; q = q[:4] + struct.pack('>I', len(t)) + t.astype('>u8' if big else '>u4').tobytes(); k = b'co64' if big else k
            elif k == b'co64': raise SceneError('One round is over 4 GB. Set "size" to "1080p" or shorten "loop".')
            o += box(k, q)
        return o
    for k, s, i, e in boxes(mv, 8):
        if k == b'trak' and b'vide' in mv[i:e][:mv[i:e].find(b'minf')]:
            j = mv.find(b'stsz', i, e); walk.count = struct.unpack('>I', mv[j + 12:j + 16])[0]; j = mv.find(b'stco', i, e); walk.chunks = struct.unpack('>I', mv[j + 8:j + 12])[0]
    mo = lambda shift: box(b'moov', walk(mv, 8, len(mv), False, shift)); a, L = top[b'mdat']; new = mo(len(ft) + len(mo(0)) - a); tmp = dst + '.part'
    if len(ft) + len(new) != len(ft) + len(mo(0)): raise SceneError('One round is too large for this file type. Set "size" to "1080p".')
    with open(src, 'rb') as f, open(tmp, 'wb') as g:      # the index goes first, so it starts at once on a TV or the web
        g.write(ft + new); f.seek(a)
        while L > 0: b = f.read(min(L, 1 << 24)); g.write(b); L -= len(b)
    os.replace(tmp, dst); return dst


# ---------------------------------------------------------------- is it right?
def inspect(s, p):
    """Every fault found in the finished file itself, and a list of what was checked."""
    bad, good = [], []; T = s['loop'] * s['repeats']; N = int(round(T * s['fps'])); f = media.facts(p); n = media.frames(p); W, H = s['size']
    ok = lambda c, a, b: (good if c else bad).append(a if c else b)
    ok(abs(f['long'] - T) < .1, f'length {clock(T)}', f'it is {f["long"]:.1f} seconds long, not {T:.0f}'); ok(n == N, f'{n} pictures', f'it has {n} pictures, not {N}'); ok(f['size'] == (W, H), f'{W}x{H}', f'it is {f["size"]}, not {W}x{H}'); ok(f['audio'] == 'aac', 'sound is there', 'the sound is missing'); e = media.damaged(p); ok(not e, 'plays from start to end', f'parts of it can\'t be played ({e})')
    P = lambda t, last=False: media.picture(p, t, (W, H), last); d = 1 / s['fps']; diff = lambda a, b: float(np.abs(a.astype(np.int16) - b).mean()); a, b = P(0), P(d * 1.001 + .001); z = P(.3, True)
    if a is None or b is None or z is None: bad.append('the start or the end can\'t be played')
    else:
        joins = [('the end back to the start', diff(z, a))]
        for k in range(1, min(s['repeats'], 4)):
            q, r = P(s['loop'] * k - d * .6), P(s['loop'] * k + d * .4)
            if q is None or r is None: bad.append(f'it can\'t be played around {clock(s["loop"] * k)}')
            else: joins.append((f'the start of round {k + 1}', diff(q, r))); ok(diff(r, a) < 1.2, f'round {k + 1} starts like the first', f'round {k + 1} does not start like the first')
        step = max(diff(a, b), .4)
        if s['countdown']: joins = joins[1:]      # a countdown ends once and does not loop
        for w, v in joins: ok(v < step * 3 + .5, f'{w}: no jump', f'there is a jump at {w}')
    try: x = media.sound(p)
    except SceneError: x = None
    if x is not None and len(x):
        w = x[:len(x) // 4800 * 4800].reshape(-1, 4800, 2); h = np.sqrt((w ** 2).mean((1, 2))); quiet = s['sound']['bed'] == ['none']; peak = float(np.abs(x).max()); ok(peak < .999, f'loudest moment {20 * np.log10(peak + 1e-9):.0f} dB', 'the sound is so loud that it breaks up')
        if not quiet: run = max((len(q) for q in re.findall('1+', ''.join('1' if v < 1e-4 else '0' for v in h))), default=0) / 10; ok(run < 3, 'no silent gaps', f'there are {run:.0f} seconds of silence'); ok(float(np.sqrt((h ** 2).mean())) > .003, f'average loudness {20 * np.log10(np.sqrt((h ** 2).mean())):.0f} dB', 'the sound is too quiet to hear')
        ok(abs(len(x) / 48000 - T) < .1, 'sound is as long as the picture', f'the sound is {len(x) / 48000:.1f} seconds long, not {T:.0f}')
    return bad, good


BAT = '''@echo off\r\ncd /d "%~dp0"\r\necho Joining the parts, please wait...\r\ncopy /b {parts} "{out}" > nul\r\nfor %%A in ("{out}") do if "%%~zA"=="{size}" (echo Done: {out}) else (echo Something is missing. Put every part in this folder and try again. & del "{out}")\r\npause\r\n'''
MAC = '''#!/bin/sh\ncd "$(dirname "$0")" || exit 1\necho "Joining the parts, please wait..."\ncat {parts} > "{out}"\nif [ "$(wc -c < "{out}" | tr -d ' ')" = "{size}" ]; then echo "Done: {out}"; else echo "Something is missing. Put every part in this folder and try again."; rm -f "{out}"; fi\n'''


def split(p, limit=LIMIT):
    """The file in parts small enough to send, with a joiner for Windows and one for Mac."""
    size, part, d, o = os.path.getsize(p), limit - 8 * 2 ** 20, os.path.dirname(p), []; n = os.path.basename(p)
    with open(p, 'rb') as f:
        while f.tell() < size:
            q = f'{n}.part{len(o) + 1}'; left = part
            with open(os.path.join(d, q), 'wb') as g:
                while left > 0:
                    b = f.read(min(left, 1 << 24))
                    if not b: break
                    g.write(b); left -= len(b)
            o.append(q)
    w, m = 'JOIN-on-Windows.bat', 'JOIN-on-Mac.command'
    with open(os.path.join(d, w), 'w', newline='') as f: f.write(BAT.format(parts=' + '.join(f'"{q}"' for q in o), out=n, size=size))
    with open(os.path.join(d, m), 'w', newline='') as f: f.write(MAC.format(parts=' '.join(f'"{q}"' for q in o), out=n, size=size))
    os.chmod(os.path.join(d, m), 0o755); return [os.path.join(d, q) for q in o + [w, m]]


def smaller(s, src, dst, limit):
    """One round made again at a size that fits: fewer dots when there is little room. Gives back the scene as it now is."""
    n = s['repeats']; T = s['loop'] * n; room = limit * .95 * 8; tone = int(np.clip(room * .3 / T, 48000, 128000)) // 1000 * 1000; bits = (room - tone * T) / s['loop']
    if bits < 150000: raise SceneError(f'{limit / 2 ** 20:.0f} MB is too little for {clock(T)} of video. Allow at least {(tone * T + 160000 * s["loop"]) / .95 / 8 / 2 ** 20 + 1:.0f} MB, or use the file in parts.')
    W, H = s['size']; most = 2160 if bits > 7e6 else 1080 if bits > 1.2e6 else 720; k = min(1., most / H); w, h = int(round(W * k / 2)) * 2, int(round(H * k / 2)) * 2; bits = int(min(bits, 14e6)); log = dst + '.log'
    v = ['-map', '0:v', '-vf', f'scale={w}:{h}:flags=area', '-c:v', 'libx264', '-preset', 'veryfast', '-b:v', bits, '-maxrate', bits * 2, '-bufsize', bits * 4, '-pix_fmt', 'yuv420p', '-g', int(s['fps'] * 10), '-passlogfile', log]
    media.run('-v', 'error', '-i', src, *v, '-pass', 1, '-an', '-f', 'null', '-')      # looks once, then writes: that is how it hits the size
    media.run('-v', 'error', '-i', src, *v, '-pass', 2, '-map', '0:a', '-c:a', 'aac', '-b:a', tone, '-video_track_timescale', int(s['fps'] * 512), '-metadata', f'title={s["title"]}', dst)
    for f in glob.glob(glob.escape(log) + '*'): os.remove(f)
    return dict(s, size=[w, h])


def free_name(d, n):
    """A name that covers up nothing in a folder of the person's own."""
    k = 1; q = n
    while any(f == q + '.mp4' or f.startswith(q + '.mp4.part') for f in os.listdir(d)): k += 1; q = f'{n}-{k}'
    return q


def deliver(s, plain=False, limit=LIMIT, to=None, small=False):
    """(files, size, whether every round is written out, the scene as delivered)."""
    W = os.path.join(s['folder'], 'work'); src, m = os.path.join(W, 'once.mp4'), os.path.join(W, 'made.json')
    if not (os.path.exists(src) and os.path.exists(m)): raise SceneError('The video isn\'t finished yet. Run: render')
    try:
        with open(m, encoding='utf-8') as f: made = json.load(f)
    except ValueError: raise SceneError('The last run stopped halfway. Run render again: the pieces are kept.')
    if made['key'] != [p[2] for p in pieces(s)] or made['soundkey'] != sound_key(s): raise SceneError('Something was changed after the video was made. Run render again: only the changed parts are redrawn.')
    d = os.path.join(s['folder'], 'finished'); title = name(s) + ('-small' if small else '')
    if to:
        d = os.path.abspath(os.path.expanduser(to))
        try: os.makedirs(d, exist_ok=True); title = free_name(d, title)
        except OSError as e: raise SceneError(f'The folder "{to}" can\'t be used ({e.strerror}). Choose another one.')
    else:
        os.makedirs(d, exist_ok=True)
        for f in os.listdir(d):
            if f.startswith(title + '.mp4') or f.startswith('JOIN-on-'): os.remove(os.path.join(d, f))
    p = os.path.join(d, title + '.mp4'); n = s['repeats']; keep = src
    if small and os.path.getsize(src) > limit * .97: src = os.path.join(W, 'small.mp4'); s = smaller(s, keep, src, limit)
    once = os.path.getsize(src); sound_part = min(once * .9, s['loop'] * n * (24000 if src == keep else 16000)); full = (once - sound_part) * n + sound_part; twice = plain or full <= limit * .97
    if to and shutil.disk_usage(d).free < (full if twice else once) * 1.05: raise SceneError(f'There isn\'t enough room in "{to}". Free some space there, or choose another folder.')
    try:
        if twice or n == 1:      # small enough to hold every round, the plainest file there is
            if n == 1: media.run('-v', 'error', '-i', src, '-c', 'copy', '-movflags', '+faststart', p)
            else:
                L = os.path.join(W, 'rounds.txt'); v = os.path.join(W, 'round.mp4'); media.run('-v', 'error', '-i', src, '-map', '0:v', '-c', 'copy', v)
                with open(L, 'w') as f: f.write("file 'round.mp4'\n" * n)
                media.run('-v', 'error', '-f', 'concat', '-safe', 0, '-i', L, '-i', src, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-metadata', f'title={s["title"]}', '-video_track_timescale', int(s['fps'] * 512), '-movflags', '+faststart', p); os.remove(v)
        else: repeat(src, p, n)
    finally:
        if src != keep and os.path.exists(src): os.remove(src)
    bad, good = inspect(s, p); size = os.path.getsize(p)
    if bad: raise SceneError('The finished video is not right: ' + '; '.join(bad) + '. Run render again. If it happens twice, delete the "work" folder first.')
    out('Checked in the finished file: ' + ', '.join(good) + '.')
    return ([p] if size <= limit or to else split(p, limit)), size, twice, s
