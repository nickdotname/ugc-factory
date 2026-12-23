"""The four places the text pages ride through, their vehicles and the things picked up on the way. Everything stands along a
road that runs towards -z: X(u) and Y(u) are where its middle is after u metres, so the ground is a height for any point."""
import math, random
import numpy as np
from .gfx import *
from .people import Person
from . import letters as L

H = hexc


class Place:
    font, thick, bevel, face, side, inks = 'anton', .24, .02, 0, 0, ['#ffffff']; wide = 4.7; half = 3.7; grav, bounce = 9.8, .35; slope = 0.0; bend = 1.6; mirror = False; blooms = .35; speed = 7.4; tone = 1.0
    env = {}
    def __init__(self, g, length, seed, look):
        self.g, self.len, self.r, self.look = g, length, random.Random(seed * 7 + 5), look; self.ph = self.r.uniform(0, 6.28); self.items = []; self.kits = {}; self.words = {}; self.lut = (255 * (np.arange(256) / 255) ** self.tone).astype(np.uint8); self.floor(); self.dress(); self.items.sort(key=lambda q: q[0]); self.us = np.array([q[0] for q in self.items])
    def X(self, u): return self.bend * (np.sin(u * .055 + self.ph) + .4 * np.sin(u * .023 + self.ph * 2))
    def Y(self, u): return -self.slope * u + (.35 * np.sin(u * .11 + self.ph) if self.slope else 0.0)
    def yaw(self, u): return -math.atan2(float(self.X(u + .5) - self.X(u - .5)), 1.0)
    def pitch(self, u): return math.atan2(float(self.Y(u + .5) - self.Y(u - .5)), 1.0)
    def at(self, u, x=0.0, y=0.0): return T(float(self.X(u)), float(self.Y(u)), -u) @ R('y', self.yaw(u)) @ T(x, y, 0)
    def lie(self, u, x=0.0, y=0.0): return self.at(u, x, y) @ R('x', self.pitch(u))
    # -------------------------------------------- building
    def kit(self, name, build):
        if name not in self.kits: self.kits[name] = self.g.mesh(np.concatenate(build()))
        return self.kits[name]
    def put(self, u, mesh, M, c=(1, 1, 1), m=None): self.items.append((u, mesh, M, c, m))
    def strip(self, xs, us, c, m, lift=0.0, uv=None):
        """Ground that follows the road: xs across, us along."""
        P = np.zeros((len(us), len(xs), 3)); U = np.zeros((len(us), len(xs), 2))
        for i, u in enumerate(us):
            M = self.at(u); q = np.array([[x if np.isscalar(x) else x[0], lift if np.isscalar(x) else x[1], 0, 1] for x in xs]) @ M.T; P[i] = q[:, :3]; U[i, :, 0] = [x if np.isscalar(x) else x[0] for x in xs]; U[i, :, 1] = u
        du, dx = np.gradient(P, axis=0), np.gradient(P, axis=1); n = np.cross(dx, -du) * -1; n = np.cross(du, dx) if np.cross(du, dx)[..., 1].mean() > 0 else np.cross(dx, du); n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9); return grid(P, n, U, H(c) if isinstance(c, str) else c, m)
    def sign(self, u, text, x, y, size, col, back=None, font='poppins', rot=0.0, mat=None):
        """Small flat lettering on a board, for whoever watches twice."""
        ch, w = L.line(font, text); M = self.at(u, x, y) @ R('y', rot)
        if back: self.put(u, self.g.unit['box'], M @ T(0, size * .34, -.05) @ S(w * size + size * .7, size * 1.35, .07), H(back), GLOSS if mat is None else 0)
        for c, cx in ch: self.put(u, self.letter(c, font, .10, .008, 0, 0), M @ T(cx * size, 0, .02) @ S(size), H(col), mat)
    def letter(self, ch, font=None, thick=None, bevel=None, face=None, side=None):
        k = (ch, font or self.font, self.thick if thick is None else thick, self.bevel if bevel is None else bevel, self.face if face is None else face, self.side if side is None else side)
        if k not in self.words: self.words[k] = self.g.mesh(pack_letter(*L.glyph(k[1], k[0], k[2], k[3], k[4], k[5])))
        return self.words[k]
    def visible(self, u, out):
        a, b = np.searchsorted(self.us, [u - 13, u + 95])
        for q in self.items[a:b]: out.setdefault(q[1], []).append((q[2], q[3], q[4]))
    def live(self, u, t, beat, out): pass


