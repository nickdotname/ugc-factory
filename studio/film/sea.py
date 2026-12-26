"""What if fish took the subway? (@nyc.daily.aesthetic `whatif`, 2026-12-26): the joke first, then the true part. New York sank
more than 2,500 of its retired cars in the Atlantic, 2001-2010, and fish live in them (sources: scripts.py).
Reference: instagram.com/minutemapnyc ("What if the N kept going to Greece?" and its twist "It's real").
Everything is modelled here: the car is nobody's trademark, the sign says ATLANTIC."""
import json, math, os, random
from kit import TAU, lin
from mathutils import Vector
from land import glare, smooth, back, FONT, tree
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); FPS = 24; PI = math.pi
SIGN = os.path.join(REPO, 'fonts', 'Inter-Bold.otf'); VOICE = os.path.join(HERE, 'voice', 'read.json'); RED, L = '#a02a22', 9.0
LYRIC = (106.4, 110.9)                                                # Subway Maintenance: "that station is under maintenance"


def reads(first, n):
    """[(starts at, lasts)] of the narrator's paragraphs, one after another; guessed until he has read them."""
    d = json.load(open(VOICE))[first:first + n] if os.path.exists(VOICE) else []; w = [x['heard'][-1][2] + .15 for x in d] or [2.0, 1.2, 8.0, 6.5, 6.0, 3.0, 6, 6, 6][:n]; return w


def plan():
    w = reads(0, 6); gaps = [.12, .45, .35, .3, .35, .35]; t, st = .1, []
    for a, g in zip(w, gaps): st.append(t); t += a + g
    end = t; cut = [0, st[1] - .06, st[2] - .1, st[3] - .1, st[4] - .1, st[5] - .15, end, end + 4.7]; mk = [ride, ride, barge, sand, reef, line, notice]; bg = [('#1a1410', .25), ('#0b4a5c', .5), ('#e8a27a', .7)] + [('#0b4a5c', .5)] * 4
    return dict(dur=round(cut[-1] * FPS) / FPS, st=st, w=w, lyric=end + .1, shots=[dict(t0=a, t1=b, make=m, bg=g, wet=i > 0, seed=3 + i) for i, (a, b, m, g) in enumerate(zip(cut, cut[1:], mk, bg))])


# ---- the car -------------------------------------------------------------------------------------------------------------
def car(W, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), s=1.0, old=False, inside=False, lit=False, name='ATLANTIC'):
    g = W.group(loc, rot, s, parent); red = W.mat('#7d2b24' if old else RED, 'tin' if old else 'plastic'); dk, grey = W.mat('#5c2420' if old else '#77201b', 'tin' if old else 'plastic'), W.mat('#8b8a84' if old else '#b9bcc0', 'tin'); wall = W.mat('#7f9088' if old else '#e9e2cf', 'plastic'); trim = W.mat('#6d7672' if old else '#c9ccd1', 'metal' if not old else 'tin'); X, H0, H1, HT = 1.25, .92, 1.78, 2.42
    doors = (-3.0, 0.0, 3.0); dw = .62
    for sx in (-1, 1):
        edges = [-L / 2] + [y + q * dw for y in doors for q in (-1, 1)] + [L / 2]
        for a, b in zip(edges[::2], edges[1::2]):
            for off, m in ((0, red), (-.05 * sx, wall)): W.box((.05, b - a, H0), m, (sx * X + off, (a + b) / 2, H0 / 2), bev=.01, parent=g)
            n = 2 if b - a > 1.5 else 1; w = (b - a) / n
            for k in range(n + 1): W.box((.10, .16, H1 - H0 + .02), red if not inside else wall, (sx * (X - .02), a + k * w + (.08 if k == 0 else -.08 if k == n else 0), (H0 + H1) / 2), bev=.02, parent=g)
            W.box((.12, b - a, .05), trim, (sx * (X - .02), (a + b) / 2, H0), bev=.01, parent=g)
        W.box((.10, L, HT - H1), red, (sx * X, 0, (H1 + HT) / 2), bev=.02, parent=g); W.box((.05, L, HT - H1), wall, (sx * (X - .07), 0, (H1 + HT) / 2), bev=.01, parent=g); W.box((.03, L, .07), W.mat('#d9d2bf', 'plastic'), (sx * (X + .05), 0, H0 - .12), bev=.01, parent=g)
        for y in doors:
            for q in (-1, 1): W.box((.05, .05, H1), trim, (sx * (X - .01), y + q * dw, H1 / 2), bev=.01, parent=g)
            if not old:
                for q in (-1, 1): W.box((.05, dw - .04, .95), red, (sx * (X - .03), y + q * dw / 2, .475), bev=.02, parent=g); W.box((.05, dw - .04, .14), red, (sx * (X - .03), y + q * dw / 2, H1 - .07), bev=.02, parent=g); W.box((.05, .07, H1), red, (sx * (X - .03), y + q * .05, H1 / 2), bev=.01, parent=g)
    roof = [(X * math.cos(a), .42 * math.sin(a)) for a in [PI * k / 14 for k in range(15)]]; W.flat(roof, L, grey, (0, 0, HT - .02), bev=.02, parent=g)
    for y in (-3, 0, 3): W.box((.8, 1.1, .16), grey, (0, y, HT + .40), bev=.05, parent=g)
    W.box((2 * X, L, .10), W.mat('#5a4a40' if old else '#4b4a4e', 'plastic'), (0, 0, -.03), bev=.01, parent=g); W.box((2 * X - .1, L - .1, .05), wall, (0, 0, HT - .05), bev=.01, parent=g)
    for q in (-1, 1):
        y = q * L / 2
        for sx in (-1, 1): W.box((.72, .08, HT), red, (sx * .87, y, HT / 2), bev=.03, parent=g); W.box((.40, .10, .62), W.mat('#0f1a22', 'candy'), (sx * .86, y, 1.42), bev=.04, parent=g)
        W.box((1.1, .08, .42), red, (0, y, HT - .21), bev=.02, parent=g); W.box((.92, .1, .24), W.mat('#101418', 'candy'), (0, y + q * .02, HT - .20), bev=.02, parent=g)
        if not old or True: W.words(name, .15, W.mat('#ffb23e' if lit else '#a8a08a', 'plastic', glow=7 if lit else 0), (0, y + q * .085, HT - .20), (PI / 2, 0, 0 if q < 0 else PI), .01, SIGN, g)
        if not inside: W.box((.56, .06, 1.9), dk, (0, y, .95), bev=.02, parent=g); W.box((.36, .08, .6), W.mat('#0f1a22', 'candy'), (0, y, 1.42), bev=.03, parent=g)
        for sx in (-1, 1): W.ball(.1, W.mat('#ffe9b0', 'plastic', glow=20 if lit else 0), (sx * .8, y + q * .05, .55), (1, .4, 1), sub=2, parent=g)
    for y in (-3.1, 3.1): W.box((2.1, 1.9, .34), W.mat('#26262a', 'tin'), (0, y, -.28), bev=.05, parent=g); [W.cyl(.36, .14, W.mat('#3b3b40', 'metal'), (sx * 1.0 + .07, y + q * .6, -.42), (0, -PI / 2, 0), parent=g, n=24) for sx in (-1, 1) for q in (-1, 1)]
    return g


