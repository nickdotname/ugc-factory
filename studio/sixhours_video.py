#!/usr/bin/env python3
"""One episode of The Wrong Tea, @psychedelic.station's story (studio/sixhours/episodes.py: plot, rules, words; epN.py: the shots; art.py: the two
of them, their hands, the air).

    python studio/sixhours_video.py EP OUT.mp4                       (15 pictures a second, held for two frames; all cores)
    python studio/sixhours_video.py EP SHEET.jpg --frames auto|2,3.5  (a contact sheet; auto = two pictures a shot)

Voices: studio/sixhours/voice/epN (read.py). The song plays from the first second to the last, once, without a jump: it is what is on at the
real funeral, and `near` (episodes.py) says how much of it comes through the wall. The clock on top is real time. Nothing is posted from here."""
import importlib, json, math, os, re, subprocess, sys, tempfile, time
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from sixhours import episodes as EP, art as A
from tale_video import pcm, low, loud, SR, W, H, FPS
import voice as V

RATE = 15; PITCH = 1.28; clean = lambda w: re.sub(r"[^a-z0-9']", '', w.lower().replace('\u2019', "'"))
SAY = dict(priest='#FFF1D0', red='#FF9A8A', blue='#9ADBFF')                 # whose words these are
WALL = [(0., 260, -31.), (.3, 480, -27.), (.6, 1200, -23.), (.8, 3200, -20.), (1., None, -15.)]      # near -> how high it is heard, how loud


