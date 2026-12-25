"""Small round people for the New York films: nobody in particular, no two alike. Metres, feet at z 0, facing +x, about 1.7 high.
Person: a passenger (coat, hat, bag, phone), laid again every frame by put(). Regular: the one on the bench, with a face that can act."""
import math
import numpy as np
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector
from .bl import Heap, Mat, lin, link, mesh, rgba
from .bird import ball, gloss, unit

SKIN = ['#f3c7a4', '#e2a87e', '#c98a5e', '#a06a45', '#7a4a32', '#5a3626', '#efb894', '#b87b52']
COAT = ['#e8505b', '#ffc233', '#2b8f86', '#5a7fd0', '#f2f0ea', '#d96fa8', '#7bbf5a', '#ff8f3d', '#8b6fd0', '#3fa9c9']
HAIR = ['#2a1a22', '#4a2e24', '#7a4a2a', '#c98f4a', '#8f8a94', '#a8452e']


def cloth(name='cloth'):
    m = Mat(name); c = m.attr('col'); P = m.obj(); a = m('ShaderNodeSeparateXYZ', Vector=P); w = m.math('MULTIPLY', m.math('SINE', m.math('MULTIPLY', m.math('ADD', a.outputs[2], m.math('MULTIPLY', a.outputs[1], .5)), 420.0)), m.math('SINE', m.math('MULTIPLY', m.math('ADD', a.outputs[1], a.outputs[0]), 420.0))); n = m.noise(P, 7, 5); c = m.mix(.5, c, m.mix(1.0, c, m.ramp(n, (.3, .6), (.7, 1.15)), 'MULTIPLY')); m.set(Base_Color=c, Roughness=.82, Sheen_Weight=.35, Sheen_Roughness=.45, Specular_IOR_Level=.2, Normal=m.bump(m.math('ADD', w, m.math('MULTIPLY', n, 3.0)), .22, .004)); return m.done()


def skin():
    m = Mat('skin'); c = m.attr('col'); n = m.noise(m.obj(), 18, 4); m.set(Base_Color=m.mix(.18, c, m.mix(1.0, c, m.ramp(n, (.3, .7), (.7, 1.1)), 'MULTIPLY')), Roughness=.46, Subsurface_Weight=.22, Subsurface_Scale=.03, Coat_Weight=.12, Coat_Roughness=.3); return m.done()


class Kit:
    def __init__(self): self.cloth = cloth(); self.skin = skin(); self.shine = gloss('shine', '#ffffff', .25, .7, vert=True); self.white = gloss('eye', '#fffaf0', .15, 1.0); self.black = gloss('pupil', '#120a18', .08, 1.0); self.hair = gloss('hair', '#ffffff', .5, .15, vert=True)


def egg(H, c, r, col, n=18, m=12, top=1.0, cut=None):
    """An ellipsoid into a heap; cut: keep only z above this share of its height (-1 .. 1)."""
    lo = -math.pi / 2 if cut is None else math.asin(cut); b = np.linspace(lo, math.pi / 2, m); H.lathe((0, 0, 0), [(max(1e-3, math.cos(t)), math.sin(t)) for t in b], col, n); H.v[-1] = H.v[-1] * np.array(r) + np.array(c)


def bend(a, c, l1, l2, out):
    """The joint between a and c: elbow or knee, pushed towards out."""
    a, c, out = np.array(a, float), np.array(c, float), np.array(out, float); d = c - a; L = min(np.linalg.norm(d), (l1 + l2) * .999); u = unit(d); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L + 1e-9); h = math.sqrt(max(0, l1 * l1 - x * x)); o = out - u * (out @ u); return a + u * x + unit(o) * h, a + u * L


