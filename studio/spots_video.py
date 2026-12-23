#!/usr/bin/env python3
"""sonic.dancer, style `spots`: one unbroken camera flight through a place while one song plays, heard from wherever the
camera is (2026-12-22).

    python studio/spots_video.py SONG_DIR SEED OUT.mp4                     (CQ_WINDOW="t0,t1")
    python studio/spots_video.py SONG_DIR SEED SHEET.png --frames 0,200,400
    CQ_KNOBS='{"place":"queue"}' forces the place."""
import functools, hashlib, json, math, os, random, shutil, subprocess, sys, tempfile, time
import numpy as np, cv2, soundfile
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(HERE, 'mathviz'), os.path.join(HERE, 'spots')]
import knobs as K, pagetake as PT, beat as B
import scenes, rays
print = functools.partial(print, flush=True)
KIT = os.path.join(HERE, 'animkit', 'skills', 'spots'); FPS = 30
curve = lambda k, u: np.interp(u, [p[0] for p in k], [p[1] for p in k])
ease = lambda x: x * x * (3 - 2 * x)


def node_set(place, work):
    """The set's triangles, from its own .js in Node."""
    d = os.path.join(work, 'node'); os.makedirs(d, exist_ok=True); [shutil.copy(os.path.join(KIT, f), d) for f in ('geo.js', 'people.js', 'bake.mjs', place['js'])]; os.path.lexists(d + '/node_modules') or os.symlink(os.path.realpath(os.path.join(HERE, 'animkit', 'kit', 'node_modules')), d + '/node_modules'); open(d + '/package.json', 'w').write('{"type":"module"}'); open(d + '/s.json', 'w').write('{}')
    r = subprocess.run(['node', '--preserve-symlinks', 'bake.mjs', './' + place['js'], 's.json', '.'], cwd=d, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-1500:]; print('set:', r.stdout.strip())
    g = {n: np.fromfile(d + '/' + n, t) for n, t in (('I', np.int32), ('P', np.float32), ('N', np.float32), ('C', np.float32), ('K', np.float32), ('E', np.float32))}; return {'I': g['I'].reshape(-1, 3), 'K': g['K'], 'E': g['E'].reshape(-1, 14), **{k: g[k].reshape(-1, 3) for k in 'PNC'}}


def light(place, work, quick=False):
    """Files for the page: the set and how much of each lamp group reaches every corner of it (8 bits, square root), and each group's scale."""
    key = hashlib.sha1(b''.join(open(os.path.join(KIT, f), 'rb').read() for f in ('geo.js', place['js'])).split(b'// ====')[0] + (b'q' if quick else b'')).hexdigest(); npz = os.path.join(work, 'light-%s.json' % key[:10]); js = {'people.js': KIT + '/people.js', 'geo.js': KIT + '/geo.js', 'set.js': os.path.join(KIT, place['js']), 'anton.ttf': REPO + '/fonts/Anton-Regular.ttf', 'marker.ttf': REPO + '/fonts/PermanentMarker-Regular.ttf'}
    if os.path.exists(npz): return dict({n: os.path.join(work, n) for n in 'PNCKIL'}, **js), json.load(open(npz))          # the same set was lit in this folder already
    t0 = time.time(); g = node_set(place, work); lamp = g['K'] >= 16; I = g['I']; solid = ~lamp[I[:, 0]]; L = rays.bake(g['P'], g['N'], g['C'], I[solid], g['E'], place['groups'], *((6, 36, 2) if quick else (16, 144, 3)))
    sc = [float(max(1e-4, np.percentile(L[:, k][~lamp], 99.7))) for k in range(place['groups'])]; out = np.zeros((place['groups'], len(L), 4), np.uint8)
    for k in range(place['groups']): out[k, :, :3] = np.round(np.sqrt(np.clip(L[:, k] / sc[k], 0, 1)) * 255)
    f = {}; [(np.asarray(a).tofile(os.path.join(work, n)), f.__setitem__(n, os.path.join(work, n))) for n, a in (('P', g['P']), ('N', g['N']), ('C', g['C']), ('K', g['K']), ('I', I.astype(np.uint32)), ('L', out))]
    [os.remove(os.path.join(work, x)) for x in os.listdir(work) if x.startswith("light-")]; json.dump(sc, open(npz, 'w')); print('light: %.0f s' % (time.time() - t0)); f.update(js); return f, sc


