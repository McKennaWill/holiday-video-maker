"""Everything that talks to ffmpeg. Only ffmpeg itself is needed, not ffprobe."""
import os, shutil, subprocess, sys
from .scene import SceneError


def exe():
    p = shutil.which('ffmpeg')
    if p: return p
    try: import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception: raise SceneError('The video tool "ffmpeg" is missing. Run: python3 holiday.py setup')


def run(*a, data=None):
    r = subprocess.run([exe(), '-hide_banner', '-nostdin', '-y', *map(str, a)] if data is None else [exe(), '-hide_banner', '-y', *map(str, a)], input=data, capture_output=True)
    if r.returncode: raise SceneError('The video tool stopped: ' + ' / '.join(r.stderr.decode('utf-8', 'replace').strip().splitlines()[-3:]))
    return r


def sound(path, sr=48000):
    """A sound file as samples, two channels."""
    import numpy as np
    try: r = run('-v', 'error', '-i', path, '-vn', '-f', 'f32le', '-ac', '2', '-ar', sr, '-')
    except SceneError: raise SceneError(f'The song "{os.path.basename(path)}" could not be read. Use an MP3, M4A, WAV or FLAC file that isn\'t copy-protected.')
    return np.frombuffer(r.stdout, '<f4').reshape(-1, 2)


def _boxes(b, a, z):
    while a + 8 <= z:
        n = int.from_bytes(b[a:a + 4], 'big'); h = 8
        if n == 1: n = int.from_bytes(b[a + 8:a + 16], 'big'); h = 16
        if n < h: return
        yield b[a + 4:a + 8], a + h, min(z, a + n); a += n


def facts(path):
    """What an MP4 says about itself, read from its own index. ffmpeg's messages change from version to version, so nothing here depends on them."""
    size = os.path.getsize(path); a = 0; mv = b''; o = dict(long=0., video=None, size=None, fps=0., audio=None, frames=0)
    with open(path, 'rb') as f:
        while a + 8 <= size:
            f.seek(a); h = f.read(16); n = int.from_bytes(h[:4], 'big'); n = int.from_bytes(h[8:16], 'big') if n == 1 else n
            if h[4:8] == b'moov': f.seek(a); mv = f.read(n)
            if n < 8: break
            a += n
    u4 = lambda b, i: int.from_bytes(b[i:i + 4], 'big'); u8 = lambda b, i: int.from_bytes(b[i:i + 8], 'big')
    span = lambda q: (u4(q, 20), u8(q, 24)) if q[:1] == b'\1' else (u4(q, 12), u4(q, 16))      # ticks in a second, and how many
    def walk(a, z, t):
        for k, i, e in _boxes(mv, a, z):
            if k == b'trak': n = {}; walk(i, e, n); tracks.append(n)
            elif k in (b'moov', b'mdia', b'minf', b'stbl'): walk(i, e, t)
            else: t[k] = mv[i:e]
    tracks, top = [], {}; walk(0, len(mv), top)
    if b'mvhd' in top: r, n = span(top[b'mvhd']); o['long'] = n / max(1, r)
    for t in tracks:
        kind = t.get(b'hdlr', b'')[8:12]; code = t.get(b'stsd', b'')[12:16].decode('latin1')
        if kind == b'vide':
            q = t[b'tkhd']; r, n = span(t[b'mdhd']); o.update(video={'avc1': 'h264', 'avc3': 'h264'}.get(code, code), size=(u4(q, len(q) - 8) >> 16, u4(q, len(q) - 4) >> 16), frames=u4(t[b'stsz'], 8)); o['fps'] = o['frames'] * r / max(1, n)
        elif kind == b'soun': o['audio'] = {'mp4a': 'aac'}.get(code, code)
    return o


def frames(path): return facts(path)['frames']


def damaged(path):
    """What the decoder complains about when it plays one picture out of every ten seconds. Empty when all is well."""
    r = subprocess.run([exe(), '-hide_banner', '-nostdin', '-v', 'error', '-skip_frame', 'nokey', '-i', str(path), '-map', '0:v:0', '-f', 'null', '-'], capture_output=True); return r.stderr.decode('utf-8', 'replace').strip()[:300]


def picture(path, t, size, last=False):
    """One decoded picture from a video. last=True counts t back from the end."""
    import numpy as np
    r = run('-v', 'error', *(['-sseof', f'-{t}'] if last else ['-ss', t]), '-i', path, *([] if last else ['-frames:v', 1]), '-map', '0:v:0', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-'); n = size[0] * size[1] * 3
    if len(r.stdout) < n: return None
    return np.frombuffer(r.stdout[len(r.stdout) - n:] if last else r.stdout[:n], np.uint8).reshape(size[1], size[0], 3)


def encoder(path, W, H, fps, crf=19, preset='veryfast', threads=1, extra=()):
    """An open pipe that takes raw pictures and writes a video. The settings play on any TV made in the last ten years."""
    rate = 24 if W * H > 4e6 else 12 if W * H > 1.5e6 else 6
    return subprocess.Popen([exe(), '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-', *extra, '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-c:v', 'libx264', '-threads', str(threads), '-preset', preset, '-crf', str(crf), '-maxrate', f'{rate}M', '-bufsize', f'{rate * 2}M', '-pix_fmt', 'yuv420p', '-profile:v', 'high', '-aq-mode', '3', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-g', str(int(fps * 10)), '-video_track_timescale', str(int(fps * 512)), str(path)], stdin=subprocess.PIPE, stderr=subprocess.PIPE)
