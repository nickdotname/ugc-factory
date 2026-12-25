"""The passengers: an egg of a head with big wet eyes on a quilted coat. Nobody real and nobody's portrait: skins are candy colours (never a
human one), lips a darker shade of the same, so that nobody is a kind of person.
Every part is worked out in the world for every picture, so a face can be pushed flat against a pane (`glass`)."""
import math
import numpy as np
from kit import *

HEAD = np.array([.255, .245, .315])                                      # half its width, depth and height, metres
REST = dict(at=(0, 0, 0), rot=(0, 0, 0), hip=.50, lean=(0, 0), head=(0, 0, 0), up=0., lid=(.95, .95), low=(-1., -1.), gaze=(0, 0), pupil=1., brow=(0, 0), tilt=0., smile=.3, open=0., wide=1., puff=0., green=0., lh=(-.40, -.10, .62), rh=(.40, -.10, .62), lf=(-.12, 0, 0), rf=(.12, 0, 0), grip=0., glass=None, sweat=0., squash=1., hang=0.)


def surf(x, z):
    """How far forward the face is at x, z (its own metres)."""
    q = 1 - (x / HEAD[0]) ** 2 - (z / HEAD[2]) ** 2; return -HEAD[1] * math.sqrt(max(q, .02))


class Person:
    def __init__(self, name, skin='#ff9cc8', coat='#2b5cff', hat='pompom', hatc='#ffc928', trousers='#23264a', boots='#5a2c1a', eye='#3a2415', size=1., quilts=5, stripe=None):
        self.name, self.size, self.q, self.skin, self.hatk = name, size, quilts, lin(skin), hat; M = lambda k, c, **w: mat(name + k, c, **w)
        self.m = dict(face=M('face', skin, rough=.38, coat=.35), skin=M('skin', skin, rough=.38, coat=.35), coat=M('coat', coat, rough=.32, coat=.35, bump=.12, scale=35), hat=M('hat', hatc, rough=.75, coat=0, bump=.5, scale=120), leg=M('leg', trousers, rough=.7, coat=0), boot=M('boot', boots, rough=.3, coat=.6), glove=M('glove', hatc, rough=.7, coat=0, bump=.3, scale=140), white=M('white', '#fffdf6', rough=.08, coat=1), iris=M('iris', eye, rough=.1, coat=1), black=M('black', '#07060c', rough=.06, coat=1), spark=M('spark', '#ffffff', emit=2.5), brow=M('brow', '#3b1d2b', rough=.6, coat=0), lip=M('lip', '#c2374b', rough=.3, coat=.6), mouth=M('mouth', '#4a0d22', rough=.4), tongue=M('tongue', '#ff6f86', rough=.25, coat=.7), teeth=M('teeth', '#ffffff', rough=.15, coat=.8), sweat=M('sweat', '#9fe6ff', rough=.04, coat=1), collar=M('collar', hatc, rough=.7, coat=0, bump=.3, scale=140))
        t = self.m['face'].node_tree; g = t.nodes.new('ShaderNodeAttribute'); g.attribute_name = 'pale'; x = self.mix = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; t.links.new(g.outputs['Fac'], x.inputs[0]); t.links.new(x.outputs[2], t.nodes['Principled BSDF'].inputs['Base Color']); self.o = {}

    def put(self, k, m, v, f, angle=None):
        o = self.o.get(k)
        if o is None: o = self.o[k] = obj(self.name + '_' + k, self.m['face' if k == 'head' else m])
        g = self.p['glass']
        if g is not None:                                                # pushed against the pane at y = g: flat there, and spread sideways
            v = v.copy(); c = self.face; d = v[:, 1] - g; pen = np.maximum(-d, 0); e = v[:, [0, 2]] - c[[0, 2]]; r = np.linalg.norm(e, axis=1, keepdims=True) + 1e-6; v[:, [0, 2]] += e / r * (pen[:, None] * .40) * np.minimum(1, r / .10); v[:, 1] = g + .008 + .040 * np.logaddexp(0, d / .040)      # soft: what was in front stays in front, and nothing gets through
        fill(o.data, v, f, angle); o.hide_render = False; self.used.add(k)
        if k == 'head':                                                  # skin that touches glass goes pale
            at = o.data.attributes.get('pale') or o.data.attributes.new('pale', 'FLOAT', 'POINT'); q = np.zeros(len(v), 'f4') if g is None else np.clip((pen - .015) / .04, 0, 1).astype('f4'); at.data.foreach_set('value', q)

    def hide(self):
        for o in self.o.values(): o.hide_render = True

    def draw(self, **kw):
        p = self.p = dict(REST, **kw); self.used = set(); Z = self.size; R0 = rot(*p['rot']); A = np.asarray(p['at'], float); W = lambda v: np.asarray(v, float) @ R0.T * Z + A; bv, bf = ball_vf(32); self.face = A
        sq = p['squash']; lx, ly = p['lean']; hip = np.array([0, 0, p['hip'] * sq]); chest = hip + [lx * .55, ly * .55, .30 * sq]; neck = hip + [lx, ly, .52 * sq]
        # the coat: a quilt of rings along the spine
        P = bez(hip - [0, 0, .06], chest, neck, 60); s = np.linspace(0, 1, 60); bulge = np.sqrt(np.abs(np.sin(math.pi * self.q * s))); prof = np.interp(s, [0, .12, .45, .8, 1], [.235, .262, .255, .215, .13]) / math.sqrt(sq); self.put('coat', 'coat', W(tube_vf(P, prof * (.87 + .15 * bulge), 40)[0]), tube_vf(P, 1, 40)[1])
        zz = np.linspace(.03, .97, 20)[:, None]; front = np.stack([np.interp(zz[:, 0], s, P[:, i]) for i in range(3)], 1); rr = np.interp(zz[:, 0], s, prof * (.87 + .15 * bulge)); self.put('zip', 'glove', W(tube_vf(front + np.stack([0 * rr, -rr, 0 * rr], 1), .010, 8)[0]), tube_vf(front, .01, 8)[1])
        v, f = tube_vf([neck + .115 * np.array([math.cos(a), math.sin(a), .02 * math.sin(a * 2)]) for a in np.linspace(0, TAU, 28)], .052, 14); self.put('collar', 'collar', W(v), f)
        # legs and boots
        for k, x in (('l', -.105), ('r', .105)):
            F = np.array(p[k + 'f'], float); F[2] += .085; h = hip + [x, 0, -.02]; mid = (h + F) / 2 + np.array([0, -.13, .04]) * max(0, 1 - np.linalg.norm(h - F) / .48) * 2; v, f = tube_vf(bez(h, mid, F, 12), np.linspace(.112, .088, 12), 18); self.put('leg' + k, 'leg', W(v), f)
            B = rot(-p.get(k + 'fr', 0) if isinstance(p.get(k + 'fr', 0), (int, float)) else 0); self.put('boot' + k, 'boot', W((bv * [.098, .165, .085]) @ B.T + F + [0, -.05, -.005]), bf)
        # arms: quilted too
        for k, x in (('l', -1), ('r', 1)):
            S = hip + (neck - hip) * .80 + np.array([x * .185, 0, 0]); H = np.array(p[k + 'h'], float); d = H - S; L = np.linalg.norm(d); out = np.array([x * .8, .35, -.75 if H[2] < S[2] + .15 else -.35]); out -= d * (out @ d) / (L * L + 1e-6); out /= np.linalg.norm(out) + 1e-6; E = (S + H) / 2 + out * math.sqrt(max(0, .30 ** 2 - (L / 2) ** 2)) * 1.5; Q = bez(S, E, H, 40); u = np.linspace(0, 1, 40); v, f = tube_vf(Q, np.interp(u, [0, .5, 1], [.098, .088, .070]) * (.86 + .16 * np.sqrt(np.abs(np.sin(math.pi * 5 * u)))), 20); self.put('arm' + k, 'coat', W(v), f)
            dr = Q[-1] - Q[-6]; dr /= np.linalg.norm(dr) + 1e-9; c = H + dr * .055; self.put('hand' + k, 'glove', W(bv * [.072, .072, .078] + c), bf); side = np.cross(dr, [0, 1, 0]); side = side / (np.linalg.norm(side) + 1e-6) if p['glass'] is None else np.array([.80, 0, -.55 * x]); self.put('thumb' + k, 'glove', W(bv * [.030, .030, .042] + c + side * -x * .062 + [0, -.02, .02]), bf)
        # the head
        Rh = R0 @ rot(*p['head']); C = W(neck + [0, 0, .02]) + Rh @ np.array([0, 0, .27 + p['up']]) * Z; self.face = C + (Rh @ [0, -.2, 0]) * Z; HW = lambda v: np.asarray(v, float) @ Rh.T * Z + C; self.HW = HW
        v, f = ball_vf(64); b = v * HEAD; low = np.clip(-b[:, 2] / HEAD[2], 0, 1); b[:, 0] *= 1 + .06 * low - .10 * np.clip(b[:, 2] / HEAD[2], 0, 1) ** 2
        for x in (-1, 1): g = np.exp(-(((b - [x * .15, -.17, -.09]) / [.10, .13, .09]) ** 2).sum(1)); b = b + g[:, None] * np.array([x * .075, -.06, 0]) * p['puff'] + g[:, None] * np.array([x * .012, -.018, .008]) * max(0, p['smile'])
        if p['open'] > .02: jaw = np.clip((-b[:, 2] - .05) / .25, 0, 1) * (b[:, 1] < .1); b[:, 2] -= jaw * .07 * p['open']
        self.put('head', 'skin', HW(b), f); sick = [np.array(self.skin), np.array(lin('#f4e65a')), np.array(lin('#86c53a'))]; gr = p['green']; base = sick[0] * (1 - gr / .4) + sick[1] * gr / .4 if gr < .4 else sick[1] * (1 - (gr - .4) / .6) + sick[2] * (gr - .4) / .6      # by way of yellow: straight across would be brown
        tint(self.m['skin'], tuple(base)); tint(self.m['lip'], tuple(base * [.50, .32, .40, 1]));      # lips are the skin's own colour, darker
        self.mix.inputs[6].default_value = tuple(base); self.mix.inputs[7].default_value = tuple(base * .62 + np.array([1, .86, .74, 1]) * .38)
        for x in (-1, 1): self.put('ear' + 'lr'[x > 0], 'skin', HW(bv * [.045, .035, .070] + [x * .262, .01, -.01]), bf)
        self.put('nose', 'skin', HW(bv * [.062, .070, .052] * (1 + .10 * p['puff']) + [0, surf(0, -.035) - .030, -.035]), bf)
        for i, k in enumerate('lr'):
            x = (-1, 1)[i] * .108; e = np.array([x, surf(x, .055) + .052, .055]); r = .104; v, f = ball_vf(40); self.put('eye' + k, 'white', HW(v * r + e), f)
            gx, gz = np.clip(p['gaze'][0], -1, 1) * .62, np.clip(p['gaze'][1], -1, 1) * .55; G = rot(-gz, 0, gx) if True else None
            for nm, ma, a, rr, o in (('iris', 'iris', .56, 1.012, (0, 0)), ('pup', 'black', .33 * p['pupil'], 1.022, (0, 0)), ('spar', 'spark', .115, 1.034, (-.24, .26))):
                aa = np.linspace(0, a, 8); q = np.arange(28) * TAU / 28; dome = np.stack([np.sin(aa)[:, None] * np.cos(q), -np.cos(aa)[:, None] * np.ones(28), np.sin(aa)[:, None] * np.sin(q)], -1).reshape(-1, 3) @ rot(-o[1], 0, o[0]).T; self.put(nm + k, ma, HW(dome @ G.T * r * rr + e), [grid(8, 28)])
            for nm, up, el in (('lid', 1, p['lid'][i]), ('low', -1, p['low'][i])):
                n = np.array([0, math.sin(el), math.cos(el)]) * up; u = np.array([1., 0, 0]); w = np.cross(n, u); aa = np.linspace(1e-3, math.pi / 2, 14); q = np.arange(32) * TAU / 32; v = (np.cos(aa)[:, None, None] * n + np.sin(aa)[:, None, None] * (np.cos(q)[None, :, None] * u + np.sin(q)[None, :, None] * w)).reshape(-1, 3); v = np.vstack([v * 1.07, v[-32:] * 1.115, v[-32:] * 1.0]); tl = (-1, 1)[i] * p['tilt'] * up; self.put(nm + k, 'skin', HW(v @ rot(0, tl, 0).T * r + e), [grid(14, 32), grid(3, 32, at=13 * 32)])
            bh, ba = p['brow'][0], p['brow'][1]; q = np.linspace(-1, 1, 12); bx = x * 1.02 + q * .085; bz = .055 + .112 + .022 * bh + (-1, 1)[i] * q * -.045 * -ba - .018 * q * q; v, f = tube_vf(np.stack([bx, [min(surf(a, b), -.10) - .022 for a, b in zip(bx, bz)], bz], 1), .017 + .006 * (1 - q * q), 12); self.put('brow' + k, 'brow', HW(v), f)
        # the mouth
        w = .115 * p['wide']; q = np.linspace(-1, 1, 25); mz = -.150 + p['smile'] * .055 * (q * q - .45); mx = q * w; op = p['open']
        if op > .02:
            h = .012 + .085 * op; ang = np.arange(40) * TAU / 40; X = w * .92 * np.sign(np.cos(ang)) * np.abs(np.cos(ang)) ** .8; Zz = -.158 + np.sin(ang) * h * np.where(np.sin(ang) > 0, .55, 1.) + p['smile'] * .055 * ((X / w) ** 2 - .45); Y = np.array([surf(a, b * .92) for a, b in zip(X, Zz)]) - .008 - .02 * op; L = np.stack([X, Y, Zz], 1); c = L.mean(0); v = np.concatenate([L * (1 - u) + (c + [0, .06 * (u > .3) - .012, 0]) * u for u in (0, .35, .7, .98)]); self.put('mouth', 'mouth', HW(v), [grid(4, 40)]); v, f = tube_vf(np.vstack([L, L[:2]]), .011, 10, False); self.put('lip', 'lip', HW(v), f)
            if op > .25: self.put('tongue', 'tongue', HW(bv * [w * .55, .03, h * .42] + c + [0, -.004, -h * .52]), bf); 
            if p['smile'] > .3: t = L[(np.sin(ang) > .25)]; v = np.vstack([t + [0, .002, -.004], t + [0, .002, -.032]]); self.put('teeth', 'teeth', HW(v), [grid(2, len(t), False)])
        else: v, f = tube_vf(np.stack([mx, [surf(a, b) - .004 for a, b in zip(mx, mz)], mz], 1), .013 + .004 * (1 - q * q), 12); self.put('lip', 'lip', HW(v), f)
        if p['sweat'] > 0:
            for j, (x, z0) in enumerate(((-.20, .17), (.215, .10), (-.235, -.02))): u = (p['sweat'] * .7 + j * .37) % 1; z = z0 - .16 * u; self.put('sweat%d' % j, 'sweat', HW(bv * [.016, .013, .024 + .01 * u] + [x, surf(x, z) - .008, z]), bf)
        self.hat(HW); 
        for k, o in self.o.items():
            if k not in self.used: o.hide_render = True

    def hat(self, HW):
        k = self.hatk; bv, bf = ball_vf(40)
        if k in ('beanie', 'pompom'):
            v, f = ball_vf(64); b = v * HEAD * 1.075; low = b[:, 2] < .222; q = math.sqrt(1 - (.222 / HEAD[2] / 1.075) ** 2); m = np.linalg.norm(b[:, :2] / HEAD[:2] / 1.075, axis=1); b[low, :2] *= (np.minimum(m[low], q) / np.maximum(m[low], 1e-6))[:, None]; b[low, 2] = .222;      # below the brim the cap is a flat lid as wide as its own edge
            b[:, 2] = np.where(b[:, 2] > .222, .222 + (b[:, 2] - .222) * 2.05, b[:, 2]); an = np.arctan2(b[:, 1], b[:, 0]); b[:, :2] *= (1 + .022 * np.sin(an * 22))[:, None]; a = np.linspace(0, TAU, 210); r = HEAD * 1.03 * math.sqrt(1 - (.200 / HEAD[2]) ** 2); self.put('hat', 'hat', HW(b + [0, .012, 0]), f); v, f = tube_vf(np.stack([r[0] * 1.03 * np.cos(a), r[1] * 1.03 * np.sin(a) + .012, np.full(len(a), .243)], 1), .040 + .0055 * np.sin(a * 26), 14, False); self.put('roll', 'glove', HW(v), f)
            if k == 'pompom': self.put('pom', 'hat', HW(ball_vf(96)[0] * (1 + .07 * np.sin(ball_vf(96)[0] @ [23., 9, 4]) * np.sin(ball_vf(96)[0] @ [-7., 21, 6] + 1) + .05 * np.sin(ball_vf(96)[0] @ [5., -8, 26]))[:, None] * .085 + [0, .01, .475]), ball_vf(96)[1])
        elif k == 'cap':
            v, f = ball_vf(48); b = v * HEAD * 1.06; b[:, 2] = np.maximum(b[:, 2], .13); self.put('hat', 'hat', HW(b), f); v = bv * [.19, .17, .022] + [0, -.25, .150]; self.put('roll', 'hat', HW(v), bf)
        elif k == 'phones':
            a = np.linspace(-.05, math.pi + .05, 30); v, f = tube_vf(np.stack([.285 * np.cos(a), 0 * a + .01, .02 + .335 * np.sin(a)], 1), .018, 12); self.put('hat', 'hat', HW(v), f)
            for x in (-1, 1): self.put('cup%d' % x, 'hat', HW(bv * [.045, .085, .095] + [x * .285, .01, 0]), bf)
            self.hair(HW, .19)
        elif k == 'bun': self.hair(HW, .13); self.put('pom', 'hat', HW(bv * [.12, .12, .10] + [0, .05, .385]), bf)
        elif k == 'curl':
            r = np.random.RandomState(5)
            for i in range(26): a, z = i * 2.4, .10 + .20 * (i / 26); q = math.sqrt(max(0, 1 - (z / .33) ** 2)); y = .245 * q * math.sin(a) + .02; z += .06 * (y < -.05); self.put('c%d' % i, 'hat', HW(bv * r.uniform(.07, .09) + [.25 * q * math.cos(a), max(y, -.15), z + .03]), bf)
        elif k == 'brim': self.hair(HW, .10); a = np.linspace(0, TAU, 50); v, f = tube_vf([(0, .01, .16), (0, .01, .21), (0, .01, .32), (0, .01, .39)], [.25, .25, .23, .17], 40); self.put('hat', 'hat', HW(v), f); self.put('roll', 'hat', HW(bv * [.40, .38, .020] + [0, 0, .165]), bf)

    def hair(self, HW, z): v, f = ball_vf(48); b = v * HEAD * 1.055; line = z + .10 * np.clip(-b[:, 1] / .25, -1.6, 1); b[:, 2] = np.maximum(b[:, 2], np.where(line > .28, .28, line)); self.put('hair', 'brow', HW(b + [0, .006, 0]), f)


