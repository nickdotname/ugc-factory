#!/usr/bin/env python3
"""One day of Six Hours, @psychedelic.station's story (studio/sixhours/episodes.py: plot, rules, words; dayN.py: the shots; art.py: him, the hands, the air).

    python studio/sixhours_video.py DAY OUT.mp4                       (15 pictures a second, held for two frames; all cores)
    python studio/sixhours_video.py DAY SHEET.jpg --frames auto|2,3.5  (a contact sheet; auto = two pictures a shot)

Voice: studio/sixhours/voice/dayN (read.py). Sound: the song is there from the start behind a wall (low-passed), comes through when he says
it does, its own words are heard once, then it plays on without the singer. Nothing is posted from here."""
import importlib, json, math, os, re, subprocess, sys, tempfile, time
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from sixhours import episodes as EP, art as A
from tale_video import pcm, low, loud, Beats, SR, W, H, FPS
import voice as V

RATE = 15; clean = lambda w: re.sub(r"[^a-z0-9']", '', w.lower().replace('\u2019', "'"))


class Film:
    def __init__(s, day, gap=.06):
        s.day = day; s.mod = importlib.import_module('sixhours.day%d' % day); s.dir = os.path.join(HERE, 'songs', EP.SONG); vd = os.path.join(HERE, 'sixhours', 'voice', 'day%d' % day); kept = json.load(open(os.path.join(vd, 'read.json')))
        if [r['lines'] for r in kept] != EP.lines(day): sys.exit('the kept reading is not of these words: studio/sixhours/read.py')
        s.song = json.load(open(os.path.join(s.dir, 'song.json'))); s.lyr = [(w, x, (l[1] + [['', l[0]]])[i + 1][1]) for l in json.load(open(os.path.join(s.dir, 'lines.json'))) for i, (w, x) in enumerate(l[1])]; s.shots, s.clips, s.caps, s.words = [], [], [], []; t = .10; n = 0; s.engine = kept[0].get('engine')
        for para in EP.E[day]:
            if para[0] == 'song': _, a, b, f = para; s.sung = (t, t + b - a); s.t0 = a - t; s.shots.append(dict(f=f, a=t, words=[(clean(w), x - s.t0, y - s.t0) for w, x, y in s.lyr if a <= x < b])); s.caps += s.group([(w.replace('shit', 'sh*t'), x - s.t0, y - s.t0) for w, x, y in s.lyr if a <= x < b], 1); t += b - a + .1; continue
            r = kept[n]; n += 1; y = pcm(os.path.join(vd, r['wav'])); ws = [list(w) for w in r['heard']]; i = 0; cut = 0; base = t
            for j, (line, sh) in enumerate(para):
                f, o = sh if isinstance(sh, tuple) else (sh, {}); m = len([w for w in line.split() if re.search(r'\w', w)]); mine = ws[i:i + m]; i += m
                if len(mine) != m: sys.exit('paragraph %d was not read as written' % n)
                end = len(y) / SR if j == len(para) - 1 else (mine[-1][2] + ws[i][1]) / 2; s.clips.append((t, y[int(cut * SR):int(end * SR)])); tx = [w for w in line.split() if re.search(r'\w', w)]; at = [(w, x - cut + t, z - cut + t) for w, (_, x, z) in zip(tx, mine)]
                s.words += at; s.caps += s.group(at); s.shots.append(dict(f=f, a=t if s.shots else 0., words=[(clean(w), x, z) for w, x, z in at])); t += end - cut + o.get('hold', 0); cut = end
            t += gap
        for q, r in zip(s.caps, s.caps[1:]): q[1] = min(q[1], r[0])                 # one caption at a time
        s.dur = math.ceil((t - gap) * RATE) / RATE
        for q, r in zip(s.shots, s.shots[1:] + [None]): q['b'] = r['a'] if r else s.dur
        s.B = Beats([b - s.t0 for b in s.song['beat_times']]); s.on = next(q['a'] for q in s.shots if q['f'] == 'radio') + .55
        v = np.zeros(int(s.dur * 100) + 300)
        for a, y in s.clips: e = np.sqrt((y[:len(y) // 480 * 480].reshape(-1, 480) ** 2).mean(1)); i = int(a * 100); v[i:i + len(e)] = e / (np.percentile(e, 95) + 1e-6)
        s.env = np.clip(v, 0, 1.2); s.lay = {}

    def group(s, ws, sung=0):
        """Captions of a few words, broken where he breathes."""
        o, cur = [], []
        for w in ws:
            if cur and (A.k.width(' '.join(x[0] for x in cur + [w]), A.WORDS, 84) > 900 or cur[-1][0][-1] in '.,?!'): o.append(cur); cur = []
            cur = cur + [w]
        o.append(cur); return [[b[0][1] - .03, (o[i + 1][0][1] - .03) if i + 1 < len(o) else b[-1][2] + .22, ' '.join(x[0] for x in b), sung] for i, b in enumerate(o)]

    def draw(s, T):
        q = next(x for x in reversed(s.shots) if x['a'] <= T + 1e-6)

        class C: pass
        c = C(); c.T, c.t, c.d = T, T - q['a'], q['b'] - q['a']; c.u = A.clamp(c.t / c.d); find = lambda w, n=0: [a for x, a, _ in q['words'] if x.startswith(w)][n]
        c.w = lambda w, n=0: T - find(w, n); c.w0 = lambda w, n=0: find(w, n) - q['a']; c.pulse = lambda fall=.28: s.B.pulse(T, fall) if T > s.on - .3 else 0.; c.near = lambda: s.B.count(T); c.level = float(s.env[min(int(T * 100), len(s.env) - 1)]) if not (s.sung[0] <= T < s.sung[1]) else (1. if any(a <= T < b for _, a, b in q['words']) else .1)
        img = getattr(s.mod, q['f'])(c); p = A.Pen(); s.top(p, T); img = A.k.over(img, p.layer())
        g = A.k.paper(3, .022, .012); return (np.clip(img * g, 0, 1) * 255).astype(np.uint8)

    def top(s, p, T):
        """The running joke at the top, the words, the credit."""
        d = next(q['a'] for q in s.shots if q['f'] == 'four') if s.day == 4 else 0; full = EP.hour(s.day); n = full if T >= d + .5 else 6 + int((full - 6) * A.ease((T - d) / .5)) if T > d else 6 if s.day == 4 else full
        tx = 'HOUR %d OF 6' % n; w = A.k.width(tx, A.WORDS, 46) + 56
        with p.at(540, 178): p.box(-w / 2, -40, w, 78, 39).both(A.INK if n <= 6 else '#D9432F', A.CREAM, 6); p.text(tx, 0, 17, 46, A.WORDS, A.CREAM)
        for a, b, tx, sung in s.caps:
            if a <= T < b:
                with p.at(540, 1560, 0, .86 + .14 * A.back(A.ramp(T, a, a + .12))): A.title(p, tx, 0, 0, 84 if A.k.width(tx, A.WORDS, 84) < 940 else 70, '#FFD84A' if sung else '#FFFFFF', A.WORDS, 24)
        A.title(p, "%s / close quarters" % s.song['title'].lower(), 540, 1650, 32, A.CREAM, 'Poppins-Bold.ttf', 9)

    def sound(s, wav):
        n = int(s.dur * SR); t = np.arange(n) / SR; fit = lambda y: np.pad(y[:n], ((0, max(0, n - len(y))), (0, 0))); g = lambda *k: np.interp(t, *zip(*k))[:, None].astype('f4'); a, b = s.sung
        full = fit(pcm(os.path.join(s.dir, 'master.ogg'), s.t0, s.dur + .1, 2)); inst = sum(fit(pcm(p, s.t0, s.dur + .1, 2)) for p in V.stems_of(s.dir).values()); wall = low(inst, 420); L = lambda y, x: y * 10 ** ((x - loud(y)) / 20)
        ref = loud(full[int(a * SR):int(b * SR)]); G = 10 ** ((-13.0 - ref) / 20); lead = lambda x: 10 ** (x / 20)
        m = L(wall, -27.) * g((0, 1), (s.on - .05, 1), (s.on + .15, 0)) + inst * G * lead(-9.) * g((s.on - .05, 0), (s.on + .12, 1), (a - .06, 1.), (a, 0), (b - .02, 0), (b + .10, 1), (s.dur - 1.1, 1), (s.dur - .8, 1.9), (s.dur - .2, 1.9), (s.dur, 0)) + full * G * g((a - .06, 0), (a, 1), (b - .02, 1), (b + .06, 0))
        v = np.zeros(n + SR, 'f4')
        for x, y in s.clips: i = int(x * SR); y = y.copy(); q = min(len(y) // 2, 240); y[:q] *= np.linspace(0, 1, q); y[-q:] *= np.linspace(1, 0, q); y = y[:len(v) - i]; v[i:i + len(y)] += y
        v = low(v[:n], 80, 2, 'high'); v2 = L(np.stack([v, v], -1), -15.5); y = m + v2 + s.effects(n); y = np.tanh(y * .95) / .95 * .93
        import soundfile as sf
        sf.write(wav, y, SR); return dict(all=round(loud(y), 1), voice=-15.5, song=round(ref, 1))

    def effects(s, n):
        """A soft push of air at each cut, a pop at each bubble, a mutter of small voices while the hands talk."""
        r = np.random.RandomState(4); o = np.zeros((n + 2 * SR, 2), 'f4'); X = lambda d: np.arange(int(d * SR), dtype='f4') / SR

        def add(t, y, g, pan=0.): i = max(0, int(t * SR)); y = y[:len(o) - i]; o[i:i + len(y), 0] += y * g * (1 - pan) ** .5; o[i:i + len(y), 1] += y * g * (1 + pan) ** .5
        for q in s.shots[1:]: x = X(.28); add(q['a'] - .10, low(low(r.normal(0, 1, len(x)).astype('f4'), 2400), 300, 1, 'high') * np.sin(np.pi * x / .28) ** 2, .07)
        for q in s.shots:
            if q['f'] in ('bus', 'hands', 'ask', 'four', 'car', 'lawyer'):
                t = q['a']
                while t < q['b'] - .15: f = r.uniform(240, 520); d = r.uniform(.05, .12); x = X(d); w = np.sin(2 * np.pi * f * (x + .8 * x * x * r.uniform(-1, 1))); add(t, low(np.sign(w) * .5 + w, 900) * np.sin(np.pi * x / d), .022, r.uniform(-.8, .8)); t += r.uniform(.05, .16)
            if q['f'] in ('cups', 'point', 'chair'): x = X(.9); add(q['a'] + (.0 if q['f'] == 'chair' else .1), np.sin(2 * np.pi * (74 * x - 26 * x * x)) * np.exp(-x * 6), .28)
            if q['f'] == 'rain': x = X(q['b'] - q['a']); add(q['a'], low(r.normal(0, 1, len(x)).astype('f4'), 5000) * np.minimum(1, x / .1) * np.minimum(1, (x[-1] - x) / .1), .030)
            if q['f'] == 'clap':
                for t in np.sort(r.uniform(q['a'], q['b'] - .05, int(70 * (q['b'] - q['a'])))): x = X(.03); add(t, low(low(r.normal(0, 1, len(x)).astype('f4'), 3600), 900, 1, 'high') * np.exp(-x * 160), .05, r.uniform(-.9, .9))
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
    os.remove(wav); os.rmdir(tmp); json.dump(dict(day=day, dur=F.dur, voice=F.engine, song=EP.SONG, live=False, levels=lv, words=[(w, round(x, 2)) for w, x, _ in F.words]), open(os.path.splitext(out)[0] + '.json', 'w')); print('done', out, '%.1f s of film in %.0f s' % (F.dur, time.time() - b0))


if __name__ == '__main__': main()
