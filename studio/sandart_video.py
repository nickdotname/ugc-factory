#!/usr/bin/env python3
"""Coloured sand, simulated and lit like the satisfy dishes (digital.petri.dish, style `sandart`; an experiment, 2026-12-16).

    python studio/sandart_video.py SONG_DIR SEED OUT.mp4               (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/sandart_video.py SONG_DIR SEED SHEET.png --frames 0,90,200

Why: the page broke out with `satisfy` (sand gardens: median ~2,500 views against ~200 for the artificial-life videos),
and inside it the coloured sands win (groove/scoop: sand 15,061 and pink 8,104 median against foam 3,691 and black
2,451, cqdash 2026-12-16). Dylan, 2026-12-16: "maybe do some color sand and other weird stuff for digital petri dish".
Each scene is one continuous process in coloured sand that reads in the first second, moves on the beats and ends on a
finished picture; the same light as satisfy (studio/satisfy_video.py Light: heights -> normals, a soft key from the top
left with cast shadows, sky occlusion in the grooves, sheen and glints).

Scenes (knob `scene`, the bank key for captions/sandart-<scene>.txt and the top line):
  rake      a round tray of sand laid in coloured stripes; a steel comb is drawn through it, one stroke every bar, the
            tines dragging each stripe into a V (the exact tine-line map of paper marbling, applied to sand: what the
            comb passed is moved along the stroke by z * 0.5^(d/w), d the distance to the nearest tine); strokes go back
            and forth with the tines shifted half a pitch, the tray turns a quarter on a beat and two more strokes cross
            the first: chevrons, then herringbone. The tines leave grooves (with berms) and push a ridge ahead of them.
  pendulum  a funnel of layered coloured sand swinging on a two-way pendulum over black velvet: a thin stream draws a
            precessing figure (knob `figure`: rosette (1:1 slightly detuned), lissajous (2:3), star (3:4)), the swing
            dying away towards the centre; the colour changes every bar (the funnel is filled in layers) and the stream
            thickens on every kick, so each kick leaves a bead in the line. Ends on the finished figure, the funnel lifted.
  chladni   a Chladni plate: coloured sand on a black square plate driven at a note. Grains bounce off where the plate
            moves and settle on the lines that stay still (the nodal lines of the mode). The plate's mode changes with
            the song's bass note, bar by bar (each distinct note in the stretch is given a mode, higher notes more complex
            ones), so every new note throws the sand into a new figure. The note and its frequency are written under the
            plate. Modes: u = cos(n pi x) cos(m pi y) -/+ cos(m pi x) cos(n pi y) on the unit square (Chladni's square-plate
            figures in the standard approximation); grains drift down the gradient of u^2 and jitter in proportion to |u|.
Knobs: scene, palette (pastel: the page's winning sands; desert; rainbow), figure (pendulum), line (top 2 : none 1),
opener (none, punch, sweep). No words but the line, the chladni note and the credit; nothing asks anything.
"""
import json, math, os, random, subprocess, sys, time
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import opener as _opener
from numba import njit
from satisfy_video import (Light, noise, dish_rim, tonemap, ease, font, lines_bank, W, H, FPS, S, CY, RM, RD, LOOP,
                           soft_mask_shadow)

STYLE = 'sandart'
SCENES = ['rake', 'pendulum', 'chladni']
SCENE_ODDS = [3, 2, 2]
# coloured sands (albedo, linear-ish 0..1): pastel is the page's own winners (satisfy MATERIALS sand, pink, mint, azure, lilac)
PALETTES = {
    'pastel':  [(0.96, 0.66, 0.72), (0.80, 0.60, 0.39), (0.56, 0.84, 0.70), (0.30, 0.56, 0.86), (0.74, 0.62, 0.90), (0.95, 0.90, 0.80)],
    'desert':  [(0.95, 0.90, 0.80), (0.80, 0.60, 0.39), (0.80, 0.42, 0.28), (0.52, 0.27, 0.17), (0.88, 0.70, 0.30), (0.62, 0.50, 0.40)],
    'rainbow': [(0.88, 0.24, 0.26), (0.95, 0.55, 0.18), (0.96, 0.84, 0.30), (0.33, 0.74, 0.42), (0.22, 0.46, 0.88), (0.58, 0.36, 0.80)],
}
PALETTE_ODDS = {'pastel': 3, 'desert': 1, 'rainbow': 2}
LEVEL = 24.0


def smooth(u): u = np.clip(u, 0.0, 1.0); return u * u * (3 - 2 * u)


def beats_from(v, t):
    """Beat times (s) at or after t, on the song's grid (extrapolated past the stretch)."""
    bs = [f / FPS for f in v.beat_frames]
    if not bs: bs = [0.0]
    out = [b for b in bs if b >= t - 1e-6]
    last = bs[-1]
    while len(out) < 64: last += v.spb; out.append(last) if last >= t - 1e-6 else None
    return out


