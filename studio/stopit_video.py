#!/usr/bin/env python3
"""Can you stop this? A reflex game to a song: pause the video when the flying thing is inside the red line.

    python studio/stopit_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/stopit_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

A street drawn here from boxes (no game footage, no photos): a low-poly car, a bollard, a crate or a traffic cone is
thrown up off the road on a beat, tumbling, and passes through a hand-drawn red outline exactly once, on a later beat.
Then the next throw. People replay it to land the pause, which is the point. Nothing on screen asks for a comment.
Everything is drawn in numpy/OpenCV (no Blender), so it runs anywhere the other renderers run.
2026-12-21 (review: 1,242 median as trials, n=6, but five of every six the same cone, crate or bollard on one street): 22
things to hit, five `world`s to drive through (town, desert, neon, snow, moon), and `mode`: `loop` is the one throw
repeated, `three` throws a different thing each time round, spinning faster and smaller in the line each try, so there
is a next one to wait for. Each thing is a silhouette you would know from its outline alone, since the outline is up first.
Knobs (studio/knobs.py): thing (what we hit first), world, mode, sky, ask (the line under the title), duo (the network's two drawn
characters, studio/duo.py, as box people on the kerb just past the thing, watching it go: who stands nearer, or none).
"""
import json, math, os, random, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K
import credit as _credit
import polish as _polish
import duo as _duo

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
F = 1150.0                    # focal length in pixels
CAM = np.array([0.0, 1.7, 0.0])
HY = H * 0.60                 # horizon on screen
THINGS = ['car', 'bollard', 'crate', 'cone', 'duck', 'donut', 'snowman', 'pumpkin', 'gift', 'fridge', 'tv', 'sofa', 'hydrant', 'toilet', 'piano',
          'cactus', 'rocket', 'mushroom', 'chair', 'umbrella', 'dumbbell', 'cake', 'plane']
WEIGHTS = [0, 2, 2, 2] + [3] * 19
WORLDS = {      # ground, verge, road, kerb line, dashes, the buildings' colours (None: no town), haze at the horizon, sky (None: the `sky` knob's)
    'town': dict(land=(110, 150, 95), verge=(175, 172, 165), road=(92, 92, 96), line=(225, 225, 220), dash=(235, 190, 40), hues=[(205, 90, 70), (70, 110, 190), (225, 215, 195), (150, 160, 170), (190, 150, 110), (95, 140, 120)], glass=(60, 70, 85), sky=None),
    'desert': dict(land=(214, 160, 98), verge=(200, 142, 84), road=(98, 86, 84), line=(236, 222, 196), dash=(245, 206, 80), hues=None, prop='desert', sky=((70, 130, 205), (252, 206, 150))),
    'neon': dict(land=(20, 16, 40), verge=(46, 34, 78), road=(30, 26, 48), line=(255, 70, 190), dash=(80, 236, 255), hues=[(44, 30, 84), (28, 38, 92), (62, 26, 80), (30, 24, 62)], glass=(255, 206, 96), glass2=(90, 230, 255), sky=((12, 8, 36), (150, 44, 130))),
    'snow': dict(land=(232, 240, 250), verge=(246, 250, 255), road=(120, 130, 146), line=(250, 252, 255), dash=(210, 70, 64), hues=[(176, 74, 62), (84, 112, 140), (196, 158, 96), (98, 126, 98)], glass=(255, 222, 140), cap=(250, 252, 255), sky=((110, 150, 205), (236, 226, 232))),
    'moon': dict(land=(150, 150, 156), verge=(166, 166, 172), road=(118, 118, 126), line=(210, 212, 220), dash=(255, 214, 90), hues=None, prop='moon', sky=((3, 4, 12), (22, 24, 44))),
}
SKIES = {'noon': ((96, 160, 235), (190, 225, 250)), 'golden': ((120, 150, 220), (255, 205, 150)), 'overcast': ((150, 165, 180), (215, 220, 225))}
ASKS = {'stop': 'stop it inside the red line', 'pause': 'pause when it fits the line', 'timing': 'one frame. good luck'}
CARPAL = [(200, 40, 40), (40, 90, 200), (235, 235, 235), (30, 30, 35), (240, 180, 30), (60, 150, 90)]
SUN = np.array([0.45, 0.8, -0.4]); SUN /= np.linalg.norm(SUN)


def font(name, size):
    p = os.path.join(REPO, 'fonts', name)
    return ImageFont.truetype(p, size) if os.path.exists(p) else ImageFont.load_default()


def proj(p, cz=0.0):
    """world (x across, y up, z down the street) -> screen, for the camera cz metres down the street"""
    q = p - (CAM + np.array([0.0, 0.0, cz])); z = np.maximum(q[..., 2], 0.2)
    return np.stack([W / 2 + F * q[..., 0] / z, HY - F * q[..., 1] / z], -1)


def boxq(lo, hi, col):
    """the six faces of an axis box, as (4 corners, colour)"""
    (a, b, c), (d, e, f) = lo, hi
    v = np.array([[a, b, c], [d, b, c], [d, e, c], [a, e, c], [a, b, f], [d, b, f], [d, e, f], [a, e, f]], float)
    idx = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5)]
    return [(v[list(i)], col) for i in idx]


def prism(r0, r1, y0, y1, n, col, stripes=None):
    """a many-sided upright prism (a cylinder or a cone if r1 is small), centred on the origin"""
    out = []
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        segs = stripes or [(y0, y1, col)]
        for s0, s1, c in segs:
            t0, t1 = (s0 - y0) / (y1 - y0), (s1 - y0) / (y1 - y0)
            ra, rb = r0 + (r1 - r0) * t0, r0 + (r1 - r0) * t1
            out.append((np.array([[ra * math.cos(a0), s0, ra * math.sin(a0)], [ra * math.cos(a1), s0, ra * math.sin(a1)],
                                  [rb * math.cos(a1), s1, rb * math.sin(a1)], [rb * math.cos(a0), s1, rb * math.sin(a0)]])[::-1], c))   # wound outwards (until 2026-12-21 inwards: the far wall was drawn)
    top = np.array([[r1 * math.cos(2 * math.pi * k / n), y1, r1 * math.sin(2 * math.pi * k / n)] for k in range(n)])
    out.append((top[::-1], (segs[-1][2] if stripes else col)))
    return out


