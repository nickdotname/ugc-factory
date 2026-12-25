"""Episode 1 of `soundbuild`: how do you record a song without electricity? A shot = a class with build() and frame(t, u): t seconds and u 0-1 inside
the shot. The voice in the machine at this moment is s.e; s.word('horn') is when that word is said. Timing and words: studio/soundbuild_stories.py."""
from machine import *

HZ = TOP + .62                                   # height of the paper over the cylinder
RAIL = .9                                        # height of the wooden rail; the strip on it is .42 thick
FINE = 8000                                      # samples a second in line.npz 'fine'


class Shot:
    blur = .10
    def __init__(s, plan, q, line): s.p, s.q, s.fine, s.rows = plan, q, line['fine'], line['rows']; s.a, s.b = q['t0'], q['t1']; s.fps = plan['n'] / plan['dur']; s.env = np.array(plan['env']); s.cam = None; s.e = s.t = s.u = 0.0; s.abs = s.a
    def word(s, w, k=0, else_=.5):
        """When this word is said, in seconds from the start of the shot."""
        n = [x['t0'] - s.a for x in s.p['words'] if s.a - .01 <= x['t0'] < s.b + .01 and x['w'].lower().strip('.,?!') == w]; return n[k] if len(n) > k else else_ * (s.b - s.a)
    def cue(s): c = [c for c in s.p['cues'] if c['shot'] == s.q['shot']]; return (c[0]['t0'] - s.a, c[0]['t1'] - s.a) if c else (0, s.b - s.a)
    def singing(s, t): a, b = s.cue(); return min(1.0, max(0.0, (t - a) / (b - a)))
    def look(s, eye, at_, width, focus=None, blur=None, shake=0.0): e = np.array(eye, float) + shake * V3(math.sin(s.t * 31), math.sin(s.t * 37 + 1), math.sin(s.t * 41 + 2)) + .03 * V3(math.sin(s.t * .9), 0, math.sin(s.t * 1.3)); s.cam.look(tuple(e), tuple(at_), width, None if focus is None else tuple(focus), s.blur if blur is None else blur)
    def go(s, T_):
        if s.cam is None: s.cam = bl.Camera()
        i = T_ * s.fps; s.abs = T_; s.t = T_ - s.a; s.u = s.t / (s.b - s.a); j = int(i); s.e = float(np.interp(i, np.arange(len(s.env)), s.env)); s.frame(s.t, s.u)
    def paper_move(s, d, M, g=1.0): d.frame(M, .05 * g * s.e * math.sin(s.t * 71), .035 * g * s.e, s.t, s.e * g)


# ---- the problem ------------------------------------------------------------------------------------------------------------------
class Plug(Shot):
    """A plug, a wall, and nowhere to put the one into the other."""
    def build(s):
        sc = bpy.context.scene; sc.view_settings.exposure = .1; bl.sky('interior', .30, 1.0); bl.sun(bl.toward((-68, 38)), 3.6, '#ffe0b0', 1.5); bl.area((-9, -10, 8), (0, 0, 0), (7, 8), 2400, '#e8f0ff'); bl.area((8, -8, 2), (0, 0, 0), (5, 5), 500, '#ffd2a0')
        r = np.random.default_rng(4)
        for i in range(-9, 10): bl.box((1.46, .4, 26), (i * 1.5 + .2, .2 + r.uniform(0, .02), 0), once('w', lambda: bl.paint('#c9bda0', .5, .1, .9, 'oak', .14)), .05, along='Z')
        bl.box((30, .5, .7), (0, -.05, -3.6), once('w', None), .06); sh = bl.wood('walnut', .5, 8.0); bl.box((3.6, 1.9, .28), (-2.3, -1.0, -2.6), sh, .05)
        put(lathe(rounded([(0, 0), (.85, 0), (.95, .16), (.80, .12), (.30, .10), (.26, .30), (.34, .36), (.34, .62), (0, .62)], 5), 48), copper(), T(-2.5, -1.05, -2.46)); w = bl.porcelain('#efe2c4', .4); put(lathe(rounded([(0, 0), (.24, 0), (.24, 1.7), (.20, 1.86), (.06, 1.80), (0, 1.80)], 5), 32), w, T(-2.5, -1.05, -2.3)); put(tube([[0, 0, 0], [.02, 0, .22]], .025, 8), bl.plain('#1a120c'), T(-2.5, -1.05, -.5))
        s.fl = put(lathe(rounded([(0, 0), (.10, .10), (.11, .24), (.05, .48), (0, .66)], 6), 24), glow('#ffb04a', 9.0), T(-2.5, -1.05, -.36)); l = bpy.data.lights.new('c', 'POINT'); l.energy = 60; l.color = srgb('#ffa850')[:3]; l.shadow_soft_size = .15; o = bpy.data.objects.new('c', l); bpy.context.collection.objects.link(o); o.location = (-2.5, -1.4, -.05); s.l = l
        s.g = Group(); iv = once('iv', lambda: bl.paint('#23211f', .35, .2)); s.g.add(put(lathe(rounded([(0, 0), (.50, 0), (.55, -.10), (.50, -.62), (.32, -1.05), (.24, -1.55), (0, -1.55)], 6), 48), iv, R('x', -math.pi / 2))); s.g.add(put([(b[0] + V3(sd * .22, .38, 0), b[1]) for sd in (-1, 1) for b in [bl_box(.07, .80, .24, .02)]], copper(.18, '#d9a860')))
        q = rounded([(0, -1.5, 0), (.05, -2.4, -.1), (.3, -3.4, -.9), (.6, -3.9, -2.4), (.4, -4.1, -4.6), (.1, -4.3, -8)], 8); s.g.add(put(tube(q, .13, 14), iv, sharp=0)); s.h = Hand('tips'); s.h.hold(aim((.10, -.75, 0), (-.72, .66, -.05), (.10, .3, 1), -.25)); s.g.add(s.h.g, M=np.array(s.h.g.e.matrix_world))
    def frame(s, t, u):
        hits = [(.35, -.2, .5), (1.25, .75, 1.55), (2.05, -.55, 1.75)]; x, z, y = 1.1, -.4, -1.9; pos = [(-.2, V3(.9, -2.3, -.5))]
        for h, px, pz in hits: pos += [(h - .22, V3(px, -1.55, pz)), (h, V3(px, -.79, pz)), (h + .07, V3(px, -.92, pz)), (h + .20, V3(px, -.79, pz)), (h + .42, V3(px, -1.7, pz))]
        pos += [(3.2, V3(-.1, -2.0, .6))]; ks = [k for k, _ in pos]; i = max(0, min(len(ks) - 2, int(np.searchsorted(ks, t)) - 1)); p = mix(pos[i][1], pos[i + 1][1], step(t, ks[i], ks[i + 1])); s.g.at(T(*p) @ R('z', .05 * math.sin(t * 3)) @ R('x', -.04)); f = 1 + .06 * math.sin(t * 17) + .04 * math.sin(t * 29); at(s.fl, T(-2.5, -1.05, -.36) @ R('y', .06 * math.sin(t * 5)) @ S(1, 1, f)); s.l.energy = 60 * f; s.look((-6.4 + .5 * u, -9.4, 2.7), (-.45, -1.0, .15), 7.0 - .5 * u, (0, -.7, 1))


