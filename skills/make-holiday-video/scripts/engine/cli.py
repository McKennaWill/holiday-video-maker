import argparse, os, sys
from . import boot, scene as S

HELP = """The video maker. Run it from the folder that holds scene.json, or add --scene PATH.

The five commands, in order
  check                      is scene.json right? writes timeline.md. Fix each line that starts with FIX
  still 0:20 1:50            pictures of those moments, in stills/ (--every 1:00: one for each minute; --full: full size)
  preview                    a short film of every surprise, with sound
  render                     makes the video. Stops by itself before --minutes 100; run it again to carry on
  deliver                    checks the finished file and says what to do next (--to FOLDER: put it there;
                             --limit 30: the most MB that can be sent; --smaller: one small file instead of parts)

Placing things on a new picture
  look                       the picture with a grid of fractions, in stills/grid.jpg
  look 0.4,0.1,0.75,0.55     the same for one part, enlarged (left,top,right,bottom)
  look --regions             every region and surprise as the program sees them
  suggest                    first guesses at regions, to check by eye
  cutout pet.jpg             cuts a pet out of a photo (--box left,top,right,bottom  --keep x,y  --drop x,y  --out name.png)

Other
  example NAME FOLDER        a ready-made example to try: halloween, winter or new-year
  setup                      gets the drawing tools (happens by itself when needed)
"""


def out(*a): print(*a, flush=True)
def report(r):
    for m in r.problems: out(f'FIX   {m}')
    for m in r.notes: out(f'NOTE  {m}')


def open_scene(a):
    p = os.path.join(a.scene, 'scene.json') if os.path.isdir(a.scene) else a.scene; a.scene = os.path.abspath(p); return S.check(S.load(p), os.path.dirname(a.scene))


class Stop(Exception): pass
def good(a, deep=False):
    """The scene, or a stop with everything that is wrong with it."""
    s, r = open_scene(a)
    if r.problems: report(r); raise Stop(f'{len(r.problems)} thing{"s" if len(r.problems) > 1 else ""} to fix.')
    if deep:
        from . import inspect_, render; from .show import Show
        w = Show(s, render.at_width(s, 1920)); inspect_.look(s, r, w)
        if r.problems: report(r); raise Stop(f'{len(r.problems)} thing{"s" if len(r.problems) > 1 else ""} to fix.')
        return s, r, w
    return s, r


def check(a):
    s, r, w = good(a, True); report(r)
    with open(os.path.join(s['folder'], 'timeline.md'), 'w', encoding='utf-8') as f: f.write(S.timeline(s))
    from . import render; n = render.workers(s); N = int(s['loop'] * s['fps']); out(f'timeline.md is written: {len(s["events"])} surprises in {S.clock(s["loop"])}, played {s["repeats"]} time{"s" if s["repeats"] > 1 else ""}.')
    W, H = s['size']; big = render.Show(s) if (w.W, w.H) != (W, H) else w; out(f'TIME  drawing the whole video takes {render.long(render.estimate(s, N, n, big) + 20)} on this computer, at {W}x{H}.')


