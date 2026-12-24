#!/usr/bin/env python3
"""8bit.tests, style `bodybeat`: a rhythm game played with a silly part of your own body, two sides, sound on.

    python studio/bodybeat_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1": where to look first)
    python studio/bodybeat_video.py SONG_DIR SEED SHEET.png --frames 0,60,200
    CQ_KNOBS='{"body":"cheeks"}' forces the part.

  cheeks  CLENCH TO THE BEAT   a peach whose two cheeks each have a face, in an orchard
  eyes    WINK TO THE BEAT     a frog with a fly coming at each eye, on a pond at dusk
  brows   EYEBROWS TO THE BEAT a circus strongman juggling with his eyebrows
  toes    TOES TO THE BEAT     two feet out of torn socks at the end of a bed

Things fall in two lanes and bounce off the part, which moves the way yours should. The left lane is your own left (a
peach and feet seen as you would see yours, a face as in a mirror). LEVEL 1 one side then the other, 2 doubles,
3 both and off-beats, 4 (SORRY) every attack there is; then one bar to breathe, whose last frame runs into frame 0.

`chart` puts every note on a hit of the song's drum stem that sits on its beat grid (in level 4 also on the voice's and
the band's attacks between the drums), never on an empty beat, and the
stretch is chosen by `best_start` for a hit on nearly every beat and a dense, louder level 4. Exit 3 where a song has
none. Only small things move on a hit; the picture as a whole never flashes. The knob is `body` (the subject)."""
import json, math, os, random, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K
from kickgame_video import FPS, W, H, _jload, text_pil

BODIES = {'cheeks': ('CLENCH', 'TO THE BEAT', 'AND', 'RELAX', 258), 'eyes': ('WINK', 'TO THE BEAT', 'EYES', 'OK?', 256),
          'brows': ('EYEBROWS', 'TO THE BEAT', 'FACE', 'OK?', 276), 'toes': ('TOES', 'TO THE BEAT', 'CRAMP', 'YET?', 278)}
NAMES = ('WARM UP', 'DOUBLES', 'BOTH', 'SORRY')
LX, RX = 70, 200                                    # the two lanes
VY = 90.0                                           # how fast things fall, art pixels a second
TOP = 142                                           # where they come out
LEFT, RIGHT = (255, 214, 64), (122, 112, 255)
WHITE, INK = (255, 255, 255), (18, 12, 28)
CREAM = (255, 246, 220)


# ------------------------------------------------------------ the chart
def bars(spb):
    """Bars in levels 1-4 and in the pause at the end: about 20 s in all."""
    bar = 4 * spb; nb = max(7, int(round(20.5 / bar))); fast = max(1, int(round(3.6 / bar))); rest = nb - 1 - fast
    a = -(-rest // 3); b = -(-(rest - a) // 2); return a, b, rest - a - b, fast, 1


def chart(hits, spb, seed=0):
    """hits: {sixteenth from the first bar line: (seconds, kind, strength)}. Returns ([(seconds, lanes, level)], [level
    starts in beats], beats in all); lanes is 'L', 'R' or 'LR'. Every time returned is one of `hits`."""
    r = random.Random(seed * 101 + 7); bl = bars(spb); st = [0]
    for x in bl: st.append(st[-1] + 4 * x)
    every, hits = hits, {q: h for q, h in hits.items() if h[1] != 'part'}; drum = lambda q: q in hits and hits[q][1] != 'hat'
    out = []; step = 1 if spb >= .42 else 2; lane = 0; first = 2 if spb < .7 else 1
    for b in range(first, st[1], step):                                              # 1: turn about
        if 4 * b in hits: out.append((hits[4 * b][0], 'LR'[lane], 1)); lane ^= 1
    ands = sum(4 * b + 2 in hits for b in range(st[1], st[2], 2)) * 2 >= .6 * (st[2] - st[1]) and spb >= .42
    for b in range(st[1], st[2]):                                                    # 2: twice each side
        q = 4 * b
        if ands:                                                               # beat and "and" on one side, then the other
            if q in hits: out.append((hits[q][0], 'LR'[lane], 2))
            if q + 2 in hits and b % 2 == 0: out.append((hits[q + 2][0], 'LR'[lane], 2))
            lane ^= 1
        else:
            if q in hits: out.append((hits[q][0], 'LR'[lane], 2))
            if b % 2: lane ^= 1
    for q in range(4 * st[2], 4 * st[3], 2):                                         # 3: both on the back beat, one side off the beat
        if q not in hits: continue
        if q % 8 == 4: out.append((hits[q][0], 'LR', 3)); continue
        if q % 4 and spb < .42 and not drum(q): continue
        if r.random() < .75: lane ^= 1
        out.append((hits[q][0], 'LR'[lane], 3))
    for q in range(4 * st[3], 4 * st[4]):                                            # 4: everything
        if q not in every: continue
        t = every[q][0]
        if q % 8 == 4 or (q % 2 == 0 and q - 1 not in every and r.random() < .4): out.append((t, 'LR', 4)); continue
        if r.random() < .8 or q - 1 in every: lane ^= 1                            # never one side twice on neighbouring sixteenths
        out.append((t, 'LR'[lane], 4))
    if 4 * st[4] in hits: out.append((hits[4 * st[4]][0], 'LR', 4))                  # the last one, on the bar line
    return sorted(out), st, st[5]


def mix_attacks(path):
    """Every attack you can hear in the finished song (s), found in the mix itself at 3 ms steps. A separated stem's
    attack can sit 20-40 ms off what the mix plays, so the stems only say which hits there are, and this says when.
    Returns (times, strengths, clear): clear is False where another attack about as strong sits within 50 ms, so that
    nobody could say which of the two a note should land on."""
    import numpy as np, soundfile as sf, librosa
    y, sr = sf.read(path, dtype='float32', always_2d=True); y = y.mean(1); hop = 128
    e = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop, n_fft=1024, center=True); k = lambda sec: max(1, int(round(sec * sr / hop)))
    pk = librosa.util.peak_pick(e, pre_max=k(.025), post_max=k(.025), pre_avg=k(.1), post_avg=k(.1), delta=.12 * np.percentile(e, 95), wait=k(.04))
    out = {}; w = np.hanning(512).astype(np.float32); st = 48; lo, n = int(.060 * sr), int(.120 * sr)     # then each to about a millisecond: where a short window's spectrum climbs fastest
    for c in pk * hop:
        a = c - lo - 256
        if a < 0 or a + 512 + n > len(y): continue
        f = np.log1p(200 * np.abs(np.fft.rfft(np.stack([y[a + j:a + j + 512] for j in range(0, n, st)]) * w, axis=1))); up = np.convolve(np.maximum(0, f[4:] - f[:-4]).sum(1), np.ones(3), 'same')
        ms = ((np.arange(len(up)) + 2) * st - lo) / sr; mid = np.abs(ms) < .016; j = int(np.argmax(np.where(mid, up, -1))); far = np.abs(ms - ms[j]); other = up[(far > .009) & (far < .047)].max()
        out[c / sr + float(ms[j])] = (float(up[j]), bool(other < .92 * up[j]))
    t = sorted(out); return np.array(t), np.array([out[x][0] for x in t]), np.array([out[x][1] for x in t])


