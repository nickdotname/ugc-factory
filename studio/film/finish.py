"""Puts a film of studio/film/ together: the drawn parts, the lens, the words, the narrator and the song.
    python studio/film/finish.py land|sea|ear PARTS_DIR OUT.mp4 [--frames 0,40]      (numpy, Pillow, ffmpeg only: bpy is not needed)"""
import glob, itertools, json, math, os, re, subprocess, sys, types, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); STUDIO = os.path.dirname(HERE); REPO = os.path.dirname(STUDIO); sys.path[:0] = [HERE, STUDIO]
W, H, SR = 1080, 1920, 44100
F = lambda n, s: ImageFont.truetype(os.path.join(REPO, 'fonts', n), s)


def film(name):
    """The film's plan without Blender: its module only needs these names to import."""
    for m in ('bpy', 'bmesh', 'mathutils'): sys.modules.setdefault(m, types.SimpleNamespace(Vector=tuple, Matrix=None, Euler=None, Quaternion=None))
    sys.modules.setdefault('kit', types.SimpleNamespace(TAU=math.tau, lin=lambda c: c)); import importlib; m = importlib.import_module(name); return m, m.plan()


def load(p, a, d):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % max(0, a), '-t', '%.4f' % d, '-i', p, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True); x = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy(); n = int(d * SR); return np.vstack([x, np.zeros((max(0, n - len(x)), 2), np.float32)])[:n]


def song(slug, a, d, vocals=True):
    p = os.path.join(STUDIO, 'songs', slug); return load(os.path.join(p, 'master.ogg'), a, d) if vocals else sum(load(os.path.join(p, 'stems', s + '.ogg'), a, d) for s in ('Drums', 'Bass', 'Other'))


def lowpass(x, fc): X = np.fft.rfft(x, axis=0); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(X / (1 + (f / fc) ** 4)[:, None], len(x), axis=0).astype(np.float32)
def noise(n, seed=0): return np.random.default_rng(seed).normal(0, 1, (n, 2)).astype(np.float32)
def put(y, x, t, g=1.0): i = int(t * SR); m = min(len(x), len(y) - i); y[i:i + m] += x[:m] * g if m > 0 else 0


def read(first, n, st):
    """The narrator's paragraphs at their starts: (sound, [(from, to, word)])."""
    d = json.load(open(os.path.join(HERE, 'voice', 'read.json')))[first:first + n]; out, words = [], []
    for x, t in zip(d, st): y = load(os.path.join(HERE, 'voice', x['wav']), 0, 30); k = np.nonzero(np.abs(y).max(1) > 1e-3)[0]; y = y[:k[-1] + 2000]; out.append((t, y)); L = ' '.join(x['lines']).split(); hw = x['heard']; words.append((t, L, hw))
    return out, words


def say(words, fix=None):
    """Captions of up to four words, timed by what was heard; the written words are shown, not the recogniser's."""
    C = []
    for t, L, hw in words:
        n, m = len(L), len(hw); at = lambda i: hw[min(m - 1, int(round(i * (m - 1) / max(1, n - 1))))]; ph, row = [], []
        for i in range(n):
            row.append(i)
            if re.search(r'[.,?!]$', L[i]) or i == n - 1: ph.append(row); row = []
        j = 0
        while j < len(ph) - 1:                                                                    # "two, five, eight, zero," stays together; no line of one short word
            if len(' '.join(L[k] for k in ph[j] + ph[j + 1])) <= 20 and not re.search(r'[.?!]$', L[ph[j][-1]]): ph[j] += ph.pop(j + 1)
            else: j += 1
        for row in ph:                                                                            # a long phrase in even pieces
            q = max(1, math.ceil(len(' '.join(L[k] for k in row)) / 21)); best = min(itertools.combinations(range(1, len(row)), q - 1), key=lambda c: max(len(' '.join(L[k] for k in row[x:y])) for x, y in zip((0,) + c, c + (len(row),)))) if q > 1 else ()
            for x, y in zip((0,) + best, best + (len(row),)): C.append([t + at(row[x])[1], t + at(row[y - 1])[2] + .12, ' '.join(L[k] for k in row[x:y])])
    for a, b in zip(C, C[1:]): a[1] = min(max(a[1], min(b[0], a[1] + .5)), b[0])
    return C