class Fish:
    """The other passenger. Shirt, tie, briefcase. He has done nothing wrong."""
    def __init__(self):
        M = mat; self.m = dict(body=M('fbody', '#5fa9b8', rough=.18, coat=1, metal=.25, bump=.10, scale=26), belly=M('fbelly', '#e9e3c8', rough=.2, coat=.9), fin=M('ffin', '#e8743b', rough=.3, coat=.7), white=M('fwhite', '#fffbe8', rough=.06, coat=1), iris=M('firis', '#ffc22e', rough=.1, coat=1), black=M('fblack', '#06060a', rough=.05, coat=1), spark=M('fspark', '#ffffff', emit=2.5), lip=M('flip', '#d98a8a', rough=.2, coat=1), shirt=M('fshirt', '#f7f7fb', rough=.6, coat=0), tie=M('ftie', '#e0263c', rough=.35, coat=.4), case=M('fcase', '#7a3f1d', rough=.35, coat=.6), gold=M('fgold', '#ffcf5a', rough=.2, metal=1), smell=haze('smell', '#9be23a', .55), fly=M('fly', '#15131c', rough=.3), wing=M('wing', '#dfe9ff', rough=.2)); self.o = {}

    def put(self, k, m, v, f):
        o = self.o.get(k)
        if o is None: o = self.o[k] = obj('fish_' + k, self.m[m]); o.visible_shadow = m != 'smell'
        fill(o.data, v, f); o.hide_render = False; self.used.add(k)

    def hide(self):
        for o in self.o.values(): o.hide_render = True

    def draw(self, at, rz=0., turn=0., gaze=0., blink=0., mouth=.2, pat=0., wave=0., smell=1., t=0., nod=0., s=1.):
        """Seated: `at` is the seat's middle. turn: his whole upper half towards the next seat. pat: how high the near fin is over that seat."""
        self.used = set(); bv, bf = ball_vf(40); A = np.asarray(at, float); R0 = rot(0, 0, rz); T = lambda v, yaw=0., nd=0.: (np.asarray(v, float) @ rot(nd, 0, yaw).T) @ R0.T * s + A
        # body: a worm of ovals, tail over the seat's edge, head up
        P = bez((0, -.40, -.16), (0, .10, -.02), (0, .02, .40), 22); P = np.vstack([P, bez((0, .02, .44), (0, .0, .70), (0, -.06, .92), 16)]); n = len(P); u = np.linspace(0, 1, n); r = np.interp(u, [0, .12, .35, .55, .72, .88, 1], [.05, .09, .19, .235, .235, .19, .10]); v, f = tube_vf(P, r, 48); q = np.clip((v[:, 2] - .35) / .3, 0, 1)[:, None]; v = v * [1.02, 1, 1]; tw = lambda v: (lambda k, a: np.c_[v[:, 0] * np.cos(a) - v[:, 1] * np.sin(a), v[:, 0] * np.sin(a) + v[:, 1] * np.cos(a), v[:, 2]])(0, turn * np.clip((np.asarray(v)[:, 2] - .15) / .4, 0, 1)); nodder = lambda v: np.asarray(v) + np.c_[0 * v[:, 0], -np.clip((v[:, 2] - .5), 0, 1) * nod, -np.clip((v[:, 2] - .5), 0, 1) * nod * .5]; Q = lambda v: T(tw(nodder(np.asarray(v, float))))
        self.put('body', 'body', Q(v), f); self.put('belly', 'belly', Q(bv * [.175, .12, .30] + [0, -.135, .60]), bf); self.put('shirt', 'shirt', Q(np.asarray(tube_vf(bez((0, .03, .16), (0, .04, .34), (0, .015, .50), 14), np.interp(np.linspace(0, 1, 14), [0, .5, 1], [.225, .258, .250]), 48)[0])), tube_vf(bez((0, 0, .16), (0, .04, .34), (0, .015, .5), 14), 1, 48)[1])
        a = np.linspace(0, TAU, 40); v, f = tube_vf(np.stack([.235 * np.cos(a), .245 * np.sin(a) + .01, .52 + .015 * np.sin(a)], 1), .032, 12, False); self.put('collar', 'shirt', Q(v), f)
        kn = np.array([0, -.262, .50]); self.put('knot', 'tie', Q(bv * [.045, .032, .038] + kn), bf); v = np.array([(x * w, y, z) for z, w, y in ((.49, .026, -.262), (.40, .045, -.272), (.27, .064, -.262), (.21, 0.004, -.245)) for x in (-1, 0, 1)]); v[1::3, 1] -= .018; self.put('tie', 'tie', Q(v), [grid(4, 3, False)])
        for x in (-1, 1):                                                 # a fish has its eyes at the sides; these two manage to look at you
            e = np.array([x * .165, -.115, .80]); self.put('eye%d' % x, 'white', Q(bv * .098 + e), bf); base = rot(0, 0, x * .55 + gaze * .7)
            for nm, ma, a, rr, o in (('i', 'iris', .72, 1.012, 0), ('p', 'black', .44, 1.024, 0), ('s', 'spark', .13, 1.036, .26)): aa = np.linspace(0, a, 8); q = np.arange(28) * TAU / 28; d = np.stack([np.sin(aa)[:, None] * np.cos(q), -np.cos(aa)[:, None] * np.ones(28), np.sin(aa)[:, None] * np.sin(q)], -1).reshape(-1, 3) @ rot(-o, 0, -o).T; self.put(nm + str(x), ma, Q(d @ base.T * .098 * rr + e), [grid(8, 28)])
            el = 1.0 - 2.1 * blink - .25; nn = np.array([0, math.sin(el), math.cos(el)]); uu = np.array([1., 0, 0]); w = np.cross(nn, uu); aa = np.linspace(1e-3, math.pi / 2, 12); q = np.arange(32) * TAU / 32; v = (np.cos(aa)[:, None, None] * nn + np.sin(aa)[:, None, None] * (np.cos(q)[None, :, None] * uu + np.sin(q)[None, :, None] * w)).reshape(-1, 3); self.put('lid%d' % x, 'body', Q(np.vstack([v * 1.08, v[-32:] * 1.0]) @ rot(0, 0, x * .55).T * .098 + e), [grid(13, 32)])
        h = .03 + .05 * mouth; a = np.linspace(0, TAU, 40); L = np.stack([.088 * np.cos(a), -.215 - .045 * np.cos(a * 1) * 0 - .03 * np.abs(np.sin(a)), .675 + h * np.sin(a)], 1); v, f = tube_vf(L, .027, 12, False); self.put('lips', 'lip', Q(v), f); self.put('mo', 'black', Q(bv * [.085, .03, h] + [0, -.215, .675]), bf)
        fan = lambda w, l, k: np.array([(x * w * (0.35 + .65 * y) * 1., .012 * math.sin(x * 9) * y, y * l * (1 - .10 * abs(x) ** 2)) for y in np.linspace(0, 1, 8) for x in np.linspace(-1, 1, 15)])
        def fin(k, w, l, at_, R): v = fan(w, l, k); v = np.vstack([v + [0, .012, 0], (v - [0, .012, 0])]); self.put(k, 'fin', Q(v @ R.T + at_), [grid(8, 15, False), grid(8, 15, False, 120)[:, ::-1]])
        fin('top', .13, .20, (0, .02, .93), rot(-.5, 0, math.pi / 2)); fin('tail', .24, .26, (0, -.40, -.14), rot(math.pi - .55 + .10 * math.sin(t * 4.7), 0, 0))
        fin('armr', .085, .30, (.215, -.10, .42), rot(2.2 - .5 * pat, -.55 - 1.5 * pat - 1.9 * wave - .30 * wave * math.sin(t * 9.4 * 2), 0)); fin('arml', .085, .27, (-.215, -.10, .40), rot(2.0, .35, 0))
        c = [(-.18, -.42, .14), (.18, -.42, .14)]; bx = ball_vf(24)[0]; b = np.sign(bx) * np.abs(bx) ** .22 * [.20, .062, .135] + [-.06, -.33, .165]; self.put('case', 'case', T(b), ball_vf(24)[1]); a = np.linspace(0, math.pi, 14); v, f = tube_vf(np.stack([-.06 + .055 * np.cos(a), 0 * a - .33, .297 + .045 * np.sin(a)], 1), .012, 10); self.put('handle', 'black', T(v), f)
        for x in (-.15, .03): self.put('lock%.2f' % x, 'gold', T(bv * [.022, .012, .018] + [x, -.392, .235]), bf)
        for k in range(5):
            if smell <= 0: break
            x0 = -.22 + .11 * k; y0 = .02 * (k % 2) + .02; z = np.linspace(0, 1, 26); ph = t * 2.4 + k * 1.9; wv = np.stack([x0 + .055 * np.sin(z * 9 - ph) * (.3 + z), y0 + .04 * np.cos(z * 7 - ph), 1.02 + z * (.42 + .12 * math.sin(k * 2.2)) * smell], 1); v, f = tube_vf(wv, .030 * smell * np.sin(math.pi * np.clip(z, .02, .98)) ** .7 + .002, 12, False); self.put('st%d' % k, 'smell', T(v), f)
        for k in range(3): a = t * (4.6 + k) + k * 2.1; c = np.array([.34 * math.cos(a), .24 * math.sin(a) - .05, 1.05 + .10 * math.sin(a * 1.7 + k) + .06 * k]); self.put('fly%d' % k, 'fly', T(bv * [.016, .022, .015] + c), bf); w = .5 + .5 * math.sin(t * 90 + k); self.put('wg%d' % k, 'wing', T(np.vstack([bv * [.020, .011, .002] + c + [.018, 0, .012 + .008 * w], bv * [.020, .011, .002] + c + [-.018, 0, .012 + .008 * w]])), [bf[0], bf[0] + len(bv)])
        for k, o in self.o.items():
            if k not in self.used: o.hide_render = True
