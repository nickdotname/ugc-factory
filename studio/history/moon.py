"""The first moon landing is a rave: ten set-ups. Drop = the speaker goes into the radio; the turn = footprints that are not theirs.
Times that make a sound are in cues.py (sounds_moon). An invented crew: no real mission, flag, badge or name."""
from stage import *

SPACE = [(-1, '#0a0a16'), (-.02, '#141330'), (.10, '#0f1030'), (.4, '#080a20'), (1, '#04050f')]
DUSTY, WHITE, ORANGE, SEA, LILAC = '#8e889c', '#d3cec5', '#e8742c', '#17909c', '#8f7fd0'
VR = np.array([.84, .78, .78])                    # a helmet's radii
CONF = ('#f0c060', '#17909c', '#e8742c', '#f3e6c8', '#8f7fd0')


# ---- the suits -------------------------------------------------------------------------------------------------------------
def shell(col=WHITE, trim=ORANGE):
    """A helmet with its face open: a ball with a window cut in it and a thick frame round the window."""
    g = Geo(); v, f = ball(1, 64, 40); c = v[f].mean(1); hole = (c[:, 1] < 0) & ((c[:, 0] / .74) ** 2 + ((c[:, 2] + .06) / .64) ** 2 < 1); g.add((v * VR, f[~hole]), 'vinyl', col); g.add((v * VR * .985, f[~hole][:, ::-1]), 'vinyl', '#c9c4bc'); t = np.linspace(0, TAU, 61); x, z = .75 * np.cos(t), .65 * np.sin(t) - .06; y = -np.sqrt(np.maximum(0, 1 - x ** 2 - z ** 2)); g.add(tube(np.stack([x, y, z], 1) * VR, .055, 10, cap=False), 'vinyl', trim)
    for sd in (-1, 1): g.add(lathe(smooth([(0, .10), (.12, .09), (.17, .04), (.17, -.03)], 4), 26), 'gold', GOLD, T(sd * VR[0] * .97, .06, -.02) @ R('y', sd * math.pi / 2))
    a = np.linspace(-.5, 2.2, 24); g.add(tube(np.stack([0 * a, np.sin(a) * VR[1] * 1.0, np.cos(a) * VR[2] * 1.0], 1), .045, 8, flat=.5), 'vinyl', trim); t = np.linspace(0, TAU, 40); g.add(tube(np.stack([.42 * np.cos(t), .38 * np.sin(t), -.60 + 0 * t], 1), .07, 10, cap=False), 'iron', '#9aa0a8'); return g


def visor():
    """The gold window. Its hinge is the helmet's middle."""
    v, f = ball(1, 64, 40); c = v[f].mean(1); hole = (c[:, 1] < 0) & ((c[:, 0] / .76) ** 2 + ((c[:, 2] + .06) / .66) ** 2 < 1); return Geo().add((v * VR * .995, f[hole]), 'gold', '#f2b04a')


def suit(col=WHITE, trim=ORANGE):
    g = Geo(); g.add(lathe(smooth([(.0, .98), (.22, .97), (.37, .90), (.41, .76), (.39, .60), (.42, .46), (.40, .34), (0, .33)], 5), 48, .86), 'cloth', col); t = np.linspace(0, TAU, 50); [g.add(tube(np.stack([r * np.cos(t), r * .86 * np.sin(t), z + 0 * t], 1), .028, 8, cap=False), 'cloth', trim) for z, r in ((.84, .392), (.55, .400))]
    g.add(rbox(.34, .13, .24, .04), 'vinyl', '#cfcac2', T(0, -.36, .70)); [g.add(lathe([(0, .03), (.032, .025), (.036, 0)], 14), 'gloss', c, T(-.10 + .10 * i, -.43, .74) @ R('x', math.pi / 2)) for i, c in enumerate(('#d8321f', '#f0c060', '#17909c'))]; [g.add(rbox(.035, .02, h, .006), 'vinyl', '#2a2f3a', T(-.10 + .05 * i, -.43, .62 + h / 2)) for i, h in enumerate((.04, .07, .05, .08, .03))]
    g.add(rbox(.62, .30, .74, .08), 'vinyl', '#d9d4cb', T(0, .47, .72)); g.add(rbox(.50, .06, .20, .03), 'vinyl', trim, T(0, .63, .86)); [g.add(tube(smooth([(sd * .22, .36, .92), (sd * .40, -.05, .90), (sd * .16, -.36, .74)], 6), .032, 8), 'vinyl', '#8d929c') for sd in (-1, 1)]; return g


def suit_leg(col=WHITE, trim=ORANGE):
    g = Geo(); g.add(tube([[0, 0, .05], [0, 0, -.10], [0, 0, -.22], [0, 0, -.34]], [.155, .150, .135, .14], 18), 'cloth', col); t = np.linspace(0, TAU, 30); g.add(tube(np.stack([.147 * np.cos(t), .147 * np.sin(t), -.27 + 0 * t], 1), .022, 8, cap=False), 'cloth', trim); g.add((ball(1, 20, 12)[0] * [.135, .21, .10], ball(1, 20, 12)[1]), 'vinyl', '#c9c4bc', T(0, -.06, -.37)); g.add(rbox(.27, .44, .07, .03), 'vinyl', '#4a4f5c', T(0, -.06, -.42)); return g


def glove(kind, trim):
    g = hand(kind, WHITE); t = np.linspace(0, TAU, 24); g.add(tube(np.stack([.10 * np.cos(t), .10 * np.sin(t), -.03 + 0 * t], 1), .03, 8, cap=False), 'vinyl', trim); return g


def astro(skin, hair, trim=ORANGE, style='curls', col=WHITE, extra_=(), eye='#4a2c14', **k):
    w = Toy(**dict(dict(skin=SK.get(skin, skin), eye=eye, brow=hair or '#2a3a1c', torso=suit(col, trim), head=([hair_cap(hair, style)] if hair else []) + [shell(col, trim)] + list(extra_), sleeve=('cloth', rgb(col), 15)), **k)); w.legs = [put(m) for m in [suit_leg(col, trim).mesh('leg')] * 2]; w.hm = {h: glove(h, trim).mesh('glove') for h in ('open', 'fist', 'point')}; return w


def ada(): return astro('deep', '#170d09', ORANGE, 'curls', eye='#3b2413', nose=.9)
def bo(): return astro('fair', '#7a4a20', SEA, 'curls', eye='#3f6b52', nose=1.12)


def hatted(w): g = Geo().merge(party_hat(w), T(0, 0, .26) @ S(1.32)); return g
def band(): return astro('fair', '#5a3416', '#c8202a', extra_=[hatted('#c8202a')]), astro('fair', '#5a3416', '#2358b8', extra_=[hatted('#2358b8')], eye='#4a6a80')


def spacers():
    """Dancers in shut helmets: whoever they are."""
    out = []
    for trim, col in ((ORANGE, WHITE), (SEA, WHITE), (GOLD, '#d9d4e6'), (LILAC, WHITE), ('#d8512c', '#e6ddc8')):
        g = Geo(); H = T(0, 0, HEADZ); g.merge(shell(col, trim), H); g.merge(visor(), H); g.merge(suit(col, trim)); [g.merge(suit_leg(col, trim), T(sd * .175, 0, .45)) for sd in (-1, 1)]; o = [g.mesh('spacer')]
        for sd in (-1, 1): a = Geo(); a.add(tube([[0, 0, 0], [sd * .03, 0, .2], [sd * .02, -.02, .42], [0, -.05, .60]], [.15, .14, .12, .105], 12), 'cloth', col); a.merge(glove('open' if sd > 0 else 'fist', trim), T(0, -.05, .59)); o.append(a.mesh('arm'))
        out.append(o)
    return out


