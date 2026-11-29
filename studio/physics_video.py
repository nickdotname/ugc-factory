#!/usr/bin/env python3
"""The physics-sims account (@physics.bounce.lab): a ball under gravity where every collision lands on a hit from the song.

    python studio/physics_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/physics_video.py SONG_DIR SEED OUT.png --frames 0,60,300      (a contact sheet instead of a video)

The nightly job's renderer for the "physics" style (studio/nightly.py). The hits come from the song's Ableton project
(MIDI notes and arranged audio attacks, studio/als_hits.py + project_sync.py, each confirmed in the stems), and the
flight between two hits is solved backwards from them: a parabola under one gravity that leaves one wall and arrives at
the next exactly in the frame the hit is heard in. Of all the places on the wall it could arrive at, the solver takes
the one whose launch looks most like a true reflection of the arrival (`solve`), so what you see is a ball falling and
bouncing, and what you hear is the song.

Two scenes (the `scene` knob), each opening on a question the video answers:
  rings   a ball inside 3-7 rotating rings, each with a gap. On chosen strong hits it reaches the gap exactly as the
          gap comes round, the ring shatters, and it is out into the next. Frame 0: "will it escape?" and the rings
          left (counted from the sim). The last ring goes near the end, the ball falls free: "escaped after N bounces".
  circle  one big arena, and something builds every bounce (the `rule` knob):
            grow      the ball gets bigger every bounce until on the last hit it fills the arena
            lines     every bounce leaves a line from where it hit to the ball: a web that thickens to the end
            multiply  the ball splits in two at fixed points (1, 2, 4 ... 32), every ball landing on every hit
Retired 2026-11-24: square (the two posts were the account's worst: 132 views, one skipped by 85%) and pendulum (its
bobs never touched a hit: the motion was not the song). Palette, trail, hit source and the opening line are knobs.
Every number on screen is counted from the simulation. Text stays inside x 96-930, y 260-1500 (Instagram's UI).
"""
import bisect, json, math, os, random, subprocess, sys
import numpy as np, cv2, soundfile as sf
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
SKIP = 3          # exit code for "this stretch makes no video": studio/nightly.py skips it instead of failing the night
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import polish as _polish

W, H = 1080, 1920
# 60 fps: half the timing error of 30 (a collision lands within 8 ms of its hit) and smoother flight; Reels keep 60
FPS = int(os.environ.get('CQ_FPS', 60)); audio.FPS = FPS
CX, CY = W / 2, 885.0          # the arena's centre: its top clears the question, its bottom the counter
A = 450.0                      # the arena's radius (the circle scene and the outermost ring)
WALL = 9                       # wall thickness: a ball touches the wall's inner edge, A - WALL/2
G = 2600.0                     # gravity, px/s^2 (a fall across the arena takes ~0.6 s, about a beat)
TOP, BOTTOM, LEFT, RIGHT = 260, 1500, 96, 930    # where text may go: clear of Instagram's own buttons and captions
PALETTES = {'neon': [(255, 60, 200), (60, 200, 255), (255, 220, 60), (120, 255, 140), (180, 110, 255)],
            'sunset': [(255, 120, 80), (255, 190, 90), (255, 90, 140), (200, 80, 200), (255, 230, 160)],
            'ice': [(120, 220, 255), (180, 240, 255), (90, 140, 255), (200, 200, 255), (60, 255, 230)],
            'mono': [(255, 255, 255), (200, 200, 210), (160, 160, 175), (230, 230, 240), (120, 120, 140)],
            'rainbow': [(255, 70, 70), (255, 170, 50), (250, 240, 70), (70, 230, 110), (70, 160, 255), (170, 90, 255)]}


def font(size, path=None):
    for p in ([path] if path else []) + [os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), os.path.join(REPO, 'fonts', 'Poppins-Bold.ttf')]:
        if p and os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def thin(hits, n, gap):
    """At most one hit per `gap` frames, keeping the strongest of any that crowd together (not the first: the first
    of a flam or a hat-then-kick is the weaker one)."""
    out = []
    for f, st in sorted(hits, key=lambda h: -h[1]):
        if 0 < f < n and all(abs(f - g) >= gap for g, _ in out): out.append((f, st))
    return sorted(f for f, _ in out)


