"""The lesson 4: "You have one pizza. I take half. What do you have?" "An enemy."   python maths.py --frames 0,40,90 --scale 50 --spp 16 --out DIR
One camera, no cut, the last frame runs into the first. +x is towards us. Words and times: maths.json (only confirmed lines)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from cast import *
A = args(); J = json.load(open(os.path.join(HERE, 'maths.json'))); D = J['drop']; END = J['frames'] / FPS; SAY = J['say']; GR = SAY['grab']
at = lambda s: D + s - J['at']
BEATS = [at(x) for x in J['beats']]; BP = .66667
def beat(t): return (t - BEATS[0]) / BP
def pulse(t, d=7.): b = beat(t); return math.exp(-d * (b % 1) * BP) * min(1, (b % 1) * BP / .03) if t > D else 0.
F, still = frames(A.frames); sc = begin(A.scale, A.spp, 0 if still and A.blur == .5 else A.blur); rng = np.random.default_rng(8)
CUT_ = (57.0, 59.56); CUTS.update(int(math.ceil(at(x) * FPS - 1e-6)) for x in CUT_)
FF = sorted({g for x in F for g in (x - 1, x, x + 1)})
ENV = json.load(open(os.path.join(HERE, 'maths_mouth.json'))) if os.path.exists(os.path.join(HERE, 'maths_mouth.json')) else {'goose': [], 'blue': [], 'sing': []}
def env(who, t): q = ENV[who]; i = int(round(t * 60)); return q[i] if 0 <= i < len(q) else 0.
HOME, BACK, NIGHT0 = at(61.16), at(61.61), D + .05                            # the school comes back; the second stamp; the light goes
OFF, ON = D + .45, HOME + .20                                                   # the F leaves; the F stops
SPEED = 2.5
def ox(t):
    """How far the F has driven."""
    a, b = .55, .45
    def I(x): return 0. if x <= 0 else (x * x / (2 * a) if x < a else x - a / 2)
    x = min(t, ON) - OFF; y = I(x); z = max(0., min(t, ON) - (ON - b)); return SPEED * (y - z * z / (2 * b))
X1 = ox(END); night = lambda t: ss(NIGHT0, NIGHT0 + .30, t) * (1 - ss(HOME - .05, HOME + .20, t))
SET = lambda t: 0. if t < D + 2 else X1                                          # where the school stands
UP = lambda t: 1 - ss(D + .02, D + .42, t) if t < D + 2 else back((t - HOME + .30) / .42, .8) if t > HOME - .30 else 0.   # its walls: 1 up, 0 gone
RIDE = lambda t: ss(D, D + .22, t) * (1 - ss(HOME + .16, HOME + .42, t))         # 0 on the bench, 1 on the F
DESK = lambda t: (1 - ss(D - .005, D + .05, t)) if t < D + 2 else back((t - HOME - .20) / .20, 1.4) if t > HOME + .20 else 0.

# ---------- the F. It stands across the road, its face to us
FZ, FH = .27, 1.62; red = mat('F', C('E0161B'), rough=.22, coat=1.)
def fsolid():
    B = [((-.02, -.52, FH / 2), (.17, .19, FH / 2)), ((-.02, .0, FH - .15), (.17, .71, .15)), ((-.02, -.06, .42), (.17, .60, .145))]
    v, f, c = sculpt([(box(c_, h_, .055), (1, 1, 1), .0 if i == 0 else .012) for i, (c_, h_) in enumerate(B)], (-.3, -.85, -.1), (.3, .85, FH + .1), .02); return mesh('F', v, f, C('E0161B'), [red])
fo = fsolid()
K = [cuboid((0, -.5, .215), (.44, .33, .05), C('F6C04A'), bev=.03)] + [cuboid((.425, y, .215), (.02, .06, .035), C('FFF3C4')) for y in (-.68, -.32)]; deck = mesh('deck', *merge(K), [mat('deck', rough=.35, coat=.6)], smooth=False)
X, q = lathe([(0, -.05), (.05, -.055), (.06, -.04), (.115, -.045), (.165, -.05), (.18, -.03), (.18, .03), (.165, .05), (.115, .045), (.06, .04), (.05, .055), (0, .05)], 40); rr = np.hypot(X[:, 0], X[:, 1]); wc = np.where((rr > .11)[:, None], C('26222E'), C('FFF3E0')); wc[(np.abs(np.arctan2(X[:, 1], X[:, 0])) < .5) & (rr < .13) & (rr > .05)] = C('E0161B'); wheel = mesh('wheel', X, q, wc, [mat('tyre', rough=.5, coat=.3)])
SEAT = {'santa': V(.02, .06, FZ + FH), 'elf': V(.04, .22, FZ + .565)}
def fgrow(t): return back((t - D + .015) / .24, 1.9) * (1 - ss(HOME + .18, HOME + .36, t)) if t > D - .02 else 0.
def fm_(t):
    k = fgrow(t)
    if k < .004: return None
    hop = .10 * abs(math.sin(math.pi * beat(t))) * RIDE(t); lean = .05 * math.sin(math.pi * beat(t)) * RIDE(t); return T(ox(t), 0, hop) @ T(0, 0, .16) @ R('x', lean) @ R('y', -.10 * ss(OFF - .1, OFF + .3, t) * (1 - ss(OFF + .4, OFF + 1.1, t))) @ T(0, 0, -.16) @ S(k, k, k * (1 + .05 * pulse(t)))
place(fo, F, lambda t: (lambda M: None if M is None else M @ T(0, 0, FZ))(fm_(t))); place(deck, F, fm_)
for x in (-.30, .30):
    for y in (-.90, -.10): o = inst(wheel, np.eye(4)); place(o, F, lambda t, x=x, y=y: (lambda M: None if M is None else M @ T(x, y, .18) @ R('y', ox(t) / .18) @ R('x', math.pi / 2))(fm_(t)))
wheel.location = (0, 0, -9)

# ---------- the brothers
BEN = {'santa': V(-.42, -.46, .50), 'elf': V(-.42, .06, .50)}
def bro_p(t, who):
    red_ = who == 'santa'; s = -1 if red_ else 1; r = RIDE(t); M = fm_(t) if r > 0 else None; b = beat(t); k = pulse(t); n = night(t); p = {}; X = SET(t) if r < 1 else 0
    seat = BEN[who] + V(SET(t), 0, 0); on = ap(M, SEAT[who][None])[0] if M is not None else seat
    pos = mix(seat, on, r) + V(0, 0, 1.0 * r * (1 - r) * (2.2 if red_ else 1.2)); turn = mix(0, .10 * math.sin(math.pi * b), r); root = T(pos) @ R('x', -.6 * turn * s) @ R('z', .10 * s * r)
    sway = math.sin(math.pi * b + (0 if red_ else .7)); scare = bump(t, D, D + .1, D + 1.0, D + 1.5); ask, eff, yes, gr = SAY['one'], SAY['enemy'], SAY['what'], SAY['what']; red__ = red_
    shock = bump(t, D - .16, D - .06, D + 3, D + 4) if t < D + 2 else 0; tail = ss(BACK, END, t)
    if r < .5:                                                                 # in class
        lx = .02 + .10 * bump(t, eff - .25, eff, eff + .5, eff + .8) * (not red_) - .10 * shock; ly = .10 * bump(t, 4.75, 4.95, 5.15, 5.4) * red_
        gz = float(keys(t, [(0, .15), (.9, .1), (1.9, .30), (2.3, .15), (2.75, .55), (yes + .2, .55), (4.7, .5), (5.0, .55 if red_ else .5), (GR - .2, .55), (GR + .2, .35)])) if t < D + 1 else .1; gp = float(keys(t, [(0, .45), (1.9, -.2), (2.2, .40), (2.7, -.25), (eff - .2, -.3), (GR, -.1), (D - .15, -.65)])) if t < D + 1 else mix(.1, .45, tail)
        if red_ and 4.75 < t < 5.35: gz = -.0 + .55 * (1 - bump(t, 4.75, 4.9, 5.2, 5.35)) + .5 * bump(t, 4.75, 4.9, 5.2, 5.35)
        hy = gz * .35; hp = -.10 + .05 * math.sin(2 * t); mo = 0 if red_ else env('blue', t); smug = 0.; stare = bump(t, 2.6, 2.9, D - .3, D - .1) * (not red_)
        p.update(lids=[mix(mix(.34, .12 + .16 * (t < 2.5), red_), .02, shock) + .10 * stare] * 2, brow=(.25 + .9 * shock + .6 * bump(t, 2.5, 2.7, 6.0, 6.3) * red_ - .35 * stare, -.12 - .25 * shock + .75 * stare - .2 * red_ * bump(t, 2.5, 2.7, 6.0, 6.3)), mouth=(1.0 + .5 * smug - .35 * shock, .10 + 1.5 * mo + .9 * shock), gaze=(gz, gp), eyes=1 + .22 * shock)
    else:
        lx = -.05 - .05 * sway + .10 * (1 if red_ else .5) * bump(t, OFF, OFF + .2, OFF + .5, OFF + .9) * -1; ly = .07 * sway * (1 if red_ else .6); back_ = 0.; hy = (1.0 * back_ * (1 if red_ else 1)) + .12 * sway; hp = -.06 + .10 * k; gz = .22 * back_; gp = -.05
        awake = 0 * n; p.update(lids=[mix(.14, .0, awake)] * 2, brow=(.5 + .5 * k + .7 * scare, -.10 - .15 * scare), mouth=(1.2 - .4 * scare - .25 * env('sing', t), .12 + 1.55 * env('sing', t) * (1 if red_ else .75) + .5 * scare), gaze=(gz, gp), eyes=1.05 + .18 * awake + .15 * scare)
        p['brow'] = (.1, .45)
        if t > 1e9: think = 0; p['lids'] = [mix(p['lids'][0], .45, think)] * 2; hp += .10 * think; hy += .1 * math.sin(9 * t) * think
    q = .10 * k * r + .14 * bump(t, D, D + .03, D + .05, D + .2); up = root[:3, :3]
    if r < .5: desk = V(SET(t), 0, 0); hands = [desk + V(-.10 + .02 * i, BEN[who][1] + y * .17, .675 + (.0 if t < D - .1 or t > D + 1 else .2 * shock)) for i, y in enumerate((-1, 1))]; feet = [pos + V(.24, y * .08, -.26) for y in (-1, 1)]
    else:
        wave = ss(OFF + .3, OFF + .6, t); ears = 0.; H = pos + V(0, 0, .56)
        if red_: hp_ = 1 - ss(at(57.42), at(57.60), t); h0 = mix(pos + V(.06, -.24, .70 + .07 * sway), pos + V(.30, -.20, .36), hp_); h1 = mix(pos + V(.06, .24, .70 - .07 * sway), pos + V(.30, .20, .36), hp_)
        else: h0 = ap(M, V(.12, -.33, FZ + .85)[None])[0]; h1 = pos + V(.10, .36 + .03 * sway, .20 + .14 * k)
        E = [pos + V(.0 + lx, y * .235 + ly, .50) for y in (-1, 1)]; hands = [mix(h0, E[0], ears), mix(h1, E[1], ears)]; feet = [pos + V(.24, y * .10, -.17 + .07 * math.sin(math.pi * b + y * 1.3)) for y in (-1, 1)]
    if 0 < r < 1: hands = [mix(h, pos + V(.05, y * .30, .62), 4 * r * (1 - r)) for h, y in zip(hands, (-1, 1))]
    v = (ox(t) - ox(t - .1)) / .1; p.update(root=root, lean=(lx, ly), sq=q, hp=hp, hy=hy, hr=.10 * sway * r, bend=(-.13 - .10 * v / SPEED + .10 * k + .25 * r * (1 - r), (.17 if red_ else .10) * (1 if red_ else 1) + .07 * math.sin(math.pi * b - .8) * r), hands=hands, feet=feet); return p
BRO = {}
for who in ('santa', 'elf'): B_ = Brother(who); B_.make(who, B_.mats()); B_.cache(lambda t, P, B_=B_, who=who: B_.pose(bro_p(t, who), P), F); BRO[who] = B_

# ---------- the goose
G = Goose(); G.make('goose', G.mats()); GS = 1.22; gpos = V(.40, .98, 0)
def goose_run(t):
    y = float(keys(t, [(D + .6, .74), (at(56.9), .70), (at(57.0), .70), (at(57.05), -.90), (at(58.4), -.90), (at(59.2), .90, 'e'), (at(63), .90)])); return V(ox(t) + 1.30 + .22 * math.sin(1.7 * t), y, 0)
def goose_p(t):
    r = ss(D + .30, D + .75, t) * (1 - ss(HOME - .05, HOME + .30, t)); b = beat(t); p = {}; ask, yes, gr = SAY['one'], SAY['what'], SAY['what']; X = V(SET(t), 0, 0); k = pulse(t); g_ = env('goose', t)
    yaw = mix(-1.30, 0., r); pos = mix(gpos + X, goose_run(t), r) + V(0, 0, .35 * r * (1 - r) * 4); root = T(pos) @ R('z', yaw) @ S(GS)
    # in class: the head's place from her own root (x ahead: over the desk)
    lift0, hit0 = gr + 1.02, D; 
    HC = [(0, (.60, 0, 1.20)), (1.0, (.58, .02, 1.22)), (1.9, (.52, 0, 1.28)), (2.18, (.50, -.02, 1.36)), (2.36, (.78, -.16, .93), 'i'), (2.44, (.78, -.16, .93)), (2.70, (.46, 0, 1.34), 'o'), (3.2, (.40, .0, 1.30)), (yes, (.50, 0, 1.24)), (4.7, (.58, 0, 1.18)), (5.1, (.55, 0, 1.20)), (6.1, (.44, 0, 1.32)), (GR - .15, (.50, .0, 1.20)), (GR, (.66, .0, .86), 'i'), (GR + .08, (.66, .0, .86)), (D - .16, (.34, -.02, 1.58), 'o'), (D - .11, (.33, -.02, 1.59)), (D, (.80, .22, .84), 'i'), (D + .25, (.60, .1, 1.1))]
    HPc = [(0, .16), (1.9, .08), (2.18, -.10), (2.36, .85, 'i'), (2.44, .85), (2.70, -.18, 'o'), (3.2, .02), (yes, .10), (4.7, .20), (6.1, -.10), (GR - .15, .3), (GR, .95, 'i'), (GR + .08, .95), (D - .16, -.35, 'o'), (D, .55, 'i'), (D + .25, .1)]
    if t < D + 1.2: hd, hp = keys(t, HC).copy(), float(keys(t, HPc)); hy = float(keys(t, [(0, .50), (1.0, .35), (2.1, .2), (2.4, .1), (2.9, .5), (4.7, .45), (6.1, .5), (D - .2, .1), (D, 0)]))
    else:
        hd = keys(t, [(HOME + .20, (.34, 0, 1.40)), (BACK - .10, (.33, -.02, 1.59)), (BACK, (.80, .22, .84), 'i'), (BACK + .07, (.80, .22, .86)), (END, (.66, 0, 1.13), 's')]).copy(); hp = float(keys(t, [(HOME, 0), (BACK - .10, -.35), (BACK, .55, 'i'), (BACK + .07, .5), (END, .22)])); hy = float(keys(t, [(BACK, 0), (END, .55)]))
    lunge = bump(b % 4, 1.8, 2.5, 2.8, 3.6); lunge = 0; toss = bump(t, at(57.30), at(57.45), at(57.55), at(57.75)); hr_ = V(.58, .07 * math.sin(math.pi * b), 1.10 - .09 * k + .14 * toss); hd = mix(hd, hr_, r); hp = mix(hp, .05 + .22 * lunge, r); hy = mix(hy, .12 * math.sin(math.pi * b / 2) - np.sign(pos[1]) * .22 + .5 * bump(t, at(58.6), at(58.8), at(59.2), at(59.4)), r)
    ang = ss(gr + .7, D - .2, t) if t < D + 1 else 1 - ss(BACK + .08, END, t); ang = max(ang, r); th = 2 * math.pi * t * 2.6
    feet = [G.FOOT * V(1, z, 1) + r * V(.17 * math.sin(th + (z > 0) * math.pi), 0, .13 * max(0, math.cos(th + (z > 0) * math.pi))) for z in (-1, 1)]
    hold = (GR < t < D + .30) or t > D + .30
    p.update(root=root, head=hd, hp=hp, hy=hy, hr=.05 * math.sin(3 * t) * (1 - r), gape=.14 if hold else (.03 + 1.05 * g_) + .5 * bump(t, 2.2, 2.32, 2.36, 2.5), beak=1.15, lids=[mix(.60, .50, ang) - .12 * bump(t, yes, yes + .1, yes + .5, yes + .8)] * 2, brow=(.3 * (1 - ang) + .3 * g_, mix(.05, .55, ang)), gaze=(float(keys(t, [(0, .0), (1.8, .0), (2.2, .2), (3.0, .1), (5.2, .0)])) * (1 - r), .10), pitch=.10 * r + .10 * bump(t, D - .1, D, D + .1, D + .3), bob=.05 * abs(math.sin(th)) * r, roll=.08 * math.sin(th) * r, wing=.05 + .9 * r + .5 * bump(t, D - .3, D - .12, D, D + .2), flap=.45 * math.sin(2 * th) * r, tail=.15 * math.sin(6 * t) * r, feet=feet); return p
G.cache(lambda t, P: G.pose(goose_p(t), P), F); memo = {}
def GH(t):
    q = round(t, 4)
    if q not in memo: G.pose(goose_p(t), G.P.copy()); memo[q] = (G.B.copy(), G.H.copy())
    return memo[q]
sp = spectacles(); place(sp, F, lambda t: GH(t)[1]); bn = bun(); place(bn, F, lambda t: GH(t)[1])
pl = pearls(mat('pearl', C('FFF4EC'), rough=.12, coat=1.)); place(pl, F, lambda t: (lambda B, H: T(*mix(ap(B, V(.17, 0, .72)[None])[0], ap(H, V(.30, 0, 1.0)[None])[0], .40)) @ slerp(B @ S(1 / GS), H @ S(1 / GS), .4) @ R('y', .35) @ S(GS * .98))(*GH(t)))
st = stamp(); REST = V(.02, .33, .645); PAD = V(-.02, -.30, .68)                 # it waits on the desk; the paper
def stampm(t):
    gr = GR
    if t < gr: return T(REST) @ R('z', .3)
    if t > HOME + .2: return T(V(X1, 0, 0) + REST) @ R('z', .3)
    if t > D + .30: x = t - D - .30; return T(.9 + 2 * x, .6 + 3 * x, .7 + 3 * x - 8 * x * x) @ R('x', 9 * x) if x < .7 else None
    H = GH(t)[1]; M = H @ T(.70, 0, 1.055) @ R('y', .55 if False else 0) @ R('x', math.pi / 2) @ T(0, 0, -.29); hit = max(bump(t, D - .035, D - .002, D + .03, D + .08), bump(t, BACK - .035, BACK - .002, BACK + .06, BACK + .061)); x = ss(gr, gr + .09, t)
    N = H @ T(.70, 0, 1.055) @ R('y', -(.30 if t < D else 0)) @ T(0, 0, -.29); N[:3, :3] /= np.linalg.norm(N[:3, 0]); P_ = T(V(SET(t) if t > D + 2 else 0, 0, 0) + PAD); L = N.copy()
    if x < 1: Q = T(REST) @ R('z', .3); L = slerp(Q, N, x); L[:3, 3] = mix(Q[:3, 3], N[:3, 3], x)
    if hit > 0: q = slerp(L, P_, hit); q[:3, 3] = mix(L[:3, 3], P_[:3, 3], hit); L = q
    return L
place(st, F, stampm)

# ---------- the school: a floor, three walls that fall away, the board, the desk
wood = mat('wood', rough=.55, coat=.2, bump=.25, bscale=20, noise=.08, nscale=6); chalkm = mat('chalk', C('FFFDF0'), rough=.9, emit=.35); W_, TRIM = C('F4C86A'), C('B5532A')
fl = merge([cuboid((-2.0 + .30 * i, .0 + .9 * ((i + j) % 2) * 0 + (j - 1.5) * .92, -.02), (.146, .455, .03), C('C98A50') if (i + j) % 2 else C('DDA066'), bev=.006) for i in range(20) for j in range(4)]); flo = mesh('floor', *fl, [wood], smooth=False); place(flo, F, lambda t: T(SET(t), 0, .022 - .10 * (1 - min(1, UP(t) * 1.6))))
L = [cuboid((-.03, 0, 1.6), (.04, 1.85, 1.6), W_), cuboid((.02, 0, .40), (.03, 1.85, .40), C('E8794A')), cuboid((.05, 0, .82), (.03, 1.85, .035), C('FFF0D0')), cuboid((.05, 0, .07), (.03, 1.85, .07), TRIM)]; wb = mesh('wallb', *merge(L), [mat('paintwall', rough=.7)], smooth=False)
L = [cuboid((.04, -.06, 1.86), (.03, .98, .64), C('8A4B22'), bev=.02), cuboid((.075, -.06, 1.86), (.012, .92, .58), C('1F5C48'), bev=.004), cuboid((.11, -.06, 1.235), (.05, .90, .02), C('8A4B22'))] + [cuboid((.13, -.5 + .16 * i, 1.265), (.012, .05, .012), C(h)) for i, h in enumerate(('FFFFFF', 'FFD23B', 'FF7A9A'))]; bd = mesh('board', *merge(L), [mat('boardm', rough=.6)], smooth=False)
FR = [(.50, .98), (.60, .90), (.68, .86), (.80, .80), (.95, .74), (.90, .60), (.80, .47), (.86, .40), (.84, .28), (.92, .16), (.80, .08), (.68, .12), (.58, .10), (.56, .00), (.42, .02), (.22, .10), (.26, .30), (.24, .46), (.16, .58), (.02, .66), (.04, .74), (.18, .72), (.22, .82), (.32, .78), (.42, .88), (.50, .98)]
def tube(pts, r, col=(1, 1, 1)): L = []; 
def chalk(pts, r=.011):
    cu = bpy.data.curves.new('chalk', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r; s_ = cu.splines.new('POLY'); s_.points.add(len(pts) - 1)
    for q, (y, z) in zip(s_.points, pts): q.co = (0, y, z, 1)
    cu.materials.append(chalkm); o = bpy.data.objects.new('chalk', cu); bpy.context.collection.objects.link(o); return o
FONT = bpy.data.fonts.load(os.path.join(HERE, '..', '..', 'fonts', 'TitanOne-Regular.ttf')); HAND = bpy.data.fonts.load(os.path.join(HERE, '..', '..', 'fonts', 'CoveredByYourGrace.ttf'))
FACEUS = np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]])       # text lies in xy facing z: stand it up, facing us
def text(w, size, m, font=None, ext=.10, bev=.022, off=0.):
    c = bpy.data.curves.new(w, 'FONT'); c.body = w; c.font = font or FONT; c.size = size; c.extrude = size * ext; c.bevel_depth = size * bev; c.bevel_resolution = 2; c.offset = off; c.align_x = 'CENTER'; c.align_y = 'BOTTOM_BASELINE'; c.materials.append(m); o = bpy.data.objects.new(w, c); bpy.context.collection.objects.link(o); return o
OY, OZ, SC = -.52, 1.36, .98
mp = text('1 - 1/2 = ?', .40, chalkm, HAND, .02, .01); star = text(' ', .1, chalkm, HAND, .02, .01); geo = text('MATHS', .15, chalkm, HAND, .02, .01); anym = text('SET LATE', .56, chalkm, HAND, .015, .012)
BW = lambda t: T(SET(t) - 1.55, 0, 0) @ R('y', -1.5 * (1 - UP(t)) if t < D + 2 else -1.5 * (1 - UP(t))) if UP(t) > .02 else None
def onwall(M): return lambda t: (lambda B: None if B is None else B @ M)(BW(t))
place(wb, F, onwall(np.eye(4))); place(bd, F, onwall(np.eye(4))); late = lambda t: D + 2 < t < END - .10
def when(fn, ok): return lambda t: fn(t) if ok(t) else None
place(mp, F, when(onwall(T(.10, -.14, 1.74) @ FACEUS), lambda t: not late(t))); place(star, F, when(onwall(T(.10, .04, 1.80) @ FACEUS), lambda t: not late(t))); place(geo, F, when(onwall(T(.10, .55, 2.24) @ FACEUS), lambda t: not late(t)))
place(anym, F, when(onwall(T(.10, -.06, 1.66) @ FACEUS), lambda t: late(t) and t > at(61.31) - .05))
for i, l in enumerate('ABCDEFGH'):
    o = text(l, .20, mat('abc' + l, C('E0161B') if l == 'F' else C('2C6E8F'), rough=.5), None, .03, .01); cd = mesh('card', *cuboid((0, 0, 0), (.008, .125, .135), C('FFF8EA'), bev=.004), [chalkm]); place(cd, F, onwall(T(.03, (i - 3.5) * .30, 2.76))); place(o, F, onwall(T(.045, (i - 3.5) * .30, 2.69) @ FACEUS))
for s in (-1, 1):
    L = [cuboid((0, 0, 1.6), (2.6, .04, 1.6), W_), cuboid((0, -.02, .40), (2.6, .05, .40), C('E8794A')), cuboid((0, -.03, .82), (2.6, .05, .035), C('FFF0D0'))]; o = mesh('side', *merge(L), [bpy.data.materials['paintwall']], smooth=False); place(o, F, lambda t, s=s: T(SET(t) + 1.0, s * 1.84, -3.3 * (1 - UP(t))) @ S(1, -s, 1) if UP(t) > .02 else None)
L = [cuboid((.03, -.16, .60), (.24, .70, .035), C('D98B45'), bev=.02)] + [cuboid((x, y, .29), (.03, .03, .29), C('3E7C8C')) for x in (-.15, .21) for y in (-.80, .48)] + [cuboid((.255, -.16, .50), (.012, .66, .075), C('C67A38'))]; dk = mesh('desk', *merge(L), [wood], smooth=False)
def deskm(t): k = DESK(t); return T(SET(t), 0, 0) @ S(1, 1, max(k, 1e-3)) if k > .01 else None
place(dk, F, deskm)
bn_ = mesh('bench', *merge([cuboid((-.46, -.20, .42), (.16, .62, .03), C('C67A38'))] + [cuboid((x, y, .2), (.03, .03, .2), C('3E7C8C')) for x in (-.55, -.37) for y in (-.7, .3)]), [wood], smooth=False); place(bn_, F, deskm)
pp = mesh('paper_', *cuboid((0, 0, 0), (.13, .18, .003), C('FFFFFF'), bev=.001), [chalkm]); place(pp, F, lambda t: None)
from slate_pizza import pizza_parts
PZ = pizza_parts(mesh, sculpt, cap, lathe, mat, C, inst); redink = mat('ink', C('D9101A'), rough=.6, emit=.15); fk = text('F', .26, redink, None, .004, .0); place(fk, F, lambda t: T(X1 - .11, -.36, .648) @ R('z', math.pi / 2) if False else None)
ap_ = sculpt([(ell((0, 0, .055), (.062, .062, .055)), C('E23A2A'), 0), (cap((0, 0, .10), (.012, 0, .135), .007), C('5A3A1C'), .004), (ell((.03, .01, .125), (.028, .012, .008)), C('58A83A'), .003)], (-.08, -.08, -.01), (.09, .08, .16), .006); apl = mesh('apple', *ap_, [mat('apple', rough=.2, coat=.8)]); place(apl, F, lambda t: (lambda M: None if M is None else M @ T(.12, -.72, .635))(deskm(t)))
for i, (y, a, h) in enumerate(((.10, .5, 'FFC23A'), (.16, .9, '2C9FD0'))): o = mesh('pencil', *cuboid((0, 0, 0), (.09, .009, .009), C(h)), [wood]); place(o, F, lambda t, y=y, a=a: (lambda M: None if M is None else M @ T(.13, y, .645) @ R('z', a))(deskm(t)))
sheet = mesh('sheet', [(x, y, .03 * math.sin(3 * x * 9)) for x in np.linspace(-.11, .11, 5) for y in (-.15, .15)], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(4)], mats=[chalkm]); sheet.location = (0, 0, -9)
for i in range(24):                                                              # homework in the air
    o = inst(sheet, np.eye(4)); a = rng.uniform(0, 6.28); v = V(rng.uniform(-1.2, 1.7), math.sin(a) * rng.uniform(.6, 1.7), rng.uniform(3.0, 6.6)); r_ = rng.uniform(-6, 6, 3)
    def sh(t, v=v, r_=r_, i=i):
        x = t - D
        if x < 0 or x > 1.15: return None
        q = (1 - math.exp(-2.2 * x)) / 2.2; p = V(0, -.15, .7) + v * q * 1.6 + V(0, .1 * math.sin(4 * x + i), -.45 * x); return T(p) @ R('x', r_[0] * q * 1.6) @ R('y', r_[1] * q * 1.6) @ R('z', r_[2] * q) if p[2] > .02 else None
    place(o, F, sh)
sm = mat('smoke', C('FFF4EA'), rough=1.); PF = [mesh('puff%d' % i, *puff(rng, .16, 7, 1.), mats=[sm]) for i in range(3)]
for o in PF: o.location = (0, 0, -9)
def puffs(t0, x0, n, R_, size, life=.6, y0=0., up=.2):
    for i in range(n):
        o = inst(PF[i % 3], np.eye(4)); a = 6.283 * i / n + rng.uniform(-.2, .2); r = R_ * rng.uniform(.8, 1.15); s_ = size * rng.uniform(.75, 1.25)
        def pf(t, a=a, r=r, s_=s_):
            x = (t - t0) / life
            if x < 0 or x > 1: return None
            e = 1 - (1 - x) ** 3; return T(x0 + math.cos(a) * r * e, y0 + math.sin(a) * r * e, .08 + up * e) @ S(s_ * max(1e-3, math.sin(math.pi * min(1, .15 + x * .85)) ** .8))
        place(o, F, pf)
def pz(M, x): return None if M is None else M @ T(x, 0, 0)
WHOLE = lambda t: T((X1 if t > D + 2 else 0) + .06, -.20, .652) @ R('z', math.pi / 2)
def beakp(t): H = GH(t)[1]; M = H @ T(.70, 0, 1.00) @ R('z', math.pi); M = M.copy(); M[:3, :3] /= np.linalg.norm(M[:3, 0]); return M @ T(-.10, 0, 0)
def wingp(t): B = GH(t)[0]; M = B @ T(-.02, -.33, .50) @ R('x', -1.45) @ R('z', 1.57); M = M.copy(); M[:3, :3] /= np.linalg.norm(M[:3, 0]); return M
TAKE, TOSS, CATCH, SPLAT = 2.40, at(57.42), at(58.62), at(61.45)
def half_goose(t):
    '''Hers: off the desk in her beak, under her wing while she talks, in her beak when she runs, up in the air on FULL PLATTER, caught whole, put down at the end.'''
    if t < TAKE: return WHOLE(t) @ R('z', math.pi)
    if t < 3.45: return slerp_m(slerp_m(WHOLE(t) @ R('z', math.pi), beakp(t), ss(TAKE, TAKE + .06, t)), wingp(t), ss(2.95, 3.35, t))
    if t < D + .55: return slerp_m(wingp(t), beakp(t), ss(D + .25, D + .5, t))
    if t < TOSS: return beakp(t)
    if t < CATCH: k = (t - TOSS) / (CATCH - TOSS); c = mix(mix(beakp(TOSS)[:3, 3], beakp(CATCH)[:3, 3], k), sky(t), math.sin(math.pi * k) ** .7); M = slerp_m(beakp(t), spin(t), ss(0, .22, k) * (1 - ss(.80, 1, k))); M[:3, 3] = c; return M
    if t < SPLAT - .25: return beakp(t)
    k = clamp((t - SPLAT + .25) / .25); return slerp_m(beakp(t), WHOLE(t) @ R('z', math.pi), k ** 2)
sky = lambda t: V(ox(t) + .75, -.05, 2.62); spin = lambda t: T(sky(t)) @ np.array([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1.]]) @ R('z', 5.5 * (t - TOSS))
def slerp_m(A_, B_, k): M = slerp(A_, B_, clamp(k)); M[:3, 3] = mix(A_[:3, 3], B_[:3, 3], clamp(k)); return M
def half_boys(t):
    '''Theirs: on the desk, in Red's hands, thrown up to meet the other half; from then on it is one pizza.'''
    if t < D: return WHOLE(t)
    held = lambda u: T(ox(u) + .34, .06, FZ + FH + .42) @ R('y', -.9) @ R('z', math.pi / 2) if u < HOME else WHOLE(u)
    if t < TOSS: return slerp_m(WHOLE(0), held(t), ss(D, D + .3, t))
    if t < TOSS + .32: return slerp_m(held(t), spin(t), ss(TOSS, TOSS + .32, t))
    M = half_goose(t); return M @ R('z', math.pi)
for o, Mx in PZ['a']: place(o, F, lambda t, Mx=Mx: half_boys(t) @ Mx)
for o, Mx in PZ['b']: place(o, F, lambda t, Mx=Mx: half_goose(t) @ Mx)
for o, Mx in PZ['odd']: place(o, F, lambda t, Mx=Mx: half_boys(t) @ Mx if t < TOSS + .5 else None)
for o, Mx in PZ['F']: place(o, F, lambda t, Mx=Mx: half_boys(t) @ Mx if t >= TOSS + .5 else None)
puffs(D, 0, 16, 1.25, 1.35, .7); puffs(HOME + .20, X1, 12, 1.1, 1.0, .5)

# ---------- the town
cob = mat('road', rough=.85, bump=.35, bscale=16, noise=.10, nscale=3); XA, XB = -16., X1 + 6
def slab(name, x0, x1, y0, y1, z, h, m, col): return mesh(name, *cuboid(((x0 + x1) / 2, (y0 + y1) / 2, z - h / 2), ((x1 - x0) / 2, (y1 - y0) / 2, h / 2), C(col), bev=.02), [m], smooth=False)
slab('ground', -70, XB + 12, -40, 40, -.05, .1, cob, 'B8D67A'); slab('road', -40, XB + 8, -1.62, 1.62, -.012, .06, cob, '8C93B8')
for s in (-1, 1): slab('kerb', -40, XB + 8, *sorted((s * 1.62, s * 2.1)), .05, .12, cob, 'F3DFC4')
dash = mesh('dash', *cuboid((0, 0, 0), (.32, .05, .006), C('FFF6E0'), bev=.003), [cob]); dash.location = (0, 0, -9)
for i in range(int((XB - XA) / 1.3)): inst(dash, T(XA + 1.3 * i, 0, -.008))
glass = mat('window', C('35507E'), rough=.12, coat=1., emit=1., emitcol=C('FFC04A')); hw = mat('house', rough=.75)
def house(i, col, trim, roof):
    w, h = (1.05, 1.25, .95, 1.15)[i], (2.6, 3.1, 3.5, 2.8)[i]; L, G_ = [cuboid((0, 0, h / 2), (.7, w, h / 2), C(col), bev=.03), cuboid((0, 0, h), (.76, w + .05, .06), C(trim))], []
    a = np.array([(sx * (.70 - .22 * k), sy * (w - .20 * k), h + .06 + .75 * k) for k in (0, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); L.append((a, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], C(roof))); L.append(cuboid((.1, w * .5, h + .95), (.09, .12, .25), C('C0603C')))
    for face in (0, 1):                                                          # the end that looks at us, the side on the street (-y)
        n = 2 if face == 0 else 2; wd = .7 if face == 0 else w
        for r in range(int((h - .5) / .78)):
            for c in range(n):
                u = (c - (n - 1) / 2) * wd * .95; z = .85 + .78 * r
                for lst, half, dep, cc in ((L, (.19, .28), .02, trim), (G_, (.135, .225), .035, '35507E')):
                    M_ = ((0, -w, z), (half[0], dep, half[1])) if False else None
                    if face == 0: lst.append(cuboid((-.0 + u, -w, z), (half[0], dep, half[1]), C(cc), bev=.01))
                    else: lst.append(cuboid((.7, u, z), (dep, half[0], half[1]), C(cc), bev=.01))
    L.append(cuboid((0, -w - .10, .62), (.55, .16, .03), C(roof), R('x', .35))); return mesh('house%d' % i, *merge(L), [hw], smooth=False), mesh('win%d' % i, *merge(G_), [glass], smooth=False)
HS = [house(i, *q) for i, q in enumerate((('F7E3C2', 'FFFFFF', '51699C'), ('F3A9A0', 'FFF3E6', '6C5B9A'), ('BFE0D8', 'FFFFFF', '3F6C8C'), ('FFD48A', 'FFF8EC', 'A6506A')))]
for a, b_ in HS: a.location = b_.location = (0, 0, -30)
HOUS = []
def dancing(M, t, i, h=.16, lean=.045):
    '''A house on the beat: it leans left and right, squashes on the kick and hops on every other beat.'''
    if t < D: return M
    a = ss(D, D + .3, t) * (1 - ss(HOME, HOME + .3, t)); b = beat(t) + .0; x = b % 1; s_ = 1 if i % 2 else -1; up = h * (4 * x * (1 - x)) ** 1.2 * (1 if (int(b) + i) % 2 else .25); return M @ T(0, 0, a * up) @ R('x', a * lean * s_ * math.sin(math.pi * b)) @ S(1 + .05 * a * pulse(t, 9), 1 + .05 * a * pulse(t, 9), 1 - .07 * a * pulse(t, 9))
for s in (-1, 1):
    x = XA; i = 0 if s < 0 else 2
    while x < XB:
        k = rng.uniform(.92, 1.15)
        for q in HS[i % 4]: o = inst(q, np.eye(4)); HOUS.append((o, T(x, s * (2.12 + (1.05, 1.25, .95, 1.15)[i % 4] * .72), 0) @ S(1, s, 1) @ S(.95, .72, k), i))
        x += 1.62; i += int(rng.integers(1, 4))
for o, M, i in HOUS: place(o, F, lambda t, M=M, i=i: dancing(M, t, i))
v, f = puff(rng, .42, 9, 1.1); lm = merge([(v + [0, 0, 1.35], f, C('5FB548')), (lathe([(.05, 0), (.04, 1.2)], 10)[0], lathe([(.05, 0), (.04, 1.2)], 10)[1], C('8A5A34'))]); tree = mesh('tree', *lm, [mat('leafm', rough=.8, bump=.5, bscale=18)]); tree.location = (0, 0, -30)
for i in range(int((XB - XA) / 3.2)):
    for s in (-1, 1): o = inst(tree, np.eye(4)); place(o, F, lambda t, i=i, s=s: dancing(T(XA + 3.2 * i + (1.6 if s > 0 else 0), s * 1.88, .04) @ S(.62, .62, .72), t, i, .22, .10))
def eiffel():
    m = lambda z: 1.9 * (1 - z / 11.) ** 1.9 + .10; L = []; c = C('B4654A')
    zs = np.r_[np.linspace(0, 2.4, 5), np.linspace(3.0, 11, 13)]
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        for a, b_ in zip(zs, zs[1:]): p, q = V(sx * m(a), sy * m(a), a), V(sx * m(b_), sy * m(b_), b_); L.append((cap_mesh(p, q, .11 if a < 3 else .07), None, c))
    for a, b_ in zip(zs, zs[1:]):
        for (s1, s2) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            for u, w in ((a, b_), (b_, a)):
                if a >= 1.2: L.append((cap_mesh(V(s1[0] * m(u), s1[1] * m(u), u), V(s2[0] * m(w), s2[1] * m(w), w), .035), None, c))
    out = [(v_, f_, c_) for (v_, f_), _, c_ in L] + [cuboid((0, 0, z), (m(z) + .16, m(z) + .16, .10), C('8C4A38')) for z in (2.5, 4.9)] + [cuboid((0, 0, 11.2), (.03, .03, .6), C('8C4A38'))]; return mesh('eiffel', *merge(out), [mat('iron', rough=.5)], smooth=False)
def cap_mesh(p, q, r): X, f_ = lathe([(r, 0), (r, 1)], 6); d = q - p; M = frame(p, d, (.3, .2, 1)); X = X[:, [2, 0, 1]] * [np.linalg.norm(d), 1, 1]; return ap(M, X), f_
ei = eiffel(); place(ei, F, lambda t: T(-9 + .80 * ox(t), 2.7, 0) @ R('x', .035 * math.sin(math.pi * beat(t)) * ss(D, D + .3, t)) @ S(1.05, 1.05, 1.05 * (1 + .05 * pulse(t))))
cm = mat('cloud', C('FFFFFF'), rough=1., emit=.45, emitcol=(.95, .97, 1)); CL = []
for y, z, s in ((-5.0, 9.5, 1.3), (4.5, 12.0, 1.7), (-1.5, 14.5, 1.0)): v, f = puff(rng, s, 8, .7); o = mesh('cloud', v[:, [1, 0, 2]], [q[::-1] for q in f], mats=[cm]); place(o, F, lambda t, y=y, z=z: T(-20 + .92 * ox(t), y + .12 * t, z))
mo = mesh('moon', *uv_sphere(1.15, 40, 26), mats=[mat('moon', C('FFF1C4'), rough=1., emit=1.1, bump=.3, bscale=3)]); place(mo, F, lambda t: T(-18 + .95 * ox(t), -3.4, 5.0 + 6.2 * back((t - NIGHT0) / .6, 1.1)) if night(t) > .01 else None)

# ---------- the sung words: every phrase a gate they have just driven under
LOOK = {'stone': ('FFF1D2', '7A5A3A', 'E9CFA0'), 'pink': ('FF5FA8', '5A1246', 'FFC0DC'), 'glass': ('6FE3FF', '123E7A', '2F7BC8'), 'stairs': ('FFD21F', '7A2A00', 'FF9A2A'), 'gold': ('FFC21A', '5A3200', '3E9C86'), 'wheels': ('FFFFFF', 'C0101A', 'FFD21F'), 'banner': ('FFE14A', '123E9A', 'FFFFFF'), 'eyes': ('FFE9A8', '2A1A6A', '6A4AD0'), 'neon': ('7CFFD8', '0E3A5A', 'FF4FA0'), 'cloud': ('5A3AB0', 'FFFFFF', 'FFFFFF')}
bpy.context.view_layer.update(); eyeb = mesh('leye', *(lambda e: (e[0], e[1], e[2]))(eyeball(a=.55, b=.55)), [mat('leye', rough=.06, coat=1., emit=.35)]); eyeb.location = (0, 0, -9)
for gi, g in enumerate(J['gates']):
    face, edge, post = LOOK[g['look']]; fm = mat('face%d' % gi, C(face), rough=.3, coat=.5, emit=.42); em = mat('edge%d' % gi, C(edge), rough=.45, emit=.15); pm = mat('post%d' % gi, C(post), rough=.45, coat=.3, emit=.08); on, off = at(g['on']), at(g['off']); roll = g['look'] == 'wheels'; x0 = ox(on) - 1.35; nr = len(g['rows']); size = .66 if nr == 3 else .80; up_ = {0: .30, 1: .34, 2: .62, 3: .62, 4: .62, 5: .30, 6: .30}.get(gi, 0.); top = (3.24 if nr == 3 else 3.42) + up_
    def base(t, on=on, off=off, x0=x0, roll=roll):
        if t < on - .10 or t > off + .22: return None
        fall = ss(off, off + .22, t); return T(ox(t) - 1.35 if roll else x0, 0, .03 * pulse(t)) @ R('y', -1.45 * fall * fall) @ S(1 - .3 * fall)
    rise = lambda t, on=on: back((t - on + .10) / .20, 1.5)
    hb = top - .16; L = [cuboid((0, y, hb / 2), (.11, .11 if g['look'] != 'stone' else .17, hb / 2), C(post)) for y in (-1.42, 1.42)] + [cuboid((0, 0, hb), (.13, 1.60, .07), C(post))]
    if g['look'] == 'stone': L += [cuboid((0, y, .12), (.2, .26, .12), C('D6B882')) for y in (-1.42, 1.42)] + [cuboid((0, y, hb - .24), (.17, .24, .05), C('D6B882')) for y in (-1.42, 1.42)]
    if g['look'] == 'gold': X, q = lathe([(.24, 0), (.20, .1), (.12, .2), (.11, hb - .2), (.2, hb)], 20); L = [(X + [0, y, 0], q, C('3E9C86')) for y in (-1.42, 1.42)] + L[2:]
    if g['look'] == 'cloud': L = []
    if g['look'] == 'stairs': L += [cuboid((.0, -1.1 + .55 * i, hb + .05 + .10 * i), (.14, .28, .05 + .10 * i), C('FF7A2A') if i % 2 else C('FF9A2A')) for i in range(0)]
    if L: po = mesh('gate%d' % gi, *merge(L), [pm], smooth=False); place(po, F, lambda t, base=base, rise=rise: (lambda B: None if B is None else B @ S(1, 1, max(.01, rise(t))))(base(t)))
    if roll:
        for y in (-1.42, 1.42): o = inst(wheel, np.eye(4)); place(o, F, lambda t, y=y, base=base: (lambda B: None if B is None else B @ T(0, y, .50) @ R('y', ox(t) / .5) @ R('x', math.pi / 2) @ S(2.7))(base(t)))
    if g['look'] == 'cloud':
        fs = [(ell((0, y, z), (.30, r, r * .8)), (1, 1, 1), .10) for y, z, r in ((-1.15, 3.62, .52), (-.6, 3.98, .60), (.1, 4.10, .66), (.75, 3.95, .60), (1.2, 3.58, .52), (.5, 3.35, .55), (-.4, 3.32, .58))]; v, f, _ = sculpt(fs, (-.5, -1.9, 2.5), (.5, 1.9, 5.0), .035); o = mesh('think', v, f, mats=[mat('think', C('FFFFFF'), rough=.9, emit=.55)]); place(o, F, lambda t, base=base, rise=rise, up_=up_: (lambda B: None if B is None else B @ T(-.35, 0, 4.0 + up_) @ S(rise(t)) @ T(0, 0, -3.7))(base(t)))
        for j, (y, z, r) in enumerate(((.30, 3.02, .14), (.22, 2.80, .09))): X, q = uv_sphere(r, 16, 12); o = mesh('bub', X, q, mats=[bpy.data.materials['think']]); place(o, F, lambda t, y=y, z=z, base=base, rise=rise: (lambda B: None if B is None else B @ T(.2, y, z) @ S(rise(t)))(base(t)))
    for r, row in enumerate(g['rows']):
        z = top + (nr - 1 - r) * size * .87; obs = [(text(w, size, fm, ext=.13, bev=.018), text(w, size, em, ext=.10, bev=.018, off=size * .045), ts) for w, ts in row]; bpy.context.view_layer.update(); wd = [a.dimensions.x for a, _, _ in obs]; gap = size * .26; tot = sum(wd) + gap * (len(wd) - 1); fit = min(1.10, 2.75 / tot); x = -tot * fit / 2
        for i, ((a, b_, ts), w_) in enumerate(zip(obs, wd)):
            cy = x + w_ * fit / 2; x += (w_ + gap) * fit; ts = at(ts); step = (.16 * (i + 2 * (nr - 1 - r) * 0 + (r == 1) * 0) if g['look'] == 'stairs' else 0)
            def wm(t, ts=ts, cy=cy, z=z, fit=fit, base=base, i=i, step=step, dx=0.):
                B = base(t)
                if B is None or t < ts - .06: return None
                s = back((t - ts + .06) / .15, 2.0); return B @ T(.0 + dx, cy, z + step) @ FACEUS @ R('z', .035 * math.sin(2 * t + i) + .10 * ring(t - ts, 4, 7)) @ S(fit * s, fit * s * (1 + .06 * pulse(t)), s)
            place(a, F, lambda t, wm=wm: wm(t, dx=.06)); place(b_, F, lambda t, wm=wm: wm(t, dx=-.04))
            if g['look'] == 'eyes' and a.data.body == 'AWAKE':
                for li in range(5):
                    for e in (-1, 1):
                        o = inst(eyeb, np.eye(4)); u = (li - 2) * w_ / 5.05
                        place(o, F, lambda t, wm=wm, u=u, e=e, li=li: (lambda M: None if M is None else M @ np.linalg.inv(FACEUS) @ T(.13, u + e * .075, size * .40) @ R('z', .5 * math.sin(3.2 * t + li)) @ R('y', .2 * math.cos(2.3 * t + li)) @ S(.082, .082, .082 * (.12 if (t * 1.3 + li * .37) % 1.6 < .10 else 1)))(wm(t)))

# ---------- light, sky, camera
kv, bg = world(sc)
for f in FF: n = night(f / FPS); kv.outputs[0].default_value = n; kv.outputs[0].keyframe_insert('default_value', frame=f); bg.inputs[1].default_value = mix(1.0, .95, n); bg.inputs[1].keyframe_insert('default_value', frame=f)
def keyed(o, fn):
    for f in FF: o.data.energy = fn(f / FPS); o.data.keyframe_insert('energy', frame=f)
def nodekey(m, name, fn):
    s_ = m.node_tree.nodes['Principled BSDF'].inputs[name]
    for f in FF: s_.default_value = fn(f / FPS); s_.keyframe_insert('default_value', frame=f)
nodekey(glass, 'Emission Strength', lambda t: 1.5 * night(t) * (.8 + .2 * pulse(t))); nodekey(cm, 'Emission Strength', lambda t: mix(.45, .06, night(t)))
keyed(lamp('SUN', 'sun', (0, 0, 9), (-4.0, -2.6, 3.4), (1., .94, .84), 4.2, .06), lambda t: mix(4.2, .10, night(t))); keyed(lamp('SUN', 'moonl', (0, 0, 9), (4.5, 3, 5.0), C('8E9BFF'), 0, .2), lambda t: 1.6 * night(t))
def follow(o): 
    b0 = np.array(o.location)
    for f in FF: o.location = b0 + V(ox(f / FPS), 0, 0); o.keyframe_insert('location', frame=f)
k1 = lamp('AREA', 'key', (3.4, -2.4, 3.6), (0, 0, 1.2), (1., .92, .84), 0, 1.8); follow(k1); keyed(k1, lambda t: 120 + 180 * night(t)); k2 = lamp('AREA', 'rimm', (-2.4, 2.8, 3.4), (0, 0, 1.4), C('FF4FB0'), 0, 1.4); follow(k2); keyed(k2, lambda t: 330 * night(t) * (.75 + .4 * pulse(t, 5))); k3 = lamp('AREA', 'rimc', (-2.4, -2.8, 3.4), (0, 0, 1.4), C('30D0FF'), 0, 1.4); follow(k3); keyed(k3, lambda t: 330 * night(t) * (.75 + .4 * pulse(t, 5)))
KE = [(0, (3.30, -.42, 1.42)), (1.6, (3.30, -.42, 1.42)), (2.5, (3.0, -.46, 1.36), 'e'), (3.4, (3.35, -.42, 1.38), 'e'), (4.7, (3.35, -.44, 1.36)), (5.2, (2.55, -.30, 1.12), 'e'), (6.15, (2.45, -.28, 1.12)), (GR + .1, (3.4, -.44, 1.42), 'e'), (D - .12, (3.6, -.46, 1.46)), (D, (3.5, -.46, 1.42)), (D + .30, (6.0, -.45, 1.75), 'o'), (at(56.9), (5.9, -.55, 1.50)), (HOME, (6.0, 0, 1.7)), (HOME + .42, (3.4, -.44, 1.50), 'e'), (END, (3.30, -.42, 1.42), 'e')]
KA = [(0, (-.1, .06, 1.16)), (1.6, (-.1, .06, 1.16)), (2.5, (-.1, .06, 1.10), 'e'), (3.4, (-.1, .08, 1.18), 'e'), (4.7, (-.1, .08, 1.18)), (5.2, (-.3, -.02, 1.02), 'e'), (6.15, (-.3, -.02, 1.02)), (GR + .1, (-.1, .04, 1.2), 'e'), (D - .12, (-.1, .0, 1.36)), (D, (-.1, -.02, 1.14)), (D + .30, (-.3, .08, 2.18), 'o'), (at(56.9), (-.3, .08, 2.22)), (HOME, (-.3, 0, 2.1)), (HOME + .42, (-.1, .06, 1.2), 'e'), (END, (-.1, .06, 1.16), 'e')]
FO = [(0, 40), (D, 40), (D + .30, 47, 'o'), (HOME, 47), (HOME + .42, 41, 'e'), (END, 40)]
# three cuts, on bar lines of the song: the third bar, the bar where the drums drop out, the bar where they are back
SHOT = [(at(57.0), [(0, (4.6, -1.0, .60)), (2.56, (4.9, .35, .80))], [(0, (-.3, -.05, 2.12)), (2.56, (-.3, .0, 2.08))], 60),
        (at(59.56), [(0, (8.4, .9, 5.2)), (.8, (7.6, .5, 4.4)), (1.7, (6.4, -.2, 2.4))], [(0, (-1.0, .1, 1.95)), (1.7, (-.4, 0, 2.1))], 44)]
CUTS.update(int(math.ceil(q[0] * FPS - 1e-6)) for q in SHOT)
def cam(t):
    X = V(ox(t), 0, 0); e, a, fov = keys(t, KE), keys(t, KA), float(keys(t, FO)); f = t * FPS
    for t0, E_, A_, fv in SHOT:
        if f >= math.ceil(t0 * FPS - 1e-6) - 1e-6 and t < HOME + .5: k = ss(HOME - .12, HOME + .40, t) if t0 == SHOT[-1][0] else 0.; e, a, fov = mix(keys(t - t0, E_), keys(t, KE), k), mix(keys(t - t0, A_), keys(t, KA), k), mix(fv, float(keys(t, FO)), k)
    e, a = e + X, a + X; q = .028 * (math.exp(-6 * (t - D)) if t > D else 0) + .022 * (math.exp(-9 * (t - BACK)) if t > BACK else 0); e = e + V(0, math.sin(t * 61), math.sin(t * 53 + 1)) * q + V(0, 0, -.012) * pulse(t); return e, a, float(fov), 0., float(np.linalg.norm(e - X - V(.1, 0, 1.2)))
camera(F, cam, 7.)
linear(); draw(F, A.out, 'maths', still)
import glob, tempfile
for f in glob.glob(os.path.join(tempfile.gettempdir(), 'hdt_*_%d.pc2' % os.getpid())): os.remove(f)
