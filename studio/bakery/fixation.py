"""Fixation, 80.58-92.40 s, in the bakery. One film, eight jokes, the same loaves all through:
  tearing a piece of my heart   his heart is a loaf; the baker rips a lump off it, and rips the word
  taking that as a souvenir     the lump goes into a snow globe of flour, on a shelf full of other people's
  I should not fear it          the oven is a monster, FEAR its teeth, and its jam tongue has him
  it become clear ... need it   a rolling pin clears the flour off CLEAR, and rolls on down to NEED
  knuckles, knead               KNUC KLES on two fists; a K slams into NEED and it is KNEAD, pounded
  bread, head                   KNEAD bakes into BREAD, lands on his head, H knocks the BR off, the head proves like dough
  mourning so hard, dead        the heart lies in its tin, the pastries weep, HARD is stale bread, DEAD is burnt; it rises again, whole, into frame 1"""
import math
import numpy as np
import oven as O, pastry as C
from oven import T, S, R, Cam, aim, unit, lin
from pastry import sm, mixv

T0, T1 = 80.58, 92.40
SUNG = "and you're tearing a piece of my heart taking that shit is a souvenir yeah i should not fear it it become clear that you no longer need it with knuckles you knead it like making some bread got to my head i'm mourning so hard that it feels like you're dead".split()
w = []


def load(words):
    """[(word, seconds from T0)]: the staging hangs on these, so the lines must be the ones it was made for."""
    got = [''.join(c for c in a.lower() if c.isalpha() or c == "'") for a, _s in words][:len(SUNG)]
    if got != SUNG: raise SystemExit('the bakery was staged for other words: %s' % got)
    w[:] = [s for _a, s in words[:len(SUNG)]]
N = {k: i for i, k in enumerate('and youre tearing a piece of my heart taking that shit as a2 souvenir yeah i should not fear it it2 become clear that2 you no longer need it3 with knuckles you2 knead it4 like making some bread got to my2 head im mourning so hard that3 it5 feels like2 youre2 dead'.split())}
def at(k): return w[N[k]]
def on2(t): return math.floor(t * 15 + 1e-6) / 15                                                          # the actors move on twos, the camera on ones
def spring(a, f=26, d=8): return 0. if a <= 0 else 1 - math.exp(-d * a) * math.cos(f * a)
def ring(a, f=30, d=8): return 0. if a <= 0 else math.exp(-d * a) * math.sin(f * a)
def rnd(i): return (math.sin(i * 127.1 + 3.7) * 43758.5453) % 1


CREDIT = 240                                                        # nothing lettered goes above this line: the credit is there (gags_bakery.py)
_CAM = [None]
def top_of(M): return min(_CAM[0].to_px((M @ np.array([x, y, .2, 1]))[:3])[1] for x in (-.5, .5) for y in (-.09, 1.09))
def letter(st, ch, M, look, char=0.):
    """A letter kept under the credit: one that is thrown or dropped from higher up is held down to the line."""
    cam = _CAM[0]; over = CREDIT - top_of(M)
    if over > 0: M = T(*(-cam.u * over * cam.px(float((M[:3, 3] - cam.eye) @ cam.f)))) @ M
    C.letter(st, ch, M, look, char)
def lying(st, ch, M, look):
    """One on the table: it folds away as the table carries it up to the credit."""
    k = sm(-6, 70, top_of(M) - CREDIT)
    if k > .02: C.letter(st, ch, M @ S(k, k, k), look)


# ---- words -------------------------------------------------------------------------------------------------------------------------
def put(st, cam, words, y, h, t, look='icing', depth=5.5, cx=495, out=None, maxw=850, wob=1., gap=.05, char=0., deal=.03, fx='drop', kick=1.):
    """A line of [(word, when it is sung)] with its feet at y px, h px tall. Each letter drops, lands on its moment and squashes. out: when it is knocked off."""
    text = ' '.join(a for a, _b in words); L, tot = C.spell(text, gap); h = min(h, maxw / tot); k = cam.px(depth) * h; F = cam.face(); i = 0; j = 0
    for c, x in L:
        if c == ' ': j += 1; i = 0; continue
        a = t - words[j][1] - i * deal; i += 1
        if a < -.07: continue
        o = 0 if out is None else max(0., t - out) * kick; q = rnd(x * 9 + y)
        if o > .8: continue
        p = cam.at_px(cx + x * h, y, depth); e = min(0., a) / .07; hit = ring(a, 27, 9); sy, sx = 1 - .34 * hit, 1 + .22 * hit
        if fx == 'drop': p = p + cam.u * k * .95 * e * e
        else: sx = sy = max(.02, spring(a + .07, 24, 9))
        ro = wob * (.035 * math.sin(t * 3.1 + x * 2) + .10 * hit * (1 if q > .5 else -1)); p = p + cam.u * k * .03 * wob * math.sin(t * 4 + x * 1.7)
        M = T(*p) @ F @ T(0, 0, 0)
        if o > 0: M = T(*(p + (cam.r * (x * .5 + (q - .5) * 3) * 1.6 + cam.u * (2.2 + 2 * q)) * o * k / .35 * .9 - cam.u * 11 * o * o + (-cam.f) * 1.5 * o)) @ F @ R((q - .5) * 9 * o, (q - .3) * 9 * o, (q - .5) * 14 * o)
        letter(st, c, M @ R(-.05, .0, ro) @ S(k * sx, k * sy, k), look, char)


def crumbs(st, p, t, n=22, v=2.6, seed=0, col='#ffffff', bake=.35, size=.05, g=7., spread=1., floor=None):
    """Bits thrown out of p, t seconds ago."""
    if t <= 0 or t > 1.1: return
    m = C._C.setdefault(('crumb', col, bake), O.mesh([O.ball((0, 0, 0), .8, col, bake=bake, bump=1.5), O.ball((.5, .3, .2), .55, col, bake=bake, bump=1.5)], .2))
    for i in range(n):
        a, b, c = rnd(i + seed) * 6.283, rnd(i * 3.3 + seed + 1), rnd(i * 7.7 + seed + 2); d = np.array([math.cos(a) * spread, .35 + b * 1.1, math.sin(a) * .8]); q = np.asarray(p) + d * v * (.4 + c) * t - np.array([0, g * t * t * .5, 0])
        if floor is not None and q[1] < floor: q[1] = floor + .02
        st.draw(m, T(*q) @ R(t * 9 * b, a, t * 11 * c) @ S(size * (.5 + c)))
def poof(st, p, t, r=.8, n=9, seed=0, a=.8, life=.6, spread=(1, .5, .6)):
    if t <= 0 or t > life: return
    u = t / life
    for i in range(n): b = rnd(i * 1.9 + seed) * 6.283; e = 1 - (1 - u) ** 3; q = np.asarray(p) + np.array([math.cos(b) * spread[0], abs(math.sin(b)) * spread[1] + .1, math.sin(b) * spread[2]]) * r * e * (.5 + rnd(i + seed)); st.puff(q, r * (.25 + .5 * e) * (.7 + .6 * rnd(i * 5 + seed)), a * (1 - u) ** 1.3, rnd(i + seed * 2) * 9)