# ---------------------------------------------------------------------------------------------------- rake
class Rake:
    """Coloured stripes combed into chevrons, then herringbone."""

    def __init__(self, v, r):
        self.v = v; self.r = r; self.light = v.light
        self.pal_name = v.palette
        pal = [np.array(c, np.float32) for c in PALETTES[self.pal_name]]
        r.shuffle(pal)
        self.pal = np.stack(pal)
        spb = v.spb
        self.B = 4 if 4 * spb >= 1.6 else 8                            # beats a stroke (a bar; two on fast songs)
        self.pitch = r.choice([64.0, 72.0, 80.0])                      # tine spacing
        self.z = self.pitch * r.uniform(0.85, 1.1)                      # how far a tine drags what it passes
        self.w = r.uniform(11.0, 15.0)                                 # half-distance of the drag
        self.band = r.choice([58.0, 66.0, 74.0])                       # stripe width
        self.theta0 = r.uniform(-0.08, 0.08)                         # stripes across the first strokes (along them a comb moves nothing)
        # the plan, in beats from the first stroke: down, up (half a pitch over), the tray turns a quarter, down, up
        D = self.B * spb
        f0 = v.beat_frames[0] / FPS if v.beat_frames else 0.0
        bar0 = f0 - math.ceil((f0 + 0.02) / spb) * spb                 # a beat at or before frame 0
        self.t_start = bar0 - 0.42 * D                                 # frame 0 is 42 % into the first stroke (the comb is in the tray)
        offs = [0.0, 0.5, 0.25, 0.75]
        turn = 2 * spb if 2 * spb >= 0.8 else 4 * spb
        self.strokes = []                                              # (t0, t1, direction +1/-1, offset, dish angle)
        t = self.t_start
        for k in range(4):
            if k == 2: self.turn = (t, t + turn); t += turn
            ang = 0.0 if k < 2 else np.pi / 2
            self.strokes.append((t, t + D, 1 if k % 2 == 0 else -1, offs[k], ang))
            t += D
        self.t_end = t
        hold = max(4 * spb, 1.8)
        v.n = int(round((self.t_end + hold) * FPS))
        if self.t_end + hold > 24.0: print('not rendered: the comb needs %.1f s' % (self.t_end + hold)); sys.exit(3)
        self.T = v.n / FPS
        self.lift = (self.t_end, self.t_end + 0.8)
        c = S / 2
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
        self.X, self.Y = xx - c + 0.5, yy - c + 0.5
        self.rim_h, self.dish_m, self.mat_m = dish_rim(S, LEVEL, LEVEL + 12, RM, RD)
        # the committed state: where each pixel's sand came from (source x, y in the tray's first frame) and the relief
        self.sx, self.sy = self.X.copy(), self.Y.copy()
        rng = np.random.default_rng(v.seed % 2 ** 31)
        self.relief = (noise(S, 3.0, 31) * 0.35).astype(np.float32)   # the poured surface: not perfectly flat
        self.k_done = -1
        self.grain = noise(S, 0.7, 32) * 0.55                           # grain height, carried with the sand
        self.speck = noise(S, 0.6, 33)                                  # each grain a little lighter or darker
        self.wig = noise(S, 22, 34) * 5.0                               # the pour lines are not ruler-straight
        self.spark = cv2.GaussianBlur((rng.random((S, S)) > 0.9972).astype(np.float32), (0, 0), 0.6) * 7
        self.dish = np.array((0.91, 0.90, 0.89), np.float32)

    # the comb's along-stroke position (px from the tray's centre) at time t of stroke k: it moves a little faster on
    # each beat (a push a beat), never stops
    def front(self, k, t):
        t0, t1, d, off, ang = self.strokes[k]
        u = (t - t0) / (t1 - t0)
        nb = self.B
        ub = u * nb; i = math.floor(ub); f = ub - i
        stepped = (i + ease(f)) / nb
        u2 = 0.45 * u + 0.55 * stepped
        a0 = -(RM - 2); a1 = RM - 2
        return d * (a0 + (a1 - a0) * min(max(u2, 0.0), 1.0))

    def stroke_maps(self, k, s, ang_dish):
        """The inverse map of stroke k with its front at s: for each pixel, where its sand was before the stroke, and
        the relief the tines leave behind them (in screen coords; the tray at angle ang_dish)."""
        t0, t1, d, off, ang = self.strokes[k]
        # stroke along screen y (direction d); tines at x = off*pitch + j*pitch, measured in the tray's frame so the
        # second pair crosses the first after the quarter turn
        a = self.Y * d                                                  # along the stroke, increasing in its direction
        s_ = s * d
        b = self.X
        dd = np.abs(((b - off * self.pitch) / self.pitch + 0.5) % 1.0 - 0.5) * self.pitch   # distance to the nearest tine
        disp = self.z * np.power(0.5, dd / self.w)
        passed = a < s_
        # behind the front by less than disp, the sand rides on the tine (squashed into the ridge ahead)
        srcy = np.where(passed, self.Y - d * disp, self.Y).astype(np.float32)
        groove = np.where(passed, -6.5 * np.clip(1 - (dd / 5.5) ** 2, 0, 1) + 1.8 * np.exp(-((dd - 8.5) / 3.0) ** 2), 0.0)
        ahead = s_ - a                                                  # < 0 ahead of the front
        ridge = np.where((ahead < 0) & (ahead > -40), 1.0, 0.0) * np.exp(-((-ahead - 6) / 7.0) ** 2) * 7.0 * np.exp(-(dd / 7.0) ** 2)
        return srcy, (groove + ridge).astype(np.float32), dd, passed

    def dish_angle(self, t):
        if not hasattr(self, 'turn') or t < self.turn[0]: return 0.0
        return (np.pi / 2) * ease((t - self.turn[0]) / (self.turn[1] - self.turn[0]))

    def _commit(self, k):
        """Stroke k finished: fold it into the committed maps (in the tray frame of its own angle)."""
        srcy, rel, dd, passed = self.stroke_maps(k, self.strokes[k][2] * (RM - 2), 0.0)
        mx = self.X + S / 2 - 0.5; my = srcy + S / 2 - 0.5
        self.sx = cv2.remap(self.sx, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        self.sy = cv2.remap(self.sy, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        keep = 1 - 0.85 * np.exp(-(dd / 7.0) ** 2)                      # the tines plough through the old relief
        self.relief = cv2.remap(self.relief, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT) * keep * 0.8 + rel
        self.grain = cv2.remap(self.grain, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        self.speck = cv2.remap(self.speck, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    def _rotate_committed(self):
        """The quarter turn: the tray's contents turn with it (on screen, clockwise)."""
        for name in ('sx', 'sy', 'relief', 'grain', 'speck'):
            setattr(self, name, np.ascontiguousarray(np.rot90(getattr(self, name), -1)))

    def state(self, t):
        """Committed maps up to time t, plus the stroke in progress (k, front) or None, and the tray's turn so far."""
        for k, st in enumerate(self.strokes):
            if t >= st[1] and self.k_done < k:
                if k == 2 and not getattr(self, '_turned', False): self._rotate_committed(); self._turned = True
                self._commit(k); self.k_done = k
        if hasattr(self, 'turn') and t >= self.turn[1] and not getattr(self, '_turned', False):
            self._rotate_committed(); self._turned = True
        live = None
        for k, st in enumerate(self.strokes):
            if st[0] <= t < st[1]: live = (k, self.front(k, t))
        return live

    def picture(self, i):
        t = i / FPS
        live = self.state(t)
        sx, sy, relief, grain, speck = self.sx, self.sy, self.relief, self.grain, self.speck
        if live is not None:
            k, s = live
            srcy, rel, dd, passed = self.stroke_maps(k, s, 0.0)
            mx = self.X + S / 2 - 0.5; my = srcy + S / 2 - 0.5
            rm = lambda a: cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            keep = 1 - 0.85 * np.exp(-(dd / 7.0) ** 2) * passed
            sx, sy = rm(sx), rm(sy); relief = rm(relief) * np.where(passed, keep * 0.8, 1.0) + rel
            grain, speck = rm(grain), rm(speck)
        # during the quarter turn everything turns on screen (the committed maps turn at its end)
        rot = 0.0
        if hasattr(self, 'turn') and self.turn[0] <= t < self.turn[1]: rot = self.dish_angle(t)
        # the stripes, read at each pixel's source: colour by band across the first stroke direction
        cth, sth = math.cos(self.theta0), math.sin(self.theta0)
        across = sx * sth + sy * cth + self.wig
        bi = across / self.band
        n = len(self.pal)
        i0 = np.floor(bi).astype(np.int64); f = bi - i0
        e = smooth((f - 0.93) / 0.07)                                   # a soft 1-2 px seam between colours
        c0 = self.pal[i0 % n]; c1 = self.pal[(i0 + 1) % n]
        col = c0 * (1 - e[..., None]) + c1 * e[..., None]
        col = col * (1 + 0.07 * speck[..., None])
        terr = LEVEL + relief + grain
        if rot:
            M = cv2.getRotationMatrix2D((S / 2 - 0.5, S / 2 - 0.5), -math.degrees(rot), 1.0)
            wa = lambda a: cv2.warpAffine(a, M, (S, S), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            terr = wa(terr); col = wa(col)
        mm = self.mat_m
        Hm = terr * mm + self.rim_h * (1 - mm)
        alb = col * mm[..., None] + self.dish[None, None, :] * self.dish_m[..., None] + 0.012 * (1 - mm - self.dish_m)[..., None]
        spec = (0.04 * mm + 0.25 * self.dish_m).astype(np.float32)
        sparkle = (self.spark * mm * 0.5).astype(np.float32)
        # the comb: a steel bar across the tray at the front, its tines down into the sand
        Hs = Hm.copy(); metal = np.zeros((S, S), np.float32)
        cm = self.comb(t, live)
        if cm is not None:
            cmask, ch = cm
            Hs = np.maximum(Hs, ch * (cmask > 0.5))
            Hm = Hm * (1 - cmask) + ch * cmask
            alb = alb * (1 - cmask[..., None]) + 0.62 * cmask[..., None]
            metal = np.maximum(metal, cmask); spec = spec * (1 - cmask)
        sss = (np.array((0.05, 0.03, 0.02), np.float32)[None, None, :] * mm[..., None])
        return self.light.shade(Hm.astype(np.float32), alb.astype(np.float32), spec, metal, sss, sparkle=sparkle, Hshadow=Hs)

    def comb(self, t, live):
        """(mask, height) of the comb at time t: on the front of the live stroke, resting at the end of the last one
        between strokes, lifted and gone after the last."""
        if live is not None:
            k, s = live; lift = 0.0; d = self.strokes[k][2]; off = self.strokes[k][3]
        else:
            prev = [k for k, st in enumerate(self.strokes) if st[1] <= t]
            if not prev:
                k = 0; s = self.front(0, self.strokes[0][0]); lift = 0.0
            else:
                k = prev[-1]; s = self.strokes[k][2] * (RM - 2); lift = 0.0
                if t >= self.t_end: lift = ease((t - self.lift[0]) / (self.lift[1] - self.lift[0]))
                elif hasattr(self, 'turn') and self.turn[0] - 0.01 <= t < self.turn[1]: lift = 0.35 * math.sin(np.pi * (t - self.turn[0]) / (self.turn[1] - self.turn[0]))
            d = self.strokes[k][2]; off = self.strokes[k][3]
            # between strokes the comb slides half a pitch to the next stroke's place
            nxt = [st for st in self.strokes if st[0] >= t]
            if nxt and live is None and prev and t < self.t_end:
                g = nxt[0]; pt = self.strokes[k][1]
                u = ease((t - pt) / max(g[0] - pt, 1e-3)) if g[0] > pt else 1.0
                off = off + (g[3] - off) * u
        if lift >= 0.999: return None
        bw = 30.0
        y_bar = s                                                       # the tines are pins straight down under the bar
        yb = self.Y - y_bar
        half = RD + 40
        inside = smooth((half - np.abs(self.X)) / 2.0)
        bar = smooth((bw / 2 - np.abs(yb)) / 1.2) * inside
        hb = LEVEL + 40 + 13 * np.sqrt(np.clip(1 - (yb / (bw / 2)) ** 2, 0, 1))
        # the pins show as a row of studs on the bar (their heads), at the tine positions
        dd = np.abs(((self.X - off * self.pitch) / self.pitch + 0.5) % 1.0 - 0.5) * self.pitch
        stud = np.sqrt(np.clip(1 - (dd / 5.0) ** 2 - (yb / 5.0) ** 2, 0, 1)) * 4.0
        m = bar
        h = hb + stud * bar
        if lift > 0:
            h = h + 120 * lift
            m = m * (1 - smooth((lift - 0.6) / 0.4))
        return m.astype(np.float32), h.astype(np.float32)

    def plan(self):
        return dict(palette=self.pal_name, pitch=self.pitch, drag=round(self.z), strokes=len(self.strokes), beats_a_stroke=self.B,
                    first_stroke=round(self.t_start, 3), done=round(self.t_end, 3))


# ---------------------------------------------------------------------------------------------------- pendulum
@njit(cache=True)
def _deposit(h, cr, cg, cb, x, y, sig, amt, r, g, b):
    """A puff of sand (Gaussian, `amt` px^3) landing at (x, y): heights up, colour mixed toward the new sand by how much
    of the surface it covers there."""
    n, m = h.shape
    R = int(3 * sig + 1)
    xi, yi = int(x), int(y)
    tot = 0.0
    for yy in range(yi - R, yi + R + 1):
        for xx in range(xi - R, xi + R + 1):
            tot += math.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sig * sig))
    if tot <= 0: return
    for yy in range(max(yi - R, 0), min(yi + R + 1, n)):
        for xx in range(max(xi - R, 0), min(xi + R + 1, m)):
            w = math.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sig * sig)) * amt / tot
            h[yy, xx] += w
            a = min(1.0, w / 0.35)
            cr[yy, xx] += (r - cr[yy, xx]) * a; cg[yy, xx] += (g - cg[yy, xx]) * a; cb[yy, xx] += (b - cb[yy, xx]) * a


class Pendulum:
    """A swinging funnel of layered coloured sand drawing a figure on black velvet."""

    FIGURES = {'rosette': (1.0, 1.0), 'lissajous': (2.0, 3.0), 'star': (3.0, 4.0)}

    def __init__(self, v, r):
        self.v = v; self.r = r; self.light = v.light
        self.pal_name = v.palette
        pal = list(PALETTES[self.pal_name]); r.shuffle(pal); self.pal = pal
        self.fig = K.pick('figure', sorted(self.FIGURES), r, weights=[2, 3, 2])   # lissajous, rosette, star
        fx, fy = self.FIGURES[self.fig]
        spb = v.spb
        self.P = 2 * spb if 2 * spb >= 0.75 else 4 * spb               # the x swing's period: two beats
        self.wx = 2 * np.pi / self.P
        det = r.uniform(0.045, 0.065) if self.fig == 'rosette' else r.uniform(0.010, 0.018)
        self.wy = self.wx * fy / fx * (1 + r.choice([-1, 1]) * det)     # detuned: the figure turns (a rosette about once)
        self.ph = r.uniform(0, 2 * np.pi)
        L = min(v.n / FPS, 16.5)
        k = max(8, int(L // (4 * spb)) * 4)
        self.T_draw = min(k * spb, 14.5)                               # drawing ends on a bar line
        self.pre = 2.2                                                 # seconds drawn before frame 0 (frame 0 already shows a figure)
        self.T = self.T_draw + max(2 * spb, 1.4) + 0.6
        v.n = int(round(self.T * FPS))
        self.tau = (self.T_draw + self.pre) / 2.3                      # the swing dies to ~10 %
        self.A0 = (RM - 26) * 0.74                                    # both swings at full stretch stay inside the tray
        self.level = 2.0
        self.h = np.zeros((S, S), np.float64)
        self.cr = np.zeros((S, S)); self.cg = np.zeros((S, S)); self.cb = np.zeros((S, S))
        self.sim_t = -self.pre
        self.rim_h, self.dish_m, self.mat_m = dish_rim(S, self.level, self.level + 16, RM, RD)
        self.velvet = (noise(S, 0.8, 41) * 0.18 + noise(S, 6, 42) * 0.25).astype(np.float32)
        self.kick = v.kick
        self.kf = [f / FPS for f in v.kicks]
        f0 = v.beat_frames[0] / FPS if v.beat_frames else 0.0
        self.bar0 = f0 - math.floor((f0 + self.pre) / (4 * spb)) * 4 * spb   # a bar line at or before the first sand
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
        self.xx, self.yy = xx, yy
        self.dish = np.array((0.30, 0.30, 0.32), np.float32)

    def pos(self, t):
        a = self.A0 * math.exp(-(t + self.pre) / self.tau)
        return S / 2 + a * math.sin(self.wx * t + self.ph), S / 2 + a * math.sin(self.wy * t)

    def colour(self, t):
        b = int(math.floor((t - self.bar0) / (4 * self.v.spb)))
        return self.pal[b % len(self.pal)]

    def rate(self, t):
        """px^2 of sand laid per px of path (a line of even thickness however fast the funnel moves), more on every kick
        (each kick leaves a bead in the line)."""
        k = 0.0
        for kt in self.kf:
            if 0 <= t - kt < 0.25: k = max(k, math.exp(-(t - kt) / 0.06))
        return 11.0 * (1 + 1.6 * k)

    def step_to(self, i):
        t1 = min(i / FPS, self.T_draw)
        dt = 1.0 / FPS / 24
        while self.sim_t < t1:
            x, y = self.pos(self.sim_t)
            x2, y2 = self.pos(self.sim_t + dt)
            c = self.colour(self.sim_t)
            _deposit(self.h, self.cr, self.cg, self.cb, x, y, 2.4, self.rate(self.sim_t) * math.hypot(x2 - x, y2 - y), c[0], c[1], c[2])
            self.sim_t += dt

    def picture(self, i):
        self.step_to(i)
        t = i / FPS
        hs = 6.0 * np.tanh(self.h / 6.0).astype(np.float32)
        hs = cv2.GaussianBlur(hs, (0, 0), 0.7)
        cov = np.clip(hs / 0.8, 0, 1)
        mm = self.mat_m
        Hm = (self.level + hs + self.velvet) * mm + self.rim_h * (1 - mm)
        col = np.stack([self.cr, self.cg, self.cb], -1).astype(np.float32)
        vel = np.float32(0.022)
        alb = (col * cov[..., None] + vel * (1 - cov[..., None])) * mm[..., None] + self.dish[None, None, :] * self.dish_m[..., None]
        spec = (0.05 * cov * mm + 0.3 * self.dish_m).astype(np.float32)
        Hs = Hm.copy(); metal = (0.0 * mm).astype(np.float32)
        # the funnel: a steel cone seen from above, full of the current colour, riding on its string
        if t < self.T_draw + 0.9:
            x, y = self.pos(min(t, self.T_draw))
            lift = ease((t - self.T_draw - 0.1) / 0.8) if t > self.T_draw else 0.0
            zf = 150 + 260 * lift
            R = 46.0
            d = np.hypot(self.xx - x, self.yy - y)
            m = smooth((R - d) / 1.2) * (1 - smooth((lift - 0.7) / 0.3))
            inner = smooth((R - 7 - d) / 1.0)
            c = np.array(self.colour(min(t, self.T_draw)), np.float32)
            hf = zf + np.where(d < R - 7, -18 * (1 - d / (R - 7)), 4 * np.sqrt(np.clip(1 - ((d - R + 3.5) / 3.5) ** 2, 0, 1)))
            fsh = soft_mask_shadow(m.astype(np.float32), zf * 0.5, S)
            Hm = Hm * (1 - m) + hf * m
            alb = alb * fsh[..., None] * (1 - m[..., None]) + alb * m[..., None]
            alb = alb * (1 - m[..., None]) + (c[None, None, :] * inner[..., None] + 0.6 * (1 - inner[..., None])) * m[..., None]
            metal = np.maximum(metal, m * (1 - inner))
            spec = spec * (1 - m) + 0.05 * m
        sss = None
        Hs = np.where(Hm > 60, (self.level + hs) * mm + self.rim_h * (1 - mm), Hm)                 # the funnel's shadow is drawn above, soft
        return self.light.shade(Hm.astype(np.float32), alb.astype(np.float32), spec.astype(np.float32), metal.astype(np.float32), sss, Hshadow=Hs.astype(np.float32))

    def plan(self):
        return dict(palette=self.pal_name, figure=self.fig, swing_s=round(self.P, 3), drawn_s=round(self.T_draw + self.pre, 2))


# ---------------------------------------------------------------------------------------------------- chladni
NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
# square-plate modes (n, m, sign), simplest first (frequency grows with n^2 + m^2); looked at side by side 2026-12-16 and
# the blob-like ones (2,6,-) and (2,4,-) left out
MODES = [(1, 3, -1), (1, 3, 1), (1, 5, -1), (1, 5, 1), (3, 5, -1), (2, 4, 1), (3, 5, 1), (3, 7, -1), (1, 7, -1), (3, 7, 1),
         (2, 6, 1), (4, 6, 1), (5, 7, -1), (1, 7, 1), (3, 9, 1), (5, 9, -1), (5, 7, 1), (7, 9, 1), (4, 8, -1)]


def mode_field(n, m, sgn, N):
    """u on an N x N grid over the plate (-1..1 from its centre): Chladni's square-plate figure (n, m, sign)."""
    x = (np.arange(N) + 0.5) / N * 2 - 1
    X, Y = np.meshgrid(x, x)
    u = np.cos(n * np.pi * X / 2) * np.cos(m * np.pi * Y / 2) + sgn * np.cos(m * np.pi * X / 2) * np.cos(n * np.pi * Y / 2)
    return (u / (np.abs(u).max() + 1e-9)).astype(np.float32)


def bass_notes(slug, t0, t1, bars):
    """The bass note (midi number) under each bar (list of (start, end) seconds from t0), from the bass stem; None where
    no note is heard."""
    import librosa
    sd = os.path.join(audio.SONGS, slug)
    off = float(json.load(open(os.path.join(sd, 'song.json'))).get('stems_start_sec') or 0.0)
    y, sr = audio.stretch(sd, 'Bass', t0, t1, off)
    if sr > 12000:
        from scipy.signal import decimate
        q = int(sr // 11025); y = decimate(y, q).astype(np.float32); sr = sr / q
    out = []
    for a, b in bars:
        seg = y[int(max(a, 0) * sr):int(max(b, 0) * sr)]
        if len(seg) < sr * 0.3: out.append(None); continue
        f0, vflag, vprob = librosa.pyin(seg.astype(np.float32), fmin=30, fmax=300, sr=sr, frame_length=2048)
        f0 = f0[vflag & np.isfinite(f0)] if vflag is not None else f0[np.isfinite(f0)]
        if len(f0) < 4: out.append(None); continue
        midi = np.round(librosa.hz_to_midi(f0)).astype(int)
        vals, cnt = np.unique(midi, return_counts=True)
        out.append(int(vals[cnt.argmax()]))
    return out


class Chladni:
    """Coloured sand on a Chladni plate: every new bass note, a new figure."""

    def __init__(self, v, r):
        self.v = v; self.r = r; self.light = v.light
        self.pal_name = v.palette
        spb = v.spb
        self.B = 4 if 4 * spb >= 1.5 else 8                            # beats a figure
        D = self.B * spb
        f0 = v.beat_frames[0] / FPS if v.beat_frames else 0.0
        bar0 = f0 - math.floor(f0 / spb) * spb                          # the first beat at or after 0
        if bar0 > 0.75: bar0 -= spb
        L = min(v.n / FPS, 16.5)
        nb = max(4, int((L - bar0 - 1.2) // D))
        self.bars = [(bar0 + k * D, bar0 + (k + 1) * D) for k in range(nb)]
        self.T = min(self.bars[-1][1] + 0.4, 24.0)
        v.n = int(round(self.T * FPS))
        notes = bass_notes(v.slug, v.t0, v.t0 + self.T, [(-D, 0.0)] + self.bars) if os.environ.get('CQ_CHLADNI_NOTES', '1') == '1' else [None] * (nb + 1)
        # fill the gaps (no note heard) with the last note heard
        last = next((n for n in notes if n is not None), 45)
        filled = []
        for n in notes:
            last = n if n is not None else last; filled.append(last)
        self.notes = filled
        # a new figure every bar, climbing in complexity: one step up the list a bar, two when the bass note went up
        # (so the note shown matters to the figure); never the same figure twice in a row
        lo = r.randint(0, 2)
        top = len(MODES) - 1
        idx = [lo]
        for k in range(1, len(filled)):
            idx.append(min(idx[-1] + (2 if filled[k] > filled[k - 1] else 1), top))
        # the last figure is the payoff: the most complex of the stretch (the nearest one up the list that is)
        cx = lambda j: MODES[j][0] ** 2 + MODES[j][1] ** 2
        need = max(cx(j) for j in idx[:-1])
        up = [j for j in range(idx[-2] + 1, top + 1) if cx(j) >= need and j != idx[-2]]
        idx[-1] = up[0] if up else max(range(top + 1), key=cx)
        self.modes = [MODES[j] for j in idx]
        self.N = 360                                                    # the field grid over the plate
        self.fields = {}
        self.half = 430.0                                               # the plate's half width (px)
        rng = np.random.default_rng(v.seed % 2 ** 31 + 5)
        self.G = 340000
        self.p = rng.uniform(0.01, 0.99, (self.G, 2)).astype(np.float32)
        pal = np.array(PALETTES[self.pal_name], np.float32)
        # sprinkled in square rings of colour from the centre out: grains move a little way to their lines, so each line
        # keeps the colours of where it gathered from (a random colour per grain averages to grey on a phone)
        ring = np.maximum(np.abs(self.p[:, 0] - 0.5), np.abs(self.p[:, 1] - 0.5)) * 2
        band = np.minimum((ring * len(pal)).astype(int), len(pal) - 1)
        self.gc = pal[band] * rng.uniform(0.86, 1.1, (self.G, 1)).astype(np.float32)
        self.rng = rng
        self.kick = v.kick
        self.sim_i = -1
        # settle the first figure before frame 0, so frame 0 is already a figure
        self._settle(self.modes[0], 260)
        yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
        self.xx, self.yy = xx, yy
        c = S / 2
        self.plate_m = (smooth((self.half - np.abs(xx - c + 0.5)) / 1.5) * smooth((self.half - np.abs(yy - c + 0.5)) / 1.5)).astype(np.float32)
        # the plate's edge: a bevel catching the light, on a post at the centre (a bolt head)
        e = np.minimum(self.half - np.abs(xx - c + 0.5), self.half - np.abs(yy - c + 0.5))
        self.plate_h = (14.0 + 2.5 * smooth(e / 5.0)) * self.plate_m
        bolt = np.hypot(xx - c + 0.5, yy - c + 0.5)
        self.bolt_m = smooth((15 - bolt) / 1.0).astype(np.float32)
        self.bolt_h = (16.5 + 5 * np.sqrt(np.clip(1 - (bolt / 15) ** 2, 0, 1))).astype(np.float32)
        self.brush = (noise(S, 0.6, 51) * 0.04).astype(np.float32)
        self.f_note = font('DejaVuSansMono-Bold.ttf', 34)

    def field(self, mode):
        if mode not in self.fields:
            u = mode_field(*mode, self.N)
            e = u * u
            gy, gx = np.gradient(cv2.GaussianBlur(e, (0, 0), 0.8) * self.N)
            self.fields[mode] = (np.abs(u), gx.astype(np.float32), gy.astype(np.float32))
        return self.fields[mode]

    def _step(self, mode, drive, hop):
        """One sim step: each grain drifts down the gradient of u^2 (to the still lines) and jitters as hard as the plate
        moves under it; `hop` throws every grain (the plate struck at a new note)."""
        au, gx, gy = self.field(mode)
        N = self.N
        ix = np.clip((self.p[:, 0] * N).astype(np.int32), 0, N - 1); iy = np.clip((self.p[:, 1] * N).astype(np.int32), 0, N - 1)
        a = au[iy, ix]
        v = np.stack([gx[iy, ix], gy[iy, ix]], 1)
        self.p -= v * (0.0016 * drive)
        jit = (0.004 * a * drive + 0.0015 + 0.02 * hop * (0.3 + a))[:, None]
        self.p += self.rng.standard_normal(self.p.shape).astype(np.float32) * jit
        # what is thrown past the edge falls off the plate (as it does off a real one)
        keep = ((self.p > 0.002) & (self.p < 0.998)).all(1)
        if not keep.all(): self.p = self.p[keep]; self.gc = self.gc[keep]

    def _settle(self, mode, steps):
        for k in range(steps): self._step(mode, 1.0, 0.0)

    def bar_at(self, t):
        for k, (a, b) in enumerate(self.bars):
            if a <= t < b: return k + 1
        return 0 if t < self.bars[0][0] else len(self.bars)

    def step_to(self, i):
        while self.sim_i < i:
            self.sim_i += 1
            t = self.sim_i / FPS
            k = self.bar_at(t)
            mode = self.modes[min(k, len(self.modes) - 1)]
            since = t - (self.bars[k - 1][0] if k > 0 else -10)
            hop = 1.0 if 0 <= since < 1.0 / FPS * 1.5 and k > 0 else 0.0
            kk = float(self.kick[min(self.sim_i, len(self.kick) - 1)])
            drive = 1.0 + 0.8 * kk
            for s in range(5): self._step(mode, drive * (1.6 if since < 0.6 else 1.0), hop if s == 0 else 0.0)

    def picture(self, i):
        self.step_to(i)
        t = i / FPS
        c = S / 2
        px = (c - self.half + self.p[:, 0] * 2 * self.half).astype(np.float32)
        py = (c - self.half + self.p[:, 1] * 2 * self.half).astype(np.float32)
        xi = np.clip(px.astype(np.int32), 0, S - 1); yi = np.clip(py.astype(np.int32), 0, S - 1)
        lin = yi * S + xi
        den = np.bincount(lin, minlength=S * S).astype(np.float32).reshape(S, S)
        # each pixel shows the grain on top (the last to land there), so the colours stay speckled like real
        # coloured sand instead of averaging to grey
        top = np.zeros((S * S, 3), np.float32); top[lin] = self.gc
        occ = (den > 0).astype(np.float32)
        top = top.reshape(S, S, 3)
        ob = cv2.GaussianBlur(occ, (0, 0), 0.7)
        col = cv2.GaussianBlur(top, (0, 0), 0.7) / np.maximum(ob, 1e-4)[..., None]
        denb = cv2.GaussianBlur(den, (0, 0), 0.9)
        cov = np.clip(ob * 1.6, 0, 1)
        hs = 1.3 * np.sqrt(denb) + 0.5 * cv2.GaussianBlur(den, (0, 0), 3.0)
        hs = np.minimum(hs, 12.0)
        Hm = self.plate_h + hs * self.plate_m + self.brush * self.plate_m
        Hm = Hm * (1 - self.bolt_m) + self.bolt_h * self.bolt_m
        plate = np.float32(0.018)
        alb = (col * cov[..., None] + plate * (1 - cov[..., None])) * self.plate_m[..., None]
        alb = alb * (1 - self.bolt_m[..., None]) + 0.5 * self.bolt_m[..., None]
        spec = (0.18 * self.plate_m * (1 - cov) + 0.05 * cov).astype(np.float32)
        metal = (np.maximum(self.bolt_m, 0.12 * self.plate_m * (1 - cov))).astype(np.float32)
        out = self.light.shade(Hm.astype(np.float32), alb.astype(np.float32), spec, metal, None)
        return out

    def label(self, i):
        t = i / FPS
        k = self.bar_at(t)
        nt = self.notes[min(k, len(self.notes) - 1)]
        hz = 440.0 * 2 ** ((nt - 69) / 12.0)
        n, m, sg = self.modes[min(k, len(self.modes) - 1)]
        return '%s%d · %d Hz   mode (%d, %d)' % (NOTE_NAMES[nt % 12], nt // 12 - 1, round(hz), n, m)

    def plan(self):
        return dict(palette=self.pal_name, grains_left=int(len(self.p)), figures=len(self.bars) + 1, notes=self.notes, modes=[list(m) for m in self.modes], beats_a_figure=self.B)


# ---------------------------------------------------------------------------------------------------- the video
class Base:
    """The shared video around a scene: black studio, the tray at (540, CY), the optional top line and the credit."""
    STYLE = STYLE
    SCENES, SCENE_ODDS = SCENES, SCENE_ODDS
    CLASSES = {}

    def __init__(self, song_dir, seed, t0, t1):
        self.seed = seed
        self.slug = os.path.basename(os.path.normpath(song_dir))
        t1 = min(t1, t0 + 24.0)
        r = random.Random(seed); self.r = r
        self.scene_name = K.pick('scene', self.SCENES, r, weights=self.SCENE_ODDS)
        self.palette = self.pick_palette(r)
        a = audio.load(self.slug, t0, t1); self.n = a['n']
        self.spb = a['spb']
        self.beat_frames = sorted(f for _, f in a['beats'] if f >= -0.5)
        self.kicks = list(a['kicks']); self.snares = list(a['snares'])
        self.kick = audio.hits(a['kicks'], self.n + 400, 7.0)
        self.bass = np.convolve(a['bass'], np.ones(5) / 5, 'same')
        self.t0 = t0
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.title = song.get('title', self.slug)
        self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        self.light = Light(S)
        r2 = random.Random(seed * 7 + 3)
        self.scene = self.CLASSES[self.scene_name](self, r2)
        self.t1 = t0 + self.n / FPS
        r3 = random.Random(seed * 11 + 5)
        self.line = K.pick('line', ['top', 'none'], r3, weights=[2, 1])
        bank = lines_bank(); opts = bank.get(self.scene_name, [])
        self.says = r3.choice(opts) if (self.line == 'top' and opts) else ''
        self.f_line = font('Figtree.ttf', 46); self.f_credit = font('DejaVuSansMono-Bold.ttf', 28)
        try: self.f_line.set_variation_by_axes([600])
        except Exception: pass
        self.says = wrap(self.says, self.f_line)
        self._first = None
        yy, xx = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32)
        glow = np.exp(-(((xx * 4 - 470) / 720) ** 2 + ((yy * 4 - CY + 80) / 820) ** 2))
        self.bg = cv2.resize(glow * 0.035, (W, H))[..., None].astype(np.float32)
        self.times = []

    def pick_palette(self, r):
        names = sorted(PALETTES)
        return K.pick('palette', names, r, weights=[PALETTE_ODDS[n] for n in names])

    def draw(self, i):
        t = time.time()
        pic = self.scene.picture(i)
        out = np.repeat(self.bg, 3, 2).copy()
        y0 = CY - S // 2
        out[y0:y0 + S] = np.maximum(out[y0:y0 + S], pic)
        out += np.random.default_rng(self.seed * 7919 + i).standard_normal((H, W, 1)).astype(np.float32) * 0.006
        img = (np.clip(tonemap(out), 0, 1) * 255 + 0.5).astype(np.uint8)
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        if self.says:
            d.multiline_text((W / 2, 292), self.says, font=self.f_line, fill=(246, 246, 244), anchor='mm', align='center', spacing=10)
        lab = getattr(self.scene, 'label', None)
        if lab: d.text((W / 2, 1418), lab(i), font=self.scene.f_note, fill=(214, 214, 210), anchor='mm')
        d.text((W / 2, 1476), self.credit, font=self.f_credit, fill=(170, 170, 172), anchor='mm')
        self.times.append(time.time() - t)
        return np.asarray(im)

    def frame(self, i):
        o = self.draw(i)
        if i == 0: self._first = o.copy()
        if i >= self.n - LOOP and self._first is not None:
            a = (i - (self.n - LOOP) + 1) / (LOOP + 1)
            o = (o.astype(np.float32) * (1 - a) + self._first.astype(np.float32) * a).astype(np.uint8)
        return o

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [self.n - 1 if int(x) < 0 else min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = []
            for f in range(max(fs) + 1):
                if f in fs or f == 0:
                    im = self.frame(f)
                    if f in fs: ims.append(Image.fromarray(im).resize((540, 960), Image.LANCZOS))
                elif hasattr(self.scene, 'step_to'): self.scene.step_to(f)
                elif hasattr(self.scene, 'state'): self.scene.state(f / FPS)
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out)
            print('sheet', out, K.record()['knobs'], self.scene.plan(), 'n', self.n, 's/frame %.2f' % (np.mean(self.times) if self.times else 0)); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '10M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '20M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        t_start = time.time()
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, '%.2f s/frame' % ((time.time() - t_start) / (i + 1)), flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['pictures'] = 'simulated and lit in code (%s)' % self.STYLE; rec['plan'] = self.scene.plan()
        rec['plan']['line'] = self.says; rec['plan']['s_per_frame'] = round((time.time() - t_start) / max(self.n, 1), 3)
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'], rec['plan'])


def wrap(line, f, most=940):
    """A title too wide for the screen, broken at the space that leaves its two halves most alike."""
    if not line or '\n' in line or f.getlength(line) <= most: return line
    w = line.split(' ')
    return min((' '.join(w[:k]) + '\n' + ' '.join(w[k:]) for k in range(1, len(w))), key=lambda t: max(f.getlength(x) for x in t.split('\n')), default=line)


class Video(Base):
    CLASSES = {'rake': Rake, 'pendulum': Pendulum, 'chladni': Chladni}


_opener.attach(Video, STYLE, lambda v: dict(scene=v.scene_name))
_credit.attach(Video, STYLE)


def main(V):
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 46.0)
    V(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])


if __name__ == '__main__':
    main(Video)
