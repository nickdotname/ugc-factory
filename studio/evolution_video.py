#!/usr/bin/env python3
"""digital.petri.dish, style `evolution` (2026-12-24, Dylan: "evolution from a microbe to a human, or something weird"): "this is your grandparent."
One living cell under a microscope becomes, in one unbroken 3D morph, a colony, a worm, a fish, a lobe-finned fish that hauls out on the song's drop, a
land animal, a mammal, a primate, an ape, an early human and you, on your phone; the camera goes into the phone, where this film is starting.

    python studio/evolution_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,200,-10        (it finds its own stretch of the song)
    ... CHUNK.mkv --part 0,170     only those frames (no sound);   ... OUT.mp4 --join a.mkv,b.mkv     joins them and lays the song under

How it morphs: every stage is the SAME 57 bones (seven of the back, skull, snout, jaw, tail, four limbs with four digits each, fins, ears, hair), only put
elsewhere, so a fin's bones really become a hand's. studio/shaders/evolution.glsl draws them as one signed distance field. A stage a bar; STAGES has
the dates and their sources. The animals are relatives and stand-ins, and the film says so: nobody's exact ancestor, and no living species."""
from onewait import *
import gl

N = 57; SP, HD, SN, JW, NS, TL, LB, EA, DF, TF, HA, CH, HP = 0, 7, 8, 9, 10, 11, 16, 44, 46, 48, 50, 55, 56
LINE, LAST, NOTE = 'this is your\ngrandparent.', 'and you\u2019re\nlate for work.', 'relatives and stand-ins, not exact ancestors'
# key, age in years, words under the counter, source of the date (docs/brain/styles.md says which were opened)
STAGES = [('cell', 4.0e9, 'a cell like this', 'Moody et al. 2024, Nature Ecology & Evolution: the last common ancestor of all life, about 4.2 (4.09 to 4.33) billion years'),
          ('colony', 950e6, 'cells that stayed together', 'the split of animals and choanoflagellates, about 950 million (a molecular-clock estimate; Wikipedia, Timeline of human evolution)'),
          ('worm', 555e6, 'something like Ikaria', 'Evans et al. 2020, PNAS (UC Riverside release): Ikaria wariootia, about 555 million'),
          ('fish', 518e6, 'something like Haikouichthys', 'Natural History Museum, London, prehistoric fish timeline: 518 million'),
          ('lobefin', 375e6, 'something like Tiktaalik', 'Natural History Museum, London, prehistoric fish timeline: 375 million'),
          ('crawl', 375e6, 'something like Tiktaalik', 'as above'),
          ('land', 318e6, 'something like Hylonomus', 'Hylonomus, Joggins, Nova Scotia: between 330 and 300 million (Wikipedia, Timeline of human evolution), usually given as about 318'),
          ('mammal', 160e6, 'something like Juramaia', 'Luo et al. 2011, Nature 476: Juramaia sinensis, about 160 million'),
          ('primate', 55e6, 'something like Archicebus', 'Ni et al. 2013, Nature 498: Archicebus achilles, about 55 million'),
          ('ape', 18e6, 'something like Ekembo', 'Ekembo (once Proconsul), Rusinga and Mfangano, Kenya: about 18 million (McNulty et al. 2015, J. Hum. Evol.)'),
          ('erectus', 1.5e6, 'Homo erectus', 'Natural History Museum, London: from about 2 million to at least 250,000 years ago'),
          ('person', 0, 'you', '')]
#           place, water level, ground, camera: look-at height, half height seen, tilt
PLACE = dict(cell=(0, -9, 0, 1.02, 2.15, .30), colony=(0, -9, 0, 1.0, 2.35, .26), worm=(1, 9, 0, .16, 1.85, .20), fish=(1, 9, 0, .95, 2.35, .03), lobefin=(1, 3.6, 0, .60, 2.65, .06), crawl=(2, .20, 0, .18, 2.5, .14),
             land=(3, -9, 0, .20, 2.1, .13), mammal=(4, -9, 0, .55, 2.05, .06), primate=(5, -9, -5, .78, 2.3, .04), ape=(6, -9, 0, .75, 2.35, .06), erectus=(7, -9, 0, 1.05, 3.25, .03), person=(8, -9, 0, 1.12, 3.4, .05))
GROW = dict(cell=dict(rim=1), colony=dict(rim=.55), worm=dict(sea=.8), fish=dict(sea=1), lobefin=dict(sea=.6), crawl=dict(reed=1), land=dict(fern=1, trunk=1), mammal=dict(fern=.7, dino=1), primate=dict(branch=1), ape=dict(trunk=1, fern=.6), erectus=dict(acacia=1, grass=1), person=dict(room=1))
KINDS = ['rim', 'sea', 'fern', 'trunk', 'branch', 'acacia', 'grass', 'dino', 'room', 'reed']
#            sun from, its colour, sky, ground light, fog, density
LIGHT = {0: ((-.35, .85, .45), (1.1, 1.15, 1.05), (.70, .78, .72), (.55, .62, .55), (1.65, 1.75, 1.60), .012), 1: ((.15, .95, .35), (1.6, 1.62, 1.35), (.25, .40, .45), (.22, .26, .22), (.05, .32, .42), .045),
         2: ((-.62, .42, .58), (2.35, 1.62, 1.02), (.42, .50, .62), (.22, .17, .13), (.93, .72, .56), .022), 3: ((-.30, .72, .52), (1.95, 1.85, 1.20), (.30, .42, .28), (.13, .13, .07), (.52, .68, .42), .040),
         4: ((-.55, .62, .30), (1.15, 1.50, 2.20), (.26, .38, .64), (.07, .10, .13), (.07, .14, .24), .030), 5: ((-.25, .80, .50), (2.10, 1.98, 1.25), (.40, .54, .32), (.17, .24, .09), (.66, .82, .48), .030),
         6: ((.10, .66, .70), (2.05, 1.72, 1.08), (.40, .45, .36), (.22, .19, .10), (.80, .78, .52), .028), 7: ((-.70, .20, -.69), (2.90, 1.62, .74), (.26, .22, .26), (.15, .09, .05), (1.02, .60, .30), .030),
         8: ((-.30, .62, -1.0), (2.7, 2.05, 1.35), (.95, .92, .92), (.52, .42, .34), (.92, .86, .78), .004)}
v3 = lambda *a: np.array(a, np.float64)
unit = lambda v: v / max(np.linalg.norm(v), 1e-9)
S, C, PI = math.sin, math.cos, math.pi
def lerp(a, b, u): return a + (b - a) * u
def smooth(a, b, x): return ease((x - a) / (b - a))
def rotz(v, a): return v3(v[0] * C(a) - v[1] * S(a), v[0] * S(a) + v[1] * C(a), v[2])
def roty(v, a): return v3(v[0] * C(a) + v[2] * S(a), v[1], -v[0] * S(a) + v[2] * C(a))
def pulse(b, w=.35): f = (b + .16) % 1.0; return ease(f / .2) * math.exp(-max(0, f - .16) / w) * (1 - ease((f - .85) / .15))      # a push that peaks on every beat


def knee(a, c, l1, l2, pole):
    """Where the middle joint goes between a and c, bent towards pole; c is pulled in when it is out of reach."""
    d = c - a; L = np.linalg.norm(d); M = (l1 + l2) * .995
    if L > M: c = a + d * M / L; L = M
    u = unit(c - a); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(l1 * l1 - x * x, 0)); q = pole - u * np.dot(pole, u); return a + u * x + unit(q) * h, c


class Pose:
    """57 bones, two eyes and what the skin is like. Everything not placed sits inside the body, so it can grow out of it."""
    def __init__(self, col, fur=0., k=.12, belly=0.):
        self.A = np.zeros((N, 3)); self.B = np.zeros((N, 3)); self.r = np.full((N, 2), .02); self.n = np.tile(v3(0, 0, 1), (N, 1)); self.f = np.ones(N); self.k = np.full(N, k); self.col = np.tile(np.array([*col, fur], float), (N, 1)); self.m = np.zeros((N, 4)); self.belly = np.full(N, belly); self.set = set()
        self.E = np.zeros((2, 4)); self.gaze = v3(1, 0, 0); self.up = v3(0, 1, 0); self.fw = v3(1, 0, 0); self.hp = v3(0, 0, 0); self.v = dict(iris=(.3, .2, .1), lid=0., pup=.55, glass=0., nuc=0., wet=.15, scale=0., stripe=0., spot=0., gill=0., hs=0., mouth=0.); self.phone = None

    def bone(self, i, a, b, ra, rb=None, n=None, f=1., k=None, col=None, fur=None, cloth=None, belly=None):
        self.A[i], self.B[i] = a, b; self.r[i] = ra, ra if rb is None else rb; self.f[i] = f; self.set.add(i)
        if n is not None: self.n[i] = unit(n)
        if k is not None: self.k[i] = k
        if col is not None: self.col[i, :3] = col
        if fur is not None: self.col[i, 3] = fur
        if cloth is not None: self.m[i, 0] = cloth
        if belly is not None: self.belly[i] = belly

    def chain(self, i, pts, rs, **k):
        for j in range(len(pts) - 1): self.bone(i + j, pts[j], pts[j + 1], rs[j], rs[j + 1], **k)

    def digits(self, l, a, tips, r, r1=None, **k):
        for j, t in enumerate(tips): self.bone(LB + 7 * l + 3 + j, a if np.ndim(a) == 1 else a[j], t, r, r1 or r * .7, **k)

    def head(self, H, fw, up, skull, snout, eye, jaw=None, nose=None, ears=None, look=0., tuck=0.):
        """skull (r, back), snout (length, r0, r1, drop), eye (fwd, up, side, r), ears (up, back, side, length, r, flat)"""
        fw = unit(fw); up = unit(up - fw * np.dot(up, fw)); sd = np.cross(fw, up); self.fw, self.up, self.hp = fw, up, H; P = lambda x, y, z: H + fw * x + up * y + sd * z; self.P = P
        r, bk = skull; self.bone(HD, P(-bk, .02 * r, 0), P(.12 * r, 0, 0), r * .96, r)
        L, a, b, dr = snout; self.bone(SN, P(r * .35, -dr * .5, 0), P(r * .55 + L, -dr, 0), a, b)
        if jaw: jl, ja, jb, jd = jaw; self.bone(JW, P(0, -jd, 0), P(jl, -jd - dr * .45, 0), ja, jb)
        else: self.bone(JW, P(0, -.2 * r, 0), P(r * .5 + L * .8, -dr - b * .4, 0), a * .7, b * .7)
        q = nose or (r * .55 + L + b * .55, -dr + b * .35, b * .42); self.bone(NS, P(q[0] - q[2] * .5, q[1], 0), P(*q[:2], 0), q[2], k=.03)
        x, y, z, er = eye; self.E[0] = [*P(x, y, z), er]; self.E[1] = [*P(x, y, -z), er]; self.gaze = unit(fw * C(look) + sd * S(look))
        for s, i in ((1, EA), (-1, EA + 1)):
            if ears: u, bb, z, l, er_, f = ears; a = P(-bb, u, z * s); self.bone(i, a, a + (up * .85 + sd * s * .45 - fw * .25) * l, er_, er_ * .72, n=fw * .8 + sd * s * .5, f=f, k=.05)
            else: self.bone(i, P(-.1 * r, 0, .3 * r * s), P(-.1 * r, 0, .3 * r * s), .5 * r)

    def fill(self):
        """Bones nobody placed go inside the bone they would grow from."""
        par = {**{TL + j: SP + 6 for j in range(5)}, EA: HD, EA + 1: HD, DF: SP + 2, DF + 1: SP + 4, TF: TL + 4, TF + 1: TL + 4, CH: SP + 2, HP: SP + 6, **{HA + j: HD for j in range(5)}}
        for i in range(N):
            if i in self.set: continue
            p = par.get(i, SP + 1 if LB <= i < LB + 14 else SP + 5); c = self.B[p] if i in (TF, TF + 1) or TL <= i < TL + 5 else (self.A[p] + self.B[p]) / 2; self.A[i] = c - v3(.01, 0, 0); self.B[i] = c + v3(.01, 0, 0); self.r[i] = self.r[p].min() * .5; self.k[i] = .05; self.col[i] = self.col[p]; self.m[i] = self.m[p]; self.belly[i] = self.belly[p]
        return self