# ---------------------------------------------------------------- the simulation
class Seg:
    """One free flight: from frame f at (x, y) with velocity (vx, vy) under gravity g, until the next contact."""
    __slots__ = ('f', 'x', 'y', 'vx', 'vy', 'g')

    def __init__(self, f, x, y, vx, vy, g): self.f, self.x, self.y, self.vx, self.vy, self.g = f, x, y, vx, vy, g

    def at(self, i):
        dt = (i - self.f) / FPS
        return self.x + self.vx * dt, self.y + self.vy * dt + 0.5 * self.g * dt * dt

    def vel(self, i):
        dt = (i - self.f) / FPS
        return self.vx, self.vy + self.g * dt


def solve(hits, reach, rng, p, f, vin=None, k0=0, k1=None, passes=(), gap_ok=None):
    """Flights through contacts k0..k1-1, each touching its wall exactly at its hit's frame.

    hits: the frames; reach(k): how far from the centre the ball's centre is when it touches wall k; p, f: where the
    ball is and at which frame; vin: its velocity there if it has just hit a wall (else None); passes: contacts where
    it goes through (a ring's gap) instead of bouncing; gap_ok(angles, k): where contact k may land.
    For each flight, 144 places on the wall are tried: the parabola that gets there in time must stay inside, and of
    those, the launch closest to a mirror reflection of the arrival (and to its speed) wins, with a little chance so
    no two videos trace the same path. Gravity is halved for a flight only when no parabola under it fits (a long wait
    between two hits), down to a straight line, which always fits a circle.
    -> segments (one per flight), the velocity at the last contact"""
    k1 = len(hits) if k1 is None else k1
    segs = []; ang = np.linspace(0, 2 * math.pi, 144, endpoint=False)
    s = np.linspace(0.06, 0.94, 12)[:, None]
    for k in range(k0, k1):
        T = max(1, hits[k] - f) / FPS; R = reach(k)
        R0 = math.hypot(p[0] - CX, p[1] - CY) if vin is not None else R
        lim = R + max(0.0, R0 - R) * (1 - s) + 0.5                     # a growing ball: the wall comes in during the flight
        a = ang + rng.uniform(0, 2 * math.pi / 144); cx, cy = CX + R * np.cos(a), CY + R * np.sin(a)
        allowed = gap_ok(a, k) if gap_ok else np.ones(len(a), bool)
        for g in (G, G / 2, G / 4, G / 8, 0.0):
            vx = (cx - p[0]) / T; vy = (cy - p[1]) / T - 0.5 * g * T
            X = p[0] + vx * s * T; Y = p[1] + vy * s * T + 0.5 * g * (s * T) ** 2
            ok = allowed & (np.hypot(X - CX, Y - CY) <= lim).all(axis=0)
            if ok.any(): break
        if not ok.any(): ok = allowed if allowed.any() else np.ones(len(a), bool)
        spd = np.hypot(vx, vy) + 1e-6
        if vin is not None:
            nx, ny = p[0] - CX, p[1] - CY; nn = math.hypot(nx, ny) or 1.0; nx, ny = nx / nn, ny / nn
            ix, iy = vin
            if (k - 1) not in passes:                                   # a bounce: the mirror of the arrival
                d = ix * nx + iy * ny; ix, iy = ix - 2 * d * nx, iy - 2 * d * ny
            isp = math.hypot(ix, iy) + 1e-6
            dang = np.arccos(np.clip((vx * ix + vy * iy) / (spd * isp), -1, 1))
            dspd = np.abs(np.log(spd / isp))
        else:
            dang = np.zeros(len(a)); dspd = np.abs(np.log(spd / (1.6 * R + 200)))
        chord = np.hypot(cx - p[0], cy - p[1]) / (2 * R)
        score = dang + 0.45 * dspd + 4 * np.clip(0.5 - chord, 0, None) + np.array([rng.random() for _ in a]) * 0.18
        score[~ok] = np.inf
        j = int(np.argmin(score))
        segs.append(Seg(f, p[0], p[1], float(vx[j]), float(vy[j]), g))
        vin = (float(vx[j]), float(vy[j] + g * T)); p = (float(cx[j]), float(cy[j])); f = hits[k]
    return segs, p, f, vin


def bounce_after(p, f, vin, through=False):
    """The flight after the last contact: a true reflection (or straight on, through a gap) under full gravity."""
    ix, iy = vin
    if not through:
        nx, ny = p[0] - CX, p[1] - CY; nn = math.hypot(nx, ny) or 1.0; nx, ny = nx / nn, ny / nn
        d = ix * nx + iy * ny; ix, iy = ix - 2 * d * nx, iy - 2 * d * ny
    return Seg(f, p[0], p[1], ix, iy, G)