# ---- what each film says and sounds like ---------------------------------------------------------------------------------
def land(P, M):
    B = M.BAR; D = M.DOWN; T = [(0.05, B, 'a town\non a record'), (B, 2 * B, 'it builds whatever\nyou comment'), (2 * B, 3 * B, 'somebody says\nlighthouse'), (3 * B, 4 * B, 'somebody says\nflying whale'), (4 * B, 5 * B, 'somebody says\ngiant cat'), (5 * B, 6 * B, 'somebody says\nferris wheel'), (6 * B, D, 'every day\nit grows'), (D + .1, 9 * B, 'what goes\nhere first?')]
    y = song('prologue', M.T0, P['dur']); n = int(.05 * SR); y[:n] *= np.linspace(0, 1, n)[:, None]; y[-n * 4:] *= np.linspace(1, 0, n * 4)[:, None]
    for k, t in M.UP.items():                                                                 # each thing lands with a soft thump and a rising chime
        u = np.arange(int(.5 * SR)) / SR; put(y, (np.sin(math.tau * (62 * u + 6 * (1 - np.exp(-30 * u)))) * np.exp(-9 * u))[:, None] * np.ones((1, 2)), t + .12, .5)
    return y, [(a, b, s, 'toy') for a, b, s in T], 'Prologue: Before'


def spoken(name, st):
    """An ElevenLabs reading (eleven_say.py), each line at its time: [(from, sound, seconds)]."""
    d = json.load(open(os.path.join(HERE, 'voice', name + '.json'))); out = []
    for x, t in zip(d, st): v = load(os.path.join(HERE, 'voice', x['wav']), 0, 20); k = np.nonzero(np.abs(v).max(1) > 1e-3)[0]; v = v[:k[-1] + 1]; out.append((t, v / np.sqrt((v ** 2).mean()) * .15, len(v) / SR))
    return out