def benches(W, g, old=False):
    a, b = W.mat('#8f6a35' if old else '#f08a24', 'plastic'), W.mat('#8d8a45' if old else '#f6c445', 'plastic'); m = W.mat('#7d8683' if old else '#d5d8dc', 'metal' if not old else 'tin')
    for sx in (-1, 1):
        for y0 in (-1.5, 1.5, -3.95, 3.95):
            n = 4 if abs(y0) < 2 else 2
            for k in range(n): y = y0 + (k - (n - 1) / 2) * .44; c = a if (k + (y0 > 0)) % 2 else b; W.box((.46, .41, .09), c, (sx * .92, y, .46), bev=.04, parent=g); W.box((.09, .41, .46), c, (sx * 1.13, y, .70), (0, sx * .1, 0), .04, g)
            W.box((.3, .44 * n, .36), W.mat('#4a4642', 'tin'), (sx * 1.0, y0, .2), bev=.03, parent=g)
        W.wire([(sx * .72, -4.4, 1.98), (sx * .72, 4.4, 1.98)], .022, m, parent=g, smooth=False)
        for y in (-2.45, -.6, .6, 2.45): W.wire([(sx * .70, y, .45), (sx * .70, y, 1.2), (sx * .70, y, 2.35)], .022, m, parent=g, smooth=False)
    for y in (-1.6, 1.6): W.wire([(0, y, 0), (0, y, 2.36)], .026, m, parent=g, smooth=False)
    if not old:
        for sx in (-1, 1):
            for k, (s, c) in enumerate([('GOT WORMS?', '#2a7f9e'), ('LOST: ONE HOOK', '#f4e7cd'), ('NIGHT SCHOOL', '#d8433b'), ('RENT: 1 SHELL', '#4f8a4c')]): y = -2.4 + 1.55 * k; W.box((.02, 1.2, .34), W.mat(c, 'paper'), (sx * 1.14, y, 2.10), bev=.005, parent=g); W.words(s, .155, W.mat('#f7f3e8' if k != 1 else '#20303a', 'paper'), (sx * 1.125, y, 2.10), (PI / 2, 0, -sx * PI / 2), .008, SIGN, g)