def pack_letter(P, N, U, M): return pack(P, N, U, (1, 1, 1), M)
def prof(points, width, bevel, c, m, side=None): return pack_letter(*L.solid([np.array(points, float) if L.area(np.array(points, float)) > 0 else np.array(points, float)[::-1]], width, bevel, m, m if side is None else side)) * np.r_[np.ones(8), H(c), 1].astype('f4')
B, C, BL = box, tube, ball


def car_parts(body='#f2c230', glass='#20242e', open_=False):
    """A small round car seen from anywhere; it drives towards -z. open_: no roof, so whoever drives is seen."""
    side = [(-1.75, .28), (-1.8, .62), (-1.62, .82), (-.95, .90), (-.45, 1.32), (.78, 1.34), (1.35, .92), (1.72, .84), (1.8, .55), (1.74, .28)]; cab = [(-.84, .88), (-.42, 1.27), (.74, 1.29), (1.20, .90)]
    f = lambda v: moved(v, R('y', math.pi / 2)); out = [f(prof(side, 1.42, .13, body, GLOSS)), f(prof([(-.98, .86), (-.44, 1.25), (.78, 1.27), (1.33, .88)], 1.44, .02, glass, FOIL))]
    out.append(moved(box(H(glass), FOIL), T(0, 1.11, 1.08) @ R('x', .64) @ S(1.12, .05, .56))); out.append(moved(box(H(glass), FOIL), T(0, 1.10, -.73) @ R('x', -.70) @ S(1.12, .05, .50)))
    if open_:
        low = [(-1.75, .28), (-1.8, .62), (-1.62, .82), (-.85, .92), (.95, .92), (1.60, .86), (1.8, .55), (1.74, .28)]; seat = H('#fff1e0')
        out = [f(prof(low, 1.42, .13, body, GLOSS)), moved(box(), T(0, .90, .12) @ S(1.22, .10, 1.45), H('#2a1c22')), moved(box(H('#a9d8ff'), FOIL), T(0, 1.14, -.72) @ R('x', -1.02) @ S(1.20, .025, .52)), moved(tube(10), between((-.62, 1.36, -.58), (.62, 1.36, -.58), .028), H('#e8ebf2'), GLOSS)]
        for x in (-.32, .32): out += [moved(ball(14), T(x, 1.05, .62) @ S(.27, .34, .11), seat, GLOSS)]
        out.append(moved(tube(12), T(-.32, 1.10, -.42) @ R('x', 1.1) @ S(.17, .02, .17), H('#1d1d24')))
    for x in (-.70, .70):
        for z in (-1.12, 1.12): out += [moved(tube(18), T(x - .11, .34, z) @ R('z', -math.pi / 2) @ S(.34, .22, .34), H('#17171b'), 0), moved(tube(14), T(x - .125, .34, z) @ R('z', -math.pi / 2) @ S(.19, .25, .19), H('#d9dbe2'), GLOSS)]
    for x in (-.52, .52): out += [moved(ball(12), T(x, .66, 1.72) @ S(.17, .10, .06), H('#ff2a2a'), GLOW), moved(ball(12), T(x, .62, -1.74) @ S(.16, .13, .06), H('#fff3cf'), GLOW)]
    out += [moved(box(), T(0, .40, 1.79) @ S(1.3, .13, .10), H('#c9ccd4'), GLOSS), moved(box(), T(0, .62, 1.80) @ S(.42, .17, .03), H('#f4f4ee'), 0)]; return out


