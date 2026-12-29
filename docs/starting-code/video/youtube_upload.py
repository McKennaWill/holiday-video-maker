#!/usr/bin/env python3
"""Put finished videos on your YouTube channel, with nobody at the keyboard.

  youtube_upload.py login  --client-id ID                 at the START of a job: shows a code to approve on a phone
  youtube_upload.py check                                 is the sign-in still good? which channel?
  youtube_upload.py upload VIDEO --title T [--about TEXT] [--privacy unlisted|private]   after the render

The client secret never passes through this program: it is saved once as a network secret for
oauth2.googleapis.com (user name = client ID, password = client secret) and added on the way out.
The sign-in is kept in ~/.holiday-video-youtube.json, outside every repository, readable only by this user.
An interrupted upload continues where it stopped, and a finished one is never sent twice.
Uses only the Python standard library.
"""
import argparse, hashlib, json, os, sys, time, urllib.error, urllib.parse, urllib.request

AUTH = os.environ.get('YT_AUTH', 'https://oauth2.googleapis.com'); API = os.environ.get('YT_API', 'https://www.googleapis.com')
KEEP = os.environ.get('YT_KEEP', os.path.expanduser('~/.holiday-video-youtube.json')); PART = int(os.environ.get('YT_PART', 32 << 20)); NAP = float(os.environ.get('YT_NAP', 1))
SCOPE = 'https://www.googleapis.com/auth/youtube'      # the device sign-in does not offer the narrower upload-only one

