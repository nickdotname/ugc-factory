"""The guests: vinyl-toy people with big glassy eyes. A guest is built once and then told, frame by frame, how low it dips, where its
hands are and what it looks at. Local axes: it looks along -y, z up; feet at 0; 1.8 m tall."""
import math, random
import numpy as np
from mathutils import Vector
import kit as K

SKIN = ['#ff8f78', '#f2b45a', '#7fc7b4', '#a99be8', '#f7a9b8', '#8fb8f0', '#c98a63', '#e8705f']
SHIRT = ['#1f5fd6', '#f4efe2', '#e23d2e', '#f2b01e', '#1b7f6b', '#7a3fd0', '#f06ba8', '#22252e', '#ff7a2b']
PANTS = ['#23304f', '#3a2a24', '#5a6b3a', '#d8c9a8', '#1c1d24', '#7a2f3a']
HAIR = ['#1d1614', '#5b2f18', '#d9a23b', '#c2452d', '#2b3f8f', '#f1ece0', '#7d2a6e']
_c = {}


def m(kind, col):
    k = (kind, col)
    if k not in _c: _c[k] = {'skin': lambda: K.mat('skin', col, .42, coat=.35), 'cloth': lambda: K.mat('cloth', col, .85, bump=.25), 'hair': lambda: K.mat('hair', col, .5, coat=.2), 'gloss': lambda: K.mat('gloss', col, .16, coat=1.0), 'metal': lambda: K.mat('metal', col, .22, metal=1.0), 'dark': lambda: K.mat('dark', col, .3), 'eye': lambda: K.mat('eye', col, .06, coat=1.0)}[kind]()
    return _c[k]


def forget(): _c.clear()


