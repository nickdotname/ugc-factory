"""Episode 1 of `houses`: four houses, free rent for a year, pick one. Every house is lovely first; its catch is seen before it is said.

A shot = a class with build() and frame(t, u) on studio/history/stage.py's Shot (t seconds and u 0-1 inside the shot; s.beat the
song's beat; s.k the kick). Lengths in beats and the words: studio/houses_video.py. Props: estate.py."""
from estate import *
import cues

NOON = [(-1, '#bfe9ea'), (-.02, '#e4fbf4'), (.10, '#a9e6ee'), (.35, '#4fbde0'), (1, '#1f7fc4')]
MIST = [(-1, '#dfe8c0'), (-.02, '#fff3cf'), (.12, '#ffe0a8'), (.35, '#b9dcc4'), (1, '#6fb3b0')]
PURPLE = [(-1, '#5a3a78'), (-.02, '#ffb08a'), (.10, '#ff8f8a'), (.28, '#c05a9a'), (.55, '#5a3f98'), (1, '#2a2468')]
BLUE = [(-1, '#141c48'), (-.02, '#4a58b0'), (.14, '#2c3a8c'), (.4, '#182260'), (1, '#0a0f34')]
GOLDEN = [(-1, '#d09060'), (-.02, '#ffc070'), (.12, '#ff8f5a'), (.4, '#a8508f'), (1, '#3a3a88')]


def bg(stops, expo=.2, strength=1.0, light=.6, stars=0.0): bpy.context.scene.view_settings.exposure = expo; return sky(stops, strength, stars, light)
def grass(col='#79b957', r=70, far='#5f9f58', z=0.0, flat=12):
    return land(-r, r, -r * .5, r * 1.5, 60, lambda X, Y: (z + np.clip((np.hypot(X, Y) - flat) / 40, 0, 1) * (np.sin(X * .13) + np.sin(Y * .11 + 1)) * 2.2 + .05 * np.sin(X * 1.9 + Y), lerp(shade(col, X), shade(far, X, .07, 2), (np.hypot(X, Y) - 15) / 40)))
def seacol(X, Z, foam): return lerp(lerp(shade('#0f93b4', X, .05), shade('#45d0cf', X, .05, 3), Z * 2.4 + .45), shade('#f6fffb', X, .03, 4), foam)


class Home(Shot):
    def beats(s): return (s.t - s.a) / s.per
    def on(s, b, d=.35): return back(min(1, max(0, (s.beats() - b) / d))) if s.beats() > b else 0.0
    def me(s, jaw=None): s.p1 = mover(jaw); return s.p1
    def bags(s): s.case = suitcase().obj('case'); s.pot = plant().obj('pot')


# ---- the four from above --------------------------------------------------------------------------------------------------------
SPOT = dict(A=(-5.5, 9.6), B=(5.5, 9.6), C=(-5.5, -4.9), D=(5.5, -4.9)); K_ = .86
def at_spot(k, z=.35, sc=K_): return T(SPOT[k][0], SPOT[k][1], z) @ S(sc)


class Above(Home):
    """The whole choice in one picture. after=True: every house with what is wrong with it."""
    after = False
    def build(s):
        af = s.after
        if af: bg(GOLDEN, -.30, 1.0, .42); lamp('SUN', (-7, -4, 3.6), (0, 0, 0), '#ffae70', 4.4, .04)
        else: bg(NOON, -.25, 1.0, .5); lamp('SUN', (-6, -4, 7), (0, 0, 0), '#ffedc8', 4.0, .04)
        g = Geo(); land(-60, 60, -40, 80, 50, lambda X, Y: (-.02 + np.clip((np.hypot(X, Y) - 24) / 30, 0, 1) * (np.sin(X * .2) + np.sin(Y * .17)) * 1.6, lerp(shade('#5da548', X, .07), shade('#3f8a58', X, .07, 2), (np.hypot(X, Y) - 20) / 18)))
        for x0, x1, y0, y1 in ((-.85, .85, -14, 30), (-40, 40, 1.5, 3.2), (-40, 40, -12.3, -10.7)): bx(g, x0, x1, y0, y1, -.1, .06 + .004 * (x1 > 30), 'flat', '#e9dcc4', .0)
        for x in np.arange(-20, 21, 1.6): bx(g, x, x + .7, 2.3, 2.4, .05, .08, 'flat', '#ffffff'); bx(g, x, x + .7, -11.55, -11.45, .05, .08, 'flat', '#ffffff')
        for k, c in (('A', '#f0d088'), ('B', '#3f8a44'), ('C', '#86b050'), ('D', '#9a96b4')): x, y = SPOT[k]; g.add(rbox(9.2, 10.2, .55, .20), 'vinyl', c, T(x, y + .1, .10)); g.add(rbox(9.5, 10.5, .30, .12), 'vinyl', WHITE, T(x, y + .1, .06))
        r = np.random.default_rng(4)
        for _ in range(150):
            x, y = r.uniform(-24, 24), r.uniform(-20, 34)
            if (abs(x) < 11.5 and -11 < y < 16) or abs(y + 11.5) < 1.6 or (abs(x) < 7 and y < -10) or abs(y - 2.4) < 1.7 or (abs(x) < 1.6): continue
            tree(g, x, y, r.uniform(1.4, 2.6), ('#5fae4e', '#7cc05a', '#4a9a58')[r.integers(3)])
        beach(g_ := Geo(), True); [palm2(g_, *q) for q in ((-4.7, .6, 4.4, -.3), (4.6, 1.6, 5.0, .25), (4.9, -3.2, 3.6, .3))]; rock(g_, -4.4, -4.5, .6); g.merge(g_, at_spot('A') @ T(0, 1.2, 0))
        t = treehouse(Geo()); [pine(t, x, y, h) for x, y, h in ((-4.6, 3.8, 3.4), (4.4, 4.6, 4.2), (-4.8, -3.6, 2.4), (4.7, -3.8, 2.8), (3.2, -5.0, 1.9), (-4.9, .2, 3))]; post(t, -2.0, -3.4, 'ELEVATOR', z=1.3, w=2.3, size=.38); g.merge(t, at_spot('B', sc=.74) @ T(0, .8, 0))
        if not af:
            m = mansion(Geo()); [fac(m, blob(.7, 8, 6, .06), 'flat', '#4a8a4a', T(x, -4.6, .5)) for x in (-5, -3.6, 3.6, 5)]; bx(m, -.9, .9, -6, -3.6, 0, .05, 'flat', '#f0dcc0'); g.merge(m, at_spot('C', sc=.74) @ T(0, .6, 0))
        else:
            m, mid, _ = maze(9, 1.2, .8, seed=6, th=.14); g.merge(m, at_spot('C', sc=.78)); w = T(*mid(8, 8), 0); g.merge(toilet('#ffd45a', 'gold').add(lathe([(0, .02), (.52, .02)], 20), 'glow:wc:3', '#fff0a0'), at_spot('C', sc=.78) @ w @ S(.95)); s.wc = beam('beam:wc', '#ffe88a', .3, .55, 7, .8); at(s.wc, at_spot('C', sc=.78) @ w); level('beam:wc', 1.6)
        c = city(Geo(), front=not af); g.merge(upstairs(Geo()) if af else Geo(), at_spot('D', sc=.80) @ T(0, .8, 0)); s.sp = Speakers()
        if af:
            q = Geo(); [s.sp.add(at_spot('D', sc=.80) @ T(0, .8, 0) @ M, r_) for M, r_ in downstairs(q)]; g.merge(q, at_spot('D', sc=.80) @ T(0, .8, 0)); s.pl = lamp('POINT', (SPOT['D'][0], SPOT['D'][1] - 1.2, 2.6), (0, 0, 0), '#ff5ab0', 500, .5); lamp('POINT', (SPOT['D'][0], SPOT['D'][1] - 1.4, 5.8), (0, 0, 0), '#ffd8a0', 260, .5)
        g.merge(c, at_spot('D', sc=.80) @ T(0, .8, 0))
        bx(g, -4.2, 4.2, -18.2, -12.7, -.05, .14, 'flat', '#b98a58', .0); [bx(g, x - .06, x + .06, y - .06, y + .06, 0, .7, 'wood', '#f0dcb0') for x in np.linspace(-4.2, 4.2, 9) for y in (-12.7, -18.2) if abs(x) > 1.2 or y < -15]; [bx(g, x0, x1, y - .03, y + .03, .42, .54, 'wood', '#f0dcb0') for x0, x1, y in ((-4.2, 4.2, -18.2), (-4.2, -1.2, -12.7), (1.2, 4.2, -12.7))]; [fac(g, blob(.12, 6, 4), 'flat', '#8a6238', T(r.uniform(-4, 4), r.uniform(-18, -13), .15)) for _ in range(26)]; [tree(g, x, -13.4, .6, '#7cc05a') for x in (-3.6, 3.5)]
        post(g, 0, -14.6, '?', w=2.6, h=2.3, z=2.4, size=2.5, ink='#e0402a'); bx(g, -.16, .16, -14.72, -14.5, 0, 1.4, 'wood', '#8a5a30')
        g.obj('estate'); [level(q, 1.5) for q in ('glow:tree:3', 'glow:home:3', 'glow:win0:3', 'glow:win1:3')]; s.coin = {k: disc(k).obj('coin' + k) for k in 'ABCD'}
        s.sea = Sheet(SPOT['A'][0] - 4.6, SPOT['A'][0] + 4.6, 4.75, 14.0 if af else 7.4, 26, 26 if af else 12)
        v = Geo(); v.add(rbox(1.0, 1.9, 1.15, .12), 'vinyl', '#ffffff', T(0, .35, .85)); v.add(rbox(.95, .85, .75, .14), 'vinyl', '#f2683c', T(0, -1.0, .62)); v.add(rbox(.8, .1, .35, .05), 'gloss', '#1c2748', T(0, -1.42, .75)); [v.add(ball(.24, 12, 8), 'dark', '#17110f', T(x, y, .24) @ S(.5, 1, 1)) for x in (-.45, .45) for y in (-.95, .85)]; s.van = v.obj('van'); s.cars = [Geo().add(rbox(.8, 1.5, .5, .15), 'vinyl', c, T(0, 0, .45)).add(rbox(.7, .8, .4, .14), 'gloss', '#26304a', T(0, .1, .8)).obj('car') for c in ('#3fb6b8', '#f2b632')]
        s.extra()
    def extra(s): s.me(); s.bags()
    def coins(s, k=1.0):
        for i, (q, o) in enumerate(s.coin.items()): x, y = SPOT[q]; z = dict(A=6.9, B=6.6, C=8.2 if not s.after else 2.4, D=9.4)[q]; p = s.on(i * .8 + .1) if not s.after else 1.0; at(o, T(x + dict(A=0, B=-3.4, C=0 if not s.after else -2.3, D=0)[q], y - dict(A=0, B=.6, C=4.6 if s.after else 0, D=0)[q], z + .12 * math.sin(s.t * 2 + i)) @ R('z', .10 * math.sin(s.t * 1.6 + i)) @ R('x', -.80) @ S(max(.001, 1.25 * k * (1 + .06 * s.nod()) * (p if s.after else .45 + .55 * p if s.beats() > .1 or i else 1))))
    def traffic(s):
        for i, o in enumerate(s.cars): d = (s.t * (2.6 + i) + 14 * i) % 44 - 22; at(o, T(d, 2.85 if i else 1.85, .05) @ R('z', math.pi / 2 if i == 0 else -math.pi / 2) @ R('z', math.pi if i == 0 else math.pi))
    def frame(s, t, u):
        def f(X, Y): Z = .42 + .5 * swell(X * 2, Y * 2, s.t, .05) - .05 * np.clip(Y - 6, 0, 5); return Z, seacol(X, Z - .4, np.clip((Y - 6.7) * 2, 0, 1) * (.6 + .4 * np.sin(X * 3 + s.t * 2)))
        s.sea.frame(f); s.coins(); s.traffic(); at(s.van, T(-.1, -13.2 + 1.8 * ease(u * 1.6), .05) @ R('z', math.pi)); n = s.nod(.6)
        s.p1.pose(1.55, -12.0, .08 * n, yaw=.0, scale=.95, L=(-.6, -.2, 1.15 + .1 * n), R_=(.62, -.2, .42), hy=.4 * math.sin(s.t * 1.7), hp=-.2, look=(0, .4), lid=.9 * s.blink(), brow=.7, mouth=(.4, .8, .9)); at(s.case, T(2.55, -12.1, .75) @ R('x', math.pi)); at(s.pot, T(3.1, -11.9, .08)); e = ease(u); s.cam((1.6 - 2.4 * e, -31.5 + 2.2 * e, 36.0 - 1.8 * e), (0, -1.2, 1.0), 42, f=.35, focus=(0, -1, 2))