class Floaters(Crowd):
    """A crowd with a sixth of the weight: half as many jumps, three times as high."""
    def frame(s, beat, energy=1.0, up=1.0, **_):
        for q in s.p:
            b = beat / 2 + q['ph'] + .5 * (q['kind'] == 2); k = b % 1.0; hop = 4 * k * (1 - k) * .62 * energy * q['amp']; land = 1 - .11 * energy * math.exp(-((k if k < .5 else k - 1) / .09) ** 2); sway = math.sin(math.pi * b) * .16 * energy * q['side']; e = q['sc']; W = T(q['x'], q['y'], q['z'] + hop) @ R('z', q['yaw'] + (.4 * math.sin(math.pi * b) if q['kind'] == 3 else 0)) @ R('y', sway) @ S(e / math.sqrt(land), e / math.sqrt(land), e * land); at(q['o'][0], W); fl = math.sin(math.pi * k)
            for i, sd in enumerate((-1, 1)): lift = up * (1 if q['kind'] in (0, 3) else (1 if (q['kind'] == 1) == (sd > 0) else .45)); at(q['o'][1 + i], W @ T(sd * .38, 0, .90) @ R('y', sd * mix(2.4, .95 - .55 * fl, lift)) @ R('x', .3 * fl * lift))


# ---- the place -------------------------------------------------------------------------------------------------------------
def moon_ground(craters=((-6, 9, 2.6), (7, 12, 3.4), (-13, 20, 5), (4.6, 4.6, 1.1), (15, 24, 6), (-4.6, 3.2, .8), (0, 30, 7)), col=DUSTY, n=220, size=90, seed=3, flat=9):
    x = np.linspace(-1, 1, n); x = np.sign(x) * np.abs(x) ** 2.0 * size; X, Y = np.meshgrid(x, x); far = np.clip((np.hypot(X, Y) - flat) / 30, 0, 1); Z = .03 * (np.sin(X * 1.3 + np.sin(Y)) + np.sin(Y * 1.7 + X * .6)) * .5 + far ** 1.2 * (np.sin(X * .10 + seed) + np.sin(Y * .08 + seed * 2)) * 1.3 - .05
    for cx, cy, r in craters: d = np.hypot(X - cx, Y - cy) / r; Z += np.where(d < 1, -.28 * r * (1 - d ** 2) ** .8, 0) + .13 * r * np.exp(-((d - 1.08) / .17) ** 2)
    return Geo().add((np.stack([X, Y, Z], -1).reshape(-1, 3), grid_faces(n, n)), 'sand', col).obj('ground')


LANDS = [(-100, 48, 30, 20), (-85, 62, 22, 12), (-103, 28, 12, 12), (-60, -8, 17, 16), (-66, -32, 9, 20), (-42, 72, 14, 10), (18, 10, 20, 20), (22, -15, 13, 20), (5, 22, 20, 11), (15, 50, 20, 11), (60, 55, 45, 17), (100, 45, 40, 20), (78, 22, 10, 14), (103, 18, 9, 14), (45, 25, 12, 10), (134, -25, 18, 11), (110, -2, 14, 5), (0, -82, 180, 9), (0, 86, 180, 4)]


def earth(r=1.0):
    """The planet as a toy: sea, lands a little raised, a few white clouds."""
    v, f = ball(1, 220, 120); lo, la = np.degrees(np.arctan2(v[:, 0], -v[:, 1])), np.degrees(np.arcsin(np.clip(v[:, 2], -1, 1))); w = 5 * np.sin(lo * .21 + la * .13) + 4 * np.sin(la * .33 - lo * .11); h = np.zeros(len(v))
    for a, b, p, q in LANDS: d = np.hypot((lo - a) / p, (la - b) / q) + w * .02; h = np.maximum(h, np.clip((1.04 - d) / .10, 0, 1))
    c = np.outer(1 - h, rgb('#2a86c8')) + np.outer(h, rgb('#62ad4a')); ice = np.clip((np.abs(la) - 74) / 4, 0, 1)[:, None]; c = c * (1 - ice) + np.array(rgb('#f4f8fa')) * ice; g = Geo().add((v * r * (1 + .022 * h)[:, None], f), 'vinyl', c); rr = np.random.default_rng(12)
    for _ in range(11):
        a, b = rr.uniform(-2.6, 2.6), rr.uniform(-.9, .9); e = np.array([math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)]); [g.add((ball(1, 12, 8)[0] * [.13, .06, .03], ball(1, 12, 8)[1]), 'vinyl', '#ffffff', S(r) @ T(*(e * 1.05)) @ frame_to(e) @ T(x, rr.normal(0, .02), 0) @ S(q)) for x, q in ((-.11, .7), (0, 1), (.12, .75))]
    return g


class Lander:
    """An invented ship: a gold drum on four legs, a white cabin, and more speakers than it needs."""
    def __init__(s, stacks=True):
        g = Geo(); r = 1.9; a = np.linspace(0, TAU, 9)[:-1] + TAU / 16
        for i in range(8): g.add(rbox(1.5, .16, 1.5, .05), 'gold', ('#d9a040', '#c98b3e')[i % 2], T(r * .92 * math.cos(a[i] + TAU / 16), r * .92 * math.sin(a[i] + TAU / 16), 2.1) @ R('z', a[i] + TAU / 16 + math.pi / 2), jitter=.12)
        for z in (1.33, 2.87): g.add(lathe([(0, z - .06), (r * 1.04, z - .06), (r * 1.04, z + .06), (0, z + .06)], 8), 'iron', '#8d929c', R('z', TAU / 16))
        g.add(lathe(smooth([(.35, 1.3), (.5, 1.0), (.8, .62)], 4), 28), 'iron', '#5a5f6a')
        for q in np.arange(4) * TAU / 4 + TAU / 8: c, d = math.cos(q), math.sin(q); g.add(tube([[1.6 * c, 1.6 * d, 2.5], [3.0 * c, 3.0 * d, .16]], .10, 10), 'gold', '#d9a040'); [g.add(tube([[1.7 * c + o * d, 1.7 * d - o * c, 1.5], [2.7 * c, 2.7 * d, .66]], .05, 8), 'iron', '#8d929c') for o in (-.4, .4)]; g.add(lathe(smooth([(.12, .3), (.42, .14), (.55, .02), (0, .0)], 4), 24), 'gold', '#d9a040', T(3.0 * c, 3.0 * d, .02))
        g.add(lathe(smooth([(1.25, 2.9), (1.42, 3.3), (1.42, 4.1), (1.15, 4.6), (.55, 4.85), (0, 4.88)], 4), 12, .92), 'vinyl', WHITE); g.add(lathe([(1.45, 3.62), (1.47, 3.64), (1.47, 3.86), (1.45, 3.88)], 40, .92), 'vinyl', ORANGE)
        for sd in (-1, 1): g.add(lathe(smooth([(.30, .02), (.36, .07), (.40, 0)], 3), 26), 'iron', '#8d929c', T(sd * .55, -1.22, 4.02) @ R('z', sd * .35) @ R('x', math.pi / 2 - .15)); g.add(lathe([(0, .02), (.31, .02)], 24), 'glow:window:5', '#ffc46a', T(sd * .55, -1.22, 4.02) @ R('z', sd * .35) @ R('x', math.pi / 2 - .15))
        g.add(tube([[1.0, .3, 4.5], [1.7, .3, 5.6]], .04, 8), 'iron', '#8d929c'); g.add(lathe(smooth([(0, 0), (.30, .06), (.62, .26), (.60, .28), (.28, .10), (0, .05)], 4), 32), 'vinyl', WHITE, T(1.7, .3, 5.6) @ R('x', .9) @ R('y', .3)); g.add(tube([[-.8, .2, 4.6], [-.95, .2, 6.1]], .025, 6), 'iron', '#8d929c'); g.add(ball(.08, 12, 8), 'glow:tip:4', '#ff5a3a', T(-.95, .2, 6.15))
        for z in np.arange(.4, 2.7, .3): g.add(tube([[-.34, -2.35 + z * .18, z], [.34, -2.35 + z * .18, z]], .035, 6), 'iron', '#c4c8ce') if not stacks else None
        s.sp = Speakers()
        if stacks:
            M = T(0, -1.98, 2.1) @ R('x', math.pi / 2); housing(g, M, .72, '#5a5f6a'); s.sp.add(M, .72, ring=GOLD)
            for sd in (-1, 1):
                for j, (z, q) in enumerate(((0, .78), (2.36, .70), (4.48, .56))): b, B = cab(q); W = T(sd * 3.35, .1, z) @ R('z', -sd * .12); g.merge(b, W); s.sp.add(W @ B, q)
        s.o = g.obj('lander')
    def frame(s, M=np.eye(4), k=0.0): at(s.o, M); s.sp.frame(k, M); level('glow:window:5', 2.5 + 4 * k)