# ---- a sheet of paper -------------------------------------------------------------------------------------------------------------
class Sheet(Shot):
    """Somebody sings at a sheet in a hoop: the sawdust on it jumps."""
    def build(s): room(-.05); s.d = Drum(needle=False, grains=260); s.h = [Hand('tips', 'r', bend=(1.5, -2)), Hand('tips', 'l', bend=(-1.5, -2))]
    def frame(s, t, u):
        z = 2.9 - 1.5 * (1 - step(t, -.2, .9)); M = T(0, 0, z) @ R('x', .10 * math.sin(t * .9)) @ R('y', .03 * math.sin(t * 1.3)); s.paper_move(s.d, M, 1.25)
        for h, sd in zip(s.h, (1, -1)): h.hold(M @ aim((sd * 1.36, -.12, .02), (-sd * .96, .25, -.12), (0, .15, 1)))
        a, b = s.cue()                           # the singing gets a picture of its own: down among the sawdust
        if a <= t < b - .35: k = (t - a) / (b - a); s.look((-1.6 + .8 * k, -5.2, 4.35 - .1 * k), (0, .05, 3.12), 2.5 - .3 * k, (0, -.25, 2.95), .035)
        else: s.look((.5 * math.sin(u), -8.2 + 1.0 * u, 7.0 - .6 * u), (0, .1, 2.75), 5.5 - .9 * u, (0, -.4, 2.95), .09)


class Glue(Shot):
    """From underneath, the light through the paper: a needle in a drop of glue."""
    def build(s): room(.05); s.d = Drum(needle=True, up=.95); s.h = Hand('tips', bend=(0, -4)); s.l = Hand('tips', 'l', bend=(-2, -2)); bl.area((1, 4, 9.5), (0, 0, 4.4), (5, 5), 900, '#fff0d0')
    def frame(s, t, u):
        k = step(t, .0, s.word('underneath', else_=.35)); tr = step(t, s.word('trembles', else_=.8) - .05, s.word('trembles', else_=.8) + .05); M = T(0, 0, 4.6) @ R('x', -.05); q = .05 * tr * math.sin(t * 60); s.d.frame(M, q, .02 * tr, t); away = step(t, s.word('underneath', else_=.35) + .30, s.word('underneath', else_=.35) + .8); drop = -1.7 * (1 - k); s.d.nd.e.matrix_basis = Matrix.Translation((.35 * (1 - k), -.4 * (1 - k), drop + q)); s.h.hold(M @ aim((.35 * (1 - k) + 1.6 * away, -.4 * (1 - k) - .9 * away, drop - .60 - 1.5 * away), (-.80, .42, .44), (.5, .2, 1), .5)); s.l.hold(M @ aim((-1.36, -.1, .02), (.95, .3, .10), (0, -.1, 1))); s.look((1.0 - .8 * u, -7.4, 1.3 + .3 * u), (.05, 0, 4.0), 5.0 - .5 * u, (0, -.2, 4.1), .07)


class Cut(Shot):
    """The wax cut open along the groove, the needle in it, the paper above. The groove is the recording itself, SLOW times slower."""
    speed, amp, deep, k, sharp, ahead = 4.6, 1.05, .35, 3.0, True, False
    def build(s, expo=.12):
        sc = bpy.context.scene; sc.view_settings.exposure = expo; bl.sky('interior', .40, 2.4); bl.sun(bl.toward((-140, 32)), 5.0, '#ffd9a0', 2.0); bl.area((-7, -13, 4), (0, 0, -2), (8, 8), 2600, '#ffeed8'); bl.area((3, 9, 5), (0, 1, -1), (8, 5), 1900, '#ffd7a0'); w = bl.plaster(WALL, 18.0); bl.box((80, .5, 60), (0, 24, 10), w, 0); bl.box((9, 1, 14), (-9, 23, 14), glow('#eaf3ff', 4.0), 0); bl.box((24, 3, .6), (6, 21, 8), bl.wood('walnut', .5, 10.0), .05)
        e = np.convolve((s.fine - .5) ** 2, np.ones(900) / 900, 'same'); s.i0 = int(np.argmax(e[1500:-3000])) + 1500 - 500; s.x = np.linspace(-7.5, 7.5, 1100); s.fy = np.array([-7.0, -4, -2.5, -1.8, -1.3]); s.back = np.concatenate([np.linspace(0, 1, 8), 1 + np.array([.03, .08, .16, .5, 1.2, 3, 6, 9, 12])]); nf, nb = len(s.fy) + 6, len(s.back); s.nf, s.nb = nf, nb; g1, g2 = grid(len(s.x), nf), grid(len(s.x), nb)
        s.m = Live((s.pts(0)[0], np.vstack([g1[:, ::-1], g2[:, ::-1] + len(s.x) * nf])), wax('#c9781c'), 'cut'); s.d = Drum(needle=True, blunt=not s.sharp, up=1.55, hoop=True); r = np.random.default_rng(3)
        s.ch = [put(tube(np.stack([(.13 + .012 * a) * np.cos(a), np.linspace(0, .28, 26), (.13 + .012 * a) * np.sin(a)], 1), .05 * np.sin(np.linspace(.15, 3.0, 26)) + .012, 7), wax('#d99a44'), sharp=0) for a in [np.linspace(0, r.uniform(5, 9), 26) for _ in range(9 if s.sharp else 0)]]; s.r = r.random((len(s.ch), 5))
    def wave(s, x, t): i = s.i0 + (s.speed * t - x) / 330.0 * FINE; return np.interp(i, np.arange(len(s.fine)), s.fine)
    def floor(s, x, t): d = s.deep + s.amp * s.wave(x, t); return d if s.ahead else d * np.clip(x / .14 + .5, 0, 1)
    def pts(s, t):
        x = s.x; f = s.floor(x, t); n = len(x); one = np.ones(n); top = -f; rows = [np.stack([x, 0 * x, one * z], 1) for z in s.fy]; lo = np.minimum(top, 0); a = s.fy[-1]; F = np.stack(rows + [np.stack([x, 0 * x, a + (lo - a) * k], 1) for k in np.linspace(1 / 6, 1, 6)], 1); w = f * .95; lip = .05 * np.minimum(1, f / .3); B = [np.stack([x, w * b, top + f * b ** 1.15], 1) for b in s.back[:8]] + [np.stack([x, w + (b - 1), lip * math.exp(-((b - 1.08) / .06) ** 2) + 0 * x], 1) for b in s.back[8:]]; return np.vstack([F.reshape(-1, 3), np.stack(B, 1).reshape(-1, 3)]), -float(np.interp(0, x, f))
    def frame(s, t, u): s.cut(t); s.look((-2.6 + 1.6 * u, -14, 4.4 - .5 * u), (.35, 0, .95), 7.6 - .7 * u, (0, -.1, -.4), .11)
    def cut(s, t, g=1.0):
        v, z = s.pts(t); s.m.set(v); rest = -(s.deep + s.amp * .5); dz = (z - rest) / s.k; s.d.frame(T(0, .02, rest + 1.55 * s.k) @ S(s.k), dz, .008 * g, t)
        for o, q in zip(s.ch, s.r): k = (t * (.45 + .3 * q[0]) + q[1]) % 1; x = .15 + .5 * q[2] + 3.6 * k; at(o, T(x, .75 + .8 * q[3], .16 + .9 * math.sin(math.pi * min(1, k * 1.8)) * q[4]) @ R('y', k * 9 + q[0] * 6) @ R('z', q[1] * 6) @ S(1.1))