class Guest:
    def __init__(self, at, yaw=0.0, seed=0, skin=None, shirt=None, pants=None, hair=None, haircol=None, hat=None, mouth='smile', lids=.35, tall=1.0, cup=None, shoes='#f4efe2', legs=True, brow=0.0):
        r = random.Random(seed * 37 + 5); self.r = r; sk = skin or r.choice(SKIN); sh = shirt or r.choice(SHIRT); pa = pants or r.choice(PANTS); hc = haircol or r.choice(HAIR); hair = hair or r.choice(['bowl', 'curls', 'long', 'buzz', 'bun', 'beanie', 'tuft']); self.phase = r.uniform(-.06, .06); self.lids = lids
        skin_, shirt_, pants_, hair_ = m('skin', sk), m('cloth', sh), m('cloth', pa), m('hair', hc); self.root = K.empty(at); self.root.rotation_euler[2] = yaw; self.root.scale = (tall,) * 3; self.up = K.empty(parent=self.root); self.yaw = yaw; self.at = np.array(at, float); self.tall = tall
        K.lathe([(.05, 1.44), (.075, 1.40), (.12, 1.345), (.17, 1.29), (.195, 1.20), (.20, 1.08), (.195, .95), (.185, .86), (.18, .82)][::-1], shirt_, parent=self.up, scale=(1, .74, 1), n=28)
        K.lathe([(.10, .70), (.165, .73), (.184, .80), (.186, .88)], pants_, parent=self.up, scale=(1, .76, 1), n=28)
        self.head = K.empty((0, 0, 1.41), self.up); h = self.head
        K.ball(.235, (0, 0, .20), skin_, h, (1, .94, 1.06), 36); [K.ball(.05, (s * .232, .01, .17), skin_, h, (.55, 1, 1.2), 16) for s in (-1, 1)]; K.ball(.05, (0, -.232, .135), skin_, h, (1, .9, .9), 18)
        self.eyes, self.lid = [], []; iris = m('eye', r.choice(['#2f8f6a', '#3f6fd0', '#7a4a22', '#8a5cd0']))
        for s in (-1, 1):
            e = K.empty((s * .088, -.170, .225), h); K.ball(.075, (0, 0, 0), m('eye', '#fbf7ee'), e, n=28); self.eyes.append(e)
            K.ball(.0762, (0, 0, 0), iris, e, cut=.86, rot=(math.pi / 2, 0, 0)); K.ball(.0772, (0, 0, 0), m('eye', '#0b0a0c'), e, cut=.955, rot=(math.pi / 2, 0, 0))
            q = K.empty((s * .088, -.170, .225), h); K.ball(.0815, (0, 0, 0), skin_, q, cut=.05, n=28); self.lid.append(q); K.Tube([(s * .088 - .055, -.238, .325 + s * brow * .03), (s * .088, -.250, .345), (s * .088 + .055, -.238, .325 - s * brow * .03)], .0165, hair_, 7, 8, h)
        if mouth == 'open': K.ball(.055, (0, -.202, .045), m('dark', '#4a0f18'), h, (1.1, .5, .95), 20)
        elif mouth == 'smile': K.Tube([(-.06, -.208, .062), (0, -.219, .036), (.06, -.208, .062)], .0105, m('dark', '#5a1a20'), 7, 8, h)
        elif mouth == 'flat': K.Tube([(-.045, -.214, .045), (.045, -.214, .045)], .0105, m('dark', '#5a1a20'), 5, 8, h)
        elif mouth == 'worry': K.Tube([(-.05, -.208, .036), (-.02, -.215, .052), (.02, -.215, .038), (.05, -.208, .052)], .0105, m('dark', '#5a1a20'), 9, 8, h)
        H = lambda *a, **k: K.ball(*a, **k)
        if hat == 'santa' or hat == 'elf':
            c, trim = (('#d81f26', '#f7f3ea') if hat == 'santa' else ('#2456c8', '#a9d4f5')); K.lathe([(.225, 0), (.255, .02), (.262, .05), (.245, .085), (.22, .10)], m('cloth', trim), (0, .012, .285), 36, h, rot=(-.12, 0, 0)); tip = [(0, .02, .36), (.0, .03, .50), (.07, .05, .60), (.20, .06, .58)] if hat == 'santa' else [(0, .02, .36), (0, .03, .52), (.02, .05, .68), (.06, .08, .80)]
            K.Tube(tip, [.232, .175, .095, .035] if hat == 'santa' else [.232, .165, .075, .02], m('cloth', c), 14, 28, h); K.ball(.058, tuple(tip[-1]), m('cloth', '#fbf8f0'), h); K.ball(.238, (0, .02, .225), hair_, h, (1.0, .96, 1.0), cut=-.1, rot=(-.55, 0, 0))
        elif hat == 'party': K.lathe([(.125, 0), (.004, .30)], m('gloss', '#f2b01e'), (.05, .0, .405), 28, h, rot=(0, .2, 0)); K.ball(.04, (.112, 0, .70), m('cloth', '#e23d2e'), h); H(.243, (0, .015, .215), hair_, h, (1, .97, 1.05), cut=.25, rot=(-.35, 0, 0))
        elif hair == 'beanie': K.ball(.25, (0, .01, .21), m('cloth', r.choice(SHIRT)), h, (1, .97, 1.08), cut=.33, rot=(-.16, 0, 0)); K.Tube([(.24 * math.cos(a), .012 + .232 * math.sin(a), .295 + .035 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 26)], .03, m('cloth', '#f4efe2'), 26, 10, h)
        elif hair == 'bowl': H(.25, (0, .012, .21), hair_, h, (1.02, .98, 1.05), cut=.36, rot=(-.10, 0, 0)); H(.246, (0, .03, .2), hair_, h, (1.02, .96, 1.05), cut=-.12, rot=(-.9, 0, 0))
        elif hair == 'buzz': H(.241, (0, .012, .205), hair_, h, (1, .96, 1.06), cut=.30, rot=(-.42, 0, 0))
        elif hair == 'bun': H(.246, (0, .012, .21), hair_, h, (1.01, .97, 1.05), cut=.30, rot=(-.42, 0, 0)); H(.10, (0, .06, .50), hair_, h)
        elif hair == 'tuft': H(.243, (0, .015, .205), hair_, h, (1, .96, 1.05), cut=.36, rot=(-.5, 0, 0)); [K.Tube([(x, -.02, .43), (x * 1.5, -.08, .52 + y), (x * 2.0 + .04, -.17, .50 + y)], [.045, .035, .008], hair_, 8, 10, h) for x, y in ((-.06, 0), (0, .03), (.06, .0))]
        elif hair == 'long': H(.25, (0, .015, .21), hair_, h, (1.02, .98, 1.05), cut=.30, rot=(-.40, 0, 0)); [K.Tube([(s * .17, .06, .36), (s * .245, .05, .18), (s * .235, .06, -.02), (s * .20, .03, -.16)], [.07, .075, .07, .03], hair_, 10, 14, h) for s in (-1, 1)]; K.Tube([(0, .16, .34), (0, .22, .12), (0, .20, -.10)], [.12, .15, .08], hair_, 9, 16, h)
        elif hair == 'curls':
            q = random.Random(seed)
            for i in range(26):
                a = math.acos(1 - 1.25 * (i + .5) / 26); b = i * 2.39996; x, y, z = math.sin(a) * math.cos(b), math.sin(a) * math.sin(b), math.cos(a)
                if y < -.45 and z < .62: continue
                H(q.uniform(.075, .10), (x * .215, y * .205 + .025, z * .24 + .215), hair_, h, n=14)
        self.arm = [K.Tube([(s * .19, 0, 1.27), (s * .27, 0, 1.05), (s * .26, 0, .85)], [.062, .052, .044], shirt_, 12, 12, self.up) for s in (-1, 1)]; self.hand = [K.ball(.057, (s * .26, 0, .82), skin_, self.up, (1, .85, 1.1), 18) for s in (-1, 1)]
        self.legs = legs
        if legs: self.leg = [K.Tube([(s * .085, 0, .8), (s * .095, 0, .4), (s * .095, 0, .08)], [.088, .074, .062], pants_, 12, 12, self.root) for s in (-1, 1)]; self.shoe = [K.ball(.09, (s * .1, -.045, .0), m('gloss', shoes), self.root, (.78, 1.45, .85), 20, cut=.0) for s in (-1, 1)]
        if cup is not None: self.cup = K.lathe([(.030, -.055), (.042, .06), (.044, .062), (.038, .058)], m('gloss', '#d9232b'), (0, 0, 0), 20, self.up); self.cuph = cup
        else: self.cup = None

    def pose(self, dip=0.0, lean=(0, 0), hands=None, feet=None, look=None, nod=(0, 0, 0), elbows=(1, 1), hop=0.0, blink=0.0, at=None, sway=0.0):
        """dip: how far the hips sink (m). hands: two points in the body's axes (left hand of the picture is -x). look: a point in the world."""
        if at is not None: self.root.location = at; self.at = np.array(at, float)
        self.up.location = (sway, 0, hop - dip); self.up.rotation_euler = (lean[0], lean[1], 0); self.head.rotation_euler = nod
        for k, s in enumerate((-1, 1)):
            S = np.array([s * .185, 0, 1.265]); H = np.array(hands[k] if hands else (s * .27, -.02, .82), float); d = H - S; l = np.linalg.norm(d); L = .285
            if l > 2 * L * .995: H = S + d / l * 2 * L * .995; l = 2 * L * .995; d = H - S
            pole = np.array([s * .8, .45, -.7]) * (elbows[k] or 1); u = d / l; q = pole - u * (pole @ u); q /= np.linalg.norm(q) + 1e-9; E = S + d / 2 + q * math.sqrt(max(0, L * L - l * l / 4)); self.arm[k].set(K.bend([S, S * .5 + E * .5 + q * .012, E, E * .5 + H * .5 + q * .012, H], 12), [.066, .056, .046]); self.hand[k].location = H + u * .035 * 0 + (H - E) / L * .035
            if self.cup is not None and k == self.cuph: self.cup.location = self.hand[k].location + Vector((0, -.045, .03))
        if self.legs:
            for k, s in enumerate((-1, 1)):
                F = np.array(feet[k] if feet else (s * .10, 0, 0), float); F[2] += hop; P = np.array([s * .085 + sway, 0, .80 - dip + hop]); A = F + [0, 0, .085]; d = A - P; l = np.linalg.norm(d); L = .372; l2 = min(l, 2 * L); kn = P + d / 2 + np.array([s * .22 if not feet else (P[0] + A[0]) * -.3, -1, 0]) / 1.02 * math.sqrt(max(0, L * L - l2 * l2 / 4)); self.leg[k].set(K.bend([P, P * .45 + kn * .55, kn, kn * .5 + A * .5, A], 12), [.092, .078, .06]); self.shoe[k].location = F + [0, -.045, 0]
        lx, lz = 0.0, 0.0
        if look is not None:
            v = np.array(look, float) - self.at; c, s_ = math.cos(-self.yaw), math.sin(-self.yaw); x, y = v[0] * c - v[1] * s_, v[0] * s_ + v[1] * c; z = v[2] - 1.63 * self.tall + dip; t = nod[2]; x, y = x * math.cos(-t) - y * math.sin(-t), x * math.sin(-t) + y * math.cos(-t)
            lx = max(-.75, min(.75, math.atan2(x, max(.05, -y)))); lz = max(-.5, min(.5, math.atan2(z, math.hypot(x, y)) - nod[0]))
        for e in self.eyes: e.rotation_euler = (-lz, 0, lx)
        a = (1 - self.lids) * -.95 + self.lids * .62; a = a + (1.35 - a) * blink - lz * .4 * (1 - blink)
        for q in self.lid: q.rotation_euler = (a, 0, 0)

    def hide(self, off):
        off = bool(off)
        def go(o): o.hide_render = off; [go(c) for c in o.children]
        go(self.root)
