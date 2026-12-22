#!/usr/bin/env python3
"""Turning things your eyes cannot pin down, to a song: a new niche account's renderer (not live yet).

    python studio/illusion_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/illusion_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

Every video is a real perception effect drawn from scratch, and every line on screen is true of the picture:
  cloud   a shape made of dots, turning, drawn with no depth at all (every dot the same size and brightness, no
          perspective). Which way it turns is undecided, so the brain picks, and can be made to flip. Then the video
          flips it for you: the near side is drawn larger and brighter one way, then the other, then the cue is taken
          away again. Same dots throughout.
  shadow  the same, as a flat filled shadow of the shape (the dancer effect), opening into dots for the two cues
  cone    eccentric circles on a flat disc, turning: they read as a cone coming out of the screen (stereokinetic)
  wheel   a spoked wheel (8-16 spokes, coloured from the palette) that only ever speeds up; filmed at 30 frames a
          second it seems to slow, stop and run backwards (the wagon-wheel effect), with its true speed counted beside it
  group   dots that are two sets of turning polygons at once (figure: twelve dots = three squares or four triangles;
          fifteen = three pentagons or five triangles; twenty = four pentagons or five squares); the lines show each
          reading in turn, then go away
  stripes diagonal stripes that are identical in every frame, with discs sliding over them that swap black and
          white inside; the stripes seem to slide, and never do
  necker  a cube of dots standing on a face, turning slowly, seen from a little above with no perspective (a Necker
          cube that turns): which way it turns is up to the viewer. The cue is occlusion: the three edges a solid cube
          would hide fade out, one way (the true cube, seen from above), then the other (the same outline as a cube
          seen from below turning the other way), then every edge comes back
  walker  fifteen dots walking in place (a point-light walker, after Johansson), seen a little from the side with
          no perspective: a walker coming towards you and one walking away make the same picture. The cue: the far
          side's dots drawn smaller and dimmer and hidden behind the body.
          2026-12-19, the page's lead format, to the standard measured from the niche's top reels: three beats of text
          in a 12-17 s clip of whole bars. A question from frame 0 (no cue: the brain picks); the FLIP on a beat of the
          song 4-5 s in (a kick when one is there): the cue snaps on in 4 frames, the dots swell once, the line changes
          (knob `flipto`: away 2, both 2 = away then towards on a later beat, towards 1); the closing line ~3 s before
          the end, the cue gone again. Question and closer come as a pair from campaigns/illusions/walker_lines.txt
          (no pair twice inside 60 days: studio/linebank.py). `phase` is not used (not recorded). Still a seamless loop.
  ames    a trapezoid window of dots (an Ames window) turning a full circle, the same way, the whole time; it seems
          to swing back and forth, because the long side reads as near. The cue: the far side drawn dimmer and
          smaller, so it turns; then the cue goes and it swings again
  axis    (2026-12-02) one flat line, a Lissajous figure whose phase slides (after Frank Force's dual-axis illusion,
          Best Illusion of the Year finalist 2019): it is at once a ring of wire spinning left-right and the same wire
          rolling top over bottom. The cue: the near half drawn bright and thick, passing in front of the far half,
          for one reading, then the other; then flat again
  feet    (2026-12-02) the stepping-feet illusion (Anstis 2001): a dark blue block and a yellow block slide side by side
          at one steady speed over black and white stripes, and seem to take turns stepping. The stripes fade to grey
          (they glide together), then come back
  pinna   (2026-12-02) the Pinna-Brelstaff rings: two rings of squares with two black and two white sides, growing and
          shrinking around a dot. They seem to turn against each other; one square in each ring is marked, and it only
          ever moves straight in and out
  binding (2026-12-02) motion binding (Lorenceau & Shiffrar 1992): four lines whose corners are hidden under covers the
          colour of the page seem to slide in pairs; show the covers and they are one square going round in circles;
          take the covers away and it is plainly a square; hide them again
Shapes are our own, built here from formulas (a mug, a knot, a double helix, a tilted cube, a guitar, a ringed planet,
a spiral stair, a chair, a key, an hourglass, a rocket, a tilted donut, a teapot, an umbrella, a heart, a house, a fish,
a star, an eighth note, a bike, a dancer on one foot): none is taken from anywhere, and the staging (a full-screen
object, the flip done for you, the speed readout) is ours; no platform ring, no "difficulty" rating.
One turn takes a whole number of bars, the clip is cut to a whole number of turns and its last 9 frames fade into frame 0,
so it loops without a seam; the dots swell on the kick. No two videos of a kind are the same picture: the kinds without a
shape start at a random angle, turn either way and take the palette's colours (the 2026-11-28 review: a repeated
group or wheel picture won its first post and none after).
Knobs (studio/knobs.py): kind, shape (cloud and shadow only), figure (group only), palette, ask (the opening question; cloud and shadow only), phase (when the two cues
come: pct = at 42 / 62 / 82 % of the clip, secs = undecided 5 s, cued right 3 s, cued left 3 s, 'you choose' to the end).
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import gallop
import linebank

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
CX, CY, S = W / 2, H * 0.47, 480.0
PALETTES = {'bone': [(245, 240, 225)], 'acid': [(190, 255, 90), (90, 255, 200)], 'ember': [(255, 150, 70), (255, 80, 120)],
            'ice': [(130, 215, 255), (200, 170, 255)], 'candy': [(255, 110, 200), (120, 220, 255), (255, 225, 90)]}
SHAPES = ['mug', 'knot', 'helix', 'cube', 'guitar', 'planet', 'stair', 'chair', 'key', 'hourglass', 'rocket', 'donut',
          'teapot', 'umbrella', 'heart', 'house', 'fish', 'star', 'note', 'bike', 'dancer',
          'cat', 'elephant', 'dino', 'swan', 'sailboat', 'cactus', 'windmill']   # 2026-12-21: seven more, all with a front, a back and a side of their own (animals first: nothing alive but the dancer until then)
KINDS = ['cloud', 'shadow', 'cone', 'wheel', 'group', 'stripes', 'necker', 'walker', 'ames', 'axis', 'feet', 'pinna', 'binding', 'motion']
WALKER_LINES = os.path.join(REPO, 'campaigns', 'illusions', 'walker_lines.txt')   # `question | closer` pairs, ' / ' = a line break
WALKER_LEN = (12.0, 17.0)         # the walker's clip, seconds (whole bars)
WALKER_FLIP = (4.0, 5.0)          # the flip lands on a beat in here
FLIP_LINES = {'away': 'now it walks\naway from you', 'towards': 'now it walks\ntowards you'}
MOTION_FIGS = ['dog', 'horse', 'deer', 'cat', 'wolf', 'fox']   # the animal that gallops, hidden in the motion field (kind 'motion')
MOTION_FIELD = (430, 1000)        # the field's top row and height (the line sits above it, the credit below)
MOTION_SPACING = 17               # one stroke per 17 x 17 px cell: about a third of the field stays black
MOTION_SPEED = 15                 # the ground slides this many px a frame (the reel: 10 at 720 wide)
MOTION_WIDTH = 6                  # stroke width, px
MOTION_COLS = [(226, 44, 44), (150, 30, 44), (236, 124, 44), (236, 196, 72), (44, 84, 214), (30, 50, 150), (96, 156, 226), (132, 64, 200)]   # the reel's reds, blues and golds, light and dark
# free-draw odds. 2026-12-02 (posts to 12-02 05:00Z): cloud median ~2,390 (n=10), shadow ~1,780 (n=7), ames 1,684 and 2,068
# (2 of 2), group 2,224 on its first varied figure; cone 0 of 3 (retired). The four 2026-12-02 kinds start as trials at 2.
# 2026-12-13: motion (a shape hidden in the noise, seen only when it moves — "pause the video and it's gone") a trial at 4.
KIND_WEIGHTS = [6, 5, 0, 1, 2, 1, 1, 3, 2, 2, 2, 2, 2, 4]   # walker 3 from 2026-12-19 (the lead format, rebuilt to the reference standard); 1 before
NO_PALETTE = ('feet', 'pinna', 'motion')  # their colours are the illusion (equiluminant feet, black/white edges on grey; motion's own multicolour strokes)
# group: dots at A*u_a + B*v_b, a = 1..p, b = 1..q. For each a the q dots are a q-gon, for each b the p dots a p-gon:
# p q-gons or q p-gons, both true at once. figure: (p, q, what the q-gons are, what the p-gons are)
FIGURES = {'squares': (3, 4, 'three squares', 'four triangles'), 'pentagons': (3, 5, 'three pentagons', 'five triangles'),
           'fours': (4, 5, 'four pentagons', 'five squares')}
NUMBER = {12: 'twelve', 15: 'fifteen', 20: 'twenty'}
# 'dare' (2026-12-10, after a reference Dylan sent: "REVERSE THE SPIN / Level: Extreme", 6.5K likes): three words and a
# level instead of a question. The level is real: it is how fast the shape turns (LEVELS, beats a turn), and a faster
# turn is harder to flip. The shape stands on a ring of dots that turns with it and is as undecided as it is.
LEVELS = {'easy': 16, 'hard': 8, 'extreme': 4}
ASKS = {'dare': 'REVERSE THE SPIN', 'which': 'which way\nis it turning?', 'flip': 'left or right?\nnow make it switch', 'sure': 'it turns one way.\nare you sure which?'}


def song_seconds(song_dir):
    """How long the song's master is."""
    import soundfile as sf
    m = next((os.path.join(song_dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'master' + e))), None)
    return float(sf.info(m).duration) if m else 1e9


