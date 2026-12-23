#!/usr/bin/env python3
"""Which beat do you feel? Two neon dancers move to the same Close Quarters song, one on every beat and one on every
other beat (the music-theory page, style `feel`, 2026-12-18).

    python studio/feel_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1")
    python studio/feel_video.py SONG_DIR SEED SHEET.png --frames 20,200,400
    CQ_KNOBS='{"ask":"nod","moves":"pump"}' forces knobs.

After a reel Dylan sent (2026-12-18, @thebasstheory.co "WHICH BEAT DO YOU FEEL?", 720 x 1280, 15 s): a dark card in
corner brackets, a small header (brand, series number), a two-line question, two side-by-side panels (A cyan, B pink)
each with its BPM, what the dancer follows, a neon stick dancer on a floor line and four beat-in-bar dots; under them
one mono line, two tick rows with a playhead sweeping across them, and "A / B" turning into "OR BOTH? LISTEN AGAIN."
before an outro card. Ours keeps that page and draws everything again for our songs:

* The numbers are true. The A dancer moves on every beat of the song (its tempo from song.json), the B dancer on every
  other beat. Under 115 BPM the pair is every 8th note against every beat instead (A = twice the tempo), so a slow
  hip-hop song is never sold as 52 BPM. Every move lands on the song's own beat grid (studio/mathviz/beat.py).
* No question to the comments: the last line is "OR BOTH? LISTEN AGAIN." (a rewatch, not a comment ask), and the
  outro is the song credit, not a handle.
* Since 2026-12-21 the panels take turns: it was one unchanging page for 15 s. Since 2026-12-22 the first turn is on
  frame 0 (NOD WITH A.) and changes after a bar.
Knobs: ask (the question), moves (the A dancer's move set), accent (the colour pair)."""
import json, math, os, random, subprocess, sys
import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, 'mathviz'), os.path.join(HERE, 'csviz')): sys.path.insert(0, p)
import knobs as K
import beat as audio
import core
import duo
from core import W, H, FPS, text, text_w, rrect, rgb, clamp, out_cubic, smooth, lerp, mixc

core.FONT['jb'] = os.path.join(core.REPO, 'fonts', 'JetBrainsMono-Bold.ttf')
S = W / 720.0                                     # the reference is laid out at 720 wide; we draw at 1080

BRAND = 'SONIC DANCER'
ASKS = {'feel': ('WHICH BEAT', 'DO YOU FEEL?'), 'nod': ('WHERE DOES', 'YOUR HEAD NOD?'),
        'move': ('WHICH ONE', 'MOVES YOU?'), 'count': ('WHAT ARE YOU', 'COUNTING?')}
ACCENTS = {'duo': (duo.BLUE, duo.RED), 'neon': ((62, 222, 236), (255, 62, 142)), 'acid': ((170, 255, 70), (176, 96, 255)),
           'sunset': ((255, 170, 50), (70, 140, 255))}
BG = (9, 10, 18)
WHITE, GREY = (238, 240, 246), (128, 132, 150)


# ---- the dancer: angles, forward kinematics, poses ------------------------------------------------------------------
L = dict(torso=118, neck=20, head=36, sh=22, hipw=14, ua=66, fa=62, th=86, sn=84)


def mirror(p):
    q = dict(lean=-p['lean'], head=-p['head'], dip=p['dip'], shift=-p.get('shift', 0))
    for a, b in (('lu', 'ru'), ('ll', 'rl'), ('lt', 'rt'), ('ls', 'rs')):
        q[a], q[b] = -p[b], -p[a]
    return q


def P(lean, head, lu, ll, ru, rl, lt, ls, rt, rs, dip=0, shift=0):
    return dict(lean=lean, head=head, lu=lu, ll=ll, ru=ru, rl=rl, lt=lt, ls=ls, rt=rt, rs=rs, dip=dip, shift=shift)