# ---- its passengers ------------------------------------------------------------------------------------------------------
KIND = [('#2f3b4c', '#8d9aa8', '#5a6c80'), ('#e07a3a', '#ffe0b0', '#a84a20'), ('#3f8f8a', '#d8efe0', '#25605e'), ('#c9506a', '#ffd9d6', '#8f2f49'), ('#7a62b8', '#e2d8f8', '#4d3d82'), ('#d9a83a', '#fff1c4', '#9a6f1c')]
def fish(W, parent, loc, face=0.0, s=.6, kind=0, sit=0.0, wear='', speed=1.0, off=0.0):
    """Looks along +x turned by `face`; sit: how far it stands up on its tail (radians)."""
    c, be, fi = KIND[kind % len(KIND)]; g = W.group(loc, (0, 0, face), s, parent); b = W.group((0, 0, 0), (0, -sit, 0), 1, g); sk, bl, fn, wh, bk = W.mat(c, 'candy'), W.mat(be, 'plastic'), W.mat(fi, 'plastic'), W.mat('#fbfbf5', 'candy'), W.mat('#0c0c10', 'candy')
    W.ball(1, sk, scale=(1.0, .42, .60), parent=b); W.ball(1, bl, (.05, 0, -.10), (.90, .39, .50), parent=b)
    tail = W.group((-.86, 0, .02), parent=b); W.flat([(0, .10), (-.30, .30), (-.66, .52), (-.54, .05), (-.52, -.05), (-.66, -.44), (-.30, -.24), (0, -.10)], .07, fn, bev=.03, parent=tail); W.move(tail, lambda t: dict(rz=.42 * math.sin((t + W.t0) * 7 * speed + off)))
    W.flat([(-.62, .30), (-.40, .72), (-.18, .84), (.02, .74), (.18, .80), (.30, .56), (.42, .40), (0, .30)], .06, fn, bev=.025, parent=b); W.flat([(-.45, -.36), (-.40, -.74), (-.12, -.50), (-.05, -.40)], .06, fn, bev=.025, parent=b)
    for q in (-1, 1):
        f = W.group((.22, q * .40, -.12), (q * .5, 0, 0), 1, b); W.ball(1, fn, (-.18, q * .06, -.06), (.27, .05, .16), (0, -.4, 0), f); W.move(f, lambda t, q=q: dict(rz=q * (.35 + .3 * math.sin((t + W.t0) * 5 * speed + off))))
        W.ball(.175, wh, (.60, q * .27, .17), parent=b, sub=2); W.ball(.10, bk, (.675, q * .365, .185), parent=b, sub=2); W.ball(.032, W.mat('#ffffff', 'plastic', glow=3), (.735, q * .43, .245), parent=b, sub=2)
        W.wire([(.50, q * .405, -.34), (.40, q * .425, -.1), (.46, q * .40, .30)], .018, fn, parent=b)
    W.ball(.12, bk, (.955, 0, -.12), (.5, 1.0, .55), parent=b, sub=2); W.ring(.10, .035, bl, (.965, 0, -.12), (0, PI / 2, 0), b, 20, 8)
    if 'hat' in wear: h = W.group((.52, 0, .52), (0, .42, 0), 1, b); W.cyl(.42, .05, W.mat('#3a2f2a', 'felt'), parent=h); W.cyl(.26, .28, W.mat('#3a2f2a', 'felt'), (0, 0, .03), parent=h); W.cyl(.268, .07, W.mat('#d8433b', 'felt'), (0, 0, .05), parent=h)
    if 'tie' in wear: W.flat([(-.06, .1), (.06, .1), (.05, 0), (.12, -.42), (0, -.56), (-.12, -.42), (-.05, 0)], .04, W.mat('#d8433b', 'felt'), (.30, 0, -.56), (0, PI / 2 + PI, 0) if False else (PI / 2, PI / 2 - .3, PI / 2), .012, b)
    if 'phones' in wear: W.wire([(.40, -.44, .1), (.34, -.40, .52), (.33, 0, .70), (.34, .40, .52), (.40, .44, .1)], .045, W.mat('#20202a', 'candy'), parent=b); [W.ball(.17, W.mat('#ff5a3c', 'candy'), (.40, q * .46, .06), (1, .5, 1), parent=b, sub=2) for q in (-1, 1)]
    if 'glasses' in wear: [W.ring(.21, .022, bk, (.70, q * .36, .18), (PI / 2, 0, -q * .75 + PI), b, 24, 8) for q in (-1, 1)]; W.wire([(.80, -.2, .22), (.88, 0, .26), (.80, .2, .22)], .02, bk, parent=b)
    if 'paper' in wear:
        n = W.group((.98, 0, -.05), (0, 0, 0), 1, g)
        for q in (-1, 1): W.box((.02, .62, .80), W.mat('#efe9da', 'paper'), (0, q * .30, 0), (0, 0, q * .22), .006, n)
        W.words('THE TIDE', .17, W.mat('#24242a', 'paper'), (.055, 0, .28), (PI / 2, 0, PI / 2), .01, FONT, n); [W.box((.015, .42, .03), W.mat('#8d8a80', 'paper'), (.03, q * .32, .12 - .11 * k), (0, 0, q * .22), .002, n) for q in (-1, 1) for k in range(5)]
    return g


def mussels(W, parent, spots, s=1.0, wake=None):
    """Clumps of mussels, a few anemones and stars; wake(k) -> when clump k has grown (else it is there already)."""
    r, ms = W.r, [W.mat(c, 'candy') for c in ('#26324a', '#1b2233', '#3b4a68')]
    for k, (x, y, z, nx, ny, nz) in enumerate(spots):
        c = W.group((x, y, z), Vector((nx, ny, nz)).to_track_quat('Z', 'Y').to_euler(), s, parent)
        for j in range(r.randint(11, 18)): a, q = r.uniform(0, TAU), r.uniform(0, .34); W.ball(.085 * r.uniform(.7, 1.3), r.choice(ms), (q * math.cos(a), q * math.sin(a), .03 + .07 * (1 - q)), (.55, .8, 1.5), (r.uniform(-.8, .8), r.uniform(-.8, .8), a), c, 2)
        if k % 3 == 0: anemone(W, c, r.choice(['#ff8a5c', '#ffd9c2', '#e85d75', '#f3b13e']), (r.uniform(-.2, .2), r.uniform(-.2, .2), .05), r.uniform(.8, 1.3))
        if k % 5 == 1: W.flat([((.20 if i % 2 == 0 else .075) * math.cos(TAU * i / 10), (.20 if i % 2 == 0 else .075) * math.sin(TAU * i / 10)) for i in range(10)], .06, W.mat('#e8642c', 'felt'), (.1, .1, .16), (0, 0, 1), .025, c)
        if wake: W.move(c, lambda t, a=wake(k): dict(scale=max(0.0, back((t - a) / .7))))


