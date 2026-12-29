"""Checks that need the picture: what is really seen, and what covers what."""
import numpy as np
from .scene import CARD_FADE, clock, event_label
from .signs import StartCard, readable


def look(s, r, w):
    """Adds problems and notes to the report r, for the show w."""
    R = w.room; W, H = R.W, R.H; big = s['size'][0] / R.source[0]; k = max(s['size'][0] / R.source[0], s['size'][1] / R.source[1])
    if k > 2.6: r.note(f'The room picture is only {R.source[0]}x{R.source[1]}, so it looks soft on a big TV. A picture at least {s["size"][0] // 2} pixels wide is better, or set "size" to "1080p".')
    for n, t in zip(('width', 'height'), R.trim):
        if t > .06: r.note(f'The picture isn\'t the shape of a TV, so {round(t * 200)}% of its {n} is trimmed away, half on each side. A picture 16 wide by 9 high fits exactly.')
    for m in w.notes: r.note(m)
    for g in s['regions']:
        if g['type'] == 'falling' and not any(q in g for q in ('box', 'polygon', 'polygons')): continue
        for p in R.shape(g):
            a, b = p.min(0), p.max(0)
            if b[0] < 4 or b[1] < 4 or a[0] > W - 4 or a[1] > H - 4: r.bad(f'Region "{g["id"]}" is in a part of the picture that is trimmed away. Move it, or use a picture that is 16 wide by 9 high.')
    boxes = {}; idx = {id(e): i for i, e in enumerate(s['events'])}
    for p in w.sprites:
        e = p.e; n = 'The cutout "' + str(e['who']) + '" that stays' if p.stay else event_label(e, idx[id(e)]); L = e['long']; ts = [e['start'] + L * q for q in ((.3, .5, .8) if p.do in ('walk', 'fly') else (.3, .75))] if not p.stay else [1.]; best, seen, cut = None, 0., []
        for t in ts:
            b, v, c = p.seen(t)
            if v > seen: best, seen = b, v
            cut += c
        boxes[id(e)] = best; area = 0 if best is None else (best[2] - best[0]) * (best[3] - best[1]) / (W * H)
        if seen < .06: r.bad(f'{n}: almost nothing of it can be seen. ' + ('It comes out at the ' + p.side + ' of what it hides behind. If that is at the edge of the picture, choose another "side": top, left, right or bottom.' if p.do == 'peek' else 'Move it, or check "behind".'))
        elif area < .0007: r.note(f'{n}: only {100 * (best[3] - best[1]) / H:.0f}% of the picture\'s height can be seen, so people may miss it from a couch. Keep its true size for that spot; choose a place nearer to the viewer, or show more of it.')
        if cut: r.bad(f'{n}: the cutout was cut straight off at the {" and ".join(sorted(set(cut)))}, and that flat edge shows. Hide it: put it "behind" something, or let that edge reach the edge of the picture.')
        if p.do == 'peek' and p.side in ('top', 'bottom') and best is not None and (best[0] < p.obj[0] - .03 * p.w or best[2] > p.obj[2] + .03 * p.w): r.note(f'{n}: it is wider than the place it hides behind, or too near its end, so it seems to float. Make "size" smaller or move "place".')
        if p.enlarged * s['size'][1] / H > 1.7: r.note(f'{n}: the cutout\'s picture is small for this size and will look blurry. Use a larger picture, or a smaller "size".')
    hit = lambda a, b: a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]; must = [(g['id'], R.roi(g['id'])[0], g.get('important') or (g['type'] == 'screen' and s['countdown'])) for g in s['regions'] if g.get('important') or g['type'] == 'screen']; told = set()
    for a, b, o, x, y, c in w.cards.c:
        q = (x, y, x + o.shape[1], y + o.shape[0]); others = 'left, center or right'
        for e in s['events']:
            z = boxes.get(id(e))
            if z and not e.get('stay') and a < e['end'] and e['start'] < b and hit(q, z): r.bad(f'The QR card "{c["title"]}" ({clock(a)} to {clock(b)}) covers the "{e["do"]}" at {clock(e["start"])}. Change its "place" ({others}) or its time.')
        for i, z, hard in must:
            if hit(q, z) and (c['title'], i) not in told: told.add((c['title'], i)); (r.bad if hard else r.note)(f'The QR card "{c["title"]}" covers "{i}" while it is up. Change its "place" ({others}), or make its "size" smaller.')
    for c in s['cards']:
        o = next((q[2] for q in w.cards.c if q[5] is c), None)
        if o is None: continue
        far = [f for f in (6, 8, 10, 12) if readable(o, c['url'], H, 55, f)]; reach = max(far, default=0)
        if reach < 8: r.bad(f'The QR card "{c["title"]}" can only be read from {reach or "under 6"} feet on a 55-inch TV. Use a shorter link or a larger "size".')
    for q in w.screens:
        for m in s['screen']: q.face(q.key(m))
        for e in q.msgs: q.face(q.key(e))
        for t in dict.fromkeys(q.small): r.note(f'"{t}" is small on the screen "{q.g["id"]}" and can\'t be read from a couch. Use fewer words.')
    if s['countdown'] and s['countdown']['start_card']:
        for e in s['events']:
            if e['start'] < StartCard.LONG: r.note(f'The "{e["do"]}" at {clock(e["start"])} is hidden by the start card, which is up for the first {StartCard.LONG:.0f} seconds. Start it later.')