# angles in degrees from straight down; + points to screen right. Left limbs are the screen-left ones.
_A1 = P(-7, 9, -58, -132, 38, 92, -22, 4, 26, 2, 0, -6)        # left forearm up, right arm out low
_A2 = P(6, -7, -28, 14, 62, 128, -6, 14, 34, -16, 16, 6)       # dip, right hand up
MOVES = {
    'shuffle': [_A1, _A2, mirror(_A1), mirror(_A2)],
    'pump': [P(0, 6, -160, -175, 30, 20, -16, 6, 16, -6, 4), P(2, -4, -20, -10, 30, 15, -14, 10, 14, -10, 18),
             mirror(P(0, 6, -160, -175, 30, 20, -16, 6, 16, -6, 4)), mirror(P(2, -4, -20, -10, 30, 15, -14, 10, 14, -10, 18))],
    'twostep': [P(-5, 6, -24, -60, 30, 70, -30, -6, 8, 0, 6, -18), P(4, -4, -30, -70, 26, 60, -10, 8, 26, 8, 14, 0),
                P(5, -6, -30, -70, 24, 60, -8, 0, 30, 6, 6, 18), P(-4, 4, -26, -60, 30, 70, -26, -8, 10, -8, 14, 0)],
    'rock': [P(-10, 10, -40, -100, 40, 100, -18, 8, 18, -8, 6, -4), P(10, -10, -40, -100, 40, 100, -18, 8, 18, -8, 18, 4),
             P(-12, 8, -70, -150, 20, 40, -20, 6, 20, -6, 6, -6), P(12, -8, -20, -40, 70, 150, -20, 6, 20, -6, 18, 6)],
}
# B: half time, heavy. A deep bend on the hit and a slow lean, arms loose.
B_MOVES = [P(-3, 12, -26, 10, 40, 110, -24, 18, 22, -18, 30, -4), P(8, -6, -18, -30, 22, -4, -18, 8, 18, -10, 6, 6),
           P(3, 12, -40, -110, 26, -10, -22, 18, 24, -18, 30, 4), P(-8, -6, -22, 4, 18, 30, -18, 10, 18, -8, 6, -6)]


def ang(d): r = math.radians(d); return math.sin(r), math.cos(r)


def fk(p, scale):
    """Joint positions with the hips at (0, 0), y down."""
    k = {n: v * scale for n, v in L.items()}
    hip = np.array([p.get('shift', 0) * scale, 0.0])
    s, c = ang(180 + p['lean']); chest = hip + k['torso'] * np.array([s, c])
    s2, c2 = ang(180 + p['lean'] + p['head'] * 0.5); neck = chest + k['neck'] * np.array([s2, c2])
    s3, c3 = ang(180 + p['lean'] + p['head']); headc = neck + k['head'] * np.array([s3, c3])
    perp = np.array([math.cos(math.radians(p['lean'])), math.sin(math.radians(p['lean']))])
    ls_, rs_ = chest - perp * k['sh'], chest + perp * k['sh']
    le = ls_ + k['ua'] * np.array(ang(p['lu'])); lh = le + k['fa'] * np.array(ang(p['ll']))
    re = rs_ + k['ua'] * np.array(ang(p['ru'])); rh = re + k['fa'] * np.array(ang(p['rl']))
    lhip, rhip = hip - np.array([k['hipw'], 0]), hip + np.array([k['hipw'], 0])
    lk = lhip + k['th'] * np.array(ang(p['lt'])); lf = lk + k['sn'] * np.array(ang(p['ls']))
    rk = rhip + k['th'] * np.array(ang(p['rt'])); rf = rk + k['sn'] * np.array(ang(p['rs']))
    return dict(hip=hip, chest=chest, neck=neck, headc=headc, ls=ls_, le=le, lh=lh, rs=rs_, re=re, rh=rh,
                lhip=lhip, lk=lk, lf=lf, rhip=rhip, rk=rk, rf=rf, r=k['head'])


def blend(a, b, t): return {n: lerp(a.get(n, 0), b.get(n, 0), t) for n in set(a) | set(b)}


def pose_at(moves, units, ease_len):
    """The pose `units` hits into the loop: snap to the new pose fast after each hit, then settle."""
    i = int(math.floor(units)); u = units - i
    a, b = moves[(i - 1) % len(moves)], moves[i % len(moves)]
    t = out_cubic(clamp(u / ease_len)); p = blend(a, b, t)
    p['dip'] = p['dip'] + 10 * math.exp(-u * 7)          # a little give on the hit
    return p, u


