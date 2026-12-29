import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
def test_upload_survives_a_bad_connection():
    """Against a pretend YouTube on this computer. Nothing leaves it."""
    r = subprocess.run([sys.executable, os.path.join(HERE, 'pretend_youtube.py'), os.path.join(HERE, '..', 'youtube_upload.py')], capture_output=True, text=True, timeout=100, env=dict(os.environ, NO_PROXY='127.0.0.1', no_proxy='127.0.0.1')); assert r.returncode == 0, r.stdout + r.stderr