class Quiet(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None      # 308 means "send more" here, not "go elsewhere"
web = urllib.request.build_opener(Quiet)

def call(method, url, data=None, head=None, timeout=300):
    """status, headers, body.  Errors from the server are answers too; no answer at all is status 0."""
    try:
        with web.open(urllib.request.Request(url, data=data, headers=head or {}, method=method), timeout=timeout) as r: return r.status, r.headers, r.read()
    except urllib.error.HTTPError as e: return e.code, e.headers, e.read()
    except OSError as e: return 0, {}, str(e).encode()

def js(b):
    try: return json.loads(b)
    except ValueError: return {}

def why(b): e = js(b).get('error', {}); return (e.get('message') or str(e)) if isinstance(e, dict) else f"{e} {js(b).get('error_description', '')}".strip()

def save(p, d):
    with os.fdopen(os.open(p + '.part', os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w') as f: json.dump(d, f)
    os.replace(p + '.part', p)

def form(path, **f):
    s, _, b = call('POST', AUTH + path, urllib.parse.urlencode(f).encode(), {'Content-Type': 'application/x-www-form-urlencoded'}); return s, js(b), b

def login(cid):
    s, d, b = form('/device/code', client_id=cid, scope=SCOPE)
    if s != 200: sys.exit(f'Google refused the sign-in request ({s}): {why(b)}')
    print(f"ON A PHONE: open {d.get('verification_url') or d.get('verification_uri')} and type  {d['user_code']}  (good for {d['expires_in'] // 60} minutes)", flush=True)
    wait, end = d.get('interval', 5), time.time() + d['expires_in']
    while time.time() < end:
        time.sleep(wait * NAP); s, r, b = form('/token', device_code=d['device_code'], grant_type='urn:ietf:params:oauth:grant-type:device_code')
        if s == 200: save(KEEP, {'client_id': cid, 'refresh_token': r['refresh_token']}); print('SIGNED_IN'); return check()
        e = r.get('error')
        if e == 'slow_down': wait += 5
        elif e != 'authorization_pending' and s not in (0, 500, 502, 503): sys.exit(f'Sign-in failed: {why(b)}')
    sys.exit('The code ran out before it was approved. Run login again.')

class Token:
    def __init__(s): s.t, s.end = None, 0
    def __call__(s):
        if time.time() < s.end: return s.t
        if not os.path.exists(KEEP): sys.exit('NOT_SIGNED_IN: run login first.')
        for i in range(6):
            c, r, b = form('/token', grant_type='refresh_token', refresh_token=json.load(open(KEEP))['refresh_token'])
            if c == 200: s.t, s.end = r['access_token'], time.time() + r.get('expires_in', 3600) - 300; return s.t
            if c and c < 500: sys.exit(f'SIGN_IN_EXPIRED: {why(b)}. Run login again.')
            time.sleep(2 ** i * NAP)
        sys.exit('Google did not answer. Try again later.')
token = Token(); bearer = lambda: {'Authorization': 'Bearer ' + token()}

def check():
    s, _, b = call('GET', API + '/youtube/v3/channels?part=snippet,status&mine=true', head=bearer())
    if s != 200: sys.exit(f'YouTube refused ({s}): {why(b)}')
    i = js(b).get('items') or sys.exit('This Google account has no YouTube channel yet.')
    long = i[0]['status'].get('longUploadsStatus'); print('CHANNEL', i[0]['snippet']['title'], '| videos over 15 minutes:', long)
    if long != 'allowed': print('WARNING: verify the phone number at youtube.com/verify first, or YouTube rejects anything over 15 minutes.')

def upload(path, title, about, privacy):
    size = os.path.getsize(path); mark = path + '.youtube.json'
    with open(path, 'rb') as f: sha = hashlib.file_digest(f, 'sha256').hexdigest()
    st = json.load(open(mark)) if os.path.exists(mark) else {}
    if st.get('sha256') != sha: st = {'sha256': sha}
    fails = 0
    while not st.get('id'):
        if not st.get('session'):
            meta = {'snippet': {'title': title, 'description': about, 'categoryId': '22'}, 'status': {'privacyStatus': privacy, 'selfDeclaredMadeForKids': False, 'containsSyntheticMedia': True, 'embeddable': False}}
            s, h, b = call('POST', API + '/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status&notifySubscribers=false', json.dumps(meta).encode(), bearer() | {'Content-Type': 'application/json; charset=UTF-8', 'X-Upload-Content-Length': str(size), 'X-Upload-Content-Type': 'video/mp4'})
            if s == 200: st['session'] = h['Location']; save(mark, st)
            elif s and s < 500: sys.exit(f'YouTube refused the upload ({s}): {why(b)}')
            else: fails = pause(fails)
            continue
        s, h, b = call('PUT', st['session'], b'', bearer() | {'Content-Range': f'bytes */{size}'})      # how much has arrived?
        while s == 308:
            at = int(h['Range'].split('-')[1]) + 1 if h.get('Range') else 0
            with open(path, 'rb') as f: f.seek(at); part = f.read(PART)
            s, h, b = call('PUT', st['session'], part, bearer() | {'Content-Range': f'bytes {at}-{at + len(part) - 1}/{size}'}, 900)
            if s == 308: fails = 0; print(f"{100 * (at + len(part)) // size}%", flush=True)
        if s in (200, 201): st['id'] = js(b)['id']; save(mark, st)
        elif s in (404, 410): st.pop('session'); save(mark, st); fails = pause(fails)      # the upload address ran out: start over
        elif s == 0 or s >= 500: fails = pause(fails)
        else: sys.exit(f'YouTube stopped the upload ({s}): {why(b)}')
    end = time.time() + 1800; v = {}
    while time.time() < end:      # accepted is not the same as playable: wait for YouTube's own verdict
        s, _, b = call('GET', API + f"/youtube/v3/videos?part=status,processingDetails,contentDetails&id={st['id']}", head=bearer()); v = (js(b).get('items') or [{}])[0]
        if v.get('status', {}).get('uploadStatus') in ('processed', 'failed', 'rejected', 'deleted'): break
        time.sleep(30 * NAP)
    q = v.get('status', {}); got = q.get('privacyStatus'); print(f"https://youtu.be/{st['id']}  {q.get('uploadStatus')}  {got}  {v.get('contentDetails', {}).get('duration')}")
    if q.get('uploadStatus') in ('failed', 'rejected', 'deleted'): sys.exit(f"YOUTUBE_REJECTED: {q.get('failureReason') or q.get('rejectionReason')}")
    if got != privacy: print(f'NOTE: asked for {privacy}, YouTube made it {got}.')
    print('UPLOAD_OK' if q.get('uploadStatus') == 'processed' else 'UPLOADED_STILL_PROCESSING')

def pause(n):
    if n >= 9: sys.exit('Too many failures in a row. Run the same command again to continue.')
    time.sleep(min(2 ** n, 120) * NAP); return n + 1

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest='cmd', required=True)
    a = s.add_parser('login'); a.add_argument('--client-id', required=True); s.add_parser('check')
    a = s.add_parser('upload'); a.add_argument('video'); a.add_argument('--title', required=True); a.add_argument('--about', default=''); a.add_argument('--privacy', choices=('unlisted', 'private'), default='unlisted')
    a = p.parse_args(); login(a.client_id) if a.cmd == 'login' else check() if a.cmd == 'check' else upload(a.video, a.title, a.about, a.privacy)
