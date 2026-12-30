#!/usr/bin/env python3
"""physics.bounce.lab, style `escape` (2026-12-28): one ball, some fifteen hundred rings, and only the song lets it out.

    python studio/escape_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]

While the ball is locked in the core the song is locked in too: it comes through the wall, without its bass and its top, the rings are dark and the
number stands still. When the ball finds the gap the record opens up, everything lights, and the number runs, a ring for every ring it counts. Then a
ring with its gap somewhere else closes round it. Nothing is timed to the beat (Dylan: "shouldn't be to the beat and it needs the filtering, that's
the whole point"): the ball bounces, the rings turn, it gets out when it meets the gap. One throw is picked so that an escape falls on the drop.
From Dylan's reference (a page of one ball and many rings); the picture, the music and the ending are ours. Knobs: ink, turn."""
import ctypes, json, math, os, random, subprocess, sys, tempfile
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import knobs as K
W, H, FPS = 1080, 1920, 30
CX, CY, R, P = 540, 930, 232., 10.                 # the core, and how far apart the rings are (10 px: still rings after a 720p encode)
PER, LONG = 2, 46.                                  # rings a frame while it is out; about how long the film is, in seconds
NV = int((math.hypot(CX, H - CY) - R) / P) + 3
INKS = {'ember': ['#ffe2a6', '#ffb84d', '#ff8a3c', '#f2495c', '#a23a9a', '#4b3aa8'], 'reef': ['#d6ffe0', '#7fe9b8', '#38d0c4', '#2a93e0', '#4a5be0', '#5b2fa5'], 'orchid': ['#ffd9ea', '#ff9cc6', '#f56fb4', '#b45cf0', '#5f62f0', '#2f8fd8'],
        # 2026-12-30, three a day now: five more so a week does not look like one video
        'lime': ['#fbffd0', '#d9f25a', '#8fdc3c', '#35b56a', '#1c8f8f', '#1f5fa8'], 'gold': ['#fff6d8', '#ffdf8a', '#e8b04a', '#b87a2e', '#7d4a2a', '#4a2c30'], 'ice': ['#ffffff', '#d6ecff', '#9ccbff', '#6aa0f5', '#5570d8', '#4a48a8'],
        'cherry': ['#fff0d6', '#ffc27a', '#ff6b5a', '#e8324a', '#a81f5a', '#5a1c6e'], 'candy': ['#fff3c4', '#ffb3a0', '#ff7fb0', '#7fd0f0', '#58a8f5', '#7a6af0']}
NEXT = {'reef': 'ember', 'ember': 'orchid', 'orchid': 'reef', 'lime': 'cherry', 'gold': 'ice', 'ice': 'candy', 'cherry': 'lime', 'candy': 'gold'}      # the colours after the drop
# where each song lets go, in seconds of the record: the biggest step up after a quiet stretch
DROP = {'talk': 14.8, 'suspended': 10.6, 'hair-of-the-dog': 9.3, 'prologue': 34.9, 'myth-of-sisyphus': 41.1, 'wont-be-the-same-again': 27.1, 'subway-maintenance': 16.1, 'silver-and-gold': 27.9}
hexc = lambda s: tuple(int(s[i:i + 2], 16) / 255 for i in (1, 3, 5)); sm = lambda x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, x)))
wrap = lambda a: (a + math.pi) % (2 * math.pi) - math.pi


def lib():
    so = os.path.join(tempfile.gettempdir(), 'cq_escape_%d.so' % int(os.path.getmtime(os.path.join(HERE, 'escape', 'rings.c'))))
    if not os.path.exists(so): subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', so + '.t', os.path.join(HERE, 'escape', 'rings.c'), '-lm'], check=True); os.replace(so + '.t', so)
    return ctypes.CDLL(so)


