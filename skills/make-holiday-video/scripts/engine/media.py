"""Everything that talks to ffmpeg. Only ffmpeg itself is needed, not ffprobe."""
import os, re, shutil, subprocess, sys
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


def frames(path):
    """How many pictures the video holds, read from its own index."""
    size = os.path.getsize(path); a = 0; mv = b''
    with open(path, 'rb') as f:
        while a + 8 <= size:
            f.seek(a); h = f.read(16); n = int.from_bytes(h[:4], 'big'); n = int.from_bytes(h[8:16], 'big') if n == 1 else n
            if h[4:8] == b'moov': f.seek(a); mv = f.read(n)
            if n < 8: break
            a += n
    for q in mv.split(b'trak')[1:]:
        i = q.find(b'stsz')
        if b'vmhd' in q and i > 0: return int.from_bytes(q[i + 12:i + 16], 'big')
    return 0


def damaged(path):
    """What the decoder complains about when it plays one picture out of every ten seconds. Empty when all is well."""
    r = subprocess.run([exe(), '-hide_banner', '-nostdin', '-v', 'error', '-skip_frame', 'nokey', '-i', str(path), '-map', '0:v:0', '-fps_mode', 'passthrough', '-f', 'null', '-'], capture_output=True); return r.stderr.decode('utf-8', 'replace').strip()[:300]


def facts(path):
    r = subprocess.run([exe(), '-hide_banner', '-nostdin', '-i', str(path)], capture_output=True).stderr.decode('utf-8', 'replace'); d = re.search(r'Duration: (\d+):(\d+):([\d.]+)', r); v = re.search(r'Video: (\w+).*?, (\d{2,5})x(\d{2,5})', r); f = re.search(r'([\d.]+) fps', r); a = re.search(r'Audio: (\w+).*?(\d+) Hz', r)
    return dict(long=int(d[1]) * 3600 + int(d[2]) * 60 + float(d[3]) if d else 0., video=v[1] if v else None, size=(int(v[2]), int(v[3])) if v else None, fps=float(f[1]) if f else 0., audio=a[1] if a else None)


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