def song_hits(song_dir, song):
    """{sixteenth of the song's beat grid: (seconds in the master, kind, strength)}: the drum stem's attacks within 35 ms
    of the grid, the strongest where two share a place, each timed by the attack heard in the finished mix. Where the drums leave a sixteenth empty, a plain attack in the
    voice, the bass or the rest of the band may fill it (kind 'part'): only level 4 plays those."""
    import numpy as np, soundfile as sf, beat as A
    off = float(song.get('stems_start_sec') or 0); out = {}; mix, power, clear = mix_attacks(os.path.join(song_dir, 'master.ogg'))
    for stem in ('Drums', 'Vocals', 'Other', 'Bass'):
        p = os.path.join(song_dir, 'stems', stem + '.ogg')
        if not os.path.exists(p):
            if stem == 'Drums': return {}
            continue
        y, sr = sf.read(p, dtype='float32', always_2d=True); y = y.mean(1); t, s = A.onsets(y, sr); d = stem == 'Drums'; kinds = A.drum_kinds(y, sr, t) if d else ['part'] * len(t)
        for x, k, v in zip(t + off, kinds, s):
            near = [j for j in range(*np.searchsorted(mix, (x - .03, x + .03))) if clear[j]]
            if not near: continue                             # not heard as an attack in the song itself
            x = float(mix[max(near, key=lambda j: power[j])]); q = int(round(A.beat_of_time(song, x) * 4)); old = out.get(q)
            if abs(A.time_of_beat(song, q / 4) - x) > (.035 if d else .025) or v < (.12 if d else .4): continue
            if old is None or (v > old[2] and (old[1] == 'part') == (k == 'part')): out[q] = (float(x), k, float(v))
    return out


def best_start(hits, spb, loud, last, want=None):
    """The bar line (in beats) to start on: a hit on nearly every beat of levels 1-3, level 4 as full as the song gets and
    louder than what came before. Among starts nearly as good as the best, the one nearest `want`. None: no such stretch."""
    bl = bars(spb); st = [0]
    for x in bl: st.append(st[-1] + 4 * x)
    ok = []; drums = {q for q, h in hits.items() if h[1] != 'part'}
    for b0 in range(0, int(last) - st[5] + 1, 4):
        on = [4 * (b0 + b) in drums for b in range(1, st[3])]; first = any(4 * (b0 + b) in drums for b in ([1, 2] if spb >= .42 else [2]))
        fast = sum(q in hits for q in range(4 * (b0 + st[3]), 4 * (b0 + st[4]))) / (4 * bl[3] * spb)
        up = loud(b0 + st[3], b0 + st[4]) / (loud(b0, b0 + st[3]) + 1e-6)
        if not first or sum(on) / len(on) < .66 or fast < 5 or 4 * (b0 + st[4]) not in drums: continue
        ok.append((sum(on) / len(on) + .16 * min(fast, 8.5) + .5 * min(up, 1.5), b0))
    if not ok: return None
    top = max(ok)[0]; near = [b for s, b in ok if s >= top - .2]
    return min(near, key=lambda b: abs(b - want)) if want is not None else max(ok)[1]


# ------------------------------------------------------------ small pixel tools
class Sprite:
    """A little canvas of its own, drawn once: rgb and where it is solid."""
    def __init__(self, w, h, draw):
        import numpy as np
        c = np.full((h, w, 3), -1, np.float32); draw(c); self.m = c[..., 0] >= 0; self.c = c; self.w, self.h = w, h

    def put(self, c, x, y, tint=None):
        x, y = int(round(x)), int(round(y)); x0, y0 = max(0, x), max(0, y); x1, y1 = min(c.shape[1], x + self.w), min(c.shape[0], y + self.h)
        if x1 <= x0 or y1 <= y0: return
        s = (slice(y0 - y, y1 - y), slice(x0 - x, x1 - x)); m = self.m[s]; d = c[y0:y1, x0:x1]; d[m] = self.c[s][m] if tint is None else self.c[s][m] * tint


def ell(c, x, y, rx, ry, col, **k):
    import numpy as np
    from pix8 import solid
    yy, xx = np.ogrid[0:c.shape[0], 0:c.shape[1]]; m = ((xx - x) / rx) ** 2 + ((yy - y) / ry) ** 2 <= 1; solid(c, m, col, **k); return m


def poly(c, pts, col, **k):
    from pix8 import solid, poly_mask
    m = poly_mask(pts, c.shape[0], c.shape[1]); solid(c, m, col, **k); return m


def box(c, x0, y0, x1, y1, col): c[max(0, int(y0)):max(0, int(y1)), max(0, int(x0)):max(0, int(x1))] = col


def line(c, pts, col, w=1):
    import cv2, numpy as np
    m = np.zeros(c.shape[:2], np.uint8); cv2.polylines(m, [np.round(np.asarray(pts, float)).astype(np.int32)], False, 1, w); c[m > 0] = col


def shade(c, m, col, t):
    """Dither `col` over the part of m where t (0..1) is high."""
    from pix8 import BY
    import numpy as np
    c[m & (np.broadcast_to(t, m.shape) > BY[:c.shape[0], :c.shape[1]])] = col


def face(c, x, y, s, happy=True):
    """A small face: open and pleased, or screwed up tight when s (the squeeze) is high."""
    if s >= .5:
        for d in (-1, 1): line(c, [(x + d * 13, y - 5), (x + d * 6, y - 1), (x + d * 13, y + 3)], INK, 2)
        box(c, x - 7, y + 7, x + 8, y + 14, INK); box(c, x - 5, y + 8, x + 6, y + 13, WHITE)
        for j in (-2, 2): box(c, x + j, y + 8, x + j + 1, y + 13, INK)
        box(c, x - 5, y + 10, x + 6, y + 11, INK)
    else:
        for d in (-1, 1): ell(c, x + d * 10, y - 1, 3.6, 5, INK, ink=None, rim=False); box(c, x + d * 10 - 2, y - 4, x + d * 10, y - 2, WHITE)
        line(c, [(x - 5, y + 7), (x - 3, y + 9), (x + 3, y + 9), (x + 5, y + 7)], INK, 2)
        for d in (-1, 1): box(c, x + d * 17 - 3, y + 5, x + d * 17 + 3, y + 8, (255, 116, 122))


# ------------------------------------------------------------ the four parts. l, r: how hard each side is squeezed, 0..1
OY = 196                                            # the top row of a body's own canvas (270 x 180)