class After(Above):
    """Everything that is wrong, at once, in the evening."""
    after = True
    def extra(s):
        s.who = [mover() for _ in range(3)]; s.old = mover(beard('#5b3a22', .34, 1.0)); s.sl = Sloth(); s.r, s.b2 = red(), blue(); s.r.wear(guitar(), 'body', T(-.02, -.50, .62) @ R('y', -.42) @ S(.92)); [s.b2.hold(q, stick(), R('x', .5)) for q in 'LR']; at(drums().obj('kit'), at_spot('D', sc=.80) @ T(.95, .4, .33) @ S(.80)); s.bed = bed().obj('bed'); s.sofa = sofa().obj('sofa'); s.lampo = lampstand().obj('lamp'); s.fin = fac(Geo(), (np.array([[-.3, 0, 0], [.35, 0, 0], [.25, 0, .6], [0, .08, 0]], float), np.array([[0, 1, 2, 2]])), 'flat', '#4a5a70').obj('fin'); _, s.room, _ = maze(9, 1.2, .9, seed=6)
    def homes(s, pop=False):
        A, B, C, D = (at_spot('A') @ T(0, 1.2, 0), at_spot('B', sc=.74) @ T(0, .8, 0), at_spot('C', sc=.78), at_spot('D', sc=.80) @ T(0, .8, 0)); n = s.nod(); b = s.beat; sw = math.sin(b * math.pi); w = s.t * 1.1
        def f(X, Y): Z = 1.35 + .28 * np.sin(Y * 1.1 - s.t * 3.0 + .5 * np.sin(X)) + swell(X * 2, Y * 2, s.t, .05); Z = Z - np.clip((Y - 13.2), 0, 1); return Z, seacol(X, (Z - 1.3) * .8, np.clip((Z - 1.56) * 6, 0, 1))
        s.sea.frame(f); z = 1.02 + .16 * math.sin(w * 2); y = -4.3 + .3 * math.sin(w)
        def on(p, M, **k): p.pose(scale=1.0, **k); 
        def rigid(p, M, x, y_, z_, yaw, sc, **k): q = M @ np.array([x, y_, z_, 1.0]); p.pose(q[0], q[1], q[2], yaw=yaw, scale=sc, **k)
        at(s.sofa, A @ T(.2, y, z + .2) @ R('z', .3 * math.sin(w * .8)) @ R('y', .10 * math.sin(w * 2)) @ S(1.25)); rigid(s.who[0], A, .2, y - .1, z + .50, .3 * math.sin(w * .8), 1.0, L=(-.62, -.1, 1.35 + .1 * sw), R_=(.62, -.1, 1.35 - .1 * sw), lid=1, brow=1, tilt_b=-1, mouth=(.7, .3, -1.2), tilt=.1 * math.sin(w * 2)); seat(s.who[0]); at(s.lampo, A @ T(-2.9, -4.9, .95 + .1 * math.sin(w * 2 + 1)) @ R('y', .5)); at(s.fin, A @ T(3.0 - 1.2 * math.sin(w * .9), -5.0, 1.62) @ S(1.5))
        s.sl.frame(B @ T(0, -1.75, .95) @ S(1.15), b / 6, 1.0, .40, (s.t * .5) % 1, .3 * n); q = B @ T(0, -1.75, .95) @ S(1.15); rigid(s.old, q, 0, -.80, .42, 0, .85, L=(-.40, -.45, .62), R_=(.40, -.45, .62), lid=.45 * s.blink(.3), brow=-.2, mouth=(0, .4, -.6), hr=.06 * math.sin(s.t)); seat(s.old)
        a = s.t * 2.4; cx, cy = s.room(4, 3); rigid(s.who[1], C, cx + .28 * math.cos(a), cy + .22 * math.sin(a), .02, a + math.pi, .85, L=(-.12, -.42, .42), R_=(.12, -.42, .42), step=(s.t * 2.5) % 1 + .001, lid=1, brow=.9, tilt_b=-.8, mouth=(.5, .9, -.9), hp=-.25)
        s.sp.frame(s.k); level('glow:party:5', 2 + 6 * s.k); s.pl.data.energy = 260 + 500 * s.k; ba = b * TAU
        rigid(s.r, D, -1.25, -.9, .34 + .10 * n, .1, .92, tilt=-.10 * sw, hr=.15 * sw, squash=1 - .06 * n, L=(-.12 + .04 * math.sin(ba), -.60, .60 + .1 * math.sin(ba)), R_=(.62, -.56, .98), hl='fist', hr_='fist', lid=.62, low=.6, brow=.6, mouth=(.5 + .3 * n, .95, 1)); rigid(s.b2, D, .95, .95, .72, 0, .92, squash=1 - .06 * n, hr=.12 * sw, L=(-.52, -.46, 1.0 + .3 * max(0, math.sin(ba))), R_=(.52, -.46, 1.0 + .3 * max(0, -math.sin(ba))), hl='fist', hr_='fist', lid=.7, low=.5, brow=.8, mouth=(.5, .9, 1))
        j = abs(math.sin(math.pi * (b % 1))) * .55; at(s.bed, D @ T(.3, -.7, 4.32 + j * .6) @ R('z', .9) @ R('y', .06 * sw)); rigid(s.who[2], D, .1, -.9, 4.32 + j * 1.5 + .35, .15, .95, tilt=.12 * sw, L=(-.58, -.12, 1.46), R_=(.58, -.12, 1.46), lid=1, low=0, brow=-.3, tilt_b=1, mouth=(.4, .8, -.9)); seat(s.who[2])
    def frame(s, t, u): s.homes(); s.coins(); s.traffic(); at(s.van, T(-.1, -10, .05) @ R('z', math.pi)); e = ease(u); s.cam((-1.4 + 2.4 * e, -35.4 + 1.6 * e, 27.4 - 1.2 * e), (0, -1.6, 1.5), 41 + 2.5 * e, f=.35, focus=(0, -1, 2))


class Lot(After):
    """Down to the one plot nobody has built on."""
    def frame(s, t, u):
        s.homes(); s.coins(); s.traffic(); at(s.van, T(-3.4, -11.4, .05) @ R('z', -math.pi / 2)); e = ease(min(1, s.beats() / 2.2)); q = ease(u); eye = mix(np.array([1.0, -33.8, 26.2]), np.array([.3 - .5 * q, -29.8 + .8 * q, 10.2]), e); s.cam(eye, mix(np.array([0, -1.6, 1.5]), np.array([0, -11.5, 2.9]), e), mix(43.5, 34, e), f=.5, focus=(0, -14, 2))


# ---- A: the sea comes in ---------------------------------------------------------------------------------------------------------
class Shore(Home):
    level0 = -.25
    def coast(s, sea=(-14, 14, -26, -4.2, 44, 34)):
        bg(NOON, -.08, 1.0, .55); s.sun = lamp('SUN', (-4, -7, 7), (0, 0, 0), '#fff0cf', 3.4, .03); setattr(lamp('AREA', (4, -9, 5), (0, 0, 2), '#bff4f0', 260, 5), 'visible_glossy', False)
        land(-40, 40, -8, 40, 60, lambda X, Y: (np.where(Y < -3.2, (Y + 3.2) * .30, 0) - .12 + .05 * np.sin(X * 2 + Y * 1.4) + np.clip((Y - 8) / 12, 0, 1) * (1.4 + np.sin(X * .3)), lerp(shade('#f6dfa4', X, .05), shade('#8cc46a', X, .07, 2), (Y - 6.5) / 2)))
        g = beach(Geo()); [palm2(g, *q) for q in ((-5.0, .6, 5.6, -.35), (5.1, 2.0, 6.4, .3), (6.0, -2.2, 4.4, .45), (-6.8, 3.4, 5.0, .2))]; [rock(g, *q) for q in ((-5.6, -4.2, .8), (5.2, -4.6, .6), (-6.4, -3.5, .5))]; [cloud(g, *q) for q in ((-13, 50, 19, 5), (11, 58, 26, 6), (3, 60, 13, 4))]; [tree(g, x, 9 + abs(x) * .2, 3.2, '#5fae4e') for x in (-11, -8, 8.5, 11.5)]; g.add(tube([[-4.6, -3.6, -.2], [-4.3, -3.3, 2.5]], .28, 10, flat=.25), 'gloss', '#3fb6b8'); g.obj('house')
        s.w = Sheet(*sea)


