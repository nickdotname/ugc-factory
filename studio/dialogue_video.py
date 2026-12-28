#!/usr/bin/env python3
"""what.if.town, a verse acted as the dialogue of a small film (style `dialogue`, 2026-12-25).

    python studio/dialogue_video.py SONG_DIR SEED OUT.mp4                    CQ_KNOBS='{"script":"door"}' picks the film
    python studio/dialogue_video.py SONG_DIR SEED X --frames auto|1,5,9      stills (film seconds; auto: the middle of every shot)
    python studio/dialogue_video.py SONG_DIR SEED OUT.m4a --sound            only the sound

Dylan, 2026-12-24, of a reel by @unlikelylore: "some like this". Blocky people live a real scene, shot like a film, and the words of the
song are simply what they say to each other. A film is one file, studio/dialogue/<script>.yaml: the sets, the cast, and shot by shot the
camera, the light and the acting, in seconds of the song. The words come from studio/lyrics.py (confirmed lines only) and the mouths are
worked out here, from those words and how loud the singer is. How to write the next one: docs/brain/playbooks/dialogue-film.md."""
import glob, json, os, random, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K
import lyrics as LY

FPS = 30
NIGHT_WORDS = {'fuck': 'f***', 'fucking': 'f***ing', 'shit': 's***'}         # sung as they are, printed like this


def load(name):
    import yaml
    def num(v):                                     # yaml reads -.5 as a word: one of those in a camera's place and the frame is black
        if isinstance(v, dict): return {num(k): num(x) for k, x in v.items()}
        if isinstance(v, list): return [num(x) for x in v]
        return float(v) if isinstance(v, str) and re.fullmatch(r'[-+]\.\d+', v) else v
    py = os.path.join(HERE, 'dialogue', name + '.py')          # a told film (spoken lines, much of it worked out): FILM in a module
    if os.path.exists(py): import importlib.util as U; m = U.spec_from_file_location('film_' + name, py); q = U.module_from_spec(m); m.loader.exec_module(q); return q.FILM
    with open(os.path.join(HERE, 'dialogue', name + '.yaml'), encoding='utf-8') as f: return num(yaml.safe_load(f))


def scripts(slug=None):
    out = []
    for p in sorted(glob.glob(os.path.join(HERE, 'dialogue', '*.yaml'))):
        n = os.path.basename(p)[:-5]; d = load(n)
        if not d.get('draft') and slug in (None, d['song']): out.append(n)
    return out


def keyed(v):
    """{86.7: a, 87.2: b} in the yaml is a value that changes: {'k': [[86.7, a], [87.2, b]]} for the page."""
    if isinstance(v, dict):
        if v and all(isinstance(k, (int, float)) and not isinstance(k, bool) for k in v): return {'k': [[float(k), keyed(x)] for k, x in sorted(v.items())]}
        return {k: keyed(x) for k, x in v.items()}
    return [keyed(x) for x in v] if isinstance(v, list) else v


def shots(d):
    s = [dict(x) for x in d['shots']]
    for a, b in zip(s, s[1:] + [None]): a['t0'] = float(a.pop('at')); a['t1'] = float(b['at'] if b else d['to'])
    return s


def printed(w): return re.sub(r"[A-Za-z']+", lambda m: NIGHT_WORDS.get(m.group(0).lower(), m.group(0)), w)


def subtitles(d, W):
    """One quiet line at a time, a breath of the sentence each; a new line where the script says (`lines:` how many words each)."""
    out, i = [], 0; v1 = float(d['verse'][1])
    if d.get('lines') and sum(d['lines']) != len(W): sys.exit('dialogue: lines count %d words, the verse has %d' % (sum(d['lines']), len(W)))
    cuts = d.get('lines') or [len(c[2]) for c in LY.cards(W, v1, most=9, wide=30)]
    for n in cuts:
        g = W[i:i + n]; i += n; nxt = W[i][1] if i < len(W) else v1 + .5
        out.append(dict(t0=round(g[0][1] - .05, 3), t1=round(min(nxt - .05, g[-1][1] + 1.6), 3), text=' '.join(printed(w[0]) for w in g)))
    return out