def body_cheeks(c, l, r):
    import numpy as np
    cy = 306 - OY
    for d in (-1, 1):                                                                # legs and trainers
        box(c, 135 + d * 24 - 6, cy + 36, 135 + d * 24 + 7, cy + 58, INK); box(c, 135 + d * 24 - 5, cy + 36, 135 + d * 24 + 6, cy + 57, (240, 150, 104)); box(c, 135 + d * 24 - 6, cy + 48, 135 + d * 24 + 7, cy + 53, WHITE)
        ell(c, 135 + d * 29, cy + 59, 15, 7, (74, 196, 190)); box(c, 135 + d * 29 - 14, cy + 63, 135 + d * 29 + 15, cy + 66, WHITE)
    for d, s in ((-1, l), (1, r)):                                                   # arms: up when that side is squeezed
        a = (135 + d * 78, cy + 2); e = (135 + d * 104, cy + 14 - 22 * s); h = (135 + d * (108 - 6 * s), cy + 26 - 58 * s); line(c, [a, e, h], INK, 9); line(c, [a, e, h], (244, 156, 108), 5); ell(c, h[0], h[1], 8, 8, WHITE)
    for d, s in ((-1, l), (1, r)):
        x = 135 + d * (44 - 7 * s); y = cy - 3 * s; m = ell(c, x, y, 47 - 9 * s, 49 - 1 * s, (255, 182, 112), hi=(255, 226, 168), lo=(232, 112, 92)); yy, xx = np.mgrid[0:c.shape[0], 0:c.shape[1]]
        shade(c, m, (255, 134, 112), np.clip((d * (xx - x)) / 60 + (yy - y) / 95 - .12 + .38 * s, 0, .92)); shade(c, m, (255, 220, 158), np.clip(.75 - np.hypot(xx - (x - 15), yy - (y - 27)) / 22, 0, 1))
        if s > .4:                                                                   # the dimple, and lines of effort
            line(c, [(x + d * 27, y - 13), (x + d * 21, y - 3), (x + d * 21, y + 9), (x + d * 27, y + 18)], (204, 78, 84), 2)
        face(c, x - d * 1, y + 1, s)
    line(c, [(135, cy - 37), (135 + 3 * (l - r), cy - 8), (135 + 3 * (l - r), cy + 20), (135, cy + 41)], (168, 58, 72), 3)