class Beach(Shore):
    """The dream: low over the water towards an open house."""
    def build(s): s.coast(); s.me(); s.bags(); s.sofa = sofa().obj('sofa'); at(s.sofa, T(0, 1.0, .5)); at(lampstand().obj('lamp'), T(2.4, 1.6, .5)); level('glow:lamp:3', 2); s.birds = [Geo().add(tube(smooth([(-.6, 0, .12), (-.3, 0, .24), (0, 0, 0), (.3, 0, .24), (.6, 0, .12)], 4), .045, 6, flat=.5), 'vinyl', WHITE).obj('gull') for _ in range(4)]
    def frame(s, t, u):
        def f(X, Y): Z = s.level0 + swell(X * 1.25, Y * 1.25, s.t, .15) + .10 * np.exp(-((Y + 5.4 + .5 * math.sin(s.t * 1.6)) / .5) ** 2); return Z, seacol(X, Z - s.level0, np.clip(1.2 - np.abs(Y + 5.0 + .4 * math.sin(s.t * 1.6) + .2 * np.sin(X * 1.7)) * 2.4, 0, 1) + (Z - s.level0 > .31) * .8)
        s.w.frame(f); n = s.nod(.7); q = s.on(1.2, .6); s.p1.pose(-.25, -2.5, .5 + .10 * n, yaw=.05, squash=1 - .04 * n, L=mix(np.array([-.55, -.2, .5]), np.array([-.72, -.05, 1.32]), q), R_=mix(np.array([.55, -.2, .5]), np.array([.72, -.05, 1.32]), q), lid=.9 - .5 * q, low=.7 * q, brow=.7, mouth=(.6 * q, .9, 1), hp=-.15 * q); at(s.case, T(1.05, -2.6, 1.18) @ R('x', math.pi)); at(s.pot, T(1.7, -2.7, .5))
        for i, o in enumerate(s.birds): at(o, T(-5 + 2.6 * i + s.t * .8, 9 + i, 8.4 + .5 * i + .2 * math.sin(s.t * 5 + i)) @ R('z', .2) @ S(1, 1, 1 + .8 * math.sin(s.t * 8 + i * 2)))
        e = ease(u); s.cam((-2.6 + 2.3 * e, -16.5 + 4.2 * e, .75 + .8 * e), (0, 0, 2.95), 27, focus=(0, -2.5, 1.5), f=4)


class Room(Shore):
    """In the living room, with the sea behind us. wave(n) = (front y, crest, the level behind it, foam)."""
    def build(s):
        s.coast((-9, 9, -7.5, 2.36, 50, 38)); s.me(); s.bags(); s.sofa = sofa().obj('sofa'); s.l = lampstand().obj('lamp'); level('glow:lamp:3', 2.4); tb = Geo(); tb.add(lathe([(0, .52), (.48, .52), (.50, .46), (0, .46)], 24), 'wood', '#c98b4a'); [tb.add(tube([[.3 * math.cos(a), .3 * math.sin(a), .48], [.4 * math.cos(a), .4 * math.sin(a), 0]], .035, 7), 'wood', '#8a5a30') for a in (0, 2.1, 4.2)]; tb.add(lathe([(.09, .53), (.11, .80), (0, .79)], 16), 'gloss', '#ffd45a', T(-.15, 0, 0)); tb.add(tube([[-.15, 0, .7], [-.05, 0, 1.0]], .012, 6), 'vinyl', '#e0402a'); s.tb = tb.obj('table'); s.crab = crab().obj('crab'); lamp('POINT', (0, -2.2, 3.2), (0, 0, 0), '#ffe6c0', 240, .8); s.star = starfish().obj('star'); s.fin = fac(Geo(), (np.array([[-.5, 0, 0], [.5, 0, 0], [.38, 0, .72], [0, .15, 0]], float), np.array([[0, 1, 2, 2], [0, 2, 3, 3], [1, 3, 2, 2]])), 'flat', '#5a6a80').obj('fin'); w = Geo(); [w.add(tube(smooth([(x, 0, 0), (x + .08, -.03, -.25), (x - .05, .02, -.5), (x + .06, 0, -.8)], 4), .045, 6, flat=.3), 'vinyl', '#3a7a3a') for x in (-.2, 0, .16)]; s.weed = w.obj('weed'); dm = Geo().add(ball(.06, 7, 5), 'gloss', '#dffaff').mesh('drop'); s.spl = [put(dm) for _ in range(70)]; s.f2 = fish('#3fb6d8').obj('f2'); s.st()
    def st(s): s.star.hide_render = s.crab.hide_render = s.fin.hide_render = s.weed.hide_render = s.f2.hide_render = True
    def water(s, n, front, crest, lev):
        def f(X, Y):
            k = 1 / (1 + np.exp((Y - front) * 3.2)); hill = crest * np.exp(-((Y - front + .5) / .75) ** 2); Z = .40 + (lev + .02) * k + hill + swell(X * 1.3, Y * 1.3, s.t * 1.3, .11 * min(1, lev * 1.5 + crest)) * k * (1 if lev + crest > .15 else .3) - .55 * (1 - k); Z = np.where((Y < -3.4) & (Z < .2), -.15, Z); return Z, seacol(X, (Z - .9) * .35, np.clip(hill * 1.6 - .55, 0, 1) + np.clip(1.1 - np.abs(Y - front) * 2.2, 0, 1) * k * 1.4)
        s.w.frame(f)
        r = np.random.default_rng(2)             # spray off the crest
        for i, o in enumerate(s.spl): q = (s.t * 1.7 + i / 70) % 1; h = r.uniform(.6, 1.7); x = r.uniform(-3, 3); e = r.uniform(-.5, .3); o.hide_render = crest < .35 or front > 2.6; at(o, T(x, min(2.2, front + e + .6 * q), .5 + lev + crest * .7 + h * (1.6 * q - 2.0 * q * q)) @ S(1.5 - q))
    def furniture(s, y=1.0, z=.5, rot=0.0, tip=0.0): at(s.sofa, T(0, y, z) @ R('z', rot) @ R('y', tip)); return T(0, y, z) @ R('z', rot) @ R('y', tip)


class Living(Room):
    """Feet up. The tide lines on the wall are already there. On the last beat, a little water."""
    def frame(s, t, u):
        n = s.beats(); fr = mix(-8, -.4, ease((n - 3.4) / 1.6)); s.water(n, fr, .12 * (n > 3.2), .24); s.furniture(); at(s.tb, T(1.75, -.1, .5)); at(s.l, T(2.45, 1.7, .5)); at(s.case, T(-2.3, 1.7, 1.18) @ R('x', math.pi)); at(s.pot, T(-2.95, 1.6, .5)); see = ease((n - 4.2) / .4); k = s.nod(.35)
        s.p1.pose(0, .72, .62, yaw=0, tilt=.05, lean=.10, hr=.10 * math.sin(s.beat * math.pi) * (1 - see), hp=-.10 + .28 * see, L=(-.62, .10, 1.12), R_=(.62, .10, 1.12), lid=mix(.10, 1.0, see), low=.6 * (1 - see), brow=mix(.3, 1, see), mouth=(.10 + .25 * see, .9 - .5 * see, 1 - 1.4 * see), look=(0, -.8 * see)); seat(s.p1, -1.45 - .1 * k); e = ease(u); s.cam((1.0 - .8 * e, -7.2 + .7 * e, 2.35), (0, 0, 1.92), 25, focus=(0, .4, 1.5), f=2.6)


class Flood(Room):
    """The sea, in the living room."""
    def st(s): s.star.hide_render = s.weed.hide_render = True
    def frame(s, t, u):
        n = s.beats(); fr = mix(-3.6, 5.0, min(1, n / 1.5) ** .8); lev = 1.12 * ease((n + .15) / 1.0) * (1 - ease((n - 4.6) / 1.4) * .92); s.water(n, fr, 1.5 * math.exp(-max(0, n - .9) * 1.6), lev); up = max(0, lev - .22); w = s.t * 3.0; hit = ease((n - .35) / .4)
        M = s.furniture(1.0 - .55 * hit * (up > .1), .5 + up, .38 * math.sin(w * .45) * hit, .16 * math.sin(w) * hit * min(1, up * 1.5)); q = M @ np.array([0, -.28, .12, 1]); pan = 1 - ease((n - 4.7) / 1); s.p1.pose(q[0], q[1], q[2], yaw=.38 * math.sin(w * .45) * hit, tilt=-.16 * math.sin(w) * hit * min(1, up * 1.5), hr=.15 * math.sin(w + 1), L=mix(np.array([-.62, .10, 1.12]), np.array([-.70, -.15, 1.35 + .14 * math.sin(w * 2)]), hit), R_=mix(np.array([.62, .10, 1.12]), np.array([.70, -.15, 1.35 - .14 * math.sin(w * 2)]), hit), lid=1, brow=1, tilt_b=-1.1, mouth=(.35 + .4 * hit * pan, .30, -1.3), look=(.5 * math.sin(w * .8), .1)); seat(s.p1, -1.35 + .2 * math.sin(w * 2) * hit)
        at(s.tb, T(1.75 - .4 * hit, -.1 - 1.4 * ease(n / 4), .5 + max(0, lev - .4)) @ R('y', .5 * math.sin(w * .9) * hit) @ R('x', .3 * hit)); at(s.l, T(2.35, 1.5, .5 + max(0, lev - .5)) @ R('y', .28 * math.sin(w * .8 + 1) * hit)); at(s.crab, T(2.35, 1.42, .5 + max(0, lev - .5) + 2.16) @ R('y', .28 * math.sin(w * .8 + 1) * hit)); s.crab.hide_render = n < 1.4; x = mix(-4.5, 4.5, (n - 1.6) / 3.2); s.fin.hide_render = not 1.6 < n < 4.7; at(s.fin, T(x, -1.55, .40 + lev + .05 * math.sin(w))); at(s.case, T(-2.3 + .5 * hit, 1.3, 1.18 + up) @ R('x', math.pi) @ R('y', .4 * math.sin(w * .7))); at(s.pot, T(-2.95 + .3 * hit, .3, .5 + max(0, lev - .2)) @ R('y', .35 * math.sin(w * .8))); at(s.f2, T(-1.2, -.6, .42 + lev + max(0, .95 * math.sin(math.pi * (n - 2) / 1.0)) * (2 < n < 3)) @ R('y', 1.2 * math.cos(math.pi * (n - 2)))); s.f2.hide_render = not 2 < n < 3
        s.cam((.2 - .5 * math.sin(u * 2), -6.5, 2.45 + .12 * math.sin(w * .5)), (0, 0, 1.95), 25, focus=(0, .2, 1.8), f=3.2, roll=.05 * math.sin(w * .5) * hit, shake=1.6 * math.exp(-n / .4))


