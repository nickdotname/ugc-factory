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

Three scenes (the `scene` knob), each opening on a question the video answers:
  rings   a ball inside 3-7 rotating rings, each with a gap. On chosen strong hits it reaches the gap exactly as the
          gap comes round, the ring shatters, and it is out into the next. Frame 0: "will it escape?" and the rings
          left (counted from the sim). The last ring goes near the end, the ball falls free: "escaped after N bounces".
  circle  one big arena, and something builds every bounce (the `rule` knob):
            grow      the ball gets bigger every bounce until on the last hit it fills the arena
            lines     every bounce leaves a line from where it hit to the ball: a web that thickens to the end
            multiply  the ball splits in two at fixed points (1, 2, 4 ... 32), every ball landing on every hit
  escape  1,000-1,500 hair-thin gold rings fill the frame like a record's grooves, each with a turning gap; the ball
          starts in the innermost. "1,500 rings. can it escape them all?" Escapes land on hits, every ring the ball
          then crosses breaks where it goes through (sparks, the black eating outward in ragged bites), slowly at
          first and then dozens a beat; the last escape, ~0.9 s before the end, sends it out through all the rest.
          The big count in the middle is the rings not yet broken. The song starts low-passed (~300 Hz, 3 dB down)
          and opens with the rings broken, fully open from the last escape (sweep_lowpass, escape_audio).
          mode zoom (the `mode` knob): 3,000-10,000 rings and a camera that pulls back as the ball breaks out; on
          the big hits it smashes tens to hundreds of rings at once (a shockwave, a punch, a shake, "-347" by the
          ball), and the last escape eats the rest while the whole record shrinks into view (setup_zoom).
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
import credit as _credit
import polish as _polish
import duo as _duo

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
# escape: how many rings, the innermost ring's radius, the widest wall the ball bounces on (the rest go in the last
# burst), and the record's colours from the middle out (gold, amber, umber, dark at the corners)
ESC_COUNTS = (1000, 1250, 1500)
ESC_IN, ESC_END = 80.0, 470.0
GOLD = [(255, 206, 128), (240, 168, 72), (205, 118, 36), (128, 64, 16), (46, 20, 6)]
# the record's colour (gold the most), each middle-out like GOLD, with its lit wall and the ball's glow
RING_PAL = {'gold': (GOLD, (255, 222, 150), (255, 150, 50)),
            'silver': ([(236, 238, 246), (184, 188, 200), (124, 127, 138), (62, 63, 70), (16, 16, 20)], (240, 244, 255), (170, 190, 255)),
            'rose': ([(255, 196, 196), (238, 136, 150), (192, 82, 108), (106, 36, 58), (36, 10, 20)], (255, 214, 220), (255, 110, 140)),
            'teal': ([(176, 242, 232), (84, 204, 198), (32, 142, 148), (12, 72, 80), (4, 24, 30)], (200, 255, 246), (60, 220, 210))}
RING_PAL_W = {'gold': 4, 'silver': 2, 'rose': 1, 'teal': 1}
# groove weight: how wide a ring's line is when the rings are over a pixel apart, and how much grooves differ in sheen
RING_WEIGHT = {'hair': (0.32, 2.2), 'fine': (0.45, 1.6), 'bold': (0.7, 1.1)}
# escape, mode zoom (docs/brain/research/ring-escape.md): many more rings, a camera that keeps the ball's wall about
# the same size on screen and pulls back as it breaks out, and smashes of tens to hundreds of rings on the big hits.
# How many rings, the first wall's radius on screen (the camera starts 1:1), the record's radius on screen once the
# last escape has pulled the camera all the way back, and the polar grid the gaps and breaks are drawn on.
ZOOM_COUNTS = (3000, 5000, 7500, 10000)
ZOOM_IN, ZOOM_FIT = 90.0, 420.0
ZOOM_NA = 1536


_FONTS = {}
def font(size, path=None):
    if (size, path) not in _FONTS: _FONTS[size, path] = _font(size, path)
    return _FONTS[size, path]


def _font(size, path=None):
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


# ---------------------------------------------------------------- escape: when the ball gets out
def last_escape(hits, strength, n):
    """The hit of the last escape: the strongest 0.6-1.6 s before the end (nearest ~0.9 s before it if none is)."""
    nh = len(hits)
    cand = [k for k in range(4, nh) if 0.6 * FPS <= n - hits[k] <= 1.6 * FPS]
    return max(cand, key=lambda k: strength.get(hits[k], 0) - abs(n - 0.9 * FPS - hits[k]) / FPS) if cand else \
        min(range(min(4, nh - 1), nh), key=lambda k: abs(hits[k] - (n - 0.9 * FPS)))


def escape_cadence(hits, kf):
    """The escapes: every 4th hit early, then every 3rd, 2nd and every hit near the end, and the last one, kf."""
    T = hits[kf]; esc, last = [], -1
    for k in range(2, kf):
        u = hits[k] / T
        need = 4 if u < 0.22 else 3 if u < 0.45 else 2 if u < 0.7 else 1
        if k - last >= need: esc.append(k); last = k
    return esc + [kf]


def zoom_plan(hits, strength, n, N, s, rng, r_in=ZOOM_IN):
    """The zoom mode's plan, from the hits alone (testable without a song).

    Escapes come on the classic cadence; on 2-3 of the strongest hits between 25% and 88% of the way to the last
    escape (1.5 s apart at least) the ball SMASHES out instead, and the hit or two after it within 0.8 s smash too
    (a chain: in the burst EQ one long open run). How far each escape gets is set in log radius: an ordinary one a
    little (1 + 0.8u), a smash 12 + 12u times as far, so the count runs a few rings an escape at first, tens later,
    and hundreds in a smash, growing toward the end; the wall before the last escape sits 1/3.6-1/4.4 of the way out
    (in radius): the record's edge stays past the corners until then (the field reads as endless), and the last
    escape takes some three quarters of the rings in one go while the camera pulls back to show the whole record.
    The camera (z, screen px per world px) keeps the ball's wall 250-300 px across on screen once it is that big
    (until then it is 1:1 and the wall grows), lets a smash carry the wall 15-30% further out (up to 455), and never
    pulls the wall in by more than 40 px an escape, never zooms in, and keeps the wall inside 470 px.
    -> dict(esc, kf, chain (the smash escapes), walls (ring index of each wall), Rs (each wall's radius on screen
       while the ball bounces in it), zs (the zoom then))"""
    kf = last_escape(hits, strength, n); T = hits[kf]
    esc = escape_cadence(hits, kf)
    cand = [k for k in range(3, kf - 1) if 0.25 <= hits[k] / T <= 0.88 and hits[kf] - hits[k] >= 0.9 * FPS]
    n_mega = 2 if T < 9 * FPS else 3
    megas = []
    for k in sorted(cand, key=lambda k: -strength.get(hits[k], 0) + 0.3 * rng.random()):
        if len(megas) >= n_mega: break
        if all(abs(hits[k] - hits[m]) >= 1.5 * FPS for m in megas): megas.append(k)
    chain = set()
    for k in megas:
        for c in range(rng.choice([1, 2, 2, 3])):
            q = k + c
            if q >= kf - 1 or hits[q] - hits[k] > 0.8 * FPS: break
            chain.add(q)
    esc = sorted(set(esc) | chain)
    rr_max = r_in + s * (N - 1)
    R_last = rr_max / rng.uniform(3.6, 4.4)
    wts = [(12 + 12 * hits[k] / T) if k in chain else (1 + 0.8 * hits[k] / T) for k in esc[:-1]]
    cum = np.cumsum(wts) / max(1e-9, sum(wts)) if wts else np.zeros(0)
    walls = [0]
    for c in cum:
        Rw = r_in * (R_last / r_in) ** c
        walls.append(int(min(N - 2, max(walls[-1] + 1, round((Rw - r_in) / s)))))
    zs, Rs = [1.0], [r_in]
    for j in range(1, len(walls)):
        R = r_in + s * walls[j]; k = esc[j - 1]; u = hits[k] / T
        tgt = min(455.0, Rs[-1] * rng.uniform(1.15, 1.3)) if k in chain else 90 + (rng.uniform(250, 300) - 90) * min(1.0, u / 0.3)
        hi = min(zs[-1], 470.0 / R)
        z = min(hi, max(tgt / R, min(hi, (Rs[-1] - 40) / R)))
        zs.append(z); Rs.append(R * z)
    return dict(esc=esc, kf=kf, chain=chain, walls=walls, Rs=Rs, zs=zs)