def cab(r=.6, col='#cdc7bd', trim=ORANGE):
    """A white speaker box, its foot at z 0, its cone looking down -Y."""
    g = Geo(); g.add(rbox(r * 2.7, r * 2.0, r * 3.0, .10), 'vinyl', col, T(0, 0, r * 1.5)); M = T(0, -r * 1.42, r * 1.42) @ R('x', math.pi / 2); housing(g, M, r, '#5a5f6a'); g.add(rbox(r * 2.74, r * 2.04, r * .16, .03), 'vinyl', trim, T(0, 0, r * 2.80)); [g.add(rbox(.2 * r, .2 * r, .2 * r, .04), 'iron', '#8d929c', T(sx * r * 1.3, -r * .95, z * r)) for sx in (-1, 1) for z in (.1, 2.95)]; return g, M


class Moon(Shot):
    def space(s, sun=(-5, -5, 5), e=4.2, fill=240, **k): bpy.context.scene.view_settings.exposure = .05; sky(SPACE, 1.5, stars=1.8, light=1.5); lamp('SUN', sun, (0, 0, 0), '#fff2dc', e, .02); lamp('AREA', (5, -5, 3.4), (0, 0, 1.6), '#5fb8f0', fill, 4); lamp('AREA', (-3, -6.5, 3), (0, -1, 1.6), '#ffe6c8', 220, 2.6); s.g = moon_ground(**k)
    def globe(s, at_, r, rot=0.0): o = getattr(s, 'ea', None) or earth(1.0).obj('earth'); s.ea = o; at(o, T(*at_) @ R('x', .25) @ R('z', rot) @ S(r)); return o


class Hook(Moon):
    """The payoff first: the ship is the stage, the plain is full, the planet is watching."""
    last = False
    def build(s):
        s.space(e=3.2); lamp('AREA', (0, -2, 9), (0, 7, 3), '#ffcf98', 1300, 5); s.rim = lamp('AREA', (6, 3, 6), (0, 6, 3), '#7f8cff', 1100, 4); s.ld = Lander(); s.dy, s.ni = band(); s.dy.wear(lyre('#c8402a'), 'body', T(-.05, -.52, .66) @ R('y', 1.02) @ T(0, 0, -.12) @ S(.78)); s.cr = Floaters(spacers(), box_spots(74, -7.2, 7.2, -1.8, 9, seed=3, gap=1.12, avoid=((-5.2, 5.2, 3.2, 9), (-2.2, 2.6, -2.2, .2))), face=(0, -40)); s.w = ada(); s.guest = astro('#79c25a', None, LILAC, eye='#2a1450', eyes=1.25, nose=.35); s.vis = visor().obj('visor'); s.ant = [Geo().add(tube(smooth([(0, 0, 0), (sd * .06, 0, .22), (sd * .16, -.03, .40)], 5), .035, 8), 'skin', '#79c25a').add(ball(.085, 14, 10), 'glow:ant:2.2', '#ffd24a', T(sd * .16, -.03, .44)).obj('ant') for sd in (-1, 1)]
        s.beams = Beams([(-6.8, 9, .3), (-2.2, 13, .3), (2.4, 13, .3), (6.8, 9, .3)], ['#ffb45a', '#5fe0ee', '#b48aff'], 34, 2.4); s.conf = Confetti(480, ((-6, 6), (-5, 9), (0, 13)), CONF, size=.07); s.dust = Dust(30, '#cfc8dc', .16)
    def frame(s, t, u):
        k = s.k; n = s.nod(); hit = s.b['hit']; q = s.t - hit; on = 1.0 if q > -.06 else .5; sw = math.sin(s.beat * math.pi / 2); s.cr.frame(s.beat, .8 + .4 * on, up=.6 + .4 * on); s.beams.frame(s.beat, k, .9 * on, .4); s.conf.o.hide_render = on < 1; s.conf.frame(s.t * .5); s.rim.data.energy = 700 + 800 * k * on; L = T(.1, 7.6, .75) @ S(1.22); s.ld.frame(L, k * mix(.5, 1, on)); top = P(L, np.array([0, -.75, 4.75])); s.globe((-7.6, 30, 21.5 + .5 * n), 3.8, .3 + s.t * .05); fl = 4 * ((s.beat / 2) % 1) * (1 - (s.beat / 2) % 1)
        for w, x, i in ((s.dy, -.72, 0), (s.ni, .78, 1)): w.pose(x * 1.1 + .1, top[1], top[2] + .5 * fl, scale=1.1, tilt=.1 * sw, squash=1 - .05 * n, L=(-.12, -.62, .66) if i == 0 else (-.6, -.12, 1.25), R_=(.62, -.56, 1.06) if i == 0 else (.6, -.12, 1.25), hl='fist' if i == 0 else 'open', hr_='fist' if i == 0 else 'open', lid=.65, low=.5, brow=.7, mouth=(.5 + .4 * n, .95, 1))
        d = (s.beat % 2) / 2; s.dust.frame([((1.6 + 5 * d) * math.cos(a) + .2, 6.2 + (1.6 + 3 * d) * math.sin(a), .15 + .3 * d, .55 * (1 - d)) for a in np.linspace(math.pi, TAU, 30)]); w = s.said('FIRST' if s.last else 'RAVE', 1.6); q2 = back((s.t - w + .12) / .22) if s.t > w - .12 else 0; out = ease((s.z - s.t) / .45) if s.last else 1; q2 *= out; dance = 1.0 if s.last and s.t > w + .7 else 0; mo = s.talk(.8, .7); z = (.05 + .30 * dance * out) * fl
        op = ease((s.t - w - .05) / .28) * out if s.last else 0; look = mix(.25, .9, op) if s.last and s.t < w + 1.6 else .25; s.w.pose(-.98, -2.95, z, yaw=.14 - .1 * q2 + .25 * op, tilt=(.05 + .06 * dance * out) * sw, squash=1 - .04 * n + .04 * q2, hy=.05 + .25 * op, hp=-.05 - .06 * q2, hr=.07 * sw, L=mix(np.array([-.58, -.35, .72]), np.array([-.72, -.05, 1.20 + .08 * n]), q2), R_=mix(np.array([.60, -.35, .95 + .1 * n]), np.array([.72, .05, 1.22 + .08 * n]), q2), look=(look, .1), lid=mix(.78, 1 - .2 * dance, q2) * s.blink(.35), low=.35, brow=.45 + .6 * q2 + .2 * mo[0], mouth=(max(mo[0], .9 * q2 * (s.t < w + .5), .5 * dance * out * (.5 + .5 * n)), mo[1], .9))
        f2 = 4 * ((s.beat / 2 + .5) % 1) * (1 - (s.beat / 2 + .5) % 1); s.guest.pose(1.36, -2.1, .22 * f2 * (.4 + .6 * on), yaw=-.10 - .22 * op, tilt=-.06 * sw + .06 * op, squash=1 - .05 * n, hr=.05 * sw - .08 * op, L=(-.68, -.10, 1.18 + .08 * n), R_=mix(np.array([.68, -.10, 1.18 + .08 * n]), np.array([.62, -.42, 1.10 + .10 * math.sin(s.t * 14)]), op), lid=.92 * s.blink(.6), low=.55, brow=.8, mouth=(.45 + .35 * n, 1, 1), look=(0, 0)); H = s.guest.H; at(s.vis, H @ R('x', -1.75 * op) @ S(1 + .05 * op))
        for o, sd in zip(s.ant, (-1, 1)): o.hide_render = op < .05; at(o, H @ T(sd * .30, -.12, .70) @ R('y', sd * .15 + .2 * math.sin(s.t * 13 + sd) * math.exp(-max(0, q) * 1.5)) @ S(max(.01, back(op))))
        e = ease(1 - u) if s.last else ease(u); s.cam((.50 - .45 * e, -7.9 + .45 * e, 1.22), (.0, 0, 2.95), 25, focus=(-.4, -3.8, 1.5), f=3.0, shake=.6 * k * on)


