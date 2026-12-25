"""What the walk sounds like. The band's loudspeakers stand in the living room; studio/spots' ray tracer follows their sound through the flat's
walls, the bathroom door as it opens, the hall and the kitchen to where the lens is, and from the living room's doorway on it is the record itself."""
import os, sys
import numpy as np
from scipy import signal
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(os.path.dirname(HERE), 'spots')]
import places as P, timing as T
from sound import SR, master, end, db


def rooms(door):
    from scenes import rect, room, AB, TL
    tile, pl, wood = 'tile', 'plaster', 'boards'; X = P.CX; r = []
    r += room(-1.3, 0, -3.4, 1.35, 2.55, 1.2, floor=tile, ceil=tile, wall=tile, skip='z0', sc=.10)                                   # tracer axes: x right, y up, z = minus our y
    r += [rect((-1.3, 0, -3.45), (.95, 0, 0), (0, 2.55, 0), tile, 'thin', .1), rect((.55, 0, -3.45), (.80, 0, 0), (0, 2.55, 0), tile, 'thin', .1), rect((-.35, 2.08, -3.45), (.9, 0, 0), (0, .47, 0), tile, 'thin', .1)]
    a = 1.6 * door; r.append(rect((-.35, 0, -3.42), (.9 * np.cos(a), 0, -.9 * np.sin(a)), (0, 2.07, 0), 'wood', 'door', .1))
    r += room(-.78, 0, -8.5, .98, 2.6, -3.5, floor=wood, ceil=pl, wall=pl, skip='z0 z1', sc=.12) + room(-2.35, 0, -12.9, 2.35, 2.7, -8.5, floor=tile, ceil=pl, wall=pl, skip='z0 z1', sc=.45)
    r += [rect((-2.35, 0, -8.5), (1.57, 0, 0), (0, 2.7, 0), pl, 'thin'), rect((.98, 0, -8.5), (1.37, 0, 0), (0, 2.7, 0), pl, 'thin'), rect((-2.35, 0, -12.95), (2.35 + X - .75, 0, 0), (0, 2.7, 0), pl, 'thin'), rect((X + .75, 0, -12.95), (2.35 - X - .75, 0, 0), (0, 2.7, 0), pl, 'thin'), rect((X - .75, 2.3, -12.95), (1.5, 0, 0), (0, .4, 0), pl, 'thin')]
    return r + room(X - 4.4, 0, -21.6, X + 4.4, 3.7, -13.05, floor='crowd', ceil=pl, wall='wood', skip='z1', sc=.5) + [rect((X - 4.4, 0, -13.0), (3.65, 0, 0), (0, 3.7, 0), pl, 'thin'), rect((X + .75, 0, -13.0), (3.65, 0, 0), (0, 3.7, 0), pl, 'thin'), rect((X - .75, 2.3, -13.0), (1.5, 0, 0), (0, 1.4, 0), pl, 'thin')]


