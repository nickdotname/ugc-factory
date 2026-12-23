#!/usr/bin/env python3
"""The text pages' ride (2026-12-22): a sentence you ride through, a solid phrase a beat or two, a meter that climbs, and what
really happened at the end of the road.

    python studio/ride_her_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]        (CQ_WINDOW="t0,t1"; also _him, _date, _college)

her      a shopping cart down an aisle. The words are foil balloons and float off; what she buys lands in the cart. Ends in the tins.
him      a skateboard down a steep street. The words are cut from decks (grip on top, seven plies down the side). Ends in a slam.
date     a small car at 2 am. The words are neon and the wet road shows them upside down. Ends at his door.
college  a dining hall tray down a snowy hill. The words are waffles. Ends head first in a snow bank.

Why: a line on a still card does 130-165 views on these pages whatever it says. Here the sentence is a place: the camera never
stops, something breaks on every phrase, and the picture and the meter contradict what is being said until the last words own up.
Every hit lands on a beat of the song. No song name on the screen, no brands, no real people.

studio/ride/: gfx.py the renderer (moderngl, software Mesa), letters.py solid type, world.py the four places and the things,
people.py the riders. Bank: studio/notes/ride.json. Knobs: script (the subject), look (the place's light)."""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
from ride import letters as L
from ride import world as WD
from ride.gfx import *
from ride.people import Person

PAGE = 'her'                            # set by the wrappers
W, H, FPS = 1080, 1920, 30
HUD = {'her': ('#fffdf8', '#e2386f', '#2a1a22'), 'him': ('#17171c', '#ffce3a', '#ffffff'), 'date': ('#120f1f', '#ff3f78', '#ffffff'), 'college': ('#fffaf0', '#2f5fb3', '#1d2440')}   # board, number, label


def bank(page):
    with open(os.path.join(HERE, 'notes', 'ride.json'), encoding='utf-8') as f: rows = json.load(f)[page]
    return {'%s%d' % (page, k + 1): r for k, r in enumerate(rows)}
