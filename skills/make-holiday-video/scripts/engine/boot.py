"""Makes sure the tools are there. Installs them by itself, into a folder of its own, the first time."""
import importlib.util, os, shutil, subprocess, sys
NEED = {'numpy': 'numpy>=1.24,<3', 'cv2': 'opencv-python-headless>=4.7,<6', 'PIL': 'pillow>=9.2', 'segno': 'segno>=1.5,<2'}      # module: package
CUT = {'onnxruntime': 'onnxruntime<2'}


def missing(extra=()):
    n = dict(NEED, **dict(extra)); o = [p for m, p in n.items() if importlib.util.find_spec(m) is None]
    if not shutil.which('ffmpeg') and importlib.util.find_spec('imageio_ffmpeg') is None: o.append('imageio-ffmpeg')
    return o


def home(): return os.environ.get('HOLIDAY_CACHE') or os.path.join(os.path.expanduser('~'), '.cache', 'holiday-video')


def ready(extra=(), again=True):
    """True when everything is here. Otherwise installs it and starts this same command again with it; False when that can't be done."""
    m = missing(extra)
    if not m: return True
    v = os.path.join(home(), 'tools'); py = os.path.join(v, 'Scripts' if os.name == 'nt' else 'bin', 'python.exe' if os.name == 'nt' else 'python')
    inside = os.path.realpath(sys.prefix) == os.path.realpath(v)
    if sys.version_info < (3, 9): print('FIX   This needs Python 3.9 or newer. Install it from python.org.', flush=True); return False
    try:
        if not inside and not os.path.exists(py): print('First time here: getting the drawing tools (a minute or two)...', flush=True); subprocess.run([sys.executable, '-m', 'venv', '--system-site-packages', v], check=True, capture_output=True)
        if inside or subprocess.run([py, '-c', 'import importlib.util as u,sys,shutil;sys.exit(any(u.find_spec(m) is None for m in %r) or not (shutil.which("ffmpeg") or u.find_spec("imageio_ffmpeg")))' % (list(NEED) + [m for m, _ in dict(extra).items()],)]).returncode:
            r = subprocess.run([py, '-m', 'pip', 'install', '-q', '--disable-pip-version-check', *m], capture_output=True, text=True)
            if r.returncode: raise OSError(r.stderr.strip().splitlines()[-1] if r.stderr.strip() else 'pip failed')
    except (OSError, subprocess.CalledProcessError) as e:
        e = getattr(e, 'stderr', None) or e; print(f'FIX   Could not install the drawing tools ({", ".join(m)}): {str(e)[:300]}\n      Check the internet connection. In a cloud session, network access to package registries (PyPI) must be allowed.', flush=True); return False
    if inside or not again: return True
    sys.exit(subprocess.run([py, *sys.argv]).returncode)