def limb(a, j, c, r, k=9, n=10):
    t = np.linspace(0, 1, k)[:, None]; s = .5 * (np.where(t < .5, a + (j - a) * t * 2, j + (c - j) * (t * 2 - 1))) + .5 * ((1 - t) ** 2 * a + 2 * t * (1 - t) * (2 * j - (a + c) / 2) + t * t * c); T = unit(np.gradient(s, axis=0)); X = unit(np.cross(T, [.03, .06, 1.0]) + 1e-6); Y = np.cross(T, X); g = np.arange(n) * 2 * math.pi / n; R = np.interp(np.linspace(0, 1, k), np.linspace(0, 1, len(r)), r)[:, None, None]
    return (s[:, None] + R * (np.cos(g)[None, :, None] * X[:, None] + np.sin(g)[None, :, None] * Y[:, None])).reshape(-1, 3)


BALL = np.array([(math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b)) for b in np.linspace(-math.pi / 2, math.pi / 2, 7) for a in np.arange(10) * math.pi / 5])
def grid(o, k, n): return [(o + i * n + j, o + i * n + (j + 1) % n, o + (i + 1) * n + (j + 1) % n, o + (i + 1) * n + j) for i in range(k - 1) for j in range(n)]


class Person:
    def __init__(self, K, seed, parent, coat=None, hat=None, skin_=None, hair=None, big=1.0, prop='phone', bag=None, legs=None):
        g = np.random.RandomState(seed); self.K = K; self.root = link(bpy.data.objects.new('p%d' % seed, None)); self.root.parent = parent; self.body = link(bpy.data.objects.new('b', None)); self.body.parent = self.root; self.head = link(bpy.data.objects.new('h', None)); self.head.parent = self.body; self.head.location = (.015, 0, 1.37); self.wide = w = g.uniform(.94, 1.16); self.big = big * g.uniform(.90, 1.06); self.root.scale = (self.big,) * 3
        sk = self.sk = skin_ or SKIN[g.randint(8)]; co = self.co = coat or COAT[g.randint(10)]; hr = hair or HAIR[g.randint(6)]; hat = hat or ['beanie', 'crown', 'cap', 'bucket', 'none', 'bun', 'crown'][g.randint(7)]; self.lg = legs or ['#2f2a4a', '#4a3a5a', '#6a4a42', '#3a4f6a', '#cbb59a'][g.randint(5)]; self.phase = g.uniform()
        T = Heap(); prof = [(.17, .60), (.235, .62), (.243, .70), (.232, .84), (.228, .98), (.236, 1.10), (.215, 1.21), (.15, 1.285), (.075, 1.32), (.06, 1.36)]; T.lathe((0, 0, 0), prof, co, 28); v = T.v[-1]; v[:, 0] *= .84; v[:, 1] *= w; v[:, 0] += .05 * np.exp(-((v[:, 2] - .80) / .18) ** 2) * (v[:, 0] > 0); T.lathe((0, 0, 0), [(.246, .605), (.256, .62), (.256, .65), (.246, .665)], np.array(lin(co)) * .6, 28); T.v[-1] *= [.84, w, 1]
        for z in (.76, .90, 1.04, 1.17): egg(T, (.205 * (.98 if z < 1.1 else .9), 0, z), (.012, .02, .02), CREAM_, 8, 5)
        T.tube([(.205 * math.cos(a) * .52, .215 * math.sin(a) * .52, 1.315 + .012 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 22)], .040, self.scarf(g), 8)
        if bag if bag is not None else g.uniform() < .55: c = COAT[g.randint(10)]; egg(T, (-.27, 0, .98), (.115, .165, .235), c, 16, 10); egg(T, (-.36, 0, .90), (.05, .12, .10), np.array(lin(c)) * .7, 12, 8); [T.tube([(-.20, s * .13, 1.18), (-.02, s * .165, 1.285), (.17, s * .15, 1.12), (.12, s * .19, .86)], .017, np.array(lin(c)) * .6, 6) for s in (1, -1)]
        o = T.make('coat', K.cloth, True); o.parent = self.body
        S, Hh, Z = Heap(), Heap(), Heap(); egg(S, (0, 0, .155), (.150, .146, .178), sk, 24, 16); egg(S, (.02, 0, .085), (.128, .122, .105), sk, 20, 12); egg(S, (.155, 0, .118), (.034, .027, .030), np.array(lin(sk)) * [1.02, .86, .82], 12, 8); [egg(S, (-.005, s * .148, .14), (.026, .018, .036), sk, 10, 7) for s in (1, -1)]; [egg(S, (.098, s * .072, .088), (.040, .036, .032), np.array(lin(sk)) * [1.03, .78, .72], 12, 8) for s in (1, -1)]
        self.hats(Hh, Z, hat, hr, g); o = S.make('face', K.skin, True); o.parent = self.head; self.headparts = [o]
        if Hh.n: o = Hh.make('hair', K.hair, True); o.parent = self.head
        if Z.n: o = Z.make('hat', K.cloth, True); o.parent = self.head
        self.eyes = []; self.face(g, hr)
        self.f = []; n = 0; C = []
        for col, k, m in ((co, 9, 10), (co, 9, 10), (self.lg, 9, 10), (self.lg, 9, 10)): self.f += grid(n, k, m); n += k * m; C += [lin(col)] * (k * m)
        for col in (sk, sk, '#3a2a3a', '#3a2a3a'): self.f += grid(n, 7, 10); n += 70; C += [lin(col)] * 70
        self.limbs = mesh('limbs', np.zeros((n, 3)), np.array(self.f), K.cloth, col=np.array(C), smooth=True); self.limbs.parent = self.root; self.phone = None
        if prop == 'phone': P = Heap(); P.box((0, 0, -.075), (.014, .078, .15), '#2a2436'); P.box((.0075, .022, .035), (.006, .022, .022), '#8f86a8'); self.phone = P.make('phone', K.shine); self.phone.parent = self.root
        self.put()

    def scarf(self, g): return COAT[g.randint(10)]

    def hats(self, H, Z, hat, hr, g):
        cap_ = lambda c, k=1.06, cut=-.05: (egg(H, (-.018, 0, .165), (.150 * k, .150 * k, .182 * k), c, 24, 12, cut=cut))
        if hat in ('none', 'bun', 'crown', 'cap', 'bucket'):
            egg(H, (-.040, 0, .175), (.150, .158, .182), hr, 22, 14, cut=-.55 if g.uniform() < .5 else -.1); H.v[-1][:, 0] = np.where((H.v[-1][:, 0] > .07) & (H.v[-1][:, 2] < .25), .07, H.v[-1][:, 0]); egg(H, (.055, .02, .300), (.090, .105, .045), hr, 14, 8)
            if hat == 'bun': egg(H, (-.12, 0, .33), (.062, .062, .058), hr, 12, 8)
        if hat == 'beanie':
            c = COAT[g.randint(10)] if not hasattr(self, 'hatcol') else self.hatcol; egg(Z, (-.012, 0, .185), (.162, .160, .200), c, 26, 12, cut=.12); a = np.linspace(0, 2 * math.pi, 40); Z.tube([(-.012 + .162 * math.cos(t), .160 * math.sin(t), .222) for t in a], .030, np.array(lin(c)) * .82, 8); egg(Z, (-.02, 0, .405), (.045, .045, .042), CREAM_, 12, 8); egg(H, (-.03, 0, .13), (.150, .154, .12), hr, 20, 10); H.v[-1][:, 0] = np.minimum(H.v[-1][:, 0], .035)
        if hat == 'cap': c = COAT[g.randint(10)]; egg(Z, (-.01, 0, .205), (.160, .158, .165), c, 24, 10, cut=.1); egg(Z, (.150, 0, .222), (.105, .105, .014), c, 18, 6)
        if hat == 'bucket': c = COAT[g.randint(10)]; Z.lathe((-.01, 0, .20), [(.235, -.03), (.172, .035), (.150, .13), (.135, .165), (.01, .175)], c, 24)
        if hat == 'crown':                                          # the green foam one from the gift shop
            c = '#58b79c'; Z.lathe((-.005, 0, .215), [(.160, 0), (.176, 0), (.180, .055), (.164, .055), (.160, 0)], c, 28)
            for k in range(7): a = math.radians(-78 + 26 * k); d = np.array([math.cos(a) * .62, math.sin(a), .78]); q = np.array([.165 * math.cos(a), .165 * math.sin(a), .26]); Z.tube([q, q + unit(d) * .10, q + unit(d) * .19], [.026, .016, .002], c, 8)

    def face(self, g, hr):
        for s in (1, -1): ball('w', .031, self.K.white, self.head, loc=(.124, s * .053, .168), scale=(.62, .9, 1.12), n=16); o = ball('d', .0175, self.K.black, self.head, loc=(.140, s * .053, .168), scale=(.5, 1, 1.1), n=14); self.eyes.append(o)
        B = Heap(); [B.tube([(.128, s * .030, .222 + g.uniform(-.004, .006)), (.132, s * .055, .234), (.112, s * .085, .224)], [.007, .010, .005], hr, 6) for s in (1, -1)]; o = B.make('brow', self.K.hair, True); o.parent = self.head; self.brow = o; self.mouth = ball('m', .030, gloss('mouth', '#6a1f2e', .4, .3), self.head, loc=(.128, 0, .062), scale=(.45, 1.0, .75), n=16)

    def put(self, at=(0, 0, 0), turn=0.0, lean=0.0, side=0.0, hands=None, step=None, stride=.30, head=(0, 0), hop=0.0, wow=.3, sit=None, twist=0.0, phone=None):
        """at: where his feet are; turn: the way he faces (degrees from x); lean forward, side to his left (radians); hands: ((x, y, z), ...) left and right, his own frame; step: phase of a run in turns, None standing."""
        q = Quaternion((0, 0, 1), math.radians(turn)) @ Quaternion((1, 0, 0), -side) @ Quaternion((0, 1, 0), lean); self.root.location = Vector(at) + Vector((0, 0, hop)); self.root.rotation_mode = 'QUATERNION'; self.root.rotation_quaternion = q; self.q = q; w = self.wide; self.body.rotation_euler = (0, 0, twist)
        self.head.rotation_euler = Euler((0, -math.radians(head[1]), math.radians(head[0])), 'XYZ'); self.mouth.scale = (.45, .75 + .3 * wow, .22 + .9 * wow); hands = ((.10, .30, .70), (.10, -.30, .70)) if hands is None else hands; L = []; feet = []
        for i, s in enumerate((1, -1)): sh = np.array([0, s * .215 * w, 1.20]); a = rz(twist); sh = a @ sh; h = np.array(hands[i], float); j, h = bend(sh, h, .27, .27, a @ np.array([-.35, s * .9, -.75])); L.append(limb(sh, j, h, [.072, .070, .062, .056, .054])); feet.append(h)
        for i, s in enumerate((1, -1)):
            hip = np.array([0, s * .095 * w, .70])
            if sit is not None: ft = np.array([sit[0], s * .13, sit[1]]); k, ft = bend(np.array([.02, s * .11, .70]), ft, .40, .42, (1, s * .1, .6)); hip = np.array([-.02, s * .11, .70])
            elif step is None: ft = np.array([.01, s * .11 * w, .06])
            else: p = 2 * math.pi * (step + .5 * i); ft = np.array([math.sin(p) * stride, s * (.11 * w - .07 * stride), .06 + max(0, math.cos(p)) * .60 * stride])
            k, ft = (k, ft) if sit is not None else bend(hip, ft, .33, .33, (1, 0, .1)); L.append(limb(hip, k, ft, [.105, .098, .083, .072, .066])); feet.append(ft)
        L += [BALL * [.056, .046, .060] + feet[0], BALL * [.056, .046, .060] + feet[1]] + [BALL * [.125, .058, .052] + feet[i] + [.045, 0, -.012] for i in (2, 3)]; self.limbs.data.vertices.foreach_set('co', np.concatenate(L).astype('f4').ravel()); self.limbs.data.update(); self.hand = feet[:2]
        if self.phone: self.phone.hide_render = phone is None; self.phone.location = np.array(phone if phone is not None else (0, 0, 0)); return