def white(st, cam, t, tc, pre=.12, post=.2):
    """Flour over the whole lens at tc: how a room is changed. Returns how white the picture is."""
    if not tc - pre < t < tc + post: return 0.
    u = (t - tc) / (pre if t < tc else post); k = (1 + u) if u < 0 else (1 - u); g = 1.35 + .7 * max(0, u)
    for i in range(34): x, y = rnd(i * 2.1) - .5, rnd(i * 3.7 + 9) - .5; d = 1.6 + 1.2 * rnd(i * 5.1); st.puff(cam.at_px(540 + x * 1250 * g, 960 + y * 2100 * g, d), 560 * cam.px(d) * (.7 + .6 * rnd(i)) * (.5 + .5 * k), min(1., 1.25 * k), i * .73, 1.02)
    return max(0., 1 - abs(t - tc) / .05) * .92
def steam(st, p, t, n=6, k=1., a=.22):
    for i in range(n): u = (t * .7 + i / n) % 1; st.puff((p[0] + math.sin(u * 5 + i * 2) * .12 * k + (i % 3 - 1) * .3 * k, p[1] + u * 1.3 * k, p[2]), (.12 + .3 * u) * k, a * math.sin(math.pi * u), i * 1.3)
def path(keys, t):
    """[(time, eye, at, fov, roll)...] eased from each to the next."""
    if t <= keys[0][0]: k = keys[0]
    elif t >= keys[-1][0]: k = keys[-1]
    else:
        i = next(i for i in range(len(keys) - 1) if t < keys[i + 1][0]); a, b = keys[i], keys[i + 1]; u = (t - a[0]) / (b[0] - a[0]); u = u * u * (3 - 2 * u); k = [t] + [mixv(a[j], b[j], u) if j < 3 else a[j] * (1 - u) + b[j] * u for j in range(1, 5)]
    return k
def film(k, t, shakes=()):
    e, a = np.array(k[1], float), np.array(k[2], float); s = sum(p * math.exp(-11 * (t - q)) * math.sin(62 * (t - q)) for q, p in shakes if t > q); q = 2 * math.pi * t / (T1 - T0); d = np.array([math.sin(q * 4) * .05, math.sin(q * 5 + 1) * .035, 0])        # whole turns: the end meets the start
    _CAM[0] = Cam(e + d + (s * .3, s, 0), a + d * .4 + (0, s * .8, 0), k[3], k[4] + s * .08); return _CAM[0]
def lag(ks, t, r, f=.94):
    """The camera the words hang on: mostly the real one, a little behind, so they slide against the room."""
    a, b = path(ks, t), path(ks, r); return Cam(mixv(b[1], a[1], f), mixv(b[2], a[2], f), b[3] * (1 - f) + a[3] * f, a[4] * .6)


# ---- 1, 2: the kitchen, then along to the souvenir shop ---------------------------------------------------------------------------
XS = 10.
def K1():
    h, s = at('heart'), at('souvenir'); return [(0, (.30, 2.35, 7.6), (.12, 1.86, 0), 34, 0.), (at('tearing') + .1, (.62, 2.1, 7.2), (.12, 1.86, 0), 34, -.02), (h, (-.25, 1.8, 6.7), (.14, 1.78, 0), 34, .035), (h + .28, (.5, 2.0, 7.3), (.5, 1.8, 0), 34, -.03),
        (at('taking') + .10, (XS - .2, 2.35, 8.3), (XS + .08, 1.9, 0), 34, .02), (s, (XS + .55, 1.9, 7.5), (XS + .1, 1.75, 0), 34, -.02), (at('yeah') - .02, (XS - .1, 1.7, 6.6), (XS + .09, 1.6, 0), 34, .02), (at('i') + .06, (XS, 1.35, 1.9), (XS, 1.3, 0), 34, 0.)]


def flight(t):
    """How far the torn lump has been carried from the loaf: off with a jerk, then along with the camera."""
    o = max(0., t - at('heart') - .16); land = at('taking') + .16; k = sm(0, .16, o); x = 5.5 * o * (1 - k) + (path(K1(), t)[2][0] - .72) * k; e = sm(at('taking') - .12, land - .03, t); end = np.array([XS + .1 - .36 * 1.12 + .02, 1.05, .3]) - (.43, .67, .35)
    return np.array([x, 1.1 * math.sin(min(1., o / .42) * math.pi / 2), .3 * k]) * (1 - e) + (end + np.array([0, .9 * math.sin(e * math.pi) * .5, 0])) * e
def carry(st, t, tp):
    """The lump, the hand that has it and the RT of HEART, from the counter to the globe."""
    rip = at('heart') + .16; land = at('taking') + .16; o = t - rip
    if o < 0 or t > land + .2: return
    f = flight(min(t, land)); L = np.array([.43, .67, .35]) + f; e = sm(at('taking') - .15, land, t); z = -.5 * min(1, o * 4) * (1 - e) + .10 * math.sin(tp * 30) * (1 - e)
    if t < land: st.draw(C.heart('right'), T(*L) @ R(0, 0, z) @ S(.87 + .13 * e, .87 + .13 * e, .66 + .12 * e), dust=.25)
    up = 3.2 * sm(land - .02, land + .2, t); C.hand(st, T(*(L + mixv((.64, .52, .36), (.50, .95, .2), e) + (0, up, 0))) @ aim(mixv((-.78, -.45, -.08), (.12, -1, -.05), e), mixv((-.1, -.2, -1), (0, .1, -1), e)) @ S(1.02), .85 - .4 * sm(land - .05, land, t), .16, 1., left=e < .5)
    g = max(0., t - at('taking') + .22)
    for c, x in C.spell('HEART', .03)[0][3:]: st.draw(O.glyph(c, 0, .1, .1, C.JAM, gloss=.85, bump=.04), T(*(L + (x * .29 - .04, -.02 - 6 * g * g, .37 + g))) @ R(5 * g, 0, z - 4 * g) @ S(.29, .29, .28))


