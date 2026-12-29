"""Every sound here is made by this file from numbers: noise, filters and plain tones. Nothing is recorded, sampled or copied.
The only other sounds are the user's own songs. Everything closes into a loop: the last sample leads into the first."""
import os, wave
import numpy as np
from . import media
from .picture import rng
SR = 48000


def _db(x): return 10 ** (x / 20)
def _band(f, lo, hi, n=3): return 1 / np.sqrt(1 + (lo / np.maximum(f, 1e-3)) ** (2 * n)) / np.sqrt(1 + (f / hi) ** (2 * n))


def _noise(r, n, shape):      # filtered in one circle, so its end meets its start
    x = np.fft.irfft(np.fft.rfft(r.normal(size=n)) * shape(np.fft.rfftfreq(n, 1 / SR)), n); return x / x.std()


def _put(C, at, x, pan=.5, gain=1.):
    n = len(C); i = (int(at * SR) + np.arange(len(x))) % n; C[i, 0] += x * gain * np.sqrt(1 - pan); C[i, 1] += x * gain * np.sqrt(pan)


def _tick(r, d, lo, hi):
    m = int(SR * d * 9); t = np.arange(m) / SR; f = np.fft.rfftfreq(m, 1 / SR); c = np.fft.irfft(np.fft.rfft(r.normal(size=m)) * _band(f, lo, hi, 2), m) * (1 - np.exp(-t / .0007)) * np.exp(-t / d); return c / (np.abs(c).max() + 1e-9)


def fire(n, r, soft=False):
    """Low flutter with sparse, muffled crackles. No slow swells: those sound like wind."""
    T = n / SR; top = 2400 if soft else 3200
    def body(): return _noise(r, n, lambda f: _band(f, 95, 360) / np.sqrt(np.maximum(f, 30))) * np.clip(1 + .45 * _noise(r, n, lambda f: _band(f, 3, 11)), .15, 2.2)
    c = body(); B = np.stack([.8 * c + .45 * body(), .8 * c + .45 * body()], 1); B /= B.std(); C = np.zeros((n, 2)); t = 0.; rate = .7 if soft else 1.5
    while t < T:
        q = t
        for _ in range(r.integers(1, 5)): q += r.exponential(.11); _put(C, q, _tick(r, r.uniform(.002, .007), r.uniform(350, 900), r.uniform(1600, top)), r.uniform(.38, .6), r.uniform(.12, .5) ** 1.4)
        t += r.exponential(1 / rate) + .15
    t = r.uniform(2, 9)
    while t < T - 1: _put(C, t, _tick(r, r.uniform(.010, .018), 140, 1100), r.uniform(.42, .55), r.uniform(.5, .75)); t += (20 if soft else 9) * r.uniform(.6, 1.5)
    return B * _db(-31 if soft else -30) + C / np.abs(C).max() * _db(-17 if soft else -13)


def rain(n, r):
    a = np.stack([_noise(r, n, lambda f: _band(f, 400, 5200, 1)) for _ in range(2)], 1) * _db(-34); C = np.zeros((n, 2))
    for t in r.uniform(0, n / SR, int(n / SR * 9)): _put(C, t, _tick(r, r.uniform(.002, .006), 700, 2600), r.uniform(.2, .8), r.uniform(.1, 1) ** 2)
    return a + C * _db(-27) + np.stack([_noise(r, n, lambda f: _band(f, 70, 260)) for _ in range(2)], 1) * _db(-38)


def wind(n, r):
    lfo = lambda: np.clip(.62 + .3 * _noise(r, n, lambda f: _band(f, .04, .16)), .15, 1.5); c = _noise(r, n, lambda f: _band(f, 130, 520, 2)) * lfo(); return np.stack([c + .5 * _noise(r, n, lambda f: _band(f, 160, 700, 2)) * lfo() for _ in range(2)], 1) * _db(-33)