class Land(Moon):
    """Two people, one giant speaker, one button."""
    def build(s):
        s.space(e=4.0); s.ld = Lander(False); g, M = cab(1.45); s.box = g.obj('box'); s.M = M; s.sp = Speakers().add(np.eye(4), 1.45); s.a_, s.b2 = ada(), bo(); s.dust = Dust(30, '#cfc8dc', .3); d = Geo(); d.add(rbox(.62, .5, .95, .06), 'vinyl', '#cfcac2', T(0, 0, .47)); d.add(lathe(smooth([(.26, .95), (.28, 1.0), (.24, 1.03)], 3), 28), 'gold', GOLD); d.add(rbox(.40, .03, .22, .02), 'gloss', '#17202a', T(0, -.26, .60)); at(d.obj('desk'), T(.12, -1.65, 0)); s.bt = Geo().add(lathe(smooth([(.21, 0), (.21, .08), (.14, .16), (0, .18)], 4), 28), 'gloss', '#d8321f').obj('button')
    def frame(s, t, u):
        q = t / .62; z = 5.0 * (1 - min(1, q)) ** 1.2; at(s.box, T(.15, 2.3, z)); s.sp.p[0] = (*s.sp.p[0][:2], T(.15, 2.3, z) @ s.M, 1.45); s.sp.frame(0); s.ld.frame(T(-4.6, 13, 0) @ S(.95), 0); s.globe((4.6, 30, 19), 3.6, .2 + t * .05); w = s.said('PRESS', 2.4); pr = ease((s.t - w + .2) / .22); d = max(0, t - .60); s.dust.frame([(.15 + (2 + 3 * d) * math.cos(a), 2.3 + (1.7 + 2.4 * d) * math.sin(a), .1 + .35 * d, .6 * max(0, 1 - d / 1.4)) for a in np.linspace(0, TAU, 30, endpoint=False)] if 0 < d < 1.4 else []); at(s.bt, T(.12, -1.65, 1.0 - .09 * pr)); up = ease((s.t - w + .55) / .3) * (1 - pr); hop = .12 * abs(math.sin(t * 3))
        s.a_.pose(-.95, -1.35, 0, yaw=.38, tilt=.05, lean=-.06 * pr, hy=.1, hp=.05 * pr, L=(-.58, -.35, .72), R_=mix(np.array([.60, -.35, 1.02]), np.array([.68, -.32, .86]), pr) + np.array([0, 0, .42]) * up, hr_='point', lid=.8 * s.blink(.2), brow=mix(.4, .8, up), low=.4, look=(.5, -.35 * pr), mouth=(.15 + .35 * up, .8, .9)); s.b2.pose(1.28, -1.1, hop * (1 - pr), yaw=-.30, tilt=-.05, hy=-.1, hp=-.1 * (1 - pr), L=mix(np.array([-.62, -.2, 1.2]), np.array([-.40, -.42, 1.15]), pr), R_=mix(np.array([.62, -.2, 1.2]), np.array([.55, -.35, 1.15]), pr), lid=mix(.7, .95, pr) * s.blink(.7), brow=.7, look=(-.5, mix(.5, -.2, pr)), mouth=(mix(.5, .2, pr), .85, 1)); e = ease(u); s.cam((.3 - .4 * e, -6.6 + .4 * e, 1.5), (.05, 0, 2.35), 25, focus=(0, -1.5, 1.4), f=3.2, shake=2.2 * math.exp(-abs(t - .62) / .08))


class Silent(Moon):
    """The cone is going like mad. Nobody hears a thing."""
    def build(s): s.space(e=3.8, sun=(-4, -6, 5)); g, M = cab(1.75); at(g.obj('box'), T(.55, 1.6, -.1)); s.sp = Speakers().add(T(.55, 1.6, -.1) @ M, 1.75); s.a_, s.b2 = ada(), bo(); s.dust = Dust(40, '#cfc8dc', .25)
    def frame(s, t, u):
        n = math.exp(-(s.beat % 1) / .2); s.sp.frame(n); p = s.beat % 1; s.dust.frame([(.55 + (1.4 + 2.2 * p) * math.cos(a), -.4 + (.5 + 1.0 * p) * math.sin(a), .05 + .4 * p * (1 - p), .30 * (1 - p)) for a in np.linspace(math.pi, TAU, 40)]); w = s.said('SOUND', 1.8); q = ease((s.t - w + .35) / .3)
        s.a_.pose(.62, -.95, 0, yaw=mix(-1.0, -.1, q), tilt=mix(.05, -.10, q), hr=mix(.16, -.10, q), hy=mix(-.2, 0, q), L=mix(np.array([-.55, -.3, .65]), np.array([-.74, -.25, .95]), q), R_=mix(np.array([.35, -.25, 1.42]), np.array([.74, -.25, .95]), q), lid=mix(.45, .72, q) * s.blink(.3), brow=mix(.3, .6, q), tilt_b=-.6, look=(mix(.8, 0, q), 0), mouth=(0, .4, mix(-.2, -.75, q))); s.b2.pose(-.92, -1.7, 0, yaw=.25, tilt=.04, hy=mix(.35, .05, q), L=(-.55, -.35, .62), R_=mix(np.array([.55, -.35, .62]), np.array([.52, -.45, 1.0]), 1 - q), hr_='point', lid=.62 * s.blink(.8), brow=mix(.8, -.1, q), tilt_b=mix(-.3, -.8, q), look=(mix(.7, .0, q), .1), mouth=(.12 * (1 - q), .35, -.55)); s.cam((.0 + .1 * u, -6.0 + .3 * u, 1.5), (.05, 0, 2.05), 25, focus=(-.2, -1.6, 1.5), f=3.0)