class Tide(Room):
    """Drained, decorated. And here it comes again."""
    def st(s): s.fin.hide_render = s.f2.hide_render = True
    def frame(s, t, u):
        n = s.beats(); fr = mix(-8, 0.6, ease((n - 2.3) / 1.5)); s.water(n, fr, .55 * (n > 2.1), .34); s.furniture(1.0, .5, .12, .06); see = ease((n - 2.6) / .4); s.p1.pose(0, .72, .62, yaw=.10, tilt=.06, hp=.12, L=(-.45, -.42, .52), R_=(.45, -.42, .52), lid=mix(.52, .14, see) * s.blink(.5), brow=-.35, tilt_b=.2, mouth=(0, .7, -.85), look=(0, -.1), hr=-.04); seat(s.p1, -1.3); at(s.star, s.p1.H @ T(.10, -.36, .56) @ R('x', .75)); at(s.weed, s.p1.H @ T(-.44, -.36, .40)); at(s.crab, T(1.42, .82, 1.32) @ R('z', -.35 + .3 * math.sin(s.beat * math.pi))); at(s.tb, T(1.9, -1.0, .98) @ R('y', 1.75)); at(s.l, T(2.45, 1.55, .5) @ R('y', .24)); at(s.case, T(-2.2, 1.2, .72) @ R('x', math.pi / 2)); at(s.pot, T(-2.4, -.4, .62) @ R('y', 1.4)); s.cam((.3, -4.7 + .35 * ease(u), 2.1), (.15, 0, 1.72), 25, focus=(0, .4, 1.6), f=2.4)


# ---- B: the lift -------------------------------------------------------------------------------------------------------------------
class Wood(Home):
    def forest(s, stops=MIST, sun='#ffe0a0', e=3.4, expo=.18, at_=(-6, -5, 6)):
        s.sky_ = bg(stops, expo, 1.0, .62); s.sun = lamp('SUN', at_, (0, 0, 0), sun, e, .04); s.fill = lamp('AREA', (4, -7, 5), (0, -1, 2), '#ffe9c8', 260, 4); grass('#7ab455', far='#8ab98a', flat=9); g = treehouse(Geo()); r = np.random.default_rng(9)
        for _ in range(70):
            a = r.uniform(-.2, math.pi + .2); d = r.uniform(8, 34); x, y = d * math.cos(a), d * math.sin(a) + 3
            if abs(x) < 3 and y < 9: continue
            pine(g, x, y, r.uniform(5, 11), ('#3f8a58', '#5a9f6a', '#74b088')[min(2, int(d / 12))])
        for _ in range(26): q = r.uniform(0, TAU); d = r.uniform(2.6, 6); fac(g, con(.03, 0, .5, 4), 'flat', '#5a9a3c', T(d * math.cos(q), d * math.sin(q) - 1, -.05), .2)
        for x, y, h in ((-2.9, -2.2, .5), (-2.55, -2.5, .34), (2.7, -1.7, .42)): g.add(tube([[x, y, 0], [x, y, h]], .07, 8), 'vinyl', WHITE); g.add(lathe(smooth([(h * .75, h), (h * .55, h * 1.45), (0, h * 1.7)], 4), 18), 'vinyl', '#e0402a', T(x, y, 0)); [g.add(ball(.06, 8, 6), 'vinyl', WHITE, T(x + .5 * h * math.cos(k), y + .5 * h * math.sin(k), h * 1.42)) for k in (3.6, 4.7, 5.6)]
        s.sg = Geo(); post(s.sg, -2.0, -2.0, 'ELEVATOR', w=2.2, h=.75, z=2.0, size=.37, yaw=.12); fac(s.sg, (np.array([[-.22, -.07, 0], [.22, -.07, 0], [0, -.07, .36]], float), np.array([[0, 1, 2, 2]])), 'flat', '#3f9a4b', T(-2.0, -2.0, 2.42) @ R('z', .12)); post(s.sg, -2.0, -2.03, '1 PERSON MAX', w=1.45, h=.26, z=1.42, size=.18, yaw=.12); g.obj('forest'); s.sign = s.sg.obj('sign'); level('glow:tree:3', 1.5)
    def ride(s, z, climb, turn=1.0, lid=.40, tear=0.0, nod=0.0): M = T(0, -1.62, z) @ S(1.10); s.sl.frame(M, climb, turn, lid, tear, nod); return M


class Tree(Wood):
    """Up the trunk to the best address in the wood."""
    def build(s): s.forest(); s.me(); s.bags(); b = beam('beam:sun', '#fff0b8', .5, 2.2, 26, 1.2); at(b, T(-9, 6, 19) @ frame_to((12, -8, -17))); level('beam:sun', .35); s.sl = Sloth(); s.fl = [Geo().add(ball(.035, 8, 6), 'glow:mote:4', '#fff2a0').obj('mote') for _ in range(26)]
    def frame(s, t, u):
        s.ride(-.42, 0, 0); s.p1.pose(1.5, -2.9, 0, yaw=2.6, hp=-.45, L=(-.5, -.2, .5), R_=(.5, -.2, .5)); at(s.case, T(2.4, -3.0, .72) @ R('x', math.pi)); at(s.pot, T(2.9, -3, 0))
        for i, o in enumerate(s.fl): a = i * 2.4; at(o, T(4.0 * math.cos(a + s.t * .15) , -3 + 1.6 * math.sin(a * 1.7 + s.t * .3), (i * .47 + s.t * .35) % 11))
        e = ease(min(1, u * 1.15)); s.cam((3.6 - 4.4 * e, -11.5 + 2.6 * e, 1.5 + 6.6 * e), (.2, -.4, 2.6 + 4.9 * e), 25, focus=(0, -2, 2 + 5 * e), f=3.5)


class Lift(Wood):
    """He rings. The lift turns round."""
    def build(s): s.forest(); s.me(); s.bags(); s.sl = Sloth(); b = Geo(); b.add(lathe(smooth([(.17, 0), (.15, .10), (0, .16)], 4), 20), 'gold', '#f0c060'); b.add(ball(.035, 8, 6), 'dark', '#17110f', T(0, 0, .17)); b.add(tube([[0, 0, 0], [0, 0, -1.2]], .05, 8), 'wood', '#8a5a30'); s.bell = b.obj('bell')
    def frame(s, t, u):
        n = s.beats(); turn = ease((n - 1.7) / 1.9); s.ride(-.42, 0, turn, .42 * (1 if n > 3.6 else .8), 0, .3 * math.sin(s.t * 1.5)); at(s.bell, T(1.08, -2.75, 1.2)); q = ease((n - .5) / .45) * (1 - ease((n - 1.3) / .4)); see = ease((n - 2.6) / .5)
        s.p1.pose(1.48, -2.35, 0, yaw=mix(-.55, -.15, see), hy=.45 * see, hp=-.12 * see, L=mix(np.array([-.5, -.25, .55]), np.array([-.42, -.42, .92 - .10 * (abs(n - 1.0) < .13)]), q), hl='point' if q > .4 else 'open', R_=(.60, -.10, .50), lid=mix(.75, 1, see) * s.blink(.1), brow=mix(.4, .9, see), tilt_b=-.3 * see, mouth=(.10 * see, .7 - .3 * see, .9 - 1.3 * see), look=(-.7 * see, .4 * see)); at(s.case, T(2.45, -2.5, .72) @ R('x', math.pi)); at(s.pot, T(2.2, -3.4, 0)); e = ease(u); s.cam((.9 - .5 * e, -8.1 + 1.0 * e, 1.25), (-.02, -1, 2.0), 26, focus=(.3, -2.2, 1.8), f=2.8)