# ------------------------------------------------------------------ things that land in the cart, on the tray, on the roof
def thing(name):
    b, t, o = ball(14), tube(14), box(); q = lambda v, M, c, m=0: moved(v, M, H(c), m)
    if name == 'candle': return [q(t, S(.13, .24, .13), '#ff9fb8', GLOSS), q(t, T(0, .04, 0) @ S(.134, .13, .134), '#fff6e8'), q(t, T(0, .24, 0) @ S(.012, .06, .012), '#332222'), q(b, T(0, .34, 0) @ S(.035, .065, .035), '#ffc04a', GLOW)]
    if name == 'plant': return [q(lathe([(.10, 0), (.15, .20), (.165, .20), (.165, .25), (0, .25)]), S(1), '#d9694a')] + [q(b, T(math.cos(a) * .12, .42 + .09 * (k % 3), math.sin(a) * .12) @ R('y', -a) @ R('z', -.8 + .3 * (k % 3)) @ S(.05, .20, .10), '#3fae62' if k % 2 else '#2b8a4e') for k, a in enumerate(np.arange(9) * 2.4)]
    if name == 'cheese': return [pack_letter(*L.solid([np.array([(-.24, 0), (.24, 0), (-.24, .26)])], .30, .02, 0, 0)) * np.r_[np.ones(8), H('#ffcf4d'), 1].astype('f4')] + [q(b, T(x, y, .15) @ S(.04, .04, .015), '#dd9d22') for x, y in ((-.15, .13), (-.02, .06), (-.17, .04))]
    if name == 'jar': return [q(t, S(.14, .28, .14), '#7f6be0', GLOSS), q(t, T(0, .28, 0) @ S(.145, .05, .145), '#ffffff'), q(b, T(0, .14, .14) @ S(.05, .045, .015), '#ffffff')] + [q(b, T(x, .20, .14) @ S(.02, .02, .012), '#ffffff') for x in (-.05, 0, .05)]
    if name == 'pillow': return [q(b, T(0, .13, 0) @ S(.34, .13, .23), '#dfe6ff'), q(b, T(.1, .15, .05) @ S(.25, .125, .18), '#ffffff')]
    if name == 'boot': return [f for x in (-.11, .11) for f in (q(t, T(x, .10, .06) @ S(.075, .36, .085), '#8a4a26', GLOSS), q(b, T(x, .08, -.05) @ S(.075, .08, .17), '#8a4a26', GLOSS), q(o, T(x, .02, .10) @ S(.11, .07, .09), '#2a1710'))]
    if name == 'bag': return [q(o, T(0, .20, 0) @ S(.36, .40, .17), '#ff5c8a', GLOSS), q(b, T(0, .20, .086) @ S(.08, .08, .01), '#ffffff')] + [q(t, between((x, .40, 0), (0, .56, 0), .012), '#ffffff') for x in (-.1, .1)]
    if name == 'pizza': return [q(t, S(.32, .035, .32), '#e0a050'), q(t, T(0, .02, 0) @ S(.28, .03, .28), '#ffd25e', GLOSS)] + [q(t, T(math.cos(a) * r, .04, math.sin(a) * r) @ S(.055, .02, .055), '#d8362b', GLOSS) for a, r in ((0, .17), (1.3, .18), (2.5, .16), (3.8, .18), (5, .17), (1, .02))]
    if name == 'fries': return [q(lathe([(.11, 0), (.15, .22)]), S(1), '#e23b32', GLOSS)] + [q(o, T(.045 * (k % 4 - 1.5), .25 + .035 * (k * 7 % 3), .05 * (k // 4 - 1)) @ R('z', .12 * (k % 4 - 1.5)) @ S(.035, .26, .035), '#ffd34d') for k in range(12)]
    if name in ('plate', 'bowl'): return [q(lathe([(.10, 0), (.28, .07 if name == 'plate' else .18), (.30, .08 if name == 'plate' else .19)]), S(1), '#ffffff', GLOSS)] + [q(b, T(math.cos(a) * r, .10 if name == 'plate' else .16, math.sin(a) * r) @ S(.09, .05, .09), c) for a, r, c in [(k * 1.1, .05 + .025 * k, ['#54b84e', '#7ed063', '#e8483f'][k % 3] if name == 'plate' else ['#ffb03b', '#ff7b54', '#ffd977'][k % 3]) for k in range(7)]]
    if name == 'cookie': return [q(t, T(x, .035 * k, z) @ S(.16, .035, .16), '#c98a4b') for k, (x, z) in enumerate(((-.03, 0), (.04, .02), (0, -.03), (.03, .01)))] + [q(b, T(math.cos(a) * .09, .142, math.sin(a) * .09) @ S(.025), '#3b2013') for a in range(6)]
    if name == 'coffee': return [q(lathe([(.09, 0), (.13, .30)]), S(1), '#ffffff', GLOSS), q(lathe([(.106, .09), (.122, .20)]), S(1.02, 1, 1.02), '#8d5a34'), q(t, T(0, .30, 0) @ S(.137, .04, .137), '#3a2a22', GLOSS)]
    if name == 'book': return [q(o, T(0, .04 + .085 * k, 0) @ R('y', .25 * k - .2) @ S(.34, .075, .25), c, GLOSS) for k, c in enumerate(('#e8483f', '#2f7de1', '#ffce3a'))]
    if name == 'guitar': return [q(b, T(0, .16, .08) @ S(.20, .19, .07), '#d98236', GLOSS), q(b, T(0, .38, .08) @ S(.15, .15, .07), '#d98236', GLOSS), q(b, T(0, .29, .15) @ S(.05, .05, .01), '#2a1710'), q(o, T(0, .70, .10) @ S(.05, .52, .035), '#5a3218'), q(o, T(0, .99, .10) @ S(.09, .12, .035), '#2a1710')]
    if name == 'flag': return [q(t, S(.022, 1.0, .022), '#f4f4f4', GLOSS)] + [grid(*(lambda x, y: (np.stack([x * .55, .62 + y * .36, .06 * np.sin(x * 7)], -1), np.stack([-.42 * np.cos(x * 7), 0 * x, 0 * x + 1], -1)))(*np.meshgrid(np.linspace(0, 1, 12), [0, 1])), None, H('#c41226'), GLOW)]
    raise KeyError(name)
def heart():
    a = np.linspace(0, 2 * np.pi, 41)[:-1]; return pack_letter(*L.solid([np.stack([16 * np.sin(a) ** 3, 13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)], 1)[::-1] / 17], .7, .16, GLOW, GLOW))
THINGS = ['candle', 'plant', 'cheese', 'jar', 'pillow', 'boot', 'bag', 'pizza', 'fries', 'plate', 'bowl', 'cookie', 'coffee', 'book', 'guitar', 'flag']


# ------------------------------------------------------------------ the hill (grip.tape.thoughts)
class Hill(Place):
    """A steep street at the end of the day; the words are cut from skateboards: grip on top, seven plies down the side."""
    font, thick, bevel, face, side = 'anton', .30, .008, GRIP, PLY; inks = ['#26262b']; slope, bend, speed, bounce = .13, 1.9, 7.6, .30; blooms = .30
    LOOKS = {'gold': dict(uSkyT='#4f79c4', uSkyH='#ffb27a', uGnd='#8a5a55', uFogC='#f79a78', sunc='#ffb878', power=2.3, sun=(-.55, .52, .45)), 'rose': dict(uSkyT='#6a5cc0', uSkyH='#ff94a4', uGnd='#6f4a6c', uFogC='#e88aa6', sunc='#ffb09a', power=2.2, sun=(.55, .50, .45)),
             'noon': dict(uSkyT='#2f86e0', uSkyH='#bfe6ff', uGnd='#8a8478', uFogC='#a9d4f5', sunc='#fff3dc', power=2.2, sun=(-.4, .8, .3))}
    env = dict(fog=.0075, night=0.0, amb=.62)
    def floor(self):
        us = np.arange(-20, self.len + 120, 1.0); v = [self.strip([-3.7, -1.8, 0, 1.8, 3.7], us, '#7d7880', ROAD)]
        for s in (-1, 1): v += [self.strip(sorted([(s * 3.7, 0), (s * 3.7, .16)]) if s > 0 else [(s * 3.7, .16), (s * 3.7, 0)], us, '#d8d0c4', 0), self.strip([(s * q, .16) for q in ((3.7, 5.0, 6.4) if s > 0 else (6.4, 5.0, 3.7))], us, '#cfc6bb', 0), self.strip([(s * q, .16 if q < 9 else -.5) for q in ((6.4, 9, 60) if s > 0 else (60, 9, 6.4))], us, '#7fa65a', GRASS)]
        self.ground = self.g.mesh(np.concatenate(v)); self.put(-1e4, self.ground, np.eye(4))
    def visible(self, u, out): out[self.ground] = [(np.eye(4), (1, 1, 1), None)]; super().visible(u, out)
    def dress(self):
        r, g = self.r, self.g; cols = ['#ff8a6b', '#ffd166', '#7bc8c4', '#f4a3b8', '#9fb7ee', '#f3ead9', '#8fd19e']; box_, tb, bl = g.unit['box'], g.unit['tube'], g.unit['ball']
        roof = self.kit('roof', lambda: [prof([(-.56, 0), (.56, 0), (0, .5)], 1.06, .01, '#ffffff', 0)]); fac = self.kit('facade', lambda: [facade()]); cars = [self.kit('car' + c, lambda c=c: car_parts(c)) for c in ('#e8483f', '#4aa3df', '#f4f1ea')]
        palm = self.kit('palm', palm_parts); u = -10.0; k = 0
        while u < self.len + 85:
            for s in (-1, 1):
                w, h, d = r.uniform(5.2, 6.6), r.choice([5.2, 7.8, 7.8, 10.4]), 6.0; M = self.at(u, s * (10.4 + r.uniform(0, .8)), -.8); c = H(r.choice(cols)); self.put(u, fac, M @ S(d, h, w), c); self.put(u, roof, M @ T(0, h, 0) @ R('y', math.pi / 2) @ S(w, 3.2, d), H(r.choice(['#7a4a44', '#5a5470', '#8f5d3d'])))
                self.put(u, box_, M @ T(-s * (d / 2 + .5), .95, w * .2) @ S(1.0, .4, 1.3), H('#d9cfc2'))
            u += 7.2; k += 1
        for u in np.arange(-6, self.len + 85, 9.5):
            s = 1 if r.random() < .5 else -1; self.put(u, palm, self.at(u, s * 5.7, .1) @ R('y', r.uniform(0, 6)) @ S(1, r.uniform(.85, 1.25), 1))
            if r.random() < .55: self.put(u + 4, r.choice(cars), self.lie(u + 4, -s * 4.75 + s * .0, .10))
            v = u + r.uniform(2, 6); x = s * 4.3
            if r.random() < .6: self.put(v, tb, self.at(v, x, .16) @ S(.14, .55, .14), H('#ff4f3a'), GLOSS); self.put(v, bl, self.at(v, x, .72) @ S(.15), H('#ff4f3a'), GLOSS)
            else: self.put(v, tb, self.at(v, x, .16) @ S(.30, .85, .30), H('#5f7d6a')); self.put(v, bl, self.at(v, x, 1.0) @ S(.32, .1, .32), H('#4a6555'))
        for j, u in enumerate(np.arange(0, self.len + 85, 17)):
            for s in (-1, 1):
                self.put(u, tb, self.at(u, s * 6.6, 0) @ S(.11, 7.4, .11), H('#6b4a3a')); self.put(u, box_, self.at(u, s * 6.6, 6.8) @ S(1.7, .12, .12), H('#6b4a3a'))
                for x in (-.7, .7):
                    p = [np.asarray(self.at(u + 17 * q, s * 6.6 + x, 6.9 - 2.6 * q * (1 - q)))[:3, 3] for q in np.linspace(0, 1, 7)]
                    for a, b in zip(p, p[1:]): self.put(u + 8, tb, between(a, b, .018), H('#2a2530'))
        for j, tx in enumerate(('no skating', 'slow', 'yard sale', 'dead end', 'lost dog')):
            u = 12 + 19 * j; self.put(u, tb, self.at(u, 4.5, 0) @ S(.04, 2.5, .04), H('#cccccc')); self.sign(u, tx, 4.75, 2.1, .30, '#ffffff' if j % 2 else '#222222', '#d8362b' if j % 2 else '#ffd34d')


def facade():
    """A unit block (1 x 1 x 1, standing on 0) whose windows are counted in metres by the shader: uv is filled at instance scale."""
    v = moved(box((1, 1, 1), FACADE), T(0, .5, 0)); up = np.abs(v[:, 4]) > .5; v[:, 6] *= 6.0; v[:, 7] *= 7.8; v[up, 11] = 0; return v
def palm_parts():
    out = []; p = np.array([0, 0, 0.0])
    for k in range(9): q = p + (.05 * k, .72, 0); out.append(moved(tube(10), between(p, q, .16 - .008 * k), H('#a57a52'))); p = q
    for a in np.arange(9) * .7:
        for k in range(7):
            x0, x1 = k * .36, (k + 1) * .36; f = lambda x: .55 * math.sin(x * 1.25) - .20 * x * x
            out.append(moved(ball(8), T(*p) @ R('y', a) @ between((x0, f(x0), 0), (x1 + .06, f(x1 + .06), 0), 1.0) @ T(0, .5, 0) @ S(.05, .62, .24 * (1 - abs(k - 2.5) / 5)), H('#4f9d4a' if k % 2 else '#3d8a45')))
    return out


# ------------------------------------------------------------------ the shop (crying.in.trader.joes)
class Shop(Place):
    """A supermarket with waxed floors; the words are foil balloons, so what gets hit floats."""
    font, thick, bevel, face, side = 'chango', .34, .075, FOIL, FOIL; inks = ['#ff1f6b', '#f23a2e', '#6a3df0']; grav, bounce = -1.1, .5; bend, speed = 1.0, 7.0; mirror = True; blooms = .25; wide = 5.1; tone = 1.35
    LOOKS = {'peach': dict(uSkyT='#ffd9b8', uSkyH='#ffcdb8', uGnd='#c98f8a', uFogC='#ee967c', sunc='#fff1df', power=.55, sun=(-.35, .85, .45)), 'mint': dict(uSkyT='#cdf2e2', uSkyH='#b5e6d3', uGnd='#7fb0a4', uFogC='#62b89c', sunc='#fffbe9', power=.55, sun=(.35, .85, .45)),
             'after hours': dict(uSkyT='#241a44', uSkyH='#4a2f6e', uGnd='#2a1f45', uFogC='#3a2760', sunc='#ffc9ea', power=.7, sun=(-.3, .85, .45))}
    env = dict(fog=.012, night=0.0, amb=.44)
    def floor(self):
        us = np.arange(-20, self.len + 120, 1.0); tile = {'peach': '#ffb3a0', 'mint': '#8fd6bd', 'after hours': '#8d6bd1'}[self.look]; v = [self.strip([-40, -4.5, -2, 0, 2, 4.5, 40], us, tile, TILES)]
        for s in (-1, 1):
            for x, hh in ((4.55, 2.55), (10.2, 3.2)):
                a = self.strip([(s * x, 0), (s * x, hh)], us, '#ffffff', SHELF); a[:, 6] = np.repeat(1, len(a)) * 0 + (-a[:, 2]); a[:, 7] = a[:, 1]; n = np.zeros((len(a), 3)); n[:, 0] = -s; a[:, 3:6] = n; v += [a]
                top = self.strip(sorted([(s * x, hh), (s * (x + 1.6), hh)]), us, '#fbf3ec', 0); v.append(top)
        self.ground = self.g.mesh(np.concatenate(v))
    def visible(self, u, out): out[self.ground] = [(np.eye(4), (1, 1, 1), None)]; super().visible(u, out)
    def dress(self):
        r, g = self.r, self.g; bx, tb, bl = g.unit['box'], g.unit['tube'], g.unit['ball']; pal = ['#ff6b6b', '#ffd166', '#5ec8a5', '#6aa9ff', '#ff9fc6', '#b28dff']
        for u in np.arange(-6, self.len + 90, 6.0):
            for x in (-2.6, 2.6): self.put(u, bx, self.at(u, x, 6.3) @ S(.32, .08, 4.2), H('#ffffff'), GLOW)
        for j, tx in enumerate(('1 bad ideas', '2 crying', '3 candles', '4 soup', '5 more crying', '6 exit (sad)', '7 candles again')):
            u = 9 + 15.0 * j; s = -1 if j % 2 else 1; self.sign(u, tx, s * 2.4, 5.05, .46, '#ffffff', ['#e8483f', '#5a4fcf', '#1fa37a'][j % 3], rot=-s * .12)
            for q in (-.8, .8): self.put(u, tb, self.at(u, s * 2.4 + q, 5.5) @ S(.015, 1.4, .015), H('#999999'))
        for k, u in enumerate(np.arange(2, self.len + 80, 5.2)):
            s = 1 if k % 2 else -1; x = s * 3.75; kind = r.random(); c = H(r.choice(pal)); M = self.at(u, x)
            if kind < .4:                                                               # a crate of round fruit
                self.put(u, bx, M @ T(0, .38, 0) @ S(1.05, .76, 1.3), H('#c58f57')); f = H(r.choice(['#ff8a2a', '#e8362f', '#9bd13c', '#ffd23a']))
                for i in range(4):
                    for j in range(5): self.put(u, bl, M @ T(-.36 + .24 * i + r.uniform(-.02, .02), .84 + .05 * ((i + j) % 2), -.5 + .25 * j) @ S(.14), f, GLOSS)
            elif kind < .75:                                                            # a pyramid of tins
                for row in range(5):
                    for i in range(5 - row): self.put(u, tb, M @ T(0, .30 * row, (i - (4 - row) / 2) * .30) @ S(.135, .285, .135), c if (i + row) % 2 else H('#ffffff'), GLOSS)
            else:                                                                       # buckets of flowers
                for z in (-.35, .35):
                    self.put(u, tb, M @ T(0, 0, z) @ S(.24, .55, .24), H('#9aa7b5'), GLOSS)
                    for i in range(9): a = i * 2.4; q = (math.cos(a) * .05 * i ** .7, .95 + .07 * (i % 3), z + math.sin(a) * .05 * i ** .7); self.put(u, tb, M @ between((0, .5, z), q, .012), H('#3d8a45')); self.put(u, bl, M @ T(*q) @ S(.10, .07, .10), H(pal[(i + k) % 6]))


# ------------------------------------------------------------------ the city at night (situationship.notes)
class City(Place):
    """Wet tarmac at 2 am; the words are neon tubes and the road shows them upside down."""
    font, thick, bevel, face, side = 'poppins', .16, .028, 0, NEON; inks = ['#ff2f6e', '#3fd8ff', '#ffb02e', '#b56bff']; bend, speed, grav = 2.2, 8.2, 9.8; mirror = True; blooms = .60; wide = 5.0
    LOOKS = {'violet': dict(uSkyT='#0b0a24', uSkyH='#3b1f5e', uGnd='#0c0a18', uFogC='#2a1746', sunc='#8f8cff', power=.55, sun=(-.4, .8, .3)), 'teal': dict(uSkyT='#04121f', uSkyH='#0f4a5c', uGnd='#071016', uFogC='#0d3543', sunc='#8fd6ff', power=.55, sun=(.4, .8, .3)), 'wine': dict(uSkyT='#14060f', uSkyH='#6a1e3c', uGnd='#12070d', uFogC='#431428', sunc='#ff9fb0', power=.5, sun=(-.4, .8, .3))}
    env = dict(fog=.0105, night=1.0, amb=1.5)
    def floor(self):
        us = np.arange(-20, self.len + 120, 1.0); v = [self.strip([-4.2, -2, 0, 2, 4.2], us, '#3c3b46', ROAD)]
        for s in (-1, 1): v += [self.strip([(s * 4.2, 0), (s * 4.2, .16)], us, '#8d8796', 0), self.strip(sorted([(s * 4.2, .16), (s * 40, .16)]), us, '#4f4b5a', 0)]
        self.ground = self.g.mesh(np.concatenate(v))
    def visible(self, u, out): out[self.ground] = [(np.eye(4), (1, 1, 1), None)]; super().visible(u, out)
    def dress(self):
        r, g = self.r, self.g; bx, tb, bl = g.unit['box'], g.unit['tube'], g.unit['ball']; fac = self.kit('facade', lambda: [facade()]); cars = [self.kit('car' + c, lambda c=c: car_parts(c)) for c in ('#39406b', '#7a2f4c', '#2f6b6b')]
        for s in (-1, 1):
            u = -12.0
            while u < self.len + 90:
                w = r.uniform(7.5, 10.5); h = r.choice([10.4, 13, 15.6, 20.8]); c = H(r.choice(['#4a4468', '#5c3f55', '#3f4d68', '#6a4a48'])); self.put(u, fac, self.at(u + w / 2, s * 9.6, 0) @ S(6, h, w - .25), c)
                self.put(u, bx, self.at(u + w / 2, s * 6.35, 3.0) @ R('z', s * -.3) @ S(1.3, .08, w * .62), H(r.choice(['#e8483f', '#2f9c95', '#ffb52e', '#7c5cff']))); self.put(u, bx, self.at(u + w / 2, s * 6.58, 1.45) @ S(.06, 1.9, w * .55), H(r.choice(['#c4803a', '#b5486c', '#3f93a8'])), GLOW); u += w
        for j, u in enumerate(np.arange(4, self.len + 85, 13)):
            for s in (-1, 1): self.put(u, tb, self.at(u, s * 4.9, 0) @ S(.07, 5.2, .07), H('#22222c')); self.put(u, tb, self.at(u, s * 4.9, 5.2) @ R('z', s * math.pi / 2) @ S(.05, 1.3, .05), H('#22222c')); self.put(u, bl, self.at(u, s * 3.7, 5.1) @ S(.24, .12, .24), H('#ffd9a0'), GLOW)
            if r.random() < .8: s = r.choice((-1, 1)); self.put(u + 5, r.choice(cars), self.at(u + 5, s * 3.25, 0))
        for j, (tx, c) in enumerate((('go home', '#ff3b5c'), ('open late', '#3fe0ff'), ('bad idea ave', '#ffb02e'), ('text your friends', '#c37bff'), ('last exit', '#ff3b5c'), ('tacos', '#7dff9a'), ('no u-turns', '#3fe0ff'))):
            s = 1 if j % 2 else -1; self.sign(8 + 13.5 * j, tx, s * 4.95, 3.75, .46, c, '#15131f', rot=-s * .5, mat=NEON)


# ------------------------------------------------------------------ the campus (dining.hall.philosopher)
class Campus(Place):
    """A snowy hill behind the dorms; the words are waffles."""
    font, thick, bevel, face, side = 'archivo', .26, .035, WAFFLE, MATTE; inks = ['#e0a050']; slope, bend, speed, bounce = .16, 2.3, 7.6, .28; blooms = .40; wide = 4.9; tone = 1.12
    LOOKS = {'dusk': dict(uSkyT='#39489c', uSkyH='#f5a6b8', uGnd='#5f70b4', uFogC='#b58fc4', sunc='#ffc49a', power=1.0, sun=(-.42, .75, .5)), 'night': dict(uSkyT='#0d1440', uSkyH='#3f55a8', uGnd='#33458f', uFogC='#36489a', sunc='#bccbff', power=.8, sun=(.4, .75, .5)), 'morning': dict(uSkyT='#5ba9ea', uSkyH='#dff1ff', uGnd='#86a6d8', uFogC='#a9cdf0', sunc='#ffe9c4', power=1.05, sun=(.42, .75, .5))}
    env = dict(fog=.010, night=.35, amb=.52)
    def floor(self):
        us = np.arange(-20, self.len + 120, 1.0); xs = [(-60, 2), (-14, 1.6), (-8, 1.1), (-5, .5), (-3.6, .12), (-1.5, 0), (0, -.03), (1.5, 0), (3.6, .12), (5, .5), (8, 1.1), (14, 1.6), (60, 2)]; self.ground = self.g.mesh(self.strip(xs, us, '#f2f5ff', SNOW))
        self.flakes = np.random.default_rng(3).uniform(0, 1, (420, 4))
    def visible(self, u, out): out[self.ground] = [(np.eye(4), (1, 1, 1), None)]; super().visible(u, out)
    def dress(self):
        r, g = self.r, self.g; bx, tb, bl = g.unit['box'], g.unit['tube'], g.unit['ball']; fac = self.kit('facade', lambda: [facade()]); roof = self.kit('roof', lambda: [prof([(-.56, 0), (.56, 0), (0, .5)], 1.06, .01, '#ffffff', 0)])
        pine = self.kit('pine', lambda: [moved(tube(8), S(.16, .9, .16), H('#5a3d2c'))] + [q for k in range(4) for q in (moved(lathe([(1.25 - .27 * k, 0), (.0, 1.35)], 12), T(0, .6 + .75 * k, 0), H('#2f6b57')), moved(lathe([(.90 - .2 * k, 0), (.0, .95)], 12), T(0, 1.03 + .75 * k, 0), H('#f4f8ff')))])
        man = self.kit('snowman', lambda: [moved(ball(16), T(0, y, 0) @ S(q), H('#ffffff')) for y, q in ((.42, .48), (1.08, .34), (1.56, .24))] + [moved(tube(10), T(0, 1.72, 0) @ S(.2, .24, .2), H('#22232e')), moved(tube(12), T(0, 1.72, 0) @ S(.32, .03, .32), H('#22232e')), moved(lathe([(.05, 0), (0, .3)], 8), T(0, 1.55, .2) @ R('x', math.pi / 2), H('#ff8a2a'))] + [moved(ball(8), T(x, 1.62, .21) @ S(.03), H('#111111')) for x in (-.08, .08)])
        u = -8.0
        while u < self.len + 90:
            for s in (-1, 1): h = r.choice([7.8, 10.4, 13]); M = self.at(u, s * r.uniform(14.5, 16), .8); self.put(u, fac, M @ S(6, h, 11), H(r.choice(['#a34a3c', '#8f3f38', '#b8604a']))); self.put(u, roof, M @ T(0, h, 0) @ R('y', math.pi / 2) @ S(11, 4.4, 6), H('#eef3ff'))
            u += 14
        for u in np.arange(-8, self.len + 90, 3.4):
            for s in (-1, 1):
                if r.random() < .75: self.put(u, pine, self.at(u + r.uniform(-1, 1), s * r.uniform(6.6, 11), .75) @ R('y', r.uniform(0, 6)) @ S(r.uniform(.8, 1.35)))
        for j, u in enumerate(np.arange(3, self.len + 85, 11)):
            s = 1 if j % 2 else -1; self.put(u, tb, self.at(u, s * 4.7, .3) @ S(.06, 3.4, .06), H('#22283f')); self.put(u, bl, self.at(u, s * 4.7, 3.85) @ S(.26), H('#ffdf9a'), GLOW)
            if j % 2 == 0: self.put(u + 6, man, self.at(u + 6, -s * 4.6, .3) @ R('y', s * .5))
        for j, tx in enumerate(('dining hall', 'library (closed)', 'wake up', 'free pizza', 'finals', 'go to class')):
            u = 14 + 16 * j; s = -1 if j % 2 else 1
            for q in (-.7, .7): self.put(u, tb, self.at(u, s * 5.0 + q, .3) @ S(.05, 1.5, .05), H('#5a3d2c'))
            self.sign(u, tx, s * 5.0, 1.55, .36, '#ffffff', ['#2f5fb3', '#a8352f'][j % 2], rot=-s * .25)
    def live(self, u, t, beat, out):
        f = self.flakes; bl = self.g.unit['ball']; rows = out.setdefault(bl, []); z0 = -(u + 30); 
        for a, b, c, d in f: z = z0 + (c * 40 + 0) % 40; y = float(self.Y(-z)) + ((b * 9 - t * (1.1 + d)) % 9); x = float(self.X(-z)) + (a - .5) * 22 + .5 * math.sin(t * 1.3 + d * 9); rows.append((T(x, y, z) @ S(.028 + .022 * d), (1, 1, 1), GLOW if d > .5 else 0))


PLACES = {'him': Hill, 'her': Shop, 'date': City, 'college': Campus}