# ------------------------------------------------------------------ the stages; b: beats since the film began, w: how far the ground has run
CELLC = (.60, .86, .74)
def cell(b, w):
    p = Pose(CELLC, k=.03); sw = .10 * S(b * PI / 2); c = v3(.05, 1.12 + .05 * S(b * PI), -.12); ax = roty(rotz(v3(1, 0, 0), .30 + sw), 1.05); q = 1 + .05 * pulse(b)
    a, d = c - ax * .40 / q, c + ax * .40 / q
    for i in range(N): p.bone(i, a, d, .47 * q, .44 * q)
    pts = [a - ax * .45]                                                 # what it swims with
    for j in range(5): t = (j + 1) / 5; pts.append(a - ax * (.45 + 1.15 * t) + v3(0, 1, 0) * .22 * t * S(b * PI * 1.0 - j * 1.25) + v3(.9, 0, .4) * .16 * t * C(b * PI - j * 1.25))
    p.chain(TL, pts, [.05, .038, .034, .03, .026, .02], k=.10); p.hp = c; p.v.update(glass=1., nuc=0.); return p

_BALL = None
def colony(b, w, level=None):
    """The same cell, divided again and again, on the beat: bone i follows the cell it will be in."""
    global _BALL
    if _BALL is None:
        g = PI * (3 - 5 ** .5); P = [v3(math.sqrt(1 - y * y) * C(j * g), y, math.sqrt(1 - y * y) * S(j * g)) for j in range(N) for y in [1 - 2 * (j + .5) / N]]; lv = [[list(range(N))]]
        for d in range(5):
            nx = []
            for g_ in lv[-1]:
                q = np.array([P[i] for i in g_]); ax = int(np.argmax(np.ptp(q, 0))) if len(g_) > 1 else 0; o = sorted(g_, key=lambda i: P[i][ax]); h = len(o) // 2; nx += [o[:h], o[h:]] if h else [o]
            lv.append(nx)
        lv.append([[i] for i in range(N)]); _BALL = []
        for L in lv:
            c = np.zeros((N, 3)); r = np.zeros(N)
            for g_ in L: m = np.mean([P[i] for i in g_], 0); m = m * (0 if len(L) == 1 else (.80 / max(np.linalg.norm(m), .3) if len(L) > 4 else .62 / max(np.linalg.norm(m), .3))); c[g_] = m; r[g_] = {1: .80, 2: .62, 4: .50, 8: .42}.get(len(L), .33 if len(L) <= 16 else .245 if len(L) <= 32 else .165)
            _BALL.append((c, r))
    if level is None: level = min(6., max(0., (b - 3.75) * 2.9))
    l0 = min(int(level), 5); u = ease(min(1., (level - l0) * 1.25)); c = lerp(_BALL[l0][0], _BALL[l0 + 1][0], u); r = lerp(_BALL[l0][1], _BALL[l0 + 1][1], u); p = Pose(CELLC, k=.05); o = v3(0, 1.15 + .05 * S(b * PI), 0); a = b * .35; br = 1 + .04 * pulse(b)
    for i in range(N): q = roty(c[i] * br, a) + o; p.bone(i, q, q + v3(.004, 0, 0), r[i], col=lerp(np.array(CELLC), np.array((.70, .84, .60) if i % 3 else (.86, .78, .55)), level / 6))
    p.hp = o; p.v.update(glass=1., nuc=smooth(1., 4., level)); return p

def wave(L, n, x0, y, amp, ph, k=2.2, grow=lambda t: .3 + .7 * t):
    """A back from the head (t=0) to the tail (t=1), with a wave running down it."""
    return [v3(x0 - L * t, y(t) if callable(y) else y, amp * grow(t) * S(ph - k * t)) for t in np.linspace(0, 1, n)]

def worm(b, w):
    p = Pose((.40, .33, .13), k=.08, belly=.5); ph = b * PI; pts = wave(3.3, 13, 1.45, lambda t: .22 + .17 * max(0, 1 - t * 4.5) * (1 + .7 * S(b * PI)), .40, ph, 8.0, lambda t: .55 + .45 * S(t * PI)); per = lambda t: 1 + .15 * S(b * 2 * PI - t * 17)
    rs = [(.035 + .135 * max(S(min(1, t * .96 + .06) * PI), 0) ** .8) * per(t) for t in np.linspace(0, 1, 13)]; H = pts[0]
    p.bone(HD, pts[0], pts[1], rs[0], rs[1]); p.chain(SP, pts[1:9], rs[1:9]); p.chain(TL, pts[8:13] + [pts[12] - v3(.04, 0, 0)], rs[8:13] + [.03]); p.bone(SN, H, H + v3(.08, .01, 0), .05, .03); p.bone(JW, H, H + v3(.05, -.02, 0), .045, .03); p.bone(NS, H, H + v3(.1, 0, 0), .03); p.hp = H; p.v.update(wet=.7, spot=.35, stripe=1.)
    p.E[:, :3] = [H + v3(.12, .06, .08), H + v3(.12, .06, -.08)]; p.E[:, 3] = .0; return p

def finned(p, pts, rs, f, y0): p.chain(SP, pts[:8], rs[:8], f=f); p.chain(TL, pts[7:13], rs[7:13], f=f * .9)

def fish(b, w):
    p = Pose((.38, .46, .42), k=.10, belly=.9); go = .75 + .5 * pulse(b); ph = b * 2 * PI * .75; y0 = 1.20 + .07 * S(b * PI / 2); pts = wave(2.75, 13, 1.02, lambda t: y0 + .03 * S(b * PI + 2 * t), .36 * go, ph, 4.6, lambda t: .10 + .9 * t * t); T = np.linspace(0, 1, 13)
    rs = [.05 + .37 * (S(min(1., (t * .86 + .13)) * PI) ** .8) * (1 - .35 * t) for t in T]; finned(p, pts, rs, .56, y0); H = pts[0] + v3(.12, -.02, 0); fw = unit(pts[0] - pts[2]); p.head(H, fw, v3(0, 1, 0), (.21, .16), (.12, .17, .10, .05), (.13, .08, .125, .062), look=.2 * S(b * PI))
    U = v3(0, 1, 0); p.bone(DF, pts[3] + U * .28, pts[6] + U * .42, .10, .16, f=.12, k=.10, col=(.56, .74, .66)); p.bone(DF + 1, pts[6] + U * .34, pts[10] + U * .22, .17, .12, f=.12, k=.10, col=(.56, .74, .66)); t = pts[12]; d = unit(pts[12] - pts[10])
    p.bone(TF, pts[11], t + d * .32 + U * .30, .10, .10, f=.14, k=.10, col=(.62, .76, .62)); p.bone(TF + 1, pts[11], t + d * .30 - U * .24, .10, .08, f=.14, k=.10, col=(.62, .76, .62))
    for l, s in ((0, 1), (1, -1), (2, 1), (3, -1)):                      # a fold along the belly, where fins will be
        q = pts[3 if l < 2 else 6]; a = q - U * .24 + v3(0, 0, .06 * s); e = a + v3(-.45, -.08, .03 * s); p.bone(LB + 7 * l, a, lerp(a, e, .4), .05, .04, f=.4); p.bone(LB + 7 * l + 1, lerp(a, e, .4), lerp(a, e, .7), .04, .035, f=.4); p.bone(LB + 7 * l + 2, lerp(a, e, .7), e, .035, .03, f=.4); p.digits(l, lerp(a, e, .7), [e + v3(-.02 * j, 0, 0) for j in range(4)], .03)
    p.v.update(iris=(.62, .58, .42), wet=.9, stripe=.8, gill=1., pup=.62); return p