class Climb(Wood):
    """Days. A snail goes by."""
    def build(s):
        s.forest(); s.me(beard('#5b3a22', .36, 1.0)); s.bags(); s.sl = Sloth(); g = Geo(); g.add((ball(1, 14, 8)[0] * [.13, .34, .09], ball(1, 14, 8)[1]), 'gloss', '#c9a878'); g.add(lathe(smooth([(0, .13), (.14, .11), (.20, 0), (.14, -.11), (0, -.13)], 4), 22), 'gloss', '#c8506a', T(0, .10, .22) @ R('y', math.pi / 2)); [g.add(tube([[x, -.28, .06], [x * 1.6, -.38, .26]], .014, 6), 'gloss', '#c9a878') for x in (-.05, .05)]; [g.add(ball(.03, 8, 6), 'dark', '#120b08', T(x * 1.6, -.38, .27)) for x in (-.05, .05)]; s.snail = g.obj('snail'); w = s.sky_.node_tree; s.ramp = next(q for q in w.nodes if q.type == 'VALTORGB'); s.mo = lamp('SUN', (4, -6, 7), (0, 0, 0), '#9ab8ff', 0, .05)
    def frame(s, t, u):
        s.sign.hide_render = type(s) is Climb; n = s.beats(); day = .5 + .5 * math.cos(TAU * n / 2.0); a, b = MIST, BLUE                    # one day = two beats: the light swells, it never flashes
        for e, (p, c), (_, d) in zip(s.ramp.color_ramp.elements, b, a): e.color = (*(np.array(rgb(c)) * (1 - day) + np.array(rgb(d)) * day), 1)
        s.sun.data.energy = 3.6 * day ** 1.5; s.mo.data.energy = 1.5 * (1 - day); s.fill.data.energy = 90 + 170 * day; ph = TAU * n / 2; L = np.array([-7 * math.cos(ph * .5 + .3), -6, 6.0]); at(s.sun, T(*L) @ frame_to(L)); z = .30 + .095 * n; M = s.ride(z, n / 3.5, 1.0, .38, (n * .5) % 1, .5 * math.sin(s.t * 2)); q = M @ np.array([0, -.80, .42, 1]); g = min(1, .12 + n / 5.5); s.p1.pose(q[0], q[1], q[2], scale=.92, L=(-.34, -.46, .66), R_=(.34, -.46, .66), hr=.10 * math.sin(s.t * 1.3), hp=.05 + .06 * math.sin(s.t * 2), lid=mix(.7, .36, u) * s.blink(.2), brow=mix(.2, -.4, u), mouth=(0, .5, mix(.2, -.8, u)), look=(.5 * math.sin(n), .1)); seat(s.p1); at(s.p1.jaw, s.p1.H @ T(0, 0, .12 * (1 - g)) @ S(.72 + .28 * g, .84 + .16 * g, .25 + 1.0 * g)); s.p1.jaw.hide_render = n < 1.0
        at(s.case, s.p1.B @ T(0, -.62, .50) @ S(.62) @ T(0, 0, -.1)); at(s.pot, M @ T(.66, -.62, .83) @ S(.8)); at(s.snail, T(1.06, -1.12, .9 + .52 * n) @ R('z', .75) @ R('x', -math.pi / 2 + .1) @ S(1.25)); s.cam((.45 * math.sin(u * 2 - 1), -7.4, 1.0 + .25 * u), (.08, -1, 2.62 + .55 * u), 35, focus=(0, -2.6, 2), f=2.6)


class Metre(Climb):
    """All that, and the sign is still next to them."""
    def frame(s, t, u): Climb.frame(s, t, u); n = s.beats(); s.sun.data.energy = 0; s.mo.data.energy = 2.0; s.fill.data.energy = 150; [setattr(e, 'color', (*rgb(c), 1)) for e, (p, c) in zip(s.ramp.color_ramp.elements, BLUE)]; M = s.ride(.62 + .01 * n, .2 + n / 9, 1.0, .36, (n * .33) % 1, .4 * math.sin(s.t * 2)); q = M @ np.array([0, -.80, .42, 1]); s.p1.pose(q[0], q[1], q[2], scale=.92, L=(-.34, -.46, .66), R_=(.34, -.46, .66), hp=-.30 * ease((n - .5) / .6), lid=.42, brow=.2, tilt_b=-.7, mouth=(0, .4, -.8), look=(0, .8)); seat(s.p1); at(s.p1.jaw, s.p1.H @ S(1, 1, 1.45)); s.p1.jaw.hide_render = False; at(s.case, s.p1.B @ T(0, -.62, .44) @ S(.62)); at(s.pot, M @ T(.66, -.62, .83) @ S(.8)); at(s.snail, T(.62, -1.95, 6.62) @ R('z', .6)); e = ease(min(1, n / 1.6)); s.cam((.3 + 1.0 * e, -7.2 - 5.4 * e, 1.6 - .5 * e), (.05, -.6, 2.4 + 2.9 * e), 25, focus=(0, -2, 2.4), f=4)


# ---- C: one bathroom --------------------------------------------------------------------------------------------------------------
class Mansion(Home):
    """Evening, every window lit, a drive with balls of hedge."""
    def build(s):
        bg(PURPLE, .22, 1.0, .75, 0); lamp('SUN', (-7, -6, 3.6), (0, 0, 0), '#ffab8a', 3.0, .04); lamp('AREA', (0, -13, 7), (0, -2, 3), '#c8a0ff', 700, 7); grass('#5f9a62', far='#5a6a98', flat=17); g = mansion(Geo()); bx(g, -1.3, 1.3, -30, -4.3, -.05, .06, 'flat', '#e8c8b8'); r = np.random.default_rng(2)
        for y in (-6.4, -9.0, -11.6): [(fac(g, blob(.72, 9, 7, .05), 'flat', '#3f7a58', T(sd * 2.6, y, .95)), g.add(rbox(.8, .8, .5, .05), 'stone', '#e8d4c4', T(sd * 2.6, y, .2))) for sd in (-1, 1)]
        for x in (-7.8, 7.8, -9.6, 9.6): pine(g, x, r.uniform(-2, 3), 6.5, '#3a6a68')
        [cloud(g, *q, '#ffb0a8') for q in ((-14, 46, 17, 4), (13, 52, 22, 5), (-2, 56, 28, 4))]
        for sd in (-1, 1): bx(g, sd * 3.6 - .4, sd * 3.6 + .4, -13.9, -13.1, 0, 3.0, 'stone', '#e8d4c4'); g.add(ball(.42, 14, 10), 'gold', '#f0c060', T(sd * 3.6, -13.5, 3.4))
        g.obj('mansion'); [level('glow:win%d:3' % i, 1.5) for i in (0, 1)]; s.me(); s.bags(); f = Geo(); [f.add(lathe(smooth([(0, z), (r_, z + .12), (r_ + .06, z + .25), (r_ - .1, z + .2), (0, z + .1)], 4), 30), 'stone', '#f0e0d4') for z, r_ in ((.0, 1.0), (.85, .55))]; f.add(tube([[0, 0, 0], [0, 0, 1.1]], .12, 10), 'stone', '#f0e0d4'); at(f.obj('fountain'), T(-4.6, -6.2, 0)); m = Geo().add(ball(.05, 8, 6), 'gloss', '#c8f0ff').mesh('d'); s.dr = [put(m) for _ in range(40)]
    def frame(s, t, u):
        n = s.nod(.7); q = s.on(1.0, .6); s.p1.pose(.1, -8.8 + .9 * ease(u), .08 * n, yaw=mix(3.0, .12, ease((s.beats() - 1.0) / .7)), squash=1 - .04 * n, L=mix(np.array([-.55, -.2, .5]), np.array([-.74, 0, 1.25]), q), R_=mix(np.array([.55, -.2, .5]), np.array([.74, 0, 1.25]), q), lid=.9, low=.4 * q, brow=.9, mouth=(.7 * q, .9, 1), step=(s.t * 1.6) % 1 + .001 if u < .4 else 0); at(s.case, T(1.35, -9.0, .72) @ R('x', math.pi)); at(s.pot, T(1.95, -9.1, .05))
        for i, o in enumerate(s.dr): k = (s.t * .9 + i / 40) % 1; a = i * 2.4; at(o, T(-4.6 + .62 * k * math.cos(a), -6.2 + .62 * k * math.sin(a), 1.1 + 1.5 * k - 2.3 * k * k) @ S(1.4))
        e = ease(u); s.cam((-2.0 + 1.7 * e, -20.5 + 4.6 * e, 1.5 + .7 * e), (0, 0, 3.75), 25, focus=(0, -7, 2), f=5)