def day(st, t, tp, cam, back=False):
    """Scene 1; `back`: the picture the film ends on is this one at t=0."""
    h = at('heart'); rip = h + .16; C.kitchen(st, t); g = at('tearing'); s = .10 * sm(g - .1, g + .1, tp) + .16 * sm(at('piece') - .05, at('piece') + .12, tp) + .34 * sm(at('of'), rip, tp) ** 1.4; done = tp >= rip; o = max(0., tp - rip)
    tug = .05 * math.sin(tp * 30) * sm(g, g + .2, tp) * (not done); hy = .67 + .02 * math.sin(tp * 7); hm = T(-.05 - tug - .25 * ring(o, 14, 5), hy, .35) @ R(0, 0, tug * .8 + .25 * ring(o, 14, 5)) @ S(.87, .87, .66)
    Lh = (-.88 - tug, .60, .62); grab = np.array([.84 + .87 * s + tug, 1.03 + .1 * s, .58]); come = 1 - sm(-.12, g - .05, tp); grab = grab + np.array([1.0, .75, .4]) * come; fly = flight(t)
    if not done:
        m = C.heart('whole'); st.draw(C.pull(m, s) if s > .002 else m, hm, s <= .002, dust=.25)
        if tp > 1e9:
            for i in range(5): u = (tp - at('of')) / (rip - at('of')); q = np.linspace(0, 1, 9); y = -.25 + i * .17; st.draw(O.tube(np.stack([.12 + q * (.42 + s * .8), y - .0 * q, .33 + .10 * np.sin(q * math.pi) + 0 * q], 1), .035 + .025 * np.abs(q - .5) * 2, '#f6dfb2', 8, bump=.6, gloss=.2), hm, False)
    else:
        st.draw(C.heart('left'), hm, dust=.25)
        if o < .2:
            for i in range(5): q = np.linspace(0, 1, 12); y = hy - .25 + i * .17; b = np.array([.6 + fly[0], y + fly[1], .5]); a = np.array([.2, y, .5]); p = a + (b - a) * q[:, None]; p[:, 1] -= np.sin(q * math.pi) * o * 2.2; st.draw(O.tube(p, (.045 * (1 - o / .2)) * (.35 + np.abs(q - .5) * 1.3), '#f6dfb2', 8, bump=.6), None, False)
        crumbs(st, (.35, hy + .1, .7), o, 40, 3.2, floor=0.); poof(st, (.35, hy, .7), o, 1.0, 9)
    a = t - h                                                       # HEART, piped on the loaf, torn with it
    if a > -.06 and not back:
        for i, (c, x) in enumerate(C.spell('HEART', .03)[0]):
            if done and x * .29 > .18: continue
            k = .29 * max(.05, spring(a + .06, 30, 12)); x = x * .29; far = x > .18; off = fly + (.36, .04, 0) if (done and far) else (s * .62 * float(sm(.05, .6, x)), 0, 0)
            st.draw(O.glyph(c, 0, .1, .1, C.JAM, gloss=.85, bump=.04), T(.03 + x + off[0], hy - .02 + off[1] + .03 * math.cos(x * 5), .72 + off[2]) @ R(-.05, 0, -.5 * min(1, o * 4) * far) @ S(k, k, .28))
    sc = done or tp > g; C.dylan(st, T(.02 - tug * 2 - .10 * s - .28 * ring(o, 9, 4), 1.25 + .03 * math.sin(tp * 6) + .10 * ring(o, 16, 6), -.72) @ R(0, 0, .05 * math.sin(tp * 5) + .16 * s + .3 * ring(o, 9, 4)), (Lh, (.70 + s * .5 - (.3 * min(1, o * 5)), .56 + .8 * min(1, o * 6), .86)), t=tp, look=(.5 + .4 * sm(0, g, tp), -.4), mouth='open' if sc else 'smile', amt=.2 + .5 * sm(g, at('piece'), tp) + .3 * done, brow=1.2 * sm(g - .3, g, tp), tilt=-.12 * s * 3 + .10 * math.sin(tp * 4), nod=.06, sag=(.4, .4))
    q = aim((-.78, -.42 - .1 * s, -.08), (-.1, -.2, -1))
    if not done: C.hand(st, T(*(grab + (.22, .16, .12))) @ q @ S(1.02), .30 + .55 * sm(g - .22, g - .04, tp), .16, .4 + .6 * sm(g - .2, g, tp), left=True)
    if not back:
        steam(st, (-.9, .9, -1.2), t, 5, 1.1, .2); cr = -2.6 + t * .75; C.crab(st, T(1.75 - t * .32, 0, -.95) @ S(.62), tp, tp, (-1, .2)); return hy


def souvenir(st, t, tp, cam):
    X = XS; ta = at('taking'); st.draw(C.wall(18, 9, '#7fb5ae'), T(X + 1, -2.4, -3.2), kind=2); st.draw(C.plank(9.5, 2.6, .3), T(X, 0, .2), kind=1)
    for j, y in enumerate((2.05, 3.75)):                            # the others
        st.draw(C.plank(9.5, 1.0, .14), T(X, y, -2.5), kind=1)
        for i in range(6): x = X - 4.1 + i * 1.6 + .5 * j; c = ('#7a2f24', '#2b3a63', '#5a2c14', '#c89030')[(i + j * 2) % 4]; b = .07 * abs(math.sin(tp * 8 + i * 2 + j)) * sm(at('souvenir') - .1, at('souvenir') + .1, t); m = T(x, y + b, -2.45) @ S(.66); st.draw(C.globe_base(c), m); st.draw(C.heart('right' if (i + j) % 2 else 'left'), m @ T(-.3 if (i + j) % 2 else .22, .95, 0) @ R(0, 0, .3 * math.sin(tp * 3 + i)) @ S(.52)); st.draw(C.glass(), m @ T(0, 1.05, 0), kind=4)
    dome = at('shit'); sv = at('souvenir'); land = ta + .16; a = t - land; sh = sm(sv, sv + .1, t) * (1 - sm(at('i') - .05, at('i') + .05, t)); q = .16 * math.sin((tp - sv) * 23) * sh; G = T(X + .1 + .22 * math.sin((tp - sv) * 23 + .6) * sh, .06 * abs(math.sin((tp - sv) * 23)) * sh, .3) @ R(0, 0, q) @ S(1.12)
    st.draw(C.globe_base('#7a2418'), G @ S(1 + .05 * ring(t - dome), 1 - .08 * ring(t - dome), 1))
    if t >= land: st.draw(C.heart('right'), G @ T(-.36 + .06 * sh * math.sin(tp * 31), 0.93 + .05 * abs(ring(a, 22, 9)), 0) @ R(0, .5 * sh * math.sin(tp * 19), .12 * math.sin(tp * 3) + .5 * sh * math.sin(tp * 23)) @ S(.9, .9 - .13 * ring(a), .65), dust=.3)
    d = max(0., (dome - t) / .16); up = 0 if t > dome else 2.6 * d * d + .0
    if t > dome - .2: st.draw(C.glass(), G @ T(0, 1.05 + up, 0) @ S(1.03), kind=4)
    if t > dome: crumbs(st, (X + .1, .4, .8), t - dome, 14, 2.2, 5, floor=.02); poof(st, (X + .1, .15, .9), t - dome, 1.0, 9, 4, spread=(1.3, .3, .5))
    for i in range(70 if t > dome else 0):                          # flour falling inside, a storm when it is shaken
        r = .66 * rnd(i) ** .5; b = rnd(i * 3) * 6.283 + tp * (1.2 + 7 * sh); y = .5 + ((rnd(i * 7) - tp * (.35 + 1.3 * sh * (rnd(i) - .3))) % 1) * 1.05; r *= math.sqrt(max(.05, 1 - ((y - 1.05) / .74) ** 2)); st.draw(C.flake(), G @ T(math.cos(b) * r, y, math.sin(b) * r) @ S(.026 + .02 * rnd(i * 9)), shadow=False)
    if sh > .02:
        for i in range(7): b = i * .9 + tp * 9; st.puff((G @ np.array([math.cos(b) * .32, 1.0 + .3 * math.sin(i * 2 + tp * 6), math.sin(b) * .3, 1]))[:3], .4, .34 * sh, i * 1.7)
    # the hand: brings the lump, then the dome, then shakes it
    if t > land + .2: g = 1.95 + up * 1.12 + 1.6 * sm(at('i') - .15, at('i'), t) * 0; C.hand(st, G @ T(.02, g + .30, .12) @ aim((.05, -1, -.08), (0, .1, -1)) @ S(1.0), .62, .26, .8)
    C.crab(st, T(X - 1.55 + .25 * math.sin(tp * 2), 0, .8) @ S(.6), tp, tp * (t < sv) + 0, (.8, .6))