def anemone(W, parent, col, loc, s=1.0):
    g = W.group(loc, scale=s, parent=parent); m = W.mat(col, 'plastic', glow=.12); W.cyl(.09, .20, m, parent=g, r2=.12, n=16); n = 13
    for k in range(n): a = TAU * k / n; W.wire([(.08 * math.cos(a), .08 * math.sin(a), .18), (.17 * math.cos(a), .17 * math.sin(a), .30), (.22 * math.cos(a), .22 * math.sin(a), .40)], .018, m, parent=g)
    off = W.r.uniform(0, 6); W.move(g, lambda t: dict(rx=.14 * math.sin(t * 1.6 + off), ry=.12 * math.cos(t * 1.3 + off)))


def kelp(W, parent, x, y, z, h, col='#4f7a3a'):
    m = W.mat(col, 'plastic'); g = W.group((x, y, z), parent=parent); prev = g; off = W.r.uniform(0, 6); n = 6
    for k in range(n): s = W.group((0, 0, h / n if k else 0), parent=prev); W.ball(1, m, (0, 0, h / n * .5), (.085 * (1 - .08 * k), .02, h / n * .62), (0, 0, k * .5), s, 2); W.move(s, lambda t, k=k: dict(rx=.10 * math.sin((t + W.t0) * 1.3 + off - k * .6), ry=.09 * math.cos((t + W.t0) * 1.1 + off - k * .5))); prev = s


def sea(W, S, dens=.075, beams=True, floor=True, at=(0, 0)):
    """Under water: teal haze, light from above, rippling light, a bare sand floor, beams and drifting specks."""
    S.fog = ('#0f6f86', dens); S.caustic = .5; W.dome([(-1, '#063a4a'), (0, '#0f6f86'), (.35, '#2aa3b4'), (1, '#b8f3ee')], 120, (0, 0, 0), .8); W.sun(72, 20, 2.3, '#d8fff6', 6); W.sun(20, 200, .5, '#4fc0d8', 20); r = W.r
    if floor: W.sheet(90, 90, W.mat('#d8c496', 'snow', scale=.6), h=lambda x, y: .10 * math.sin(x * 1.7 + .6 * math.sin(y * .7)) + .05 * math.sin(y * 2.3 + x) + .22 * math.sin(x * .23) * math.cos(y * .19), n=150)
    if beams:
        m = glare(W, '#c9fff4', .13)
        for k in range(7): b = W.lathe([(1.5, -14), (.35, 0)], m, (at[0] + r.uniform(-7, 7), at[1] + r.uniform(0, 11), 13), (r.uniform(-.1, .25), r.uniform(.1, .3), 0)); W.sway(b, .03, 9, r.uniform(0, 9))
    sp = W.mat('#d8fff6', 'plastic', glow=.7)
    for k in range(110): o = W.ball(r.uniform(.006, .017), sp, (at[0] + r.uniform(-5, 5), at[1] + r.uniform(-5, 7), r.uniform(.1, 5)), sub=1); W.move(o, lambda t, a=r.uniform(0, 6): dict(dx=.12 * math.sin(t * .6 + a), dz=-.05 * t + .05 * math.sin(t + a)))


def school(W, parent, pts, n, s=.4, kind=0, v=1.0, spread=.9):
    """Fish that swim along pts (looped), one behind the other."""
    for k in range(n):
        o = fish(W, parent, (0, 0, 0), 0, s * W.r.uniform(.8, 1.2), kind if W.r.random() < .75 else W.r.randrange(6), speed=1.4, off=k); dx = Vector((W.r.uniform(-1, 1), W.r.uniform(-1, 1), W.r.uniform(-.7, .7))) * spread; a = k / n; P = [Vector(p) for p in pts]; d = [(b_ - a_).length for a_, b_ in zip(P, P[1:])]; tot = sum(d)
        def f(t, a=a, dx=dx):
            u = ((a * tot + v * t) % tot); i = 0
            while u > d[i]: u -= d[i]; i += 1
            q = P[i].lerp(P[i + 1], u / d[i]); dr = P[i + 1] - P[i]; dq = (P[min(i + 2, len(P) - 1)] - P[i + 1]) if i + 2 < len(P) else dr; dr = dr.lerp(dq, max(0, u / d[i] - .5)); return dict(loc=q + dx + Vector((0, 0, .06 * math.sin(t * 2 + a * 9))), rot=(0, -math.atan2(dr.z, math.hypot(dr.x, dr.y)), math.atan2(dr.y, dr.x)))
        W.move(o, f)


