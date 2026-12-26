"""Sing Town (the magical land for @the.loose.change, 2026-12-26): a village seen from above, in pixels, that is a song.
Dylan: "a separate more 8bit magical land one for loose change that's very similar to the reference video but instead of amusement
park it's something different and even more musical. Also w a voice over. But this should be an overhead view", and of the other
land: "it needs to be clear that commenting is what controls it".
Dylan on its first pictures: "A little too many mushroom houses tho let's vary it up a little more and bring more stuff in": now
every resident is another one (singers.py), and ducks move in too (they are the soft pads).
Dylan on the first film: "very close but not clear. Comments decide what move in period. They get more control": so the town
is empty at first, every single thing arrives as somebody's comment, a comment can also dress the frog and make it snow, and the
last lot is left for the viewer.
Every resident sings one word of Silver and Gold (its real vocal); the frog is the bass stem, the rocks are the drums. The two streets
are two staves and the houses sit as high as their word is sung, which shows when the streets light up at the end. The last house is
empty, so the song has a hole where its last word goes. village.json: onsets, words and pitches measured on the stems.
Reference: instagram.com/reel/Demvtlfirc8 (realm.of.many): overhead village, camera gliding over it, a glowing tag on each cabin."""
import json, math, os, random
from kit import TAU, lin
from mathutils import Vector
from land import smooth, back, at, FONT, PI
import singers
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 24; J = json.load(open(os.path.join(HERE, 'village.json'))); PIX = 270
IN = 2.203                                                                                             # one bar more at the start than village.json was measured from
J.update({k: [x + IN for x in J[k]] for k in ('kick', 'snare', 'hat', 'bass')}, beats=[IN * k / 4 for k in range(4)] + [x + IN for x in J['beats']], words=[[a, b + IN, c] for a, b, c in J['words']], song0=J['song0'] - IN)
B = J['beats']; BAR = lambda k: B[4 * k]; WORDS = J['words']; HOLE = WORDS[-1][1]; DUR = 22.4; ELEV = math.radians(56); SE, CE = math.sin(ELEV), math.cos(ELEV)
GAP = .52; ROWS = (4.1, -1.7); X0, DX = -2.55, 1.16
spot = lambda i: (X0 + DX * (i % 7), ROWS[i // 7] + (WORDS[i][2] - 59.6) * GAP * .5, 0)
POND, ROCKS, FIRE = (-2.1, -7.3), (2.5, -7.0), (.4, 1.15)
RIVER = lambda x: -4.72 + .42 * math.sin(x * .9 + .6); DUCKS = [.50 + .65 * k for k in range(5)]
hits = lambda n: J[n]


def pulse(times, t, fall=.16):
    """1 on each hit, falling."""
    u = [t - x for x in times if x <= t]; return math.exp(-u[-1] / fall) if u else 0.0


def sung(i, t):
    """How open house i's mouth is (0..1)."""
    if i == 13: return 0.0
    a = WORDS[i][1]; z = WORDS[i + 1][1] if i != 6 else a + .75; return smooth((t - a) / .07) * (1 - smooth((t - z + .06) / .14))


def plan(): return dict(dur=DUR, t0=J['song0'], phase=lambda t: t / BAR(1) * 4, shots=[dict(t0=0, t1=DUR, make=town, seed=8, bg=('#6a78c8', .85))])


# ---- the camera: straight on from above the whole time --------------------------------------------------------------------
KEYS = None
CROWN_IN, FLOCK_IN, DRAGON_IN, SNOW_IN = BAR(2) + 1.10, 18.95, 19.62, 20.35
ASKED = ['a mushroom', 'an egg', '2 penguins', 'a teapot', 'a castle', 'a cactus', 'my grandpa', 'a gramophone', 'a balloon', 'a bell', 'a pumpkin', 'an octopus', 'my cat']
# (from, to, rows): (words, 1) is somebody's comment
TEXT = [(.05, 2.12, [('whatever you comment', 0), ('moves in', 0)]), (2.12, 4.32, [('5 ducks', 1), ('moved in', 0)]), (4.32, CROWN_IN - .08, [('a giant frog', 1), ('moved in', 0)]), (CROWN_IN - .08, 6.50, [('give him a crown', 1), ('he got it', 0)]), (6.50, 7.62, [('rocks with faces', 1), ('moved in', 0)]), (7.62, 9.0, [('every comment', 0), ('sings a word', 0)]), (16.75, 18.10, [('that one\u2019s', 0), ('yours', 0)]), (18.15, 99, [('the comments', 0), ('run this town', 0)])]
def lyric(t):
    """The line being sung, each word lit once it is."""
    for a, z, rows in ((0, 6, ('make new friends', 'but keep the old')), (7, 13, ('some are silver', 'and some are ____'))):
        if WORDS[a][1] - .1 <= t < (WORDS[z][1] + 1.1 if a == 0 else 16.75):
            n = sum(WORDS[i][1] <= t + .02 for i in range(a, 13 if a else z + 1)); k = len(rows[0].split()); return [(rows[0], 0, min(n, k)), (rows[1], 0, max(0, n - k))]
    return []
def text(t): return next((r for a, b, r in TEXT if a <= t < b), None) or lyric(t)
def snow(t): return smooth((t - SNOW_IN) / 1.5) if t > SNOW_IN else 0.0


def look(t):
    """(x, y on the ground, how tall the picture is)."""
    wx = lambda i: spot(i)[0]
    K = [(0, (0, -.6, 21.0)), (BAR(1) - .35, (0, -.75, 20.2)), (BAR(1) + .25, (1.75, RIVER(1.6) - .95, 6.9)), (BAR(2) - .25, (1.65, RIVER(1.6) - .90, 6.6)), (BAR(2) + .25, (POND[0] + .25, POND[1] + .35, 7.8)), (BAR(3) - .25, (POND[0] + .4, POND[1] + .35, 7.4)), (BAR(3) + .3, (ROCKS[0] - .3, ROCKS[1] + .45, 7.8)), (BAR(4) - .55, (ROCKS[0] - .3, ROCKS[1] + .45, 7.5)),
         (WORDS[0][1] - .02, (wx(0) + .35, ROWS[0] + .15, 7.6)), (WORDS[6][1] + .1, (wx(6) - .25, ROWS[0] + .15, 7.6)), (WORDS[6][1] + .55, (wx(6) - .25, ROWS[0] + .15, 7.6)), (WORDS[7][1] - .05, (wx(7) + .35, ROWS[1] + .3, 7.6)), (WORDS[12][1], (wx(12) + .1, ROWS[1] + .15, 7.3)), (HOLE + .2, (wx(13) - .1, ROWS[1] + .05, 6.6)), (17.95, (wx(13) - .1, ROWS[1] + .05, 6.0)), (19.0, (0, -.6, 20.8)), (DUR + .1, (0, -.6, 20.8))]
    for (a, p), (b, q) in zip(K, K[1:]):
        if t <= b: u = (t - a) / (b - a); u = u if a >= WORDS[0][1] - .1 and b <= WORDS[6][1] + .2 or a >= WORDS[7][1] - .1 and b <= HOLE else smooth(u); return tuple(x + (y - x) * u for x, y in zip(p, q))
    return K[-1][1]


# ---- small things ----------------------------------------------------------------------------------------------------------
def face(W, g, z, r, y, col='#ffe9b0', shut=False, gap=.34):
    """Two eyes looking up at us."""
    for s in (-1, 1):
        if shut: W.wire([(s * gap - r, y - .02, z), (s * gap, y - .05, z - r * .5), (s * gap + r, y - .02, z)], r * .22, W.mat('#141026', 'matte'), parent=g)
        else: W.ball(r, W.mat('#fffbe6', 'matte', glow=.5), (s * gap, y, z), sub=3, parent=g); W.ball(r * .55, W.mat('#141026', 'matte'), (s * gap, y - r * .62, z + r * .34), sub=2, parent=g)


def tree(W, r, x, y, s=1.0):
    k = r.random(); g = W.group((x, y, 0), (0, 0, r.uniform(0, 6)), s); W.cyl(.09, .5, W.mat('#6b4530', 'matte'), parent=g, n=7)
    if k < .30: c = W.mat(r.choice(['#1f6a5e', '#1b5a5c', '#28765f']), 'matte'); [W.cone(.52 - .13 * j, .72, c, (0, 0, .32 + .38 * j), parent=g, n=9) for j in range(3)]
    else:
        c = W.mat(r.choice(['#3f9a58', '#58ab52', '#2f8557', '#7fb94e', '#e58fb0', '#d9a441'] if k > .36 else ['#e58fb0', '#f0a9c0']), 'matte')
        for j in range(4): a = j * 1.7 + k * 5; W.ball(.36, c, (.22 * math.cos(a) * (j > 0), .22 * math.sin(a) * (j > 0), .74 + .16 * (j == 0)), sub=2, parent=g)
    return g


class Mouth:
    """Where resident i sings from: dark inside, lit and open on its word."""
    def __init__(self, W, i, b): self.W, self.i, self.b, self.at = W, i, b, WORDS[i][1]; self.open = lambda t: sung(i, t)
    def __call__(self, p, r, g=None, up=False):
        W, i, g = self.W, self.i, g or self.b; d = W.ball(r, W.mat('#3a1430', 'matte'), p, (1, 1, .4) if up else (1, .4, 1.15), sub=3, parent=g); l = W.ball(r * .9, W.mat('#ffd45e', 'matte', glow=4), (p[0], p[1], p[2] + r * .25) if up else (p[0], p[1] - r * .25, p[2]), (1, 1, .4) if up else (1, .4, 1.05), sub=3, parent=g)
        W.move(d, lambda t: dict(sq3=(.8 + .6 * sung(i, t), .8 + .6 * sung(i, t) if up else 1, 1 if up else .65 + .8 * sung(i, t)))); W.move(l, lambda t: dict(sq3=(max(.01, sung(i, t) * 1.15),) * 3, hide=sung(i, t) < .04))


def arrive(W, g, x, y, at, s, col):
    """It moves in: down from above, a squash, and a ring of drops (or dust) where it lands."""
    def f(t):
        u = (t - at) / .34 + 1
        if u < 0: return dict(hide=True)
        if u < 1: return dict(hide=False, dz=6.0 * (1 - u * u), sq=1.12)
        v = t - at; return dict(hide=False, dz=.35 * abs(math.sin(11 * v)) * math.exp(-7 * v), sq=1 - .34 * math.exp(-9 * v) * math.cos(20 * v))
    W.move(g, f)
    for k in range(14):
        a = k * TAU / 14 + .2; r = s * (1.0 + .5 * (k % 3)); q = W.ball(.10 + .05 * (k % 2), W.mat(col, 'matte', glow=.5), (x, y, .1), sub=1); W.move(q, lambda t, a=a, r=r: (lambda u: dict(dx=(s * .8 + r * u) * math.cos(a), dy=(s * .8 + r * u) * math.sin(a), dz=5.2 * u * (1 - u), hide=not 0 <= u < 1))((t - at) / .55))


def resident(W, i):
    """One note of the tune: somebody a comment asked for, landing on their own word, and a pole with a flag, which is the note's stem."""
    x, y, _ = spot(i); W.tall = getattr(W, 'tall', []); W.lathe([(0, 0), (.52, 0), (.50, .035), (0, .04)], W.mat('#a8845a', 'matte'), (x, y - .02, .004), n=14); st = W.group((x, y, 0)); W.cyl(.03, .34, W.mat('#e9d6a8', 'matte'), (0, 0, .02), parent=st, n=6); W.box((.26, .04, .17), W.mat('#fff2cc', 'matte'), (0, -.02, .36), (-.4, 0, .1), bev=.01, parent=st)
    if i == 13:
        W.box((.98, .05, .70), W.mat('#fff2cc', 'matte', glow=.45), (0, -.12, .62), (-.55, 0, .04), bev=.01, parent=st); W.words('?', .92, W.mat('#5a2a4a', 'matte'), (0, -.18, .66), (math.pi / 2 - .55, 0, .04), parent=st); W.tall.append(1.0); return
    land = WORDS[i][1] - .02; W.move(st, lambda t: dict(hide=t > land - .05)); g = W.group((x, y, 0)); arrive(W, g, x, y, land, .62, '#e8d8b0'); b = W.group(parent=g); W.tall.append(singers.ALL[i](W, b, Mouth(W, i, b)))
    W.move(b, lambda t: (lambda s: dict(dz=.12 * s, sq=1 + .14 * s - .10 * pulse(hits('kick'), t) * (0 if HOLE < t < BAR(8) else 1)))(sung(i, t)))
    W.cyl(.032, 2.5, W.mat('#fff2d8', 'matte'), (.565, .30, 0), parent=g, n=8); fl = W.group((.565, .30, 2.45), parent=g); W.flat([(0, 0), (.46, -.16), (0, -.32)], .05, W.mat('#ffd75e' if i % 2 == 0 else '#eef2ff', 'matte', glow=.25), parent=fl, bev=.004); W.move(fl, lambda t: dict(rz=.35 * math.sin(t * 5 + i)))
    W.lampr = getattr(W, 'lampr', []); l = W.lamp((x, y - .9, .8), 0, '#ffd070', .12); W.lampr.append((l, lambda t: 42 * sung(i, t)))


DUCKS_IN, FROG_IN, ROCKS_IN = 2.24, 2.29 + IN, (4.375 + IN, 4.52 + IN, 4.68 + IN)
def frog(W):
    x, y = POND; g = W.group((x, y - .1, .06)); b = W.group(parent=g); sk, be = W.mat('#6fd25a', 'matte'), W.mat('#f2f7b8', 'matte'); arrive(W, g, x, y, FROG_IN, 1.6, '#dff8ff'); lv = lambda t: J['bassenv'][max(0, min(len(J['bassenv']) - 1, int((t - IN) * 24)))] * (BAR(2) - .1 < t and not HOLE < t < BAR(8))
    W.lathe([(0, .0), (1.72, 0), (1.80, .05), (0, .07)], W.mat('#2f8f57', 'matte'), (x, y, .02), n=30); W.ball(1, sk, (0, .15, .62), (1.22, 1.02, .72), parent=b, sub=4); W.ball(1, be, (0, -.30, .48), (.96, .74, .50), parent=b, sub=4)
    for s in (-1, 1): W.ball(.36, sk, (s * .56, .10, 1.28), sub=3, parent=b); W.ball(.25, W.mat('#fff6c0', 'matte', glow=.4), (s * .56, -.10, 1.42), sub=3, parent=b); W.ball(.13, W.mat('#141026', 'matte'), (s * .56, -.27, 1.52), (1.5, 1, .8), sub=2, parent=b); W.ball(.42, sk, (s * 1.10, -.18, .28), (.9, 1.2, .62), sub=3, parent=b); [W.ball(.13, sk, (s * (1.0 + .18 * k), -.86, .10), sub=2, parent=b) for k in range(3)]; W.ball(.13, W.mat('#ff9aa8', 'matte'), (s * .84, -.52, .92), sub=2, parent=b)
    W.wire([(-.66, -.50, .96), (-.3, -.74, .90), (.3, -.74, .90), (.66, -.50, .96)], .05, W.mat('#1c4a2c', 'matte'), parent=b)
    sac = W.ball(.46, W.mat('#fffbd8', 'matte', glow=.35), (0, -.84, .38), (1.1, .9, .85), sub=4, parent=b); W.move(sac, lambda t: dict(scale=.55 + .95 * lv(t))); W.move(b, lambda t: dict(sq=1 + .10 * lv(t) - .05)); cr = W.mat('#ffcf5a', 'matte', glow=.5); cg = W.group(parent=b); W.move(cg, lambda t: (lambda u, v: dict(hide=u < 0, dz=3.2 * (1 - min(1, u) ** 2) + (.25 * abs(math.sin(10 * v)) * math.exp(-6 * v) if v > 0 else 0)))((t - CROWN_IN) / .30 + 1, t - CROWN_IN)); W.ring(.34, .07, cr, (0, .18, 1.36), parent=cg, n=16, k=6); [W.cone(.10, .34, cr, (.34 * math.cos(a * TAU / 5), .18 + .34 * math.sin(a * TAU / 5), 1.38), parent=cg, n=6) for a in range(5)]
    for k, h in enumerate(hits('bass')):
        if h < BAR(2) - .1 or HOLE < h < BAR(8): continue
        q = W.ring(1, .035, W.mat('#bff4f0', 'matte', glow=.4), (x, y, .05), n=44, k=6); W.move(q, lambda t, h=h: (lambda u: dict(scale=1.6 + 1.3 * u, hide=not 0 <= u < 1))((t - h) / .8))


def rocks(W):
    x, y = ROCKS
    for n, (dx, dy, s, c, key) in enumerate(((-.95, .1, 1.0, '#b4b9d4', 'kick'), (.72, .35, .74, '#d0b8a4', 'snare'), (.35, -1.0, .50, '#9cc4c8', 'hat'))):
        g = W.group((x + dx, y + dy, 0)); arrive(W, g, x + dx, y + dy, ROCKS_IN[n], s, '#e8d8b0'); b = W.group(parent=g); m = W.mat(c, 'matte'); W.ball(s, m, (0, 0, s * .8), (1, .92, .92), rot=(.2, .3, n), sub=2, parent=b); W.ball(s * .72, W.mat('#5cab54', 'matte'), (0, .24 * s, s * 1.32), (.95, .85, .50), sub=3, parent=b); [W.ball(.09 * s, W.mat(['#ff9ac0', '#ffe28a'][k % 2], 'matte'), (.5 * s * math.cos(k * 2.1), .5 * s * math.sin(k * 2.1) + .24 * s, s * 1.66), sub=2, parent=b) for k in range(4)]
        face(W, b, s * 1.20, s * .18, -s * .66, gap=s * .30); W.ball(s * .20, W.mat('#2a1c34', 'matte'), (0, -s * .86, s * .84), (1.5, .4, .75), sub=2, parent=b)
        on = lambda t, key=key: pulse(hits(key), t, .13) if (t > BAR(3) - .1 and not HOLE < t < BAR(8)) else 0
        W.move(b, lambda t, on=on, s=s: dict(sq=1 - .34 * on(t), dz=.0)); W.ball(s * .3, m, (-s * 1.02, -s * .2, s * .3), sub=2, parent=b); W.ball(s * .3, m, (s * 1.02, -s * .2, s * .3), sub=2, parent=b)
        for h in hits(key):
            if h < BAR(3) - .1 or HOLE < h < BAR(8): continue
            for k in range(6): p = W.ball(.10 * s, W.mat('#e8d8b0', 'matte'), (x + dx, y + dy, .1), sub=1); W.move(p, lambda t, h=h, k=k, s=s: (lambda u: dict(dx=(s * 1.0 + .7 * u) * math.cos(k * TAU / 6), dy=(s * 1.0 + .7 * u) * math.sin(k * TAU / 6), dz=.5 * u * (1 - u) * 2, scale=max(.01, 1 - u), hide=not 0 <= u < 1))((t - h) / .34))


def person(W, x, y, coat, hat, k):
    """The two in the hats."""
    g = W.group((x, y, 0), (0, 0, .5 * (1 if k else -1))); W.ball(.24, W.mat(coat, 'matte'), (0, 0, .30), (1, .9, 1.2), sub=3, parent=g); W.ball(.19, W.mat('#f2c39a', 'matte'), (0, -.10, .72), sub=3, parent=g); W.cone(.20, .44, W.mat(hat, 'matte'), (0, .06, .84), (-.35, .2, 0), g, 12); W.ring(.18, .05, W.mat('#fff8ea', 'matte'), (0, .05, .86), (-.35, 0, 0), parent=g, n=14, k=6); W.ball(.07, W.mat('#fff8ea', 'matte'), (.10, .24, 1.26), sub=2, parent=g); [W.ball(.035, W.mat('#141026', 'matte'), (s * .075, -.25, .80), sub=1, parent=g) for s in (-1, 1)]; W.hop(g, .10, 1, .0)


def clef(W, y, m):
    p = [(.05, -.45), (-.5, -.25), (-.42, .5), (.3, .72), (.95, .15), (.68, -.8), (-.3, -1.08), (-1.2, -.45), (-1.2, .75), (-.45, 1.75), (.5, 2.75), (.72, 3.8), (.32, 4.5), (-.12, 3.9), (-.02, 2.6), (.28, .6), (.52, -1.7), (.3, -2.45), (-.3, -2.55), (-.5, -2.05)]
    W.wire([(-3.98 + a * .40, y - GAP + b * .46, .12) for a, b in p], .085, m)


def town(W, S, o):
    r = random.Random(4); grass = W.mat('#6cb862', 'felt', scale=.10); W.sheet(60, 60, grass); W.lampr = []
    glow = [W.mat('#cfc3a4', 'matte', scale=2 + k) for k in range(2)]; hedge = [W.mat('#2f7a4a', 'matte', scale=4 + k) for k in range(2)]
    for q, yy in enumerate(ROWS):                                                                 # a street: five rows of stepping stones, which is a stave
        for j in range(-2, 3):
            for k in range(30): W.lathe([(0, 0), (.115, 0), (.115, .05), (0, .065)], glow[q], (-4.75 + .328 * k + r.uniform(-.02, .02), yy + j * GAP + r.uniform(-.015, .015), 0), n=8)
        clef(W, yy, hedge[q]); [W.box((.09, 4 * GAP + .1, .34), W.mat('#a8794c', 'matte'), (4.86, yy, .17), bev=.02) for _ in (0,)]
    [resident(W, i) for i in range(14)]; water = W.mat('#48bccb', 'matte', glow=.22)
    bank = [(-9, .55), (-6.2, .2), (-4.2, .75), (-1.8, .35), (.4, .7), (2.6, .25), (4.6, .65), (9, .3)]; f = RIVER; pts = [(x * .5 - 9, f(x * .5 - 9) + .42) for x in range(37)] + [(9 - x * .5, f(9 - x * .5) - .42) for x in range(37)]; W.flat(pts, .05, water, (0, 0, .03), (0, 0, 0), bev=0); W.flat([(a, b + (.16 if b > f(a) else -.16)) for a, b in pts], .02, W.mat('#d9c58a', 'matte'), (0, 0, .015), (0, 0, 0), bev=0)
    pd = [((2.55 + .22 * math.sin(3 * a) + .12 * math.sin(5 * a)) * math.cos(a), (2.0 + .18 * math.sin(4 * a)) * math.sin(a)) for a in [TAU * k / 48 for k in range(48)]]; W.flat(pd, .05, water, (*POND, .03), (0, 0, 0), bev=0); W.flat([(a * 1.08, b * 1.10) for a, b in pd], .02, W.mat('#d9c58a', 'matte'), (*POND, .015), (0, 0, 0), bev=0); W.flat([(-.5, -.1), (-.2, -.2), (.3, -.2), (.55, 0), (.75, .42), (.3, .6), (-.4, .6), (-.8, .4)], .05, water, (POND[0] + .5, POND[1] + 1.7, .035), (0, 0, 0), bev=0)
    for bx in (-.9, 3.4): [W.box((.17, 1.35, .10), W.mat('#a8794c', 'matte'), (bx + .19 * k, f(bx), .16), bev=.02) for k in range(5)]
    frog(W); rocks(W); singers.ducks(W, DUCKS, f, DUCKS_IN, arrive, B); singers.dragon(W, 3.3, 1.15, lambda g: arrive(W, g, 3.3, 1.15, DRAGON_IN, 1.0, '#e8d8b0'), DRAGON_IN); [singers.sheep(W, a, b, k, lambda g, a=a, b=b, k=k: arrive(W, g, a, b, FLOCK_IN + .1 * k, .4, '#fffaf0')) for k, (a, b) in enumerate(((-3.6, 1.35), (-2.7, .95), (-2.35, 1.6)))]
    for k in range(7): a = k * 2.4; q = 1.95 + .2 * (k % 2); W.lathe([(0, 0), (.24, 0), (.24, .03), (0, .04)], W.mat('#3fa860', 'matte'), (POND[0] + q * math.cos(a), POND[1] + .8 * q * math.sin(a), .05), n=12); k % 3 == 0 and W.ball(.10, W.mat('#ffb0d0', 'matte'), (POND[0] + q * math.cos(a), POND[1] + .8 * q * math.sin(a), .14), sub=2)
    x, y = FIRE; [W.cyl(.06, .6, W.mat('#7a4c30', 'matte'), (x + .2 * math.cos(a), y + .2 * math.sin(a), .02), (1.1, 0, a + PI / 2), n=7) for a in (0, 2.1, 4.2)]; [W.ball(.08, W.mat('#8d92ad', 'matte'), (x + .42 * math.cos(a), y + .42 * math.sin(a), .05), sub=2) for a in [TAU * k / 9 for k in range(9)]]
    for k, (c, s) in enumerate((('#ff7a2a', .24), ('#ffc84a', .17), ('#fff2b0', .10))): q = W.lathe([(0, 0), (s, .10), (s * .8, .26), (0, .75 - .15 * k)], W.mat(c, 'matte', glow=3 + 2 * k), (x, y - .05 * k, .08), n=10); W.move(q, lambda t, k=k: dict(sq=1 + .18 * math.sin(t * 13 + k * 2)))
    l = W.lamp((x, y - .2, .9), 60, '#ff9a4a', .2); W.lampr.append((l, lambda t: 60 + 14 * math.sin(t * 11) + 8 * math.sin(t * 23))); person(W, x - .85, y - .05, '#c8362f', '#d8362f', 0); person(W, x + .85, y - .05, '#2f62b8', '#2f8f4a', 1)
    keep = lambda a, b: any(abs(b - yy) < 2.35 for yy in ROWS) and abs(a) < 5.15 or math.hypot((a - POND[0]) / 1.25, b - POND[1]) < 2.35 or math.hypot((a - ROCKS[0]) / 1.2, b - ROCKS[1]) < 1.9 or abs(b - f(a)) < .85 or math.hypot(a - x, b - y) < 1.75 or (abs(a) < 4.6 and abs(b - y) < 1.2)
    n = 0
    while n < 190:
        a, b = r.uniform(-8.5, 8.5), r.uniform(-13.5, 13.0)
        if keep(a, b) or (abs(a) < 4.3 and b < 6.4 and r.random() < .93): continue
        tree(W, r, a, b, r.uniform(.8, 1.25)); n += 1
    for k in range(420):
        a, b = r.uniform(-6.5, 6.5), r.uniform(-11, 10)
        if math.hypot((a - POND[0]) / 1.25, b - POND[1]) < 2.4 or abs(b - f(a)) < .7: continue
        c = k % 7
        if c == 0: W.cyl(.03, .14, W.mat('#f6ecd6', 'matte'), (a, b, 0), n=6); W.ball(.10, W.mat(['#e0483f', '#ffb84a', '#c77bff'][k % 3], 'matte'), (a, b, .16), (1, 1, .7), sub=2)
        elif c < 3: W.ball(.055, W.mat(['#fff4d8', '#ffd97a', '#ff9ac0', '#a9c8ff'][k % 4], 'matte'), (a, b, .06), sub=1)
        else: W.cone(.05, .20, W.mat(['#6fbf62', '#3f8a50'][k % 2], 'matte'), (a, b, 0), (r.uniform(-.3, .3), r.uniform(-.3, .3), 0), n=4)
    for k in range(26):
        a, b, z, v = r.uniform(-5, 5), r.uniform(-9, 8), r.uniform(.5, 1.8), r.uniform(.3, .8); p = W.ball(.05, W.mat(['#fff2a0', '#ffd0f0'][k % 2], 'matte', glow=6), (a, b, z), sub=1); W.move(p, lambda t, k=k, v=v: dict(dx=.5 * math.sin(v * t * 2 + k), dy=.4 * math.cos(v * t * 1.7 + k * 2), dz=.2 * math.sin(t * 2 + k), scale=.6 + .6 * max(0, math.sin(t * 2.2 + k * 1.3))))
    W.sun(50, -128, 2.7, '#ffd9a8', 2.0); W.sun(66, 60, .8, '#a8b8ff', 10)
    def each(t):
        for l, fn in W.lampr: l.data.energy = fn(t)
        k = smooth((t - 18.8) / .5) * (.75 + .25 * pulse(B, t, .3))
        for m in glow + hedge:
            I = m.node_tree.nodes['Principled BSDF'].inputs; I['Emission Color'].default_value = (*lin('#ffd45a'), 1); I['Emission Strength'].default_value = (2.6 if m in glow else 1.7) * k
    S.each.append(each)
    def tags(t):
        """What is written over the picture: [(place in the town, text, look)]."""
        now = max([i for i in range(13) if WORDS[i][1] - .30 <= t] + [-1]); wide = look(t)[2] > 12; out = []
        for i in range(now + 1):
            if not wide and t < 18.4: out.append(((*spot(i)[:2], W.tall[i] + (.75 if i == now and t < HOLE + .2 else .30)), ASKED[i], 'comment' if i == now and t < HOLE + .2 else 'was'))
        if HOLE - .05 <= t < 18.5: out.append(((*spot(13)[:2], 1.35), '...', 'comment'))
        for a, z, x, y, q in ((FLOCK_IN, DRAGON_IN, -2.6, 2.0, 'some sheep'), (DRAGON_IN, SNOW_IN, 3.1, 2.1, 'a dragon'), (SNOW_IN, 99, .3, -3.5, 'make it snow')):
            if t >= a - .25: out.append(((x, y, .4), q, 'comment' if t < z - .25 else 'was'))
        return out
    S.tags = tags; S.dry = [((POND[0], POND[1] + .5, 0), 1.75), ((*spot(5)[:2], .9), .75)]                       # green ones that the snow leaves alone
    def cam(t): x, y, h = look(t); c = Vector((x, y, 0)); return c + Vector((0, -CE, SE)) * 60, c, -h
    return cam
