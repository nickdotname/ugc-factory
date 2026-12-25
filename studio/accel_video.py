#!/usr/bin/env python3
"""sonic.dancer, style `accel` (2026-12-24): a beat that never stops speeding up, and a handcar that has to keep up with it.

    python studio/accel_video.py SONG_DIR SEED OUT.mp4 [--frames auto | 20,150 | 2.5s] [--sound x.wav] [--report]
    CQ_KNOBS='{"route": "coast"}'  forces knobs;  CQ_CROWD_DRAFT=1 the repo's 22 kHz stems;  CQ_TRICKS_SMALL=1 draws at 40%

The sound is a Risset rhythm (tricks/risset.py): the song's own drums, bass and chords in copies an octave of tempo apart, all speeding up, faded in slow
and out fast. After 20 s it is exactly where it began, so the video has no end. The two pump one stroke a beat of the copy you follow, one thing passes them on every
beat, and every two seconds, on a beat, they are somewhere else. The joke for the second time round: a tortoise walks beside them all the way, at a walk, and keeps up.
Two true lines at the end say it: it is no faster than when it started.
Exits 3 when the song has no steady bar of drums with bass over it, or without full-quality stems."""
import json, math, os, random, subprocess, sys, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'tricks')]
import knobs as K, risset as R, tricks_page as TP
W, H, FPS = 1080, 1920, 30
ROUTES = {'grand': ['meadow', 'sea', 'pines', 'mesa', 'shroom', 'clouds', 'city', 'blossom', 'sea'], 'coast': ['sea', 'blossom', 'city', 'meadow', 'clouds', 'mesa', 'shroom', 'pines', 'blossom'], 'night': ['shroom', 'clouds', 'pines', 'meadow', 'city', 'sea', 'blossom', 'mesa', 'pines'], 'spring': ['blossom', 'mesa', 'clouds', 'pines', 'sea', 'city', 'meadow', 'shroom', 'clouds']}
HOOK = [['this beat never stops', 'speeding up'], ['this song gets faster', 'for ever']]
OPEN = ('sea', 'clouds', 'city')      # on a bridge: the tortoise walks on the wall
v3 = lambda *a: np.array(a, float)