class Film:
    def __init__(s, ep, gap=.09):
        s.ep = ep; s.mod = importlib.import_module('sixhours.ep%d' % ep); s.dir = os.path.join(HERE, 'songs', EP.SONG); vd = os.path.join(HERE, 'sixhours', 'voice', 'ep%d' % ep)
        with open(os.path.join(vd, 'read.json')) as f: kept = json.load(f)
        if [(r['who'], r['line']) for r in kept] != EP.lines(ep): sys.exit('the kept reading is not of these words: studio/sixhours/read.py')
        with open(os.path.join(s.dir, 'song.json')) as f: s.song = json.load(f)
        s.shots, s.clips, s.caps, s.words, s.env = [], [], [], [], {}; t = .08; n = 0; s.engine = kept[0]['engine']; s.sung = None
        for who, line, f, o in EP.E[ep]:
            a = t if s.shots else 0.; at = []
            if who:
                r = kept[n]; n += 1; y = pcm(os.path.join(vd, r['wav'])); hand = who.endswith('hand'); z = PITCH if hand else 1.
                if hand: y = np.interp(np.arange(0, len(y) - 1, z), np.arange(len(y)), y).astype('f4')
                y = y * (.10 / (np.sqrt((y ** 2).mean()) + 1e-6)); tx = [w for w in line.split() if re.search(r'\w', w)]
                if len(tx) != len(r['heard']): sys.exit('line %d was not read as written' % n)
                at = [(w, x / z + t, e / z + t) for w, (_, x, e) in zip(tx, r['heard'])]; s.clips.append((t, y)); s.words += at; t += len(y) / SR
                e = np.sqrt((y[:len(y) // 480 * 480].reshape(-1, 480) ** 2).mean(1)); v = s.env.setdefault(who, np.zeros(9000)); i = int((t - len(y) / SR) * 100); v[i:i + len(e)] = np.clip(e / (np.percentile(e, 92) + 1e-6), 0, 1.1)
                if not hand: s.caps += [c + [SAY[who]] for c in s.group(at)]
            if o.get('sung'): x, z = o['sung']; s.sung = (t + .06, t + .06 + z - x); s.t0 = x - t - .06; t = s.sung[1] + .04
            t += o.get('hold', 0) + (gap if who else 0); s.shots.append(dict(f=f, a=a, b=t, who=who, near=o.get('near', .5), words=[(clean(w), x, z) for w, x, z in at]))
        s.dur = math.ceil(t * RATE) / RATE; s.shots[-1]['b'] = s.dur; s.beats = np.array([b - s.t0 for b in s.song['beat_times']])
        q = {x['f']: x for x in s.shots}; s.start = next(x for w, x, _ in q['funeral']['words'] if w == 'ten'); s.sip = q['sip']['a']; s.gone = q['melt']['b']
        s.caps += [[a, b, tx, '#FFD84A'] for a, b, tx in s.printed()]; s.caps.sort(key=lambda c: c[0])
        for x, r in zip(s.caps, s.caps[1:]): x[1] = min(x[1], r[0])

    def group(s, ws):
        """Captions of a few words, broken where they breathe."""
        o, cur = [], []
        for w in ws:
            if cur and (A.k.width(' '.join(x[0] for x in cur + [w]), A.WORDS, 80) > 880 or cur[-1][0][-1] in '.,?!'): o.append(cur); cur = []
            cur = cur + [w]
        o.append(cur); return [[b[0][1] - .03, (o[i + 1][0][1] - .03) if i + 1 < len(o) else b[-1][2] + .16, ' '.join(x[0] for x in b)] for i, b in enumerate(o)]

    def printed(s):
        """The sung words, only as the band confirmed them (studio/lyrics.py)."""
        import lyrics
        a, b = s.sung; return [(x - s.t0, y - s.t0, ' '.join(w for w, _ in ws)) for x, y, ws in lyrics.cards(lyrics.words(s.dir, a + s.t0, b + s.t0 + .3), b + s.t0)]

    def draw(s, T):
        q = next(x for x in reversed(s.shots) if x['a'] <= T + 1e-6)

        class C: pass
        c = C(); c.T, c.t, c.d = T, T - q['a'], q['b'] - q['a']; c.u = A.clamp(c.t / c.d); c.w0 = lambda w: next(a for x, a, _ in q['words'] if x.startswith(w)) - q['a']
        c.say = lambda who: float(s.env[who][min(int(T * 100), 8999)]) if who in s.env else 0.; c.since = int(round(q['a'] - s.sip)) if q['f'] == 'outside' else 0
        img = getattr(s.mod, q['f'])(c); p = A.Pen(); s.top(p, T, q); img = A.k.over(img, p.layer()); return (np.clip(img * A.k.paper(3, .022, .012), 0, 1) * 255).astype(np.uint8)

    def day(s, T): d = next(x for x in s.shots if x['f'] == 'days'); return 0 if T < d['a'] else min(4, 1 + int(4 * (T - d['a']) / (d['b'] - d['a'])))

    def top(s, p, T, q):
        """The clock (real time), the day it feels like, the words, the song (its name grows as it gets nearer)."""
        if T >= s.start:
            n = 600 - int(T - s.start); z = A.back(A.ramp(T, s.start, s.start + .25)); dy = s.day(T); real = q['f'] in ('funeral', 'pour', 'sip', 'melt', 'outside')
            with p.at(540, 236, 0, z):
                tx = 'SPEECH IN %d:%02d' % (n // 60, n % 60); w = A.k.width('SPEECH IN 10:00', A.WORDS, 64) + 70; p.box(-w / 2, -52, w, 104, 52).both('#D9432F', A.CREAM, 7); p.text(tx, 0, 23, 64, A.WORDS, A.CREAM)
                if dy and not real and q['f'] != 'days': tx = 'in their heads: day %d' % dy; w = A.k.width(tx, A.WORDS, 38) + 44; p.box(-w / 2, 62, w, 60, 30).both(A.INK, A.CREAM, 5); p.text(tx, 0, 105, 38, A.WORDS, '#FFD84A')
        for a, b, tx, col in s.caps:
            if a <= T < b:
                with p.at(540, 1572, 0, .86 + .14 * A.back(A.ramp(T, a, a + .12))): A.title(p, tx, 0, 0, 80 if A.k.width(tx, A.WORDS, 80) < 940 else 66, col, A.WORDS, 24)
        A.title(p, "%s / close quarters" % s.song['title'].lower(), 540, 1650, 32, A.CREAM, 'Poppins-Bold.ttf', 9)

    def sound(s, wav):
        n = int(s.dur * SR); t = np.arange(n) / SR; fit = lambda y: np.pad(y[:n], ((0, max(0, n - len(y))), (0, 0))); a, b = s.sung
        full = fit(pcm(os.path.join(s.dir, 'master.ogg'), s.t0, s.dur + .1, 2)); inst = sum(fit(pcm(p, s.t0, s.dur + .1, 2)) for p in V.stems_of(s.dir).values())
        k = []                                                              # near, over time: a glide, a quarter of a second at each cut
        for q in s.shots: k += [(q['a'] + .02, q['near']), (max(q['a'] + .03, q['b'] - .23), q['near'])]
        k = [(x, v) for x, v in k]; i = next(i for i, q in enumerate(s.shots) if q['f'] == 'run'); r = s.shots[i]; k = [x for x in k if not (r['a'] <= x[0] < r['b'])] + [(r['a'] + .02, .5), (a, .9), (r['b'] - .1, 1.)]; k.sort(); near = np.interp(t, *zip(*k)); m = 0
        xs = [w[0] for w in WALL]
        for j, (x, fc, g) in enumerate(WALL):
            w = np.interp(near, xs, [float(i == j) for i in range(len(xs))]) ** .5; y = low(inst, fc) if fc else inst; m = m + y * (10 ** ((g - loud(y)) / 20) * w)[:, None]
        e = np.interp(t, [a - .08, a, b, b + .12], [0, 1, 1, 0])[:, None]; m = m * (1 - e) + full * 10 ** ((-14.0 - loud(full[int(a * SR):int(b * SR)])) / 20) * e; m *= np.interp(t, [0, .1, s.dur - 1.2, s.dur - .8, s.dur - .15, s.dur], [0, 1, 1, 1.8, 1.8, 0])[:, None]
        v = np.zeros(n + SR, 'f4')
        for x, y in s.clips: i = int(x * SR); y = y.copy(); q = min(len(y) // 2, 240); y[:q] *= np.linspace(0, 1, q); y[-q:] *= np.linspace(1, 0, q); y = y[:len(v) - i]; v[i:i + len(y)] += y
        v = low(v[:n], 80, 2, 'high'); v2 = np.stack([v, v], -1); v2 = v2 * 10 ** ((-15.0 - loud(v2)) / 20); y = m + v2 + s.effects(n); y = np.tanh(y * .95) / .95 * .93
        import soundfile as sf
        sf.write(wav, y, SR); return dict(all=round(loud(y), 1), voice=-15.0, near=[(q['f'], q['near']) for q in s.shots])

    def effects(s, n):
        """The tea poured, a sip, the room giving way, a tick for each day, feet, a thud when a hand speaks."""
        r = np.random.RandomState(4); o = np.zeros((n + 2 * SR, 2), 'f4'); X = lambda d: np.arange(int(d * SR), dtype='f4') / SR; N = lambda x: r.normal(0, 1, len(x)).astype('f4'); band = lambda y, a, b: low(low(y, b), a, 1, 'high')

        def add(t, y, g, pan=0.): i = max(0, int(t * SR)); y = y[:len(o) - i]; o[i:i + len(y), 0] += y * g * (1 - pan) ** .5; o[i:i + len(y), 1] += y * g * (1 + pan) ** .5
        for q in s.shots:
            a, b, f = q['a'], q['b'], q['f']
            if f == 'pour': x = X(b - a - .6); add(a + .35, band(N(x), 500, 2600) * (1 + .6 * np.sin(x * 60 + 6 * np.sin(x * 9))) * np.minimum(1, x / .1) * np.minimum(1, (x[-1] - x) / .1), .06)
            elif f == 'sip': x = X(.38); add(a + .32, band(N(x), 1200, 5200) * np.sin(np.pi * x / .38) * (.5 + .5 * np.sign(np.sin(x * 210))), .10)
            elif f == 'melt': w = q['words'][0][1] + .25; x = X(b - w); add(w, np.sin(2 * np.pi * (190 * x - 34 * x * x)) * np.minimum(1, x / .3) * np.minimum(1, (x[-1] - x) / .1), .10); add(w, band(N(x), 200, 1400) * np.minimum(1, x / x[-1]) ** 2, .10)
            elif f == 'days':
                for i in range(4): x = X(.5); add(a + i * (b - a) / 4, np.sin(2 * np.pi * (74 * x - 26 * x * x)) * np.exp(-x * 9) + .2 * band(N(x), 800, 4000) * np.exp(-x * 60), .34)
            elif f == 'outside':
                for i in range(int((b - a) / .5)): x = X(.05); add(a + .1 + i * .5, np.sin(2 * np.pi * (2300 if i % 2 else 1900) * x) * np.exp(-x * 130), .10)
            elif f == 'run':
                for i in range(int((b - a) * 9 / np.pi)): x = X(.12); add(a + (i + .5) * np.pi / 9, low(N(x), 420) * np.exp(-x * 34), .30, .25 * (-1) ** i)
            if f in ('didnot', 'alsono', 'lying', 'point'): x = X(.12); add(a - .02, np.sin(2 * np.pi * (260 * x + 1500 * x * x)) * np.exp(-x * 26), .16)
            if f in ('peek', 'howlong', 'listen', 'pick'): x = X(.3); add(a - .10, band(N(x), 300, 2400) * np.sin(np.pi * x / .3) ** 2, .08)
        return o[:n]


FILM = None
def _one(i): return cv2.imencode('.png', FILM.draw(i / RATE), [cv2.IMWRITE_PNG_COMPRESSION, 1])[1].tobytes()


def main():
    global FILM
    a = sys.argv[1:]; day, out = int(a[0]), os.path.abspath(a[1]); FILM = F = Film(day)
    if '--frames' in a:
        x = a[a.index('--frames') + 1]; ts = [q['a'] + (q['b'] - q['a']) * u for q in F.shots for u in (.35, .92)] if x == 'auto' else [float(v) for v in x.split(',')]; big = '--big' in a; th = []; b0 = time.time()
        if x == 'auto': ts[0] = 0.
        for t in ts: im = cv2.resize(F.draw(int(t * RATE + 1e-6) / RATE), (540, 960) if big else (225, 400), interpolation=cv2.INTER_AREA); cv2.putText(im, '%.1f' % t, (6, 16), 0, .45, (0, 0, 0), 3); cv2.putText(im, '%.1f' % t, (6, 16), 0, .45, (255, 255, 255), 1); th.append(im)
        c = min(len(ts), 4 if big else 9); th += [np.zeros_like(th[0])] * (-len(th) % c); cv2.imwrite(out, np.vstack([np.hstack(th[i:i + c]) for i in range(0, len(th), c)])); print('%.1f s, song from %.2f, %.2f s a picture, voice %s' % (F.dur, F.t0, (time.time() - b0) / len(ts), F.engine), [(q['f'], round(q['a'], 1)) for q in F.shots]); return
    import multiprocessing as mp
    tmp = tempfile.mkdtemp(prefix='six-'); wav = os.path.join(tmp, 'm.wav'); lv = F.sound(wav); print('sound', lv, flush=True); n = int(round(F.dur * RATE)); b0 = time.time(); cv2.setNumThreads(1)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'png', '-r', str(RATE), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', '-vf', 'fps=%d,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p' % FPS, '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-maxrate', '12M', '-bufsize', '24M', '-c:a', 'aac', '-b:a', '192k', '-t', '%.3f' % F.dur, '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    with mp.get_context('fork').Pool(int(os.environ.get('CQ_JOBS') or os.cpu_count())) as pool:
        for b in pool.imap(_one, range(n), 4): p.stdin.write(b)
    p.stdin.close()
    if p.wait(): sys.exit('encode failed')
    os.remove(wav); os.rmdir(tmp); json.dump(dict(ep=day, dur=F.dur, voice=F.engine, song=EP.SONG, live=False, levels=lv, words=[(w, round(x, 2)) for w, x, _ in F.words]), open(os.path.splitext(out)[0] + '.json', 'w')); print('done', out, '%.1f s of film in %.0f s' % (F.dur, time.time() - b0))


if __name__ == '__main__': main()