class Hole(Cut):
    """It goes up and down in one place."""
    def floor(s, x, t): d = .25 + 1.25 * step(t, -.3, 1.0) + .22 * s.e * math.sin(t * 60); s.now = d; return np.maximum(0, d - np.abs(x + .05 * np.sin(x * 9)) * 2.1)
    def pts(s, t): v, _ = Cut.pts(s, t); return v, -getattr(s, 'now', .3)
    def frame(s, t, u):
        s.cut(t); s.d.frame(T(0, .02, -.95 + 1.55 * s.k) @ S(s.k), (-s.now + .95) / s.k, .03 * s.e, t)
        for o, q in zip(s.ch, s.r): x = (q[0] - .5) * 1.8; at(o, T(x + .5 * np.sign(x), .3 + q[1], .12) @ R('z', q[2] * 6) @ S(1.1 * min(1, .3 + t)))
        s.look((2.2 - 1.2 * u, -14, 3.6), (0, 0, .75), 7.0 - .6 * u, (0, -.1, -.4), .11)


class Rail(Shot):
    """The drum on its arm, a ribbon of wax under it on a wooden rail, a hand that pulls."""
    n0 = 2.2                                # how much of the ribbon is through when the singing starts
    def build(s): room(-.02); stand(RAIL + .42 + .62, 2.4); s.d = Drum(grains=0); n = 26000; s.st = Strip(np.clip(np.interp(np.linspace(0, len(s.fine) * .05, n), np.arange(len(s.fine)), s.fine), 0, 1)); s.h = Hand('pinch', bend=(1, -2)); s.pull(0)
    def pull(s, x, cut=True):
        """x: how much ribbon has gone past the needle."""
        L = s.st.L; s.st.m.set(s.st.shape(np.clip((s.st.x - (L - x)) / .06, 0, 1) * np.clip((L - s.n0 - s.st.x) / .06, 0, 1))); at(s.st.m.o, T(x - L, 0, s.st.z)); s.h.hold(T(x + .02, 0, s.st.z - .10) @ aim((0, 0, 0), (-.93, .22, -.30), (0, .1, 1))); return float(np.interp(L - x + .1, s.st.x, s.st.depth)) if x < L else 0
class Slide(Rail):
    """The groove comes out from under the needle."""
    def frame(s, t, u): a, b = s.cue(); x = 1.75 + .45 * step(t, 0, a) + 5.6 * s.singing(t); q = s.pull(x); s.d.frame(T(0, 0, s.st.z + .62 - .13), .13 - q, .03 * s.e, t); s.look((3.6 - .5 * u, -6.6 + .6 * u, 7.8 - .6 * u), (1.45 + .15 * u, -.05, 1.6), 5.0 - 1.1 * u, (1.0, 0, 1.4), .06)
class Out(Rail):
    """And there is no more of it."""
    def frame(s, t, u): x = s.st.L - 1.2 + 4.4 * t; end = max(0, x - s.st.L); s.pull(x); k = step(end, 0, .15); s.d.frame(T(0, 0, s.st.z + .55), -.22 * k + .10 * k * math.exp(-3 * t) * math.sin(t * 26), 0, t); s.look((-3.8 + .6 * u, -8.4, 4.6), (.3, 0, 1.5), 5.4, (0, -.1, 1.5), .08)


