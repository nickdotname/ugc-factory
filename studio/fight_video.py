#!/usr/bin/env python3
"""Algorithm Races (algorithm.races), style `fight`: "four strategies, one arena" (2026-12-20, after a reel Dylan
sent). Three to five algorithms start on one grid at once and claim cells, each with its own strategy, at exactly the
same rate; territories run into each other and stop. Who ends up with the most?

    python studio/fight_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1": t0 picks the start bar)
    python studio/fight_video.py SONG_DIR SEED SHEET.png --frames 0,200,400
    CQ_KNOBS='{"lineup":"bfs-dfs-spiral-frontier","shape":"maze"}' forces knobs.

The fight itself is studio/fight_sim.py (one claim each a round, collisions block, deterministic per seed). Here:
  * frame 0 is the arena with every algorithm already creeping out of its start (SLOW), the cards (name, one-line strategy, 0.0%) and the hook
    "who claims the most?", held for one bar so a viewer can pick;
  * the race runs from beat 4 to the landing bar line; how fast it goes follows the song (more cells on kicks and
    snares, a push on every downbeat), and the final standings land exactly on that bar line;
  * then the winner: the others dim, its card lights, "<name> wins" over the arena, held >= 1.5 s; the last 9 frames
    fade into frame 0 so the replay loops.
The time warp is over cells claimed, not rounds, so a long tail where one algorithm fills its last pocket alone goes
by as fast as the rest. Knobs: lineup (the subject), shape, start, palette. The song credit is small, top left, from
frame 0 (OWN_CREDIT in nightly.py: no end card over the result).
"""
import json, math, os, random, subprocess, sys
import cv2
import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, 'mathviz'), os.path.join(HERE, 'csviz')): sys.path.insert(0, p)
import knobs as K
import beat as audio
import core
from core import W, H, FPS, C
import fight_sim as S

core.FONT['mono'] = os.path.join(core.REPO, 'fonts', 'JetBrainsMono-Bold.ttf')

# Line-ups (the `lineup` knob, nightly's SUBJECT): every strategy is in at least three, 3 to 5 a fight.
LINEUPS = ['bfs-dfs-spiral-frontier', 'dfs-open-astar-voronoi', 'wall-levy-bfs-dfs', 'spiral-walk-astar-frontier',
           'voronoi-wall-open-levy', 'open-wall-frontier', 'frontier-levy-walk', 'bfs-dfs-spiral-walk-levy',
           'frontier-levy-voronoi-astar-open']
LINEUP_W = [3, 3, 3, 2, 2, 2, 1, 1, 1]
# 2026-12-20, 8 seeds each over the shape/start odds: none of these has one algorithm winning all eight. Dropped for
# being foregone: bfs-astar-dfs (A* 7/8), spiral-open-wall and bfs-dfs-spiral-walk-wall (wall 6/8, 8/8),
# spiral-open-frontier (open 8/8), bfs-voronoi-levy (Levy 8/8).
SHAPES, SHAPE_W = ['circle', 'square', 'ring', 'maze', 'rocks'], [3, 1, 1, 2, 2]
STARTS, START_W = ['corners', 'cross', 'scatter'], [2, 1, 1]
PALETTES = {    # RGB, five colours each: told apart at a glance, none close to white (the heads are white)
    'neon': [(64, 164, 255), (255, 82, 106), (70, 222, 140), (255, 196, 60), (176, 122, 255)],
    'candy': [(255, 120, 184), (92, 214, 255), (255, 214, 90), (140, 236, 160), (196, 150, 255)],
    'arcade': [(60, 236, 170), (255, 92, 214), (80, 180, 255), (255, 160, 56), (240, 240, 110)],
}
INTRO = 4                 # beats before GO
SLOW = 0.22               # how fast they grow while the question is up, against full speed
CELL = 4                  # px a cell (3 lit + a 1 px seam: the fine grid)
X0, Y0 = 140, 452         # the arena's top left (it is 800 px for 200 cells, 720 for 180)
EMPTY, WALLC = np.array((26, 33, 48), np.float32), np.array((70, 78, 98), np.float32)


