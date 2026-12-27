#!/usr/bin/env python3
"""Colour illusions: the same colour that looks like two, asked and then proven on the beat (a ready page:
colour.lies, paused until its Instagram account exists; see docs/brain/ready-pages.md).

    python studio/hue_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/hue_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

Every picture is drawn in code. A video is one illusion:
  munker    identical spheres/discs in a field of two alternating colours (Munker)  "same colour, or not?"
  confetti  identical pale grey dots in the same kind of field (confetti illusion)   "what colour are the dots?"
  bezold    one colour under thin black lines and under thin white lines (Bezold)   "which side is brighter?"
  (contrast one small square on two coloured grounds: too weak at phone size, out of rotation 2026-11-30)
  (cast     a table of balls behind a coloured filter, the middle ball grey: drawn, not yet in rotation)
Since 2026-11-30 the Munker field is full-width stripes of equal width, no gaps, 12 px (survives Instagram's
re-encode; docs/brain/research/munker.md), 7-8 stripes of each colour across a target.
Since 2026-12-19 (the niche's top reels, measured: a question for ~4.4 s, a proof held ~3 s, one payoff sentence):
  0 - ~4.4 s   the question, alone at the top (a bar fills under it). Its wording comes from a bank (ASKS) and turns
               with every video (CQ_TURN, set by nightly.py), so the same headline is not posted twice running.
  on the beat  an eyedropper takes one pixel from each piece: two patches fly up to where the question was and slide
               together into ONE proof bar, while the surroundings fade to plain grey (and, for munker/confetti, the
               stripes over the targets fade off them).
  ~3 s         the proof is HELD: the two patches side by side, touching, and under them the two hex codes READ OFF
               THE FRAME at the marked pixels with '=' between them (it is drawn as '≠' if they ever differed).
  ~9 - 11.5 s  the stripes come back and one payoff sentence (PAYOFFS, turning like the question) replaces the proof.
               The last 9 frames fade into frame 0, so the reel loops.
Choreographed in beats; a stretch too short exits 3. 11-12.5 s.
No finishing pass (studio/polish.py would grade and vignette the colours the video is about); the hex codes are true.
Knobs (studio/knobs.py): kind, set (the colours of that kind), page (dark, light), flip (which side is which), shape
(munker: sphere, disc or square), stripe (the stripes' width: 12, 14 or 16 px), grid (munker: six, four or two targets
a side), voice (off unless asked for: Kokoro reads the question and the payoff, studio/voice.py; only in Actions).
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
MAX_LEN = 24.0
PY0, PH = 470, 790                  # the picture: full width, y 470..1260 (40 px shorter since 2026-11-27: the swatches, codes and credit all fit under it)
GROUND = np.array([128, 128, 128], np.float32)     # what the surroundings fade to: a plain mid grey
SW, SY = 130, 1340                  # swatch size and centre line: swatches 1275-1405, codes ~1441, credit 1480
PAGES = {'dark': dict(bg=(26, 26, 28), txt=(240, 240, 236), dim=(120, 120, 120)),
         'light': dict(bg=(236, 236, 234), txt=(24, 24, 26), dim=(140, 140, 140))}
BACK = 'same colour.\nstill looks different.'
BAR_Y, BAR_W, BAR_H = 272, 210, 132     # the proof bar, where the question was: two patches of BAR_W x BAR_H that meet at x 540
CODE_Y = 396                            # the hex codes under it
# The headline, by kind. One is chosen per video by its turn (nightly.py CQ_TURN: how many of this style the account
# has made), so a wording comes round again only after every other one has been out. All of them are questions about
# what is on screen; none asks for a comment.
ASKS = {
    'munker': ['are these the\nsame colour?', 'one colour\nor two?', 'left and right:\nsame colour?',
               'how many colours\ndo you count?', 'same paint\non both sides?', 'do the two halves\nmatch?',
               'two colours here.\nor just one?', 'left half, right half.\nsame shade?', 'is the left side\nreally different?',
               'which half is\nthe odd one out?', 'would you say\nthese match?', 'same colour,\nor not?'],
    'confetti': ['what colour\nare the dots?', 'how many colours\nof dot?', 'are the dots\nall one colour?',
                 'left dots, right dots.\nsame colour?', 'which dots\nare grey?', 'do any two\ndots match?',
                 'what colour is\neach dot, really?', 'two kinds of dot.\nor one?', 'same dots\non both sides?',
                 'is any dot here\ncoloured at all?'],
    'bezold': ['which %s\nis brighter?', 'which %s\nis darker?', 'same %s\non both sides?', 'one %s\nor two?',
               'left or right:\nthe lighter %s?', 'are these the\nsame %s?', 'two shades of %s.\nor one?',
               'which side has\nthe deeper %s?'],
}
# The sentence after the proof. True of every kind in rotation (all three are made of stripes or lines).
PAYOFFS = ['same hex.\nyour brain did the rest.', 'same colour.\nstill looks different.', 'one colour.\nyou saw two.',
           'the code never changed.\nyour eyes did.', 'identical pixels.\ndifferent answers.',
           "knowing doesn't\nswitch it off.", 'the stripes did that.\nnot the colour.', 'same pixel value.\nlook again.',
           'it was one colour\nthe whole time.', 'measured the same.\nseen as two.', 'nothing changed\nbut the neighbours.',
           "your eyes guessed.\nthe hex didn't.", 'still two colours?\nstill one hex.']


def turn_of(seed):
    """Which wording this video takes: the account's count of this style (CQ_TURN, nightly.py), else the seed."""
    try: return int(os.environ['CQ_TURN'])
    except (KeyError, ValueError): return int(seed)


