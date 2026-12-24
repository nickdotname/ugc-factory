"""The pyramids go up on the beat: nine set-ups. Drop = the first block that slides; the turn = the song stops one block early."""
from stage import *

NOON = [(-1, '#d9a860'), (-.02, '#fff3d0'), (.10, '#bfe6e0'), (.35, '#58b9c4'), (1, '#1f7f9c')]
EVE = [(-1, '#c98a4a'), (-.02, '#ffd98f'), (.12, '#ffb35e'), (.32, '#ee7f6a'), (.65, '#6a9aa8'), (1, '#2b6f8c')]
LIME = ('#d9b87c', '#cda868', '#e3c88f', '#c19a5c')


def worker_body(skin, white='#f4ecd8', band='#c8402a', collar=('#17808a', '#f0c060', '#c8402a')):
    g = Geo(); g.add(lathe(smooth([(0, 1.02), (.20, 1.0), (.33, .93), (.355, .80), (.33, .62), (.34, .52), (0, .5)], 5), 40, .82), 'skin', rgb(skin)); v, f = lathe(smooth([(.335, .60), (.36, .56), (.41, .36), (.42, .26), (.39, .255)], 5), 110, .85); a = np.arctan2(v[:, 1], v[:, 0]); k = np.clip((.56 - v[:, 2]) / .25, 0, 1); v[:, :2] *= (1 + .045 * k * np.abs(np.sin(a * 13)))[:, None]; g.add((v, f), 'cloth', white); t = np.linspace(0, TAU, 50); g.add(tube(np.stack([.345 * np.cos(t), .345 * .83 * np.sin(t), .585 + 0 * t], 1), .042, 10, cap=False), 'cloth', band); g.add(rbox(.15, .05, .30, .02), 'cloth', band, T(0, -.375, .43) @ R('x', -.10))
    if collar:
        for j, c in enumerate(collar):
            r, z = .20 + .062 * j, 1.012 - .042 * j; n = 20 + 5 * j; [g.add(ball(.034, 8, 6), 'vinyl', c, T(r * math.cos(q), r * .84 * math.sin(q), z)) for q in np.linspace(0, TAU, n, endpoint=False)]
    return g


def headcloth(col='#f4ecd8', stripe='#17808a'):
    """A plain work headcloth knotted behind."""
    g = Geo(); v, f = ball(1, 48, 16, -.05, 1); q = v * [HA[0] * 1.06, HA[1] * 1.08, HA[2] * 1.12]; q[:, 2] = np.where(q[:, 1] < -.02, np.maximum(q[:, 2], .33), np.maximum(q[:, 2], .20 - .22 * np.clip(q[:, 1], 0, 1))); g.add((q, f), 'cloth', col); t = np.linspace(0, TAU, 50); g.add(tube(np.stack([.60 * np.cos(t), .555 * np.sin(t), .315 - .10 * np.clip(np.sin(t), 0, 1)], 1), .045, 10, cap=False), 'cloth', stripe); g.add(ball(.09, 14, 10), 'cloth', stripe, T(0, .60, .20)); [g.add(tube(smooth([(sd * .04, .62, .20), (sd * .16, .74, .02), (sd * .20, .70, -.22)], 5), [.05] * 10 + [.03], 8, flat=.4), 'cloth', stripe) for sd in (-1, 1)]; return g


def shaved(col='#1d120c'): v, f = ball(1, 40, 14, .15, 1); return Geo().add((v * [HA[0] * 1.012, HA[1] * 1.015, HA[2] * 1.02] + [0, .02, .0], f), 'hair', col)


def worker(skin='brown', cloth='#f4ecd8', stripe='#17808a', band='#c8402a', hair=False, bearded=False, woman=False, eye='#2f1c10', head=None):
    h = head if head else [hair_cap('#120b08', 'braid') if woman else (shaved() if hair else headcloth(cloth, stripe))]
    return Toy(skin=SK[skin], eye=eye, brow='#120b08', browk=.03, nose=.95, torso=robe('#f4ecd8', GOLD) if woman else worker_body(SK[skin], cloth, band), head=h, jaw=[beard('#120b08', .10, .7)] if bearded else [], legs=None if woman else {}, cuff=GOLD)


def crew(stripes=('#17808a', '#c8402a', '#f0c060')):
    out = []
    for i, (sk, st) in enumerate((('brown', 0), ('deep', 1), ('tan', 2), ('dark', 0), ('olive', 1))): c = stripes[st % len(stripes)]; out.append(extra(SK[sk], worker_body(SK[sk], band=c), [headcloth('#f4ecd8', c)] if i != 2 else [shaved()], mouth=(.7, .8, .8)))
    return out


def block(sx=2.0, sy=2.0, sz=1.5, col='#e6cf9c', mark=None):
    g = Geo(); g.add(rbox(sx, sy, sz, .10), 'stone', col, T(0, 0, sz / 2))
    if mark:                                         # the gang's painted mark: a cup, a wave, bars
        y = -sy / 2 - .012; M = T(0, y, sz * .5) @ R('x', math.pi / 2)
        if mark == 'cup': g.add(tube(smooth([(-.30, .34, 0), (-.27, -.05, 0), (-.10, -.24, 0), (.10, -.24, 0), (.27, -.05, 0), (.30, .34, 0)], 5), .045, 6, flat=.4), 'cloth', '#a8301e', M); g.add(tube([[-.36, .34, 0], [.36, .34, 0]], .045, 6, flat=.4), 'cloth', '#a8301e', M); g.add(tube([[-.2, -.40, 0], [.2, -.40, 0]], .045, 6, flat=.4), 'cloth', '#a8301e', M); [g.add(tube(smooth([(x, .44, 0), (x + .05, .54, 0), (x - .03, .64, 0)], 4), .03, 6, flat=.4), 'cloth', '#a8301e', M) for x in (-.16, .02, .2)]
        elif mark == 'bars': [g.add(rbox(.10, h, .03, .01), 'cloth', '#a8301e', M @ T(-.36 + .18 * i, 0, 0)) for i, h in enumerate((.25, .5, .8, .42, .62))]
    return g