CREAM_ = '#f4e6da'
def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


class Regular(Person):
    """He takes this boat every day."""
    hatcol = '#c8452f'
    def __init__(self, K, parent): super().__init__(K, 77, parent, coat='#46507e', hat='beanie', skin_='#d99c74', hair='#b9b2bd', big=1.0, prop=None, bag=False, legs='#4a3b3a'); self.root.scale = (1.06,) * 3; self.wide = 1.12
    def scarf(self, g): return '#ffc233'
    def face(self, g, hr):
        self.lids, self.aims = [], []; lid = gloss('lid', '#c98a64', .5, .1, .1)
        for s in (1, -1):
            e = link(bpy.data.objects.new('eye', None)); e.parent = self.head; e.location = (.108, s * .056, .170); ball('w', .041, self.K.white, e, n=24); a = link(bpy.data.objects.new('aim', None)); a.parent = e; ball('p', .0422, self.K.black, a, cap=26, n=20); ball('s', .006, gloss('sp', '#ffffff', .1), a, loc=(.041, .010, .014), n=8); l = link(bpy.data.objects.new('lid', None)); l.parent = e; ball('l', .0450, lid, l, cap=90, n=24); self.lids.append(l); self.aims.append(a)
        self.brows = []
        for s in (1, -1): B = Heap(); B.tube([(0, -s * .026, 0), (.010, 0, .008), (-.006, s * .030, -.002)], [.010, .014, .007], hr, 8); o = B.make('brow', self.K.hair, True); o.parent = self.head; o.location = (.140, s * .058, .232); self.brows.append((o, s))
        self.tache = []
        for s in (1, -1): M = Heap(); M.tube([(0, 0, 0), (-.008, s * .030, -.008), (-.030, s * .062, -.022)], [.017, .015, .003], hr, 8); o = M.make('tache', self.K.hair, True); o.parent = self.head; o.location = (.158, s * .004, .088); self.tache.append((o, s))
        self.lip = mesh('lip', np.zeros((9 * 8, 3)), np.array(grid(0, 9, 8)), gloss('lip', '#8a3a34', .5, .2), smooth=True); self.lip.parent = self.head; self.mouth = ball('m', .001, self.K.black, self.head)
    def act(self, look=(0, 0), lid=.45, brow=0.0, smile=0.0):
        for a in self.aims: a.rotation_euler = Euler((0, -math.radians(look[1]), math.radians(look[0])), 'XYZ')
        for l in self.lids: l.rotation_euler = (0, math.radians(-160 + 120 * lid), 0)
        for o, s in self.tache: o.rotation_euler = (s * .42 * smile, 0, 0); o.location.z = .088 + .006 * smile
        for o, s in self.brows: o.location.z = .226 + .007 * brow; o.rotation_euler = (s * (.10 - .25 * brow), 0, 0)
        x = np.linspace(-1, 1, 9); wid = .040 + .026 * smile; p = np.stack([.146 - .034 * x * x, x * wid, .046 - .012 * smile + (x * x - .3) * .040 * smile], 1); T = unit(np.gradient(p, axis=0)); X = unit(np.cross(T, [1, .1, 0.0])); Y = np.cross(T, X); r = np.sin(np.linspace(.35, math.pi - .35, 9)) * (.0095 + .003 * smile); g = np.arange(8) * math.pi / 4; self.lip.data.vertices.foreach_set('co', (p[:, None] + r[:, None, None] * (np.cos(g)[None, :, None] * X[:, None] + np.sin(g)[None, :, None] * Y[:, None])).astype('f4').ravel()); self.lip.data.update()
