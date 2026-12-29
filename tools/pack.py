#!/usr/bin/env python3
"""Packs the whole plugin into the one file people upload: dist/holiday-video-maker.plugin (a zip).

  python3 tools/pack.py [--out FILE]

It stops, and says why, if a part is missing or something private would go in. Ends in PACK_OK or PACK_PROBLEM.
"""
import argparse, io, json, re, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NEEDED = ['.claude-plugin/plugin.json', 'README.md', 'skills/make-holiday-video/SKILL.md', 'skills/make-holiday-video/ideas/start.py', 'skills/make-holiday-video/ideas/draw.py',
          'skills/make-holiday-video/scripts/holiday.py', 'skills/make-holiday-video/references/engine.md', 'skills/party-pack/SKILL.md', 'skills/party-pack/scripts/party.py']
JUNK = re.compile(r'(^|/)(__pycache__|node_modules|\.git|\.DS_Store|\.pytest_cache|work|out)(/|$)|\.(pyc|part|mp4|mov|wav|flac|mp3|zip|plugin|heic|log)$', re.I)
PRIVATE = re.compile(r'(^|/)(profile\.json|\.env[^/]*|credentials[^/]*|\.holiday-video-youtube\.json|client_secret[^/]*)$', re.I)
EMAIL = re.compile(rb'[\w.+-]+@(?!example\.|noreply)[\w-]+\.(?:com|net|org|edu|io|me)\b')
LIMIT_MB, LIMIT_FILES = 200, 5000      # what Claude's upload accepts
REFERENCE = re.compile(r'(?<![\w/.-])(?:SKILL/)?((?:\.\./party-pack/|references/|scripts/|ideas/|assets/|tests/)[\w./-]*\w\.\w+)')


def files(root):
    out = [root / '.claude-plugin/plugin.json', root / '.claude-plugin/icon.png', root / 'README.md', root / 'docs/example.jpg', *sorted(root.glob('LICENSE*')), *sorted((root / 'skills').rglob('*'))]
    return {p.relative_to(root).as_posix(): p for p in out if p.is_file() and not JUNK.search(p.relative_to(root).as_posix())}


def problems(have):
    """have: name -> bytes. Everything that would make the packed plugin fail for the person who opens it."""
    bad = [f'{n} is missing.' for n in NEEDED if n not in have]
    bad += [f'{n} looks private and must not be packed.' for n in have if PRIVATE.search(n)]
    for n, b in have.items():
        if (m := EMAIL.search(b)) and not n.endswith(('.woff2', '.png', '.jpg')) and 'LICENSE' not in n: bad.append(f'{n} holds an email address: {m[0].decode()}')
        if n.endswith('.json'):
            try: json.loads(b)
            except ValueError as e: bad.append(f'{n} is not valid JSON: {e}')
        if n.endswith('.py'):
            try: compile(b, n, 'exec')
            except SyntaxError as e: bad.append(f'{n} does not run: {e}')
        if n.endswith('.md') and n.startswith('skills/'):      # every file the instructions name is really there
            base = '/'.join(n.split('/')[:2])
            for ref in set(REFERENCE.findall(b.decode('utf-8'))):
                want = 'skills/' + ref[3:] if ref.startswith('../') else f'{base}/{ref}'
                if want not in have: bad.append(f'{n} points to {ref}, which is not in the plugin.')
        if n.endswith('/SKILL.md'):
            text = b.decode('utf-8'); head = re.match(r'---\n(.*?)\n---\n', text, re.S); d = dict(l.split(': ', 1) for l in head[1].splitlines() if ': ' in l) if head else {}
            if d.get('name') != n.split('/')[1]: bad.append(f'{n}: the name at the top must be "{n.split("/")[1]}".')
            if not 20 <= len(d.get('description', '')) <= 1024: bad.append(f'{n}: the description must be 20 to 1024 characters.')
    if len(have) > LIMIT_FILES: bad.append(f'{len(have)} files is more than the {LIMIT_FILES} Claude accepts.')
    return bad


def pack(root=ROOT, out=None):
    root = Path(root); have = {n: p.read_bytes() for n, p in files(root).items()}; bad = problems(have)
    if bad: return None, bad
    name = json.loads(have['.claude-plugin/plugin.json'])['name']; out = Path(out or root / 'dist' / f'{name}.plugin'); buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(have):      # same input, same file: no dates from this computer
            i = zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0)); i.external_attr = 0o644 << 16; i.compress_type = zipfile.ZIP_DEFLATED; z.writestr(i, have[n])
    if buf.tell() > LIMIT_MB * 1e6: return None, [f'The file is {buf.tell() / 1e6:.0f} MB; Claude accepts {LIMIT_MB} MB.']
    out.parent.mkdir(parents=True, exist_ok=True); out.write_bytes(buf.getvalue()); return out, []


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('--out'); a = a.parse_args()
    out, bad = pack(out=a.out)
    for b in bad: print('FIX  ', b)
    if out: print(f'{out}  {out.stat().st_size / 1e6:.1f} MB')
    print('PACK_PROBLEM' if bad else 'PACK_OK'); sys.exit(bool(bad))
