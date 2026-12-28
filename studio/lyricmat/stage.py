"""Stages a verse by itself: cuts it into scenes on the bar lines, asks gags.py what the sung words mean, and works out where every prop, the
two runners and the camera are at any moment. Numbers only; film.py draws. The whole thing is a function of (words, bars, seed, choices)."""
import math, random
import numpy as np
from materials import rig as R
from materials.rig import clamp, ss, rx, ry, rz
from . import gags as Gg
GLOW = dict(lava=1., xray=.5, circuit=1.)
WORLDS = ['own', 'street', 'sea', 'planet', 'sky', 'stage', 'hall', 'table', 'garden']
YAW = dict(own=42, street=26, sea=60, planet=60, sky=60, stage=30, hall=15, table=34, garden=34)          # how far round the camera may go before a wall is in its way
ZONE = dict(giant='back', roll='back', front='front', grow='front', lead='front', hurdle='front', cheers='front', ride='under', wear='head', hammer='head', orbit='air', toss='air', flyby='air', through='air', rain='rain', both='hand', held='hand', behind_feet='feet')
COPIES = dict(orbit=2, wear=2, both=2, cheers=2, held=2, behind_feet=2, rain=0)
#            size, the top of its back, both side by side (x) or one behind the other, laid flat
RIDE = dict(PLANE=(1.55, .03, .46, 0), CLOUD=(1.30, .40, .42, 0), BED=(1.30, .12, .40, 0), BOOK=(1.35, .12, .50, 1), GUITAR=(1.50, .14, 0, 1), HORSE=(1.40, .26, 0, 0), DOG=(1.40, .18, 0, 0), CAR=(1.35, .52, 0, 0), UMBRELLA=(1.45, -.45, .42, 2))
SWEAR = [('motherfuck', '#$@!'), ('fuck', '#$@!'), ('shit', '#$@!'), ('bitch', '@#$!'), ('bullshit', '#$@!')]
WEAK = set("i'm you're i a an the to of and in on at my your you me we it it's is was be been i've i'll i'd that this so but with for from as its just while about like can could would should do does did not up out got yeah she he her his they them their or if".split())
FIX = {'agin': 'again', 'thats': "that's", 'theres': "there's", 'whats': "what's", 'reelin': "reelin'"}      # plain slips of the transcription


def clean(w):
    """The word as it is shown: no stray commas, a swear drawn as signs."""
    v = w.replace('’', "'").strip('.,;:"“”*()-').strip(); l = v.lower(); v = FIX.get(l, v); l = v.lower()
    for s, g in SWEAR:
        if s in l: tail = l.split(s, 1)[1]; return g + (tail if tail in ('ing', "in'", 'in', 's', 'ed', 'er') else '')
    return v


class Scene:
    def __init__(s, i, t0, t1): s.i, s.t0, s.t1 = i, t0, t1; s.props, s.acts, s.rain, s.world, s.cam, s.ball, s.kinds = [], [], None, 0, 'swing', False, []