def tight(v, gap=.13):
    """The same line with its pauses cut to `gap` seconds, so that it fits between two beats."""
    h = SR // 100; n = len(v) // h; q = np.sqrt((v[:n * h] ** 2).mean(1).reshape(n, h).mean(1)); low = q < q.max() * .05; keep = np.ones(n, bool); r = 0
    for i in range(n): r = r + 1 if low[i] else 0; keep[i] = r <= gap * 100
    out = []; i = 0
    while i < n:
        j = i
        while j < n and keep[j]: j += 1
        c = v[i * h:j * h].copy(); m = min(len(c) // 2, 220)
        if m: c[:m] *= np.linspace(0, 1, m)[:, None]; c[-m:] *= np.linspace(1, 0, m)[:, None]
        out.append(c); i = j
        while i < n and not keep[i]: i += 1
    y = np.vstack(out); return y[:np.flatnonzero(np.abs(y).max(1) > .04 * np.abs(y).max())[-1] + SR // 50]


def sentence(v):
    """Only what comes before the first pause of a line."""
    h = SR // 100; n = len(v) // h; q = np.sqrt((v[:n * h] ** 2).mean(1).reshape(n, h).mean(1)); low = q < q.max() * .05; k = next(i for i in range(15, n - 8) if low[i:i + 8].all()); return v[:(k + 2) * h]


def under(slug, a, D, V, low=.27):
    """The song below a voice: the singing steps out while it talks, the band ducks."""
    g = np.zeros(int(D * SR), np.float32)
    for t, v, L in V: g[int(max(0, t - .12) * SR):int((t + L + .12) * SR)] = 1
    for i, j in np.flatnonzero(np.diff(np.r_[1, g, 1])).reshape(-1, 2):                             # a breath between two lines is no place for half a sung word
        if j - i < .9 * SR: g[i:j] = 1
    k = int(.09 * SR); g = np.convolve(g, np.ones(k) / k, 'same')[:, None]; p = os.path.join(STUDIO, 'songs', slug, 'stems'); y = sum(load(os.path.join(p, s + '.ogg'), a, D) for s in ('Drums', 'Bass', 'Other')) * (1 - (1 - low) * g) + load(os.path.join(p, 'Vocals.ogg'), a, D) * (1 - g)
    for t, v, _ in V: put(y, v, t)
    return y.astype(np.float32)


def park(P, M):
    B = M.BAR; ask = {1: .86, 2: .66, 3: .66, 4: .66, 5: .70}; st = [.10] + [B * k + .06 for k in range(1, 6)] + [6 * B + .06, 7.17 * B]; V = spoken('park', st); V[0], V[-1] = spoken('park2', [st[0], st[-1]]); T = [(.05, B, 'you comment a ride\nsomething moves in')]
    for k, a, b in ((1, 'roller coaster', 'that\u2019s a sea serpent'), (2, 'night light', 'the dragon\u2019s mostly asleep'), (3, 'carousel', 'she glows for free'), (4, 'swings', 'just mind the antlers'), (5, 'ferris wheel', 'he turns it by hand')): T += [(B * k, B * k + ask[k], '>' + a), (B * k + ask[k], B * (k + 1), '>' + a + '\n' + b)]
    T += [(6 * B + .06, 6 * B + 1.32, 'nobody asked\nfor the whale'), (6 * B + 1.32, 7.15 * B, 'he just\nlikes it here'), (7.16 * B, 9 * B, 'the comments pick\nwhat moves in next\n>...')]; D = P['dur']; y = under('prologue', M.T0, D, V); n = int(.05 * SR); y[:n] *= np.linspace(0, 1, n)[:, None]; y[-n * 2:] *= np.linspace(1, 0, n * 2)[:, None]
    for k, t in enumerate(sorted(v for q, v in M.UP.items() if q in ('lighthouse', 'jelly', 'house', 'wheel', 'whale'))):        # it lands: a soft thump, then sparkles going up
        u = np.arange(int(.5 * SR)) / SR; put(y, (np.sin(math.tau * (58 * u + 6 * (1 - np.exp(-30 * u)))) * np.exp(-9 * u))[:, None] * np.ones((1, 2)), t, .4)
        for j in range(7): v = np.arange(int(.35 * SR)) / SR; f = 1318.5 * 2 ** ((0, 3, 7, 10, 12, 15, 19)[j] / 12); put(y, (np.sin(math.tau * f * v) * np.exp(-13 * v))[:, None] * np.array([[.6 + .4 * (j % 2), 1 - .4 * (j % 2)]]), t + .05 * j, .035)
    return y, [(a, b, s, 'toy') for a, b, s in T], 'Prologue: Before'


def village(P, M):
    """The song moves in piece by piece, the way the village does: far away at first, then the ducks (the soft pads), the frog (bass), the rocks (drums), then everyone a word. The last word is left out, and everything waits for it."""
    D = P['dur']; T0 = M.J['song0']; w = [x[1] for x in M.J['words']]; gold = w[-1]; back = 18.8; q = M.IN; p = os.path.join(STUDIO, 'songs', 'silver-and-gold', 'stems'); S = {k: load(os.path.join(p, k + '.ogg'), T0, D) for k in ('Drums', 'Bass', 'Other', 'Vocals')}; t = np.arange(int(D * SR)) / SR; on = lambda a, b=1e9, r=.05: (np.clip((t - a) / r, 0, 1) * np.clip((b - t) / r, 0, 1))[:, None]
    V = spoken('village2', [.02, q + .14, 2 * q - .22, 2 * q + 1.42, 3 * q - .10, 3 * q + 1.00, 16.86, 18.26]) if os.path.exists(os.path.join(HERE, 'voice', 'village2.json')) else []
    V = [(a, tight(sentence(v) if k == 3 else v, .07 if k in (2, 4) else .13)) for k, (a, v, _) in enumerate(V)]; V = [(a, v, len(v) / SR) for a, v in V]; g = np.zeros(len(t), np.float32)          # "every comment sings a word" has to be over when the first one sings
    for a, v, L in V: g[int(max(0, a - .10) * SR):int((a + L + .10) * SR)] = 1
    k = int(.08 * SR); g = np.convolve(g, np.ones(k) / k, 'same')[:, None]; hush = 1 - on(gold - .01, back, .04); duck = (1 - .55 * g) * hush
    y = lowpass(sum(S.values()), 300) * on(-1, q + .05, .3) * 1.1 * (1 - .4 * g) + S['Other'] * on(q - .02) * (1.2 + 2.6 * on(-1, 2 * q + .2, .4)) * duck + S['Bass'] * on(2 * q) * 1.25 * duck + S['Drums'] * on(3 * q) * 2.4 * duck + S['Vocals'] * on(w[0] - .06, gold - .03) * 1.35
    echo = S['Other'][int((gold - .5) * SR):int(gold * SR)]                      # what was sounding rings out over the empty house
    for j in range(1, 5): put(y, lowpass(echo, 1500 / j) * np.hanning(len(echo))[:, None], gold - .12 + .27 * j, .5 * .55 ** j)
    r = np.random.default_rng(3)
    for a in np.arange(gold + .35, back - .2, .42):                                                 # crickets, very small, while it waits
        for j in range(3): u = np.arange(int(.035 * SR)) / SR; put(y, (np.sin(math.tau * 4300 * u) * np.sin(math.pi * u / .035))[:, None] * np.array([[.4 + .6 * r.random(), .4 + .6 * r.random()]]), a + .05 * j, .018)
    drop = [(M.DUCKS_IN + .12 * k, .22) for k in range(5)] + [(M.FROG_IN, 1.0), (M.CROWN_IN, .3)] + [(a, .7) for a in M.ROCKS_IN] + [(a - .02, .34) for a in w[:-1]] + [(M.FLOCK_IN + .1 * k, .25) for k in range(3)] + [(M.DRAGON_IN, .8)]
    for a, f in drop: u = np.arange(int(.22 * SR)) / SR; put(y, (np.sin(math.tau * ((150 - 80 * f) * u + 7 * (1 - np.exp(-34 * u)))) * np.exp(-20 * u))[:, None] * np.ones((1, 2)), a, .16 + .20 * f)      # everybody lands with a soft thump
    for j in range(9): u = np.arange(int(.5 * SR)) / SR; f = 1046.5 * 2 ** ((0, 2, 4, 7, 9, 12, 14, 16, 19)[j] / 12); put(y, (np.sin(math.tau * f * u) * np.exp(-9 * u))[:, None] * np.array([[.4 + .6 * (j % 2), 1 - .6 * (j % 2)]]), M.SNOW_IN + .07 * j, .035)
    for a, v, _ in V: put(y, v, a, .85)
    y *= 1.35; n = int(.35 * SR); y[-n:] *= np.linspace(1, 0, n)[:, None]; return y.astype(np.float32), [], 'Silver and Gold'


def sea(P, M):
    D = P['dur']; v, w = read(0, 6, P['st']); y = np.zeros((int(D * SR), 2), np.float32); s0 = M.LYRIC[0] - P['lyric']; end = P['lyric']; m = song('subway-maintenance', s0, D, False); wet = lowpass(m, 420) * 1.5; dry = P['shots']; t = np.arange(len(m)) / SR; c = [x['t0'] for x in P['shots']]
    k = ((t > c[1]) & (t < c[2]) | (t > c[3])).astype(np.float32); q = 1200; k = np.convolve(np.pad(k, q, 'edge'), np.ones(q) / q, 'same')[q:-q][:, None]; bed = (m * (1 - k) + wet * k); duck = np.where(t < end - .2, .34, 0.)[:, None]; duck = np.where((t < .0)[:, None], 1, duck); y += (bed * duck).astype(np.float32); full = song('subway-maintenance', s0, D); up = np.clip((t - (end - .2)) / .15, 0, 1)[:, None]; y += (full * up).astype(np.float32)
    for a, x in v: put(y, x / np.abs(x).max(), a, .80)
    b = c[2]; hit = b + (c[3] - c[2]) * .46; n = int(1.8 * SR); e = np.exp(-np.arange(n) / SR * 2.6)[:, None]; put(y, lowpass(noise(n, 1), 1800) * e, hit, .55); put(y, lowpass(noise(n, 2), 220) * e, hit, 1.3); g = c[3] + (c[4] - c[3]) * .44; put(y, lowpass(noise(n, 3), 130) * e, g, 1.6)
    for t0 in (c[1], c[3]): n = int(.7 * SR); u = np.arange(n) / SR; put(y, lowpass(noise(n, 5), 700) * (np.sin(math.pi * u / .7) ** 2)[:, None], t0 - .1, .5)
    r = np.random.default_rng(4)
    for _ in range(34): a = r.choice([r.uniform(c[1], c[2]), r.uniform(c[3], D - .3)]); u = np.arange(int(.05 * SR)) / SR; f = r.uniform(300, 900); put(y, (np.sin(math.tau * (f * u + 5200 * u * u)) * np.sin(math.pi * u / .05))[:, None] * np.ones((1, 2)), a, .045)
    n = int(.4 * SR); y[-n:] *= np.linspace(1, 0, n)[:, None]; C = [(a, b_, s, 'sign') for a, b_, s in say(w)]; return y, C, 'Subway Maintenance'


def sea2(P, M):
    """The second cut, closer to what minutemapnyc does (nyc.py): the question from the first picture, a big number, and a map in it.
    Dylan: "the subway one had more references. This whole account is good nyc inspo"."""
    import nyc
    c = [x['t0'] for x in P['shots']]; d = json.load(open(os.path.join(HERE, 'voicemap', 'read.json')))[0]; v = load(os.path.join(HERE, 'voicemap', d['wav']), 0, 20); k = np.nonzero(np.abs(v).max(1) > 1e-3)[0]; v = v[:k[-1] + 2000]; at = c[5]; m = round((len(v) / SR + .55) * M.FPS) / M.FPS
    Q = dict(P, dur=P['dur'] + m, lyric=P['lyric'] + m, st=P['st'][:5] + [P['st'][5] + m], shots=[dict(x, t0=x['t0'] + m * (i >= 5), t1=x['t1'] + m * (i >= 5)) for i, x in enumerate(P['shots'])]); y, _, title = sea(Q, M); y *= .94; put(y, v / np.abs(v).max(), at + .15, .76)
    _, w = read(0, 6, Q['st']); R = []                                                              # every word: (from, to, the row it is in, its place)
    for t, L, hw in w + [(at + .15, ' '.join(d['lines']).split(), d['heard'])]:
        i = 0
        for a, b, s in say([(t, L, hw)]):
            r = s.split(); T = [t + hw[min(len(hw) - 1, int(round((i + j) * (len(hw) - 1) / max(1, len(L) - 1))))][1] for j in range(len(r))] + [b]; i += len(r); R += [(T[j], T[j + 1], tuple(r), j) for j in range(len(r))]
    stops = [x['t0'] / Q['dur'] for x in Q['shots'][1:]] + [at / Q['dur']]; n3 = next(a for a, b, r, j in R if r[j].lower() == 'more') if any(r[j].lower() == 'more' for _, _, r, j in R) else c[2] + 4.2; A = (('WHAT IF FISH', 118, nyc.WHT), ('TOOK THE SUBWAY?', 150, nyc.YEL)); B = (('REALLY.', 150, nyc.YEL),)
    big = [(-1, c[1] + .02, A), (c[1] + .02, c[2], B), (n3, c[3], (('2,500+ CARS.', 150, nyc.YEL), ('ON PURPOSE.', 104, nyc.WHT))), (at + m * .62, at + m, (('6 STATES.', 150, nyc.YEL), ('ONE LINE.', 104, nyc.WHT))), (Q['st'][5] + .3, Q['lyric'] - .1, (('NEVER DELAYED.', 130, nyc.YEL),))]
    def over(im, t):
        nyc.line(im, min(1, t / Q['dur']), stops)
        for a, b, rows in big:
            if a <= t < b: nyc.lay(im, nyc.big(rows), 385, 1 if a < 0 else .55 + .45 * nyc.back((t - a) / .22))
        for a, b, r, j in R:
            if a <= t < b and t < Q['lyric']: nyc.lay(im, nyc.spoken(r, j), 1470); break
    k0 = int(round(at * M.FPS)); return y, [], title, over, (k0, int(round(m * M.FPS)), lambda u: nyc.chart(u))


def staten(P, M):
    """One flight over the harbour (staten.py): the reference's whooshes, its boxed words, the map that the city turns into."""
    import flight as FL, statenmap as SM
    D = P['dur']; d = json.load(open(os.path.join(HERE, 'voicestaten', 'read.json'))); A = FL.ST; m = song('subway-maintenance', M.SONG0, D); t = np.arange(len(m)) / SR; talk = np.zeros(len(m), np.float32); R = []
    for a, w in zip(A, FL.SEC): talk[int(max(0, a - .12) * SR):int((a + w + .10) * SR)] = 1
    q = int(.16 * SR); talk = np.convolve(np.pad(talk, q, 'edge'), np.ones(q) / q, 'same')[q:-q]; y = (m * (.72 - .43 * talk)[:, None]).astype(np.float32)
    for x, a in zip(d, A):
        v = load(os.path.join(HERE, 'voicestaten', x['wav']), 0, 30); k = np.nonzero(np.abs(v).max(1) > 1e-3)[0]; v = v[:k[-1] + 2000]; put(y, v / np.abs(v).max(), a, .84); L = ' '.join(x['lines']).split(); hw = x['heard']; i = 0; Q = [r for _, _, r in say([(a, L, hw)])]
        for r in (q.split() for q in Q):
            at = lambda j: a + hw[min(len(hw) - 1, int(round(j * (len(hw) - 1) / max(1, len(L) - 1))))][1]; T = [at(i + j) for j in range(len(r))] + [at(i + len(r)) if i + len(r) < len(L) else a + hw[-1][2] + .22]; i += len(r); R += [(T[j], T[j + 1], tuple(r), j, (T[j] - T[0]) / max(.1, T[-1] - T[0]) + (j + 1) / len(r) * .0) for j in range(len(r))]
    def whoosh(at, n_, g, f=900):
        n = int(n_ * SR); u = np.arange(n) / n; put(y, (lowpass(noise(n, int(at * 10)), f) * (np.sin(math.pi * u ** 1.4) ** 2)[:, None]).astype(np.float32), max(0, at), g)
    whoosh(A[1] - .75, 1.1, 1.0); whoosh(A[2] - .5, 2.4, .8, 700); whoosh(FL.UP - .1, 1.5, 1.1, 1200); whoosh(FL.DOWN - .3, 1.3, 1.1, 1000); whoosh(A[6] + FL.SEC[6] * .42 - .1, 1.7, 1.0, 900)
    n = int(1.2 * SR); u = np.arange(n) / SR; boom = lambda at, g: put(y, (np.sin(math.tau * (52 * u + 26 * (1 - np.exp(-u * 9)) / 9)) * np.exp(-u * 4.2))[:, None] * np.ones((1, 2), np.float32), at, g); boom(A[3] + .75, .5); boom(A[4] + .65, .7); boom(max(FL.DOWN + .35, A[5] + FL.SEC[5] - .34), .7)
    return y.astype(np.float32), [], 'Subway Maintenance', lambda im, t: SM.over(im, t, R, 'Subway Maintenance'), None


def ear(P, M):
    D = P['dur']; v, w = read(6, 8, P['st']); t = np.arange(int(D * SR)) / SR; y = song('silver-and-gold', P['song0'], D, True); g = np.interp(t, [a for a, _ in P['level']], [b for _, b in P['level']])[:, None]; y = (y * g).astype(np.float32)
    for a, x in v: put(y, x / np.abs(x).max(), a, .80)
    n = int(.4 * SR); y[-n:] *= np.linspace(1, 0, n)[:, None]; C = [(a, b, s, 'sub') for a, b, s in say(w)]; return y, C, 'Silver and Gold'


# ---- picture -------------------------------------------------------------------------------------------------------------
def card(s, style):
    im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im); L = s.split('\n')
    if style == 'toy':
        fs = []; bub = [l[0] == '>' for l in L]; L = [l.lstrip('>') for l in L]                     # ">text" is a viewer's comment: a speech bubble, never with a name on it
        for l in L:                                                                              # each line fits by itself: the ask stays put when the answer comes in under it
            z = 104
            while F('BagelFatOne-Regular.ttf', z).getlength(l) > 900: z -= 2
            fs.append(F('BagelFatOne-Regular.ttf', z))
        ys = [196 if bub[0] else 232]; [ys.append(ys[-1] + (142 if p else 134 if q else 110)) for p, q in zip(bub, bub[1:])]; sh = Image.new('L', (W, H)); e = ImageDraw.Draw(sh); [e.text((W / 2, y), l, font=f, fill=255, anchor='mm', stroke_width=12) for y, l, f, q in zip(ys, L, fs, bub) if not q]
        for y, l, f, q in zip(ys, L, fs, bub):
            if q: w = f.getlength(l) / 2 + 52; e.rounded_rectangle([W / 2 - w, y - 62, W / 2 + w, y + 78], 62, fill=255)
        im.paste((44, 18, 52, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(9)).point(lambda v: int(v * .62))); d = ImageDraw.Draw(im)
        for y, l, f, q in zip(ys, L, fs, bub):
            if q: w = f.getlength(l) / 2 + 52; d.polygon([(W / 2 - w + 34, y + 30), (W / 2 - w + 110, y + 60), (W / 2 - w - 6, y + 96)], fill=(255, 255, 255, 255)); d.rounded_rectangle([W / 2 - w, y - 68, W / 2 + w, y + 68], 62, fill=(255, 255, 255, 255))
            if l == '...': [d.ellipse([W / 2 + 46 * k - 14, y - 14, W / 2 + 46 * k + 14, y + 14], fill=(120, 96, 150, 255)) for k in (-1, 0, 1)]
            else: d.text((W / 2, y), l, font=f, fill=(52, 26, 84, 255) if q else (255, 246, 226, 255), anchor='mm')
    elif style == 'sign':                                                                       # a station sign: black enamel, a white line, white letters
        f = F('Inter-Bold.otf', 70); w = f.getlength(s); x0, y0, x1, y1 = W / 2 - w / 2 - 44, 1290, W / 2 + w / 2 + 44, 1424; d.rounded_rectangle([x0 + 5, y0 + 8, x1 + 5, y1 + 8], 10, fill=(0, 0, 0, 90)); d.rounded_rectangle([x0, y0, x1, y1], 10, fill=(18, 19, 22, 250)); d.rectangle([x0, y0 + 16, x1, y0 + 20], fill=(255, 255, 255, 255)); d.text((W / 2, (y0 + y1) / 2 + 9), s, font=f, fill=(255, 255, 255, 255), anchor='mm')
    else:
        f = F('Fraunces.ttf', 74); f.set_variation_by_axes([600] * len(f.get_variation_axes())) if False else None; sh = Image.new('L', (W, H)); e = ImageDraw.Draw(sh); e.text((W / 2, 1330), s, font=f, fill=255, anchor='mm', stroke_width=10); im.paste((6, 8, 24, 255), (0, 0), sh.filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * .7))); d = ImageDraw.Draw(im); d.text((W / 2, 1330), s, font=f, fill=(255, 250, 238, 255), anchor='mm')
    return im