def smooth(x, sec): k = int(sec * SR) | 1; return np.convolve(np.pad(x, k // 2, 'edge'), np.hanning(k) / np.hanning(k).sum(), 'valid')


def make(out, quick=False):
    import hear
    from scenes import PA, ALL
    y, t0, g = master('places'); n = int(g[-1] * SR); y = y[:n]; c = P.camera(); cam = np.stack([c[:, 0], c[:, 2], -c[:, 1], c[:, 3], c[:, 5], -c[:, 4]], 1); q = cam[:, 3:] - cam[:, :3]; cam[:, 3:] = cam[:, :3] + q / np.linalg.norm(q, axis=1, keepdims=True); door = np.array([P.door(f / 30) for f in range(len(cam))])
    X = P.CX; place = dict(rooms=rooms, sources=[('left', 'L', (X - 2.45, 1.4, -20.0), (.1, 0, 1), PA, 0), ('right', 'R', (X + 2.45, 1.4, -20.0), (-.1, 0, 1), PA, 0)]); wet, tr = hear.through(place, cam, door, dict(L=y[:, 0], R=y[:, 1]), step=6, rays_n=1500 if quick else 5000); wet = sum(wet.values())
    ts = np.arange(n) / SR; B = P.BAR; rms = lambda x: np.sqrt(np.convolve((x ** 2).mean(1), np.ones(SR // 2) / (SR // 2), 'same') + 1e-12)
    raw = rms(wet) / rms(y); print('@@ traced level against the record, dB:', [round(db(raw[int(t * SR)])) for t in np.arange(.5, B[6], 1)])
    want = np.interp(ts, [0, B[2] - .1, B[2] + .5, B[4] - .3, B[4] + .5, B[6] - .5, B[6]], [-7.5, -7.5, -6.0, -5.5, -5.0, -4.5, -4.0])                  # how much quieter than the record each room is: less than in life, or a phone plays nothing
    lev = smooth(np.interp(ts, ts[::441], 20 * np.log10(raw[::441])), .8); wet = wet * (10 ** ((want - lev) / 20))[:, None]
    import mix; sos = lambda o, f, k: signal.butter(o, f, k, fs=SR, output='sos'); f = lambda x, s: signal.sosfilt(s, x, axis=0); level = np.sqrt((wet ** 2).mean())
    # what each room does is pushed further than the tracer has it, so that a phone and a child hear it: only the thump; a boxy echo; words but no bass
    d1, d2 = int(.0105 * SR), int(.021 * SR); mono = wet.mean(1, keepdims=True); bath = f(f(wet, sos(2, 230, 'low')), sos(2, 420, 'low')) * 1.25; hall = f(f(wet * .45 + mono * .55, sos(1, 1500, 'low')), sos(1, 130, 'high')); hall = f(hall, sos(1, 3800, 'low'))
    for r in range(1, 9): q = np.zeros_like(hall); m = r * (d1 if r % 2 else d2) // (1 if r % 2 else 2) + 37 * r; q[m:, r % 2] = hall[:-m].mean(1) * .62 ** r; hall = hall + q * .8                                                                                    # the sound runs up and down between the two close walls
    kit = f(wet, sos(2, 210, 'high')); kit = kit + .9 * f(wet, sos(1, 2600, 'high')); door_ = np.interp(ts, np.arange(len(door)) / 30, door); a = np.clip(door_ * 1.15, 0, 1)[:, None]; b = smooth(np.clip((ts - B[4] + .22) / .3, 0, 1), .12)[:, None]
    fit = lambda x, i, j, w: x * w * np.sqrt((wet[int(i * SR):int(j * SR)] ** 2).mean() / (x[int(i * SR):int(j * SR)] ** 2).mean()); bath = fit(bath, 0, B[2] - .2, .92); hall = fit(hall, B[2] + .5, B[4], 1.0); kit = fit(kit, B[4] + .4, B[6] - .2, 1.0); bath = mix.small(bath, -17.0)
    wet = bath * np.cos(np.pi / 2 * a) + hall * np.sin(np.pi / 2 * a) * np.cos(np.pi / 2 * b) + kit * np.sin(np.pi / 2 * b)
    k = np.clip((ts - (B[6] - .010)) / .008, 0, 1)[:, None]; z = wet * np.cos(np.pi / 2 * k) + y * np.sin(np.pi / 2 * k); z = np.where(k >= 1, y, z)
    near = np.zeros((n, 2)); rng = np.random.default_rng(5); ref = np.sqrt((y ** 2).mean())
    for t, f, w in ((B[2] - .13, 1900, .9), (B[2] - .06, 1250, 1.2)): L = int(.09 * SR); u = np.arange(L) / SR; x = (np.sin(2 * np.pi * f * u) * np.exp(-u * 95) + .7 * rng.normal(size=L) * np.exp(-u * 260)) * w; j = int(t * SR); near[j:j + L] += x[:, None] * [.8, 1.0]                 # the latch
    for t in (.62, 1.72, 2.95): L = int(.16 * SR); u = np.arange(L) / SR; x = np.sin(2 * np.pi * (1250 * u + 2600 * u ** 2)) * np.exp(-u * 48) * np.clip(u * 900, 0, 1); j = int(t * SR); near[j:j + L] += x[:, None] * [.45, .8]                                                              # the tap
    ir = rng.normal(size=(int(1.1 * SR), 2)) * np.exp(-6.9 * np.arange(int(1.1 * SR)) / SR / 1.0)[:, None]; ir /= np.sqrt((ir ** 2).sum(0)); near = near + .5 * np.stack([signal.fftconvolve(near[:, e], ir[:, e])[:n] for e in (0, 1)], 1); z = z + near * ref * .30
    z = end(z, g, out + '/places.wav'); bands = ((40, 120), (250, 1000), (1000, 4000), (4000, 12000))
    for name, a, b in (('bathroom', .3, B[2] - .3), ('hall', B[2] + 1, B[4] - .3), ('kitchen', B[4] + .5, B[6] - .4), ('front', B[6] + .2, B[10] - .2)):
        i, j = int(a * SR), int(b * SR); row = []
        for lo, hi in bands: s = signal.butter(4, [lo, hi], 'band', fs=SR, output='sos'); row.append(round(db(np.sqrt((signal.sosfilt(s, z[i:j], axis=0) ** 2).mean())) - db(np.sqrt((signal.sosfilt(s, y[i:j], axis=0) ** 2).mean()))))
        m, s = z[i:j].mean(1), (z[i:j, 0] - z[i:j, 1]) / 2; print('@@ %-9s rms %.1f dB; against the record at 40-120, 250-1k, 1-4k, 4-12k Hz: %s dB; side/mid %.1f dB' % (name, db(np.sqrt((z[i:j] ** 2).mean())), row, db(np.sqrt((s ** 2).mean())) - db(np.sqrt((m ** 2).mean()))))
    i, j = int((B[6] + .1) * SR), int((B[9]) * SR); d = z[i:j]; o = y[i:j]; q = (d * o).sum() / (o * o).sum(); print('@@ the front row is the record times %.3f, %.0f dB left over' % (q, db(np.sqrt(((d - q * o) ** 2).mean())) - db(np.sqrt((d ** 2).mean()))))