class Boots(Moon):
    """Up through the soles."""
    def build(s): s.space(e=3.9, sun=(-5, -4, 5)); g = Geo(); W = T(-.35, .1, 0); g.add(lathe(smooth([(1.62, 0), (1.72, .10), (1.72, .82), (1.60, .94), (1.36, .96)], 4), 64), 'vinyl', WHITE, W); [g.add(lathe([(1.70, z0), (1.745, z0 + .01), (1.745, z1 - .01), (1.70, z1)], 64), 'vinyl', c, W) for z0, z1, c in ((.16, .30, ORANGE), (.64, .72, SEA))]; [g.add(ball(.055, 10, 8), 'gold', GOLD, W @ T(1.74 * math.cos(q), 1.74 * math.sin(q), .47)) for q in np.linspace(0, TAU, 26, endpoint=False)]; g.obj('sub'); s.sp = Speakers().add(W @ T(0, 0, .97), 1.30); s.a_, s.b2 = ada(), bo(); s.dust = Dust(40, '#cfc8dc', .22); t = np.linspace(0, TAU, 56); s.rings = [put(m) for m in [Geo().add(tube(np.stack([np.cos(t), np.sin(t), 0 * t], 1), .03, 8, cap=False), 'puff:ring', '#ffd79a').mesh('ring')] * 4]; me = s.rings[0].data; a = me.attributes.new('fade', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.ones(len(me.vertices) * 3, 'f4')); [setattr(o, 'visible_shadow', False) for o in s.rings]
    def frame(s, t, u):
        n = s.nod(); k = max(s.k, .7 * n); s.sp.frame(k); w1 = s.said('STEPS', .9); w2 = s.said('FEEL', 2.2); on = ease((s.t - w1 + .15) / .40); q = back((s.t - w2 + .15) / .3) if s.t > w2 - .15 else 0; x = mix(-2.6, -.35, on); z = 1.8 * math.sin(math.pi * min(1, on)) * (1 - on * .5) * (on < 1) + 1.0 * on; sw = math.sin(s.beat * math.pi / 2); fl = 4 * ((s.beat / 2) % 1) * (1 - (s.beat / 2) % 1); buzz = .015 * math.sin(s.t * 71) * on * (.3 + n)
        s.a_.pose(x + buzz, .05, z + .16 * n * on * (1 - q) + .45 * fl * q, yaw=mix(.9, .10, on), tilt=.10 * sw * q, squash=1 - .06 * n * on, hp=mix(.24 * on, -.12, q), hr=.10 * sw * q, L=mix(np.array([-.62, -.2, .85]), np.array([-.72, -.05, 1.24]), q), R_=mix(np.array([.62, -.2, .85]), np.array([.72, -.05, 1.24]), q), lid=mix(.75, 1, q), brow=mix(.3, 1, q), look=(0, mix(-.8 * on, .1, q)), low=.4 * q, mouth=(mix(.08, .85, q), mix(.4, .95, q), mix(.1, 1, q)), step=(s.t * 2) % 1 + .001 if on < 1 else 0)
        s.b2.pose(1.40, -1.75, 0, yaw=-.45, tilt=-.04, hy=-.25, hp=-.16 * on, L=mix(np.array([-.5, -.3, .7]), np.array([-.45, -.5, 1.2]), q), R_=mix(np.array([.5, -.3, .7]), np.array([.55, -.4, 1.2]), q), lid=mix(.6, 1, on) * s.blink(.7), brow=mix(0, 1, on), look=(-.7, .5 * on), mouth=(mix(.05, .5, q), mix(.4, .8, q), mix(-.3, .8, q))); level('puff:ring', .4); p = s.beat % 1; s.dust.frame([(-.35 + (1.8 + 1.5 * p) * math.cos(a), .3 + (1.5 + 1.2 * p) * math.sin(a), .1 + .3 * p, .32 * (1 - p)) for a in np.linspace(0, TAU, 40, endpoint=False)])
        for j, o in enumerate(s.rings): v = ((s.beat + j) % 2) / 2; at(o, T(x, .05, .95 + 2.1 * v) @ S(.62 + .25 * v)); o.hide_render = j > 1 or on < 1 or v > .9
        e = ease(u); s.cam((.25 - .3 * e, -5.7 + .3 * e, 2.35 - .2 * e), (.05, 0, 1.85 + .15 * e), 25, focus=(0, -.6, 1.8), f=3.6, shake=1.0 * k)


class Jump(Moon):
    """Four beats up there. He counts them."""
    def build(s): s.space(e=4.0, sun=(-5, -5, 4)); g, M = cab(.95); s.pl = [T(-2.05, 1.9, 0) @ R('z', .2), T(2.05, 1.9, 0) @ R('z', -.2)]; bm = g.mesh('box'); s.sp = Speakers(); [(put(bm, W), s.sp.add(W @ M, .95)) for W in s.pl]; s.a_, s.b2 = ada(), bo(); s.dust = Dust(24, '#cfc8dc', .3); s.bulb = []; f = Geo().add(lathe(smooth([(0, .10), (.30, .08), (.36, 0), (.30, -.05)], 4), 28), 'iron', '#8d929c').mesh('lamp'); r = Geo(); r.add(rbox(4.6, .16, .14, .04), 'iron', '#8d929c', T(0, 2.8, 4.75)); [r.add(tube([[x, 2.8, 0], [x, 2.8, 4.75]], .07, 8), 'iron', '#8d929c') for x in (-2.35, 2.35)]; r.obj('rig')
    def _b(s):
        for i in range(4): M = T(-1.65 + 1.1 * i, 2.7, 5.15) @ R('x', math.pi / 2); at(Geo().add(lathe(smooth([(.36, -.05), (.42, .04), (.36, .08)], 3), 28), 'gold', GOLD).obj('rim'), M); at(Geo().add(lathe(smooth([(0, .14), (.24, .11), (.34, .02)], 4), 28), 'glow:count%d:1' % i, '#ffc04a').obj('bulb'), M)
        s.bulb = [1]
    def frame(s, t, u):
        if not s.bulb: s._b()
        n = s.nod(); k = max(s.k, .5 * n); s.sp.frame(k); bar = 4.0; ph = (s.beat % bar) / bar; h = 4 * ph * (1 - ph); up = ph < .5; c = int(s.beat % 4); s.globe((-1.0, 26, 14.5), 5.0, .5 + t * .05)
        for i in range(4): level('glow:count%d:1' % i, .10 + 5.0 * (i <= c) * (.6 + .4 * math.exp(-(s.beat % 1) / .5) if i == c else .55))
        land = math.exp(-min(ph, 1 - ph) / .035); g = Geo; s.a_.pose(-.35, .1, 2.15 * h, yaw=.35 * math.sin(ph * TAU), tilt=.14 * math.sin(ph * TAU), lean=-.10 * math.sin(math.pi * ph), squash=1 - .14 * land + .05 * h, hp=mix(-.12, .10, ph), L=mix(np.array([-.50, -.2, .75]), np.array([-.74, 0, 1.12 + .1 * math.sin(t * 5)]), h), R_=mix(np.array([.50, -.2, .75]), np.array([.74, 0, 1.12 - .1 * math.sin(t * 5)]), h), lid=mix(.7, .95, h), low=.4, brow=.5 + .5 * h, look=(0, mix(.3, -.3, ph)), mouth=(.35 + .5 * h, .9, 1), step=.12 * h)
        f = [(1, 'point'), (2, 'open'), (3, 'open'), (4, 'open')][c]; s.b2.pose(1.12, -1.75, .05 * n, yaw=-.22, tilt=-.05 * math.sin(s.beat * math.pi), hy=-.12, hp=-.14 * h, L=(-.42, -.48, 1.0 + .16 * n), R_=(.60, -.30, 1.05 + .22 * n), hl='point', hr_='point', lid=.75 * s.blink(.5), brow=.6, look=(-.6, .55 * h), mouth=(.15 + .4 * n, .7, .9)); q = ph * 4 * s.per; s.dust.frame([(-.35 + (.4 + 1.6 * q) * math.cos(a), .1 + (.4 + 1.4 * q) * math.sin(a), .08 + .25 * q, .30 * max(0, 1 - q / .7)) for a in np.linspace(0, TAU, 24, endpoint=False)] if q < .7 else [])
        e = ease(u); s.cam((.2 - .2 * e, -6.5 + .3 * e, 1.05), (.05, 0, 2.55), 25, focus=(0, -.8, 1.8), f=3.6, shake=.5 * k + 1.2 * land)


