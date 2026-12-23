#!/usr/bin/env python3
"""earth.data.live, style `duel`: "Does your state have more X or Y?" on a US map, a state or two on every beat.

    python studio/duel_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/duel_video.py SONG_DIR SEED SHEET.png --frames 20,200,420

From Dylan's reference (@deardataa, "Does your state have more X or Y?"): one plain question, two legend chips, a US
map whose states take the colour of whichever side has more, a running tally, the final count and the winner. Two
modes, from the data file (studio/data/duel/<id>.json, knob `pair`):

  duel  two sides (brand chains: CVS vs Walgreens, Dollar General vs Dollar Tree; or open data: lighthouses vs ski
        areas). The map starts empty and grey; on the beats the states fill in (1-3 a beat, the close ones last when
        `order` is suspense), each popping up and settling; the chips' tallies and a tug-of-war bar between them move
        with every state; a ticker under the map gives the state's two real counts. On the first downbeat after the
        last state: the winner card ("Walgreens 26 · CVS 25"), the loser's chip greys, the winner's states pulse.
  most  one subject ("Which state has the most national parks?"): states fill in rising order of their count, shaded
        on one colour ramp (says total or per person on screen), a top-5 list builds from 5th to 1st, the 1st on a
        downbeat, its number on the map.

Every number on screen is read from the data file, which carries its source and date (scripts/fetch_duel_data.py
refreshes them in GitHub Actions from All The Places, CC0; the hand-checked files say who checked what, when). The
source is credited small under the map. Brand names are drawn as wordmark badges in the brand's colours; a file
assets/logos/<key>.png (any height, transparent) is used instead when it exists.

Knobs: pair (which data file), palette (paper, night), order (shuffle, sweep: west to east, suspense: widest margins
first). Exits 3 (no video) when the stretch is under 12 s.
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import polish
import usmap

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
DATA = os.path.join(HERE, 'data', 'duel')
LOGOS = os.path.join(REPO, 'assets', 'logos')
FADE = 9
MAP_BOX = {'duel': (60, 690, 1020, 1235), 'most': (60, 560, 1020, 1100)}   # the lower 48 fit in here; Alaska and Hawaii under its bottom-left
PALETTES = {
    'paper': dict(bg=(244, 240, 232), ink=(26, 26, 28), dim=(118, 112, 104), empty=(214, 208, 197), edge=(244, 240, 232), card=(255, 253, 249), shadow=(0, 0, 0), lose=(170, 166, 160)),
    'night': dict(bg=(14, 17, 23), ink=(242, 242, 240), dim=(140, 146, 158), empty=(44, 50, 61), edge=(14, 17, 23), card=(28, 33, 42), shadow=(0, 0, 0), lose=(90, 95, 104)),
}
SS = 3                                       # sub-pixel bits for cv2's anti-aliased polygons



def _read(p):
    with open(p) as fh: return fh.read()


def _write(p, t):
    with open(p, 'w') as fh: fh.write(t)

def hexc(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def font(name, size):
    for p in (os.path.join(REPO, 'fonts', name + '.ttf'), os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'):
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def pairs():
    return sorted(f[:-5] for f in os.listdir(DATA) if f.endswith('.json'))


def load_pair(pid):
    d = json.loads(_read(os.path.join(DATA, pid + '.json')))
    assert d.get('source') and d.get('dates'), pid + ': every data file names its source and date'
    return d


def pair_odds(pids):
    """How often each subject is drawn: a close result (or one nobody can call) more than a foregone one (2026-12-21)."""
    out = []
    for p in pids:
        d = load_pair(p)
        if d['kind'] == 'most': out.append(2); continue
        a, b = (d['counts'][s['key']] for s in d['sides']); wa, wb = (sum(x[c] > y[c] for c in a) for x, y in ((a, b), (b, a)))
        out.append(5 if min(wa, wb) >= 18 else 3 if min(wa, wb) >= 9 else 1)
    return out


def readable(col, bg):
    """A side's colour as type: a yellow or a light blue is pulled darker on the light page, a dark one lighter at night."""
    lum = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    for _ in range(12):
        if abs(lum(col) - lum(bg)) > 105: break
        col = tuple(int(v * 0.9) for v in col) if lum(bg) > 128 else tuple(int(v + (255 - v) * 0.14) for v in col)
    return col