def words12(st, t, ks):
    c = lag(ks, t, at('tearing')); h = at('heart'); rip = h + .16; out = h + .20
    if t < at('taking') - .12:
        put(st, c, [("AND", at('and')), ("YOU'RE", at('youre'))], 345, 82, t, depth=5.6, out=out)
        a = t - at('tearing'); L, tot = C.spell('TEARING', .045); hh = min(150, 850 / tot); k = c.px(5.4) * hh; F = c.face(); s = sm(at('piece') - .1, at('piece') + .14, t); o = max(0., t - out)
        for i, (ch, x) in enumerate(L):                             # the word goes as the loaf goes
            b = a - i * .045
            if b < -.07 or o > .7: continue
            r = i > 3; e = min(0., b) / .07; hit = ring(b, 27, 9); st_ = .22 * sm(0, at('piece') - at('tearing'), a) * (1 - s); p = c.at_px(495 + x * hh * (1 - .08 * s) + (52 if r else -42) * s, 520 + (26 if r else -8) * s, 5.4) + c.u * k * 1.5 * e * e + (c.r * (9 * o if r else -2.5 * o) + c.u * (1.5 * o - 9 * o * o))
            letter(st, ch, T(*p) @ F @ R(0, 0, (-.20 if r else .11) * s + .04 * math.sin(t * 34 + i) * (a > 0) * (1 - s) + (-6 * o if r else 4 * o)) @ S(k * (1 + st_ * (i in (3, 4)) + .2 * hit), k * (1 - .3 * hit), k), 'crust')
        if 0 < t - at('piece') < .3: q = c.at_px(520, 470, 5.3); crumbs(st, q, t - at('piece'), 16, 1.8, 40, size=.035)
        put(st, c, [('A', at('a')), ('PIECE', at('piece')), ('OF', at('of')), ('MY', at('my'))], 645, 78, t, depth=5.5, out=out)
        return
    c = lag(ks, t, at('taking') + .35, .8); o = at('yeah') + .05
    put(st, c, [('TAKING', at('taking')), ('THAT', at('that'))], 365, 104, t, depth=5.9, out=at('yeah') - .06); put(st, c, [(q, at('shit') + i * .05) for i, q in enumerate('#$@!')], 525, 150, t, 'jam', depth=5.8, gap=.02, maxw=600, out=at('yeah') - .06)
    put(st, c, [('AS', at('as')), ('A', at('a2'))], 645, 84, t, depth=5.7, out=at('yeah') - .06); sv = at('souvenir'); c2 = lag(ks, t, sv + .2, .85); put(st, c2, [('SOUVENIR', sv)], 1440, 175, t, 'butter', depth=5.2, deal=.055, wob=1.6); put(st, c2, [('YEAH', at('yeah'))], 1080, 270, t, 'jam', depth=4.6, wob=2.)


def shot12(st, t):
    ks = K1(); k = path(ks, t); cam = film(k, t, [(at('heart') + .16, .16), (at('shit'), .12)]); tp = on2(t); x = cam.at[0]
    if x < 6.2: day(st, t, tp, cam)
    if x > 3.0: souvenir(st, t, tp, cam)
    if t < 1.2: dead(st, t + T1 - T0)
    carry(st, t, tp); words12(st, t, ks); f = white(st, cam, t, at('i') + .02, .14, .2); lt = dict(blur=(float(np.linalg.norm(cam.at - cam.eye)), 1.1, 46., 12.), fade_k=f)
    if x > 6: lt.update(sky=(.58, .60, .58), gnd=(.30, .24, .18))
    return cam, lt, dict(area=((x, 1.4, 0), 4.6))