def level(song_dir, a, b):
    """How loud the singer is at every frame between a and b, 0..1."""
    import numpy as np
    y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % a, '-t', '%.3f' % (b - a + .1), '-i', os.path.join(song_dir, 'stems', 'Vocals.ogg'), '-ac', '1', '-ar', '12000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'float32')
    h = 12000 // FPS; e = np.sqrt((y[:len(y) // h * h].reshape(-1, h) ** 2).mean(1)); return np.clip(e / max(1e-6, np.percentile(e, 92)), 0, 1)


SHAPE = {'a': (.95, .5, 0), 'e': (.55, .85, 0), 'i': (.5, .95, 0), 'o': (.8, .1, .75), 'u': (.55, .05, .9), 'y': (.4, .9, 0)}      # open, wide, round
CLOSED = {'m', 'b', 'p'}


def shapes(word):
    """[(weight, (open, wide, round))] of a word, from its spelling: near enough for a mouth of twelve pixels."""
    w = re.sub(r'[^a-z]', '', word.lower()); w = re.sub(r'(?<=[a-z]{2})e$', '', w).replace('ough', 'o').replace('igh', 'i'); out = []
    for m in re.finditer(r'[aeiouy]+|[^aeiouy]', w):
        g = m.group(0)
        if g[0] in SHAPE: out.append((2.6, SHAPE['a' if g in ('ou', 'i', 'y') and len(w) <= 3 and g == 'i' else g[0]]))
        elif g in CLOSED: out.append((.8, (0, .5, .1)))
        elif g in 'fv': out.append((.8, (.12, .6, 0)))
        elif g == 'w': out.append((.8, (.2, 0, 1)))
        else: out.append((.7, (.24, .6, .1)))
    return out or [(1, SHAPE['a'])]


def mouths(d, W, song_dir):
    """{who: [[open, wide, round] for every frame of the film]}: the words of whoever says them, a hair before the sound."""
    import numpy as np
    a, b = float(d['from']), float(d['to']); n = int((b - a) * FPS) + 2; lv = level(song_dir, a, b); lv = np.pad(lv, (0, max(0, n - len(lv))))[:n]; says = sorted((float(t), who) for t, who in d['says'].items()); T = {who: np.zeros((n, 3)) for _, who in says}
    for i, w in enumerate(W):
        who = [x for t, x in says if t <= w[1] + .05][-1:]
        if not who: continue
        end = min(W[i + 1][1] if i + 1 < len(W) else w[1] + .55, w[1] + .62); ph = shapes(w[0]); tot = sum(p[0] for p in ph); t = w[1]
        for k, (q, s) in enumerate(ph):
            e = t + (end - w[1]) * q / tot; f0, f1 = int(round((t - a - .045) * FPS)), int(round((e - a - .045) * FPS)); T[who[0]][max(0, f0):max(f0 + 1, f1)] = s; t = e
    ker = np.array([.22, .56, .22])
    for who, m in T.items():
        for c in range(3): m[:, c] = np.convolve(m[:, c], ker, 'same')
        m[:, 0] *= .4 + .6 * lv ** .7; T[who] = [[round(float(x), 2) for x in r] for r in m]
    return T


# ---- a told film: `spoken` lines (who, text, at: the film's second it starts) kept in dialogue/reads/<name>.ogg, over the untouched record from `song_from`
def reading(d):
    p = os.path.join(HERE, 'dialogue', 'reads', d['name']); r = json.load(open(p + '.json', encoding='utf-8'))['lines']
    if [(l['who'], l['text']) for l in r] != [(l['who'], l['text']) for l in d['spoken']]: sys.exit('dialogue: the kept reading is not of these words (dialogue/keep.py)')
    return p + '.ogg', [dict(l, t=float(q['at']), src=l['at']) for l, q in zip(r, d['spoken'])]


