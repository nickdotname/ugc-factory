#!/usr/bin/env python3
"""@retro.vibes.arcade, style `insides` (2026-12-22): a true quirk of an old machine that you can hear, shown on an arcade machine of our own
with its front open.  First story: why the aliens speed up.

    python studio/insides_video.py SONG_DIR SEED OUT.mp4          (always Evil Close Quarters: its tempo is the point)
    python studio/insides_video.py SONG_DIR SEED SHEET.png --frames 0,200,480

The fact. An early shooter (arcade, 1978) moved exactly one alien per screen refresh: "The end-screen interrupt draws precisely one alien each
screen painting"; "55 interrupts or almost 1 second to move the entire rack" (computerarcheology.com/Arcade/SpaceInvaders, the annotated ROM).
Fewer aliens, a shorter round, a faster march; the designer noticed and kept it (en.wikipedia.org/wiki/Space_Invaders, "Development").
The refresh: pixel clock 19.968 MHz / 4 over 320 x 262 = 59.542 a second (MAME, mw8080bw.h). So with n aliens the rack takes 59.542 * 60 / n steps
a minute: 65 with 55, and with 22 left 162.4. The song is 162.0 (measured on its drums, 0 to 100 s): 0.2 % apart, 28 ms over the 32 beats
they run together here, and the start is chosen so that the error sits either side of zero.
What we do not say: in the real machine the thud came from a table by the number left, not from the rack itself ("the speed of the fleet tones
does NOT match the actual speed of the alien rack", same source). In ours the thud is the rack's own step.

The machine is really run here (Machine), refresh by refresh; the renderer (studio/animkit/skills/insides/insides.html) draws what it did. A kill
lands on every beat of the song's eight quiet bars; the 33rd is the bar where the song comes in. Then nobody shoots any more. The creatures, the
ship, the game's name and every sound are ours; the famous one is not named or shown."""
import json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import knobs as K
FPS, SR = 30, 48000
SLUG, BPM, PHASE = 'evil-close-quarters', 162.0, .045; BEAT = 60 / BPM
HZ = 19968000 / 4 / 320 / 262                                     # screens a second
STORIES = ['speedup']
PRE, LOCK, TAIL = 4, 32, 26                                       # beats of march alone, the beat of the 33rd kill, beats after it
RACK = dict(x=22, y=30, dx=17, dy=15); STEP, DROP, WIDTH = 2, 6, 248


class Machine:
    """One alien per refresh, in the order the machine counts them (bottom left first); a full round is one step."""
    def __init__(self, order, start):
        self.order = order; T0 = -PRE * BEAT; end = (LOCK + TAIL + 1) * BEAT; alive = list(range(55)); off = [(0, 0)]; d = 1; steps = []; log = []; p = 1; ptr = -1; k = 0; t = T0 - start; off.append((STEP, 0)); kt = [i * BEAT for i in range(LOCK + 1)]
        while t < end:
            while k < len(order) and kt[k] <= t: alive.remove(order[k]); k += 1
            nx = [a for a in alive if a > ptr]
            if not nx:                                            # the round is done: every alien has moved once
                p += 1; steps.append(t); xs = [RACK['x'] + (a % 11) * RACK['dx'] + off[-1][0] for a in alive]; o = off[-1]
                if (d > 0 and max(xs) + 12 + STEP > WIDTH - 8) or (d < 0 and min(xs) - STEP < 8): d = -d; off.append((o[0], o[1] + DROP))
                else: off.append((o[0] + d * STEP, o[1]))
                nx = alive
            ptr = nx[0]; log.append((t, p, ptr, len(alive), alive.index(ptr))); t += 1 / HZ
        self.off, self.steps, self.log, self.kt = off, np.array(steps), log, kt


