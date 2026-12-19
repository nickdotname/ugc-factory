#!/usr/bin/env python3
"""Strings: a glowing ball whose weight doubles on the beat, tearing down through a tall column of stretched strings.
For physics.bounce.lab (Dylan's @builditselfeng-style reference, 2026-12-16).

    python studio/strings_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/strings_video.py SONG_DIR SEED SHEET.png --frames 0,120,240

What is simulated (numpy, explicit mass-spring, 40 substeps a frame): a column 720 px wide filled with horizontal
strings 7 px apart, each a chain of 97 point masses pinned to both walls, slightly pre-tensioned. A ball falls in. Every
point the ball touches is pushed out of it and the ball takes the reaction (momentum is exchanged, so a string slows it
and its tension holds it up). A string snaps where the ball is when its stretch passes the break strain; its two halves
recoil under their own tension, fall under gravity and swing, hanging from the walls as curtains.

The doubling, done honestly: the column is made of LAYERS, and each layer's strings are twice as stiff, twice as heavy
and twice as strong as the layer above. The number up top is the ball's weight, and it doubles on the song's beats.
At weight 2^k the ball rests on layer k: that layer's fan holds it, the layer above (half as strong) cannot. When the
weight doubles, the fan it was resting in becomes, relative to the ball, the half-strength kind: it snaps and the ball
tears through until the next layer catches it. The sim runs in units of the current weight (every string's stiffness,
mass and strength divided by 2^k), which is exactly the same physics with numbers that stay in range: each layer is
stored as rho = 2^(layer - stage), and a doubling halves every rho.

On top of the physics only the choreography is chosen: the doublings land on beats (1, 1, 2, 2, 2, 4, 4 ... beats
apart, so the falls get longer, like the reference), each layer is as thick as the time to the next doubling allows,
and every beat gives the strings under strain a small pluck (their break strain dips 5% for 60 ms), so snaps bunch on
the hits. Drawn additively (every string a 1 px antialiased line splatted into a float buffer, then a soft tone map and
a glow), the camera following the ball down.
Knobs (studio/knobs.py): palette (the layers' colours, top to bottom), ask (the line under the number), start (where
the ball comes in).
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import duo as _duo
import polish as _polish
import credit as _credit

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
CW = 720                                   # column width (world px == screen px)
CX0 = (W - CW) // 2                        # column's left wall on screen
DY = 7.0                                   # string spacing
M = 97                                     # points per string (7.5 px apart)
SPAN = float(CW)
R0 = 0.985 * SPAN / (M - 1)                # rest length of a segment: a touch of pre-tension so the strings are dead straight
SUB = 40                                   # substeps a frame
DT = 1.0 / FPS / SUB
C_WAVE = 7000.0                           # wave speed along a string, px/s
K0 = (C_WAVE / (SPAN / (M - 1))) ** 2      # spring constant for unit point mass
HOLD = 2.5                                 # the layer the ball rests on can hold this many times its weight
S_BREAK = 1.33                             # break strain (string length / span), the same for every layer
G = 2600.0                                 # gravity, px/s^2
BALL_R = 10.0
TOP = 0.0                                  # world y of the first string
FALL_V = 1100.0                            # px/s: how fast the ball tears through a weaker layer (measured on the sim)
INTERVALS = [1, 1, 2, 2, 2, 4, 4, 4, 8, 8, 8, 8, 8, 8, 8, 8]   # beats between doublings

PALETTES = {                               # the layers' colours, top to bottom (the reference runs cyan -> blue -> violet)
    'abyss': [(80, 230, 255), (70, 170, 255), (90, 120, 255), (130, 100, 255), (170, 100, 250), (210, 110, 240)],
    'ember': [(255, 210, 120), (255, 160, 80), (255, 110, 70), (240, 70, 90), (210, 60, 140), (170, 70, 200)],
    'mint': [(150, 255, 200), (90, 240, 210), (70, 210, 240), (90, 160, 255), (120, 120, 255), (160, 110, 255)],
    'ice': [(220, 240, 255), (170, 215, 255), (130, 190, 255), (110, 160, 250), (140, 140, 250), (180, 150, 255)],
}
BALLS = [(80, 120, 255), (230, 80, 255), (255, 140, 60), (255, 230, 60), (90, 255, 120), (60, 230, 255),
         (255, 70, 90), (160, 110, 255), (255, 200, 90), (120, 255, 200), (255, 120, 200), (100, 200, 255)]
ASKS = {'deep': 'how deep does it go?', 'weight': 'its weight doubles on the beat', 'none': ''}


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def schedule(beats, n, spb):
    """(landing frame, [doubling frames], [interval beats]) from the window's beat grid [(beat, frame)]: the ball
    lands on the first beat after 0.45 s, then the weight doubles 1, 1, 2, 2, 2, 4 ... beats apart, each doubling
    of 2+ beats on a beat divisible by its interval (half bars, bars, two bars), none in the last 0.7 s."""
    bs = [(int(b), float(f)) for b, f in beats if f >= 0.45 * FPS]
    if not bs:
        return int(0.5 * FPS), [], []
    land_b, land_f = bs[0]
    byb = dict(bs); out, ivs = [], []; b = land_b; k = 0
    while True:
        iv = INTERVALS[min(k, len(INTERVALS) - 1)]
        nb = b + iv
        if iv >= 2:
            while nb % iv: nb += 1
        if nb not in byb or byb[nb] > n - 0.7 * FPS: break
        out.append(int(round(byb[nb]))); ivs.append(nb - b); b = nb; k += 1
    return int(round(land_f)), out, ivs


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1; self.seed = seed
        r = random.Random(seed)
        self.palette = K.pick('palette', sorted(PALETTES), r, weights=[3, 1, 2, 1])
        self.ask = K.pick('ask', sorted(ASKS), r, weights=[2, 1, 1])
        self.start = K.pick('start', ['left', 'middle', 'right'], r)
        self.duo = K.pick('duo', _duo.PICK, random.Random(seed * 7919 + 19), weights=_duo.ODDS)   # the duo (studio/duo.py): the ball is the red one in his Santa hat or the blue one in his elf hat; its own dice
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']; self.spb = a['spb']
        self.beat_frames = [int(round(f)) for _, f in a['beats'] if 0 <= f < n]
        self.land, self.doubles, ivs = schedule(a['beats'], n, a['spb'])
        self.kick = audio.hits(a['kicks'], n, 7.0)
        self.pluck = audio.hits(self.beat_frames, n, 16.0)
        # layers: layer 0 is the top one; layer k+1 starts where the ball should come to rest after doubling k+1.
        # Thickness from the time the ball has to fall: about the distance it covers in 55% of the interval at ~half g
        # layer L is what the ball tears through after doubling L+1, so it is as thick as that interval lets it fall:
        # ~60% of it falling (at FALL_V after ~0.3 s getting going), the rest held
        span_f = [b - a for a, b in zip(self.doubles, self.doubles[1:] + [n])]
        thick = [int(np.clip((FALL_V * max(0.0, 0.62 * f / FPS - 0.3) + 110) / DY, 20, 700)) for f in span_f] or [36]
        thick.append(600)                                            # the last layer: nothing gets through it
        self.layer_of = np.concatenate([np.full(t, k, np.int16) for k, t in enumerate(thick)])
        self.NS = len(self.layer_of)                                 # strings in the whole column
        self.rest_y = TOP + DY * np.arange(self.NS)
        self.counts = [2 ** k for k in range(len(self.doubles) + 1)]
        pal = PALETTES[self.palette]
        self.lcol = np.array([pal[min(k, len(pal) - 1)] for k in range(len(thick))], np.float32) / 255.0
        self.ball_cols = [BALLS[(seed + k * 5) % len(BALLS)] for k in range(len(self.doubles) + 1)]
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — close quarters' % song.get('title', self.slug).lower()
        self.f_num = font('Montserrat-ExtraBold.ttf', 86); self.f_ask = font('Montserrat-ExtraBold.ttf', 40)
        sans = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
        self.f_small = ImageFont.truetype(sans, 30) if os.path.exists(sans) else font('Montserrat-ExtraBold.ttf', 30)
        self.reset()

    # ---------------------------------------------------------------- simulation
    def reset(self):
        self.stage = 0; self.t_frame = -1
        self.act = np.zeros(0, np.int32)                             # active string ids
        self.P = np.zeros((0, M, 2), np.float32); self.V = np.zeros((0, M, 2), np.float32)
        self.R = np.zeros((0, M - 1, 1), np.float32)
        self.on = np.zeros((0, M - 1), bool); self.broken = np.zeros(0, bool); self.quiet = np.zeros(0, np.int16)
        self.state = np.zeros(self.NS, np.int8)                      # 0 untouched, 1 active, 2 frozen
        self.frozen = {}                                             # id -> points
        self.next_act = 0                                            # strings are activated in order, top down
        # the ball: starts in the column above the strings and touches the top string on the landing beat
        fx = {'left': 0.3, 'middle': 0.5, 'right': 0.7}[self.start]
        rr = np.random.default_rng(self.seed)
        self.bx = SPAN * (fx + rr.uniform(-0.06, 0.06)); self.vx = rr.uniform(-60, 60)
        T = max(self.land, 6) / FPS; h = min(330.0, 0.5 * G * T * T)
        self.by = TOP - BALL_R - h; self.vy = (h - 0.5 * G * T * T) / T
        self.trail = []
        self.cam = self.by - 330.0                                   # world y at the top of the screen
        self.cam0 = self.cam; self.cv = 0.0
        self.snaps = []                                              # (frame, string id) of every snap

    def rho(self, ids):
        """Each string's stiffness = mass = strength, in units of the ball's current weight."""
        return np.power(2.0, (self.layer_of[ids] - self.stage).astype(np.float32)).astype(np.float32)

    def activate(self):
        """Strings come alive as the ball gets near them (they were dead straight until then)."""
        new = []
        while self.next_act < self.NS and self.rest_y[self.next_act] < self.by + BALL_R + 60:
            new.append(self.next_act); self.next_act += 1
        if not new: return
        new = np.array(new, np.int32)
        p = np.zeros((len(new), M, 2), np.float32)
        p[:, :, 0] = np.linspace(0, SPAN, M)[None]
        p[:, :, 1] = self.rest_y[new][:, None]
        self.act = np.concatenate([self.act, new]); self.P = np.concatenate([self.P, p])
        self.V = np.concatenate([self.V, np.zeros_like(p)]); self.R = np.concatenate([self.R, np.full((len(new), M - 1, 1), R0, np.float32)]); self.on = np.concatenate([self.on, np.ones((len(new), M - 1), bool)])
        self.broken = np.concatenate([self.broken, np.zeros(len(new), bool)]); self.quiet = np.concatenate([self.quiet, np.zeros(len(new), np.int16)])
        self.state[new] = 1

    def step_frame(self, i):
        if i in self.doubles: self.stage = self.doubles.index(i) + 1
        self.activate()
        rho = self.rho(self.act)[:, None]                            # (A, 1)
        kk = (K0 * rho)[:, :, None]; m = rho[:, :, None]             # stiffness and point mass (equal scale: same wave speed)
        Mb = self.ball_mass
        g_on = self.broken[:, None, None].astype(np.float32)
        on = self.on[:, :, None].astype(np.float32)
        P, V = self.P, self.V
        bi = np.nonzero(self.broken)[0]; nb = len(bi); kb = (0.12 / DT ** 2) * m[bi] if nb else 0
        # the stretch a string takes before it snaps, relative to the ball now: a layer the ball outweighs gives way early
        sb = 0.985 + (S_BREAK - 0.985) * rho[:, 0] * (1 - 0.12 * float(self.pluck[min(i, self.n - 1)] > 0.4))
        for s in range(SUB):
            d = P[:, 1:] - P[:, :-1]
            L = np.sqrt((d * d).sum(-1, keepdims=True)) + 1e-6
            u = d / L
            dv = ((V[:, 1:] - V[:, :-1]) * u).sum(-1, keepdims=True)
            f = (kk * np.maximum(L - self.R, 0) + 0.05 * np.sqrt(kk * m) * dv) * u * on     # tension only (a string can't push) + damping along it
            F = np.zeros_like(P); F[:, :-1] += f; F[:, 1:] -= f
            if nb:                                                   # a snapped string keeps a little stiffness: it swings in arcs, not crumples
                F[bi, 1:-1] += kb * (P[bi, :-2] + P[bi, 2:] - 2 * P[bi, 1:-1]) * on[bi, 1:] * on[bi, :-1]
            V += DT * (F / m); V[:, :, 1] += DT * G * g_on[:, :, 0]
            V *= (1 - 1.2 * DT)
            if nb: V[bi] *= (1 - 1.8 * DT)                           # air drag on the swinging halves
            P += DT * V
            np.clip(P[:, :, 0], 0, SPAN, out=P[:, :, 0])                 # the column's walls
            P[:, 0, 0] = 0; P[:, 0, 1] = self.rest_y[self.act]; P[:, -1, 0] = SPAN; P[:, -1, 1] = self.rest_y[self.act]   # pinned to the walls
            V[:, 0] = 0; V[:, -1] = 0
            # the ball
            self.vy += G * DT; self.bx += self.vx * DT; self.by += self.vy * DT
            if self.bx < BALL_R: self.bx = BALL_R; self.vx = abs(self.vx) * 0.6
            if self.bx > SPAN - BALL_R: self.bx = SPAN - BALL_R; self.vx = -abs(self.vx) * 0.6
            dx = P[:, :, 0] - self.bx; dy = P[:, :, 1] - self.by
            r2 = dx * dx + dy * dy
            hit = r2 < BALL_R * BALL_R
            if hit.any():
                ai, pi = np.nonzero(hit)
                r = np.sqrt(r2[ai, pi]) + 1e-6; nx = dx[ai, pi] / r; ny = dy[ai, pi] / r
                P[ai, pi, 0] = self.bx + nx * BALL_R; P[ai, pi, 1] = self.by + ny * BALL_R
                vrel = (V[ai, pi, 0] - self.vx) * nx + (V[ai, pi, 1] - self.vy) * ny
                j = np.minimum(vrel, 0)                                # only remove the approaching part
                mm = m[ai, 0, 0]
                V[ai, pi, 0] -= j * nx; V[ai, pi, 1] -= j * ny
                self.vx += float((mm * j * nx).sum()) / Mb; self.vy += float((mm * j * ny).sum()) / Mb   # momentum to the ball
            if s % 20 == 19: self.trail.append((self.bx, self.by))
        # snaps: a string whose length passes the break strain breaks at the ball (or at its most stretched segment)
        d = P[:, 1:] - P[:, :-1]; L = np.sqrt((d * d).sum(-1))
        strain = (L * self.on).sum(1) / SPAN
        snap = (~self.broken) & (strain > sb)
        if snap.any():
            for a_ in np.nonzero(snap)[0]:
                mid = 0.5 * (P[a_, 1:] + P[a_, :-1])
                j = int(np.argmin((mid[:, 0] - self.bx) ** 2 + (mid[:, 1] - self.by) ** 2))
                seg = np.sqrt(((P[a_, 1:] - P[a_, :-1]) ** 2).sum(-1))
                self.R[a_, :, 0] = np.maximum(R0, seg * 0.97)        # the stretch stays in it (it was drawn out): long halves, long arcs
                self.on[a_, j] = False; self.broken[a_] = True; self.snaps.append((i, int(self.act[a_])))
        # settle: broken halves that have stopped moving freeze (still drawn, no longer simulated)
        sp = np.abs(V).max(axis=(1, 2))
        self.quiet = np.where(self.broken & (sp < 12.0), self.quiet + 1, 0).astype(np.int16)
        far = self.broken & (self.rest_y[self.act] < self.cam - 900)
        done = (self.quiet > 20) | far
        if done.any():
            for a_ in np.nonzero(done)[0]:
                sid = int(self.act[a_]); q = P[a_].copy(); cut = np.nonzero(~self.on[a_])[0]
                if len(cut): q = np.concatenate([q[:cut[0] + 1], [[np.nan, np.nan]], q[cut[0] + 1:]]).astype(np.float32)
                self.frozen[sid] = q; self.state[sid] = 2
            keep = ~done
            self.act, self.P, self.V, self.R, self.on, self.broken, self.quiet = (x[keep] for x in (self.act, self.P, self.V, self.R, self.on, self.broken, self.quiet))
        self.trail = self.trail[-18:]                             # the comet: the last 0.3 s
        # camera: keeps the ball a little above the middle, eases after it, never above where it started
        target = max(self.cam0, self.by - 0.45 * H)
        w = 3.2; a_ = w * w * (target - self.cam) - 2 * w * self.cv
        self.cv += a_ / FPS; self.cam += self.cv / FPS
        sy = self.by - self.cam
        if sy > 0.8 * H: self.cam = self.by - 0.8 * H
        self.t_frame = i

    @property
    def ball_mass(self):
        """Weight in units of the current weight is 1: mass = 1/g with forces scaled so the fan of a layer of rho = 1
        holds ~1.2x the weight at the break strain (computed once, below)."""
        if not hasattr(self, '_mb'):
            Lh = SPAN / 2; cap = 0.0
            for j in range(200):                                     # a V fan resting at the break depth of its top string
                d0 = Lh * math.sqrt(S_BREAK ** 2 - 1); d = d0 - j * DY
                if d <= 0: break
                s = math.sqrt(1 + (d / Lh) ** 2)
                T = K0 * (s * SPAN / (M - 1) - R0)
                cap += 2 * T * (d / Lh) / s
            self._mb = cap / HOLD / G
        return self._mb

    def advance(self, i):
        if i < self.t_frame: self.reset()
        while self.t_frame < i: self.step_frame(self.t_frame + 1)

    # ---------------------------------------------------------------- drawing
    def _splat(self, acc, pts_list, cols, gains):
        """Additive, antialiased 1 px lines: every polyline sampled every ~0.6 px and each sample shared bilinearly."""
        segs_a, segs_b, cs = [], [], []
        for pts, c, g in zip(pts_list, cols, gains):
            segs_a.append(pts[:-1]); segs_b.append(pts[1:]); cs.append(np.repeat((c * g)[None], len(pts) - 1, 0))
        if not segs_a: return
        A = np.concatenate(segs_a); B = np.concatenate(segs_b); C = np.concatenate(cs)
        ok = np.isfinite(A).all(1) & np.isfinite(B).all(1)
        ok &= (np.abs(B - A).max(1) < 4000)                          # never trust a runaway point with the raster
        A, B, C = A[ok], B[ok], C[ok]
        vis = ((np.maximum(A[:, 1], B[:, 1]) >= -2) & (np.minimum(A[:, 1], B[:, 1]) < H + 2))
        A, B, C = A[vis], B[vis], C[vis]
        if not len(A): return
        L = np.hypot(*(B - A).T); ns = np.maximum(1, np.ceil(L / 0.6)).astype(np.int64)
        idx = np.repeat(np.arange(len(A)), ns)
        start = np.cumsum(ns) - ns
        t = (np.arange(idx.size) - start[idx] + 0.5) / ns[idx]
        X = A[idx, 0] + (B[idx, 0] - A[idx, 0]) * t; Y = A[idx, 1] + (B[idx, 1] - A[idx, 1]) * t
        x0 = np.floor(X).astype(np.int32); y0 = np.floor(Y).astype(np.int32); fx = (X - x0).astype(np.float32); fy = (Y - y0).astype(np.float32)
        Cs = (C[idx] * 0.6).astype(np.float32)                       # ink per sample (~1 per px of line)
        lins, wts = [], []
        for ox, oy, ww in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)):
            xx = x0 + ox; yy = y0 + oy; ok = (xx >= 0) & (xx < W) & (yy >= 0) & (yy < H)
            lins.append(yy[ok] * W + xx[ok]); wts.append(ww[ok, None] * Cs[ok])
        lin = np.concatenate(lins); wt = np.concatenate(wts)
        for ch in range(3):
            acc[..., ch] += np.bincount(lin, wt[:, ch], W * H).reshape(H, W).astype(np.float32)

    def frame(self, i):
        self.advance(i)
        cam = self.cam
        acc = np.zeros((H, W, 3), np.float32)
        # the column: a faint box, darker above the strings
        ytop_col = int(round(TOP - 330 - BALL_R - 40 - cam))
        x0, x1 = CX0, CX0 + CW
        ys = max(0, ytop_col)
        acc[ys:, x0:x1] += np.array([0.016, 0.02, 0.04], np.float32)
        # the untouched strings (dead straight): one row profile, broadcast across the column
        first = self.next_act
        lo = max(first, int((cam - TOP) / DY) - 1); hi = min(self.NS, int((cam + H - TOP) / DY) + 2)
        if hi > lo:
            ids = np.arange(lo, hi); sy = self.rest_y[ids] - cam
            prof = np.zeros((H + 2, 3), np.float32)
            r0 = np.floor(sy).astype(int); fr = (sy - r0).astype(np.float32)
            col = self.lcol[self.layer_of[ids]] * 0.5
            ok = (r0 >= 0) & (r0 < H)
            np.add.at(prof, r0[ok], col[ok] * (1 - fr[ok, None])); np.add.at(prof, r0[ok] + 1, col[ok] * fr[ok, None])
            acc[:, x0:x1] += prof[:H, None, :]
            # the stack is a lit slab: a tint under its top string
            top = int(max(0, math.floor(self.rest_y[first] - cam))) if first < self.NS else H
            if top < H:
                rows = ((np.arange(top, H) + cam - TOP) // DY).astype(int).clip(0, self.NS - 1)
                tint = self.lcol[self.layer_of[rows]] * 0.035
                acc[top:H, x0:x1] += tint[:, None, :]
        # live and frozen strings
        pts, cols, gains = [], [], []
        for a_, sid in enumerate(self.act):
            p = self.P[a_].copy(); p[:, 0] += CX0; p[:, 1] -= cam
            if self.broken[a_]:
                cut = np.nonzero(~self.on[a_])[0]
                if len(cut):
                    j = cut[0]; p = np.concatenate([p[:j + 1], [[np.nan, np.nan]], p[j + 1:]]).astype(np.float32)
            dev = float(np.abs(self.P[a_, :, 1] - self.rest_y[sid]).max())
            pts.append(p); cols.append(self.lcol[self.layer_of[sid]]); gains.append(0.42 + 0.9 * min(1.0, dev / 40.0))
        vis_lo, vis_hi = cam - 400, cam + H + 400
        for sid, p0 in self.frozen.items():
            ry = self.rest_y[sid]
            if ry < vis_lo - SPAN or ry > vis_hi: continue
            p = p0.copy(); p[:, 0] += CX0; p[:, 1] -= cam
            pts.append(p); cols.append(self.lcol[self.layer_of[sid]]); gains.append(0.85)
        self._splat_broken(acc, pts, cols, gains)
        # glow from the lines
        small = cv2.resize(acc, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        acc += cv2.resize(cv2.GaussianBlur(small, (0, 0), 3.0), (W, H)) * 0.9
        # the ball: a comet, its colour this stage's
        bc = np.array(self.ball_cols[min(self.stage, len(self.ball_cols) - 1)], np.float32) / 255
        tr = self.trail + [(self.bx, self.by)]
        for k, (tx, ty) in enumerate(tr):
            u = (k + 1) / len(tr); sx, sy = tx + CX0, ty - cam
            self._blob(acc, sx, sy, 2.5 + 6.5 * u, bc * (0.25 + 1.1 * u ** 2))
            if k:                                                    # beads between samples so a fast fall reads as one streak
                px_, py_ = tr[k - 1]
                for q in (0.33, 0.66):
                    self._blob(acc, px_ + (tx - px_) * q + CX0, py_ + (ty - py_) * q - cam, 2.0 + 5.5 * u, bc * (0.2 + 0.8 * u ** 2))
        sx, sy = self.bx + CX0, self.by - cam
        self._blob(acc, sx, sy, 40, bc * 0.45)
        self._blob(acc, sx, sy, 14, bc * 1.6 + 0.3)
        self._blob(acc, sx, sy, 7, np.array([2.5, 2.5, 2.5], np.float32))
        x_, y_ = int(round(sx * 16)), int(round(sy * 16))
        if -50 < sy < H + 50:                                        # a crisp core: the ball itself, antialiased
            ya, yb = max(0, int(sy) - 16), min(H, int(sy) + 17); xa, xb = max(0, int(sx) - 16), min(W, int(sx) + 17)
            if ya < yb and xa < xb:
                m = np.zeros((yb - ya, xb - xa), np.uint8)
                cv2.circle(m, (x_ - xa * 16, y_ - ya * 16), int(BALL_R * 16), 255, -1, cv2.LINE_AA, 4)
                acc[ya:yb, xa:xb] += (m.astype(np.float32) / 255)[..., None] * (bc * 1.2 + 1.4)[None, None]
        k = float(self.kick[min(i, self.n - 1)])
        img = 1 - np.exp(-acc * (1.25 + 0.25 * k))
        img = img * 0.97 + np.array([0.02, 0.02, 0.035], np.float32)
        img = (np.clip(img, 0, 1) * 255).astype(np.uint8)
        if self.duo in _duo.WHO and -80 < sy < H + 80:               # over the glow: his ball and hat, leaning against the fall
            _duo.ball_cv(img, sx, sy, BALL_R * 2.4, self.duo, max(-18.0, min(18.0, -self.vx * 0.03)))
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        # the number: the ball's weight, popping on each doubling
        num = self.counts[min(self.stage, len(self.counts) - 1)]
        since = i - (self.doubles[self.stage - 1] if self.stage else self.land)
        pop = 1 + 0.22 * math.exp(-max(0, since) / 3.0) if self.stage else 1.0
        fnt = self.f_num if pop < 1.02 else font('Montserrat-ExtraBold.ttf', int(86 * pop))
        cy = 300
        d.ellipse((W / 2 - 86, cy - 86, W / 2 + 86, cy + 86), fill=(6, 6, 12))
        d.text((W / 2, cy), '{:,}'.format(num), font=fnt, fill=(246, 248, 255), anchor='mm')
        if ASKS[self.ask]:
            d.text((W / 2, cy + 128), ASKS[self.ask], font=self.f_ask, fill=(215, 220, 235), anchor='mm', stroke_width=4, stroke_fill=(6, 6, 12))
        if self.credit:
            d.text((W / 2, 1470), self.credit, font=self.f_small, fill=(170, 176, 196), anchor='mm', stroke_width=3, stroke_fill=(6, 6, 12))
        return np.asarray(im)

    def _splat_broken(self, acc, pts, cols, gains):
        """Polylines with NaN breaks: split at the NaNs, then splat."""
        P2, C2, G2 = [], [], []
        for p, c, g in zip(pts, cols, gains):
            bad = np.isnan(p[:, 0])
            if not bad.any(): P2.append(p); C2.append(c); G2.append(g); continue
            j = int(np.nonzero(bad)[0][0])
            for q in (p[:j], p[j + 1:]):
                if len(q) > 1: P2.append(q); C2.append(c); G2.append(g)
        self._splat(acc, P2, C2, G2)

    def _blob(self, acc, x, y, rad, col):
        r = int(rad * 3) + 2; xi, yi = int(x), int(y)
        xa, xb, ya, yb = max(0, xi - r), min(W, xi + r + 1), max(0, yi - r), min(H, yi + r + 1)
        if xa >= xb or ya >= yb: return
        gx = np.arange(xa, xb, dtype=np.float32) - x; gy = np.arange(ya, yb, dtype=np.float32) - y
        e = np.exp(-(gy[:, None] ** 2 + gx[None] ** 2) / (2 * (rad * 0.6) ** 2))
        acc[ya:yb, xa:xb] += e[..., None] * col[None, None]

    def plan(self):
        return dict(land=self.land, doubles=self.doubles, counts=self.counts, strings=int(self.NS),
                    layers=[int(x) for x in np.bincount(self.layer_of)], snaps=len(self.snaps))

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in sorted(fs)]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.plan()); return
        self.reset()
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
        rec = K.record(); rec['plan'] = self.plan()
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'], rec['plan'])


Video.frame = _polish.wrap(Video.frame, 'strings')
_credit.attach(Video, 'strings')

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