def lines_for(kind, turn, name=''):
    """(question, payoff) for a turn. The two banks have coprime lengths where it matters (12 or 10 or 8 against 13),
    so a question meets the same payoff again only after len(ASKS) * 13 videos."""
    bank = ASKS.get(kind)
    if not bank: return None, BACK
    ask = bank[turn % len(bank)]
    return (ask % name if '%s' in ask else ask), PAYOFFS[turn % len(PAYOFFS)]


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def ease(u): u = min(max(u, 0.0), 1.0); return u * u * (3 - 2 * u)


def mix(a, b, t): return np.asarray(a, np.float32) * t + np.asarray(b, np.float32) * (1 - t)


# ---- the illusions. Each draws the picture (PH x W, float RGB) for a given ctx (1 = surroundings shown, 0 = faded
# to grey), and gives two sample points (picture coordinates) that land on the pieces being compared.
def stripes(h, w, a, b, phase=0):
    """PH x W field of horizontal stripes, colour a on even stripes and b on odd, each w px tall, no gaps between.
    w is even and the picture starts on an even row (PY0), so every stripe covers whole 2x2 chroma blocks and
    Instagram's 4:2:0 re-encode keeps each stripe's own colour instead of averaging two into mud."""
    row = ((np.arange(h) // w) + phase) % 2 == 1
    img = np.empty((h, W, 3), np.float32); img[:] = a; img[row] = b
    return img, row


def disc_mask(h, cs, r, square=False):
    """Antialiased coverage (h x W, 0..1) of discs of radius r (or squares of half-side 0.9 r) at the integer centres cs."""
    m = np.zeros((h, W), np.float32)
    yy, xx = np.mgrid[-r - 2:r + 3, -r - 2:r + 3].astype(np.float32)
    cov = np.clip(r + 0.5 - np.sqrt(xx * xx + yy * yy), 0, 1)
    if square: cov = np.clip(0.9 * r + 0.5 - np.maximum(np.abs(xx), np.abs(yy)), 0, 1)
    for cx, cy in cs:
        y0, x0 = cy - r - 2, cx - r - 2
        sub = m[y0:y0 + cov.shape[0], x0:x0 + cov.shape[1]]
        np.maximum(sub, cov[:sub.shape[0], :sub.shape[1]], out=sub)
    return m


def sphere_shade(h, cs, r):
    """Per-pixel (shade, highlight) of identical lit spheres: every sphere is lit the same, pixel for pixel."""
    sh = np.ones((h, W), np.float32); hl = np.zeros((h, W), np.float32)
    yy, xx = np.mgrid[-r - 2:r + 3, -r - 2:r + 3].astype(np.float32)
    dx, dy = xx / r, yy / r; d2 = np.clip(dx * dx + dy * dy, 0, 1)
    nz = np.sqrt(1 - d2); L = np.float32([-0.45, -0.55, 0.70]); L /= np.linalg.norm(L)
    lam = np.clip(dx * L[0] + dy * L[1] + nz * L[2], 0, 1)
    s1 = 0.50 + 0.55 * lam; h1 = np.exp(-(((dx + 0.36) ** 2 + (dy + 0.42) ** 2) / 0.02)) * 0.75
    for cx, cy in cs:
        y0, x0 = cy - r - 2, cx - r - 2
        sh[y0:y0 + s1.shape[0], x0:x0 + s1.shape[1]] = s1; hl[y0:y0 + s1.shape[0], x0:x0 + s1.shape[1]] = h1
    return sh, hl


class Munker:
    """Munker's illusion (the chromatic White effect; Munker 1970). Two saturated colours alternate in stripes of equal
    width over the WHOLE picture, no gaps. Identical targets sit in it: on the left the target fills the b stripes, so
    the a stripes run over it; on the right it fills the a stripes and the b stripes run over it. A target takes on the
    colour of the stripes in FRONT of it (assimilation), so one colour reads as two. Fine stripes for the target
    (7-9 across a dot), 12 px at 1080 so they survive Instagram (docs/brain/research/munker.md). The proof: the
    stripes over the targets fade away and the ground goes grey, leaving the targets as they are: identical."""
    # Names are new on 2026-11-30: the old sets (gaps of black, 2-3 stripes per dot) are retired by name in nightly.yaml.
    SETS = {'yb_red':    dict(a=(255, 226, 0), b=(0, 64, 255), t=(255, 46, 92)),       # orange vs violet (Kitaoka's pair)
            'rc_pink':   dict(a=(255, 28, 36), b=(0, 196, 255), t=(236, 186, 214)),    # pink-red vs lilac-blue
            'gm_white':  dict(a=(0, 210, 70), b=(230, 0, 210), t=(222, 222, 222)),     # mint vs pink: a white that isn't
            'ob_yellow': dict(a=(255, 120, 0), b=(30, 90, 255), t=(255, 236, 90)),     # gold vs green-ish
            # 2026-12-19: four more, so two posts in a row are not the same picture
            'om_teal':   dict(a=(255, 140, 0), b=(236, 0, 200), t=(0, 226, 160)),      # green vs blue (Kitaoka's spirals)
            'rg_gold':   dict(a=(255, 40, 40), b=(0, 190, 80), t=(250, 200, 60)),      # orange vs lime
            'rb_violet': dict(a=(255, 36, 48), b=(24, 80, 255), t=(200, 70, 210)),     # hot pink vs purple
            'yb_green':  dict(a=(255, 226, 0), b=(0, 64, 255), t=(60, 200, 110)),      # yellow-green vs teal
            # 2026-12-27: four more: a pair rests 8 days between posts (nightly.py REPEAT_DAYS)
            'gv_white':  dict(a=(0, 214, 90), b=(140, 40, 255), t=(222, 222, 222)),    # mint vs lilac
            'ym_orange': dict(a=(255, 226, 0), b=(236, 0, 200), t=(255, 132, 84)),     # amber vs hot pink
            'yv_pink':   dict(a=(255, 226, 0), b=(120, 40, 255), t=(244, 120, 150)),   # peach vs purple-pink
            'cm_white':  dict(a=(0, 200, 255), b=(240, 0, 170), t=(222, 222, 222))}    # ice vs rose
    ask = 'same colour,\nor not?'
    W_STRIPE = 12
    # 2026-12-19: targets a side. six: 2 x 3 of 192 px; four: 2 x 2 of 232 px; two: 1 x 2 of 310 px (more stripes
    # across each target, never fewer than 6 of each colour at the widest stripe).
    GRIDS = {'six': (96, (150, 390), (168, 395, 622)), 'four': (116, (146, 394), (212, 566)), 'two': (155, (270,), (200, 580))}
    def __init__(s, r, flip, set_):
        s.c = s.SETS[set_]; s.flip = flip
        # 12 px is the narrowest that survives Instagram's re-encode (docs/brain/research/munker.md); wider ones read
        # as bolder stripes. Even, so every stripe is whole 2x2 chroma blocks.
        w = s.w = int(K.pick('stripe', [12, 14, 16], r, [3, 2, 2]))
        s.shape = K.pick('shape', ['sphere', 'disc', 'square'], r, [3, 2, 2])
        s.grid = K.pick('grid', ['six', 'four', 'two'], r, [3, 2, 2])
        s.r, gx, ys = s.GRIDS[s.grid]
        # A right-hand target sits one stripe lower than its left twin, so the same pixel of each (same shading on a
        # sphere) falls in a row the target fills: the eyedropper compares like with like.
        xs = [gx, tuple(sorted(W - x for x in gx))]
        s.cs = [[(x, y) for y in ys for x in xs[0]], [(x, y + w) for y in ys for x in xs[1]]]
    def layers(s):
        A, B = (s.c['a'], s.c['b']) if not s.flip else (s.c['b'], s.c['a'])
        S, odd = stripes(PH, s.w, A, B)                                # odd rows are colour B
        M = disc_mask(PH, s.cs[0] + s.cs[1], s.r, square=s.shape == 'square')
        front = np.zeros((PH, W), np.float32)                         # 1 where a stripe runs over the target
        front[:, :540] = (~odd)[:, None]                              # left: the A stripes in front (target fills B)
        front[:, 540:] = odd[:, None]                                 # right: the B stripes in front (target fills A)
        T = np.empty((PH, W, 3), np.float32); T[:] = s.c['t']
        if s.shape == 'sphere':
            sh, hl = sphere_shade(PH, s.cs[0] + s.cs[1], s.r)
            T = T * sh[..., None]; T = T * (1 - hl[..., None]) + 255 * hl[..., None]; T = np.clip(T, 0, 255)
        return S, M, front, T
    def picture(s, ctx):
        if not hasattr(s, '_L'): s._L = s.layers()
        S, M, front, T = s._L
        bg = S * ctx + GROUND * (1 - ctx)
        f = (front * ctx)[..., None]                                  # the stripes in front fade off the targets
        tgt = T * (1 - f) + S * f
        m = M[..., None]
        return bg * (1 - m) + tgt * m
    def pair(s):
        # the left target nearest the middle of the picture (the inner one of the middle row), and its twin: the
        # right-hand target one stripe lower and nearest the middle
        L = min(s.cs[0], key=lambda c: (abs(c[1] - PH // 2), -c[0]))
        R = min((c for c in s.cs[1] if c[1] == L[1] + s.w), key=lambda c: c[0])
        return L, R
    def points(s):
        # The same offset inside one target on each side (lit, off the highlight, on a sphere), moved to the middle of
        # a stripe the left target fills. The right target sits an odd number of stripes lower, so the same offset
        # lands in a stripe the right target fills too.
        (lx, ly), (rx, ry) = s.pair(); w = s.w
        dx = int(round(0.10 * s.r)); y = ly - int(round(0.30 * s.r))
        y = (y // w) * w + w // 2
        if (y // w) % 2 == 0: y += w
        return [(lx + dx, y), (rx + dx, y + ry - ly)]
    def answer(s): return 'the same colour.'


class Confetti(Munker):
    """The confetti illusion (Novick/Kitaoka; a Munker illusion): identical pale grey dots scattered over two colours
    of stripe with no gaps; each dot is crossed by the left colour on the left and the right colour on the right.
    Earlier version (to 2026-11-30): black gaps between 10 px stripes and 2-3 stripes per dot. The dots looked grey,
    which they are; nobody saw colour ("Bro you forgot the illusion")."""
    SETS = {'rc_grey':   dict(a=(255, 30, 40), b=(0, 200, 255), t=(200, 200, 200)),
            'yb_grey':   dict(a=(255, 222, 0), b=(40, 70, 255), t=(196, 196, 196)),
            'gm_grey':   dict(a=(0, 214, 80), b=(236, 0, 214), t=(200, 200, 200)),
            'ob_grey':   dict(a=(255, 120, 0), b=(30, 90, 255), t=(198, 198, 198)),    # 2026-12-19
            'rg_grey':   dict(a=(255, 40, 40), b=(0, 190, 80), t=(200, 200, 200)),
            'ym_grey':   dict(a=(255, 226, 0), b=(236, 0, 200), t=(200, 200, 200)),    # 2026-12-27, five more
            'cm_grey':   dict(a=(0, 200, 255), b=(240, 0, 170), t=(200, 200, 200)),
            'gv_grey':   dict(a=(0, 214, 90), b=(140, 40, 255), t=(200, 200, 200)),
            'om_grey':   dict(a=(255, 140, 0), b=(200, 0, 220), t=(200, 200, 200)),
            'yv_grey':   dict(a=(255, 226, 0), b=(120, 40, 255), t=(198, 198, 198))}
    ask = 'what colour\nare the dots?'
    def __init__(s, r, flip, set_):
        s.c = s.SETS[set_]; s.flip = flip
        w = s.w = int(K.pick('stripe', [12, 14, 16], r, [3, 2, 2]))
        s.shape = 'disc'; s.r = 84                                     # 168 px across: 7 stripes of each colour at 12 px, 5 at 16
        cs = [[], []]
        for side, (x0, x1) in enumerate(((0, 540), (540, W))):
            tries = 0
            while len(cs[side]) < 6 and tries < 4000:
                tries += 1
                x = r.randint(x0 + s.r + 14, x1 - s.r - 14); y = r.randint(s.r + 14 + 2 * w, PH - s.r - 14)
                y = (y // (2 * w)) * 2 * w + side * w                 # right-hand dots one stripe lower (see Munker)
                if all((x - a) ** 2 + (y - b) ** 2 > (2 * s.r + 22) ** 2 for a, b in cs[side]): cs[side].append((x, y))
        s.cs = cs
        s.sel = [min(range(len(cs[k])), key=lambda j: abs(cs[k][j][1] - PH // 2) + abs(cs[k][j][0] - (270 + 540 * k)) * 0.5) for k in (0, 1)]
    def pair(s): return s.cs[0][s.sel[0]], s.cs[1][s.sel[1]]
    def answer(s): return 'all the same grey.'


class Contrast:
    # 2026-11-30: hue-only grounds (red vs green at equal lightness) barely moved a grey square at phone size. Now each
    # pair is a dark ground against a light one of the opposite hue, so lightness contrast adds to colour contrast.
    SETS = {'navygold':  dict(a=(18, 36, 140), b=(255, 214, 60), t=(150, 142, 128)),
            'winemint':  dict(a=(110, 8, 36), b=(150, 240, 200), t=(156, 146, 146)),
            'plumlime':  dict(a=(70, 16, 110), b=(214, 246, 90), t=(150, 148, 136))}
    ask = 'same colour,\nor not?'
    def __init__(s, r, flip, set_):
        s.c = s.SETS[set_]; s.flip = flip; s.q = r.choice([130, 150, 170])
        s.blk = [(0, 60, 540, 790), (540, 60, W, 790)]
    def picture(s, ctx):
        img = np.empty((PH, W, 3), np.float32); img[:] = GROUND
        L, R = (s.c['a'], s.c['b']) if not s.flip else (s.c['b'], s.c['a'])
        for (x0, y0, x1, y1), col in zip(s.blk, (L, R)):
            img[y0:y1, x0:x1] = mix(col, GROUND, ctx)
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            img[cy - s.q // 2:cy + s.q // 2, cx - s.q // 2:cx + s.q // 2] = s.c['t']
        return img
    def points(s): return [((x0 + x1) // 2, (y0 + y1) // 2) for x0, y0, x1, y1 in s.blk]
    def answer(s): return 'the same colour.'


class Bezold:
    SETS = {'crimson': dict(t=(196, 36, 52), name='red'), 'cobalt': dict(t=(40, 86, 214), name='blue'),
            'emerald': dict(t=(30, 160, 84), name='green')}        # renamed 2026-11-30 so the old renders retire by set
    def __init__(s, r, flip, set_):
        s.c = s.SETS[set_]; s.flip = flip; s.p = r.choice([24, 28]); s.w = 8
        s.blk = [(60, 70, 520, 760), (560, 70, 1020, 760)]
        s.ask = 'which %s\nis brighter?' % s.c['name']
    def picture(s, ctx):
        img = np.empty((PH, W, 3), np.float32); img[:] = GROUND
        T = np.float32(s.c['t']); line = (np.arange(PH) % s.p) < s.w
        inks = [(10, 10, 10), (250, 250, 250)] if not s.flip else [(250, 250, 250), (10, 10, 10)]
        for (x0, y0, x1, y1), ink in zip(s.blk, inks):
            img[y0:y1, x0:x1] = T
            rows = np.where(line[y0:y1])[0] + y0
            img[rows, x0:x1] = mix(ink, T, ctx)
        return img
    def points(s):
        out = []
        for x0, y0, x1, y1 in s.blk:
            ym = (y0 + y1) // 2; ym = (ym // s.p) * s.p + s.w + (s.p - s.w) // 2
            out.append(((x0 + x1) // 2, ym))
        return out
    def answer(s): return 'the same %s.' % s.c['name']


class Cast:
    """A table of shaded balls seen through a coloured filter (per-channel gains). The middle ball is coloured so that
    after the filter every one of its lit pixels has R = G = B: grey. The eye discounts the filter and sees colour."""
    SETS = {'cyan': dict(g=(0.42, 0.92, 1.0), k=88, name='red',
                         others=[(236, 200, 40), (40, 92, 204), (232, 232, 226), (40, 164, 74)]),
            'blue': dict(g=(0.52, 0.58, 1.0), k=104, name='yellow',
                         others=[(214, 40, 44), (40, 164, 74), (232, 232, 226), (40, 92, 204)])}
    ask = 'what colour is\nthe middle ball?'
    def __init__(s, r, flip, set_):
        s.c = s.SETS[set_]; g = np.float32(s.c['g'])
        s.target = tuple(s.c['k'] / g)                        # the ball's own colour before the filter
        oth = list(s.c['others']); r.shuffle(oth)
        sx = -1 if flip else 1
        s.balls = [(540 + sx * 300, 610, 104, oth[0]), (540 - sx * 320, 600, 96, oth[1]),
                   (540 - sx * 130, 470, 70, oth[2]), (540 + sx * 170, 455, 64, oth[3]),
                   (540, 585, 128, s.target)]
        s.lift = 18.0
        s.base, s.mask = s.scene()
    def scene(s):
        img = np.zeros((PH, W, 3), np.float32)
        yy, xx = np.mgrid[0:PH, 0:W].astype(np.float32)
        wall = np.float32((246, 240, 228)) * (0.82 + 0.18 * (1 - yy / 400))[..., None]
        table_y = 400
        wood = np.float32((214, 160, 104)) * (0.78 + 0.22 * ((yy - table_y) / (PH - table_y)))[..., None]
        grain = (np.sin(xx / 9.0 + 3 * np.sin(yy / 60.0)) * 0.04 + 1)[..., None]
        img[:] = np.where((yy < table_y)[..., None], wall, wood * grain)
        img[table_y - 3:table_y + 3] *= 0.6
        L = np.float32([-0.55, -0.6, 0.58]); L /= np.linalg.norm(L)
        mask = np.zeros((PH, W), np.float32)
        for cx, cy, R, col in s.balls:
            # contact shadow on the table, down and to the right of the light
            sh = np.exp(-(((xx - cx - 0.35 * R) / (1.15 * R)) ** 2 + ((yy - cy - 0.9 * R) / (0.32 * R)) ** 2) * 2.2)
            img *= (1 - 0.55 * sh)[..., None]
        for cx, cy, R, col in s.balls:
            dx, dy = (xx - cx) / R, (yy - cy) / R; d2 = dx * dx + dy * dy
            inside = np.clip((1 - np.sqrt(d2)) * R + 0.5, 0, 1)        # antialiased edge
            nz = np.sqrt(np.clip(1 - d2, 0, 1))
            lam = np.clip(-(dx * L[0] + dy * L[1]) + nz * L[2], 0, 1)
            shade = 0.46 + 0.54 * lam
            hl = np.exp(-(((dx + 0.38) ** 2 + (dy + 0.42) ** 2) / 0.018)) * 0.9      # a small soft highlight
            ballc = np.float32(col)[None, None] * shade[..., None]
            ballc = ballc * (1 - hl[..., None]) + 255 * hl[..., None]
            img = img * (1 - inside[..., None]) + ballc * inside[..., None]
            if col is s.target: mask = np.maximum(mask, inside)
            else: mask = mask * (1 - inside)                          # a ball in front hides the target
        img = np.clip(img, 0, 255) * np.float32(s.c['g']) + s.lift
        return img, mask
    def picture(s, ctx):
        m = s.mask[..., None]
        return s.base * m + (s.base * ctx + GROUND * (1 - ctx)) * (1 - m)
    def points(s):
        # two pixels mirrored about the light's direction: the same angle to the light, so the same shade
        cx, cy, R, _ = s.balls[-1]
        lx, ly = -0.55, -0.6; n = math.hypot(lx, ly); lx, ly = lx / n, ly / n
        px, py = 0.10, -0.48                                     # an offset (in radii) on the lit side, off the highlight
        d = px * lx + py * ly; qx, qy = 2 * d * lx - px, 2 * d * ly - py
        return [(int(round(cx + px * R)), int(round(cy + py * R))), (int(round(cx + qx * R)), int(round(cy + qy * R)))]
    def answer(s): return 'grey.\nno %s in it.' % s.c['name']


# cast is not in rotation: on the first renders the middle ball simply looked grey (the filter did not fool the eye).
# It stays here to be tuned (docs/brain/backlog.md); CQ_KNOBS='{"kind":"cast"}' still draws it.
# contrast is out of rotation too (2026-11-30): a grey square on two 540 px grounds hardly changes at phone size, even
# with a dark ground against a light one. Bezold stays, at a low weight: real but milder than Munker.
KINDS = {'munker': Munker, 'confetti': Confetti, 'bezold': Bezold}
EXTRA = {'cast': Cast, 'contrast': Contrast}


def hexof(px): return '#%02X%02X%02X' % tuple(int(v) for v in px)


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir = song_dir
        t1 = min(t1, t0 + MAX_LEN)
        r = random.Random(seed)
        self.kind = K.pick('kind', sorted(KINDS), r, [1, 3, 4])        # bezold (milder), confetti, munker (the strongest)
        kinds = dict(KINDS, **EXTRA)
        self.set = K.pick('set', sorted(kinds[self.kind].SETS), r)
        self.page_name = K.pick('page', ['dark', 'dark', 'light'], r)
        flip = K.flag('flip', 0.5, r)
        self.page = PAGES[self.page_name]
        a = audio.load(self.slug, t0, t1); n = a['n']
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.title = song.get('title', self.slug)
        self.stems_start = float(song.get('stems_start_sec') or 0)
        self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        self.kick = audio.hits(a['kicks'], n, 7.0)
        B = [int(round(f)) for _, f in a['beats'] if 0 <= f < n]
        if len(B) < 12: print('not rendered: %.1f s is too short (%s)' % (t1 - t0, self.slug)); sys.exit(3)
        step = (B[-1] - B[0]) / max(1, len(B) - 1)
        u = max(1, int(math.ceil(12 / step)))                       # one move takes u beats (at least 0.4 s)

        def beat_at_or_after(f):
            nb = [b for b in B if b >= f]; return nb[0] if nb else None
        ask = beat_at_or_after(int(4.4 * FPS))                     # the question alone: time to look and answer
        if ask is None: print('not rendered: too short to ask (%s)' % self.slug); sys.exit(3)
        i0 = B.index(ask)
        if i0 + 2 * u + 1 + 2 * u >= len(B): print('not rendered: %.1f s is too short to prove (%s)' % (t1 - t0, self.slug)); sys.exit(3)
        bt = lambda k: B[i0 + k]
        # the patches fly up (u beats), then slide together while the surroundings go (u beats): the proof is whole
        self.t_pick = (bt(0), bt(u)); self.t_slide = self.t_ctx = (bt(u), bt(2 * u))
        hold_end = beat_at_or_after(bt(2 * u) + int(3.0 * FPS))    # the proof bar held ~3 s
        if hold_end is None or B.index(hold_end) + u >= len(B):
            print('not rendered: too short to hold the proof (%s)' % self.slug); sys.exit(3)
        j = B.index(hold_end)
        self.t_back = (B[j], B[j + u])
        end = B[j + u] + int(2.0 * FPS) + 9                        # the payoff sentence, then the fade into frame 0
        if end > n: print('not rendered: too short for the payoff line (%s)' % self.slug); sys.exit(3)
        self.n = n = min(n, end)
        self.t0, self.t1 = t0, t0 + n / FPS
        self.ill = kinds[self.kind](r, flip, self.set)
        ask_line, self.payoff = lines_for(self.kind, turn_of(seed), self.ill.c.get('name', ''))
        self.ask = ask_line or self.ill.ask
        # off unless asked for (weight 0: neither the dice nor the learner draw it; CQ_KNOBS / nightly `mix:` can)
        self.voice = K.pick('voice', ['off', 'on'], r, [1, 0])
        self.f_ask = font('Fraunces.ttf', 70); self.f_pay = font('Fraunces.ttf', 64); self.f_lab = font('DejaVuSansMono-Bold.ttf', 36)
        self.f_code = font('DejaVuSansMono-Bold.ttf', 46)
        self.f_credit = font('DejaVuSansMono-Bold.ttf', 26)
        self._first = None

    def state(self, i):
        prog = lambda t: ease((i - t[0]) / max(1, t[1] - t[0]))
        back = prog(self.t_back)
        pick = prog(self.t_pick)
        slide = prog(self.t_slide)
        ctx = 1 - prog(self.t_ctx) + back
        cl = lambda v: min(max(v, 0.0), 1.0)
        return cl(ctx), cl(slide), cl(pick), cl(back)

    def base(self, ctx):
        img = np.empty((H, W, 3), np.uint8); img[:] = self.page['bg']
        img[PY0:PY0 + PH] = np.clip(np.rint(self.ill.picture(ctx)), 0, 255).astype(np.uint8)
        return img

    def proof(self, img, slide, pick):
        """The eyedropper's marks, the two patches on their way to (or in) the proof bar, and the hex codes."""
        pts = [(x, y + PY0) for x, y in self.ill.points()]
        cols = [tuple(int(v) for v in img[y, x]) for x, y in pts]    # read off the frame itself
        txt = self.page['txt']; order = sorted(range(2), key=lambda k: pts[k][0])   # the left piece's patch goes left
        e, sl = ease(pick), ease(slide); place = {}
        for rank, k in enumerate(order):
            (px, py), col = pts[k], cols[k]; side = -1 if rank == 0 else 1
            apart = 540 + side * 250; tog = 540 + side * BAR_W / 2
            sx = apart + (tog - apart) * sl
            # the patch travels from the pixel up to its place and grows as it goes
            cx = px + (sx - px) * e; cy = py + (BAR_Y - py) * e
            w2 = (12 + (BAR_W - 12) * e) / 2; h2 = (12 + (BAR_H - 12) * e) / 2
            x0, y0, x1, y1 = int(round(cx - w2)), int(round(cy - h2)), int(round(cx + w2)), int(round(cy + h2))
            cv2.rectangle(img, (x0, y0), (x1 - 1, y1 - 1), col, -1)
            if slide < 0.98: cv2.rectangle(img, (x0 - 3, y0 - 3), (x1 + 2, y1 + 2), txt, 3)
            place[k] = sx
        for (px, py) in pts:          # the eyedropper's mark on the pixel it read
            rr = int(18 + 6 * (1 - pick))
            cv2.circle(img, (px, py), rr, (0, 0, 0), 7, cv2.LINE_AA); cv2.circle(img, (px, py), rr, (255, 255, 255), 3, cv2.LINE_AA)
        if slide >= 0.98:             # one bar: the two patches touch, one frame round both
            cv2.rectangle(img, (540 - BAR_W - 3, BAR_Y - BAR_H // 2 - 3), (540 + BAR_W + 2, BAR_Y + BAR_H // 2 + 2), txt, 3)
            for y in (BAR_Y - BAR_H // 2 - 22, BAR_Y + BAR_H // 2 + 6):      # a tick above and below where they meet: no line across, so the join itself shows no seam
                cv2.rectangle(img, (539, y), (541, y + 15), txt, -1)
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        if pick >= 1:
            a, b = (hexof(cols[k]) for k in order)
            if slide >= 0.98:
                d.text((W / 2, CODE_Y), '=' if a == b else '≠', font=self.f_code, fill=txt, anchor='mm')
                d.text((W / 2 - 40, CODE_Y), a, font=self.f_code, fill=txt, anchor='rm')
                d.text((W / 2 + 40, CODE_Y), b, font=self.f_code, fill=txt, anchor='lm')
            else:
                for k, code in zip(order, (a, b)): d.text((place[k], CODE_Y), code, font=self.f_lab, fill=txt, anchor='mm')
        return im

    def draw(self, i, top=True):
        ctx, slide, pick, back = self.state(i)
        img = self.base(ctx); txt = self.page['txt']

        def credit(im):
            ImageDraw.Draw(im).text((W / 2, 1482), self.credit, font=self.f_credit, fill=self.page['dim'], anchor='mm')   # inside Instagram's safe area
            return np.asarray(im)
        if i < self.t_pick[0]:                     # the question, alone
            im = Image.fromarray(img); d = ImageDraw.Draw(im)
            if top:
                d.multiline_text((W / 2, 300), self.ask, font=self.f_ask, fill=txt, anchor='mm', align='center', spacing=14)
                u = i / max(1, self.t_pick[0]); k = float(self.kick[min(i, len(self.kick) - 1)])     # a bar fills while you decide
                x0, x1 = 340, 740; y = 420
                d.rounded_rectangle((x0, y - 5, x1, y + 5), 5, fill=self.page['dim'])
                d.rounded_rectangle((x0, y - 5 - 2 * k, x0 + (x1 - x0) * u, y + 5 + 2 * k), 5, fill=txt)
            return credit(im)
        out = None
        if back < 1: out = credit(self.proof(img.copy(), slide, pick)).astype(np.float32)
        if back > 0:                               # the payoff sentence takes the proof's place as the stripes return
            im = Image.fromarray(img)
            if top: ImageDraw.Draw(im).multiline_text((W / 2, 300), self.payoff, font=self.f_pay, fill=txt, anchor='mm', align='center', spacing=14)
            pay = credit(im).astype(np.float32)
            # the proof leaves over the first half of the move and the sentence arrives over the second: never both at once
            if out is not None:
                plain = credit(Image.fromarray(img)).astype(np.float32); g = min(1.0, back * 2); h = max(0.0, back * 2 - 1)
                pay = (out * (1 - g) + plain * g) if h <= 0 else (plain * (1 - h) + pay * h)
            out = pay
        return np.clip(np.rint(out), 0, 255).astype(np.uint8)

    def frame(self, i):
        tail = 9; o = self.draw(i, top=i < self.n - tail - 4)
        if i >= self.n - tail:
            if self._first is None: self._first = self.draw(0).astype(np.float32)
            a = (i - (self.n - tail) + 1) / (tail + 1)
            o = (o.astype(np.float32) * (1 - a) + self._first * a).astype(np.uint8)
        return o

    def narrate(self, aud):
        """voice=on: Kokoro reads the question at the start and the payoff as it appears, over the song (the singer muted
        under the speech, studio/voice.py). Anything that stops it (no Kokoro on this host, the mix failing) leaves the
        song as it was and records voice=off, so the caption carries no AI-voice label for a clip nobody narrated."""
        try:
            import voice as narr
            who = narr.VOICES.get('stare_lab', 'af_heart')
            say = lambda t: ' '.join(t.split()).replace(':', ',')
            q, _, _ = narr.speak(say(self.ask), voice=who)
            a, _, _ = narr.speak(say(self.payoff), voice=who)
            mixed = aud[:-4] + '.voice.m4a'
            narr.mix(aud, [(q, 0.35), (a, self.t_back[0] / FPS)], mixed, stems=narr.stems_of(self.song_dir), t0=self.t0 - self.stems_start)
            os.replace(mixed, aud); return True
        except Exception as exc:                   # VoiceUnavailable, a failed ffmpeg run, anything: the plain song
            print('::warning::hue narration off (%s: %s)' % (type(exc).__name__, exc), flush=True)
            self.voice = K.CHOSEN['voice'] = 'off'; return False

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', 'pick', self.t_pick, 'ctx', self.t_ctx, 'back', self.t_back, repr(self.ask), repr(self.payoff)); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait()
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud)
        if self.voice == 'on': self.narrate(aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['pictures'] = 'drawn in code (classic colour illusions; hex codes read off the frame)'
        rec['lines'] = dict(ask=self.ask, payoff=self.payoff)      # what the video says, for the record (not knobs: they turn, they are not learned)
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'hue')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 52.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