# ---- 3: the oven ------------------------------------------------------------------------------------------------------------------
def K3(): a, f = at('i'), at('fear'); return [(a - .1, (.9, 1.7, 10.0), (.1, 2.75, 0), 34, .05), (f - .1, (-.5, 1.9, 9.4), (.09, 2.7, 0), 34, -.02), (at('it') + .1, (.25, 2.1, 8.5), (.08, 2.45, 0), 34, .02), (at('it2') + .11, (0, 1.75, 1.3), (0, 1.6, -1.4), 40, 0.)]
def shot3(st, t):
    ks = K3(); f, i2 = at('fear'), at('it'); chomp = at('it2') + .05; cam = film(path(ks, t), t, [(f, .12), (i2, .06)]); c = lag(ks, t, at('not')); tp = on2(t); gape = sm(at('not') - .1, f, t); roar = 1 + .05 * math.sin(tp * 26) * gape
    st.draw(C.wall(18, 10, '#a85a3a'), T(0, -.4, -2.6), kind=2); st.draw(C.plank(9, 9, .3), T(0, 0, 2.6), kind=1, dust=.2); B = T(0, 0, 0) @ S(1 + .02 * math.sin(tp * 13), roar, 1); st.draw(C.bricks(), B, kind=5); st.draw(C.arch(), B)
    glow = O.quad(3.2, 3); st.draw(C._C.setdefault('ember', O.recolour(glow, '#ff5a14')), B @ T(0, 1.4, -.98) @ R(math.pi / 2), glow=1.15, kind=0); C.flames(st, 0, .45, -.72, tp, 9, 2.3, 1.15 + .5 * gape)
    for s in (-1, 1):                                               # its eyes are two frying pans
        e = B @ T(s * .92, 3.55 + .06 * math.sin(tp * 9 + s), .18); st.draw(C._C.setdefault('pan', C.merge([(O.lathe([(0, 0), (.46, 0), (.52, .05), (.54, .16), (.49, .16), (.46, .07), (0, .07)], '#2a2320', 40, gloss=.8), R(math.pi / 2)), (O.mesh([O.ball((0, 0, .08), (.40, .38, .08), '#fff6e0', gloss=.5), O.ball((.08, -.12, .1), (.3, .3, .06), '#fff6e0', gloss=.5)], .03), T(0, 0, 0))])), e)
        st.draw(C._C.setdefault('yolk', O.mesh([O.ball((0, 0, 0), (.19, .19, .13), '#ff9d12', gloss=.95, bump=0)], .025)), e @ T(.06 * math.sin(tp * 2), -.10 - .04 * gape, .15)); st.draw(C.pupil(), e @ T(.06 * math.sin(tp * 2), -.13 - .06 * gape, .27) @ S(1.1))
        st.draw(C.baguette(1.4), B @ T(s * .95, 4.20 - .10 * gape, .32) @ R(0, 0, math.pi / 2 - s * (.34 + .12 * gape) * -1) @ S(.72))
    L, tot = C.spell('FEAR', .02); k = 2.25 / tot / 1.12             # FEAR: the teeth
    for i, (ch, x) in enumerate(L):
        a = t - f - i * .03; q = 1.0 if a > 0 else 0.; y = 2.62 - .90 * k * 1.12 * spring(a + .05, 25, 9) if a > -.05 else 9
        if y < 9: bite = .9 * sm(chomp - .14, chomp, t); letter(st, ch, B @ T(x * k * 1.12, y - bite - .0, .34) @ R(-.08, 0, .05 * math.sin(tp * 40 + i * 2)) @ S(k * 1.12, k * 1.12 * (1 + .12 * ring(a)), k), 'icing')
    low = -.35 + .55 * sm(chomp - .14, chomp, t)
    for i in range(6): st.draw(C._C.setdefault('fang', O.mesh([O.rod((0, 0, 0), (0, .34, 0), .13, .025, col=C.CREAM, gloss=.5)], .025)), B @ T((i - 2.5) * .40, .5 + low + .06 * math.sin(i * 2), .42))
    a = t - at('i'); jerk = [at('should') + .02, at('not'), f + .02, i2 + .02]; drag = sum(sm(q, q + .13, t) for q in jerk) / 4; z = 3.5 - 2.75 * drag; X = .06 + .34 * math.sin(tp * 8) * (1 - .6 * drag); u = np.linspace(0, 1, 26); wv = np.sin(u * 9 - tp * 14) * .09 * (1 - u); p = np.stack([u * X + wv, .62 + .25 * np.sin(u * 3.1) - .28 * u + 0 * u, -.6 + (z + .6) * u], 1)      # a tongue of jam round his middle
    st.draw(O.tube(p, .19 - .07 * u, '#d4263a', 14, gloss=.95, bump=.05), None, False); st.draw(O.tube([(X + .33 * math.cos(q), .30 + .028 * q, z + .26 * math.sin(q)) for q in np.linspace(-1.5, 8.6, 34)], .085, '#d4263a', 10, gloss=.95), None, False)
    for i in range(14):                                             # everything loose in the room goes down it
        q = at('i') - .1 + i * .08; v = (t - q) / .62
        if 0 < v < 1: s_ = 1 if i % 2 else -1; e = v ** 1.7; p0 = np.array([s_ * (1.9 + .3 * rnd(i)), (.5 + 1.2 * rnd(i * 3)), 4.4]); p1 = np.array([s_ * .25, 1.0, -.7]); p_ = p0 * (1 - e) + p1 * e + np.array([s_ * .5 * math.sin(e * 5), .5 * math.sin(e * math.pi), 0]); st.draw((C.donut('#d8567a'), C.loaf(), C.croissant(), C.cupcake('#f3d9b0'), C.boule())[i % 5], T(*p_) @ R(v * 9, i, v * 7) @ S(.85 * (1 - .5 * e)))
    fl = math.sin(tp * 25); fm = math.cos(tp * 21); C.dylan(st, T(X, .80 + .05 * abs(fl), z) @ R(.12, 0, .14 * fl * (1 - .4 * drag)) @ S(.60), ((X - .62, 1.02 + .24 * fl, z + .3), (X + .62, 1.02 + .24 * fm, z + .3)), t=tp, look=(.3 * fl, .9 * sm(f - .1, f, t)), mouth='wobble' if t < f else 'open', amt=1., brow=1.5, tilt=.10 * fm, nod=-.18 * gape, sag=(.0, .0))
    for i in range(5): u = (t * 2.2 + i * .2) % 1; st.puff((X + (i - 2) * .16, .08 + .1 * u, z + .4 + u * .8), .12 + .25 * u, .5 * (1 - u) * sm(at('should') - .05, at('should'), t), i)
    put(st, c, [('I', at('i')), ('SHOULD', at('should')), ('NOT', at('not'))], 345, 125, t, depth=6.2, out=i2 + .16); put(st, c, [('IT', i2)], 1490, 165, t, 'jam', depth=4.6, cx=200)
    fk = max(white(st, cam, t, at('i') + .02, .14, .2), white(st, cam, t, at('it2') + .12, .10, .2))
    return cam, dict(fade_k=fk, sky=(.42, .34, .34), key_col=(1.75, 1.25, .85), points=[((0, 1.3, .7), (1., .36, .08), 2.6 + .7 * math.sin(tp * 17) + 2 * gape)], blur=(None, 1.6, 40., 11.), vig=.8), dict(area=((0, 2.0, 1), 4.6))


# ---- 4, 5, 6: the table -------------------------------------------------------------------------------------------------------------
ZN = 4.55                                                           # where NEED lies
def el(at_, dist, deg): r = math.radians(deg); return (at_[0], at_[1] + dist * math.sin(r), at_[2] + dist * math.cos(r))
def flat(st, words, z, h, t, look='icing', cx=-.1, deal=.03, tip=0., maxw=2.45, press=0.):
    """Words lying on the table, read from above. tip: how far they have stood up."""
    L, tot = C.spell(' '.join(a for a, _b in words)); h = min(h, maxw / tot); i = j = 0
    for c, x in L:
        if c == ' ': j += 1; i = 0; continue
        a = t - words[j][1] - i * deal; i += 1
        if a < -.07: continue
        e = min(0., a) / .07; hit = ring(a, 27, 9); lying(st, c, T(cx + x * h, .12 + 1.6 * e * e, z) @ R(-math.pi / 2 + tip, 0, .05 * math.sin(x * 7 + z) + .1 * hit) @ T(0, 0, .02) @ S(h * (1 + .2 * hit), h * (1 - .3 * hit), h), look)


POUND = lambda: [(at('knead'), 1, 1), (at('it4') + .02, 1, 0), (at('like') + .06, 0, 1), (at('making'), 1, 0), (at('making') + .16, 0, 1), (at('some'), 1, 1)]
def K4():
    a, n, kn = at('it2') + .1, at('need'), at('knuckles'); C1, C2 = (0, 0, .75), (0, 0, ZN - 1.15); P = (-.0, .80, ZN); q = lambda tm, c, d, e, r=0.: (tm, el(c, d, e), c, 34, r); b = at('bread'); H = (.0, 1.75, ZN)
    return [q(a, (0, 0, .35), 8.4, 88, .06), q(at('clear') + .25, C1, 8.7, 88, -.05), q(at('no'), (0, 0, 2.55), 8.8, 87, .04), q(n + .08, C2, 8.6, 82, 0.), q(kn + .02, P, 7.9, 21, 0.), q(at('knead'), P, 7.4, 17, .02), q(at('some'), P, 7.9, 23, -.03), q(b + .06, P, 7.0, 15, .02), q(at('got') + .1, (0, 1.85, ZN), 7.6, 8, 0.), q(at('head') + .12, (0, 2.15, ZN), 7.4, 5, -.03), q(at('im') + .1, (0, 2.3, ZN), 5.8, 2, .04)]
