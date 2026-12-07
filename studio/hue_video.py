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
The question holds for a few seconds (a bar fills under it), then on the beat an eyedropper takes one pixel from
each piece: two swatches drop out, slide together until they touch, and each shows the hex code READ OFF THE FRAME
at the marked pixel. Then the surroundings fade to plain grey (and, for munker/confetti, the stripes over the targets fade off them) and the pieces are seen as they are; then it all comes
back ("same colour. still looks different."). Choreographed in beats; a stretch too short exits 3.
No finishing pass (studio/polish.py would grade and vignette the colours the video is about); the hex codes are true.
Knobs (studio/knobs.py): kind, set (the colours of that kind), page (dark, light), flip (which side is which), shape
(munker: sphere or disc).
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


def disc_mask(h, cs, r):
    """Antialiased coverage (h x W, 0..1) of discs of radius r at the integer centres cs."""
    m = np.zeros((h, W), np.float32)
    yy, xx = np.mgrid[-r - 2:r + 3, -r - 2:r + 3].astype(np.float32)
    cov = np.clip(r + 0.5 - np.sqrt(xx * xx + yy * yy), 0, 1)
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
            'ob_yellow': dict(a=(255, 120, 0), b=(30, 90, 255), t=(255, 236, 90))}     # gold vs green-ish
    ask = 'same colour,\nor not?'
    W_STRIPE = 12
    def __init__(s, r, flip, set_):
        s.c = s.SETS[set_]; s.flip = flip; w = s.w = s.W_STRIPE
        s.shape = K.pick('shape', ['sphere', 'disc'], r, [2, 1])
        s.r = 96                                                     # 192 px across: 8 stripes of each colour
        # 2 x 3 targets a side. A right-hand target sits one stripe lower than its left twin, so the same pixel of
        # each (same shading on a sphere) falls in a row the target fills: the eyedropper compares like with like.
        xs = [(150, 390), (690, 930)]; ys = [168, 395, 622]
        s.cs = [[(x, y) for y in ys for x in xs[0]], [(x, y + w) for y in ys for x in xs[1]]]
    def layers(s):
        A, B = (s.c['a'], s.c['b']) if not s.flip else (s.c['b'], s.c['a'])
        S, odd = stripes(PH, s.w, A, B)                                # odd rows are colour B
        M = disc_mask(PH, s.cs[0] + s.cs[1], s.r)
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
    def pair(s): return s.cs[0][3], s.cs[1][2]                     # the two inner targets of the middle row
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
            'gm_grey':   dict(a=(0, 214, 80), b=(236, 0, 214), t=(200, 200, 200))}
    ask = 'what colour\nare the dots?'
    def __init__(s, r, flip, set_):
        s.c = s.SETS[set_]; s.flip = flip; w = s.w = s.W_STRIPE
        K.drop('shape'); s.shape = 'disc'; s.r = 84                    # 168 px across: 7 stripes of each colour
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
        self.slug = os.path.basename(os.path.normpath(song_dir))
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
        self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        self.kick = audio.hits(a['kicks'], n, 7.0)
        B = [int(round(f)) for _, f in a['beats'] if 0 <= f < n]
        if len(B) < 12: print('not rendered: %.1f s is too short (%s)' % (t1 - t0, self.slug)); sys.exit(3)
        step = (B[-1] - B[0]) / max(1, len(B) - 1)
        u = max(1, int(math.ceil(12 / step)))                       # one move takes u beats (at least 0.4 s)

        def beat_at_or_after(f):
            nb = [b for b in B if b >= f]; return nb[0] if nb else None
        ask = beat_at_or_after(int(4.6 * FPS))                     # time to look and answer
        if ask is None: print('not rendered: too short to ask (%s)' % self.slug); sys.exit(3)
        i0 = B.index(ask)
        if i0 + 4 * u + 1 + 3 * u >= len(B): print('not rendered: %.1f s is too short to prove (%s)' % (t1 - t0, self.slug)); sys.exit(3)
        bt = lambda k: B[i0 + k]
        self.t_pick = (bt(0), bt(u)); self.t_slide = (bt(u), bt(2 * u)); self.t_ctx = (bt(2 * u), bt(3 * u))
        hold_end = beat_at_or_after(bt(3 * u) + int(2.4 * FPS))
        if hold_end is None or B.index(hold_end) + 2 * u >= len(B):
            print('not rendered: too short to hold the answer (%s)' % self.slug); sys.exit(3)
        j = B.index(hold_end)
        self.t_back = (B[j], B[j + u])
        end = B[j + u] + int(2.0 * FPS) + 9
        self.n = n = min(n, end)
        self.t0, self.t1 = t0, t0 + n / FPS
        self.ill = kinds[self.kind](r, flip, self.set)
        self.ask = self.ill.ask
        self.f_ask = font('Fraunces.ttf', 70); self.f_lab = font('DejaVuSansMono-Bold.ttf', 36)
        self.f_credit = font('DejaVuSansMono-Bold.ttf', 26)
        self._first = None

    def state(self, i):
        prog = lambda t: ease((i - t[0]) / max(1, t[1] - t[0]))
        back = prog(self.t_back)
        pick = prog(self.t_pick) - back
        slide = prog(self.t_slide) - back
        ctx = 1 - prog(self.t_ctx) + back
        cl = lambda v: min(max(v, 0.0), 1.0)
        return cl(ctx), cl(slide), cl(pick)

    def draw(self, i, top=True):
        img = np.empty((H, W, 3), np.uint8); img[:] = self.page['bg']
        ctx, slide, pick = self.state(i)
        pic = np.clip(np.rint(self.ill.picture(ctx)), 0, 255).astype(np.uint8)
        img[PY0:PY0 + PH] = pic
        pts = [(x, y + PY0) for x, y in self.ill.points()]
        cols = [tuple(int(v) for v in img[y, x]) for x, y in pts]    # read off the frame itself
        txt = self.page['txt']
        if pick > 0:
            # where each swatch sits: apart under its piece, then together, touching at the centre
            for k, ((px, py), col) in enumerate(zip(pts, cols)):
                apart = 300 if k == 0 else 780
                if self.ill.points()[0][0] > self.ill.points()[1][0]: apart = 780 if k == 0 else 300
                side = -1 if apart < 540 else 1
                tog = 540 + side * SW / 2
                sx = apart + (tog - apart) * ease(slide)
                # the swatch travels from the pixel down to its place and grows as it goes
                e = ease(pick); cx = px + (sx - px) * e; cy = py + (SY - py) * e; sz = 12 + (SW - 12) * e
                x0, y0, x1, y1 = int(cx - sz / 2), int(cy - sz / 2), int(cx + sz / 2), int(cy + sz / 2)
                cv2.rectangle(img, (x0, y0), (x1, y1), col, -1)
                if slide < 0.98:
                    cv2.rectangle(img, (x0 - 3, y0 - 3), (x1 + 3, y1 + 3), txt, 3)
            for (px, py) in pts:          # the eyedropper's mark on the pixel it read
                rr = int(18 + 6 * (1 - pick))
                cv2.circle(img, (px, py), rr, (0, 0, 0), 7, cv2.LINE_AA); cv2.circle(img, (px, py), rr, (255, 255, 255), 3, cv2.LINE_AA)
            if slide >= 0.98:
                cv2.rectangle(img, (int(540 - SW - 3), int(SY - SW / 2 - 3)), (int(540 + SW + 3), int(SY + SW / 2 + 3)), txt, 3)
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        if pick >= 1:
            for k, col in enumerate(cols):
                apart = 300 if (k == 0) == (self.ill.points()[0][0] < self.ill.points()[1][0]) else 780
                side = -1 if apart < 540 else 1
                x = apart + (540 + side * SW / 2 - apart) * ease(slide)
                if slide >= 0.98: x = 540 + side * (SW / 2 + 70)
                d.text((x, SY + SW / 2 + 36), hexof(col), font=self.f_lab, fill=txt, anchor='mm')
        if top:
            if i < self.t_pick[0]: t = self.ask
            elif i < self.t_back[0]: t = self.ill.answer() if i >= self.t_ctx[1] else self.ask
            else: t = BACK
            d.multiline_text((W / 2, 300), t, font=self.f_ask, fill=txt, anchor='mm', align='center', spacing=14)
            if i < self.t_pick[0]:     # a bar fills while you decide
                u = i / max(1, self.t_pick[0]); k = float(self.kick[min(i, len(self.kick) - 1)])
                x0, x1 = 340, 740; y = 420
                d.rounded_rectangle((x0, y - 5, x1, y + 5), 5, fill=self.page['dim'])
                d.rounded_rectangle((x0, y - 5 - 2 * k, x0 + (x1 - x0) * u, y + 5 + 2 * k), 5, fill=txt)
        d.text((W / 2, 1482), self.credit, font=self.f_credit, fill=self.page['dim'], anchor='mm')   # inside Instagram's safe area
        return np.asarray(im)

    def frame(self, i):
        tail = 9; o = self.draw(i, top=i < self.n - tail - 4)
        if i >= self.n - tail:
            if self._first is None: self._first = self.draw(0).astype(np.float32)
            a = (i - (self.n - tail) + 1) / (tail + 1)
            o = (o.astype(np.float32) * (1 - a) + self._first * a).astype(np.uint8)
        return o

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', 'pick', self.t_pick, 'ctx', self.t_ctx, 'back', self.t_back); return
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
        rec = K.record(); rec['pictures'] = 'drawn in code (classic colour illusions; hex codes read off the frame)'
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


_credit.attach(Video, 'hue')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 52.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