class Stage:
    WORDS_AT, WORDS_Y = 3.6, 262
    def __init__(s, words, line_ends, bar, first_bar, dur, seed, world='own', camera='sweeping', deck=0, lead=False):
        words = [(w, -.12 if i == 0 and t < .15 else t) for i, (w, t) in enumerate(words)]      # the first word is there on frame 0
        s.words, s.BAR, s.DUR, s.BEAT = words, bar, dur, bar / 4; s.beat0 = first_bar % s.BEAT; s.SPEED = 3.25; s.ends = line_ends; rng = s.rng = random.Random('%s/%s' % (seed, deck)); s.camera_name = camera
        E = [0.] + [b for b in (first_bar + k * bar for k in range(-1, 40)) if .55 * bar < b < dur - .55 * bar] + [dur]; s.shots = [Scene(i, a, b) for i, (a, b) in enumerate(zip(E, E[1:]))]
        s.cards_ = s.lay(); s.cast_gags(rng, world); s.path(rng)
        if lead:                                                   # after a cold open the whole first card stands there at the switch, to be read at once
            for i in range(s.first): s.words[i] = (s.words[i][0], -.12)
        s.swap = sorted(rng.sample(range(1, max(3, len(s.shots) - 1)), 2)); s.vary = [rng.random() for _ in range(40)]

    # ---- the words ------------------------------------------------------------------------------------------------------------------------
    def lay(s):
        W = s.words; n = len(W); T = [t for _w, t in W] + [s.DUR]; ln = [len(clean(w)) for w, _t in W]
        def cost(a, b):
            """How bad words a..b-1 are as one card: too long, too quick, one thin word alone, or running over the end of a line."""
            L = sum(ln[a:b]); k = b - a; span = T[b] - T[a]; c = 1.
            if k > 5 or (L > 21 and k > 1): return 1e6
            c += max(0, L - 15) * .35 + max(0, .62 - span) * 7 + max(0, span - 1.35) * 1.6 + (1.3 if k == 1 and span < .8 else 0) + (.8 if W[b - 1][0].lower() in WEAK else 0)
            for i in range(a, b - 1): c += 5. * (i in s.ends) + 2.2 * W[i][0].rstrip('"”').endswith((',', '.', '?', '!')) + 4 * max(0, T[i + 1] - T[i] - .5)
            return c
        best = [(0., 0)] + [None] * n
        for b in range(1, n + 1): best[b] = min((best[a][0] + cost(a, b), a) for a in range(max(0, b - 6), b))
        groups, b = [], n
        while b: a = best[b][1]; groups.insert(0, list(range(a, b))); b = a
        s.first = len(groups[0]); out = []; ways = ['pop', 'slam', 'side', 'drop']; way0 = s.rng.randrange(4)
        for g, idx in enumerate(groups):
            tx = {i: clean(W[i][0]) for i in idx}; key = [i for i in idx if (Gg.find(W[i][0]) or {}).get('p', 0) >= 1.1 or tx[i].startswith(('#', '@'))]
            key = [i for i in key if tx[i].lower() not in WEAK] or key
            if not key: key = [max(idx, key=lambda i: (tx[i].lower() not in WEAK, len(tx[i]), i))]
            rows, small = [], []
            def flush():
                if small: rows.append(dict(h=100, w=[(tx[i] if tx[i][:1] == 'I' and tx[i][1:2] in ('', "'") else tx[i].lower(), i, False) for i in small])); small.clear()
            for i in idx:
                if i in key: flush(); rows.append(dict(h=190 if len(tx[i]) < 9 else 160, w=[(tx[i].upper(), i, True)]))
                else: small.append(i)
            flush()
            k = len(rows)                                                 # two short big words share a row; five rows never fit
            while len(rows) > 3:
                j = min(range(len(rows) - 1), key=lambda j: sum(len(x[0]) for x in rows[j]['w'] + rows[j + 1]['w'])); rows[j:j + 2] = [dict(h=max(rows[j]['h'], rows[j + 1]['h']) * .8, w=rows[j]['w'] + rows[j + 1]['w'])]
            fx = {i: (Gg.find(W[i][0]) or {}).get('fx') for i in key}
            nxt = W[groups[g + 1][0]][1] - .16 if g + 1 < len(groups) else s.DUR - .16
            out.append(dict(rows=rows, out=min(nxt, W[idx[-1]][1] + 1.5), fx=fx, way=ways[(way0 + g) % 4]))
        return out
    def cards(s, _w): return s.cards_

    # ---- what happens ---------------------------------------------------------------------------------------------------------------------
    def cast_gags(s, rng, world):
        used, moves, last_world, gen = {}, {}, None, rng.sample(Gg.GENERIC, len(Gg.GENERIC)); pal = [world] + rng.sample([w for w in WORLDS if w != world], 8); s.story = []
        for sh in s.shots:
            C = []
            for i, (w, t) in enumerate(s.words):
                if not (sh.t0 - .12 <= t < sh.t1 - .30): continue
                e = Gg.find(w)
                if e: C.append((e['p'] - 1.6 * used.get(id(e), 0) + .3 * rng.random(), t, w, e))
            C.sort(key=lambda c: -c[0]); pick = []
            for c in C:
                if c[0] < .45 or len(pick) >= 2: break
                if all(abs(c[1] - q[1]) > .42 and c[3] is not q[3] for q in pick): pick.append(c)
            pick.sort(key=lambda c: c[1]); todo = [(max(sh.t0 + .05, c[1]), c[2], c[3]) for c in pick]
            has = lambda: [x for x in todo if x[2].get('m')]
            if not has() or has()[0][0] - sh.t0 > .85 or (len(has()) == 1 and sh.t1 - has()[0][0] > 1.45):     # nothing sung has a picture here for a while: a stock beat
                e = gen.pop(0); gen.append(e); q = has(); t = sh.t0 + .12 if not q or q[0][0] - sh.t0 > .85 else q[0][0] + .85; todo.append((t, None, e)); todo.sort(key=lambda x: x[0])
            if sh.i == 0 and (not has() or has()[0][0] > .06):                              # frame 0 is the cover: something big is behind them already
                e = next(e for e in gen if e['m'][0] == 'giant' and e['k'] not in [x[2]['k'] for x in todo]); gen.remove(e); gen.append(e); todo = [(-.4, None, e)] + [x for x in todo if x[1]]
            slots = 4; zones = {}; riding = False
            for t, w, e in todo:
                used[id(e)] = used.get(id(e), 0) + 1; s.story.append((round(t, 2), w, e['k'] or e['a']))
                if e.get('a'): sh.acts.append((e['a'], t, min(sh.t1, t + 1.5)))
                if e.get('cam') and sh.cam == 'swing': sh.cam = e['cam']
                M = [m for m in e['m'] if (m == 'rain' and not sh.rain) or (m != 'rain' and COPIES.get(m, 1) <= slots)]
                if riding: M = [m for m in M if ZONE[m] in ('back', 'air', 'rain') and m != 'toss']
                if zones: M = [m for m in M if m not in ('ride', 'through')] or M
                if not M: continue
                m = min(M, key=lambda m: (ZONE[m] in zones, moves.get(m, 0) + .6 * rng.random())); moves[m] = moves.get(m, 0) + 1; z = ZONE[m]
                if z in zones and z != 'rain': zones[z]['t1'] = t - .02
                P = dict(k=e['k'], m=m, t=t, t1=sh.t1 + .4, x=e.get('x', ''), r=e.get('r', ''), side=rng.choice((-1, 1)), s=e.get('s', 1.), word=w)
                if P['k'] == 'BALLFACE': sh.ball = True; continue
                if m == 'rain': sh.rain = e['k']; sh.rain_p = P; continue
                riding |= m in ('ride',); zones[z] = P; P['slots'] = []
                for c in range(COPIES.get(m, 1)): P['slots'].append(len(sh.kinds)); sh.kinds.append(e['k']); slots -= 1
                sh.props.append(P)
            for w, t in s.words:                                            # and the little words turn a head or lift a hand where nothing bigger is going on
                g = Gg.SMALL.get(Gg.norm(w))
                if g and sh.t0 <= t < sh.t1 - .3 and all(not (a[1] - .55 < t < min(a[2], a[1] + .9)) for a in sh.acts): sh.acts.append((g, t, t + .62))
            want = next((x[2].get('world') for x in sorted(todo, key=lambda x: -x[2].get('p', 0)) if x[2].get('world')), None)
            if sh.i == 0 and want is None: want = world
            if want is None or want == last_world: want = next(w for w in pal if w != last_world); pal.remove(want); pal.append(want)
            sh.wname = want; sh.world = WORLDS.index(want); last_world = want
            if sh.ball and any(ZONE[p['m']] == 'back' for p in sh.props): sh.ball = False
        if len(s.shots) > 2 and s.shots[-1].wname == s.shots[0].wname: s.shots[-1].wname = w = next(w for w in WORLDS if w not in (s.shots[0].wname, s.shots[-2].wname)); s.shots[-1].world = WORLDS.index(w)

    def beat(s, t): return math.exp(-(((t - s.beat0) % s.BEAT) / s.BEAT) * 4.5)
    def seam(s, t): return dict(kind=0, p=0., mats=['x'])
    def at(s, t):
        """(scene, the one coming in or None, how far in it is). The change to the first scene is over when the film is, so frame 0 is whole."""
        n = len(s.shots)
        if t > s.DUR - .34: return n - 1, 0, clamp((t - s.DUR + .34) / .34)
        for i in range(1, n):
            q = t - s.shots[i].t0
            if -.12 <= q < .24: return i - 1, i, (q + .12) / .36
        return next(i for i, sh in enumerate(s.shots) if sh.t0 <= t < sh.t1), None, 0.
    def local(s, i, t): return t - s.DUR if i == 0 and t > s.DUR / 2 else t
    def mix(s, t, f):
        """A number that belongs to a scene, blended across a change."""
        i, j, p = s.at(t); a = f(s.shots[i], s.local(i, t)); return a if j is None else a + (f(s.shots[j], s.local(j, t)) - a) * ss(.1, .9, p)

    # ---- the camera -----------------------------------------------------------------------------------------------------------------------
    def path(s, rng):
        K = []; sg = rng.choice((-1, 1)); calm = dict(sweeping=1., low=.8, handheld=.75, crane=.9)[s.camera_name]
        for sh in s.shots:
            Y = YAW[sh.wname] * calm; c = sh.cam; ride1 = any(p['m'] == 'ride' and RIDE[p['k']][2] == 0 for p in sh.props); far = .6 if any(p['m'] in ('ride', 'giant', 'roll') for p in sh.props) else 0.
            low = -7 if s.camera_name == 'low' else 0
            j = lambda a: rng.uniform(-a, a)
            a = [sg * Y * rng.uniform(.6, 1), 8 + j(5) + low, 5.3 + j(.4) + far, 1.85, sg * -rng.uniform(2, 7), 2.2, 0]; b = [-sg * Y * rng.uniform(.5, .95), 7 + j(5) + low, 4.7 + j(.4) + far, 1.9, sg * rng.uniform(2, 7), 2.2, 0]
            if c == 'low': a[1], b[1] = 10, -9; b[3] = 2.1; b[2] += .7
            elif c == 'top': a[1], b[1] = 6, 36; b[2] = 6.1; b[3] = 1.6
            elif c == 'close': b[2] = 3.9 + far * .5; b[3] = 2.0
            elif c == 'wide': b[2] = 7.0; a[2] = 4.6
            elif c == 'spin': a[0], b[0] = sg * Y * 1.15, -sg * Y * 1.15; b[4] = sg * 10
            elif c == 'dutch': a[4], b[4] = -13 * sg, 13 * sg
            elif c == 'chase': a[2], b[2] = 6.6, 4.4
            if s.camera_name == 'crane' and c == 'swing': a[1], b[1] = (28, 2) if sh.i % 2 else (0, 28)
            if sh.wname == 'stage': a[1], b[1] = clamp(a[1], 0, 26), clamp(b[1], 0, 26)
            if sh.wname == 'hall': a[1], b[1] = clamp(a[1], 0, 14), clamp(b[1], 0, 14); a[2], b[2] = min(a[2], 5.4), min(b[2], 5.2)
            if any(ZONE[p['m']] in ('front', 'hand') for p in sh.props): a[2], b[2] = max(a[2], 4.9), max(b[2], 4.9)
            if ride1: a[0], b[0] = sg * max(28, Y * .9), sg * max(14, Y * .4)
            L = sh.t1 - sh.t0; K += [(sh.t0 + .16 * L, a), (sh.t0 + .80 * L, b)]; sg = -sg if b[0] * sg < 0 else sg
        s.K = [(t, np.array(v, float)) for t, v in K]
    def camera(s, t):
        K = s.K; D = s.DUR; per = [(K[-2][0] - D, K[-2][1]), (K[-1][0] - D, K[-1][1])] + K + [(K[0][0] + D, K[0][1]), (K[1][0] + D, K[1][1])]; i = next(i for i in range(1, len(per) - 2) if t < per[i + 1][0])
        (x0, p0), (x1, p1), (x2, p2), (x3, p3) = per[i - 1:i + 3]; h = x2 - x1; u = (t - x1) / h; m1 = (p2 - p0) / (x2 - x0) * h; m2 = (p3 - p1) / (x3 - x1) * h
        yaw, pit, dist, ty, roll, fl, tz = (2 * u ** 3 - 3 * u * u + 1) * p1 + (u ** 3 - 2 * u * u + u) * m1 + (-2 * u ** 3 + 3 * u * u) * p2 + (u ** 3 - u * u) * m2
        m = lambda x: min(YAW[s.shots[k].wname] for k in {s.at((x + o) % s.DUR)[0] for o in (-.4, 0, .4)}); lim = 1.12 * sum(m(t + o) for o in (-.4, -.2, 0, .2, .4)) / 5; yaw = lim * math.tanh(yaw / lim)      # never into a wall, not even on the way over from a wider place
        if s.camera_name == 'handheld': yaw += 2.2 * math.sin(t * 5.1) + 1.3 * math.sin(t * 8.7); pit += 1.4 * math.sin(t * 6.3); roll += 1.6 * math.sin(t * 4.3)
        q = 0.
        for i in [s.at(t)[0]]:
            sh = s.shots[i]; l = s.local(i, t)
            for p in sh.props:
                a = l - p['t']
                if a > 0 and p['m'] in ('giant', 'hammer', 'front', 'roll'): q += (.13 if p['m'] in ('giant', 'hammer') else .05) * math.exp(-a * 7) * math.sin(a * 55)
            if sh.cam == 'shake': q += .035 * s.beat(t) * math.sin(t * 60)
        lift = s.mix(t, lambda sh, l: s.lift(sh, l)); lift += .55 * max(0., max(a.get('jump', 0) for a in s.cast(t)) - lift); return math.radians(yaw), math.radians(max(pit, -10)), max(3.7, dist) * (1 - .025 * s.beat(t)), ty + q + .85 * lift, math.radians(roll + 12 * q), fl, tz
    def ball(s, t):
        hop = abs(math.sin(math.pi * (t - s.beat0) / s.BEAT)) * .2
        w = lambda k: math.sin(2 * math.pi * k * t / s.DUR); return dict(at=(.4 * w(3), 1.62 + hop, -3.0 + .3 * w(5), 1.62), roll=s.SPEED * t / 1.62, face=ry(.18 * w(4)) @ rz(.1 * math.sin(math.pi * t / s.BEAT)) @ rx(.12), eyes=(.7 * math.sin(t), -.55, 1., 0.))

    # ---- the props ------------------------------------------------------------------------------------------------------------------------
    def ride_y(s, p, l):
        z, top, x, flat = RIDE[p['k']]; e = ss(p['t'] - .30, p['t'] + .02, l); return z * p['s'], (.62 + .10 * math.sin(l * 5)) * e + (-1.6) * (1 - e), top, x, flat
    def lift(s, sh, l):
        """How high whatever they stand on carries them."""
        o = 0.
        for p in sh.props:
            if p['m'] == 'ride': z, y, top, _x, _f = s.ride_y(p, l); o = max(0., y + top * z) * ss(p['t'] - .16, p['t'] + .04, l) if l < p['t'] + .04 else max(0., y + top * z)
        return o
    def number(s, p, l):
        a = l - p['t']; B = s.BEAT
        return dict(run=l * math.pi / B * 1.0 * 2 / 1, wave=l * 6, flap=.75 * math.sin(l * 15) + .1, open=1.35 * ss(.05, .40, a) + .07 * math.sin(l * 9), squeeze=.5 + .5 * math.sin(l * 2 * math.pi / B), bite=1. if a > .35 else 0., spin1=l * 1.6, spin3=l * 15, burn=l, crack=.02 + .20 * ss(.05, .3, a), crack0=0., look=l * 3.1,
                    chatter=.5 + .5 * math.sin(l * 24), pages=.25 + clamp(a / .9), tick=l * 9, bookflap=.30 + .28 * math.sin(l * 8), dots=l, pump=s.beat(l), snap=2.7 * (1 - ss(.0, .10, a)) if p['m'] != 'hurdle' else 2.7 * (.5 + .5 * math.cos(l * 2 * math.pi / B)), pop=.7 * abs(math.sin(min(a, 1.2) * 7)) * math.exp(-max(a, 0) * 1.2) if a > 0 else 0., lid=.5 + .5 * math.sin(l * 13), rain=l).get(p['x'], 0.)
    def turn(s, p, l):
        r = p['r']; w = ry(.32 * math.sin(l * 2.7 + p['side'])) @ rz(.13 * math.sin(math.pi * l / s.BEAT + p['side']))
        if r == 'wheel': return ry(.4 * math.sin(l * 2)) @ rz(-l * 3.4 * p['side'])
        if r == 'coin': return ry(l * 6.5) @ rz(.2)
        if r == 'tumble': return rx(l * 5.2) @ ry(l * 3.1) @ rz(l * 2)
        if r == 'swim': return ry(-.65 * p['side'] + (math.pi if p['side'] < 0 else 0.) + .3 * math.sin(l * 4)) @ rz(.25 * math.sin(l * 5))
        if r == 'tilt': return rz(.45 * math.sin(l * 2)) @ rx(.3)
        if r == 'sway': return ry(.6 * math.sin(l * 3)) @ rz(.3 * math.sin(l * 4.1))
        return w
    def one(s, p, c, l, J):
        """Copy c of a prop at local time l: (place, size, turn, squash). J: the runners' joints."""
        m, t, k = p['m'], p['t'], p['k']; a = l - t; sd = p['side']; z = np.ones(3); out = l - p['t1']; T = s.turn(p, l); hop = abs(math.sin(math.pi * (l - s.beat0) / s.BEAT)); land = math.exp(-max(a, 0) * 8) * math.cos(a * 22) if a > 0 else 0.
        if m in ('front', 'giant', 'lead', 'roll'):
            big = m in ('giant', 'roll'); size = 1.52 if m == 'giant' else 1.25 if m == 'roll' else .54; y0 = (1.86 if m == 'giant' else 1.35) if big else .72
            v = clamp((l - t + .34) / .34); y = y0 + (7. if big else 4.) * (1 - v * v) + (.22 if big else .15) * hop * (a > 0); x = (.35 if big else .22) * math.sin(l * 2.2 + sd) * ss(0, .5, a); Z = -3.0 + .5 * math.sin(l * 2.4) if big else 1.28
            q = .30 * land; z = np.array([1 + q * .6, 1 - q, 1 + q * .6]) if m != 'roll' else z
            if m == 'lead': v = ss(t - .35, t + .1, l); x = sd * (3.4 * (1 - v)) + .3 * math.sin(l * 2.6); y = .50 + .16 * hop; z = np.ones(3); T = ry(.45 * math.sin(l * 2.6 + .8) - sd * 1.2 * (1 - v)) @ rx(-.10 * math.sin(2 * math.pi * l / s.BEAT)); size = .78; y += .10
            if m == 'roll': T = rx(l * s.SPEED / 1.25)
            if out > -.22: v = ss(-.22, .03, out); x += sd * 5 * v * v; y += 1.2 * v; size *= 1 - .5 * v
            return (x, y, Z), size * p['s'], T, z
        if m == 'grow': v = clamp((a + .10) / .5); e = 1 - math.exp(-6 * v) * math.cos(v * 11); return (0. + .1 * math.sin(l * 3), .74 * e, 1.05), .80 * max(.0, e) * p['s'], rz(.16 * math.sin(l * 4)) @ ry(.3 * math.sin(l * 2)), np.array([1, 1 + .2 * land, 1])
        if m == 'orbit': g = l * 2.9 * sd + math.pi * c; v = ss(-.25, .1, a); r = 1.22 + 2.6 * (1 - v); return (r * math.cos(g), 1.22 + .42 * math.sin(g * 1.5 + c), r * math.sin(g) * .95), .37 * v * p['s'], (ry(-g - (0 if sd < 0 else math.pi)) @ rz(.2 * math.sin(l * 6)) if k in ('BIRD', 'ROCKET', 'FISH') else T), z
        if m == 'toss': u = (l - t) / (2 * s.BEAT); f = u % 1; w = int(math.floor(u)) % 2; f2 = f if w == 0 else 1 - f; v = ss(-.3, .0, a); return ((-.62 + 1.24 * f2) * v + 3 * sd * (1 - v), 1.18 + 3.1 * f * (1 - f), .78), .36 * p['s'], rz(-l * 5) if p['r'] != 'coin' else rx(l * 14) , z
        if m == 'flyby':
            u = ((l - t + .55) / 1.35) % 1.25; P = [np.array(v, float) for v in ((-4.6 * sd, 3.3, -7), (-1.4 * sd, 2.2, -1.6), (1.0 * sd, .9, 1.5), (3.6 * sd, .5, 3.4))]
            if a < -.55 or u > 1: return (0, -9, 0), 0., T, z
            q = (1 - u); pos = q ** 3 * P[0] + 3 * q * q * u * P[1] + 3 * q * u * u * P[2] + u ** 3 * P[3]; d = 3 * q * q * (P[1] - P[0]) + 6 * q * u * (P[2] - P[1]) + 3 * u * u * (P[3] - P[2]); h = math.atan2(d[0], d[2]); return tuple(pos), .66 * p['s'], ry(h - (math.pi / 2 if k == 'FISH' else 0)) @ rz(.5 * math.sin(l * 5)), z
        if m == 'hurdle':
            P = 2 * s.BEAT; v = 5.2; g = (t + .16 - l); n = math.floor((-g + P / 2) / P); g += max(0, n) * P; return ((.18 * sd * (-1) ** max(0, n), .40 + .05 * hop, v * g)), .46 * p['s'] * (1 if l < p['t1'] else 0), ry(.4 * sd + l * 1.5) if k in ('BANANA',) else ry(.35 * sd), z
        if m == 'through': g = t + .30 - l; return (0, 1.52, 6.2 * g), 1.60 * p['s'], np.eye(3), z
        if m == 'ride':
            S, y, top, x, flat = s.ride_y(p, l); T = ry(.10 * math.sin(l * 2.3)) @ rx(.10 * math.sin(l * 4)) @ rz(.11 * math.sin(l * 3.1))
            if flat == 1: T = T @ rx(-math.pi / 2) @ (rz(math.pi) if k == 'GUITAR' else np.eye(3))
            if flat == 2: T = T @ rx(math.pi)
            return (0, y, -.12 if x == 0 else 0.), S, T, z
        if m in ('wear', 'hammer'):
            H, B = J[c]; up = B @ np.array([0, 1., 0]); lift = dict(CROWN=.45, CAP=.44, CLOUD=.95, BULB=.95, BRAIN=.62, UMBRELLA=.75).get(k, .75); sz = dict(CROWN=.44, CAP=.52, CLOUD=.42, BULB=.40, BRAIN=.40).get(k, .5)
            if m == 'hammer': H, B = J[1]; up = np.array([0, 1., 0]); lift = .76; sz = .60
            v = clamp((a + .28) / .28); pos = H + up * (lift + 3.6 * (1 - v * v) + (.05 * hop if m == 'wear' else .03 * hop)); return tuple(pos), sz * p['s'], (B if k in ('CROWN', 'CAP', 'BRAIN') else rz(.12 * math.sin(l * 5 + c)) @ ry(.3 * math.sin(l * 3))), np.array([1 + .2 * land, 1 - .3 * land, 1 + .2 * land])
        if m in ('both', 'held', 'cheers', 'behind_feet'): return None                                                    # these hang on a hand or a foot: place() does it
    def place(s, i, t):
        sh = s.shots[i]; l = s.local(i, t); PA = np.zeros((5, 4), 'f4'); PQ = np.ones((5, 4), 'f4'); PM = np.tile(np.eye(3, dtype='f4'), (5, 1, 1)); rig = s.rig(t); J = [(r[0][2], r[1]) for r in rig]
        for p in sh.props:
            for c, q in enumerate(p['slots']):
                if l < p['t'] - .7 and p['m'] not in ('hurdle', 'through'): continue
                o = s.one(p, c, l, J); a = l - p['t']; v = ss(-.22, .06, a)
                if p['m'] in ('both', 'cheers', 'held', 'behind_feet'):
                    j, H, TR, FD = rig[c]
                    if p['m'] == 'both': ha = j[5 if c else 8]; o = (tuple(ha + np.array([0, .20, .05])), .27 * v, rz(-.35 if c else .35) @ rx(-.55), np.ones(3))
                    elif p['m'] == 'cheers': ha = j[5 if c else 8]; o = (tuple(ha + np.array([.03 if c else -.03, .14, .07])), .30 * v * p['s'], rz((.35 if c else -.35) * s.beat(l) + .08 * math.sin(l * 7)), np.ones(3))
                    elif p['m'] == 'held': o = (tuple(j[0] + TR @ np.array([.02, .26, .36])), .62 * v * p['s'], TR @ rz((-1.05 if c else 1.05) + .10 * math.sin(l * 2 * math.pi / s.BEAT)), np.ones(3))
                    else: ft = j[11 if c else 14]; o = (tuple(ft + np.array([0, .06, -.24])), .34 * v, rx(-.5), np.ones(3))
                pos, sz, T, z = o
                if l > p['t1'] + .03 or a < -1.2: sz = 0.
                PA[q] = (*pos, sz); PM[q] = T.T; PQ[q] = (*z, s.number(p, l))                  # GLSL is column first: handing over the transpose of the transpose
        if sh.rain: p = sh.rain_p; v = ss(-.35, .1, l - p['t']); PA[4] = (dict(wheel=.0, coin=2.2, tumble=1.).get(p['r'], .25), 3.4 * (l + 40) % 1550., (s.SPEED * .6 * (l + 40)) % 1550., .33 * v); PQ[4] = (1, 1, 1, s.number(p, l))
        return dict(uS=(s.SPEED * (t + s.DUR if i == 0 and t < s.DUR / 2 else t) + 200) if sh.wname != 'stage' else 0., PA=PA, PQ=PQ, PM=PM)

    # ---- the two of them ------------------------------------------------------------------------------------------------------------------
    def rig(s, t):
        if getattr(s, '_rt', None) != t: s._rt = t; s._cast = s._act(t); s._rig = [R.runner(*a['run'], a) for a in s._cast]
        return s._rig
    def cast(s, t): s.rig(t); return s._cast
    def _act(s, t):
        ph = t / s.DUR * round(s.DUR / (2 * s.BEAT)); b = s.beat(t); n = len(s.shots); a, c = s.shots[s.swap[0]].t0, s.shots[s.swap[1]].t0; L = min(.7 * s.BAR, 1.2); sw = ss(a, a + L, t) - ss(c, c + L, t); cr = 4 * sw * (1 - sw)
        w = lambda name: s.mix(t, lambda sh, l: 1. if sh.wname == name else 0.); sea, sky, stg = w('sea'), w('sky'), w('stage'); still = max(sea, stg); lift = s.mix(t, lambda sh, l: s.lift(sh, l)); rd = 1. if lift > .02 else 0.; rd = clamp(lift / .25)
        nar = s.mix(t, lambda sh, l: next((ss(p['t'] - .25, p['t'], l) * (1 if RIDE[p['k']][2] == 0 else .3) for p in sh.props if p['m'] == 'ride'), 0.))
        xs = .60 * (1 - nar); O = []; sing = max([math.exp(-(t - q) * 6.5) for _w, q in s.words if q <= t < q + 1.2] or [0.])
        for k in (0, 1):
            sg = -1 if k == 0 else 1; x = sg * xs * (1 - 2 * sw); st = (1 - still) * (1 - rd) * (1 - .75 * sky); hop = abs(math.sin(math.pi * (t - s.beat0) / s.BEAT + (.0 if k == 0 else 1.2)))
            A = dict(run=(ph + .5 * k, x, (.1 if k == 0 else -.05) + (.45 if k == 0 else -.5) * cr + (.34 if k == 0 else -.52) * nar), stride=st, lean=.2 * st + .10 + .75 * sky * (1 - rd), hop=.07 + .04 * stg, jump=lift + sky * (1 - rd) * (.42 + .16 * math.sin(t * 3 + k * 2)) + stg * .10 * hop + sea * .05 * math.sin(t * 2.6), split=.42 * max(sea, rd) * (1 - .5 * nar), yaw=(.75 * cr - .1 * sg * -1) * (1 if k == 0 else -1) + .28 * stg * math.sin(t * math.pi / s.BEAT + k), bank=.10 * math.sin(t * math.pi / s.BEAT + k * 1.4) * max(still, rd), tilt=.07 * math.sin(t * math.pi / s.BEAT + k))
            bl = 1.2 * max(0, math.cos(t * (2.85 - .7 * k) + 1 + k)) ** 60; me = sing if (int(t / s.BAR) + k) % 2 == 0 or k == 0 else sing * .5
            A.update(eyes=(.55 * math.sin(t * 1.78 + k), .1, .12 + .04 * k + bl, 0), mouth=(.12 + .75 * me, .7 - .2 * k, .6 - .3 * k, .1 + .3 * k)); q = max(sea, rd); up = max(sky * (1 - rd), 0)
            if q > .02 or stg > .02: v = max(q, stg); wv = math.sin(t * 2 * math.pi / s.BEAT + k * 2) * (.10 if q > stg else .22); A['arms'] = ((v, (-.50, .02 + wv, .16), (-.3, -1, -.2)), (v, (.50, .02 - wv, .16), (.3, -1, -.2)))
            elif up > .02: A['arms'] = ((up, (-.30, .32 + .1 * math.sin(t * 8), .42), (-1, 0, 0)), (up, (.30, .32 - .1 * math.sin(t * 8), .42), (1, 0, 0)))
            O.append(A)
        i, j, _p = s.at(t)
        for q in ([i] if j is None else [i, j]):
            sh = s.shots[q]; l = s.local(q, t)
            for name, t0, t1 in sh.acts:
                c = ss(t0 - .14, t0 + .08, l) * (1 - ss(min(t1, sh.t1 + .1) - .22, min(t1, sh.t1 + .1), l))
                if c > .003: ACTS[name](s, O, c, l - t0, l)
            for p in sh.props:
                m = p['m']; c = ss(p['t'] - .2, p['t'], l) * (1 - ss(min(p['t1'], sh.t1 + .1) - .15, min(p['t1'], sh.t1 + .1), l))
                if m == 'hurdle' and l > p['t'] - .3:
                    P = 2 * s.BEAT; g = ((l - p['t'] - .16 + P / 2) % P) - P / 2; h = max(0, 1 - (g / .30) ** 2) * (l < sh.t1 + .05)
                    if h > 0:
                        for k, A in enumerate(O): A['jump'] += .85 * h; A['tuck'] = max(A.get('tuck', 0), .75 * h); A['mouth'] = (.8, .6, 1.1, 0)
                elif m == 'hammer' and c > .003:
                    A = O[1]; d = ss(0, .07, l - p['t']); A['jump'] -= .98 * d * c; A['stride'] *= 1 - d * c; A['eyes'] = (0, .3, .1, .9 * d); A['mouth'] = (.8, -.6, .9, -.6); arms(A, c, (-.62, .30, .1), (.62, .30, .1)); O[0]['eyes'] = (.9, -.5, 0, 0); O[0]['mouth'] = (.9, -.2, 1.2, 0)
                elif m == 'both' and c > .003:
                    for k, A in enumerate(O): one_arm(A, c, k == 1, (.02 if k == 1 else -.02, .22 + .04 * s.beat(l), .40)); A['mouth'] = (.25 + .75 * sing, .8, .9, 0)
                elif m == 'held' and c > .003:
                    sr = .10 * math.sin(l * 4 * math.pi / s.BEAT)
                    for k, A in enumerate(O): f = 1 if k == 0 else -1; arms(A, c, (-.16 if f > 0 else -.42, -.12 + (sr if f > 0 else .06), .46), (.42 if f > 0 else .16, -.02 + (.05 if f > 0 else sr), .46))
                elif m == 'cheers' and c > .003:
                    cl = s.beat(l)
                    for k, A in enumerate(O): right = (A['run'][1] < O[1 - k]['run'][1]); one_arm(A, c, k == 0, ((.30 + .10 * cl) if k == 0 else -(.30 + .10 * cl), .16 + .05 * cl, .46))
                elif m == 'toss' and c > .003:
                    for k, A in enumerate(O): arms(A, c, (-.16, .06 + .12 * s.beat(l), .48), (.16, .06 + .12 * s.beat(l), .48)); A['eyes'] = (0, .8, 0, 0)
        return O