class Run:
    def __init__(self, song_dir, seed):
        r = random.Random(seed * 7919 + 409); self.name = K.pick('place', list(scenes.PLACES), r); self.P = scenes.PLACES[self.name]; self.dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed; s = self.song = PT.song_of(song_dir)
        t = PT.window_start(45.0); spb = 60 / float(s['tempo']); nb = 4 * max(4, round(22.4 / spb / 4)); self.nb = nb; end = soundfile.info(PT.master_of(song_dir)).duration; b0 = max(0, min(int(math.ceil(B.beat_of_time(s, t) / 4 - 1e-6) * 4), math.floor((B.beat_of_time(s, end - .3) - nb) / 4) * 4)); self.b0 = b0; self.t0 = B.time_of_beat(s, b0); self.dur = B.time_of_beat(s, b0 + nb) - self.t0; self.n = int(round(self.dur * FPS)); self.snap()

    def snap(self):
        """The moments that must land on a beat: each spot's words and the question go to the nearest downbeat (or half bar)."""
        P, nb = self.P, self.nb; T = lambda b: (B.time_of_beat(self.song, self.b0 + b) - self.t0) / self.dur; src = [u for u in P['at'][1:]]; dst = []
        for u in src: b = min(range(0, nb, 2 if u > .8 else 4), key=lambda q: abs(T(q) - u)); dst.append(T(b))
        a, b = [0] + src + [1], [0] + dst + [1]; w = lambda u: float(np.interp(u, a, b)); self.warp = w; self.at = [0] + dst; self.keys = [(w(k[0]),) + k[1:] for k in P['keys']]; self.cam = scenes.flight(self.keys, self.dur)
        self.u = np.linspace(0, 1, len(self.cam)); self.door = ease(np.clip(curve([(w(a_), v) for a_, v in P['door']], self.u), 0, 1)) if 'door' in P else np.ones(len(self.u)); i = np.flatnonzero(self.door > .5); self.shut = float(i[-1] / FPS) if len(i) else self.dur; self.ear = self.cam.copy()
        if 'ear' in P: lo, hi = P['ear']; q = self.cam[:, 3:6] - self.cam[:, :3]; self.ear[:, 1] = np.maximum(self.ear[:, 1], lo + .1); self.ear[:, 2] = np.minimum(self.ear[:, 2], hi); self.ear[:, 3:6] = self.ear[:, :3] + q               # the lens looks in from outside the cut wall; the ear stands in the room
        self.rays = 1200 if os.environ.get('CQ_QUICK') else 3000

    def music(self):
        a = B.load(self.slug, self.t0, self.t0 + self.dur + .1); n = len(self.cam); fit = lambda v: np.interp(np.arange(n), np.arange(len(v)), v); soft = lambda v, k=3: np.convolve(np.pad(v, k, 'edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid')
        h = a['hit_times']; env = lambda ts, d: np.max([np.where(self.ts >= t - .012, np.exp(-d * np.maximum(0, self.ts - t)), 0) * min(1, .45 + .55 * s) for t, s in ts] or [np.zeros(n)], 0); self.ts = np.arange(n) / FPS
        kicks = [(t, s) for t, k, s in h if k == 'kick']; sn = [(t, s) for t, k, s in h if k == 'snare']; hats = [(t, s) for t, k, s in h]; keep = []
        for t, s in kicks: keep.append((round(t, 3), round(min(1, s), 2))) if not keep or t - keep[-1][0] > .24 else None                                    # the ripples in the tubes: no two closer than a quarter second
        lev = soft(a['drums'] * .4 + a['bass'] * .3 + a['other'] * .15 + a['vocals'] * .15, 6); beat = np.array([B.beat_of_time(self.song, self.t0 + t) - self.b0 for t in self.ts]); T = [t for t, _ in hats]
        strike = lambda q: env([(t, s) for i, (t, s) in enumerate(hats) if i % 2 == q], 9)
        fr = dict(kick=env(kicks, 7), snare=env(sn, 7), hat=env(hats, 14), crash=env([(t, s) for t, s in kicks if any(abs(t - (B.time_of_beat(self.song, self.b0 + b) - self.t0)) < .06 for b in range(0, self.nb, 8))], 1.6), bass=fit(soft(a['bass'])), vox=fit(soft(a['vocals'])), level=np.clip(fit(lev), 0, 1), beat=beat, drop=np.ones(n), door=self.door, bowl=.5 + .5 * np.sin(beat * np.pi / 16), drL=1 - strike(0), drR=1 - strike(1), expo=np.interp(self.u, [k[0] for k in self.P['expo']], [k[1] for k in self.P['expo']]))
        if 'gone' in self.P:                                              # the neighbours leave while nobody is looking: two of them once their floors are out of the picture, the kitchen last (down the basement stairs)
            y = self.cam[:, 1]; low = np.flatnonzero(y < self.P['gone'][0]); fr['gone'] = np.zeros(n); fr['gone'][low[0]:] = 1; i = np.flatnonzero(y < self.P['gone'][1])[0]; fr['come'] = np.clip((np.arange(n) - i) / (FPS * 2.4), 0, 1)
        fr['bang'] = fr['snare']; self.kicks = keep; self.hit_times = h; return fr

    def spec(self, sc):
        P = self.P; fr = {k: [round(float(x), 4) for x in v] for k, v in self.music().items()}; c = self.cam; d = c[:, 3:6] - c[:, :3]; turn = np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(1), -1, 1))) / c[1:, 6]; go = np.linalg.norm(np.diff(c[:, :3], axis=0), axis=1) / 4.5; px = (turn + go) * 960; fr['sub'] = [int(v) for v in np.clip(np.ceil(np.append(px, px[-1]) / 11), 7, 10)]; fr['cam'] = [[round(float(x), 4) for x in r] for r in self.cam]; e = self.at[1:] ; T = [0] + [x * self.dur for x in e]
        return dict(seed=self.seed, dur=self.dur, title=self.song['title'], artist=self.song.get('artist', 'Close Quarters'), note=P.get('note', 'sound simulated from this room\u2019s walls'), spots=[dict(n=q[0], name=q[1], line=q[2], short=q[3], a=T[i], b=(self.warp(P['until'][i]) * self.dur if P.get('until', [None] * 3)[i] else T[i + 1])) for i, q in enumerate(P['spots'])], ask=T[-1], beat=60 / float(self.song['tempo']),
                    frames=fr, kicks=self.kicks, scale=sc, sub=int(os.environ.get('CQ_SUB', 3)), **{k: P[k] for k in ('groups', 'doorz', 'doorg', 'fogk', 'fogz', 'lampgain', 'bloom', 'people', 'near', 'palette', 'shine', 'sky', 'block') if k in P})