def font(size):
    for p in (os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf'), os.path.join(REPO, 'fonts', 'Poppins-Bold.ttf')):
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def box(rng, n, lo, hi):
    """n points on the faces of a box from corner lo to corner hi."""
    lo, hi = np.array(lo, float), np.array(hi, float); p = rng.uniform(lo, hi, (n, 3)); ax = rng.integers(0, 3, n)
    p[np.arange(n), ax] = np.where(rng.random(n) < 0.5, lo[ax], hi[ax]); return p


def lathe(rng, n, prof):
    """n points on the surface made by turning a profile [(radius, height), ...] about the upright axis."""
    prof = np.array(prof, float); k = rng.integers(0, len(prof) - 1, n); u = rng.random(n); a = rng.uniform(0, 2 * np.pi, n)
    r = prof[k, 0] + (prof[k + 1, 0] - prof[k, 0]) * u; y = prof[k, 1] + (prof[k + 1, 1] - prof[k, 1]) * u
    return np.c_[r * np.cos(a), y, r * np.sin(a)]


def tube(rng, n, curve, rad):
    """n points on a tube of radius rad around curve(t), t in 0..1."""
    t = rng.random(n); c = curve(t); d = curve(t + 1e-3) - c; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    u = np.cross(d, [0.3, 1.0, 0.2]); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9; v = np.cross(d, u); a = rng.uniform(0, 2 * np.pi, n)[:, None]
    return c + rad * (np.cos(a) * u + np.sin(a) * v)


def segs(rng, n, lines, rad):
    """n points on tubes of radius rad along straight segments [((x, y, z), (x, y, z)), ...], shared by length."""
    a = np.array([p for p, _ in lines], float); b = np.array([q for _, q in lines], float); ln = np.linalg.norm(b - a, axis=1)
    k = rng.choice(len(lines), n, p=ln / ln.sum()); t = rng.random(n)[:, None]
    return a[k] + (b[k] - a[k]) * t + rng.normal(0, rad / 2, (n, 3))


def slab(rng, n, draw, depth):
    """n points filling a flat shape `depth` thick: draw(mask, P) fills it on a 512 px mask of the square [-1, 1]^2,
    P(x, y) giving the pixel of a point (y up)."""
    m = np.zeros((512, 512), np.uint8); draw(m, lambda x, y: (int(round((x + 1) * 255.5)), int(round((1 - y) * 255.5))))
    ys, xs = np.nonzero(m); k = rng.integers(0, len(xs), n)
    return np.c_[(xs[k] + rng.random(n)) / 256 - 1, 1 - (ys[k] + rng.random(n)) / 256, rng.uniform(-depth, depth, n)]


def silhouette(sx, sy, rad=11, close=21, hole=2500):
    """The filled shadow of dots at (sx, sy), anti-aliased: drawn at twice the size, closed, small holes filled (gaps
    between surface dots showed as black squares on 2026-11-30's heart), shrunk by area. Holes bigger than `hole` px
    (a mug's handle, a donut's middle) stay open. Returns an H x W alpha in 0..1."""
    x0, x1 = int(max(0, sx.min() - 60)), int(min(W, sx.max() + 60)); y0, y1 = int(max(0, sy.min() - 60)), int(min(H, sy.max() + 60))
    out = np.zeros((H, W), np.float32)
    if x1 <= x0 or y1 <= y0: return out
    m = np.zeros((2 * (y1 - y0), 2 * (x1 - x0)), np.uint8)
    for px, py in zip(((sx - x0) * 32).astype(np.int64), ((sy - y0) * 32).astype(np.int64)): cv2.circle(m, (int(px), int(py)), 2 * rad * 16, 255, -1, cv2.LINE_8, 4)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * close + 1, 2 * close + 1)))
    m = np.where(cv2.GaussianBlur(m, (0, 0), 7) > 127, 255, 0).astype(np.uint8)   # smooths the dots' bumps off the edge
    cs, hier = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    if hier is not None:
        for c, h in zip(cs, hier[0]):
            if h[3] >= 0 and cv2.contourArea(c) < 4 * hole: cv2.drawContours(m, [c], -1, 255, -1)
    out[y0:y1, x0:x1] = cv2.resize(m, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    return out


def run_mask(name, phase, cx=None, cy=None, scale=1.0):
    """The running animal of the motion kind as an H x W boolean (the rig is studio/gallop.py)."""
    return gallop.mask(name, phase, W, H, W / 2 if cx is None else cx, H * 0.5 if cy is None else cy, scale)


def cube_edges(e, u):
    """Points on the twelve edges of the cube [-.6, .6]^3 (edge e, 0..11, at u along it), and the outward normals of the
    two faces that meet at each."""
    m = len(e); s1 = np.where((e // 2) % 2, .6, -.6); s2 = np.where(e % 2, .6, -.6); ax = e // 4; idx = np.arange(m)
    p = np.zeros((m, 3)); p[idx, ax] = u; p[idx, (ax + 1) % 3] = s1; p[idx, (ax + 2) % 3] = s2
    n1, n2 = np.zeros((m, 3)), np.zeros((m, 3)); n1[idx, (ax + 1) % 3] = np.sign(s1); n2[idx, (ax + 2) % 3] = np.sign(s2)
    return p, n1, n2


def walker(ph):
    """The 15 points of a person walking in place at gait phase ph (one stride = 2 pi), in metres: x across the body,
    y up from the floor, z the way they walk. Head, neck, pelvis, then per side hip, knee, ankle, shoulder, elbow, wrist;
    the arms swing against the legs, the knee bends most early in the swing, the body rises at mid-stance."""
    bob = .025 * math.cos(2 * ph); sw = .018 * math.sin(ph); out = [(sw, 1.68 + bob, .02), (sw, 1.50 + bob, 0), (sw, .97 + bob, 0)]
    for side, p in ((1, ph), (-1, ph + math.pi)):
        hip = np.array((sw + side * .1, .95 + bob, .035 * math.sin(p))); th = .42 * math.sin(p); kn = .08 + .95 * max(0.0, math.cos(p + .35)) ** 2
        knee = hip + .45 * np.array((0, -math.cos(th), math.sin(th))); ankle = knee + .45 * np.array((0, -math.cos(th - kn), math.sin(th - kn)))
        sh = np.array((sw + side * .19, 1.45 + bob, -.03 * math.sin(p))); a = -.38 * math.sin(p); el = .25 + .2 * max(0.0, -math.sin(p))
        elbow = sh + .29 * np.array((0, -math.cos(a), math.sin(a))); wrist = elbow + .27 * np.array((0, -math.cos(a + el), math.sin(a + el)))
        out += [hip, knee, ankle, sh, elbow, wrist]
    return np.array(out, float)


def ames_window(step=.028):
    """Dots along the bars of an Ames window: a flat trapezoid (one side 1.1 high, the other 0.6) painted as a
    rectangular window seen at an angle, its frame and panes narrowing towards the short side as perspective would."""
    hL, hR, Wd = 1.1, .6, .85; h = lambda x: hL + (hR - hL) * (x + Wd) / (2 * Wd)
    xa, xb = -Wd + .1, Wd - .055; f = .41
    lines = [(-Wd, hL / 2, Wd, hR / 2), (-Wd, -hL / 2, Wd, -hR / 2), (-Wd, -hL / 2, -Wd, hL / 2), (Wd, -hR / 2, Wd, hR / 2),
             (xa, f * h(xa), xb, f * h(xb)), (xa, -f * h(xa), xb, -f * h(xb)), (xa, -f * h(xa), xa, f * h(xa)), (xb, -f * h(xb), xb, f * h(xb)), (xa, 0, xb, 0)]
    for t in (1 / 3, 2 / 3):                                       # the mullions, spaced as on a rectangle seen in perspective
        hh = 1 / ((1 - t) / h(xa) + t / h(xb)); x = xa + (xb - xa) * (hh - h(xa)) / (h(xb) - h(xa)); lines.append((x, -f * hh, x, f * hh))
    pts = []
    for x0, y0, x1, y1 in lines:
        k = max(2, int(math.hypot(x1 - x0, y1 - y0) / step) + 1); u = np.linspace(0, 1, k)
        pts.append(np.c_[x0 + (x1 - x0) * u, y0 + (y1 - y0) * u])
    return np.vstack(pts)


def limbs(r, n, parts):
    """n points shared by size over parts: ('e', centre, radii[, tilt about z]) an ellipsoid's skin; ('t', points, radii)
    a tube through points whose radius runs through radii; ('f', four corners) a flat sail or blade. Points of one part
    inside another part's ellipsoid are dropped, so a body has one clean skin."""
    def size(q):
        if q[0] == 'e': a, b, c = q[2]; return 4 * np.pi * (((a * b) ** 1.6 + (a * c) ** 1.6 + (b * c) ** 1.6) / 3) ** (1 / 1.6)
        P = np.array(q[1], float)
        if q[0] == 't': return 2 * np.pi * np.mean(q[2]) * np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
        return np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])) / 2 + np.linalg.norm(np.cross(P[2] - P[0], P[3] - P[0])) / 2
    A = np.array([size(q) for q in parts]); out = []; ell = [q for q in parts if q[0] == 'e']
    def turn(p, t): c, s_ = math.cos(t), math.sin(t); return p @ np.array([[c, s_, 0], [-s_, c, 0], [0, 0, 1]])
    for q, m in zip(parts, np.ceil(1.6 * n * A / A.sum()).astype(int)):
        if q[0] == 'e':
            v = r.normal(size=(m, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True); p = turn(v * q[2], q[3] if len(q) > 3 else 0.0) + q[1]
        elif q[0] == 't':
            P = np.array(q[1], float); ln = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; ln /= ln[-1]
            f = lambda t: np.stack([np.interp(t, ln, P[:, k]) for k in range(3)], 1); t = r.random(m)
            c = (f(np.clip(t - .06, 0, 1)) + 2 * f(t) + f(np.clip(t + .06, 0, 1))) / 4; d = f(np.clip(t + .03, 0, 1)) - f(np.clip(t - .03, 0, 1)); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
            u = np.cross(d, [0.31, .2, 1.0]); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-9; w = np.cross(d, u); a = r.uniform(0, 2 * np.pi, m)[:, None]
            p = c + np.interp(t, np.linspace(0, 1, len(q[2])), q[2])[:, None] * (np.cos(a) * u + np.sin(a) * w)
        else:
            P = np.array(q[1], float); u, w = r.random(m)[:, None], r.random(m)[:, None]
            p = (P[0] * (1 - u) + P[1] * u) * (1 - w) + (P[3] * (1 - u) + P[2] * u) * w
        for o in ell:
            if o is not q: p = p[(((turn(p - np.array(o[1]), -(o[3] if len(o) > 3 else 0.0))) / np.array(o[2])) ** 2).sum(1) > .94]
        out.append(p)
    out = np.vstack(out); return out[r.permutation(len(out))[:n]] if len(out) >= n else out[r.integers(0, len(out), n)]


def creature(name, r, n):
    """The 2026-12-21 shapes (ours, from ellipsoids and tubes), facing +x, upright along y."""
    two = lambda f: [f(1), f(-1)]
    if name == 'cat':                                              # sitting, tail curled up behind
        return limbs(r, n, [('e', (0, -.35, 0), (.34, .46, .3), .16), ('e', (.12, .12, 0), (.24, .3, .22)), ('e', (.24, .52, 0), (.23, .21, .22)), ('e', (.43, .46, 0), (.09, .07, .1)),
                            ('e', (-.02, -.66, 0), (.36, .2, .34))] + two(lambda k: ('t', [(.22, .62, .12 * k), (.2, .78, .16 * k), (.18, .9, .18 * k)], [.085, .05, .008]))
                     + two(lambda k: ('t', [(.26, -.1, .1 * k), (.3, -.5, .1 * k), (.33, -.82, .1 * k), (.42, -.83, .1 * k)], [.085, .065, .055, .05]))
                     + [('t', [(-.32, -.75, 0), (-.62, -.7, .05), (-.76, -.42, .06), (-.68, -.1, .02), (-.52, .06, 0)], [.06, .06, .055, .05, .035])])
    if name == 'elephant':
        return limbs(r, n, [('e', (-.12, .1, 0), (.5, .36, .33)), ('e', (.44, .3, 0), (.24, .27, .22))]
                     + two(lambda k: ('e', (.33, .26, .27 * k), (.17, .26, .045), -.15)) + two(lambda k: ('t', [(.2, -.05, .17 * k), (.2, -.45, .17 * k), (.21, -.8, .17 * k)], [.12, .1, .11]))
                     + two(lambda k: ('t', [(-.42, -.05, .17 * k), (-.44, -.45, .17 * k), (-.42, -.8, .17 * k)], [.13, .1, .11]))
                     + [('t', [(.58, .26, 0), (.76, .06, 0), (.8, -.25, 0), (.82, -.5, 0), (.94, -.56, 0)], [.12, .095, .07, .055, .045]), ('t', [(-.6, .2, 0), (-.72, 0, 0), (-.74, -.25, 0)], [.03, .02, .03])]
                     + two(lambda k: ('t', [(.58, .12, .11 * k), (.78, .0, .13 * k), (.95, .06, .12 * k)], [.035, .028, .006])))
    if name == 'dino':                                             # a long-necked one
        return limbs(r, n, [('e', (-.05, -.15, 0), (.4, .27, .25)), ('t', [(.2, -.02, 0), (.42, .22, 0), (.5, .52, 0), (.58, .74, 0)], [.17, .1, .07, .065]), ('e', (.68, .77, 0), (.15, .08, .075), -.12),
                            ('t', [(-.32, -.12, 0), (-.62, -.25, .02), (-.86, -.3, .08), (-1.0, -.22, .14)], [.17, .09, .045, .01])]
                     + two(lambda k: ('t', [(.17, -.25, .15 * k), (.18, -.55, .16 * k), (.2, -.8, .16 * k)], [.1, .075, .085])) + two(lambda k: ('t', [(-.27, -.25, .15 * k), (-.29, -.55, .16 * k), (-.27, -.8, .16 * k)], [.11, .08, .09])))
    if name == 'swan':
        return limbs(r, n, [('e', (-.1, -.4, 0), (.52, .24, .27), .08), ('t', [(.3, -.35, 0), (.5, -.12, 0), (.42, .2, 0), (.34, .5, 0), (.46, .72, 0), (.6, .68, 0)], [.13, .085, .065, .06, .065, .07]),
                            ('t', [(.62, .68, 0), (.8, .58, 0)], [.05, .012]), ('t', [(-.52, -.34, 0), (-.72, -.18, 0), (-.8, -.06, 0)], [.12, .07, .01])]
                     + two(lambda k: ('e', (-.16, -.2, .22 * k), (.42, .22, .07), .32)))
    if name == 'sailboat':
        hull = [('f', [(-.62, -.45, .2 * k), (.45, -.45, .2 * k), (.38, -.75, .06 * k), (-.5, -.75, .08 * k)]) for k in (1, -1)] + [('f', [(.45, -.45, .2 * k), (.85, -.38, 0), (.6, -.7, 0), (.38, -.75, .06 * k)]) for k in (1, -1)]
        return limbs(r, n, hull + [('f', [(-.62, -.45, .2), (-.62, -.45, -.2), (-.5, -.75, -.08), (-.5, -.75, .08)]), ('t', [(.1, -.45, 0), (.1, .95, 0)], [.022, .016]), ('t', [(.1, -.28, 0), (-.6, -.3, .16)], [.018, .018]),
                                   ('f', [(.08, -.24, 0), (-.58, -.26, .16), (.08, .9, 0), (.08, .9, 0)]), ('f', [(.14, .8, 0), (.82, -.36, 0), (.2, -.3, .16), (.14, .2, .08)])])
    if name == 'cactus':
        arm = lambda k, z, y, h: ('t', [(0, y, 0), (.3 * k, y, z), (.36 * k, y + .08, z * 1.1), (.36 * k, y + h, z * 1.1)], [.1, .1, .1, .085])
        return limbs(r, n, [('t', [(0, -.55, 0), (0, .72, 0)], [.19, .17]), ('e', (0, .72, 0), (.17, .16, .17)), arm(1, .1, -.12, .5), arm(-1, -.12, .1, .42), ('e', (.36, .38, .11), (.085, .08, .085)), ('e', (-.36, .52, -.13), (.085, .08, .085)),
                            ('t', [(0, -.92, 0), (0, -.58, 0)], [.24, .34]), ('t', [(0, -.6, 0), (0, -.54, 0)], [.37, .37])])
    a0 = .35                                                       # a windmill: a tapering tower, a cap, four sails set forward
    blades = []
    for k in range(4):
        a = a0 + k * math.pi / 2; d = np.array((0, math.sin(a), math.cos(a))); e = np.array((0, math.cos(a), -math.sin(a))); c = np.array((.3, .36, 0))
        blades += [('t', [tuple(c), tuple(c + .62 * d)], [.018, .014]), ('f', [tuple(c + .14 * d), tuple(c + .6 * d), tuple(c + .6 * d + .15 * e), tuple(c + .14 * d + .15 * e)])]
    return limbs(r, n, [('t', [(0, -.92, 0), (0, .3, 0)], [.36, .2]), ('e', (0, .32, 0), (.23, .2, .22)), ('t', [(.1, .36, 0), (.32, .36, 0)], [.04, .04]), ('t', [(-.18, .34, 0), (-.5, .1, 0)], [.02, .015]), ('e', (.34, -.72, 0), (.03, .16, .1))] + blades)


def shape(name, n, seed):
    """n points on one of our shapes, inside the unit cube, upright along y. Each is lopsided on purpose: a shape
    that looks the same all the way round would not seem to turn at all."""
    r = np.random.default_rng(seed); T = 2 * np.pi
    if name == 'mug':
        return np.r_[lathe(r, int(n * .7), [(0, -.6), (.5, -.6), (.5, .6), (.44, .6), (.44, -.5)]),
                     tube(r, n - int(n * .7), lambda t: np.c_[.5 + .34 * np.sin(np.pi * t), .38 * np.cos(np.pi * t), 0 * t], .06)]
    if name == 'donut':                                            # tilted, so it wobbles as it turns
        p = tube(r, n, lambda t: np.c_[.6 * np.cos(T * t), 0 * t, .6 * np.sin(T * t)], .24); c, q = math.cos(.5), math.sin(.5)
        return p @ np.array([[1, 0, 0], [0, c, -q], [0, q, c]]).T
    if name == 'knot':
        return tube(r, n, lambda t: np.c_[(2 + np.cos(3 * T * t)) * np.cos(2 * T * t), 1.25 * np.sin(3 * T * t), (2 + np.cos(3 * T * t)) * np.sin(2 * T * t)] / 3.3, .09)
    if name == 'helix':
        a = tube(r, n * 2 // 5, lambda t: np.c_[.45 * np.cos(2.5 * T * t), 1.8 * t - .9, .45 * np.sin(2.5 * T * t)], .05)
        b = a * [-1, 1, -1]; k = r.integers(0, 14, n - 2 * len(a)); y = (k + .5) / 14 * 1.8 - .9; u = r.uniform(-1, 1, len(k)); th = 2.5 * T * (y + .9) / 1.8
        return np.r_[a, b, np.c_[.45 * u * np.cos(th), y, .45 * u * np.sin(th)]]
    if name == 'cube':
        e = r.integers(0, 12, n); u = r.uniform(-.6, .6, n); p = cube_edges(e, u)[0]
        c, s = math.cos(.62), math.sin(.62); p = p @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]]).T @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T
        return p + r.normal(0, .012, p.shape)
    if name == 'guitar':                                           # a flat body, a neck and a head, a finger thick
        out = []
        while len(out) < n:
            x, y = r.uniform(-.5, .5), r.uniform(-.95, .95)
            body = (x / .44) ** 2 + ((y + .58) / .36) ** 2 < 1 or (x / .33) ** 2 + ((y + .2) / .26) ** 2 < 1
            hole = x * x + (y + .33) ** 2 < .012
            neck = abs(x) < .055 and -.1 < y < .78; head = abs(x - .03) < .1 and .78 <= y < .95
            if (body and not hole) or neck or head: out.append((x, y, r.uniform(-.07, .07)))
        return np.array(out)
    if name == 'planet':
        v = r.normal(size=(n // 2, 3)); v = .5 * v / np.linalg.norm(v, axis=1, keepdims=True); a = r.uniform(0, T, n - n // 2); rr = np.sqrt(r.uniform(.72 ** 2, 1, len(a)))
        ring = np.c_[rr * np.cos(a), 0 * a, rr * np.sin(a)]; c, s = math.cos(.45), math.sin(.45)
        return np.r_[v, ring @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T]
    if name == 'stair':
        k = r.integers(0, 16, n); u = r.uniform(.08, .8, n); th = k * T / 9 + r.uniform(0, .5, n)
        return np.r_[np.c_[u * np.cos(th), k / 16 * 1.7 - .85 + r.uniform(0, .03, n), u * np.sin(th)][: n * 4 // 5], lathe(r, n - n * 4 // 5, [(.07, -.9), (.07, .9)])]
    if name == 'chair':
        m = n // 6; legs = [box(r, m // 2, (sx * .4 - .05, -.9, sz * .4 - .05), (sx * .4 + .05, -.1, sz * .4 + .05)) for sx in (-1, 1) for sz in (-1, 1)]
        return np.r_[np.vstack(legs), box(r, 2 * m, (-.47, -.1, -.47), (.47, 0, .47)), box(r, n - 4 * (m // 2) - 2 * m, (-.47, 0, .37), (.47, .9, .47))]
    if name == 'key':
        ring = tube(r, n // 2, lambda t: np.c_[.3 * np.cos(T * t), .55 + .3 * np.sin(T * t), 0 * t], .06)
        return np.r_[ring, box(r, n // 3, (-.05, -.9, -.05), (.05, .25, .05)), box(r, n - n // 2 - n // 3, (.05, -.85, -.04), (.3, -.55, .04))]
    if name == 'hourglass':
        return np.r_[lathe(r, n * 3 // 4, [(.5, -.85), (.5, -.75), (.06, 0), (.5, .75), (.5, .85)]), box(r, n - n * 3 // 4, (.42, -.85, -.05), (.52, .85, .05))]
    # 2026-11-28: eight more, so a cloud or shadow can show a thing the account has not shown lately (every one of
    # those posts was a new object and every one got a batch; nightly keeps the last 15 videos' shapes off the menu)
    if name == 'teapot':                                           # a round pot, a lid knob, a spout one side, a handle the other
        m = n // 8
        return np.r_[lathe(r, n - 3 * m, [(0, -.5), (.45, -.46), (.6, -.15), (.55, .18), (.34, .36), (.14, .42), (0, .44)]),
                     lathe(r, m // 2, [(0, .6), (.09, .55), (.06, .44)]),
                     tube(r, m, lambda t: np.c_[.5 + .42 * t, -.18 + .55 * t ** 1.6, 0 * t], .06),
                     tube(r, 3 * m - m - m // 2, lambda t: np.c_[-.55 - .3 * np.sin(np.pi * t), .26 * np.cos(np.pi * t), 0 * t], .055)]
    if name == 'umbrella':                                         # open, leaning, a hooked handle
        p = np.r_[lathe(r, n * 3 // 5, [(0, .72), (.35, .64), (.62, .45), (.8, .22)]),
                  segs(r, n // 5, [((0, .72, 0), (0, -.62, 0))], .03),
                  tube(r, n - n * 3 // 5 - n // 5, lambda t: np.c_[.14 - .14 * np.cos(np.pi * t), -.62 - .16 * np.sin(np.pi * t), 0 * t], .035)]
        c, s = math.cos(.35), math.sin(.35); return p @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T
    if name == 'heart':                                            # the classic heart surface, a little flattened
        d = r.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); lo, hi = np.zeros(n), np.full(n, 2.0)
        f = lambda p: (p[:, 0] ** 2 + 2.25 * p[:, 2] ** 2 + p[:, 1] ** 2 - 1) ** 3 - p[:, 0] ** 2 * p[:, 1] ** 3 - 0.1125 * p[:, 2] ** 2 * p[:, 1] ** 3
        for _ in range(30):
            mid = (lo + hi) / 2; out = f(d * mid[:, None]) > 0; hi = np.where(out, mid, hi); lo = np.where(out, lo, mid)
        return d * lo[:, None] * .72 + [0, -.05, 0]
    if name == 'house':                                            # walls, a pitched roof, a chimney to one side
        m = n // 5; u, v = r.random(2 * m), r.uniform(-.55, .55, 2 * m); side = np.where(np.arange(2 * m) < m, 1, -1)
        roof = np.c_[v, .2 + .5 * u, side * .47 * (1 - u)]
        return np.r_[box(r, n - 2 * m - m // 2, (-.5, -.65, -.4), (.5, .2, .4)), roof, box(r, m // 2, (.2, .35, -.3), (.36, .78, -.14))]
    if name == 'fish':                                             # side on: a body, a tail, a fin, an eye you can see through
        def draw(mk, P):
            cv2.ellipse(mk, P(-.12, 0), (int(.56 * 256), int(.3 * 256)), 0, 0, 360, 255, -1)
            cv2.fillPoly(mk, [np.array([P(.36, 0), P(.82, .34), P(.72, 0), P(.82, -.34)], np.int32)], 255)
            cv2.fillPoly(mk, [np.array([P(-.25, .26), P(.05, .44), P(.12, .22)], np.int32)], 255)
            cv2.circle(mk, P(-.45, .07), 12, 0, -1)
        return slab(r, n, draw, .09)
    if name == 'star':                                             # a five-pointed star, a hand thick
        pts = [(.85 * math.sin(k * math.pi / 5) * (1 if k % 2 == 0 else .42), .85 * math.cos(k * math.pi / 5) * (1 if k % 2 == 0 else .42)) for k in range(10)]
        return slab(r, n, lambda mk, P: cv2.fillPoly(mk, [np.array([P(x, y) for x, y in pts], np.int32)], 255), .13)
    if name == 'note':                                             # an eighth note: a tilted head, a stem, a flag
        def draw(mk, P):
            cv2.ellipse(mk, P(-.22, -.62), (int(.27 * 256), int(.19 * 256)), -22, 0, 360, 255, -1)
            cv2.fillPoly(mk, [np.array([P(-.01, -.6), P(.08, -.6), P(.08, .86), P(-.01, .86)], np.int32)], 255)
            cv2.fillPoly(mk, [np.array([P(.08, .86), P(.46, .5), P(.44, .12), P(.36, .36), P(.08, .52)], np.int32)], 255)
        return slab(r, n, draw, .1)
    if name == 'bike':                                             # two wheels, the frame, a saddle and handlebars
        w = n // 4; ring = lambda cx: tube(r, w, lambda t: np.c_[cx + .36 * np.cos(T * t), -.42 + .36 * np.sin(T * t), 0 * t], .025)
        J = dict(rear=(-.55, -.42, 0), crank=(-.02, -.42, 0), seat=(-.18, .18, 0), head=(.38, .2, 0), front=(.55, -.42, 0))
        frame = [(J['rear'], J['crank']), (J['crank'], J['seat']), (J['seat'], J['rear']), (J['seat'], J['head']), (J['crank'], J['head']),
                 (J['head'], J['front']), (J['head'], (.33, .42, 0)), ((.33, .42, -.24), (.33, .42, .24)), ((-.3, .26, 0), (-.06, .26, 0))]
        return np.r_[ring(-.55), ring(.55), segs(r, n - 2 * w, frame, .035)]
    if name == 'dancer':                                           # 2026-12-02: a dancer on one toe, the free leg raised and bent, arms out and up (our own pose)
        J = dict(neck=(0, .62, 0), chest=(0, .46, 0), pelvis=(0, .08, 0), hipL=(-.07, .06, 0), hipR=(.07, .06, 0),
                 kneeL=(-.05, -.42, .02), footL=(-.03, -.94, .03), kneeR=(.4, -.12, .12), footR=(.3, -.52, .3),
                 shL=(-.15, .56, 0), elL=(-.38, .7, .04), haL=(-.6, .86, .06), shR=(.15, .56, 0), elR=(.4, .6, -.06), haR=(.66, .64, -.12))
        bones = [('neck', 'chest', .055), ('hipL', 'kneeL', .05), ('kneeL', 'footL', .035), ('hipR', 'kneeR', .05),
                 ('kneeR', 'footR', .035), ('shL', 'elL', .03), ('elL', 'haL', .025), ('shR', 'elR', .03), ('elR', 'haR', .025), ('shL', 'shR', .045), ('hipL', 'hipR', .06)]
        ln = np.array([math.dist(J[a], J[b]) for a, b, _ in bones]); k = (n * .6 * ln / ln.sum()).astype(int)
        line = lambda A, B: (lambda t: np.asarray(A) + (np.asarray(B) - np.asarray(A)) * t[:, None])
        body = [tube(r, int(m), line(J[a], J[b]), w) for (a, b, w), m in zip(bones, k)]   # clean limb surfaces: no stray dots off the shadow's edge
        nh = n // 12; hd = r.normal(size=(nh, 3)); hd = .1 * hd / np.linalg.norm(hd, axis=1, keepdims=True) + [0, .77, 0]   # a round head clear of the hands
        torso = lathe(r, n - int(k.sum()) - nh, [(.06, .6), (.11, .46), (.075, .24), (.09, .12), (.25, -.12)])   # chest, waist, a short flared skirt
        return np.r_[np.vstack(body), hd, torso]
    if name in ('cat', 'elephant', 'dino', 'swan', 'sailboat', 'cactus', 'windmill'): return creature(name, r, n)
    return np.r_[lathe(r, n * 2 // 3, [(0, .95), (.18, .6), (.24, .1), (.24, -.6), (.14, -.7)]),               # a rocket with three fins, one longer
                 np.vstack([box(r, (n - n * 2 // 3) // 3 + 1, (.22, -.9, -.03), (.36 + .2 * (k == 0), -.3, .03)) @ np.array([[math.cos(k * T / 3), 0, -math.sin(k * T / 3)], [0, 1, 0], [math.sin(k * T / 3), 0, math.cos(k * T / 3)]]) for k in range(3)])]


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        r = random.Random(seed)
        # review 2026-11-28 (watched): every cloud and shadow post got a batch (6 of 6, 1,376-2,464 views), each a different
        # object. group and wheel drew the SAME picture every time (twelve white dots; a white 12-spoke wheel): each won
        # its first post (2,378; 2,005) and lost every repeat (472, 193; 310, 243, 223), with no change of time or account
        # to explain it. cone never won. So the volume goes to the kinds that show a new thing each post, group and wheel
        # now vary per video (below) but stay small until that is shown to work, and the 2026-11-27 kinds (necker, walker,
        # ames) and stripes are one-slot trials. These weights rule the free draws; nightly's learner picks the rest.
        self.kind = K.pick('kind', KINDS, r, weights=KIND_WEIGHTS)
        self.shape = K.pick('shape', SHAPES, r)
        if self.kind not in ('cloud', 'shadow'): self.shape = None; K.CHOSEN.pop('shape', None)   # not drawn: not recorded (the learner saw phantom shapes), but the menu still grows
        self.figure = K.pick('figure', sorted(FIGURES), r) if self.kind == 'group' else None
        v = random.Random(seed * 7 + 3)                                         # how this video's picture differs from the last one of its kind (not a knob)
        self.spokes = v.choice([8, 10, 12, 16]); self.spin0 = v.uniform(0, 2 * math.pi); self.flip = v.choice([1, -1])
        self.lissa = v.choice([(3, 2), (5, 4), (4, 3), (5, 3)]); self.mark = v.randrange(1000)   # axis: the figure; pinna: which squares are marked
        self.pal = [np.array(c, np.float32) for c in PALETTES[K.pick('palette', sorted(PALETTES), r)]]
        if self.kind in NO_PALETTE: K.drop('palette')                         # drawn in the illusion's own colours
        self.ask = K.pick('ask', sorted(ASKS), r, weights=[3, 1, 1, 1]); self.phase = K.pick('phase', ['pct', 'secs'], r)
        if self.kind not in ('cloud', 'shadow'): K.drop('ask'); self.ask = None  # the other kinds ask their own question
        self.level = K.pick('level', sorted(LEVELS), random.Random(seed * 13 + 1)) if self.ask == 'dare' else None   # its own dice: the knobs after it come out as before
        a = audio.load(self.slug, t0, t1); n = a['n']; self.spb = a['spb']
        self.kick = audio.hits(a['kicks'], n, 6.0)
        self.turn = 8 * self.spb * FPS                                         # frames in a turn: two bars (necker: a quarter turn, after which the cube looks the same)
        if self.level: self.turn = LEVELS[self.level] * self.spb * FPS         # the dare's level is the speed: four bars, two, or one a turn
        if self.kind == 'walker':                                              # a stride (two steps) every two beats: a step on the beat, kept to 75-145 steps a minute
            self.turn = (4 if self.spb < 0.42 else 1 if self.spb > 0.8 else 2) * self.spb * FPS
        if self.kind == 'feet':                                                # there and back in four bars: ~180 px/s at 120 bpm
            self.turn = 16 * self.spb * FPS
        if self.kind in ('pinna', 'binding'):                                  # one grow-and-shrink / one circle every two beats (~1 Hz)
            self.turn = 2 * self.spb * FPS * (2 if self.spb < 0.42 else 1)
        # whole turns: the last frame runs into the first. Never under 5.5 s: a 'short' cut (6-9 s) of two-bar turns at
        # ~120 bpm rounded down to one 4 s turn, under Instagram's 5 s floor, and render threw 3 of 5 away (2026-11-30).
        turns = max(1, int(n // self.turn), int(math.ceil(5.5 * FPS / self.turn)))
        if self.kind == 'walker':
            # 12-17 s whatever stretch nightly gave: the most whole bars under 17 s (a bar is 1, 2 or 4 strides), running on
            # into the song when the stretch is shorter, and starting earlier if the song ends first
            bar = 4 * self.spb; T = math.floor(WALKER_LEN[1] / bar + 1e-6) * bar
            if T < WALKER_LEN[0]: T = math.ceil(WALKER_LEN[0] * FPS / self.turn) * self.turn / FPS
            turns = int(round(T * FPS / self.turn))
            end = song_seconds(song_dir)
            if t0 + T > end - 0.1: t0 = self.t0 = max(0.0, end - T - 0.1)
        self.n = n = int(round(turns * self.turn)); self.t1 = t0 + n / FPS
        if self.n > a['n'] or t0 != a['t0']: a = audio.load(self.slug, t0, self.t1); self.kick = audio.hits(a['kicks'], self.n, 6.0)
        # `stage` (2026-12-21): void = the shape on black, as always; lit = a dark coloured studio with a pool of light behind it and a
        # floor it is mirrored in. Drawn from the flat picture, so it tells nobody which way the shape turns. Retired in nightly.yaml until Dylan has seen it.
        self.stage = K.pick('stage', ['void', 'lit'], random.Random(seed + 77), weights=[1, 0])
        if self.kind not in ('cloud', 'shadow'): K.drop('stage'); self.stage = 'void'
        self.full = shape(self.shape, 32000, seed) if self.shape and self.kind == 'shadow' else None
        if self.shape: self.pts = shape(self.shape, 5200, seed); self.col = np.array([self.pal[k % len(self.pal)] for k in range(len(self.pts))], np.float32)
        if self.shape and self.level:                                          # the ring it stands on: five circles of dots under its lowest point
            ang = np.linspace(0, 2 * np.pi, 96, endpoint=False); rad = np.linspace(.60, .88, 5)
            ring = np.c_[np.outer(rad, np.cos(ang)).ravel(), np.full(480, self.pts[:, 1].min() - .05), np.outer(rad, np.sin(ang)).ravel()]
            self.pts = np.r_[self.pts, ring]; self.col = np.r_[self.col, np.tile(np.array([[255, 226, 150]], np.float32) * .8, (480, 1))]
        if self.kind == 'necker':                                              # evenly spaced dots, so a quarter turn later every dot is where another was
            e = np.repeat(np.arange(12), 17); self.cube = cube_edges(e, np.tile(np.linspace(-.6, .6, 17), 12)); self.upright = (e // 4) == 1
        if self.kind == 'ames': self.win = ames_window()
        ph = [0.42, 0.62, 0.82]                                                # undecided, cued one way, cued the other, undecided again
        self.marks = [min(int(sec * FPS), int(p * n)) for sec, p in zip((5, 8, 11), ph)] if self.phase == 'secs' else [int(p * n) for p in ph]
        self._first = None
        if self.kind == 'walker': self._walker_plan(a, seed)
        if self.kind == 'motion':
            self.level = None                                                  # not a turning shape: no dare overlay / ring
            self.hidden = K.pick('hidden', MOTION_FIGS, random.Random(seed + 7))
            rr = np.random.default_rng(seed + 11)
            # two textures of the same coloured strokes. one SLIDES left at a constant speed and fills the field; the
            # other never moves and is shown only where the running animal is. same strokes, same colours, same density:
            # a still is one texture. measured on the reel this copies (2026-12-14): ground -10 px a frame at 720 wide,
            # the animal's texture 0, the animal about 70% of the width, running on the spot.
            self.fy0, self.fh = MOTION_FIELD; sp = MOTION_SPACING; pad = 60
            self.mww = int(math.ceil((W + 2 * pad) / sp) * sp); self.mpad = pad

            def strokes(width):
                gx, gy = (a.ravel() for a in np.meshgrid(np.arange(0, width, sp, dtype=np.float32), np.arange(0, self.fh + sp, sp, dtype=np.float32)))
                n = gx.size; c = np.stack([gx + rr.uniform(0, sp, n), gy + rr.uniform(-sp / 2, sp / 2, n)], 1).astype(np.float32)
                ang = rr.uniform(0, math.pi, n); ln = rr.uniform(30, 46, n); bow = rr.uniform(0, 1, n) ** 2 * 5 * rr.choice([-1, 1], n)
                d = np.stack([np.cos(ang), np.sin(ang)], 1); q = np.stack([-np.sin(ang), np.cos(ang)], 1)
                off = np.stack([-d * ln[:, None] / 2, q * bow[:, None], d * ln[:, None] / 2], 1).astype(np.float32)   # a bar, or a boomerang
                return c, off, rr.integers(0, len(MOTION_COLS), n)
            self.ms_c, self.ms_off, self.ms_col = strokes(W + sp)              # the still texture
            self.mm_c, self.mm_off, self.mm_col = strokes(self.mww)            # the sliding one (wraps round)
            self.mv = MOTION_SPEED                                             # px a frame, leftwards: the animal runs right
            self.stride = max(10, int(round(0.46 * FPS)))                      # frames in one stride of the gallop
            self.mscale = {'horse': 1.22, 'deer': 1.3, 'wolf': 1.38, 'cat': 1.5, 'fox': 1.5}.get(self.hidden, 1.45)
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.title = song.get('title', self.slug)
        self.credit = '♪ %s — %s' % (self.title.lower(), song.get('artist', 'Close Quarters').lower())
        self.f_big, self.f_mid = font(70), font(44)
        sans = next((p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',) if os.path.exists(p)), None)
        self.f_small = ImageFont.truetype(sans, 36) if sans else font(34)                # the credit: 28 px was unreadable on a phone

    def _walker_plan(self, a, seed):
        """The walker's three beats: when the flip lands (a beat 4-5 s in, a kick if one is there), when the second flip
        does (`flipto` both), when the closing line comes; and this video's question and closer."""
        K.drop('phase')                                                        # the marks are beats here, not shares of the clip
        self.flipto = K.pick('flipto', ['away', 'both', 'towards'], random.Random(seed * 23 + 5), weights=[2, 2, 1])
        T = self.n / FPS; bf = sorted(float(f) for _, f in a['beats'] if 0 <= f < self.n); kk = [float(x) for x in a['kicks']]

        def beat(lo, hi, want):
            c = [f for f in bf if lo * FPS <= f <= hi * FPS] or sorted(bf, key=lambda f: abs(f - want * FPS))[:1] or [want * FPS]
            hit = [f for f in c if any(abs(f - k) <= 2 for k in kk)]
            return int(round(min(hit or c, key=lambda f: abs(f - want * FPS))))
        fa = beat(WALKER_FLIP[0], WALKER_FLIP[1], 4.5)
        fc = beat(T - 4.2, T - 2.6, T - 3.2)
        fb = beat((fa + fc) / 2 / FPS - 1.0, (fa + fc) / 2 / FPS + 1.0, (fa + fc) / 2 / FPS)
        self.marks = [fa, fb, fc]
        pairs = [p for p in linebank.load(WALKER_LINES).get('*', []) if '|' in p]
        self.pair = linebank.fresh(pairs, 'illusions', 'question', random.Random(seed * 29 + 7)) or 'walking towards you / or away? | same 15 dots. / you choose'
        q, _, cl = self.pair.partition('|')
        self.w_ask, self.w_close = (x.strip().replace(' / ', '\n') for x in (q, cl))

    def cue(self, i):
        """How strongly depth is shown, and which way round: 0 none, +1 the true near side, -1 the far side as near."""
        a, b, c = self.marks; ramp = lambda x: float(np.clip(x / (0.4 * FPS), 0, 1))
        if i < a: return 0.0
        if self.kind == 'walker':                                              # the flip snaps on in 4 frames, on the beat; gone again by the closing line
            if i >= c: return 0.0
            snap = lambda x: float(np.clip((x + 1) / 4, 0, 1)); out = 1 - ramp(i - (c - 0.4 * FPS))
            way = {'away': -1.0, 'towards': 1.0}.get(self.flipto) or (-1.0 + 2 * snap(i - b) if i >= b else -1.0)
            return way * snap(i - a) * out
        if self.kind in ('ames', 'feet', 'pinna'): return ramp(i - a) * (1 - ramp(i - (c - 0.4 * FPS))) if i < c else 0.0    # one cue, the true one, then none
        if i < b: return ramp(i - a) * (1 - ramp(i - (b - 0.4 * FPS)))
        if i < c: return -ramp(i - b) * (1 - ramp(i - (c - 0.4 * FPS)))
        return 0.0

    def says(self, i):
        a, b, c = self.marks
        if self.kind == 'motion':
            if i < a: return 'something is running here.\ncan you see it?'
            if i < c: return 'pause the video.\nthe %s disappears' % self.hidden
            return 'it is only there\nwhile it moves'
        if self.kind == 'cone': return 'this is flat.\ncircles on a disc, turning' if i < a else 'your eyes build a cone\nout of it' if i < c else 'still flat.'
        if self.kind == 'wheel': return 'this wheel only\never speeds up' if i < a else '30 pictures a second\nare fooling you' if i < c else 'it never slowed down.'
        if self.kind == 'group':
            pn, qn, one, two = FIGURES[self.figure]
            return '%s\nor %s?' % (one, two) if i < a else one if i < b else two if i < c else 'same %s dots.\nyou choose' % NUMBER[pn * qn]
        if self.kind == 'stripes': return 'the stripes never move' if i < a else 'only the circles do' if i < c else 'pause it and check.'
        if self.kind == 'necker': return 'which way is\nthe cube turning?' if i < a else 'now it turns right →' if i < b else '← now it turns left' if i < c else 'every edge back.\nyou choose'
        if self.kind == 'walker':
            if i < a: return self.w_ask
            if i >= c: return self.w_close
            if self.flipto == 'both': return FLIP_LINES['away'] if i < b else 'and now\ntowards you'
            return FLIP_LINES[self.flipto]
        if self.kind == 'ames': return 'is it turning\nor swinging?' if i < a else 'far side drawn dim:\nit turns full circle' if i < c else 'no cue now.\nit never swings back'
        if self.kind == 'axis': return 'spinning left-right\nor rolling up-down?' if i < a else 'now it spins\nleft-right ↔' if i < b else 'now it rolls\nup-down ↕' if i < c else 'one flat line\nthe whole time. you choose'
        if self.kind == 'feet': return 'do they move\ntogether?' if i < a else 'stripes off:\nsame speed, side by side' if i < c else 'stripes back.\nwatch them step again'
        if self.kind == 'pinna': return 'look at the dot.\nwhich way do the rings turn?' if i < a else 'the red squares only\never go in and out' if i < c else 'nothing turns.\nthe rings only grow and shrink'
        if self.kind == 'binding': return 'four lines.\nwhat are they doing?' if i < a else 'show the covers:\none square going round' if i < b else 'nothing covered:\nit was a square all along' if i < c else 'covers hidden again.\nfour lines again'
        if i < a: return ASKS[self.ask]
        if i < b: return 'now the front\nmoves right →'
        if i < c: return '← now the front\nmoves left'
        return 'same dots the whole time.\nyou choose'

    def draw(self, i, top=True):
        img = np.zeros((H, W, 3), np.float32); k = float(self.kick[min(i, len(self.kick) - 1)])
        def P(x, y): return (int(round(x * 16)), int(round(y * 16)))
        if self.kind == 'cone':
            th = 2 * math.pi * i / self.turn
            for j in range(13, 0, -1):
                u = j / 13; off = 170 * (1 - u); c = self.pal[j % len(self.pal)] * (0.55 + 0.45 * (j % 2))
                cv2.circle(img, P(CX + off * math.cos(th), CY + off * math.sin(th)), int(S * 1.0 * u * 16), tuple(float(v) for v in c), 9 + int(6 * k), cv2.LINE_AA, 4)
        elif self.kind == 'wheel':
            N = self.spokes; vmax = 2.25 * 2 * math.pi / N                              # radians a frame at the end: past two spokes' spacing ('top' is the text flag)
            th = self.spin0 + self.flip * 0.5 * vmax * i * i / max(1, self.n)   # the angle so far, speed rising steadily from rest
            rpm = vmax * i / max(1, self.n) * FPS * 60 / (2 * math.pi)
            cv2.circle(img, P(CX, CY), int(S * 1.0 * 16), tuple(float(v) for v in self.pal[0]), 12, cv2.LINE_AA, 4)
            for j in range(N):
                q = th + j * 2 * math.pi / N
                cv2.line(img, P(CX + 60 * math.cos(q), CY + 60 * math.sin(q)), P(CX + S * 0.96 * math.cos(q), CY + S * 0.96 * math.sin(q)), tuple(float(v) for v in self.pal[0]), 14 if N <= 12 else 11, cv2.LINE_AA, 4)   # every spoke alike, or the strobe has nothing to fool
            cv2.circle(img, P(CX, CY), int((60 + 10 * k) * 16), tuple(float(v) for v in self.pal[-1]), -1, cv2.LINE_AA, 4)
            self._rpm = rpm
        elif self.kind == 'group':
            # Twelve dots at A*u_a + B*v_b: for each a the four are a square, for each b the three are a triangle.
            # Both readings are true at once, so the eye picks one; the lines show each in turn.
            pn, qn = FIGURES[self.figure][:2]; A, B = (0.50 * S, 0.40 * S) if pn == 3 else (0.52 * S, 0.36 * S)
            al = self.spin0 + self.flip * 2 * math.pi * i / self.turn; be = -self.spin0 - self.flip * 2 * math.pi * i / (1.5 * self.turn)
            u = [(A * math.cos(al + 2 * math.pi * j / pn), A * math.sin(al + 2 * math.pi * j / pn)) for j in range(pn)]
            v = [(B * math.cos(be + 2 * math.pi * j / qn), B * math.sin(be + 2 * math.pi * j / qn)) for j in range(qn)]
            pt = lambda j, m: (CX + u[j][0] + v[m][0], CY + u[j][1] + v[m][1])
            m0, m1, m2 = self.marks; col = lambda j: tuple(float(c) for c in self.pal[j % len(self.pal)])
            if m0 <= i < m1:
                for j in range(pn):
                    for m in range(qn): cv2.line(img, P(*pt(j, m)), P(*pt(j, (m + 1) % qn)), col(j), 7, cv2.LINE_AA, 4)
            elif m1 <= i < m2:
                for m in range(qn):
                    for j in range(pn): cv2.line(img, P(*pt(j, m)), P(*pt((j + 1) % pn, m)), col(m), 7, cv2.LINE_AA, 4)
            dot = tuple(float(c) for c in 0.35 * self.pal[-1] + 0.65 * 245)     # tinted, so no two group videos are the same picture
            for j in range(pn):
                for m in range(qn): cv2.circle(img, P(*pt(j, m)), int(((17 if pn == 3 else 14) + 9 * k) * 16), dot, -1, cv2.LINE_AA, 4)
        elif self.kind == 'necker':
            # Orthographic, so the outline is the same for this cube seen from above and its mirror seen from below turning
            # the other way. The cue hides the edges on no face towards the viewer: the true ones (cue > 0), then the mirror's.
            th = self.spin0 + 0.5 * math.pi * i / self.turn; ct, st = math.cos(th), math.sin(th); el = 0.38; cu = self.cue(i); sg = 1.0 if cu >= 0 else -1.0
            def view(v):                                                       # screen x, screen y (up), depth (towards us)
                x = v[:, 0] * ct + v[:, 2] * st; z = -v[:, 0] * st + v[:, 2] * ct
                return x, v[:, 1] * math.cos(el) - z * math.sin(el), z * math.cos(el) + v[:, 1] * math.sin(el)
            p, n1, n2 = self.cube; x, y, _ = view(p)
            vis = np.maximum(np.clip((sg * view(n1)[2] + .03) / .1, 0, 1), np.clip((sg * view(n2)[2] + .03) / .1, 0, 1))
            al = 1 - abs(cu) * (1 - vis); sc = S
            for j in np.argsort(al, kind='stable'):
                c = (self.pal[0] if self.upright[j] else self.pal[-1]) * al[j]
                cv2.circle(img, P(CX + sc * x[j], CY - sc * y[j]), int((6.5 + 2.5 * k) * 16), tuple(float(v) for v in c), -1, cv2.LINE_AA, 4)
        elif self.kind == 'walker':
            # Seen 0.5 rad off head-on, no perspective: the dots of a walker coming towards you, mirrored in depth, are a
            # walker going away. The cue: the far side smaller, dimmer, and hidden where the body is in front of it.
            q = walker(2 * math.pi * i / self.turn); yaw = 0.5 * self.flip; cu = self.cue(i); sc = 580.0; gy = 1410   # 2026-12-02: 520 px tall read as a few dots on a phone
            for m in (self.marks[0], self.marks[1]) if self.flipto == 'both' else (self.marks[0],):   # the flip is felt: the dots swell once on its beat
                if 0 <= i - m < 8: k = max(k, 1.6 * (1 - (i - m) / 8))
            x = q[:, 0] * math.cos(yaw) + q[:, 2] * math.sin(yaw); d = -q[:, 0] * math.sin(yaw) + q[:, 2] * math.cos(yaw)
            sx, sy = CX + sc * x, gy - sc * q[:, 1]; near = cu * d / 0.2
            body = np.array([(sx[j], sy[j]) for j in (6, 12, 9, 3)], np.float32)   # shoulders and hips
            mid = body.mean(0); body = (mid + (body - mid) * 1.25).astype(np.float32)
            for j in np.argsort(near, kind='stable'):
                hid = near[j] < -0.15 and cv2.pointPolygonTest(body, (float(sx[j]), float(sy[j])), False) >= 0
                a = 1 - abs(cu) if hid else 1.0
                lum = float(np.clip(1 + 0.7 * near[j], 0.22, 1.5)) * a; rad = (19 + 5 * k) * float(np.clip(1 + 0.4 * near[j], 0.5, 1.45))
                if a > 0.02: cv2.circle(img, P(sx[j], sy[j]), int(rad * 16), tuple(float(v) for v in self.pal[0] * lum), -1, cv2.LINE_AA, 4)
        elif self.kind == 'ames':
            # A flat window turning about its upright centre line, drawn with no perspective. Cue: the true far side dimmer
            # and smaller. Nothing else changes; the window turns the same way at the same speed throughout.
            th = self.spin0 + self.flip * 2 * math.pi * i / self.turn; cu = self.cue(i); px, py = self.win[:, 0], self.win[:, 1]
            sx, sy = CX + S * px * math.cos(th), CY - S * py; near = cu * (-px * math.sin(th)) / 0.85
            lum = np.clip(1 + 0.85 * near, 0.15, 1.5); rad = (5.5 + 2.5 * k) * (1 + 0.4 * near)
            for j in np.argsort(near, kind='stable'):
                c = self.pal[j % len(self.pal)] * lum[j]
                cv2.circle(img, P(sx[j], sy[j]), int(max(1.0, rad[j]) * 16), tuple(float(v) for v in c), -1, cv2.LINE_AA, 4)
        elif self.kind == 'axis':
            self._axis(img, i, k, P)
        elif self.kind == 'feet':
            self._feet(img, i)
        elif self.kind == 'pinna':
            self._pinna(img, i, P)
        elif self.kind == 'binding':
            self._binding(img, i, P)
        elif self.kind == 'motion':
            self._motion(img, i, k)
        elif self.kind == 'stripes':
            # Diagonal stripes that are the same in every frame. Discs slide across; inside a disc black and white
            # swap. Nothing striped ever moves, but the stripes seem to slide and ripple.
            R = int(S * 1.05); yy, xx = np.mgrid[-R:R, -R:R]; wd = 34
            stripe = (((xx + yy) // wd) % 2).astype(np.float32); mask = np.zeros(stripe.shape, np.uint8)
            sp = 2 * R / (4 * self.spb * FPS)                                  # one crossing every bar
            for row, dy in enumerate((-0.62, 0.0, 0.62)):
                for q in range(3):
                    x = ((q * 2 * R / 3 + (1 if row % 2 == 0 else -1) * sp * i) % (2 * R + 260)) - R - 130
                    cv2.circle(mask, (int(x + R), int(dy * R + R)), 118, 255, -1, cv2.LINE_AA)
            val = np.where(mask > 127, 1 - stripe, stripe) * (215 + 40 * k)
            x0, y0 = int(CX) - R, int(CY) - R
            img[y0:y0 + 2 * R, x0:x0 + 2 * R] = val[..., None] * (np.array(self.pal[0], np.float32) / 255.0 * 0.25 + 0.75)
            cv2.rectangle(img, (x0, y0), (x0 + 2 * R, y0 + 2 * R), tuple(float(c) for c in self.pal[-1]), 6)
        else:
            th = 2 * math.pi * i / self.turn; cu = self.cue(i); ct, st = math.cos(th), math.sin(th); e = 0.2  # seen from a little above
            x = self.pts[:, 0] * ct + self.pts[:, 2] * st; z = -self.pts[:, 0] * st + self.pts[:, 2] * ct
            y = self.pts[:, 1] * math.cos(e) - z * math.sin(e); near = cu * z                                # +1: towards us
            pers = 1 / (1 - 0.22 * near); sx = CX + S * x * pers; sy = CY - S * y * pers
            if self.level: sy[-480:] = CY - S * y[-480:]                       # the ring keeps its oval under either cue (scaled about the middle of the frame it closed to a line); its near dots still grow
            sh = max(0.0, 1 - abs(cu) / 0.35) if self.kind == 'shadow' else 0.0  # a flat shadow: no dot tells you front from back
            if sh < 1:
                rad = (3.6 + 1.6 * k) * (1 + 0.75 * near); lum = np.clip(0.9 + 0.75 * near, 0.18, 1.6)
                for j in np.argsort(near):                                     # far ones first, so near ones cover them when cued
                    cv2.circle(img, P(sx[j], sy[j]), int(max(1.0, rad[j]) * 16), tuple(float(v) for v in self.col[j] * lum[j]), -1, cv2.LINE_AA, 4)
            if sh > 0:                                                         # opens into the dots over the cue's first 0.35 (was a cut)
                q = self.full; x = q[:, 0] * ct + q[:, 2] * st; z = -q[:, 0] * st + q[:, 2] * ct; y = q[:, 1] * math.cos(e) - z * math.sin(e); pers = 1 / (1 - 0.22 * cu * z)
                al = silhouette(CX + S * x * pers, CY - S * y * pers, rad=7, close=12) * sh   # 2026-12-21: six times the dots, so the edge is a clean outline, not a row of bumps
                img[:] = img * (1 - al[..., None]) + (self.pal[0] * (0.85 + 0.15 * k))[None, None, :] * al[..., None]
        if self.kind not in ('stripes', 'feet', 'pinna', 'binding', 'motion'): img = img + cv2.GaussianBlur(img, (0, 0), 9) * 0.35   # no glow where it would change the illusion (feet: luminance; binding: it lights the hidden corners; motion: a wide glow would leak the figure's coherent shift into a still frame)
        if self.stage == 'lit': img = self.on_stage(img, k)
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        if top and self.level and i < self.marks[0]:                           # the dare: three words in tall capitals, and its level
            d.text((W / 2, 300), ASKS['dare'], font=self._tall(132), fill=(255, 255, 255), anchor='mm', stroke_width=4, stroke_fill=(0, 0, 0))
            f = self._tall(74, 'BarlowCondensed-Medium.ttf'); a, b = 'Level: ', self.level.capitalize(); wa, wb = d.textlength(a, font=f), d.textlength(b, font=f)
            d.text((W / 2 - (wa + wb) / 2, 412), a, font=f, fill=(255, 255, 255), anchor='lm', stroke_width=3, stroke_fill=(0, 0, 0))
            d.text((W / 2 - (wa + wb) / 2 + wa, 412), b, font=f, fill=tuple(int(c) for c in self.pal[-1]), anchor='lm', stroke_width=3, stroke_fill=(0, 0, 0))
        elif top:
            txt = self.says(i); f = self.f_big
            for size in (64, 58, 52):                                          # never wider than the safe area (2026-12-02: pinna's line ran off both sides)
                if d.multiline_textbbox((0, 0), txt, font=f, spacing=16, stroke_width=4)[2] <= 960: break
                f = self._font(size)
            d.multiline_text((W / 2, 300), txt, font=f, fill=(255, 255, 255), anchor='mm', align='center', spacing=16, stroke_width=4, stroke_fill=(0, 0, 0))
        if self.kind == 'wheel': d.text((W / 2, 1418), '%d turns a minute' % self._rpm, font=self.f_mid, fill=(235, 235, 245), anchor='mm')
        d.text((W / 2, 1472), self.credit, font=self.f_small, fill=(180, 180, 195), anchor='mm')   # inside Instagram's safe area (y 250-1500)
        return np.asarray(im)

    def on_stage(self, img, k):
        """The finished flat picture stood on a lit floor: a wall glow behind it, its own mirror image fading away below."""
        if not hasattr(self, '_stage'):
            a = np.array(max(self.pal, key=lambda c: max(c) - min(c)), np.float32); a = a / a.max(); far = np.array([a[2], a[0], a[1]]) * 0.45 + np.array([0.12, 0.16, 0.42]); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); fl = 1392
            wall = np.exp(-(((xx - W / 2) / 560) ** 2 + ((yy - 860) / 620) ** 2)); floor = np.exp(-(((xx - W / 2) / 620) ** 2 + ((yy - fl - 30) / 190) ** 2)); m = np.clip((yy - fl) / 26, 0, 1); m = m * m * (3 - 2 * m)
            base = (wall * (1 - m) * 135 + floor * m * 150)[..., None] * far + 7 * far
            noise = np.random.default_rng(4).normal(0, 0.9, (H, W, 1)).astype(np.float32); self._stage = (base + noise, m, fl, np.exp(-np.clip(yy - fl, 0, None) / 150))
        base, m, fl, fade = self._stage; ref = np.zeros_like(img); n = H - fl; ref[fl:] = img[fl - n:fl][::-1]; ref = cv2.GaussianBlur(ref, (0, 0), sigmaX=5, sigmaY=11)
        body = img * (1 - m[..., None]) + ref * (0.34 * m * fade)[..., None]; a = np.clip(body.max(2, keepdims=True) / 110, 0, 1)
        return base * (1 + 0.10 * k) * (1 - 0.8 * a) + body

    def _tall(self, size, name='Anton-Regular.ttf'):
        if not hasattr(self, '_talls'): self._talls = {}
        return self._talls.setdefault((size, name), ImageFont.truetype(os.path.join(REPO, 'fonts', name), size))

    def _font(self, size):
        if not hasattr(self, '_fonts'): self._fonts = {}
        return self._fonts.setdefault(size, font(size))

    def motion_mask(self, i):
        """The running animal at frame i, as a boolean over the field (fh x W)."""
        return gallop.mask(self.hidden, (i / self.stride) % 1.0, W, self.fh, W / 2 - 30, self.fh * 0.52, self.mscale)

    def motion_strokes(self, i):
        """The strokes of frame i: (points n x 3 x 2 in field pixels, colour index n, is-it-the-still-texture n)."""
        m = self.motion_mask(i)
        look = lambda c: m[np.clip(c[:, 1], 0, self.fh - 1).astype(np.int32), np.clip(c[:, 0], 0, W - 1).astype(np.int32)]
        mc = self.mm_c.copy(); mc[:, 0] = (mc[:, 0] - self.mv * i) % self.mww - self.mpad      # the ground has slid
        keep_s = look(self.ms_c); keep_m = ~look(mc)                           # still strokes inside the animal, sliding ones outside
        pts = np.concatenate([self.ms_c[keep_s][:, None, :] + self.ms_off[keep_s], mc[keep_m][:, None, :] + self.mm_off[keep_m]])
        return pts, np.concatenate([self.ms_col[keep_s], self.mm_col[keep_m]]), np.r_[np.ones(int(keep_s.sum()), bool), np.zeros(int(keep_m.sum()), bool)]

    def _motion(self, img, i, k):
        """The 'pause the video and the dog disappears' illusion. The field is a texture of coloured strokes sliding
        left at a constant speed. Where the running animal is, a second texture of the same strokes shows instead, and
        that one never moves. So in motion there is an animal-shaped window of still strokes galloping on the spot in a
        moving world; in a still there is only one texture of strokes. Nothing flickers: every stroke either slides
        smoothly or stays where it is. A stroke belongs to one texture or the other by where its middle is, so no
        stroke is cut at the animal's edge and no outline is drawn."""
        pts, col, _ = self.motion_strokes(i)
        seg = (pts * 16).round().astype(np.int32); field = img[self.fy0:self.fy0 + self.fh]
        for j, c in enumerate(MOTION_COLS):                                    # one draw per colour, both textures together
            sel = col == j
            if sel.any(): cv2.polylines(field, list(seg[sel]), False, tuple(float(v) for v in c), MOTION_WIDTH, cv2.LINE_AA, 4)

    def _axis(self, img, i, k, P):
        """A Lissajous figure (sin(a t + ph), sin(b t)) with its phase ph sliding. Moving x's phase is the same picture as
        moving y's (t -> t + d/a), so it is at once a wire on an upright cylinder spinning left-right (depth cos(a t + ph))
        and on a lying one rolling up-down (depth cos(b t)). Front and back at a crossing always have opposite depths, so
        two layers draw the occlusion exactly: the far half dim and thin, then the near half bright, cut out in black."""
        a, b = self.lissa; ph = self.spin0 + self.flip * 2 * math.pi * i / self.turn; R = 430.0
        t = np.linspace(0, 2 * math.pi, 1601); sx = CX + R * np.sin(a * t + ph); sy = CY - R * np.sin(b * t)
        cu = self.cue(i); w = abs(cu); base = 11 + 3 * k
        if w < 0.02:
            pts = np.stack([sx * 16, sy * 16], 1).round().astype(np.int32)
            cv2.polylines(img, [pts], False, tuple(float(v) for v in self.pal[0]), int(base), cv2.LINE_AA, 4); return
        z = np.cos(a * t + ph) if cu > 0 else np.cos(b * t); zm = (z[:-1] + z[1:]) / 2
        for near in (False, True):
            js = np.nonzero((zm >= 0) == near)[0]
            if near:                                                           # the gap a nearer wire cuts in the one behind it
                for j in js:
                    ow = base * (1 + 0.5 * w * zm[j]) + 12 * w * min(1.0, zm[j] / 0.3)
                    cv2.line(img, P(sx[j], sy[j]), P(sx[j + 1], sy[j + 1]), (0, 0, 0), max(1, int(ow)), cv2.LINE_AA, 4)
            for j in js:
                lum = 1 - w * 0.6 * (1 - zm[j]) / 2 if zm[j] >= 0 else 1 - w * (0.3 + 0.35 * -zm[j])
                cv2.line(img, P(sx[j], sy[j]), P(sx[j + 1], sy[j + 1]), tuple(float(v) for v in self.pal[0] * lum), max(1, int(base * (1 + 0.5 * w * zm[j]))), cv2.LINE_AA, 4)

    def _feet(self, img, i):
        """Stepping feet (Anstis): a dark blue and a yellow block glide at one speed over black and white stripes. The blue
        block's ends vanish on the black stripes and the yellow's on the white, so each seems to stop and go in turn."""
        sw, L, fh, y0, y1 = 44, 176, 100, int(CY) - 430, int(CY) + 430       # a foot is 4 stripes long: both ends meet the same stripe colour
        cols = np.arange(W, dtype=np.float32); cue = self.cue(i)
        g = np.where((cols // sw) % 2 == 0, 255.0, 0.0); g = 128 + (g - 128) * (1 - cue)
        img[y0:y1] = g[None, :, None]
        lo, hi = 90.0, 990.0 - L                                              # there and back inside the safe width: both blocks whole on screen the whole clip
        u = (self.spin0 / (2 * math.pi) + self.flip * i / self.turn) % 1.0; xl = lo + (hi - lo) * (1 - abs(2 * u - 1))
        cov = np.clip(np.minimum(cols + 1, xl + L) - np.maximum(cols, xl), 0, 1)[None, :, None]
        for yc, colr in ((CY - 95, (20, 30, 165)), (CY + 95, (250, 235, 40))):
            r0, r1 = int(yc - fh / 2), int(yc + fh / 2)
            img[r0:r1] = img[r0:r1] * (1 - cov) + np.array(colr, np.float32)[None, None, :] * cov

    def _pinna(self, img, i, P):
        """Pinna-Brelstaff: rings of squares, each with two black and two white sides, the two rings with the black corner
        on opposite sides. Only the scale changes (every square moves straight out and back in), yet the rings seem to
        counter-rotate. During the cue one square per ring is marked red, with its radius drawn faintly."""
        img[:] = 128; sc = 1 + 0.16 * math.sin(2 * math.pi * i / self.turn); cue = self.cue(i)
        for ring, (R, side, pol) in enumerate(((250.0, 40.0, 1), (415.0, 50.0, -1))):
            N = int(2 * math.pi * R / (side * 1.6)); h = sc * side / 2; th_w = max(2, int(round(sc * 6)))
            for j in range(N):
                th = 2 * math.pi * j / N + ring * 0.13; u = np.array((math.cos(th), math.sin(th))); tv = np.array((-u[1], u[0]))
                c = np.array((CX, CY)) + sc * R * u; q = lambda a, b_: c + h * (a * u + b_ * tv)
                edges = [((1, -1), (1, 1), 0), ((-1, -1), (-1, 1), 255), ((-1, pol), (1, pol), 0), ((-1, -pol), (1, -pol), 255)]
                for (a0, b0), (a1, b1), col in edges:
                    cv2.line(img, P(*q(a0, b0)), P(*q(a1, b1)), (col, col, col), th_w, cv2.LINE_AA, 4)
                if cue > 0.02 and j == self.mark % N:
                    red = np.array((128, 128, 128), np.float32) * (1 - cue) + np.array((235, 40, 50), np.float32) * cue
                    cv2.line(img, P(*(np.array((CX, CY)) + 120 * u)), P(*(np.array((CX, CY)) + 540 * u)), tuple(float(v) for v in 128 + (np.array((200, 60, 60)) - 128) * cue * 0.5), 2, cv2.LINE_AA, 4)
                    cv2.circle(img, P(*c), int(h * 0.62 * 16), tuple(float(v) for v in red), -1, cv2.LINE_AA, 4)
        cv2.circle(img, P(CX, CY), 13 * 16, (255, 255, 255), -1, cv2.LINE_AA, 4); cv2.circle(img, P(CX, CY), 8 * 16, (20, 20, 20), -1, cv2.LINE_AA, 4)

    def _binding(self, img, i, P):
        """Motion binding (Lorenceau & Shiffrar): a square on its corner goes round in a small circle. Its corners are under
        four covers: drawn in the page's black, the four sides seem to slide in pairs; drawn grey, the square is seen
        going round; taken away, it is plainly a square. The lines move the same way the whole time."""
        D, r, hc = 360.0, 55.0, 100; a_, b_, c_ = self.marks; ramp = lambda x: float(np.clip(x / (0.4 * FPS), 0, 1))
        om = self.spin0 + self.flip * 2 * math.pi * i / self.turn; ox, oy = r * math.cos(om), r * math.sin(om)
        V = [(CX, CY - D), (CX + D, CY), (CX, CY + D), (CX - D, CY)]
        for j in range(4):
            (x0, y0), (x1, y1) = V[j], V[(j + 1) % 4]
            cv2.line(img, P(x0 + ox, y0 + oy), P(x1 + ox, y1 + oy), tuple(float(v) for v in self.pal[0]), 16, cv2.LINE_AA, 4)
        if i < a_: vis, al = 0.0, 1.0
        elif i < b_: vis, al = ramp(i - a_), 1.0
        elif i < c_: vis, al = 1.0, 1 - ramp(i - b_)
        else: vis, al = 0.0, ramp(i - c_)
        if al > 0:
            col = np.array((72, 72, 82), np.float32) * vis
            for vx, vy in V:
                x0, y0 = int(vx) - hc, int(vy) - hc
                img[y0:y0 + 2 * hc, x0:x0 + 2 * hc] = img[y0:y0 + 2 * hc, x0:x0 + 2 * hc] * (1 - al) + col * al

    def frame(self, i):
        """The last 9 frames fade into frame 0 (as stare_video.py does): a clean loop on an account whose viewers replay."""
        tail = 9; o = self.draw(i, top=i < self.n - tail - 4)      # the last line clears just before the fade, so two lines never cross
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
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames', round(self.n / self.turn, 2), 'turns', 'marks', self.marks); return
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
        rec = K.record()
        if self.kind == 'walker':                                              # studio/linebank.py reads plan.question back: no pair twice in 60 days
            rec['plan'] = dict(question=self.pair, flipto=self.flipto, seconds=round(self.n / FPS, 2), flip_at=round(self.marks[0] / FPS, 2),
                               second_flip_at=round(self.marks[1] / FPS, 2) if self.flipto == 'both' else None, closer_at=round(self.marks[2] / FPS, 2))
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'], rec.get('plan', ''))


_credit.attach(Video, 'illusion')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
