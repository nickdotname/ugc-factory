"""What happens, by the second: The Great Wave after the museum closes, from the last seat of the boat. state(t) -> what world.py draws."""
import numpy as np
from afterhours import geo, faces
from afterhours.geo import unit, rot
DUR = 17.6; N = 528; FPS = 30
SHUT, SONG_IN, DROP, SHOULDER, CHOIR, CLIMB, LAUNCH, SLAP, SPLASH, OPEN = 3.80, 5.16, 5.60, 7.43, 8.80, 11.10, 12.00, 12.60, 13.60, 15.60          # Fixation: the drop is 97.12 s of the record, "shoulder" is sung at 7.43
BEAT = .4995; REC = 97.12 - DROP                             # film second + REC = the record's second
D = np.pi / 180
sm = lambda a, b, t: (lambda k: k * k * (3 - 2 * k))(np.clip((t - a) / (b - a), 0., 1.))
mix = lambda a, b, k: a + (b - a) * k
bump = lambda a, b, c, d, t: sm(a, b, t) * (1 - sm(c, d, t))
def keys(t, *kv):
    """smooth through (time, value) pairs, flat at each"""
    for (a, x), (b, y) in zip(kv, kv[1:]):
        if t < b: return mix(x, y, sm(a, b, t))
    return kv[-1][1]
def through(t, T, V):
    from scipy.interpolate import PchipInterpolator; return float(PchipInterpolator(T, V)(np.clip(t, T[0], T[-1])))

DOTS = np.random.default_rng(3).random((420, 5)); BURST = np.random.default_rng(8).random((230, 5))


def hit(t):
    """1 on each beat of the ride, gone before the next"""
    return float(np.exp(-(((t - DROP) % BEAT) / .13))) * float(DROP <= t < SPLASH)


_V = None
def voice(t):
    """how loud he sings at this moment, 0..1 (the record's own vocal track)"""
    global _V
    if _V is None:
        import os, subprocess
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'songs', 'fixation', 'stems', 'Vocals.ogg'); y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % REC, '-t', '%.3f' % DUR, '-i', p, '-ac', '1', '-ar', '6000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4'); e = np.sqrt(np.convolve(y ** 2, np.ones(330) / 330, 'same'))[::100]; _V = np.clip(e / np.percentile(e, 93), 0, 1)
    return float(np.interp(t * 60, np.arange(len(_V)), _V)) if SONG_IN <= t < SPLASH else 0.
def mouth(t, late=0.): v = voice(t - late); return 'sing1' if v < .22 else 'sing2' if v < .58 else 'sing3'


def trip(t):
    """how far along the tube"""
    if t < DROP or t >= SPLASH: return 0.
    u = t - DROP; return 15.5 * (u - .55 * (1 - np.exp(-u / .55)))


def wave(t):
    ta = t - DUR if t >= SPLASH else t; tr = mix(.55, 1.6, sm(SHUT, DROP, t)) if t < DROP else (.55 if t >= SPLASH else 0.)
    if t < DROP: ae = 238 + 7 * sm(SHUT + .2, DROP, t); R = 7.2
    elif t < SPLASH: ae = keys(t, (DROP, 245), (DROP + .55, 304), (LAUNCH - 1.1, 300), (LAUNCH - .12, 196), (LAUNCH + .10, 112), (SPLASH, 150)); R = keys(t, (DROP, 7.2), (DROP + .6, 6.3), (LAUNCH - .8, 6.3), (LAUNCH, 7.0), (LAUNCH + .25, 7.0), (LAUNCH + .8, 4.6))
    else: ae = keys(t, (SPLASH, 84), (SPLASH + .12, 84), (OPEN - .30, 247), (OPEN + .05, 238)); R = keys(t, (SPLASH, 6.0), (OPEN - .3, 7.2))
    rd = sm(DROP, DROP + .4, t) if t < SPLASH else 0.; k = sm(DROP - .02, DROP + .35, t) if t < SPLASH else 0.; y = trip(t)
    dim = .80 * sm(SHUT, SHUT + .10, t) * (1 - sm(DROP - .03, DROP + .14, t)) if t < SPLASH else .68 * (1 - sm(OPEN, OPEN + .09, t))
    return dict(uAe=ae * D, uR=R, uTrem=tr, uRide=rd, uK=k, uDim=dim, uYc=y, uFlow=y * .55, uT=ta, uBig=(1.0 + .10 * k + .22 * k * hit(t)) * (1 - .92 * bump(LAUNCH - .22, LAUNCH - .10, LAUNCH + .12, LAUNCH + .5, t)))


