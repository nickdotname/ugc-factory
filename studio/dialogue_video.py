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
    if d.get('led') == 'song': return shouted(d)            # nobody says the verse: its words are in the scene (`words` pieces), only what is spoken is written below
    """One quiet line at a time, a breath of the sentence each; a new line where the script says (`lines:` how many words each)."""
    out, i = [], 0; v1 = float(d['verse'][1])
    if d.get('lines') and sum(d['lines']) != len(W): sys.exit('dialogue: lines count %d words, the verse has %d' % (sum(d['lines']), len(W)))
    cuts = d.get('lines') or [len(c[2]) for c in LY.cards(W, v1, most=9, wide=30)]
    for n in cuts:
        g = W[i:i + n]; i += n; nxt = W[i][1] if i < len(W) else v1 + .5
        out.append(dict(t0=round(g[0][1] - .05, 3), t1=round(min(nxt - .05, g[-1][1] + 1.6), 3), text=' '.join(printed(w[0]) for w in g)))
    return out


def shouted(d):
    """What somebody really says (`shout:`), as one line under the picture while it is heard."""
    return [dict(t0=round(x['at'] + x['words'][0][1] - .05, 3), t1=round(x['at'] + x['words'][-1][1] + 1.0, 3), text=' '.join(w for w, _ in x['words'])) for x in d.get('shout') or []]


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
    a, b = float(d['from']), float(d['to']); n = int((b - a) * FPS) + 2; lv = level(song_dir, a, b); lv = np.pad(lv, (0, max(0, n - len(lv))))[:n]; says = sorted((float(t), who) for t, who in (d.get('says') or {}).items()); T = {who: np.zeros((n, 3)) for who in [w for _, w in says] + [x['who'] for x in d.get('shout') or []]}
    for i, w in enumerate(W):
        who = [x for t, x in says if t <= w[1] + .05][-1:]
        if not who or who[0] == 'nobody': continue
        end = min(W[i + 1][1] if i + 1 < len(W) else w[1] + .55, w[1] + .62); ph = shapes(w[0]); tot = sum(p[0] for p in ph); t = w[1]
        for k, (q, s) in enumerate(ph):
            e = t + (end - w[1]) * q / tot; f0, f1 = int(round((t - a - .045) * FPS)), int(round((e - a - .045) * FPS)); T[who[0]][max(0, f0):max(f0 + 1, f1)] = s; t = e
    for x in d.get('shout') or []:                    # a shout: the same shapes, wide open
        S = x['words']; m = T[x['who']]
        for i, (w, q0) in enumerate(S):
            t = x['at'] + q0; end = x['at'] + (S[i + 1][1] if i + 1 < len(S) else q0 + .62); ph = shapes(w); tot = sum(p[0] for p in ph)
            for q, sh in ph: e = t + (end - x['at'] - q0) * q / tot; f0, f1 = int(round((t - a - .045) * FPS)), int(round((e - a - .045) * FPS)); m[max(0, f0):max(f0 + 1, f1)] = (min(1, sh[0] * 1.25), sh[1], sh[2] * .5); lv[max(0, f0):max(f0 + 1, f1)] = 1; t = e
    ker = np.array([.22, .56, .22])
    for who, m in T.items():
        for c in range(3): m[:, c] = np.convolve(m[:, c], ker, 'same')
        m[:, 0] *= .4 + .6 * lv ** .7; T[who] = [[round(float(x), 2) for x in r] for r in m]
    return T


def spec(d, song_dir, seed):
    song = json.load(open(os.path.join(song_dir, 'song.json'), encoding='utf-8')); W = LY.words(song_dir, float(d['verse'][0]), float(d['verse'][1]) + .3)
    if not W: sys.exit('dialogue: no confirmed words there')
    sp = dict(t0=float(d['from']), dur=round(float(d['to']) - float(d['from']), 3), seed=seed, scale=float(os.environ.get('CQ_BLOX_SCALE') or 1), sets=keyed(d['sets']), cast=d['cast'], shots=keyed(shots(d)), subs=subtitles(d, W), words=[[printed(w[0]), round(float(w[1]), 3)] for w in W], beat=[float(song['beat_times'][0]), 60. / float(song['tempo'])], mouth=mouths(d, W, song_dir), credit='♪ %s — %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')))
    for s in sp['shots']:                          # said here, with the shot, instead of a black frame there
        if s['set'] not in sp['sets']: sys.exit('dialogue: no set %r' % s['set'])
        for w in s.get('act') or {}:
            if w not in sp['cast']: sys.exit('dialogue: nobody called %r' % w)
    return sp