def person(skin, hair, col, style='curls', woman=False, bearded=False, **k): return Toy(skin=SK[skin], eye='#3b2413', brow=hair, torso=robe(col, CREAM) if woman else tunic(col, CREAM, rope=col), head=[hair_cap(hair, style)], jaw=[beard(hair, .13, .8)] if bearded else [], legs=None if woman else {}, sleeve=('cloth', rgb(col)), **k)


class Room(Moon):
    """Everybody Earth has, on one sofa."""
    loud = False
    def build(s):
        bpy.context.scene.view_settings.exposure = .1; sky([(-1, '#1a1220'), (1, '#1a1220')], .5); g = Geo(); g.add(rbox(14, .2, 14, .02), 'cloth', '#c9803e', T(0, 3.2, 6.9)); [g.add(rbox(.30, .04, 14, .01), 'cloth', '#a8562c', T(-6.6 + 1.1 * i, 3.08, 6.9)) for i in range(13)]; planks(g, (-7, -1, -.06), (7, -1, -.06), .55, 16, .1, (0, 1, 0), '#8a5428'); g.add(rbox(14, .1, .35, .03), 'wood', '#5d3517', T(0, 3.05, .18)); g.add(lathe([(0, .02), (2.9, .02), (2.9, 0)], 48), 'cloth', '#17808a', T(0, -.6, 0)); g.add(lathe([(0, .03), (2.3, .03)], 48), 'cloth', '#e8d8b0', T(0, -.6, 0))
        g.add(rbox(2.0, .14, 2.0, .05), 'wood', '#5d3517', T(-.1, 3.06, 5.0)); g.add(rbox(1.7, .06, 1.7, .02), 'glow:night:1', '#101a3a', T(-.1, 2.97, 5.0)); g.add(ball(.42, 24, 16), 'glow:moonlet:2', '#fff2cc', T(.15, 2.9, 5.15)); g.add(rbox(.07, .08, 1.8, .02), 'wood', '#5d3517', T(-.1, 2.93, 5.0)); g.add(rbox(1.8, .08, .07, .02), 'wood', '#5d3517', T(-.1, 2.93, 5.0)); g.add(tube([[2.95, 1.9, 0], [2.95, 1.9, 3.2]], .05, 8), 'gold', GOLD); g.add(lathe([(.28, 3.9), (.62, 3.1)], 32), 'glow:shade:1.6', '#ffb45a', T(2.95, 1.9, 0)); g.obj('room')
        f = Geo(); f.add(rbox(4.5, .5, 1.5, .18), 'cloth', '#7d2f3a', T(0, .95, 1.05)); f.add(rbox(4.2, 1.2, .55, .16), 'cloth', '#8e3a46', T(0, .25, .42)); [f.add(rbox(.5, 1.4, 1.05, .16), 'cloth', '#7d2f3a', T(sd * 2.25, .3, .58)) for sd in (-1, 1)]; s.sofa = f.obj('sofa'); s.f = [person('dark', '#120a08', '#e3a92f'), person('olive', '#b8b0a6', '#6d5aa8', 'braid', woman=True, nose=1.15), person('fair', '#8a4a1c', '#3f8f6a'), person('tan', '#2b1a10', '#c9582e', bearded=True), person('deep', '#170d09', '#d8d0c0', 'braid', woman=True)]
        tv = Geo(); tv.add(rbox(2.2, .9, 1.35, .14), 'wood', '#6b3f1c', T(0, 0, 1.0)); tv.add(rbox(1.7, .3, 1.0, .12), 'vinyl', '#2a2420', T(0, -.5, 1.0)); [tv.add(rbox(1.1, .03, .05, .01), 'dark', '#0c0806', T(0, -.66, .75 + .14 * i)) for i in range(5)]; [tv.add(tube([[0, 0, 1.65], [sd * .95, 0, 2.05]], .022, 6), 'iron', '#c4c8ce') for sd in (-1, 1)]; [tv.add(tube([[sd * .8, 0, .4], [sd * .9, 0, 0]], .05, 8), 'wood', '#3f2414') for sd in (-1, 1)]; s.tv = tv.obj('tv'); s.lt = lamp('AREA', (0, -2.4, 1.3), (0, .4, 1.5), '#9fd4ff', 190, 1.6); lamp('POINT', (2.9, 1.5, 3.3), (0, 0, 0), '#ffb060', 150, .3); lamp('AREA', (-3.5, -4, 4.5), (0, 0, 1), '#8a7fd0', 120, 3)
        s.conf = Confetti(260, ((-3, 3), (-3, 2), (0, 6)), CONF, size=.055) if s.loud else None
        if s.loud: s.sp = Speakers(); s.hot = lamp('AREA', (0, -2.6, 3.6), (0, .4, 1.5), '#ffb45a', 260, 2)
    AT = ((-1.45, -.10), (-.50, -.42), (.52, -.35), (1.50, -.08), (0.05, 1.35))
    def frame(s, t, u):
        e = ease(u); fl = .5 + .5 * math.sin(s.t * 3.1); s.lt.data.energy = 170 + 25 * fl; at(s.sofa, T(0, 0, 0)); at(s.tv, T(.0, -3.05, -.62))
        for i, (w, (x, y)) in enumerate(zip(s.f, s.AT)): z = .45 if i < 4 else .55; lean = mix(-.02, -.26, e); w.pose(x, y, z, yaw=-.10 * x, lean=lean, tilt=.03 * (-1) ** i, squash=1 + .012 * math.sin(s.t * 2.6 + i), hp=mix(.05, .14, e), L=[(-.42, -.45, .62), (-.12, -.45, .98), (-.40, -.48, .60), (-.42, -.45, .62), (-.55, -.4, .8)][i], R_=[(.42, -.45, .62), (.12, -.45, .98), (.18, -.55, .98), (.42, -.45, .62), (.55, -.4, .8)][i], lid=mix(.65, .98, e) * s.blink(.21 * i), brow=mix(.2, .95, e), tilt_b=-.5, look=(-.12 * x, -.25), mouth=((.03, .35, -.2), (.0, .4, -.3), (.22 * e, .2, -.1), (.02, .4, -.3), (.12 * e, .3, -.2))[i])
        s.cam((.05, -6.4 + .9 * e, 1.75), (0, 0, 2.05 - .1 * e), 25, focus=(0, -.6, 1.7), f=2.6)


class RoomLoud(Room):
    """What comes out of the set."""
    loud = True
    def frame(s, t, u):
        k = s.k; n = s.nod(); b = 1 - math.exp(-t / .06); at(s.tv, T(0, -3.05, -.62 + .10 * n) @ R('y', .05 * math.sin(s.beat * math.pi))); at(s.sofa, T(0, .2 * b, .05 * n)); s.lt.data.energy = 130 + 150 * k; s.hot.data.energy = 60 + 170 * k; s.conf.frame(s.t, burst=(t, (0, -2.4, 1.4))); up = ease(t / .22)
        for i, (w, (x, y)) in enumerate(zip(s.f, s.AT)): hop = abs(math.sin(math.pi * (s.beat + .04 * i))) ** .8; sw = math.sin(s.beat * math.pi + i); w.pose(x * 1.12, y + .15 * b, (.45 if i < 4 else .6) + .55 * hop * up, yaw=-.10 * x, lean=.16 * math.exp(-t / .2), tilt=.12 * sw, squash=1 - .10 * n, hr=.14 * sw, L=(-.60, -.15, 1.25 + .1 * n), R_=(.60, -.15, 1.25 + .1 * n), hl='fist' if i % 2 else 'open', lid=(.8, .9, 1, .7, .85)[i], low=.5, brow=.9, mouth=(.65 + .3 * n, .95, 1), look=(0, 0), step=.1)
        e = ease(u); s.cam((.25 - .4 * e, -5.7 + .3 * e, 1.6), (0, 0, 2.15), 25, focus=(0, -.4, 1.8), f=3.0, roll=.04 * math.sin(s.beat * math.pi), shake=1.3 * k + 2.4 * math.exp(-t / .1))