# ---- round and round ---------------------------------------------------------------------------------------------------------------
class Wrap(Shot):
    """The sheet of wax goes round the core and its end meets its beginning."""
    def build(s):
        room(-.02); bed(); s.c = Cylinder(None, thread=False, crank=True, wax_=False); X = R('y', math.pi / 2); w = bl.wood('beech', .5, 6.0); s.c.g.add(put(disc(RC - .13, LC, .02, 96), w, X, lay=w)); s.c.g.add(put([disc(.66, LC + .3, .05, 64), disc(.30, LC + .7, .05, 32)], copper(), X)); s.n, s.m = 130, 5; s.L = TAU * RC * .995; s.sh = Live((s.sheet(0)[0], np.vstack([grid(s.n, 4, True)])), wax(), 'sheet'); s.h = [Hand('tips', 'r', bend=(0, -2)), Hand('tips', 'l', bend=(0, -2))]
    def sheet(s, k):
        q = np.linspace(0, s.L, s.n); w = k * s.L; a = np.maximum(0, w - q) / RC; free = np.maximum(0, q - w); sag = .035 * free ** 2 * .6; V = []
        for x, r in ((-LC / 2, 0), (LC / 2, 0), (LC / 2, -.13), (-LC / 2, -.13)): rr = RC + r; V.append(np.stack([np.full(s.n, x), rr * np.sin(a) - free, rr * np.cos(a) - sag - 0 * r], 1))
        return np.stack(V, 1).reshape(-1, 3), V3(0, -free[-1], RC - .06 - sag[-1])
    def frame(s, t, u): k = step(t, .1, s.word('cylinder', else_=.8) + .25); v, e = s.sheet(k); s.sh.set(v + V3(0, 0, Z0)); s.c.frame(-k, 0); q = step(t, s.word('cylinder', else_=.8) + .2, s.word('cylinder', else_=.8) + .6); [h.hold(aim(V3(sd * (1.62 + 1.6 * q), e[1] + .15 - .3 * q, Z0 + e[2] + .3 * q), (-sd * .93, .30, -.20), (0, .15, 1))) for h, sd in zip(s.h, (1, -1))]; s.look((-4.6 + 1.2 * u, -14.5, 9.4 - .6 * u), (.1, -1.6, 3.1), 8.4 - .4 * u, (0, -1, 3.8), .10)


class Round(Shot):
    """The cylinder under the needle, close."""
    mess = False
    def build(s):
        room(-.02); bed(); w = s.rows; s.c = Cylinder(groove_picture(w, mess=s.mess), thread=True); s.d = Drum(blunt=False); stand(HZ); s.h = None
        s.ch = [put(tube(np.stack([(.05 + .006 * a) * np.cos(a), np.linspace(0, .12, 18), (.05 + .006 * a) * np.sin(a)], 1), .018, 6), wax('#d99a44'), sharp=0) for a in [np.linspace(0, 5 + i, 18) for i in range(7)]]
    def swarf(s, t, x=0.0):
        for i, o in enumerate(s.ch): k = (t * .8 + i / 7) % 1; at(o, T(x + .08 * math.sin(i * 2.4), .10 + .9 * k, TOP + .06 + .28 * math.sin(math.pi * k) - .5 * k * k) @ R('x', k * 8) @ R('z', i))
class Over(Round):
    """Twelve turns in one place."""
    mess = True
    def frame(s, t, u): tr = .62 * t; x0 = (12.5 / TURNS - .5) * LC; s.c.frame(-tr, -x0, 11.45 + min(1.1, tr * 1.6)); s.paper_move(s.d, T(0, 0, HZ - .03)); s.swarf(t); s.look((-2.9 + .9 * u, -6.8, 6.7), (0, -.3, 4.0), 3.9 - .5 * u, (0, -.3, 4.0), .055)
class Screw(Round):
    """Turn by turn, the thread carries it along."""
    def build(s): Round.build(s); s.g = Hand('tips', bend=(0, -4))
    def frame(s, t, u): a = s.word('every', else_=.45); tr = .75 * max(0, t - .1) + .2 * max(0, t - a); x = 1.45 - tr * LC / TURNS; s.c.frame(-tr, x, tr + 3); s.g.hold(aim(s.c.grip(-tr, x)[:3, 3] + V3(.1, 0, .1), (-.93, .30, -.12), (.05, .1, 1), .15 * math.sin(tr * TAU))); s.paper_move(s.d, T(0, 0, HZ - .03)); s.swarf(t); s.look((-7.4 + 1.7 * u, -9.0, 6.6), (-1.75 + .7 * u, 0, 3.55), 4.8, (-1.8 + .8 * u, -.3, 3.3), .055)
class Spiral(Round):
    """A line that never meets itself."""
    def frame(s, t, u): tr = .75 * t; n = 9 + tr; x = (n / TURNS - .5) * LC; s.c.frame(-(n % 1), -x, n); s.paper_move(s.d, T(0, 0, HZ - .03)); s.swarf(t); s.look((-3.2 + 1.2 * u, -6.6, 6.5 - .3 * u), (-.35, -.35, 3.95), 3.6 - .3 * u, (-.25, -.4, 3.95), .05)


class Blunt(Shot):
    """The sharp one out, a round one in; back to the start."""
    def build(s): room(-.02); bed(); s.c = Cylinder(groove_picture(s.rows)); s.d = Drum(blunt=True); s.sd = stand(HZ, up=3.4); s.h = Hand('tips', bend=(2, -3)); s.old = Group(); s.old.add(put(lathe([(0, -.62), (.012, -.60), (.05, -.38), (.062, -.22), (.062, 0), (0, .01)], 24), steel(.14, '#d5d2cb')))
    def frame(s, t, u):
        a = s.word('needle', else_=.35); b = s.word('start', else_=.75); c = s.word('turn', else_=.93); k = step(t, 0, a + .1); lift = 2.5 * (1 - step(t, b - .1, b + .35)); M = T(0, 0, HZ + lift); s.sd.at(T(0, 0, lift)); s.d.frame(M, 0, 0, t); w = 1 - k; s.d.nd.e.matrix_basis = Matrix.Translation((.9 * w, -1.0 * w, -.62 * w)); q = step(t, a + .2, a + .8); s.h.hold(M @ aim((.9 * w + 2.2 * q, -1.0 * w - 1.4 * q, -.62 * w - .33 - .1 * q), (-.90, .38, .10), (-.05, -.35, -1), .1)); at(s.old.e, T(-2.05, -2.2, .56) @ R('z', .5) @ R('y', math.pi / 2)); back = step(t, a + .3, b + .1); tr = 1.2 * max(0, t - c); s.c.frame(1.0 * back * 3 - tr, mix(-1.35, 1.45, back) - tr * LC / TURNS, 27); s.look((-3.4 + .7 * u, -8.4, 5.9), (.15, -.2, 5.2 - .6 * step(t, b - .1, b + .4)), 6.0 - .7 * u, (0, -.4, 5.2), .07)


class Ride(Cut):
    """The same hills push the needle back up."""
    sharp, ahead = False, True
    def frame(s, t, u): s.speed = 4.6; s.cut(t, 1.6); s.look((2.4 - 1.8 * u, -14, 3.6 + .5 * u), (-.1, 0, 1.25), 7.8 - .5 * u, (0, -.1, -.2), .11)