# ---- the shots -----------------------------------------------------------------------------------------------------------
def ride(W, S, o):
    """Inside the car, rush hour: dry and lit, then the same car from the same place on the sea floor."""
    wet = o['wet']; g = car(W, inside=True, old=wet, lit=not wet); benches(W, g, wet); D = o['dur']
    if not wet:
        tube = W.mat('#fff6e0', 'plastic', glow=9)
        for sx in (-1, 1): W.box((.14, 8.6, .05), tube, (sx * .42, 0, 2.30), bev=.02, parent=g)
        W.area((0, -1.5, 2.25), (0, -1.5, 0), 1.6, 75, '#fff0d8'); W.area((0, 2.2, 2.25), (0, 2.2, 0), 1.6, 75, '#fff0d8'); W.area((0, -5.2, 1.9), (0, 0, 1), 1.0, 26, '#ffe0c0')
        for sx in (-1, 1):
            W.box((.1, 40, 6), W.mat('#17130f', 'wall'), (sx * 2.6, 0, 1))
            for k in range(9): b = W.box((.05, .9, .16), W.mat(['#ffcf8a', '#8fd0ff', '#ffcf8a'][k % 3], 'plastic', glow=18), (sx * 2.4, 0, 1.5)); W.move(b, lambda t, k=k: dict(loc=(b_x(sx_=k), 18 - ((t * 26 + k * 4) % 36), 1.55)) if False else dict(dy=18 - ((t * 26 + k * 4) % 36)))
        seats = [(-1, -1.95, 1, 'hat paper'), (1, -1.72, 3, 'phones'), (-1, -.9, 2, 'glasses'), (1, -.85, 5, 'tie glasses'), (-1, 1.1, 4, ''), (1, 1.3, 0, 'hat'), (-1, 1.9, 5, 'phones'), (1, 2.1, 1, 'tie')]
        for k, (sx, y, kd, wr) in enumerate(seats): f = fish(W, g, (sx * .84, y, .92), PI if sx > 0 else 0, .50, kd, 1.12, wr, .5, k); W.move(f, lambda t, k=k: dict(rx=.05 * math.sin(t * 7 + k * .4), dz=.012 * math.sin(t * 11 + k)))
        for k, (x, y, kd, wr, fc) in enumerate([(.16, .15, 0, 'tie hat', -PI / 2 + .35), (-.25, 2.6, 3, 'phones', -PI / 2)]): f = fish(W, g, (x, y, 1.12), fc, .56, kd, 1.0, wr, .5, k + 9); W.move(f, lambda t, k=k: dict(rx=.08 * math.sin(t * 7 + 1 + k), dz=.015 * math.sin(t * 11 + k)))
        S.exposure = .15; S.fog = ('#201812', .02)
        return lambda t: ((.10 + .015 * math.sin(t * 7), -4.05 + .5 * smooth(t / D), 1.40 + .012 * math.sin(t * 11)), (-.02, 1.0, 1.12), 58, .012 * math.sin(t * 7))
    sea(W, S, .085, False, False); W.sheet(60, 60, W.mat('#d8c496', 'snow', scale=.6), (0, 0, -.55)); r = W.r; W.area((0, -4.8, 2.0), (0, 0, 1), 1.2, 30, '#c8fff2'); sp = []
    for k in range(34):
        sx = r.choice((-1, 1)); y = r.uniform(-3.6, 4.2); w = r.random(); sp.append((sx * 1.12, y, r.uniform(.95, 2.3), -sx, 0, 0) if w < .4 else (r.uniform(-1, 1), y, 2.36, 0, 0, -1) if w < .6 else (sx * .9, y, .52, 0, 0, 1) if w < .8 else (sx * r.uniform(.3, 1), y, .03, 0, 0, 1))
    mussels(W, g, sp, .8); m = W.mat('#d8c496', 'snow', scale=.6); [W.ball(1, m, (sx * .8, y, -.05), (.8, 1.2, .28), parent=g) for sx in (-1, 1) for y in (-3, .4, 3.4)]
    for sx, y in ((-1, -2.5), (1, -.6), (-1, .7), (1, 2.6), (-1, 3.2)): kelp(W, g, sx * .55, y, 0, r.uniform(.7, 1.25))
    school(W, g, [(-.1, 7, 1.3), (.1, 3, 1.25), (0, 0, 1.35), (-.3, -2, 1.2), (-.2, -6, 1.5)], 8, .30, 0, 1.5, .42); school(W, g, [(-6, .3, 1.35), (-1.5, .1, 1.35), (0, -.4, 1.3), (1.5, -.2, 1.4), (6, 0, 1.5)], 4, .26, 1, 1.4, .15); S.exposure = .45; D2 = o['dur']
    return lambda t: ((.10 + .02 * math.sin(t * .9), -3.55 + .35 * t / D2, 1.40 + .02 * math.sin(t * 1.1)), (-.02, 1.0, 1.12), 58, .015 * math.sin(t * .8))