def arms(a, w, L, Rr, pl=(-1, -.3, -.3), pr=(1, -.3, -.3)): a['arms'] = ((w, L, pl) if L is not None else None, (w, Rr, pr) if Rr is not None else None)
def one_arm(a, w, left, q):
    o = a.get('arms') or (None, None); n = (w, q, (-1 if left else 1, -.4, -.2)); a['arms'] = (n, o[1]) if left else (o[0], n)
def lerp(a, k, v, c, d=0.): a[k] = a.get(k, d) * (1 - c) + v * c
def face(a, c, eyes, mouth):
    if c > .4: a['eyes'] = eyes; m = a['mouth']; a['mouth'] = (max(mouth[0], m[0] if mouth[0] > .3 else mouth[0]), *mouth[1:])


# what the two of them do. s: the stage; O: Dylan's and Nick's numbers; c: how much of it (0 to 1); u: seconds since the word; t: the clock
def _each(f):
    def g(s, O, c, u, t):
        for k, a in enumerate(O): f(s, a, k, c, u, t)
    return g
def _w(s, t, m=1.): return math.sin(t * math.pi / s.BEAT * m)
@_each
def a_look_back(s, a, k, c, u, t): lerp(a, 'look', (1.0 if k == 0 else -1.0) * (.75 + .25 * _w(s, t)), c); lerp(a, 'stride', max(a['stride'], .0) * 1.2, c, 1); face(a, c, (.8 if k == 0 else -.8, .1, 0, 0), (.9, -.3, 1.2, -.4)); arms(a, c * .8, (-.45, .30 + .1 * _w(s, t, 2), .3), (.45, .30 - .1 * _w(s, t, 2), .3))
@_each
def a_cheer(s, a, k, c, u, t): arms(a, c, (-.34, .62 + .10 * _w(s, t, 2), .18), (.34, .62 - .10 * _w(s, t, 2), .18)); a['jump'] = a.get('jump', 0) + .20 * c * abs(_w(s, t)); face(a, c, (0, .5, .05, 0), (.8, 1.1, 1.1, 0))
@_each
def a_shock(s, a, k, c, u, t): arms(a, c, (-.40, .36, .38), (.40, .36, .38)); a['jump'] = a.get('jump', 0) + .55 * max(0, 1 - ((u - .16) / .2) ** 2) * c; lerp(a, 'lean', -.12, c); face(a, c, (0, .1, -.2, 0), (1., -.4, 1.4, -.3))
@_each
def a_fly(s, a, k, c, u, t): f = .30 * _w(s, t, 2); arms(a, c, (-.60, .18 + f, .05), (.60, .18 + f, .05)); a['jump'] = a.get('jump', 0) + c * (.32 + .12 * _w(s, t, 2)); lerp(a, 'lean', .55, c); face(a, c, (0, .4, .1, 0), (.6, 1., .9, 0))
@_each
def a_wow(s, a, k, c, u, t): arms(a, c, (-.20, .24, .44), (.20, .24, .44)); lerp(a, 'nod', -.10 + .06 * _w(s, t), c); face(a, c, (.3 * _w(s, t, .5), .3, -.2, 0), (.75, .5, 1.4, 0))
@_each
def a_scared(s, a, k, c, u, t): sh = .03 * math.sin(t * 55 + k); a['tilt'] = a.get('tilt', 0) + sh * c; arms(a, c, (-.10, .24 + sh, .34), (.10, .24 - sh, .34)); lerp(a, 'look', .7 * (1 if k == 0 else -1), c); face(a, c, (.8 if k == 0 else -.8, 0, -.2, 0), (.7, -1.2, 1.2, -.9))
@_each
def a_eat(s, a, k, c, u, t): q = .5 + .5 * math.sin(t * 13 + k); one_arm(a, c, k == 1, (.05, .34 + .05 * q, .36)); face(a, c, (0, -.4, .25, 0), (.15 + .85 * q, .6, .5, 0)); lerp(a, 'nod', .15 * q, c)
@_each
def a_push(s, a, k, c, u, t): q = .5 + .5 * _w(s, t, 2); arms(a, c, (-.18, -.02 - .20 * q, .50), (.18, -.02 - .20 * (1 - q), .50)); lerp(a, 'lean', .42, c); face(a, c, (0, -.7, .3, 0), (.35, -.2, -.3, -.8))
@_each
def a_drink(s, a, k, c, u, t): q = ss(.25, .55, (u % 1.1)); lerp(a, 'nod', .10 - .42 * q, c); face(a, c, (0, .5, .45 * q, 0), (.55, .9, .7, 0))
def a_flip(s, O, c, u, t):
    for k, a in enumerate(O):
        f = clamp((u - .10 * k) / .72)
        if 0 < f < 1: a['flip'] = ss(0, 1, f); a['jump'] = a.get('jump', 0) + .95 * math.sin(math.pi * f); a['tuck'] = math.sin(math.pi * f) ** .7; a['mouth'] = (1, .8, 1.2, 0)
        elif c > .5 and f >= 1: arms(a, c, (-.40, .55, .15), (.40, .55, .15)); a['mouth'] = (.7, 1.1, 1, 0)
