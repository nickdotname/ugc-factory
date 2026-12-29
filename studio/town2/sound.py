"""Times, sound, captions and the join of the town2 films (sun, harbour).
    python studio/town2/sound.py plan sun                 the read voices (studio/voices/bank) -> sun.json: when who speaks, the song's place, mouths, pieces
    python studio/town2/sound.py join sun PIECES out.mp4  the pieces, the captions, the voices and small noises, and the record as it is, at full level"""
import glob, json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [os.path.join(HERE, '..', 'lesson'), os.path.join(HERE, '..')]
import numpy as np
from score_base import Mix, load, filt, whoosh, thud, pop, noise, t_, env, birds, wicker, drip, SR
import blox_music, story, voice
FPS = 30
# gap before each line (seconds; the song stands between 'before' and 'after'), the captions of each line, how long the film runs on after its last word
F = {'sun': dict(name='sun', gaps=[.10, .22, .30, .28, .30, .42], split=3, tail=1.45, drop=.12,
                 caps=[["THE *SUN*|ISN'T AUTOMATIC", 'SOMEBODY HAS|TO *PULL IT UP*'], ['WHOSE *TURN*|IS IT?'], ['*BLUE.*'], ['CAN I *LET GO* NOW?'], ['NO. YOU HAVE|TO *HOLD* IT'], ['HOLD IT?']], at=[330, 330, 330, 1400, 1400, 1400]),
     'harbour': dict(name='harbour', gaps=[.10, .28, .30, .55, .40, .55, .55], split=5, tail=.75, drop=0, loud={3: -19., 6: -19.},
                     caps=[["WHOEVER'S *LOUDEST*|PICKS THE WEATHER"], ['*SUNNY!*'], ["IT'S BEEN SUMMER|FOR *NINE YEARS*"], ['*snow?*'], ['*LOUDER.*'], ['ENCORE?'], ['*summer?*']], at=[330] * 7)}
film = {'sun': 'sun', 'harbour': 'weather'}


def plan(n):
    s = F[n]; q = story.pack(film[n]); lines = [(v, x) for _w, v, x in story.SAY[film[n]]]; slug, a, b = story.SONG[film[n]]; d = tempfile.mkdtemp(); C = voice.clips(q, lines, d); t = 0; say = []
    for i, (w, _v, x) in enumerate(story.SAY[film[n]]):
        if i == s['split']: D0 = round(t + .06, 3); t = D0 + b - a
        t += s['gaps'][i]; W = C[i][2]; L = W[-1][2] + .06; say.append(dict(who=w, at=round(t, 3), dur=round(L, 3), text=x, words=[[p, round(t + u, 3), round(t + v, 3)] for p, u, v in W])); t += L
    drop = round(t + s['drop'], 3); N = int(round((t + s['tail']) * FPS)); m = {}; k = SR // 60
    def follow(x): e = np.array([np.sqrt((x[i:i + k] ** 2).mean()) for i in range(0, len(x) - k, k)]); return np.convolve(e / max(1e-6, np.percentile(e, 92)), [.25, .5, .25], 'same').clip(0, 1) ** .8
    for w in {x['who'] for x in say}: m[w] = np.zeros(N * 2 + 10)
    for i, x in enumerate(say): e = follow(load(C[i][0], 1)[:int((x['dur'] + .1) * SR), 0]); j = int(x['at'] * 60); e = e[:max(0, len(m[x['who']]) - j)]; m[x['who']][j:j + len(e)] = e
    v = filt(load(os.path.join(REPO, 'studio/songs', slug, 'stems', 'Vocals.ogg'), 1)[int(a * SR):int(b * SR), 0], 180, 3500); m['sing'] = np.r_[np.zeros(int(round(D0 * 60))), follow(v)]
    if n == 'harbour': y = filt(load(os.path.join(REPO, 'studio/songs', slug, 'master.ogg'), 1)[int(a * SR):int(b * SR), 0], None, 140); m['low'] = np.r_[np.zeros(int(round(D0 * 60))), follow(y)]; N += N % 2
    P = 40; up = lambda x: 2 * int(np.ceil(x * FPS / 2 - 1e-6)); edges = [0, N] if n == 'sun' else [0, up(D0), up(D0 + 32.12 - a), N]; e = []
    for u, w in zip(edges, edges[1:]): k = max(1, round((w - u) / P)); e += [2 * round((u + (w - u) * i / k) / 2) if n != 'sun' else round(u + (w - u) * i / k) for i in range(k)]
    e.append(N)
    J = dict(song=[slug, a, b], song_at=[D0, round(D0 + b - a, 3)], say=say, drop=drop, frames=N, pieces=list(zip(e, e[1:])), mouth={w: [round(float(x), 2) for x in y] for w, y in m.items()}); json.dump(J, open(os.path.join(HERE, n + '.json'), 'w'))
    print(n, '%.1f s' % (N / FPS), 'talk %.2f, song %.2f-%.2f, drop %.2f' % (D0, *J['song_at'], drop), len(J['pieces']), 'pieces'); [print('  %5.2f %s: %s' % (x['at'], x['who'], x['text'])) for x in say]