class Hall(Home):
    """Running, knees together, past doors that are not it."""
    def build(s):
        bg([(-1, '#2a1428'), (1, '#2a1428')], .32, 1.0, 1.4); s.seg = 3.2; g = Geo(); L = s.seg; wl, tr = '#a83a56', '#f0c878'
        bx(g, -2.3, 2.3, 0, L, -.1, 0, 'wood', '#7a4a2a', .1); bx(g, -1.0, 1.0, 0, L, 0, .03, 'cloth', '#d8304a'); [bx(g, sd * 1.05 - .06, sd * 1.05 + .06, 0, L, 0, .035, 'gold', '#f0c060') for sd in (-1, 1)]; bx(g, -2.3, 2.3, 0, L, 4.4, 4.5, 'flat', '#f0dcc8', 0)
        for sd in (-1, 1):
            bx(g, sd * 2.35 - .05, sd * 2.35 + .05, 0, L, 0, 4.4, 'flat', wl, 0); bx(g, sd * 2.27 - .05, sd * 2.27 + .05, 0, L, 1.1, 1.2, 'flat', '#fff1dc', 0); bx(g, sd * 2.28 - .04, sd * 2.28 + .04, 0, L, 0, 1.1, 'flat', '#8a2a44', 0); bx(g, sd * 2.27 - .06, sd * 2.27 + .06, 0, L, 4.1, 4.4, 'flat', '#fff1dc', 0)
            bx(g, sd * 2.26 - .06, sd * 2.26 + .06, .35, 1.65, 0, 2.75, 'flat', '#fff1dc', 0); bx(g, sd * 2.22 - .06, sd * 2.22 + .06, .47, 1.53, 0, 2.62, 'wood', '#6a3a22'); [bx(g, sd * 2.17 - .03, sd * 2.17 + .03, .62, 1.38, z, z + h, 'wood', '#8a5030') for z, h in ((.25, .8), (1.3, 1.05))]; g.add(ball(.07, 10, 8), 'gold', '#f0c060', T(sd * 2.12, .58, 1.2))
            g.add(rbox(.08, .85, 1.15, .03), 'gold', '#f0c060', T(sd * 2.25, 2.45, 2.35)); g.add(rbox(.10, .68, .98, .01), 'flat', '#2f5a68', T(sd * 2.23, 2.45, 2.35)); g.add(ball(.17, 14, 10), 'flat', '#e8b890', T(sd * 2.17, 2.45, 2.58) @ S(.3, 1, 1.1)); g.add((ball(1, 14, 8)[0] * [.05, .25, .30], ball(1, 14, 8)[1]), 'flat', '#f2b632', T(sd * 2.17, 2.45, 2.12)); [g.add(tube([[sd * 2.14, 2.45 + a * .12, 1.98], [sd * 2.13, 2.45 - a * .10, 1.86]], .03, 6), 'flat', '#3a5a8c') for a in (-1, 1)]          # every ancestor: legs crossed
            g.add(rbox(.12, .10, .22, .03), 'gold', '#f0c060', T(sd * 2.22, 2.0, 2.2)); g.add(lathe([(.11, 0), (.17, .26)], 14), 'glow:hall:5', '#ffd890', T(sd * 2.08, 2.0, 2.28))
        me = g.mesh('hall'); s.n = 13; s.h = [put(me) for _ in range(s.n)]; s.li = [lamp('POINT', (0, 0, 3.6), (0, 0, 0), '#ffd8a8', 190, .4) for _ in range(4)]; s.sg = []
        for i, a in enumerate(('WC >', '< WC', 'WC ?')): q = Geo(); q.add(rbox(2.0, .12, .72, .05), 'vinyl', '#1f6f6a'); words(q, a, .60, WHITE, T(0, -.09, 0), 'flat', .04); [q.add(tube([[x, 0, .3], [x, 0, 1.2]], .025, 6), 'gold', '#f0c060') for x in (-.7, .7)]; s.sg.append(q.obj('sign'))
        s.me(); s.sw = [Geo().add(ball(.05, 8, 6), 'gloss', '#a8e4f8').obj('sweat') for _ in range(5)]; lamp('AREA', (0, -5, 3), (0, 0, 1.2), '#ffe6cc', 130, 2)
    def frame(s, t, u):
        d = s.t * 7.4; L = s.seg
        for i, o in enumerate(s.h): at(o, T(0, (i * L - d) % (s.n * L) - 7.5, 0))
        for i, l in enumerate(s.li): l.location = (0, (i * 2 * L - d) % (8 * L) - 4, 3.7)
        for i, o in enumerate(s.sg): at(o, T(0, (i * 8.4 + 4.5 - d) % 25.2 - 5.5, 2.80))
        a = s.t * 14.5; b = abs(math.sin(a)); s.p1.pose(.10 * math.sin(a * .5), 0, .10 * b, lean=.16, tilt=.08 * math.sin(a), squash=1 - .05 * b, L=(-.11, -.40, .40), R_=(.11, -.40, .42), hl='fist', hr_='fist', hp=-.18, hr=.12 * math.sin(a), hy=.35 * math.sin(s.t * 5), lid=1, brow=.8, tilt_b=-1, mouth=(.45 + .2 * b, 1, -.9), look=(math.sin(s.t * 5), 0))
        for i, l in enumerate(s.p1.legs): sd = (-1, 1)[i]; at(l, s.p1.W @ T(sd * .13, 0, .45 + .07 * max(0, math.sin(a + i * math.pi))) @ R('y', sd * .30) @ R('x', .75 * math.sin(a + i * math.pi)))       # knees together
        for i, o in enumerate(s.sw): k = (s.t * 2.2 + i / 5) % 1; q = s.p1.H @ np.array([(.45 + .35 * k) * (-1) ** i, .1 + .5 * k, .45 + .5 * k - .7 * k * k, 1]); at(o, T(*q[:3]) @ S(1 - .5 * k))
        s.cam((.5 * math.sin(u * 3), -4.9 + .5 * u, 1.35), (0, 0, 1.62), 24, focus=(0, -.4, 1.4), f=2.8, roll=.03 * math.sin(a * .5), shake=.5)


class Doors(Home):
    """A door a beat. None of them is it."""
    def build(s):
        bg([(-1, '#2a1428'), (1, '#2a1428')], .30, 1.0, 1.5); g = Geo(); tr = '#fff1dc'; s.xz = [(-2.2, 0), (2.2, 3.75), (2.2, 0), (-2.2, 3.75), (0, 0), (0, 3.75)]
        bx(g, -8, 8, -12, .0, -.1, 0, 'wood', '#7a4a2a', .1); bx(g, -8, 8, -1.35, 2.6, 7.3, 7.5, 'flat', tr); [g.add(rbox(1.2, .09, 2.68, .02), 'wood', '#6a3a22', T(x, .05, 8.85)) for x in (-2.2, 0, 2.2)]; bx(g, -8, 8, -3.3, -1.1, 0, .03, 'cloth', '#d8304a'); bx(g, -8, 8, -1.35, 2.6, 3.55, 3.75, 'flat', tr); bx(g, -8, 8, -1.32, -1.0, 3.75, 3.79, 'gold', '#f0c060'); [g.add(lathe(smooth([(.05, 3.75), (.09, 4.0), (.05, 4.3), (.06, 4.5)], 3), 10), 'vinyl', tr, T(x, -1.18, 0)) for x in np.arange(-4.6, 4.7, .42)]; bx(g, -8, 8, -1.28, -1.08, 4.48, 4.6, 'gold', '#f0c060'); bx(g, -8, 8, 2.5, 2.6, 0, 7.8, 'flat', '#3a1a30')
        for z in (0, 3.75, 7.5):
            for x0, x1 in ((-8, -2.85), (-1.55, -.65), (.65, 1.55), (2.85, 8)): bx(g, x0, x1, 0, .12, z, z + 3.6, 'flat', '#a83a56', 0); bx(g, x0, x1, -.04, .1, z, z + 1.0, 'flat', '#8a2a44', 0); bx(g, x0, x1, -.07, .1, z + 1.0, z + 1.1, 'flat', tr, 0)
            [bx(g, x - .65, x + .65, 0, .12, z + 2.75, z + 3.6, 'flat', '#a83a56', 0) for x in (-2.2, 0, 2.2)]; [[bx(g, x + sd * .66 - .07, x + sd * .66 + .07, -.08, .14, z, z + 2.82, 'flat', tr, 0) for sd in (-1, 1)] for x in (-2.2, 0, 2.2)]; [bx(g, x - .73, x + .73, -.08, .14, z + 2.72, z + 2.88, 'flat', tr, 0) for x in (-2.2, 0, 2.2)]; [(g.add(rbox(.12, .1, .2, .03), 'gold', '#f0c060', T(x, -.06, z + 2.0)), g.add(lathe([(.10, 0), (.16, .24)], 14), 'glow:hall:5', '#ffd890', T(x, -.18, z + 2.08))) for x in (-1.1, 1.1)]
        x, z = s.xz[0]; [bx(g, x - .62 + .42 * i + .2 * (k % 2) - .2, x - .24 + .42 * i + .2 * (k % 2) - .2, .55, .7, z + .23 * k, z + .23 * k + .20, 'flat', '#c8603f', .1) for i in range(4) for k in range(12)]                          # bricks
        x, z = s.xz[2]; [bx(g, x - w, x + w, .5 + .2 * i, .6 + .2 * i, z, z + h, 'wood', c) for i, (w, h, c) in enumerate(((.62, 2.7, '#8a5030'),))]; bx(g, x - .26, x + .26, .42, .52, z, z + 1.05, 'flat', tr); bx(g, x - .20, x + .20, .39, .45, z, z + .98, 'wood', '#5a2f1c'); g.add(ball(.04, 8, 6), 'gold', '#f0c060', T(x + .13, .36, z + .5))      # a smaller door
        x, z = s.xz[3]; bx(g, x - .62, x + .62, 1.0, 1.1, z, z + 2.7, 'flat', '#5a4a6a'); [g.add(tube([[x + d, .8, z], [x + d * 1.2, .7, z + 1.7]], .03, 6), 'wood', '#d8a566') for d in (-.3, .05, .35)]; [g.add(spikes(np.tile([x + d * 1.2, .7, z + 1.7], (50, 1)), RNG.normal(0, .35, (50, 3)) + [0, 0, .8], .4, .02), 'hair', c) for d, c in ((-.3, '#e8e0d0'), (.05, '#e8c060'), (.35, '#e8e0d0'))]      # mops
        g.obj('gallery'); d = Geo(); d.add(rbox(1.2, .09, 2.68, .02), 'wood', '#6a3a22', T(.6, 0, 1.35)); [d.add(rbox(.8, .12, h, .02), 'wood', '#8a5030', T(.6, 0, zc)) for zc, h in ((.65, .8), (1.85, 1.1))]; d.add(ball(.08, 10, 8), 'gold', '#f0c060', T(1.05, -.1, 1.25)); me = d.mesh('door'); s.do = [put(me) for _ in s.xz]; s.go = bird().obj('goose'); s.me(); [lamp('POINT', (x, -2.6, z), (0, 0, 0), '#ffd8a8', 170, .5) for x in (-2, 2) for z in (2.9, 6.6)]; lamp('AREA', (0, -8, 5), (0, 0, 3.5), '#ffe0d0', 420, 4)
    def frame(s, t, u):
        n = s.beats(); i = min(3, int(n)); q = n - i
        for j, (o, (x, z)) in enumerate(zip(s.do, s.xz)): k = back(q / .22, 1.2) * (1 - (ease((q - .82) / .18) if i < 3 else 0)) if j == i else 0; at(o, T(x - .6, .02, z) @ R('z', -2.0 * k))
        x, z = s.xz[i]; at(s.go, T(2.2, .75, 3.75 + .10 * math.sin(s.t * 9)) @ R('z', -.15) @ S(1.15)); out = ease(q / .3); a = s.t * 15; s.p1.pose(x + .78, -.72 if z else -1.0, z + .10 * abs(math.sin(a)), yaw=mix(-.4, -.2, out), hy=-.5 * out, tilt=.06 * math.sin(a), L=(-.12, -.40, .40), R_=(.12, -.40, .42), hl='fist', hr_='fist', lid=1, brow=.9, tilt_b=-.9, mouth=(.55 if q > .3 else .2, .9, -.9 if q > .3 else .3), step=(s.t * 3) % 1 + .001, look=(-.8, 0)); s.cam((.4 - .8 * u, -10.0 + .5 * u, 3.5), (0, 0, 3.5), 27, focus=(x, -.5, z + 1.2), f=5, shake=.9 * math.exp(-q / .1))