FIN = (.30, .24, .12)
def fin(p, l, a, m, e, s, spread, r=.13):
    """A fleshy fin: upper arm, forearm, wrist, and rays that fan out from it."""
    p.chain(LB + 7 * l, [a, m, e, e + unit(e - m) * .10], [r * 1.15, r, r * .85, r * .7], k=.12); d = unit(e - m); o = unit(v3(-.9, 0, .25 * s) + d * .2); q = unit(np.cross(d, o)); p.digits(l, e, [e + unit(d * C(g) + o * S(g)) * spread * (1 - .12 * abs(j - 1)) for j, g in enumerate((-.25, .25, .75, 1.25))], .085, .06, n=q, f=.30, k=.13, col=FIN)

def lobefin(b, w, land=0.):
    p = Pose((.27, .29, .17), k=.13, belly=.85); go = .7 + .5 * pulse(b); ph = b * PI * 1.25; T = np.linspace(0, 1, 13); st = (b % 2) / 2; y0 = lerp(.98 + .05 * S(b * PI / 2), .42, land); push = S(PI * ((b + .4) % 1.)) ** 2 * land
    base = lambda t: y0 + land * (.24 * push * max(0, 1 - t * 2.2) - .14 * smooth(.45, 1., t)); pts = wave(3.1, 13, .85, base, lerp(.34 * go, .20, land), ph if not land else b * PI, lerp(4.2, 3.4, land), lambda t: .10 + .9 * t); rs = [.22, .29, .33, .34, .33, .31, .28, .24, .19, .15, .11, .08, .05]
    p.chain(SP, pts[:8], rs[:8], f=1.12); p.chain(TL, pts[7:13], rs[7:13], f=.7); fw = unit(unit(pts[0] - pts[2]) + v3(0, .20 * push + .05 * land, .12 * S(b * PI) * land)); H = pts[0] + fw * .22 + v3(0, .05, 0)
    p.head(H, fw, v3(0, 1, 0), (.26, .14), (.46, .22, .15, .06), (.12, .21, .125, .068), jaw=(.62, .19, .13, .09), look=.3 * S(b * PI)); p.f[SN] = 1.5; p.f[JW] = 1.5; p.f[HD] = 1.15; U = v3(0, 1, 0); d = unit(pts[12] - pts[10])
    p.bone(DF, pts[6] + U * .18, pts[7] + U * .42 - v3(.1, 0, 0), .11, .10, f=.18, col=FIN); p.bone(DF + 1, pts[8] + U * .14, pts[9] + U * .36 - v3(.1, 0, 0), .10, .09, f=.18, col=FIN); p.bone(TF, pts[10], pts[12] + d * .22 + U * .26, .12, .10, f=.15, col=FIN); p.bone(TF + 1, pts[10], pts[12] + d * .22 - U * lerp(.22, .02, land), .12, .09, f=.15, col=FIN)
    for l, s in ((0, 1), (1, -1), (2, 1), (3, -1)):
        q = pts[2 if l < 2 else 7]; z = .24 if l < 2 else .19; a = q + v3(0, -.10, z * s); g = .35 * S(b * PI * 1.25 + (l % 2) * PI + (l > 1)); sw = v3(-.30 + .15 * g, -.22 + .30 * g, .26 * s); m1 = a + sw * .9; e1 = m1 + v3(-.22, -.05 + .20 * g, .16 * s)
        if land:                                                         # up on its elbows, one after the other
            f_ = (b / 2 + .5 * (l % 2) + .25 * (l > 1)) % 1.; stp = lerp(.30, -.24, f_ / .6) if f_ < .6 else lerp(-.24, .30, ease((f_ - .6) / .4)); lift = 0 if f_ < .6 else .14 * S(PI * (f_ - .6) / .4); e2 = v3(q[0] + stp + (.05 if l < 2 else 0), .10 + lift, q[2] + s * (.56 if l < 2 else .42)); m2, e2 = knee(a, e2, .34, .34, v3(-.6, .5, .5 * s)); m1, e1 = lerp(m1, m2, land), lerp(e1, e2, land)
        fin(p, l, a, m1, e1, s, .40 if l < 2 else .28, .13 if l < 2 else .10)
        if land > .5:
            for j in range(4): B_ = p.B[LB + 7 * l + 3 + j]; o = v3((.24, .10, -.08, -.24)[j], 0, s * (.18, .27, .25, .14)[j]) * (1. if l < 2 else .7); p.B[LB + 7 * l + 3 + j] = v3(e1[0] + o[0], .05 + (e1[1] - .10), e1[2] + o[2]); p.n[LB + 7 * l + 3 + j] = v3(0, 1, 0); p.f[LB + 7 * l + 3 + j] = .45
    p.v.update(iris=(.72, .56, .20), wet=.95, scale=.55, spot=.7, pup=.5, lid=.9 if (b % 4) > 3.8 else .12); return p

def crawl(b, w): return lobefin(b, w, 1.)

def gait(ph, stance, stride, lift):
    f = ph % 1.; return (lerp(stride / 2, -stride / 2, f / stance), 0.) if f < stance else (lerp(-stride / 2, stride / 2, ease((f - stance) / (1 - stance))), lift * S(PI * (f - stance) / (1 - stance)))