class Sings(Shot):
    """Nobody is singing now."""
    def build(s): room(-.04); bed(); s.c = Cylinder(groove_picture(s.rows)); s.d = Drum(blunt=True, grains=200); stand(HZ); s.h = Hand('tips', bend=(0, -4))
    def frame(s, t, u): tr = .8 * t; s.c.frame(-tr, 1.4 - tr * LC / TURNS, 27); s.paper_move(s.d, T(0, 0, HZ), .55); s.h.hold(aim(s.c.grip(-tr, 1.4)[:3, 3] + V3(.1, 0, .1), (-.93, .30, -.12), (.05, .1, 1), .15 * math.sin(tr * TAU))); s.look((-3.2 + 2.2 * u, -11.0 + 2.6 * u, 9.0 - .3 * u), (0, 0, 4.3 + .2 * u), 6.2 - 2.0 * u, (0, -.5, HZ), .09)


# ---- louder, steadier --------------------------------------------------------------------------------------------------------------
class Machine(Shot):
    """Everything so far. parts: which of them stand there."""
    parts = 'horn'
    def build(s, expo=-.05, **k):
        room(expo, **k); bed(); s.c = Cylinder(groove_picture(s.rows), crank='crank' in s.parts); s.d = Drum(blunt=True); stand(HZ); s.hn = horn(T(0, 0, HZ + .14)) if 'horn' in s.parts else None; s.dr = Drive() if 'drive' in s.parts else None; s.gv = Governor(T(GX, GY + GR + .24, .5), 1.55) if 'gov' in s.parts else None
        s.h = None; s.mo = None
        if 'dust' in s.parts: r = np.random.default_rng(6); s.mo = r.random((70, 6)); s.md = [put((lathe([(0, -.5), (.5, 0), (0, .5)], 6)), bl.plain('#fff2d8', .8), T(0, 0, -50) @ S(.03)) for _ in range(70)]
    def run(s, turn, trav=1.2, upto=TURNS + 1, drop=0.0, out=.5, g=1.0):
        s.c.frame(-turn, trav - turn * LC / TURNS, upto); s.paper_move(s.d, T(0, 0, HZ), g)
        if s.dr: s.dr.frame(-turn, drop)
        if s.gv: s.gv.frame(turn * 1.6, out)
        if s.mo is not None:                     # dust in the light, pushed out of the horn
            m = s.hn.mouth; c = m[:3, 3] + V3(0, 0, HZ); d = m[:3, 2]
            for o, q in zip(s.md, s.mo): k = (s.abs * (.10 + .08 * q[0]) + q[1]) % 1; p = c + d * (k * 6.5 - .6) + (m[:3, 0] * (q[2] - .5) + m[:3, 1] * (q[3] - .5)) * (2.6 + 4.5 * k) + d * .25 * s.e * math.sin(s.abs * 20 + q[4] * 6) * (1 - k); at(o, T(*p) @ S(.016 + .022 * q[5]))
class Horn(Machine):
    parts = 'horn crank dust'
    def build(s): Machine.build(s); s.h = [Hand('cup', 'r', bend=(2, -3)), Hand('tips', bend=(0, -4))]
    def frame(s, t, u):
        a = s.word('horn', else_=.12) + .45; k = step(t, -.3, a); tr = .8 * max(0, t - a - .3); s.run(tr, .9, g=1.1 * k); L = T(.5 * (1 - k), -.9 * (1 - k), 3.2 * (1 - k)); s.hn.at(T(0, 0, HZ + .14) @ L); away = step(t, a + .1, a + .7); M = np.array(s.hn.e.matrix_world); s.h[0].hold(M @ aim((.55 + 3.2 * away, -.15 - 1.2 * away, 2.1 - 1.0 * away), (-.80, .58, .16), (.1, -.1, 1), .4)); s.h[1].hold(aim(s.c.grip(-tr, .9)[:3, 3] + V3(.1, 0, .1), (-.93, .30, -.12), (.05, .1, 1), .15 * math.sin(tr * TAU))); c, _ = s.cue()
        if t < c: s.look((-7.4 + 2.2 * u, -23 + 1.5 * u, 8.6), (.3, -1.2, 6.0), 12.4 - 1.0 * u, (-.6, -3, 7.5), .13)
        else: k = (t - c) / max(.1, s.b - s.a - c); s.look((-9.6 + 1.2 * k, -11.5, 9.4 - .3 * k), (-.75, -3.2, 8.0), 8.4 - .7 * k, (-1.4, -4.4, 8.6), .07)          # beside its mouth
class Wobble(Machine):
    parts = 'horn crank'
    def build(s): Machine.build(s); s.h = Hand('tips', bend=(0, -4))
    def frame(s, t, u): tr = 1.05 * t + .16 * math.sin(TAU * 1.15 * t + .4) + .05 * math.sin(TAU * 2.9 * t); s.run(tr, 1.0); s.h.hold(aim(s.c.grip(-tr, 1.0)[:3, 3] + V3(.1, 0, .1), (-.93, .30, -.12), (.05, .1, 1), .15 * math.sin(tr * TAU))); s.look((-.5 + 1.0 * u, -15.5, 7.4), (3.0, .0, 4.6), 9.4 - .6 * u, (4.6, -.4, 3.8), .10)
class Weight(Machine):
    parts = 'horn drive'
    def build(s): Machine.build(s); s.h = [Hand('cup', 'r', bend=(3, -2))]
    def frame(s, t, u): a = s.word('turn', else_=.4); f = max(0, t - a + .1); dr = .16 * f + .30 * f * f; tr = dr * 2.1; s.run(tr, .9, drop=.7 + dr); q = step(t, a - .05, a + .5); p = V3(s.dr.px + .75 + 2.2 * q, GY - .60 - .5 * q, s.dr.pz - 3.3 + .06 * math.sin(t * 5)); s.h[0].hold(aim(p, (-.80, .55, .12), (.05, -.2, 1), .5)); s.look((9.0 - 1.6 * u, -19, 7.2), (3.7, 1.0, 5.6), 10.6 - .5 * u, (4, 1.5, 6), .12)