def told_voice(d, SR=48000):
    """The voices laid where they are said -> (samples of the film, the lines)."""
    import numpy as np
    p, L = reading(d); v = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-af', VOICE_AF, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'float32'); N = int((d['to'] - d['from']) * SR); y = np.zeros(N)
    for l in L:
        c = v[int(l['src'] * SR):int((l['src'] + l['dur'] + .06) * SR)].copy(); f = int(.012 * SR); c[-f:] *= np.linspace(1, 0, f); a = np.abs(c); on = a > .1 * a.max(); c *= .13 / np.sqrt((c[on] ** 2).mean()) * 10 ** (float(d['spoken'][L.index(l)].get('db', 0)) / 20); i = int(round((l['t'] - d['from']) * SR))
        if i < 0: c = c[-i:]; i = 0                                  # a part of the film: what was said before it
        c = c[:max(0, N - i)]; y[i:i + len(c)] += c
    return y, L


VOICE_AF = 'highpass=f=85,equalizer=f=260:t=q:w=1:g=-2,equalizer=f=3200:t=q:w=1.1:g=3.5,equalizer=f=7500:t=q:w=1.2:g=2,acompressor=threshold=0.09:ratio=3.5:attack=4:release=90:makeup=2'      # the voice is shaped to be heard over the record, never the record


def told_mouths(d):
    import numpy as np
    y, L = told_voice(d); n = int((d['to'] - d['from']) * FPS) + 2; h = 48000 // FPS; e = np.sqrt((np.pad(y, (0, h * n))[:h * n].reshape(-1, h) ** 2).mean(1)); e = np.clip(e / max(1e-6, np.percentile(e[e > .004], 85)), 0, 1); T = {}
    for l in L:
        m = T.setdefault(l['who'], np.zeros((n, 3)))
        for k, (w, a, b) in enumerate(l['words']):
            ph = shapes({'2019': 'twenytee', 'wifi': 'waifai'}.get(w.strip('.,').lower(), w)); tot = sum(q[0] for q in ph); t = l['t'] - d['from'] + a
            if t < -.5: continue
            for q, sh in ph: u = t + (b - a) * q / tot; m[max(0, int(round((t - .04) * FPS))):max(1, int(round((u - .04) * FPS)))] = sh; t = u
    ker = np.array([.2, .6, .2])
    for who, m in T.items():
        for c in range(3): m[:, c] = np.convolve(m[:, c], ker, 'same')
        m[:, 0] *= .25 + .8 * e ** .7; T[who] = [[round(float(min(1, x)), 2) for x in r] for r in m]
    return T


def told_subs(d):
    """A sentence at a time, up exactly while it is said."""
    out = []; _, L = reading(d)
    for l in L:
        g = []
        for w, a, b in l['words']:
            g.append((w, a, b))
            if w[-1] in '.?!': out.append(dict(t0=round(l['t'] + g[0][1] - .06, 3), t1=round(l['t'] + b + .22, 3), text=' '.join(x[0] for x in g))); g = []
    for a, b in zip(out, out[1:]): a['t1'] = min(a['t1'], b['t0'])
    return out


def told(d, song_dir, seed):
    song = json.load(open(os.path.join(song_dir, 'song.json'), encoding='utf-8'))
    return dict(t0=float(d['from']), dur=round(float(d['to'] - d['from']), 3), seed=seed, scale=float(os.environ.get('CQ_BLOX_SCALE') or 1), sets=keyed(d['sets']), cast=d['cast'], shots=keyed(shots(d)), subs=told_subs(d), mouth=told_mouths(d), always=1, open=d.get('open'), credit='♪ %s · @close__quarters' % song['title'])