def thing(kind, rng):
    """a low-poly object of our own, centred near its middle, about 1-4 m across"""
    if kind == 'car':
        c = CARPAL[rng.integers(len(CARPAL))]; glass = (120, 160, 190); tyre = (30, 30, 34); under = (55, 55, 60)
        q = boxq((-0.9, -0.3, -2.0), (0.9, 0.25, 2.0), c)                                       # body
        q += boxq((-0.74, 0.25, -0.85), (0.74, 0.68, 0.85), glass)                              # windows all round
        q += boxq((-0.76, 0.68, -0.9), (0.76, 0.76, 0.9), c)                                    # roof
        q += boxq((-0.86, -0.42, -1.85), (0.86, -0.3, 1.85), under)                             # floor pan
        q += boxq((-0.7, 0.0, 1.99), (-0.35, 0.12, 2.02), (250, 245, 210)) + boxq((0.35, 0.0, 1.99), (0.7, 0.12, 2.02), (250, 245, 210))   # headlights
        q += boxq((-0.7, 0.0, -2.02), (-0.4, 0.1, -1.99), (200, 30, 30)) + boxq((0.4, 0.0, -2.02), (0.7, 0.1, -1.99), (200, 30, 30))      # tail lights
        for sx in (-1, 1):
            for sz in (-1.3, 1.3):
                w = prism(0.36, 0.36, -0.13, 0.13, 10, tyre)
                rot = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float)        # lay the wheel on its side
                q += [((v @ rot.T) + np.array([0.78 * sx, -0.4, sz]), col) for v, col in w]
        return q
    if kind == 'bollard':
        st = [(-0.6, 0.2, (150, 150, 155)), (0.2, 0.32, (210, 40, 40)), (0.32, 0.42, (150, 150, 155)), (0.42, 0.54, (210, 40, 40)), (0.54, 0.6, (150, 150, 155))]
        return [(v * 1.5, col) for v, col in prism(0.18, 0.16, -0.6, 0.6, 12, (150, 150, 155), stripes=st)]
    if kind == 'cone':
        st = [(-0.5, -0.1, (245, 110, 20)), (-0.1, 0.1, (240, 240, 240)), (0.1, 0.5, (245, 110, 20))]
        return [(v * 2.0, col) for v, col in prism(0.34, 0.05, -0.5, 0.5, 10, (245, 110, 20), stripes=st)] + boxq((-0.7, -1.08, -0.7), (0.7, -1.0, 0.7), (245, 110, 20))
    if kind != 'crate': return more(kind)
    c = (176, 128, 70)
    return boxq((-0.8, -0.8, -0.8), (0.8, 0.8, 0.8), c) + boxq((-0.82, -0.1, -0.82), (0.82, 0.1, 0.82), (140, 98, 52))


def blob(r, col, at=(0, 0, 0), sy=1.0, n=10, m=6, band=None):
    """a low-poly ball (sy squashes it), optionally striped: band(k) -> colour of its k-th slice round"""
    out = []; at = np.array(at, float); P = lambda i, j: np.array([r * math.sin(math.pi * j / m) * math.cos(2 * math.pi * i / n), r * sy * math.cos(math.pi * j / m), r * math.sin(math.pi * j / m) * math.sin(2 * math.pi * i / n)]) + at
    for i in range(n):
        for j in range(m): out.append((np.array([P(i, j), P(i + 1, j), P(i + 1, j + 1), P(i, j + 1)]) if 0 < j < m - 1 else np.array([P(i, j), P(i + 1, j + 1), P(i, j + 1)] if j == 0 else [P(i, j), P(i + 1, j), P(i, j + 1)]), band(i) if band else col))
    return out


def tube(r0, r1, y0, y1, col, at=(0, 0, 0), n=10):
    """prism() moved to `at`, with its underside closed"""
    q = prism(r0, r1, y0, y1, n, col) + [(np.array([[r0 * math.cos(2 * math.pi * k / n), y0, r0 * math.sin(2 * math.pi * k / n)] for k in range(n)]), col)]
    return [(v + np.array(at, float), c) for v, c in q]


def lay(q, R): return [(v @ np.array(R, float).T, c) for v, c in q]


FLAT = [[0, -1, 0], [1, 0, 0], [0, 0, 1]]                                    # an upright prism laid along x


