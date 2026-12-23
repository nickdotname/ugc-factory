"""Paris, made of the same stuff: a place of the band's own video as an empty plate (mvcut.py), its sky cut away so that the
material's own sky, sun, rose window or rings (sets.py) stand behind the arch, and the plate itself painted, leaded, sewn or cut."""
import os, random
import numpy as np, cv2
import lofi_lib as L
from .hand import blur, noise
from .people import Frame, frame as _f
from . import stuff as S, sets as Q
W, H, M = Q.W, Q.H, Q.M
# the middle of the window in the 1280 x 720 plate, how large, where the plate's top lies on the screen
VIEW = dict(arc=(440, 1.72, 420), gra=(706, 1.66, 430), bas=(585, 1.80, 250), pla=(600, 1.72, 470))
# shadows, middle, lights: what the place's own greys lean to
TONE = dict(oil=[('1b2a5a', 'c9784a', 'ffe7b0'), ('2a1648', 'c2417a', 'ffd9a0'), ('0c2350', '3f8a9a', 'fff0b8')], thread=[('272f63', '7f7fb8', 'f7e3c8'), ('4a1730', 'c8687a', 'ffe2c4'), ('123a3a', '5c9a86', 'fff1d0')], clay=[('5a3a6a', 'd98a5a', 'ffeccc'), ('4a2a6a', 'd8757a', 'ffe6c8'), ('7a3f3a', 'f0a04a', 'fff3d6')],
            paper=[('2f2260', 'd9566a', 'ffd98a'), ('18244a', '3492a4', 'd9f2d0'), ('262459', 'c9538f', 'ffd3cf')], glass=[('14246e', 'b0386a', 'ffd98a'), ('0f4a4f', 'd1602a', 'ffe9a8'), ('3a1460', 'c0406a', 'ffe0a0')], wood=[('27325f', '6f8fa8', 'f4e8cc'), ('1f4a4a', 'b0785f', 'f8e2c2'), ('27325f', '7a86b0', 'e8ece0')], neon=[('0a0716', '1c1436', '3a2c60')] * 3)
FAR = dict(oil=(.4, 0), glass=(.4, 0), thread=(.45, 0), clay=(.5, 0), paper=(.45, 0), neon=(.4, 0), wood=(.4, 0))
_P = {}


def plate(place):
    if place not in _P:
        if not os.path.isdir(os.path.join(L.CACHE, 'bandfilm')): _f('bf_', 0)
        a = cv2.cvtColor(cv2.imread(os.path.join(L.CACHE, 'bandfilm', 'plate_%s.webp' % place)), cv2.COLOR_BGR2RGB); _P[place] = a, sky(a, place), regions(a)
    return _P[place]


def sky(a, place):
    """Where the sky is, 0-1."""
    lab = cv2.cvtColor(cv2.bilateralFilter(a, 9, 25, 7).astype(np.float32) / 255, cv2.COLOR_RGB2LAB); l, b = lab[..., 0], lab[..., 2]; g = blur(np.abs(cv2.Laplacian(blur(l, 1), cv2.CV_32F)), 3); Y, X = np.mgrid[0:720, 0:1280]
    if place == 'bas': m = (b < 1.5) & (l < 34) & (Y < 540)
    else: m = (l > dict(arc=58, gra=84, pla=80)[place]) & (g < dict(arc=2.6, gra=2., pla=2.2)[place]) & (Y < dict(arc=500, gra=460, pla=330)[place])
    if place == 'arc': m &= ~((X < 640) & (Y > 60 + (X < 520) * 0) & (X > 120) & (Y > 40) & (b > 3) & (l < 80))
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); n, lb, st, _ = cv2.connectedComponentsWithStats(m); keep = np.zeros(n, bool)
    for i in range(1, n): keep[i] = st[i][4] > (1500 if st[i][1] > 4 else 300)
    m = keep[lb].astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); return blur(m, 1.2)


