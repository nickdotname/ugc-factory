"""The Trojan horse is a speaker: ten set-ups. Times that make a sound are in cues.py (sounds_troy)."""
from stage import *


def troy_front(g, gate=(-1.9, 1.9), y=9.0, roofs=True):
    """The city from outside: wall, two gate towers, doors, roofs behind."""
    wall(g, -17, gate[0] - 1.6, 6.8, y=y); wall(g, gate[1] + 1.6, 19, 6.8, y=y); tower(g, gate[0] - 1.7, y - .2, 1.6, 9.4, band=RUST, roof=RUST); tower(g, gate[1] + 1.7, y - .2, 1.6, 9.4, band=RUST, roof=RUST); g.add(rbox(gate[1] - gate[0] + .6, 1.1, 1.5, .08), 'stone', STONE[1], T(0, y, 6.1)); doors(g, 0, y - .1)
    if roofs:
        for i, (x, yy, h) in enumerate(((-9, 17, 6.5), (-5.2, 19, 8.2), (7.2, 18, 7.2), (11.5, 17, 6.4), (0.5, 24, 10.5))): house(g, x, yy, 3.6, 3, h, yaw=.1 * (i - 2))
        for x in (-2.2, -.7, .8, 2.3): column(g, x + .5, 21, 13.2, .4)
        g.add(rbox(5.6, 2, .7, .08), 'stone', '#efe3cc', T(.55, 21, 13.4))


def doors(g, x, y, w=3.8, h=5.4):
    for sd in (-1, 1):
        for i in range(4): g.add(rbox(w / 8 * .95, .30, h, .05), 'wood', '#7d4a22', T(x + sd * (w / 16 + i * w / 8), y, h / 2) @ R('y', math.pi) , jitter=.2)
        for z in (.7, 2.7, 4.7): g.add(rbox(w / 2 * .96, .14, .32, .05), 'bronze', BRONZE, T(x + sd * w / 4, y - .19, z)); [g.add(ball(.075, 12, 8), 'gold', GOLD, T(x + sd * (.22 + i * .42), y - .27, z)) for i in range(4)]
        t = np.linspace(0, TAU, 30); g.add(tube(np.stack([x + sd * .32 + .17 * np.cos(t), y - .38 + 0 * t, 2.15 + .17 * np.sin(t)], 1), .035, 8, cap=False), 'gold', GOLD)