def ring(phi, R):
    """the place and the frame of something at angle phi on the tube's skin (as world.place does it)"""
    if phi < 0: return np.array([-phi * R, 0, 0.]), np.eye(3)
    r = R * (1 - .20 * float(sm(2.4, 5.6, phi))); s, c = np.sin(phi), np.cos(phi); return np.array([-1.04 * r * s, 0, R - r * c]), np.stack([[c, 0, -s], [0, 1, 0], [s, 0, c]], 1)          # columns: right, forward, up


def boat(t):
    """origin and frame of our boat"""
    w = wave(t); y = trip(t); R = w['uR']
    if t < DROP or t >= SPLASH: b = .06 * np.sin(1.9 * w['uT'] * 2 * np.pi / DUR * 5); return np.array([0, 0, .27 + .04 * np.sin(w['uT'] * 2 * np.pi * 6 / DUR)]), rot('y', .03 * np.sin(w['uT'] * 2 * np.pi * 5 / DUR) + .10 * float(sm(SHUT + .4, DROP, t)) * (t < DROP)) @ rot('x', .02 * np.sin(w['uT'] * 2 * np.pi * 4 / DUR))
    P = lambda t: through(t, [DROP, DROP + .5, DROP + 1.5, DROP + 2.5, DROP + 3.5, DROP + 4.5, CLIMB - .1, LAUNCH - .55, LAUNCH, LAUNCH + .1], [0, -3, 58, 0, 48, -2, 34, 84, 158, 170]) * D
    if t < LAUNCH: o, F = ring(P(t), R); dv = (P(t + .03) - P(t - .03)) / .06; return o + [0, y, 0] + F[:, 2] * (.27 + .18 * float(sm(DROP + .25, DROP + .7, t)) + .25 * float(sm(10 * D, 70 * D, P(t))) + .45 * float(sm(85 * D, 135 * D, P(t)))), F @ rot('z', .13 * np.clip(dv, -2.5, 2.5)) @ rot('x', .05 * np.sin(t * 7) + .16 * bump(DROP, DROP + .2, DROP + .35, DROP + .8, t))
    o0, F0 = ring(P(LAUNCH), wave(LAUNCH)['uR']); o0 = o0 + F0[:, 2] * 1.15; u = t - LAUNCH; roll = keys(t, (LAUNCH, 0.), (LAUNCH + .92, 202 * D), (SPLASH, 202 * D)); roll = 202 * D * (1 - (1 - np.clip(u / 1.25, 0, 1)) ** 2.0); o = o0 + [2.6 * u, y, 8.6 * u - .5 * 11.5 * u * u]; up = F0[:, 2]; c = up * 1.0          # it turns about its own middle, not its keel
    F = rot('y', roll) @ F0; return o + c - F[:, 2] * 1.0, F @ rot('x', .16 * bump(LAUNCH, LAUNCH + .25, LAUNCH + .35, LAUNCH + .8, t) - .16 * sm(LAUNCH + .4, LAUNCH + .9, t) - .36 * sm(LAUNCH + 1.0, SPLASH, t))


def crew(t):
    """arms: 0 at the oar, 1 in the air"""
    if t < SPLASH: return sm(DROP + .35, DROP + .85, t)
    return 1 - sm(SPLASH + .45, SPLASH + 1.05, t)