def noises(n, J, m):
    D0, D1 = J['song_at']; dr = J['drop']; say = J['say']; N = J['frames'] / FPS
    if n == 'harbour':
        hum = lambda d: (np.sin(2 * np.pi * 100 * t_(d)) + .4 * np.sin(2 * np.pi * 200 * t_(d))) * .010 + filt(noise(d), 200, 1200) * .008; m.add(hum(D0 - .02), 0); m.add(drip(500), .02, .5); m.add(wicker(), say[3]['at'] - .28, .5, .4); m.add(filt(noise(N - D1), 300, 2500) * .02 * np.minimum(1, t_(N - D1) / .2), D1); m.add(wicker(), say[5]['at'] - .10, .6); m.add(thud(150, .2), say[1]['at'] - .10, .5)
    if n == 'sun':                                                                # crickets and a clock before dawn; birds while he holds it; a rope, a thud, the clock again
        def night(a, b):
            x = np.zeros(int((b - a) * SR))
            for i in range(int((b - a) / .42) + 1):
                for k in range(3): z = np.sin(2 * np.pi * 4300 * t_(.03)) * np.sin(np.pi * t_(.03) / .03) * .035; s = int((.42 * i + .045 * k) * SR); x[s:s + len(z)] += z[:max(0, len(x) - s)]
            m.add(x, a, 1., .5)
            for i in range(int((b - a) / .5) + 1):
                if a + .5 * i < b - .06: m.add(filt(noise(.05), 1800 if i % 2 else 2500, 6000) * env(t_(.05), .001, .008) * .55, a + .5 * i, 1., -.3)
        night(0, D0 - .02); night(dr + .75, N); m.add(birds(dr - D1 + .1), D1, 1.); creak = lambda d: filt(np.sign(np.sin(2 * np.pi * np.cumsum(70 + 25 * np.sin(9 * t_(d))) / SR)) * .3, 500, 2600) * np.sin(np.pi * t_(d) / d) * .28
        m.add(creak(.5), D1 + .1, 1., .4); m.add(creak(.45), say[4]['at'] - .28, 1., .4); m.add(whoosh(.45, 1400, 300), dr + .02, 1.2); m.add(thud(62, .5), dr + .44, 1.35); m.add(thud(110, .25), dr + .44, .6); m.add(pop(300, .5, .10), dr + .20, .4)


def track(n, J):
    N = J['frames'] / FPS; slug, a, b = J['song']; D0, D1 = J['song_at']; x = load(os.path.join(REPO, 'studio/songs', slug, 'master.ogg'))[int(round(a * SR)):int(round(b * SR))].astype('f8').copy(); k = int(.004 * SR); x[:k] *= np.linspace(0, 1, k)[:, None]; k = int(.03 * SR); x[-k:] *= np.linspace(1, 0, k)[:, None]
    C = voice.clips(story.pack(film[n]), [(v, q) for _w, v, q in story.SAY[film[n]]], tempfile.mkdtemp()); m = Mix(N)
    for i, s in enumerate(J['say']): w = load(C[i][0], 2)[:int((s['dur'] + .16) * SR)].copy(); k = int(.03 * SR); w[-k:] *= np.linspace(1, 0, k)[:, None]; m.add(blox_music.level(w.astype('f4'), F[n].get('loud', {}).get(i, -15.)), s['at'])
    noises(n, J, m); y = m.y[:int(N * SR)]; i, j = int(round(D0 * SR)), int(round(D0 * SR)) + len(x); y[i:j] = 0; f = int(.01 * SR); y[i - f:i] *= np.linspace(1, 0, f)[:, None]; y = np.clip(y, -.95, .95); y[i:j] = x; print('peaks: talk %.2f, song %.2f' % (np.abs(np.r_[y[:i], y[j:]]).max(), np.abs(x).max())); return np.clip(y, -1, 1)