def beast(p, b, back, rs, limb, stance=.6, per=2., spread=.7, f=1.):
    """Four legs under a back. limb: per pair (spine joint, drop, side, foot side, l1, l2, stride, lift, forward of foot, pole, radii, digit length)."""
    p.chain(SP, back, rs, f=f)
    for l in range(4):
        j, dy, z, fz, l1, l2, sd, lf, fx, pole, r, dl = limb[l // 2]; s = 1 if l % 2 == 0 else -1; a = back[j] + v3(0, dy, z * s); ph = b / per + (.5 if l in (1, 2) else 0) + (.08 if l > 1 else 0); x, y = gait(ph, stance, sd, lf); foot = v3(back[j][0] * .0 + limb[l // 2][0] * 0 + p.root[l // 2] + fx + x, r[2] + y, fz * s); m, e = knee(a, foot, l1, l2, unit(v3(*pole) * v3(1, 1, s))); to = e + v3(dl * .45, -r[2] * .25 - (.3 * y if y else 0), .02 * s)
        p.chain(LB + 7 * l, [a, m, e, to], [r[0], r[1], r[2] * 1.05, r[2]]); p.digits(l, to, [to + v3(dl * .75 * C(g), -r[2] * .35, dl * .75 * S(g)) for g in np.array([-1.2, -.4, .4, 1.2]) * spread], r[2] * .55, r[2] * .32, k=.04)

def land(b, w):
    p = Pose((.31, .25, .12), k=.10, belly=.9); T = np.linspace(0, 1, 13); ph = b * PI; pts = [v3(.80 - 3.2 * t, .47 + .05 * S(b * 2 * PI) * (1 - t) - .30 * smooth(.45, .8, t), .17 * S(ph - 4.6 * t) * (.4 + t * 1.2)) for t in T]; p.root = (pts[2][0], pts[6][0]); rs = [.14, .17, .215, .235, .235, .22, .19, .145]
    beast(p, b, pts[:8], rs, [(2, -.05, .16, .52, .30, .30, .50, .16, .08, (-.5, .5, .9), (.10, .075, .055), .22), (6, -.05, .14, .52, .32, .32, .50, .16, .10, (.5, .5, .9), (.115, .08, .058), .25)], .62, 2., .8, 1.1); p.chain(TL, pts[7:13], [.145, .11, .08, .055, .035, .02])
    nod = .16 * S(b * PI / 2); fw = unit(unit(pts[0] - pts[2]) + v3(0, .16 + .10 * pulse(b), nod)); H = pts[0] + fw * .15 + v3(0, .09, 0); p.head(H, fw, v3(0, 1, 0), (.175, .10), (.24, .14, .085, .045), (.115, .075, .125, .058), look=.4 * nod); p.v.update(iris=(.80, .52, .16), pup=.45, wet=.45, scale=1., spot=.55, lid=.95 if 2.2 < b % 4 < 2.4 else .08, mouth=.05); return p

def mammal(b, w):
    p = Pose((.24, .155, .10), fur=.075, k=.12, belly=.55); br = .02 * S(b * 2 * PI); up = smooth(1.5, 2.1, b % 4) * (1 - smooth(3.5, 4., b % 4)); T = np.linspace(0, 1, 8); hy = lambda t: .56 + .16 * S(t * PI) + up * .34 * max(0, 1 - t * 1.25); pts = [v3(.52 - 1.35 * t + up * -.10 * (1 - t), hy(t), .05 * S(b * PI - 3 * t)) for t in T]; p.root = (pts[2][0] + .08, pts[6][0] + .02); rs = [.20, .25, .29, .32 + br, .35 + br, .36, .32, .22]
    beast(p, b, pts, rs, [(2, -.12, .15, .20, .24, .25, .30, .12, .06, (-1, 0, .3), (.12, .08, .055), .17), (6, -.08, .18, .25, .28, .28, .30, .12, .08, (1, .2, .3), (.17, .09, .06), .24)], .6, 1.)
    if up > .02:                                                         # sits up when the big one steps
        for l, s in ((0, 1), (1, -1)):
            a, e = p.A[LB + 7 * l], v3(pts[1][0] + .36, pts[1][1] - .34, .10 * s); m, e = knee(a, e, .24, .25, v3(-1, -.4, .3 * s)); q = [m, e, e + v3(.09, -.06, 0)]
            for j, (A_, B_) in enumerate(((a, m), (m, e), (e, q[2]))): i = LB + 7 * l + j; p.A[i], p.B[i] = lerp(p.A[i], A_, up), lerp(p.B[i], B_, up)
            for j in range(4): i = LB + 7 * l + 3 + j; p.A[i] = lerp(p.A[i], q[2], up); p.B[i] = lerp(p.B[i], q[2] + v3(.07, -.09, (j - 1.5) * .035), up)
    tl = [pts[7]] + [pts[7] + v3(-.30 * j, -.10 * j + .035 * j * j, .10 * j * .5 * S(b * PI - j * .8)) for j in range(1, 6)]; p.chain(TL, tl, [.13, .07, .055, .045, .036, .028], fur=.03, k=.08); sn = .05 * S(b * 4 * PI); fw = unit(v3(1, -.12 + .42 * up + sn, .55 * S(b * PI / 2) * (.4 + up))); H = pts[0] + v3(.20, .15, 0)
    p.head(H, fw, v3(0, 1, 0), (.24, .10), (.36, .145, .055, .07), (.215, .075, .165, .074), ears=(.20, .06, .15, .15, .115, .30), look=.25 * S(b * PI / 2)); p.col[HD, 3] = .038; p.col[SN, 3] = .028; p.col[JW, 3] = .03; p.bone(NS, p.P(.50, -.06, 0), p.P(.535, -.06, 0), .046, col=(.62, .36, .34), fur=0, k=.02)
    for i in (EA, EA + 1): p.col[i] = (.48, .30, .26, .012)
    for i in list(range(LB + 2, LB + 7)) + list(range(LB + 9, LB + 14)) + list(range(LB + 16, LB + 21)) + list(range(LB + 23, LB + 28)): p.col[i] = (.50, .32, .28, .01)
    p.v.update(iris=(.10, .06, .04), pup=.95, wet=.1, lid=.95 if 1.1 < b % 4 < 1.25 else 0.); return p

def primate(b, w):
    p = Pose((.36, .215, .10), fur=.07, k=.12, belly=.75); T = np.linspace(0, 1, 8); bob = .06 * pulse(b); hop = smooth(0, .3, b % 4) * (1 - smooth(.3, .7, b % 4)); pts = [v3(.36 - .88 * t, .62 + .62 * (1 - t) ** 1.3 + bob * (1 - t) + .16 * hop, .05 * S(b * PI - 2 * t)) for t in T]; p.root = (.52, -.10); rs = [.15, .18, .21, .24, .27, .29, .28, .20]
    beast(p, b, pts, rs, [(1, -.08, .17, .15, .58, .56, .10, .05, .02, (-1, -.2, .5), (.09, .065, .05), .20), (6, 0., .19, .19, .46, .46, .10, .05, .02, (1, .5, .5), (.15, .085, .055), .26)], .75, 4., 1.1); tl = [pts[7]] + [pts[7] + v3(-.42 * j + .02 * j * j, .02 * j - .05 * S(j) + .055 * j * j - .10 * j, .14 * j * .4 * S(b * PI / 2 - j * .7)) for j in range(1, 6)]; p.chain(TL, tl, [.13, .075, .07, .068, .066, .06], k=.08)
    turn = .75 * (S(b * PI / 2) > 0) * 1.; turn = .85 * smooth(0, .35, (b % 4)) * (1 - smooth(2, 2.35, b % 4)) - .15; fw = unit(v3(1, .02 + .12 * hop, turn)); H = pts[0] + v3(.12, .24 + bob, 0); p.head(H, fw, v3(0, 1, S(b * PI / 2) * .12), (.265, .06), (.13, .125, .07, .075), (.205, .045, .125, .108), ears=(.17, .10, .20, .10, .095, .35), look=0.); p.bone(NS, p.P(.335, -.05, 0), p.P(.355, -.05, 0), .035, col=(.25, .16, .13), fur=0, k=.02); p.col[HD, 3] = .028; p.col[SN] = (.55, .44, .30, .015); p.col[JW] = (.55, .44, .30, .015)
    for i in (EA, EA + 1): p.col[i] = (.55, .38, .30, .015)
    for l in range(4):
        for j in range(2, 7): p.col[LB + 7 * l + j] = (.36, .25, .19, .012)
    p.v.update(iris=(.62, .33, .05), pup=.50, hs=0., wet=.1, lid=.95 if 2.5 < b % 4 < 2.66 else 0.); return p

def ape(b, w):
    p = Pose((.075, .040, .024), fur=.095, k=.13, belly=.15); T = np.linspace(0, 1, 8); bob = .035 * S(b * 2 * PI); pts = [v3(.55 - 1.32 * t, 1.42 - .44 * t + bob, .05 * S(b * PI - 2 * t)) for t in T]; p.root = (.45, -.62); rs = [.19, .25, .33, .36, .36, .34, .31, .24]; skin = (.235, .155, .115)
    beast(p, b, pts, rs, [(1, -.08, .27, .25, .60, .62, .55, .16, .06, (-1, 0, .5), (.16, .12, .085), .26), (6, -.05, .19, .24, .52, .52, .55, .14, .06, (1, .1, .4), (.20, .13, .09), .32)], .62, 2., .6); p.bone(CH, pts[1] + v3(0, -.05, .22), pts[1] + v3(0, -.05, -.22), .19, k=.16)
    turn = .60 * smooth(1.6, 2.1, b % 4) * (1 - smooth(3.5, 3.95, b % 4)); fw = unit(v3(1, -.06, .12 + turn)); H = pts[0] + v3(.20, .24, 0); p.head(H, fw, v3(0, 1, 0), (.275, .09), (.16, .165, .125, .13), (.318, .032, .104, .058), jaw=(.24, .15, .115, .20), nose=(.41, -.045, .045), ears=(.04, .06, .26, .06, .075, .35), look=.2 * S(b * PI)); p.bone(HA, p.P(.225, .088, .09), p.P(.225, .088, -.09), .062, col=skin, fur=.01, k=.06)
    p.col[HD, 3] = .045; p.bone(HA + 1, p.P(.17, .0, .06), p.P(.17, .0, -.06), .10, col=skin, fur=.008, k=.05)
    for i in (SN, JW, NS, EA, EA + 1): p.col[i] = (*skin, .008)
    for l in range(4):
        for j in range(2, 7): p.col[LB + 7 * l + j] = (*skin, .01)
    p.v.update(iris=(.34, .19, .08), pup=.52, hs=.15, wet=.12, mouth=.20, lid=.95 if .9 < b % 4 < 1.05 else .18); return p

SHADE = (.080, .054, .042)                                           # the early human is an outline against the sun, all of it in this
def biped(p, b, hip, chest, neck, headc, foot, arms, r, stand=False):
    """An upright body: the same bones, stood up. arms: per side (elbow, wrist, hand direction)."""
    mid = lerp(hip, chest, .5); pts = [neck, lerp(neck, chest, .5), chest + v3(0, .06, 0), lerp(chest, mid, .5), mid, lerp(mid, hip, .5), hip + v3(0, .05, 0), hip - v3(0, .08, 0)]; p.chain(SP, pts, r['back'], f=1.38, k=.10); p.bone(CH, chest + v3(-.02, .10, r['sh']), chest + v3(-.02, .10, -r['sh']), r['shr'], k=.12); p.bone(HP, hip + v3(0, -.04, .10), hip + v3(0, -.04, -.10), r['hip'], k=.10); p.bone(HA + 4, headc - v3(.05, .10, 0), neck, r['neck'], k=.08)
    for l, s in ((0, 1), (1, -1)): a = chest + v3(-.02, .09, (r['sh'] + .05) * s); m, e, hd = arms[l]; h1_ = e + hd * .13; p.chain(LB + 7 * l, [a, m, e, h1_], [r['arm'], r['arm'] * .84, r['arm'] * .62, .058], k=.05)
    for l, s in ((2, 1), (3, -1)): a = hip + v3(0, -.08, .125 * s); f_ = foot[l - 2]; m, e = knee(a, f_, *r.get('ll', (.74, .72)), v3(1, 0, .12 * s)); to = e + v3(.20, -.045, .03 * s); p.chain(LB + 7 * l, [a, m, e, to], [r['leg'], r['leg'] * .74, r['leg'] * .50, .062], k=.06); p.digits(l, to - v3(.02, 0, 0), [to + v3(.085 - .02 * abs(j - .5), -.022, (j - 1.5) * .034 * -s) for j in range(4)], .034, .028, k=.03)
    return pts

def human_head(p, H, fw, up, skin, brow, chin, eye, hair, look=0.):
    p.head(H, fw, up, (.198, .065), (.015, .105, .088, .09), eye, jaw=(.115, .10, .058 + chin, .145), nose=(.248, -.045, .034), ears=(-.03, .03, .185, .055, .042, .45), look=look); p.f[HD] = .92; p.n[HD] = np.cross(p.fw, p.up); p.bone(HA, p.P(.155, .055, .075), p.P(.155, .055, -.075), brow, col=skin, k=.05); p.bone(NS, p.P(.20, .02, 0), p.P(.242, -.050, 0), .020, .034, k=.03)
    for i in (HD, SN, JW, NS, EA, EA + 1): p.col[i] = (*skin, 0.)
    for j, (x, y, z, r) in enumerate(hair['at']): p.bone(HA + 1 + j, p.P(x, y, z), p.P(x - .06, y - hair.get('drop', .0), -z), r, col=hair['col'], fur=hair['fur'], k=.04)

def erectus(b, w):
    """One body in one dark tone against a low sun: a walking outline, not a costume. The wrap at the waist is a guess and is as dark as the rest."""
    p = Pose(SHADE, k=.08); ph = b / 2.; bob = .03 * S(b * 2 * PI - .6); hip, chest = v3(0, 1.51 + bob, 0), v3(.06, 2.10 + bob, 0); neck = chest + v3(.02, .26, 0); H = v3(.12, 2.66 + bob, 0); ft = []
    for q in (0., .5): x, y = gait(ph + q, .6, 1.05, .20); ft.append(v3(x + .02, .10 + y, .13 if q == 0 else -.13))
    arms = []
    for s in (1, -1):
        g = -.40 * S(ph * 2 * PI + .2) * s; a = chest + v3(-.02, .09, .32 * s); m = a + rotz(v3(.0, -.47, .06 * s), g * .8); e = m + rotz(v3(.07, -.42, -.01 * s), g + .12); arms.append((m, e, unit(e - m)))
    biped(p, b, hip, chest, neck, H, ft, arms, dict(back=[.105, .15, .205, .20, .170, .17, .18, .15], sh=.25, shr=.130, hip=.160, neck=.098, arm=.090, leg=.135)); fw = unit(v3(1, .04, .05 + .10 * S(b * PI / 4)))
    human_head(p, H, fw, v3(0, 1, 0), SHADE, .056, .0, (.176, -.002, .074, .036), dict(col=SHADE, fur=.03, at=[(-.045, .085, .05, .170), (-.10, .02, .07, .175), (-.13, -.09, .05, .145)]), look=0.)
    p.bone(TF + 1, hip + v3(0, .02, 0), hip + v3(.01, -.30, 0), .195, .225, f=1.2, col=SHADE, fur=.02, cloth=.8, k=.06)
    for l in (0, 1): e, hd = arms[l][1], arms[l][2]; h_ = e + hd * .13; p.digits(l, h_, [h_ + hd * .10 + v3(.035 * (j - 1), -.0, 0) + rotz(hd, 1.2) * .03 for j in range(4)], .026, .020, k=.025)
    p.v.update(iris=(.05, .03, .02), pup=.46, hs=0., wet=.05, mouth=0., lid=.6); return p

HOOD, DENIM, SHOE = (.86, .50, .10), (.13, .19, .32), (.86, .86, .84)
PHONE = (.118, .21, .014)                                               # half sizes: the glass is 9:16
def person(b, w):
    """Nobody in particular, so it is whoever is watching: hood up, sleeves over the hands, seen from behind (TURN). No skin, no hair, no face anywhere."""
    p = Pose(HOOD, k=.08); sw = .035 * S(b * PI / 2); br = .012 * S(b * PI); hip, chest = v3(sw * .6, 1.50, sw), v3(-.02 + sw, 2.07 + br, sw * .6); neck = chest + v3(.06, .25, 0); H = v3(.15 + sw, 2.60 + br, sw * .4); ft = [v3(.02, .115, .17), v3(-.04, .115, -.16)]
    pc = v3(.70 + sw * .8, 2.12 + br + .02 * pulse(b) * (b % 2 < 1), .02); nf = unit(v3(-.72, .62, 0)); up = unit(v3(0, 1, 0) - nf * nf[1]); rt = np.cross(up, nf); p.phone = (pc, rt, up, nf); arms = []; go = smooth(49.6, 51.2, b)              # at the end the thumbs let go of the glass
    for s in (1, -1):
        a = chest + v3(-.02, .09, .35 * s); e = pc - up * (.215 if s > 0 else .20) + v3(-.03, -.03, .185 * s) - nf * .10; m, e = knee(a, e, .50, .50, v3(-.35, -1, .45 * s)); arms.append((m, e, unit(pc - up * .08 + v3(0, 0, .10 * s) - e)))
    biped(p, b, hip, chest, neck, H, ft, arms, dict(back=[.125, .185, .235, .235, .225, .22, .215, .18], sh=.27, shr=.165, hip=.20, neck=.105, arm=.125, leg=.165, ll=(.665, .655))); fw = unit(pc + up * .05 - H + v3(0, .10, 0))
    p.head(H, fw, unit(v3(.35, 1, 0)), (.272, .10), (.0, .16, .12, .05), (0., 0., .02, .0), jaw=(.05, .17, .13, .13), look=0.); Q = p.P; p.E[:, 3] = 0.; p.gaze = unit(pc - H)
    for q in (*range(HD, NS + 1), EA, EA + 1): p.col[q] = (*HOOD, 0.); p.m[q, 0] = 1.
    p.bone(NS, Q(.10, -.03, .02), Q(.10, -.03, -.02), .185, col=(.012, .010, .010), cloth=1., k=.02)                                     # the shadow inside the hood
    p.bone(HA, Q(.09, .165, .07), Q(.09, .165, -.07), .105, col=HOOD, cloth=1., k=.09)                                                     # its edge: over the brow and down both sides
    for q, s in ((HA + 1, 1), (HA + 2, -1)): p.bone(q, Q(.08, .14, .13 * s), Q(.05, -.19, .16 * s), .095, .090, col=HOOD, cloth=1., k=.09)
    p.bone(HA + 3, Q(-.08, .06, 0), Q(-.24, -.06, 0), .22, .13, col=HOOD, cloth=1., k=.12); p.col[HA + 4] = (*HOOD, 0.); p.m[HA + 4, 0] = 1.; p.r[HA + 4] = (.20, .19)      # its point, and the cloth round the neck
    for i in (*range(SP, SP + 6), CH): p.col[i, :3] = HOOD; p.m[i, 0] = 1.
    p.col[SP + 6, :3] = HOOD; p.m[SP + 6, 0] = 1.; p.r[SP + 5] = (.228, .235); p.r[SP + 6] = (.235, .225); p.B[SP + 6] = hip - v3(0, .02, 0); p.col[HP, :3] = DENIM; p.m[HP, 0] = 1.
    p.bone(DF, neck + v3(-.20, .02, .11), neck + v3(-.20, .02, -.11), .115, col=HOOD, cloth=1., k=.10); p.bone(DF + 1, neck + v3(-.10, .06, .16), neck + v3(.04, -.02, .12), .075, .05, col=HOOD, cloth=1., k=.09); p.bone(TF, neck + v3(-.10, .06, -.16), neck + v3(.04, -.02, -.12), .075, .05, col=HOOD, cloth=1., k=.09); p.bone(TF + 1, hip + v3(.20, .26, .10), hip + v3(.20, .26, -.10), .105, col=tuple(.93 * x for x in HOOD), cloth=1., k=.05)
    for l in range(4):
        i = LB + 7 * l
        if l < 2: p.col[i:i + 2, :3] = HOOD; p.m[i:i + 2, 0] = 1.; p.r[i + 1] = (.112, .088); q = p.B[i + 1]; g = arms[l][2]; s = 1 if l == 0 else -1
        else: p.col[i:i + 2, :3] = DENIM; p.m[i:i + 2, 0] = 1.; p.r[i + 1] = (.125, .098); p.col[i + 2:i + 7, :3] = SHOE; p.m[i + 2:i + 7, 0] = .6; p.r[i + 2] = (.085, .082); p.r[i + 3:i + 7] = (.062, .058); p.k[i + 2:i + 7] = .05
        if l < 2:
            pal = pc - up * .11 + v3(0, 0, (.175 + .06 * go) * s) - nf * (.060 + .05 * go); p.bone(i + 2, q, pal, .092, .080, k=.05); p.m[i + 2:i + 7, 0] = 1.; CUFF = tuple(.86 * x for x in HOOD)      # the sleeve goes on over the hand
            for j in range(3): a = pal + up * (.045 * (j - .4)); p.bone(i + 3 + j, a, pc + up * (-.09 + .05 * j) + v3(0, 0, .085 * s) - nf * .070, .050, .042, k=.06, col=CUFF, cloth=1.)
            t = .5 + .5 * S(b * PI * 2) if l == 0 else .15; p.bone(i + 6, pal + nf * .035 * (1 - go), pc + up * (-.150 + .08 * t) + v3(0, 0, (.092 + .13 * go) * s) + nf * (.036 - .06 * go), .040, .032, k=.05, col=CUFF, cloth=1.)
    p.v.update(wet=0.); return p

POSES = dict(cell=cell, colony=colony, worm=worm, fish=fish, lobefin=lobefin, crawl=crawl, land=land, mammal=mammal, primate=primate, ape=ape, erectus=erectus, person=person)
SPEED = dict(cell=0, colony=0, worm=.12, fish=.55, lobefin=.45, crawl=.45, land=.40, mammal=.50, primate=0, ape=.44, erectus=.87, person=0)        # ground per beat: what the feet do


def turned(p, a):
    """The whole pose, turned on its heel."""
    c, s = C(a), S(a); R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T
    for k in ('A', 'B', 'n', 'gaze', 'up', 'fw', 'hp'): setattr(p, k, getattr(p, k) @ R)
    p.E[:, :3] = p.E[:, :3] @ R; p.phone = p.phone and (*(q @ R for q in p.phone),); return p


def blend(p, q, u):
    """Between two poses; what is at the front of the body goes first."""
    o = Pose((0, 0, 0)); x = np.arange(N); lead = np.interp(x, [0, 7, 10, 11, 16, 30, 43, 44, 56], [0, 0, 0, .8, .35, .35, .9, .1, .4]); U = np.array([ease(min(1, max(0, u * 1.35 - .35 * l))) for l in lead])
    for k in ('A', 'B', 'r', 'n', 'col', 'm'): setattr(o, k, getattr(p, k) + (getattr(q, k) - getattr(p, k)) * U[:, None])
    for k in ('f', 'k', 'belly'): setattr(o, k, getattr(p, k) + (getattr(q, k) - getattr(p, k)) * U)
    o.n /= np.linalg.norm(o.n, axis=1)[:, None] + 1e-9; e = ease(u); o.E = lerp(p.E, q.E, U[HD]); o.gaze, o.up, o.fw = (unit(lerp(a, b, e)) for a, b in ((p.gaze, q.gaze), (p.up, q.up), (p.fw, q.fw))); o.hp = lerp(p.hp, q.hp, e)
    o.v = {k: tuple(lerp(np.array(p.v[k]), np.array(q.v[k]), e)) if k == 'iris' else lerp(p.v[k], q.v[k], e) for k in p.v}; o.phone = q.phone; o.grow = smooth(.55, 1., u) if q.phone else 0; return o


def keff(p): return np.maximum(p.k * np.clip(p.f * 2, .3, 1.), .004)        # a flat fin melts in less, or it would swell along its own plane


class GL:
    """The two passes of the shader, each with its colour and a second buffer (distance, the phone's glass)."""
    def __init__(self, which, w, h, file='evolution.glsl'):
        ctx = self.ctx = gl.context(); src = open(os.path.join(HERE, 'shaders', file), encoding='utf-8').read().replace('#version 330', '').strip(); self.w, self.h = w, h; self.p = ctx.program(vertex_shader=gl.VERT, fragment_shader='#version 330\n#define %s\n%s' % (which, src))
        self.vao = ctx.vertex_array(self.p, [(ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], 'f4')), '2f', 'p')]); self.t = [ctx.texture((w, h), 4, dtype='f2') for _ in range(2)]; self.fbo = ctx.framebuffer(color_attachments=self.t)

    def set(self, **u):
        for k, v in u.items():
            if k not in self.p: continue
            q = self.p[k]
            if isinstance(v, np.ndarray) and v.ndim == 2: q.write(v[:q.array_length].astype('f4').tobytes())
            elif isinstance(v, np.ndarray) and v.dtype == np.int32: q.write(v[:q.array_length].tobytes())
            elif isinstance(v, (tuple, list, np.ndarray)): q.value = tuple(float(x) for x in v)
            else: q.value = v

    def read(self): return [np.frombuffer(self.fbo.read(components=4, attachment=k, dtype='f2'), np.float16).reshape(self.h, self.w, 4)[::-1].astype(np.float32) for k in (0, 1)]


