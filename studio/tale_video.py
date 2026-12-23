#!/usr/bin/env python3
"""Style `tale` (2026-12-23, paused until Dylan has seen the samples): @psychedelic.station's stories, each in its own world.

    python studio/tale_video.py SONG_DIR SEED OUT.mp4
    python studio/tale_video.py SONG_DIR SEED SHEET.png --frames auto | 0,3.5,12        (seconds; --big keeps them half size)

The page's voiced trips were good stories on one stage: the same dolls, room, popup and rainbow tunnel. A tale is a short script
(studio/tale/scripts.py) with a medium, a cast and a palette of its own (studio/tale/<story>.py), and the strange part grows out of that
medium: the paint leaks, the inks come apart, the film burns, the safety card folds, the wool has a hand in it, the hill is a fox.
  guide   oil paintings on a museum wall            aisle   a three-ink print, filmed like wildlife
  cards   a silent film whose title cards talk back  foxes   a flat 1970s counting book
  safety  the line drawings on an aeroplane's card   socks   two sock puppets on a talk show
  theatre a toy theatre of cut card                 bus     a bus ride in plasticine
  hands   shadow animals on a bedroom wall          weather a weather board with magnets
  cave    red earth on a rock wall, by firelight    xray    a suitcase on the airport's screen
Readings: studio/tale/reads (ElevenLabs, bought once, in the repo; `cards` has none). The song plays all through, ducked under the
voice, its singer out from the first line to the last, and comes in full where the story's own big moment (`hit`) is.

Knob: story (SUBJECT)."""
import importlib, json, os, random, re, subprocess, sys, tempfile, time
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K, voice as V
from tale import scripts as SC

W, H, FPS, SR = 1080, 1920, 30, 48000


def pcm(path, ss=0, t=None, ch=1):
    a = ['ffmpeg', '-v', 'error', '-ss', '%.4f' % max(0, ss)] + (['-t', '%.4f' % t] if t else []) + ['-i', path, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-']
    y = np.frombuffer(subprocess.run(a, capture_output=True, check=True).stdout, 'f4'); return y.reshape(-1, ch).copy() if ch > 1 else y.copy()


class Reading:
    """A story's lines on the film's clock: line(i) -> (start, end); said(i, word) -> when it is said; level(t) -> how open a mouth is."""
    def __init__(self, name, lead=.12):
        self.name, self.lines, self.clips = name, [], []; script = SC.S.get(name, [])
        if not script: self.end = 0; return
        p = os.path.join(HERE, 'tale', 'reads', name)
        with open(p + '.json') as f: kept = json.load(f)
        if [(l['who'], l['text']) for l in kept['lines']] != [(w, x) for w, x, _g in script]: print('skip: the kept reading of %s is not of these words (studio/tale/read.py)' % name); sys.exit(3)
        full = pcm(p + '.ogg'); t = lead
        for l, (who, text, gap) in zip(kept['lines'], script):
            y = full[int(l['at'] * SR):int((l['at'] + l['dur']) * SR)]; tx = [x for x in text.split() if re.search(r'\w', x)]; k = SC.PITCH.get((name, who), 1.)
            if k != 1: y = np.interp(np.arange(0, len(y) - 1, k), np.arange(len(y)), y).astype('f4')
            d = l['dur'] / k; ws = [(w, a / k + t, b / k + t) for w, (_w, a, b) in zip(tx, l['words'])]; self.clips.append((t, y))
            self.lines.append(dict(who=who, text=text, a=t, b=t + d, words=ws)); t += d + gap
        self.end = t; n = int(t * 100) + 200; e = np.zeros(n)
        for a, y in self.clips:
            q = SR // 100; k = np.sqrt((y[:len(y) // q * q].reshape(-1, q) ** 2).mean(1)); i = int(a * 100); e[i:i + len(k)] = k / (np.percentile(k, 95) + 1e-6)
        self.env = np.clip(np.convolve(e, np.ones(5) / 5, 'same'), 0, 1.2)

    def __getitem__(self, i): return self.lines[i]
    def said(self, i, word, nth=0): return [a for w, a, _b in self.lines[i]['words'] if w.lower().strip('.,?!') == word][nth]
    def now(self, t): return next((i for i, l in enumerate(self.lines) if l['a'] <= t < l['b']), None)
    def level(self, t, who=None):
        i = self.now(t); return 0. if i is None or (who and self.lines[i]['who'] != who) else float(self.env[min(int(t * 100), len(self.env) - 1)])

    def caps(self, wide, font, size, rows=2, tail=.25):
        """Captions: [(start, end, who, [row, row])], broken where the sentence breathes."""
        from tale import kit
        out = []
        for n, l in enumerate(self.lines):
            cur, blocks = [], []
            for w in l['words']:
                word = w[0]; new = ' '.join([c[0] for c in cur] + [word])
                if cur and (len(kit.wrap(new, font, size, wide)) > rows or (cur[-1][0][-1] in '.?!' and len(cur) > 1)): blocks.append(cur); cur = []
                cur = cur + [w]
            blocks.append(cur)
            for j, b in enumerate(blocks): out.append((b[0][1] - .04, blocks[j + 1][0][1] - .04 if j + 1 < len(blocks) else l['b'] + tail, l['who'], kit.wrap(' '.join(w[0] for w in b), font, size, wide)))
        return out


class Beats:
    """The song's beats on the film's clock."""
    def __init__(self, ts): self.t = np.array(sorted(ts)) if len(ts) else np.arange(0, 90, .5)
    def next(self, t): i = np.searchsorted(self.t, t - 1e-3); return float(self.t[min(i, len(self.t) - 1)])
    def near(self, t): return float(self.t[np.argmin(np.abs(self.t - t))])
    def pulse(self, t, fall=.28):
        """1 on a beat, falling to 0."""
        i = np.searchsorted(self.t, t + 1e-6) - 1; return max(0., 1 - (t - self.t[i]) / fall) if i >= 0 else 0.
    def count(self, t): return int(np.searchsorted(self.t, t + 1e-6))


# ---- the sound ------------------------------------------------------------------------------------------------------
def low(y, fc, order=2, kind='low'):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(order, fc, kind, fs=SR, output='sos'), y, axis=0).astype('f4')