class Maze(Home):
    """No roof, no map: four hundred rooms, and it is that one, in the corner."""
    def build(s):
        bg([(-1, '#3a2458'), (1, '#6a4a98')], -.05, 1.0, .8); lamp('SUN', (-9, -6, 14), (0, 0, 0), '#ffe0c8', 2.6, .05); g, s.room, _ = maze(20, 2.0, 1.3); tx, ty = s.room(7, 6); fac(g, con(.75, 0, 1.0, 4), 'flat', '#f2683c', T(tx, ty, 0)); g.add(ball(.16, 8, 6), 'glow:camp:6', '#ff9a3a', T(tx + .55, ty - .6, .12)); g.add(tube([[tx - .9, ty + .75, .9], [tx + .9, ty + .75, .9]], .02, 5), 'flat', WHITE); [bx(g, tx - .7 + .5 * i, tx - .4 + .5 * i, ty + .74, ty + .77, .5, .9, 'flat', c) for i, c in enumerate(('#c8402a', '#3fb6b8', '#f2b632'))]; g.obj('maze')          # somebody has been in there for a while
        s.goal = s.room(18, 18); w = Geo().merge(toilet('#ffd45a', 'gold'), S(1.25)); w.add(lathe([(0, .02), (.9, .02)], 24), 'glow:wc:3', '#fff0a0'); at(w.obj('wc'), T(*s.goal, 0)); level('glow:wc:3', 4); b = beam('beam:wc', '#ffe88a', .85, .95, 16, .7); at(b, T(*s.goal, 0)); level('beam:wc', 1.4); lamp('POINT', (*s.goal, 2.2), (0, 0, 0), '#ffe08a', 420, .4); s.me(); land(-120, 120, -120, 120, 14, lambda X, Y: (0 * X - .3, shade('#2f5a48', X, .06))); s.pin = Geo().add(rbox(3.0, .2, 1.3, .1), 'vinyl', '#f2683c', T(0, 0, 1.9)).add(con(0.001, .5, .9, 12), 'vinyl', '#f2683c', T(0, 0, .45)); words(s.pin, 'YOU', 1.05, WHITE, T(0, -.16, 1.9), 'vinyl', .08); s.pin = s.pin.obj('pin'); q = Geo(); q.add(rbox(2.6, .2, 1.3, .1), 'vinyl', '#1f6f6a', T(0, 0, 1.6)); words(q, 'WC', 1.1, WHITE, T(0, -.16, 1.6), 'vinyl', .08); s.wcs = q.obj('wcs')
    def frame(s, t, u):
        x, y = s.room(9, 5); a = s.t * 5; n = s.beats(); s.p1.pose(x + .30 * math.cos(a), y + .30 * math.sin(a), .08 * abs(math.sin(a * 2)), yaw=a + math.pi, L=(-.12, -.40, .42), R_=(.12, -.40, .42), hp=-.5, lid=1, brow=.9, tilt_b=-.9, mouth=(.5, .9, -.9), step=(s.t * 3) % 1 + .001, scale=.72); e = ease((n - .5) / 4.2); s.p1.show(True); eye = mix(np.array([x + .3, y - 4.2, 6.6]), np.array([0, -20, 61.0]), e ** 1.25); s.cam(eye, mix(np.array([x, y, .7]), np.array([0, -2.0, 0]), ease(e * 1.4)), 27, f=5.6, focus=(x, y, 1)); g = ease((e - .25) / .5); at(s.pin, T(x, y - .2, 1.9 + .5 * abs(math.sin(s.beat * math.pi))) @ R('x', -.9) @ S(max(.001, 1.0 + 2.4 * e) * max(.001, g))); at(s.wcs, T(s.goal[0] - 1.6, s.goal[1] + .4, 1.8) @ R('x', -.9) @ S(max(.001, 3.2 * g * (1 + .08 * s.nod()))))


# ---- D: the band downstairs ---------------------------------------------------------------------------------------------------------
class Night(Home):
    def sky(s): bg(BLUE, .30, 1.0, .85, 1.6); lamp('SUN', (6, -7, 8), (0, 0, 0), '#8fa8ff', 1.5, .05)
    def street(s, front=True, floor=True):
        s.sky(); g = city(Geo(), front, floor)
        for x, w, h, c, sd in ((-6.2, 5.4, 7.0, '#4a4a88', 1), (6.3, 5.6, 10.5, '#3a4a80', 2), (-9.5, 6, 13, '#2f3a70', 5), (1.5, 7, 15, '#2f3870', 6), (9, 6, 17, '#2a3468', 7)): neighbour(g, x, -2.0 if sd < 3 else 9, w, h, col=c, seed=sd)
        bx(g, -30, 30, -4.4, 3, -.2, 0, 'flat', '#6a6a98', 0); bx(g, -30, 30, -30, -4.4, -.35, -.18, 'flat', '#3a3f68', 0); [bx(g, x, x + 1.6, -9.2, -9.0, -.18, -.16, 'flat', '#f0e0a0', 0) for x in np.arange(-14, 14, 3.2)]; g.add(ball(1.5, 26, 18), 'glow:bigmoon:2', '#fff2c8', T(-7, 40, 24)); g.obj('street'); level('glow:near:2', 1.0)
    def band(s, deep=True):
        g = Geo(); deep and bx(g, -3.4, 3.4, -9, -2.35, .0, .30, 'wood', '#6a3a4a', .1); [bx(g, -3.4 + .5 * i, -3.38 + .5 * i, -9, -2.3, .30, .305, 'flat', '#4a2438') for i in range(14 * deep)]; s.sp = Speakers(); [s.sp.add(M, r) for M, r in downstairs(g)]; g.obj('cellar'); s.r, s.b2 = red(), blue(); s.r.wear(guitar(), 'body', T(-.02, -.50, .62) @ R('y', -.42) @ S(.92)); [s.b2.hold(q, stick(), R('x', .5)) for q in 'LR']; s.kit = drums().obj('kit'); s.pl = [lamp('POINT', (x, -1.0, 3.2), (0, 0, 0), c, 200, .3) for x, c in ((-2.1, '#ff4a9a'), (2.1, '#4aa8ff'))]; s.front = lamp('AREA', (0, -6, 3.0), (0, 0, 1.6), '#ffe0c8', 260, 3); s.bm = Beams([(-2.6, 2.0, 4.0), (2.6, 2.0, 4.0)], ['#ff8ac0', '#8ad0ff'], 9, 1.3)
    def play(s, on=1.0):
        n = s.nod() * on; b = s.beat; a = b * TAU; sw = math.sin(b * math.pi) * on; at(s.kit, T(1.15, .0, .33) @ S(.92)); s.sp.frame(s.k * on); level('glow:party:5', 1.5 + 7 * s.k * on)
        for i, l in enumerate(s.pl): l.data.energy = (130 + 420 * s.k) * (.25 + .75 * on)
        for i, (o, q, j, m) in enumerate(s.bm.p): an = .45 * math.sin(b * math.pi / 4 + i * 1.7) + (.35 if i == 0 else -.35); level(m, on * (.25 + .5 * s.k)); at(o, T(*q) @ R('x', math.pi - .35) @ R('y', -an))
        s.r.pose(-1.35, -.75, .34 + .14 * n, yaw=.12, tilt=-.10 * sw, hr=.16 * sw, squash=1 - .06 * n, L=(-.12 + .05 * math.sin(a), -.60, .60 + .12 * math.sin(a)), R_=(.62, -.56, .98), hl='fist', hr_='fist', lid=.62, low=.6, brow=.6, mouth=(.45 + .4 * n, .95, 1), step=0)
        s.b2.pose(1.15, .72, .78 + .06 * n, hr=.14 * sw, squash=1 - .06 * n, L=(-.52, -.48, 1.0 + .32 * max(0, math.sin(a))), R_=(.52, -.48, 1.0 + .32 * max(0, -math.sin(a))), hl='fist', hr_='fist', lid=.7, low=.5, brow=.8, mouth=(.5 + .3 * n, .9, 1))
    def cosy(s, carpet=True): upstairs(Geo(), carpet).obj('up'); level('glow:moon:4', 3)


class Flat(Night):
    """One warm window. The one under it is another colour, and it moves."""
    def build(s): s.street(); s.me(); level('glow:home:3', 1.5); lamp('POINT', (0, -4.5, 6), (0, 0, 0), '#ffc880', 260, .6); s.cat = Geo().add((ball(1, 14, 10)[0] * [.2, .3, .22], ball(1, 14, 10)[1]), 'dark', '#1c1a22', T(0, 0, .22)).add(ball(.15, 12, 8), 'dark', '#1c1a22', T(-.02, -.22, .48)).add(tube(smooth([(.1, .25, .1), (.4, .2, .0), (.45, .1, -.4)], 4), .04, 6), 'dark', '#1c1a22').add(con(.05, 0, .12, 4), 'dark', '#1c1a22', T(-.1, -.2, .58)).add(con(.05, 0, .12, 4), 'dark', '#1c1a22', T(.07, -.2, .58)).obj('cat'); s.sg = Geo(); post(s.sg, 0, 0, 'TO LET', w=1.9, h=.75, z=1.5, size=.52); at(s.sg.obj('let'), T(-2.3, -4.0, 0)); s.bags(); s.gl = lamp('POINT', (-1.5, -3.6, 1.6), (0, 0, 0), '#c050ff', 0, .4)
    def frame(s, t, u):
        n = s.nod(); level('glow:below:2', .7 + 2.0 * n); s.gl.data.energy = 25 + 110 * n; at(s.cat, T(2.5, -2.6, 8.85) @ R('z', .5 * math.sin(s.t))); s.p1.pose(.55, -4.2, .30 * 0, yaw=mix(2.9, .15, ease((s.beats() - 1.2) / .7)), L=(-.55, -.2, .55), R_=(.45, -.45, 1.2), hr_='point', lid=.9 * s.blink(), brow=.8, mouth=(.4, .9, 1), hp=-.1); at(s.case, T(1.7, -4.2, .72) @ R('x', math.pi)); at(s.pot, T(2.35, -4.3, 0)); e = ease(u); s.cam((-1.6 + 1.5 * e, -18.5 + 5.6 * e, 1.5 + 1.8 * e), (0, 0, 4.6 + .3 * e), 25, focus=(0, -3, 4), f=4.5)