GLOW = dict(sea=.12, ear=.26, staten=.3)                                                                          # bright films glow less: at .8 the sand and the little phone's screen burned out
class Lens:
    glow = .8
    def __init__(self, C, title, extra=None):
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); q = np.hypot((xx / W - .5) * .9, yy / H - .5); self.v = (1 - .34 * np.clip(q - .32, 0, 1) ** 1.4)[..., None]; self.C = [(a, b, card(s, st), st) for a, b, s, st in C]; self.extra = extra; r = np.random.default_rng(1); self.g = [np.asarray(Image.fromarray(r.normal(128, 9, (H // 2, W // 2)).clip(0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)[..., None] - 128 for _ in range(4)]
        cr = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(cr); o = dict(anchor='ls', fill=(255, 255, 255, 225), stroke_width=3, stroke_fill=(10, 10, 20, 130)); d.text((80, 1585), '♪', font=F('LiberationSans-Regular.ttf', 34), **o); d.text((112, 1585), title + ' · @close__quarters', font=F('Inter-Bold.otf', 30), **o); self.cr = cr

    def __call__(self, a, f, t):
        im = Image.fromarray(a).resize((W, H), Image.LANCZOS); s = np.asarray(im.resize((W // 4, H // 4), Image.BOX), np.float32); hot = np.clip(s.max(-1, keepdims=True) - 205, 0, 50) / 50; bl = Image.fromarray((s * hot).astype(np.uint8)).filter(ImageFilter.GaussianBlur(11)).resize((W, H), Image.BICUBIC); x = np.asarray(im, np.float32); lo = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6)), np.float32); x = x + .5 * (x - lo) + np.asarray(bl, np.float32) * self.glow; x = x * self.v + self.g[f % 4] * .32
        im = Image.fromarray(np.clip(x, 0, 255).astype(np.uint8)).convert('RGBA'); im.alpha_composite(self.cr)
        if self.extra: self.extra(im, t)
        for a_, b_, c, st in self.C:
            if a_ <= t < b_:
                u = min(1, (t - a_) / .12)
                if st == 'toy' and u < 1: z = 1 + .10 * (1 - u); c = c.resize((int(W * z), int(H * z)), Image.BILINEAR).crop((int(W * (z - 1) / 2), int(356 * (z - 1)), int(W * (z - 1) / 2) + W, int(356 * (z - 1)) + H))
                im.alpha_composite(c)
        return np.asarray(im.convert('RGB'))


class Pixels:
    """A pixel film (its words are in the pictures already): four times as big, nothing smoothed, and the song in its letters."""
    def __init__(self, title):
        import pixels as X; m = X.letters(title + ' / @close__quarters'); self.b = np.zeros((480, 270), bool); X.stamp(self.b, m, 20, 396, True); self.o = np.zeros_like(self.b)
        for i in (-1, 0, 1):
            for j in (-1, 0, 1): self.o |= np.roll(self.b, (i, j), (0, 1))
        self.ink = X.INK
    def __call__(self, a, f, t): a = a.copy(); a[self.o] = self.ink; a[self.b] = (255, 252, 238); return a.repeat(4, 0).repeat(4, 1)


LENS = None; FPS = 24
def _one(x): return LENS(np.frombuffer(x[1], np.uint8).reshape(x[2]), x[0], x[0] / FPS).tobytes()


def main():
    global LENS, FPS
    name, parts, out = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3]); M, P = film(name.rstrip('2')); FPS = M.FPS; y, C, title, *more = globals()[name](P, M); over = more[0] if more else None; put_in = more[1] if more else None; name = name.rstrip('2'); Lens.glow = GLOW.get(name, .8); LENS = Pixels(title) if hasattr(M, 'PIX') else Lens(C, title, over or getattr(M, 'overlay', None) and (lambda im, t: M.overlay(im, t, P))); setattr(LENS, 'cr', Image.new('RGBA', (W, H))) if name == 'staten' else None; tmp = out[:-4] + '.wav'; pk = np.abs(y).max(); y = np.tanh(y * 1.05) if pk > 1 else y
    o = wave.open(tmp, 'wb'); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((np.clip(y, -1, 1) * 32000).astype('<i2').tobytes()); o.close()
    ps = sorted(glob.glob(os.path.join(parts, name + '_p*.mp4')), key=lambda p: int(re.search(r'_p(\d+)\.', p)[1])); w, h = map(int, subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', ps[0]]).decode().strip().split(','))
    fix = {}                                                                                      # pictures drawn again (NAME_f105-134.mp4) take the place of the first ones; the shorter span is the later one
    for p in sorted(glob.glob(os.path.join(parts, name + '_f*-*.mp4')), key=lambda p: -np.ptp([int(x) for x in re.search(r'_f(\d+)-(\d+)', p).groups()])):
        a = int(re.search(r'_f(\d+)-', p)[1]); raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', p, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-']); fix.update({a + k: raw[k * w * h * 3:(k + 1) * w * h * 3] for k in range(len(raw) // (w * h * 3))})
    def frames():
        i = 0
        for p in ps:
            q = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
            while True:
                b = q.stdout.read(w * h * 3)
                if len(b) < w * h * 3: break
                if put_in and i == put_in[0]: yield from ((i + j, put_in[2](j / put_in[1]).tobytes(), (H, W, 3)) for j in range(put_in[1]))
                yield i + (put_in[1] if put_in and i >= put_in[0] else 0), fix.get(i, b), (h, w, 3); i += 1
    e = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', tmp, '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-maxrate', '12M', '-bufsize', '24M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '224k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    with Pool(os.cpu_count()) as pool:
        for b in pool.imap(_one, frames(), 2): e.stdin.write(b)
    e.stdin.close(); e.wait(); os.remove(tmp); print('done', out)


if __name__ == '__main__': main()
