"""The things that fill the ring (studio/ring_video.py): small pictures, drawn here, n x S x S x 4, rgb times alpha. No brand, no known character."""
import math, random
import numpy as np
from PIL import Image, ImageDraw

S = 96; Z = 6
def _new(): im = Image.new('RGBA', (S * Z, S * Z)); return im, ImageDraw.Draw(im)
def _c(d, x, y, r, col, ry=None): ry = ry or r; k = S * Z / 2; d.ellipse([k + (x - r) * k, k + (y - ry) * k, k + (x + r) * k, k + (y + ry) * k], fill=col)
def _out(im): a = np.asarray(im.resize((S, S), Image.LANCZOS)).astype(np.float32); a[..., :3] *= a[..., 3:] / 255; return a


def donuts(r):
    o = []
    for g, dk in (((255, 140, 180), (226, 100, 146)), ((110, 66, 44), (82, 46, 30)), ((250, 244, 232), (222, 208, 186)), ((140, 214, 255), (98, 176, 226)), ((255, 206, 90), (228, 168, 50)), ((190, 150, 255), (150, 108, 222))):
        im, d = _new(); _c(d, 0, 0, .97, (166, 104, 54, 255)); _c(d, 0, 0, .92, (224, 162, 92, 255)); k = S * Z / 2
        P = [(k + k * (.80 + .045 * math.sin(a * 5 + 1) + .03 * math.sin(a * 9)) * math.cos(a), k + k * (.80 + .045 * math.sin(a * 5 + 1) + .03 * math.sin(a * 9)) * math.sin(a)) for a in np.linspace(0, 6.283, 90)]; d.polygon(P, fill=dk + (255,)); P = [(k + (x - k) * .95 - 5, k + (y - k) * .95 - 6) for x, y in P]; d.polygon(P, fill=g + (255,))
        for _ in range(26):
            a, q = r.uniform(0, 6.283), r.uniform(.46, .70); b = r.uniform(0, 3.14); x, y = k + k * q * math.cos(a), k + k * q * math.sin(a); L = .065 * k; d.line([x - L * math.cos(b), y - L * math.sin(b), x + L * math.cos(b), y + L * math.sin(b)], fill=r.choice([(255, 255, 255), (255, 90, 90), (90, 220, 140), (80, 150, 255), (255, 220, 70)]) + (255,), width=13)
        _c(d, .01, .02, .36, (150, 94, 48, 255)); d.ellipse([k - .30 * k, k - .30 * k, k + .30 * k, k + .30 * k], fill=(0, 0, 0, 0)); o.append(_out(im))
    return o


def popcorn(r):
    o = []
    for _ in range(7):
        im, d = _new(); L = [(.50 * math.cos(a + r.uniform(-.3, .3)), .50 * math.sin(a + r.uniform(-.3, .3)), r.uniform(.36, .48)) for a in np.linspace(0, 6.283, 6)[:-1]]
        for x, y, q in L: _c(d, x + .03, y + .05, q + .03, (214, 158, 74, 255))
        for x, y, q in L: _c(d, x, y, q, (255, 236, 186, 255)); _c(d, x - .06, y - .08, q * .78, (255, 250, 232, 255))
        _c(d, 0, 0, .42, (255, 244, 212, 255)); _c(d, .06, .08, .20, (240, 184, 84, 255)); _c(d, .09, .10, .11, (170, 100, 40, 255)); o.append(_out(im))
    return o