@_each
def a_tiptoe(s, a, k, c, u, t): lerp(a, 'stride', .42, c); a['hop'] = .16; lerp(a, 'lean', .34, c); arms(a, c, (-.17, .14 + .06 * _w(s, t), .38), (.17, .14 - .06 * _w(s, t), .38)); lerp(a, 'look', .55 * _w(s, t, .5), c); face(a, c, (.9 * _w(s, t, .5), .1, .18, 0), (.12, .8, .9, .3))
@_each
def a_cry(s, a, k, c, u, t): q = math.sin(t * 17 + k); arms(a, c, (-.17, .36 + .02 * q, .30), (.17, .36 - .02 * q, .30)); lerp(a, 'nod', .26 + .05 * q, c); lerp(a, 'tilt', .12 * _w(s, t), c); face(a, c, (0, -.5, .55, 0), (.75, -1.5, .9, -1.4))
@_each
def a_zap(s, a, k, c, u, t): q = math.sin(t * 70 + k * 2); arms(a, c, (-.58, .30 + .06 * q, .05), (.58, .30 - .06 * q, .05)); a['tilt'] = a.get('tilt', 0) + .10 * q * c * math.exp(-u * 1.6); a['jump'] = a.get('jump', 0) + .30 * c * abs(math.sin(t * 16)) * math.exp(-max(u, 0) * 1.5); face(a, c, (0, 0, -.2, 0), (1., -.2, 1.5, 0))
@_each
def a_shiver(s, a, k, c, u, t): q = .025 * math.sin(t * 62 + k); arms(a, c, (.12, .06 + q, .30), (-.12, .02 - q, .32)); a['bank'] = a.get('bank', 0) + q * 2 * c; lerp(a, 'lean', .26, c); face(a, c, (.2, 0, .1, 0), (.40 + 6 * abs(q), -.7, .6, -.7))
@_each
def a_flee(s, a, k, c, u, t): lerp(a, 'lean', .42, c); arms(a, c, (-.42, .62 + .08 * math.sin(t * 24 + k), .10), (.42, .62 - .08 * math.sin(t * 24 + k), .10)); lerp(a, 'look', (.8 if k == 0 else -.8) * max(0, _w(s, t, .5)), c); face(a, c, (.5 if k == 0 else -.5, 0, -.2, 0), (1., -.2, 1.4, -.4))
@_each
def a_spin(s, a, k, c, u, t): a['yaw'] = a.get('yaw', 0) + 2 * math.pi * ss(0, 1.0, u) * (1 if k == 0 else -1); arms(a, c, (-.62, .10, .05), (.62, .10, .05)); a['jump'] = a.get('jump', 0) + .25 * c; face(a, c, (0, 0, .1, .9), (.7, -.2, 1, 0))
@_each
def a_hug(s, a, k, c, u, t):
    sd = 1 if a['run'][1] < 0 else -1; r = list(a['run']); r[1] *= 1 - .30 * c; a['run'] = tuple(r); one_arm(a, c, sd < 0, (sd * .58, .16, .20)); a['tilt'] = a.get('tilt', 0) - sd * .15 * c; a['bank'] = a.get('bank', 0) - sd * .06 * c; face(a, c, (.4 * sd, .1, .55 if .3 < u < .9 else .15, 0), (.45, 1.1, .9, 0))