class Film:
    def __init__(s, song_dir, seed):
        s.slug = os.path.basename(song_dir.rstrip('/')); r = random.Random('escape:%s:%d' % (s.slug, seed)); s.r = r; s.song = json.load(open(os.path.join(song_dir, 'song.json'))); s.src = os.path.join(song_dir, 'master.ogg')
        if s.slug not in DROP: print('skip: no drop picked for', s.slug); sys.exit(3)
        s.ink = K.pick('ink', list(INKS), r); q = NEXT[s.ink]; s.pal, s.pal2 = (np.array([hexc(c) for c in INKS[k]], 'f4') for k in (s.ink, q))
        turn = {'left': -1, 'right': 1}[K.pick('turn', ['left', 'right'], r)]; bt = np.array(s.song['beat_times']); drop = float(bt[np.argmin(abs(bt - DROP[s.slug]))]); s.D = min(drop, r.uniform(6.2, 7.4)); s.t0 = drop - s.D; full = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', s.src], capture_output=True, text=True).stdout) - s.t0 - 2; s.run(min(LONG, full), turn)

    # ---- what happens -------------------------------------------------------------------------------------------------------
    def bounce(s, ang, gap0, half, lo, hi):
        """Locked in: a ball that bounces round the core, rings that turn steadily; out as soon as it meets the gap. Thrown again until it gets out in time."""
        for _ in range(60000):
            v = s.r.uniform(1350, 1650); w = s.r.choice([-1, 1]) * s.r.uniform(.35, 1.5); p = np.array([math.cos(ang), math.sin(ang)]) * s.br if ang is not None else np.array([s.r.uniform(-120, 120), s.r.uniform(-120, 120)]); q = (ang + math.pi if ang is not None else s.r.uniform(0, 6.283)) + s.r.uniform(-.95, .95); d = np.array([math.cos(q), math.sin(q)]); t = 0.; way = [(0., p[0], p[1])]
            while t < hi:
                b = p @ d; c = p @ p - s.br ** 2; h = -b + math.sqrt(max(0, b * b - c)); p = p + d * h; p = p * s.br / np.hypot(*p); d = d / np.hypot(*d); t += h / v; way.append((t, p[0], p[1])); a = math.atan2(p[1], p[0]); g = gap0 + w * t
                if abs(wrap(a - g)) < half - .10:
                    if lo <= t <= hi and len(way) > 3: return t, w, way
                    break
                if abs(wrap(a - g)) < half + .05: break                                       # half in, half out: not a hit, not an escape
                n = p / s.br; d = d - 2 * (d @ n) * n; e = s.r.gauss(0, .10); d = np.array([d[0] * math.cos(e) - d[1] * math.sin(e), d[0] * math.sin(e) + d[1] * math.cos(e)])
                if d @ n > -.25: d = d - (d @ n + .25) * n; d /= np.hypot(*d)
        print('skip: it never got out in time'); sys.exit(3)

    def run(s, long, turn):
        """Trapped, out, trapped, out: nothing here waits for a beat, except that one of the escapes is the one the song drops on."""
        r = s.r; s.br = R - 22; rg = np.random.default_rng(r.randrange(1 << 30)); N = 6000; sl = np.zeros(N); k = 0; sg = turn
        while k < N: m = int(rg.integers(110, 300)); sl[k:k + m] = sg * rg.uniform(.010, .026); k += m; sg = -sg if rg.random() < .6 else sg
        base = np.cumsum(cv2.GaussianBlur(sl[None], (0, 0), 24)[0]); s.half = np.clip(.88 + .22 * np.sin(np.arange(N) / 61. + 1.3) + .16 * np.sin(np.arange(N) / 23.) + rg.normal(0, .07, N), .55, 1.3)
        t, c, spin = 0., 0, 0.; ang = None; s.locks, s.free, s.hits, spins = [], [], [], []; mid = None
        while True:
            lead = s.D - t if not s.free or (len(s.free) == 1 and t < s.D) else None; s.half[c:c + 60] *= 1 - .42 * np.exp(-np.arange(60) / 16.); half = float(s.half[c:c + 3].min())
            lo, hi = (1.2, 2.2) if not s.free else (lead - .10, lead + .02) if lead else (1.5, 3.8); dt, w, way = s.bounce(ang, base[c] + spin, half, lo, hi); f0 = int(math.ceil(t * FPS)); t1 = t + dt
            s.locks.append((t, t1, way)); s.hits += [(t + q, math.atan2(y, x)) for q, x, y in way[1:-1]]; spins.append((t, t1, spin, w)); spin += w * dt; ang = math.atan2(way[-1][2], way[-1][1]); f1 = int(math.ceil(t1 * FPS))
            base[c:] += wrap(ang - (base[c] + spin)) * np.exp(-np.arange(N - c) / 30.)                  # from where it got out the way winds on, and comes back to the middle of the gap
            left = long - t1; e = .75 if not s.free[:1] and not s.free else r.uniform(4.6, 5.8) if len(s.free) == 1 else r.uniform(2.2, 5.2)
            if len(s.free) >= 3 and left < 9: e = left; last = True
            else: last = False
            nf = int(round(e * FPS));
            if last: tot = c + PER * nf; nf += ((-tot) % 100) // PER                                       # the number it starts from is a round one
            s.free.append((t1, t1 + nf / FPS)); c += PER * nf; t = f1 / FPS + nf / FPS; s.free[-1] = (t1, t)
            if last: break
            base[c:] += r.choice([-1, 1]) * r.uniform(1.75, 2.6) - (0); ang = None; q = base[c - 1] + spin; ang = float(q)      # the next ring's gap is somewhere else: shut in again
        s.total = c; s.end = t; s.dur = t + .95; s.n = int(s.dur * FPS); s.base = base; jag = rg.normal(0, .055, N) + .09 * np.sign(rg.normal(0, 1, N)) * (rg.random(N) < .16); s.gap = base + jag; s.D2 = s.free[min(len(s.free) - 1, len(s.free) // 2 + 1)][0]
        s.first = np.zeros(s.n + 2, int); c = 0
        for i in range(s.n + 2): s.first[i] = min(c, s.total); c += PER if s.out(i / FPS) else 0
        s.first[int(round(s.end * FPS)):] = s.total; s.spin = np.zeros(s.n + 2)
        s.spins = spins; s.spin = np.array([s.turned(i / FPS) for i in range(s.n + 2)]); s.edge = [0]; 
        for a, b in s.free: s.edge.append(s.edge[-1] + PER * int(round(b * FPS) - math.ceil(a * FPS - 1e-6)))

    def turned(s, t):
        a, b, z, w = [q for q in s.spins if q[0] <= t + 1e-9][-1]; return z + w * (min(t, b) - a)

    def out(s, t): return any(a <= t + 1e-6 < b for a, b in s.free)

    def ball(s, t):
        for j, (a, b, way) in enumerate(s.locks):
            if a <= t < b:
                T = [q[0] for q in way]; p = np.array([np.interp(t - a, T, [q[k] for q in way]) for k in (1, 2)]); u = min(1, (t - a) / .16)
                if j: p = p + np.array([way[0][1], way[0][2]]) / s.br * 74 * (1 - u) ** 2
                return p
        k = max(0, sum(a <= t + 1e-6 for a, b in s.free) - 1); a, b = s.free[k]; c0, c1 = s.edge[k], s.edge[k + 1]; f = min(c1 - 1, c0 + max(0, t - a) * FPS * PER); q = np.interp(f, np.arange(c0, c1), s.base[c0:c1]) + s.turned(t)
        a = max([a for a, b in s.free if a <= t + 1e-6] or [0]); rr = s.br + (74 + 12 * math.sin(t * 4.3)) * sm((t - a) / .20)
        if t > s.end: rr += (t - s.end) ** 1.1 * 1500
        return np.array([math.cos(q), math.sin(q)]) * rr

    # ---- what is heard ------------------------------------------------------------------------------------------------------
    def sound(s, wav):
        """Locked in, the song comes through the wall: no bass, no top (the numbers are measured on the reference). Out: the record itself, untouched."""
        from scipy.signal import butter, sosfilt
        sr = 44100; pad = .5; a0 = max(0, s.t0 - pad); y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a0), '-t', str(s.dur + s.t0 - a0 + .2), '-i', s.src, '-ac', '2', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, 2); k = int((s.t0 - a0) * sr); n = int(s.n / FPS * sr)
        z = sosfilt(butter(4, 1250, 'low', fs=sr, output='sos'), sosfilt(butter(4, 285, 'high', fs=sr, output='sos'), y, axis=0), axis=0) * .85; y, z = y[k:k + n], z[k:k + n]; t = np.arange(len(y)) / sr; m = np.zeros(len(y))
        for a, b in s.free: b = b if b < s.end - .01 else 1e9; m = np.maximum(m, np.clip((t - a) / .018, 0, 1) * (1 - np.clip((t - b) / .05, 0, 1)))
        m = m[:, None]; o = y * m + z * (1 - m); o *= np.clip((t[-1] - t) / .5, 0, 1)[:, None]; from scipy.io import wavfile; wavfile.write(wav, sr, o.astype('f4'))              # floats: the master's own peaks stay as they are

    def setup(s):
        yy, xx = np.mgrid[0:H, 0:W].astype('f4'); s.rad = np.hypot(xx - CX, yy - CY).astype('f4'); s.ang = np.arctan2(yy - CY, xx - CX).astype('f4'); s.L = lib(); s.buf = np.zeros((H, W, 3), 'f4'); s.font = {}; s.num = {}; s.sp = np.random.default_rng(5)
        s.vig = (1 - .28 * np.clip((np.abs(yy - CY) / 960), 0, 1) ** 2)[..., None]; s.core = np.clip((R - 4 - s.rad) / 3, 0, 1)[..., None]

    def digits(s, v):
        if v not in s.num:
            q = '{:,}'.format(v); f = ImageFont.truetype(os.path.join(HERE, '..', 'fonts', 'Montserrat-ExtraBold.ttf'), 118); im = Image.new('L', (460, 180)); d = ImageDraw.Draw(im); cell = max(d.textlength(c, font=f) for c in '0123456789'); w = sum(cell if c != ',' else d.textlength(',', font=f) for c in q); x = 230 - w / 2
            for c in q: cw = cell if c != ',' else d.textlength(',', font=f); d.text((x + cw / 2, 90), c, font=f, fill=255, anchor='mm' if c != ',' else 'mm'); x += cw
            s.num[v] = np.asarray(im, 'f4') / 255
            if len(s.num) > 40: s.num.pop(next(iter(s.num)))
        return s.num[v]

    def frame(s, i):
        t = i / FPS; f = int(s.first[min(i, s.n)]); gone = t >= s.end
        up = lambda a, b: sm((t - a) / .10) * (1 - sm((t - b) / .32)); L = .50 * max([up(a, b) * (.45 if j == 0 else 1) for j, (a, b) in enumerate(s.free)]); lit = L; glow = L
        last = max([(q, a) for q, a in s.hits if q <= t + 1e-6] or [(-9, 0)]); hit = math.exp(-(t - last[0]) / .085) * (0 if s.out(t) else 1)
        g = (s.gap[f:f + NV] + s.spin[i]).astype('f4'); h = s.half[f:f + NV].astype('f4'); p = lambda a: a.ctypes.data_as(ctypes.c_void_p); F = ctypes.c_float
        pal = np.ascontiguousarray(s.pal if t < s.D2 else s.pal2)
        s.L.rings(p(s.buf), p(s.rad), p(s.ang), W, H, F(R), F(P), f, s.total, p(np.ascontiguousarray(g)), p(np.ascontiguousarray(h)), p(pal), len(pal), F(.33), F(lit), F(glow), F(last[1]), F(hit), F(0)); a = s.buf * s.vig
        lay = np.zeros((H, W, 3), 'f4'); hue = (t * .42) % 1; col = cv2.cvtColor(np.array([[[hue * 360, .55, 1.]]], 'f4'), cv2.COLOR_HSV2RGB)[0, 0]
        for j in range(max(0, i - 16), i):                                                       # sparks of the rings that broke in the last half second
            nb = int(s.first[min(j + 1, s.n)] - s.first[min(j, s.n)])
            if nb and j / FPS >= 0:
                rg = np.random.default_rng(9000 + j); age = (i - j) / FPS; o = s.ball(j / FPS); q0 = math.atan2(o[1], o[0])
                for _ in range(7 * nb): q = q0 + rg.normal(0, .55); sp = rg.uniform(40, 330); rr = R + 8 + sp * age; b = (1 - age / .54) ** 2 * rg.uniform(.35, 1); x, y = CX + math.cos(q + .5 * age * rg.normal()) * rr, CY + math.sin(q + .3 * age * rg.normal()) * rr; cv2.circle(lay, (int(x * 16), int(y * 16)), int(rg.uniform(1.3, 3.4) * 16), tuple(float(b * c) for c in pal[1]), -1, cv2.LINE_AA, 4)
        m = 16; pp = [s.ball(max(0, t - q / FPS / 6)) for q in range(m)]                             # the trail: where it was over the last 2.7 frames
        for q in range(m - 1, -1, -1): u = 1 - q / m; cv2.circle(lay, (int((CX + pp[q][0]) * 16), int((CY + pp[q][1]) * 16)), int((5 + 17 * u) * 16), tuple(float(c * (.10 + .9 * u ** 2)) for c in col), -1, cv2.LINE_AA, 4)
        cv2.circle(lay, (int((CX + pp[0][0]) * 16), int((CY + pp[0][1]) * 16)), int(15 * 16), (1.25, 1.25, 1.25), -1, cv2.LINE_AA, 4)
        if gone:                                                                                    # the last ring: one wide, soft wave
            u = t - s.end; w = np.exp(-((s.rad - R - u * 1500) / (60 + 120 * u)) ** 2)[..., None] * math.exp(-u * 3.2) * .8; a = a + w * pal[1]
        num = s.digits(s.total - f); y0, x0 = CY - 90, CX - 230; z = np.zeros((H, W, 1), 'f4'); z[y0:y0 + 180, x0:x0 + 460, 0] = num; lay = lay * (1 - z * .75); a = np.maximum(a, 0) + lay + z * np.array([1.7, 1.68, 1.62], 'f4')
        sm_ = cv2.resize(np.clip(a - .55, 0, 2) + lay * .8, (W // 6, H // 6), interpolation=cv2.INTER_AREA); bl = cv2.GaussianBlur(sm_, (0, 0), 5) * .22 + cv2.GaussianBlur(sm_, (0, 0), 17) * .20; a = a + cv2.resize(bl, (W, H), interpolation=cv2.INTER_LINEAR) * (1 - .55 * s.core)
        a = np.where(a > .7, .7 + .3 * (1 - np.exp(-(a - .7) / .3)), a); return (np.clip(a, 0, 1) * 255 + .5).astype('u1')


def main():
    song, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; F = Film(song, seed); F.setup(); print('window %.2f + %.2f, drop %.2f, rings %d, ink %s, out: %s' % (F.t0, F.dur, F.D, F.total, F.ink, ' '.join('%.2f-%.2f' % x for x in F.free)))
    if '--frames' in sys.argv:
        fs = [int(float(x) * FPS) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; im = [cv2.resize(F.frame(i), (432, 768), interpolation=cv2.INTER_AREA) for i in fs]; n = 5; im += [np.zeros_like(im[0])] * (-len(im) % n); Image.fromarray(np.vstack([np.hstack(im[k:k + n]) for k in range(0, len(im), n)])).save(out); return
    wav = out[:-4] + '.wav'; F.sound(wav); tmp = out[:-4] + '.part.mp4'; p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-maxrate', '24M', '-bufsize', '40M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    for i in range(F.n): p.stdin.write(F.frame(i).tobytes())
    p.stdin.close()
    if p.wait(): sys.exit(1)
    os.replace(tmp, out); os.remove(wav); json.dump(dict(K.record(), plan=dict(t0=round(F.t0, 3), t1=round(F.t0 + F.n / FPS, 3), drop=round(F.t0 + F.D, 3), rings=F.total)), open(out[:-4] + '.json', 'w'))


if __name__ == '__main__': main()