class Plug(Moon):
    """The drop: one plug, one socket."""
    def build(s):
        s.space(e=2.8, sun=(-4, -6, 5)); g = Geo(); g.add(rbox(7, .5, 7, .06), 'gold', '#c98b3e', T(0, .9, 3.0)); [g.add(rbox(1.7, .1, 1.7, .04), 'gold', ('#d9a040', '#b97f34', '#e3b050')[(i + j) % 3], T(-2.7 + 1.8 * i, .62, .9 + 1.8 * j) @ R('x', .02 * (i - j)), jitter=.15) for i in range(4) for j in range(4)]; g.add(rbox(2.6, .30, 2.0, .10), 'vinyl', '#dcd7ce', T(.55, .45, 2.35)); g.add(rbox(2.0, .06, .62, .03), 'gloss', '#101820', T(.55, .28, 2.90)); [g.add(lathe(smooth([(0, .12), (.13, .11), (.16, 0)], 3), 24), 'vinyl', '#2a2f3a', T(.0 + .42 * i, .28, 1.62) @ R('x', math.pi / 2)) for i in range(4)]; g.add(lathe(smooth([(.12, .02), (.26, .07), (.30, 0)], 3), 28), 'gold', GOLD, T(.55, .28, 2.18) @ R('x', math.pi / 2)); g.add(lathe([(0, .03), (.13, .03)], 24), 'dark', '#050505', T(.55, .28, 2.18) @ R('x', math.pi / 2)); g.obj('panel')
        s.bars = [Geo().add(rbox(.17, .03, .5, .01), 'glow:vu%d:1' % (i % 3), ('#5fe08a', '#f0d04a', '#ff6a3a')[i % 3]).obj('bar') for i in range(8)]; pl = Geo(); pl.add(lathe(smooth([(.0, .55), (.09, .53), (.10, .2), (.10, 0)], 4), 20), 'gold', GOLD); pl.add(lathe(smooth([(.17, .02), (.20, -.1), (.18, -.5), (.07, -.62)], 4), 24), 'vinyl', '#d8321f'); s.pl = pl.obj('plug'); s.wire = Dyn(lambda a, b: [(tube(smooth([tuple(a), tuple((np.array(a) + b) / 2 - np.array([.3, .5, .8])), tuple(b)], 9), .06, 8), 'vinyl', '#26282e')], np.zeros(3), np.ones(3)); s.a_, s.b2 = ada(), bo(); s.sp_ = [Geo().add(ball(.04, 8, 6), 'glow:spark:9', '#ffe08a').obj('spark') for _ in range(26)]; r = np.random.default_rng(2); s.v = r.normal(0, 1, (26, 3)) + [0, -1.4, .6]; s.hot = lamp('POINT', (.55, -.5, 2.2), (0, 0, 0), '#ffc060', 0, .2)
    def frame(s, t, u):
        k = s.k; n = s.nod(); q = ease(t / .07); y = mix(-.75, -.12, q); P0 = np.array([.55, y, 2.18]); at(s.pl, T(*P0) @ R('x', -math.pi / 2)); s.wire.set(P0 + np.array([0, -.55, 0]), np.array([-2.6, -1.5, .1])); s.hot.data.energy = 900 * math.exp(-t / .12) + 60 * k
        for i, b in enumerate(s.bars): h = (.12 + .88 * k * abs(math.sin(i * 1.9 + s.t * 5))) * q; at(b, T(-.24 + .226 * i, .235, 2.64 + .26 * h) @ S(1, 1, max(.05, h)))
        for i in range(3): level('glow:vu%d:1' % i, 2.5)
        for o, v in zip(s.sp_, s.v): p = P0 + [0, -.1, 0] + v * t * 1.7; p[2] -= .8 * t * t; at(o, T(*p) @ S(max(.01, 1 - t / .8))); o.hide_render = t > .8 or t < .03
        W = np.array([-.42, -.72, 0]); lean = -.20 * q; h = np.array([.52, -.42, 1.35]); s.a_.pose(-.42, -.95 + .1 * q, .32, yaw=-2.55 + .0, L=(-.35, -.55, 1.38), R_=(.6, -.2, .9)); s.a_.pose(-.55, -1.05, .10 * n, yaw=.35, lean=.02, tilt=-.06, hy=-.1, L=(-.62, -.2, .95 + .3 * n), R_=(.74, .20, 1.18), hr_='fist', lid=1 if t < .5 else .8, brow=1, low=.4, look=(.3, .1), mouth=(.8, .95, 1), hr=.1 * math.sin(s.beat * math.pi)); s.b2.pose(1.62, -1.15, .22 * n, yaw=-.35, tilt=-.1 * math.sin(s.beat * math.pi), squash=1 - .06 * n, L=(-.62, -.1, 1.28), R_=(.62, -.1, 1.28), lid=1, brow=1, look=(-.4, .2), mouth=(.85, .95, 1)); s.cam((.3, -5.3 + .2 * u, 1.55), (.12, 0, 2.05), 25, focus=(0, -.9, 1.7), f=3.0, shake=1.2 * k + 3 * math.exp(-t / .09))


class World(Moon):
    """From up there you can see all of them."""
    def build(s):
        s.space(e=3.4, sun=(-5, -6, 6)); s.a_, s.b2 = ada(), bo(); s.rad = 3.3; s.ea = earth(1.0).obj('earth'); r = np.random.default_rng(5); kinds = [extra(SK[k], (robe if w else tunic)(c, CREAM), [hair_cap(h, st)], legs=not w) for k, h, c, st, w in (('dark', '#120a08', '#e3a92f', 'curls', 0), ('fair', '#8a4a1c', '#c9582e', 'braid', 1), ('olive', '#2b1a10', '#f3e6c8', 'curls', 0), ('deep', '#170d09', '#d8512c', 'braid', 1), ('tan', '#3a2010', '#8f7fd0', 'curls', 0), ('brown', '#1a0f0a', '#f0c060', 'braid', 1))]; s.d = []
        for i in range(74):                          # evenly over the ball (a golden spiral), the far side left out
            z = 1 - 2 * (i + .5) / 74; a = i * 2.39996; q = math.sqrt(1 - z * z); d = np.array([q * math.cos(a), q * math.sin(a), z])
            if d[1] < .30 and d[2] > -.62: s.d.append(([put(m) for m in kinds[i % 6]], d, r.uniform(-.5, .5), r.normal(0, .03)))
        s.beams = Beams([(-6, 10, .3), (6, 10, .3)], ['#5fe0ee', '#ffb45a'], 34, 2.4); s.conf = Confetti(380, ((-5, 5), (-2, 9), (0, 12)), CONF, size=.07); lamp('AREA', (0, -3, 8), (0, 7, 5.5), '#ffe2c0', 900, 5)
    def frame(s, t, u):
        k = s.k; n = s.nod(); b = s.beat % 1; hop = 4 * b * (1 - b); c = np.array([.0, 7.4, 5.5 + .50 * hop]); land = 1 - .07 * math.exp(-((b if b < .5 else b - 1) / .12) ** 2); G = T(*c) @ S(s.rad / math.sqrt(land), s.rad / math.sqrt(land), s.rad * land); sp = .25 * t + .2; at(s.ea, G @ R('z', sp)); s.beams.frame(s.beat, k, .8, .4); s.conf.frame(s.t * .6)
        for o, d, yaw, ph in s.d:
            q = (s.beat + ph + .5) % 1; h = 4 * q * (1 - q) * .55; F = np.eye(4); up = unit(d * .75 + np.array([0, 0, .62])); f = unit(np.array([0, -1.0, .15]) - up * np.dot([0, -1.0, .15], up)); x = np.cross(-f, up); F[:3, 0], F[:3, 1], F[:3, 2] = -x, -f, up; F[:3, 0] = np.cross(F[:3, 1], F[:3, 2]); W = G @ T(*(d * (1.01 + .11 * h))) @ F @ R('z', yaw) @ S(.185); at(o[0], W); [at(o[1 + j], W @ T(sd * .36, 0, .93) @ R('y', sd * (.30 + .3 * h))) for j, sd in enumerate((-1, 1))]
        w = s.said('PLANET', .8); q = ease((s.t - w + .15) / .2); s.a_.pose(-1.05, -2.1, .10 * n, yaw=mix(1.5, .30, q), hy=.1 * q, hp=-.10, tilt=.06, L=(-.6, -.2, .9), R_=mix(np.array([.2, -.6, 1.2]), np.array([.68, .10, 1.36]), q), hr_='point', lid=.95, brow=1, look=(.4, .3), mouth=(.7, .95, 1)); s.b2.pose(1.36, -1.8, .16 * n, yaw=-.55, tilt=.08 * math.sin(s.beat * math.pi), hp=-.1, L=(-.66, -.05, 1.24), R_=(.66, -.05, 1.24), lid=1, brow=1, look=(-.5, .5), mouth=(.75, .95, 1)); e = ease(u); s.cam((.2 - .3 * e, -7.2 + .5 * e, 1.25), (0, 0, 3.05), 25, focus=(0, 1.0, 3), f=5.0, shake=.9 * k)