def waves(n, r):
    T = n / SR; k = max(1, round(T / 9.5)); t = np.arange(n) / n; p = (t * k + .06 * np.sin(2 * np.pi * t * max(1, k // 3))) % 1; e = np.where(p < .35, (p / .35) ** 2, np.exp(-(p - .35) * 4.2)); e = np.convolve(np.r_[e[-2400:], e, e[:2400]], np.ones(4801) / 4801, 'valid'); lo, hi = _noise(r, n, lambda f: _band(f, 80, 700, 1)), [_noise(r, n, lambda f: _band(f, 500, 4200, 1)) for _ in range(2)]; return np.stack([lo * (.25 + .75 * e) + h * (.05 + .7 * e ** 1.6) for h in hi], 1) * _db(-31)


def crickets(n, r):
    T = n / SR; C = np.zeros((n, 2))
    for i in range(5):
        f = r.uniform(3900, 4700); m = int(.5 * SR); t = np.arange(m) / SR; x = np.sin(2 * np.pi * f * t) * np.clip(np.sin(2 * np.pi * 28 * t), 0, 1) ** 1.5 * np.sin(np.pi * t / t[-1]) ** .5; k = max(1, round(T / r.uniform(.9, 1.5))); pan = r.uniform(.1, .9); g = r.uniform(.25, 1)
        for j in range(k):
            if r.random() < .82: _put(C, (j + r.uniform(0, .08)) * T / k, x, pan, g)
    return C / np.abs(C).max() * _db(-21) + np.stack([_noise(r, n, lambda f: _band(f, 90, 420, 1)) for _ in range(2)], 1) * _db(-40)


def bells(n, r):
    """A slow music box. The notes are chosen here by chance from a five-note scale, over four gentle chords, so the tune belongs to nobody."""
    T = n / SR; C = np.zeros((n, 2)); hz = lambda k: 440 * 2 ** ((k - 69) / 12); chords = [(48, 55, 64), (45, 52, 60), (53, 60, 69), (55, 62, 71)]; scale = [72, 74, 76, 79, 81, 84, 86, 88]; bars = max(1, round(T / 5.6 / 4)) * 4; L = T / bars; at = 3
    def tone(f, d, parts, a=.004): t = np.arange(int(SR * d * 5)) / SR; return sum(g * np.sin(2 * np.pi * f * k * t) * np.exp(-t / (d / k ** .7)) for k, g in parts) * (1 - np.exp(-t / a))
    for b in range(bars):
        for j, k in enumerate(chords[b % 4]): _put(C, b * L + j * .05, tone(hz(k), 2.4, ((1, 1), (2, .22), (3, .05)), .09), .4 + .1 * j, .20)
        for q in sorted(r.choice(8, r.integers(2, 5), replace=False)): at = int(np.clip(at + r.integers(-2, 3), 0, 7)); _put(C, (b + q / 8) * L + r.uniform(0, .02), tone(hz(scale[at]), .8, ((1, 1), (2.76, .16), (5.4, .05))), r.uniform(.35, .65), r.uniform(.16, .3))
    for d, g in ((.173, .3), (.311, .24), (.487, .17), (.713, .11)): C = C + g * np.roll(C[:, ::-1], int(d * SR), 0)      # a small room
    return C / np.abs(C).max() * _db(-13)


def boom(r, size):
    """One far-off firework: a soft thump, its echo, and crackle afterwards."""
    n = int(SR * 3.4); t = np.arange(n) / SR; f = np.fft.rfftfreq(n, 1 / SR); th = np.fft.irfft(np.fft.rfft(r.normal(size=n)) * _band(f, 34, 170, 2), n); th = th / np.abs(th).max() * np.exp(-t / .34) * (1 - np.exp(-t / .006)); th += .7 * np.sin(2 * np.pi * (44 * t + 9 * np.exp(-t * 9))) * np.exp(-t / .22); th += .35 * np.roll(th, int(.21 * SR)) * (t > .21) + .2 * np.roll(th, int(.47 * SR)) * (t > .47); c = np.zeros(n)
    for a in r.uniform(.5, 2., 46): i = int(a * SR); q = _tick(r, .0025, 1500, 4800); c[i:i + len(q)] += q * r.uniform(.2, 1) * np.exp(-(a - .5) * .9)
    return (th / np.abs(th).max() + .07 * c) * np.clip(size / .25, .4, 1.3)


BED = {'fire': fire, 'embers': lambda n, r: fire(n, r, True), 'rain': rain, 'wind': wind, 'waves': waves, 'crickets': crickets, 'bells': bells}
LEVEL = -20.      # how loud a song is made, in dB, so every song sounds alike


def limit(x, top=.84):
    """Rounds off peaks. Quiet sound is left exactly as it is."""
    a = np.abs(x); return np.where(a > .6, np.sign(x) * (.6 + (top - .6) * np.tanh((a - .6) / (top - .6))), x)


def make(scene, booms, out, total=None, start=0.):
    """The whole soundtrack as a WAV. booms: (time, size) within one round. Beds last a minute or more and repeat without a seam."""
    T = scene['loop']; s = scene['sound']; total = total or T * scene['repeats']; whole = T * scene['repeats']; N = int(round(whole * SR)); beds = []
    for b in s['bed']:
        if b == 'none': continue
        L = whole / max(1, round(whole / (180 if b == 'bells' else 60))); n = int(round(L * SR)); beds.append((BED[b](n, rng('sound', b, scene['seed'])).astype(np.float32) * s.get('bed_volume', 1.), n))
    songs = np.zeros((N, 2), np.float32) if s['songs'] else None
    if songs is not None:
        S = []
        for p in s['songs']:
            x = np.array(media.sound(os.path.join(scene['folder'], p)))
            if len(x) < SR: raise media.SceneError(f'The song "{p}" is shorter than a second.')
            q = x[:len(x) // 4800 * 4800].reshape(-1, 4800, 2); e = (q ** 2).mean((1, 2)); e = e[e > e.max() * 1e-3]; x = x * min(_db(LEVEL) / max(1e-6, np.sqrt(e.mean())), 8.) * s.get('song_volume', 1.); k = min(len(x) // 4, int(.05 * SR)); x[:k] *= np.linspace(0, 1, k)[:, None]; x[-k:] *= np.linspace(1, 0, k)[:, None]; S.append(x)
        at, i = int(4 * SR), 0      # songs in order, over and over, with a little fire in between; the last one fades before the end
        while at < N - 20 * SR:
            x = S[i % len(S)]; m = min(len(x), N - int(3 * SR) - at); y = x[:m].copy()
            if m < len(x): k = min(m, int(6 * SR)); y[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.5
            songs[at:at + m] = y; at += m + int(5 * SR); i += 1
    B = {}
    if s.get('booms', True):
        for k in range(scene['repeats']):
            for i, (t, v) in enumerate(booms): B[k * T + t + .35] = (i, v)      # the sound comes a moment after the light
    pool = [boom(rng('boom', i), 1.) for i in range(6)] if B else []; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); tmp = out + '.part'
    with wave.open(tmp, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); step = SR * 20; n0, n1 = int(round(start * SR)), int(round((start + total) * SR)); r = np.random.default_rng(1); duck = 1.
        for a in range(n0, n1, step):
            m = min(step, n1 - a); x = np.zeros((m, 2), np.float32); idx = (a + np.arange(m))
            for b, n in beds: x += b[idx % n]
            if songs is not None: x = x * .6 + songs[idx % N]
            for t, (i, v) in B.items():
                for sh in (0, -N):
                    p = int(t * SR) + sh - a; q = pool[i % 6]
                    if p < m and p + len(q) > 0: u, z = max(0, p), min(m, p + len(q)); pan = .35 + .3 * ((i * 37) % 10) / 9; g = _db(-10) * v / .25; x[u:z, 0] += q[u - p:z - p] * g * np.sqrt(1 - pan) * 1.2; x[u:z, 1] += q[u - p:z - p] * g * np.sqrt(pan) * 1.2
            w.writeframes((limit(x) * 32767 + r.uniform(-.5, .5, x.shape)).round().astype('<i2').tobytes())
    os.replace(tmp, out); return out


def measure(path):
    """Loudness facts, because nobody here can listen: peak, average, and how the end meets the start."""
    with wave.open(path) as w: x = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2).astype(np.float32) / 32768
    h = np.sqrt((x[:len(x) // 4800 * 4800].reshape(-1, 4800, 2) ** 2).mean((1, 2))); return {k: float(v) for k, v in dict(long=len(x) / SR, peak=20 * np.log10(np.abs(x).max() + 1e-9), rms=20 * np.log10(x.std() + 1e-9), silent=float((h < 1e-4).mean()), seam=float(np.abs(x[0] - x[-1]).max()), step=float(np.abs(np.diff(x[:SR * 10], axis=0)).max() + 1e-9)).items()}