def ring_mips(sheen, levels=12):
    """The rings' sheen averaged over 1, 2, 4 ... 2^(levels-1) neighbours: what a pixel covering that many rings shows."""
    out = [np.asarray(sheen, np.float64)]
    c = np.concatenate([[0], np.cumsum(out[0])]); N = len(out[0])
    for L in range(1, levels):
        w = 2 ** L; lo = np.clip(np.arange(N) - w // 2, 0, N); hi = np.clip(lo + w, 0, N)
        out.append((c[hi] - c[lo]) / np.maximum(1, hi - lo))
    return np.array(out, np.float32)


def ring_profile(r, z, r_in, s, mips, wid, sub=8):
    """How bright the ring field is at screen radii r (px from the centre) with the camera at zoom z: each value the
    average over its pixel's radial footprint (sub samples), so a ring line a fraction of a pixel wide comes out as a
    faint even line, not one that flickers on and off as it moves. Rings s world px apart are s*z apart on screen;
    as that spacing closes to a pixel (2.4 -> 0.9 px) the lines fade into their average (sheen x the share of the
    spacing a line covers), and below it a pixel shows the mean of all the rings it covers (the sheen mip-mapped
    over that many rings), so a field ten rings to the pixel is a smooth texture with no moire."""
    sp = s * z; N = mips.shape[1]
    off = (np.arange(sub) + 0.5) / sub - 0.5
    u = ((np.asarray(r, np.float64)[:, None] + off[None, :]) / z - r_in) / s
    j = np.rint(u); inside = (u > -0.5) & (u < N - 0.5); jj = np.clip(j, 0, N - 1).astype(np.int64)
    L0 = int(np.clip(round(math.log2(1.0 / (sub * sp))), 0, len(mips) - 1)) if sp * sub < 1 else 0
    L1 = int(np.clip(round(math.log2(1.0 / sp)), 0, len(mips) - 1)) if sp < 1 else 0
    raw = (mips[L0][jj] * np.exp(-((u - j) * sp / wid) ** 2) * inside).mean(1)
    mean = (mips[L1][jj] * inside).mean(1) * min(1.0, wid * math.sqrt(math.pi) / sp)
    c = float(np.clip((sp - 0.9) / 1.5, 0, 1)); c = c * c * (3 - 2 * c)
    # sparse hair lines are lifted (a ring 3 px apart reads as bright as the record does when they pack together)
    gain = min(1.0, wid * math.sqrt(math.pi) / sp) ** -0.55
    return (gain * (c * raw + (1 - c) * mean)).astype(np.float32)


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
        self.scene = K.pick('scene', ['rings', 'circle', 'escape'], r, weights=[5, 4, 5])
        # what the ball follows: the kick and snare most of the time (the groove you feel), sometimes the kick alone or
        # the lead line. Not the bass: a held bass note has no attack you can see a ball hit.
        self.source = K.pick('hits', ['drums', 'kick', 'melody'], r, weights=[0.6, 0.2, 0.2])
        self.pal_name = K.pick('palette', sorted(PALETTES), r)
        self.pal = [np.array(c, np.float32) for c in PALETTES[self.pal_name]]
        self.trail = K.pick('trail', ['long', 'short', 'ribbon'], r)
        # ask = the scene's question in frame 0; song = that every bounce is from the song; none = the picture alone
        self.hook = K.pick('hook', ['ask', 'song', 'none'], r, weights=[3, 1, 1])
        self.rule = K.pick('rule', ['grow', 'lines', 'multiply'], r) if self.scene == 'circle' else None
        # the duo (studio/duo.py): the ball is the red one in his Santa hat or the blue one in his elf hat (two balls: one
        # each). Its own dice, so the other knobs come out as before. The ring escape's 9 px ball is too small for a hat.
        self.duo = K.pick('duo', _duo.PICK, random.Random(seed * 7919 + 19), weights=_duo.ODDS)
        if self.scene == 'escape': K.drop('duo'); self.duo = 'none'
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

    # ---------------------------------------------------------------- escape: a thousand-plus hair-thin rings
    def setup_escape(self):
        """The rings, the ball's walls, and when every ring breaks, all from one solved path.

        N rings (1,000-1,500) fill the frame from radius ESC_IN to past the corners, one ESC_S apart (under a pixel at
        1,500: a vinyl groove texture). The ball's wall is always the innermost unbroken ring. Escapes are hits: the
        ball reaches the wall's gap on the hit, passes it, and every ring it then crosses on its way out to the next
        wall breaks as it crosses (each ring's gap is where the ball crosses it, at that moment). The next wall is set
        by a curve that accelerates (R_in + (R_end - R_in)(t/T)^p, p 2.4-2.8), and escapes come every 4 hits early, then 3, 2 and
        every hit at the end, so the count runs a few rings an escape at first and dozens a beat near the end. The last
        escape, on a strong hit ~0.9 s before the end, sends the ball out through all the rings left: the counter is
        0 before the video ends. Every ring's break frame is in self.cross; the counter and the audio filter read it."""
        K.drop('palette'); K.drop('hook')                      # one gold field, and the question always opens it
        self.hook = 'ask'
        r = random.Random(self.r.random())
        # the EQ (a knob: own dice, so the other picks come out the same) and the look (plan.looks, not scored)
        lk = random.Random(r.random())
        self.eq = K.pick('eq', ['progress', 'burst'], random.Random(lk.random()), weights=[1, 1])
        self.ring_pal = lk.choices(sorted(RING_PAL), weights=[RING_PAL_W[k] for k in sorted(RING_PAL)])[0]
        self.ring_weight = lk.choice(sorted(RING_WEIGHT))
        force = json.loads(os.environ.get('CQ_LOOKS') or '{}')                  # for review sheets: CQ_LOOKS='{"ring_palette": "teal"}'
        self.ring_pal = force.get('ring_palette', self.ring_pal); self.ring_weight = force.get('ring_weight', self.ring_weight)
        stops_, self.rim_col, self.glow_col = RING_PAL[self.ring_pal]
        self.pal = [np.array(c, np.float32) for c in (stops_[0], stops_[1], self.rim_col)]
        N = self.N = r.choice(ESC_COUNTS); R0 = self.R0 = 9.0
        R_out = math.hypot(max(CX, W - CX), max(CY, H - CY)) + 3
        s = self.s = (R_out - ESC_IN) / (N - 1)
        rr = self.rr = ESC_IN + s * np.arange(N)
        # the mode (a knob, own dice drawn without touching r, so a classic video comes out as it did before the knob):
        # classic = 1,000-1,500 rings at one scale; zoom = 3,000-10,000 and the camera pulling back on the big breaks
        md = random.Random('mode:%r' % (r.getstate()[1][:4],))
        self.mode = K.pick('mode', ['classic', 'zoom'], md, weights=[1, 1])
        if self.mode == 'zoom': return self.setup_zoom(r)
        hits, nh, n = self.hits, len(self.hits), self.n
        kf = last_escape(hits, self.strength, n)
        T = hits[kf]
        esc = self.esc = escape_cadence(hits, kf); self.kf = kf
        # the walls: ring 0 first, then after each escape the ring the curve says by the next hit
        p_exp = r.uniform(2.4, 2.8); R_end = ESC_END
        walls = [0]
        for e in esc[:-1]:
            Rw = ESC_IN + (R_end - ESC_IN) * (hits[e + 1] / T) ** p_exp
            walls.append(int(min(N - 2, max(walls[-1] + 1, math.ceil((Rw - ESC_IN) / s)))))
        self.walls = walls
        lvl = lambda k: sum(1 for e in esc if e < k)
        reach = lambda k: rr[walls[min(lvl(k), len(walls) - 1)]] - R0 - 1.6
        self.hw = np.minimum(0.5, 1.5 * R0 / rr)                                  # each gap: three ball radii of arc
        # each ring turns at its own speed, close to its neighbours': gaps that lined up for the ball shear into
        # spiral arms afterwards instead of scattering as noise
        knots = np.array([r.uniform(-1.3, 1.3) for _ in range(N // 40 + 2)])
        spin = np.interp(np.arange(N) / 40.0, np.arange(len(knots)), knots) + np.array([r.uniform(-0.03, 0.03) for _ in range(N)])
        p, f, vin, segs, k = self.lead_in(reach(0)), 0, None, [], 0
        rng = random.Random(r.random())
        for j, e in enumerate(esc):
            # this wall's bounces, then its gap put where the escape lands, turning at a speed that keeps it clear of
            # every bounce before (tried with other paths until one fits), as in the rings scene
            w = walls[j]; best = None
            for attempt in range(40):
                sub = random.Random(rng.random())
                part, p2, f2, v2 = solve(hits, reach, sub, p, f, vin, k0=k, k1=e + 1, passes=set(esc))
                ga = math.atan2(p2[1] - CY, p2[0] - CX); te = hits[e] / FPS
                inside = [(hits[q] / FPS, math.atan2(part[q - k + 1].y - CY, part[q - k + 1].x - CX)) for q in range(k, e)]
                sgn = 1 if spin[w] > 0 else -1
                for om in sorted(np.linspace(0.3, 1.5, 25), key=lambda _: sub.random()):
                    bad = sum(1 for tq, aq in inside if abs((aq - (ga + sgn * om * (tq - te)) + math.pi) % (2 * math.pi) - math.pi) < self.hw[w] + 0.18)
                    if bad == 0: best = (part, p2, f2, v2, sgn * om); break
                if best: break
                if attempt == 39: best = (part, p2, f2, v2, spin[w])
            part, p, f, vin, spin[w] = best
            segs += part; k = e + 1
        # out through everything left: straight on through the gap, fast enough to clear the far corner in time
        last_seg = bounce_after(p, f, vin, through=True)
        for _ in range(16):
            ts = np.arange(f, n - 0.12 * FPS, 0.25)
            x, y = last_seg.at(ts) if len(ts) else (np.array([p[0]]), np.array([p[1]]))
            if len(ts) and np.hypot(x - CX, y - CY).max() + R0 + 1 >= R_out: break
            last_seg = Seg(f, p[0], p[1], last_seg.vx * 1.25, last_seg.vy * 1.25, G)
        self.free = f
        self.paths = [Path(segs + [last_seg])]
        bounce_k = [q for q in range(kf + 1) if q not in set(esc)]
        self.bounces_f = [hits[q] for q in bounce_k]
        self.contacts = [(hits[q], self.paths[0].segs[q + 1].x, self.paths[0].segs[q + 1].y) for q in range(kf + 1)]
        # when each ring breaks, and where on it: the wall on its escape hit, the rings beyond it as the ball's leading
        # edge reaches them (never later than the next hit: by then the ball is at the next wall)
        cross = np.zeros(N); ang = np.zeros(N); cap = np.zeros(N)
        ends = walls[1:] + [N]
        for j, e in enumerate(esc):
            a, b = walls[j], ends[j]
            nxt = hits[e + 1] if e < kf else n - 2
            ts = np.arange(hits[e], nxt + 1e-6, 0.1)
            P = self.paths[0]
            xy = np.array([P.at(t) for t in ts]); rad = np.maximum.accumulate(np.hypot(xy[:, 0] - CX, xy[:, 1] - CY))
            at = np.searchsorted(rad + R0 + 1, rr[a:b])
            at = np.minimum(at, len(ts) - 1); at[0] = 0                       # the wall itself goes on the hit
            cross[a:b] = np.minimum(ts[at], nxt); ang[a:b] = np.arctan2(xy[at, 1] - CY, xy[at, 0] - CX)
            cap[a:b] = np.maximum(0.0, nxt - ts[at]) if e < kf else np.maximum(0.0, n - 2 - ts[at])
        cross = np.maximum.accumulate(cross)                                    # in ring order (float steps aside)
        self.cross, self.cross_ang = cross, ang
        self.spin_r = spin; self.phase_r = ang - spin * cross / FPS
        # the filter opens with the rings: fully open from the last escape (the drop hits clean)
        broken = np.searchsorted(cross, np.arange(n + 1), side='right')
        self.opened = np.clip(broken / max(1, int(np.searchsorted(cross, T, side='right'))), 0, 1)
        if self.eq == 'burst': self.opened = self.burst_curve()
        self.build_field(r, cap)

    def escape_runs(self):
        """When the ball is breaking through, in frames: from each escape hit until it lands on the next wall,
        consecutive ones merged (and any closed spell under 0.35 s between two), each held open at least 0.5 s;
        the last runs from the last escape to the end."""
        hits, n = self.hits, self.n
        iv = [(hits[e], hits[e + 1] if e < self.kf else n) for e in self.esc]
        runs = []
        for a, b in iv:
            if runs and a - runs[-1][1] < 0.35 * FPS: runs[-1][1] = max(runs[-1][1], b)
            else: runs.append([a, b])
        return [(a, n if b >= n else max(b, a + 0.5 * FPS)) for a, b in runs]

    def burst_curve(self):
        """The burst EQ: shut (filter at its floor) while the ball is bouncing inside a ring, opening in ~0.12 s
        when a run of escapes starts and closing over ~0.25 s when the next ring stops it; open to the end from the
        last escape. Per frame, 0..1, fed to sweep_lowpass like the progress curve."""
        n = self.n; tgt = np.zeros(n + 1)
        for a, b in self.escape_runs(): tgt[int(a):int(math.ceil(b)) + 1] = 1.0
        up, down = 1.0 / (0.12 * FPS), 1.0 / (0.25 * FPS)
        o = np.zeros(n + 1)
        for i in range(1, n + 1):
            o[i] = min(tgt[i], o[i - 1] + up) if tgt[i] > o[i - 1] else max(tgt[i], o[i - 1] - down)
        return o

    # ---------------------------------------------------------------- escape, mode zoom
    def setup_zoom(self, r):
        """3,000-10,000 rings and a camera that pulls back (zoom_plan). The ball lives on screen (its size, gravity
        and walls are screen px; the camera only moves while it is breaking out, so a bounce is the same parabola as
        in classic); the rings live in the world, ring m at ZOOM_IN + m*s, drawn at that times the zoom.
        Ordinary escapes break the rings the ball crosses, as classic, while the camera eases back over the run. A
        smash (and the last escape) is a shockwave from the gap on the hit: the break front runs out through every
        ring to the next wall in 0.2-0.5 s, evenly in log radius, while the camera holds the front 1.12x past where
        the next wall will sit and then settles (the punch), so the field visibly shrinks and more rings come in from
        the edge; the last one pulls back until the whole record is ZOOM_FIT across and eats it to the edge."""
        hits, n = self.hits, self.n; R0 = self.R0 = 9.0
        N = self.N = r.choice(ZOOM_COUNTS); s = self.s = r.uniform(1.8, 2.8)
        rr = self.rr = ZOOM_IN + s * np.arange(N)
        pl = zoom_plan(hits, self.strength, n, N, s, random.Random(r.random()))
        esc, kf, walls, Rs, zs, chain = pl['esc'], pl['kf'], pl['walls'], pl['Rs'], pl['zs'], pl['chain']
        self.esc, self.kf, self.walls, self.chain, self.Rs, self.zs = esc, kf, walls, chain, Rs, zs
        T = hits[kf]
        lvl = lambda k: sum(1 for e in esc if e < k)
        reach = lambda k: Rs[min(lvl(k), len(Rs) - 1)] - R0 - 1.6
        knots = np.array([r.uniform(-1.3, 1.3) for _ in range(N // 40 + 2)])
        spin = np.interp(np.arange(N) / 40.0, np.arange(len(knots)), knots) + np.array([r.uniform(-0.03, 0.03) for _ in range(N)])
        p, f, vin, segs, k = self.lead_in(reach(0)), 0, None, [], 0
        rng = random.Random(r.random())
        for j, e in enumerate(esc):
            w = walls[j]; best = None; hw = min(0.5, 1.5 * R0 / Rs[j])
            for attempt in range(40):
                sub = random.Random(rng.random())
                part, p2, f2, v2 = solve(hits, reach, sub, p, f, vin, k0=k, k1=e + 1, passes=set(esc))
                ga = math.atan2(p2[1] - CY, p2[0] - CX); te = hits[e] / FPS
                inside = [(hits[q] / FPS, math.atan2(part[q - k + 1].y - CY, part[q - k + 1].x - CX)) for q in range(k, e)]
                sgn = 1 if spin[w] > 0 else -1
                for om in sorted(np.linspace(0.3, 1.5, 25), key=lambda _: sub.random()):
                    bad = sum(1 for tq, aq in inside if abs((aq - (ga + sgn * om * (tq - te)) + math.pi) % (2 * math.pi) - math.pi) < hw + 0.18)
                    if bad == 0: best = (part, p2, f2, v2, sgn * om); break
                if best: break
                if attempt == 39: best = (part, p2, f2, v2, spin[w])
            part, p, f, vin, spin[w] = best
            segs += part; k = e + 1
        # out through everything left, fast enough to be clear of the whole record (ZOOM_FIT on screen) in time
        last_seg = bounce_after(p, f, vin, through=True)
        for _ in range(16):
            ts = np.arange(f, n - 0.12 * FPS, 0.25)
            x, y = last_seg.at(ts) if len(ts) else (np.array([p[0]]), np.array([p[1]]))
            if len(ts) and np.hypot(x - CX, y - CY).max() >= ZOOM_FIT + 3 * R0: break
            last_seg = Seg(f, p[0], p[1], last_seg.vx * 1.25, last_seg.vy * 1.25, G)
        self.free = f
        self.paths = [Path(segs + [last_seg])]; P = self.paths[0]
        bounce_k = [q for q in range(kf + 1) if q not in set(esc)]
        self.bounces_f = [hits[q] for q in bounce_k]
        self.contacts = [(hits[q], P.segs[q + 1].x, P.segs[q + 1].y) for q in range(kf + 1)]
        # the camera, frame by frame, and when (and where) every ring breaks
        zf = np.ones(n + 2); cross = np.zeros(N); ang = np.zeros(N); cap = np.zeros(N)
        ends = walls[1:] + [N]; self.smash = []                            # (hit, front done, settle done)
        z_fin = min(zs[-1], ZOOM_FIT / rr[-1])
        for j, e in enumerate(esc):
            a, b, h = walls[j], ends[j], hits[e]; final = e == kf
            nxt = hits[e + 1] if not final else n - 2
            z0 = zs[j]; z1 = z_fin if final else zs[j + 1]; Rs1 = ZOOM_FIT if final else Rs[j + 1]
            zf[h:] = z1
            ex, ey = P.at(h); ga = math.atan2(ey - CY, ex - CX)
            if final or e in chain:
                dur = min(0.5 * FPS, 0.75 * (n - h)) if final else min(0.24 * FPS, 0.55 * (nxt - h))
                settle = 0.0 if final else min(0.3 * FPS, nxt - h - dur)
                punch = 1.0 if final else 1.12
                lo = rr[a]; hi = max(rr[b - 1], lo + s)
                fr = np.arange(h, int(h + dur) + 1)
                u = np.clip((fr - h) / dur, 0, 1)
                S = Rs[j] + (Rs1 * punch - Rs[j]) * (1 - (1 - u) ** 2)
                zf[fr] = np.minimum(z0, S / (lo * (hi / lo) ** u))
                ze = zf[fr[-1]]
                if settle > 1:
                    fs = np.arange(fr[-1] + 1, int(h + dur + settle) + 1); q = np.clip((fs - fr[-1]) / settle, 0, 1)
                    zf[fs] = ze * (z1 / ze) ** (q * q * (3 - 2 * q))
                cross[a:b] = h + dur * np.clip(np.log(rr[a:b] / lo) / math.log(hi / lo), 0, 1)
                ang[a:b] = ga
                self.smash.append((h, h + dur, h + dur + settle))
            else:
                fr = np.arange(h, nxt + 1); q = np.clip((fr - h) / max(1, nxt - h), 0, 1)
                zf[fr] = z0 * (z1 / z0) ** (q * q * (3 - 2 * q))
                ts = np.arange(h, nxt + 1e-6, 0.1)
                xy = np.array([P.at(t) for t in ts]); zt = np.interp(ts, np.arange(len(zf)), zf)
                wr = np.maximum.accumulate((np.hypot(xy[:, 0] - CX, xy[:, 1] - CY) + R0 + 1) / zt)
                at = np.minimum(np.searchsorted(wr, rr[a:b]), len(ts) - 1); at[0] = 0
                cross[a:b] = np.minimum(ts[at], nxt); ang[a:b] = np.arctan2(xy[at, 1] - CY, xy[at, 0] - CX)
            cap[a:b] = np.maximum(0.0, nxt - cross[a:b])
        cross = np.maximum.accumulate(cross)
        self.zf = zf; self.cross, self.cross_ang = cross, ang
        zx = np.interp(cross, np.arange(len(zf)), zf)
        self.hw = np.minimum(0.5, 1.5 * R0 / np.maximum(1.0, rr * zx))        # each gap three ball radii on screen when it breaks
        self.spin_r = spin; self.phase_r = ang - spin * cross / FPS
        broken = np.searchsorted(cross, np.arange(n + 1), side='right')
        self.opened = np.clip(broken / max(1, int(np.searchsorted(cross, T, side='right'))), 0, 1)
        if self.eq == 'burst': self.opened = self.burst_curve()
        # the streaks: each run of smashes back to back, and the count before it (the "-347" by the ball)
        self.streaks = []
        for h, d1, d2 in self.smash:
            if self.streaks and h <= self.streaks[-1][1] + 0.1 * FPS: self.streaks[-1][1] = d2
            else: self.streaks.append([h, max(d1, d2), int(np.searchsorted(cross, h - 0.5, side='right'))])
        self.build_zoom_field(r, cap)

    def build_zoom_field(self, r, cap):
        """What does not change from frame to frame: every pixel's radius and angle (the maps from the polar grid the
        breaks and gaps are drawn on), its colour (the record's light: gold in the middle to umber at the corners, by
        screen radius), each ring's sheen and its mip-maps, and the noise the breaks eat round the rings with."""
        N = self.N
        wid, con = RING_WEIGHT[self.ring_weight]; self.wid = wid
        sheen = 0.22 + 0.78 * np.array([r.random() for _ in range(N)]) ** con
        sheen *= 1 + 0.2 * np.sin(np.arange(N) * 0.045 + r.uniform(0, 6))
        sheen *= 1 + 0.07 * np.sin(np.arange(N) * 0.0061 + r.uniform(0, 6))    # wider bands that read once zoomed out
        self.mips = ring_mips(sheen)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx, dy = xx - CX, yy - CY; rad = np.hypot(dx, dy); th = np.arctan2(dy, dx)
        Rc = math.hypot(max(CX, W - CX), max(CY, H - CY))
        self.Nr = int(Rc) + 3; self.Np = 4 * self.Nr
        q = np.clip(rad / Rc, 0, 1)
        stops = np.array([0, 0.2, 0.45, 0.75, 1.0], np.float32); cols = np.array(RING_PAL[self.ring_pal][0], np.float32)
        col = np.stack([np.interp(q, stops, cols[:, c]) for c in range(3)], -1).astype(np.float32)
        light = 0.8 + 0.35 * np.cos(th - 2.3) ** 4
        self.colL = (col * (0.8 * light)[..., None]).astype(np.float32)
        self.map_ax = ((th + math.pi) / (2 * math.pi) * ZOOM_NA - 0.5).astype(np.float32); self.map_ry = rad.astype(np.float32)
        self.map_px = (rad * 4 - 0.5).astype(np.float32); self.map_py = np.zeros_like(self.map_px)
        self.th_a = ((np.arange(ZOOM_NA) + 0.5) / ZOOM_NA * 2 * math.pi - math.pi).astype(np.float32)
        self.tq_a = (np.arange(ZOOM_NA) * 720 // ZOOM_NA).astype(np.int64)
        grid = np.array([[r.random() for _ in range(40)] for _ in range(N // 30 + 2)], np.float32)
        self.noise = cv2.resize(grid, (720, N), interpolation=cv2.INTER_LINEAR) ** 1.6
        self.span = np.minimum(np.where(self.cross > self.hits[self.kf] - 0.5, 0.45, 0.32) * FPS, cap).astype(np.float32)
        self.maxspan = float(self.span.max()) if N else 0.0
        self.parts = np.zeros((0, 7), np.float32)                                  # world x, y, vx, vy, age, life, gravity
        self.part_col = np.zeros((0, 3), np.float32)
        self.zprev = float(self.zf[0])

    def zoom_mask(self, i, z, broken):
        """The polar grid (1 px rings of screen radius x ZOOM_NA angles): 1 where a ring stands, 0 where it has
        broken (eaten round from where it broke, soft over one frame) or where its gap is, the gap's edges soft over a
        pixel and, when the rings are closer than a pixel, only as dark as the share of the pixel that ring is."""
        Na, Nr, N = ZOOM_NA, self.Nr, self.N; t = i / FPS; sp = self.s * z
        rows = np.arange(Nr, dtype=np.float64)
        u = (rows / z - ZOOM_IN) / self.s; j = np.clip(np.rint(u), 0, N - 1).astype(np.int64)
        ok = (u > -0.5) & (u < N - 0.5)
        cr, spn = self.cross[j], self.span[j]
        M = np.zeros((Nr, Na + 1), np.float32)
        alive = ok & (i < cr); dying = ok & (cr <= i) & (i < cr + spn)
        M[alive] = 1.0
        dy = np.flatnonzero(dying)
        if len(dy):
            jd = j[dy]
            far = np.abs((self.th_a[None, :] - self.cross_ang[jd, None] + math.pi) % (2 * math.pi) - math.pi) / math.pi
            D = cr[dy, None] + spn[dy, None] * (0.45 * far + 0.55 * self.noise[jd][:, self.tq_a])
            M[dy, :Na] = np.clip(D - i, 0, 1)
        wall = self.rr[broken] * z if broken < N else 0.0
        gr = np.flatnonzero((alive | dying) & (rows < wall + 170))
        if len(gr):
            jg = j[gr]; c = self.phase_r[jg] + self.spin_r[jg] * t
            dd = np.abs((self.th_a[None, :] - c[:, None] + math.pi) % (2 * math.pi) - math.pi)
            gm = np.clip((dd - self.hw[jg, None]) * rows[gr, None] + 0.5, 0, 1)
            M[gr, :Na] *= (1 - min(1.0, sp) * (1 - gm)).astype(np.float32)
        M[:, Na] = M[:, 0]
        return M

    def frame_zoom(self, i):
        t = i / FPS; fl = float(self.flash[i]) if i < self.n else 0.0; z = float(self.zf[min(i, len(self.zf) - 1)])
        def P(x, y): return (int(round(x * 16)), int(round(y * 16)))
        broken = int(np.searchsorted(self.cross, i, side='right')); left = self.N - broken
        # ---- the field: the radial profile (antialiased, ring_profile) times the polar mask (breaks and gaps)
        prof = ring_profile((np.arange(self.Np) + 0.5) / 4, z, ZOOM_IN, self.s, self.mips, self.wid)[None, :]
        val = cv2.remap(prof, self.map_px, self.map_py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        val *= cv2.remap(self.zoom_mask(i, z, broken), self.map_ax, self.map_ry, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        lit = self.colL * val[..., None]
        # ---- the trail is on screen: when the camera pulls back it shrinks with the world
        if abs(z / self.zprev - 1) > 1e-4:
            k = z / self.zprev; A2 = np.float32([[k, 0, CX * (1 - k)], [0, k, CY * (1 - k)]])
            self.trail_img = cv2.warpAffine(self.trail_img, A2, (W, H), flags=cv2.INTER_LINEAR)
            self.prev = {b: (CX + (px - CX) * k, CY + (py - CY) * k) for b, (px, py) in self.prev.items()}
        self.zprev = z
        lit += self.trail_img
        # ---- the wall (the innermost ring standing, lit): in a smash it is the shockwave's front, racing out
        smash = any(h <= i <= d1 + 2 for h, d1, _ in self.smash)
        if left > 0:
            wj = broken; Rw = float(self.rr[wj]) * z; g = self.phase_r[wj] + self.spin_r[wj] * t; hw = self.hw[wj]
            if Rw < 1.2 * math.hypot(W, H):
                c = np.array(self.rim_col, np.float32) * min(1.0, 0.7 + 0.6 * fl)
                if smash: cv2.ellipse(lit, P(CX, CY), (int(Rw * 16), int(Rw * 16)), 0, 0, 360, tuple(float(v) * 0.45 for v in c), 9, cv2.LINE_AA, 4)
                cv2.ellipse(lit, P(CX, CY), (int(Rw * 16), int(Rw * 16)), 0, math.degrees(g + hw), math.degrees(g + 2 * math.pi - hw), tuple(float(v) for v in c), 3, cv2.LINE_AA, 4)
        # ---- shattering arcs: sampled where the rings are breaking this frame, flying out in the world's scale
        self.spawn_arcs(i, z)
        flat = lit.reshape(-1, 3)
        if len(self.parts):
            ps = self.parts; dt = 1.0 / FPS
            ps[:, 0] += ps[:, 2] * dt; ps[:, 1] += ps[:, 3] * dt; ps[:, 2] *= 0.985; ps[:, 3] = ps[:, 3] * 0.985 + ps[:, 6] * dt; ps[:, 4] += dt
            keep = ps[:, 4] < ps[:, 5]; self.parts = ps = ps[keep]; self.part_col = self.part_col[keep]
            fade = (1 - ps[:, 4] / ps[:, 5])[:, None] ** 1.5
            for kk in range(6):                                                     # a streak: 50 ms of its flight
                x = CX + z * (ps[:, 0] - ps[:, 2] * 0.01 * kk); y = CY + z * (ps[:, 1] - ps[:, 3] * 0.01 * kk)
                ok = (x >= 0) & (x < W - 1) & (y >= 0) & (y < H - 1)
                np.add.at(flat, y[ok].astype(np.int64) * W + x[ok].astype(np.int64), self.part_col[ok] * fade[ok] * (0.6 - 0.08 * kk))
        # ---- a bounce: the wall flashes where it was hit
        kc = bisect.bisect_right(self.bounces_f, i) - 1
        if kc >= 0 and (i - self.bounces_f[kc]) < 0.3 * FPS:
            h = self.bounces_f[kc]; u = (i - h) / (0.3 * FPS); x, y = self.paths[0].at(h)
            q = math.atan2(y - CY, x - CX); Rw = math.hypot(x - CX, y - CY) + self.R0
            cv2.circle(lit, P(CX + Rw * math.cos(q), CY + Rw * math.sin(q)), int((10 + 60 * u ** 0.6) * 16), (255 * (1 - u), 225 * (1 - u), 160 * (1 - u)), 3, cv2.LINE_AA, 4)
        # ---- the ball's trail and glow
        x, y = self.paths[0].at(i)
        self.trail_img *= {'long': 0.93, 'short': 0.80, 'ribbon': 0.965}[self.trail] ** (30.0 / FPS)
        px0, py0 = self.prev.get(0, (x, y))
        if math.hypot(x - px0, y - py0) < 400:
            cv2.line(self.trail_img, P(px0, py0), P(x, y), tuple(0.9 * float(c) for c in self.glow_col), max(2, int(1.2 * self.R0)), cv2.LINE_AA, 4)
        self.prev[0] = (x, y)
        cv2.circle(lit, P(x, y), int((self.R0 + 9) * 16), tuple(float(c) for c in self.glow_col), -1, cv2.LINE_AA, 4)
        # ---- the shake: a kick on every smash, gone in ~0.35 s
        sx = sy = 0.0
        for h, _, _ in self.smash:
            if 0 <= i - h < 0.4 * FPS:
                a = (12.0 if h == self.hits[self.kf] else 7.0) * math.exp(-(i - h) / (0.1 * FPS))
                rq = np.random.default_rng(i * 31 + 7); sx += a * rq.uniform(-1, 1); sy += a * rq.uniform(-1, 1)
        if abs(sx) + abs(sy) > 0.3:
            lit = cv2.warpAffine(lit, np.float32([[1, 0, sx], [0, 1, sy]]), (W, H), borderMode=cv2.BORDER_REFLECT_101)
        np.clip(lit, 0, 255, out=lit)
        im = Image.fromarray(lit.astype(np.uint8)); d = ImageDraw.Draw(im); self.text_escape(d, t, left, i)
        self.streak_text(d, i, broken, x + sx, y + sy)
        out = np.array(im); self.counter(out, left, i)
        cv2.circle(out, P(x + sx, y + sy), int((self.R0 + 2) * 16), (30, 12, 0), -1, cv2.LINE_AA, 4)
        cv2.circle(out, P(x + sx, y + sy), int(self.R0 * 16), (255, 250, 236), -1, cv2.LINE_AA, 4)
        return out

    def spawn_arcs(self, i, z):
        """New flying pieces: random points on the rings that are breaking, kept where the break reaches them this
        frame (as the mask draws it), each a short arc of its ring flung outward, in world coordinates."""
        if i <= 0 or not self.N: return
        a = int(np.searchsorted(self.cross, i - self.maxspan - 1, side='left')); b = int(np.searchsorted(self.cross, i, side='right'))
        if b <= a: return
        rng = np.random.default_rng(i * 7919 + 13)
        m = 6000
        j = rng.integers(a, b, m); th = rng.uniform(-math.pi, math.pi, m)
        far = np.abs((th - self.cross_ang[j] + math.pi) % (2 * math.pi) - math.pi) / math.pi
        tq = ((th + math.pi) / (2 * math.pi) * 720).astype(np.int64) % 720
        D = self.cross[j] + self.span[j] * (0.45 * far + 0.55 * self.noise[j, tq])
        sel = np.flatnonzero((D > i - 1) & (D <= i))
        # roughly how many points broke this frame, not how many were drawn: more rings breaking, more pieces
        want = int(min(700, 25 + 2.5 * (b - a) * len(sel) / m * 40))
        if len(sel) > want: sel = rng.choice(sel, want, replace=False)
        if not len(sel): return
        j, th = j[sel], th[sel]; R = self.rr[j]
        cx, sy_ = np.cos(th), np.sin(th)
        sp = rng.uniform(60, 520, len(j)) / z; tg = rng.uniform(-280, 280, len(j)) / z
        new = np.stack([R * cx, R * sy_, cx * sp - sy_ * tg, sy_ * sp + cx * tg, np.zeros(len(j)), rng.uniform(0.3, 1.0, len(j)), np.full(len(j), 380.0 / z)], 1).astype(np.float32)
        px = np.clip((CX + z * R * cx).astype(np.int64), 0, W - 1); py = np.clip((CY + z * R * sy_).astype(np.int64), 0, H - 1)
        colr = self.colL[py, px] * self.mips[0][j, None]
        self.parts = np.concatenate([self.parts, new])[-9000:]
        self.part_col = np.concatenate([self.part_col, np.minimum(255, colr * 3.0 + 40)])[-9000:]

    def streak_text(self, d, i, broken, x, y):
        """While the ball smashes out, the rings it has broken in this run by it ("-347"), counted from the sim."""
        for h, end, before in self.streaks:
            if h <= i <= end + 0.5 * FPS:
                k = broken - before
                if k < 2: return
                s = '−{:,}'.format(k); fn = font(58); tw = d.textlength(s, font=fn)
                # beside the ball on its outer side (away from the big count), inside the text box, off the count's band
                ux, uy = x - CX, y - CY; un = math.hypot(ux, uy) or 1.0; ux, uy = ux / un, uy / un
                tx = min(max(x + 75 * ux - tw / 2, LEFT), RIGHT - tw); ty = min(max(y + 75 * uy - 30, TOP + 200), BOTTOM - 130)
                if CY - 200 < ty < CY + 175: ty = CY - 200 if ty < CY - 10 else CY + 175
                d.text((tx, ty), s, font=fn, fill=(255, 236, 200), stroke_width=5, stroke_fill=(20, 10, 4))
                return

    def build_field(self, r, cap):
        """Everything about a pixel that does not change: which ring it is on, its colour, and when it dies; and the
        pixels of every ring sorted by angle, so a ring's gap is one searchsorted range. A frame then costs one
        image copy and a few small index writes, not 1,500 polylines."""
        N, s = self.N, self.s
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dx, dy = xx - CX, yy - CY; rad = np.hypot(dx, dy); th = np.arctan2(dy, dx)
        u = (rad - ESC_IN) / s; idx = np.clip(np.rint(u), 0, N - 1).astype(np.int32)
        valid = (u > -0.5) & (u < N - 0.5)
        # colour: gold at the middle to amber and dark umber at the corners; every groove its own sheen (a vinyl
        # record's texture); a soft highlight across it; drawn 3x3 per pixel so sub-pixel grooves average, not alias
        wid, con = RING_WEIGHT[self.ring_weight]
        sheen = 0.22 + 0.78 * np.array([r.random() for _ in range(N)]) ** con
        sheen *= 1 + 0.2 * np.sin(np.arange(N) * 0.045 + r.uniform(0, 6))
        acc = np.zeros((H, W), np.float32)
        for oy in (-1 / 3, 0, 1 / 3):
            for ox in (-1 / 3, 0, 1 / 3):
                uu = (np.hypot(dx + ox, dy + oy) - ESC_IN) / s; jj = np.clip(np.rint(uu), 0, N - 1).astype(np.int32)
                line = np.exp(-((uu - jj) * s / wid) ** 2) if s > 1.0 else 1.0       # hair lines when there is room between
                acc += (sheen[jj] * line * ((uu > -0.5) & (uu < N - 0.5))).astype(np.float32)
        acc /= 9
        q = np.clip(rad / (math.hypot(max(CX, W - CX), max(CY, H - CY))), 0, 1)
        stops = np.array([0, 0.2, 0.45, 0.75, 1.0], np.float32); cols = np.array(RING_PAL[self.ring_pal][0], np.float32)
        col = np.stack([np.interp(q, stops, cols[:, c]) for c in range(3)], -1).astype(np.float32)
        light = 0.8 + 0.35 * np.cos(th - 2.3) ** 4
        tex = (col * (0.8 * acc * light)[..., None]).astype(np.float32)
        tex[~valid] = 0
        self.tex = tex; self.base = tex.copy()
        # when each pixel dies: its ring's break, then round from where the ball went through, in ragged radial bites
        # (one coarse noise shared by neighbouring rings), all of it gone by the next hit (by the end, in the last burst)
        grid = np.array([[r.random() for _ in range(40)] for _ in range(N // 30 + 2)], np.float32)
        noise = cv2.resize(grid, (720, N), interpolation=cv2.INTER_LINEAR) ** 1.6
        tq = ((th + math.pi) / (2 * math.pi) * 720).astype(np.int32) % 720
        far = np.abs((th - self.cross_ang[idx] + math.pi) % (2 * math.pi) - math.pi) / math.pi
        span = np.minimum(np.where(self.cross > self.hits[self.kf] - 0.5, 0.45, 0.32) * FPS, cap).astype(np.float32)
        D = (self.cross[idx] + span[idx] * (0.45 * far + 0.55 * noise[idx, tq])).astype(np.float32)
        D[~valid] = -1.0
        order = np.argsort(D, axis=None, kind='stable'); self.die_order = order; self.die_sorted = D.ravel()[order]
        # every ring's pixels in angle order: key = ring * 8 + (angle + pi)
        vi = np.flatnonzero(valid.ravel())
        key = idx.ravel()[vi].astype(np.float64) * 8 + (th.ravel()[vi].astype(np.float64) + math.pi)
        o = np.argsort(key, kind='stable'); self.gkey = key[o]; self.gpix = vi[o]
        self.parts = np.zeros((0, 6), np.float32)                                  # x, y, vx, vy, age, life
        self.part_col = np.zeros((0, 3), np.float32)

    def gap_pixels(self, i, first):
        """The pixels inside the gaps of rings first.. at frame i."""
        js = np.arange(first, self.N)
        if not len(js): return np.zeros(0, np.int64)
        c = (self.phase_r[js] + self.spin_r[js] * i / FPS + math.pi) % (2 * math.pi); h = self.hw[js]
        a, b = c - h, c + h
        lo = np.concatenate([np.maximum(a, 0), np.where(a < 0, a + 2 * math.pi, 0)])
        hi = np.concatenate([np.minimum(b, 2 * math.pi), np.where(a < 0, 2 * math.pi, np.where(b > 2 * math.pi, b - 2 * math.pi, 0))])
        jj = np.concatenate([js, js]) * 8.0
        st = np.searchsorted(self.gkey, jj + lo); en = np.searchsorted(self.gkey, jj + hi)
        ln = np.maximum(0, en - st); tot = int(ln.sum())
        if not tot: return np.zeros(0, np.int64)
        off = np.repeat(st - np.concatenate([[0], np.cumsum(ln)[:-1]]), ln)
        return self.gpix[off + np.arange(tot)]

    def frame_escape(self, i):
        if getattr(self, 'mode', 'classic') == 'zoom': return self.frame_zoom(i)
        t = i / FPS; fl = float(self.flash[i]) if i < self.n else 0.0
        def P(x, y): return (int(round(x * 16)), int(round(y * 16)))
        broken = int(np.searchsorted(self.cross, i, side='right')); left = self.N - broken
        # ---- the rings still standing (dead pixels are cleared from the base as they die), minus their gaps
        lo, hi = np.searchsorted(self.die_sorted, [i - 1, i], side='right')
        if i == 0: lo = 0
        dying = self.die_order[lo:hi]
        flat_b = self.base.reshape(-1, 3)
        cols = flat_b[dying].copy() if hi > lo else None
        if hi > lo: flat_b[dying] = 0
        lit = self.base.copy(); flat = lit.reshape(-1, 3)
        flat[self.gap_pixels(i, max(0, broken - 40))] = 0
        lit += self.trail_img
        # ---- the wall: the innermost ring standing, lit
        if left > 0:
            wj = broken; Rw = float(self.rr[wj]); g = self.phase_r[wj] + self.spin_r[wj] * t; hw = self.hw[wj]
            c = tuple(float(v) for v in np.array(self.rim_col, np.float32) * min(1.0, 0.7 + 0.6 * fl))
            cv2.ellipse(lit, P(CX, CY), (int(Rw * 16), int(Rw * 16)), 0, math.degrees(g + hw), math.degrees(g + 2 * math.pi - hw), c, 3, cv2.LINE_AA, 4)
        # ---- what broke this frame flies off as sparks and streaks, taken from the pixels that just died
        if cols is not None and i > 0:
            rng = np.random.default_rng(i * 7919 + 13)
            sel = np.flatnonzero(cols.sum(1) > 30)
            if len(sel) > 1500: sel = rng.choice(sel, 1500, replace=False)
            pick = dying[sel]
            py, px = np.divmod(pick, W); px = px.astype(np.float32); py = py.astype(np.float32)
            rx, ry = px - CX, py - CY; rn = np.hypot(rx, ry) + 1e-3; rx, ry = rx / rn, ry / rn
            sp = rng.uniform(60, 520, len(pick)); tg = rng.uniform(-280, 280, len(pick))
            new = np.stack([px, py, rx * sp - ry * tg, ry * sp + rx * tg, np.zeros(len(pick)), rng.uniform(0.3, 1.0, len(pick))], 1).astype(np.float32)
            self.parts = np.concatenate([self.parts, new])[-24000:]
            self.part_col = np.concatenate([self.part_col, np.minimum(255, cols[sel] * 3.0 + 40)])[-24000:]
        if len(self.parts):
            ps = self.parts; dt = 1.0 / FPS
            ps[:, 0] += ps[:, 2] * dt; ps[:, 1] += ps[:, 3] * dt; ps[:, 2] *= 0.985; ps[:, 3] = ps[:, 3] * 0.985 + 380 * dt; ps[:, 4] += dt
            keep = ps[:, 4] < ps[:, 5]; self.parts = ps = ps[keep]; self.part_col = self.part_col[keep]
            fade = (1 - ps[:, 4] / ps[:, 5])[:, None] ** 1.5
            for kk in range(5):                                                    # a streak: the last 40 ms of its flight
                x = ps[:, 0] - ps[:, 2] * 0.01 * kk; y = ps[:, 1] - ps[:, 3] * 0.01 * kk
                ok = (x >= 0) & (x < W - 1) & (y >= 0) & (y < H - 1)
                np.add.at(flat, y[ok].astype(np.int64) * W + x[ok].astype(np.int64), self.part_col[ok] * fade[ok] * (0.6 - 0.09 * kk))
        # ---- a bounce: the wall flashes where it was hit
        kc = bisect.bisect_right(self.bounces_f, i) - 1
        if kc >= 0 and (i - self.bounces_f[kc]) < 0.3 * FPS:
            h = self.bounces_f[kc]; u = (i - h) / (0.3 * FPS); x, y = self.paths[0].at(h)
            q = math.atan2(y - CY, x - CX); Rw = math.hypot(x - CX, y - CY) + self.R0
            wx, wy = CX + Rw * math.cos(q), CY + Rw * math.sin(q)
            cv2.circle(lit, P(wx, wy), int((10 + 60 * u ** 0.6) * 16), (255 * (1 - u), 225 * (1 - u), 160 * (1 - u)), 3, cv2.LINE_AA, 4)
        # ---- the ball's trail and glow
        x, y = self.paths[0].at(i)
        self.trail_img *= {'long': 0.93, 'short': 0.80, 'ribbon': 0.965}[self.trail] ** (30.0 / FPS)
        px0, py0 = self.prev.get(0, (x, y))
        if math.hypot(x - px0, y - py0) < 400:
            cv2.line(self.trail_img, P(px0, py0), P(x, y), tuple(0.9 * float(c) for c in self.glow_col), max(2, int(1.2 * self.R0)), cv2.LINE_AA, 4)
        self.prev[0] = (x, y)
        cv2.circle(lit, P(x, y), int((self.R0 + 9) * 16), tuple(float(c) for c in self.glow_col), -1, cv2.LINE_AA, 4)
        np.clip(lit, 0, 255, out=lit)
        im = Image.fromarray(lit.astype(np.uint8)); self.text_escape(ImageDraw.Draw(im), t, left, i)
        out = np.array(im); self.counter(out, left, i)
        cv2.circle(out, P(x, y), int((self.R0 + 2) * 16), (30, 12, 0), -1, cv2.LINE_AA, 4)           # the ball over the count
        cv2.circle(out, P(x, y), int(self.R0 * 16), (255, 250, 236), -1, cv2.LINE_AA, 4)
        return out

    def counter(self, out, left, i):
        """The rings left, big in the middle and see-through (the ball's first rings are under it): a soft dark
        edge and 75% white, blended in a band across the centre only."""
        y0, y1 = int(CY) - 120, int(CY) + 160
        fill = Image.new('L', (W, y1 - y0)); edge = Image.new('L', (W, y1 - y0))
        df, de = ImageDraw.Draw(fill), ImageDraw.Draw(edge)
        num = '{:,}'.format(left)
        if left: sub = 'rings left'
        else:
            nb = sum(1 for h in self.bounces_f if h <= i); sub = 'escaped · %d bounce%s' % (nb, '' if nb == 1 else 's')
        for dr, kw in ((de, dict(fill=255, stroke_width=6, stroke_fill=255)), (df, dict(fill=255))):
            dr.text((W / 2, CY - 10 - y0), num, font=font(170), anchor='mm', **kw)
            dr.text((W / 2, CY + 92 - y0), sub, font=self.fit(df, sub, 44), anchor='ma', **(dict(kw, stroke_width=4) if 'stroke_width' in kw else kw))
        e = np.asarray(cv2.GaussianBlur(np.asarray(edge, np.float32), (0, 0), 2.0))[..., None] / 255
        f = np.asarray(fill, np.float32)[..., None] / 255
        band = out[y0:y1].astype(np.float32)
        band = band * (1 - 0.55 * e)
        band = band * (1 - 0.78 * f) + np.array((255, 248, 236), np.float32) * 0.78 * f
        out[y0:y1] = np.clip(band, 0, 255).astype(np.uint8)

    def text_escape(self, d, t, left, i):
        ink, edge = (255, 255, 255), (12, 8, 4)
        if t < 3.2:
            q = '{:,} rings.\ncan it escape them all?'.format(self.N)
            d.multiline_text((W / 2, TOP + 8), q, font=self.fit(d, q, 62), fill=ink, anchor='ma', align='center', spacing=12, stroke_width=5, stroke_fill=edge)
        d.text((W / 2, 1440), self.credit, font=self.f_small, fill=(205, 195, 180), anchor='ma', stroke_width=2, stroke_fill=edge)

    # ---------------------------------------------------------------- drawing
    def contact_index(self, i): return bisect.bisect_right(self.cf, i) - 1

    def frame(self, i):
        if self.scene == 'escape': return self.frame_escape(i)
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

        cover = None; duos = []
        who = _duo.kinds(self.duo, max(1, len(balls)))
        small = self.R0 if len(balls) <= 4 else 17 if len(balls) <= 16 else 14
        for b, (pp, (x, y)) in enumerate(zip(live, balls)):
            rad = self.radius(i) if self.rule == 'grow' else small
            bc = self.pal[(b * 2 + (hitk if len(live) == 1 else 0)) % len(self.pal)]
            tw = {'long': 1.5, 'short': 1.7, 'ribbon': 0.55}[self.trail] * min(rad, 60)
            px, py = self.prev.get(b, (x, y))
            if math.hypot(x - px, y - py) < 400:                                   # the trail: one stroke from where it was
                cv2.line(self.trail_img, P(px, py), P(x, y), C(bc, 0.75 if self.trail != 'ribbon' else 1.1), max(2, int(tw)), cv2.LINE_AA, 4)
            self.prev[b] = (x, y)
            if who:                                                                # the duo: his ball, drawn over the glow below
                vx = pp.seg(i).vel(i)[0]
                duos.append((x, y, rad, who[b], max(-16.0, min(16.0, -vx * 0.012)), len(balls) <= 16))
                if rad >= 40: cover = (x, y, rad)
                cv2.circle(layer, P(x, y), int((rad + 5) * 16), C(_duo.WHO[who[b]]['main'], 0.8), -1, cv2.LINE_AA, 4)
            elif self.rule == 'grow' and rad >= 40:                                # a big ball is its colour with a bright rim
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
        for x, y, rad, kind, tilt, hat in duos:                                    # crisp, over the bloom: the ball, then its hat
            _duo.ball_cv(img, x, y, rad, kind, tilt, hat=hat and rad <= 60)        # (a grown ball keeps a hat of the size it
            if hat and rad > 60: _duo.hat_cv(img, x, y - rad + 52, 60, tilt, kind)   # started near, sitting on top of it)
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
            sheet.save(out); print('sheet', out, K.record()['knobs'], getattr(self, 'ring_pal', ''), getattr(self, 'ring_weight', ''), len(self.hits), 'hits'); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'
        if self.scene == 'escape': self.escape_audio(aud)
        else: audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record()
        if self.scene == 'escape':
            rec['plan'] = {'looks': {'rings': self.N, 'ring_palette': self.ring_pal, 'ring_weight': self.ring_weight}}
            if self.mode == 'zoom': rec['plan']['looks'].update(spacing=round(self.s, 2), smashes=len(self.smash) - 1, zoom_out=round(1 / float(self.zf[self.n - 1]), 1))
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


    def escape_audio(self, out):
        """The song as audio_clip cuts it, low-passed from ~300 Hz open to full range as the rings break (and 3 dB
        quieter at the start), fully open from the last escape on. The filter is the only change: the clip is the
        same stretch with the same fades, so the Reel's sound is still the song (audio_name, first comment)."""
        src = os.path.join(audio.SONGS, self.slug, 'master.ogg'); dur = self.t1 - self.t0
        wav = out[:-4] + '.src.wav'; wet = out[:-4] + '.open.wav'
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', '%.3f' % self.t0, '-t', '%.3f' % dur, '-i', src,
                        '-af', 'afade=t=in:d=0.15,afade=t=out:st=%.3f:d=0.6' % (dur - 0.6), '-c:a', 'pcm_f32le', wav], check=True)
        y, sr = sf.read(wav, dtype='float32', always_2d=True)
        q = np.interp(np.arange(len(y)) / sr * FPS, np.arange(len(self.opened)), self.opened)
        sf.write(wet, sweep_lowpass(y, sr, q, f0=350.0 if self.eq == 'burst' else 300.0), sr, subtype='FLOAT')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', wet, '-c:a', 'aac', '-b:a', '192k', out], check=True)
        os.remove(wav); os.remove(wet)


def sweep_lowpass(y, sr, opened, f0=300.0, block=128, quiet_db=3.0):
    """y (samples x channels) through a 4th-order low-pass whose cutoff follows `opened` (0..1 per sample): f0 at 0,
    rising on a log scale to near Nyquist at 1, smoothed over ~40 ms so a ring breaking does not click. Run block by
    block (two biquads, their state carried across); from 0.92 open it crossfades to the dry signal, so at 1 it is the
    song untouched. Starts quiet_db quieter, the level coming back with the filter."""
    from scipy.signal import lfilter
    a = 1 - math.exp(-1.0 / (0.04 * sr))
    q = lfilter([a], [1, a - 1], np.asarray(opened, np.float64), zi=[opened[0] * (1 - a)])[0] if len(opened) else opened
    top = 0.45 * sr; out = np.empty_like(y); nch = y.shape[1]
    zs = [np.zeros((2, nch)), np.zeros((2, nch))]
    for b0 in range(0, len(y), block):
        qb = float(q[min(len(q) - 1, b0 + block // 2)])
        fc = f0 * (top / f0) ** (qb ** 0.8)
        seg = y[b0:b0 + block].astype(np.float64)
        for st, Q in enumerate((0.5412, 1.3066)):                       # a Butterworth pair: 24 dB an octave
            w0 = 2 * math.pi * fc / sr; al = math.sin(w0) / (2 * Q); cw = math.cos(w0)
            bb = np.array([(1 - cw) / 2, 1 - cw, (1 - cw) / 2]) / (1 + al); aa = np.array([1, -2 * cw / (1 + al), (1 - al) / (1 + al)])
            seg, zs[st] = lfilter(bb, aa, seg, axis=0, zi=zs[st])
        dry = y[b0:b0 + block].astype(np.float64)
        wd = np.clip((q[b0:b0 + block] - 0.92) / 0.08, 0, 1)[:, None]; wd = wd * wd * (3 - 2 * wd)
        gain = 10 ** (-quiet_db * (1 - q[b0:b0 + block]) / 20)[:, None]
        out[b0:b0 + block] = (dry * wd + seg * (1 - wd)) * gain
    return out


Video.frame = _polish.wrap(Video.frame, 'physics')      # bloom, grain, grade, vignette: studio/polish.py
import opener as _opener
_opener.attach(Video, 'physics', lambda v: dict(scene=v.scene, rule=v.rule, rings=format(getattr(v, 'N', 0), ',') if getattr(v, 'N', 0) else None))      # the `opener` knob: what moves in the first 1.2 s (studio/opener.py)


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


_credit.attach(Video, 'physics')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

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