@_each
def a_think(s, a, k, c, u, t): one_arm(a, c, k == 1, (.04 if k else -.04, .20, .36)); lerp(a, 'tilt', .20 * (1 if k else -1), c); face(a, c, (.6, .8, .12, 0), (.10, -.2, 1. if k else .2, .5))
@_each
def a_look_around(s, a, k, c, u, t): lerp(a, 'look', .9 * math.sin(u * 7 + k * 1.5), c); one_arm(a, c, k == 0, (-.10 if k == 0 else .10, .42, .32)); face(a, c, (1. * math.sin(u * 7 + k * 1.5), .1, .05, 0), (.3, .2, 1, 0))
@_each
def a_talk(s, a, k, c, u, t): q = abs(math.sin(t * 15 + k * 1.6)); one_arm(a, c, k == 1, (.16 * (1 if k else -1), .16 + .10 * _w(s, t, 2), .50)); lerp(a, 'look', (.5 if k == 0 else -.5), c * .7); a['mouth'] = (.2 + .8 * q, .5, .8, 0)
@_each
def a_hands_up(s, a, k, c, u, t): w = .12 * math.sin(t * 14 + k); arms(a, c, (-.32 + w, .60, .16), (.32 + w, .60, .16)); face(a, c, (0, .7, .05, 0), (.8, 1., 1., 0))
@_each
def a_strut(s, a, k, c, u, t): lerp(a, 'lean', -.12, c); a['hop'] = .14; lerp(a, 'nod', -.14, c); arms(a, c, (-.46, -.20 + .05 * _w(s, t), .12), (.46, -.20 - .05 * _w(s, t), .12), (-1, .1, -.4), (1, .1, -.4)); face(a, c, (0, -.2, .42, 0), (.3, 1.2, .7, .4))
@_each
def a_run_fast(s, a, k, c, u, t): lerp(a, 'lean', .46, c); a['stride'] = a['stride'] * (1 + .16 * c); a['hop'] = .13; face(a, c, (0, 0, .05, 0), (.65, -.1, .5, -.5))
@_each
def a_surf(s, a, k, c, u, t): q = .16 * math.sin(t * 4 + k); a['bank'] = a.get('bank', 0) + q * c; arms(a, c, (-.62, .08 + q, .06), (.62, .08 - q, .06)); lerp(a, 'lean', .26, c); face(a, c, (0, .2, .1, 0), (.75, 1.1, 1., 0))
@_each
def a_sleep(s, a, k, c, u, t): lerp(a, 'tilt', (.30 if k else -.30) + .06 * math.sin(t * 3), c); lerp(a, 'nod', .22 + .10 * math.sin(t * 3), c); arms(a, c, (-.10, .14, .32), (.10, .10, .34)); a['eyes'] = (0, -.3, .30 + .72 * c, 0); a['mouth'] = (.30 + .25 * math.sin(t * 5 + k), .1, .2, 0)
@_each
def a_point(s, a, k, c, u, t): one_arm(a, c, k == 0, (-.10 if k == 0 else .10, .20 + .05 * _w(s, t, 2), .58)); face(a, c, (0, 0, .1, 0), (.55, .9, .9 if k else .3, .3))
@_each
def a_me(s, a, k, c, u, t): one_arm(a, c, k == 1, (.03 * (1 if k else -1), .02 + .05 * _w(s, t, 2), .30)); lerp(a, 'nod', -.08, c); face(a, c, (0, 0, .2, 0), (.5, 1., 1., 0))
@_each
def a_shake_head(s, a, k, c, u, t): lerp(a, 'look', .65 * math.sin(u * 17 + k), c); arms(a, c, (-.42, .10, .32), (.42, .10, .32)); face(a, c, (0, 0, .4, 0), (.3, -.6, .3, -.3))
@_each
def a_nod(s, a, k, c, u, t): lerp(a, 'nod', .10 + .30 * math.sin(u * 15), c); face(a, c, (0, 0, .15, 0), (.5, 1.1, .9, 0))
@_each
def a_shrug(s, a, k, c, u, t): arms(a, c, (-.50, .12, .26), (.50, .12, .26)); lerp(a, 'tilt', .24 * (1 if k else -1), c); face(a, c, (.4, .6, .1, 0), (.25, -.5, 1.4, 0))
@_each
def a_sing(s, a, k, c, u, t): lerp(a, 'nod', -.12 + .10 * _w(s, t), c); one_arm(a, c, k == 0, (-.55 if k == 0 else .55, .30 + .15 * _w(s, t), .15)); a['eyes'] = (0, .2, .45, 0)
@_each
def a_shred(s, a, k, c, u, t): lerp(a, 'nod', .10 + .22 * _w(s, t, 2), c); lerp(a, 'lean', -.12 + .10 * _w(s, t), c); a['eyes'] = (0, 0, .75, 0); a['mouth'] = (.7, .4, 1, -.4)
@_each
def a_headbang(s, a, k, c, u, t): lerp(a, 'nod', .16 + .36 * _w(s, t, 2), c); arms(a, c, (-.30, .42 + .12 * _w(s, t, 2), .30), (.30, .42 + .12 * _w(s, t, 2), .30)); face(a, c, (0, 0, .35, 0), (.75, .5, .4, -.5))
@_each
def a_jump(s, a, k, c, u, t): face(a, c, (0, -.8, 0, 0), (.8, .3, 1.1, 0)); arms(a, c * .8, (-.50, .40, .10), (.50, .40, .10))
@_each
def a_laugh(s, a, k, c, u, t): q = abs(math.sin(t * 17 + k)); lerp(a, 'nod', -.22 + .14 * q, c); lerp(a, 'lean', -.10 + .10 * q, c); arms(a, c, (-.12, -.16 + .04 * q, .28), (.12, -.16 - .04 * q, .28)); a['eyes'] = (0, .2, .75, 0); a['mouth'] = (.6 + .4 * q, 1.4, 1., 0)
@_each
def a_fall(s, a, k, c, u, t): q = math.sin(t * 19 + k * 2); arms(a, c, (-.56, .46 + .14 * q, .05), (.56, .46 - .14 * q, .05)); a['jump'] = a.get('jump', 0) + c * (.9 - 1.0 * min(u, 1.2)) ; a['bank'] = a.get('bank', 0) + .35 * math.sin(t * 5 + k * 2) * c; lerp(a, 'tuck', .35, c); face(a, c, (0, -.8, -.2, 0), (1., -.6, 1.5, -.4))
@_each
def a_dizzy(s, a, k, c, u, t): a['bank'] = a.get('bank', 0) + .24 * math.sin(t * 5 + k) * c; lerp(a, 'tilt', .32 * math.sin(t * 4 + k * 2), c); a['eyes'] = (.5 * math.sin(t * 9), .5 * math.cos(t * 9), .25, .7); a['mouth'] = (.35, -.6, .2, 0); arms(a, c, (-.52, .05, .2), (.52, .05, .2))
@_each
def a_pray(s, a, k, c, u, t): arms(a, c, (-.03, .16 + .03 * _w(s, t, 2), .40), (.03, .16 + .03 * _w(s, t, 2), .40)); lerp(a, 'nod', -.16, c); face(a, c, (0, .9, .1, 0), (.35, -.7, 1.3, -.8))
@_each
def a_dance(s, a, k, c, u, t): a['bank'] = a.get('bank', 0) + .24 * _w(s, t + k * s.BEAT) * c; q = _w(s, t); arms(a, c, (-.36, .20 + .40 * max(0, q), .25), (.36, .20 + .40 * max(0, -q), .25)); a['hop'] = .15; face(a, c, (0, .1, .3, 0), (.5, 1.1, .8, 0))
ACTS = {n[2:]: f for n, f in list(globals().items()) if n.startswith('a_') and callable(f)}
