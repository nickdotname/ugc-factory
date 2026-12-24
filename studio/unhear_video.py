#!/usr/bin/env python3
"""sonic.dancer, style `unhear` (2026-12-24): a sung line as nothing but whistles, then the line, then the very same whistles, and now you hear the words.

    python studio/unhear_video.py SONG_DIR SEED OUT.mp4 [--frames auto | 20,150 | 2.5s] [--sound x.wav] [--report]
    CQ_KNOBS='{"line": "107.8"}'  forces knobs;  CQ_CROWD_DRAFT=1 the repo's 22 kHz stems;  CQ_TRICKS_SMALL=1 draws at 40%

The sound is tricks/garble.py: the voice's loudness in ten bands, played on seven plain tones and three bands of hiss (for the s and
the t), nothing else of it left. Chosen by test (2026-12-24, eight lines, Whisper small.en): written down cold it never got a line right; asked which of twelve lines it was, it was
right every time. With ten plain tones it could often not tell even then; with 16 bands it began to write the words. Knowing the words is what makes them
audible ("pop-out", Davis et al. 2005), and the video loops, so the second time round its first sound is a sentence. The whistles after the line are the same samples as
the ones before it (--report proves it). Only lines the band has confirmed are used (studio/lyrics.py); one line is one episode.
Picture: a listening post in the snow. Each curtain of the northern lights is one of the ten bands, as bright as it is loud. The words come out of the stars as they are sung.
The joke for the second time round: the snowman is nearer in every shot.
Exits 3 without a usable confirmed line in the song, or without full-quality stems."""
import json, math, os, random, sys
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tricks')]
import knobs as K, garble as GB, tricks_page as TP
W, H, FPS = 1080, 1920, 30; BANDS, SMOOTH, HISS = 10, 50., 3; AFTER = 24
BAD = set('fuck shit bitch damn laid head concussion demon apeshit beer uber'.split())
CURT = ['ff4a7a', 'ff7a4a', 'ffb03a', 'd8e84a', '7af06a', '3af0a0', '3ae0e0', '4aa8ff', '7a7aff', 'b86aff', 'f06ae0', 'ff8ac8']
v3 = lambda *a: np.array(a, float)
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))


def lines(song_dir):
    """The confirmed lines one can use: a sentence or a clause, 4 to 9 words, 1.2 to 3.6 s, nothing one would not print. [(start, end, [(word, time)])]."""
    import lyrics as LY
    H_ = LY.heard(song_dir); slug = os.path.basename(os.path.normpath(song_dir)); out = []
    for e in LY.confirmed(slug):
        ws = LY.right(e, H_); cl = [[]]; [cl[-1].append(w) or (w[0][-1] in ',.?!' and cl.append([])) for w in ws]; cl = [c for c in cl if c]; nx = [h[1] for h in H_]
        for i in range(len(cl)):
            for n in (1, 2):
                c = [w for x in cl[i:i + n] for w in x]
                if n == 2 and (len(cl[i:i + 2]) < 2 or cl[i][-1][0][-1] in '.?!'): continue
                a = c[0][1]; later = [x for x in nx if x > c[-1][1] + .05]; b = min(later[0] if later else 1e9, c[-1][1] + .75); t = [w[1] for w in c]
                if not 4 <= len(c) <= 9 or not 1.2 <= b - a <= 3.6 or any(y <= x for x, y in zip(t, t[1:])) or {LY.norm(w[0]) for w in c} & BAD: continue
                out.append((a, b, [(w[0].strip(',.?!'), w[1]) for w in c]))
    return out