# ---- sound: the song, seen from the room. music: {second: how}: 'wall' (no voice, dull, as if from next door), 'full', 'hum' (almost away), 'radio' (no voice, small and thin)
def sound(d, song_dir, tmp):
    import numpy as np, sfx, wave
    a, b = float(d['from']), float(d['to']); SR = 48000; N = int((b - a) * SR)
    def read(p, af='anull'):
        y = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.3f' % a, '-t', '%.3f' % (b - a), '-i', os.path.join(song_dir, p), '-af', af, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'float32').reshape(-1, 2); return np.pad(y, ((0, max(0, N - len(y))), (0, 0)))[:N]
    full = read('master.ogg'); bed = sum(read('stems/%s.ogg' % s) for s in ('Drums', 'Bass', 'Other')); g = float((bed * full).sum() / max(1e-9, (bed * bed).sum())); g = min(max(g, .8), 2.2)      # the stems were made quieter than the record
    dull = sum(read('stems/%s.ogg' % s, 'lowpass=f=520:p=2,highpass=f=45') for s in ('Drums', 'Bass', 'Other')) * g * 1.25; kinds = {'full': full, 'bed': bed * g, 'wall': dull, 'hum': dull * .06, 'off': dull * 0}
    if 'radio' in d['music'].values(): kinds['radio'] = sum(read('stems/%s.ogg' % s, 'highpass=f=280:p=2,lowpass=f=2600:p=2,pan=stereo|c0=.5*c0+.5*c1|c1=.5*c0+.5*c1') for s in ('Drums', 'Bass', 'Other')) * g * 1.35      # a small speaker on the kitchen counter
    if 'voice' in d['music'].values():            # the singer alone, in somebody's head at night: close, with a dark room behind
        v = read('stems/Vocals.ogg'); gv = float((v * full).sum() / max(1e-9, (v * v).sum())); v = v * min(max(gv, .8), 2.2); n = int(1.6 * SR); rg = np.random.default_rng(3); ir = np.stack([rg.normal(0, 1, n) * np.exp(-np.arange(n) / SR / .42) for _ in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); L = N + n; w = np.stack([np.fft.irfft(np.fft.rfft(v[:, c], L) * np.fft.rfft(ir[:, c], L), L)[:N] for c in (0, 1)], 1); kinds['voice'] = v * .78 + w * .24
    keys = sorted((float(t), k) for t, k in d['music'].items()); y = np.zeros((N, 2)); r = int(.05 * SR)
    for (t, k), nxt in zip(keys, keys[1:] + [(b, None)]):
        i, j = int((t - a) * SR), int((nxt[0] - a) * SR); env = np.zeros(N); env[max(0, i):j] = 1; env = np.convolve(env, np.ones(r) / r, 'same') if i > 0 or j < N else env; y += kinds[k] * env[:, None]
    y[:240] *= np.linspace(0, 1, 240)[:, None]
    fx = foley(d, N, SR, a)
    for x in d.get('shout') or []:
        q = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(HERE, 'dialogue', 'reads', x['file']), '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, 'float32') * x.get('gain', 1.); i = int((x['at'] - a) * SR); q = q[:max(0, N - i)]; e = np.zeros(N); e[i:i + len(q)] = q; j = int((x['floor'] - a) * SR) if x.get('floor') else N      # from `floor` on we are upstairs and hear it through the floor
        low = np.fft.irfft(np.fft.rfft(e) / np.sqrt(1 + (np.fft.rfftfreq(N, 1 / SR) / 900) ** 4), N); k = np.clip((np.arange(N) - j) / (.02 * SR), 0, 1); e = e * (1 - k) + low * 1.1 * k; room = np.zeros(N)
        for dl, gn in ((.019, .22), (.031, .17), (.047, .12), (.068, .08)): o = int(dl * SR); room[o:] += e[:-o] * gn
        duck = np.zeros(N); duck[max(0, i - 1500):i + len(q)] = 1; r2 = int(.08 * SR); y *= 1 - .45 * np.convolve(duck, np.ones(r2) / r2, 'same')[:, None]; fx += (e + room)[:, None]
    m = np.clip(y * .8 + fx, -1.4, 1.4); p = os.path.join(tmp, 'mix.wav')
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
        if k == 'thump': n = s(.35); return .9 * tone(74, n, .08) + .5 * tone(127, n, .05) + 2.2 * low(rng.uniform(-1, 1, n), 1300) * env(n, .001, .012) + .35 * tone(520, n, .012)            # a broom on a ceiling, from below
        if k == 'knock': n = s(.25); return .55 * tone(196, n, .045) + .4 * tone(330, n, .03) + 1.1 * low(rng.uniform(-1, 1, n), 1500) * env(n, .001, .008)                                 # the same broom, asking
        if k == 'stomp': n = s(.4); return 1.1 * tone(62, n, .09) + .55 * tone(104, n, .06) + 1.3 * low(rng.uniform(-1, 1, n), 600) * env(n, .001, .02)
        if k == 'lift': n = s(.32); q = np.arange(n) / n; x = rng.uniform(-1, 1, n); x = x - low(x, 700); return low(x, 5000) * np.sin(np.pi * q) ** .7 * (1 + .8 * np.sin(2 * np.pi * (30 * q + 60 * q * q))) * .8      # a needle leaving a record in a hurry
        if k == 'needle': n = s(.3); x = low(rng.uniform(-1, 1, n), 3500) * env(n, .001, .012) + .7 * tone(95, n, .035); x[s(.09):s(.09) + 40] += .5; x[s(.17):s(.17) + 30] -= .4; return x
        if k == 'tick': n = s(.06); return .5 * tone(2600, n, .004) + .4 * tone(1450, n, .007)
        if k == 'click': n = s(.09); x = .6 * rng.uniform(-1, 1, n) * env(n, .0004, .003); x[s(.035):] += .5 * (rng.uniform(-1, 1, n) * env(n, .0004, .004))[:n - s(.035)]; return low(x, 6000)
        if k == 'whoosh': n = s(.5); q = np.arange(n) / n; x = rng.uniform(-1, 1, n); return (low(x, 1600) - low(x, 250)) * np.sin(np.pi * q) ** 2 * (1 + .6 * np.sin(2 * np.pi * 9 * q)) * 1.5
        if k == 'crash':
            n = s(.8); x = 1.6 * low(rng.uniform(-1, 1, n), 2400) * env(n, .001, .03) + .5 * tone(130, n, .05)
            for q in np.sort(rng.uniform(.02, .45, 14)): i = s(q); m = s(.12); x[i:i + m] += tone(rng.uniform(900, 2900), m, .018) * rng.uniform(.1, .4)
            return x
        if k == 'glass': n = s(.25); return .5 * tone(1850, n, .03) + .3 * tone(3020, n, .02) + .3 * tone(410, n, .015)
        raise KeyError('no sound called %r' % k)
    for e in d.get('sounds') or []:
        t, k, g = float(e[0]), e[1], float(e[2]) if len(e) > 2 else .5; pan = float(e[3]) if len(e) > 3 else 0; c = make(k) * g; i = int((t - a) * SR)
        if i < 0: c = c[-i:]; i = 0
        c = c[:max(0, N - i)]; y[i:i + len(c), 0] += c * (1 - max(0, pan)); y[i:i + len(c), 1] += c * (1 + min(0, pan))
    for k, (t0, t1, g) in (d.get('room') or {}).items():
        i, j = max(0, int((t0 - a) * SR)), min(N, int((t1 - a) * SR)); n = j - i; e = np.minimum(1, np.minimum(np.arange(n), np.arange(n)[::-1]) / (SR * .04))
        if k == 'rain': x = np.stack([low(rng.uniform(-1, 1, n), 2600) + .5 * low(rng.uniform(-1, 1, n), 400) for _ in range(2)], 1) * .5
        elif k == 'crackle': q = rng.uniform(0, 1, n); x = low(np.where(q > .99985, rng.uniform(-1, 1, n) * 6, 0) + .012 * rng.uniform(-1, 1, n), 5000)[:, None].repeat(2, 1)
        elif k == 'wind': q = np.arange(n) / SR; x = np.stack([low(rng.uniform(-1, 1, n), 420) * (1 + .5 * np.sin(2 * np.pi * .31 * q + p)) for p in (0, 1.1)], 1) * 1.6
        else: q = np.arange(n) / SR; x = (sum(np.sin(2 * np.pi * f * q) * v for f, v in ((60, .5), (120, 1), (180, .3), (240, .4), (361, .12))) * .4)[:, None].repeat(2, 1)
        y[i:j] += x * (g * e)[:, None]
    return y


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); slug = os.path.basename(os.path.normpath(song_dir))
    asked = json.loads(os.environ.get('CQ_KNOBS') or '{}').get('script'); menu = scripts(slug)
    if asked and load(asked)['song'] != slug: sys.exit('dialogue: %s is acted to %s only' % (asked, load(asked)['song']))
    if not asked and not menu: print('dialogue: no film for %s' % slug, file=sys.stderr); sys.exit(3)
    name = asked or K.pick('script', menu, random.Random(seed * 7919 + 77)); K.CHOSEN['script'] = name; d = load(name); tmp = tempfile.mkdtemp(prefix='dialogue-')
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
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', audio, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '21'), '-preset', 'medium', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('mux failed: ' + r.stderr[-800:])
    rec = K.record(); json.dump(dict(rec, plan=dict(t0=sp['t0'], t1=sp['t0'] + sp['dur'], script=name, shots=len(sp['shots']))), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, rec['knobs'], '%.1f s' % sp['dur'])


if __name__ == '__main__': main()