def _json(p):
    with open(p) as fh: return json.load(fh)


def credit(song_dir):
    s = _json(os.path.join(song_dir, 'song.json'))
    return '\u266a %s \u2014 %s' % (s.get('title', os.path.basename(os.path.normpath(song_dir))), s.get('artist', 'Close Quarters'))


def lengths(spb):
    """(race beats, hold beats): the hold is the fewest whole beats that give the result 1.8 s on screen (1.5 s clear
    of the 9-frame loop fade); the race is whole bars and the video lands near 18 s, never under 10 s of race."""
    hold = next((h for h in range(2, 9) if h * spb >= 1.8), 8)
    race = max(int(math.ceil(10.0 / (4 * spb))) * 4, int(round((18.0 - (INTRO + hold) * spb) / (4 * spb))) * 4)
    return race, hold


class Fight:
    def __init__(self, song_dir, seed, t0):
        self.song_dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir))
        r = random.Random(seed * 7919 + 13)
        self.lineup = K.pick('lineup', LINEUPS, r, weights=LINEUP_W).split('-')
        self.shape = K.pick('shape', SHAPES, r, weights=SHAPE_W)
        self.layout = K.pick('start', STARTS, r, weights=START_W)
        self.palette = K.pick('palette', sorted(PALETTES), r)
        k = len(self.lineup); self.n = 200 if k <= 4 else 180
        self.sim = S.run(self.lineup, self.shape, self.n, self.layout, seed)
        self.cols = [np.array(c, np.float32) for c in PALETTES[self.palette][:k]]
        # the music
        song = self.song = _json(os.path.join(song_dir, 'song.json'))
        spb = 60.0 / song['tempo']; self.race, self.hold = lengths(spb)
        self.land = INTRO + self.race; nb = self.beats = self.land + self.hold
        dur = sf.info(os.path.join(song_dir, 'master.ogg')).duration
        last = math.floor((audio.beat_of_time(song, dur) - nb - 1) / 4) * 4
        b0 = max(0, min(int(math.ceil(audio.beat_of_time(song, t0) / 4.0 - 1e-6) * 4), last))
        self.b0 = b0; self.ts = audio.time_of_beat(song, b0); self.te = audio.time_of_beat(song, b0 + nb)
        self.nf = int(round((self.te - self.ts) * FPS))
        self.bpos = np.array([audio.beat_of_time(song, self.ts + i / FPS) - b0 for i in range(self.nf)])
        a = audio.load(self.slug, self.ts, self.te)
        self.kick = audio.hits(a['kicks'], self.nf, 8.0) if len(a.get('kicks', [])) else np.zeros(self.nf)
        self.snare = audio.hits(a['snares'], self.nf, 9.0) if len(a.get('snares', [])) else np.zeros(self.nf)
        self.credit = credit(song_dir)
        self.frame = core.Frame(seed)
        self._timeline(); self._static()

    # ---- when -----------------------------------------------------------------------------------------------------
    def _timeline(self):
        """The round shown at every frame. Cells per frame follow the music: a base rate, more on a kick or a snare, a
        push after every downbeat, eased in over the first beat; scaled so the last cell lands on the landing bar."""
        b = self.bpos; sim = self.sim
        down = np.exp(-6.0 * np.mod(b, 4.0))                                  # 1 on each bar line, gone by the next beat
        w = 1.0 + 1.4 * self.kick + 0.8 * self.snare + 1.2 * down
        w *= np.where(b < INTRO, SLOW, SLOW + (1 - SLOW) * np.clip((b - INTRO) / 1.0, 0, 1) ** 1.5) * (b < self.land)      # they creep out from frame 0 (2026-12-22): the first bar was a still
        land_f = int(np.searchsorted(b, self.land))
        cum = np.cumsum(w); cum = cum / max(cum[min(land_f, len(cum) - 1)], 1e-9)
        per = np.bincount(sim.round[sim.round >= 0], minlength=sim.rounds + 1)  # cells claimed in each round
        cc = np.cumsum(per); total = cc[-1]
        want = np.clip(cum, 0, 1) * total
        self.rnd = np.minimum(np.searchsorted(cc, want, side='left'), sim.rounds)
        self.rnd[b >= self.land] = sim.rounds
        self.rnd = np.maximum(self.rnd, 1)
        fin = sim.counts(sim.rounds); self.order = list(np.argsort(-fin, kind='stable')); self.win = int(self.order[0])
        self.fresh = max(1.0, np.median(np.diff(self.rnd[(b > INTRO + 1) & (b < self.land)])) * 2) if self.land > INTRO + 2 else 10.0

    def _static(self):
        sim = self.sim; n = self.n
        yy, xx = np.mgrid[0:n, 0:n]; c = (n - 1) / 2.0
        self.inside = (np.hypot(yy - c, xx - c) <= n / 2.0 - 0.5) if self.shape in ('circle', 'ring', 'rocks') else np.ones((n, n), bool)
        if self.shape == 'ring': self.inside &= ~((np.hypot(yy - c, xx - c) < (n / 2.0 - 0.5) * 0.34) & ~sim.open)
        band = max(4, sim.rounds // 36)
        r = np.maximum(sim.round, 0)
        self.shade = np.where((r // band) % 2 == 0, 1.0, 0.80).astype(np.float32)   # growth rings: the shape of each front
        fr = self.frame; self.vig = np.repeat(np.clip(fr.vig * 255, 0, 255).astype(np.uint8), 3, 2)
        gr = [cv2.resize(fr.grain[g, ..., 0], (W, H), interpolation=cv2.INTER_NEAREST) for g in range(4)]
        self.grain_p = [np.repeat(np.clip(x, 0, 255).astype(np.uint8)[..., None], 3, 2) for x in gr]
        self.grain_n = [np.repeat(np.clip(-x, 0, 255).astype(np.uint8)[..., None], 3, 2) for x in gr]
        self.px = n * CELL
        self.mask_big = np.repeat(np.repeat(self.inside, CELL, 0), CELL, 1)
        self.ay0 = Y0; self.ax0 = (W - self.px) // 2
        cym = self.ay0 + self.px / 2; ys = [self.cxy(*st)[1] for st in sim.starts]       # the hook goes where no start is
        self.hook_y = max((cym + d for d in (0, -110, 110, -190, 190, -260, 260)), key=lambda y: (min(abs(y - t) for t in ys) > 90, -abs(y - cym) if min(abs(y - t) for t in ys) > 90 else min(abs(y - t) for t in ys)))

    # ---- the arena ------------------------------------------------------------------------------------------------
    def cells(self, i):
        sim = self.sim; R = int(self.rnd[i]); b = float(self.bpos[i])
        img = np.empty((self.n, self.n, 3), np.float32); img[:] = EMPTY * (1 + 0.25 * float(np.exp(-6 * (b % 4))) * (INTRO <= b < self.land))
        img[self.inside & ~sim.open] = WALLC
        vis = (sim.round >= 0) & (sim.round <= R)
        if vis.any():
            own = sim.owner[vis]; pal = np.stack(self.cols)
            col = pal[own] * self.shade[vis][:, None]
            age = (R - sim.round[vis]).astype(np.float32)
            hot = np.exp(-age / self.fresh)[:, None] * (b < self.land)
            col = col * (1 - 0.4 * hot) + 255.0 * 0.4 * hot
            if b >= self.land:                                         # the result: the others dim, the winner glows
                e = min(1.0, (b - self.land) / 0.5)
                dim = np.where(own == self.win, 1.0, 1 - 0.55 * e)[:, None]
                col = col * dim
            img[vis] = col
        return img

    def paint_arena(self, i):
        img = np.clip(self.cells(i)[..., ::-1], 0, 255).astype(np.uint8)          # BGR, as the cairo buffer holds it
        big = cv2.resize(img, (self.px, self.px), interpolation=cv2.INTER_NEAREST)
        big[CELL - 1::CELL] >>= 1; big[:, CELL - 1::CELL] >>= 1                   # the 1 px seam: the fine grid
        reg = self.frame.a[self.ay0:self.ay0 + self.px, self.ax0:self.ax0 + self.px, :3]
        np.copyto(reg, big, where=self.mask_big[..., None])

    def finish(self, i):
        """csviz's bloom, vignette and grain, at an eighth of the size for the glow (a third of the cost)."""
        self.frame.surf.flush(); img = self.frame.a[..., :3]
        small = cv2.resize(img, (W // 8, H // 8), interpolation=cv2.INTER_AREA)
        bright = cv2.subtract(small, (70, 70, 70, 0))
        glow = cv2.addWeighted(cv2.GaussianBlur(bright, (0, 0), 3), 0.42, cv2.GaussianBlur(bright, (0, 0), 9), 0.36, 0)
        out = cv2.add(img, cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR))
        out = cv2.multiply(out, self.vig, scale=1 / 255.0)
        g = i % 4; out = cv2.subtract(cv2.add(out, self.grain_p[g]), self.grain_n[g])
        return cv2.cvtColor(out, cv2.COLOR_BGR2RGB)

    def cxy(self, y, x): return self.ax0 + (x + 0.5) * CELL, self.ay0 + (y + 0.5) * CELL

    def markers(self, c, b):
        """Before GO: a pulsing ring on each start, over the hook's pill."""
        for j in range(len(self.lineup)):
            col = tuple(int(v) for v in self.cols[j]); X, Y = self.cxy(*self.sim.starts[j])
            rr = 15 + 6 * math.sin(b * math.pi) ** 2
            c.arc(X, Y, rr + 4, 0, 2 * math.pi); core.fill(c, (8, 10, 16), 0.85)
            c.arc(X, Y, rr, 0, 2 * math.pi); core.stroke(c, col, 4.5)
            c.arc(X, Y, 6.5, 0, 2 * math.pi); core.fill(c, col)

    # ---- the frame ------------------------------------------------------------------------------------------------
    def picture(self, i):
        fr = self.frame; c = fr.begin(); b = float(self.bpos[i]); kick = float(self.kick[i])
        fr.surf.flush(); self.paint_arena(i); fr.surf.mark_dirty()
        sim = self.sim; k = len(self.lineup); R = int(self.rnd[i]); racing = INTRO <= b < self.land; done = b >= self.land
        down = float(np.exp(-5 * (b % 4))) if racing else 0.0
        # arena edge
        p = self.px; x0, y0 = self.ax0, self.ay0; edge = core.mixc(C['dim'], C['white'], 0.25 + 0.55 * down)
        if self.shape in ('circle', 'ring', 'rocks'):
            c.arc(x0 + p / 2, y0 + p / 2, p / 2 + 3, 0, 2 * math.pi); core.stroke(c, edge, 3 + 2 * down)
            if self.shape == 'ring': c.arc(x0 + p / 2, y0 + p / 2, (p / 2) * 0.34 - 2, 0, 2 * math.pi); core.stroke(c, edge, 2.5)
        else:
            core.rrect(c, x0 - 4, y0 - 4, p + 8, p + 8, 10); core.stroke(c, edge, 3 + 2 * down)
        # starts, and the walkers' heads
        hd = sim.heads[min(R, len(sim.heads) - 1)]
        for j in range(k):
            sy, sx = sim.starts[j]; X, Y = self.cxy(sy, sx)
            if b >= INTRO: c.arc(X, Y, 3.2, 0, 2 * math.pi); core.fill(c, (8, 10, 16), 0.9)
            if self.lineup[j] in S.WALKERS and not done:
                hy, hx = hd[j]; X, Y = self.cxy(int(hy), int(hx))
                c.arc(X, Y, 6.5, 0, 2 * math.pi); core.fill(c, C['white'])
                c.arc(X, Y, 6.5, 0, 2 * math.pi); core.stroke(c, (8, 10, 16), 2)
        # header
        core.text(c, '\u266a', 92, 268, 'sym', 26, C['grey'], 0.95, 'l')
        core.text(c, self.credit[2:], 124, 268, 'sans', 26, C['grey'], 0.95, 'l')
        core.text(c, '%d algorithms. 1 arena.' % k, W / 2, 336, 'bold', 64, C['white'])
        core.text(c, 'same speed. different strategies.', W / 2, 396, 'sans', 30, C['grey'])
        core.text(c, 'ARENA \u00b7 %s' % self.shape.upper(), 92, 438, 'mono', 21, C['grey'], 0.9, 'l')
        core.text(c, 'TICK %05d' % R, 988, 438, 'mono', 21, C['grey'], 0.9, 'r')
        # territory bar
        sh = sim.shares(R); claimed = float(sh.sum())
        by = y0 + p + 40
        core.text(c, 'TERRITORY', 92, by - 14, 'mono', 21, C['grey'], 0.9, 'l')
        core.text(c, '%.1f%% claimed' % (100 * claimed), 988, by - 14, 'mono', 21, C['grey'], 0.9, 'r')
        bw = 896; bx = 92
        core.rrect(c, bx, by, bw, 18, 9); core.fill(c, (30, 36, 52))
        c.save(); core.rrect(c, bx, by, bw, 18, 9); c.clip(); x = bx
        for j in range(k):
            w_ = bw * float(sh[j]); c.rectangle(x, by, w_ + 0.5, 18); core.fill(c, tuple(int(v) for v in self.cols[j]), 1.0 if not done or j == self.win else 0.45); x += w_
        c.restore()
        # cards
        rows = (k + 1) // 2; top = by + 40; ch = min(84, (1500 - top - 10 * (rows - 1)) / rows); cw = 443
        for j in range(k):
            col = tuple(int(v) for v in self.cols[j]); cx = 92 + (j % 2) * (cw + 10); cy = top + (j // 2) * (ch + 10)
            if k % 2 == 1 and j == k - 1: cx = (W - cw) / 2
            win = done and j == self.win; fade = 1.0 if not done or win else 0.5
            core.rrect(c, cx, cy, cw, ch, 12); core.fill(c, core.mixc((20, 25, 37), col, 0.16 if win else 0.0), 0.96)
            if win:
                core.rrect(c, cx, cy, cw, ch, 12); core.stroke(c, col, 3 + 2 * float(np.exp(-4 * ((b - self.land) % 2))))
            c.rectangle(cx, cy + 12, 6, ch - 24); core.fill(c, col, fade)
            nm = S.NAME[self.lineup[j]]
            core.text(c, nm, cx + 22, cy + ch * 0.36, 'bold', 31, core.mixc(C['grey'], C['white'], fade), 1.0, 'l')
            ln = 'WINNER' if win else S.LINE[self.lineup[j]]; sz = 22
            while core.text_w(ln, 'sans', sz) > cw - 40 and sz > 15: sz -= 1
            core.text(c, ln, cx + 22, cy + ch * 0.72, 'mono' if win else 'sans', sz, col if win else C['grey'], fade, 'l', track=3 if win else 0)
            core.text(c, '%.1f%%' % (100 * float(sh[j])), cx + cw - 16, cy + ch * 0.36, 'mono', 30, col, fade, 'r')
        # the hook before GO, GO, and the result
        cxm, cym = x0 + p / 2, y0 + p / 2
        if b < INTRO + 0.5:
            a = 1.0 - core.out_cubic((b - INTRO) / 0.4) if b >= INTRO else 1.0
            s = 1.0 + 0.03 * kick
            hy = self.hook_y
            core.rrect(c, cxm - 330, hy - 58, 660, 116, 58); core.fill(c, (8, 10, 16), 0.82 * a)
            core.text(c, 'who claims the most?', cxm, hy - 2, 'bold', 58, C['white'], a, scale=s)
            self.markers(c, b)
        if INTRO <= b < INTRO + 0.9:
            e = core.out_back((b - INTRO) / 0.3); a = 1 - core.out_cubic((b - INTRO - 0.5) / 0.4)
            core.text(c, 'GO', cxm, cym, 'bold', 150, C['yellow'], a, scale=max(0.05, e))
        if done:
            e = core.out_back((b - self.land) / 0.35); col = tuple(int(v) for v in self.cols[self.win])
            fin = sim.shares(sim.rounds)
            core.rrect(c, cxm - 360, cym - 92, 720, 176, 26); core.fill(c, (8, 10, 16), 0.86 * min(1, e))
            nm = S.NAME[self.lineup[self.win]]; sz = 72
            while core.text_w(nm + ' wins', 'bold', sz) > 660 and sz > 40: sz -= 2
            core.text(c, nm + ' wins', cxm, cym - 22, 'bold', sz, col, min(1, e), scale=max(0.05, e))
            core.text(c, '%.1f%% of the arena' % (100 * float(fin[self.win])), cxm, cym + 48, 'semi', 36, C['white'], min(1, e))
        out = self.finish(i)
        tail = self.nf - i
        if tail <= 9:                                                       # fade into frame 0: the replay loops
            if not hasattr(self, '_f0'): self._f0 = self.picture(0).astype(np.float32)
            a = (10 - tail) / 10.0; out = (out.astype(np.float32) * (1 - a) + self._f0 * a).astype(np.uint8)
        return out

    # ---- output ---------------------------------------------------------------------------------------------------
    def sound(self, wav):
        m = os.path.join(self.song_dir, 'master.ogg'); sr = sf.info(m).samplerate
        y, _ = sf.read(m, start=int(self.ts * sr), stop=int(self.te * sr), dtype='float32', always_2d=True)
        fi, fo = int(0.03 * sr), int(0.3 * sr)
        y[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]; y[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        sf.write(wav, y, sr)

    def plan(self):
        fin = self.sim.shares(self.sim.rounds)
        return dict(t0=self.ts, t1=self.te, beats=self.beats, land=self.land, rounds=int(self.sim.rounds),
                    lineup=self.lineup, winner=self.lineup[self.win], shares={nm: round(float(v), 4) for nm, v in zip(self.lineup, fin)})

    def video(self, out):
        part, wav = out[:-4] + '.part.mp4', out[:-4] + '.wav'
        self.sound(wav)
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'),
                              '-pix_fmt', 'yuv420p', '-movflags', '+faststart', part], stdin=subprocess.PIPE)
        for i in range(self.nf):
            p.stdin.write(self.picture(i).tobytes())
            if i % 120 == 0: print(i, '/', self.nf, flush=True)
        p.stdin.close(); p.wait()
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', part, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                            '-shortest', '-movflags', '+faststart', out])
        os.remove(part); os.remove(wav)
        if r.returncode: sys.exit('mux failed')
        with open(out[:-4] + '.json', 'w') as fh: json.dump(dict(K.record(), plan=self.plan(), own_credit=True), fh)
        print('done', out, K.record()['knobs'], '%.1f s' % (self.te - self.ts), self.plan()['shares'])

    def sheet(self, out, frames):
        from PIL import Image
        fs = [min(int(x), self.nf - 1) for x in frames]
        ims = [Image.fromarray(self.picture(i)).resize((W // 2, H // 2)) for i in fs]
        s = Image.new('RGB', (W // 2 * len(ims), H // 2))
        for j, im in enumerate(ims): s.paste(im, (j * W // 2, 0))
        s.save(out); print('sheet', out, K.record()['knobs'], 'n=%d' % self.nf, 'land frame', int(np.searchsorted(self.bpos, self.land)), self.plan()['shares'])


if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 23.0
    f = Fight(song_dir, seed, t0)
    if '--frames' in sys.argv: f.sheet(out, sys.argv[sys.argv.index('--frames') + 1].split(','))
    else: f.video(out)
