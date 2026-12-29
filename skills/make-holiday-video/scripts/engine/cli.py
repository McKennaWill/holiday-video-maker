import argparse, os, sys
from . import scene as S


def out(*a): print(*a, flush=True)


def report(r):
    for m in r.problems: out(f'FIX   {m}')
    for m in r.notes: out(f'NOTE  {m}')


def open_scene(path):
    folder = path if os.path.isdir(path) else os.path.dirname(os.path.abspath(path)); return S.check(S.load(path), folder)


def cmd_check(a):
    s, r = open_scene(a.scene); report(r)
    if r.problems: out(f'\n{len(r.problems)} thing{"s" if len(r.problems) > 1 else ""} to fix.\nCHECK_PROBLEM'); return 1
    with open(os.path.join(s['folder'], 'timeline.md'), 'w', encoding='utf-8') as f: f.write(S.timeline(s))
    out(f'timeline.md is written: {len(s["events"])} surprises.\nCHECK_OK'); return 0


def main(argv):
    p = argparse.ArgumentParser(prog='holiday.py'); q = p.add_subparsers(dest='cmd', required=True); c = q.add_parser('check'); c.add_argument('--scene', default='scene.json'); c.set_defaults(f=cmd_check)
    a = p.parse_args(argv)
    try: return a.f(a)
    except S.SceneError as e: out(f'FIX   {e}\n{a.cmd.upper()}_PROBLEM'); return 1