def captions(n, J):
    """[(from, to, picture)]: what is said, in the place the stills had their words."""
    from PIL import Image, ImageDraw, ImageFont
    out = []; FT = os.path.join(REPO, 'fonts', 'TitanOne-Regular.ttf')
    for i, s in enumerate(J['say']):
        at = 0; C = F[n]['caps'][i]; W = s['words']; T = []
        for c in C: k = len(c.replace('|', ' ').split()); T.append((W[at][1], c)); at += k
        for j, (t0, c) in enumerate(T):
            t1 = T[j + 1][0] if j + 1 < len(T) else min(W[-1][2] + .30, J['say'][i + 1]['at'] - .02 if i + 1 < len(J['say']) else 1e9, J['song_at'][0] if s['at'] < J['song_at'][0] else J['drop'] + .1); im = Image.new('RGBA', (1080, 1920)); d = ImageDraw.Draw(im); y = F[n]['at'][i]
            for row in c.split('|'):
                z = 150 if len(row) < 8 else 104
                while d.textlength(row.replace('*', ''), font=ImageFont.truetype(FT, z)) > 900: z -= 2
                f = ImageFont.truetype(FT, z); x = (1080 - d.textlength(row.replace('*', ''), font=f)) / 2; st = max(6, z // 11)
                for dy, lay in ((6, 0), (0, 1)):
                    u, hot = x, False
                    for part in row.split('*'): d.text((u, y + dy), part, font=f, fill='#1B1022' if not lay else '#FFD633' if hot else '#FFFFFF', stroke_width=st, stroke_fill='#1B1022'); u += d.textlength(part, font=f); hot = not hot
                y += int(z * 1.2)
            out.append((0. if i == 0 and j == 0 else t0 - .04, t1, im))
    return out


def join(n, pieces, out):
    import soundfile as sf
    J = json.load(open(os.path.join(HERE, n + '.json'))); fs = sorted(glob.glob(os.path.join(pieces, n + '_*.mkv'))); want = ['%s_%04d.mkv' % (n, a) for a, _ in J['pieces']]; assert [os.path.basename(x) for x in fs] == want, set(want) - {os.path.basename(x) for x in fs}; d = tempfile.mkdtemp(); sf.write(d + '/a.wav', track(n, J), SR)
    HOLD = 2 if n == 'harbour' else 1; CP = captions(n, J); by = np.array; W, H = 1080, 1920; o = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', d + '/a.wav', '-map', '0:v', '-map', '1:a', '-vf', 'scale=out_color_matrix=bt709:out_range=tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:v', 'libx264', '-crf', '14', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-t', '%.4f' % (J['frames'] / FPS), '-movflags', '+faststart', out], stdin=subprocess.PIPE); i = 0; CA = [(a, b, np.asarray(im).astype('f4')) for a, b, im in CP]
    for f in fs:
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
        while True:
            raw = p.stdout.read(W * H * 3)
            if len(raw) < W * H * 3: break
            for _ in range(HOLD):
                b, t = raw, i / FPS
                for a, e, im in CA:
                    if a <= t < e: x = np.frombuffer(b, 'u1').reshape(H, W, 3).astype('f4'); k = min(1, .4 + (t - a) / .1) if a > 0 else 1; al = im[..., 3:] / 255 * k; b = (x * (1 - al) + im[..., :3] * al + .5).astype('u1').tobytes(); break
                o.stdin.write(b); i += 1
    o.stdin.close(); assert o.wait() == 0; assert i == J['frames'], (i, J['frames']); print('%s: %d frames, %.1f MB' % (out, i, os.path.getsize(out) / 1e6))


if __name__ == '__main__': plan(sys.argv[2]) if sys.argv[1] == 'plan' else join(*sys.argv[2:5])