# ---- the page --------------------------------------------------------------------------------------------------------
class Page(core.Frame):
    def __init__(self, seed, ca, cb):
        super().__init__(seed)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        g = np.exp(-(((xx - W * 0.25) / (W * 0.45)) ** 2 + ((yy - H * 0.45) / (H * 0.4)) ** 2))
        g2 = np.exp(-(((xx - W * 0.78) / (W * 0.45)) ** 2 + ((yy - H * 0.47) / (H * 0.4)) ** 2))
        bgr = np.stack([BG[2] + ca[2] * 0.035 * g + cb[2] * 0.045 * g2, BG[1] + ca[1] * 0.035 * g + cb[1] * 0.045 * g2,
                        BG[0] + ca[0] * 0.035 * g + cb[0] * 0.045 * g2], -1)
        self.bg = np.dstack([bgr, np.full((H, W), 255.0)]).astype(np.uint8)
        self.vig = np.ones_like(self.vig) * 0.0 + np.clip(self.vig * 1.15, 0, 1)


def credit_of(song_dir):
    s = json.load(open(os.path.join(song_dir, 'song.json')))
    return s.get('title', os.path.basename(os.path.normpath(song_dir))), s.get('artist', 'Close Quarters')


def bpm_pair(a):
    """The two numbers on the panels, A exactly twice B: 221 against 111 (each rounded on its own) read as a mistake."""
    a = int(round(a)); return '%d' % a, ('%d' % (a // 2) if a % 2 == 0 else '%.1f' % (a / 2))


class Run:
    def __init__(self, song_dir, seed, t0):
        self.song_dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir))
        r = random.Random(seed * 7919 + 23)
        self.ask = K.pick('ask', list(ASKS), r, weights=[3, 1, 1, 1])
        self.moves = K.pick('moves', list(MOVES), r)
        self.accent = K.pick('accent', list(ACCENTS), r, weights=[6, 2, 1, 1])   # duo: the network's two characters (studio/duo.py)
        self.ca, self.cb = ACCENTS[self.accent]
        self.num = 1 + seed % 97
        song = self.song = json.load(open(os.path.join(song_dir, 'song.json')))
        tempo = float(song['tempo'])
        if tempo < 115:                                   # every 8th against every beat
            self.ua, self.bpm_a, self.bpm_b, self.say_a, self.say_b = 0.5, tempo * 2, tempo, 'EVERY 8TH NOTE', 'EVERY BEAT'
        else:                                             # every beat against every other beat
            self.ua, self.bpm_a, self.bpm_b, self.say_a, self.say_b = 1.0, tempo, tempo / 2, 'EVERY BEAT', 'EVERY OTHER BEAT'
        self.bpm_a, self.bpm_b = bpm_pair(self.bpm_a)
        nb = int(max(8, 4 * round(15.0 * tempo / 240.0)))
        self.nb = nb
        master = os.path.join(song_dir, 'master.ogg'); dur = sf.info(master).duration
        last = math.floor((audio.beat_of_time(song, dur) - nb - 1) / 4) * 4
        b0 = max(0, min(int(math.ceil(audio.beat_of_time(song, t0) / 4.0 - 1e-6) * 4), last))
        self.b0 = b0; self.ts = audio.time_of_beat(song, b0); self.te = audio.time_of_beat(song, b0 + nb)
        self.n = int(round((self.te - self.ts) * FPS))
        self.bpos = np.array([audio.beat_of_time(song, self.ts + i / FPS) - b0 for i in range(self.n)])
        self.title, self.artist = credit_of(song_dir)
        self.frame = Page(seed, self.ca, self.cb)

    # -- pieces --
    def brackets(self, c, a):
        x0, y0, x1, y1, l = 40 * S, 75 * S, 680 * S, 1125 * S, 24 * S
        c.set_source_rgba(*rgb(self.ca, 0.85 * a)); c.set_line_width(2.2 * S)
        for x, y, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            c.move_to(x, y + dy * l); c.line_to(x, y); c.line_to(x + dx * l, y)
        c.stroke()

    def header(self, c, a):
        text(c, BRAND, 57 * S, 107 * S, 'jb', 21 * S, WHITE, a, 'l', track=2)
        text(c, 'RHYTHM / %03d' % self.num, 662 * S, 106 * S, 'jb', 15 * S, GREY, a, 'r', track=1)
        c.set_source_rgba(*rgb((60, 64, 84), a)); c.rectangle(57 * S, 131 * S, 606 * S, 1.2 * S); c.fill()
        c.set_source_rgba(*rgb(self.cb, a)); c.rectangle(57 * S, 129.5 * S, 125 * S, 3.4 * S); c.fill()

    def panel(self, c, x, y, w, h, col, label, bpm, say, moves, units, ease, beat_in_bar, flash, a, scale):
        rrect(c, x, y, w, h, 6 * S); c.set_source_rgba(*rgb(col, 0.05 * a)); c.fill_preserve()
        c.set_source_rgba(*rgb(col, (0.45 + 0.5 * flash) * a)); c.set_line_width(2.0 * S); c.stroke()
        c.save(); rrect(c, x, y, w, h, 6 * S); c.clip()
        c.set_source_rgba(*rgb(col, 0.07 * a)); c.set_line_width(1.0)
        for gx in np.arange(x + 18 * S, x + w, 28 * S): c.move_to(gx, y); c.line_to(gx, y + h)
        for gy in np.arange(y + 18 * S, y + h, 28 * S): c.move_to(x, gy); c.line_to(x + w, gy)
        c.stroke(); c.restore()
        text(c, label, x + 22 * S, y + 30 * S, 'semi', 19 * S, col, a, 'l')
        text(c, '%s BPM' % bpm, x + w / 2, y + 52 * S, 'bold', 40 * S, col, a, 'c', scale=1.0 + 0.05 * flash)
        text(c, say, x + w / 2, y + 93 * S, 'jb', 15 * S, WHITE, 0.92 * a, 'c', track=2)
        floor = y + h - 58 * S; cx = x + w / 2
        c.set_source_rgba(*rgb(col, 0.55 * a)); c.set_line_width(1.6 * S)
        c.move_to(x + 26 * S, floor); c.line_to(x + w - 26 * S, floor); c.stroke()
        c.save(); c.translate(cx, floor); c.scale(1, 0.12); c.arc(0, 0, 70 * S * (1 + 0.15 * flash), 0, 2 * math.pi); c.restore()
        c.set_source_rgba(*rgb(col, (0.16 + 0.25 * flash) * a)); c.set_line_width(2 * S); c.stroke()
        p, u = pose_at(moves, units, ease)
        self.dancer(c, cx, floor, p, col, a, scale)
        for k in range(4):
            on = k == beat_in_bar
            c.arc(cx + (k - 1.5) * 28 * S, y + h - 26 * S, (5.0 if on else 3.6) * S, 0, 2 * math.pi)
            c.set_source_rgba(*rgb(col if on else (78, 82, 100), a)); c.fill()

    def dancer(self, c, cx, floor, p, col, a, scale):
        j = fk(p, scale)
        low = max(j['lf'][1], j['rf'][1])
        off = np.array([cx, floor - low - 2 * S]) + np.array([0, 0])
        dip = p['dip'] * scale
        def pt(n, d=0.0):
            v = j[n] + off
            return v[0], v[1] + (d if n not in ('lf', 'rf') else 0)
        # bend the body down by the dip: everything above the knees comes down, the feet stay put
        def up(n):
            if n in ('lf', 'rf'): return pt(n)
            if n in ('lk', 'rk'): return pt(n, dip * 0.45)
            return pt(n, dip)
        c.set_source_rgba(*rgb(col, a)); c.set_line_width(7.0 * S * scale / 1.15)
        c.set_line_cap(1); c.set_line_join(1)
        for chain in (('lf', 'lk', 'lhip', 'rhip', 'rk', 'rf'), ('hip', 'chest', 'neck'), ('lh', 'le', 'ls', 'rs', 're', 'rh')):
            c.move_to(*up(chain[0]))
            for n in chain[1:]: c.line_to(*up(n))
            c.stroke()
        hx, hy = up('headc'); c.arc(hx, hy, j['r'] * 0.95, 0, 2 * math.pi); c.stroke()
        if self.accent == 'duo':
            duo.hat(c, hx, hy, j['r'] * 0.95, p['lean'] + p['head'], 'elf' if col == self.ca else 'santa', line=col, alpha=a)
        c.set_source_rgba(*rgb(WHITE, a))
        for n in ('chest', 'hip'):
            x_, y_ = up(n); c.arc(x_, y_, 4.2 * S, 0, 2 * math.pi); c.fill()

    def ticks(self, c, b, a):
        x0, x1 = 58 * S, 660 * S; n = 16; ya, yb = 930 * S, 968 * S
        span = n * self.ua                                  # beats the rows cover
        ph = (b % span) / span
        for k in range(n + 1):
            x = lerp(x0, x1, k / n); passed = (k / n) <= ph + 1e-6
            near = math.exp(-abs(ph - k / n) * n * 1.4)
            c.set_source_rgba(*rgb(self.ca, (0.55 + 0.45 * near) * a)); c.rectangle(x - 1.6 * S, ya - 11 * S, 3.2 * S, 22 * S); c.fill()
            if k % 2 == 0:
                c.set_source_rgba(*rgb(self.cb, (0.55 + 0.45 * near) * a)); c.rectangle(x - 1.6 * S, yb - 11 * S, 3.2 * S, 22 * S)
            else:
                c.set_source_rgba(*rgb(self.cb, 0.35 * a)); c.rectangle(x - 1.2 * S, yb - 2 * S, 2.4 * S, 4 * S)
            c.fill()
        px = lerp(x0, x1, ph)
        c.set_source_rgba(*rgb(WHITE, 0.95 * a)); c.rectangle(px - 1.3 * S, ya - 20 * S, 2.6 * S, yb - ya + 40 * S); c.fill()

    def turn(self, b):
        """How much it is A's turn alone, and B's. A bar of A and a bar of B first (2026-12-22: both danced unchanged for four seconds, and a
        quarter to a third of the viewers left in that time), then both, then two longer turns, then both again."""
        on = lambda t, a, z: (1.0 if a <= 0 else smooth((t - a) / 0.6)) * (1 - smooth((t - z) / 0.6)); n = self.nb
        return max(on(b, 0, 4), on(b, n * 0.5, n * 0.625)), max(on(b, 4, 8), on(b, n * 0.625, n * 0.75))

    # -- one frame --
    def picture(self, i):
        b = float(self.bpos[i]); c = self.frame.begin()
        end = self.nb - (1.6 * self.song['tempo'] / 60.0)     # the credit: the last ~1.6 s, in the band under the dancers, who keep dancing
        dim = 1.0
        a = dim                                               # whole from frame 0: it is the cover, and the page used to open on black
        self.brackets(c, a); self.header(c, a)
        q1, q2 = ASKS[self.ask]
        text(c, q1, W / 2, 215 * S, 'bold', 66 * S, WHITE, a, 'c')
        text(c, q2, W / 2, 289 * S, 'bold', 66 * S, WHITE, a, 'c')
        ua, ub = self.ua, 2 * self.ua
        units_a, units_b = b / ua, b / ub
        fa = math.exp(-(units_a % 1) * 6); fb = math.exp(-(units_b % 1) * 4)
        bib_a, bib_b = int(units_a) % 4, int(units_b) % 4       # each panel counts its own four: B's dots move on every other beat, as its label says
        na, nb = self.turn(b); g = na - nb
        wa, wb = (294 + 62 * g) * S, (294 - 62 * g) * S         # the one whose turn it is grows, the other steps back
        self.panel(c, 55 * S, 385 * S, wa, 455 * S, self.ca, 'A', self.bpm_a, self.say_a, MOVES[self.moves], units_a, 0.34, bib_a, fa, a * (1 - 0.72 * nb), 0.92 + (0.07 if g > 0 else 0.14) * g)
        self.panel(c, 665 * S - wb, 385 * S, wb, 455 * S, self.cb, 'B', self.bpm_b, self.say_b, B_MOVES, units_b, 0.5, bib_b, fb, a * (1 - 0.72 * na), 0.92 - 0.14 * g)
        text(c, 'SAME SONG. TWO WAYS TO MOVE.', W / 2, 875 * S, 'jb', 21 * S, WHITE, a * (1 - max(na, nb)), 'c', track=2)
        for k, col, l, say in ((na, self.ca, 'A', self.say_a), (nb, self.cb, 'B', self.say_b)):
            if k > 0.01: text(c, 'NOW ONLY %s: %s' % (l, say), W / 2, 875 * S, 'jb', 21 * S, col, a * k, 'c', track=2)
        self.ticks(c, b, a)
        turn = self.nb * 0.75
        o = smooth((b - end) / 0.8)
        t1 = 1 - smooth((b - turn) / 0.5); t2 = smooth((b - turn - 0.3) / 0.5) * (1 - smooth((b - end + 0.4) / 0.6))
        if t1 > 0:
            text(c, 'A   /   B', W / 2, 1036 * S, 'bold', 40 * S, WHITE, a * t1, 'c')
            text(c, 'WATCH BOTH.', W / 2, 1080 * S, 'jb', 20 * S, self.ca, a * t1 * (1 - max(na, nb)), 'c', track=2)
            for k, col, l in ((na, self.ca, 'A'), (nb, self.cb, 'B')):
                if k > 0.01: text(c, 'NOD WITH %s.' % l, W / 2, 1080 * S, 'jb', 20 * S, col, a * t1 * k, 'c', track=2)
        if t2 > 0:
            text(c, 'OR BOTH?', W / 2, 1036 * S, 'jb', 28 * S, WHITE, a * t2, 'c', track=2)
            text(c, 'LISTEN AGAIN.', W / 2, 1080 * S, 'jb', 20 * S, self.cb, a * t2, 'c', track=2)
        if o > 0:
            t = self.title.upper(); size = min(44.0, 44.0 * 560 * S / max(1.0, text_w(t, 'bold', int(44 * S))))      # never wider than the page
            text(c, t, W / 2, 1036 * S, 'bold', size * S, WHITE, o, 'c')
            text(c, '%s \u00b7 EDUCATION' % self.artist.upper(), W / 2, 1082 * S, 'jb', 19 * S, self.ca, o, 'c', track=2)
        return self.frame.finish(i, bloom=0.5)

    def sound(self, wav):
        m = os.path.join(self.song_dir, 'master.ogg'); sr = sf.info(m).samplerate
        y, _ = sf.read(m, start=int(self.ts * sr), stop=int(self.te * sr), dtype='float32', always_2d=True)
        fi, fo = int(0.02 * sr), int(0.6 * sr)
        y[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]; y[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        sf.write(wav, y, sr)

    def video(self, out):
        part, wav = out[:-4] + '.part.mp4', out[:-4] + '.wav'
        self.sound(wav)
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-pix_fmt', 'yuv420p', '-movflags', '+faststart', part], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.picture(i).tobytes())
        p.stdin.close(); p.wait()
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', part, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                            '-shortest', '-movflags', '+faststart', out])
        os.remove(part); os.remove(wav)
        if r.returncode: sys.exit('mux failed')
        json.dump(dict(K.record(), plan=dict(t0=self.ts, t1=self.te, beats=self.nb)), open(out[:-4] + '.json', 'w'))
        print('done', out, K.record()['knobs'], '%.1f s' % (self.te - self.ts))

    def sheet(self, out, frames):
        from PIL import Image
        fs = [min(int(x), self.n - 1) for x in frames]
        ims = [Image.fromarray(self.picture(i)).resize((W // 2, H // 2)) for i in fs]
        s = Image.new('RGB', (W // 2 * len(ims), H // 2))
        for j, im in enumerate(ims): s.paste(im, (j * W // 2, 0))
        s.save(out); print('sheet', out, K.record()['knobs'], 'n=%d' % self.n)


if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 45.0
    run = Run(song_dir, seed, t0)
    if '--frames' in sys.argv: run.sheet(out, sys.argv[sys.argv.index('--frames') + 1].split(','))
    else: run.video(out)