def loud(y):
    r = subprocess.run(['ffmpeg', '-nostats', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=y.astype('f4').tobytes(), capture_output=True).stderr.decode()
    v = [float(x.split()[1]) for x in r.split('\n') if x.strip().startswith('I:') and 'LUFS' in x]; return v[-1] if v else -20.


def drop_of(song_dir, song, hit, dur):
    """Where the film starts in the song, so that a bar with a rise in level lands on the story's big moment."""
    y = pcm(os.path.join(song_dir, 'master.ogg')); n = int(.05 * SR); db = 10 * np.log10((y[:len(y) // n * n].reshape(-1, n) ** 2).mean(1) + 1e-7); lv = lambda a, b: float(np.mean(db[max(0, int(a / .05)):max(1, int(b / .05))])); best = []
    for i, b in enumerate(song.get('beat_times') or []):
        if b < hit + .05 or b + (dur - hit) > len(y) / SR - .3: continue
        p = np.percentile(db, 60); best.append((-3 * max(0, p - 5 - lv(b, b + (dur - hit))) - 2 * max(0, p - 11 - lv(b - hit, b)) + lv(b, b + 3) - lv(b - 3, b) + .4 * max(-12, lv(b - hit, b) - p) + (1 if i % 4 == 0 else 0), b))
    return max(best)[1] - hit if best else 0.


def effects(events, dur, seed=1):
    """The story's own sounds, made here: (kind, time, strength)."""
    r = np.random.RandomState(seed); n = int((dur + 1) * SR); o = np.zeros((n, 2), 'f4')
    def add(t, y, g=1., pan=0.):
        i = int(t * SR); y = y[max(0, -i):]; i = max(i, 0); y = y[:n - i]
        if len(y): o[i:i + len(y), 0] += y * g * (1 - pan) ** .5; o[i:i + len(y), 1] += y * g * (1 + pan) ** .5
    X = lambda s: np.arange(int(s * SR), dtype='f4') / SR; N = lambda s: r.normal(0, 1, int(s * SR)).astype('f4'); band = lambda y, a, b: low(low(y, b), a, 1, 'high')
    for kind, t, a in events:
        if kind == 'page': x = X(.45); add(t, band(N(.45), 900, 6500) * np.sin(np.pi * np.minimum(x / .4, 1)) ** 2 * (1 + .6 * np.sin(x * 90)), .10 * a, r.uniform(-.3, .3))
        elif kind == 'pop': x = X(.16); add(t, np.sin(2 * np.pi * (300 * x + 1500 * x * x)) * np.exp(-x * 26), .28 * a)
        elif kind == 'thud': x = X(.8); add(t, np.sin(2 * np.pi * (78 * x - 34 * x * x)) * np.exp(-x * 8) + .3 * low(N(.8), 600) * np.exp(-x * 24), .55 * a)
        elif kind == 'clunk': x = X(.5); add(t, low(N(.5), 1400) * np.exp(-x * 40) + .5 * np.sin(2 * np.pi * 120 * x) * np.exp(-x * 14), .42 * a)
        elif kind == 'ding':
            x = X(1.6)
            for f, d in ((659, 0), (523, .32)): add(t + d, (np.sin(2 * np.pi * f * x) + .3 * np.sin(2 * np.pi * 2.01 * f * x)) * np.exp(-x * 3.2) * np.minimum(1, x / .004), .11 * a)
        elif kind == 'bell': x = X(2.4); add(t, sum(np.sin(2 * np.pi * f * x) * np.exp(-x * q) * g for f, q, g in ((880, 2, 1), (2210, 4, .4), (1320, 3, .5))), .06 * a)
        elif kind == 'water': x = X(3.2); add(t, band(N(3.2), 180, 1500) * np.minimum(1, x / .5) * np.exp(-np.maximum(x - 1.4, 0) * 1.6) * (1 + .5 * np.sin(x * 7 + 2 * np.sin(x * 3.1))), .13 * a)
        elif kind == 'drip': x = X(.12); add(t, np.sin(2 * np.pi * (700 * x + 3400 * x * x)) * np.exp(-x * 34), .16 * a, r.uniform(-.5, .5))
        elif kind == 'whoosh': x = X(.7); add(t, band(N(.7), 250, 2600) * np.sin(np.pi * x / .7) ** 3, .22 * a)
        elif kind == 'purr': x = X(1.8); add(t, low(N(1.8), 260) * (.5 + .5 * np.sin(2 * np.pi * 23 * x)) * np.sin(np.pi * x / 1.8), .5 * a)
        elif kind == 'reel':                                       # a projector, from t for a seconds
            for k in range(int(a * 16)): x = X(.03); add(t + k / 16 + r.uniform(-.003, .003), band(N(.03), 900, 5200) * np.exp(-x * 160), .055)
        elif kind == 'burn': x = X(1.6); add(t, band(N(1.6), 500, 6000) * (r.rand(len(x)) > .985).astype('f4') * 3 + band(N(1.6), 200, 1200) * .25 * np.sin(np.pi * x / 1.6), .16 * a)
        elif kind == 'squeak': x = X(.22); add(t, np.sin(2 * np.pi * (900 * x + 260 * np.sin(x * 40) / 40 * 6)) * np.sin(np.pi * x / .22) ** .6, .07 * a)
        elif kind == 'beep': x = X(.13); add(t, np.sin(2 * np.pi * 1180 * x) * np.minimum(1, (.13 - x) / .01) * np.minimum(1, x / .003), .07 * a)
        elif kind == 'laugh':                                      # a room of people, far off
            for k in range(26):
                f = r.uniform(150, 420); q = r.uniform(4.5, 6.5); x = X(1.5); s = band(np.sign(np.sin(2 * np.pi * f * x * (1 - .06 * x))) + .4 * N(1.5), 350, 2300); add(t + r.uniform(0, .35), s * np.maximum(0, np.sin(2 * np.pi * q * x)) ** 1.5 * np.exp(-x * 2.2), .012 * a, r.uniform(-.8, .8))
        elif kind == 'chirp':
            for k in range(3): x = X(.09); add(t + .13 * k, np.sin(2 * np.pi * (3300 * x + 5000 * x * x)) * np.sin(np.pi * x / .09), .035 * a, r.uniform(-.7, .7))
    return o


def sound(R, film, song_dir, t0, wav):
    dur = film.dur; n = int(dur * SR); t = np.arange(n) / SR; fit = lambda y: np.pad(y[:n], ((0, max(0, n - len(y))), (0, 0)))
    song = fit(pcm(os.path.join(song_dir, 'master.ogg'), t0, dur + .1, 2)); st = V.stems_of(song_dir); talk = [(l['a'], l['b']) for l in R.lines]
    def env(pad, up, down, gap): e = np.zeros(n, 'f4'); [np.maximum(e, np.clip(np.minimum((t - (a - pad) + up) / up, ((b + pad) + down - t) / down), 0, 1), out=e) for a, b in V.ranges(talk, pad=0, gap=gap)]; return e[:, None]
    if talk and st: inst = sum(fit(pcm(p, t0, dur + .1, 2)) for p in st.values()); m = env(.12, .12, .3, 99); song = song * (1 - m) + inst * m
    ref = loud(song); song = song * 10 ** (((-14.5 if talk else -13.0) - ref) / 20); song *= 1 - (1 - 10 ** (-13 / 20)) * env(.02, .12, .45, .5)
    for a, b, g in getattr(film, 'hush', ()): song *= (1 - (1 - g) * np.clip(np.minimum((t - a) / .08, (b - t) / .05), 0, 1))[:, None]
    song *= np.interp(t, [0, .02, dur - .25, dur], [0, 1, 1, 0])[:, None]; v = np.zeros(n, 'f4'); stop = getattr(film, 'cut_voice', dur)
    for a, y in R.clips: i = int(a * SR); y = y[:n - i]; v[i:i + len(y)] += y
    v[int(stop * SR):] = 0
    if talk:
        v = low(v, 85, 2, 'high'); v = v + .3 * low(low(v, 2200, 1, 'high'), 5200, 1); g = np.sqrt(np.maximum(low(v * v, 12, 1), 1e-8)); v = v / np.maximum(g / .10, 1) ** .5
        v2 = np.stack([v, v], -1); v2 *= 10 ** ((-14.0 - loud(v2)) / 20)
    else: v2 = 0
    fx = effects(film.sfx, dur)[:n]; y = song + v2 + fx; y = np.tanh(y * .95) / .95 * .93
    import soundfile as sf
    sf.write(wav, y, SR); return dict(all=round(loud(y), 1), song=round(ref, 1))


def make(name, song_dir, seed):
    """(film, reading, where it starts in the song). The film is laid out twice: once to know when its big moment is, then on the beats."""
    with open(os.path.join(song_dir, 'song.json')) as f: song = json.load(f)
    R = Reading(name); mod = importlib.import_module('tale.' + name); credit = '%s / %s' % (song['title'].lower(), song.get('artist', 'Close Quarters').lower())
    film = mod.Film(R, Beats([]), credit, seed); t0 = drop_of(song_dir, song, film.hit, film.dur)
    for _ in range(2): film = mod.Film(R, Beats([b - t0 for b in song.get('beat_times') or [] if b >= t0 - .02]), credit, seed)
    return film, R, max(0., t0)


def main():
    a = sys.argv[1:]; song_dir, seed, out = a[0].rstrip('/'), int(a[1]), os.path.abspath(a[2]); name = K.pick('story', SC.NAMES, random.Random(seed * 7919 + 733)); film, R, t0 = make(name, song_dir, seed)
    shot = lambda t: film.draw(int(t * film.rate + 1e-6) / film.rate)
    if '--frames' in a:
        x = a[a.index('--frames') + 1]; ts = [film.dur * (i + .02) / 24 for i in range(24)] if x == 'auto' else [float(q) for q in x.split(',')]; th = []; big = '--big' in a; b0 = time.time()
        for t in ts: im = cv2.resize(shot(t), (540, 960) if big else (270, 480), interpolation=cv2.INTER_AREA); cv2.putText(im, '%.1f' % t, (6, 16), 0, .45, (0, 0, 255), 1, cv2.LINE_AA); th.append(im)
        c = min(len(ts), 4 if big else 8); th += [np.zeros_like(th[0])] * (-len(th) % c); cv2.imwrite(out, np.vstack([np.hstack(th[i:i + c]) for i in range(0, len(th), c)]))
        print('%s %.1f s, hit %.1f, song from %.1f, %.2f s a picture' % (name, film.dur, film.hit, t0, (time.time() - b0) / len(ts)), [(round(l['a'], 1), l['text']) for l in R.lines]); return
    tmp = tempfile.mkdtemp(prefix='tale-'); wav = os.path.join(tmp, 'm.wav'); lv = sound(R, film, song_dir, t0, wav); print('sound', lv, flush=True); n = int(film.dur * FPS); b0 = time.time()
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                          '-c:v', 'libx264', '-crf', '18', '-preset', 'medium', '-maxrate', '12M', '-bufsize', '24M', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    last, pic = None, None
    for i in range(n):
        k = int(i / FPS * film.rate + 1e-6)
        if k != last: pic = shot(i / FPS).tobytes(); last = k
        p.stdin.write(pic)
    p.stdin.close()
    if p.wait(): sys.exit('encode failed')
    os.remove(wav); os.rmdir(tmp)
    with open(os.path.splitext(out)[0] + '.json', 'w') as f: json.dump(dict(K.record(), plan=dict(t0=round(t0, 3), t1=round(t0 + film.dur, 3), dur=round(film.dur, 2), hit=round(film.hit, 2), levels=lv)), f)
    print('done', out, name, '%.1f s of film in %.0f s' % (film.dur, time.time() - b0))


if __name__ == '__main__': main()