class Path:
    """A ball's whole flight: segments sorted by start frame."""

    def __init__(self, segs, born=0):
        self.segs = segs; self.fs = [s.f for s in segs]; self.born = born

    def seg(self, i): return self.segs[max(0, bisect.bisect_right(self.fs, i) - 1)]

    def at(self, i): return self.seg(i).at(i)


# ---------------------------------------------------------------- the video
class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        r = random.Random(seed); self.r = r
        self.scene = K.pick('scene', ['rings', 'circle'], r, weights=[5, 4])
        # what the ball follows: the kick and snare most of the time (the groove you feel), sometimes the kick alone or
        # the lead line. Not the bass: a held bass note has no attack you can see a ball hit.
        self.source = K.pick('hits', ['drums', 'kick', 'melody'], r, weights=[0.6, 0.2, 0.2])
        self.pal_name = K.pick('palette', sorted(PALETTES), r)
        self.pal = [np.array(c, np.float32) for c in PALETTES[self.pal_name]]
        self.trail = K.pick('trail', ['long', 'short', 'ribbon'], r)
        # ask = the scene's question in frame 0; song = that every bounce is from the song; none = the picture alone
        self.hook = K.pick('hook', ['ask', 'song', 'none'], r, weights=[3, 1, 1])
        self.rule = K.pick('rule', ['grow', 'lines', 'multiply'], r) if self.scene == 'circle' else None
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']; self.spb = a['spb']
        P = audio.project(self.slug, t0, t1)
        if P is None: sys.exit('no project hits for %s: run studio/als_hits.py on its Ableton project, then studio/project_sync.py' % self.slug)
        self.split_loop(P, t0, t1)
        to_f = lambda x: int(round(x * FPS))                      # the frame the hit is heard in
        gap = int(round(0.2 * FPS))                               # a ball needs a fifth of a second to cross: no flams
        drums = P['kick'] + P['snare']
        if len(thin([(to_f(x), st) for x, st in drums], n, gap)) < 8: drums = sorted(drums + P['hats'] + P['drums'])   # a sparse kit: its hats too
        pick = {'drums': drums, 'kick': P['kick'] or drums, 'melody': P['lead']}[self.source]
        hits = [(to_f(x), st) for x, st in pick]
        if len(thin(hits, n, gap)) < 8:                           # that part is quiet here: the drums instead
            hits = [(to_f(x), st) for x, st in drums]; self.source = 'drums'
        kicks = set(to_f(x) for x, _ in P['kick'])
        self.strength = {}
        for f, st in hits: self.strength[f] = max(st + (0.5 if any(abs(f - q) <= 1 for q in kicks) else 0.0), self.strength.get(f, 0.0))
        self.hits = [int(h) for h in thin(hits, n, gap)]
        self.flash = audio.hits(np.array(self.hits), n, 9.0)
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.title = song.get('title', self.slug)
        self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        sans = next((p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/Library/Fonts/Arial Unicode.ttf') if os.path.exists(p)), None)
        self.f_small = ImageFont.truetype(sans, 28) if sans else font(28)
        self.trail_img = np.zeros((H, W, 3), np.float32)
        self.bg = self.background()
        self.prev = {}
        getattr(self, 'setup_' + self.scene)()

    def split_loop(self, P, t0, t1):
        """A kit bounced as one audio loop comes out of the project as untyped 'drums' hits: every kick, snare, hat and
        ghost note alike, so a ball following them bounces on the hats too and stops feeling like the groove. Each is
        sorted into kick, snare or hat by where its energy sits in the drum stem (beat.drum_kinds)."""
        if not P['drums']: return
        song = json.load(open(os.path.join(audio.SONGS, self.slug, 'song.json'))); off = float(song.get('stems_start_sec') or 0)
        f = os.path.join(audio.SONGS, self.slug, 'stems', 'Drums.ogg')
        if not os.path.exists(f): return
        y, sr = audio.read(f, t0 - off, t1 - off)
        role = {'kick': 'kick', 'snare': 'snare', 'hat': 'hats'}
        for (t, st), k in zip(P['drums'], audio.drum_kinds(y, sr, [t for t, _ in P['drums']])): P[role[k]].append((t, st))
        for k in ('kick', 'snare', 'hats'): P[k].sort()
        P['drums'] = []

    def background(self):
        """Near black, lit a little from the arena's middle in the palette's first colour, darker to the corners."""
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        d = np.hypot(xx - CX, (yy - CY) * 0.9) / 900.0
        glow = np.clip(1 - d, 0, 1) ** 2
        base = np.array([6, 5, 10], np.float32)
        return base + glow[..., None] * (self.pal[0] * 0.035 + 3)

    # ---------------------------------------------------------------- scenes
    def lead_in(self, R):
        """Where the ball is in frame 0: already falling, somewhere in the upper half of its arena."""
        q = self.r.uniform(-2.4, -0.7); d = self.r.uniform(0.25, 0.55) * R
        return (CX + d * math.cos(q), CY + d * math.sin(q))

    def setup_circle(self):
        N = len(self.hits); self.R0 = 26.0 if self.rule != 'multiply' else 22.0
        if self.rule == 'grow':                                  # on the last hit it fills the arena
            self.radii = [self.R0 + (A - WALL / 2 - 10 - self.R0) * (j / max(1, N - 1)) ** 1.6 for j in range(N)]
        else: self.radii = [self.R0] * N
        reach = lambda k: A - WALL / 2 - self.radii[min(k, N - 1)]
        # one more wall just after the video ends, so the flight after the last hit stays in the arena (it is never
        # seen landing); a full-grown ball just sits there
        ext = self.hits + [max(self.n + 1, self.hits[-1] + int(np.median(np.diff(self.hits))) if N > 1 else self.n + 1)]
        tail = lambda segs, p, f, vin: segs + [Seg(f, p[0], p[1], 0.0, 0.0, 0.0)] if self.rule == 'grow' else segs
        segs, p, f, vin = solve(ext if self.rule != 'grow' else self.hits, reach, random.Random(self.r.random()), self.lead_in(reach(0)), 0)
        self.paths = [Path(tail(segs, p, f, vin))]
        self.contacts = [(h, self.paths[0].segs[k + 1].x, self.paths[0].segs[k + 1].y) for k, h in enumerate(self.hits)]
        self.cf = list(self.hits); self.splits = []
        if self.rule == 'multiply' and N > 5:
            stages = 5 if N >= 30 else 4 if N >= 18 else 3
            for m in range(1, stages + 1):
                at = max(1, min(N - 2, int(round(N * m / (stages + 1.5)))))
                self.splits.append(self.hits[at])
                for parent in list(self.paths):
                    s0 = parent.seg(self.hits[at]); px, py = s0.x, s0.y               # where the parent bounces on that hit
                    prev = parent.seg(self.hits[at] - 1); vx, vy = prev.vel(self.hits[at])
                    rot = self.r.choice([-1, 1]) * self.r.uniform(0.5, 1.1)          # the copy leaves at its own angle
                    vx, vy = vx * math.cos(rot) - vy * math.sin(rot), vx * math.sin(rot) + vy * math.cos(rot)
                    own, p2, f2, v2 = solve(ext, reach, random.Random(self.r.random()), (px, py), self.hits[at], (vx, vy), k0=at + 1)
                    self.paths.append(Path(own, born=self.hits[at]))

    def setup_rings(self):
        N = len(self.hits); dur = self.n / FPS; self.R0 = 19.0
        nr = int(np.clip(round(dur / 2.3), 3, 7))
        while nr > 2 and N < 2 * nr + 1: nr -= 1
        self.rings = [float(x) for x in np.linspace(150, A, nr)]
        # the escapes: strong hits spread through the video, a little closer together towards the end, the last one
        # near the end so the payoff lands before the loop. At least one bounce inside every ring first.
        esc, last = [], -1
        for j in range(nr):
            tgt = 0.13 * self.n + (self.n - 0.9 * FPS - 0.13 * self.n) * (j / max(1, nr - 1)) ** 0.9   # the last ~0.9 s before the end
            lo, hi = last + 2, N - 1 - 2 * (nr - 1 - j)
            if lo > hi: break
            win = 0.45 * self.n / nr
            cand = [k for k in range(lo, hi + 1) if abs(self.hits[k] - tgt) < win] or [min(range(lo, hi + 1), key=lambda k: abs(self.hits[k] - tgt))]
            k = max(cand, key=lambda k: self.strength.get(self.hits[k], 0) - abs(self.hits[k] - tgt) / (2.0 * win))
            esc.append(k); last = k
        self.esc = esc; nr = len(esc)
        self.rings = [float(x) for x in np.linspace(150, A, nr)]
        self.esc_f = [self.hits[k] for k in self.esc]
        self.half = [min(0.5, 2.6 * self.R0 / Rr) for Rr in self.rings]          # the gap: about two and a half balls wide
        self.spin, self.phase = [0.0] * nr, [0.0] * nr
        lvl = lambda k: sum(1 for e in self.esc if e < k)
        reach = lambda k: self.rings[min(lvl(k), nr - 1)] - WALL / 2 - self.R0
        p, f, vin, segs = self.lead_in(reach(0)), 0, None, []
        k = 0; rng = random.Random(self.r.random())
        for j, e in enumerate(self.esc):
            # solve this ring's bounces; its gap is then put where the escape lands, turning at a speed that keeps it
            # away from every bounce before (tried again with other paths until one fits)
            best = None
            for attempt in range(40):
                sub = random.Random(rng.random())
                part, p2, f2, v2 = solve(self.hits, reach, sub, p, f, vin, k0=k, k1=e + 1, passes=set(self.esc))
                ex, ey = p2; ga = math.atan2(ey - CY, ex - CX); te = self.hits[e] / FPS
                inside = [(self.hits[q] / FPS, math.atan2(part[q - k + 1].y - CY, part[q - k + 1].x - CX)) for q in range(k, e)]
                sgn = 1 if j % 2 == 0 else -1
                for w in sorted(np.linspace(0.35, 1.5, 24), key=lambda _: sub.random()):
                    om = sgn * w
                    bad = sum(1 for tq, aq in inside
                              if abs((aq - (ga + om * (tq - te)) + math.pi) % (2 * math.pi) - math.pi) < self.half[j] + 0.18)
                    if bad == 0: best = (part, p2, f2, v2, om, ga - om * te); break
                if best: break
                if attempt == 39: best = (part, p2, f2, v2, sgn * 0.8, ga - sgn * 0.8 * te)
            part, p, f, vin, self.spin[j], self.phase[j] = best
            segs += part; k = e + 1
        self.free = f                                                             # out of the last ring: it falls free
        self.paths = [Path(segs + [bounce_after(p, f, vin, through=True)])]
        self.contacts = [(self.hits[q], s.x, s.y) for q, s in zip(range(len(segs)), self.paths[0].segs[1:])]
        self.cf = [c[0] for c in self.contacts]

    def gap_angle(self, j, i): return self.phase[j] + self.spin[j] * i / FPS

    # ---------------------------------------------------------------- drawing
    def contact_index(self, i): return bisect.bisect_right(self.cf, i) - 1

    def frame(self, i):
        t = i / FPS; fl = float(self.flash[i]) if i < self.n else 0.0
        hitk = sum(1 for h in self.hits if h <= i)
        col = self.pal[hitk % len(self.pal)]
        keep = {'long': 0.93, 'short': 0.80, 'ribbon': 0.965}[self.trail] ** (30.0 / FPS)
        self.trail_img *= keep
        layer = np.zeros((H, W, 3), np.float32)
        def P(x, y): return (int(round(x * 16)), int(round(y * 16)))
        def C(c, k=1.0): return tuple(float(v) * k for v in c)
        kc = self.contact_index(i); last = self.contacts[kc] if kc >= 0 else None
        age = (i - last[0]) / FPS if last else 9.0
        shake = (0.0, 0.0)

        # ---- the walls
        if self.scene == 'circle':
            cv2.circle(layer, P(CX, CY), int(A * 16), C(col, 0.55 + 0.7 * fl), WALL, cv2.LINE_AA, 4)
        else:
            gone = sum(1 for e in self.esc_f if e <= i)
            for j, Rr in enumerate(self.rings):
                if j < gone: continue
                g = self.gap_angle(j, i); hw = self.half[j]
                c = self.pal[j % len(self.pal)] * ((0.55 + 0.7 * fl) if j == gone else 0.42)
                cv2.ellipse(layer, P(CX, CY), (int(Rr * 16), int(Rr * 16)), 0, math.degrees(g + hw), math.degrees(g + 2 * math.pi - hw), C(c), WALL, cv2.LINE_AA, 4)
            for j, e in enumerate(self.esc_f):                                     # the ring the ball got out of, in pieces
                u = (i - e) / FPS
                if 0 <= u < 1.4:
                    if u < 0.25: shake = (math.sin(i * 2.3) * 14 * (1 - u / 0.25), math.cos(i * 1.7) * 10 * (1 - u / 0.25))
                    rr = random.Random(e * 31 + j); Rr = self.rings[j]; g = self.gap_angle(j, e); hw = self.half[j]
                    for q in range(28):
                        a0 = g + hw + (2 * math.pi - 2 * hw) * q / 28; a1 = a0 + (2 * math.pi - 2 * hw) / 28 * 0.8
                        am = (a0 + a1) / 2; sp = rr.uniform(260, 620); spin = rr.uniform(-6, 6)
                        ox = CX + Rr * math.cos(am) + math.cos(am) * sp * u; oy = CY + Rr * math.sin(am) + math.sin(am) * sp * u + 0.5 * G * 0.6 * u * u
                        half = Rr * (a1 - a0) / 2; th = am + math.pi / 2 + spin * u
                        cc = C(self.pal[j % len(self.pal)], max(0.0, 1 - u / 1.4) * 1.3)
                        cv2.line(layer, P(ox - half * math.cos(th), oy - half * math.sin(th)), P(ox + half * math.cos(th), oy + half * math.sin(th)), cc, WALL - 2, cv2.LINE_AA, 4)
                    if u < 0.5:                                                    # and a shock ring
                        cv2.circle(layer, P(CX, CY), int((Rr + 700 * u) * 16), C(self.pal[j % len(self.pal)], 1.2 * (1 - u / 0.5)), 4, cv2.LINE_AA, 4)

        # ---- the balls
        live = [pp for pp in self.paths if i >= pp.born]
        balls = [pp.at(i) for pp in live]
        if self.rule == 'lines':                                                   # every wall it has hit keeps a line to the ball
            x, y = balls[0]
            for j in range(kc + 1):
                h, wx, wy = self.contacts[j]; nx, ny = wx - CX, wy - CY; nn = math.hypot(nx, ny) or 1
                ex, ey = CX + nx / nn * (A - WALL / 2), CY + ny / nn * (A - WALL / 2)
                fresh = max(0.0, 1 - (i - h) / (0.25 * FPS))
                c = self.pal[j % len(self.pal)]
                cv2.line(layer, P(ex, ey), P(x, y), C(c, 0.38 + 0.9 * fresh), 2 + int(2 * fresh), cv2.LINE_AA, 4)
                cv2.circle(layer, P(ex, ey), int(8 * 16), C(c, 0.9), -1, cv2.LINE_AA, 4)

        if age < 0.35 and last:                                                    # the impact: the wall lights up where it was hit
            u = age / 0.35; st = min(1.0, 0.55 + 0.35 * self.strength.get(last[0], 0.6))
            for b, pp in enumerate(live):
                if pp.born > last[0]: continue
                sx, sy = pp.seg(last[0]).x, pp.seg(last[0]).y
                if self.scene == 'rings' and last[0] > self.free: continue
                q = math.atan2(sy - CY, sx - CX); Rw = math.hypot(sx - CX, sy - CY) + self.radius(last[0])
                if len(live) <= 8 and not (self.scene == 'rings' and last[0] in self.esc_f):
                    cv2.ellipse(layer, P(CX, CY), (int(Rw * 16), int(Rw * 16)), 0, math.degrees(q) - 16 * (1 - u), math.degrees(q) + 16 * (1 - u), C((255, 255, 255), 1.1 * (1 - u)), WALL + 3, cv2.LINE_AA, 4)
                wx, wy = CX + Rw * math.cos(q), CY + Rw * math.sin(q)
                cv2.circle(layer, P(wx, wy), int((14 + (130 if len(live) <= 8 else 50) * st * u ** 0.6) * 16), C(col, 1.1 * (1 - u)), max(1, int(5 * (1 - u))), cv2.LINE_AA, 4)
                rr = random.Random(last[0] * 7919 + b); nrm = q + math.pi
                for _ in range(14 if len(live) <= 2 else 4):
                    a = nrm + rr.uniform(-1.2, 1.2); d = rr.uniform(380, 900) * st * age
                    cv2.circle(layer, P(wx + d * math.cos(a), wy + d * math.sin(a) + 0.5 * G * 0.4 * age * age), int(max(1.0, 6 * (1 - u)) * 16), C(col, 1 - u), -1, cv2.LINE_AA, 4)

        cover = None
        small = self.R0 if len(balls) <= 4 else 17 if len(balls) <= 16 else 14
        for b, (pp, (x, y)) in enumerate(zip(live, balls)):
            rad = self.radius(i) if self.rule == 'grow' else small
            bc = self.pal[(b * 2 + (hitk if len(live) == 1 else 0)) % len(self.pal)]
            tw = {'long': 1.5, 'short': 1.7, 'ribbon': 0.55}[self.trail] * min(rad, 60)
            px, py = self.prev.get(b, (x, y))
            if math.hypot(x - px, y - py) < 400:                                   # the trail: one stroke from where it was
                cv2.line(self.trail_img, P(px, py), P(x, y), C(bc, 0.75 if self.trail != 'ribbon' else 1.1), max(2, int(tw)), cv2.LINE_AA, 4)
            self.prev[b] = (x, y)
            if self.rule == 'grow' and rad >= 40:                                  # a big ball is its colour with a bright rim
                cover = (x, y, rad)                                                # and hides the trail under it
                cv2.circle(layer, P(x, y), int(rad * 16), C(col, 0.4 + 0.25 * fl), -1, cv2.LINE_AA, 4)
                cv2.circle(layer, P(x, y), int(rad * 16), (255, 255, 255), 6, cv2.LINE_AA, 4)
            else:
                cv2.circle(layer, P(x, y), int((rad + 5) * 16), C(bc, 1.0), -1, cv2.LINE_AA, 4)
                cv2.circle(layer, P(x, y), int(rad * 16), (255, 255, 255), -1, cv2.LINE_AA, 4)

        tr = self.trail_img
        if cover:
            m = np.ones((H, W), np.float32); cv2.circle(m, (int(round(cover[0] * 16)), int(round(cover[1] * 16))), int(cover[2] * 16), 0.0, -1, cv2.LINE_AA, 4)
            tr = tr * m[..., None]
        lit = tr + layer
        sm = cv2.resize(lit, (W // 4, H // 4), interpolation=cv2.INTER_AREA)       # bloom, worked out at a quarter size
        bloom = cv2.GaussianBlur(sm, (0, 0), 2.0) * 0.6 + cv2.GaussianBlur(sm, (0, 0), 7) * (0.5 + 0.4 * fl)
        img = self.bg + lit + cv2.resize(bloom, (W, H), interpolation=cv2.INTER_LINEAR)
        if shake != (0.0, 0.0): img = np.roll(img, (int(shake[1]), int(shake[0])), axis=(0, 1))
        img = np.clip(img, 0, 255).astype(np.uint8)
        im = Image.fromarray(img); self.text(ImageDraw.Draw(im), i, t, hitk, live, kc)
        return np.asarray(im)

    def radius(self, i):
        """The ball's radius at frame i (grow: from the size it had at its last wall towards the size at the next)."""
        if self.rule != 'grow': return self.R0
        kc = self.contact_index(i)
        if kc >= len(self.radii) - 1: return self.radii[-1]
        r0, h0 = (self.radii[kc], self.cf[kc]) if kc >= 0 else (self.R0, 0)
        r1, h1 = self.radii[kc + 1], self.cf[kc + 1]
        return r0 + (r1 - r0) * min(1.0, max(0.0, (i - h0) / max(1, h1 - h0)))

    # ---------------------------------------------------------------- words (all counted from the sim)
    def fit(self, d, s, size, maxw=RIGHT - LEFT):
        f = font(size)
        while size > 30 and max(d.textlength(line, font=f) for line in s.split('\n')) > maxw: size -= 2; f = font(size)
        return f

    def text(self, d, i, t, hitk, live, kc):
        ask = {'rings': 'will it escape?', 'grow': 'will it fill\nthe circle?', 'lines': 'every bounce\nleaves a line',
               'multiply': 'how many balls\nby the last hit?'}[self.rule or self.scene]
        song = 'every bounce is a hit\nfrom "%s"' % self.title
        top = {'ask': ask, 'song': song, 'none': None}[self.hook]
        ink, edge = (255, 255, 255), (8, 6, 12)
        if top and t < 3.2:
            f = self.fit(d, top, 62)
            d.multiline_text((W / 2, TOP + 8), top, font=f, fill=ink, anchor='ma', align='center', spacing=12, stroke_width=4, stroke_fill=edge)
        elif self.hook == 'ask' and self.scene == 'rings' and t < 6.5:
            f = self.fit(d, song.replace('\n', ' '), 34)
            d.text((W / 2, TOP + 20), song.replace('\n', ' '), font=f, fill=(225, 225, 235), anchor='ma', stroke_width=3, stroke_fill=edge)
        # the counter under the arena
        sub = None
        if self.scene == 'rings':
            left = sum(1 for e in self.esc_f if e > i)
            if left == 0: main = 'escaped'; sub = 'after %d bounces' % (sum(1 for h in self.hits if h <= self.free) - len(self.esc_f))
            elif left == 1: main = 'last ring'
            else: main = '%d rings left' % left
        elif self.rule == 'lines': main = '%d line%s' % (kc + 1, '' if kc == 0 else 's')
        elif self.rule == 'multiply': main = '%d ball%s' % (len(live), '' if len(live) == 1 else 's')
        else:
            main = '%d bounce%s' % (hitk, '' if hitk == 1 else 's')
            if kc >= 0: sub = 'ball %.1f× its first size' % (self.radius(i) / self.R0)
        f = self.fit(d, main, 64)
        d.text((W / 2, 1360), main, font=f, fill=(240, 240, 248), anchor='ma', stroke_width=3, stroke_fill=edge)
        if sub: d.text((W / 2, 1430), sub, font=self.fit(d, sub, 38), fill=(215, 215, 228), anchor='ma', stroke_width=3, stroke_fill=edge)
        d.text((W / 2, 1476 if sub else 1440), self.credit, font=self.f_small, fill=(185, 185, 200), anchor='ma')

    # ---------------------------------------------------------------- output
    def preroll(self):
        """The trail the ball left in the frames before frame 0, so the first frame already shows it in flight."""
        for i in range(-12, 0):
            for b, pp in enumerate(self.paths[:1]):
                x, y = pp.segs[0].at(i)
                if math.hypot(x - CX, y - CY) > A - 40: self.prev.pop(b, None); continue
                px, py = self.prev.get(b, (x, y)); self.trail_img *= {'long': 0.93, 'short': 0.80, 'ribbon': 0.965}[self.trail] ** (30.0 / FPS)
                tw = {'long': 1.5, 'short': 1.7, 'ribbon': 0.55}[self.trail] * self.R0
                cv2.line(self.trail_img, (int(px * 16), int(py * 16)), (int(x * 16), int(y * 16)), tuple(float(v) * 0.75 for v in self.pal[0]), max(2, int(tw)), cv2.LINE_AA, 4)
                self.prev[b] = (x, y)

    def render(self, out):
        self.preroll()
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; want = set(fs); ims = []
            full = os.environ.get('CQ_FULL')                                       # also save these frames full size
            for i in range(max(fs) + 1):
                fr = self.frame(i)
                if i in want:
                    ims.append(Image.fromarray(fr).resize((360, 640), Image.LANCZOS))
                    if full: Image.fromarray(fr).save('%s_%d.png' % (full, i))
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], len(self.hits), 'hits'); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        json.dump(K.record(), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


Video.frame = _polish.wrap(Video.frame, 'physics')      # bloom, grain, grade, vignette: studio/polish.py


def song_end(song_dir):
    """Where the song ends, in master seconds (its stems' length past where they start), or None."""
    song = json.load(open(os.path.join(song_dir, 'song.json')))
    stems = os.path.join(song_dir, 'stems', 'Drums.ogg')
    return sf.info(stems).duration + float(song.get('stems_start_sec') or 0) if os.path.exists(stems) else None


def dead_air(hits, n, first=1.2, gap=4.0):
    """Why this stretch would make a dull video, or None: the first collision too late, or a long wait between two."""
    if not hits: return 'no collisions'
    if hits[0] > first * FPS: return 'first collision at %.1f s' % (hits[0] / FPS)
    waits = np.diff([0] + list(hits) + [n])
    if waits.max() > gap * FPS: return 'a %.1f s wait between collisions' % (waits.max() / FPS)
    return None


if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 45.0)
    v = Video(song_dir, seed, t0, t1)
    if v.hits and v.hits[0] > 0.8 * FPS:
        # a section can open with bars of nothing (Prologue's intro): slide the stretch, same length, so the first
        # collision comes in its first second, never past the end of the song
        end = song_end(song_dir); shift = v.hits[0] / FPS - 0.3
        if end: shift = max(0.0, min(shift, end - t1))
        if shift > 0: t0, t1 = t0 + shift, t1 + shift; v = Video(song_dir, seed, t0, t1)
    why = dead_air(v.hits, v.n)
    if why: print('not rendered, the ball would sit still: %s (%s %.1f-%.1f s)' % (why, v.slug, t0, t1)); sys.exit(SKIP)
    v.render(out)