def told_sound(d, song_dir, tmp):
    """The record as it is, one level from the first second to the last; the voices and the room are laid on top."""
    import numpy as np, wave
    SR = 48000; a, b = float(d['from']), float(d['to']); N = int((b - a) * SR); y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % (d['song_from'] + a), '-t', '%.4f' % (b - a), '-i', os.path.join(song_dir, 'master.ogg'), '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'float32').reshape(-1, 2); y = np.pad(y, ((0, max(0, N - len(y))), (0, 0)))[:N] * 10 ** (d.get('song_db', 0) / 20)
    y[:240] *= np.linspace(0, 1, 240)[:, None]; f = int(.35 * SR); y[-f:] *= np.linspace(1, 0, f)[:, None]; v, _ = told_voice(d); v = v * 10 ** (d.get('voice_db', 0) / 20); v = np.tanh(v / .62) * .62; fx = np.tanh(foley(d, N, SR, a) * d.get('room_gain', 1) / .6) * .6
    # where the sum would go over, the voices and the room give way for a moment; the record never does
    def give(x, room):
        k = np.minimum(1, room / np.maximum(1e-6, np.abs(x).max(1))); h = 96; n = len(k) // h; q = k[:n * h].reshape(-1, h).min(1); q = np.minimum(q, np.minimum(np.roll(q, -1), np.roll(q, 1))); o = q.copy()
        for i in range(1, n): o[i] = min(q[i], o[i - 1] + .035)
        return np.interp(np.arange(len(k)), (np.arange(n) + .5) * h, o)
    vv = v[:, None].repeat(2, 1); gv = give(vv, .93 - np.abs(y).max(1)); v = v * gv; vv = v[:, None].repeat(2, 1); fx = fx * give(fx, .93 - np.abs(y + vv).max(1))[:, None]; m = y + vv + fx; over = np.abs(m).max(); g = .93 / over
    print('song %.1f dB from first to last, voices held back %.1f dB at most, whole mix x%.2f' % (d.get('song_db', 0), 20 * np.log10(gv[np.abs(v) > .02].min()), g))
    p = os.path.join(tmp, 'mix.wav')
    with wave.open(p, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(m * g, -1, 1) * 32000).astype('<i2').tobytes())
    if os.environ.get('CQ_STEMS'): np.savez(os.environ['CQ_STEMS'], song=(y * g).astype('f4'), voice=(v * g).astype('f4'))
    return p


def spec(d, song_dir, seed):
    if d.get('spoken'): return told(d, song_dir, seed)
    song = json.load(open(os.path.join(song_dir, 'song.json'), encoding='utf-8')); W = LY.words(song_dir, float(d['verse'][0]), float(d['verse'][1]) + .3)
    if not W: sys.exit('dialogue: no confirmed words there')
    sp = dict(t0=float(d['from']), dur=round(float(d['to']) - float(d['from']), 3), seed=seed, scale=float(os.environ.get('CQ_BLOX_SCALE') or 1), sets=keyed(d['sets']), cast=d['cast'], shots=keyed(shots(d)), subs=subtitles(d, W), mouth=mouths(d, W, song_dir), credit='♪ %s — %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')))
    for s in sp['shots']:                          # said here, with the shot, instead of a black frame there
        if s['set'] not in sp['sets']: sys.exit('dialogue: no set %r' % s['set'])
        for w in s.get('act') or {}:
            if w not in sp['cast']: sys.exit('dialogue: nobody called %r' % w)
    return sp