class Video(Base):
    STYLE, SECS = 'evolution', (18, 26); BARS = 13; DROP = 5

    def __init__(self, song_dir, seed, t0, t1):
        import journeys_video as J; t0 = max(0., J.lift(song_dir, 4, self.BARS, self.DROP) - .02)       # the stretch where the song lifts on bar 5, whatever window was asked for
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir, self.seed, self.t0 = song_dir, seed, t0; a = self.a = audio.load(self.slug, t0, t0 + 27.); s = a['song']; B = [f for _, f in a['beats'] if f >= -1]
        n = self.BARS * 4
        if len(B) <= n or not 18 * FPS <= B[n] - B[0] <= 26 * FPS or not gl.available(): print('not rendered: %d bars of this song are not 18 to 26 s, or no EGL here' % self.BARS); sys.exit(3)
        self.f0 = int(round(B[0])); self.B = [x - self.f0 for x in B]; self.t0 = t0 + self.f0 / FPS; self.n = int(round(self.B[n])); self.t1 = self.t0 + self.n / FPS; self.land = int(round(self.B[self.DROP * 4])); self.credit = '\u266a %s \u00b7 %s' % (s.get('title', self.slug), s.get('artist', 'Close Quarters')); self.kick = audio.hits(a['kicks'], a['n'], 7.0)[self.f0:]
        self.W, self.C = None, None; self.keys = [s[0] for s in STAGES]; self.scr = {}; self.facts = dict(drop=round(self.land / FPS, 2)); self.speeds()

    def speeds(self):
        x = 0.; self.run = {}
        for i in range(-80, self.n + 1): j, u = self.stage(self.beat(i)); v = lerp(SPEED[self.keys[max(0, j - 1)]], SPEED[self.keys[j]], u); x += v * (self.beat(i + 1) - self.beat(i)); self.run[i] = x

    def beat(self, i): B = self.B; return float(np.interp(i, B, range(len(B)))) if i >= 0 else i / (B[1] - B[0])

    def stage(self, b):
        """The stage of this bar and how far it has come: a morph takes the last beat and a bit before its bar line, and is there on it."""
        j = min(int((b + 1.25) // 4), 11); j = max(0, j); t = b - (j * 4 - 1.25)
        return j, (1. if j == 0 else min(1., t / (1.35 if j != 1 else 1.0)))

    def pose(self, i):
        b = self.beat(i); j, u = self.stage(b); w = self.run[i]; q = POSES[self.keys[j]](b, w)
        if j == 1: q = colony(b, w); c = cell(b, w); return (blend(c.fill(), colony(b, w, 0.).fill(), u) if u < 1 else q.fill()), j, u
        q.fill(); q.grow = 1.
        p = q if u >= 1 else blend(POSES[self.keys[j - 1]](b, w).fill(), q, u); return (turned(p, PI / 2 * smooth(42.8, 45.1, b)) if j == 11 else p), j, u      # the last one turns to the window: we only ever see a back

    def camera(self, i, pose):
        b = self.beat(i); j, u = self.stage(b); P, Q = (PLACE[self.keys[k]] for k in (max(0, j - 1), j)); y, h, el = (lerp(P[k], Q[k], ease(u)) for k in (3, 4, 5)); az = math.radians(24 + 27 * max(0, b) / 44. + (2 * S(b * .4)))
        if b < 0: az = math.radians(24 + b * .5 + 2 * S(b * .4))
        D = 7.6; F = h / D; L = v3(.22 * smooth(4, 8, b) * (1 - smooth(34, 40, b)), y, 0); ro = L + D * v3(C(el) * C(az), S(el), C(el) * S(az)); z = unit(L - ro); ro = ro + v3(0, 0, 0); up = v3(0, 1, 0)
        e = min(1., (b - 48.6) / 3.1)
        if e > 0 and pose.phone:                                         # round behind them, over the shoulder and into the phone
            pc, rt, pu, nf = pose.phone; F = lerp(F, .85, ease(e)); dist = PHONE[1] / F; a = ease(min(1, e / .80)); az2 = az + (math.atan2(nf[2], nf[0]) - az) * ease(min(1, e / .72)); end = pc + nf * (dist + PHONE[2]); near = ease(e) ** 1.0; k = ease(max(0, (e - .10) / .90)); lk = lerp(L, pc, ease(min(1, e / .55)))
            el2 = lerp(el, math.atan2(nf[1], math.hypot(nf[0], nf[2])), a); R = math.exp(lerp(math.log(D), math.log(dist + PHONE[2]), k)); ro = lk + R * v3(C(el2) * C(az2), S(el2), C(el2) * S(az2)) + v3(.62, .10, 0) * max(0., S(PI * e)) ** 1.35 * min(1, 1.6 * e); z = unit(lk - ro); up = unit(lerp(v3(0, 1, 0), pu, a))
        x = unit(np.cross(z, up)); return ro, x, np.cross(x, z), z, F, e

    def beasts(self, b):
        """The big one walking past the small one: legs like trunks, a step on the beat."""
        A = []; add = lambda a, c, r, q: A.append((v3(*a), r, v3(*c), q)); s = [gait(b / 4 + k, .75, 2.2, .8) for k in (0., .5, .25, .75)]; sway = .15 * S(b * PI / 2); Y = 3.9 + .08 * S(b * PI)
        add((-2.2, Y + .5, sway), (0, Y + .75, sway), 1.35, 1.55); add((0, Y + .75, sway), (1.9, Y + .9, sway), 1.55, 1.2); nk = [v3(1.9, Y + 1.2, sway), v3(3.4, Y + 2.0, .3), v3(4.7, Y + 2.7, .8), v3(5.7, Y + 2.9, 1.4 + .2 * S(b * PI / 4))]
        for a, c, r, q in zip(nk, nk[1:], (.85, .55, .38), (.55, .38, .28)): add(a, c, r, q)
        add(nk[3], nk[3] + v3(.55, -.18, .2), .33, .20); tl = [v3(-2.2, Y + .5, sway), v3(-4.2, Y + .2, .3 * S(b * PI / 4)), v3(-6., Y - .3, .7 * S(b * PI / 4 - .5)), v3(-7.6, Y - .5, 1.2 * S(b * PI / 4 - 1))]
        for a, c, r, q in zip(tl, tl[1:], (1.1, .62, .34), (.62, .34, .12)): add(a, c, r, q)
        for (x, y), hx, z in zip(s, (1.7, 1.7, -1.7, -1.7), (.75, -.75, .85, -.85)): f = v3(hx + x, .15 + y, z); k = v3(hx + x * .4 + (.25 if hx < 0 else -.15), 2.2 + y * .5, z); add((hx, Y + .3, z), k, .80, .58); add(k, f + v3(0, .1, 0), .56, .46); add(f, f + v3(.22, -.05, 0), .50, .44)
        sc, dr, sd = .62, v3(.79, 0, -.62), v3(.62, 0, .79); o = v3(-6.2, 0, -7.9) + dr * (-2.6 + .22 * (b - 28)); t3 = lambda q: o + (dr * q[0] + v3(0, 1, 0) * q[1] + sd * q[2]) * sc; self.do = t3(v3(0, Y, 0)); a = np.zeros((20, 4)); c = np.zeros((20, 4)); a[:, 1] = c[:, 1] = -50
        for k, (p, r, q, t) in enumerate(A[:20]): a[k] = [*t3(p), r * sc]; c[k] = [*t3(q), t * sc]
        return a, c

    def uniforms(self, i):
        p, j, u = self.pose(i); b = self.beat(i); ro, X, Y, Z, F, e = self.camera(i, p); k0, k1 = self.keys[max(0, j - 1)], self.keys[j]; P, Q = PLACE[k0], PLACE[k1]; eu = ease(u); L0, L1 = LIGHT[P[0]], LIGHT[Q[0]]; li = [lerp(np.array(a, float), np.array(c, float), eu) for a, c in zip(L0, L1)]
        if e > .74:                                                      # the camera is past the face: it must not look at the phone through it
            for q in (*range(HD, NS + 1), EA, EA + 1, *range(HA, HA + 5)): p.A[q] = p.B[q] = p.A[SP]; p.r[q] = .02
            p.E[:, 3] = 0; o = p.phone[2] * -.62 * ease((e - .80) / .17)
            for q in range(LB, LB + 14): p.A[q] = p.A[q] + o; p.B[q] = p.B[q] + o      # and the hands leave the bottom of the picture
        BA = p.B - p.A; BA[np.linalg.norm(BA, axis=1) < 1e-4] += 1e-3; w1 = 1 / p.f - 1; Bq = BA + p.n * (BA * p.n).sum(1)[:, None] * w1[:, None]; iq = 1 / (Bq ** 2).sum(1); c = (p.A.min(0) + p.B.max(0)) / 2; lo = np.minimum(p.A, p.B) - p.r.max(1)[:, None]; hi = np.maximum(p.A, p.B) + p.r.max(1)[:, None]; c = (lo.min(0) + hi.max(0)) / 2; R = max(np.linalg.norm(q - c) + r for q, r in zip(np.r_[p.A, p.B], np.r_[p.r[:, 0], p.r[:, 1]])) + .12
        g0, g1 = GROW[k0], GROW[k1]; gr = [lerp(g0.get(k, 0), g1.get(k, 0), smooth(0, 1, u)) for k in KINDS]; wl = lerp(P[1], Q[1], ease(u)); 
        if k1 == 'worm': wl = 9. if u > .05 else -9.
        if k1 == 'lobefin' and u >= 1: wl = lerp(3.6, 1.75, (b - 16.1) / 2.65)
        if k1 == 'crawl' and u < 1: wl = lerp(1.75, .20, u)
        if k1 == 'crawl' and u >= 1: wl = lerp(.20, .0, smooth(20.3, 22.4, b))
        if k1 == 'land' and u < 1: wl = lerp(.0, -.6, u)
        elif k1 == 'land': wl = -9.
        kick = float(self.kick[i]) if 0 <= i < len(self.kick) else 0.; v = p.v; on = p.phone is not None and getattr(p, 'grow', 1.) > .3; ph = np.zeros((4, 4))
        if on: g = getattr(p, 'grow', 1.); pc, rt, up, nf = p.phone; ph = np.array([[*pc, 1.], [*rt, PHONE[0] * g], [*up, PHONE[1] * g], [*nf, PHONE[2] * g]])
        U = dict(uRo=ro, uX=X, uY=Y, uZ=Z, uF=F, uA=np.c_[p.A, p.r[:, 0]], uB=np.c_[BA, p.r[:, 1]], uN=np.c_[p.n, w1], uQ=np.c_[iq, keff(p), np.minimum(p.f, 1.) * .97, p.belly], uC=p.col, uM=p.m, uBS=(*c, R), uE=p.E, uGaze=p.gaze, uIris=v['iris'], uLid=v['lid'], uPup=v['pup'], uGlass=v['glass'], uNuc=v['nuc'], uWet=v['wet'], uScale=v['scale'], uStripe=v['stripe'], uSpot=v['spot'], uGill=v['gill'], uHf=p.fw, uHu=p.up, uHp=p.hp, uHs=v['hs'], uMouth=v['mouth'], uPh=ph,
                 uSun=unit(li[0]), uSunC=li[1] * (1 + .06 * kick), uSky=li[2], uGnd=li[3], uFog=li[4], uFogD=float(li[5]), uWl=float(wl), uT=i / FPS, uScr=float(self.run[i]), uGy=float(lerp(P[2], Q[2], eu)), uKick=kick, uW0=P[0], uW1=Q[0], uWipe=float(12 * u ** 1.6 + .01 if u < 1 else 99), uMix=float(u if u < 1 else 9.), uP=np.array(gr, 'f4'))
        if gr[7] > .01: a, c_ = self.beasts(b); a[:, 1] += (1 - gr[7]) * 9; c_[:, 1] += (1 - gr[7]) * 9; U.update(uDa=a, uDb=c_, uDo=self.do + v3(0, (1 - gr[7]) * 9, 0))
        return U, p, j, u, e

    # ------------------------------------------------------------- a frame
    def scene(self, i):
        U, p, j, u, e = self.uniforms(i); ss = float(os.environ.get('CQ_WORLD', .5)); w, h = int(W * ss) // 2 * 2, int(H * ss) // 2 * 2
        if self.W is None: self.W, self.C = GL('WORLD', w, h), GL('BODY', W, H)
        for g in (self.W, self.C):
            g.set(**{k: v for k, v in U.items() if k != 'uP'})
            if 'uP' in g.p: g.p['uP'].write(U['uP'][:g.p['uP'].array_length].tobytes())      # the compiler may keep only the front of an array
        g = self.W; g.set(uR=(w, h)); g.fbo.use(); g.fbo.viewport = (0, 0, w, h); g.vao.render(5); bg, dp = g.read(); D = np.linalg.norm(U['uRo'] - v3(*U['uBS'][:3])); dep = dp[..., 0]
        lay = [bg[..., :3]] + [cv2.GaussianBlur(bg[..., :3], (0, 0), s * ss) for s in (2.5, 6., 13.)]; coc = np.clip(np.abs(1 / np.maximum(dep, .3) - 1 / D) * D * 1.0 - .10, 0, 1); coc = cv2.GaussianBlur(coc, (0, 0), 3 * ss) * 3.2; o = lay[0].copy()      # a real lens: sharp on the animal, soft behind it
        for k in (1, 2, 3): m = np.clip(coc - (k - 1), 0, 1)[..., None]; o = o * (1 - m) + lay[k] * m
        img = cv2.resize(o, (W, H), interpolation=cv2.INTER_CUBIC); dep = cv2.resize(dep, (W, H), interpolation=cv2.INTER_LINEAR)
        g = self.C; g.fbo.use(); g.fbo.clear(); F = U['uF']; M = np.stack([U['uX'], U['uY'], U['uZ']]); Pa, Pb = ((q - U['uRo']) @ M.T for q in (p.A, p.B)); fl = p.col[:, 3].max(); rad = p.r.max(1) * np.maximum(p.f, 1.) + fl / np.minimum(p.f, 1.) ** .5 + keff(p) * .8 / np.minimum(p.f, 1.) + .09; za, zb = (np.maximum(q[:, 2], .15) for q in (Pa, Pb)); sc = H / 2 / F
        X = np.c_[Pa[:, 0] / za, Pb[:, 0] / zb] * sc; Y = np.c_[Pa[:, 1] / za, Pb[:, 1] / zb] * sc; q = np.c_[rad / za, rad / zb] * sc * 1.04; x0, x1, y0, y1 = (X - q).min(1), (X + q).max(1), (Y - q).min(1), (Y + q).max(1); T = 60; behind = (Pa[:, 2] < rad) & (Pb[:, 2] < rad)
        # a bone matters to a tile when it passes near it (not only its box)
        ph = np.array(U['uPh']); eye = [((v3(*E[:3]) - U['uRo']) @ M.T, E[3]) for E in p.E]
        if ph[0, 3] > .5: cs = np.array([(ph[0, :3] + ph[1, :3] * a * ph[1, 3] * 1.1 + ph[2, :3] * c * ph[2, 3] * 1.1 - U['uRo']) @ M.T for a in (-1, 1) for c in (-1, 1)]); zz = np.maximum(cs[:, 2], .05); px0, px1, py0, py1 = (cs[:, 0] / zz * sc).min() - 6, (cs[:, 0] / zz * sc).max() + 6, (cs[:, 1] / zz * sc).min() - 6, (cs[:, 1] / zz * sc).max() + 6
        for ty in range(0, H, T):
            for tx in range(0, W, T):
                a, c = tx - W / 2, ty - H / 2; cx, cy, hr = a + T / 2, c + T / 2, T * .7072; dx, dy = X[:, 1] - X[:, 0], Y[:, 1] - Y[:, 0]; t = np.clip(((cx - X[:, 0]) * dx + (cy - Y[:, 0]) * dy) / (dx * dx + dy * dy + 1e-6), 0, 1); dist = np.hypot(X[:, 0] + dx * t - cx, Y[:, 0] + dy * t - cy); near = np.flatnonzero((dist < q.max(1) + hr) & ~behind | ((Pa[:, 2] < rad + .6) | (Pb[:, 2] < rad + .6)) & ~behind)
                onp = ph[0, 3] > .5 and px0 < a + T and px1 > a and py0 < c + T and py1 > c
                if not len(near) and not onp: continue
                l = np.zeros(N, np.int32); l[:len(near)] = near; pp = ph if onp else ph * np.array([[1, 1, 1, 0], [1] * 4, [1] * 4, [1] * 4]); g.set(uL=l, uNL=len(near), uPh=pp); g.fbo.viewport = (tx, ty, T, T); g.set(uRect=((cx - T / 2) / (H / 2), (cy - T / 2) / (H / 2), T / (H / 2), T / (H / 2))); g.vao.render(5)
        fg, fd = g.read(); al = fg[..., 3]; vis = np.clip((dep - fd[..., 0] + .30) / .12, 0, 1); vis[dep > 50] = 1; m = (al * vis)[..., None]; img = img * (1 - m) + fg[..., :3] * vis[..., None]; img = self.motes(img, i, U)
        img = np.maximum(np.nan_to_num(img), 0) * .92; img = img * (2.51 * img + .03) / (img * (2.43 * img + .59) + .14); g_ = img @ np.array([.3, .59, .11], np.float32); img = g_[..., None] + (img - g_[..., None]) * 1.14; img = np.clip(img, 0, 1) ** (1 / 1.12); img = cv2.addWeighted(img, 1.12, cv2.GaussianBlur(img, (0, 0), 1.2), -.12, 0); g_ = cv2.GaussianBlur(cv2.resize(np.maximum(img - .72, 0), (W // 6, H // 6), interpolation=cv2.INTER_AREA), (0, 0), 9); img = img + cv2.resize(g_, (W, H)) * .55
        yy, xx = np.ogrid[-1:1:H * 1j, -.5625:.5625:W * 1j]; rr = np.sqrt(xx * xx + yy * yy); b = self.beat(i); img = img * (1 - .30 * np.clip(rr - .55, 0, 1) ** 1.5 * 1.6)[..., None]; z = smooth(0, 1, (b - 2.2) / 3.2)
        if z < 1: rad = lerp(.535, 1.5, z); m = np.clip((rad - np.sqrt(xx * xx + (yy + .10 * (1 - z)) ** 2)) / .012, 0, 1); fr = np.clip((rad - np.sqrt(xx * xx + (yy + .10 * (1 - z)) ** 2)) / .10, 0, 1); img = img * (m * (.72 + .28 * fr))[..., None] + np.array([.012, .018, .020]) * (1 - m)[..., None]      # the eyepiece
        self.mask = fd[..., 1] * al if ph[0, 3] > .5 else None; self.U = U; self.st = (j, u, e); return np.clip(img, 0, 1)

    def motes(self, img, i, U):
        """Specks in the water, dust in the sun, fireflies at night: points of the place, soft with distance."""
        if not hasattr(self, 'mo'): r = np.random.default_rng(self.seed); self.mo = r.uniform((-5, -.2, -5), (5, 4.6, 5), (150, 3)), r.uniform(0, 6.28, 150), r.uniform(.4, 1.3, 150)
        P, ph, sz = self.mo; t = i / FPS; wo = U['uW1']; Q = P + np.c_[.25 * np.sin(t * .5 + ph) - U['uScr'], .20 * np.sin(t * .37 + ph * 2), .25 * np.cos(t * .43 + ph)]; Q[:, 0] = (Q[:, 0] + 5) % 10 - 5; M = np.stack([U['uX'], U['uY'], U['uZ']]); V = (Q - U['uRo']) @ M.T; sc = H / 2 / U['uF']; col = {0: (-.16, -.13, -.13), 1: (.30, .42, .38), 2: (.30, .24, .16), 3: (.34, .34, .16), 4: (.55, .75, .20), 5: (.36, .36, .18), 6: (.36, .30, .15), 7: (.40, .30, .14), 8: (.26, .22, .15)}[wo]; o = np.zeros((H // 2, W // 2), np.float32)
        k0 = self.land - 4; tt = (i - k0) / FPS                             # the splash, on the drop
        if 0 < tt < 1.3:
            r = np.random.default_rng(9); m = 260; an = r.uniform(0, 6.28, m); sp = r.uniform(.5, 2.6, m); q = v3(.5, .12, 0) + np.c_[r.uniform(-1.6, 1., m) + np.cos(an) * sp * .55 * tt, r.uniform(1.2, 4.6, m) * tt - 4.6 * tt * tt, np.sin(an) * (.3 + sp * .7 * tt)]; q = q[q[:, 1] > 0]; q = (q - U['uRo']) @ M.T; z = np.maximum(q[:, 2], .5)
            for x, y, c in zip((W / 2 + q[:, 0] / z * sc) / 2, (H / 2 - q[:, 1] / z * sc) / 2, r.uniform(1.1, 3.6, len(q))): cv2.circle(o, (int(x * 8), int(y * 8)), int(c * 8), 1.5, -1, cv2.LINE_AA, 3)
        for k, (x, y, z) in enumerate(V):
            if z < 1.5 or (wo == 4 and k % 5) or (wo == 8 and k % 2): continue
            X, Y = (W / 2 + x / z * sc) / 2, (H / 2 - y / z * sc) / 2; c = abs(1 / z - 1 / 7.6) * 7.6; r = (1.1 + 15 * c) * sz[k] * (1.7 if wo == 4 else 1.); a = min(1., 3.2 / r ** 1.25) * (.5 + .5 * math.sin(t * 2.1 + ph[k]) if wo == 4 else .8)
            if -20 < X < W / 2 + 20 and -20 < Y < H / 2 + 20:
                l = o[max(0, int(Y - r) - 2):int(Y + r) + 3, max(0, int(X - r) - 2):int(X + r) + 3]
                if l.size: yy, xx = np.mgrid[max(0, int(Y - r) - 2):max(0, int(Y - r) - 2) + l.shape[0], max(0, int(X - r) - 2):max(0, int(X - r) - 2) + l.shape[1]]; l += np.clip(r + .5 - np.hypot(xx - X, yy - Y), 0, 1) * a
        return img + cv2.resize(o, (W, H), interpolation=cv2.INTER_LINEAR)[..., None] * np.array(col, np.float32)

    def picture(self, i, glass=True):
        img = self.scene(i); mask, U = self.mask, self.U; j, u, e = self.st; out = (img * 255 + self.grain(i)).clip(0, 255).astype(np.uint8)
        if e < .55: out = self.words(out, i, 1 - smooth(.10, .40, e))
        if mask is not None and mask.max() > .05 and glass:              # what the phone shows: this film, about to start
            ph = np.array(U['uPh']); M = np.stack([U['uX'], U['uY'], U['uZ']]); c = [(ph[0, :3] + ph[3, :3] * ph[3, 3] + ph[1, :3] * a * ph[1, 3] + ph[2, :3] * b * ph[2, 3] - U['uRo']) @ M.T for a, b in ((-1, 1), (1, 1), (1, -1), (-1, -1))]; sc = H / 2 / U['uF']
            if min(q[2] for q in c) > .02:
                dst = np.float32([(W / 2 + q[0] / q[2] * sc, H / 2 - q[1] / q[2] * sc) for q in c]); k = max(i - self.n, -45); ih = np.linalg.norm(dst[0] - dst[3])
                if ih > 6:
                    s = self.phone_picture(k); q = min(1., max(ih / H * 1.0, .04)); s = cv2.resize(s, (max(16, int(W * q)), max(28, int(H * q))), interpolation=cv2.INTER_AREA) if q < .98 else s; hh, ww = s.shape[:2]; G = cv2.getPerspectiveTransform(np.float32([(0, 0), (ww, 0), (ww, hh), (0, hh)]) - .5, dst - .5); g = cv2.warpPerspective(s, G, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE).astype(np.float32); m = np.clip(mask, 0, 1)[..., None]
                    out = (out * (1 - m) + g * m).clip(0, 255).astype(np.uint8)
        return out

    def phone_picture(self, k):
        if k not in self.scr: self.scr = {k: None}; g = (self.mask, self.U, self.st); self.scr[k] = self.picture(k, glass=False); self.mask, self.U, self.st = g
        return self.scr[k]

    def grain(self, i):
        if not hasattr(self, '_g'): self._g = np.random.default_rng(1).normal(0, 1.6, (H + 64, W + 64, 1)).astype(np.float32)
        x, y = (i * 37) % 64, (i * 53) % 64; return self._g[y:y + H, x:x + W]

    # ------------------------------------------------------------- the words
    def years(self, y):
        if y < 1: return 'today', ''
        if y >= 1e9: return 'about %.3g billion' % (y / 1e9), 'years ago'
        if y >= 1e6: return 'about %.3g million' % (y / 1e6), 'years ago'
        return 'about {:,}'.format(int(y)), 'years ago'

    def label(self, i):
        """The stage whose date and name are up, and how strongly: a number only ever stands beside the animal it belongs to, so both are gone while it changes."""
        j, u = self.stage(self.beat(i)); q = max(0, j - 1)
        if u >= 1 or j == 0 or STAGES[q][1:3] == STAGES[j][1:3]: return j, 1.
        return (q, 1 - u / .14) if u < .14 else (j, max(0., (u - .86) / .14))

    def words(self, img, i, al=1.):
        if al <= .01: return img
        b = self.beat(i); j, k = self.label(i); lay = Image.new('L', (W, H)); d = ImageDraw.Draw(lay); a, c = self.years(STAGES[j][1]); T = lambda t, y, s, f=HEAD, k=1.: d.multiline_text((W / 2, y), t, font=fit(t, f, s, 900), fill=int(255 * al * k), anchor='mm', align='center', spacing=4)
        h = LINE if b < 6 else LAST if b >= 45 else 'still your\ngrandparent.' if 32.4 <= b < 38.5 else None
        if h: g = min(smooth(0, .4, b - {LINE: -9, LAST: 45}.get(h, 32.4)), 1 - smooth(5.4, 6, b) if h == LINE else 1 - smooth(38, 38.5, b) if h != LAST else 1); T(h, 300, 96, k=g)
        T(a, 1296, 80, k=k); T(c or STAGES[j][2], 1364 if c else 1376, 46 if c else 62, k=k)
        if c: T(STAGES[j][2], 1428, 50, k=k)
        T(NOTE, 1496, 38); T(self.credit, 1548, 28, MONO, .9)
        m = np.asarray(lay, np.float32) / 255; o = img.astype(np.float32)
        for y0, y1 in ((190, 420), (1220, 1600)):
            q = m[y0:y1]; s = np.clip(cv2.GaussianBlur(q, (0, 0), 14) * 1.6, 0, 1) * .62 + cv2.GaussianBlur(q, (0, 0), 3) * .65; r = o[y0:y1] * (1 - np.clip(s, 0, .85))[..., None]; o[y0:y1] = r * (1 - q[..., None]) + np.array([255, 253, 246], np.float32) * q[..., None]
        return o.astype(np.uint8)

    def frame(self, i):
        import time; a = time.time(); o = self.picture(i)
        if os.environ.get('CQ_TIME'): print(i, self.st[0], '%.1f s' % (time.time() - a), flush=True)
        return o

    def render(self, out):
        A = sys.argv
        if '--part' in A:
            a, c = (int(x) for x in A[A.index('--part') + 1].split(',')); c = min(c, self.n); p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-qp', '8', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
            for i in range(a, c): p.stdin.write(np.ascontiguousarray(self.frame(i)).tobytes()); i % 30 or print(i, '/', self.n, flush=True)
            p.stdin.close(); p.wait(); return
        if '--join' in A:
            lst = out + '.txt'; open(lst, 'w').write(''.join("file '%s'\n" % os.path.abspath(x) for x in A[A.index('--join') + 1].split(','))); m4 = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, m4)
            r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', m4, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-maxrate', '10M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', '-c:a', 'copy', '-t', '%.3f' % (self.n / FPS), '-movflags', '+faststart', out]).returncode; os.remove(lst); os.remove(m4); json.dump(self.record(), open(out[:-4] + '.json', 'w'), ensure_ascii=False); sys.exit(r)
        super().render(out)


def film(song_dir, seed, t0, t1):
    """Two films so far: `ancestors`, a cell to you, and `fin`, one limb (studio/fin_video.py)."""
    if K.pick('film', ['ancestors', 'fin'], random.Random(seed)) == 'fin': import fin_video; return fin_video.Fin(song_dir, seed, t0, t1)
    return Video(song_dir, seed, t0, t1)


if __name__ == '__main__':
    sys.modules['evolution_video'] = sys.modules['__main__']; main(film, (31.45, 58.))