def shot456(st, t):
    ks = K4(); tp = on2(t); P = POUND(); cam = film(path(ks, t), t, [(at('need'), .08)] + [(p[0], .12 if p[1] and p[2] else .07) for p in P] + [(at('head'), .10)]); cl, n = at('clear'), at('need'); stand = sm(n + .05, at('with') + .16, t)
    zp = np.interp(t, [at('it2') + .1, cl - .12, cl + .20, at('that2') - .06, at('no'), n - .12, n + .3], [-.2, .15, 1.9, 2.62, 3.5, ZN + .55, ZN + 4.5]); st.draw(C._C.setdefault('table', O.quad(9, 16, '#7e4826', gloss=.3)), T(0, 0, 3), kind=3, shadow=False); area = ((0, .8, float(cam.at[2])), 4.4)
    if t < at('with') + .3:                                         # the pin, two fists on it, a wave of flour before it
        ro = (zp / .29) % (2 * math.pi); C_ = T(.0 + .03 * math.sin(tp * 8), .30, zp); st.draw(C.pin(), C_ @ R(ro, 0, 0) @ R(0, 0, math.pi / 2)); u = np.linspace(-1.3, 1.3, 15); amp = min(1., abs(t - cl + .05) * 4 + .3)
        for i, q in enumerate(u): st.puff((q, .10, zp + .40 + .08 * math.sin(i * 2.2 + tp * 9)), .24 + .08 * rnd(i), .75, i * .7, 1.02, .5)
        crumbs(st, (0, .1, zp + .5), (t * 3.1) % 1 * .4, 12, 1.4, int(t * 3.1) * 7, '#f3e6cb', 0, .035, spread=1.6)
        for s in (-1, 1): C.fist(st, C_ @ T(s * 1.42, .16, .06) @ R(-.95, 0, 0) @ S(.8), left=s > 0)
    kd0 = at('knead'); flat(st, [('IT', at('it2') + .06), ('BECOME', at('become'))], -.62, .42, t); a = t - cl; L, tot = C.spell('CLEAR', .05); h = 2.5 / tot
    if t > cl - .07 and t < at('with') + .3:
        for i, (c, x) in enumerate(L): b = a - i * .03; hit = ring(b + .03, 24, 7); lying(st, c, T(-.1 + x * h, .10, 1.02) @ R(-math.pi / 2, 0, .05 * hit) @ S(h * (1 + .15 * hit), h * (1 - .2 * hit), h * max(.05, spring(b + .07, 22, 8))), 'clear')
    if t < kd0: flat(st, [('THAT', at('that2')), ('YOU', at('you'))], 2.02, .44, t)
    if t < kd0: flat(st, [('NO', at('no')), ('LONGER', at('longer'))], 2.80, .46, t)
    # NEED, then KNEAD, then BREAD: the same five lumps
    kd, bd, hd = at('knead'), at('bread'), at('head'); knock = t - hd; K = t > kd - .09; word = 'KNEAD' if K else 'NEED'; L, tot = C.spell(word, .04); h4 = 2.05 / C.spell('NEED', .04)[1]; h = 2.05 / tot; press = 0.
    for tm, a, b in P: q = t - tm; press = max(press, (sm(-.05, 0, q) * math.exp(-9 * max(0, q))) * (1. if a and b else .75))
    if t > at('some'): press = max(press, .86 * (1 - sm(bd - .06, bd, t)))
    sw = spring(t - bd + .05, 20, 6) if t > bd - .05 else 0.; rise = sm(at('got') - .08, at('to') + .05, t); hs = 1 + .48 * sm(hd - .02, hd + .20, t) + .04 * ring(t - hd, 20, 6); hy = -1.0 + 1.78 * spring(t - at('got') + .1, 15, 6) * (t > at('got') - .1); top = hy + (.56 + .54) * hs * .92 + .42
    if t > n - .07 and t < bd - .02:
        L4, tot4 = C.spell('NEED', .04)
        for i, (c, x) in enumerate(L):
            j = i - 1 if K else i; b = t - n - max(0, j) * .035; x0 = L4[j][1] if K and j >= 0 else x; mv = sm(kd - .09, kd + .02, t); xx = (x0 * h4 * (1 - mv) + x * h * mv) if K else x * h; y = .03; e = min(0., b) / .07; hit = ring(b, 27, 9)
            if K and i == 0: b = t - kd; e = min(0., b) / .09; hit = ring(b, 27, 9); xx = x * h
            if b < -.09: continue
            pr = press * (1 if not K else (.8 + .2 * math.sin(i * 2 + tp * 9))); sy, sx = (1 - .70 * pr) * (1 - .3 * hit), 1 + .16 * pr + .1 * hit; k = h4 + (h - h4) * mv if K else h4; ang = -math.pi / 2 * (1 - stand) - .06
            letter(st, c, T(-.10 + xx, y + 1.9 * e * e + .12 * (1 - stand), ZN + .36 * (1 - stand)) @ R(ang, 0, .05 * math.sin(i * 3 + tp * 5) * (1 - pr)) @ S(k * sx, k * sy, k * (1 + .5 * pr)), 'jam' if (K and i == 0) else 'dough')
        if n < t < at('with') + .2: flat(st, [('IT', at('it3'))], ZN + 1.0, .42, t, cx=.45, tip=.8 * stand)
        for tm, a, b in P: poof(st, (0, .1, ZN - 1.2), t - tm, 1.1, 8, tm * 7, .42, .4, (1.3, .35, .7)); crumbs(st, (0, .2, ZN + .2), t - tm, 12, 2.4, tm * 5, '#f6e3bd', 0, .04)
    if t >= bd - .06:                                               # BREAD ... HEAD
        L, tot = C.spell('BREAD', .03); LH, th = C.spell('HEAD', .03); h = 2.05 / tot; H4 = 1.95 / th; go = sm(at('got') - .02, at('got') + .2, t); hop = math.sin(min(1., max(0., (t - at('got') + .02) / .3)) * math.pi) * .16; m = sm(hd - .05, hd + .06, t); yb = .03 * (1 - go) + (top + .02) * go + hop
        for i, (c, x) in enumerate(L):
            sc = max(.05, sw); xx, y, z, ro = x * h, yb, ZN - .25 * go, .06 * math.sin(i * 2 + tp * 6)
            if i >= 2: xx = xx * (1 - m) + LH[i - 1][1] * H4 * m; k = h * (1 - m) + H4 * m
            else:
                k = h
                if knock > 0: xx -= 4.6 * knock * (1.2 - .3 * i); y += 1.6 * knock - 7 * knock ** 2; ro += 11 * knock; z += 2 * knock
            letter(st, c, T(-.10 + xx, y - .04 * abs(xx) * go, z) @ R(-.05, 0, ro) @ S(k * (1 + .25 * (1 - sc)), k * sc, k), 'crust', char=.10 * math.sin(i * 5))
        b = t - hd
        if b > -.09: e = min(0., b) / .09; letter(st, 'H', T(-.10 + LH[0][1] * H4 + 3.0 * e, yb + .5 * e * e, ZN - .25) @ R(-.05, 0, -.5 * e + .15 * ring(b)) @ S(H4 * (1 - .15 * ring(b)), H4, H4), 'jam')
        if t < bd + .7: steam(st, (0, .7, ZN), t, 8, 1.2, .32)
        poof(st, (0, .2, ZN + .2), t - bd, 1.1, 8, 3, .6, .5); crumbs(st, (-.9, top + .3, ZN), knock, 18, 2.6, 60)
    if t > at('got') - .12:                                         # he comes up under it, and his head proves
        gz = ZN - .55; tw = .06 * math.sin(tp * 7); C.dylan(st, T(-.03, hy, gz) @ R(0, 0, tw), ((-1.0 - .1 * hs, hy + .35 + .5 * sm(at('to'), hd, t), gz + .55), (.95 + .1 * hs, hy + .35 + .5 * sm(at('to'), hd, t), gz + .55)), t=tp, head_k=hs, look=(0, 1.), mouth='open' if t > hd else 'flat', amt=.75, brow=.9, tilt=-tw * 1.6, sag=(.1, .1), stretch=1 + .05 * math.sin(tp * 19) * (t > hd))
    if t > at('got') - .12: st.draw(C._C.setdefault('mound', O.mesh([O.ball((0, 0, 0), (.95, .2, .6), '#efe2c8', bump=1.3, gloss=.02), O.ball((.5, 0, .3), (.5, .16, .4), '#efe2c8', bump=1.3, gloss=.02), O.ball((-.55, 0, .25), (.5, .18, .4), '#efe2c8', bump=1.3, gloss=.02)], .045)), T(0, .02, ZN - .4) @ S(max(.1, sm(at('got') - .12, at('got'), t)))); poof(st, (0, .3, ZN), t - at('got') + .08, 1.2, 10, 11, .75, .5); crumbs(st, (0, .2, ZN), t - at('got') + .08, 20, 3., 120, '#f6e3bd', 0, .05)
    # fists
    kn = at('knuckles')
    if t > at('with') - .05 and t < bd + .12:
        for s in (-1, 1):
            r = s > 0; rest = np.array([s * .62, 1.95, ZN + .55]); near = np.array([s * .51 - .09, 1.30, ZN + 1.3]); u = spring(t - kn + .06, 20, 9) if t > kn - .06 else 0; u *= 1 - sm(at('you2') - .02, kd - .12, t); p = mixv(rest + (s * .9 * (1 - sm(at('with'), kn, t)), 1.3 * (1 - sm(at('with'), kn, t)), 0), near, u); up = np.array([s * .60 - .1, 1.75, ZN - .1]); dn = np.array([s * .54 - .1, .66, ZN - .28]); pq = 0.
            for tm, a, b in P:
                if (b if r else a): q = t - tm; pq = max(pq, sm(-.10, 0, q) * (1 - sm(.03, .17, q)))
            z = sm(at('you2') + .02, kd - .12, t); p = p * (1 - z) + up * z; p = p * (1 - pq) + dn * pq; p = p + np.array([s * 1.4, 2.2, 0]) * sm(bd - .1, bd + .1, t); tilt = .55 * z; ak = 1.02
            C.fist(st, T(*p) @ R(.10 + tilt * 1.5, -s * .16 * u - s * .25 * z, .06 * math.sin(tp * 23 + s) * u) @ S(ak), 'KLES' if r else 'KNUC', left=r, show=max(.05, spring(t - kn + .06 - .08 * r, 26, 9)) if t > kn - .06 else .05)
    c = lag(ks, t, at('knead'), .9); cs = lag(ks, t, at('to'), .9)
    if t > at('with') - .08 and t < bd + .7: put(st, c, [('WITH', at('with'))], 420, 120, t, depth=5.7, out=at('you2') - .06); put(st, c, [('YOU', at('you2'))], 395, 128, t, depth=5.8, out=bd - .02); put(st, c, [('IT', at('it4')), ('LIKE', at('like'))], 545, 112, t, depth=5.8, out=bd - .02); put(st, c, [('MAKING', at('making')), ('SOME', at('some'))], 670, 96, t, depth=5.8, out=bd - .02)
    if t > at('got') - .08: put(st, cs, [('GOT', at('got')), ('TO', at('to')), ('MY', at('my2'))], 350, 112, t, depth=5.4)
    f = max(white(st, cam, t, at('it2') + .12, .10, .2), white(st, cam, t, at('im') + .0, .08, .22)); warm = sm(bd - .1, bd + .1, t) * (1 - sm(bd + .3, bd + .8, t))
    if stand > .1: st.draw(C.wall(18, 9, '#a4583a'), T(0, -1.2 - 4 * (1 - stand), ZN - 4.6), kind=2); C.shelf(st, 0, 1.55 - 4 * (1 - stand), ZN - 4.1, 7, [(-1.7, C.loaf(), S(.9)), (-.4, C.jar('#b93a2c'), S(1.)), (.6, C.boule(), S(.85)), (1.7, C.bottle('#2f6f5c'), S(1.))]); C.crab(st, T(-1.5 + (t - at('knuckles')) * .55, .0, ZN - 1.5) @ S(.75), tp, tp, (.6, .8)); [st.draw(C.bulb(), T(x, 3.6 + 2.5 * (1 - stand), ZN - 2.2) @ T(0, 2, 0) @ R(0, 0, .16 * math.sin(t * 5 + x)) @ T(0, -2, 0)) for x in (-1.6, 1.6)]
    return cam, dict(fade_k=f, blur=(None, 1.5, 40., 11.), points=[((0, .4, ZN + 2.2), (1., .45, .12), 3.5 * warm)]), dict(area=area, sweep=(zp, 1.18, 0., 1.))