class Faster(Machine):
    parts = 'horn drive dust'
    def frame(s, t, u): g = math.log(1.55); tr = .8 * (math.exp(g * t) - 1) / g; s.run(tr, 1.3, drop=1.0 + tr * .42, g=1.5); sh = .010 + .05 * u ** 2; s.look((-5.4 + 1.2 * u, -17 + 1.6 * u, 4.4 + 1.2 * u), (1.6, 0, 4.7), 10.4 - 2.4 * u, (1, 0, 4), .10, sh)
class Balls(Machine):
    """The balls fly out, the plate comes up against the leather."""
    parts = 'horn drive'
    def build(s): Machine.build(s, .02); s.gv = Governor(T(-1.0, -5.2, .1), 1.75); bl.box((5.6, 2.6, .35), (.1, -5.2, .12), bl.wood('walnut', .45, 6.0), .08); put([tube([[2.45, -5.2, .2], [2.45, -5.2, 4.1]], .13, 14)], steel()); s.gv.pad.add(put(disc(.16, .3, .04, 20), copper(), T(1.97, 0, .27))); s.acc = 0.0
    def frame(s, t, u):
        a = s.word('fast', else_=.35); b = s.word('brake', else_=.62); sp = lambda x: 1.0 + 1.5 * step(x, a - .5, b - .1) - .95 * step(x, b, b + .7); q = np.linspace(0, max(t, 1e-3), 60); y = np.array([sp(x) for x in q]); tr = float(((y[1:] + y[:-1]) / 2 * np.diff(q)).sum()); v = sp(t); out = np.clip((v - .75) / 1.75, 0, 1); s.c.frame(-tr, .8, TURNS + 1); s.paper_move(s.d, T(0, 0, HZ)); s.dr.frame(-tr, .8 + tr * .3); s.gv.frame(tr * 1.0, float(out)); s.look((-4.8 + 1.4 * u, -17.5, 6.4 - .4 * u), (-.55, -5.2, 3.9), 6.4 - .7 * u, (-1, -5.9, 3.9), .085)
class Shave(Shot):
    """A blade, a long curl, a clean cylinder."""
    def build(s):
        room(-.02); bed(); s.c = Cylinder(groove_picture(s.rows), crank=False); s.h = Hand('tips', bend=(1, -3)); s.bl = Group(); s.bl.add(put(bl_box(.95, .10, .62, .03), steel(.12, '#dcd9d2'), T(0, 0, .28))); w = bl.wood('walnut', .4, 5.0); s.bl.add(put(lathe(rounded([(0, 0), (.20, .02), (.27, .5), (.22, 1.4), (.0, 1.5)], 5), 28), w, T(0, -.02, .55), lay=w)); s.clean = Live(s.band(-1.0), wax(), 'clean'); a = np.linspace(0, 26, 260); s.ca = a; s.cu = Live(s.ribbon(1.0), wax('#d8963c'), 'curl')
    def band(s, x): n = 24; a = np.linspace(0, TAU, 160, endpoint=False); X = np.linspace(-LC / 2 + .02, max(-LC / 2 + .03, x), n)[:, None]; r = RC + .004; return np.stack([X * np.ones_like(a), r * np.sin(a)[None] * np.ones_like(X), r * np.cos(a)[None] * np.ones_like(X)], -1).reshape(-1, 3), grid(n, 160, True)
    def ribbon(s, k): c = s.curl(k); w = .23; v = np.stack([c - V3(w, 0, 0), c + V3(w, 0, 0), c + V3(w, .02, .02), c + V3(-w, .02, .02)], 1); return v.reshape(-1, 3), grid(len(c), 4, True)
    def curl(s, k): a = s.ca * k; r = .34 + .10 * np.sin(a * .37) + .012 * a; return np.stack([.12 * np.sin(a * .21) + .012 * a, -.30 - .055 * a * (1 + .02 * a) + r * np.cos(a) * .55, .05 - .010 * a * a * .30 + r * np.sin(a)], 1)
    def frame(s, t, u): x = mix(-LC / 2 + .5, LC / 2 - .35, min(1, .08 + 1.0 * u)); tr = 1.4 * t; s.c.frame(-tr, 0, TURNS + 1); s.clean.set(s.band(float(x) + .35)[0]); at(s.clean.o, T(0, 0, Z0)); an = -.95; p = V3(x, RC * math.sin(an) * 1.0, Z0 + RC * math.cos(an)); M = T(*p) @ R('x', .95); s.bl.at(M); s.h.hold(M @ aim((.0, -.05, 1.15), (-.55, .62, -.55), (.1, .4, 1))); s.cu.set(s.ribbon(.25 + .75 * min(1, t * .6))[0]); at(s.cu.o, T(*p)); s.look((-4.4 + 1.0 * u, -11.0, 6.4), (.1, -1.0, 3.2), 6.0 - .4 * u, (0, -1.4, 3.5), .07)


def guitar():
    """A small parlour guitar standing up: body towards -Y."""
    g = Group(); a = np.linspace(0, TAU, 120, endpoint=False); z = np.cos(a); w = (1.55 + .10 * np.cos(2 * a) - .34 * z - .44 * np.exp(-((z - .22) / .30) ** 2)) * np.abs(np.sin(a)) ** .82 * np.sign(np.sin(a)); zz = 2.15 * z; top = bl.wood('pine', .3, 5.0); side = bl.wood('cherry', .3, 6.0); n = len(a); rows = [(-.42, .0), (-.42, .5), (-.42, 1.0), (.42, 1.0), (.42, 0.0)]
    v = np.stack([np.stack([w * k, np.full(n, y), zz * k], -1) for y, k in rows[:3]]).reshape(-1, 3); g.add(put((v, grid(3, n, True)), top, lay=top, along='Z')); v = np.stack([np.stack([w * k, np.full(n, y), zz * k], -1) for y, k in rows[2:]]).reshape(-1, 3); g.add(put((v, grid(3, n, True)), side, lay=side, along='Z')); g.add(put(disc(.52, .02, .005, 48), bl.plain('#1a0f0a', .8), T(0, -.43, .45) @ R('x', math.pi / 2))); g.add(put([(lambda d: d)(disc(.62, .015, .004, 48, .53))], copper(.3), T(0, -.43, .45) @ R('x', math.pi / 2)))
    dk = bl.wood('walnut', .4, 6.0); g.add(put([(b[0] + V3(*p), b[1]) for b, p in ((bl_box(.46, .22, 3.6), (0, -.42, 3.0)), (bl_box(.66, .16, 1.0), (0, -.40, 5.2)), (bl_box(1.0, .14, .22), (0, -.48, -1.0)))], dk, lay=dk, along='Z')); g.add(put([tube([[x, -.60, -1.0], [x * .8, -.57, 5.0]], .012, 6) for x in np.linspace(-.17, .17, 6)], steel(.15))); return g