def more(kind):
    """The things added 2026-12-21, our own low-poly shapes, each centred near its middle, about 1.5-2 m tall."""
    B = lambda x0, y0, z0, x1, y1, z1, c: boxq((x0, y0, z0), (x1, y1, z1), c); W_, K_ = (240, 240, 236), (34, 34, 40)
    if kind == 'duck': return blob(0.72, (255, 208, 40), (0, -0.35, 0), 0.72) + blob(0.44, (255, 214, 56), (0, 0.42, -0.42)) + B(-0.2, 0.26, -1.12, 0.2, 0.42, -0.78, (245, 120, 30)) + B(-0.3, 0.5, -0.84, -0.16, 0.64, -0.72, K_) + B(0.16, 0.5, -0.84, 0.3, 0.64, -0.72, K_) + B(-0.2, -0.3, 0.6, 0.2, 0.2, 1.0, (250, 190, 30))
    if kind == 'donut':
        out = []; n, m = 14, 7; P = lambda i, j: np.array([(0.68 + 0.34 * math.cos(2 * math.pi * j / m)) * math.cos(2 * math.pi * i / n), (0.68 + 0.34 * math.cos(2 * math.pi * j / m)) * math.sin(2 * math.pi * i / n), -0.34 * math.sin(2 * math.pi * j / m)])
        for i in range(n):
            for j in range(m): out.append((np.array([P(i, j), P(i, j + 1), P(i + 1, j + 1), P(i + 1, j)]), ((255, 120, 180) if (i * 3 + j) % 4 else (120, 220, 255)) if j < 3 else (214, 150, 86)))
        return out
    if kind == 'snowman': return blob(0.62, (248, 250, 255), (0, -0.62, 0)) + blob(0.45, (248, 250, 255), (0, 0.2, 0)) + blob(0.32, (248, 250, 255), (0, 0.8, 0)) + tube(0.42, 0.42, 1.02, 1.08, K_) + tube(0.27, 0.27, 1.08, 1.45, K_) + B(-0.06, 0.74, -0.68, 0.06, 0.86, -0.3, (245, 130, 40)) + B(-0.46, 0.46, -0.46, 0.46, 0.58, 0.46, (214, 44, 50))
    if kind == 'pumpkin': return blob(0.85, 0, (0, 0, 0), 0.8, 12, 6, lambda i: (240, 128, 30) if i % 2 else (216, 104, 20)) + tube(0.12, 0.08, 0.62, 1.0, (70, 120, 50), n=6)
    if kind == 'gift': return B(-0.75, -0.75, -0.75, 0.75, 0.5, 0.75, (206, 40, 52)) + B(-0.82, 0.5, -0.82, 0.82, 0.74, 0.82, (226, 56, 66)) + B(-0.13, -0.76, -0.84, 0.13, 0.76, 0.84, (250, 226, 150)) + B(-0.84, -0.76, -0.13, 0.84, 0.76, 0.13, (250, 226, 150)) + B(-0.5, 0.74, -0.12, -0.06, 1.05, 0.12, (250, 226, 150)) + B(0.06, 0.74, -0.12, 0.5, 1.05, 0.12, (250, 226, 150))
    if kind == 'fridge': return B(-0.55, -1.1, -0.5, 0.55, 1.1, 0.5, (226, 232, 236)) + B(-0.56, 0.28, -0.53, 0.56, 0.34, 0.53, (120, 130, 138)) + B(0.34, 0.45, -0.62, 0.42, 0.95, -0.5, (90, 98, 106)) + B(0.34, -0.5, -0.62, 0.42, 0.18, -0.5, (90, 98, 106))
    if kind == 'tv': return B(-0.85, -0.6, -0.45, 0.85, 0.65, 0.5, (122, 78, 48)) + B(-0.72, -0.46, -0.6, 0.38, 0.52, -0.44, (120, 220, 230)) + B(0.48, 0.1, -0.6, 0.72, 0.36, -0.44, W_) + B(0.48, -0.3, -0.6, 0.72, -0.04, -0.44, W_) + B(-0.5, 0.65, -0.03, -0.42, 1.25, 0.03, K_) + B(0.2, 0.65, -0.03, 0.28, 1.25, 0.03, K_) + B(-0.7, -0.85, -0.3, -0.56, -0.6, 0.3, K_) + B(0.56, -0.85, -0.3, 0.7, -0.6, 0.3, K_)
    if kind == 'sofa': c, e = (60, 150, 150), (48, 126, 128); return B(-1.2, -0.45, -0.5, 1.2, 0.0, 0.5, c) + B(-1.2, 0.0, 0.2, 1.2, 0.75, 0.55, e) + B(-1.4, -0.45, -0.55, -1.05, 0.35, 0.55, e) + B(1.05, -0.45, -0.55, 1.4, 0.35, 0.55, e) + B(-1.0, 0.0, -0.45, -0.03, 0.14, 0.2, (80, 176, 174)) + B(0.03, 0.0, -0.45, 1.0, 0.14, 0.2, (80, 176, 174))
    if kind == 'hydrant': c = (220, 48, 40); return tube(0.42, 0.42, -0.95, -0.78, c) + tube(0.3, 0.3, -0.78, 0.45, c) + tube(0.4, 0.4, 0.45, 0.56, (190, 36, 32)) + blob(0.3, c, (0, 0.56, 0)) + tube(0.08, 0.08, 0.8, 1.0, (240, 200, 60), n=6) + lay(tube(0.17, 0.17, -0.62, 0.62, (240, 200, 60), n=8), FLAT)
    if kind == 'toilet': c = (244, 247, 250); return B(-0.5, -0.05, 0.35, 0.5, 0.95, 0.75, c) + B(-0.56, 0.95, 0.3, 0.56, 1.06, 0.8, (214, 222, 230)) + tube(0.28, 0.34, -0.85, -0.45, c) + tube(0.34, 0.52, -0.45, -0.05, c) + tube(0.56, 0.56, -0.05, 0.05, (206, 216, 226)) + [(np.array([[0.36 * math.cos(-2 * math.pi * k / 10), 0.06, 0.36 * math.sin(-2 * math.pi * k / 10)] for k in range(10)])[::-1], (110, 190, 226)), ]
    if kind == 'piano': return B(-1.1, -0.9, 0.0, 1.1, 0.9, 0.55, (52, 36, 32)) + B(-1.1, -0.2, -0.55, 1.1, -0.05, 0.0, (52, 36, 32)) + B(-1.02, -0.05, -0.5, 1.02, 0.02, -0.02, W_) + [q for k in range(9) if k % 7 not in (2, 6) for q in B(-0.92 + k * 0.21, 0.02, -0.3, -0.81 + k * 0.21, 0.08, -0.02, K_)] + B(-1.05, -0.9, -0.5, -0.92, -0.2, -0.37, (52, 36, 32)) + B(0.92, -0.9, -0.5, 1.05, -0.2, -0.37, (52, 36, 32))
    if kind == 'cactus': c, e = (66, 150, 84), (54, 128, 72); return tube(0.28, 0.26, -1.1, 1.1, c, n=8) + B(-0.82, -0.12, -0.16, -0.2, 0.14, 0.16, e) + tube(0.17, 0.16, 0.0, 0.7, c, (-0.72, 0, 0), 7) + B(0.2, -0.42, -0.16, 0.8, -0.16, 0.16, e) + tube(0.17, 0.16, -0.3, 0.42, c, (0.7, 0, 0), 7)
    if kind == 'rocket': return tube(0.36, 0.36, -0.8, 0.5, W_) + tube(0.36, 0.03, 0.5, 1.25, (224, 52, 48)) + tube(0.2, 0.28, -1.0, -0.8, (90, 96, 106)) + B(-0.8, -0.9, -0.05, -0.3, -0.3, 0.05, (224, 52, 48)) + B(0.3, -0.9, -0.05, 0.8, -0.3, 0.05, (224, 52, 48)) + B(-0.17, 0.05, -0.42, 0.17, 0.36, -0.3, (90, 190, 240))
    if kind == 'mushroom': return tube(0.3, 0.26, -0.9, 0.1, (244, 230, 204)) + [(v, (226, 48, 44) if (k // 3) % 4 else (250, 246, 240)) for k, (v, _) in enumerate(blob(0.95, 0, (0, 0.1, 0), 0.72, 12, 6)) if v[:, 1].min() > 0.05] + [(np.array([[0.95 * math.cos(2 * math.pi * k / 12), 0.1, 0.95 * math.sin(2 * math.pi * k / 12)] for k in range(12)]), (226, 200, 170))]
    if kind == 'chair': c = (216, 150, 70); return B(-0.5, -0.1, -0.5, 0.5, 0.04, 0.5, c) + B(-0.5, 0.04, 0.38, -0.36, 1.05, 0.5, c) + B(0.36, 0.04, 0.38, 0.5, 1.05, 0.5, c) + B(-0.36, 0.72, 0.4, 0.36, 0.98, 0.48, c) + B(-0.36, 0.34, 0.4, 0.36, 0.5, 0.48, c) + [q for x in (-0.5, 0.36) for z in (-0.5, 0.36) for q in B(x, -0.95, z, x + 0.14, -0.1, z + 0.14, (190, 126, 54))]
    if kind == 'umbrella': return [(np.array([[0, 0.95, 0], [1.05 * math.cos(2 * math.pi * k / 8), 0.35, 1.05 * math.sin(2 * math.pi * k / 8)], [1.05 * math.cos(2 * math.pi * (k + 1) / 8), 0.35, 1.05 * math.sin(2 * math.pi * (k + 1) / 8)]]), ((230, 60, 80), (250, 240, 226))[k % 2]) for k in range(8)] + [(np.array([[0.02, 0.8, 0], [1.03 * math.cos(-2 * math.pi * k / 8), 0.34, 1.03 * math.sin(-2 * math.pi * k / 8)], [1.03 * math.cos(-2 * math.pi * (k + 1) / 8), 0.34, 1.03 * math.sin(-2 * math.pi * (k + 1) / 8)]]), (150, 40, 58)) for k in range(8)] + B(-0.05, -1.0, -0.05, 0.05, 0.9, 0.05, (110, 74, 50)) + B(-0.05, -1.1, -0.05, 0.32, -1.0, 0.05, (110, 74, 50))
    if kind == 'dumbbell': return lay(tube(0.12, 0.12, -0.8, 0.8, (170, 176, 184)) + tube(0.6, 0.6, 0.62, 0.88, K_, n=8) + tube(0.44, 0.44, 0.88, 1.08, (214, 54, 50), n=8) + tube(0.6, 0.6, -0.88, -0.62, K_, n=8) + tube(0.44, 0.44, -1.08, -0.88, (214, 54, 50), n=8), FLAT)
    if kind == 'cake': return tube(0.95, 0.95, -0.8, -0.2, (250, 236, 214), n=14) + tube(0.98, 0.98, -0.24, -0.12, (255, 130, 170), n=14) + tube(0.62, 0.62, -0.12, 0.4, (255, 214, 226), n=12) + tube(0.65, 0.65, 0.38, 0.48, (255, 130, 170), n=12) + B(-0.06, 0.48, -0.06, 0.06, 0.95, 0.06, (90, 190, 240)) + B(-0.07, 0.97, -0.07, 0.07, 1.16, 0.07, (255, 180, 40))
    t = lay(tube(0.24, 0.24, -0.9, 0.7, W_) + tube(0.24, 0.04, 0.7, 1.15, (224, 52, 48)), [[1, 0, 0], [0, 0, 1], [0, -1, 0]])                        # plane
    return t + B(-1.35, -0.05, -0.3, 1.35, 0.05, 0.25, (60, 130, 220)) + B(-0.55, -0.02, 0.66, 0.55, 0.06, 0.95, (60, 130, 220)) + B(-0.05, 0.05, 0.6, 0.05, 0.62, 0.95, (224, 52, 48))


def rot(ax, ay, az):
    cx, sx, cy, sy, cz, sz = math.cos(ax), math.sin(ax), math.cos(ay), math.sin(ay), math.cos(az), math.sin(az)
    return (np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
            @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]))


class Video:
    """One thing, one loop. The camera drives down the street; the thing stands on the road ahead; on a beat we hit
    it and it flips up into the air ahead of us, tumbling, crosses its own traced outline exactly once (on a later
    beat), and leaves over the top of the picture. The street repeats every loop, so the clip runs seamlessly."""
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1
        r = random.Random(seed); self.rng = np.random.default_rng(seed)
        self.kind = K.pick('thing', THINGS, r, weights=WEIGHTS)
        self.sky = K.pick('sky', sorted(SKIES), r, weights=[2, 3, 1])
        self.ask = K.pick('ask', sorted(ASKS), r)
        self.duo = K.pick('duo', _duo.PICK, random.Random(seed * 7919 + 19), weights=_duo.ODDS)   # its own dice: the other knobs come out as before
        rw = random.Random(seed * 6007 + 3); self.world = K.pick('world', list(WORLDS), rw, weights=[2, 1, 2, 2, 1]); self.mode = K.pick('mode', ['loop', 'three'], rw)   # their own dice too
        self.Wd = WORLDS[self.world]
        bars = 2                                                             # one loop: two bars (a 3-5 second clip that repeats)
        a = audio.load(self.slug, t0, t1); self.n = n = a['n']; self.spb = a['spb']
        self.kick = audio.hits(a['kicks'], n, 7.0)
        beat = self.spb * FPS
        reps = max(1, int(round(n / (4 * bars * beat)))); self.cyc = n // reps; self.n = n = self.cyc * reps   # whole loops, a few frames trimmed
        self.speed = 14.0                                                    # metres a second down the street
        self.P = self.speed * self.cyc / FPS                                 # the street repeats every P metres
        nb = self.cyc / beat                                                 # beats in a loop
        self.jl = int(round(beat * max(1, round(nb * 0.25))))                            # hit on a beat a quarter of the way in
        self.jh = int(round(self.jl + beat * max(1, round(nb * 0.35))))                  # crosses the line on a beat further on
        self.lead = max(0, self.jl - int(round(beat)))                                   # frame 0 is one beat before the hit (2026-12-27): the thing is near and it flies within a second, not after two
        kinds = [self.kind]
        if self.mode == 'three' and reps >= 2: kinds += rw.sample([k for k in THINGS if k not in ('car', self.kind)], reps - 1)
        else: self.mode = 'loop'
        self.throws = []
        for q, kind in enumerate(kinds): self.aim(kind, 1.0 + 0.45 * q); self.throws.append({k: getattr(self, k) for k in self.THROW})
        self.use(0)
        self.street_layout(seed)
        # the duo: two box people at the road's edge a dozen metres past the thing, on the side it does not fly to, facing
        # us (the picture is narrow: on the pavement they would be out of it before we reach the thing)
        side = -1.0 if self.vx > 0 else 1.0; pz = self.p0[2] + 12.0
        self.people = [([q for lo, hi, col in _duo.box_person(kind, 2.25) for q in boxq(lo, hi, col)], np.array([side * (3.7 + 0.95 * k), 0.0, pz + 0.7 * k]))
                       for k, kind in enumerate(_duo.kinds(self.duo))]
        song = json.load(open(os.path.join(song_dir, 'song.json')))
        self.credit = '♪ %s — %s' % (song.get('title', self.slug).lower(), song.get('artist', 'Close Quarters').lower())
        self.f_title, self.f_sub = font('Anton-Regular.ttf', 118), font('Montserrat-ExtraBold.ttf', 40)
        sans = next((p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',) if os.path.exists(p)), None)
        self.f_small = ImageFont.truetype(sans, 28) if sans else font('Poppins-Bold.ttf', 26)

    THROW = ('kind', 'mesh', 'p0', 'vx', 'vy', 'Dz', 'T', 'wz', 'spin', 'a0', 'loop')

    def use(self, q):
        """Make the q-th throw the one pose(), silhouette() and draw_thing() work on."""
        for k, v in self.throws[q % len(self.throws)].items(): setattr(self, k, v)

    def aim(self, kind, tough):
        """One throw of `kind`: in frame, clear of the title when it crosses its line, and gone before the loop ends. `tough` spins it faster."""
        self.kind = kind; self.mesh = thing(kind, self.rng); lift = {'car': 0.75, 'bollard': 0.9, 'cone': 1.1, 'crate': 0.85}.get(kind) or -min(v[:, 1].min() for v, _ in self.mesh) + 0.02
        tl = self.jl / FPS; tau = (self.jh - self.jl) / FPS; self.g = -9.8 * 0.35                              # floaty, like the game clips
        self.p0 = np.array([0.0, lift, self.speed * tl + 2.6])                                                # we reach it on the hit beat
        for _ in range(3000):
            self.vx = self.rng.uniform(-1.5, 1.5); self.p0[0] = self.rng.uniform(-1.2, 1.2)
            self.Dz, self.T, self.wz = self.rng.uniform(6, 22), self.rng.uniform(0.3, 0.8), self.rng.uniform(2.0, 10.0)
            self.vy = -self.g * tau + self.rng.uniform(0.5, 4.5)
            self.spin = self.rng.uniform(-1, 1, 3) * np.array([2.6, 1.6, 2.6]) * tough; self.a0 = np.zeros(3)
            ph, _R = self.pose(self.jh)
            if ph[2] - self.speed * self.jh / FPS < 4.0 or not self.gone(): continue
            self.loop = self.silhouette(self.jh); lo, hi = self.loop.min(0), self.loop.max(0)
            if lo[1] > 470 and hi[1] < HY - 20 and lo[0] > 50 and hi[0] < W - 50 and 170 < hi[1] - lo[1] < 700: self.p0 = self.p0.copy(); return
        # no throw crosses its line in frame on this stretch: no video (exit 3, nightly skips it). 2026-11-27: it used to
        # keep the last try, and physics.bounce.lab posted a car with its line drawn as a dot in the corner.
        print('no throw lands its line in frame on this stretch: skipped'); sys.exit(3)

    # ------------------------------------------------------------------ the street
    def street_layout(self, seed):
        r = np.random.default_rng(seed + 1); top, bot = self.Wd['sky'] or SKIES[self.sky]
        yy = np.linspace(0, 1, H)[:, None, None]
        img = (np.array(top, np.float32) * (1 - yy) + np.array(bot, np.float32) * yy) * np.ones((1, W, 1), np.float32)
        cl = np.zeros((H, W), np.float32)
        for _ in range(26):
            cx, cy, rx = r.uniform(-100, W + 100), r.uniform(80, HY - 60), r.uniform(90, 260)
            cv2.ellipse(cl, (int(cx), int(cy)), (int(rx), int(rx * 0.38)), 0, 0, 360, float(r.uniform(0.35, 0.8)), -1)
        cl = cv2.GaussianBlur(cl, (0, 0), 38); img = img * (1 - cl[..., None] * 0.8) + 250 * cl[..., None] * 0.8 if self.world not in ('neon', 'moon') else img
        if self.world in ('neon', 'moon'):                                   # stars, and a big sun or the Earth low over the road
            for _ in range(240): img[int(r.uniform(0, HY - 60)), int(r.uniform(0, W))] = r.uniform(120, 255)
            cx, cy, rr = (W // 2, int(HY - 130), 250) if self.world == 'neon' else (850, 850, 90); disc = np.zeros((H, W), np.float32); cv2.circle(disc, (cx, cy), rr, 1.0, -1, cv2.LINE_AA)
            col = np.array((255, 120, 90) if self.world == 'neon' else (70, 130, 220), np.float32); gg = (1 - yy) * 1.5 if self.world == 'neon' else np.ones_like(yy)
            if self.world == 'neon':
                for q in range(6): disc[cy + 20 + q * 36:cy + 30 + q * 38] = 0
            img = img * (1 - disc[..., None]) + np.clip(col * gg, 0, 255) * disc[..., None]
        if self.Wd['hues'] is None:                                          # mesas or craters' rims along the horizon
            x = np.arange(W); hill = sum(a_ * np.sin(x / b_ + r.uniform(0, 6)) for a_, b_ in ((26, 130), (14, 47), (7, 19))) + 40; hill = np.where(self.world == 'desert', np.round(hill / 34) * 34, hill)
            m = (np.arange(H)[:, None] > HY - np.maximum(hill, 0)[None]) & (np.arange(H)[:, None] < HY + 4); img[m] = np.array(self.Wd['land'], np.float32) * (0.72 if self.world == 'desert' else 0.6)
        self.sky_img = np.ascontiguousarray(np.clip(img, 0, 255).astype(np.uint8))
        self.blocks = []; self.props = []                                    # one period of houses down each side
        if self.Wd['hues'] is None:
            for side in (-1, 1):
                for z in np.arange(1.5, self.P - 1, 3.4): self.props.append((side * r.uniform(6.2, 13), float(z), r.uniform(0.7, 1.7), int(r.integers(3))))
            return
        for side in (-1, 1):
            z = 0.0
            while z < self.P - 3:
                d = min(r.uniform(5, 11), self.P - z); h = r.uniform(5, 16); x0 = 7.6 + r.uniform(0, 1.2); x1 = x0 + r.uniform(5, 9)
                hue = self.Wd['hues'][r.integers(len(self.Wd['hues']))]
                self.blocks.append((side, x0, x1, z, z + d - r.uniform(0.2, 1.5), h, hue)); z += d

    def street(self, cz):
        img = self.sky_img.copy()
        def poly(pts, col):
            pts = np.array(pts, float)
            if (pts[:, 2] - cz < 0.25).all(): return
            pts[:, 2] = np.maximum(pts[:, 2], cz + 0.25)
            cv2.fillPoly(img, [np.round(proj(pts, cz) * 8).astype(np.int32)], col, cv2.LINE_AA, 3)
        Z = cz + 400
        poly([(-60, 0, cz + .3), (60, 0, cz + .3), (60, 0, Z), (-60, 0, Z)], self.Wd['land'])
        poly([(-7, 0, cz + .3), (7, 0, cz + .3), (7, 0, Z), (-7, 0, Z)], self.Wd['verge'])
        poly([(-4.6, 0.01, cz + .3), (4.6, 0.01, cz + .3), (4.6, 0.01, Z), (-4.6, 0.01, Z)], self.Wd['road'])
        for x in (-4.6, 4.6):
            poly([(x - 0.1, 0.02, cz + .3), (x + 0.1, 0.02, cz + .3), (x + 0.1, 0.02, Z), (x - 0.1, 0.02, Z)], self.Wd['line'])
        z = math.floor(cz / 5.5) * 5.5                                       # the dashes move past as we drive
        while z < cz + 160:
            if z + 2.2 > cz + 0.3: poly([(-0.09, 0.02, z), (0.09, 0.02, z), (0.09, 0.02, z + 2.2), (-0.09, 0.02, z + 2.2)], self.Wd['dash'])
            z += 5.5
        k0 = int(math.floor(cz / self.P)); bl = []
        for k in range(k0 - 1, k0 + int(170 / self.P) + 2):
            for side, x0, x1, z0, z1, h, hue in self.blocks:
                a, b = z0 + k * self.P, z1 + k * self.P
                if b > cz + 0.3 and a < cz + 170: bl.append((a, side, x0, x1, a, b, h, hue))
        for _a, side, x0, x1, z0, z1, h, hue in sorted(bl, key=lambda b: -b[0]):
            xi, xo = side * x0, side * x1; lit = 0.82 if side > 0 else 1.0
            poly([(xi, 0, z0), (xi, 0, z1), (xi, h, z1), (xi, h, z0)], tuple(int(c * lit) for c in hue))
            if self.Wd.get('cap'): poly([(xi - side * 0.05, h - 0.5, z0), (xi - side * 0.05, h - 0.5, z1), (xi - side * 0.05, h, z1), (xi - side * 0.05, h, z0)], self.Wd['cap'])
            if z0 > cz + 0.3: poly([(xi, 0, z0), (xo, 0, z0), (xo, h, z0), (xi, h, z0)], tuple(int(c * 0.62) for c in hue))
            for wy in np.arange(1.2, h - 1.0, 2.8):
                for wz in np.arange(z0 + 0.8, z1 - 0.8, 2.1):
                    poly([(xi - side * 0.01, wy, wz), (xi - side * 0.01, wy, wz + 1.0), (xi - side * 0.01, wy + 1.3, wz + 1.0), (xi - side * 0.01, wy + 1.3, wz)], self.Wd['glass'] if (int(wy * 7 + wz * 3) % 5) else self.Wd.get('glass2', self.Wd['glass']))
        for k in range(k0 + int(120 / self.P) + 1, k0 - 1, -1):                # rocks and cacti, the far ones first
            for x, z, sc, sort in sorted(self.props, key=lambda v: -v[1]):
                zz = z + k * self.P
                if not 1.2 < zz - cz < 120: continue
                q = more('cactus') if self.world == 'desert' and sort else blob(0.7, (150, 104, 70) if self.world == 'desert' else (134, 134, 142), sy=0.6, n=6, m=4)
                self.solid(img, [(v * sc + np.array([x, (1.1 if self.world == 'desert' and sort else 0.25) * sc, zz]), c) for v, c in q], cz)
        return img

    def solid(self, img, faces, cz):
        """Flat-shaded faces already in the world, back faces dropped, the far ones first."""
        cam = CAM + np.array([0, 0, cz]); out = []
        for w, col in faces:
            nrm = np.cross(w[1] - w[0], w[2] - w[0]); ln = np.linalg.norm(nrm)
            if ln < 1e-9 or (w[:, 2] - cz < 0.4).any(): continue
            nrm /= ln; cen = w.mean(0)
            if np.dot(nrm, cam - cen) <= 0: continue
            sh = 0.6 + 0.4 * max(0.0, float(np.dot(nrm, SUN))); out.append((np.linalg.norm(cen - cam), w, tuple(int(min(255, c * sh)) for c in col)))
        for _d, w, col in sorted(out, key=lambda f: -f[0]): cv2.fillPoly(img, [np.round(proj(w, cz) * 8).astype(np.int32)], col, cv2.LINE_AA, 3)

    # ------------------------------------------------------------------ the thing
    def pose(self, j):
        """j: frames into the loop. Standing on the road until we hit it; then knocked up and ahead of us, slowed by the
        air so that we catch up and pass under it."""
        if j < self.jl: return self.p0.copy(), rot(*self.a0)
        t = (j - self.jl) / FPS; cz = self.speed * j / FPS
        rel = (self.p0[2] - self.speed * self.jl / FPS) + self.Dz * (1 - math.exp(-t / self.T)) - self.wz * t
        p = np.array([self.p0[0] + self.vx * t, self.p0[1] + self.vy * t + 0.5 * self.g * t * t, cz + rel])
        return p, rot(*(self.a0 + self.spin * t))

    def gone(self):
        """is the thing out of the picture (over the top, or behind us) for the last eighth of the loop? Then the
        loop restarts on an empty street with the next one standing far ahead, and nobody sees the jump."""
        for j in range(int(self.cyc * 0.875), self.cyc):
            cz = self.speed * j / FPS; p, _R = self.pose(j)
            if p[2] - cz > 0.6:
                sx, sy = proj(p, cz)
                if sy > -150 and -300 < sx < W + 300: return False
        return True

    def silhouette(self, j):
        """the outline of the thing exactly as it is on loop frame j, a few pixels outside its edge, as a pen would
        trace it: it fits the line on that frame and on no other."""
        cz = self.speed * j / FPS; m = np.zeros((H, W), np.uint8); p, R = self.pose(j)
        for v, _c in self.mesh:
            w = v @ R.T + p
            if (w[:, 2] - cz < 0.4).any(): continue
            cv2.fillPoly(m, [np.round(proj(w, cz)).astype(np.int32)], 255)
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15)))
        cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not cs: return np.array([[0, 0], [1, 1], [0, 1]], float)
        c = max(cs, key=cv2.contourArea).reshape(-1, 2).astype(np.float64)
        k = max(3, len(c) // 160) | 1
        c = np.stack([np.convolve(np.r_[c[-k:, i], c[:, i], c[:k, i]], np.ones(k) / k, 'same')[k:-k] for i in (0, 1)], 1)
        n = len(c); ph = self.rng.uniform(0, 6, 2); a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        d = c - c.mean(0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        return c + d * (2.0 * np.sin(a * 5 + ph[0]) + 1.2 * np.sin(a * 11 + ph[1]))[:, None]

    def draw_thing(self, img, j, cz):
        p, R = self.pose(j); faces = []; cam = CAM + np.array([0, 0, cz])
        for v, col in self.mesh:
            w = v @ R.T + p; nrm = np.cross(w[1] - w[0], w[2] - w[0]); ln = np.linalg.norm(nrm)
            if ln < 1e-9: continue
            nrm /= ln; cen = w.mean(0)
            if np.dot(nrm, cam - cen) <= 0: continue
            sh = 0.55 + 0.45 * max(0.0, float(np.dot(nrm, SUN)))
            faces.append((np.linalg.norm(w - cam, axis=1).max() * 0.5 + np.linalg.norm(cen - cam) * 0.5, w, tuple(int(min(255, c * sh)) for c in col)))
        if p[2] - cz > 1.2:                                                  # its shadow on the road, smaller the higher it is
            sp = proj(np.array([p[0], 0.02, p[2]]), cz); r = 900 / max(p[2] - cz, 1) / (1 + 0.25 * max(0, p[1] - 0.6))
            sh = img.copy(); cv2.ellipse(sh, (int(sp[0]), int(sp[1])), (int(r * 1.4), int(r * 0.35)), 0, 0, 360, (40, 40, 45), -1, cv2.LINE_AA)
            cv2.addWeighted(sh, 0.35, img, 0.65, 0, img)
        for _d, w, col in sorted(faces, key=lambda f: -f[0]):
            if (w[:, 2] - cz < 0.4).any(): continue
            pts = np.round(proj(w, cz) * 8).astype(np.int32)
            cv2.fillPoly(img, [pts], col, cv2.LINE_AA, 3); cv2.polylines(img, [pts], True, tuple(int(c * 0.7) for c in col), 1, cv2.LINE_AA, 3)

    def draw_people(self, img, j, cz):
        """The duo on the kerb, once every street period, flat-shaded like the thing; they hop when it is hit."""
        cam = CAM + np.array([0, 0, cz]); u = (j - self.jl) / (0.45 * FPS); hop = 0.42 * 4 * u * (1 - u) if 0 < u < 1 else 0.0
        for n, (mesh, at) in enumerate(self.people):
            for per in (1, 0):                                                # the far copy first
                o = at + np.array([0.0, hop * (1.0 if n == 0 else 0.75), (math.floor(cz / self.P) + per) * self.P])
                if o[2] - cz < 1.0: o = o + np.array([0.0, 0.0, self.P])      # passed: the next one down the street
                if o[2] - cz > 150: continue
                sp = proj(np.array([o[0], 0.02, o[2]]), cz); rr = 420 / max(o[2] - cz, 1)
                sh = img.copy(); cv2.ellipse(sh, (int(sp[0]), int(sp[1])), (max(1, int(rr)), max(1, int(rr * 0.28))), 0, 0, 360, (40, 40, 45), -1, cv2.LINE_AA)
                cv2.addWeighted(sh, 0.3, img, 0.7, 0, img); faces = []
                for v, col in mesh:
                    w = v + o; nrm = np.cross(w[1] - w[0], w[2] - w[0]); ln = np.linalg.norm(nrm)
                    if ln < 1e-9 or (w[:, 2] - cz < 0.4).any(): continue
                    nrm /= ln; cen = w.mean(0)
                    if np.dot(nrm, cam - cen) <= 0: continue
                    lit = 0.6 + 0.4 * max(0.0, float(np.dot(nrm, SUN)))
                    faces.append((np.linalg.norm(cen - cam), w, tuple(int(min(255, c * lit)) for c in col)))
                for _d, w, col in sorted(faces, key=lambda f: -f[0]):
                    cv2.fillPoly(img, [np.round(proj(w, cz) * 8).astype(np.int32)], col, cv2.LINE_AA, 3)

    def frame(self, i):
        q = i + self.lead; j = q % self.cyc; self.use(q // self.cyc)          # the clip ends where it began: still a seamless loop
        cz = self.speed * j / FPS; k = float(self.kick[min(i, self.n - 1)])
        img = self.street(cz)
        if self.people: self.draw_people(img, j, cz)
        self.draw_thing(img, j, cz)
        loop = np.round(self.loop * 8).astype(np.int32)                       # the line: on the whole time
        ov = img.copy(); cv2.polylines(ov, [loop], True, (245, 25, 32), 9, cv2.LINE_AA, 3); cv2.addWeighted(ov, 0.95, img, 0.05, 0, img)
        if abs(j - self.jl) < 4:                                              # the bump when we hit it
            dy = int(10 * (1 - abs(j - self.jl) / 4))
            if dy: img = np.ascontiguousarray(np.r_[np.repeat(img[:1], dy, 0), img[:-dy]])
        im = Image.fromarray(img); d = ImageDraw.Draw(im)
        title = 'CAN YOU STOP THIS?'; y0 = 250
        tw = d.textlength(title, font=self.f_title)
        lay = Image.new('L', (int(tw) + 40, 170), 0); ImageDraw.Draw(lay).text((20, 10), title, font=self.f_title, fill=255)
        lay = lay.transform(lay.size, Image.AFFINE, (1, 0.18, -14, 0, 1, 0), Image.BICUBIC)
        grad = np.linspace(0, 1, lay.size[1])[:, None]
        rgb = (np.array([150, 240, 40]) * (1 - grad[..., None]) + np.array([255, 235, 40]) * grad[..., None]) * np.ones((1, lay.size[0], 1))
        txt = Image.fromarray(rgb.astype(np.uint8)); x = int((W - lay.size[0]) / 2)
        from PIL import ImageFilter
        im.paste((10, 40, 20), (x, y0), lay.filter(ImageFilter.MaxFilter(9))); im.paste(txt, (x, y0), lay)
        sub = ASKS[self.ask].upper() if self.mode == 'loop' else 'PAUSE IT IN THE LINE  \u00b7  TRY %d OF %d' % (q // self.cyc % len(self.throws) + 1, len(self.throws))
        d.text((W / 2, y0 + 190), sub, font=self.f_sub, fill=(255, 255, 255), anchor='mm', stroke_width=4, stroke_fill=(20, 20, 20))
        d.text((W / 2, H * 0.80), self.credit, font=self.f_small, fill=(245, 245, 245), anchor='mm', stroke_width=2, stroke_fill=(30, 30, 30))
        return np.asarray(im)

    def render(self, out):
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]
            ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((360, 640)) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); print('sheet', out, K.record()['knobs'], self.n, 'frames; loop', self.cyc, 'hit', self.jl, 'line', self.jh); return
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
        fh = open(out[:-4] + '.json', 'w'); json.dump(dict(K.record(), plan=dict(things=[t['kind'] for t in self.throws])), fh); fh.close(); print('done', out, K.record()['knobs'])


Video.frame = _polish.wrap(Video.frame, 'stopit')      # bloom, grain, grade, vignette: studio/polish.py
import opener as _opener
_opener.attach(Video, 'stopit', None)      # the `opener` knob: what moves in the first 1.2 s (studio/opener.py)
_credit.attach(Video, 'stopit')      # the `credit` knob: the song named on screen, small, at the end, both or not (studio/credit.py)

if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