def track(g, x, y, yaw, sd, col='#3a3446'):
    """A three-toed print."""
    M = T(x, y, .012) @ R('z', yaw) @ T(sd * .22, 0, 0); g.add((ball(1, 18, 8)[0] * [.13, .17, .006], ball(1, 18, 8)[1]), 'sand', col, M); [g.add((ball(1, 14, 8)[0] * [.055, .15, .006], ball(1, 14, 8)[1]), 'sand', col, M @ R('z', a) @ T(0, -.36, 0)) for a in (-.62, 0, .62)]


class Prints(Moon):
    """Theirs have a tread. These have toes."""
    def build(s):
        s.space(e=4.6, sun=(-6, 1.5, 3.2), flat=14, craters=((-7, 14, 3), (6.6, 15, 3.4), (0, 24, 5))); s.ld = Lander(False); g = Geo(); r = np.random.default_rng(4); i = 0
        for y in np.arange(-4.6, 9, .62): track(g, .30 + .55 * math.sin(y * .8), y, .35 * math.cos(y * .8), 1 if i % 2 else -1); i += 1
        for cx, cy, rr_ in ((-1.7, -1.9, .80), (1.95, -.3, .75), (-1.4, 4.6, 1.2)): [track(g, cx + rr_ * math.cos(a), cy + rr_ * math.sin(a), a, 1 if j % 2 else -1) for j, a in enumerate(np.linspace(0, TAU, int(6 + rr_ * 4), endpoint=False))]
        o = g.obj('tracks'); s.a_, s.b2 = ada(), bo(); b, M = cab(.34); s.b2.wear(b, 'body', T(0, -.70, .12)); s.sp = Speakers().add(np.eye(4), .34); s.M = T(0, -.70, .12) @ M; s.peek = [Geo().add((ball(1, 24, 16)[0] * [.62, .55, .55], ball(1, 24, 16)[1]), 'skin', '#79c25a').add(tube([[-.25, 0, .5], [-.42, 0, .95]], .04, 8), 'skin', '#79c25a').add(tube([[.25, 0, .5], [.42, 0, .95]], .04, 8), 'skin', '#79c25a').add(ball(.10, 12, 8), 'glow:ant:2.2', '#ffd24a', T(-.42, 0, 1.0)).add(ball(.10, 12, 8), 'glow:ant:2.2', '#ffd24a', T(.42, 0, 1.0)).add((ball(1, 16, 10)[0] * [.15, .08, .19], ball(1, 16, 10)[1]), 'gloss', '#f3efe6', T(-.21, -.50, .14)).add((ball(1, 16, 10)[0] * [.15, .08, .19], ball(1, 16, 10)[1]), 'gloss', '#f3efe6', T(.21, -.50, .14)).add(ball(.09, 12, 8), 'gloss', '#1a0f30', T(-.19, -.56, .14)).add(ball(.09, 12, 8), 'gloss', '#1a0f30', T(.19, -.56, .14)).obj('peek') for _ in range(3)]
    def frame(s, t, u):
        w = s.said('WAIT', 1.4); q = ease((s.t - w + .1) / .22); w2 = s.said('THOSE', 3.0); q2 = back((s.t - w2 + .15) / .25) if s.t > w2 - .15 else 0; s.ld.frame(T(-3.9, 12.5, 0) @ S(.95), 0); s.globe((4.2, 30, 15.5), 3.2, .4); st = (t * 1.5) % 1 + .001 if q < 1 else 0; x = mix(1.0, .0, ease((s.t - s.a) / max(.3, w - s.a)))
        s.a_.pose(-.95 + x, 1.05, .05 * abs(math.sin(t * 7)) * (1 - q), yaw=mix(-.9, .15, q), lean=-.10 * q, tilt=.04, hp=.30 * q * (1 - q2), hy=.1 * q, L=(-.55, -.3, .65), R_=mix(np.array([.55, -.3, .7]), np.array([.38, -.62, .52]), q), hr_='point' if q > .3 else 'open', lid=mix(.62, 1, max(q, q2)), brow=mix(.1, 1, q), tilt_b=mix(0, -.6, q), look=(mix(-.2, .15, q), mix(0, -.95, q) * (1 - q2)), mouth=(mix(.0, .18, q) + .35 * q2, .4, -.35), step=st)
        s.b2.pose(1.18 + x, 1.35, .05 * abs(math.sin(t * 7 + 1)) * (1 - q), yaw=mix(-.9, -.25, q), tilt=-.04, lean=.06, hp=.07 * q, L=(-.46, -.56, .70), R_=(.46, -.56, .70), lid=mix(.5, .98, q), brow=mix(0, .9, q), tilt_b=-.5, look=(-.1, -.9 * q), mouth=(.25 * q, .3, -.3), step=st); s.sp.p[0] = (*s.sp.p[0][:2], s.b2.B @ s.M, .34); s.sp.frame(.4 * s.k)
        for i, (o, x, y) in enumerate(zip(s.peek, (-5.0, 3.6, 5.6), (9.2, 10.0, 10.6))): p = back((s.t - w2 - .10 * i) / .3) if s.t > w2 + .10 * i else 0; at(o, T(x, y, -1.3 + 2.0 * p) @ S(1.05))
        e = ease(u); s.cam((.15, -5.6 + .3 * e, 3.1 - .3 * e), (.05, 0, 1.45 + .15 * e), 25, focus=(0, .6, 1.4), f=4.0)


class Again(Hook):
    """The first picture again; one of the guests takes the air."""
    last = True


SHOTS = dict(hook=[(Hook, 1)], land=[(Land, 1)], silent=[(Silent, 1)], boots=[(Boots, 1)], jump=[(Jump, 1)], earth=[(Room, 1)], plug=[(Plug, lambda p, b: b['t0'] + 2 * p['per']), (RoomLoud, 1)], world=[(World, 1)], prints=[(Prints, 1)], again=[(Again, 1)])