def barge(W, S, o):
    """Sunset, a barge stacked with cars, and one goes over the side."""
    import numpy as np, bpy
    D = o['dur']; W.dome([(-1, '#e58a5c'), (-.02, '#f3a96c'), (.08, '#f2b98a'), (.25, '#c98a9c'), (.6, '#6a6fa8'), (1, '#3b4a86')], 260, (0, 0, 0), .9); W.ball(9, W.mat('#fff0c8', 'plastic', glow=9), (-90, 215, 26)); W.sun(13, 157 + 40, 4.2, '#ffc08a', 2); W.sun(48, -30, 2.4, '#ffd0b0', 12)
    n, size = 130, 90.0; wm = W.mat('#1d5a6e', 'candy'); wm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .12; me = W.sheet(size, size, wm, h=lambda x, y: 0.0, n=n).data; co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); X, Y = co[:, 0].copy(), co[:, 1].copy(); [setattr(p, 'use_smooth', True) for p in me.polygons]; R = [(W.r.uniform(-.5, .5), W.r.uniform(.25, 2.6), W.r.uniform(0, 6)) for _ in range(11)]; hit = D * .46
    def h(x, y, t): 
        z = 0
        for a, k, p in R: z = z + .16 / (k + .5) * np.sin(k * (x * math.sin(a) + y * math.cos(a)) + p + t * 1.7 * math.sqrt(k))
        d = np.hypot(x - 5.2, y - .6); u = t - hit
        if u > 0: z = z + .9 * np.exp(-((d - 4.2 * u) / 1.1) ** 2) * math.exp(-1.1 * u) - 1.0 * np.exp(-(d / 1.8) ** 2) * math.exp(-3 * u)
        return z
    def waves(t): co[:, 2] = h(X, Y, t); me.vertices.foreach_set('co', co.ravel()); me.update()
    S.each.append(waves); b = W.group((0, 0, .35)); hull, deck = W.mat('#2d3440', 'tin'), W.mat('#7c6a58', 'wood'); W.box((5.6, 21, 1.5), hull, (0, 0, 0), bev=.2, parent=b); W.box((5.3, 20.6, .12), deck, (0, 0, .78), bev=.03, parent=b); W.box((5.7, 21.1, .22), W.mat('#d8433b', 'tin'), (0, 0, .5), bev=.05, parent=b)
    for sx in (-1, 1): [W.ring(.34, .13, W.mat('#17171b', 'felt'), (sx * 2.9, -8.6 + 2.5 * k, .1), (0, PI / 2, 0), b, 24, 10) for k in range(8)]
    W.move(b, lambda t: dict(rx=.012 * math.sin(t * .9), ry=.03 * math.sin(t * 1.1) + .05 * math.exp(-1.2 * max(0, t - hit + .3)) * (t > hit - .3) * math.sin((t - hit + .3) * 3), dz=.08 * math.sin(t)))
    for k, (x, y, z) in enumerate([(-1.3, 5.3, 1.35), (1.45, 5.3, 1.35), (-1.3, 5.3, 4.45), (1.45, 5.3, 4.45), (-1.3, -5.0, 1.35), (-1.3, -5.0, 4.45), (.1, 5.3, 7.5)]): car(W, b, (x, y, z), old=True, name='OUT OF SERVICE')
    f = car(W, None, (0, 0, 0), old=True, name='ATLANTIC'); go = hit - 1.35                                       # the one that goes: pushed, tips over the edge, falls end first
    def fall(t):
        u = t - go
        if u < 0: p = smooth((t - .2) / max(.1, go - .2)); return dict(loc=(1.45 + .95 * p, .6 - 1.2, 1.72 + .08 * math.sin(t)), rot=(0, .06 * p, 0))
        a = min(1.9, .5 * u + .75 * u * u); return dict(loc=(2.4 + 2.05 * u, -.6 + .5 * u, 1.72 + .5 * u - 2.35 * u * u if t < hit + .15 else 1.72 - 4.0 - 1.5 * (t - hit)), rot=(.10 * u, .06 + a, .12 * u))
    W.move(f, fall); ld = W.group((-1.15, -.6, 1.15), parent=b); ye = W.mat('#f2b233', 'plastic'); W.box((1.5, 1.3, .8), ye, (0, 0, .55), bev=.1, parent=ld); W.box((.8, 1.1, .9), W.mat('#22303a', 'candy'), (-.2, 0, 1.35), bev=.08, parent=ld); W.box((.95, 1.25, .1), ye, (-.2, 0, 1.85), bev=.04, parent=ld); W.box((.18, 2.2, .9), ye, (1.05, 0, .5), bev=.05, parent=ld); [W.cyl(.36, .26, W.mat('#17171b', 'felt'), (sx * .5, y * .7 + .13, .22), (PI / 2, 0, 0), parent=ld, n=20) for sx in (-1, 1) for y in (-1, 1)]; W.move(ld, lambda t: dict(dx=1.05 * smooth((t - .2) / max(.1, go - .2))))
    foam = W.mat('#fbf6f0', 'snow'); r = W.r
    for k in range(190):
        q, w, vz = r.uniform(0, TAU), r.uniform(.5, 3.4), r.uniform(3, 10.5) * r.uniform(.6, 1); s = r.uniform(.05, .24); d = W.ball(s, foam, (5.2, .6, .2), sub=2); W.move(d, lambda t, q=q, w=w, vz=vz: (lambda u: dict(dx=(.7 + w * u) * math.cos(q), dy=(1.6 + w * u) * math.sin(q), dz=vz * u - 4.9 * u * u, scale=max(.02, 1 - .35 * u), hide=u <= 0 or vz * u - 4.9 * u * u < -.5))(t - hit + .02 * (w % 1)))
    for k in range(5): y = -7 + 4 * k; W.ball(.5, W.mat('#efe3d8', 'snow'), (r.uniform(-60, 60), 150, r.uniform(28, 60)), (22, 4, 3.2), sub=2)
    for k in range(4): bird(W, (-6 + 3.2 * k, 14 + 3 * k, 11 + 1.3 * k), k)
    S.exposure = .35; S.fog = ('#f0a874', .004)
    def cam(t): e = smooth(t / D); sh = .05 * math.exp(-3 * max(0, t - hit)) * (t > hit); return (14.2 - 1.5 * e, -11.6 + 1.0 * e, 2.1 + .5 * e + sh * math.sin(t * 40)), (2.6 + .8 * e, .9, 2.6 - .5 * e), 52
    return cam


def bird(W, loc, k):
    g = W.group(loc); m = W.mat('#f7f3ee', 'felt'); W.ball(.16, m, scale=(1.8, .8, .7), parent=g)
    for q in (-1, 1): w = W.group((0, q * .08, .05), parent=g); W.ball(1, m, (0, q * .42, 0), (.14, .46, .03), (0, 0, -q * .25), w, 2); W.move(w, lambda t, q=q: dict(rx=q * .55 * math.sin(t * 6 + k)))
    W.move(g, lambda t: dict(dx=1.6 * t, dz=.2 * math.sin(t + k)))


