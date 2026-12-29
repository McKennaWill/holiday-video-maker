"""The whole picture at any moment. frame(t) depends on nothing but t, so pieces can be drawn alone and joined."""
import os
import cv2, numpy as np
from .cutouts import Sprite
from .effects import Candles, Fire, Lamp, Lights, Skyline, Steam, flame_film
from .picture import Room, clip
from .signs import Board, Cards, Finale, Screen, StartCard
from .weather import Falling, Fireworks, ShootingStars, Snow, Stars


def cache(): return os.environ.get('HOLIDAY_CACHE') or os.path.join(os.path.expanduser('~'), '.cache', 'holiday-video')


class Show:
    def __init__(s, scene, size=None):
        cv2.setNumThreads(1); s.scene, s.T, s.fps = scene, scene['loop'], scene['fps']; s.room = R = Room(scene, size); s.W, s.H = R.W, R.H; T = s.T; G = scene['regions']; E = scene['events']; s.notes = []; of = lambda *k: [g for g in G if g['type'] in k]
        light = [Lights(R, g, T, [(e['start'], e['end']) for e in E if e['do'] == 'dance' and e['where'] == g['id']]) for g in of('lights')]      # first: drawn strings become part of the room
        for g, l in zip(of('lights'), light):
            if not l.n: s.notes.append(f'Region "{g["id"]}": no small lights were found there, so nothing twinkles. Mark them with "points", or draw a string with "path".')
        sky, back, near = [], [], []; ids = scene['ids']
        for g in of('sky'):
            if 'stars' in g['show']: sky.append(Stars(R, g, T))
        for e in E:
            if e['do'] == 'shooting-star': sky.append(ShootingStars(R, ids[e['where']], e))
            if e['do'] == 'fireworks': sky.append(Fireworks(R, ids[e['where']], e, T))
        sk = [Skyline(R, g, T) for g in of('skyline')]
        for g, l in zip(of('skyline'), sk):
            if not l.n: s.notes.append(f'Region "{g["id"]}": no lit windows were found there, so it stays still.')
        s.fires = [Fire(R, g, T, flame_film(cache())) for g in of('fire')]; s.sprites = [Sprite(R, scene, e, s.fires) for e in scene['stays'] + [e for e in E if e['do'] in ('peek', 'sit', 'lie', 'wave', 'walk', 'fly', 'giant')]]
        far = [p for p in s.sprites if p.region is not None and p.do in ('giant', 'fly')]; here = [p for p in s.sprites if p not in far]
        for g in of('sky'):
            for w in g['show']:
                if w in ('snow', 'rain'): back.append(Snow(R, g, T, w == 'rain'))
                elif w != 'stars': back.append(Falling(R, w, T, g=g))
        can = [Candles(R, g, T) for g in of('candles')]
        for g, l in zip(of('candles'), can):
            if not l.n: s.notes.append(f'Region "{g["id"]}": no flame was found in that box. Mark each one with "points".')
        msgs = [e for e in E if e['do'] == 'message']; scr = [Screen(R, g, scene, [e for e in msgs if e.get('where', of('screen')[0]['id']) == g['id']]) for g in of('screen')]; s.screens = scr
        for g in of('falling'): near += [Falling(R, w, T, g=g) for w in g['show']]
        near += [Falling(R, e['do'], T, e=e, g=ids.get(e.get('where')), behind=e.get('behind')) for e in E if e['do'] in ('confetti', 'leaves', 'petals', 'hearts')]
        s.cards = Cards(R, scene); top = []
        if scene['countdown']:
            if not any(q.cd for q in scr): top.append(Board(R, scene))
            if scene['countdown']['big']: top.append(Finale(R, scene))
            if scene['countdown']['start_card']: top.append(StartCard(R, scene))
        s.layers = sky + sk + far + back + light + [Lamp(R, g, T) for g in of('lamp')] + can + s.fires + scr + [Steam(R, g, T) for g in of('steam')] + here + near + top + [s.cards]

    def frame(s, t):
        t = t % s.T; im = s.room.base.copy()
        for l in s.layers: l.draw(im, t)
        return im
    def booms(s): return [(t, v) for l in s.layers if isinstance(l, Fireworks) for t, v in l.sounds]
