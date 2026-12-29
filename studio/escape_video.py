#!/usr/bin/env python3
"""physics.bounce.lab, style `escape` (2026-12-28): one ball, some fifteen hundred rings, and only the song lets it out.

    python studio/escape_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]

While the song is quiet the ball is locked in: it bounces round the core on every half beat, the rings are dark and the number stands still. The gap
in the rings keeps just missing it. On the drop it finds the gap, everything lights up, and the number runs: a ring breaks for every ring it counts,
two or three a frame, faster on the drums. Before the next part of the song it is locked in once more; the last ring breaks on the last downbeat.
The chords in the core are real reflections: in a circle they are all the same length, so at a steady speed every wall is one half beat away.
From Dylan's reference (a page of one ball and many rings); the picture, the music and the ending are ours. Knobs: ink, turn."""
import ctypes, json, math, os, random, subprocess, sys, tempfile
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
import knobs as K
W, H, FPS = 1080, 1920, 30
CX, CY, R, P = 540, 930, 232., 10.                 # the core, and how far apart the rings are (10 px: still rings after a 720p encode)
NV = int((math.hypot(CX, H - CY) - R) / P) + 3
INKS = {'ember': ['#ffe2a6', '#ffb84d', '#ff8a3c', '#f2495c', '#a23a9a', '#4b3aa8'], 'reef': ['#d6ffe0', '#7fe9b8', '#38d0c4', '#2a93e0', '#4a5be0', '#5b2fa5'], 'orchid': ['#ffd9ea', '#ff9cc6', '#f56fb4', '#b45cf0', '#5f62f0', '#2f8fd8']}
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
        r = random.Random(seed * 104729 + 11); s.r = r; s.slug = os.path.basename(song_dir.rstrip('/')); s.song = json.load(open(os.path.join(song_dir, 'song.json'))); bt = np.array(s.song['beat_times']); s.src = os.path.join(song_dir, 'master.ogg')
        if s.slug not in DROP: print('skip: no drop picked for', s.slug); sys.exit(3)
        s.ink = K.pick('ink', list(INKS), r); s.pal = np.array([hexc(c) for c in INKS[s.ink]], 'f4'); s.pal2 = np.array([hexc(c) for c in INKS[{'reef': 'ember', 'ember': 'orchid', 'orchid': 'reef'}[s.ink]]], 'f4'); turn = {'left': -1, 'right': 1}[K.pick('turn', ['left', 'right'], r)]
        d = int(np.argmin(abs(bt - DROP[s.slug]))); beat = float(np.median(np.diff(bt))); pre = min(d, 4 * max(2, round(6.4 / beat / 4)) if d >= 12 else d); post = 4 * round(23.5 / beat / 4); post = min(post, len(bt) - d - 2)
        s.t0 = float(bt[d - pre]); T = lambda k: float(bt[min(len(bt) - 1, d + k)]) - s.t0; s.beat = beat; s.D = T(0); s.end = T(post); s.dur = s.end + .95; s.n = int(s.dur * FPS)
        lv = lambda a, b: float(np.sqrt((yy_[int(a * 12000):int(b * 12000)] ** 2).mean() + 1e-9)); yy_ = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(s.t0), '-t', str(s.dur + .2), '-i', s.src, '-ac', '1', '-ar', '12000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'f4')
        mid = min(range(4 * round(post * .36 / 4), 4 * round(post * .68 / 4) + 1, 4), key=lambda q: lv(T(q - 4), T(q)) / lv(T(q), T(q + 4))); s.lock = T(mid - 4); s.D2 = T(mid)       # one bar locked in, where the song itself thins out most
        tease = T(-pre + 4); s.free = [(tease, tease + beat * .98), (s.D, s.lock), (s.D2, s.end)]
        y = yy_; h = 12000 // FPS
        lo = cv2.GaussianBlur(y[None], (0, 0), 14)[0]; e = lambda q: np.sqrt((q[:len(q) // h * h].reshape(-1, h) ** 2).mean(1) + 1e-9)
        k = e(lo); k = np.pad(k, (0, max(0, s.n + 3 - len(k)))); on = np.maximum(0, k - np.concatenate([[k[0]] * 2, k[:-2]])); on = on / (np.percentile(on, 97) + 1e-6); s.kick = np.zeros(s.n + 2); v = 0
        for i in range(s.n + 2): v = max(v * .80, min(1, on[i])); s.kick[i] = v
        # rings a frame: whole numbers, so that the pattern of the rings itself never crawls; only the gap runs through it
        w = np.array([(0 if not any(a <= i / FPS < b for a, b in s.free) else 1 if i / FPS < s.D else 3 if s.kick[i] > .45 else 2) for i in range(s.n + 1)]); s.total = int(w.sum()) // 100 * 100; ex = int(w.sum()) - s.total      # a round number: a few of the fast frames go one slower
        q = np.argsort(np.where(w == 3, s.kick[:s.n + 1], 9)); w[q[:ex]] -= w[q[:ex]] == 3; s.total = int(w.sum()); s.first = np.concatenate([[0], np.cumsum(w)])[:s.n + 1]; s.path(turn)

    def path(s, turn):
        """The gap of every ring, and the ball's way: chords while it is locked in, along the gap while it is free."""
        N = s.total + NV + 5; r = np.random.default_rng(s.r.randrange(1 << 30)); sl = np.zeros(N); k = 0; sg = turn
        while k < N: m = int(r.integers(150, 330)); sl[k:k + m] = sg * r.uniform(.013, .024); k += m; sg = -sg if r.random() < .55 else sg
        base = np.cumsum(cv2.GaussianBlur(sl[None], (0, 0), 26)[0]); jag = r.normal(0, .10, N) + .16 * np.sign(r.normal(0, 1, N)) * (r.random(N) < .16); wide = .82 + .22 * np.sin(np.arange(N) / 61. + 1.3) + .16 * np.sin(np.arange(N) / 23.)
        s.gap = base + jag * .5; s.half = np.clip(wide + r.normal(0, .07, N), .5, 1.25); s.base = base; s.spin = np.zeros(s.n + 2); s.hits = []; s.pos = np.zeros((s.n + 2, 2)); s.sub = {}
        step = math.pi - 2 * math.radians(24); hb = s.beat / 2; s.br = R - 15; s.locks = []; pin = 0.
        for a, b in [(0, s.free[0][0]), (s.free[0][1], s.free[1][0]), (s.free[1][1], s.free[2][0])]:
            i0 = int(math.ceil(a * FPS - 1e-6)); f = s.first[i0]; m = max(1, round((b - a) / hb)); q0 = s.base[f] + pin; ts = np.linspace(a, b, m + 1); sg_ = s.r.choice([1, -1]); hit = q0 + sg_ * step * np.arange(m + 1)
            g = s.guide(q0 if a else None, hit, s.half[f]) - s.base[f]; s.locks.append((a, b, list(zip(hit, ts)))); s.hits += [(ts[j], hit[j]) for j in range(1 if a else 0, m)]
            for i in range(i0, s.n + 2): s.spin[i] = np.interp(min(i / FPS, b), ts, g) if m < 3 else s.ease(ts, g, min(i / FPS, b))
            pin = s.spin[s.n + 1]

    @staticmethod
    def ease(ts, g, t):
        """A smooth line through the gap's places at the hits, never past them (monotone cubic)."""
        d = np.diff(g) / np.diff(ts); m = np.concatenate([[d[0]], np.where(d[:-1] * d[1:] > 0, 2 * d[:-1] * d[1:] / (d[:-1] + d[1:] + 1e-12), 0), [d[-1]]]); j = min(len(ts) - 2, max(0, int(np.searchsorted(ts, t, 'right')) - 1)); h = ts[j + 1] - ts[j]; u = (t - ts[j]) / h
        return float((1 + 2 * u) * (1 - u) ** 2 * g[j] + u * (1 - u) ** 2 * h * m[j] + u * u * (3 - 2 * u) * g[j + 1] + u * u * (u - 1) * h * m[j + 1])

    @staticmethod
    def guide(start, hit, half):
        """Where the gap is at every hit: never where the ball lands, often only just beside it, and there at the last one. Least turning wins."""
        n = 180; G = np.arange(n) * 2 * math.pi / n; m = len(hit) - 1; mv = np.arange(-40, 41); cost = np.full((m + 1, n), 1e9); back = np.zeros((m + 1, n), int); off = lambda j: np.abs((hit[j] - G + math.pi) % (2 * math.pi) - math.pi)
        z = int(round((start or 0) % (2 * math.pi) / (2 * math.pi) * n)) % n; cost[0] = np.where(off(0) > half + .14, 0, 1e9) if start is None else np.where(np.arange(n) == z, 0, 1e9)
        for j in range(1, m + 1):
            c = np.stack([np.roll(cost[j - 1], k) + (k * 2 * math.pi / n) ** 2 for k in mv]); q = c.argmin(0); cost[j] = c.min(0); back[j] = mv[q]; o = off(j)
            if j < m: cost[j] += np.where(o < half + .14, 1e6, 0) - .10 * (o < half + .34)
            else: cost[j] += np.where(o < .04, 0, 1e9)
        k = int(cost[m].argmin())
        if cost[m][k] > 1e5: print('skip: no way round the walls'); sys.exit(3)
        w = [0] * (m + 1); x = k
        for j in range(m, 0, -1): w[j] = back[j][x]; x = (x - back[j][x]) % n
        g = np.zeros(m + 1); g[0] = start if start is not None else hit[0] + ((G[x] - hit[0] + math.pi) % (2 * math.pi) - math.pi); g[1:] = g[0] + np.cumsum(w[1:]) * 2 * math.pi / n; return g

    def ball(s, t):
        for a, b, pts in s.locks:
            if a <= t < b:
                j = min(len(pts) - 2, int((t - a) / (b - a) * (len(pts) - 1))); (q0, t0), (q1, t1) = pts[j], pts[j + 1]; u = (t - t0) / (t1 - t0); p = np.array([math.cos(q0) * (1 - u) + math.cos(q1) * u, math.sin(q0) * (1 - u) + math.sin(q1) * u]) * s.br
                if j == 0 and a > 0: p = p + np.array([math.cos(q0), math.sin(q0)]) * 74 * (1 - u) ** 2
                return p
        return s.orbit(t)

    def orbit(s, t):
        x = min(max(t * FPS, 0), s.n); i = int(x); u = x - i; f = s.first[i] * (1 - u) + s.first[min(s.n, i + 1)] * u; q = np.interp(f, np.arange(len(s.base)), s.base) + s.spin[min(i, s.n)]
        a = max([a for a, b in s.free if a <= t + 1e-6] or [0]); rr = s.br + (74 + 10 * math.sin(t * 5)) * sm((t - a) / .22)
        if t > s.end: rr += (t - s.end) ** 1.1 * 1500
        return np.array([math.cos(q), math.sin(q)]) * rr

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
        t = i / FPS; f = int(s.first[min(i, s.n)]); k = s.kick[i]; free = t >= s.D and any(a <= t < b for a, b in s.free); gone = t >= s.end
        up = lambda a, b: sm((t - a) / .10) * (1 - sm((t - b) / .32)); L = .50 * max(up(s.D, s.lock), up(s.D2, s.end + .3)) + .16 * up(*s.free[0]); lit = L * (1 + .10 * k); glow = L * (.9 + .35 * k)
        last = max([(q, a) for q, a in s.hits if q <= t + 1e-6] or [(-9, 0)]); hit = math.exp(-(t - last[0]) / .085) * (0 if any(a <= t < b for a, b in s.free) else 1)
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
    song, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; F = Film(song, seed); F.setup(); print('window %.2f + %.2f, drop %.2f, locked %.2f, again %.2f, end %.2f, rings %d, ink %s' % (F.t0, F.dur, F.D, F.lock, F.D2, F.end, F.total, F.ink))
    if '--frames' in sys.argv:
        fs = [int(float(x) * FPS) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; im = [cv2.resize(F.frame(i), (432, 768), interpolation=cv2.INTER_AREA) for i in fs]; n = 5; im += [np.zeros_like(im[0])] * (-len(im) % n); Image.fromarray(np.vstack([np.hstack(im[k:k + n]) for k in range(0, len(im), n)])).save(out); return
    tmp = out[:-4] + '.part.mp4'; p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-ss', '%.4f' % F.t0, '-t', '%.4f' % (F.n / FPS), '-i', F.src, '-map', '0:v', '-map', '1:a', '-af', 'afade=t=out:st=%.2f:d=0.5' % (F.n / FPS - .5), '-c:v', 'libx264', '-preset', 'medium', '-crf', '15', '-maxrate', '24M', '-bufsize', '40M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    for i in range(F.n): p.stdin.write(F.frame(i).tobytes())
    p.stdin.close()
    if p.wait(): sys.exit(1)
    os.replace(tmp, out); json.dump(dict(K.record(), plan=dict(t0=round(F.t0, 3), t1=round(F.t0 + F.n / FPS, 3), drop=round(F.t0 + F.D, 3), rings=F.total)), open(out[:-4] + '.json', 'w'))


if __name__ == '__main__': main()