class Knock(Shot):
    """Ten years at a shut door: a knock a beat, and his beard keeps the time."""
    def build(s):
        sky(DAWN, 1.0, light=.55); s.sun = lamp('SUN', (-5, -5, 4), (0, 0, 1), '#ffd9a0', 4.2, .04); lamp('AREA', (4, -6, 4), (0, 0, 2), '#79c4d6', 260, 4); ground(); g = Geo(); wall(g, -9, -2.1, 8, y=1.0, crenel=False); wall(g, 2.1, 9, 8, y=1.0, crenel=False); doors(g, 0, 1.0, 4.2, 6.0); g.add(rbox(5, 1.2, 1.1, .08), 'stone', STONE[1], T(0, 1, 6.6))
        g.add(rbox(1.16, .16, .62, .05), 'bronze', BRONZE, T(.62, .72, 2.92)); g.add(rbox(.98, .10, .46, .03), 'dark', '#0c0705', T(.62, .655, 2.92)); g.obj('gate'); s.shut = Geo().add(rbox(.96, .07, .44, .03), 'wood', '#5d3517').obj('slot'); s.cap = captain(); em = Geo().add(ball(1, 24, 16), 'eye:#4a2c14').mesh(); s.ey = [Eye(em, lids(1, rgb(SK['tan']), '#1a0f0a')) for _ in range(2)]
        sp = Geo(); sp.add(tube([[0, 0, -1.1], [0, 0, 1.5]], .035, 10), 'wood', '#a9682f'); sp.add(lathe(smooth([(.03, 1.45), (.10, 1.60), (.0, 2.0)], 4), 14, .4), 'bronze', BRONZE); sp.add(ball(.07, 12, 8), 'bronze', BRONZE, T(0, 0, -1.12)); s.spear = sp.obj('spear'); s.beats = cues.beats_in(s.p, s.b); m = Geo().add(rbox(.045, .03, .42, .012), 'vinyl', '#f3e6c8').mesh('mark'); s.marks = [put(m) for _ in range(40)]; s.other = greek('brown', bearded=True); s.dust = Dust(8, '#a8703c', .16)
    def frame(s, t, u):
        n = sum(b <= s.t + .001 for b in s.beats); last = max([b for b in s.beats if b <= s.t + .001], default=s.a); nxt = min([b for b in s.beats if b > s.t + .001], default=s.z + 1); hit = math.exp(-(s.t - last) / .07); wind = ease(1 - (nxt - s.t) / .30) if nxt - s.t < .30 else 0; a = -1.9 + 3.6 * u; at(s.sun, T(8 * math.sin(a), -5, 5) @ frame_to((8 * math.sin(a), -5, 5)))
        yr = n / max(1, len(s.beats)); hand = mix(np.array([.70, -.20, 1.10]), np.array([.40, .10, 1.22]), wind) + np.array([.10, .10, 0]) * hit; tired = yr
        s.cap.pose(-.86, -.55, yaw=.62 + .1 * hit, lean=.05 + .16 * tired, tilt=.10 * hit - .06 * wind, squash=1 - .04 * hit, hy=-.42 + .2 * hit, hp=.05 + .14 * tired, L=(-.45, -.28, .52), R_=hand, hr_='fist', hl='open', look=(.25, .2 - .3 * tired), lid=mix(.8, .34, tired) * s.blink(.1), brow=mix(.6, -.3, tired), tilt_b=mix(.3, -.9, tired), slant=0, mouth=(.10 + .25 * hit, .35, -.3 - .5 * tired), t=s.t, blow=.1); at(s.cap.jaw, s.cap.H @ T(0, -.02 * yr, -.075 * .1) @ T(0, 0, -.3) @ S(1 + .12 * yr, 1 + .1 * yr, 1 + 2.5 * yr) @ T(0, 0, .3))
        H = s.cap.B @ T(*s.cap.reach(1, hand)[2]); at(s.spear, T(*H[:3, 3]) @ R('z', .2) @ R('x', -1.12) @ T(0, 0, .5 - .28 * wind + .20 * hit) @ S(1, 1, -1))
        s.other.pose(1.72, -.10, yaw=-.35, lean=-.18, hp=-.12, hr=.32, lid=.02, mouth=(.35 + .2 * math.sin(s.t * 3), .3, -.1), brow=.1, L=(-.4, -.3, .5), R_=(.4, -.3, .5))
        op = ease((u - .62) / .06) * (1 - ease((u - .92) / .05)); at(s.shut, T(.62 + 1.0 * op, .60, 2.92))
        for i, sd in enumerate((-1, 1)): E = T(.62 + sd * .22, .70, 2.92) @ S(.15, .10, .19); lk = math.sin(max(0, u - .68) * 22) * .5; s.ey[i].set(E, (lk * 1.6 - .5, -.6), mix(-.7, .4, op * (0 if .80 < u < .83 else 1)), .9)
        for j, o in enumerate(s.marks): v = j < n * 5; o.hide_render = not v; q, r = divmod(j, 5); at(o, T(-1.55 + (r * .10 if r < 4 else .15) + (q % 3) * .66, .60, 3.75 - (q // 3) * .56) @ R('y', .04 if r < 4 else 1.05) @ S(1, 1, 1 if r < 4 else 1.15))
        ph = (s.t - last) / .4; s.dust.frame([(.55 + .3 * math.cos(q), .5 - ph * .3, 1.55 + .3 * math.sin(q) + ph * .1, .22 * max(0, 1 - ph)) for q in np.linspace(0, TAU, 8, endpoint=False)] if ph < 1 else [])
        s.cam((.70 - .5 * u, -4.55 + .3 * u, 1.72), (.08, 0, 2.02), 26, focus=(-.7, -.9, 1.5), f=2.8, shake=.8 * hit)


class Belly(Shot):
    """Inside: a full bench of soldiers, one lantern, and the band."""
    def build(s):
        sky([(-1, '#0a0605'), (1, '#0a0605')], .15); g = Geo(); r = np.random.default_rng(3)
        for i in range(30): a = i / 30 * TAU; x = 2.65 * math.cos(a); z = 2.25 + 2.25 * math.sin(a); g.add(tube(np.stack([np.full(7, x), np.linspace(-6, 9, 7), np.full(7, z) - .1 * np.abs(np.linspace(-1, 1, 7))], 1), .265, 8), 'wood', '#a9682f', jitter=.25)
        for y in (-1.5, 1.4, 4.4, 7.2): t = np.linspace(0, TAU, 60); g.add(tube(np.stack([2.36 * np.cos(t), y + 0 * t, 2.25 + 1.98 * np.sin(t)], 1), .11, 8, cap=False), 'bronze', BRONZE)
        planks(g, (0, -6, .42), (0, 9, .42), .46, 9, .14, (1, 0, 0), '#8a5428'); g.obj('belly'); a, b = cone(1.45); g2 = put(a.mesh('r')); at(g2, T(0, 7.4, 2.75) @ R('x', math.pi / 2)); s.cone = put(b.mesh('c')); kinds = greeks(); s.side = []
        for sd in (-1, 1):
            for j in range(5): o = [put(m) for m in kinds[(j * 3 + (sd > 0)) % 4]]; s.side.append((o, sd * 1.50, -1.15 + j * 1.12, sd, j))
        s.dy, s.ni = dylan(), nick(); s.dy.wear(lyre(), 'body', T(-.05, -.46, .66) @ R('y', 1.02) @ T(0, 0, -.12) @ S(.78)); d = drumkit(); s.drum = d.obj('drums'); st = Geo().add(tube([[0, 0, -.1], [0, 0, .55]], .022, 8), 'wood', '#e0b070'); st.add(ball(.045, 10, 8), 'wood', '#f0d0a0', T(0, 0, .56)); s.ni.hold('L', st, R('x', .5)); s.ni.hold('R', st, R('x', .5)); s.cap = captain()
        l = Geo(); l.add(lathe(smooth([(.0, .26), (.10, .22), (.17, .10), (.17, -.14), (.12, -.2), (0, -.2)], 4), 24), 'glow:lantern:3', '#ffb050'); [l.add(tube([[.19 * math.cos(a), .19 * math.sin(a), -.2], [.19 * math.cos(a), .19 * math.sin(a), .2]], .02, 6), 'bronze', BRONZE) for a in np.linspace(0, TAU, 6, endpoint=False)]; l.add(lathe([(.0, .34), (.22, .22), (.22, .18)], 20), 'bronze', BRONZE); l.add(lathe([(.0, -.26), (.22, -.24), (.22, -.18)], 20), 'bronze', BRONZE); l.add(tube([[0, 0, .3], [0, 0, 1.2]], .018, 6), 'iron', '#554433'); s.lan = l.obj('lantern'); s.pt = lamp('POINT', (0, 0, 3), (0, 0, 0), '#ffa650', 260, .22); s.back = lamp('AREA', (0, 6.9, 3.4), (0, 2, 1.2), '#4fd0e0', 200, 1.8); lamp('AREA', (0, -4, 3.4), (0, 2, 1.4), '#ffb878', 120, 2.5); s.dust = Dust(16, '#ffcf8a', .06); s.r = r.uniform(-1, 1, (16, 4))
    def frame(s, t, u):
        k = s.k; n = s.nod(); at(s.cone, T(0, 7.4 - .25 * k, 2.75) @ R('x', math.pi / 2) @ S(1, 1, 1 - .3 * k)); sw = .22 * math.sin(s.beat * math.pi); L = T(0, 1.2, 4.35) @ R('y', sw); at(s.lan, L @ T(0, 0, -1.2)); s.pt.location = (L @ T(0, -.35, -1.25))[:3, 3]; s.pt.data.energy = 230 + 90 * k; s.back.data.energy = 120 + 420 * k
        for o, x, y, sd, j in s.side:
            b = math.exp(-((s.beat + j * .03) % 1) / .3); W = T(x - sd * .10 * b, y, .48 - .07 * b) @ R('z', -sd * .72) @ R('x', .14 * b) @ S(1.0, 1.0, 1 - .06 * b); at(o[0], W)
            for i, q in enumerate((-1, 1)): at(o[1 + i], W @ T(q * .36, -.02, .92) @ R('y', q * 2.5) @ R('x', .7 + .25 * b))
        s.cap.pose(0, 4.3, .5, yaw=0, squash=1 - .06 * n, hr=.12 * math.sin(s.beat * math.pi), L=(-.45, -.35, .85), R_=(.45, -.35, .85), lid=.65 * s.blink(.5), mouth=(.1, .7, .6), brow=.3, t=s.t)
        pl = .10 * math.sin(s.beat * TAU); s.dy.pose(-.62, 1.35, .5, yaw=.25, tilt=.09 * math.sin(s.beat * math.pi), squash=1 - .06 * n, hp=.12 * n, hr=.14 * math.sin(s.beat * math.pi), L=(-.12 + pl * .3, -.60, .62 + pl), R_=(.62, -.56, 1.06), hl='fist', hr_='fist', look=(.3, .1), lid=.62 * s.blink(.2), low=.5, brow=.5, mouth=(.35 + .35 * n, .9, 1.0), roll=(0, 0))
        at(s.drum, T(.66, .95, .5) @ S(.58)); a = s.beat * TAU; s.ni.pose(.70, 1.72, .62, yaw=-.12, squash=1 - .05 * n, hp=.10 + .14 * n, hr=-.10 * math.sin(s.beat * math.pi), L=(-.42, -.52, .98 + .24 * max(0, math.sin(a))), R_=(.42, -.52, .98 + .24 * max(0, -math.sin(a))), hl='fist', hr_='fist', look=(-.2, -.2), lid=.7 * s.blink(.7), low=.4, brow=.6 * n, tilt_b=.5, mouth=(.15 + .3 * n, .7, .9))
        s.dust.frame([(q[0] * 2, 1.5 + q[1] * 2.5, 2.6 + q[2] * 1.3 - .3 * ((s.beat * .5 + q[3]) % 1), .05) for q in s.r]); e = ease(u); s.cam((.25 - .4 * e, -4.5 + 2.9 * e, 1.75 + .1 * e), (.02, 2.6, 1.95 - .05 * e), 24, focus=(0, .9, 1.8), f=3.2, roll=.05 * math.sin(s.beat * math.pi / 2), shake=1.2 * k)


class Wall(Shot):
    """Inside the city: the horse is taller than the gate, so the wall goes."""
    def build(s):
        sky(DUSK, 1.0, light=.65); lamp('SUN', (5, 4.5, 4.2), (0, 0, 1), '#ffb36a', 5.0, .03); lamp('AREA', (-4, -7, 6), (0, 1, 3), '#ffd9b0', 700, 5); lamp('AREA', (6, -3, 3), (0, 2, 2), '#5fc0d8', 260, 3); ground(); g = Geo(); s.gap = lambda x, z: abs(x) < 3.1 - .10 * abs(z - 4) and z > 0; s.out = wall(g, -13, 13, 7.4, y=8.0, hole=lambda x, z: abs(x) < 3.2, cols=STONE); tower(g, -5.4, 8.2, 1.6, 9.2, band=RUST, roof=RUST); tower(g, 5.4, 8.2, 1.6, 9.2, band=RUST, roof=RUST); house(g, -6.6, 1.5, 3, 4, 3.6, yaw=1.2); house(g, 7.0, 1.0, 3, 4, 3.4, yaw=-1.2); g.obj('city'); r = np.random.default_rng(8); s.bl = []
        w = s.said('KNOCK', 1.2); bs = [b for b in cues.beats_in(s.p, s.b) if b >= w - .1] or [w]; s.bs = bs
        for (c, sz, col) in s.out:
            if abs(c[0]) < 1.55 and c[2] < 4.4: continue                                                       # the gate itself: too small
            o = Geo().add(rbox(*sz, .06), 'stone', col, jitter=.1).obj('block'); k = min(len(bs) - 1, int((7.6 - c[2]) / 7.6 * min(3, len(bs)) * r.uniform(.75, 1.15))); s.bl.append((o, np.array(c), bs[k] + r.uniform(0, .05), np.array([c[0] * 1.0 + r.normal(0, 1.2), -r.uniform(2.0, 6.5), r.uniform(1.5, 6.0)]), r.uniform(-5, 5, 3), sz))
        s.h = Horse(); s.cr = Crowd(trojans(), box_spots(56, -6.0, 6.0, -1.6, 4.2, seed=6, avoid=((-1.5, 1.5, -3, 5),)), face=(0, 8)); s.dust = Dust(40, '#e6c292', .30); s.dr = r.uniform(-1, 1, (40, 4)); s.fires = Fires([(-3.9, 5.6, 0), (3.9, 5.6, 0)], light=120)
        s.man = trojan('deep', '#170d09', OCHRE, 'curls', bearded=True); hm = Geo(); hm.add(tube([[0, 0, -.35], [0, 0, 1.0]], .04, 10), 'wood', '#a9682f'); hm.add(rbox(.62, .34, .34, .06), 'iron', '#8a8f98', T(0, 0, 1.05)); s.man.hold('R', hm, R('x', .4)); s.gal = trojan('olive', '#3a1c10', '#8e2f3a', 'braid', woman=True)
    def frame(s, t, u):
        k = s.k; w = s.bs[0]; go = ease((s.t - w) / max(.5, s.z - w)); hit = max([math.exp(-(s.t - b) / .10) for b in s.bs if b <= s.t] or [0]); y = 11.8 - 5.6 * go + .15 * k; s.h.frame(T(0, y, 0) @ R('z', math.pi / 2) @ S(.92), k, roll=5.6 * go / .8, eyes=.15 + .3 * k)
        for o, c, b, v, sp, sz in s.bl:
            q = s.t - b
            if q <= 0: at(o, T(*c) @ T(.03 * hit * math.sin(c[2] * 9), 0, 0)); continue
            p = c + v * q + np.array([0, 0, -9.8 * q * q]); p[2] = max(sz[2] * .5, p[2]) if p[2] > 0 else sz[2] * .5; land = c[2] + v[2] * q - 9.8 * q * q < sz[2] * .5; tl = (v[2] + math.sqrt(v[2] ** 2 + 39.2 * max(0, c[2] - .3))) / 19.6; qq = min(q, tl); p[0] = c[0] + v[0] * qq; p[1] = c[1] + v[1] * qq; at(o, T(*p) @ R('x', sp[0] * qq) @ R('y', sp[1] * qq) @ R('z', sp[2] * qq))
        s.cr.frame(s.beat, 1.0, up=1.0); s.fires.frame(s.t, .3 + .7 * k); q = s.t - w; s.dust.frame([(d[0] * (2.4 + q * 1.6), 7.2 - max(0, q) * 1.6 + d[1], 1.2 + 1.2 * d[2] + q * .8, (.7 + .5 * abs(d[3])) * ease(q / .15) * max(0, 1 - q / 1.9)) for d in s.dr] if 0 < q < 1.9 else [])
        sw = s.nod(1, .0); n = s.nod(); s.man.pose(-.98, -2.9, yaw=.35, tilt=.12 * math.sin(s.beat * math.pi), squash=1 - .06 * n, hy=.1, hr=.1 * math.sin(s.beat * math.pi), L=(-.65, -.1, 1.25 + .1 * n), R_=(.62, -.25, 1.18 - .30 * sw), hr_='fist', lid=.85 * s.blink(.4), low=.45, brow=.8, mouth=(.55 + .35 * n, .9, 1.0), look=(.2, .1)); s.gal.pose(1.05, -2.6, yaw=-.35, tilt=-.12 * math.sin(s.beat * math.pi), squash=1 - .06 * n, hr=-.15 * math.sin(s.beat * math.pi), L=(-.62, -.15, 1.3 + .08 * n), R_=(.62, -.15, 1.3 + .08 * n), lid=.55 * s.blink(.8), low=.7, brow=.5, mouth=(.65, .9, 1.0))
        e = ease(u); s.cam((.35 - .6 * e, -6.4 - .4 * e, 1.25 + .3 * e), (0, 2, 2.95 + .15 * e), 26, focus=(0, -2.6, 1.6), f=3.2, shake=.4 * k + 3.0 * hit)


class Jam(Wall):
    """It stuck at the gate four times (Virgil counts them): a bump a beat, and the whole wall feels it."""
    def build(s):
        super().build(); s.rope = [Dyn(lambda a, b: [(tube(np.linspace(0, 1, 9)[:, None] * (np.array(b) - np.array(a)) + np.array(a) - np.array([0, 0, 1]) * (np.sin(np.linspace(0, math.pi, 9)) * .12)[:, None], .05, 6), 'hair', '#d9b06a')], (0, 0, 0), (1, 0, 0)) for _ in range(2)]; s.star = Dust(18, '#e6c292', .22)
        for q in s.cr.p:
            if abs(q['x']) < 2.6 and q['y'] > -9: q['x'] += 3.4 * (1 if q['x'] > 0 else -1)
    def frame(s, t, u):
        k = s.k; b = s.beat % 1; go = ease(b / .16) if b < .16 else 1 - ease((b - .16) / .8); hit = math.exp(-abs(b - .16) / .10); y = 12.75 - 1.05 * go; n = s.nod(); s.h.frame(T(0, y, .05 * hit) @ R('z', math.pi / 2) @ R('y', .035 * go) @ S(.92), k, roll=-1.3 * go, eyes=.15 + .3 * k)
        for o, c, bb, v, sp, sz in s.bl: w = math.exp(-abs(c[0]) * .5) * hit; at(o, T(*c) @ T(.02 * math.sin(c[2] * 9 + c[0]) * w, -.10 * w, .02 * w) @ R('z', .05 * w * math.sin(c[0] * 7 + c[2] * 3)))
        s.cr.frame(s.beat, 1.0, up=1.0); s.fires.frame(s.t, .3 + .7 * k); s.star.frame([(-1.7 + .2 * i, 7.3 - .4 * b, 4.5 - 2.4 * b * b - .1 * (i % 3), .20 * (1 - b)) for i in range(18)]); s.dust.frame([])
        lean = .34 * (1 - go) + .05; s.man.pose(-1.15, 2.7, .05 * n, yaw=.25, lean=lean * .8, L=(-.35, .10, 1.05), R_=(.30, .10, 1.05), hl='fist', hr_='fist', hr=.08 * math.sin(s.beat * math.pi), lid=mix(.7, .15, 1 - go), slant=.3 * (1 - go), low=.4, brow=.3, mouth=(.45 + .4 * go, .95, .8)); s.gal.pose(1.15, 2.7, .05 * n, yaw=-.25, lean=lean * .8, L=(-.30, .10, 1.05), R_=(.35, .10, 1.05), hl='fist', hr_='fist', hr=-.08 * math.sin(s.beat * math.pi), lid=mix(.7, .2, 1 - go), low=.5, brow=.5, mouth=(.5 + .4 * go, .95, .9))
        for i, q in enumerate(s.rope): sd = (-1, 1)[i]; q.set((sd * .95, 2.75, 1.02), (sd * .55, y - 3.0, 2.2))
        e = ease(u); s.cam((.5 - .7 * e, -2.1 + .5 * e, 1.5), (0, 4, 2.55), 25, focus=(0, 2.6, 1.7), f=4.0, shake=.3 * k + 2.4 * hit)


class Cassandra(Shot):
    """She has seen the end of this. She is standing beside a speaker."""
    def build(s):
        sky(DUSK, .8, light=.5); lamp('SUN', (-5, -2, 3.2), (0, 0, 1), '#ffb878', 3.6, .04); lamp('AREA', (1.5, -5, 4), (-.6, 0, 1.5), '#ffe0c0', 260, 3); s.rim = lamp('AREA', (3.2, 2.5, 3), (-.8, 0, 1.6), '#4fd0e0', 380, 1.5); g = Geo(); ground().location.z = -5
        for i in range(12): g.add(rbox(.78, .62, .5, .06), 'stone', STONE[i % 4], T(-4.4 + .82 * i, .10 + .62, -.27), jitter=.1); g.add(rbox(.78, .62, .5, .06), 'stone', STONE[(i + 1) % 4], T(-4.1 + .82 * i, -.55, -.27), jitter=.1); g.add(rbox(.8, .7, 3.2, .06), 'stone', STONE[(i + 2) % 4], T(-4.4 + .82 * i, -.2, -2.2), jitter=.1)
        for x in (-3.4, -2.35): column(g, x, .9, 5.4, .30)
        house(g, -5.5, 14, 4, 4, 3); house(g, -.8, 17, 4, 4, 4.4); house(g, 4, 16, 4, 4, 3.4); tower(g, -8, 15, 1.7, 6, roof=RUST); g.obj('balcony'); s.h = Horse(); s.c = s.c; s.cas = trojan('brown', '#1a0f0a', '#e8dcef', 'long', woman=True, nose=.85); s.cas.cape = Dyn(s._veil, 0, 0); s.cr = Crowd(trojans(), box_spots(60, -8, 8, 5, 13, seed=2, z=-4.95), face=(3, 4)); t = np.linspace(0, TAU, 64); s.rings = [put(m) for m in [Geo().add(tube(np.stack([np.cos(t), np.sin(t), 0 * t], 1), .05, 10, cap=False), 'puff:ring', '#ffd79a').mesh('ring')] * 6]
        for o in s.rings: o.visible_shadow = False
        me = s.rings[0].data; a = me.attributes.new('fade', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.ones(len(me.vertices) * 3, 'f4'))
    def _veil(s, t, blow):
        u = np.linspace(-1, 1, 21); w = np.linspace(0, 1, 18); U, W = np.meshgrid(u, w); z = 1.62 + .30 * np.cos(U * 1.2) - W * (.55 - .5 * blow) + .12 * np.sin(W * 9 - t * 20) * W * blow; x = U * (.42 + .1 * W); y = .22 + .16 * (1 - U ** 2) + W * (.35 + 1.5 * blow) + .05 * np.sin(U * 5 + t * 17 + W * 6) * W; v = np.stack([x, y, z], -1).reshape(-1, 3); f = grid_faces(18, 21); return [((np.vstack([v, v + [0, .015, .01]]), np.vstack([f, f[:, ::-1] + len(v)])), 'cloth', rgb('#c9a7d6'))]
    def frame(s, t, u):
        k = s.k; HM = T(4.35, 4.3, -4.15) @ R('z', .62) @ S(1.28); s.h.frame(HM, k, eyes=.1 + .4 * k); s.cr.frame(s.beat, 1.0); s.rim.data.energy = 160 + 520 * k; sh = .035 * k * math.sin(s.t * 70); y = min(1, s.m * 1.1); w = s.said('HEAR', 1.8); dead = ease((s.t - w) / .3)
        s.cas.pose(-.62, -.62, 0, yaw=.62, tilt=-.10 - .10 * k, lean=.10 - .10 * dead, squash=1 + .03 * y - .03 * k, hy=-.12 - .55 * dead + sh, hp=-.10 * y + .08 * dead, hr=-.12 * k, L=mix(np.array([-.30, -.52, 1.20]), np.array([-.55, -.2, .55]), dead), R_=mix(np.array([.30, -.52, 1.20]), np.array([.55, -.2, .55]), dead), lid=mix(1.0, .42, dead), brow=mix(1.0, -.1, dead), tilt_b=mix(-1, -.2, dead), look=(-.3 * dead, 0), mouth=mix(np.array([.35 + .65 * y, .40, -.7]), np.array([.0, .45, -.45]), dead), t=s.t); s.cas.cape.set(s.t, .55 + .45 * k); at(s.cas.cape.o, s.cas.B)
        level('puff:ring', .38)
        for j, o in enumerate(s.rings): q = ((s.beat + j) % 3) / 3; at(o, HM @ T(-3.2 - 3.4 * q, 0, 4.42) @ R('y', math.pi / 2) @ S(1.0 + .9 * q)); o.hide_render = q > .93 or j > 2
        e = ease(u); s.cam((-.05 + .2 * e, -4.9 + .5 * e, 1.55), (.10, 0, 1.62), 27, focus=(-.5, -1.1, 1.5), f=2.0, shake=1.3 * k)


class Midnight(Shot):
    """The square asleep; the hatch over them."""
    def build(s):
        sky(NIGHT, 1.7, stars=1.6, light=3.6); lamp('SUN', (-5, -2.5, 6), (0, 0, 0), '#a8dcff', 2.6, .03); lamp('AREA', (3.5, -5, 4), (0, 1, 1), '#4fa8c8', 330, 4); ground('#8a7a60'); g = Geo(); wall(g, -14, 14, 6.5, y=13); tower(g, -7, 12.8, roof=RUST); tower(g, 7, 12.8, roof=RUST); house(g, -7.5, 6, 3.4, 4, 3.6, yaw=1.0); house(g, 7.6, 7, 3.4, 4, 3.8, yaw=-1.0); g.obj('city'); s.h = Horse(); r = np.random.default_rng(4); kinds = trojans()
        for x, y, _ in box_spots(26, -6.5, 6.5, 1.0, 10, seed=9, gap=1.7, avoid=((-3.6, 3.6, 3.2, 7.2),)): m = kinds[r.integers(6)]; a = r.uniform(0, TAU); W = T(x, y, .42) @ R('z', a) @ R('x', -1.5) @ R('z', r.choice([-1.2, 1.2])); at(put(m[0]), W); [at(put(m[1 + i]), W @ T(q * .36, 0, .93) @ R('y', q * 2.4)) for i, q in enumerate((-1, 1))]
        s.s = [trojan('tan', '#5a2a14', RUST, 'curls', bearded=True), trojan('dark', '#120a08', OCHRE, 'braid', woman=True), trojan('olive', '#2b1a10', '#8e2f3a', 'curls')]; s.in_ = lamp('SPOT', (0, 4.6, 4.4), (0, 4.0, 0), '#ffb050', 0, .12, (1.0, .5)); s.beam = beam('beam:hatch', '#ffb45a', .25, 1.9, 3.4); s.glow = Geo().add(rbox(2.3, .02, .9, .005), 'glow:inside:1', '#ffb45a').obj('in'); at(s.glow, T(0, 4.6, 3.42) @ R('x', math.pi / 2)); rp = Geo(); rp.add(tube(np.stack([.03 * np.sin(np.linspace(0, 9, 24)), 0 * np.linspace(0, 1, 24), -np.linspace(0, 3.1, 24)], 1), .05, 8), 'hair', '#d9b06a'); s.rope = rp.obj('rope'); s.z_ = [Geo().add(tube([[-.13, 0, .15], [.13, 0, .15], [-.13, 0, -.15], [.13, 0, -.15]], .035, 8), 'glow:zed:1.6', '#cfeeff').obj('z') for _ in range(3)]
    def frame(s, t, u):
        c = s.z - .62; o = ease((s.t - c) / .55); crack = max(0, s.t - c); s.h.frame(T(0, 4.6, 0), 0, hatch=.42 * o, eyes=.02 + .5 * (1 if s.t > c + .3 else 0)); s.in_.data.energy = 900 * o; level('beam:hatch', 1.0 * o); level('glow:inside:1', .1 + 9 * o); at(s.beam, T(0, 4.6, 3.35) @ R('x', math.pi) @ S(1, .5, 1)); at(s.rope, T(-.6, 4.5, 3.3) @ S(1, 1, max(.01, ease((s.t - c - .1) / .3)))); br = .025 * math.sin(s.t * 2.6)
        s.s[0].pose(-.78, -.6, -.28, yaw=.4, tilt=-.22, lean=-.20, squash=1 + br, hr=-.42, hp=-.18, lid=0, mouth=(.35 + .3 * math.sin(s.t * 2.6), .35, .1), brow=.2, L=(-.4, -.3, .45), R_=(.35, -.42, .50)); s.s[1].pose(.62, -.25, -.30, yaw=-.35, tilt=.30, squash=1 - br, hr=.50, hp=.05, lid=0, mouth=(0, .4, .5), brow=.1, L=(-.35, -.4, .5), R_=(.4, -.3, .45)); s.s[2].pose(1.95, .9, -.25, yaw=-.6, tilt=.2, hr=.3, hp=-.2, lid=0, mouth=(.4 - .3 * math.sin(s.t * 2.6), .3, 0), L=(-.4, -.3, .5), R_=(.4, -.3, .5))
        for j, q in enumerate(s.z_): v = (s.t * .55 + j / 3) % 1; at(q, T(-1.2 + .35 * math.sin(v * 5) - .3 * v, -.9, 1.55 + 1.3 * v) @ S(.4 + .9 * v)); q.hide_render = v > .9
        e = ease(u); s.cam((.1, -4.35 + .7 * e, 1.05), (0, 1.5, 2.35), 26, focus=mix(np.array([-.3, -1.0, 1.2]), np.array([0, 4.0, 3.2]), ease((s.t - c + .15) / .35)), f=1.8, shake=.8 * math.exp(-abs(s.t - c) / .08))


class Night(Shot):
    """The square by night with the party's lights: set for the last act."""
    def city(s, fires=True):
        sky(NIGHT, 1.7, stars=1.4, light=2.6); ground('#a88a62'); g = Geo(); wall(g, -16, 16, 6.6, y=13.5); tower(g, -7.4, 13, roof=None, band=TEAL); tower(g, 7.4, 13, band=TEAL)
        for sd in (-1, 1): house(g, sd * 8.6, 5.5, 3.4, 4, 4.0, yaw=-sd * 1.1); house(g, sd * 10.4, 10, 3.4, 4, 5.4, yaw=-sd * .8); [column(g, sd * 6.2, y, 5.2, .36) for y in (3.2, 6.4, 9.6)]
        g.obj('city'); s.fires = Fires([(-5.0, 1.8, 0), (5.0, 1.8, 0), (-5.4, 8.6, 0), (5.4, 8.6, 0)] if fires else [], light=200)
    def glow(s, k): return .35 + .65 * k


class Jump(Night):
    """The drop. Out they come, all teeth."""
    def build(s):
        s.city(); lamp('SUN', (-4, 5, 6), (0, 0, 0), '#7fc4ff', 1.6, .05); s.key = lamp('AREA', (-3.2, -5, 4.5), (0, 0, 1.4), '#ffd8b0', 640, 3); lamp('AREA', (4, -4, 3), (0, 0, 1.4), '#4fd0e0', 240, 2); s.hot = lamp('SPOT', (0, 5.2, 4.6), (0, 1.0, 0), '#ffb050', 4500, .25, (1.5, .6)); s.h = Horse(); s.beam = beam('beam:hatch', '#ffb45a', .5, 3.0, 4.2, 1.1); s.beams = Beams([(-4.5, 9, .2), (-2, 10, .2), (2, 10, .2), (4.5, 9, .2)], ['#ffb45a', '#5fe0ee'], 26, 2.2); sw = Geo(); sw.add(lathe(smooth([(0, 1.0), (.05, .85), (.085, .55), (.05, .22), (.05, .12)], 4), 14, .3), 'bronze', GOLD); sw.add(rbox(.26, .07, .06, .02), 'gold', GOLD, T(0, 0, .11)); sw.add(tube([[0, 0, -.12], [0, 0, .1]], .035, 8), 'leather', '#5b2f1a')
        s.w = [captain(), greek('brown', '#1a0f0a', plume=None), greek('fair', '#7a4a20', False, TEAL), greek('dark', '#120a08', True, '#efe3c4'), greek('tan', '#3a2010', True, None)]; signs = ['cone', 'bars', 'wave', 'cone', 'bars']
        for i, w in enumerate(s.w): w.hold('R', sw, R('x', .9)); w.hold('L', shield(('#17707c', '#b3402a', '#17707c', '#26343a', '#d99a35')[i], '#d8a24a', signs[i]), T(0, .02, .10) @ R('x', -math.pi / 2) @ S(.86))
        s.at_ = [(0, -1.7), (-1.55, -.35), (1.55, -.35), (-.85, 1.3), (.95, 1.3)]; s.bs = [s.a + d * s.per for d in (.45, 1.0, 1.5, 2.0, 2.5)]; s.dust = Dust(40, '#d9a060', .13); s.conf = Confetti(160, ((-4, 4), (-2, 6), (0, 7)), ('#ffcf6a', '#ff9a3a', '#ffe8b0'), size=.05)
    def frame(s, t, u):
        k = s.k; s.h.frame(T(0, 5.2, 0) @ S(1.05), k, hatch=min(1, .42 + .6 * back(t / .16)) + .04 * k, eyes=.6 + .4 * k); level('beam:hatch', .75 + .5 * k); at(s.beam, T(0, 5.0, 3.6) @ R('x', math.pi - .35)); s.beams.frame(s.beat, k, 1.0, .5); s.fires.frame(s.t, k); s.hot.data.energy = 2600 + 2600 * k; puffs = []; s.conf.frame(s.t, burst=(t, (0, 5, 3.6)))
        for i, w in enumerate(s.w):
            x, y = s.at_[i]; b = s.bs[i]; q = (s.t - (b - .42)) / .42; air = q < 1; e = min(1, max(0, q)); land = math.exp(-max(0, s.t - b) / .10) if not air else 0; X = mix(0, x, e); Y = mix(4.6, y, e); Z = mix(3.0, 0, e ** 2) + 1.3 * math.sin(math.pi * e) * (1 - e * .3); w.show(q > 0); roar = 1 if air else max(.55, .9 - .3 * (s.t - b)); sd = -1 if x < 0 else 1; n = s.nod(.6)
            w.pose(X, Y, max(0, Z), yaw=-.16 * x, lean=-.25 if air else .10, squash=1.10 if air else 1 - .24 * land - .03 * n, tilt=.05 * sd, L=(-.72, -.25, 1.15) if air else (-.52, -.42, .80), R_=(.70, .0, 1.38) if air else (.66, -.10, 1.24 + .08 * math.sin(s.t * 9 + i)), hl='fist', hr_='fist', hp=.10, lid=.72, slant=.95, tilt_b=1.15, brow=-.35, mouth=(roar, .85, -.35), look=(0, -.05), step=.12 if air else 0, t=s.t * 1.5, blow=1.0 if air else .4 * math.exp(-max(0, s.t - b) * 3))
            p = (s.t - b) / .7
            if 0 < p < 1: puffs += [(x + (.5 + 1.1 * p) * math.cos(a), y + (.5 + 1.1 * p) * math.sin(a), .12 + .25 * p, (.20 + .3 * p) * (1 - p)) for a in np.linspace(0, TAU, 8, endpoint=False)]
        s.dust.frame(puffs[:40]); e = ease(u); hit = max([math.exp(-(s.t - b) / .09) for b in s.bs if b <= s.t] or [0]); s.cam((.1 - .4 * e, -4.75 + .35 * e, 1.38), (0, 0, 2.28 - .10 * e), 25, focus=(0, -1.7, 1.5), f=2.8, shake=1.0 * k + 1.8 * hit)


class Yell(Night):
    """Troy is awake. Troy would like one more."""
    def build(s):
        s.city(False); s.key = lamp('AREA', (2.5, -5, 4.5), (0, 0, 1.4), '#ffd8b0', 620, 3); lamp('AREA', (-4, -3, 2.5), (0, 0, 1.4), '#4fd0e0', 300, 2); s.back = lamp('AREA', (0, 6, 6), (0, 0, 1.5), '#ffb060', 500, 4); s.w = [trojan('deep', '#170d09', OCHRE, 'curls', bearded=True, phones=True), trojan('olive', '#3a1c10', '#8e2f3a', 'braid', woman=True), trojan('fair', '#6b3f1c', RUST, 'curls'), trojan('dark', '#120a08', '#e0b050', 'braid', woman=True, phones=True), trojan('tan', '#9a9088', '#c9582e', 'curls', bearded=True)]; s.at_ = [(0, -1.6), (-1.30, -.9), (1.35, -.95), (-2.4, .2), (2.5, .1)]; s.cr = Crowd(trojans(), box_spots(90, -8, 8, 1.2, 11, seed=12), face=(0, -30)); s.beams = Beams([(-5, 12, .2), (-1.8, 12.5, .2), (1.8, 12.5, .2), (5, 12, .2)], ['#ffb45a', '#5fe0ee'], 26, 2.2); t = Geo(); t.add(tube([[0, 0, -.25], [0, 0, .42]], .05, 10), 'wood', '#8a5428'); t.add(lathe(smooth([(.05, .38), (.12, .48), (.11, .56), (0, .55)], 4), 16), 'bronze', BRONZE); t.add(lathe(smooth([(0, .5), (.12, .62), (.09, .82), (0, 1.05)], 5), 16), 'glow:torch:1.5', '#ff9a3a'); s.w[1].hold('R', t); s.w[2].hold('R', t); s.w[3].hold('L', t); s.conf = Confetti(320, ((-5, 5), (-3, 8), (0, 8)))
    def frame(s, t, u):
        k = s.k; s.beams.frame(s.beat, k, 1.1, .45); s.fires.frame(s.t, k); s.cr.frame(s.beat, 1.15); s.conf.frame(s.t); level('glow:torch:1.5', 1.0 + 1.0 * k); y = min(1, s.m * 1.2)
        for i, w in enumerate(s.w):
            x, yy = s.at_[i]; n = s.nod(1, .03 * i); hop = .22 * abs(math.sin(math.pi * (s.beat + .03 * i))) ** .8; sw = math.sin(s.beat * math.pi + i); up = 1.32 + .06 * n; one = i == 0
            w.pose(x, yy, hop, yaw=-.12 * x, tilt=.09 * sw, squash=1 - .10 * n, hp=-.14, hr=.12 * sw, L=(-.62, -.10, up), R_=(.55, -.22, 1.40) if one else (.60 + .1 * sw, -.10, up), hr_='point' if one else ('fist' if i in (1, 2) else 'open'), hl='fist' if i == 3 else 'open', lid=(.85, .6, .9, .55, .7)[i], low=.6, brow=.9, mouth=(.45 + .5 * max(y, .5 * n), .95, .95), look=(0, .05), roll=(0, 0))
        e = ease(u); s.cam((.45 - .6 * e, -4.75 + .35 * e, 1.40), (0, 0, 2.02), 25, focus=(0, -1.8, 1.6), f=2.4, roll=.03 * math.sin(s.beat * math.pi), shake=.8 * k)


class Relent(Night):
    """The captain hears it. The sword goes; the shoulders start."""
    def build(s):
        s.city(False); lamp('AREA', (-2.6, -4.5, 3.6), (0, 0, 1.5), '#ffd8b0', 480, 2); s.rim = lamp('AREA', (2.8, 2.2, 2.6), (0, 0, 1.6), '#5fe0ee', 420, 1.4); s.cap = captain(); s.w = [greek('brown', '#1a0f0a'), greek('fair', '#7a4a20', False, TEAL)]; s.cr = Crowd(greeks(), box_spots(24, -5, 5, 1.6, 8, seed=5), face=(0, -30)); s.h = Horse(); s.beams = Beams([(-4, 11, .2), (4, 11, .2)], ['#ffb45a', '#5fe0ee'], 26, 2.0); s.conf = Confetti(220, ((-3, 3), (-3, 6), (0, 6))); sw = Geo(); sw.add(lathe(smooth([(0, 1.0), (.05, .85), (.085, .55), (.05, .22), (.05, .12)], 4), 14, .3), 'bronze', GOLD); sw.add(rbox(.26, .07, .06, .02), 'gold', GOLD, T(0, 0, .11)); sw.add(tube([[0, 0, -.12], [0, 0, .1]], .035, 8), 'leather', '#5b2f1a'); s.sword = sw.obj('sword')
    def frame(s, t, u):
        k = s.k; q = ease((t - .16) / .22); s.h.frame(T(1.0, 7.4, 0), k, hatch=1, eyes=.8); s.beams.frame(s.beat, k, 1.0, .4); s.fires.frame(s.t, k); s.conf.frame(s.t); s.rim.data.energy = 250 + 400 * k; n = s.nod(); sw = math.sin(s.beat * math.pi)
        s.cap.pose(0, -.4, .10 * n * q, yaw=.05, tilt=.16 * sw * q, squash=1 - .08 * n * q, hy=.10 * sw * q, hp=.04 - .06 * q, hr=.18 * sw * q, L=mix(np.array([-.50, -.40, .85]), np.array([-.68, -.1, 1.28 + .1 * n]), q), R_=mix(np.array([.62, -.15, 1.20]), np.array([.66, -.12, 1.24 + .1 * n]), q), hl='fist' if q < .5 else 'open', hr_='fist' if q < .3 else 'open', lid=mix(.98, .62, q), slant=0, low=.7 * q, brow=mix(1.0, .6, q), tilt_b=mix(.2, -.2, q), mouth=(mix(.0, .75, q), mix(.2, 1, q), mix(-.4, 1, q)), t=s.t, blow=.25)
        f = max(0, t - .20); at(s.sword, T(.72 + .25 * f, -.75, max(.1, 1.30 - 4.9 * f * f)) @ R('y', 5 * f + .3)); s.cr.frame(s.beat, 1.0 * q, up=q, freeze=q < .3)
        for i, w in enumerate(s.w): sd = (-1, 1)[i]; w.pose(sd * 1.55, .9, .12 * n * q, yaw=-sd * .2, tilt=-.14 * sw * q, squash=1 - .08 * n * q, L=(-.62, -.1, mix(.7, 1.28, q)), R_=(.62, -.1, mix(.7, 1.28, q)), lid=.7, brow=.6, mouth=(mix(.1, .7, q), .9, mix(-.2, 1, q)), low=.5 * q)
        s.cam((.12, -4.3 + .35 * ease(u), 1.45), (0, 0, 1.62), 27, focus=(0, -.9, 1.5), f=1.9, shake=.7 * k)


class Party(Night):
    """The whole city, from above the crowd: the horse is the stage."""
    def build(s):
        s.city(); lamp('SUN', (-4, -5, 7), (0, 0, 0), '#6fb8f0', .9, .05); lamp('AREA', (0, -5, 9), (0, 4, 0), '#ffc890', 1500, 6); s.h = Horse(); s.sp = Speakers(); g = Geo()
        for sd in (-1, 1):
            for j in range(3): g.add(rbox(2.3, 1.5, 1.9, .10), 'wood', '#8a5428', T(sd * 4.6, 8.4, .95 + 1.92 * j)); M = T(sd * 4.6, 7.24, .95 + 1.92 * j) @ R('x', math.pi / 2); s.sp.add(M, .74); housing(g, M, .74)
        g.add(rbox(11, 3.6, .8, .08), 'wood', '#6b3f1c', T(0, 8.2, .35)); g.obj('stacks'); s.spots = lamp('AREA', (0, 3, 9), (0, 8, 3), '#ffb45a', 1600, 3); s.cr = Crowd(trojans() + greeks(), box_spots(250, -7.8, 7.8, -8.6, 5.9, seed=21, gap=.86), face=(0, 9)); s.beams = Beams([(-6.4, 9, 6), (-3.4, 11, .5), (0, 11.5, .5), (3.4, 11, .5), (6.4, 9, 6)], ['#ffb45a', '#5fe0ee', '#ff7a4a'], 34, 2.8); s.conf = Confetti(800, ((-9, 9), (-7, 9), (0, 12)), size=.085); a, b, d = dylan(), nick(), None; s.bd = [(a, -1.5), (b, 1.5)]
    def frame(s, t, u):
        k = s.k; s.h.frame(T(0, 9.0, .7) @ S(1.0), k, hatch=1, eyes=.6 + .4 * k); s.sp.frame(k); s.beams.frame(s.beat, k, 1.3, .55); s.fires.frame(s.t, k); s.cr.frame(s.beat, 1.25); s.conf.frame(s.t); s.spots.data.energy = 900 + 1500 * k; n = s.nod()
        for w, x in s.bd: w.pose(x, 6.7, .78 + .1 * n, L=(-.6, -.1, 1.3), R_=(.6, -.1, 1.3), mouth=(.8, 1, 1), brow=.8, tilt=.1 * math.sin(s.beat * math.pi))
        e = ease(u); s.cam((-1.8 + 1.6 * e, -12.2 + .8 * e, 3.5 + 1.3 * e), (0, 5, 4.3), 26, focus=(0, 5, 2), f=5.6, roll=.05 - .05 * e, shake=.6 * k)


class Band(Night):
    """Helen."""
    def build(s):
        s.city(False); lamp('AREA', (-2.6, -4.6, 4.2), (0, 0, 1.6), '#ffe0c0', 520, 2.4); s.rim = lamp('AREA', (0, 5, 5), (0, 0, 1.6), '#5fe0ee', 500, 3); s.side = lamp('AREA', (4, -1, 2.4), (0, 0, 1.6), '#ff9a4a', 260, 1.5); s.h = Horse(); g = Geo(); planks(g, (-6, 0, -.08), (6, 0, -.08), .5, 14, .16, (0, 1, 0), '#8a5428'); g.obj('floor'); s.hel = trojan('olive', '#7a3216', '#f2ead8', 'braid', woman=True, phones=True, eye='#3f6b52', nose=.85); s.dy, s.ni = dylan(), nick(); st = Geo().add(tube([[0, 0, -.1], [0, 0, .62]], .024, 8), 'wood', '#e0b070'); st.add(ball(.05, 10, 8), 'wood', '#f0d0a0', T(0, 0, .63)); s.hel.hold('L', st, R('x', .6)); s.hel.hold('R', st, R('x', .6)); s.dy.wear(lyre(), 'body', T(-.05, -.46, .66) @ R('y', 1.02) @ T(0, 0, -.12) @ S(.78)); s.ni.wear(lyre('#3f78c8'), 'body', T(.05, -.46, .66) @ R('y', -1.02) @ T(0, 0, -.12) @ S(.78)); s.kit = drumkit().obj('kit'); s.beams = Beams([(-4, 9, .2), (-1.4, 10, .2), (1.4, 10, .2), (4, 9, .2)], ['#ffb45a', '#5fe0ee'], 26, 2.2); s.conf = Confetti(320, ((-4, 4), (-4, 6), (0, 6))); s.cr = Crowd(trojans(), box_spots(5, -2.4, 2.4, -3.1, -2.6, seed=8, gap=.95, z=-1.95), face=(0, 0))
    def frame(s, t, u):
        k = s.k; n = s.nod(); sw = math.sin(s.beat * math.pi); a = s.beat * TAU; s.h.frame(T(3.3, 5.6, 0) @ R('z', .55) @ S(1.05), k, hatch=1, eyes=.6 + .4 * k); s.beams.frame(s.beat, k, 1.1, .45); s.conf.frame(s.t); s.fires.frame(s.t, k); s.rim.data.energy = 260 + 520 * k; at(s.kit, T(0, -.35, 0) @ S(.80)); s.cr.frame(s.beat, 1.0)
        w = s.said('BAND', .9); q = ease((s.t - w + .1) / .2); s.hel.pose(0, .55, .55, squash=1 - .06 * n, tilt=.08 * sw, hy=.12 * sw, hp=.02 - .05 * q, hr=.16 * sw, L=(-.62, -.42, 1.0 + .36 * max(0, math.sin(a))), R_=mix(np.array([.62, -.42, 1.0 + .36 * max(0, -math.sin(a))]), np.array([.55, -.15, 1.42]), q), hl='fist', hr_='fist', lid=mix(.72, .58, q), low=.5 + .3 * q, brow=.4 + .3 * q, mouth=(.15 + .45 * q, .85, 1.0), look=(0, 0))
        pl = .10 * math.sin(a); s.dy.pose(-1.52, -.15, .10 * n, yaw=.28, tilt=.12 * sw, squash=1 - .07 * n, hp=.10 * n, hr=.18 * sw, L=(-.12 + pl * .3, -.60, .62 + pl), R_=(.62, -.56, 1.06), hl='fist', hr_='fist', look=(.6, .1), lid=.62 * s.blink(.2), low=.6, brow=.6, mouth=(.45 + .3 * n, .95, 1.0)); s.ni.pose(1.55, -.15, .10 * n, yaw=-.28, tilt=-.12 * sw, squash=1 - .07 * n, hp=.10 * n, hr=-.18 * sw, L=(-.62, -.56, 1.06), R_=(.12 + pl * .3, -.60, .62 + pl), hl='fist', hr_='fist', look=(-.6, .1), lid=.66 * s.blink(.6), low=.5, brow=.5, mouth=(.35 + .3 * n, .9, 1.0))
        e = ease(u); s.cam((-.8 + 1.0 * e, -4.95 + .6 * e, 1.5), (0, 0, 1.85), 26, focus=(0, .1, 1.9), f=2.6, shake=.9 * k)


class Morning(Shot):
    """The morning after, inside. Someone is at the door."""
    def build(s):
        sky(DAWN, 1.0, light=.7); lamp('SUN', (6, -2.6, 2.8), (0, 0, 1), '#ffe0b0', 4.6, .03); lamp('AREA', (-4, -5, 4), (0, 0, 2), '#8fd0e0', 260, 4); ground(); g = Geo(); wall(g, -9, -2.1, 8, y=2.4, crenel=False); wall(g, 2.1, 9, 8, y=2.4, crenel=False); doors(g, 0, 2.4, 4.2, 6.0); g.add(rbox(5, 1.2, 1.1, .08), 'stone', STONE[1], T(0, 2.4, 6.6)); g.obj('gate'); s.cap = captain(head=[headphones(GOLD), hair_cap('#2b1a10', 'curls')], cape='#17707c'); s.sl = trojan('tan', '#5a2a14', RUST, 'curls', bearded=True); cup = Geo(); cup.add(lathe(smooth([(0, -.12), (.10, -.12), (.13, 0), (.12, .13), (.10, .12), (0, .02)], 4), 24), 'vinyl', RUST); s.cap.hold('L', cup, T(0, -.06, .12) @ R('x', math.pi / 2)); s.conf = Geo(); r = np.random.default_rng(3); [s.conf.add(rbox(.10, .055, .008, .002), 'vinyl', ('#f0c060', TEAL, '#d8512c', '#f3e6c8')[j % 4], T(r.uniform(-4, 4), r.uniform(-3.5, 2), .06 + .1 * r.uniform(0, 1)) @ R('z', r.uniform(0, 6)) @ R('x', r.normal(0, .3))) for j in range(260)]; s.conf.obj('litter'); s.dust = Dust(10, '#b98a50', .14); s.k0 = s.said('KNOCK', .8)
    def frame(s, t, u):
        q = [s.k0, s.k0 + s.per / 2]; hit = max([math.exp(-(s.t - b) / .09) for b in q if b <= s.t] or [0]); tr = ease((s.t - q[0]) / .22)
        s.cap.pose(-.35, -1.6, -.02 + .10 * hit, yaw=.12, squash=1 - .03 * hit + .015 * math.sin(s.t * 3), tilt=-.04, hy=.10 + .75 * tr, hr=.10 * (1 - tr), hp=.06 - .08 * tr, L=(-.30, -.46, .82), R_=(.45, -.25, .50), hl='fist', lid=mix(.34, 1.0, tr), brow=mix(-.2, 1.0, tr), tilt_b=-.4 * (1 - tr), look=(.75 * tr, .15 * tr), mouth=(0, .35, mix(.25, -.5, tr)), t=s.t, blow=.05); s.sl.pose(1.35, -.7, -.28, yaw=-.4, tilt=.28, hr=.45, lid=.0 + .5 * hit, mouth=(.35 + .25 * math.sin(s.t * 3), .35, 0), L=(-.35, -.4, .5), R_=(.4, -.3, .45), hp=-.1); ph = min((s.t - b) / .5 if s.t >= b else 9 for b in q); s.dust.frame([(1.6 * math.cos(a), 1.9 - .5 * ph, 2.2 + 1.8 * math.sin(a), .35 * max(0, 1 - ph)) for a in np.linspace(0, TAU, 10, endpoint=False)] if ph < 1 else [])
        s.cam((.35, -6.0 + .4 * u, 1.35), (.05, 0, 2.0), 27, focus=(-.35, -2.1, 1.5), f=2.4, shake=2.2 * hit)


class Hook(Night):
    """The payoff first: both armies, one party, the horse as big as the city. The captain asks you the question."""
    last = False
    def build(s):
        s.city(); lamp('AREA', (-3.4, -8.6, 4.4), (-.7, -3.7, 1.4), '#ffd8b0', 430, 2.6); s.rim = lamp('AREA', (3.6, -1.4, 3.6), (-.7, -3.7, 1.7), '#5fe0ee', 420, 1.8); lamp('SUN', (-4, -5, 7), (0, 0, 0), '#8fc8f0', 1.1, .05); lamp('AREA', (-5, -6, 15), (0, 5, 3), '#ffc890', 2300, 6); s.h = Horse(); s.cap = captain(); s.sp = Speakers(); g = Geo()
        for sd, x in ((-1, -5.0), (1, 6.3)):
            for j in range(2): g.add(rbox(2.5, 1.5, 2.1, .10), 'wood', '#8a5428', T(x, 6.2, 1.05 + 2.12 * j)); M = T(x, 5.02, 1.05 + 2.12 * j) @ R('x', math.pi / 2); s.sp.add(M, .82); housing(g, M, .82)
        g.obj('stacks'); s.cr = Crowd(trojans() + greeks(), box_spots(120, -6.8, 7.2, -1.9, 5.4, seed=14, gap=.92, avoid=((-6.4, -3.6, 3.9, 7), (4.9, 7.7, 3.9, 7), (-5.6, -4.4, 1.2, 2.4), (4.4, 5.6, 1.2, 2.4))), face=(0, -40)); s.beams = Beams([(-6.5, 11, 3), (-2.6, 12, .5), (2.6, 12, .5), (6.8, 11, 3)], ['#ffb45a', '#5fe0ee', '#ff7a4a'], 36, 2.8); s.conf = Confetti(620, ((-6, 6), (-5, 9), (0, 13)), size=.075); s.bd = [(dylan(), -.6), (nick(), .9)]
    def frame(s, t, u):
        k = s.k; n = s.nod(); w = s.said('BIGGER' if s.last else 'SPEAKER', 1.3); on = 1.0 if s.last or s.t > w - .06 else .35; sw = math.sin(s.beat * math.pi); HM = T(1.7, 7.6, 0) @ R('z', .42) @ S(1.42) @ S(1, 1, 1 + .012 * k); s.h.frame(HM, k, eyes=.4 * on + .5 * k); s.sp.frame(k); s.beams.frame(s.beat, k, 1.25 * on, .5); s.fires.frame(s.t, .3 + .7 * k); s.cr.frame(s.beat, .7 + .5 * on, up=.6 + .4 * on); s.conf.o.hide_render = on < 1; s.conf.frame(s.t); s.rim.data.energy = 200 + 480 * k * on
        for p, x in s.bd: W = HM @ T(x * 1.7 - .3, -.9, 6.35); p.pose(W[0, 3], W[1, 3], W[2, 3] + .10 * n, yaw=.1, scale=1.55, tilt=.12 * sw, squash=1 - .06 * n, L=(-.62, -.1, 1.30), R_=(.62, -.1, 1.30), mouth=(.7, .95, 1), brow=.8, low=.5, lid=.7)
        q = back((s.t - w + .12) / .22) if s.t > w - .12 else 0; o = ease(t / .5); out = ease((s.z - s.t) / .45) if s.last else 1; q *= out; o = o if not s.last else max(o, .0) * out
        dance = 1.0 if s.last and s.t > w + .9 else 0; L = mix(np.array([-.55, -.30, .60]), np.array([-.72, -.05, 1.24 + .10 * n]), q); Rr = mix(np.array([.50, -.40, .85]), np.array([.72, .05, 1.30 + .10 * n]), q); mo = s.talk(.75, .55); mo = (max(mo[0], .9 * q * (s.t < w + .5), .45 * dance * out * (.5 + .5 * n)), mo[1], .8)
        s.cap.pose(-.78, -3.75, z=(.05 + .10 * dance * out) * n, yaw=.16 - .12 * q, tilt=(.05 + .10 * dance * out) * sw - .05 * q, lean=-.06 * q, squash=1 - .05 * n + .05 * q, hy=mix(.35 * (1 - o), 0, q), hp=-.05 - .10 * q, hr=(.06 + .08 * dance * out) * sw, L=L, R_=Rr, hr_='open' if q > .1 else 'point', look=(.5 * (1 - o), .1), lid=mix(.72, .98 - .3 * dance, q) * s.blink(.3), low=.25 + .3 * dance * out, brow=mix(.35, 1.1, q) + .3 * mo[0], mouth=mo, t=s.t, blow=.35 + .25 * k)
        e = ease(1 - u) if s.last else ease(u); s.cam((.55 - .5 * e, -7.9 + .45 * e, 1.18 + .08 * e), (.02, 0, 2.85 + .1 * e), 25, focus=(-.8, -4.2, 1.5), f=2.8, shake=.7 * k * on)


class Again(Hook):
    """The first picture again (its last frame is the first one), the song's card over it."""
    last = True


half = lambda name, word, d=-.05: (lambda p, b: round((cues.said(p, name, word, (b['t1'] - b['t0']) / 2) + d) / (p['per'] / 2)) * p['per'] / 2)
SHOTS = dict(gate=[(Hook, 1)], knock=[(Knock, 1)], belly=[(Belly, 1)], wall=[(Jam, half('wall', 'THEY', -.05)), (Wall, 1)], cassandra=[(Cassandra, 1)], midnight=[(Midnight, 1)], jump=[(Jump, 1)], song=[(Yell, .62), (Relent, 1)], party=[(Party, half('party', 'HELEN', -.1)), (Band, 1)], morning=[(Morning, 1)], again=[(Again, 1)])