def sledge(L=2.8, W=1.5):
    g = Geo()
    for sd in (-1, 1): g.add(tube(smooth([(-L / 2 - .5, sd * W / 2, .55), (-L / 2 - .15, sd * W / 2, .18), (-L / 2 + .4, sd * W / 2, .12), (L / 2, sd * W / 2, .12)], 6), .12, 10), 'wood', '#8a5428')
    for x in np.linspace(-L / 2 + .2, L / 2 - .2, 5): g.add(tube([[x, -W / 2 - .1, .27], [x, W / 2 + .1, .27]], .08, 8), 'wood', '#a9682f', jitter=.15)
    return g


def steps(g, cx, cy, base, n, h, top=0, cols=LIME, sz=1.5, z0=0.0, front=True):
    """A pyramid of n courses (from course `top` down), blocks only where they show. -> the top's height"""
    r = np.random.default_rng(5)
    for k in range(n - top):
        w = base * (1 - k / n); m = max(1, int(round(w / sz))); q = w / m; z = z0 + k * h
        for i in range(m):
            for sd in ((-1, 1) if not front else (-1,)): g.add(rbox(q * .985, 1.2, h * .985, .06), 'stone', cols[r.integers(4)], T(cx - w / 2 + q * (i + .5), cy + sd * (w / 2 - .6), z + h / 2), jitter=.10)
            for sd in (-1, 1): g.add(rbox(1.2, q * .985, h * .985, .06), 'stone', cols[r.integers(4)], T(cx + sd * (w / 2 - .6), cy - w / 2 + q * (i + .5), z + h / 2), jitter=.10)
    w = base * (1 - (n - top) / n); g.add(rbox(max(.3, w + base / n - .4), max(.3, w + base / n - .4), .2, .03), 'stone', cols[0], T(cx, cy, z0 + (n - top) * h - .11)); return z0 + (n - top) * h


def palm(g, x, y, h=5.0, lean=.3):
    t = np.linspace(0, 1, 9); p = np.stack([x + lean * h * .3 * t ** 2, y + 0 * t, h * t], 1); g.add(tube(p, .20 - .07 * t, 12), 'wood', '#8a6238')
    for z in np.linspace(.3, h - .3, 12): q = z / h; g.add(lathe([(.21 - .07 * q, -.05), (.26 - .07 * q, .05), (.20 - .07 * q, .07)], 14), 'wood', '#76502c', T(x + lean * h * .3 * q ** 2, y, z))
    top = p[-1]
    for a in np.linspace(0, TAU, 11, endpoint=False):
        s = np.linspace(0, 1, 9); L = 2.0; path = top + np.stack([math.cos(a) * L * s, math.sin(a) * L * s, .65 * np.sin(s * 2.6) - 1.0 * s ** 2], 1); g.add(tube(path, .035, 6), 'vinyl', '#4e7a34'); b = np.repeat(path[1:], 9, 0); side = np.array([-math.sin(a), math.cos(a), 0]); sg = np.tile([-1, 1, -1, 1, -1, 1, -1, 1, 1], 8)[:, None]; g.add(spikes(b, side * sg + np.array([math.cos(a), math.sin(a), 0]) * .7 + [0, 0, -.25], .62, .05), 'vinyl', '#5f9440', jitter=.1)
    return g


class Egypt(Shot):
    def day(s, stops=NOON, sun='#ffe2b0', e=3.4, at_=(-5, -5, 6), fill=300): bpy.context.scene.view_settings.exposure = .15; sky(stops, 1.0, light=.55); lamp('SUN', at_, (0, 0, 0), sun, e, .03); lamp('AREA', (5, -6, 4), (0, 0, 2), '#6fd0e0', fill, 5); lamp('AREA', (-3, -6, 4), (0, -1, 1.5), '#ffe6c0', 260, 3); ground('#d3a45e', flat=9)
    def ropes(s, n): s.rp = [Dyn(lambda a, b, sag: [(tube(np.linspace(0, 1, 9)[:, None] * (np.array(b) - np.array(a)) + np.array(a) - np.array([0, 0, 1]) * (np.sin(np.linspace(0, math.pi, 9)) * sag)[:, None], .045, 6), 'hair', '#caa25c')], (0, 0, 0), (1, 0, 0), .1) for _ in range(n)]


def war_drum(r=1.0, col='#c8402a'):
    """The biggest drum in Egypt, its skin to the camera: (shell, skin)."""
    g = Geo(); M = R('x', math.pi / 2); g.add(lathe(smooth([(r * .86, -.75), (r * 1.02, -.6), (r * 1.10, -.1), (r * 1.02, .22), (r * .95, .27)], 5), 48), 'wood', '#8a4a26', M)
    for z in (-.55, .20): t = np.linspace(0, TAU, 50); g.add(tube(np.stack([r * 1.05 * np.cos(t), r * 1.05 * np.sin(t), z + 0 * t], 1), .07, 8, cap=False), 'gold', GOLD, M)
    for a in np.linspace(0, TAU, 14, endpoint=False): g.add(tube([[r * 1.09 * math.cos(a), r * 1.09 * math.sin(a), .16], [r * 1.12 * math.cos(a + .22), r * 1.12 * math.sin(a + .22), -.5]], .03, 6), 'hair', '#e6cf9c', M)
    k = Geo(); k.add(lathe([(0, .27), (r * .97, .27)], 44), 'leather', '#f0e0bc', M); t = np.linspace(0, TAU, 44); k.add(tube(np.stack([r * .66 * np.cos(t), r * .66 * np.sin(t), .28 + 0 * t], 1), .05, 6, flat=.3, cap=False), 'cloth', col, M)
    for a in np.linspace(0, TAU, 8, endpoint=False): k.add(tube([[r * .30 * math.cos(a), r * .30 * math.sin(a), .285], [r * .52 * math.cos(a), r * .52 * math.sin(a), .285]], [.10, .02], 6, flat=.3), 'cloth', '#17808a', M)
    return g, k