def sand(W, S, o):
    """Bare sand and one fish. Then a building comes down."""
    D = o['dur']; sea(W, S, .05); land_at = D * .44
    f = fish(W, None, (-1.7, -3.2, .62), .25, .60, 1, speed=.8); W.move(f, lambda t: dict(rz=(.9 * smooth((t - land_at + 1.6) / .5) - .1 * math.sin(t * 1.3)), ry=-.55 * smooth((t - land_at + 1.6) / .5) * (1 - smooth((t - land_at - .3) / .8)), dz=.06 * math.sin(t * 2), dx=-1.0 * smooth((t - land_at + .3) / .5) + 1.9 * smooth((t - land_at - 1.0) / 1.8), dy=1.7 * smooth((t - land_at - 1.0) / 1.8)))
    g = car(W, None, (.6, 2.6, .62), (0, 0, 1.05), 1.0, True)
    def drop(t): u = min(1, t / land_at); q = 1 - u; b = max(0, t - land_at); return dict(dz=8.6 * q - .10 * math.exp(-5 * b) * (t > land_at), ry=.16 * q * math.sin(t * 1.6), rx=.22 * q)
    W.move(g, drop); puff = W.mat('#d8c496', 'snow', scale=.6); r = W.r
    for k in range(80):
        a = r.uniform(-L / 2, L / 2); q = r.choice((-1, 1)); c, s = math.cos(1.05), math.sin(1.05); x, y = q * 1.2 * c - a * s + .6, q * 1.2 * s + a * c + 2.6; o_ = W.ball(r.uniform(.12, .42), puff, (x, y, .1), sub=2); v = r.uniform(.5, 2.0)
        W.move(o_, lambda t, v=v, q=q, h=r.uniform(.3, 1.3): (lambda u: dict(dx=q * c * v * (1 - math.exp(-2.2 * u)), dy=q * s * v * (1 - math.exp(-2.2 * u)), dz=h * (1 - math.exp(-2.6 * u)) - .32 * u * u * .4, scale=max(.01, min(1, u * 6) * (1 - u / 2.6)), rz=0) if 0 < u < 2.5 else dict(dz=-6, scale=.01))(t - land_at + .05))      # parked under the sand, never hidden: hiding all of them at once turned the sand they share a paint with black
    for k in range(40): b = W.ball(r.uniform(.02, .07), W.mat('#e8fffb', 'clear'), (.6 + r.uniform(-1.5, 1.5), 2.6 + r.uniform(-3, 3), 0), sub=2); W.move(b, lambda t, a=r.uniform(0, 4), v=r.uniform(1.2, 2.4): dict(dz=(8.6 * max(0, 1 - a / land_at) + 1 + (t - a) * v) if t > a else -5))
    S.exposure = .5
    return lambda t: ((-3.6 + 1.0 * smooth(t / D), -7.0 + 1.3 * smooth(t / D), 1.15 + .25 * smooth(t / D)), (-.1 + .4 * smooth(t / D), .8, 1.35 + .5 * smooth((land_at - t) / land_at + .2)), 56, .01 * math.sin(t))


def grown(W, g, r, n, wake=None):
    sp = []
    for k in range(n):
        w, y, sx = r.random(), r.uniform(-4.3, 4.3), r.choice((-1, 1)); sp.append((sx * 1.28, y, r.uniform(.1, .85), sx, 0, 0) if w < .42 else (sx * 1.30, y, r.uniform(1.85, 2.35), sx, 0, 0) if w < .62 else (sx * r.uniform(.1, 1.0), y, 2.80 - .25 * r.random(), .3 * sx, 0, 1))
    mussels(W, g, sp, 1.15, wake)


def reef(W, S, o):
    """The same car over the years: mussels, weed, anemones, and then the passengers."""
    D = o['dur']; sea(W, S, .048); g = car(W, None, (.4, 2.4, .50), (0, 0, 1.05), 1.0, True); r = W.r; grown(W, g, r, 46, lambda k: .15 + (k * .618 % 1) * D * .48); benches(W, g, True)
    for k in range(17): a = r.uniform(0, TAU); q = r.uniform(2.6, 5.5); h = r.uniform(.8, 2.4); kk = W.group((.4 + q * math.cos(a), 2.4 + 1.2 * q * math.sin(a), 0)); kelp(W, kk, 0, 0, 0, h, r.choice(['#4f7a3a', '#7a8a3a', '#3f6a4a'])); W.move(kk, lambda t, a=.3 + k * D * .028: dict(scale=max(0, back((t - a) / 1.1))))
    t1 = D * .30
    for k in range(20):
        big = k < 3; o_ = fish(W, None, (0, 0, 0), 0, (.52 if big else r.uniform(.26, .40)), 0 if r.random() < .7 else r.randrange(6), speed=1.3, off=k); a0, rad, zz, w = r.uniform(0, TAU), r.uniform(2.3, 4.3), r.uniform(.8, 3.7), r.choice((1, 1, -1)) * r.uniform(.22, .42)
        def f(t, a0=a0, rad=rad, zz=zz, w=w, k=k): u = smooth((t - t1 - k * .10) / 1.6); a = a0 + w * t; R = rad + 13 * (1 - u); return dict(loc=(.4 + R * math.cos(a), 2.4 + 1.25 * R * math.sin(a), zz + 2.5 * (1 - u) + .12 * math.sin(t * 1.5 + k)), rot=(0, 0, a + (PI / 2 if w > 0 else -PI / 2) * u + PI * (1 - u)))
        W.move(o_, f)
    c, s = math.cos(1.05), math.sin(1.05)
    for k, y in enumerate((-2.0, -1.2, .9, 1.8, 2.5)): o_ = fish(W, g, (-.62, y, 1.33), PI, .34, [1, 3, 5, 2, 4][k], speed=.8, off=k); W.move(o_, lambda t, a=D * .52 + .28 * k, k=k: dict(dx=1.2 * (1 - smooth((t - a) / .6)), dz=.04 * math.sin(t * 2 + k), hide=t < a - .05))
    S.exposure = .55
    return lambda t: ((-5.2 * math.cos(.35 * smooth(t / D)) - .2, -4.4 - 1.4 * math.sin(.5 * smooth(t / D)), 1.5 + .7 * smooth(t / D)), (.1, 2.0, 1.45), 58, .01 * math.sin(t))