# ---- sound: the song, seen from the room. music: {second: how}: 'wall' (no voice, dull, as if from next door), 'full', 'hum' (almost away), 'radio' (no voice, small and thin)
def sound(d, song_dir, tmp):
    if d.get('spoken'): return told_sound(d, song_dir, tmp)
    import numpy as np, sfx, wave
    a, b = float(d['from']), float(d['to']); SR = 48000; N = int((b - a) * SR)
    def read(p, af='anull'):
        y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % a, '-t', '%.3f' % (b - a), '-i', os.path.join(song_dir, p), '-af', af, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'float32').reshape(-1, 2); return np.pad(y, ((0, max(0, N - len(y))), (0, 0)))[:N]
    full = read('master.ogg'); bed = sum(read('stems/%s.ogg' % s) for s in ('Drums', 'Bass', 'Other')); g = float((bed * full).sum() / max(1e-9, (bed * bed).sum())); g = min(max(g, .8), 2.2)      # the stems were made quieter than the record
    dull = sum(read('stems/%s.ogg' % s, 'lowpass=f=520:p=2,highpass=f=45') for s in ('Drums', 'Bass', 'Other')) * g * 1.25; kinds = {'full': full, 'bed': bed * g, 'wall': dull, 'hum': dull * .06}
    if 'radio' in d['music'].values(): kinds['radio'] = sum(read('stems/%s.ogg' % s, 'highpass=f=280:p=2,lowpass=f=2600:p=2,pan=stereo|c0=.5*c0+.5*c1|c1=.5*c0+.5*c1') for s in ('Drums', 'Bass', 'Other')) * g * 1.35      # a small speaker on the kitchen counter
    keys = sorted((float(t), k) for t, k in d['music'].items()); y = np.zeros((N, 2)); r = int(.05 * SR)
    for (t, k), nxt in zip(keys, keys[1:] + [(b, None)]):
        i, j = int((t - a) * SR), int((nxt[0] - a) * SR); env = np.zeros(N); env[max(0, i):j] = 1; env = np.convolve(env, np.ones(r) / r, 'same') if i > 0 or j < N else env; y += kinds[k] * env[:, None]
    y[:240] *= np.linspace(0, 1, 240)[:, None]
    fx = foley(d, N, SR, a); m = np.clip(y * .8 + fx, -1.4, 1.4); p = os.path.join(tmp, 'mix.wav')
    with wave.open(p, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(m * .7, -1, 1) * 32000).astype('<i2').tobytes())
    return sfx.master(p, os.path.join(tmp, 'master.m4a'))


