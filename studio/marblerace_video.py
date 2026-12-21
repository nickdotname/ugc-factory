#!/usr/bin/env python3
"""physics.bounce.lab, style `marblerace`: six marbles, one drop, first over the line (2026-12-21 review).

    python studio/marblerace_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1": t0 picks the start bar)
    python studio/marblerace_video.py SONG_DIR SEED SHEET.png --frames 0,300,900

Why: the page's winners (rings, "can you stop this?", the exact pour) all hold one question open until the last second.
A race holds it best, and you pick a side in the first one: six colours at a gate, a course falling away under them.

The race is simulated (numba, 960 steps a second): equal marbles, gravity, rolling friction, elastic knocks, against a
course put together from pieces (pegs, ramps, spinners, bumpers, gates). The song is in the physics, not only on top:
the gate opens on a beat, the spinners turn a quarter on every beat, and the bumpers kick only while a kick drum sounds.
The finish line is where the leader is on the closing bar line, so the race always ends on the bar. What is chosen is the
course: of the drops tried, one is kept with a close finish and a leader who was not leading earlier. Nothing is steered.

Knobs: palette (the subject), first (the first piece of the course). 60 frames a second, like the page's other sims.
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from numba import njit
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
for p in (HERE, os.path.join(HERE, 'mathviz')): sys.path.insert(0, p)
import knobs as K
import beat as audio
import soundfile as sf

W, H, FPS = 1080, 1920, 60; audio.FPS = FPS
SUB, RAD, G = 16, 29.0, 1500.0                  # physics steps a frame, a marble's radius (px), px/s^2
X0, X1 = 130.0, 950.0                           # the course's walls
NAMES = ['RED', 'BLUE', 'GREEN', 'YELLOW', 'PINK', 'WHITE']
COLS = [(240, 60, 64), (52, 132, 255), (52, 208, 110), (255, 204, 40), (255, 112, 196), (238, 242, 248)]
PALETTES = {    # background top, bottom; the course; the moving parts; the bumpers
    'midnight': ((13, 17, 34), (30, 20, 58), (104, 118, 172), (255, 176, 66), (120, 232, 255)),
    'forest': ((9, 32, 33), (12, 58, 50), (102, 164, 144), (255, 194, 92), (255, 122, 108)),
    'dusk': ((42, 20, 52), (92, 38, 60), (190, 130, 150), (255, 210, 110), (120, 220, 235)),
    'slate': ((24, 28, 34), (44, 51, 62), (132, 146, 166), (255, 142, 66), (128, 238, 178)),
}
PIECES = ['pegs', 'ramps', 'spinners', 'bumpers', 'gate', 'islands']
GAP = 190.0                                     # clear fall between two pieces: where a finish line can be


@njit(cache=False)
def simulate(pos, vel, seg, circ, spin, kick, quarter, frames, start, out):
    """pos, vel (m, 2); seg (s, 4) capsules of radius 9; circ (c, 4) x y r fires; spin (k, 4) x y arm direction."""
    m = len(pos); dt = 1.0 / (FPS * SUB); n = len(kick)
    for f in range(frames):
        th = quarter[f]; w = (quarter[min(f + 1, frames - 1)] - quarter[max(f - 1, 0)]) * FPS / 2
        for s in range(SUB):
            for a in range(m):
                vel[a, 1] += G * dt; vel[a, 0] *= 1 - 0.10 * dt; vel[a, 1] *= 1 - 0.38 * dt
                pos[a, 0] += vel[a, 0] * dt; pos[a, 1] += vel[a, 1] * dt
                if f < start and pos[a, 1] > 700 - RAD: pos[a, 1] = 700 - RAD; vel[a, 1] *= -0.2; vel[a, 0] *= 0.98
                if pos[a, 0] < X0 + RAD: pos[a, 0] = X0 + RAD; vel[a, 0] = abs(vel[a, 0]) * 0.6
                if pos[a, 0] > X1 - RAD: pos[a, 0] = X1 - RAD; vel[a, 0] = -abs(vel[a, 0]) * 0.6
                for q in range(len(seg) + 2 * len(spin)):
                    if q < len(seg):
                        ax, ay, bx, by = seg[q, 0], seg[q, 1], seg[q, 2], seg[q, 3]; cx = cy = 0.0; om = 0.0
                        if pos[a, 1] < min(ay, by) - 60 or pos[a, 1] > max(ay, by) + 60: continue
                    else:
                        k = (q - len(seg)) // 2; cx, cy = spin[k, 0], spin[k, 1]
                        if abs(pos[a, 1] - cy) > spin[k, 2] + 60: continue
                        an = th * spin[k, 3] + (q - len(seg)) % 2 * math.pi / 2; om = w * spin[k, 3]
                        dx, dy = math.cos(an) * spin[k, 2], math.sin(an) * spin[k, 2]; ax, ay, bx, by = cx - dx, cy - dy, cx + dx, cy + dy
                    ux, uy = bx - ax, by - ay; t = ((pos[a, 0] - ax) * ux + (pos[a, 1] - ay) * uy) / (ux * ux + uy * uy); t = min(1.0, max(0.0, t))
                    px, py = ax + t * ux, ay + t * uy; nx, ny = pos[a, 0] - px, pos[a, 1] - py; d = math.sqrt(nx * nx + ny * ny) + 1e-9
                    if d < RAD + 9:
                        nx /= d; ny /= d; pos[a, 0] = px + nx * (RAD + 9); pos[a, 1] = py + ny * (RAD + 9)
                        sx, sy = -om * (py - cy), om * (px - cx); vn = (vel[a, 0] - sx) * nx + (vel[a, 1] - sy) * ny
                        if vn < 0: vel[a, 0] -= 1.42 * vn * nx; vel[a, 1] -= 1.42 * vn * ny
                for q in range(len(circ)):
                    nx, ny = pos[a, 0] - circ[q, 0], pos[a, 1] - circ[q, 1]; r = circ[q, 2] + RAD
                    if abs(ny) > r or nx * nx + ny * ny > r * r: continue
                    d = math.sqrt(nx * nx + ny * ny) + 1e-9; nx /= d; ny /= d; pos[a, 0] = circ[q, 0] + nx * r; pos[a, 1] = circ[q, 1] + ny * r
                    vn = vel[a, 0] * nx + vel[a, 1] * ny
                    if vn < 0: vel[a, 0] -= 1.55 * vn * nx; vel[a, 1] -= 1.55 * vn * ny
                    if circ[q, 3] > 0 and kick[min(f, n - 1)] > 0.55 and vel[a, 0] * nx + vel[a, 1] * ny < 520: vel[a, 0] += 620 * nx; vel[a, 1] += 620 * ny
            for a in range(m):
                for b in range(a + 1, m):
                    nx, ny = pos[b, 0] - pos[a, 0], pos[b, 1] - pos[a, 1]; d2 = nx * nx + ny * ny
                    if d2 >= 4 * RAD * RAD or d2 < 1e-9: continue
                    d = math.sqrt(d2); nx /= d; ny /= d; o = (2 * RAD - d) / 2
                    pos[a, 0] -= nx * o; pos[a, 1] -= ny * o; pos[b, 0] += nx * o; pos[b, 1] += ny * o
                    vn = (vel[b, 0] - vel[a, 0]) * nx + (vel[b, 1] - vel[a, 1]) * ny
                    if vn < 0:
                        j = 0.92 * vn; vel[a, 0] += j * nx; vel[a, 1] += j * ny; vel[b, 0] -= j * nx; vel[b, 1] -= j * ny
        out[f] = pos


def course(r, first, length=15000):
    """(segments, circles, spinners, the clear stretches between pieces) down from y 900."""
    seg, circ, spin, clear = [], [], [], []; y = 860.0; last = None; mid = (X0 + X1) / 2
    while y < length:
        kind = first if last is None else r.choice([p for p in PIECES if p != last]); last = kind; flip = r.choice([-1, 1])
        X = lambda x: mid + flip * (x - mid)
        if kind == 'pegs':
            rows = r.choice([5, 6])
            for j in range(rows):
                n = 6 if j % 2 else 5
                for k in range(n): circ.append((X0 + (k + (0.5 if j % 2 else 1.0)) * (X1 - X0) / 6 + r.uniform(-8, 8), y + 40 + 128 * j, 15, 0))
            y += 128 * rows
        elif kind == 'ramps':
            for j in range(4):
                a, b = (X0, X1 - 165) if j % 2 == 0 else (X1, X0 + 165); seg.append((X(a), y + 175 * j, X(b), y + 175 * j + 185)); circ.append((X(b), y + 175 * j + 185, 13, 0))
            y += 175 * 3 + 200
        elif kind == 'spinners':
            for j, (cx, cy) in enumerate(((X0 + 190, 150), (X1 - 190, 150), (mid, 420), (X0 + 160, 660), (X1 - 160, 660))): spin.append((cx, y + cy, 150 if j != 2 else 165, -1 if j % 2 else 1))
            y += 800
        elif kind == 'bumpers':
            for cx, cy, rr in ((mid, 90, 74), (X0 + 170, 260, 62), (X1 - 170, 260, 62), (mid, 440, 66), (X0 + 130, 600, 56), (X1 - 130, 600, 56)): circ.append((cx, y + cy, rr, 1))
            y += 690
        elif kind == 'gate':
            c = mid + flip * r.uniform(40, 170); seg += [(X0, y, c - 78, y + 300), (X1, y, c + 78, y + 300), (c - 78, y + 300, c - 78, y + 400), (c + 78, y + 300, c + 78, y + 400)]
            circ.append((c, y + 540, 46, 1)); y += 610
        else:
            for j, (cx, cy) in enumerate(((X0 + 205, 60), (X1 - 205, 60), (mid, 250), (X0 + 160, 440), (X1 - 160, 440))):
                seg += [(cx - 94, y + cy + 74, cx, y + cy), (cx, y + cy, cx + 94, y + cy + 74)]
            y += 560
        clear.append((y + 10, y + GAP - 30)); y += GAP
    return tuple(np.array(v, float).reshape(-1, 4) for v in (seg, circ, spin)) + (clear,)


def lengths(spb):
    """Beats from the gate to the closing bar, and after it: about 14 s of race, 2.2 s of result."""
    return max(2, int(round(14.0 / (4 * spb)))) * 4, next(h for h in range(2, 20) if h * spb >= 2.2)


class Race:
    def __init__(self, song_dir, seed, t0):
        self.dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir)); r = random.Random(seed * 7919 + 5)
        self.palette = K.pick('palette', sorted(PALETTES), r); self.first = K.pick('first', PIECES, r); self.P = PALETTES[self.palette]
        with open(os.path.join(song_dir, 'song.json')) as fh: song = json.load(fh)
        spb = 60.0 / song['tempo']; race, hold = lengths(spb); pre = next(b for b in range(1, 9) if b * spb >= 0.9); nb = pre + race + hold
        dur = sf.info(os.path.join(song_dir, 'master.ogg')).duration; last = math.floor((audio.beat_of_time(song, dur) - nb - 1) / 4) * 4
        bar = max(4, min(int(math.ceil(audio.beat_of_time(song, t0) / 4.0 - 1e-6) * 4) + 4, last)); b0 = bar - pre                # the gate opens on a bar line
        self.ts, self.te = audio.time_of_beat(song, b0), audio.time_of_beat(song, b0 + nb); self.n = int(round((self.te - self.ts) * FPS))
        self.start, self.land = (int(round((audio.time_of_beat(song, b0 + b) - self.ts) * FPS)) for b in (pre, pre + race))
        self.beat = np.array([audio.beat_of_time(song, self.ts + i / FPS) - b0 for i in range(self.n)])
        a = audio.load(self.slug, self.ts, self.te); self.kick = audio.hits(a['kicks'], self.n, 7.0) if len(a.get('kicks', [])) else np.exp(-5 * (self.beat % 1.0))
        u = np.minimum(1, (self.beat % 1.0) / 0.45); self.quarter = (np.floor(self.beat) + u * u * (3 - 2 * u)) * math.pi / 2                # a quarter turn a beat
        self.title, self.artist = song.get('title', self.slug), song.get('artist', 'Close Quarters')
        self.drop(seed); self.stage()

    def drop(self, seed, tries=140):
        """Drops until one ends the way a race should: a clear stretch at the closing bar, the first two close, the lead changing late."""
        best = None; out = np.zeros((self.n, 6, 2))
        for t in range(tries):
            r = random.Random(seed * 1009 + t); parts = course(r, self.first); xs = [X0 + 95 + k * (X1 - X0 - 190) / 5 for k in range(6)]; r.shuffle(xs)
            pos = np.array([(x + r.uniform(-4, 4), 700 - RAD) for x in xs]); vel = np.array([(r.uniform(-40, 40), 0.0) for _ in xs]); begin = (pos.copy(), vel.copy())
            simulate(pos, vel, parts[0], parts[1], parts[2], self.kick, self.quarter, self.n, self.start, out)
            y = out[:, :, 1]; order = np.argsort(-y[self.land]); line = y[self.land, order[0]]
            if not any(a <= line <= b for a, b in parts[3]) or y[:self.land].max() >= line: continue
            lead = np.argmax(y[self.start + 40:self.land], 1); swaps = int((np.diff(lead) != 0).sum()); gap = line - y[self.land, order[1]]; k = len(lead)
            slow = max(float(np.sum(np.abs(np.diff(y[self.start:self.land, m])) < 0.35)) for m in range(6)) / FPS                   # a marble stuck somewhere
            score = min(swaps, 9) * 0.25 + 1.6 * (lead[int(k * 0.85)] != order[0]) + 0.8 * (lead[int(k * 0.5)] != order[0]) - gap / 90 - (y[self.land].max() - y[self.land, order[4]]) / 2500 - 0.6 * max(0, slow - 2)
            if best is None or score > best[0]: best = (score, parts, begin, order, line, swaps, gap)
        if best is None: print('not rendered: no drop ended in the clear'); sys.exit(3)
        _, parts, (pos, vel), self.order, self.line, self.swaps, self.gap = best; self.win = int(self.order[0])
        # past the line there is only a tray: nobody has been there before the closing bar, so the race itself is the same
        seg, circ, spin = (p[p[:, 1] < self.line] for p in parts[:3]); seg = np.vstack([seg, [(X0, self.line + 430, X1, self.line + 430)]])
        self.parts = (seg, circ, spin, parts[3]); self.path = np.zeros((self.n, 6, 2)); simulate(pos, vel, seg, circ, spin, self.kick, self.quarter, self.n, self.start, self.path)
        self.line = float(self.path[self.land, :, 1].max())

    def stage(self):
        self.lead_y = self.path[:, :, 1].max(1); second = np.sort(self.path[:, :, 1], 1)[:, -3]; want = np.minimum(0.65 * self.lead_y + 0.35 * second, self.line - 60) - 960
        want[:self.start] = want[self.start]; cam = np.empty(self.n); cam[0] = want[0]; v = 0.0
        for i in range(1, self.n): v += (want[i] - cam[i - 1]) * 0.010 - v * 0.19; cam[i] = cam[i - 1] + v
        self.cam = np.maximum(np.minimum(cam, self.lead_y - 640), self.lead_y - 1330)                                                # the leader is always in the picture
        t, b = (np.array(c, np.float32) for c in self.P[:2]); u = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]; g = t * (1 - u) + b * u
        self.bg = np.broadcast_to(g, (H, W, 3)).astype(np.uint8).copy(); f = lambda n, s: ImageFont.truetype(os.path.join(REPO, 'fonts', n), s)
        self.f_big, self.f_mid, self.f_num = f('Montserrat-ExtraBold.ttf', 78), f('Montserrat-ExtraBold.ttf', 40), f('Montserrat-ExtraBold.ttf', 30)
        self.f_small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 26) if os.path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else f('Figtree.ttf', 26)
        s = int(RAD * 2 * 4); yy, xx = np.mgrid[0:s, 0:s].astype(np.float32) / s * 2 - 1; rr = np.sqrt(xx * xx + yy * yy); z = np.sqrt(np.clip(1 - rr * rr, 0, 1))
        lit = np.clip(0.50 + 0.62 * (-0.45 * xx - 0.6 * yy + 0.62 * z), 0.25, 1.15)[..., None]; hot = np.exp(-((xx + 0.36) ** 2 + (yy + 0.42) ** 2) / 0.035)[..., None]; self.balls = []
        for c in COLS:                                                                                                                  # a lit glass marble with a swirl
            sw = (np.sin(5 * xx + 3 * np.sin(3 * yy)) > 0.55)[..., None]; base = np.array(c, np.float32) * (1 - 0.28 * sw) + 40 * sw
            im = np.clip(base * lit + 235 * hot, 0, 255); al = np.clip((1 - rr) * s / 4, 0, 1)[..., None]
            self.balls.append(cv2.resize(np.concatenate([im * al, al * 255], 2), (62, 62), interpolation=cv2.INTER_AREA))

    def places(self, i):
        return list(np.argsort(-self.path[i, :, 1], kind='stable')) if i > self.start else list(range(6))

    def ball(self, f, m, x, y, k=1.0):
        b = self.balls[m] if k == 1.0 else cv2.resize(self.balls[m], None, fx=k, fy=k, interpolation=cv2.INTER_AREA); h = b.shape[0]; x0, y0 = int(round(x - h / 2)), int(round(y - h / 2))
        ya, yb, xa, xb = max(0, y0), min(H, y0 + h), max(0, x0), min(W, x0 + h)
        if ya >= yb or xa >= xb: return
        s = b[ya - y0:yb - y0, xa - x0:xb - x0]; f[ya:yb, xa:xb] = (f[ya:yb, xa:xb] * (1 - s[..., 3:] / 255) + s[..., :3]).astype(np.uint8)

    def raw(self, i):
        f = self.bg.copy(); cam = self.cam[i]; seg, circ, spin, _ = self.parts; _, _, wall, move, bump = self.P; k = float(self.kick[i]); Y = lambda y: y - cam; pt = lambda x, y: (int(round(x * 8)), int(round(y * 8)))
        dots = int(-(cam * 0.5) % 120)
        for y in range(dots - 120, H, 120): f[max(0, y):max(0, y + 2), 60:W - 60] = np.minimum(255, f[max(0, y):max(0, y + 2), 60:W - 60].astype(int) + 7).astype(np.uint8)   # depth: lines drifting at half speed
        dark = tuple(int(v * 0.42) for v in wall)
        def bar(a, b, col, w, sh=True):
            if sh: cv2.line(f, pt(a[0], a[1] + 9), pt(b[0], b[1] + 9), dark if col == wall else tuple(int(v * 0.42) for v in col), w, cv2.LINE_AA, 3)
            cv2.line(f, pt(*a), pt(*b), col, w, cv2.LINE_AA, 3)
        for x in (X0 - 10, X1 + 10): bar((x, -40), (x, H + 40), wall, 20, False)
        if cam < 800 and i < self.start: bar((X0, 709), (X1, 709 - 0), move, 18) if False else bar((X0, 709 - cam), (X1, 709 - cam), move, 18)
        elif cam < 800:
            u = min(1.0, (i - self.start) / 10.0); mid = (X0 + X1) / 2; half = (X1 - X0) / 2 * (1 - u)                                 # the gate slides open both ways
            if u < 1: bar((X0, 709 - cam), (X0 + half, 709 - cam), move, 18); bar((X1 - half, 709 - cam), (X1, 709 - cam), move, 18)
        ly = Y(self.line + RAD)
        if -40 < ly < H + 40:                                                                                                           # the chequered line
            for q in range(2):
                for c in range(41): cv2.rectangle(f, (int(X0 + c * 20), int(ly + q * 20)), (int(X0 + c * 20 + 19), int(ly + q * 20 + 19)), (246, 246, 246) if (c + q) % 2 else (22, 22, 26), -1)
        for a in seg:
            if -300 < Y(a[1]) < H + 60: bar((a[0], Y(a[1])), (a[2], Y(a[3])), wall, 18)
        for x, y, r, fire in circ:
            y = Y(y)
            if not -120 < y < H + 120: continue
            if not fire: cv2.circle(f, pt(x, y + 6), int(r * 8), dark, -1, cv2.LINE_AA, 3); cv2.circle(f, pt(x, y), int(r * 8), wall, -1, cv2.LINE_AA, 3); continue
            g = 1 + 0.10 * k; cv2.circle(f, pt(x, y + 9), int(r * g * 8), tuple(int(v * 0.4) for v in bump), -1, cv2.LINE_AA, 3); cv2.circle(f, pt(x, y), int(r * g * 8), tuple(int(v * (0.62 + 0.38 * k)) for v in bump), -1, cv2.LINE_AA, 3)
            cv2.circle(f, pt(x, y), int(r * 0.62 * g * 8), tuple(int(min(255, v * 0.5 + 200 * k)) for v in bump), 6, cv2.LINE_AA, 3)
        for x, y, L, d in spin:
            y = Y(y)
            if not -220 < y < H + 220: continue
            for q in (0, 1):
                an = self.quarter[i] * d + q * math.pi / 2; dx, dy = math.cos(an) * L, math.sin(an) * L; bar((x - dx, y - dy), (x + dx, y + dy), move, 18)
            cv2.circle(f, pt(x, y), 20 * 8, tuple(int(v * 0.6) for v in move), -1, cv2.LINE_AA, 3)
        order = self.places(i)
        for m in reversed(order):                                                                                                       # trails, then the marbles
            tail = self.path[max(0, i - 16):i + 1, m]
            for q in range(1, len(tail)): 
                a = (q / len(tail)) ** 2 * 0.5; p0, p1 = tail[q - 1], tail[q]
                col = tuple(int(v) for v in np.array(COLS[m]) * a + np.array(self.bg[min(H - 1, max(0, int(Y(p1[1]))))][500]) * (1 - a)); cv2.line(f, pt(p0[0], Y(p0[1])), pt(p1[0], Y(p1[1])), col, max(1, int(30 * q / len(tail))), cv2.LINE_AA, 3)
        for m in reversed(order): self.ball(f, m, self.path[i, m, 0], Y(self.path[i, m, 1]))
        return self.board(f, i, order)

    def board(self, f, i, order):
        """The title, the running order (each marble slides to its new place) and the result."""
        u = np.linspace(1, 0, 180, dtype=np.float32)[:, None, None]; f[400:580] = (f[400:580] * (1 - 0.86 * u) + np.array(self.P[0], np.float32) * 0.86 * u).astype(np.uint8); f[:400] = (f[:400] * 0.14 + np.array(self.P[0], np.float32) * 0.86).astype(np.uint8)
        slot = np.zeros(6); back = range(max(0, i - 11), i + 1)
        for j in back:
            for q, m in enumerate(self.places(j)): slot[m] += q / len(back)
        done = i >= self.land; im = Image.fromarray(f); d = ImageDraw.Draw(im)
        s = 'WHICH ONE WINS?' if not done else NAMES[self.win] + ' WINS'; col = (255, 255, 255) if not done else COLS[self.win]
        d.text((W / 2, 292), s, font=self.f_big, fill=col, anchor='mm', stroke_width=5, stroke_fill=(8, 8, 14))
        for q in range(6): d.text((205 + 134 * q, 452), str(q + 1), font=self.f_num, fill=(255, 255, 255) if q == 0 else (170, 176, 196), anchor='mm')
        d.text((W / 2, 1490), '♪ %s — %s' % (self.title, self.artist), font=self.f_small, fill=(226, 230, 240), anchor='mm', stroke_width=3, stroke_fill=(10, 10, 16))
        left = self.line - self.lead_y[i]
        if self.start < i < self.land and left < 1500: d.text((W / 2, 520), 'FINAL STRETCH', font=self.f_mid, fill=self.P[3], anchor='mm', stroke_width=4, stroke_fill=(8, 8, 14))
        f = np.asarray(im).copy()
        for m in np.argsort(-slot): self.ball(f, m, 205 + 134 * slot[m], 392, 1.55 if (done and m == self.win) or (not done and slot[m] < 0.5 and i > self.start) else 1.2)
        return f

    def frame(self, i):
        i = min(i, self.n - 1); f = self.raw(i); k = i - (self.n - 14)
        if k >= 0:
            if not hasattr(self, '_f0'): self._f0 = self.raw(0).astype(np.float32)
            u = (k + 1) / 15; f = (f * (1 - u) + self._f0 * u).astype(np.uint8)
        return f

    def plan(self):
        return dict(t0=self.ts, t1=self.te, winner=NAMES[self.win], order=[NAMES[m] for m in self.order], lead_changes=self.swaps, gap_px=round(float(self.gap), 1), pieces=self.first)

    def sheet(self, out, fs):
        ims = [Image.fromarray(self.frame(int(x))).resize((540, 960), Image.LANCZOS) for x in fs]; s = Image.new('RGB', (540 * len(ims), 960))
        for j, im in enumerate(ims): s.paste(im, (540 * j, 0))
        s.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames, gate', self.start, 'line', self.land, self.plan())

    def video(self, out):
        tmp, aud = out[:-4] + '.part.mp4', out[:-4] + '.m4a'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'),
                              '-crf', os.environ.get('CQ_CRF', '19'), '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 180 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait(); audio.audio_clip(self.slug, self.ts, self.te, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out]); os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        with open(out[:-4] + '.json', 'w') as fh: json.dump(dict(K.record(), plan=self.plan(), own_credit=True), fh)
        print('done', out, K.record()['knobs'], self.plan())


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); v = Race(sys.argv[1], int(sys.argv[2]), float(w.split(',')[0]) if w else 23.0); out = sys.argv[3]
    if '--frames' in sys.argv: v.sheet(out, sys.argv[sys.argv.index('--frames') + 1].split(','))
    else: v.video(out)