class Video:
    def __init__(self, seed):
        r = random.Random(seed * 4409 + 7); self.seed = seed; self.story = K.pick('story', STORIES, r)
        # who goes: from the bottom, in little runs, so that 22 are left; one creature in the back row never does
        self.pet = 44 + r.choice([3, 4, 6, 7]); cols = list(range(11)); order = []
        for row in range(3): c = cols[:] if row % 2 == 0 else cols[::-1]; c = c if r.random() < .5 else c[::2] + c[1::2]; order += [row * 11 + q for q in c]
        self.order = order[:LOCK + 1]
        best = None
        for s in np.arange(0, 1.0, .004):                          # when the march began: the one thing we may choose, so that it meets the bar
            m = Machine(self.order, s); q = m.steps[(m.steps > (LOCK - .5) * BEAT) & (m.steps < (LOCK + 24.5) * BEAT)]; e = q - np.round(q / BEAT) * BEAT; w = float(np.abs(e).max())
            if best is None or w < best[0]: best = (w, s, e)
        self.err = best[2]; self.m = Machine(self.order, best[1]); self.t_first = -PRE * BEAT; self.dur = (PRE + LOCK + TAIL) * BEAT; self.n = int(round(self.dur * FPS)); self.film()

    def film(self):
        m = self.m; lt = np.array([l[0] for l in m.log]); F = []; sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a)))); kills = []; r = random.Random(self.seed + 3)
        for i, id_ in enumerate(self.order):
            t = m.kt[i]; j = int(np.searchsorted(lt, t)) - 1; _, p, ptr, _n, _q = m.log[max(0, j)]; o = m.off[p if id_ <= ptr else p - 1]; kills.append(dict(id=id_, f=round((t - self.t_first) * FPS, 2), x=RACK['x'] + (id_ % 11) * RACK['dx'] + o[0], y=RACK['y'] + (4 - id_ // 11) * RACK['dy'] + o[1]))
        aim = [k['x'] + 6 for k in kills]; nn = 55.0; bpm = 60 * HZ / 55; px = aim[0] - 14
        for i in range(self.n):
            t = self.t_first + i / FPS; b = t / BEAT; j = max(0, int(np.searchsorted(lt, t + 1e-6)) - 1); _t, p, ptr, n, pi = m.log[j]; k = sum(1 for q in m.kt if q <= t + 1e-6)
            nn += (n - nn) * .35; bpm += (60 * HZ / n - bpm) * .30; last = m.steps[m.steps <= t + 1e-6]; ago = t - last[-1] if len(last) else 9; lock = b >= LOCK - 1e-6
            if not lock: q = min(len(aim) - 1, max(0, int(math.ceil(b - 1e-6)))); u = sm(.05, .72, b - math.floor(b)); a = aim[max(0, q - 1)] if q else aim[0] - 14; ship = a + (aim[q] - a) * (u if b > -1 else 0)
            else: ship = 124 + (aim[-1] - 124) * (1 - sm(LOCK, LOCK + 2, b)) + 26 * math.sin(math.pi * (b - LOCK) / 2) * sm(LOCK, LOCK + 1.5, b)               # nobody shoots: it sways with them
            say = 0 if b < 6 else 1 if b < 15 else 2 if b < 24 else 3 if b < LOCK else 4 if b < LOCK + 8 else 5 if b < LOCK + 17 else 6
            pw = sm(LOCK - .02, LOCK + .25, b); zo = sm(LOCK - .1, LOCK + 3.0, b) * (1 - sm(LOCK + 16.5, LOCK + 24, b)); ap = sm(-4, 30, b); z = 3.30 - .10 * ap; cam = [.34 - .30 * ap, 1.21, z, 0, 1.128, .2]; wide = [.55 * math.cos((b - LOCK) * .10 + .5), 1.40, 8.3 - .05 * (b - LOCK), 0, 1.30, -.2]; en = sm(LOCK + 16.5, LOCK + 24, b); o = m.off[p]; cx = ((RACK['x'] + (self.pet % 11) * RACK['dx'] + 6 + 124) / 2 / WIDTH - .5) * .655; close = [cx, 1.36, 1.72, cx, 1.375, .15]; base = [a_ + (c_ - a_) * en for a_, c_ in zip(cam, close)]; cam = [a_ + (w_ - a_) * zo for a_, w_ in zip(base, wide)]
            kick = .012 * math.exp(-9 * ago) if b < LOCK else 0; cam[1] += kick * .5
            F.append(dict(p=p, ptr=ptr, pi=pi, k=k, nn=round(nn, 3), lap=round((pi + min(1, (t - _t) * HZ)) / n, 4), bpm=round(bpm if abs(bpm - 60 * HZ / n) > .4 else 60 * HZ / n, 2), step=round(math.exp(-9 * ago), 3), lock=int(lock), beat=round(math.exp(-5.5 * (b % 1)), 3) if lock else 0, pow=round(pw, 3), ship=round(ship, 2), dship=round(ship - px, 3), fire=round(max([math.exp(-14 * (t - (q - .17))) for q in m.kt if 0 <= t - (q - .17) < .3] or [0]), 3), say=say, cam=[round(c, 4) for c in cam], flash=round(math.exp(-3.5 * (b - LOCK) * BEAT) if lock else 0, 3), mir=1)); px = ship
        self.spec = dict(n=self.n, seed=self.seed, F=F, off=m.off, kills=kills, rack=RACK, pet=self.pet, waveF=int((PRE + LOCK + 20) * BEAT * FPS), song=BPM, credit='Evil Close Quarters \u2013 Close Quarters',
                         say=[dict(l=['nobody programmed this', 'game to *speed up*']), dict(l=['the chip can only move', '*one alien* per screen']), dict(l=['fewer aliens,', '*shorter lap*']), dict(l=['*pink line:*', 'the speed of the song']), dict(l=['*22 left.*', 'it\u2019s on the beat']), dict(l=['so we', '*stopped shooting*']), dict(l=['a slow chip in 1978.', '*they kept it.*'])])

    def sound(self, song_dir, wav):
        import soundfile as sf
        import pagetake as PT
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', PT.master_of(song_dir), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-t', '60', '-'], capture_output=True, check=True).stdout; y = np.frombuffer(raw, np.float32).reshape(-1, 2); N_ = int(self.dur * SR); out = np.zeros((N_, 2), np.float32); rng = np.random.default_rng(self.seed + 9)
        at = lambda t: int(round((t - self.t_first) * SR)); a = at(-PHASE); n = min(N_ - a, len(y)); out[a:a + n] = y[:n]; ref = float(np.sqrt(np.mean(y[int((PHASE + LOCK * BEAT) * SR):int((PHASE + LOCK * BEAT + 8) * SR)] ** 2))); fx = np.zeros((N_, 2), np.float32)
        def put(t, s, k, pan=0.0):
            i = at(t); s = s[max(0, -i):]; i = max(0, i); m = min(len(s), N_ - i)
            if m > 0: fx[i:i + m, 0] += s[:m] * k * (1 - .5 * max(0, pan)); fx[i:i + m, 1] += s[:m] * k * (1 + .5 * min(0, pan))
        tt = lambda d: np.arange(int(d * SR)) / SR; q = tt(.24)
        for i, s in enumerate(self.m.steps):                      # the march: two feet, low enough to feel, with a knock a phone can play
            f0 = 74 if i % 2 else 88; w = np.sin(2 * np.pi * (f0 * q + 2.6 * (1 - np.exp(-q * 34)))) * np.exp(-q * 15); w += .55 * np.sin(2 * np.pi * 3.02 * f0 * q) * np.exp(-q * 26) + .30 * np.sign(np.sin(2 * np.pi * 5 * f0 * q)) * np.exp(-q * 46); put(s, w * np.minimum(1, q / .0015), ref * (2.3 if s < (LOCK - .5) * BEAT else .85))
        for i, k in enumerate(self.m.kt):
            pan = (self.spec['kills'][i]['x'] - 118) / 118; z = tt(.13); fr = 1500 * np.exp(-z * 15) + 260; put(k - .165, np.sign(np.sin(2 * np.pi * np.cumsum(fr) / SR)) * np.exp(-z * 17) * .6, ref * .34, pan); z = tt(.16); h = rng.standard_normal(len(z) // 9 + 1).repeat(9)[:len(z)]; put(k, (h * .5 + np.sign(np.sin(2 * np.pi * (520 * np.exp(-z * 16) + 90) * z))) * np.exp(-z * 24) * .6, ref * .55, pan)
        hum = tt(self.dur); room = (.6 * np.sin(2 * np.pi * 120 * hum) + .3 * np.sin(2 * np.pi * 240 * hum) + .12 * np.sin(2 * np.pi * 15734 / 4 * hum)) * np.clip(((LOCK * BEAT - self.t_first) - hum) / .05, 0, 1); fx += (room * ref * .045)[:, None]
        z = tt(.9); put(LOCK * BEAT, np.sin(2 * np.pi * (52 * z + 3 * (1 - np.exp(-z * 18)))) * np.exp(-z * 5), ref * 1.3); out += fx; pre = at((LOCK - .5) * BEAT); f = int(.7 * SR); out[-f:] *= np.linspace(1, 0, f)[:, None] ** 1.4
        out = np.tanh(out / max(1e-6, .92) * 1.0) * .92 if np.abs(out).max() > .92 else out; sf.write(wav, out, SR); return ref


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); song_dir = os.path.join(os.path.dirname(os.path.normpath(song_dir)), SLUG); V = Video(seed)
    import pagetake as PT
    tmp = tempfile.mkdtemp(prefix='insides-'); sj = os.path.join(tmp, 'v.json'); vid = os.path.join(tmp, 'v.mp4'); build = os.path.join(HERE, 'animkit', 'skills', 'insides', 'build_insides.py')
    with open(sj, 'w') as f: json.dump(dict(spec=V.spec, dur=V.n / FPS, out=vid), f, default=float)
    print('insides: %s, %.1f s, 22 left = %.2f a minute, the march is %+.0f to %+.0f ms from the beat after the drop' % (V.story, V.dur, 60 * HZ / 22, 1000 * V.err.min(), 1000 * V.err.max()), flush=True)
    if '--spec' in sys.argv: shutil.copy(sj, out); return
    if '--sound' in sys.argv: V.sound(song_dir, out); return
    env = PT.chrome_env()
    if '--frames' in sys.argv:
        import cv2
        a = sys.argv[sys.argv.index('--frames') + 1]; fr = [int(V.n * k) for k in (0, .25, .5, .64, .8, .98)] if a == 'auto' else [int(x) for x in a.split(',')]
        q = subprocess.run([sys.executable, build, sj, '--snap', ','.join('%.4f' % (x / FPS) for x in fr)], env=env, capture_output=True, text=True); d = sj[:-5] + '.snaps'
        files = sorted(os.path.join(d, x) for x in os.listdir(d) if x.endswith('.png')) if os.path.isdir(d) else sys.exit(q.stdout[-1500:] + q.stderr[-1500:])
        cv2.imwrite(out, np.hstack([cv2.resize(cv2.imread(x), (432, 768), interpolation=cv2.INTER_AREA) for x in files])); print('sheet', out, K.record()['knobs']); return
    q = subprocess.run([sys.executable, build, sj], env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('insides: the scene failed\n' + q.stdout[-2000:] + q.stderr[-2000:])
    wav = os.path.join(tmp, 'a.wav'); V.sound(song_dir, wav)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-preset', 'medium', '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(K.record(), plan=dict(t0=0.0, t1=round((LOCK + TAIL) * BEAT + PHASE, 3), what=V.story, song=SLUG)), f)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, K.record()['knobs'], '%.1f s' % V.dur)


if __name__ == '__main__': main()