def still(a):
    s, r = good(a); from . import render; t = [S.secs(x) for x in a.times]
    if a.every: e = S.secs(a.every); t += [k * e for k in range(int(s['loop'] / e) + (s['loop'] % e > 0))] if e else []
    if not t: t = [e['start'] + (.35 * e['long'] / max(1, int(e['long'] // 5)) + .35 if e['do'] == 'shooting-star' else e['long'] * .4) for e in s['events']] or [0.]; out('No times given, so here is every surprise.')
    for x, v in zip(a.times, t):
        if v is None or v >= s['loop']: raise S.SceneError(f'"{x}" is not a time in this video. Give times such as 1:45, before {S.clock(s["loop"])}.')
    render.stills(s, t, a.full)


def preview(a):
    s, r, w = good(a, True); report(r); from . import render; p, L, took, _ = render.preview(s); out(f'{p}\n{L:.0f} seconds long, made in {took:.0f}. The small time in the corner is only in the preview.')


def do_render(a):
    s, r, w = good(a, True); report(r); from . import render
    if not 1 <= a.minutes <= 600: raise S.SceneError('--minutes must be from 1 to 600.')
    return 0 if render.render(s, a.minutes, a.workers, a.quality, a.scene) else 'RENDER_PAUSED'


def worker(a):
    s, r = good(a); from . import render; render.work(s, os.path.join(s['folder'], 'work', 'pieces'), a.quality, a.until); return 'quiet'


def do_deliver(a):
    s, r = good(a); from . import deliver; F, size, twice, s = deliver.deliver(s, a.plain, int(a.limit * 1e6), a.to, a.smaller); mb = size / 1e6; T = S.clock(s['loop'] * s['repeats'])
    for f in F: out(f'SEND  {f}')
    out(f'\n{T} long, {s["size"][0]}x{s["size"][1]}, {mb:.0f} MB.')
    if len(F) > 1: out(f'It is over {a.limit:g} MB, too large to send as one file, so it is in {len(F) - 2} parts. For one smaller file that is less sharp: deliver --smaller\nNEXT  Save every file above in one folder, then double-click JOIN-on-Windows.bat, or JOIN-on-Mac.command on a Mac (if the Mac refuses: type "sh ", with a space, in Terminal, drag the file in, and press Return).')
    else:
        if s['repeats'] > 1 and not twice: out(f'The {S.clock(s["loop"])} of pictures are stored once and play {s["repeats"]} times, which keeps the file small. If an older TV stops after {S.clock(s["loop"])}, play the file from a computer or phone, or run: deliver --plain')
        out(('NEXT  It is in the chosen folder.' if a.to else 'NEXT  Send the file above.') + ' Play it from a USB stick, a computer, or cast it from a phone.')
    if s['countdown']: c = s['countdown']; out(f'NEXT  Start it before {S.say_clock(S.parse_clock(c["clock"]) - c["zero"], False)}, pause on the first screen, and press play when your phone shows the time on it.')


def look(a):
    s, r = open_scene(a); from . import look as L; from .picture import Room, write; d = os.path.join(s['folder'], 'stills')
    if a.regions:
        if r.problems: report(r); raise Stop('The regions can\'t be drawn until these are fixed.')
        from .show import Show; from .render import at_width; w = Show(s, at_width(s, 1600)); p = os.path.join(d, 'regions.jpg'); write(p, L.regions(s, w)); [out(f'NOTE  {m}') for m in w.notes]; out(p); return
    if not os.path.isfile(os.path.join(s['folder'], str(s.get('picture')))): raise S.SceneError('The picture named in scene.json is not in the folder.')
    part = (0, 0, 1, 1)
    if a.part:
        v = a.part.replace(',', ' ').split()
        try: part = tuple(map(float, v)); assert len(v) == 4 and 0 <= part[0] < part[2] <= 1 and 0 <= part[1] < part[3] <= 1
        except (ValueError, AssertionError): raise S.SceneError('Give the part as left,top,right,bottom in fractions, such as 0.4,0.1,0.75,0.55.')
    R = Room(s, [3840, 3840 * s['size'][1] // s['size'][0] // 2 * 2] if a.part else [1920, 1920 * s['size'][1] // s['size'][0] // 2 * 2]); p = os.path.join(d, 'grid.jpg' if not a.part else 'grid-part.jpg'); write(p, L.grid(R, R.base, part)); out(p)


def suggest(a):
    import json; s, r = open_scene(a); from . import look as L; from .picture import Room, write; R = Room(s, [1920, 1920 * s['size'][1] // s['size'][0] // 2 * 2]); notes = []; g = L.suggest(R, notes); [out('NOTE ' + n) for n in notes]; out('[' + ',\n '.join(json.dumps(x) for x in g) + ']'); im = R.base.copy(); import cv2, numpy as np
    for i, x in enumerate(g):
        for q in x.get('points', []): cv2.circle(im, tuple(int(v) for v in R.pt(q)), 11, L.COLS[i % 6], 2, cv2.LINE_AA)
        P = R.shape(x)[0] if R.shape(x) else np.array([R.pt(x['points'][0]) - [0, 40]]); cv2.polylines(im, [np.round(P).astype(np.int32)], True, L.COLS[i % 6], 3, cv2.LINE_AA); L.label(im, f'{x["id"]} ({x["type"]})', P[0][0], P[0][1] + 22, L.COLS[i % 6], .7)
    p = os.path.join(s['folder'], 'stills', 'suggested.jpg'); write(p, im); out(f'{p}\nThese are guesses. Look at the picture, keep what is right, and draw exact outlines with "look".')


def cutout(a):
    from . import matte; pair = lambda v: [tuple(map(float, x.split(','))) for x in v or []]
    try: b = tuple(map(float, a.box.split(','))) if a.box else None; k, d = pair(a.keep), pair(a.drop); assert (b is None or len(b) == 4) and all(len(p) == 2 for p in k + d)
    except (ValueError, AssertionError): raise S.SceneError('Give --box as left,top,right,bottom and --keep or --drop as x,y, all as fractions of the photo, such as --box 0.2,0.1,0.8,0.95.')
    o, v, n = matte.cut(a.photo, a.out, b, k, d); [out(f'NOTE  {x}') for x in n]; out(f'{o}\nLook at it here: {v}')


def example(a):
    import shutil, cv2; e = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'examples')
    if a.name not in ('halloween', 'winter', 'new-year'): raise S.SceneError(f'There is no example "{a.name}". Choose halloween, winter or new-year.')
    if os.path.exists(os.path.join(a.folder, 'scene.json')): raise S.SceneError(f'There is already a scene.json in {a.folder}. Choose an empty folder.')
    sys.path.insert(0, e); import draw; os.makedirs(a.folder, exist_ok=True); from .picture import write; s = S.load(os.path.join(e, a.name)); write(os.path.join(a.folder, 'room.png'), draw.room(a.name.replace('-', '')))
    for c in s['cutouts']: write(os.path.join(a.folder, c['file']), draw.CUTS[c['id']]())
    if any(m.get('photo') for m in s['screen']): write(os.path.join(a.folder, 'photo.png'), draw.photo())
    shutil.copy(os.path.join(e, a.name, 'scene.json'), a.folder); out(f'{a.folder} is ready. Go there and run: check')


def setup(a): from . import media; import cv2; media.run('-version'); out('Everything is here.')


def main(argv):
    if not argv or argv[0] in ('help', '-h', '--help'): out(HELP); return 0
    p = argparse.ArgumentParser(prog='holiday.py', usage='holiday.py COMMAND    (holiday.py help lists them)'); q = p.add_subparsers(dest='cmd', required=True, metavar='COMMAND')
    def add(n, f): c = q.add_parser(n); c.add_argument('--scene', default='scene.json'); c.set_defaults(f=f); return c
    add('check', check); c = add('still', still); c.add_argument('times', nargs='*'); c.add_argument('--every'); c.add_argument('--full', action='store_true'); add('preview', preview)
    c = add('render', do_render); c.add_argument('--minutes', type=float, default=100); c.add_argument('--workers', type=int); c.add_argument('--quality', type=int, default=19); c = add('worker', worker); c.add_argument('--until', type=float, default=9e99); c.add_argument('--quality', type=int, default=19)
    c = add('deliver', do_deliver); c.add_argument('--plain', action='store_true'); c.add_argument('--smaller', action='store_true'); c.add_argument('--limit', type=float, default=380); c.add_argument('--to'); c = add('look', look); c.add_argument('part', nargs='?'); c.add_argument('--regions', action='store_true'); add('suggest', suggest)
    c = add('cutout', cutout); c.add_argument('photo'); c.add_argument('--box'); c.add_argument('--keep', action='append'); c.add_argument('--drop', action='append'); c.add_argument('--out'); c = add('example', example); c.add_argument('name'); c.add_argument('folder'); add('setup', setup)
    known = list(q.choices)
    if argv[0] not in known: out(f'FIX   "{argv[0]}" is not a command.{S.guess(argv[0], known)} Run holiday.py help for the list.'); return 2
    a = p.parse_args(argv); word = {'still': 'STILL', 'do_render': 'RENDER'}.get(a.cmd, a.cmd.upper())
    if not boot.ready(boot.CUT if a.cmd in ('cutout', 'setup') else ()): out(word + '_PROBLEM'); return 1
    try: r = a.f(a)
    except Stop as e: out(f'\n{e}\n{word}_PROBLEM'); return 1
    except S.SceneError as e: out(f'FIX   {e}\n{word}_PROBLEM'); return 1
    except KeyboardInterrupt: out(f'Stopped. What is finished is kept.\n{word}_PROBLEM'); return 1
    except MemoryError: out(f'FIX   The computer ran out of memory. Set "size" to "1080p", or add --workers 1 to render.\n{word}_PROBLEM'); return 1
    except OSError as e: out(f'FIX   {"The disk is full. Delete something large and run this again." if e.errno == 28 else f"A file could not be used: {e}"}\n{word}_PROBLEM'); return 1
    except Exception as e:      # never a page of code for someone making a party video
        import traceback; p = os.path.join(os.path.expanduser('~'), '.cache', 'holiday-video', 'last-error.txt'); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f: f.write(' '.join(argv) + '\n' + traceback.format_exc())
        k = traceback.extract_tb(e.__traceback__)[-1]; out(f'FIX   Something went wrong inside the video maker: {type(e).__name__}: {e} ({os.path.basename(k.filename)}, line {k.lineno}). The details are in {p}. Finished pieces are kept.\n{word}_PROBLEM'); return 1
    if r == 'quiet': return 0
    out(r if isinstance(r, str) else word + '_OK'); return 0