# ---- 7: the wake ---------------------------------------------------------------------------------------------------------------------
def K7(): m, d = at('mourning'), at('dead'); f = K1()[0]; return [(at('im') - .1, (.55, 2.6, 4.6), (.1, 2.25, -.5), 34, -.06), (m + .28, (-.75, 2.9, 7.6), (.12, 1.95, 0), 34, .03), (at('hard'), (.35, 2.3, 8.3), (.12, 1.92, 0), 34, 0.), (at('like2'), (.75, 2.2, 7.6), (.12, 1.9, 0), 34, -.025), (d, (.1, 2.1, 7.2), (.12, 1.88, 0), 34, .02), (T1 - T0, f[1], f[2], 34, 0.)]
def dead(st, t):
    """DEAD, the last word: it lands at the end and lies there over the loop's first frames, until the hand comes for the heart. t may run past the end."""
    d, end = at('dead'), T1 - T0; c = lag(K7(), min(t, end), d + .1, .9); put(st, c, [('DEAD', d)], 1330, 290, t, 'burnt', depth=5.4, deal=.0, wob=.2, out=end + .34)
    q = c.at_px(495, 1330, 6.1); crumbs(st, q, t - d, 26, 2.6, 90, bake=1., size=.05); poof(st, c.at_px(495, 1330, 6.0), t - d, 1.1, 8, 8, .22, .3)