SEATS = [(-.34, .95), (.36, 2.25), (-.34, 3.55), (.28, 4.85)]
def scene(t):
    """-> (state, meshes, dots)"""
    w = wave(t); ta = w['uT']; o, F = boat(t); up = crew(t); ms = geo.boat(); shake = w['uTrem']; tremble = lambda k: .007 * shake * np.array([np.sin(ta * 41 + k), np.sin(ta * 37 + 2 * k), np.sin(ta * 47 + 3 * k)]); jig = lambda k: np.array([.07 * np.sin(t * 9 + k), .05 * np.sin(t * 7 + 2 * k), .09 * np.sin(t * 11 + 1.7 * k)]); inplace = 1 - up
    who = [0, 0, 0, 0]; N_ = {k: i for i, k in enumerate(FACES)}; fishat = None
    for i, (x, y) in enumerate(SEATS):
        late = .0 if t < SPLASH else .10 * i; u = crew(t - late) if t > SPLASH else sm(DROP + .30 + .07 * i, DROP + .75 + .07 * i, t); lean = mix(.86 if i else .70, .12, u) + .02 * np.sin(ta * 2 * np.pi * 7 / DUR + i); turn = tw = nod = 0.; hop = .06 * np.abs(np.sin(np.pi * (t - DROP) / BEAT)) * bump(DROP + .8, DROP + 1.2, SPLASH - .4, SPLASH, t); f = 'flat'; tilt = .0
        ch = bump(CHOIR - .15 + .07 * i, CHOIR + .25 + .07 * i, CLIMB, CLIMB + .35, t); air = bump(LAUNCH + .05 + .06 * i, LAUNCH + .45 + .06 * i, SPLASH + .8, SPLASH + 1.1, t); stand = (0, .16, .32, .46)[i] * (ch + bump(LAUNCH + .3, LAUNCH + .7, SPLASH - .4, SPLASH - .1, t)); sway = np.sin(np.pi * (t - DROP) / BEAT + np.pi / 2) * (ch + .7 * bump(LAUNCH + .5, LAUNCH + .8, SPLASH - .4, SPLASH, t)); hop = hop + stand
        if i == 0:
            look = bump(2.00, 2.32, 3.20, 3.55, t) + bump(3.98, 4.28, CLIMB, CLIMB + .35, t) + bump(LAUNCH - .1, LAUNCH + .25, SPLASH + 1.0, SPLASH + 1.3, t) + bump(15.95, 16.27, 16.90, 17.28, t); turn = 2.72 * look + .30 * bump(SHOULDER, SHOULDER + .2, CHOIR - .3, CHOIR, t); tw = .42 * look; tilt = .10 * look; nod = .22 * look; lean = mix(lean, .42, look * (1 - u))
            f = 'flat' if t < 2.95 else 'side' if t < 3.80 else 'grin' if t < SONG_IN + .15 else 'yell' if DROP < t < DROP + .55 else 'shut' if SLAP <= t < SLAP + .30 else mouth(t) if t < SPLASH else 'strain' if t < OPEN - .1 else 'flat'
            if 2.58 < t < 2.71 or 16.60 < t < 16.72: f = 'shut'
            who[0] = N_[f]
        else:
            q = bump(4.1 + .1 * i, 4.5 + .1 * i, 5.0, 5.4, t) * (i == 1) + bump(SPLASH + .1, SPLASH + .3, SPLASH + .8, SPLASH + 1.1, t) * (.8 if i % 2 else -.8) * (1 - air); side = 1 if i % 2 else -1; look = min(1., ch + air); turn = q * 1.6 * (1 - look) + 2.80 * side * look; tw = .40 * side * look; nod = .16 * look; who[i] = N_['grin' if t < DROP else mouth(t, .03 * i) if look > .4 and t < SPLASH else 'yell' if t < SPLASH else 'strain']
        x = x + .09 * sway
        a = [np.array([x + s * .17 + .04, y + .52, .98 + .02 * s]) + tremble(i * 5 + s) for s in (-1, 1)]; b = [np.array([x + s * .36 + .20 * sway, y + .02, 1.86 + stand - .05 * s * sway]) + jig(i * 3 + s) * (1 - .7 * ch) for s in (-1, 1)]; H = [mix(p, q, u) + np.array([0, -.10, .08]) * np.sin(np.pi * u) for p, q in zip(a, b)]
        m, hc, HR, r = geo.rower((x, y, .33), i + 1, lean=lean, turn=turn, nod=nod, lift=.07 * look if i == 0 else 0., hands=H, kind='fist' if u < .5 else 'palm', twist=tw, headtilt=tilt, hop=hop, fine=i == 0); ms += m; ms += geo.oar((x - .70, y + .50, 1.0 - .14 * u), (x + (2.6 if x > 0 else -2.9) * (1 if x > 0 else 1), y + .9, .30), 500 + i) if i else geo.oar((x + .62, y + .50, .99 - .14 * u), (x - 2.7, y + .95, .28), 500)
        if i == 0: fishat = hc + HR @ np.array([0, -.03, r * 1.33]), HR; shoulder = np.array([hc[0] + .46, hc[1] - .12, hc[2] + .03])
    # the fish
    fc, HR = fishat; fl = .16 * np.sin(ta * 2 * np.pi * 9 / DUR) + .5 * bump(.05, .12, .60, .85, t) * np.sin(t * 40) + .5 * bump(16.9, 17.0, 17.1, 17.25, t) * np.sin(t * 40); yaw = rot('z', .42)
    if t < DROP + .06 or t >= SLAP: q = np.exp(-max(0, t - SLAP) * 5) * np.cos((t - SLAP) * 26) if SLAP <= t < SPLASH else 0.; ms += geo.fish(fc + [0, 0, .05 * q], HR @ rot('z', .42) @ rot('y', .05), .56 * (1 + .12 * q), fl + .6 * q)
    elif t < SHOULDER: u = (t - DROP) / (SHOULDER - DROP); ms += geo.fish(mix(np.array([-.34, 1.0, 1.75]), shoulder, sm(0, 1, u)) + np.array([-1.1, 1.5, 3.4]) * 2.5 * u * (1 - u), rot('z', .42 + 6.3 * u * (1 - u) - .2 * u) @ rot('y', .30 * u - 6.283 * sm(.05, .95, u)), .56, .5 * np.sin(t * 30))
    elif t <= CLIMB + .1: v = voice(t); ms += geo.fish(shoulder + [0, 0, .03 * v], rot('z', .22 + .10 * np.sin(t * 9)) @ rot('y', .30 + .42 * v), .56 * (1 + .05 * v), .35 * np.sin(t * 22) * (.4 + v))          # it has things to say
    elif t < SLAP - .72: u = t - CLIMB - .1; ms += geo.fish(shoulder + [1.7 * u, 1.9 * u, 3.6 * u - 1.5 * u * u], rot('z', .22 + 5 * u) @ rot('x', 6 * u), .56, .5 * np.sin(t * 30))
    if SLAP - .72 < t < SLAP: u = (SLAP - t) / .72; ms += geo.fish(fc + [2.7 * u, 1.3 * u * (1 - u) * 2, 2.3 * u * (1.15 - .4 * u)], HR @ rot('z', .42 + 3.5 * u) @ rot('y', -4.2 * u), .56 + .10 * u, .5 * np.sin(t * 30))
    if DROP + .5 < t < SPLASH:                                       # the catch goes too
        for j in range(5):
            u = ((t - DROP) * .72 + j * .37) % 1.0; g = np.array([[-1.5, 1.4, -.9, 1.9, .2][j] * (1 + .5 * u), 1.6 + 1.05 * j + 1.2 * u, .7 + 6.2 * u * (1 - u) * [1.0, .8, .9, .7, 1.05][j]]); ms += geo.fish(g, rot('z', j * 1.3 + 3 * u) @ rot('y', 5 * u + j), .44, .5 * np.sin(t * 28 + j), id=940 + 6 * j)
    # my own hands on my own oar
    u = sm(DROP + .55, DROP + 1.0, t) if t < SPLASH else 1 - sm(SPLASH + .55, SPLASH + 1.05, t); oz = 1.10 - .22 * u; ms += geo.oar((-.95, -.30, oz), (2.9, .62, oz - .45), 540)
    for s in (-1, 1):
        a = np.array([-.02 + s * .19, -.20 + s * .045, 1.075 - s * .022 - .06]) + tremble(50 + s) * .8; mine = np.sin(np.pi * (t - DROP) / BEAT + np.pi / 2) * bump(CHOIR, CHOIR + .4, SPLASH - .4, SPLASH, t); b = np.array([s * .36 + .05 - .07 * (s < 0) + .05 * mine, -.08, 1.50 + .05 * s]) + .45 * jig(20 + s); p = mix(a, b, u); e = mix(np.array([s * .30, -.72, .78]), np.array([s * .52, -.42, 1.02]), u)
        if u < .5: Rh = rot('z', .24) @ rot('x', .25); wr = p + Rh @ np.array([0, -.115, 0]); ms.append(geo.hand('fist', s > 0).at(Rh, p, 1.0, id=560 + s))
        else: Rh = rot('z', -.12 * s) @ rot('y', s * .24 + .10 * np.sin(t * 8 + s)) @ rot('x', -.30); wr = p + Rh @ np.array([0, 0, -.07]); ms.append(geo.hand('palm', s > 0).at(Rh, p, 1.12, id=560 + s))
        d = unit(e - wr); ms.append(geo.tube([wr - d * .01, wr + d * .16], [.027, .034], 14, col=geo.SKIN, mat=6, id=560 + s)); ms.append(geo.tube([wr + d * .10, wr + d * .30, e + d * .25], [.075, .095, .12], 18, col=geo.ROBE, mat=1, id=568 + s))
    ms = [m.at(F, o) for m in ms]
    # the boat beside us
    if t < DROP or t >= SPLASH: o2, F2 = np.array([7.6, 17., .35 + .10 * np.sin(ta * 2 * np.pi * 5 / DUR)]), rot('z', .10) @ rot('y', .10) @ rot('x', .08)
    elif t < LAUNCH + .25: ph = through(t, [DROP, DROP + 1.2, DROP + 2.4, CHOIR + .3, CLIMB - .1, LAUNCH - .3, LAUNCH + .25], [-20, 48, 6, 50, 385, 380, 420]) % 360 * D; o2, F2 = ring(ph, w['uR'] * .86); o2 = o2 + [0, trip(t) + mix(17, 12, sm(DROP, DROP + 2, t)), 0]
    else: u = t - LAUNCH; F2 = F @ rot('z', .35 - .16 * u) @ rot('y', 1.5 - 1.3 * u) @ rot('x', .45 - .40 * u); o2 = o + F @ np.array([6.6 - .6 * u, 15. - .5 * u, -3.2 + 6.6 * u - 2.2 * u * u])          # and over it goes, against the sun
    u = up; ot = [m for m in geo.boat(700)]
    for i, (x, y) in enumerate(((.3, .4), (-.3, 1.9), (.3, 3.4), (-.3, 4.7))): H = [mix(np.array([x + s * .17, y + .5, .96]), np.array([x + s * .36, y, 1.85]) + jig(i + s + 40) + [.2 * np.sin(np.pi * (t - DROP) / BEAT + 1.57), 0, 0], u) for s in (-1, 1)]; ot += [m for m in geo.rower((x, y, .33), 20 + i, lean=mix(.95, .12, u), hands=H, kind='fist' if u < .5 else 'palm')[0] if len(m.V) < 9000]; ot += geo.oar((x, y + .5, .9), (x + (2.6 if x > 0 else -2.6), y + .8, .1), 760 + i)
    ms += [m.at(F2, o2) for m in ot]
    # the camera: my head
    ride = w['uRide']; beat = hit(t); e = np.array([.05, -1.0, 1.47]); at = np.array([.45, 12., 2.75]); at = at + [-.5 * sm(1.9, 2.4, t) * (1 - sm(3.2, 3.7, t)), 0, -.9 * bump(1.9, 2.4, 3.2, 3.7, t) - .7 * bump(3.9, 4.3, DROP - .3, DROP, t) - .5 * bump(15.9, 16.3, 16.9, 17.4, t) - .8 * ride - .7 * bump(SPLASH, SPLASH + .1, OPEN - .5, OPEN, t)]; at = at + [.16 * np.sin(ta * 2 * np.pi * 3 / DUR), 0, .12 * np.sin(ta * 2 * np.pi * 4 / DUR)]
    at = at + [0, 0, -.35 * bump(CHOIR, CHOIR + .5, CLIMB, CLIMB + .5, t)]
    kick = .10 * np.exp(-max(0, t - DROP) * 5) * np.sin((t - DROP) * 40) * (t >= DROP) * (t < SPLASH); e = e + [kick * .3, -.10 * bump(DROP, DROP + .12, DROP + .3, DROP + 1.1, t), kick * .2]; eye = o + F @ e; at = o + F @ at; f = unit(at - eye); upv = F[:, 2]; r = unit(np.cross(f, upv)); uu = np.cross(r, f); w.update(eye=eye, cam=(r, uu, f), fov=80 + 12 * ride - 2.2 * beat - 4 * bump(4.2, 5.5, 99, 100, t) * (t < DROP), uWho=tuple(float(x) for x in who), uHz=-.004, sun=F @ np.array([.55, -.45, .70]))          # the light turns with the boat: no flicker on the deck in the roll
    # drops
    q = DOTS; y0 = w['uYc']
    if t < DROP or t >= SPLASH: fall_ = 0; c = np.stack([-2.5 + 11 * q[:, 0], 1.5 + 40 * q[:, 1] ** 1.3, 3.2 + 8.5 * q[:, 2]], 1); c += .05 * np.stack([np.sin(ta * 2 * np.pi * 6 / DUR + 9 * q[:, 3]), 0 * q[:, 0], np.sin(ta * 2 * np.pi * 9 / DUR + 7 * q[:, 4])], 1); rr = .02 + .085 * q[:, 3] ** 2.5; rr = rr * (1 if t < DROP else sm(SPLASH + .9, OPEN, t))
    else: th = 6.28 * q[:, 0]; rad = w['uR'] * (.35 + .55 * q[:, 2] ** .6); u = t - DROP; yy = (44 * q[:, 1] - 9. * u * (1 + q[:, 3])) % 44; c = np.stack([rad * np.sin(th), y0 + yy + .6, w['uR'] + rad * np.cos(th)], 1); rr = (.02 + .10 * q[:, 3] ** 2.5) * sm(0, .3, u)
    rr = rr * np.clip((np.linalg.norm(c - eye, axis=1) - .9) / 1.5, 0, 1); dots = np.concatenate([c, rr[:, None]], 1)
    s = sm(SPLASH - .30, SPLASH - .02, t) if t < SPLASH else 1 - sm(SPLASH + .03, SPLASH + .42, t)
    if s > 0:
        b = BURST; X = (b[:, 0] * 2 - 1) * 1.35; Z = (b[:, 1] * 2 - 1) * 2.05; dd = 1.6 + .8 * b[:, 2]; gone = 0 if t < SPLASH else (t - SPLASH) * 5.; Z = Z - (1 - s) * 2.4 * (t < SPLASH) + gone * (b[:, 3] - .75); X = X * (1 + gone * .6); g = eye + f * dd[:, None] + r * (X * dd * .62)[:, None] + uu * (Z * dd * .62)[:, None]; dots = np.concatenate([dots, np.concatenate([g, ((.18 + .30 * b[:, 4]) * s ** .8)[:, None]], 1)])
    return w, ms, dots



FACES = faces.NAMES