def line(W, S, o):
    """A whole train of them, on time for ever."""
    D = o['dur']; sea(W, S, .034, at=(0, 6)); r = W.r
    for k in range(5): g = car(W, None, (1.6 - .25 * k, 1.5 + 9.7 * k, .5), (0, .02 * (-1) ** k, .025 * k), 1.0, True); grown(W, g, r, 30 if k < 2 else 12)
    pl = W.group((-2.0, 2.4, 0)); W.cyl(.06, 2.9, W.mat('#6d7672', 'tin'), (-.95, 0, 0), parent=pl); W.cyl(.06, 2.9, W.mat('#6d7672', 'tin'), (.95, 0, 0), parent=pl); W.box((2.5, .09, .72), W.mat('#14181c', 'candy'), (0, 0, 2.7), bev=.03, parent=pl); W.box((2.5, .1, .035), W.mat('#f7f3e8', 'paper'), (0, -.01, 2.95), bev=.005, parent=pl); W.words('Atlantic Ocean', .30, W.mat('#f7f7f2', 'plastic', glow=.8), (0, -.06, 2.66), font=SIGN, parent=pl, depth=.01); mussels(W, pl, [(-.95, -.05, .5, 0, -1, 0), (.95, -.05, 1.0, 0, -1, 0), (1.1, 0, 3.05, 0, 0, 1)], .7)
    for k in range(6): f = fish(W, None, (-3.0 + .1 * (k % 2), -.4 + 1.05 * k, .95 + .1 * (k % 3)), .1, .5, [1, 3, 0, 5, 2, 4][k], .0, ['hat', 'phones', 'tie', 'glasses', 'hat paper', ''][k], .7, k); W.move(f, lambda t, k=k: dict(dz=.06 * math.sin(t * 2 + k), rz=.08 * math.sin(t + k)))
    school(W, None, [(-9, 14, 4), (-2, 13, 4.6), (4, 8, 4.0), (5, 0, 4.4), (0, -8, 5)], 26, .34, 0, 2.0, 1.2); [kelp(W, None, r.uniform(-8, -4.5), r.uniform(1, 20), 0, r.uniform(1, 2.5)) for _ in range(10)]; S.exposure = .5
    return lambda t: ((-2.9 + .4 * smooth(t / D), -5.6 + 1.0 * smooth(t / D), 1.75 + .15 * t / D), (-.8, 6.0, 1.75), 58, .01 * math.sin(t))


def notice(W, S, o):
    """The lyric's own joke: every other station has this sign."""
    D = o['dur']; sea(W, S, .06, at=(0, 2)); r = W.r; bd = W.group((0, 1.4, 3.05)); y, k_ = W.mat('#f2b233', 'plastic'), W.mat('#17171b', 'plastic'); W.box((3.3, .12, 1.75), y, bev=.05, parent=bd); W.box((3.1, .13, 1.55), k_, bev=.03, parent=bd)
    for i, (s, z, q, c) in enumerate([('THIS STATION', .45, .36, y), ('IS UNDER', .0, .36, W.mat('#f7f7f2', 'plastic', glow=.5)), ('MAINTENANCE', -.46, .40, y)]): W.words(s, q, c, (0, -.08, z), font=SIGN, parent=bd, depth=.015)
    for sx in (-1, 1): W.wire([(sx * 1.4, 0, .85), (sx * 1.4, 0, 9)], .02, W.mat('#8b8a84', 'metal'), parent=bd, smooth=False)
    W.move(bd, lambda t: dict(ry=.05 * math.sin(t * 1.4), dz=3.2 * (1 - back((t - .05) / .7)))); g = car(W, None, (0, 6.2, .5), (0, 0, PI / 2), 1.0, True); grown(W, g, r, 34); mussels(W, bd, [(-1.5, -.05, .8, 0, -.4, 1), (1.4, -.05, -.8, 0, -1, 0)], .8)
    for k in range(5):
        f = fish(W, None, (-1.75 + .88 * k, .1 - .35 * (k % 2), .85 + .16 * (k % 2)), PI / 2 + .15 * (k - 2) * -1, .62, [0, 1, 3, 5, 2][k], .35, ['tie hat', 'phones', '', 'glasses', 'hat'][k], .7, k); W.move(f, lambda t, k=k: dict(rz=(PI * .62 * (1 if k < 3 else -1)) * smooth((t - 2.5 - .12 * k) / .35), dz=.05 * math.sin(t * 2.2 + k)))
    S.exposure = .5
    return lambda t: ((.2 - .2 * t / D, -5.4 + .5 * smooth(t / D), 1.5), (0, 1.0, 2.0), 54, .008 * math.sin(t))