def ducks(r):
    o = []
    for y1, y2, bill in (((255, 214, 40), (244, 178, 20), (255, 120, 30)), ((255, 214, 40), (244, 178, 20), (255, 120, 30)), ((255, 150, 190), (236, 110, 160), (255, 190, 60)), ((120, 210, 255), (70, 170, 232), (255, 170, 50))):
        im, d = _new(); k = S * Z / 2; _c(d, .04, .34, .80, y2 + (255,), .52); _c(d, .02, .29, .76, y1 + (255,), .46); d.polygon([(k + .52 * k, k + .16 * k), (k + .96 * k, k - .16 * k), (k + .80 * k, k + .42 * k)], fill=y1 + (255,)); _c(d, -.30, -.34, .46, y2 + (255,)); _c(d, -.32, -.37, .43, y1 + (255,))
        _c(d, -.76, -.26, .22, bill + (255,), .11); _c(d, -.70, -.20, .18, tuple(int(v * .82) for v in bill) + (255,), .07); _c(d, -.44, -.46, .10, (255, 255, 255, 255)); _c(d, -.46, -.45, .065, (24, 22, 30, 255)); _c(d, -.48, -.48, .022, (255, 255, 255, 255)); _c(d, .22, .28, .34, y2 + (255,), .20); _c(d, .20, .24, .31, y1 + (255,), .17); o.append(_out(im))
    return o


def fruit(r):
    o = []; k = S * Z / 2
    for rind, pith, a, b in (((255, 140, 20), (255, 238, 206), (255, 170, 50), (255, 140, 30)), ((250, 214, 40), (255, 250, 220), (255, 236, 110), (250, 220, 70)), ((110, 184, 50), (240, 252, 214), (190, 230, 110), (160, 212, 80)), ((250, 120, 80), (255, 236, 220), (250, 110, 110), (232, 80, 90)), ((60, 150, 70), (214, 244, 200), (244, 70, 84), (226, 50, 70))):
        im, d = _new(); _c(d, 0, 0, .98, tuple(int(v * .84) for v in rind) + (255,)); _c(d, -.01, -.02, .95, rind + (255,)); _c(d, 0, 0, .84, pith + (255,)); melon = a == (244, 70, 84)
        if melon: _c(d, 0, 0, .76, a + (255,)); [_c(d, .5 * math.cos(t) * q, .5 * math.sin(t) * q, .05, (40, 24, 30, 255), .075) for q in (.55, 1.1) for t in np.linspace(0, 6.283, 4 + int(q * 6))[:-1]]
        else:
            for j in range(9):
                t0, t1 = j * math.tau / 9 + .06, (j + 1) * math.tau / 9 - .06; m = (t0 + t1) / 2; P = [(k + k * .10 * math.cos(m), k + k * .10 * math.sin(m))] + [(k + k * .76 * math.cos(t), k + k * .76 * math.sin(t)) for t in np.linspace(t0, t1, 9)]; d.polygon(P, fill=a + (255,))
                for _ in range(5): q, t = r.uniform(.35, .66), r.uniform(t0 + .1, t1 - .1); _c(d, q * math.cos(t), q * math.sin(t), .045, b + (255,))
        o.append(_out(im))
    return o


def eggs(r):
    o = []; k = S * Z / 2
    for _ in range(6):
        im, d = _new(); p = r.uniform(0, 6.3); q = lambda t: .86 + .075 * math.sin(3 * t + p) + .05 * math.sin(5 * t + 2 * p); P = [(k + k * q(t) * math.cos(t), k + k * q(t) * math.sin(t)) for t in np.linspace(0, 6.283, 100)]
        d.polygon([(x + 6, y + 8) for x, y in P], fill=(196, 140, 74, 255)); d.polygon(P, fill=(252, 250, 244, 255)); x, y = r.uniform(-.14, .14), r.uniform(-.14, .14); _c(d, x + .02, y + .03, .40, (232, 140, 20, 255)); _c(d, x, y, .38, (255, 184, 36, 255)); _c(d, x - .12, y - .13, .11, (255, 236, 170, 255), .08); o.append(_out(im))
    return o


KIND = dict(donuts=donuts, popcorn=popcorn, ducks=ducks, fruit=fruit, eggs=eggs)
def make(kind): return np.ascontiguousarray(np.stack(KIND[kind](random.Random(4))), np.float32)