class Show:
    def __init__(self, song_dir, seed):
        r = random.Random(seed * 4517 + 5); self.seed = seed; self.song_dir = song_dir; L = lines(song_dir)
        if not L: print('not rendered: no confirmed line to use in this song'); sys.exit(3)
        pick = K.pick('line', ['%.1f' % x[0] for x in L], r); a, b, self.line = min(L, key=lambda x: abs(x[0] - float(pick))); self.hook = K.pick('hook', [0, 1], r)
        with open(os.path.join(song_dir, 'song.json')) as f: self.song = json.load(f)
        bt = [float(x) for x in self.song['beat_times']]; i = max(k for k, x in enumerate(bt) if x <= a - .02); spb = float(np.mean(np.diff(bt[i:i + 24]))); n = next((q for q in (4, 6, 8) if bt[min(len(bt) - 1, i + q)] >= b - .05), 8)
        if len(bt) < i + AFTER + 2: print('not rendered: the song ends too soon after the line'); sys.exit(3)
        self.nb = n; self.t0 = bt[i]; self.sec = bt[i + n] - bt[i]; self.va, self.vb = a - bt[i], b - bt[i]; self.beats = np.array(bt[i:i + AFTER + 1]) - bt[i]; self.after = float(self.beats[-1]); self.spb = spb
        s = self.sec; self.parts_ = [('whistles', 0.), ('whistles', s), ('voice', 2 * s), ('whistles', 3 * s), ('whistles', 4 * s), ('song', 5 * s)]; self.dur = 5 * s + self.after; self.n = int(round(self.dur * FPS)); self.page = TP.Page(self.song['title']); self.G = None; self.lev = None
        self.shots = [dict(a=k * s, b=(k + 1) * s, cam=c) for k, c in enumerate(('post', 'near', 'hut', 'post', 'near2'))]; bb = [5 * s + float(self.beats[q]) for q in range(0, AFTER + 1, 4)]; self.shots += [dict(a=x, b=y, cam=c) for x, y, c in zip(bb, bb[1:], ('dance', 'red', 'turn', 'blue', 'far', 'last'))]

    # ------------------------------------------------------------ sound
    def sound(self):
        S = GB.SND; SR = S.SR; m = int(.25 * SR); song = S.Song(self.song_dir, self.t0 - .25, self.t0 + self.after + .5, True); self.source = song.source; ns = int(round(self.sec * SR)); voc = song.parts['Vocals'][m:m + ns].mean(1); t = np.arange(ns) / SR; gate = sm(self.va - .10, self.va - .02, t) * (1 - sm(self.vb - .02, self.vb + .05, t)); voc = voc * gate
        pcs = GB.chord(song.parts['Other']); w, E, self.tones = GB.garble(voc, BANDS, pcs, SMOOTH, HISS); self.voc, self.E = voc, E; two = lambda x: np.repeat(x[:, None], 2, 1); rng = np.random.default_rng(4); wind = S.band(rng.normal(0, 1, (ns, 2)), 'band', [300, 900], 2); wind *= (.7 + .3 * np.sin(2 * np.pi * t / self.sec))[:, None]; wind *= song.level * 10 ** (-34 / 20) / S.rms(wind)
        ed = lambda x: x * np.minimum(1, np.minimum(np.arange(len(x)), np.arange(len(x))[::-1]) / 200)[:, None]; self.whistles = ed(song.to(two(w), -3.) + wind); self.voice = ed(song.to(two(voc), -3.) + wind); full = ed(song.full[m:m + int(round(self.after * SR))]); y = np.vstack([self.whistles, self.whistles, self.voice, self.whistles, self.whistles, full]); n = int(round(self.dur * SR)); y = np.pad(y, ((0, max(0, n - len(y))), (0, 0)))[:n]
        self.levels(song, E, ns); three = S.finish(np.vstack([y] * 3), -12.); self.raw = y; return three[n:2 * n]

    def levels(self, song, E, ns):
        """For the picture, a value a frame: how loud each tone is; and in the song, how loud each of the same bands of the whole mix is, and the drums."""
        SR = 44100; S = GB.SND; q = SR / FPS; m = int(.25 * SR); mix = GB.bands(song.full[m:m + int(self.after * SR)].mean(1), BANDS, 12.); nrm = lambda X: np.clip(X / (np.percentile(X, 97, axis=1, keepdims=True) + 1e-9), 0, 1.1); a, b = nrm(E), nrm(mix) ** 1.6; at = lambda X, t: X[:, np.clip((t * SR).astype(int), 0, X.shape[1] - 1)]; t = np.arange(self.n) / FPS; out = np.zeros((BANDS, self.n)); k = t < 5 * self.sec; out[:, k] = at(a, t[k] % self.sec); out[:, ~k] = at(b, t[~k] - 5 * self.sec)
        for i in range(int(5 * self.sec * FPS) + 1, self.n): out[:, i] = np.maximum(out[:, i], out[:, i - 1] * .90)      # the lights fall slowly, or the snow flickers
        self.lev = out

    # ------------------------------------------------------------ words
    def words(self, t):
        s = self.sec; e = 5 * s; b = lambda q: e + float(self.beats[q]); C = [(0, s, [['this is a sentence', 'can you hear it?'], ['somebody is singing', 'what is it?']][self.hook]), (s, 2 * s, ['listen once more']), (2 * s, 2 * s + min(.9, max(.5, self.va)) + .5, ['here it is, sung']), (3 * s, 4 * s, ['the same sound', 'as the first time']), (4 * s, e, ['try to', 'un-hear it']), (b(4), b(9), ['there was no voice in it', '%d tones and some hiss' % (BANDS - HISS)]), (b(20), self.dur, ['and now', 'from the top'])]
        for x, y, w in C:
            if x <= t < y: return w, t - x, y - t
        return None, 0, 0

    # ------------------------------------------------------------ the place
    def ground(self, x, z): r = np.hypot(x * .9, z + 1); f = sm(4, 12, r); return f * (.45 * np.sin(x * .35 + 1.) * np.cos(z * .28) + .28 * np.sin(x * .8 - z * .6)) + sm(10, 60, -z) * (2.0 + 2.5 * np.sin(x * .09 + 2.) * np.cos(z * .05)) + sm(45, 110, -np.asarray(z, float)) * (12 + 10 * np.abs(np.sin(x * .061 + 1.1)) + 4 * np.abs(np.sin(x * .17)))

    def build(self):
        import filmset as G
        r = np.random.default_rng(self.seed + 40); k = G.Kit(); X, Z = np.meshgrid(np.r_[-np.geomspace(150, 9, 30), np.linspace(-8, 8, 40), np.geomspace(9, 150, 30)], np.r_[-np.geomspace(130, 9, 44), np.linspace(-8.4, 14, 46)], indexing='ij'); k.sheet(np.stack([X, self.ground(X, Z), Z], -1), G.hexc('cfdcf4')); wood, snow, dark = G.hexc('7a4630'), G.hexc('e9f0fc'), G.hexc('2a2c3c')
        n = 0
        while n < 150:
            x, z = r.uniform(-34, 34), -r.uniform(5.5, 62)
            if abs(x) < 2.6 + .10 * abs(z) and z > -30 or abs(x + 3.4) < 2.4 and z > -10 or abs(x - 3.6) < 2.8 and z > -9: continue
            n += 1; q = r.uniform(2.0, 4.6); y = float(self.ground(x, z)) - .1; a = r.uniform(0, 6); k.add('fir', G.T(x, y, z) @ G.Ry(a) @ G.Sc(q * 1.1, q, q * 1.1), tuple(np.array(G.hexc('28564e')) * r.uniform(.7, 1.3))); k.add('fir', G.T(x, y + .055 * q, z) @ G.Ry(a) @ G.Sc(q * .94, q, q * .94), snow); k.add('can', G.T(x, y - .2, z) @ G.Sc(.05 * q, .3 * q, .05 * q), dark)
        # the hut
        hx, hz = 3.5, -4.4; hy = float(self.ground(hx, hz)) - .05
        for j in range(8): k.add('pill' if 0 else 'rod', G.rod((hx - 1.5, hy + .14 + .27 * j, hz + 1.1), (hx + 1.5, hy + .14 + .27 * j, hz + 1.1), .15), wood, kind=3); k.add('rod', G.rod((hx - 1.4, hy + .27 + .27 * j, hz - 1.2), (hx - 1.4, hy + .27 + .27 * j, hz + 1.25), .15), wood, kind=3)
        k.add('box', G.T(hx, hy + 1.1, hz) @ G.Sc(2.9, 2.3, 2.1), wood, kind=3); k.add('prism', G.T(hx, hy + 2.15, hz) @ G.Sc(2.75, 1.75, 2.35) @ G.Ry(math.pi / 4), snow); k.add('box', G.T(hx + .85, hy + 3.2, hz - .2) @ G.Sc(.42, 1.2, .42), G.hexc('6a4a48')); k.add('box', G.T(hx + .85, hy + 3.84, hz - .2) @ G.Sc(.52, .14, .52), snow)
        k.add('box', G.T(hx - .15, hy + 1.32, hz + 1.22) @ G.Sc(1.62, 1.34, .16), G.hexc('5a3222')); k.add('flat', G.T(hx - .15, hy + 1.32, hz + 1.31) @ G.Sc(1.38, 1.12, 1), G.hexc('ffb257'), emit=2.4); k.add('box', G.T(hx - .15, hy + .66, hz + 1.42) @ G.Sc(1.8, .10, .42), snow); [k.add('box', G.T(hx - .15 + s * 1.12, hy + 1.32, hz + 1.24) @ G.Sc(.48, 1.3, .08), G.hexc('c8362c')) for s in (-1, 1)]
        for j in range(3): k.add('rod', G.rod((hx - 1.25, hy + .16 + .27 * j, hz + 1.98), (hx + 1.05, hy + .16 + .27 * j, hz + 1.98), .14), wood, kind=3)      # the rail he leans over
        k.add('box', G.T(hx - .1, hy + .90, hz + 1.98) @ G.Sc(2.4, .14, .36), snow)
        for j in range(9): x = hx - 1.7 + 3.4 * j / 8; k.add('dot', G.T(x, hy + 2.12 - .16 * math.sin(j / 8 * math.pi), hz + 1.42) @ G.Sc(.07), G.hexc(CURT[j]), emit=5)
        # the post: desk, tower
        k.add('box', G.T(-.35, .52, 1.05) @ G.Sc(1.5, .10, .62), wood, kind=3); [k.add('box', G.T(-.35 + a, .24, 1.05 + b) @ G.Sc(.09, .56, .09), wood) for a in (-.66, .66) for b in (-.22, .22)]
        for a in range(4): an = a * math.pi / 2 + .785; c, d = math.cos(an), math.sin(an); k.add('rod', G.rod((-3.4 + 1.15 * c, -.2, -5.2 + 1.15 * d), (-3.4 + .35 * c, 3.7, -5.2 + .35 * d), .07), G.hexc('c8423a')); an2 = an + math.pi / 2; [k.add('rod', G.rod((-3.4 + r0 * c, y0, -5.2 + r0 * d), (-3.4 + r1 * math.cos(an2), y1, -5.2 + r1 * math.sin(an2)), .035), G.hexc('e8e4dc')) for r0, y0, r1, y1 in ((1.05, .3, .75, 1.75), (.75, 1.75, .5, 3.0))]
        k.add('disc', G.T(-3.4, 3.65, -5.2) @ G.Sc(.62, .14, .62), dark)
        for j in range(26): x, z = r.uniform(-7, 7), r.uniform(-3.5, 6); k.add('rock', G.T(x, float(self.ground(x, z)) - .08, z) @ G.Ry(j) @ G.Sc(r.uniform(.1, .35), r.uniform(.08, .2), r.uniform(.1, .35)), snow)
        return self.G.bake(k)

    def stars(self):
        """Each word of the line as points on a sheet of sky; every point also has a place of its own among the stars."""
        from PIL import Image, ImageDraw, ImageFont
        ws = [w for w, _ in self.line]; rows, cur = [], []
        for j, w in enumerate(ws):
            if cur and sum(len(ws[i]) + 1 for i in cur) + len(w) > 11: rows.append(cur); cur = []
            cur.append(j)
        rows.append(cur); z = 150; f = ImageFont.truetype(os.path.join(TP.FONTS, 'TitanOne-Regular.ttf'), z); d0 = ImageDraw.Draw(Image.new('L', (4, 4))); wd = [sum(d0.textlength(ws[i], font=f) for i in r) + 46 * (len(r) - 1) for r in rows]; sc = 1 / max(wd); rng = np.random.default_rng(6); out = []
        for q, (r, w0) in enumerate(zip(rows, wd)):
            x = -w0 / 2
            for i in r:
                L = d0.textlength(ws[i], font=f); m = Image.new('L', (int(L) + 20, 230), 0); ImageDraw.Draw(m).text((10, 20), ws[i], font=f, fill=255); a = np.asarray(m) > 128; e = a & ~cv2.erode(a.astype(np.uint8), np.ones((5, 5))).astype(bool); step = 7; yy, xx = np.nonzero(a); keep = [];  seen = set()
                for j in rng.permutation(len(yy)):
                    c = (yy[j] // (step if not e[yy[j], xx[j]] else 5), xx[j] // (step if not e[yy[j], xx[j]] else 5), e[yy[j], xx[j]])
                    if c not in seen: seen.add(c); keep.append(j)
                P = np.stack([(xx[keep] - 10 + x) * sc, (-(yy[keep] - 110.) - q * 165 + (len(rows) - 1) * 82) * sc], 1); out.append((i, P, rng.uniform(-1, 1, (len(P), 3)))); x += L + 46
        return out

    def camera(self, s, t):
        """eye, at, fov, focus, lens."""
        u = (t - s['a']) / (s['b'] - s['a']); c = s['cam']
        if c == 'post': return (1.5 - .5 * u, 1.35 - .1 * u, 7.0 - .7 * u), (-.35, 2.55, 0), 50, 5.8, .045
        if c in ('near', 'near2'): q = 1 if c == 'near2' else 0; return (.7 + .3 * q, 1.0, -1.7 + .3 * u + .1 * q), (-.38, 1.50 + .05 * q, 1.75), 42 - 3 * q, 3.3, .05
        if c == 'hut': return (3.0 - .3 * u, .95, 2.6 - .5 * u), (3.25, 3.15, -4), 56, 6., .03
        if c == 'dance': return (.8 * u, .75, 7.6 - 1.0 * u), (0, 2.0, 1), 52, 5.2, .05
        if c == 'red': return (-2.3 + 1.2 * u, 1.0, 5.2), (-.75, 1.72, 2.2), 47, 3.2, .05
        if c == 'turn': a = -.9 + 1.7 * u; return (5.6 * math.sin(a), 1.3 + .8 * u, 2. + 5.2 * math.cos(a)), (0, 1.8, 1.6), 50, 5.4, .05
        if c == 'blue': return (2.3 - 1.2 * u, 1.0, 5.2), (.75, 1.72, 2.2), 47, 3.2, .05
        if c == 'far': return (0, 2.0 + 3.2 * u, 9.5 + 3.5 * u), (0, 2.9, 0), 52, 10, .05
        return (1.8 - .3 * u, 1.2 + .15 * u, 7.6 + .8 * u), (-.1, 2.5, 1), 50, 6, .045

    def frame(self, i):
        import filmset as G, riders as C
        if self.G is None: sc = .4 if os.environ.get('CQ_TRICKS_SMALL') else .8; self.G = G.Stage((int(W * sc) // 2 * 2, int(H * sc) // 2 * 2), n=int(os.environ.get('CQ_TRICKS_N', 6)), out=(W, H)); self.set = self.build(); self.pts = self.stars()
        if self.lev is None: self.sound()
        t = i / FPS; s = next(x for x in self.shots if t + .5 / FPS < x['b'] or x is self.shots[-1]); si = self.shots.index(s); lv = self.lev[:, min(self.n - 1, i)]; e = 5 * self.sec; inn = t >= e; beat = float(np.interp(t - e, self.beats, np.arange(len(self.beats)))) if inn else (t % self.sec) / self.sec * self.nb; loud = float(lv.mean())
        sky = dict(top=G.hexc('070d30'), hor=G.hexc('2f4a8a'), low=G.hexc('2f4a8a'), sun=(.9, .5, -.4), suncol=(.5, .6, .9), sunr=.03, stars=1.0, key=np.array(G.hexc('a8c4ff')) * 1.15, key_dir=(.45, .72, .55), amb=np.array(G.hexc('4a6ad0')) * .75, amb2=np.array(G.hexc('28408a')) * .55, fog=.00032, sparkle=1., expo=1.22, cut=.85, reach=7., aur=[max(.13, float(v) ** 1.2) for v in lv], aurc=[tuple(np.array(G.hexc(CURT[int(j * len(CURT) / BANDS)])) * .85) for j in range(BANDS)], aurw=.70, aurg=1.0 if s['cam'] != 'hut' else .35)
        glow_col = sum(np.array(c) * v for c, v in zip(sky['aurc'], lv)) / BANDS; sky['amb'] = np.array(sky['amb']) + glow_col * .8
        def film(q):
            tt = t + (q - .5) * .5 / FPS; k, g = G.Kit(), G.Kit(); bt = beat + (q - .5) * .5 / FPS / self.spb; fr = bt % 1; hit = max(math.exp(-5 * fr), float(sm(.80, 1, fr))); A = k.add
            # dish, on the beat in the song
            ya = .5 + .25 * math.sin(tt * .5) + (.5 * math.sin(bt * math.pi / 4) if inn else 0); D = G.T(-3.4, 4.1, -5.2) @ G.Ry(ya) @ G.Rx(.75 + (.12 * hit if inn else 0)); A('dish', D @ G.Sc(2.1, 2.1, 2.1), G.hexc('eceae4'), rough=.4); [A('rod', D @ G.rod((1.9 * math.cos(a), .66, 1.9 * math.sin(a)), (0, 2.2, 0), .035), G.hexc('c8423a')) for a in (0, 2.09, 4.19)]; A('ball', D @ G.T(0, 2.2, 0) @ G.Sc(.16), G.hexc('ffd24a'), emit=.4 + 5 * loud); A('ball', G.T(-3.4, 3.95, -5.2) @ G.Sc(.32), G.hexc('2a2c3c'))
            # the receiver on the desk: a lamp a tone
            A('box', G.T(-.35, .82, 1.0) @ G.Sc(1.16, .50, .34), G.hexc('d8b070'), rough=.5); A('box', G.T(-.35, .82, .985) @ G.Sc(1.06, .40, .36), G.hexc('2a2c3c')); [A('box', G.T(-.35 + (j - (BANDS - 1) / 2) * .098, .67 + .15 * v, .80) @ G.Sc(.066, .03 + .30 * v, .03), G.hexc(CURT[int(j * len(CURT) / BANDS)]), emit=.5 + 2.6 * v) for j, v in enumerate(lv)]
            [A('box', G.T(-.35 + (j - (BANDS - 1) / 2) * .098, .67 + .15 * v, 1.19) @ G.Sc(.066, .03 + .30 * v, .03), G.hexc(CURT[int(j * len(CURT) / BANDS)]), emit=.5 + 2.6 * v) for j, v in enumerate(lv)]; A('rod', G.rod((.12, 1.0, 1.0), (.36, 1.7, .9), .012), G.hexc('d8d8e0')); A('dot', G.T(.36, 1.7, .9) @ G.Sc(.045), G.hexc('ff4a3a'), emit=1 + 5 * loud)
            shiver = .012 * math.sin(tt * 47)
            if not inn:      # red at the desk with the earphones on, blue indoors
                wake = s['cam'] == 'near2' or (s['cam'] == 'post' and si > 0); up = float(sm(0, .3, t - s['a'])) if wake else 0; lean = .16 - .20 * up; hd = C.person(k, G.T(-.38 + shiver, 0, 1.95), 'red', hip=.70 + .03 * up, lean=lean, hands=((-.36, 1.52, -.12), (.36, 1.52, -.12)) if not up else ((-.42 - .06 * math.sin(tt * 9), 1.62 + .1 * up, -.20), (.42, 1.62 + .1 * up, -.20)), look=.18 * math.sin(tt * 1.7) * (1 - up), nod=-.05 - .16 * up, tilt=.10 * math.sin(tt * 1.1) * (1 - up), mouth=.15 + .85 * up, scowl=.3 * (1 - up), blink=float(tt % 2.3 < .10 and not up), scarf=True); self.cans(k, hd, lv, G)
                hx, hz, hy = 3.35, -2.78, float(self.ground(3.5, -4.4)) - .05; sing = s['cam'] == 'hut'; m = float(np.clip(self.E_at(tt % self.sec) * 1.4, 0, 1)) if sing else 0.; C.person(k, G.T(hx, hy + .22, hz) @ G.Ry(math.pi) @ G.Sc(1.0), 'blue', hip=.62, hands=((-.34, .95 + .10 * m, -.16), (.34, .95 + .10 * m, -.16)), mouth=m, nod=.05 - .22 * m, scowl=.3, tilt=.12 * math.sin(bt * math.pi / 2), blink=float(m > .8), scarf=True, wrap=G.hexc('e8a23a'))
                if sing:
                    for j in range(9): v = (tt * .9 + j / 9) % 1; g.add('ball', G.T(hx + .1 * math.sin(j), hy + 1.62 + .7 * v, hz + .5 + 1.2 * v) @ G.Sc(.10 + .26 * v), (.8, .85, 1), emit=.16 * (1 - v) * (.3 + m))
            else:
                bar = int(bt // 4) % 4; ph = bt * math.pi
                for who, x, sg in (('red', -.74, 1), ('blue', .74, -1)):
                    hop = abs(math.sin(ph)) * (.10 if bar != 3 else .30); dn = .10 * hit; w = math.sin(ph) * sg; arms = [((-.42, 1.55 + .25 * w, -.2), (.42, 1.55 - .25 * w, -.2)), ((-.45 + .15 * w, 1.75, -.05), (.45 + .15 * w, 1.75, -.05)), ((-.50, 1.05 + .2 * w, -.15 - .2 * w), (.50, 1.05 - .2 * w, -.15 + .2 * w)), ((-.40, 1.85, 0), (.40, 1.85, 0))][bar]; turn = (2 * math.pi * float(sm(2.0, 3.6, bt % 4))) if bar == 2 else 0; M = G.T(x + .12 * w, hop, 2.2) @ G.Ry(math.pi + sg * .25 + turn); C.person(k, M, who, hip=.74 - dn, twist=.35 * w, tilt=.14 * w, hands=arms, feet=((-.20, .10 * max(0, w), 0), (.20, .10 * max(0, -w), 0)), mouth=.7, nod=.12 * hit - .1, flap=.25 * hop / .1 * .3, scarf=True, scowl=.35, blink=float((tt + x) % 2.1 < .1))
            # the snowman: nearer in every shot
            P = [(1.7, -17.), (-1.5, -4.0), (1.55, -3.4), (1.25, -7.), (-1.7, .2), (2.1, -1.9), (-2.2, -.2), (2.0, .3), (2.05, .9), (-1.95, 1.7), (0, 2.75)][si]
            if s['cam'] in ('near', 'near2'): P = {'near': (1.6, 9.5), 'near2': (.75, 3.9)}[s['cam']]
            self.snowman(k, G, *P, bt if inn else 0, hit if inn else 0, look=(0 if s['cam'] not in ('near', 'near2') else math.pi))
            rng = np.random.default_rng(9)      # snow
            ey_ = v3(*self.camera(s, tt)[0])
            for j in range(230):
                x, y, z = rng.uniform(-7, 7), rng.uniform(0, 8), rng.uniform(-9, 6.5); y = (y - tt * (.55 + .35 * (j % 3))) % 8 - .2; x += .5 * math.sin(tt * .8 + j)
                if np.linalg.norm(v3(x, y, z) - ey_) > 1.9: k.add('dot', G.T(x, y, z) @ G.Sc(.016 + .009 * (j % 3)), (1, 1, 1), emit=.7)
            # the words, out of the stars
            if s['cam'] in ('hut',):
                eye, at, fov, _f, _l = self.camera(s, tt); eye = v3(*eye); zf = G.nrm(v3(*at) - eye); xr = G.nrm(np.cross(zf, (0, 1, 0))); yu = np.cross(xr, zf); Ds = 30.; th = math.tan(math.radians(fov) / 2) * Ds; c0 = eye + zf * Ds + yu * th * .335; wdt = 2 * th * W / H * .84
                for wi, Pt, rnd in self.pts:
                    a = self.line[wi][1] - self.t0; v = float(np.clip((tt - s['a'] - a + .22) / .26, 0, 1)); v = 1 - (1 - v) ** 3; f = 1 + 1.2 * math.exp(-6 * max(0, tt - s['a'] - a)) * (v >= 1); spread = np.stack([rnd[:, 0] * th * .62, rnd[:, 1] * th * .5, rnd[:, 2] * 0], 1); tgt = np.c_[Pt * wdt, np.zeros(len(Pt))]; p = spread * (1 - v) + tgt * v; r0 = .045 + .030 * v
                    for (px, py, _z), rr in zip(p, rnd[:, 2]): g.add('dot', G.T(c0 + xr * px + yu * py) @ G.Sc(r0 * (1 + .25 * rr)), (1., .90, .66) if v > .5 else (.8, .88, 1.), emit=(.35 + .62 * v) * f)
            eye, at, fov, fo, lens = self.camera(s, tt); lights = [((3.35, 1.4, -2.7), tuple(5.5 * v for v in G.hexc('ffaa50'))), ((-.35, 1.1, .5), tuple(2.2 * glow_col + .05)), ((-.35, 1.2, 1.55), tuple(3.0 * glow_col + .05))]; b = .05 * hit if inn else 0
            lights += [((eye[0] * .5, 2.6, 4.4), tuple(2.6 * v for v in G.hexc('ffd8b8')))] if inn else [((2.6, 2.0, -.9), tuple(1.3 * v for v in G.hexc('ffd8b8')))]
            return dict(eye=eye, at=v3(*at) + v3(0, b, 0), fov=fov, focus=fo, lens=lens * .7, dyn=k, glow=g, lights=lights, mid=(0, .8, 0) if s['cam'] != 'hut' else (3.2, .8, -2.5), roll=.02 * math.sin(tt * .7) + (.03 * math.sin(beat * math.pi / 2) if inn else 0))
        img = self.G.shoot(film, sky, [(self.set, None)], t=t); w, a, b = self.words(t); return self.page.letter(img, w, a if i else 99, b)

    def E_at(self, t): return float(self.lev[2:6, min(self.n - 1, int((2 * self.sec + t) * FPS))].max())

    def cans(self, k, hd, lv, G):
        for s in (-1, 1): k.add('disc', G.T(hd + v3(s * .33, -.02, 0)) @ G.Rz(-s * math.pi / 2) @ G.Sc(.12, .09, .12), G.hexc('22222c'), rough=.3); k.add('ring', G.T(hd + v3(s * .425, -.02, 0)) @ G.Ry(math.pi / 2) @ G.Sc(.085), G.hexc('ffd24a'), emit=.4 + 3 * float(lv.mean()))
        k.add('arc', G.T(hd + v3(0, .0, .05)) @ G.Sc(.37, .47, .5), G.hexc('22222c'), rough=.3)

    def snowman(self, k, G, x, z, bt, hit, look=0.):
        y = float(self.ground(x, z)) - .05 + abs(math.sin(bt * math.pi)) * .16 * (bt > 0); M = G.T(x, y, z) @ G.Ry(look + .12 * math.sin(bt * math.pi)) @ G.Rz(.10 * math.sin(bt * math.pi)); c = G.hexc('f2f5fc'); A = lambda m, L, col, **q: k.add(m, M @ L, col, **q); A('ball', G.T(0, .42, 0) @ G.Sc(.50, .45 - .05 * hit, .50), c, rough=1.); A('ball', G.T(0, 1.02, 0) @ G.Sc(.37, .35, .37), c, rough=1.); A('ball', G.T(0, 1.52, 0) @ G.Sc(.27), c, rough=1.)
        for s in (-1, 1): A('ball', G.T(s * .10, 1.58, .245) @ G.Sc(.035), G.hexc('15151d'), rough=.2); w = .35 * math.sin(bt * math.pi + s); A('rod', G.rod((s * .33, 1.10, 0), (s * .85, 1.35 + w, .05), .025), G.hexc('5a3a28')); [A('rod', G.rod((s * .72, 1.29 + w * .75, .04), (s * (.80 + .05 * f), 1.48 + w - .08 * f, .06), .014), G.hexc('5a3a28')) for f in (0, 2)]
        A('post', G.T(0, 1.51, .25) @ G.Rx(1.5) @ G.Sc(.05, .28, .05), G.hexc('ff7a2a')); [A('dot', G.T(-.10 + .05 * j, 1.42 - .022 * (2 - abs(j - 2)), .25) @ G.Sc(.018), G.hexc('15151d')) for j in range(5)]; [A('dot', G.T(0, .92 + .14 * j, .36) @ G.Sc(.034), G.hexc('15151d')) for j in range(2)]
        A('disc', G.T(0, 1.72, 0) @ G.Rz(.10) @ G.Sc(.33, .035, .33), G.hexc('22222c')); A('can', G.T(0, 1.74, 0) @ G.Rz(.10) @ G.Sc(.21, .34, .21), G.hexc('22222c')); A('can', G.T(0, 1.76, 0) @ G.Rz(.10) @ G.Sc(.216, .07, .216), G.hexc('c8362c')); A('rim', G.T(0, 1.29, 0) @ G.Rx(math.pi / 2) @ G.Sc(.23, .23, .28), G.hexc('3a9a6a'), rough=1.)


def report(S, y):
    from scipy import signal as sg
    SR = 44100; ns = int(round(S.sec * SR)); q = [y[k * ns:][:ns - 400] for k in (0, 1, 3, 4)]; r = lambda v: float(np.sqrt((v ** 2).mean())); d = lambda a, b: round(20 * math.log10(r(a[600:-600] - b[600:-600]) / r(a) + 1e-9), 1); out = {'line': ' '.join(w for w, _ in S.line), 'LUFS, true peak': GB.SND.lufs(y), 'stems': S.source, 'tones Hz': [round(float(f), 1) for f in S.tones[:BANDS - HISS]], 'bands Hz': [round(float(f)) for f in GB.edges(BANDS)]}
    raw = [S.raw[k * ns:][:ns - 400] for k in (0, 1, 3, 4)]; out['whistles 2, 3, 4 against 1: difference dB before mastering, after'] = [(d(raw[0], x), d(q[0], z)) for x, z in zip(raw[1:], q[1:])]
    w, v = S.whistles.mean(1), S.voc; F = np.abs(np.fft.rfft(w * np.hanning(len(w)))) ** 2; f = np.fft.rfftfreq(len(w), 1 / SR); near = np.zeros(len(f), bool)
    for x in S.tones[:BANDS - HISS]: near |= np.abs(f - x) < 80
    near |= f > GB.edges(BANDS)[BANDS - HISS] * .8
    out['share of the whistles\' energy on the tones or in the hiss'] = round(float(F[near].sum() / F.sum()), 3); a, b = GB.bands(v, BANDS, 20.), GB.bands(w, BANDS, 20.); out['each band\'s loudness over time, whistles against the voice (correlation)'] = [round(float(np.corrcoef(p[::200], z[::200])[0, 1]), 2) for p, z in zip(S.E, np.array([np.abs(sg.hilbert(sg.sosfiltfilt(sg.butter(2, [x - 40, x + 40], 'band', fs=SR, output='sos'), w))) for x in S.tones[:BANDS - HISS]]))]
    ph = lambda z: GB.SND.band(z, 'band', [350, 8000]); L = lambda z: 20 * math.log10(r(z) + 1e-9); e = int(round(5 * S.sec * SR)); out['through a phone, dB: whistles, voice, song'] = [round(L(ph(z)), 1) for z in (q[0], y[2 * ns:3 * ns], y[e:])]
    pitch = [round(1200 * math.log2(f / (440 * 2 ** (round(12 * math.log2(f / 440)) / 12)))) for f in S.tones[:BANDS - HISS]]; out['tones off the nearest note, cents'] = pitch; full = ph(y[e:]).mean(1); import librosa; on = librosa.onset.onset_detect(y=full.astype(np.float32), sr=SR, units='time', hop_length=128); out['song beats against onsets, ms'] = round(float(np.median([min(abs(on - b)) * 1000 for b in S.beats[1:-1]])), 1); return out


if __name__ == '__main__': TP.main(Show, report, lambda S: dict(line=' '.join(w for w, _ in S.line), t0=round(S.t0, 3), t1=round(S.t0 + S.after, 3)))