def snare():
    g = Group(); g.add(put(disc(1.55, 1.15, .02, 96), enamel('#2f4a6b', .3), T(0, 0, .6))); g.add(put(disc(1.50, .04, .01, 96), bl.plain('#efe6d2', .6), T(0, 0, 1.20))); g.add(put([(lambda d, z=z: (d[0] + V3(0, 0, z), d[1]))(disc(1.64, .14, .04, 96, 1.52)) for z in (.08, 1.20)], copper(.16))); g.add(put([tube([[1.63 * math.cos(q), 1.63 * math.sin(q), .1], [1.63 * math.cos(q), 1.63 * math.sin(q), 1.18]], .05, 8) for q in np.arange(8) / 8 * TAU], steel(.2))); return g
class Band(Machine):
    """Everybody as near the horn as they can get."""
    parts = 'horn drive gov'
    def build(s):
        Machine.build(s, -.02); g = guitar(); g.at(T(3.0, -5.6, 2.55) @ R('z', -.35) @ R('x', -.10) @ S(1.12)); s.sn = snare(); s.sn.at(T(-3.4, -5.0, 0) @ S(.95)); cy = Group(); cy.add(put(lathe([(0, .22), (.22, .20), (.34, .06), (1.0, .0), (1.75, -.10), (1.75, -.12), (1.0, -.02), (0, .1)], 96), copper(.2, '#d8a85a', '#8a6430'), sharp=60)); cy.add(put(tube([[0, 0, -7], [0, 0, .5]], .06, 12), steel())); s.cy = cy; put(tube([[0, 0, 0], [0, 0, 5.4]], .07, 12), steel(), T(-3.9, -2.4, 0)); w = bl.wood('beech', .4, 5.0); s.sk = [put([tube([[0, 0, 0], [0, 3.4, 0]], [.085, .055], 14), (lambda q: (q[0] + V3(0, 3.45, 0), q[1]))(lathe([(0, -.09), (.08, 0), (0, .09)], 12))], w, lay=w, along='Y') for _ in range(2)]
    def frame(s, t, u): s.run(0, .9); at(s.cy.e, T(-3.9, -2.4, 5.5) @ R('x', .10 + .02 * math.sin(t * 6))); [at(o, T(-3.4 + dx, -6.3, 1.32) @ R('z', a) @ R('x', .02)) for o, dx, a in zip(s.sk, (-.5, .3), (-.25, .35))]; s.look((1.8 - 2.6 * u, -25 + 1.4 * u, 9.2 - .5 * u), (-.2, -2.6, 5.0), 11.6 - .6 * u, (-1, -4.6, 6.5), .14)
class Go(Machine):
    """The hand opens."""
    parts = 'horn drive gov'
    def build(s): Machine.build(s); s.h = [Hand('cup', 'r', bend=(3, -2)), Hand('flat', 'r', bend=(3, -2))]
    def frame(s, t, u):
        a = s.word('go', else_=.55); f = max(0, t - a - .12); s.run(1.6 * f * f, .9, drop=.7 + .8 * f * f, out=.05 + .4 * f); q = t > a + .06; s.h[0].hide(q); s.h[1].hide(not q); p = V3(s.dr.px + .75 + 1.6 * step(t, a + .05, a + .6), GY - .60, s.dr.pz - 3.3 - .3 * step(t, a + .05, a + .4)); [h.hold(aim(p, (-.80, .55, .12), (.05, -.2, 1), .5)) for h in s.h]; s.look((9.2 - .5 * u, -12.5, 7.8), (5.7, 1.4, 6.5), 6.0 - .3 * u, (5.7, 1.0, 6.6), .09)


# ---- the song -----------------------------------------------------------------------------------------------------------------------
class Play(Machine):
    """It runs by itself."""
    parts = 'horn drive gov dust'
    def since(s): return s.abs - s.p['drop']
    def beat(s): return s.since() / s.p['per']
    def kick(s): return math.exp(-(s.beat() % 1) * 5)
    def roll(s): d = s.since(); s.run(1.1 * d + .2, 1.5, drop=.6 + .155 * d, out=.62 + .03 * math.sin(d * 3), g=1.15)
class Play1(Play):
    def frame(s, t, u): s.roll(); s.look((-8.6 + 3.4 * u, -22.5 + 1.2 * u, 6.6 + 1.2 * u), (.7, -.8, 6.0), 13.0 - 1.2 * u - .10 * s.kick(), (-1, -4, 7), .13)
class Play2(Play):
    def frame(s, t, u): s.roll(); s.look((-3.4 + 1.0 * u, -6.9, 6.2), (-.1, -.3, 4.25), 3.7 - .3 * u, (0, -.4, 4.15), .05)
class Play3(Play):
    def frame(s, t, u): s.roll(); s.look((9.5 - 1.5 * u, -10.5 + .8 * u, 7.0), (2.6, 2.2, 3.8 + .5 * u), 7.0 - .4 * u, (2.4, 1.2, 3.8), .07)