def regions(a, k=14, small=420):
    """The plate as a few dozen flat shapes, numbered."""
    s = cv2.resize(a, (640, 360), interpolation=cv2.INTER_AREA); s = cv2.pyrMeanShiftFiltering(s, 9, 16); lab = cv2.cvtColor(s.astype(np.float32) / 255, cv2.COLOR_RGB2LAB); Y, X = np.mgrid[0:360, 0:640]; f = np.dstack([lab, X * .035, Y * .06]).reshape(-1, 5).astype(np.float32); cv2.setRNGSeed(3); _, l, _ = cv2.kmeans(f, k, None, (3, 20, .5), 2, cv2.KMEANS_PP_CENTERS); l = cv2.medianBlur(l.reshape(360, 640).astype(np.uint8), 7)
    out = np.zeros((360, 640), np.int32); n = 1
    for z in range(k):
        c, lb, st, _ = cv2.connectedComponentsWithStats((l == z).astype(np.uint8))
        for i in range(1, c):
            if st[i][4] >= small and n < 240: out[lb == i] = n; n += 1
    _, ix = cv2.distanceTransformWithLabels((out == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); lut = np.zeros(ix.max() + 1, np.int32); lut[ix[out > 0]] = out[out > 0]; return lut[ix].astype(np.uint8)


def window(z, place, inter=cv2.INTER_CUBIC, k=None, top=None):
    """The part of a plate (or a map of it) that the screen sees, W + 2M wide and H + 2M high; the ground goes on below."""
    cx, k0, t0 = VIEW[place]; k = k or k0; top = t0 if top is None else top; f = z.shape[1] / 1280.; X = (np.arange(W + 2 * M, dtype=np.float32) - (W / 2 + M - cx * k)) / k; Y = (np.arange(H + 2 * M, dtype=np.float32) - top - M) / k; Y = np.where(Y > 700, 700 - (Y - 700) * .16, Y); X, Y = np.meshgrid(X * f, Y.astype(np.float32) * f); return cv2.remap(z, X, Y, inter, borderMode=cv2.BORDER_REFLECT_101)


def tone(I, mat, pal, k=.5):
    l = I.mean(-1, keepdims=True); lo, hi = np.quantile(l, [.02, .98]); l = np.clip((l - lo) / (hi - lo), 0, 1); a, b, c = (Q.rgb(x) for x in TONE[mat][pal]); g = np.where(l < .5, a + (b - a) * l * 2, b + (c - b) * (l * 2 - 1)); m = I.mean(-1, keepdims=True); J = np.clip((I + (I - m) * .9), 0, 1); J = np.clip((J - lo) / (hi - lo + .05), 0, 1); return J * (1 - k) + g * k


def build(mat, place, r, pal):
    a, s, reg = plate(place)
    if mat == 'real':                                                          # the place itself, an ordinary upright crop of it
        k = (H + 2 * M) / 720.; im = window(a, place, cv2.INTER_CUBIC, k, -M).astype(np.float32) / 255; im = np.clip(im * 1.1 + .02, 0, 1); im = im + .4 * (im - blur(im, 2.5)); return [Q.Piece((np.clip(im, 0, 1), np.ones(im.shape[:2], np.float32)), Q.BACK, .6)]
    back = [p for p in Q.BUILD[mat](r, pal)]; far = [p for p in back if p.depth <= FAR[mat][0]]
    if mat == 'wood': far = [p for i, p in enumerate(far) if i != 2]
    front = [p for p in back if p.depth > 1.2 and not (mat == 'wood' and p.at[1] > 900)] + [p for p in back if mat in ('wood', 'glass') and .65 < p.depth < 1.2 and p.go and p.at[1] < 1335 and p.pic.shape[0] < 400]
    im = np.clip(window(a, place).astype(np.float32) / 255, 0, 1); al = 1 - np.clip(window(s, place, cv2.INTER_LINEAR), 0, 1); top = VIEW[place][2] + M; al[:top] = 0; al[top:top + 6] *= np.linspace(0, 1, 6)[:, None]; kd = cv2.medianBlur(window(reg, place, cv2.INTER_NEAREST), 9); kd = np.where(al > .5, np.maximum(kd, 1), 0).astype(np.uint8)
    im = tone(im, mat, pal, dict(neon=.62, wood=.6, clay=.5).get(mat, .42)).astype(np.float32)
    if mat == 'clay': im = im ** .78
    if mat == 'wood':                                                          # a few flat inks a shape, light and shade, nothing between
        g = im.mean(-1); sm = cv2.bilateralFilter(im, 15, .16, 13); l = blur(sm.mean(-1), 2); q = np.floor(np.clip(l, 0, .999) * 4.5); fl = (q + .55) / 4.5; edge = np.clip((l * 4.5 - q - .5) * 6, -.5, .5); fl = fl + edge * 0; im = np.clip(sm * (fl / np.maximum(l, .06))[..., None], 0, 1)
    h, w = al.shape; f = Frame(cid='', k=0, img=im, a=al.astype(np.float32), kind=kd, bone=np.zeros((h, w), np.uint8), M=[np.array([[1, 0, 0], [0, 1, 0]], float)], size=400., face=None, fine=np.zeros((h, w), np.float32), seed=7)
    if mat == 'oil': o = S.oil(f, 1.15, big=1.15, field=S.flow(f, f.points(8)) if False else grain(im))
    elif mat == 'thread': o = S.thread(f, 1.15, k=.25, field=grain(im) * .5 + .3, long=1.25)
    elif mat == 'glass': o = S.glass(f, 1.35, gap=92, lead=4.4, glow=1.15)
    elif mat == 'clay': o = S.clay(f, 1.25, puff=17, lift=.9)
    elif mat == 'paper': o = S.paper(f, 1.2, steps=2)
    elif mat == 'wood': o = S.wood(f, line=3.4, paper_=tuple(Q.rgb({0: 'f1e4c6', 1: 'f6dcb8', 2: 'dfe6da'}[pal])))
    else:
        c = {0: [(1, .16, .55), (.15, .85, 1), (1, .72, .2), (.55, .3, 1), (.3, 1, .6)], 1: [(1, .35, .15), (1, .15, .75), (.2, .6, 1), (.2, 1, .9), (1, .85, .3)], 2: [(.2, 1, .75), (.6, .3, 1), (1, .25, .45), (.25, .6, 1), (1, .9, .4)]}[pal]; o = S.neon(f, wide=2.5, body=.40, cols=[(0, 0, 0)] + [tuple(np.array(c[i % 5]) * .8) for i in range(255)])
    if mat in ('paper', 'clay', 'thread'): o = Q.shadowed(o, 26)
    return far + [Q.Piece(o, Q.BACK, .6)] + front


def grain(im):
    """Which way the brush goes: along the edges of what is painted."""
    g = im.mean(-1); gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=5), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=5); xx, yy, xy = blur(gx * gx, 9), blur(gy * gy, 9), blur(gx * gy, 9); return (.5 * np.arctan2(2 * xy, xx - yy) + np.pi / 2).astype(np.float32)