def shoot(tmp, frames, png):
    """The page's frames through the machine's Chrome (animkit/skills/spots/shoot.mjs); their paths in order."""
    rr = subprocess.run(['node', os.path.join(KIT, 'shoot.mjs'), tmp, frames, '1' if png else '0'], env=PT.chrome_env(), stdin=subprocess.DEVNULL); fs = sorted(os.path.join(tmp, 'shots', x) for x in os.listdir(tmp + '/shots'))
    if rr.returncode or not fs: sys.exit('spots: the picture failed')
    return fs


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); R = Run(song_dir, seed); keep = os.environ.get('CQ_SPOTS_WORK'); tmp = keep or tempfile.mkdtemp(prefix='spots-'); os.makedirs(tmp, exist_ok=True); t0 = time.time()
    if '--sound' in sys.argv: sound(R, out); return
    f, sc = light(R.P, tmp, bool(os.environ.get('CQ_QUICK'))); kit = os.path.join(HERE, 'animkit', 'kit'); f['spec.json'] = tmp + '/spec.json'
    with open(tmp + '/spec.json', 'w') as h: json.dump(R.spec(sc), h)
    with open(tmp + '/v.json', 'w') as h: json.dump(dict(files=f, n=R.n, kit=kit, page=os.path.join(KIT, 'spots.html')), h)
    if '--frames' in sys.argv:
        fr = sys.argv[sys.argv.index('--frames') + 1]; fr = [min(R.n - 1, int(float(x[:-1]) * R.n) if x.endswith('u') else int(x)) for x in fr.split(',')]; fs = shoot(tmp, ','.join(map(str, fr)), True); ims = [cv2.resize(cv2.imread(x), (540, 960), interpolation=cv2.INTER_AREA) for x in fs]; w = min(int(os.environ.get('CQ_COLS', 8)), len(ims)); ims += [ims[0] * 0] * (-len(ims) % w); cv2.imwrite(out, np.vstack([np.hstack(ims[i:i + w]) for i in range(0, len(ims), w)])); print('sheet', out, '%.1f s' % R.dur, K.record()['knobs']); keep or shutil.rmtree(tmp, ignore_errors=True); return
    wav = tmp + '/a.wav'; done = wav + '.json'
    if os.environ.get('CQ_STOP') and os.path.exists(done): m = json.load(open(done))
    else: m = sound(R, wav); json.dump(m, open(done, 'w'))
    t1 = time.time(); n = len(shoot(tmp, 'all', False))
    if os.environ.get('CQ_STOP') and n < R.n: print('%d of %d frames; run again to go on' % (n, R.n)); return
    assert n == R.n, 'spots: %d of %d frames' % (n, R.n); print('picture: %.0f s' % (time.time() - t1))
    q = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', tmp + '/shots/%05d.jpg', '-i', wav, '-map', '0:v', '-map', '1:a', '-vf', 'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-preset', 'medium', '-maxrate', '14M', '-bufsize', '28M', '-c:a', 'aac', '-b:a', '256k', '-t', '%.4f' % (R.n / FPS), '-movflags', '+faststart', out], capture_output=True, text=True); assert q.returncode == 0, q.stderr[-800:]
    with open(out[:-4] + '.json', 'w') as h: json.dump(dict(K.record(), plan=dict(t0=round(R.t0, 3), t1=round(R.t0 + R.dur, 3), place=R.name, spots=[round(float(x), 3) for x in R.at], sound=m)), h)
    keep or shutil.rmtree(tmp, ignore_errors=True); print('done', out, K.record()['knobs'], '%.1f s, made in %.0f s' % (R.dur, time.time() - t0))


def sound(R, wav):
    import mix, soundfile as sf
    t0 = time.time(); R.music(); y, m, _tr = mix.render(R); sf.write(wav, y, mix.SR, subtype='PCM_24'); print('sound: %.0f s,' % (time.time() - t0), m); return m


if __name__ == '__main__': main()