def split(row): a, _, b = row.partition('|'); return [q.strip() for q in a.split('/')], b.strip()
def ease(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
def pop(x):
    """0 -> 1 with a spring's overshoot."""
    return 0.0 if x <= 0 else 1.0 if x >= 1 else 1 - math.exp(-6.5 * x) * math.cos(9.5 * x)


class Clock:
    def __init__(self, song, t0): self.song = song; self.b0 = int(math.ceil(audio.beat_of_time(song, t0) / 4 - 1e-6)) * 4; self.t0 = self.at(self.b0); self.spb = 60 / song['tempo']
    def at(self, b): return float(audio.time_of_beat(self.song, b))
    def next(self, t, step=1):
        k = 0
        while self.at(self.b0 + k) - self.t0 < t - 1e-3: k += step
        return self.at(self.b0 + k) - self.t0
    def phase(self, t): return audio.beat_of_time(self.song, self.t0 + t) - self.b0


class Phrase:
    """One line of the script as solid letters: where each stands, and where each has flown n frames after the hit."""
    def __init__(self, v, k, lines, u, born, hit, seed, up=0.0):
        p = v.place; self.u, self.born, self.hit, self.k = u, born, hit, k; self.lines = lines; rows = [L.line(p.font, t) for t in lines]; cap = L.cap(p.font); big = 2.4 if len(lines) == 1 else 1.8 if len(lines) == 2 else 1.35
        self.size = z = min(p.wide / max(w for _, w in rows), big / cap); desc = .20 if any(c in 'gpqyj' for c in lines[-1]) else 0.0; ph = z * (cap + .33); self.high = ph * (len(lines) - 1) + z * (cap + desc); base = p.at(u, 0, up); self.up = up; self.items = []; r = random.Random(seed); ink = p.inks[k % len(p.inks)]
        for i, (ch, _) in enumerate(rows):
            for c, x in ch: self.items.append((c, x * z, z * desc + ph * (len(rows) - 1 - i) + .04, H_(ink)))
        self.base, self.z, self.path = base, z, None; self.n = len(self.items); self.v = v; self.r = r

    def stand(self, t):
        """Before the hit: up out of the ground one after another, then a small hop on every beat."""
        out = []; ph = self.v.clock.phase(max(t, 0))
        for j, (c, x, y, ink) in enumerate(self.items):
            a = pop((t - self.born - .018 * j) / .5) if self.born > -5 else 1.0
            if a <= .01: continue
            w = (ph - x * .05) % 1; hop = (.26 if self.hit > 1e8 else .10) * math.exp(-5 * w) * math.sin(min(w * 9, math.pi)); sq = 1 + .05 * math.exp(-6 * w)
            out.append((c, self.base @ T(x, y * a + hop - (1 - min(a, 1)) * .8, 0) @ S(self.z * a, self.z * a * sq, self.z * min(a, 1.05)), ink))
        return out

    def fly(self):
        """After the hit: thrown forwards and outwards, falling, bouncing on the road (or floating, if they are balloons)."""
        p, r = self.v.place, self.r; n = self.n; F = int(2.4 * FPS) + 2; pos = np.array([(self.base @ [x, y + self.z * .3, 0, 1])[:3] for _, x, y, _ in self.items]); A = self.base[:3, :3]; rot = np.stack([A.copy() for _ in range(n)])
        rx = np.array([x for _, x, _, _ in self.items]); ry = np.array([y for _, _, y, _ in self.items]); rnd = lambda a, b: np.array([r.uniform(a, b) for _ in range(n)]); sp = p.speed; near = np.exp(-(rx / 1.5) ** 2); side = np.sign(rx + rnd(-.25, .25))
        vel = (A @ np.stack([side * (2.0 + 1.6 * near) + rx * .9 + rnd(-1, 1), 3.0 + 1.3 * near + rnd(0, 2.6) - ry * .25, -(sp * (.75 + .45 * near) + rnd(-1, 1.6))])).T; w = np.stack([rnd(-9, 9) - 4 * near, rnd(-6, 6), rnd(-7, 7)], 1); half = np.array([.30, .36, p.thick / 2]) * self.z; dt = 1 / FPS / 2; P = np.zeros((F, n, 4, 4)); P[:, :, 3, 3] = 1; foil = p.grav < 0
        if foil: vel *= [.8, .75, .8]; w *= .5
        for f in range(F):
            P[f, :, :3, 3] = pos; P[f, :, :3, :3] = rot * self.z
            for _ in range(2):
                vel[:, 1] -= p.grav * dt
                if foil: vel *= .985; w *= .99
                pos = pos + vel * dt; an = np.linalg.norm(w, axis=1); ax = w / np.maximum(an, 1e-6)[:, None]; th = an * dt; c, s = np.cos(th), np.sin(th); X = np.zeros((n, 3, 3)); X[:, 0, 1], X[:, 0, 2], X[:, 1, 0], X[:, 1, 2], X[:, 2, 0], X[:, 2, 1] = -ax[:, 2], ax[:, 1], ax[:, 2], -ax[:, 0], -ax[:, 1], ax[:, 0]
                rot = (np.eye(3) + s[:, None, None] * X + (1 - c)[:, None, None] * (X @ X)) @ rot; gr = np.array([p.Y(-q[2]) for q in pos]); ext = (np.abs(rot[:, 1, :]) * half).sum(1); low = pos[:, 1] - ext < gr
                if low.any():
                    pos[low, 1] = (gr + ext)[low]; dn = low & (vel[:, 1] < 0); vel[dn, 1] *= -p.bounce; vel[low, 0] *= .90; vel[low, 2] *= .93; w[low] *= .84
        self.path = P

    def rows(self, t):
        if t < self.hit: return self.stand(t)
        if self.path is None: self.fly()
        f = (t - self.hit) * FPS; i = int(f)
        if i >= len(self.path) - 1: return []
        return [(c, self.path[i, j] @ T(0, -.3, 0), ink) for j, (c, x, y, ink) in enumerate(self.items)]


def H_(s): return hexc(s)


class Video:
    def __init__(self, song_dir, seed, t0, t1, g=None):
        self.slug = os.path.basename(os.path.normpath(song_dir)); r = random.Random(seed); self.seed = seed
        with open(os.path.join(song_dir, 'song.json')) as f: self.clock = c = Clock(json.load(f), t0)
        rows = bank(PAGE); self.id = K.pick('script', list(rows), r); self.s = s = rows[self.id]; cls = WD.PLACES[PAGE]; self.look = K.pick('look', list(cls.LOOKS), random.Random(seed * 31 + 7)); self.say = [split(q) for q in s['say']]; self.end_lines = split(s['punch'])[0]
        self.t0 = c.t0; self.hits = []; t = 0.0
        for k, (ln, _) in enumerate(self.say):                                        # every phrase stands long enough to be read, and is hit on a beat
            t += .50 + .075 * len(' '.join(ln).split()) + .020 * len(' '.join(ln)) + (.15 if k == 0 else 0); t = c.next(t); self.hits.append(t)
        self.crash = c.next(t + .95); self.punch = c.next(self.crash + .30); e = self.punch + 2.5; self.end = c.next(e, 4) if c.next(e, 4) - e < 1.0 else c.next(e); self.n = int(round(self.end * FPS)); self.t1 = self.t0 + self.n / FPS
        self.caption = ' '.join(self.end_lines); self.captions = ' '.join(self.say[0][0]); self.g = g; self.hud = {}
        self.sp = cls.speed; self.uend = 0; self.uend = self.u(self.crash)

    # ------------------------------------------------------------ the stage
    def build(self):
        if self.g is None: self.g = GL(W, H) if not os.environ.get('CQ_SMALL') else GL(W // 2, H // 2)            # CQ_SMALL: quick stills
        cls = WD.PLACES[PAGE]; p = self.place = cls(self.g, self.uend, self.seed, self.look); self.kick = audio.load(self.slug, self.t0, self.t1); self.words = []; prev = -9
        for k, (ln, _) in enumerate(self.say): self.words.append(Phrase(self, k, ln, self.u(self.hits[k]) + self.nose(), prev, self.hits[k], self.seed * 13 + k, dict(her=.75, him=.40, date=.85, college=.45)[PAGE])); prev = self.hits[k] - .10
        self.last = Phrase(self, len(self.say), self.end_lines, self.uend + dict(her=4.6, him=4.6, date=5.7, college=4.4)[PAGE], self.punch - .06, 1e9, 1, dict(her=2.15, him=1.45, date=3.15, college=1.75)[PAGE])
        self.car = self.g.mesh(np.concatenate(WD.car_parts('#ff4d6d', open_=True))) if PAGE == 'date' else None; self.heart = self.g.mesh(WD.heart()); self.things = {n: self.g.mesh(np.concatenate(WD.thing(n))) for n in {q for _, q in self.say if q}}; self.deckm = self.g.mesh(deck()) if PAGE == 'him' else None
        if PAGE == 'college': self.tray = self.g.mesh(np.concatenate(tray()))
        r = np.random.default_rng(self.seed); self.bits = r.uniform(-1, 1, (90, 6))
        if PAGE == 'her': self.tins = [(row, i) for row in range(6) for i in range(9 - row)]
        self.people()
    def nose(self): return dict(her=1.7, him=.5, date=1.9, college=.8)[PAGE]
    def people(self):
        r = random.Random(self.seed * 17); skin = r.choice(['#f0c3a0', '#c98d62', '#8d5a3b', '#e8b48c'])
        self.me = dict(her=lambda: Person(skin, r.choice(['#5a2f1c', '#2a1a18', '#b8622e']), r.choice(['#8fd0ff', '#fff2dc', '#c9a7ff']), '#3f5686', '#ffffff', 'pony', '#ff4f8b'), him=lambda: Person(skin, '#3a2418', r.choice(['#f6f2e8', '#ffcf4d', '#6fc2b2']), '#3b4a63', '#e8483f', 'cap', r.choice(['#e8483f', '#2f5fb3', '#2a8a62'])),
                       date=lambda: Person(skin, r.choice(['#ffc24a', '#ff7a3c', '#ffe2a0']), '#ffd9e6', '#22222c', '#ffffff', 'long'), college=lambda: Person(skin, '#4a2d1c', r.choice(['#7a4fd0', '#e8483f', '#2f9c95']), '#2f3f66', '#6b4a2f', 'beanie', '#2f7de1'))[PAGE]()
        self.other = Person(r.choice(['#f0c3a0', '#c98d62', '#8d5a3b']), '#241812', '#f1ede2', '#5a5f70', '#ffffff', 'short') if PAGE == 'date' else Person('#e8b48c', '#6b3a22', '#ff9fb8', '#3f5686', '#ffffff', 'long')

    def u(self, t):
        """Metres down the road."""
        h = self.hits[0]
        if t < h: return self.sp * (.30 * t + .35 * t * t / h)                            # off the mark: the first line is close, and big, on frame 0
        if t <= self.crash: return self.sp * (t - .35 * h)
        d = t - self.crash; far = dict(her=.8, him=2.3, date=.7, college=.35)[PAGE]; return self.uend + far * (1 - math.exp(-d * self.sp / far * .9))
    def lift(self, t):
        """Off the ground at the hits: a real jump on every second one, a bump on the others."""
        out = 0.0
        for k, h in enumerate(self.hits):
            big = (k % 2 == 0 if PAGE == 'him' else k % 3 == 1); a = dict(her=.30, him=1.15, date=.34, college=.95)[PAGE] * (1 if big else .32); d = dict(her=.34, him=.62, date=.36, college=.62)[PAGE] * (1 if big else .6); x = (t - h + d * .42) / d
            if 0 < x < 1: out = max(out, 4 * a * x * (1 - x))
        return out
    def swing(self, t):
        """The line taken across the road, in metres."""
        k = 1 - ease((t - self.crash + .5) / .5); return (.45 if PAGE == 'date' else .7) * math.sin(self.clock.phase(max(t, 0)) * math.pi / 4 + self.seed) * k
    def since(self, t):
        q = [h for h in self.hits + [self.crash] if h <= t]; return t - q[-1] if q else 9.0

    # ------------------------------------------------------------ who rides
    def rider(self, t, out):
        p = self.place; un = self.g.unit; u = self.u(t); x = self.swing(t); dx = self.swing(t + .03) - self.swing(t - .03); lean = -dx * 5.5; up = self.lift(t); down = t >= self.crash; d = t - self.crash; since = self.since(t); ph = self.clock.phase(max(t, 0)); V = p.at(u, x, up) @ R('x', p.pitch(u) + min(up, .5) * .28 * (1 if since < .2 else .5)) @ R('y', -dx * 3.2)
        put = lambda name, M, c, m=0: out.setdefault(un[name], []).append((M, c, m)); body = lambda rows: [put(*q) for q in rows]; got = [(k, q) for k, (_, q) in enumerate(self.say) if q]
        def loot(places, scale):
            for j, (k, q) in enumerate(got):
                h = self.hits[k]
                if t < h - .02: continue
                a = min((t - h + .02) / .42, 1.0); tgt = places[j % len(places)]; M = V @ T(*tgt)
                if a < 1: s0 = (self.words[k].base @ T((-1) ** j * 1.0, .9, 0))[:3, 3]; e1 = M[:3, 3]; w = ease(a); q3 = s0 * (1 - w) + e1 * w; q3[1] += 2.0 * 4 * w * (1 - w) * .5; M = T(*q3) @ R('y', a * 7) @ R('x', a * 6.283)
                elif down and PAGE != 'date': b = self.bits[j]; M = V @ T(tgt[0] + b[0] * d * 1.5, max(tgt[1] + (3.6 + b[1]) * d - 4.9 * d * d, -.1 if PAGE != 'her' else tgt[1]), tgt[2] - (1.5 + b[2]) * min(d, .9)) @ R('x', min(d, .9) * (5 + 3 * b[3]))
                if q == 'flag' and t > self.punch: scale = max(.01, 1 - (t - self.punch) * 4)            # he's tall: they are gone
                out.setdefault(self.things[q], []).append((M @ S(scale * (1 + .12 * math.exp(-6 * ((ph) % 1)))), (1, 1, 1), None))
        if PAGE == 'him':
            flip = 0.0
            for k, h in enumerate(self.hits):
                if k % 2 == 0 and h - .20 < t < h + .24: flip = ease((t - h + .20) / .40) * 2 * math.pi * (1 if k % 4 == 0 else -1)
            if not down:
                B = V @ T(0, .12, 0) @ R('z', lean * .5); out.setdefault(self.deckm, []).append((B @ T(0, up * -.10, 0) @ R('z', flip), (1, 1, 1), None)); wheels(put, B @ T(0, up * -.10, 0) @ R('z', flip)); tuck = min(up, 1.0); crouch = .16 + .10 * math.sin(ph * math.pi) ** 2 + .22 * math.exp(-since * 7); P = V @ T(0, .20, 0) @ R('z', lean) @ R('y', -math.pi / 2); w = math.sin(ph * math.pi)
                hy = .74 - crouch + tuck * .30; fy = tuck * .34 + (.10 if flip else 0)
                body(self.me.pose(P, (0, hy, .02), (.05, hy + .42, -.10), (.10, hy + .80, -.14), ((-.62, hy + .52 + .16 * w + tuck * .35, -.12), (.62, hy + .48 - .16 * w + tuck * .35, -.10)), ((-.30, fy, 0), (.30, fy, 0)), t, look_=-1.05))
            else:
                b = p.lie(u + .5 + 1.6 * (1 - math.exp(-d * 2)), 1.0 + d * .7) @ T(0, .14 + max(0, 1.1 * math.sin(min(d * 4, math.pi))), 0) @ R('y', d * 3 * math.exp(-d)) @ R('z', min(d * 9, 6.283 * 1)); out.setdefault(self.deckm, []).append((b, (1, 1, 1), None)); wheels(put, b); f = ease(d / .42); P = p.lie(u, x) @ T(0, .15 + 1.0 * math.sin(min(d / .42, 1) * math.pi) * .8 + .02, 0) @ R('x', -math.pi / 2 * f - (1 - f) * 0) @ T(0, -.5 * f, 0); tw = math.sin(t * 7) * .04 * (1 - ease(d / 2)); leg = .34 * ease((d - .9) / .3) * (.5 + .5 * math.sin(ph * math.pi * 2))
                H0 = P @ T(.03, 1.62, .30)
                for k in range(5): a = t * 5 + k * 1.257; put('ball', H0 @ T(.36 * math.cos(a), .36 * math.sin(a), .05) @ S(.055 + .02 * math.sin(a * 2)), H_('#ffd84a'), GLOW)                 # seeing stars
                body(self.me.pose(P, (0, .55, 0), (0, .98, .02), (.03, 1.37, .02 - .06 * f), ((-.62, 1.32 + tw, -.02), (.66, 1.22 - tw, -.02)), ((-.24, -.12, 0), (.30, -.08 + leg * .3, leg)), t, look_=.9, tilt=.1))
                if 'phone' in self.s['punch']: self.girl(p.at(self.uend + 2.3, -1.75, 0) @ R('y', math.pi + .35), t, body, put)
        elif PAGE == 'her':
            C = V @ T(0, 0, -1.05) @ R('x', .10 * math.exp(-since * 6) * (1 if not down else .5)); cart(put, C, u * 3); spots = [(-.17, .56, -.28), (.17, .56, .05), (-.15, .58, .28), (.16, .80, -.25), (-.14, .86, .02), (.12, .98, .2), (0, 1.1, -.1)]; loot([(a, b, c - 1.05) for a, b, c in spots], 1.05)
            k = math.sin(ph * math.pi); kick = max(0, k) * (0 if down else 1); hy = .86 + .03 * abs(k); body(self.me.pose(V @ R('z', lean * .6), (0, hy, .28), (0, hy + .40, .14 - .12 * math.exp(-since * 5)), (0, hy + .79, .12), ((-.24, 1.02, -.36), (.24, 1.02, -.36)), ((-.13, .22, .14), (.13, .22 - .17 * kick, .14 + .75 * kick)), t, wind=1.0 if not down else .3, tilt=-.35 * ease(d / .4) if down else .08 * k))
            if down: self.tears(V @ T(0, hy + .8, .1), d, put)
        elif PAGE == 'date':
            sk = math.sin(min(max(d, 0) * 5, math.pi)) * .10 if down else 0; C = V @ R('x', -.05 * math.exp(-since * 6) + sk) @ R('z', lean * .35) @ T(0, .03 * abs(math.sin(ph * math.pi)), 0); out.setdefault(self.car, []).append((C, (1, 1, 1), None)); kk = math.sin(ph * math.pi); body(self.me.pose(C, (-.32, .80, .36), (-.32 + .04 * kk, 1.20, .38), (-.32 + .07 * kk, 1.60, .32), ((-.45, 1.16, -.36), (-.18, 1.16, -.36) if not (down and t > self.punch) else (.12, 1.95 + .1 * math.sin(t * 14), .1)), ((-.42, .62, -.45), (-.22, .62, -.45)), t, look_=.12 * kk)); loot([(.34, .92, .30), (.60, .92, .05), (.10, .92, 1.1), (-.40, .92, 1.15), (.52, .92, 1.15), (.34, .92, -.15)], .95)
        else:
            B = V @ T(0, .17, 0) @ R('z', lean * .7)
            if not down:
                out.setdefault(self.tray, []).append((B, (1, 1, 1), None)); arm = .5 + .5 * math.sin(ph * math.pi) if up < .3 else 1.0; body(self.me.pose(B, (0, .22, .22), (0, .60, .30 + .10 * math.exp(-since * 5)), (0, .98, .27), ((-.55 - .1 * arm, .72 + .55 * arm, .12), (.55 + .1 * arm, .72 + .55 * arm, .12)), ((-.20, .10 + .2 * min(up, 1), -.58), (.20, .10 + .2 * min(up, 1), -.58)), t)); loot([(-.33, .05, -.20), (.33, .05, .05), (-.34, .05, .22), (.33, .05, .42), (-.30, .28, .45), (.32, .3, -.2)], .85)
            else:
                f = ease(d / .16); P = p.at(self.uend + .55, x) @ T(0, 1.75 + .5 * (1 - f), 0) @ R('x', -2.75 * f); w = [math.sin(t * 13 + q) * .22 * (1 if d < 2.2 else .4) for q in (0, 2.4)]; body(self.me.pose(P, (0, .72, 0), (0, 1.15, 0), (0, 1.5, 0), ((-.4, 1.5, -.2), (.4, 1.5, -.2)), ((-.22, .02 + w[0] * .5, w[0]), (.22, .02 + w[1] * .5, w[1])), t)); a = min(d, 1.6); out.setdefault(self.tray, []).append((p.at(self.uend - .4 + a * .1, x + 1.9 * a ** .5) @ T(0, .2 + max(0, 3.4 * a - 3.6 * a * a), 0) @ R('z', -a * 5 if a < .95 else -4.75 + 0) @ R('y', a * 3), (1, 1, 1), None)); loot([(-.33, .4, -.20), (.33, .4, .05), (-.34, .4, .22), (.33, .4, .42), (0, .4, 0)], .85)
        return V

    def girl(self, M, t, body, put):
        """Sitting on a wall with her phone, thumbs going, never looking up."""
        w = math.sin(t * 16) * .012; put('box', M @ T(0, .23, .12) @ S(1.5, .46, .5), H_('#cfc6bb')); body(self.other.pose(M, (0, .56, .05), (0, .98, .0), (0, 1.36, -.04), ((-.09, .98 + w, -.36), (.09, .98 - w, -.36)), ((-.13, .02, -.42), (.15, .02, -.36 + .05 * math.sin(t * 5))), t, tilt=-.42)); put('box', M @ T(0, 1.03, -.40) @ R('x', .5) @ S(.13, .24, .02), H_('#22222c'), GLOSS); put('box', M @ T(0, 1.03, -.385) @ R('x', .5) @ S(.11, .21, .012), H_('#bfe6ff'), GLOW)
    def tears(self, M, d, put):
        """Two fountains, as in a cartoon."""
        b_ = self.bits
        for k in range(64):
            s = 1 if k % 2 else -1; q = (d * 1.6 + k / 64) % 1; 
            if q > d * 1.6: continue
            j = b_[k % 90]; x, y, z = s * (.12 + (1.4 + .35 * j[0]) * q), .05 + (1.6 + .3 * j[1]) * q - 3.5 * q * q, -.15 + .3 * j[2] * q; put('ball', M @ T(x, y, z) @ S(.05 + .02 * q, .07, .05), H_('#4db4ff'), GLOSS)

    # ------------------------------------------------------------ the end of the road
    def finale(self, t, out):
        p = self.place; un = self.g.unit; d = t - self.crash; put = lambda name, M, c, m=0: out.setdefault(un[name], []).append((M, c, m)); b = self.bits; g = self.uend
        if PAGE == 'her' and self.u(t) > g - 40:
            cols = [H_('#e8483f'), H_('#ffffff'), H_('#ffce3a')]
            for j, (row, i) in enumerate(self.tins):
                x, y = (i - (8 - row) / 2) * .50, .56 * row; q = b[j % 90]; M = p.at(g + 2.35, x, y)
                if d > 0:
                    e = max(d - .012 * j * 0, 0); vx, vy, vz = x * 2.6 + q[0] * 1.8, 4.2 + 2.6 * q[1] + row * .5, 5.4 + 3 * q[2]; yy = y + vy * e - 5.2 * e * e; land = (vy + math.sqrt(vy * vy + 20.8 * max(y, 0))) / 10.4; e2 = min(e, land + .35 * max(0, e - land)); M = p.at(g + 2.35 + vz * e2 * .8, x + vx * e2, max(yy, .16)) @ R('x', q[3] * 9 * e2 + 1.57 * min(e, 1)) @ R('z', q[4] * 5 * e2) @ T(0, -.25, 0)
                put('tube', M @ S(.235, .54, .235), cols[(i + row) % 3], GLOSS); put('tube', M @ T(0, .53, 0) @ S(.21, .03, .21), H_('#d5d9e0'), GLOSS)
        if PAGE == 'college':
            for x, z, r in ((0, .9, 1.25), (-1.35, 1.1, 1.0), (1.4, 1.2, 1.05), (-2.5, 1.5, .8), (2.6, 1.6, .85), (.5, .1, .75), (-.7, .2, .7)): put('ball', p.at(g + .5 + z, x) @ S(r, r * (.95 if d < 0 else .86), r), (1, 1, 1), SNOW)
        if PAGE == 'date' and self.u(t) > g - 60:
            M = p.at(g + 6.6); put('box', M @ T(0, 6, -3) @ S(13, 12, 6), H_('#4a2f4f')); put('box', M @ T(0, .1, .7) @ S(3.0, .24, 1.4), H_('#8d8796')); on = ease((t - self.crash + .25) / .12)
            for x in (-4.6, -2.9, 2.9, 4.6):
                for y in (2.0, 5.2, 8.4): put('box', M @ T(x, y, .02) @ S(1.1, 1.7, .10), H_('#241c38')); put('box', M @ T(x, y, .05) @ S(.95, 1.55, .10), H_('#ffc070') if (x * 7 + y) % 3 > 1.2 else H_('#1a1730'), GLOW if (x * 7 + y) % 3 > 1.2 else GLOSS)
            put('box', M @ T(0, 1.42, .02) @ S(1.75, 2.75, .16), H_('#e9dfd6')); put('box', M @ T(0, 1.36, .07) @ S(1.4, 2.45, .12), tuple(np.array(H_('#ffcf8a')) * (.25 + .75 * on)), GLOW if on > .5 else 0)
            if on > .3: w = math.sin(t * 11) * .14; [put(*q) for q in self.other.pose(M @ T(0, .24, .42) @ R('y', math.pi), (0, .78, 0), (0, 1.20, 0), (0, 1.60, 0), ((-.52, 1.78, -.1 + w * .3), (.30, .78, -.05)) if True else None, ((-.12, 0, 0), (.12, 0, 0)), t, tilt=.05)]
        if d < 0: return
        if PAGE == 'date' and t > self.punch:
            for k in range(26):                                                       # hearts out of the chimney of the car, so to speak
                q = b[k]; a = ((t - self.punch) * (.35 + .12 * q[3]) + (q[4] + 1) / 2) % 1; 
                if a > (t - self.punch) * .6: continue
                M = p.at(g + 2.6 + q[1] * 1.6, q[0] * 2.6 + .2 * math.sin(t * 3 + k), .5 + 3.0 * a) @ R('y', t * 2 + k) @ S(.24 * math.sin(math.pi * min(a * 1.2 + .1, 1)) + .02); c = H_(['#ff2f6e', '#ff7aa8', '#ffb02e'][k % 3])
                out.setdefault(self.heart, []).append((M, c, None))
        col = dict(college=(1, 1, 1), him=H_('#d8c6b4'), her=H_('#ffd166'), date=None)[PAGE]
        if col and d < 1.5:                                                             # what the crash throws up
            for k in range(70 if PAGE == 'college' else 34):
                q = b[k]; vy = 3.4 + 2.6 * q[1]; y = .3 + vy * d * (1.35 if PAGE == 'college' else .8) - 4.9 * d * d
                if y < 0: continue
                put('ball', p.at(g + .5 + q[2] * 2.2 * d, q[0] * (1 + 4.2 * d), y) @ S((.15 if PAGE == 'college' else .07) * (1.2 + q[3] * .6) * (1 - d / 1.6)), col if PAGE != 'her' else [H_('#ffd166'), H_('#ff5a5f'), H_('#5ec8a5'), H_('#6aa9ff')][k % 4], SNOW if PAGE == 'college' else 0)

    def rain(self, t, out):
        """What was said comes down again round whoever said it, letter by letter, until the last frame."""
        p, d = self.place, t - self.crash
        if d < .1: return
        say = [(c, ink) for w in self.words for c, _, _, ink in w.items]; r = random.Random(self.seed + 9); up = p.grav < 0
        for k in range(30):
            c, ink = r.choice(say); s = r.choice((-1, 1)); x, u, z = s * r.uniform(2.3, 3.7), self.uend + r.uniform(-1.6, 4.2), r.uniform(.42, .62); t0 = .1 + k * (self.end - self.crash - .3) / 30; a, b, w = r.uniform(-4, 4), r.uniform(-5, 5), r.uniform(0, 6); e = d - t0
            if e < 0: continue
            if up: M = p.at(u, x + .25 * math.sin(e * 2 + w), .2 + 2.1 * e) @ R('y', a * .4 * e + w) @ R('z', .3 * math.sin(e * 3 + w))
            else:
                h, f = 7.5, math.sqrt(2 * 7.5 / 14); y = h - 7 * e * e if e < f else max(0.0, 3.4 * (e - f) - 7 * (e - f) ** 2); q = min(e, f + .48); M = p.at(u, x + s * .8 * max(0, q - f), y + .10 * (1 - min(e / f, 1)) + p.thick * z * .5) @ R('y', w + a * .2 * q) @ R('x', -math.pi / 2 + b * max(0, f + .48 - e)) @ T(0, -.35 * z, 0)
            out.setdefault(p.letter(c), []).append((M @ S(z), ink, None))

    def debris(self, t, out):
        """Crumbs, sparks, chips or glitter thrown up at every hit."""
        p = self.place; bl = self.g.unit['ball'] if PAGE != 'her' else self.g.unit['box']; pal = dict(her=['#ffd166', '#ff5a5f', '#6aa9ff', '#ffffff'], him=['#f0d9a8', '#e8483f', '#2f8fd0'], date=['#ffffff', '#ff8ab0', '#8fe8ff'], college=['#c98a3f', '#f0c070', '#ffffff'])[PAGE]; mat = GLOW if PAGE == 'date' else FOIL if PAGE == 'her' else 0
        for k, w in enumerate(self.words):
            d = t - w.hit
            if not 0 <= d < .85: continue
            for j in range(46):
                q = self.bits[(j + 17 * k) % 90]; y = .8 + q[1] * .7 + (3.2 + 2.4 * q[2]) * d - 4.9 * d * d * (.4 if PAGE == 'her' else 1)
                if y > 0: out.setdefault(bl, []).append((p.at(w.u + (5 + 3 * q[3]) * d, q[0] * (1.6 + 4.6 * d), y) @ R('x', d * 11 * q[4]) @ R('z', d * 9 * q[5]) @ S((.05 + .03 * q[5]) * (1.25 - d)), H_(pal[j % len(pal)]), mat))

    # ------------------------------------------------------------ the camera
    def camera(self, t):
        p = self.place; u = self.u(t); d = t - self.crash; back, high = dict(her=(5.2, 3.0), him=(4.9, 2.9), date=(6.3, 3.3), college=(5.0, 2.9))[PAGE]; ph = self.clock.phase(max(t, 0)); a = ease(d / 1.0) if d > 0 else 0.0
        side = 1.15 * math.sin(ph * math.pi / 8 + self.seed * 2.1) * (1 - a); since = self.since(t); k = math.exp(-since * 9) * (1.7 if d >= 0 else 1); sh = k * .11; eye = p.at(u - back, side, high + .45 * math.sin(ph * math.pi / 6) * (1 - a) + sh * math.sin(t * 71))[:3, 3]; at = p.at(u + 4.6, side * .1 + sh * math.cos(t * 83), 1.25 + dict(her=.1, him=.2, date=.2, college=.2)[PAGE])[:3, 3]
        if a > 0:                                                                     # the punch: round to one side and in, still moving on the last frame
            q = d / max(self.end - self.crash, 1); a0, a1 = dict(her=(-.10, -.36), him=(-.50, .02), date=(.06, .30), college=(.10, .38))[PAGE]; ang = a0 + (a1 - a0) * ease(q * .9 + .05); r = dict(her=9.6, him=9.2, date=12.6, college=9.6)[PAGE] - 1.5 * q; M = p.at(self.last.u)
            e2 = (M @ [r * math.sin(ang), (3.0 if PAGE == 'date' else 2.2) + 1.0 * (1 - q) + p.slope * r, r * math.cos(ang), 1])[:3]; at2 = (M @ [0, self.last.up + self.last.high - .20 * 2 * r * math.tan(math.radians(31.5)), 0, 1])[:3]; eye = eye * (1 - a) + e2 * a; at = at * (1 - a) + at2 * a      # the words' top edge stands just under the meter
        roll = .045 * math.sin(ph * math.pi / 4 + self.seed) * (1 - a * .6) + k * .02 * math.sin(t * 60); return dict(eye=eye, at=at, fov=math.radians(63 + 3.0 * k + 2 * math.sin(ph * math.pi / 8) * (1 - a)), roll=roll)

    # ------------------------------------------------------------ the meter
    def meter(self, im, t):
        vals = self.s['values']; k = sum(h <= t for h in self.hits); k = len(vals) - 1 if t >= self.punch else k; when = 0 if k == 0 else self.punch if k == len(vals) - 1 else self.hits[k - 1]; q = t - when if k else 9; key = (k,)
        if key not in self.hud:
            board, num, lab = (H_(c) for c in HUD[PAGE]); f = lambda z: ImageFont.truetype(os.path.join(REPO, 'fonts', 'Poppins-Bold.ttf'), z); fl, fv = f(46), f(112); px = lambda c, a=255: tuple(int(v * 255) for v in c) + (a,); wd = int(max([fl.getlength(self.s['gauge'])] + [fv.getlength(v) for v in vals])) + 110; s = Image.new('RGBA', (wd + 24, 262), (0, 0, 0, 0)); g = ImageDraw.Draw(s)
            g.rounded_rectangle((14, 18, wd + 10, 246), 54, fill=(0, 0, 0, 60)); g.rounded_rectangle((8, 8, wd + 8, 236), 54, fill=px(board, 246)); g.text((wd / 2 + 8, 62), self.s['gauge'], font=fl, fill=px(lab, 215), anchor='mm'); g.text((wd / 2 + 8, 158), vals[k], font=fv, fill=px(num), anchor='mm'); self.hud[key] = np.asarray(s)
        s = self.hud[key]; changed = k == 0 or vals[k] != vals[k - 1]; z = 1 + (.22 * math.exp(-q * 8) * math.cos(q * 22) if changed else 0) + .015 * math.exp(-5 * (self.clock.phase(max(t, 0)) % 1)); h, w = s.shape[:2]; A = cv2.warpAffine(s, np.float32([[z, 0, W / 2 - w / 2 * z], [0, z, 392 - h / 2 * z]]), (W, 640), flags=cv2.INTER_LINEAR); a = A[..., 3:].astype(np.float32) / 255; im[:640] = (im[:640] * (1 - a) + A[..., :3] * a).astype(np.uint8); return im

    # ------------------------------------------------------------ a frame
    def frame(self, i):
        t = i / FPS; p = self.place; u = self.u(t); out = {}; p.visible(u, out); p.live(u, t, 0, out); self.rider(t, out); self.finale(t, out); self.debris(t, out); self.rain(t, out); lamp, col, pw = np.array(p.at(u + 6, 0, 2)[:3, 3]), '#ffffff', 0.0
        for w in self.words + [self.last]:
            if w.born - .1 <= t and (t < w.hit + 1.9):
                for c, M, ink in w.rows(t): out.setdefault(p.letter(c), []).append((M, ink, None))
        cur = next((w for w in self.words + [self.last] if t < w.hit), self.last)
        if PAGE == 'date': lamp, col, pw = cur.base[:3, 3] + [0, 1.6, 1.2], p.inks[cur.k % len(p.inks)], (1.2 if cur is self.last else 4.0) * min(1, max(0, (t - cur.born) * 4))
        b = math.exp(-5 * (self.clock.phase(max(t, 0)) % 1)); env = dict(p.env, **p.LOOKS[self.look]); C = p.at(u + 1, self.swing(t), .7); env.update(t=t, beat=b, focus=p.at(u + 5)[:3, 3], lamp=lamp, lampc=col, lampp=pw, floor=0.0, reach=15.0)
        if PAGE == 'date': env.update(car=tuple(C[:3, 3]), card=tuple(-C[:3, 2] + [0, -.10, 0]), head=1.6)
        im = self.g.draw(out, self.camera(t), env, mirror=p.mirror); im = im if im.shape[1] == W else cv2.resize(im, (W, H)); im = bloom(im, p.blooms, .72 if PAGE == 'date' else .86)
        return self.meter(im if p.tone == 1 else cv2.LUT(im, p.lut), t)

    def record(self): return dict(K.record(), plan=dict(caption=self.captions, page=PAGE, t0=self.t0, t1=self.t1, hit=round(self.crash, 3)))

    def render(self, out):
        self.build()
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; cols = min(len(fs), 6); rows = -(-len(fs) // cols); sheet = Image.new('RGB', (360 * cols, 640 * rows))
            for j, f in enumerate(fs): sheet.paste(Image.fromarray(self.frame(f)).resize((360, 640), Image.LANCZOS), (360 * (j % cols), 640 * (j // cols)))
            sheet.save(out); print('sheet', out, self.record()['knobs'], [round(h * FPS) for h in self.hits], round(self.crash * FPS), round(self.punch * FPS), self.n, 'frames'); return
        tmp, aud = out[:-4] + '.part.mp4', out[:-4] + '.m4a'
        q = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'), '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): q.stdin.write(self.frame(i).tobytes())
        q.stdin.close()
        if q.wait(): sys.exit('encode failed')
        audio.audio_clip(self.slug, self.t0, self.t1, aud); r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out]); os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        with open(out[:-4] + '.json', 'w') as fh: json.dump(self.record(), fh)
        print('done', out, K.record()['knobs'], '%.1f s' % (self.n / FPS))


# ------------------------------------------------------------------ what they ride
def deck():
    """A board 1.25 m long (it has to read on a phone), tips turned up, grip on top."""
    a = np.linspace(0, 2 * np.pi, 41)[:-1]; ring = np.stack([.17 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8, .66 * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .55], 1); v = WD.pack_letter(*L.solid([ring], .045, .008, 0, 0)); x, y, z = v[:, 0].copy(), v[:, 1].copy(), v[:, 2].copy(); nx, ny, nz = v[:, 3].copy(), v[:, 4].copy(), v[:, 5].copy()
    kick = np.maximum(np.abs(y) - .44, 0) * .55; v[:, 0], v[:, 1], v[:, 2] = x, z + kick, -y; v[:, 3], v[:, 4], v[:, 5] = nx, nz, -ny; top = nz > .5; v[:, 8:11] = np.where(top[:, None], hexc('#2b2b31'), hexc('#ff5a3c')); return v
def wheels(put, B):
    for z in (-.36, .36):
        put('tube', B @ between((-.15, -.07, z), (.15, -.07, z), .022), hexc('#c9ccd4'), GLOSS)
        for s in (-1, 1): put('tube', B @ between((s * .12, -.075, z), (s * .19, -.075, z), .055), hexc('#fff3c4'), GLOSS)
def tray():
    a = np.linspace(0, 2 * np.pi, 49)[:-1]; f = lambda rx, rz: np.stack([rx * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .45, rz * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .45], 1); out = []
    base = WD.pack_letter(*L.solid([f(.50, .70)], .04, .01, 0, 0)); rim = WD.pack_letter(*L.solid([f(.56, .76), f(.49, .69)], .10, .03, 0, 0))
    for v, y, c in ((base, 0, '#ff8a1f'), (rim, .035, '#ffa23f')): q = moved(v, T(0, y, 0) @ R('x', -math.pi / 2), hexc(c), GLOSS); out.append(q)
    return out
def cart(put, C, roll):
    c, red = hexc('#cfd5de'), hexc('#ff4f6b'); a = lambda p, q, r=.013, k=c: put('tube', C @ between(p, q, r), k, GLOSS); lo, hi = lambda x, z: (x * .24, .52, z * .40), lambda x, z: (x * .34, 1.0, z * .54)
    for y, w, l in ((.52, .24, .40), (.68, .273, .447), (.84, .307, .493), (1.0, .34, .54)):
        q = [(-w, y, -l), (w, y, -l), (w, y, l), (-w, y, l)]; [a(q[k], q[(k + 1) % 4], .02 if y == 1.0 else .012) for k in range(4)]
    for k in range(6): z = -1 + .4 * k; [a(lo(s, z), hi(s, z)) for s in (-1, 1)]; a(lo(-1, z), lo(1, z), .009)
    for k in range(4): x = -.6 + .4 * k; [a(lo(x, s), hi(x, s)) for s in (-1, 1)]
    for s in (-1, 1): a((s * .24, .52, .40), (s * .25, .17, .46), .018); a((s * .25, .17, .46), (s * .22, .17, -.46), .02); a((s * .24, .52, -.40), (s * .22, .17, -.46), .018); a(hi(s, 1), (s * .33, 1.06, .70), .018)
    a((-.36, 1.06, .70), (.36, 1.06, .70), .032, red)
    for x in (-.24, .24):
        for z in (-.46, .46): put('tube', C @ T(x, .08, z) @ R('x', roll) @ between((-.03, 0, 0), (.03, 0, 0), .085), hexc('#2a2a33'), 0)


def run(page):
    global PAGE
    PAGE = page; w = os.environ.get('CQ_WINDOW'); a, b = (float(x) for x in w.split(',')) if w else (20.0, 34.0)
    Video(sys.argv[1], int(sys.argv[2]), a, b).render(sys.argv[3])