def foley(d, N, SR, a):
    """The room: rain all the time, a fist on a hollow door, latches, a fridge's hum. Drawn with numpy, nothing sampled."""
    import numpy as np
    rng = np.random.default_rng(5); y = np.zeros((N, 2)); env = lambda n, at, dc: np.minimum(1, np.arange(n) / SR / at) * np.exp(-np.arange(n) / SR / dc)
    def low(x, f): return np.fft.irfft(np.fft.rfft(x) / np.sqrt(1 + (np.fft.rfftfreq(len(x), 1 / SR) / f) ** 4), len(x))
    def tone(f, n, dc): return np.sin(2 * np.pi * f * np.arange(n) / SR) * np.exp(-np.arange(n) / SR / dc)
    def make(k):
        s = lambda t: int(t * SR)
        if k == 'pound': n = s(.4); return .8 * tone(88, n, .07) + .5 * tone(141, n, .045) + .25 * tone(233, n, .03) + 1.6 * low(rng.uniform(-1, 1, n), 900) * env(n, .001, .018)
        if k == 'far': return low(make('pound'), 240) * .8
        if k == 'latch': n = s(.2); x = rng.uniform(-1, 1, n) * env(n, .0005, .006); x[s(.06):] += .7 * (rng.uniform(-1, 1, n) * env(n, .0005, .008))[:n - s(.06)]; return low(x, 4200) + .3 * tone(410, n, .02)
        if k == 'seal': n = s(.35); return 1.4 * low(rng.uniform(-1, 1, n), 1500) * env(n, .03, .05) + .5 * tone(70, n, .05)                 # a fridge door letting go
        if k == 'shut': n = s(.4); return tone(64, n, .08) + 1.2 * low(rng.uniform(-1, 1, n), 700) * env(n, .001, .03)
        if k == 'clink': n = s(.7); return .6 * tone(2350, n, .16) + .35 * tone(3710, n, .1) + .2 * tone(5230, n, .06)
        if k == 'slide': n = s(.9); return 1.2 * low(rng.uniform(-1, 1, n), 1100) * np.sin(np.pi * np.arange(n) / n) ** 2 * .5
        if k == 'pour': n = s(.9); q = low(rng.uniform(-1, 1, n), 1800) * np.sin(np.pi * np.arange(n) / n); return q * (1 + .5 * np.sin(2 * np.pi * 17 * np.arange(n) / SR))
        if k == 'claws': n = s(.4); x = np.zeros(n)                                                      # four small nails on a table top
        if k == 'claws':
            for i, q in enumerate((0, .055, .1, .16)): c = tone(1500 + 130 * i, s(.05), .006) + .8 * tone(420, s(.05), .012); x[s(q):s(q) + len(c)] += c * (.8 + .1 * i)
            return x
        if k == 'plate': n = s(.6); return .5 * tone(1710, n, .07) + .4 * tone(2930, n, .05) + .25 * tone(4480, n, .035)
        if k == 'scratch': n = s(.4); return 1.3 * low(rng.uniform(-1, 1, n), 3000) * np.sin(np.pi * np.arange(n) / n) ** 2 * .3
        if k == 'scrape': n = s(.3); x = rng.uniform(-1, 1, n); return (x - low(x, 1800)) * np.sin(np.pi * np.arange(n) / n) ** 1.5 * .35     # a knife over toast
        if k == 'cloth': n = s(.55); return 1.5 * low(rng.uniform(-1, 1, n), 700) * np.sin(np.pi * np.arange(n) / n) ** 2
        if k == 'tok': n = s(.25); return .9 * tone(610, n, .03) + .6 * tone(930, n, .018) + .5 * tone(300, n, .035)                    # a knuckle on a head, and it is hollow
        if k == 'crunch':
            n = s(.28); x = np.zeros(n)
            for q in np.sort(rng.uniform(0, .17, 16)): i = s(q); m = s(.03); x[i:i + m] += rng.uniform(-1, 1, m) * env(m, .0004, .006) * rng.uniform(.4, 1)
            return low(x, 5200) * 1.3
        if k == 'burst': n = s(1.1); x = np.zeros(n); q = make('pound'); x[:len(q)] += 1.6 * q; return x + 1.5 * low(rng.uniform(-1, 1, n), 2600) * env(n, .001, .09) + .9 * tone(52, n, .16)
        if k == 'rush': n = s(1.2); q = np.arange(n) / n; return 2.2 * low(rng.uniform(-1, 1, n), 900) * np.sin(np.pi * q) ** 1.3 * (1 + .4 * np.sin(2 * np.pi * 23 * q))
        if k == 'crash': n = s(.9); return 1.3 * tone(58, n, .12) + 1.7 * low(rng.uniform(-1, 1, n), 1900) * env(n, .001, .07) + .3 * tone(176, n, .08)
        if k == 'spring': n = s(.7); q = np.arange(n) / SR; return .7 * np.sin(2 * np.pi * np.cumsum(190 + 70 * np.sin(2 * np.pi * 15 * q) * np.exp(-q / .2)) / SR) * np.exp(-q / .2)
        if k == 'step': n = s(.14); return .9 * tone(95, n, .025) + .8 * low(rng.uniform(-1, 1, n), 1300) * env(n, .001, .012)
        if k == 'drag': n = s(1.15); q = np.arange(n) / SR; return (1.5 * low(rng.uniform(-1, 1, n), 700) + .22 * np.sign(np.sin(2 * np.pi * (88 + 9 * np.sin(2 * np.pi * 5 * q)) * q))) * np.minimum(1, np.minimum(q / .06, q[::-1] / .1)) * .8
        if k == 'tap': n = s(.3); return low(rng.uniform(-1, 1, n), 3000) * np.sin(np.pi * np.arange(n) / n) ** 2 * .5 + .3 * tone(720, n, .05)
        raise KeyError('no sound called %r' % k)
    for e in d.get('sounds') or []:
        t, k, g = float(e[0]), e[1], float(e[2]) if len(e) > 2 else .5; pan = float(e[3]) if len(e) > 3 else 0; c = make(k) * g; i = int((t - a) * SR)
        if i < 0: c = c[-i:]; i = 0
        c = c[:max(0, N - i)]; y[i:i + len(c), 0] += c * (1 - max(0, pan)); y[i:i + len(c), 1] += c * (1 + min(0, pan))
    for k, (t0, t1, g) in (d.get('room') or {}).items():
        i, j = max(0, int((t0 - a) * SR)), min(N, int((t1 - a) * SR)); n = j - i
        if n <= 0: continue                              # over before this part of the film begins
        e = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / (SR * .04))
        if k == 'rain': x = np.stack([low(rng.uniform(-1, 1, n), 2600) + .5 * low(rng.uniform(-1, 1, n), 400) for _ in range(2)], 1) * .5
        elif k == 'wind': q = np.arange(n) / SR; x = np.stack([low(rng.uniform(-1, 1, n), 420) * (1 + .5 * np.sin(2 * np.pi * .31 * q + p)) for p in (0, 1.1)], 1) * 1.6
        else: q = np.arange(n) / SR; x = (sum(np.sin(2 * np.pi * f * q) * v for f, v in ((60, .5), (120, 1), (180, .3), (240, .4), (361, .12))) * .4)[:, None].repeat(2, 1)
        y[i:j] += x * (g * e)[:, None]
    return y


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); slug = os.path.basename(os.path.normpath(song_dir))
    asked = json.loads(os.environ.get('CQ_KNOBS') or '{}').get('script'); menu = scripts(slug)
    if asked and load(asked)['song'] != slug: sys.exit('dialogue: %s is acted to %s only' % (asked, load(asked)['song']))
    if not asked and not menu: print('dialogue: no film for %s' % slug, file=sys.stderr); sys.exit(3)
    name = asked or K.pick('script', menu, random.Random(seed * 7919 + 77)); K.CHOSEN['script'] = name; d = load(name); d.setdefault('name', name); tmp = tempfile.mkdtemp(prefix='dialogue-')
    if '--sound' in sys.argv: shutil.copy(sound(d, song_dir, tmp), out); shutil.rmtree(tmp); return print('done', out)
    sp = spec(d, song_dir, seed); sj = os.path.join(tmp, 'film.json'); json.dump(sp, open(sj, 'w', encoding='utf-8'), ensure_ascii=False); env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    r = subprocess.run([sys.executable, os.path.join(HERE, 'animkit', 'skills', 'blox', 'build_dialogue.py'), sj], capture_output=True, text=True)
    if r.returncode: sys.exit('dialogue page failed:\n' + r.stdout[-800:] + r.stderr[-1500:])
    page, node = r.stdout.strip().splitlines()[-1], os.path.join(HERE, 'animkit', 'kit', 'shoot.mjs')
    if '--frames' in sys.argv:
        ts = sys.argv[sys.argv.index('--frames') + 1]
        if ts == 'auto': ts = ','.join('%.2f' % ((s['t0'] + s['t1']) / 2 - sp['t0']) for s in sp['shots'])
        r = subprocess.run(['node', node, page, os.path.join(tmp, 'snaps'), '--at', ts], env=env, capture_output=True, text=True); print(r.stdout[-400:], r.stderr[-1500:]); return print('snaps in', os.path.join(tmp, 'snaps'), 'dur', sp['dur'])
    vid = os.path.join(tmp, 'v.mp4'); r = subprocess.run(['node', node, page, vid, '--dur', '%.3f' % sp['dur'], '--pages', os.environ.get('CQ_PAGES', '2')], env=env, stderr=subprocess.PIPE, text=True)
    if r.returncode or not os.path.exists(vid): sys.exit('dialogue film failed:\n' + r.stderr[-2500:])
    audio = sound(d, song_dir, tmp)
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF') or str(d.get('crf', 21)), '-preset', 'medium', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = K.record(); json.dump(dict(rec, plan=dict(t0=sp['t0'], t1=sp['t0'] + sp['dur'], script=name, shots=len(sp['shots']))), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'], '%.1f s' % sp['dur'])


if __name__ == '__main__': main()