def ease_out_back(u, s=2.2):
    u = min(max(u, 0.0), 1.0) - 1; return 1 + u * u * ((s + 1) * u + s)


def badge(side, h):
    """A brand's chip: its logo file if we have one, else its name as a rounded wordmark badge in its colours (RGBA)."""
    p = os.path.join(LOGOS, side['key'] + '.png')
    if os.path.exists(p):
        im = Image.open(p).convert('RGBA'); return im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
    b = side.get('badge') or dict(bg=side['map'], fg='#FFFFFF', text=side['name'], font='Montserrat-ExtraBold')
    k = 3; hh = h * k; f = font(b.get('font', 'Montserrat-ExtraBold'), int(hh * 0.5))
    txt = b.get('text', side['name']); d0 = ImageDraw.Draw(Image.new('L', (1, 1)))
    l, t, r, bt = d0.textbbox((0, 0), txt, font=f); tw = r - l
    pad = int(hh * 0.36); w = tw + 2 * pad
    im = Image.new('RGBA', (w, hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    rad = int(hh * 0.28)
    if b.get('border'): d.rounded_rectangle((0, 0, w - 1, hh - 1), rad, fill=hexc(b['border']))
    inset = int(hh * 0.045) if b.get('border') else 0
    d.rounded_rectangle((inset, inset, w - 1 - inset, hh - 1 - inset), max(1, rad - inset), fill=hexc(b['bg']))
    d.text((pad - l, (hh - (bt - t)) / 2 - t), txt, font=f, fill=hexc(b['fg']))
    return im.resize((max(1, w // k), h), Image.LANCZOS)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0 = t0; self.seed = seed
        r = random.Random(seed); song = json.loads(_read(os.path.join(song_dir, 'song.json')))
        ids = pairs(); self.pid = K.pick('pair', ids, r, weights=pair_odds(ids)); self.D = load_pair(self.pid)
        self.palette = K.pick('palette', ['paper', 'paper', 'night'], r); self.P = PALETTES[self.palette]
        self.mode = self.D['kind']
        self.order = K.pick('order', ['shuffle', 'sweep', 'suspense'], r) if self.mode == 'duel' else 'rising'
        a = audio.load(self.slug, t0, min(t1, t0 + 21.0)); self.n = n = a['n']
        if n < 12 * FPS: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(3)
        self.t1 = t0 + n / FPS
        self.beats = [(b, f) for b, f in a['beats'] if f >= 0]
        self.kick = audio.hits(a['kicks'], n, decay=7.0) if len(a.get('kicks', [])) else np.zeros(n)
        self.title = song.get('title', self.slug); self.credit = '♪ %s – Close Quarters' % self.title
        self.map = usmap.layout(*MAP_BOX[self.mode]); self.codes = sorted(self.map)
        self.rng = random.Random(seed * 7 + 3)
        self.plan()
        self.static = self.base_layer()

    # ------------------------------------------------------------ the plan: which states fill on which beat
    def plan(self):
        D = self.D; n = self.n
        beats = [f for b, f in self.beats if f >= 0.55 * FPS]
        # the reveal: the first downbeat that leaves ~3.5 s after it (the winner card, the pulses, the loop fade)
        downs = [f for b, f in self.beats if b % 4 == 0 and f <= n - 3.2 * FPS]
        if self.mode == 'duel':
            A, B = (s['key'] for s in D['sides']); ca, cb = D['counts'][A], D['counts'][B]
            self.winner_of = {c: (A if ca[c] > cb[c] else B if cb[c] > ca[c] else None) for c in self.codes}
            order = list(self.codes)
            if self.order == 'sweep': order.sort(key=lambda c: self.map[c].c[0] + (0 if c not in ('AK', 'HI') else -2000))
            elif self.order == 'suspense':
                m = {c: abs(ca[c] - cb[c]) / max(1, ca[c] + cb[c]) for c in self.codes}
                order.sort(key=lambda c: -m[c] + self.rng.uniform(-0.12, 0.12))
            else: self.rng.shuffle(order)
            groups = None
        else:
            cnt = D['counts']; self.vmax = max(cnt.values())
            # the low values (everything outside the top 5 rows) fill in one by one, smallest first
            ranks = sorted(set(cnt.values()), reverse=True)[:5]
            self.top = [(v, sorted((c for c in self.codes if cnt[c] == v), key=lambda c: self.map[c].c[0])) for v in ranks]
            # 2026-12-22: one state after another, still in rising order. A group used to be a whole count, so a map with a few small counts
            # (national parks: 0, 1, 2) moved six times in 9 s, and its first moves were states going black on black.
            low = [c for c in self.codes if 0 < cnt[c] < ranks[-1]]; self.rng.shuffle(low); low.sort(key=lambda c: cnt[c])
            self.none = [c for c in self.codes if cnt[c] == 0 and 0 not in ranks]     # none at all: an empty outline from frame 0
            groups = [[c] for c in low]
            order = [c for g in groups for c in g]
        # the reveal: the last downbeat that leaves ~3.2 s for the winner card and the loop fade
        rv = downs[-1] if downs else n - 3.4 * FPS
        self.reveal = int(round(rv))
        fill_beats = [x for x in beats if x < self.reveal - 0.2 * FPS]
        if self.mode == 'most':
            # the top rows go one a beat just before the reveal (5th first, the 1st on the reveal itself)
            k = len(self.top) - 1
            row_beats = fill_beats[-k:] if k else []
            fill_beats = fill_beats[:len(fill_beats) - k]
            self.row_at = [int(round(x)) for x in row_beats] + [self.reveal]
            if not fill_beats: fill_beats = [beats[0]]
            self.at = {}
            nb = len(fill_beats)
            for j, g in enumerate(groups):
                fb = fill_beats[min(nb - 1, int(j * nb / max(1, len(groups))))]
                for c in g: self.at[c] = int(round(fb))
            for (v, cs), fr in zip(reversed(self.top), self.row_at):
                for c in cs: self.at[c] = fr
            for c in self.none: self.at[c] = -99
            self.order_list = sorted(self.codes, key=lambda c: self.at[c])
            return
        # duel: spread the states over the beats; the last six get a beat each when there is room
        nb = len(fill_beats); slots = []
        solo = min(6, max(0, nb - math.ceil((len(order) - 6) / 3)))
        rest = order[:len(order) - solo]; tail = order[len(order) - solo:]
        rb = nb - solo
        for j, c in enumerate(rest): slots.append((c, fill_beats[min(rb - 1, int(j * rb / max(1, len(rest))))]))
        for j, c in enumerate(tail): slots.append((c, fill_beats[rb + j]))
        self.at = {c: int(round(f)) for c, f in slots}
        self.order_list = [c for c, _ in slots]

    # ------------------------------------------------------------ drawing
    def base_layer(self):
        """Everything that never moves: the background and the question (as RGBA layers, pasted each frame)."""
        P = self.P; im = Image.new('RGB', (W, H), P['bg']); d = ImageDraw.Draw(im)
        D = self.D
        if self.mode == 'duel':
            f = font('Montserrat-ExtraBold', 56); q = D.get('question', ''); nm0 = D['sides'][0]['name']
            line = q[:q.index(nm0)].strip() if nm0 in q else 'Does your state have more'
            d.text(((W - d.textlength(line, font=f)) / 2, 262), line, font=f, fill=P['ink'])
            bh = 96; ba, bb = (badge(s, bh) for s in D['sides'])
            fo = font('Montserrat-ExtraBold', 56); orw = d.textlength('or', font=fo); qw = d.textlength('?', font=fo)
            gap = 22; tot = ba.width + bb.width + orw + qw + 3 * gap
            while tot > 980 and bh > 50:
                bh -= 4; ba, bb = (badge(s, bh) for s in D['sides']); tot = ba.width + bb.width + orw + qw + 3 * gap
            x = (W - tot) / 2; y = 352
            im.paste(ba, (int(x), y), ba); x += ba.width + gap
            d.text((x, y + bh / 2 - 34), 'or', font=fo, fill=P['ink']); x += orw + gap
            im.paste(bb, (int(x), y), bb); x += bb.width + gap * 0.4
            d.text((x, y + bh / 2 - 34), '?', font=fo, fill=P['ink'])
            self.badges = [badge(s, 64) for s in D['sides']]
            for j, s in enumerate(D['sides']):                                      # a long wordmark shrinks to fit its chip
                b = self.badges[j]
                if b.width > 236: self.badges[j] = b.resize((236, max(1, round(b.height * 236 / b.width))), Image.LANCZOS)
        else:
            f = font('Montserrat-ExtraBold', 60); q = D['question']
            words = q.split(); lines = ['']
            for w_ in words:
                t = (lines[-1] + ' ' + w_).strip()
                if d.textlength(t, font=f) > 940: lines.append(w_)
                else: lines[-1] = t
            for j, l in enumerate(lines): d.text(((W - d.textlength(l, font=f)) / 2, 262 + 72 * j), l, font=f, fill=P['ink'])
        fs = font('Figtree', 25); src = 'Source: ' + D['source_short']
        while d.textlength(src, font=fs) > 960: fs = font('Figtree', fs.size - 1)
        d.text(((W - d.textlength(src, font=fs)) / 2, 1402), src, font=fs, fill=P['dim'])
        return np.asarray(im).copy()

    def colour(self, c):
        if self.mode == 'duel':
            w = self.winner_of[c]
            if w is None: return self.P['lose']
            return hexc(next(s['map'] for s in self.D['sides'] if s['key'] == w))
        return self.ramp(self.D['counts'][c])

    def ramp(self, v):
        base = np.array(hexc(self.D.get('colour', '#2E7D4F')), float)
        if self.palette == 'night': base = base * 0.45 + 255 * 0.55 * np.array([0.55, 1.0, 0.7])
        e = np.array(self.P['empty'], float)
        if v == 0: return tuple(self.P['bg'])          # none: the state drops out to the page, its outline left
        u = (0.42 + 0.58 * (v / self.vmax) ** 0.8) if self.palette == 'night' else 0.22 + 0.78 * (v / self.vmax) ** 0.8     # on black the low end was grey on grey
        return tuple(int(x) for x in e * (1 - u) + base * u)

    def draw_state(self, f, s, col, scale=1.0, lift=0.0, edge=None, width=2):
        c = s.c
        pts = [np.round(((p - c) * scale + c - (0, lift)) * (1 << SS)).astype(np.int32) for p in s.polys]
        if s.code == 'DC':
            r = max(3, int(8 * scale)); cc = (int(c[0] + 14), int(c[1] + 8 - lift))
            cv2.circle(f, cc, r + 2, edge or self.P['edge'], -1, cv2.LINE_AA); cv2.circle(f, cc, r, col, -1, cv2.LINE_AA); return
        cv2.fillPoly(f, pts, col, cv2.LINE_AA, SS)
        cv2.polylines(f, pts, True, edge or self.P['edge'], width, cv2.LINE_AA, SS)

    def state_at(self, c, i):
        """(filled?, scale, lift, flash) of state c at frame i."""
        t = self.at.get(c)
        if t is None or i < t: return False, 1.0, 0.0, 0.0
        u = (i - t) / 7.0
        if u >= 1: return True, 1.0, 0.0, 0.0
        sc = 1 + 0.32 * math.sin(math.pi * min(1, u)) * (1 - u) + 0.0
        return True, 1 + (ease_out_back(u) - 1) * 0.6 + 0.22 * (1 - u), 10 * (1 - u), max(0.0, 1 - u * 1.6)

    def frame_raw(self, i):
        P = self.P; f = self.static.copy()
        pulse = 0.0
        if i >= self.reveal:
            # the winner's states breathe on each beat after the reveal
            last = max([fr for b, fr in self.beats if fr <= i] or [self.reveal]); pulse = math.exp(-(i - last) / 5.0)
        popping = []
        wkey = self.result()[0] if self.mode == 'duel' else None
        for c in self.codes:
            s = self.map[c]; on, sc, lift, flash = self.state_at(c, i)
            if not on: self.draw_state(f, s, P['empty']); continue
            if sc != 1.0: popping.append((c, sc, lift, flash)); self.draw_state(f, s, P['empty']); continue
            col = self.colour(c)
            if i >= self.reveal and self.mode == 'duel':
                if wkey and self.winner_of[c] != wkey: col = tuple(int(x * 0.45 + y * 0.55) for x, y in zip(col, P['empty']))
                elif wkey: col = tuple(int(min(255, x + (255 - x) * 0.28 * pulse)) for x in col)
            if self.mode == 'most' and i >= self.reveal and c in self.top[0][1]:
                col = tuple(int(min(255, x + (255 - x) * 0.3 * pulse)) for x in col)
            self.draw_state(f, s, col, edge=P['empty'] if col == tuple(P['bg']) else None)
        for c, sc, lift, flash in popping:                                      # popping states on top, with a shadow
            s = self.map[c]; col = np.array(self.colour(c), float)
            col = tuple(int(x) for x in col * (1 - flash) + 255 * flash)
            sh = np.zeros_like(f); self.draw_state(sh, s, (255, 255, 255), sc, lift - 8, edge=(255, 255, 255))
            sh = cv2.GaussianBlur(sh, (0, 0), 7).astype(np.float32) / 255 * 0.28
            f = (f.astype(np.float32) * (1 - sh)).astype(np.uint8)
            self.draw_state(f, s, col, sc, lift, edge=P['edge'], width=3)
        return self.text(f, i)

    # ------------------------------------------------------------ type
    def tally(self, i):
        A, B = (s['key'] for s in self.D['sides'])
        a = sum(1 for c in self.codes if self.at[c] <= i and self.winner_of[c] == A)
        b = sum(1 for c in self.codes if self.at[c] <= i and self.winner_of[c] == B)
        return a, b

    def result(self):
        if self.mode != 'duel': return (None, 0, 0)
        a, b = self.tally(10 ** 9); A, B = (s['key'] for s in self.D['sides'])
        return (A if a > b else B if b > a else None, a, b)

    def last_filled(self, i):
        done = [c for c in self.order_list if self.at[c] <= i]
        if not done: return None, 0
        t = max(self.at[c] for c in done)
        now = [c for c in done if self.at[c] == t]
        return max(now, key=lambda c: self.map[c].area), i - t

    def text(self, f, i):
        im = Image.fromarray(f); d = ImageDraw.Draw(im, 'RGBA')
        (self.text_duel if self.mode == 'duel' else self.text_most)(im, d, i)
        if self.credit:
            dv = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
            fc = ImageFont.truetype(dv, 27) if os.path.exists(dv) else font('Figtree', 28)
            txt = self.credit if os.path.exists(dv) else self.credit.replace('♪ ', '')
            d.text(((W - d.textlength(txt, font=fc)) / 2, 1458), txt, font=fc, fill=self.P['dim'])
        return np.asarray(im).copy()

    def bump(self, i, frames):
        """1 on the frame a number changed, easing to 0."""
        if not frames: return 0.0
        last = max([x for x in frames if x <= i] or [-99]); return max(0.0, 1 - (i - last) / 6.0)

    def text_duel(self, im, d, i):
        P = self.P; D = self.D; sides = D['sides']
        a, b = self.tally(i); wkey, fa, fb = self.result(); done = i >= self.reveal
        # the two chips: the badge, then the count of states, the loser greys at the reveal
        for j, (s, cnt) in enumerate(zip(sides, (a, b))):
            x0 = 60 if j == 0 else W - 60 - 470; y0 = 492
            lose = done and wkey is not None and s['key'] != wkey
            d.rounded_rectangle((x0, y0, x0 + 470, y0 + 104), 26, fill=P['card'] + (255,))
            d.rounded_rectangle((x0 + 18, y0 + 18, x0 + 18 + 22, y0 + 86), 11, fill=(P['lose'] if lose else hexc(s['map'])) + (255,))
            bg = self.badges[j]
            if lose: bg = Image.fromarray(np.asarray(bg.convert('LA').convert('RGBA'))); bg.putalpha(Image.fromarray((np.asarray(bg)[..., 3] * 0.5).astype(np.uint8)))
            im.paste(bg, (x0 + 56, y0 + 52 - bg.height // 2), bg)
            fr = [self.at[c] for c in self.codes if self.winner_of[c] == s['key']]
            k = self.bump(i, fr); fs = font('Montserrat-ExtraBold', int(62 + 16 * k))
            num = str(cnt); tw = d.textlength(num, font=fs)
            d.text((x0 + 470 - 26 - tw, y0 + 52 - fs.size * 0.62), num, font=fs, fill=(P['lose'] if lose else P['ink']) + (255,))
        # the tug of war: the share of the states filled so far, the middle marked
        y = 622; x0, x1 = 60, W - 60; tot = max(1, a + b)
        ca, cb = hexc(sides[0]['map']), hexc(sides[1]['map']); ta, tb = readable(ca, P['bg']), readable(cb, P['bg'])
        d.rounded_rectangle((x0, y, x1, y + 18), 9, fill=P['empty'] + (255,))
        if a + b:
            xm = x0 + (x1 - x0) * a / tot
            if a: d.rounded_rectangle((x0, y, max(x0 + 18, xm), y + 18), 9, fill=ca + (255,))
            if b: d.rounded_rectangle((min(x1 - 18, xm), y, x1, y + 18), 9, fill=cb + (255,))
        d.line((W / 2, y - 8, W / 2, y + 26), fill=P['ink'] + (255,), width=3)
        fsm = font('Figtree', 26)
        if not done: s_ = '%d of 51' % (a + b)
        else:
            na = sum(D['counts'][sides[0]['key']].values()); nb = sum(D['counts'][sides[1]['key']].values())
            s_ = '%s %s  ·  %s %s' % (f'{na:,}', sides[0]['name'], f'{nb:,}', sides[1]['name']) + ('  (%s)' % D['unit'] if D.get('unit') else '')
        d.text(((W - d.textlength(s_, font=fsm)) / 2, y + 30), s_, font=fsm, fill=P['dim'])
        # the ticker: the state just filled, its two counts
        y = 1300
        if not done:
            c, age = self.last_filled(i)
            if c:
                al = int(255 * min(1, (age + 1) / 3)); dy = max(0, 8 - age * 2)
                na, nb_ = D['counts'][sides[0]['key']][c], D['counts'][sides[1]['key']][c]
                fn = font('Montserrat-ExtraBold', 44); fnum = font('Montserrat-ExtraBold', 44); fu = font('Figtree', 30)
                parts = [(usmap.NAMES[c], fn, P['ink']), ('   ', fu, P['ink']), (f'{na:,}', fnum, ta), ('  vs  ', fu, P['dim']), (f'{nb_:,}', fnum, tb)]
                tw = sum(d.textlength(t, font=ff) for t, ff, _ in parts); x = (W - tw) / 2
                for t, ff, col in parts:
                    d.text((x, y + dy + (44 - ff.size) * 0.7), t, font=ff, fill=col + (al,)); x += d.textlength(t, font=ff)
        else:
            u = ease_out_back(min(1, (i - self.reveal) / 9.0))
            name = next(s['name'] for s in sides if s['key'] == wkey) if wkey else None
            hi, lo = (fa, fb) if fa >= fb else (fb, fa)
            verb = 'win' if D.get('plural') else 'wins'
            msg = ('%s %s %d–%d' % (name, verb, hi, lo)) if name else ('a tie, %d–%d' % (fa, fb))
            fbig = font('Montserrat-ExtraBold', int(58 * u) or 1)
            col = hexc(next(s['map'] for s in sides if s['key'] == wkey)) if wkey else P['ink']
            tw = d.textlength(msg, font=fbig); pad = 30
            if u > 0.05:
                d.rounded_rectangle(((W - tw) / 2 - pad, y - 16, (W + tw) / 2 + pad, y + 70 * u), 22, fill=col + (255,))
                tc = (255, 255, 255) if sum(col) < 560 else (20, 20, 20)
                d.text(((W - tw) / 2, y - 6), msg, font=fbig, fill=tc + (255,))

    def text_most(self, im, d, i):
        P = self.P; D = self.D; cnt = D['counts']
        # the legend ramp
        y = 440 if len(self.static_lines()) > 1 else 380
        x0, x1 = 200, 880
        for k in range(x1 - x0):
            v = self.vmax * k / (x1 - x0 - 1)
            d.line((x0 + k, y, x0 + k, y + 20), fill=self.ramp(round(v) if v < 0.5 else v) + (255,))
        fs = font('Figtree', 26)
        d.text((x0 - 14 - d.textlength('0', font=fs), y - 4), '0', font=fs, fill=P['dim']); d.text((x1 + 14, y - 4), f'{self.vmax:,}', font=fs, fill=P['dim'])
        note = '%s per state%s' % (D.get('subject') or D.get('unit', ''), ' (total)' if D.get('measure', 'total') == 'total' else ' per 1M people')
        d.text(((W - d.textlength(note, font=fs)) / 2, y + 30), note, font=fs, fill=P['dim'])
        # rank labels on the map for the revealed top rows
        rows = [(j, v, cs) for j, (v, cs) in enumerate(self.top)]
        ranks = []; r = 1
        for v, cs in self.top: ranks.append(r); r += len(cs)
        for (j, v, cs), rk in reversed(list(zip(rows, ranks))):         # the 1st last: Georgia's number lay under its neighbours' (Waffle House)
            t = self.row_at[len(self.top) - 1 - j]
            if i < t: continue
            for c in cs:
                cx, cy = self.map[c].c; u = ease_out_back(min(1, (i - t) / 7))
                rad = 24 * u; s = f'{v:,}'; fl = font('Montserrat-ExtraBold', max(1, int(26 * u))); hw = max(rad, d.textlength(s, font=fl) / 2 + 11 * u)
                if c == 'DC': cx += 14; cy += 8
                d.rounded_rectangle((cx - hw, cy - rad, cx + hw, cy + rad), rad, fill=P['card'] + (255,), outline=P['ink'] + (255,), width=3)
                d.text((cx - d.textlength(s, font=fl) / 2, cy - 17 * u), s, font=fl, fill=P['ink'] + (255,))
        # the list under the map: 5th to 1st, the 1st hidden until the reveal
        y0 = 1138; rh = 0
        shown = [(j, v, cs) for j, v, cs in rows]
        fn = font('Montserrat-ExtraBold', 36); fv = font('Montserrat-ExtraBold', 36)
        col = self.ramp(self.vmax) if self.palette == 'night' else hexc(D.get('colour', '#2E7D4F'))      # a brand's dark blue is unreadable on black
        # one column, inside the safe area: rank, name(s), the count; 5th to 1st, the 1st hidden until the reveal
        for (j, v, cs), rk in zip(shown, ranks):
            t = self.row_at[len(self.top) - 1 - j]; ry = y0 + 49 * j
            label = ' · '.join(usmap.NAMES[c] if len(cs) == 1 else c for c in cs)
            if i < t:
                d.text((150, ry), '%d.' % rk, font=fn, fill=P['dim'] + (255,))
                d.text((210, ry), '? ? ?', font=fn, fill=P['dim'] + (140,)); continue
            u = min(1, (i - t) / 6); dx = int(14 * (1 - u))
            if j == 0:
                pu = math.exp(-max(0, i - max([fr for b, fr in self.beats if fr <= i] or [t])) / 5.0)
                d.rounded_rectangle((126, ry - 8, 934, ry + 46), 14, fill=col + (int(40 + 50 * pu),))
            d.text((150, ry), '%d.' % rk, font=fn, fill=P['ink'] + (255,))
            ff = fn
            while d.textlength(label, font=ff) > 560 and ff.size > 18: ff = font('Montserrat-ExtraBold', ff.size - 2)
            d.text((210 + dx, ry + (36 - ff.size) * 0.6), label, font=ff, fill=(col if j == 0 else P['ink']) + (int(255 * u),))
            s = (f'{v:,} ' + D.get('unit', '')).strip() if j == 0 else f'{v:,}'
            d.text((910 - d.textlength(s, font=fv), ry), s, font=fv, fill=col + (int(255 * u),))

    def static_lines(self):
        d = ImageDraw.Draw(Image.new('L', (1, 1))); f = font('Montserrat-ExtraBold', 60); lines = ['']
        for w_ in self.D['question'].split():
            t = (lines[-1] + ' ' + w_).strip()
            if d.textlength(t, font=f) > 940: lines.append(w_)
            else: lines[-1] = t
        return lines

    def frame(self, i):
        f = self.frame_raw(i)
        k = i - (self.n - FADE)
        if k >= 0:
            if not hasattr(self, '_f0'): self._f0 = self.frame_raw(0).astype(np.float32)
            u = (k + 1) / (FADE + 1); f = (f * (1 - u) + self._f0 * u).astype(np.uint8)
        return f

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((540, 960), Image.LANCZOS) for f in fs]
            sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames, reveal at', self.reveal); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); w = self.result()
        rec['plan'] = dict(pair=self.pid, mode=self.mode, reveal=self.reveal, winner=w[0], tally=[w[1], w[2]], seconds=round(self.n / FPS, 2),
                           source=self.D['source_short'])
        _write(out[:-4] + '.json', json.dumps(rec)); print('done', out, rec['knobs'])


Video.frame = polish.wrap(Video.frame, 'duel')
_credit.attach(Video, 'duel', look=dict(cy=1472))

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 50.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