class Cosy(Night):
    """Tea, a lamp, a moon. Something hums in the floor."""
    def build(s):
        s.sky(); city(g := Geo(), False, False); s.cosy(); g.obj('shell'); f = Geo(); s.gap = Geo(); [bx(f, -3.0 + .5 * i + .012, -2.5 + .5 * i - .012, -6.6, 2.4, 4.05, 4.3, 'wood', '#b87a48', .14) for i in range(12)]; f.obj('floor'); [bx(s.gap, -2.52 + .5 * i, -2.48 + .5 * i, -6.6, 2.3, 4.302, 4.315, 'glow:gap:3', '#ff6ac0' if i % 2 else '#6ac8ff') for i in range(11)]; s.gapo = s.gap.obj('gap'); level('glow:gap:3', 0); s.me(); s.ch = armchair().obj('chair'); s.l = lampstand().obj('lamp'); level('glow:lamp:3', 3.2); s.cupo = cup(); s.p1.hold('R', s.cupo, T(.02, -.14, .10)); lamp('POINT', (-1.8, -.6, 6.3), (0, 0, 0), '#ffc880', 190, .4); lamp('AREA', (1.5, -6, 7), (0, 0, 5.2), '#ffd8b0', 190, 3); s.bot = lamp('AREA', (0, -.8, 4.36), (0, -.8, 9), '#ff6ac0', 0, 3); s.pic = Geo().add(rbox(.8, .06, .8, .02), 'wood', '#8a5a30').add(rbox(.66, .08, .66, .01), 'flat', '#f2b632').add((ball(1, 14, 10)[0] * [.2, .06, .2], ball(1, 14, 10)[1]), 'flat', '#e0402a').obj('pic'); s.bags(); s.st = Dust(5, '#fff4e4', .10)
    def frame(s, t, u):
        n = s.beats(); k = s.nod(); g = ease((n - 2.0) / 4.5); see = ease((n - 3.0) / .5); jump = k * (.25 + 1.0 * g); level('glow:gap:3', 6 * max(0, g - .25) * (.35 + .65 * k)); s.bot.data.energy = 150 * max(0, g - .35) * (.3 + .7 * k); at(s.ch, T(0, .35, 4.33 + .10 * jump)); at(s.l, T(-1.75, .9, 4.32) @ R('y', .05 * math.sin(s.beat * math.pi) * (.4 + 2 * g))); at(s.pic, T(-2.0, 2.33, 6.4) @ R('y', .25 * g + .06 * math.sin(s.beat * math.pi) * g)); at(s.case, T(1.35, 1.5, 5.0) @ R('x', math.pi)); at(s.pot, T(1.6, -.4, 4.33 + .07 * jump))
        s.p1.pose(0, .08, 4.43 + .16 * jump, hr=.05 * math.sin(s.t), hp=mix(-.08, .30, see), L=(-.58, -.35, .72), R_=mix(np.array([.30, -.58, .98]), np.array([.44, -.58, .86 + .05 * jump]), see), hr_='fist', lid=mix(.18, .95, see) * (1 if see > .1 else 1), low=.6 * (1 - see), brow=mix(.3, mix(.9, -.2, g), see), tilt_b=.5 * g * see, mouth=(.05 + .25 * see * (n > 5.5), .8 - .3 * see, 1 - 1.6 * see), look=(.0, -.9 * see)); seat(s.p1); s.st.frame([(.42 + .06 * math.sin(s.t * 2 + i), -.75, 5.6 + ((s.t * .35 + i / 5) % 1) * .8, .10 + .10 * ((s.t * .35 + i / 5) % 1)) for i in range(5)]); e = ease(u); s.cam((.9 - .8 * e, -6.6 + 1.0 * e, 6.0), (0, 0, 5.52 - .12 * e), 25, focus=(0, -.2, 5.5), f=2.4, shake=1.2 * k * g)


class Drop(Night):
    """The floor goes. So does the chair."""
    def build(s): s.sky(); city(g := Geo(), False, False); s.cosy(False); s.rg = rug(Geo()).obj('rug'); g.obj('shell'); f = [bx(Geo(), -.24, .24, -4.5, 4.5, -.125, .125, 'wood', '#b87a48', .14).mesh('plank') for _ in range(3)]; s.pk = [put(f[i % 3]) for i in range(12)]; s.band(); s.me(); s.ch = armchair().obj('chair'); s.cupo = cup().obj('cup'); s.conf = Confetti(240, ((-3, 3), (-2.2, 2), (.3, 8)), ('#ff5a8a', '#ffd45a', '#5ad0ff', '#fff4e4'), size=.06); lamp('POINT', (-1.8, -.6, 6.3), (0, 0, 0), '#ffc880', 120, .4); s.dust = Dust(16, '#e8c8a0', .045)
    def frame(s, t, u):
        d = s.t - s.p['drop']; n = s.beats(); s.play(); r = np.random.default_rng(3); fall = max(0, d - .06); s.conf.frame(s.t)
        for i, o in enumerate(s.pk): a, b, c = r.uniform(-1, 1, 3); v = max(0, fall - .012 * abs(i - 5.5)); z = 4.17 - 15 * v * v; at(o, T(-2.75 + .5 * i + a * v * .6, -2.1 + b * v * .5, z) @ R('y', 1.6 * a * v) @ R('x', (.5 + .3 * b) * v)); o.hide_render = z < -3
        at(s.rg, T(0, 0, -15 * max(0, fall - .03) ** 2) @ T(0, 0, 4.3) @ R('x', .5 * fall) @ T(0, 0, -4.3))
        z = max(2.05, 4.33 + 1.1 * min(d, .22) - 7.5 * max(0, d - .16) ** 2); land_ = z <= 2.051; j = abs(math.sin(math.pi * (s.beat % 1))) * .42 if land_ else 0; q = z + j; at(s.ch, T(0, 1.35 if land_ else mix(.35, 1.35, ease(d / .6)), q) @ R('y', .10 * math.sin(s.t * 9) * (1 if not land_ else .4))); y = (1.35 if land_ else mix(.35, 1.35, ease(d / .6))) - .27; s.p1.pose(0, y, q + .10 + j * .4, L=(-.70, -.1, 1.38), R_=(.70, -.1, 1.38), lid=1, brow=1, tilt_b=-1.1, mouth=(.80, .25, -1.3), hr=.12 * math.sin(s.t * 11)); seat(s.p1, -1.2); at(s.cupo, T(.9 + .3 * d, -.6, max(.5, 5.4 + 2.2 * d - 5 * d * d)) @ R('y', 5 * d)); s.dust.frame([((i - 7.5) * .36, -.6 + (i % 4) * .4, 3.9 - 1.5 * d + (i % 3) * .3, .35 + .5 * d) for i in range(16)] if d < 1.1 else [])
        e = ease((d - .04) / .62); s.cam((.1 + .3 * e, -5.7 - 1.35 * e, 5.9 - 3.7 * e), (0, 0, 5.4 - 3.15 * e), 25, focus=(0, .0, 5.4 - 3.4 * e), f=3, shake=1.2 * math.exp(-d / .18) + .4 * s.k)


class Band(Night):
    """Every night: two people having the best time, and one who is not."""
    def build(s): s.sky(); city(g := Geo(), False, True); g.obj('shell'); s.band(); s.me(); s.ch = armchair().obj('chair'); s.conf = Confetti(300, ((-3, 3), (-3, 2), (.3, 4.2)), ('#ff5a8a', '#ffd45a', '#5ad0ff', '#fff4e4'), size=.06); s.p1.hold('R', cup(), T(.02, -.14, .10))
    def frame(s, t, u): s.play(); s.conf.frame(s.t); j = abs(math.sin(math.pi * (s.beat % 1))) * .30; at(s.ch, T(0, 1.35, 1.66 + j) @ S(.92)); s.p1.pose(0, 1.10, 1.74 + j * 1.35, scale=.92, L=(-.45, -.42, .56), R_=(.34, -.58, .88), hr_='fist', lid=.48 * s.blink(.4), brow=-.45, tilt_b=.55, mouth=(0, .7, -.95), look=(0, 0), hr=.05 * math.sin(s.beat * math.pi)); seat(s.p1, -1.3); e = ease(u); s.cam((1.1 - 2.0 * e, -6.0 + .3 * e, 1.15 + .3 * e), (.0, 0, 2.02), 25, focus=(0, -.2, 1.8), f=3, roll=.05 * math.sin(s.beat * math.pi / 2), shake=.8 * s.k)


class Every(Night):
    """The doll's house: them downstairs, the bed upstairs, one bounce a kick."""
    def build(s): s.street(False, True); s.cosy(); s.band(False); s.me(); s.bed = bed().obj('bed'); s.pw = [Geo().add(rbox(.24, .55, .62, .11), 'cloth', '#ffffff').obj('pillow') for _ in (0, 1)]; lamp('POINT', (-1.2, -1.6, 6.9), (0, 0, 0), '#8fa8ff', 200, .5); lamp('AREA', (0, -8, 7), (0, 0, 5.6), '#c8d0ff', 240, 3)
    def frame(s, t, u): s.play(); s.fr = 0; b = s.beat; j = abs(math.sin(math.pi * (b % 1))); at(s.bed, T(.45, -.5, 4.32 + .42 * j) @ R('z', 1.0) @ R('y', .07 * math.sin(b * math.pi))); s.p1.pose(.2, -.75, 4.62 + .85 * j, yaw=.05, tilt=.10 * math.sin(b * math.pi), L=(-.66, -.12, 1.46), R_=(.66, -.12, 1.46), hl='fist', hr_='fist', lid=mix(.2, 1, j), brow=-.4, tilt_b=1, mouth=(.12 + .5 * j, .9, -1)); seat(s.p1, -1.45); [at(o, s.p1.H @ T(sd * .74, 0, .02) @ R('y', sd * .12)) for o, sd in zip(s.pw, (-1, 1))]; e = ease(u); s.cam((-1.4 + 1.6 * e, -14.2 - .9 * e, 4.3), (0, 0, 4.2), 25, focus=(0, -.6, 4.2), f=4.5, shake=.5 * s.k)


SHOTS = {k: [(c, 1.0)] for k, c in dict(hook=Above, a1=Beach, a2=Living, a3=Flood, a4=Tide, b1=Tree, b2=Lift, b3=Climb, b4=Metre, c1=Mansion, c2=Hall, c3=Doors, c4=Maze, d1=Flat, d2=Cosy, d3=Drop, d4=Band, d5=Every, after=After, lot=Lot).items()}