class Hook(Egypt):
    """The payoff first: the whole pyramid, a course a kick, the band on a block that slides, everybody dancing."""
    last = False
    def build(s):
        s.day(EVE, '#ffd09a', 3.6, (-5, -5, 4.6)); lamp('AREA', (-3.2, -8.4, 4.2), (-.7, -3.7, 1.4), '#ffe2c0', 260, 2.4); g = Geo(); s.top = steps(g, -.4, 16, 23, 13, 1.42, top=2, sz=1.7); [palm(g, x, y, h, l) for x, y, h, l in ((-7.4, 5.5, 5.6, .4), (8.0, 6.8, 6.0, -.4))]; g.obj('giza'); b = block(4.4, 2.0, 2.3, '#d9b87c', 'bars'); b.merge(sledge(5.0, 1.6), T(0, 0, -.32)); s.b_ = b.obj('block'); s.dy, s.ni = dylan(), nick(); s.drum = drumkit('#c8402a').obj('drum'); st = Geo().add(tube([[0, 0, -.1], [0, 0, .62]], .026, 8), 'wood', '#e0b070'); st.add(ball(.06, 10, 8), 'cloth', '#f4ecd8', T(0, 0, .63)); s.ni.hold('L', st, R('x', .5)); s.ni.hold('R', st, R('x', .5)); s.dy.wear(lyre('#c8402a'), 'body', T(-.05, -.46, .66) @ R('y', 1.02) @ T(0, 0, -.12) @ S(.78))
        s.cr = Crowd(crew(), box_spots(84, -6.8, 7.2, -1.9, 5.2, seed=3, avoid=((-2.2, 5.2, .2, 3.6),)), face=(0, -40)); s.fly = [(block(1.2, 1.2, 1.15, LIME[i % 4]).obj('fly'), (-1) ** i * (5 + .8 * i), i) for i in range(12)]; s.w = worker('deep', stripe='#17808a', band='#17808a', head=[headcloth('#f4ecd8', '#17808a')]); s.beams = Beams([(-7.6, 9, .3), (8.4, 9, .3)], ['#ffe2a0', '#7fe6ee'], 34, 2.6); s.conf = Confetti(520, ((-6, 6), (-5, 9), (0, 13)), ('#f0c060', '#17808a', '#c8402a', '#f3e6c8'), size=.075); s.dust = Dust(24, '#e0b878', .13)
    def frame(s, t, u):
        k = s.k; n = s.nod(); hit = s.b['hit']; on = 1.0 if s.t > hit - .06 else (.45 if not s.last else .15); sw = math.sin(s.beat * math.pi); a = s.beat * TAU; q = s.beat % 1; m = int(s.beat); s.cr.frame(s.beat, .7 + .5 * on, up=.5 + .5 * on); s.beams.frame(s.beat, k, .8 * on, .4); s.conf.o.hide_render = on < 1; s.conf.frame(s.t)
        for o, x, i in s.fly:                         # four new blocks on every kick, up and over onto the top course
            up = (m - i // 4) % 3; e = ease(min(1, (q + up) / 1.1)) if up < 2 else 0; slot = (i % 4 - 1.5) * 1.25; at(o, T(mix(x, slot - .4, e), mix(7.5, 13.9, e), mix(.1, s.top, e) + 3.6 * math.sin(math.pi * e)) @ R('z', e * 3.14) if up < 2 else T(slot - .4, 13.9, s.top + .08 * k))
        x = 1.5 + .22 * math.sin(s.beat * math.pi / 2) ; at(s.b_, T(x, 1.9, .32 + .05 * n) @ R('y', .02 * sw)); z = 2.62 + .05 * n; at(s.drum, T(x + .95, 1.65, z) @ S(.72))
        s.ni.pose(x + .95, 2.3, z + .40, scale=1.12, squash=1 - .06 * n, hr=.12 * sw, L=(-.52, -.46, 1.0 + .3 * max(0, math.sin(a))), R_=(.52, -.46, 1.0 + .3 * max(0, -math.sin(a))), hl='fist', hr_='fist', lid=.7, low=.5, brow=.8, mouth=(.6 + .3 * n, .9, 1)); s.dy.pose(x - 1.05, 1.5, z + .10 * n, scale=1.12, yaw=.1, tilt=-.10 * sw, squash=1 - .06 * n, hr=.15 * sw, L=(-.12 + .04 * math.sin(a), -.60, .62 + .1 * math.sin(a)), R_=(.62, -.56, 1.06), hl='fist', hr_='fist', lid=.62, low=.6, brow=.6, mouth=(.55 + .3 * n, .95, 1))
        s.dust.frame([((i - 11.5) * .25 - .4, 13.2, s.top + .1, .45 * (1 - q)) for i in range(24)]); w = s.said('TOP' if s.last else 'BEAT', 1.6); q2 = back((s.t - w + .12) / .22) if s.t > w - .12 else 0; out = ease((s.z - s.t) / .45) if s.last else 1; q2 *= out; dance = 1.0 if s.last and s.t > w + .7 else 0; mo = s.talk(.8, .7)
        s.w.pose(-.78, -3.75, (.06 + .10 * dance * out) * n, yaw=.14 - .1 * q2, tilt=(.07 + .08 * dance * out) * sw, squash=1 - .06 * n + .05 * q2, hy=.05, hp=-.05 - .1 * q2, hr=(.08 + .08 * dance * out) * sw, L=mix(np.array([-.55, -.35, .72]), np.array([-.70, -.05, 1.24 + .1 * n]), q2), R_=mix(np.array([.58, -.35, 1.0 + .1 * n]), np.array([.70, .05, 1.30 + .1 * n]), q2), look=(.25, .1), lid=mix(.78, 1 - .3 * dance, q2) * s.blink(.35), low=.35, brow=.45 + .6 * q2 + .2 * mo[0], mouth=(max(mo[0], .9 * q2 * (s.t < w + .5), .5 * dance * out * (.5 + .5 * n)), mo[1], .9)); e = ease(1 - u) if s.last else ease(u); s.cam((.50 - .45 * e, -7.9 + .45 * e, 1.18), (.0, 0, 2.75), 25, focus=(-.7, -4.2, 1.5), f=3.0, shake=.6 * k * on)


class Stuck(Egypt):
    """The block, and four people it does not care about."""
    slide = False
    def build(s):
        s.day(fill=200); g = Geo(); steps(g, 2, 22, 18, 12, 1.25, top=9); [palm(g, *q) for q in ((-5.4, 7, 5.4, .4), (5.6, 9, 5.0, -.3))]; g.obj('far'); b = block(2.6, 2.1, 2.1, '#e6cf9c'); b.merge(sledge(3.3, 1.7), T(0, 0, -.32)); s.b_ = b.obj('block'); s.w = [worker('brown', stripe='#c8402a', bearded=True), worker('dark', stripe='#17808a', hair=True), worker('tan', stripe='#f0c060')]; s.ropes(2); rr = np.random.default_rng(4); ks = crew(); s.push = [([put(m) for m in ks[i % 5]], -1.95 - .62 * (i // 3) + rr.normal(0, .06), .1 + .85 * (i % 3) + rr.normal(0, .06), (0, 1, 1, 2, 2, 2, 3, 3, 3, 3, 3, 3, 4, 4, 4, 4, 4, 4)[i], rr.uniform(0, 1)) for i in range(18)]; s.dust = Dust(14, '#d9a860', .14); s.bird = Geo().add((ball(1, 16, 10)[0] * [.16, .24, .15], ball(1, 16, 10)[1]), 'vinyl', '#f6f1e2').add(ball(.11, 14, 10), 'vinyl', '#f6f1e2', T(0, -.22, .15)).add(tube([[0, -.31, .14], [0, -.52, .10]], [.03, .008], 6), 'vinyl', '#e08a2a').obj('bird')
    def frame(s, t, u):
        g = .5 + .5 * math.sin(s.t * 11); at(s.b_, T(.35 + .012 * math.sin(s.t * 40), .9, .32)); at(s.bird, T(.75, .5, 2.62 + .05 * abs(math.sin(s.t * 9))) @ R('z', .6 * math.sin(s.t * 2.2)))
        n = (s.t - s.a) / s.per                      # one more row of helpers every beat; the block has not noticed
        for o, x, y, k, ph in s.push:
            q = n - k * .95; on = q > 0; e = back(min(1, q / .45)) if on else 0; h = .045 * math.sin(s.t * 17 + ph * 9)
            for m in o: m.hide_render = not on
            W = T(mix(x - 3.2, x, min(1, e)) + h, y, .10 * abs(math.sin(s.t * 11 + ph * 6)) * (q < .5)) @ R('z', 1.45) @ R('x', .42 + h); at(o[0], W); [at(o[1 + i], W @ T(sd * .36, 0, .93) @ R('y', sd * .10) @ R('x', 1.45)) for i, sd in enumerate((-1, 1))]
        s.w[0].pose(-9.35, -.15, yaw=1.25, lean=-.50, squash=1 - .03 * g, L=(-.2, -.66, 1.0), R_=(.2, -.66, 1.05), lid=.12, slant=.4, brow=-.4, tilt_b=1, mouth=(.35 + .15 * g, 1, -.8), hr=.05 * g, step=.1 + .02 * g); s.w[1].pose(.40, -1.75, -.02, yaw=.12, lean=.30, tilt=.12, L=(-.45, -.5, .50), R_=(.30, -.55, .55), lid=.42, brow=-.1, tilt_b=-.9, mouth=(.55 + .3 * math.sin(s.t * 8), .3, -.2), hp=.2, look=(.1, -.2)); s.w[2].pose(1.55, -1.0, yaw=-.35, tilt=-.08, L=(-.25, -.45, 1.12), R_=(.42, -.38, .62), hl='point', lid=.62 * s.blink(.4), brow=mix(.1, .9, ease(u * 2)), tilt_b=.3, mouth=(0, .4, -.6), look=(-.4, .2), hr=-.15); [r.set((0, 0, 0), (.1, 0, 0), .0) for r in s.rp]; s.cam((.7 - .9 * ease(u), -5.4 - 1.5 * ease(u), 1.35 + .5 * u), (.35 - .9 * ease(u), 0, 1.85), 25, focus=(-.2, -.9, 1.5), f=4.0)


class Drummer(Egypt):
    """Red and Blue arrive with a drum. On the word, the drop: it slides, with everybody on it."""
    def build(s):
        s.day(EVE, '#ffd09a', 4.8, (-5, -4, 4.5)); g = Geo(); steps(g, 5, 24, 20, 12, 1.25, top=6); [palm(g, *q) for q in ((-6.4, 7, 5.4, .4), (6.6, 6, 5.0, -.3))]; g.obj('far'); b = block(2.4, 2.0, 1.9, '#e6cf9c', 'bars'); b.merge(sledge(3.2, 1.6), T(0, 0, -.32)); s.b_ = b.obj('block'); s.dy, s.ni = dylan(), nick(); s.drum = drumkit('#c8402a').obj('drum'); st = Geo().add(tube([[0, 0, -.1], [0, 0, .62]], .026, 8), 'wood', '#e0b070'); st.add(ball(.06, 10, 8), 'cloth', '#f4ecd8', T(0, 0, .63)); s.ni.hold('L', st, R('x', .5)); s.ni.hold('R', st, R('x', .5)); s.dy.wear(lyre('#c8402a'), 'body', T(-.05, -.46, .66) @ R('y', 1.02) @ T(0, 0, -.12) @ S(.78)); s.w = [worker('brown', stripe='#c8402a', bearded=True), worker('dark', stripe='#17808a', hair=True)]; s.cr = Crowd(crew(), box_spots(26, -5, 5, 4.0, 9, seed=6), face=(0, -20)); s.dust = Dust(30, '#f0d6a0', .30); s.conf = Confetti(160, ((-4, 4), (-3, 6), (0, 7)), ('#f0c060', '#17808a', '#c8402a', '#f3e6c8'))
    def frame(s, t, u):
        d = s.t - s.p['drop']; go = d > 0; k = s.k if go else 0; n = s.nod() if go else 0; hits = max(0, d) / s.per; x = -1.1 + (math.floor(hits) + ease((hits % 1) / .45)) * .95 if go else -1.1; a = s.beat * TAU; en = ease((s.t - s.a) / .4); s.conf.o.hide_render = not go; s.conf.frame(s.t)
        at(s.b_, T(x, 1.9, .32) @ R('y', -.05 * n)); at(s.drum, T(mix(4, .55, en), -1.15, 0) @ S(.72)); wind = ease((d + .45) / .3) if not go else 0; sm = lambda q: 1.02 + (.40 * wind if not go else .28 * max(0, q))
        s.ni.pose(mix(4, .55, en), -.45, .42, squash=1 - .06 * n, hr=.12 * math.sin(s.beat * math.pi), hp=.08 * n, L=(-.58, -.44, sm(math.sin(a))), R_=(.58, -.44, sm(-math.sin(a))), hl='fist', hr_='fist', lid=.7 * s.blink(.2), low=.5 * go, slant=.4 * (not go), brow=.6 * wind + .5 * n, mouth=(.15 + .5 * go, .8, .9), look=(0, -.1)); s.dy.pose(mix(-4, -1.05, en), -1.2, .10 * n, yaw=.25, tilt=.12 * math.sin(s.beat * math.pi) * go, squash=1 - .06 * n, hr=.15 * math.sin(s.beat * math.pi) * go, L=(-.12 + .04 * math.sin(a) * go, -.60, .62 + .1 * math.sin(a) * go), R_=(.62, -.56, 1.06), hl='fist', hr_='fist', lid=.62 * s.blink(.7), low=.5, brow=.5, mouth=(.4 * go + .2 * n, .9, 1), look=(.4, 0))
        for i, w in enumerate(s.w): w.pose(x - .55 + 1.1 * i, 1.7, 2.24 + .12 * n * go, L=(-.62, -.1, 1.32 if go else .5), R_=(.62, -.1, 1.32 if go else .5), lid=1.0 if go and d < .5 else .7, brow=1.0 if go else -.2, mouth=(.9, .9, 1) if go else (0, .4, -.5), tilt=-.10 * n * go, hr=.1 * math.sin(s.beat * math.pi) * go)
        s.cr.frame(s.beat, 1.1 * go, up=1.0 * go, freeze=not go); s.dust.frame([(x + 1.5 + .12 * i, 1.0 + (i % 5) * .4, .15 + .1 * (i % 3), .42 * (1 - hits % 1)) for i in range(24)] if go else []); e = ease(u); s.cam((.35 - .5 * e, -5.5 + .4 * e, 1.45), (.0, 0, 2.05), 25, focus=(0, -1.2, 1.5), f=2.8, shake=1.1 * k + (2 * math.exp(-d / .1) if go else 0))


class Slide(Egypt):
    """The drop: two and a half tons go by, a yard a kick, with the band on top."""
    def build(s):
        s.day(EVE, '#ffd09a', 3.8, (-5, -5, 4.5)); g = Geo(); steps(g, 7, 26, 20, 12, 1.25, top=6); [palm(g, *q) for q in ((-7.4, 9, 5.4, .4), (8.6, 9, 5.0, -.3))]; [g.add(tube([[x, -1.2, .05], [x, 3.4, .05]], .13, 10), 'wood', '#a9682f', jitter=.2) for x in np.arange(-9, 10, .9)]; g.obj('far'); b = block(4.3, 2.3, 1.7, '#d9b87c', 'cup'); b.merge(sledge(5.0, 1.8), T(0, 0, -.32)); s.b_ = b.obj('block'); s.dy, s.ni = dylan(), nick(); s.drum = drumkit('#c8402a').obj('drum'); st = Geo().add(tube([[0, 0, -.1], [0, 0, .62]], .026, 8), 'wood', '#e0b070'); st.add(ball(.06, 10, 8), 'cloth', '#f4ecd8', T(0, 0, .63)); s.ni.hold('L', st, R('x', .5)); s.ni.hold('R', st, R('x', .5)); s.dy.wear(lyre('#c8402a'), 'body', T(-.05, -.46, .66) @ R('y', 1.02) @ T(0, 0, -.12) @ S(.78)); s.w = [worker('brown', stripe='#c8402a', bearded=True), worker('dark', stripe='#17808a', hair=True), worker('olive', woman=True)]; s.ropes(2); s.cr = Crowd(crew(), box_spots(34, -7, 7, 4.2, 9, seed=6), face=(0, -20)); s.dust = Dust(30, '#d9a860', .16); s.conf = Confetti(260, ((-5, 5), (-3, 7), (0, 8)), ('#f0c060', '#17808a', '#c8402a', '#f3e6c8'))
    def frame(s, t, u):
        d = max(0, s.t - s.p['drop']); h = d / s.per; q = ease((h % 1) / .5); x = -1.5 + (math.floor(h) + q) * 1.15; n = s.nod(); k = s.k; a = s.beat * TAU; sw = math.sin(s.beat * math.pi); z = 2.02 + .05 * n; jolt = .06 * math.sin(math.pi * min(1, (h % 1) / .5)); s.conf.frame(s.t); at(s.b_, T(x, 1.1, .32 + .03 * n) @ R('y', jolt)); at(s.drum, T(x + .95, .85, z) @ S(.66))
        s.ni.pose(x + .95, 1.45, z + .36, squash=1 - .06 * n, hr=.12 * sw, L=(-.52, -.46, 1.0 + .3 * max(0, math.sin(a))), R_=(.52, -.46, 1.0 + .3 * max(0, -math.sin(a))), hl='fist', hr_='fist', lid=.7, low=.5, brow=.8, mouth=(.6 + .3 * n, .9, 1)); s.dy.pose(x - .95, .55, z + .10 * n, yaw=.2, tilt=-.10 - .08 * sw, squash=1 - .06 * n, hr=.15 * sw, L=(-.12 + .04 * math.sin(a), -.60, .62 + .1 * math.sin(a)), R_=(.62, -.56, 1.06), hl='fist', hr_='fist', lid=.62, low=.6, brow=.6, mouth=(.55 + .3 * n, .95, 1), look=(.3, 0))
        for i, w in enumerate(s.w): px = x + (3.0, 3.75, -3.1)[i]; w.pose(px, (.2, 1.5, .1)[i], .04 * n, yaw=(1.1, 1.0, 1.1)[i], lean=(-.30, -.30, .30)[i] * (.4 + .6 * (1 - q)), L=(-.30, .30 if i < 2 else -.6, .95), R_=(.30, .10 if i < 2 else -.6, 1.0), hl='fist' if i < 2 else 'open', hr_='fist' if i < 2 else 'open', lid=1, brow=1, mouth=(.8, .9, .9), step=(h * .5 + .3 * i) % 1 + .001, look=(-.4, 0))
        for i, r in enumerate(s.rp): r.set((x + 2.4, .4 + 1.2 * i, .6), (x + 2.95 + .7 * i, .25 + 1.2 * i, .96), .05)
        s.cr.frame(s.beat, 1.15); s.dust.frame([(x - 2.4 - .16 * i, -.1 + (i % 6) * .45, .16 + .12 * (i % 3) + .2 * (h % 1), (.30 + .012 * i) * (1 - (h % 1) * .8)) for i in range(28)]); s.cam((.4 + .5 * x * .5, -6.6, 1.25), (.15 + .25 * x, 0, 2.55), 25, focus=(x, 0, 2), f=3.5, shake=1.0 * k + 2.2 * math.exp(-d / .1))


class Wet(Egypt):
    """A line of blocks up the ramp, one step a kick; a jar of water in front; the biggest drum in Egypt."""
    def build(s):
        s.day(EVE, '#ffcf98', 5.0, (5, -4, 4.6)); g = Geo(); steps(g, -3, 21, 24, 13, 1.25, top=5); g.obj('far'); v = np.array([[-20, 1.2, 0], [20, 1.2, 7.2], [20, 4.6, 7.2], [-20, 4.6, 0], [20, 1.2, 0], [20, 4.6, 0]], float); rp = Geo().add((v, np.array([[0, 1, 2, 3], [0, 4, 1, 1], [3, 2, 5, 5]])), 'sand', '#d2a564'); rp.obj('ramp'); s.sl = math.atan2(7.2, 40); wet = Geo().add(rbox(9, 1.5, .02, .009), 'gloss', '#8a5f30'); at(wet.obj('wet'), T(-1.2, 2.2, 3.40) @ R('y', -s.sl)); b = block(1.6, 1.5, 1.3); b.merge(sledge(2.2, 1.2), T(0, 0, -.32)); m = b.mesh('b'); s.bl = [put(m) for _ in range(7)]; s.cr = Crowd(crew(), [(0, 0, 0)] * 12); s.w = [worker('brown', stripe='#17808a'), worker('olive', woman=True)]; j = Geo(); amphora(j, 0, 0, .9, '#17808a', '#f3e6c8'); s.w[0].hold('R', j, T(0, 0, .55) @ R('x', 2.2)); s.drops = [Geo().add(ball(.05, 8, 6), 'gloss', '#9fe0ea').obj('drop')] ; m = s.drops[0].data; s.drops += [put(m) for _ in range(45)]; dg, dk = war_drum(.98); s.DM = T(1.30, -1.35, 1.12); at(dg.obj('shell'), s.DM); s.skin = dk.obj('skin'); ml = Geo().add(tube([[0, 0, -.15], [0, 0, .75]], .035, 8), 'wood', '#a9682f'); ml.add(ball(.14, 14, 10), 'cloth', '#c8402a', T(0, 0, .80)); s.w[1].hold('L', ml, R('x', .8)); s.w[1].hold('R', ml, R('x', .8))
    def frame(s, t, u):
        k = s.k; n = s.nod(); st = math.floor(s.beat) + ease((s.beat % 1) / .4)
        for i, o in enumerate(s.bl): x = -9 + ((i * 2.9 + st * .8) % 20.3); at(o, T(x, 2.9, 3.6 + x * .18 + .32) @ R('y', -s.sl))
        for i, q in enumerate(s.cr.p): x = -9 + (((i // 2) * 2.9 * 1.0 + 1.35 + st * .8) % 20.3); q['x'], q['y'], q['z'], q['yaw'] = x, 2.5 + .8 * (i % 2), 3.6 + x * .18, 1.2; q['kind'] = 1
        s.cr.frame(s.beat, .7, up=.5); w = s.said('HARDER', 1.6); up = ease((s.t - w + .1) / .25); s.w[0].pose(-.95, -1.5, .06 * n, yaw=.55, tilt=.14, squash=1 - .06 * n, L=(-.55, -.3, .7), R_=(.60, -.42, 1.12), hr_='fist', lid=.7 * s.blink(.2), low=.4, brow=.5, mouth=(.4 + .3 * n, .9, 1), look=(.3, -.2)); a = s.beat * TAU; big = 1 + .5 * up; s.w[1].pose(1.30, -.55, .95 + .10 * n * big, yaw=-.05, tilt=.10 * big * math.sin(s.beat * math.pi), lean=-.12 * n, squash=1 - .06 * n, hr=.12 * math.sin(s.beat * math.pi), L=(-.58, -.42, 1.02 + .30 * big * max(0, math.sin(a))), R_=(.58, -.42, 1.02 + .30 * big * max(0, -math.sin(a))), hl='fist', hr_='fist', lid=mix(.62, .85, up), slant=.3 * up, low=.5, brow=mix(.3, 1, up), mouth=(.3 + .3 * n + .3 * up, .95, 1)); at(s.skin, s.DM @ T(0, -.10 * k * big, 0) @ S(1 + .02 * k, 1, 1 + .02 * k))
        for i, o in enumerate(s.drops): q = (s.t * 1.9 + i / 46) % 1; a = i * 2.4; at(o, T(-.10 + .75 * q + .10 * math.cos(a), -2.0 + .12 * math.sin(a), 1.35 - 1.6 * q * q + .15 * q) @ S(1 - .4 * q))
        e = ease(u); s.cam((-.35 + .5 * e, -5.4 + .3 * e, 1.45), (.05, 0, 2.15), 25, focus=(0, -1.6, 1.5), f=3.2, shake=.7 * k + 1.0 * k * up)


class Louder(Wet):
    """The drum, all the way."""
    def frame(s, t, u): Wet.frame(s, t, u); e = ease(u); s.cam((1.65 - .5 * e, -5.1 + .5 * e, 1.7), (1.22, 0, 2.05), 27, focus=(1.3, -1.6, 1.8), f=2.8, roll=-.05 + .08 * e, shake=2.2 * s.k)


class Names(Egypt):
    """The Drunkards of Menkaure: bread, beer jars, and a painted cup on their block."""
    def build(s):
        s.day(EVE, '#ffc888', 4.6, (-5, -4, 3.8)); g = Geo(); steps(g, 4, 23, 22, 12, 1.25, top=4); [palm(g, *q) for q in ((-5.6, 6, 5.4, .3), (5.9, 7, 5, -.3))]; [amphora(g, x, y, 1.1, c, '#1d1a1a' if i % 2 else '#f3e6c8', tilt=tl) for i, (x, y, c, tl) in enumerate(((-2.2, -1.3, '#c8402a', 0), (-2.7, -.6, '#17808a', 0), (2.3, -1.2, '#c8402a', 0), (2.8, -.5, '#d99a35', 0), (1.9, -2.2, '#17808a', 1.35)))]; g.obj('far'); s.b_ = block(4.2, 1.8, 2.5, '#efdcae', None).obj('block'); at(s.b_, T(0, 1.2, 0)); m = Geo(); q = block(2.0, 1, 1.5, mark='cup'); s.mk = Geo().merge(q).obj('mk'); s.mk.hide_render = False; at(s.mk, T(0, .72, 1.02) @ S(1.0, .82, 1.0)); s.w = [worker('deep', stripe='#c8402a', bearded=True), worker('tan', stripe='#c8402a', hair=True), worker('brown', stripe='#c8402a')]; cup = Geo(); cup.add(lathe(smooth([(0, -.14), (.11, -.13), (.14, 0), (.15, .16), (.125, .15), (0, .06)], 4), 24), 'vinyl', '#d99a35'); cup.add(lathe(smooth([(.13, .13), (.12, .20), (0, .23)], 4), 20), 'cloth', '#fffaf0'); [w.hold('R', cup, T(0, -.06, .12) @ R('x', math.pi / 2)) for w in s.w]; s.cr = Crowd(crew(('#c8402a',)), box_spots(18, -5, 5, 3.2, 7, seed=4), face=(0, -20))
    def frame(s, t, u):
        k = s.k; sw = math.sin(s.beat * math.pi); n = s.nod(); s.cr.frame(s.beat, 1.0); w = s.said('REAL', 1.8); q = ease((s.t - w + .1) / .2)
        for i, (a, x, y) in enumerate(zip(s.w, (0, -1.45, 1.45), (-1.7, -1.0, -1.0))): sd = (1, -1, 1)[i]; a.pose(x + .10 * sw, y, .07 * n, tilt=.20 * sw + .04 * sd, squash=1 - .06 * n, hr=.24 * math.sin(s.beat * math.pi + .6 * i), hy=-.1 * x, L=(-.62, -.15, .95) if i != 1 or q < .1 else mix(np.array([-.62, -.15, .95]), np.array([-.35, -.2, 1.42]), q), R_=(.55, -.35, 1.12 + .22 * n), hr_='fist', lid=(.48, .55, .40)[i], low=.6, brow=(.6, -.1, .8)[i], tilt_b=(-.4, .2, -.6)[i], mouth=(.35 + .5 * abs(math.sin(s.beat * math.pi / 2 + i)), .95, 1.0), look=(0, 0))
        s.cam((.6 * math.sin(u * 2 - 1), -5.6 + .5 * u, 1.35), (0, 0, 1.95), 25, focus=(0, -1.9, 1.5), f=2.8, roll=.05 * sw, shake=.7 * k)


class Rise(Egypt):
    """Two million blocks: a course a beat, the sun going round behind it."""
    def build(s):
        bpy.context.scene.view_settings.exposure = .15; sky(EVE, 1.0, light=.55); s.sun = lamp('SUN', (-6, -5, 4), (0, 0, 0), '#ffd8a0', 5.0, .03); lamp('AREA', (0, -9, 10), (0, 10, 4), '#ffe6c0', 1100, 8); ground('#d3a45e', flat=30); s.crs = []
        for k in range(12):
            g = Geo(); w = 21 * (1 - k / 12); m = max(1, round(w / 1.45)); q = w / m; r = np.random.default_rng(k)
            for i in range(m): g.add(rbox(q * .985, 1.2, 1.23, .06), 'stone', LIME[r.integers(4)], T(-w / 2 + q * (i + .5), -w / 2 + .6, .62), jitter=.1); [g.add(rbox(1.2, q * .985, 1.23, .06), 'stone', LIME[r.integers(4)], T(sd * (w / 2 - .6), -w / 2 + q * (i + .5), .62), jitter=.1) for sd in (-1, 1)]
            g.add(rbox(w - .6, w - .6, .2, .03), 'stone', LIME[0], T(0, 0, 1.13)); s.crs.append(g.obj('course'))
        g = Geo(); [palm(g, *q) for q in ((-8.6, 0, 5.4, .3), (8.8, 1, 5, -.3), (-11, 4, 6, .2), (11.4, 5, 5.6, -.2))]; g.obj('palms'); s.cr = Crowd(crew(), box_spots(190, -9.5, 9.5, -7.5, 1.2, seed=9, gap=.9), face=(0, 12)); s.conf = Confetti(700, ((-10, 10), (-7, 10), (0, 15)), ('#f0c060', '#17808a', '#c8402a', '#f3e6c8'), size=.09); s.beams = Beams([(-9, 8, .3), (9, 8, .3)], ['#ffe2a0', '#7fe6ee'], 32, 2.6); s.dust = Dust(24, '#f0d6a0', .2)
    def frame(s, t, u):
        n0 = 3; per = (s.z - s.a - .25) / 8; q = (s.t - s.a) / per
        for k, o in enumerate(s.crs): e = 1 if k < n0 else min(1, max(0, (q - (k - n0)) / .75)); o.hide_render = e <= 0 or k > 10; at(o, T(0, 12.5, k * 1.25 + 9 * (1 - e) ** 2 + .12 * s.k * (e < 1)) @ R('z', .5 * (1 - e)))
        k = s.k; s.cr.frame(s.beat, 1.2); s.conf.frame(s.t); s.beams.frame(s.beat, k, .7, .4); a = -1.0 + 2.0 * u; L = (9 * math.sin(a), -6, 5.5); at(s.sun, T(*L) @ frame_to(L)); c = int(max(0, min(7, q))) + n0; s.dust.frame([((i - 12) * .9 * (1 - c / 12), 12.5 - 10.5 * (1 - c / 12), c * 1.25, .6 * max(0, 1 - q % 1)) for i in range(24)]); e = ease(u); s.cam((1.6 - 1.6 * e, -13.5 + .8 * e, 3.6 + 2.6 * e), (0, 5, 4.2 + .9 * e), 24, focus=(0, 4, 3), f=6.3, shake=.6 * k)


class Stop(Egypt):
    """Silence, one block short: the last stone hangs in its ropes over two people's heads."""
    def build(s):
        s.day(EVE, '#ffc890', 4.6, (-5, -4, 4.4)); g = Geo(); steps(g, 0, 1.6, 9, 5, 1.0, top=0, z0=-4.0); [g.add(rbox(1.42, 1.4, 1.0, .06), 'stone', LIME[(i + j) % 4], T(-2.13 + 1.42 * i, .2 + 1.42 * j, .5), jitter=.1) for i in range(4) for j in range(2)]; steps(g, -16, 40, 18, 12, 1.3, z0=-9); g.obj('top'); [(setattr(o, 'location', (0, 0, -9))) for o in bpy.data.objects if o.name.startswith('ground')]; c = Geo(); v = np.array([[-.8, -.8, 0], [.8, -.8, 0], [.8, .8, 0], [-.8, .8, 0], [0, 0, 1.25]], float); c.add((v, np.array([[0, 1, 4, 4], [1, 2, 4, 4], [2, 3, 4, 4], [3, 0, 4, 4], [3, 2, 1, 0]])), 'gold', '#f6d27a'); s.cap_ = c.obj('capstone'); s.w = [worker('brown', stripe='#17808a', bearded=True), worker('dark', stripe='#c8402a', hair=True)]; s.dy = dylan(); s.ropes(4)
    def frame(s, t, u):
        f = ease(t / .18); drop = s.said('ONE', 1.3); sw = .05 * math.sin(s.t * 2.4); at(s.cap_, T(sw * 2, .2, 3.75) @ R('y', sw)); [r.set((sw * 2 + x * .7, .2, 3.8), (x * .5, .2, 10), .0) for r, x in zip(s.rp, (-1, 1, -.5, .5))]
        s.w[0].pose(-1.0, -.25, 1.0, yaw=.2, hp=mix(0, -.22, ease((t - .5) / .4)), L=(-.62, -.1, mix(1.32, 1.10, f)), R_=(.62, -.1, mix(1.32, 1.10, f)), lid=.95 * s.blink(.5), brow=.9, tilt_b=-.6, mouth=(.12, .3, -.5), look=(.35 * math.sin(t * 5) * (t > .4), .5 * (t > .5))); s.w[1].pose(1.05, -.2, 1.0, yaw=-.2, L=(-.45, -.35, .6), R_=(.45, -.35, .6), lid=.6 * s.blink(.1), brow=.2, tilt_b=-.8, mouth=(0, .4, -.7), look=(-.6, 0), hy=.5 * ease((t - .7) / .3)); s.dy.pose(0, -.75, 1.0, squash=1, L=(-.45, -.3, .55), R_=(.55, -.42, mix(1.0, 1.15, f)), hr_='open', lid=.8 * s.blink(.8), brow=.8, tilt_b=-1, mouth=(.0, .35, -.8), look=(.5 * math.sin(t * 3), 0), hr=.08); s.cam((0, -5.6 + .5 * u, 2.5), (0, 0, 3.3), 25, focus=(0, -1.0, 2.5), f=2.8)


class Today(Egypt):
    """The same pyramid, four and a half thousand years later: worn, quiet, flat on top."""
    def build(s):
        bpy.context.scene.view_settings.exposure = .1; sky(NOON, 1.0, light=.6); lamp('SUN', (-6, -4, 5), (0, 0, 0), '#fff2d6', 4.8, .03); ground('#e3bf82', flat=30); g = Geo(); s.top = steps(g, 0, 16, 22, 15, 1.02, top=1, cols=('#cdb07c', '#c2a470', '#d6bc8a', '#b89a66')); steps(g, 15, 42, 18, 12, 1.2, cols=('#cdb07c', '#c2a470', '#d6bc8a', '#b89a66')); g.obj('old'); s.w = [worker('tan', head=[hair_cap('#3a2010', 'curls')]), worker('dark', woman=True)]; s.arrow = Dyn(lambda q: [(tube(np.stack([1.9 + 1.6 * np.cos(np.linspace(.2, 1.55, 16) ) * q, 11 + 0 * np.linspace(0, 1, 16), s.top + 2.9 + 1.2 * np.sin(np.linspace(.2, 1.55, 16)) - 1.7 * np.linspace(0, 1, 16)], 1), np.linspace(.05, .16, 16), 8), 'glow:arrow:1.6', '#ff5a3a')], 1.0); gg = Geo(); c4 = [(-.9, -.9, 0), (.9, -.9, 0), (.9, .9, 0), (-.9, .9, 0)]; [gg.add(tube(np.array(a_) + (np.array(b_) - np.array(a_)) * np.linspace(k_ / 6, k_ / 6 + .1, 3)[:, None], .075, 8), 'glow:ghost:3', '#ffd23a') for a_, b_ in [(c4[i_], c4[(i_ + 1) % 4]) for i_ in range(4)] + [(c4[i_], (0, 0, 1.5)) for i_ in range(4)] for k_ in range(6)]; s.gh = gg.obj('ghost'); at(s.gh, T(0, 16, s.top + .1)); s.arrow.o.hide_render = True
    def frame(s, t, u):
        q = ease((s.t - s.said('TOP', .8)) / .2); s.gh.hide_render = q < .1 or (s.t * 2.2) % 1 > .72; at(s.gh, T(0, 16, s.top + .1) @ S(max(.01, 1.5 * back(q)))); s.w[0].pose(-1.0, -2.6, yaw=2.5, hp=-.22, L=(-.45, -.25, .6), R_=(.5, -.5, 1.35), hr_='point', lid=.8, brow=.6); s.w[1].pose(.35, -2.2, yaw=-2.6, hp=-.2, L=(-.4, -.4, 1.1), R_=(.4, -.3, .6), lid=.8); e = ease(u); s.cam((.2, -8.2 + .6 * e, 1.5 + .4 * e), (0, 0, 3.6 + .9 * e), mix(26, 34, e), focus=(0, 10, 8), f=5.6)


class Again(Hook):
    """The first picture again, the song's card over it."""
    last = True


SHOTS = dict(hook=[(Hook, 1)], stuck=[(Stuck, 1)], drummer=[(Drummer, lambda p, b: p['drop']), (Slide, 1)], wet=[(Wet, lambda p, b: round((cues.said(p, 'wet', 'HARDER', 2.6) - .2) / (p['per'] / 2)) * p['per'] / 2), (Louder, 1)], names=[(Names, 1)], rise=[(Rise, 1)], stop=[(Stop, 1)], today=[(Today, 1)], again=[(Again, 1)])