class Show:
    def __init__(self, song_dir, seed):
        r = random.Random(seed * 6151 + 11); self.seed = seed; self.route = K.pick('route', list(ROUTES), r); self.say = K.pick('hook', [0, 1], r); self.song_dir = song_dir
        with open(os.path.join(song_dir, 'song.json')) as f: self.song = json.load(f)
        w = os.environ.get('CQ_WINDOW'); k = R.find(song_dir, self.song, float(w.split(',')[0]) if w else 40.)
        if k is None: print('not rendered: no steady bar of drums with bass over it'); sys.exit(3)
        S = R.SND; bt = S.bars(self.song)[k:k + 41]; self.t0 = bt[0] - .05; self.clock = R.Clock(72.); self.cuts = R.cuts(self.clock); self.dur = R.DUR; self.n = int(round(self.dur * FPS))
        self.stems = lambda: S.Song(song_dir, self.t0, bt[-1] + .6, True); self.beats = np.array(bt) - self.t0; self.lands = ROUTES[self.route]; self.G = None; self.built = {}
        lead = lambda t: self.clock.lead(t); self.shots = []; ed = [0.] + self.cuts + [self.dur]; cams = ['open', 'side', 'low', 'front', 'above', 'under', 'chase', 'face', 'wide', 'open']
        for i in range(10): self.shots.append(dict(a=ed[i], b=ed[i + 1], land=self.lands[i % 9], cam=cams[i], k=lead(min(self.dur - .01, ed[i] + .35)) if i else lead(self.dur - .01) + R.TURNS))      # the first goes on where the last leaves off, one copy per turn further up
        self.page = TP.Page(self.song['title'])

    def sound(self):
        s = self.stems(); self.source = s.source; y, self.log = R.make(s.parts, self.beats, self.clock, self.cuts); self.dry = y; y = y * .5 / np.abs(y).max(); self.parts = s.parts; three = R.SND.finish(np.vstack([y] * 3), -12.); n = len(y); return three[n:2 * n]      # the limiter too goes round the seam

    def words(self, t):
        C = [(0, self.cuts[0] + 1.2, HOOK[self.say]), (self.cuts[1], self.cuts[2], ['wait for', 'top speed']), (self.cuts[2] + .9, self.cuts[4], ['still speeding up']), (self.cuts[4], self.cuts[5], ['there is', 'no top speed']), (self.cuts[5] + .6, self.cuts[7], ["can't be", 'much longer']), (self.cuts[7], self.cuts[8], ['it is no faster', 'than when it started']), (self.cuts[8], self.dur, ['the tortoise', 'kept up'])]
        for a, b, w in C:
            if a <= t < b: return w, t - a, b - t
        return None, 0, 0

    def camera(self, s, t):
        """Each shot's own move; x is the way they go. Returns eye, at, fov, focus, lens."""
        u = (t - s['a']) / (s['b'] - s['a']); c = s['cam']; e = 1 - (1 - min(1, (t - s['a']) / .5)) ** 3 if s['a'] > 0 else 1.
        if c == 'open': q = (t if t < 10 else t - self.dur); a = .72 + .10 * q; d = 7.0 - .25 * q; return (d * math.sin(a), 2.0 + .10 * q, d * math.cos(a)), (.12, 1.42, 0), 45, None, .05       # through the seam in one move
        if c == 'side': return (-2.6 + 3.6 * u, 1.0 + .4 * u, 11.5 + 5 * (1 - e)), (.2, .2 + .6 * u, 0), 47, None, .05
        if c == 'low': return (3.1 - .9 * u, .42 + .1 * u, 3.7 - .3 * u), (.0, 1.05, .3), 60, 3.3, .035
        if c == 'front': return (5.6 - 1.3 * u, 1.25 + .3 * u, 3.9 - .9 * u), (.05, 1.5, 0), 44, None, .06
        if c == 'above': return (-3.2 + 3 * u, 8.4 - 1.8 * u, 4.6), (.5, .3, -.5), 46, None, .06
        if c == 'under': return (1.5 + 1.8 * u, -.6 - 1.2 * u, 7.4), (-.1, 1.7, 0), 52, None, .04
        if c == 'chase': return (-6.6 + 1.2 * u, 2.9 + .5 * u, 2.2 - 1.6 * u), (1.6, 1.3, -.3), 50, 6.2, .04
        if c == 'face': x = -.75 if u < .5 else .75; return (x + (.9 if x < 0 else -.9), 1.95, 3.1 - .5 * (u % .5)), (x * 1.15, 1.80, 0), 41, None, .045
        return (4.5 - 6 * u, 1.2 + 1.2 * u, 12.5), (0, 1.8, 0), 46, None, .05

    def land(self, name):
        import lands as L
        if name not in self.built: sky, kit = L.LANDS[name](self.seed % 1000 + 5); self.built[name] = (sky, self.G.bake(kit))
        return self.built[name]

    def frame(self, i):
        import filmset as G, lands as L, riders as C
        if self.G is None: sc = .4 if os.environ.get('CQ_TRICKS_SMALL') else .8; self.G = G.Stage((int(W * sc) // 2 * 2, int(H * sc) // 2 * 2), n=int(os.environ.get('CQ_TRICKS_N', 6)), out=(W, H))
        t = i / FPS; s = next(x for x in self.shots if t + .5 / FPS < x['b'] or x is self.shots[-1]); sky, st = self.land(s['land']); bridge = s['land'] in OPEN
        def film(q):
            tt = t + (q - .5) * .55 / FPS; ph = float(self.clock.phase(s['k'], tt)) if tt >= 0 or s['a'] else float(self.clock.phase(s['k'], tt)); go = ph * L.BEAT; bpm = float(self.clock.bpm(s['k'], tt)); k, g = G.Kit(), G.Kit(); hd = C.handcar(k, ph, go / .31, bpm / 110, t, scared=min(1, max(0, (bpm - 95) / 90))); ty = .06 if bridge else -.20
            tx = {'low': 1.25, 'front': 1.7, 'chase': .9, 'face': .2}.get(s['cam'], .15) + .05 * math.sin(t * .8); tz = 1.26 if bridge else 1.65; C.tortoise(k, G.T(tx, ty, tz) @ G.Sc(.95), t, look=(.6 if s['cam'] in ('low', 'open') else 0.) * math.sin(t * .9))
            eye, at, fov, fo, lens = self.camera(s, tt); b = math.exp(-6 * (ph % 1)); eye = v3(*eye) + v3(0, .025 * b, 0)
            rng = np.random.default_rng(int(s['a'] * 10) + 3); kind = s['land']                                                    # the air: petals, snow, dust, birds
            for j in range(70):
                x, y, z = rng.uniform(-11, 11), rng.uniform(-.1, 6), rng.uniform(-9, 4.5); x = (x - go * .9 + 40 * 22 + .6 * math.sin(t + j)) % 22 - 11; y = (y - t * (.9 if kind in ('pines', 'blossom') else .1) * (1 + j % 3 * .3)) % 6 - .1; sz = .035 + .02 * (j % 3)
                if abs(z) < 1.4 and y < 3.4: continue
                if kind == 'blossom': k.add('dot', G.T(x, y, z) @ G.Rx(t * 3 + j) @ G.Rz(j) @ G.Sc(sz * 1.6, sz * .35, sz * 1.2), G.hexc('ffa6c4'), emit=.1)
                elif kind == 'pines': k.add('dot', G.T(x, y, z) @ G.Sc(sz), (1, 1, 1), emit=.35)
                elif kind in ('shroom', 'meadow', 'clouds'): g.add('dot', G.T(x, y, z) @ G.Sc(sz * .8), G.hexc({'shroom': '9affd8', 'meadow': 'fff0b0', 'clouds': 'fff0d0'}[kind]), emit=1.4 if kind == 'shroom' else .5)
            if kind in ('sea', 'meadow', 'mesa', 'clouds'):
                for j in range(6):
                    x = (j * 3.1 + 1.6 * math.sin(j * 5) - t * .8) % 18 - 9; y = 4.1 + 1.5 * math.sin(j * 2.3) + .15 * math.sin(t * 2 + j); f = .5 * math.sin(t * 9 + j * 1.7); P = v3(x, y, -5 - j % 3 * 2); k.add('dot', G.T(P) @ G.Sc(.20, .07, .07), G.hexc('f6f2ea')); [k.add('box', G.T(P) @ G.Rx(sg * f) @ G.T(0, 0, sg * .26) @ G.Sc(.14, .02, .50), G.hexc('f6f2ea')) for sg in (-1, 1)]
            # sparks and steam off the wheels, on the beat
            for w in (-.88, .88):
                for j in range(4): v = (ph * 1.0 + j / 4) % 1; k.add('dot', G.T(w - .3 - 1.7 * v, .08 + .5 * v * (1 - .4 * v) + .05 * j, (.55 + .1 * v) * (1 if j % 2 else -1)) @ G.Sc(.09 * (.4 + v) * (1 - v)), G.hexc('f4ece0'), emit=.2)
            lights = [((1.38, .95, .6), tuple(1.6 * x for x in G.hexc('ffc878')))]
            if kind in ('pines', 'city', 'shroom'):
                near = [((m * L.BEAT - go + 8) % 16 - 8, m) for m in range(4)]; colr = {'pines': ['ffb45a'] * 4, 'city': ['ff3a8a', '2ad8ff', 'ffb02a', '8aff6a'], 'shroom': ['ffc890'] * 4}[kind]; lights += [((x, 2.3 if kind != 'city' else 4.1, -1.7 if kind != 'city' else -.4), tuple(3.6 * v for v in G.hexc(colr[m]))) for x, m in near]
            return dict(eye=eye, at=at, fov=fov, focus=fo, lens=lens, dyn=k, glow=g, lights=lights, scroll=go, mid=(0, .8, 0), roll=.03 * math.sin(t * .9))
        img = self.G.shoot(film, sky, [(st, L.PERIOD)], t=t); w, a, b = self.words(t); return self.page.letter(img, w, a, b)


def report(S, y):
    """Measured on the finished sound, not on the plan."""
    import librosa
    C, n = S.clock, len(y); out = {'LUFS, true peak': R.SND.lufs(y), 'stems': S.source}
    dry, _ = R.make(S.parts, S.beats, C, S.cuts, harmony=False); a, b = dry[:n // 2], dry[n // 2:]; out['drums: second 10 s against the first, difference in dB (the same = very negative)'] = round(20 * math.log10(np.abs(a - b).std() / a.std() + 1e-9), 1)
    j = np.abs(np.diff(np.vstack([y[-2000:], y[:2000]]), axis=0)).max(1); out['step at the loop against the largest step near it'] = [round(float(j[1999]), 4), round(float(j.max()), 4)]
    f = R.tempo_of(y, 1.)[0]; rows = []
    for t in np.arange(0, 20, 1.): m = R.tempo_of(y, t)[1]; lead = float(C.bpm(C.lead(t), t)); near = lambda b: float(m[np.abs(f / b - 1) < .06].max() / m.max()) if b < 590 else 0; q = max((.5, 1, 2, 4), key=lambda z: near(lead * z)); w = np.abs(f / (lead * q) - 1) < .08; rows.append((round(t), round(lead), q, round(float(f[w][np.argmax(m[w])] / q), 1), round(near(lead * q), 2)))
    out['second, tempo followed (planned), multiple measured, tempo measured / multiple, its strength against the strongest'] = rows; out['worst tempo error %'] = round(max(abs(r[3] / r[1] - 1) for r in rows) * 100, 1)
    phone = R.SND.band(y, 'band', [350, 8000]); x = phone.mean(1); on = librosa.onset.onset_detect(y=x.astype(np.float32), sr=R.SR, units='time', hop_length=128, backtrack=False); beats = [t for t, k, p, g in S.log if abs(p - round(p)) < .04 and k == C.lead(t) and g > .4]; d = [min(abs(on - t)) * 1000 for t in beats if .1 < t < 19.9]; off = np.median([on[np.argmin(abs(on - t))] - t for t in beats]) * 1000
    out['beats seen against onsets heard through a phone (350 Hz - 8 kHz): median, 90th percentile, offset ms'] = [round(float(np.median(d)), 1), round(float(np.percentile(d, 90)), 1), round(float(off), 1)]; L = lambda v: 20 * math.log10(float(np.sqrt((v ** 2).mean())) + 1e-9); out['through a phone: dB lost; loudness by 2 s, dB'] = [round(L(phone) - L(y), 1), [round(L(phone[int(k * 2 * R.SR):int((k * 2 + 2) * R.SR)]) - L(phone), 1) for k in range(10)]]
    return out


if __name__ == '__main__': TP.main(Show, report, lambda S: dict(route=S.route, lands=S.lands, cuts=[round(c, 3) for c in S.cuts], t0=round(S.t0, 3), t1=round(S.t0 + float(S.beats[-1]), 3)))