def shot7(st, t):
    ks = K7(); d = at('dead'); hd = at('hard'); cam = film(path(ks, t), t, [(hd, .16), (d, .15)]); end = T1 - T0; tp = on2(t); C.kitchen(st, t % 100); back = sm(d + .10, end - .02, t); hop = .22 * math.sin(min(1., max(0., (t - hd) / .26)) * math.pi) + .16 * math.sin(min(1., max(0., (t - d) / .22)) * math.pi); sob = math.sin(tp * 17)
    # the heart in its tin; at the end the tin falls away and it stands up whole
    fall = sm(d + .12, end - .03, t); st.draw(C.tin(), T(0, -1.3 * fall ** 2, .42) @ R(.9 * fall, 0, 0) @ S(1, .8, 1)); hv = sm(d + .02, end - .05, t); st.draw(C.heart('whole' if hv > .05 else 'left'), T(-.05, .60 + .07 * hv + .02 * sob * (1 - hv), .35) @ R(-.45 * (1 - hv), 0, .05 * (1 - hv)) @ S(.87, .87 + .10 * math.sin(hv * math.pi), .66), dust=.25)
    if hv < .9:
        for s in (-1, 1): st.draw(C._C.setdefault('lash', O.tube([(-.1, .03, 0), (0, -.02, .02), (.1, .03, 0)], .024, C.DARK)), T(-.05 + s * .27, .92 + .02 * sob, .84) @ R(-.4, 0, 0) @ S(1 - hv))
    # mourners: donut, croissant, cupcake, baguette
    out = lambda s: s * 2.6 * sm(d + .1, end - .06, t); bow = lambda i: .16 * math.sin(tp * 6 + i * 1.6)
    def weep(p, i, k=1.):
        for s in (-1, 1):
            for j in range(4): u = (tp * 2.1 + j / 4 + i * .13) % 1; st.draw(C.drop('#a9dcee'), T(p[0] + s * (.09 + .62 * u) * k, p[1] + (.62 * u - 1.75 * u * u) * k, p[2] + .12 + .2 * u) @ R(0, 0, -s * 2.4 * u) @ S(.75 * k * (1 - back)))
    m = T(-.93 + out(-1), .40 + hop, 1.12) @ R(math.pi / 2 - .2, 0, 0) @ R(0, bow(0), 0) @ S(.62); st.draw(C.donut('#4a2a6a'), m); e = T(-.93 + out(-1), .56 + hop, 1.30); C.pastry_eyes(st, e, (.6, -.8), .9, .45); weep((-.93 + out(-1), .55 + hop, 1.36), 1, .6)
    x = .95 + out(1); C.crab(st, T(x, hop * 1.2, 1.12) @ R(0, 0, bow(1)) @ S(.62), tp, 0, (-.7, -.8)); weep((x, .54 + hop, 1.32), 2, .6); st.draw(C._C.setdefault('veil', O.mesh([O.ball((0, 0, 0), (.42, .3, .34), '#1c1420', gloss=.4), O.box((0, -.32, 0), (.6, .25, .6), .02, sign=-1)], .03)), T(x, .66 + hop, 1.1) @ R(0, 0, bow(1)) @ S(.6))
    for i, (x, z, k) in enumerate(((-1.13, -.8, 1.0), (1.2, -.85, 1.05))): q = T(x + out(-1 if x < 0 else 1), 1.12 + hop * .8, z) @ R(0, 0, bow(i + 2) * .7); st.draw(C.baguette(1.4), q @ S(1.15 * k, k, k)); C.pastry_eyes(st, q @ T(0, .28, .2), (0, -.9), .85, .5); st.draw(C._C.setdefault('tie', O.mesh([O.rod((-.12, .05, 0), (.12, -.05, 0), .05, col='#16101a', gloss=.5), O.rod((-.12, -.05, 0), (.12, .05, 0), .05, col='#16101a', gloss=.5)], .02)), q @ T(0, .0, .22)); weep((x + out(-1 if x < 0 else 1), 1.4 + hop, z + .2), i + 3, .6)
    for i, x in enumerate((-.32, .36)): st.draw(C.cupcake('#3a2030'), T(x + out(-1 if x < 0 else 1) * 1.3, hop * .5, 1.22) @ S(.52)); st.draw(O.tube([(0, 0, 0), (.02 * math.sin(tp * 20), .1, 0), (.03 * math.sin(tp * 14 + i), .24, 0)], (.045, .04, .008), ['#ffb52e', '#ffd45a', '#ffeaa0'], 8, glow=3.), T(x + out(-1 if x < 0 else 1) * 1.3, .40 + hop * .5, 1.22), False, glow=2., shadow=False)
    # him
    wp = 1 - sm(d + .05, d + .22, t); M = T(.02, 1.25 + .05 * abs(sob) * wp + hop * .3, -.72) @ R(.0, 0, .07 * math.sin(tp * 5) * wp); C.dylan(st, M, (mixv((-.42, 1.55 + .05 * sob, -.1), (-.88, .60, .62), 1 - wp), mixv((.48, 1.52 - .05 * sob, -.1), (.70, .56, .86), 1 - wp)), t=tp, look=(0, -1), mouth='open' if wp > .4 else 'smile', amt=.8 * wp + .2, brow=1.5 * wp, shut=wp, tilt=.10 * math.sin(tp * 5) * wp, nod=-.10 * wp + .06, sag=(.35, .35))
    for s in (-1, 1):                                               # two fountains
        for j in range(9): u = (tp * 1.9 + j / 9) % 1; st.draw(C.drop('#a9dcee'), T(.02 + s * (.26 + 1.05 * u), 1.92 + 1.0 * u - 2.6 * u * u, -.22 + .35 * u) @ R(0, 0, -s * 2.6 * u) @ S(1.25 * wp + .001))
    c = lag(ks, t, at('hard'), .8); o1, o2 = at('that3') + .0, d - .06
    put(st, c, [("I'M", at('im'))], 350, 96, t, depth=5.9, out=o1); put(st, c, [('MOURNING', at('mourning'))], 495, 150, t, 'icing', depth=5.8, out=o1, deal=.03, wob=1.6); put(st, c, [('SO', at('so'))], 612, 96, t, depth=5.7, out=o1, cx=215); put(st, c, [('HARD', hd)], 690, 185, t, 'stale', depth=5.4, out=o1, wob=.1, deal=.0, cx=600, maxw=560)
    if t > hd: q = c.at_px(600, 690, 6.2); crumbs(st, q, t - hd, 22, 2.0, 80, bake=.6, size=.045); poof(st, c.at_px(600, 690, 6.3), t - hd, .9, 8, 6, .4, .4)
    if t > at('that3') - .1: c = lag(ks, t, at('feels'), .85); put(st, c, [('THAT', at('that3')), ('IT', at('it5')), ('FEELS', at('feels'))], 365, 104, t, depth=5.7, out=d + .02, kick=2.3); put(st, c, [('LIKE', at('like2')), ("YOU'RE", at('youre2'))], 490, 116, t, depth=5.6, out=d + .02, kick=2.3)
    if t > d - .09: dead(st, t)
    if hv > 0: grab = np.array([.84, 1.03, .58]) + np.array([1.0, .75, .4]) + np.array([2.2, .6, 0]) * (1 - sm(d + .1, end, t)); C.hand(st, T(*(grab + (.22, .16, .12))) @ aim((-.78, -.42, -.08), (-.1, -.2, -1)) @ S(1.02), .30, .16, .4, left=True)
    n = 1 - back; mx = lambda a, b: tuple(mixv(b, a, n)); W = O.WARM; f = white(st, cam, t, at('im') + .0, .08, .22)
    return cam, dict(key_col=mx((.50, .60, 1.25), W['key_col']), sky=mx((.20, .23, .46), W['sky']), gnd=mx((.13, .08, .13), W['gnd']), rim_col=mx((.5, .5, 1.0), W['rim_col']), points=[((-.32, .72, 1.4), (1., .55, .18), 1.0 * n), ((.36, .72, 1.4), (1., .55, .18), 1.0 * n), ((0, 3.6, -1.2), (1., .6, .3), .7 * n)], vig=.55 + .4 * n, exp=1. + .12 * n, blur=(None, 1.1 + .0, 46., 12.), fade_k=f), dict(area=((0, 1.4, 0), 4.6))


def shoot(st, t):
    """The film at t seconds from T0."""
    if t < at('i') + .02: f = shot12
    elif t < at('it2') + .12: f = shot3
    elif t < at('im'): f = shot456
    else: f = shot7
    cam, light, kw = f(st, t); return st.shoot(cam, light, t, **kw)