class Soot(Shot):
    """A drum of blackened paper with one pale line on it. Somebody drew a song in 1860 and could not hear it."""
    def picture(s, w=4096, h=1024, rows=22):
        W = s.rows; n = len(W); u = np.arange(w); out = np.zeros((h, w), 'f4'); y = np.arange(h)[:, None]
        for k in range(rows): seg = np.interp(np.linspace(k * 2048, (k + .55) * 2048, w), np.arange(n), W); c = (k + .5) / rows * h + (seg - .5) * h / rows * 1.15; a, b = max(0, int((k - 1) * h / rows)), min(h, int((k + 2) * h / rows)); wd = 1.6 + .5 * np.sin(u * .003 + k); out[a:b] = np.maximum(out[a:b], np.clip(1.6 - np.abs(y[a:b] - c[None]) / wd[None], 0, 1))
        return out
    def soot(s, pic):
        m = Mat('soot'); i = bpy.data.images.new('soot', pic.shape[1], pic.shape[0]); i.colorspace_settings.name = 'Non-Color'; i.pixels.foreach_set(np.concatenate([np.repeat(pic[..., None], 3, -1), np.ones(pic.shape + (1,), 'f4')], -1).astype('f4').ravel()); i.pack(); x = m('ShaderNodeTexImage'); x.image = i; v = m.coords(shift=False); n = m.noise(v, 2.4, 6, .7); base = m.mix(m.ramp(n, (.35, 0.0), (.8, 1.0)), srgb('#0d0b0a'), srgb('#3a2d22')); m.set(Base_Color=m.mix(x.outputs[0], base, srgb('#e6d3aa')), Roughness=.85, Normal=m.bump(m.noise(v, 30, 4), .15, .01)); return m
    def build(s):
        room(-.12, .8); s.m = s.soot(s.picture()); R0, L0 = 1.9, 6.4; n, m = 40, 200; a = np.linspace(0, TAU, m); x = np.linspace(-L0 / 2, L0 / 2, n); v = np.stack([np.repeat(x[:, None], m, 1), np.repeat(R0 * np.sin(a)[None], n, 0), np.repeat(R0 * np.cos(a)[None], n, 0)], -1).reshape(-1, 3); s.g = Group(); o = put((v, grid(n, m)), s.m, sharp=0); uv = np.stack(np.meshgrid(np.linspace(0, 1, m), np.linspace(0, 1, n)), -1).reshape(-1, 2); ix = np.empty(len(o.data.loops), 'i4'); o.data.loops.foreach_get('vertex_index', ix); o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[ix].astype('f4').ravel()); s.g.add(o)
        X = R('y', math.pi / 2); s.g.add(put([(lambda d, sd=sd: (d[0] + V3(0, 0, sd * L0 / 2), d[1]))(disc(R0 + .04, .16, .04, 96)) for sd in (-1, 1)], copper(.3, '#b98a4a', '#5e4020'), X)); s.g.add(put(screw(.24, .16, 5, .06), steel(.35, '#9a917f'), T(-L0 / 2 - 5, 0, 0) @ X, sharp=30)); s.g.add(put(tube([[L0 / 2, 0, 0], [L0 / 2 + 3, 0, 0]], .2, 24), steel(.3)))
        w = bl.wood('walnut', .5, 9.0); bl.box((10.5, 5, .5), (0, .3, .25), w, .10); [bl.box((.5, 1.4, 3.4), (sd * 4.1, 0, 1.9), w, .10, along='Z') for sd in (-1, 1)]; s.nd = Group(); s.nd.add(put(tube([[0, 0, 0], [0, -.9, .5], [0, -1.6, .75]], [.012, .03, .05], 10), bl.plain('#3a2a1a', .6))); s.nd.add(put(lathe(rounded([(0, 0), (.5, 0), (.62, .3), (.95, 1.3), (1.3, 2.6)], 6), 48), copper(.3, '#b98a4a', '#5e4020'), T(0, -1.6, .85) @ R('x', .7)))
    def frame(s, t, u): s.g.at(T(0, 0, 3.3) @ R('x', .22 * t + 2.2)); s.nd.at(T(-1.9 + .1 * t, -.95, 3.3 + 1.64) @ R('x', .2)); s.look((3.6 - 1.4 * u, -9.4 + .8 * u, 6.0 - .3 * u), (.2 - .5 * u, -.9, 3.6), 5.6 - .9 * u, (0, -1.6, 3.9), .07)
class Light(Soot):
    """The sheet lies flat and a line of light goes over it."""
    def build(s):
        room(-.55, .35); s.m = s.soot(s.picture()); n, m = 60, 160; x = np.linspace(-4.6, 4.6, m); y = np.linspace(-2.6, 2.6, n); X, Y = np.meshgrid(x, y); Z = .05 + .30 * np.clip((np.abs(X) - 3.7) / .9, 0, 1) ** 2 + .02 * np.sin(X * 1.3 + Y); o = put((np.stack([X, Y, Z], -1).reshape(-1, 3), grid(n, m)), s.m, sharp=0); uv = np.stack(np.meshgrid(np.linspace(0, 1, m), np.linspace(0, .82, n)), -1).reshape(-1, 2); ix = np.empty(len(o.data.loops), 'i4'); o.data.loops.foreach_get('vertex_index', ix); o.data.uv_layers.new(name='UVMap').data.foreach_set('uv', uv[ix].astype('f4').ravel())
        s.bar = Group(); d = once('blk', lambda: bl.metal('#25262a', .4)); s.bar.add(put(bl_box(.42, 7.4, .36, .08), d, T(0, 0, 1.32))); [s.bar.add(put(bl_box(.42, .5, 1.3, .06), d, T(0, sd * 3.5, .65))) for sd in (-1, 1)]; s.bar.add(put(bl_box(.05, 6.4, .10, .01), glow('#cfe4ff', 16.0), T(.235, 0, 1.16))); l = bpy.data.lights.new('bar', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = .05, 6.2; l.energy = 650; l.spread = .9; l.color = srgb('#d4e6ff')[:3]; o = bpy.data.objects.new('bar', l); bpy.context.collection.objects.link(o); s.bar.add(o, M=T(.30, 0, 1.12) @ R('y', -.45))
    def frame(s, t, u): x = mix(-3.6, 3.2, ease(u * .96 + .02)); s.bar.at(T(float(x), 0, 0)); s.look((3.6 - 1.0 * u, -8.2, 6.6), (.3 * u - .1, -.1, .5), 6.0 - .5 * u, (float(x) * .6, -.4, .1), .07)


class Last(Play):
    """The whole machine at the window, late sun, running."""
    def build(s): Machine.build(s, .0, sunny=1.25)
    def frame(s, t, u): s.roll(); s.look((5.0 - 3.6 * u, -21.5 - 3.0 * u, 8.0 - .6 * u), (.1, -.6, 5.9), 11.6 + 2.0 * u - .10 * s.kick(), (-1, -4, 7), .13)


SHOTS = dict(plug=Plug, sheet=Sheet, glue=Glue, hole=Hole, slide=Slide, hills=Cut, out=Out, wrap=Wrap, over=Over, screw=Screw, spiral=Spiral, blunt=Blunt, ride=Ride, sings=Sings, horn=Horn, wobble=Wobble, weight=Weight, faster=Faster, balls=Balls, shave=Shave, band=Band, go=Go,
             play1=Play1, play2=Play2, play3=Play3, soot=Soot, light=Light, last=Last)