def body_eyes(c, l, r):
    import numpy as np
    cy = 332 - OY; g, gd = (104, 206, 92), (58, 150, 84); yy, xx = np.mgrid[0:c.shape[0], 0:c.shape[1]]
    for d in (-1, 1): ell(c, 135 + d * 98, cy + 27, 26, 12, gd)
    m = ell(c, 135, cy, 112, 41, g, hi=(178, 246, 130), lo=(48, 126, 80)); shade(c, m, gd, np.clip((yy - cy) / 60, 0, .9))
    m = ell(c, 135, cy + 20, 74, 17, (232, 246, 172), ink=None, rim=False)
    for d, s, x in ((-1, l, LX), (1, r, RX)):
        y = 290 - OY; m = ell(c, x, y, 37, 34, g, hi=(178, 246, 130), lo=(48, 126, 80)); e = ell(c, x, y - 1, 28, 26, (255, 252, 238), hi=WHITE, lo=(214, 214, 220))
        if s < .95:
            ell(c, x, y - 6, 14, 14, (255, 176, 48), hi=(255, 214, 90)); ell(c, x, y - 6, 9, 10, INK, ink=None, rim=False); box(c, x - 6, y - 14, x - 1, y - 9, WHITE); box(c, x + 3, y - 4, x + 5, y - 2, WHITE)
        if s > .05:                                                                  # the lid comes down, and the cheek up to meet it
            lid = e & ((yy < y - 27 + 40 * s) | (yy > y + 27 - 14 * s)); c[lid] = gd; c[lid & (yy < y - 27 + 40 * s - 4)] = (86, 184, 88)
            if s > .8:
                line(c, [(x - 27, y + 6), (x - 14, y + 13), (x + 14, y + 13), (x + 27, y + 6)], INK, 4)
                for j in (-20, 0, 20): line(c, [(x + j, y + 13 - abs(j) // 5), (x + j * 1.3, y + 21 - abs(j) // 5)], INK, 3)
        ell(c, 135 + d * 74, cy + 9, 9, 5, (255, 142, 132), ink=None, rim=False); box(c, 135 + d * 8 - 1, cy - 14, 135 + d * 8 + 2, cy - 11, INK)
    o = max(l, r); line(c, [(80, cy + 1), (100, cy + 12), (135, cy + 16), (170, cy + 12), (190, cy + 1)], INK, 3)
    if l > .5 and r > .5: m = ell(c, 135, cy + 19, 20, 11, (130, 30, 58)); ell(c, 135, cy + 26, 11, 8, (255, 110, 128), ink=None)
    elif o > .5: x = 104 if l > r else 166; ell(c, x, cy + 20, 8, 9, (255, 110, 128))


def body_brows(c, l, r):
    import numpy as np
    sk, sd, hair = (250, 190, 146), (218, 130, 108), (206, 84, 38); yy, xx = np.mgrid[0:c.shape[0], 0:c.shape[1]]; cy = 312 - OY; up = max(l, r)
    m = poly(c, [(24, 180), (46, 156), (104, 146), (166, 146), (224, 156), (246, 180)], (222, 56, 72))
    for x in range(40, 240, 26): c[m & (abs(xx - x) < 6)] = (252, 238, 216)
    for d, s in ((-1, l), (1, r)): ell(c, 135 + d * 96, cy + 2 - 5 * s, 13, 17, sk); ell(c, 135 + d * 97, cy + 2 - 5 * s, 6, 10, sd, ink=None, rim=False)
    m = ell(c, 135, cy, 94, 60, sk, hi=(255, 224, 186), lo=(204, 116, 98)); shade(c, m, sd, np.clip((np.abs(xx - 135) - 56) / 60 + (yy - cy) / 160, 0, .8))
    line(c, [(135, cy - 60), (128, cy - 74), (138, cy - 80), (146, cy - 74)], hair, 4)                          # one curl
    for y in (cy - 44, cy - 36): line(c, [(110, y + 2), (122, y - 2 * up), (148, y - 2 * up), (160, y + 2)], sd, 2)
    for d, s, x in ((-1, l, 88), (1, r, 182)):
        ell(c, x, cy + 5, 19, 14 + 4 * s, WHITE, lo=(206, 206, 220)); ell(c, x, cy + 1 - 3 * s, 8, 9, (70, 150, 190)); ell(c, x, cy + 1 - 3 * s, 4.5, 5.5, INK, ink=None, rim=False); box(c, x - 4, cy - 4 - 3 * s, x - 1, cy - 1 - 3 * s, WHITE)
        bx, by = (LX + 10 if d < 0 else RX - 10), cy - 17 - 19 * s
        top = [(bx - d * 40, by + 6), (bx - d * 30, by - 5), (bx - d * 10, by - 10 - 4 * s), (bx + d * 14, by - 9), (bx + d * 34, by - 2), (bx + d * 44, by + 9)]
        poly(c, top + [(bx + d * 26, by + 9), (bx, by + 7 - 3 * s), (bx - d * 26, by + 11)], hair, hi=(255, 150, 72), lo=(140, 46, 32))
        for j in range(-28, 34, 9): line(c, [(bx + d * j, by + 4), (bx + d * (j + 5), by - 5)], (255, 150, 72), 2)
    ell(c, 135, cy + 18, 16, 13, (240, 142, 116), hi=(255, 206, 176))
    for d, s in ((-1, l), (1, r)):                                                    # a moustache whose ends go up too
        poly(c, [(135, cy + 29), (135 + d * 26, cy + 27), (135 + d * 50, cy + 35), (135 + d * 66, cy + 24 - 9 * s), (135 + d * 74, cy + 13 - 12 * s), (135 + d * 73, cy + 30 - 9 * s), (135 + d * 56, cy + 46), (135 + d * 22, cy + 45), (135, cy + 38)], hair, hi=(255, 150, 72), lo=(140, 46, 32))
    if l > .5 and r > .5: ell(c, 135, cy + 48, 11, 8, (120, 30, 48))
    else: line(c, [(124, cy + 48), (135, cy + 51), (146, cy + 48)], INK, 2)


def body_toes(c, l, r):
    import numpy as np
    sk, sd = (246, 178, 134), (206, 112, 100); yy, xx = np.mgrid[0:c.shape[0], 0:c.shape[1]]
    for d, s, x in ((-1, l, LX + 2), (1, r, RX - 2)):
        m = poly(c, [(x - 42, 120), (x - 44, 180), (x + 44, 180), (x + 42, 120), (x + 30, 108), (x - 30, 108)], (240, 92, 70))                    # the sock
        for y in range(128, 180, 18): c[m & (yy >= y) & (yy < y + 8)] = (255, 236, 200)
        ell(c, x, 112, 44, 14, sk, lo=sd)
        for j in (4, 3, 2, 1, 0):                                                    # toes, the big one on the inside, each with its own reach
            tx = x - d * (29 - (0, 23, 38, 51, 62)[j]) ; rad = (15, 10.5, 9.5, 8.5, 7.5)[j]; ln = (30, 25, 20, 14, 8)[j]; ty = 104 - ln * (1 - .62 * s) + (6 * s)
            t = np.zeros(c.shape[:2], bool); t |= ((xx - tx) / rad) ** 2 + ((yy - ty) / (rad * (1 - .12 * s))) ** 2 <= 1; t |= (abs(xx - tx) <= rad) & (yy >= ty) & (yy < 114)
            from pix8 import solid
            solid(c, t, sk, hi=(255, 220, 180), lo=sd)
            if s < .5: ell(c, tx, ty - rad * .35, rad * .55, rad * .42, (255, 232, 222), ink=sd, rim=False)
            else:
                for q in (0, 5): line(c, [(tx - rad * .5, ty + 4 + q), (tx + rad * .5, ty + 4 + q)], sd, 2)
        poly(c, [(x - 45, 112), (x - 34, 120), (x - 25, 113), (x - 14, 121), (x - 3, 114), (x + 9, 121), (x + 20, 113), (x + 32, 121), (x + 45, 112), (x + 44, 138), (x - 44, 138)], (240, 92, 70))      # its torn edge
        face(c, x, 143, s)


# ------------------------------------------------------------ the four places. Drawn once; what moves is in `Stage.live`
class Stage:
    def __init__(self, body, seed, beats):
        import numpy as np
        from pix8 import ramp, BY, fbm
        self.body, self.beats = body, beats; r = random.Random(seed * 53 + 1); self.r = r; c = np.zeros((480, 270, 3), np.float32); yy, xx = np.mgrid[0:480, 0:270]; by = BY[:, :270]
        sky = lambda pal, y1: ramp(np.clip(yy / y1, 0, 1), pal, by); self.stars = [(r.randrange(270), r.randrange(4, 230), r.random()) for _ in range(70)]
        self.crowd = []; self.extra = []
        def hills(y, a, col, seed_, cell=60):
            h = fbm(1, 270, seed_, cells=(cell, cell // 2, 8))[0]; m = yy >= (y - a * h)[None, :]; c[m] = col; c[m & ~np.roll(m, 1, 0)] = np.minimum(255, np.array(col) * 1.25 + 14); tex = fbm(480, 270, seed_ + 3, cells=(16, 8, 4)); c[m & (tex > .6 + .3 * by)] = np.array(col) * .86; return m
        if body == 'cheeks':
            c[:] = sky([(66, 58, 140), (134, 74, 158), (232, 104, 138), (255, 156, 116), (255, 208, 132), (255, 236, 170)], 300); self.night = sky([(12, 10, 48), (34, 18, 84), (84, 28, 116), (150, 44, 130), (214, 78, 126), (250, 130, 110)], 300)
            self.sun = (135, 214); mask0 = hills(276, 50, (186, 92, 128), seed + 1) | hills(302, 44, (128, 78, 128), seed + 2, 40)
            for j in range(9):                                                       # rows of small trees far off
                x = 6 + j * 33 + r.randrange(-6, 6); ell(c, x, 281 + r.randrange(-3, 4), 13, 11, (86, 96, 116), ink=None)
            m = hills(330, 18, (74, 134, 92), seed + 4, 90); mask0 |= m
            for x, y, s in ((8, 214, 1), (262, 206, 1)):                              # two big trees frame it
                box(c, x - 8, y + 20, x + 9, 352, (92, 52, 56)); box(c, x - 8, y + 20, x - 4, 352, (140, 84, 72)); mask0[y + 20:352, max(0, x - 8):x + 9] = True
            g = yy >= 344 + (3 * np.sin(xx * .09)).astype(int); tex = fbm(480, 270, seed + 9, cells=(20, 10, 5, 3)); c[g] = ramp(.2 + .75 * tex - .3 * np.clip((yy - 344) / 140, 0, 1), [(34, 86, 74), (58, 126, 78), (104, 170, 84), (168, 210, 100)], by)[g]; mask0 |= g
            self.crowns = [(x + dx, y + dy, rad) for x, y in ((4, 206), (266, 200)) for dx, dy, rad in ((-14, 10, 24), (14, 12, 24), (0, -12, 26), (0, 14, 24))]; self.fruit = [(r.choice((r.randrange(0, 30), r.randrange(240, 270))), r.randrange(186, 226)) for _ in range(9)]
            for x, y, rad in self.crowns: m = ell(c, x, y, rad, rad * .84, (62, 128, 88), hi=(140, 196, 104), lo=(34, 80, 76)); mask0 |= m; shade(c, m, (34, 86, 80), np.clip((yy - y) / rad * .8, 0, .8))
            for x in range(-4, 270, 24):                                             # a fence
                if 60 < x < 200: continue
                poly(c, [(x, 356), (x, 326), (x + 5, 320), (x + 10, 326), (x + 10, 356)], (255, 232, 204)); mask0[318:357, max(0, x - 1):x + 12] = True
            kinds = ('cherry', 'lemon', 'blue', 'berry')
        elif body == 'eyes':
            c[:] = sky([(28, 26, 82), (62, 40, 124), (124, 62, 150), (206, 98, 150), (250, 158, 138)], 268); self.night = sky([(8, 14, 44), (14, 34, 78), (18, 66, 104), (30, 110, 124), (86, 170, 138)], 268)
            mask0 = hills(250, 40, (72, 52, 118), seed + 1) | hills(270, 30, (48, 44, 100), seed + 2, 30); self.sun = (135, 210); w = yy >= 268; mask0 |= w
            c[w] = ramp(np.clip((yy - 268) / 200, 0, 1), [(196, 104, 156), (112, 74, 158), (58, 66, 146), (30, 58, 118), (18, 38, 84)], by)[w]
            for _ in range(80): x, y, n = r.randrange(270), r.randrange(274, 478), r.randrange(6, 26); c[y, x:x + n] = np.minimum(255, c[y, x:x + n] * 1.25 + 12)
            for x, y, q in ((22, 376, 34), (250, 380, 38), (135, 384, 120)): ell(c, x, y, q, q * .22, (62, 150, 104), hi=(130, 206, 120), lo=(28, 94, 92))
            kinds = ('frog', 'lotus', 'frog', 'lotus')
        elif body == 'brows':
            a = np.arctan2(xx - 135, 320 - yy + 170); st = (np.floor(a * 13 + .5).astype(int) % 2) == 0; c[:] = np.where(st[..., None], (206, 44, 66), (250, 226, 190)); c *= (1.0 - .32 * np.clip(np.abs(xx - 135) / 150, 0, 1) - .14 * by)[..., None]; self.night = c * np.array((.34, .28, .62), np.float32) + (10, 0, 26); mask0 = np.zeros((480, 270), bool); self.sun = None
            stand = yy >= 262; c[stand & (yy < 352)] = (74, 26, 58); mask0 |= stand
            for row, y in enumerate((268, 288, 308, 328)): box(c, 0, y + 14, 270, y + 18, (128, 50, 76)); self.extra += [(x + 7 * (row % 2), y, r.randrange(5), r.random()) for x in range(-4, 274, 15)]
            ring = ((xx - 135) / 170) ** 2 + ((yy - 424) / 84) ** 2 <= 1; c[(yy >= 350)] = (92, 34, 62); edge = ((xx - 135) / 182) ** 2 + ((yy - 424) / 92) ** 2 <= 1; c[edge] = (244, 190, 70); tex = fbm(480, 270, seed + 9, cells=(20, 10, 5, 3)); c[ring] = ramp(.2 + .7 * tex, [(178, 112, 62), (214, 146, 82), (240, 184, 112)], by)[ring]
            kinds = ('ball', 'seal', 'ball', 'seal')
        else:
            c[:] = sky([(44, 40, 92), (60, 54, 118), (84, 70, 142)], 340); self.night = c * np.array((.5, .4, .9), np.float32); mask0 = np.zeros((480, 270), bool); self.sun = None
            for x in range(0, 270, 18): c[:300, x] = c[:300, x] * .88
            for x in range(9, 270, 18):
                for y in range(12, 296, 24): c[y - 1:y + 2, x] = (124, 106, 184); c[y, x - 1:x + 2] = (124, 106, 184)
            self.win = (135, 212)                                                    # the window behind the lanes: a moon, stars, a sleeping town
            box(c, 92, 184, 178, 262, INK); box(c, 94, 186, 176, 260, (250, 226, 190)); box(c, 98, 190, 172, 256, (18, 26, 74)); mask0[:] = True; ell(c, 152, 208, 11, 11, (255, 240, 190))
            for x, h_ in ((98, 18), (110, 27), (122, 14), (134, 30), (148, 20), (160, 24)): box(c, x, 256 - h_, x + 12, 256, (40, 44, 104)); box(c, x + 3, 260 - h_, x + 5, 263 - h_, (255, 210, 110)); box(c, x + 7, 265 - h_, x + 9, 268 - h_, (255, 210, 110))
            box(c, 133, 188, 137, 258, (250, 226, 190)); box(c, 96, 222, 174, 225, (250, 226, 190))
            for d in (-1, 1): m = poly(c, [(135 + d * 44, 178), (135 + d * 64, 178), (135 + d * 66, 268), (135 + d * 50, 268)], (232, 92, 96)); poly(c, [(135 + d * 70, 176), (135 - d * 0 + d * 70, 182), (135, 182), (135, 176)], (255, 206, 96))
            box(c, 0, 296, 270, 300, (32, 24, 62)); q = [(255, 134, 110), (90, 190, 180), (255, 206, 96), (122, 112, 220)]                         # a patchwork quilt
            for y in range(300, 480, 30):
                for x in range(0, 270, 30): box(c, x, y, x + 30, y + 30, np.array(q[(x // 30 * 3 + y // 30 * 2 + (x * y // 900) % 2) % 4]) * (.86 - .0016 * (y - 300))); c[y + 3:y + 27:4, x + 3] = c[y + 3:y + 27:4, x + 26] = c[y + 3, x + 3:x + 27:4] = c[y + 26, x + 3:x + 27:4] = CREAM
            kinds = ('bear', 'clock', 'bear', 'clock')
        self.day, self.mask, self.yy, self.xx = c, mask0, yy, xx
        self.night = np.where(mask0[..., None], c * np.array((.56, .5, .86), np.float32), self.night)
        self.small = {k: Sprite(30, 34, lambda cc, k=k: critter(cc, k)) for k in set(kinds)}
        for j in range(8): self.crowd.append((4 + j * 36 + r.randrange(-3, 4), 398 + (j % 2) * 26, kinds[(j + j // 4) % 4], j % 2))
        self.confetti = [(r.randrange(270), r.random(), r.choice((LEFT, RIGHT, (255, 120, 150), (110, 236, 200))), r.uniform(1, 3)) for _ in range(46)]

    def live(self, c, u, b, k, sn, bass, wild):
        """u: 0..1 through the video; b: beats; k, sn: how fresh the last kick and snare are; wild: 0..1, level 4's night."""
        import numpy as np
        from pix8 import glow, BY
        cyc = lambda n, p=0.: math.sin(2 * math.pi * (n * u + p)); yy, xx = self.yy, self.xx
        c[:] = self.day if wild <= 0 else self.night if wild >= 1 else self.day * (1 - wild) + self.night * wild
        if self.sun:                                                                 # slow rays, a sun (or a moon) that dances
            sx, sy = self.sun; free = ~self.mask; a = np.arctan2(yy - sy, xx - sx) / (2 * math.pi) * 14 + u * 14; ray = free & ((a % 1) < .5) & (BY[:, :270] > .45); c[ray] = c[ray] * .82 + np.array((255, 232, 150), np.float32) * (.18)
            sy = sy + 4 * math.cos(b * math.pi); rad = 27 + 2 * k; d2 = (xx - sx) ** 2 + (yy - sy) ** 2; col = (255, 238, 150) if self.body == 'cheeks' else (255, 236, 214)
            c[free & (d2 < (rad + 9) ** 2) & (BY[:, :270] < .5)] = np.array(col) * .92; c[free & (d2 < rad * rad)] = col
            for d in (-1, 1): box(c, sx + d * 9 - 2, sy - 5, sx + d * 9 + 2, sy + 1, (196, 106, 92))
            line(c, [(sx - 6, sy + 6), (sx, sy + 9), (sx + 6, sy + 6)], (196, 106, 92), 2)
        for x, y, p in self.stars if self.body != 'brows' else ():
            if not self.mask[y, x] and (wild > .5 or y < 110) and p + .4 * cyc(6, p) > .45: c[y, x] = (255, 250, 220)
        if self.body == 'toes':
            for x, y, p in self.stars[:16]:
                x, y = 99 + x % 72, 191 + y % 30
                if p + .4 * cyc(6, p) > .4 and (x - 152) ** 2 + (y - 208) ** 2 > 160 and abs(x - 135) > 3: c[y, x] = (255, 250, 220)
            for d in (-1, 1):                                                        # two lamps, lit by the bass
                x = 135 + d * 118; glow(c, x, 246, 24, (120, 84, 30), .4 + .3 * bass); box(c, x - 2, 252, x + 3, 288, (200, 150, 96)); poly(c, [(x - 9, 226), (x + 9, 226), (x + 17, 254), (x - 17, 254)], (255, 206, 96), lo=(230, 140, 70)); box(c, x - 14, 286, x + 15, 298, (120, 70, 90))
        if self.body == 'cheeks':
            for j in range(3):                                                       # clouds, once round a video
                x = (j * 118 + 330 * u) % 330 - 40; y = 150 + 20 * j - 12 * (j == 1)
                for dx, dy, q in ((0, 0, 11), (13, -5, 13), (27, 0, 10)): m = ((xx - x - dx) / q) ** 2 + ((yy - y - dy) / (q * .6)) ** 2 <= 1; m &= ~self.mask; c[m] = np.array((255, 226, 214)) * (1 - .45 * wild)
            for j, (x, y) in enumerate(self.fruit): q = 2 * abs(math.sin(math.pi * b)) if j % 2 == int(b) % 2 else 0; ell(c, x, y + q, 5, 5, (255, 150, 104))
        if self.body == 'eyes':
            for j in range(12):                                                      # reeds that sway
                x = 5 + (j % 6) * 8 + (222 if j >= 6 else 0); h = 92 + (j * 37) % 46; sway = 5 * cyc(4, j * .11) + 2 * k; y = 372; line(c, [(x, y), (x + sway * .4, y - h * .6), (x + sway, y - h)], (24, 84, 84) if j % 2 else (40, 116, 92), 3)
                if j % 2 == 0: ell(c, x + sway, y - h - 4, 4, 10, (150, 84, 66))
            for j in range(10): x = 30 + (j * 53) % 215; y = 176 + (j * 29) % 80; q = .5 + .5 * cyc(5 + j % 3, j * .17); glow(c, x + 6 * cyc(2, j * .3), y + 5 * cyc(3, j * .2), 3, (190, 220, 90), q)
        if self.body == 'brows':
            for x, y, q, p in self.extra:                                            # a crowd that bobs, row by row
                yb = y + 6 - 3 * abs(math.sin(math.pi * (b + p * .12))); col = ((250, 190, 146), (190, 120, 90), (255, 214, 170), (140, 86, 70), (226, 158, 120))[q]; box(c, x - 1, yb - 1, x + 9, yb + 9, (40, 14, 40)); box(c, x, yb, x + 8, yb + 8, np.array(col) * (.72 - .22 * wild)); box(c, x, yb - 2, x + 8, yb + 1, ((90, 40, 60), (250, 200, 90), (60, 60, 120))[q % 3])
            for j in range(18):                                                      # a string of bulbs, two in three lit, stepping on the beat
                x = 6 + j * 15.2; y = 134 + 9 * math.sin(math.pi * (j % 6) / 6); on = (j + int(b)) % 3 != 0; ell(c, x, y, 3.4, 3.4, (255, 220, 110) if on else (150, 82, 60))
            for d in (-1, 1):                                                        # two slow spotlights
                x1 = 135 + d * 52 + 46 * cyc(3, .25 * d); t = np.clip((yy - 120) / 240, 0, 1); m = (np.abs(xx - (135 + d * 128 + (x1 - 135 - d * 128) * t)) < 5 + 34 * t) & (yy > 120) & (yy < 352) & (BY[:, :270] > .62); c[m] = np.minimum(255, c[m] + (56, 48, 26))
        for x, y, kind, side in self.crowd:                                          # the little ones in front hop on their own beat
            hop = 9 * abs(math.sin(math.pi * b)) if (int(b) % 2 == side or wild > .5) else 0; ell(c, x + 15, y + 32, 11 - hop * .4, 3, np.array((20, 34, 50)), ink=None, rim=False); self.small[kind].put(c, x, y - hop)
        if wild > 0:
            for x, p, col, w in self.confetti:
                y = (p + u * 9) % 1 * 330 + 20; q = int(w * abs(math.sin(9 * u * 6 + p * 20))) + 1; yi, xi = int(y), int(x + 6 * math.sin(p * 30 + y * .05)) % 268; c[yi:yi + 3, xi:xi + q] = np.array(col) * wild + c[yi:yi + 3, xi:xi + q] * (1 - wild)


def critter(c, k):
    def eyes(x, y, d=4): [box(c, x + s * d - 1, y - 2, x + s * d + 1, y + 1, INK) for s in (-1, 1)]; line(c, [(x - 2, y + 3), (x, y + 4), (x + 2, y + 3)], INK, 1)
    if k == 'cherry':
        line(c, [(9, 20), (15, 5), (21, 20)], (70, 130, 70), 2); poly(c, [(15, 6), (24, 2), (26, 7)], (96, 180, 84)); ell(c, 9, 23, 7, 7, (232, 48, 76)); ell(c, 21, 23, 7, 7, (232, 48, 76)); eyes(9, 23, 3); eyes(21, 23, 3)
    elif k == 'lemon': ell(c, 15, 20, 12, 10, (255, 220, 70)); ell(c, 15, 9, 3, 3, (255, 220, 70), ink=None); eyes(15, 20)
    elif k == 'blue': ell(c, 15, 21, 10, 10, (92, 104, 214)); poly(c, [(10, 12), (13, 8), (15, 12), (18, 8), (20, 12)], (60, 66, 160)); eyes(15, 21)
    elif k == 'berry':
        poly(c, [(4, 13), (26, 13), (24, 23), (15, 31), (6, 23)], (240, 62, 88)); poly(c, [(5, 13), (15, 6), (25, 13), (15, 16)], (96, 180, 84)); eyes(15, 21)
        for x, y in ((9, 18), (21, 18), (12, 26), (18, 26)): c[y, x] = (255, 220, 150)
    elif k == 'frog': ell(c, 15, 23, 12, 8, (120, 210, 96)); [ell(c, 15 + d * 7, 14, 5, 5, (120, 210, 96)) for d in (-1, 1)]; [box(c, 15 + d * 7 - 1, 12, 15 + d * 7 + 1, 16, INK) for d in (-1, 1)]; line(c, [(9, 23), (15, 26), (21, 23)], INK, 1)
    elif k == 'lotus': [poly(c, [(15 + d * 3, 28), (15 + d * 13, 14 + abs(d) * 4), (15 + d * 5, 12), (15, 28)], (255, 150, 190)) for d in (-1, 1)]; poly(c, [(9, 26), (15, 7), (21, 26), (15, 30)], (255, 192, 214)); eyes(15, 21, 3)
    elif k == 'ball':
        m = ell(c, 15, 20, 11, 11, (70, 180, 230)); c[16:20][m[16:20]] = (255, 236, 200); c[24:27][m[24:27]] = (250, 90, 110); eyes(15, 21)
    elif k == 'seal': poly(c, [(5, 31), (9, 17), (21, 17), (25, 31)], (104, 116, 156)); ell(c, 15, 15, 8, 8, (124, 138, 180)); ell(c, 15, 4, 4, 4, (255, 206, 80)); eyes(15, 15, 4)
    elif k == 'bear': [ell(c, 15 + d * 9, 9, 5, 5, (176, 112, 78)) for d in (-1, 1)]; ell(c, 15, 19, 12, 11, (200, 134, 92)); ell(c, 15, 24, 5, 4, (244, 206, 160), ink=None); eyes(15, 19, 5)
    else: [ell(c, 15 + d * 8, 7, 4, 4, (255, 206, 96)) for d in (-1, 1)]; ell(c, 15, 19, 11, 11, (238, 92, 96)); ell(c, 15, 19, 8, 8, CREAM, ink=None); eyes(15, 19, 3); [box(c, 15 + d * 7 - 1, 29, 15 + d * 7 + 2, 32, INK) for d in (-1, 1)]


def token(body, lane):
    """What falls: its side's colour, shape and letter; the left one is round, the right one square-shouldered."""
    from pix8 import title
    col, hi = (LEFT, (255, 246, 170)) if lane == 'L' else (RIGHT, (190, 184, 255))
    def draw(c):
        if body == 'cheeks': line(c, [(19, 8), (22, 2)], (110, 66, 50), 3); poly(c, [(22, 5), (32, 1), (30, 8)], (96, 190, 90))
        elif body == 'eyes': [ell(c, 19 + d * 14, 11, 7, 6, (226, 240, 255)) for d in (-1, 1)]
        elif body == 'toes': [ell(c, 19 + d * 9, 8, 5, 5, (255, 236, 200)) for d in (-1, 1)]
        if lane == 'L': ell(c, 19, 20, 13, 13, col, hi=hi)
        else: poly(c, [(10, 8), (28, 8), (32, 12), (32, 28), (28, 32), (10, 32), (6, 28), (6, 12)], col, hi=hi)
        if body == 'brows': box(c, 8, 24, 31, 27, CREAM)
        title(c, lane, 19, 13 if body != 'brows' else 10, 2, WHITE)
    return Sprite(39, 36, draw)


# ------------------------------------------------------------ the video
class Video:
    def __init__(self, song_dir, seed, t0):
        import numpy as np, soundfile as sf, beat as A
        self.np = np; r = random.Random(seed * 7919 + 11); self.body = K.pick('body', list(BODIES), r); self.song = song = _jload(os.path.join(song_dir, 'song.json')); self.slug = os.path.basename(os.path.normpath(song_dir))
        self.master = os.path.join(song_dir, 'master.ogg'); end = sf.info(self.master).duration; spb = 60 / song['tempo']; self.gspb = spb
        hits = song_hits(song_dir, song); y, sr = sf.read(self.master, dtype='float32', always_2d=True); y = y.mean(1)
        def loud(a, b): s = y[int(A.time_of_beat(song, a) * sr):int(A.time_of_beat(song, b) * sr)]; return float(np.sqrt(np.mean(s ** 2) + 1e-12)) if len(s) else 0.
        b0 = best_start(hits, spb, loud, A.beat_of_time(song, end) - .5, A.beat_of_time(song, t0)) if hits else None
        if b0 is None: print('not rendered: no stretch of this song has drums on enough of its beats'); sys.exit(3)
        self.t0 = A.time_of_beat(song, b0); here = {q - 4 * b0: (t - self.t0, k, s) for q, (t, k, s) in hits.items() if q >= 4 * b0}
        self.notes, self.lv, nb = chart(here, spb, seed); self.nb = nb; self.T = nb * spb; self.t1 = self.t0 + self.T; self.n = int(round(self.T * FPS))
        self.notes = [(t, l, v, int(round(t * FPS))) for t, l, v in self.notes]
        self.hits = {s: [f for _t, l, _v, f in self.notes if s in l] for s in 'LR'}; d = A.load(self.slug, self.t0, self.t1)
        self.bass = np.convolve(np.r_[d['bass'][-4:], d['bass'], d['bass'][:4]], np.ones(9) / 9, 'valid'); self.kick, self.snare = ([f for f in d[k]] for k in ('kicks', 'snares'))
        self.stage = Stage(self.body, seed, nb); self.hy = BODIES[self.body][4]; self.tok = {s: token(self.body, s) for s in 'LR'}; self._b = {}
        self.credit_sp = text_pil('\u266a %s \u2014 %s' % (song.get('title', self.slug), song.get('artist', 'Close Quarters')), 30)

    def squeeze(self, side, i):
        """How hard a side is squeezed at frame i: all the way on the hit's own frame, held, then let go before the next."""
        fs = self.hits[side]; last = max((f for f in fs if f <= i), default=None)
        if last is None: return 0.
        nxt = min((f for f in fs if f > i), default=10 ** 6); hold = min(5, max(1, (nxt - last) // 2)); a = i - last
        k = 1. if a < hold else max(0., 1 - (a - hold + 1) / 3); return 0. if a and nxt - i == 1 else k      # open again just before the next one, so that every hit is seen to land

    def wild(self, t):
        a, b = self.lv[3] * self.gspb, self.lv[4] * self.gspb + .5; return max(0., min(1., (t - a) / .5 + .2)) if t < b else max(0., 1 - (t - b) / .8)

    def small(self, i):
        from pix8 import title, glow, BY
        np = self.np; c = np.zeros((480, 270, 3), np.float32); t = i / FPS; b = t / self.gspb; age = lambda fs: math.exp(-(i - max((f for f in fs if f <= i), default=-99)) / 4.); wild = self.wild(t); hy = self.hy
        self.stage.live(c, i / self.n, b, age(self.kick), age(self.snare), float(self.bass[min(i, len(self.bass) - 1)]), wild)
        for s, x, col in (('L', LX, LEFT), ('R', RX, RIGHT)):                         # the lanes
            q = c[TOP:hy + 6, x - 17:x + 18]; q *= .5; q += np.array((14, 8, 30)) * .9
            for d in (-18, 17): c[TOP:hy + 6, x + d:x + d + 2] = col
        l, r = (round(self.squeeze(s, i) * 3) / 3 for s in 'LR'); bob = 1 if (b % 1) < .3 and max(l, r) < .3 else 0; key = (l, r)
        if key not in self._b: self._b[key] = Sprite(270, 180, lambda cc: globals()['body_' + self.body](cc, l, r))
        self._b[key].put(c, 0, OY + bob)
        if self.body == 'cheeks':                                                    # stem and leaves, in front of the cheeks
            y = 262 + bob; sw = 3 * math.sin(math.pi * b); line(c, [(135, y + 10), (134, y - 4), (137, y - 12)], INK, 8); line(c, [(135, y + 10), (134, y - 4), (137, y - 12)], (130, 78, 56), 4)
            for d in (-1, 1): poly(c, [(135, y - 5), (135 + d * 13, y - 17 + d * sw), (135 + d * 33, y - 9 + d * sw), (135 + d * 15, y - 2)], (104, 196, 92), lo=(46, 128, 84)); line(c, [(135 + d * 5, y - 6), (135 + d * 25, y - 9 + d * sw)], (46, 128, 84), 1)
        fall = []; bounce = []
        for t_, ln, _lv, f in self.notes:                                             # what falls, and what has just bounced off
            for off in (0, self.n):
                a = i - f - off
                if a > 14 or (t_ + off / FPS - t) * VY > hy - TOP + 30: continue
                (fall if a <= 0 else bounce).append((t_ + off / FPS - t, ln, a))
        v = c[TOP:]                                                                  # nothing shows above the mouths of the lanes
        for dt, ln, a in sorted(fall, reverse=True):                                 # the nearest in front
            y = hy - max(0, dt) * VY - TOP
            if y < 0: continue
            yb = int(y) - 14
            if ln == 'LR' and yb > 3: box(v, LX, yb - 3, RX, yb + 4, INK); box(v, LX, yb - 2, 135, yb + 3, LEFT); box(v, 135, yb - 2, RX, yb + 3, RIGHT)
            for s in ln: self.tok[s].put(v, (LX if s == 'L' else RX) - 19, y - 32)
        for s, x, col in (('L', LX, LEFT), ('R', RX, RIGHT)):                         # where they come out
            box(c, x - 24, TOP - 9, x + 25, TOP + 8, INK); box(c, x - 22, TOP - 7, x + 23, TOP + 6, col); box(c, x - 22, TOP - 7, x + 23, TOP - 6, CREAM); title(c, 'LEFT' if s == 'L' else 'RIGHT', x, TOP - 4, 1, WHITE)
        for dt, ln, a in bounce:
            for s in ln:
                x, d = (LX, -1) if s == 'L' else (RX, 1); u = a / 14; col = LEFT if s == 'L' else RIGHT
                if a <= 9: self.tok[s].put(c, x - 19 + d * 58 * u, hy - 32 - 120 * u + 130 * u * u)
                if a <= 7:                                                           # a ring and chips: small, on the spot
                    rad = 13 + 4 * a; q = np.hypot(self.stage.xx[hy - 40:hy + 40, max(0, x - 44):x + 45] - x, (self.stage.yy[hy - 40:hy + 40, max(0, x - 44):x + 45] - hy) * 1.5); m = abs(q - rad) < 2.2 - .2 * a; c[hy - 40:hy + 40, max(0, x - 44):x + 45][m] = CREAM
                for j in range(9):
                    g = math.pi * (j + .5) / 9; v = 34 + 17 * (j % 3); px, py = x + math.cos(g) * v * u * 1.3, hy - math.sin(g) * v * u * 1.5 + 46 * u * u; e = 3 if a < 8 else 2; box(c, px - 1, py - 1, px + e + 1, py + e + 1, INK); box(c, px, py, px + e, py + e, col if j % 2 else CREAM)
        A, B, e1, e2, _ = BODIES[self.body]; sc = 7 if len(A) < 6 else 6 if len(A) == 6 else 5
        title(c, A, 135, 56, sc, WHITE, LEFT); title(c, B, 135, 56 + 7 * sc + 7, 3, WHITE, (206, 200, 255))
        lv = sum(b >= x - .25 for x in self.lv[:4]); done = b >= self.lv[4] + .6
        if done: title(c, e1, 135, 150, 2, WHITE); title(c, e2, 135, 168, 2, (255, 226, 110))
        else: title(c, 'LEVEL %d' % lv, 135, 150, 2, WHITE); title(c, NAMES[lv - 1], 135, 168, 2, (255, 226, 110) if lv < 4 else (255, 110, 120))
        return np.clip(c, 0, 255)

    def frame(self, i):
        import cv2
        np = self.np; c = self.small(i); hot = cv2.GaussianBlur(np.clip(c - 205, 0, 255), (0, 0), 2.5); big = np.clip(c + cv2.resize(hot, (270, 480)) * .35, 0, 255).astype(np.uint8); big = cv2.resize(big, (W, H), interpolation=cv2.INTER_NEAREST)
        sp = self.credit_sp; h, w = sp.shape[:2]; x0, y0 = int(W / 2 - w / 2), 1526 - h // 2; a = sp[..., 3:4] / 255.; big[y0:y0 + h, x0:x0 + w] = (big[y0:y0 + h, x0:x0 + w] * (1 - a) + sp[..., :3] * a).astype(np.uint8); return big

    def plan(self):
        return dict(caption=BODIES[self.body][0].lower() + ' to the beat', t0=round(self.t0, 3), t1=round(self.t1, 3), notes=[[round(t, 4), l, v, f] for t, l, v, f in self.notes], levels=[round(x * self.gspb, 3) for x in self.lv])

    def render(self, out):
        if '--frames' in sys.argv:
            from PIL import Image
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; cols = min(5, len(fs)); sheet = Image.new('RGB', (360 * cols, 640 * (-(-len(fs) // cols))))
            for j, f in enumerate(fs): sheet.paste(Image.fromarray(self.frame(f)).resize((360, 640), Image.BOX), ((j % cols) * 360, (j // cols) * 640))
            sheet.save(out); print('sheet', out, self.n, 'frames', self.plan()); return
        np = self.np; import soundfile as sf
        sr = sf.info(self.master).samplerate; y, _ = sf.read(self.master, start=int(round(self.t0 * sr)), frames=int(round(self.T * sr)), dtype='float32', always_2d=True); fi, fo = int(.008 * sr), int(.012 * sr)      # cut to the sample here: a seek in ffmpeg can land some milliseconds off
        y[:fi] *= np.linspace(0, 1, fi)[:, None]; y[-fo:] *= np.linspace(1, 0, fo)[:, None]; wav = out[:-4] + '.b.wav'; sf.write(wav, y, sr); tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'), '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'),
                              '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 90 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close()
        bad = p.wait(); os.remove(wav)
        if bad: sys.exit('ffmpeg failed')
        os.replace(tmp, out); rec = K.record(); rec['plan'] = self.plan(); rec['own_credit'] = True
        with open(out[:-4] + '.json', 'w') as f: json.dump(rec, f)
        print('done', out, rec['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); Video(sys.argv[1], int(sys.argv[2]), float(w.split(',')[0]) if w else 60.0).render(sys.argv[3])
