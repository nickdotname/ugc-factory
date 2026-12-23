#!/usr/bin/env python3
"""sonic.dancer, style `surround` (2026-12-22): the same song on two speakers, then on up to twenty, all round your head. Wear headphones.

    python studio/surround_video.py SONG_DIR SEED OUT.mp4 [--frames 20,150 | auto]     (CQ_WINDOW="t0,t1": where in the song to look first)
    CQ_SURROUND_SMALL=1 draws at half size (for measuring);  CQ_KNOBS='{"game": "count", "look": "postcard"}'   forces knobs;  --audio OUT.wav writes the sound alone;  --report prints what was measured

After the mechanic of a reel Dylan sent (vrtonung: one melody, 2 speakers against 20): what changes is where the sound is, and nothing else.
Ours is one of the duo on a stool (red Santa hat Dylan, blue elf hat Nick) in a small room that is blown apart on the bar line, and the
speakers come to them. Three games (knob `game`):

  count   2 speakers, a handful, 2 again, all of them; then they leave the ground and go round and round
  circle  one speaker grows legs and walks round you with the singer in it; the hats fly the other way; then everyone
  point   close your eyes and point at the sound. You see where it was after each one, except the last

The number on the wall is the number of virtual speakers being rendered at that moment: each is one sound of its own (surround/parts.py: a
stretch of the song split so that the pieces add back up to it) from one direction of its own, through measured ears (surround/ears.py: the
MIT KEMAR head-related filters, Gardner and Martin 1994). The two-speaker sections go through the same ears, the same small room and the
same mix, at 30 degrees either side, and every section is brought to the loudness the song itself has there: only the places differ (in `circle`
the one that walks is brought forward too, 6 dB of ducking under it and 3.5 dB up, or you would lose it behind you).
We always look from behind the listener, so their left is your left. Exits 3 where the song has no stretch the drums and the bass play through."""
import json, math, os, random, subprocess, sys, tempfile
import numpy as np, cv2, soundfile as sf
from scipy import signal as sg
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); sys.path[:0] = [HERE, os.path.join(HERE, 'surround'), os.path.join(HERE, 'crowd')]
import knobs as K, ears as EA, parts as PA, sound as SND
W, H, FPS, SR = 1080, 1920, 30, 44100
v3 = lambda *a: np.array(a, float)
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a + 1e-9), 0, 1))
out_ = lambda x: 1 - (1 - np.clip(x, 0, 1)) ** 3
back = lambda x: 1 + 2.4 * (np.clip(x, 0, 1) - 1) ** 3 + 1.4 * (np.clip(x, 0, 1) - 1) ** 2            # past the mark and back
# where each speaker stands with all of them there: degrees to the right of straight ahead, degrees up
PLACE = {'kick': (8, -30), 'snare': (-38, -2), 'voice': (0, 24), 'bass1': (-142, -24), 'bass2': (142, -24), 'wide1': (-158, 26), 'wide2': (158, 26), 'hats1': (-48, 56), 'hats2': (48, 56), 'hats3': (132, 58), 'hats4': (-132, 58),
         'left1': (-78, 4), 'left2': (-104, 32), 'right1': (78, 4), 'right2': (104, 32), 'mid1': (40, 0), 'mid2': (58, -26), 'mid3': (118, -2), 'mid4': (-118, -2), 'mid5': (-62, -28)}
FEW = {'kick': (0, -28), 'snare': (-52, 0), 'hats': (30, 52), 'bass': (150, -20), 'voice': (0, 20), 'wide': (-150, 24), 'left': (-92, 6), 'right': (92, 6), 'mid': (62, -18)}
# degrees a bar once they are off the ground, and whose voice goes round on somebody's shoulder
SPIN = {'kick': 90, 'snare': -180, 'hats': 360, 'bass': 90, 'voice': -180, 'wide': 180, 'left': 180, 'right': 180, 'mid': -180}
C = lambda h: tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))
FAMILY = {'pop': dict(drums=C('ff4a30'), bass=C('2f7dff'), voice=C('ffd23a'), rest=C('35d39a')), 'fruit': dict(drums=C('ff7a1a'), bass=C('7a4dff'), voice=C('ff5fa8'), rest=C('b9e23c')), 'deco': dict(drums=C('ff5d5d'), bass=C('12b5c9'), voice=C('fff0cf'), rest=C('ffab2e'))}
# worlds, everything linear: sky top and foot, the sun, the light that falls, the ground
def world(top, hor, sun, suncol, sunr, key, amb, amb2, ga, gb, rip, stars=0, cloud=0, planet=0, dune=0, wave=0, gloss=0, grid=0, kind=0, fog=.0016, glow=(.4, .2, .9), key_dir=None, tint=(1, 1, 1)): return {k: np.array(v, float) if np.ndim(v) else float(v) for k, v in dict(top=top, hor=hor, sun=sun, suncol=suncol, sunr=sunr, key=key, amb=amb, amb2=amb2, ga=ga, gb=gb, rip=rip, stars=stars, cloud=cloud, planet=planet, dune=dune, wave=wave, gloss=gloss, grid=grid, kind=kind, fog=fog, glow=glow, key_dir=key_dir or (.5, .75, .55), tint=tint).items()}
WORLDS = {
    'desert': world((.055, .018, .19), (.82, .17, .05), (-.16, .16, -1), (1.0, .62, .22), .20, (1.25, .70, .42), (.30, .20, .42), (.36, .15, .10), (.52, .17, .07), (.95, .42, .16), (1.0, .55, .2), dune=1.0, kind=0, key_dir=(-.45, .55, .7)),
    'sea': world((.002, .008, .040), (.008, .075, .16), (.20, .34, -1), (.62, .86, 1.0), .13, (.42, .62, .95), (.08, .16, .30), (.02, .07, .12), (.004, .035, .06), (.01, .10, .13), (.2, .95, .9), stars=.8, wave=1, gloss=1, kind=1, planet=0, key_dir=(.4, .7, .6)),
    'clouds': world((.018, .10, .52), (.80, .30, .26), (-.22, .30, -1), (1.0, .86, .58), .12, (.92, .68, .50), (.20, .30, .52), (.30, .18, .24), (.42, .22, .34), (.86, .58, .60), (1.0, .7, .4), cloud=.7, dune=.9, wave=.8, kind=2, fog=.0010, key_dir=(-.5, .8, .4)),
    'meadow': world((.012, .15, .46), (.36, .52, .16), (.24, .26, -1), (1.0, .90, .42), .13, (1.05, .88, .52), (.20, .30, .34), (.12, .18, .07), (.07, .26, .05), (.28, .50, .09), (1.0, .95, .4), cloud=.55, dune=.8, kind=0, fog=.0014, key_dir=(.5, .7, .5)),
    'space': world((.006, .004, .030), (.045, .008, .085), (-.55, .55, -1), (1.0, .72, .45), .05, (.95, .80, 1.05), (.20, .15, .36), (.10, .05, .20), (.012, .006, .04), (.05, .02, .12), (.9, .35, 1.0), stars=1, planet=1, gloss=.8, grid=.8, kind=3, fog=.0010, glow=(.55, .14, .85), key_dir=(-.5, .7, .55)),
}
INDOORS = world((.030, .012, .028), (.085, .030, .030), (0, .5, -1), (1.0, .7, .4), .001, (.95, .70, .48), (.34, .24, .24), (.26, .15, .11), (.20, .08, .05), (.30, .13, .07), (.9, .5, .3), fog=.0012, key_dir=(.35, .85, .75))
LOOKS = {'postcard': (['clouds', 'desert', 'space'], (C('e9a03f'), C('a8482c'), C('6d3b22')), 'pop'), 'nightswim': (['sea', 'clouds', 'space'], (C('2f8f8a'), C('174a57'), C('5a3a24')), 'deco'), 'roadtrip': (['meadow', 'desert', 'sea'], (C('d8607a'), C('7c2f58'), C('6d3b22')), 'fruit'), 'sleepless': (['desert', 'sea', 'space'], (C('4c62b8'), C('27306b'), C('5a3a24')), 'pop')}
TOUR = {'postcard': ('meadow', 'sea'), 'nightswim': ('meadow', 'desert'), 'roadtrip': ('clouds', 'desert'), 'sleepless': ('clouds', 'sea')}      # on the way out; no bright one under the fastest bar, where every dark cabinet that passes is a flash
WALL_SIGN = (1.0, .93, .78)


class Show:
    def __init__(self, song_dir, seed):
        r = random.Random(seed * 7919 + 2207); self.seed = seed; self.dir = song_dir; self.game = K.pick('game', ['count', 'circle', 'point'], r, weights=[3, 2, 2]); self.look = K.pick('look', list(LOOKS), r); self.lead = K.pick('duo', ['santa', 'elf'], r); self.other = 'elf' if self.lead == 'santa' else 'santa'; self.say = r.randrange(2)
        with open(os.path.join(song_dir, 'song.json')) as f: self.song = json.load(f)
        w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 40.0; bt = SND.bars(self.song); spb = float(np.median(np.diff(bt))) if len(bt) > 8 else .5; self.bar = 4
        plans = [p for p in (PLANS[self.game]) if 15 <= sum(s[1] for s in p) * 4 * spb <= 28.0]
        if not plans: print('not rendered: no plan fits this tempo'); sys.exit(3)
        P = max(plans, key=lambda p: sum(s[1] for s in p)); nb = sum(s[1] for s in P); k = SND.pick(song_dir, self.song, t0, nb * 4, [(0, 8), (nb * 2, nb * 4)], nb * 2)
        if k is None: print('not rendered: the drums and the bass never play through a stretch this long'); sys.exit(3)
        self.t0 = bt[k]; self.beats = np.array(bt[k:k + nb * 4 + 1]) - bt[k]; self.dur = float(self.beats[-1]); self.n = int(round(self.dur * FPS)); self.spb = self.dur / (nb * 4); b = 0; self.sec = []
        for mode, len_, *kw in P: self.sec.append(dict(kw[0] if kw else {}, mode=mode, b0=b, b1=b + len_, t0=float(self.beats[b * 4]), t1=float(self.beats[(b + len_) * 4]))); b += len_
        q = PA.split(song_dir, self.song, self.t0, self.t0 + self.dur); self.source, self.notes = q['source'], q['notes']; self.y0 = q['master'].astype(np.float64); self.split_err = PA.db(PA.rms(sum(p[2] for p in q['parts']) - self.y0.mean(1))) - PA.db(PA.rms(self.y0.mean(1)))
        # the quiet ones up a little, in both versions alike, so that each can be placed by ear
        ref = PA.db(PA.rms(self.y0.mean(1))); self.P = {}; self.on = {}; add = np.zeros_like(self.y0)
        for name, kind, y, on in PA.heard(q['parts'], -46): g = 10 ** (min(7.0, max(0, (-24 - (PA.db(PA.rms(y)) - ref)) * .7)) / 20); add += (g - 1) * y[:, None]; self.P[name] = y * g; self.on[name] = np.array(on)
        self.y2 = self.y0 + add; self.N = len(self.P); self.fam = {k: PA.KIND[k.rstrip('0123456789')] for k in self.P}; self.kinds = []; [self.kinds.append(k.rstrip('0123456789')) for k in self.P if k.rstrip('0123456789') not in self.kinds]
        w0 = [s for s in self.sec if s['mode'].startswith('walk')] or self.sec; i, j = int(w0[0]['t0'] * SR), int(w0[-1]['t1'] * SR); sings = 'voice' in self.P and PA.db(PA.rms(self.P['voice'][i:j])) - PA.db(PA.rms(self.y0[i:j].mean(1))) > -17
        self.star = [p for p in self.P if (self.fam[p] == 'voice' if sings else p.startswith('mid'))]; self.sings = sings; self.star1 = self.star[0] if self.star else list(self.P)[-1]
        self.pick_targets(r); self.motion(); self.sound()

    # ------------------------------------------------------------ who hides where (point)
    def pick_targets(self, r):
        lv = lambda k, s: PA.db(PA.rms(sum(self.P[p] for p in self.P if p.rstrip('0123456789') in k)[int(s['t0'] * SR):int(s['t1'] * SR)])) if any(p.rstrip('0123456789') in k for p in self.P) else -99; G = {'the voice': ('voice', 'wide'), 'the drums': ('kick', 'snare', 'hats'), 'the bass': ('bass',), 'the guitars and keys': ('left', 'right', 'mid')}; spots = [[(-95, 0)], [(150, 18), (-140, 20)], [(75, 50), (-75, 50)], [(118, -8), (-55, -10)]]; used = []; j = 0
        for s in self.sec:
            if s['mode'] == 'dark':
                c = sorted((g for g in G if g != 'the bass'), key=lambda g: -lv(G[g], s) + (14 if used and used[-1] == g else 0)); s['who'] = c[0]; used.append(c[0]); s['set'] = G[c[0]]; s['at'] = r.choice(spots[j % 4]); j += 1
            elif s['mode'] == 'there': d = [x for x in self.sec if x['mode'] == 'dark' and x['t1'] <= s['t0'] + 1e-6][-1]; s.update(who=d['who'], set=d['set'], at=d['at'], sweep=d.get('sweep'))

    # ------------------------------------------------------------ where everything is, moment by moment (what you see is what you hear)
    def motion(self):
        m = int(self.dur * SR / EA.HOP) + 3; tt = np.arange(m) * EA.HOP / SR; self.az, self.el, self.gate = {}, {}, {}; self.g2 = np.zeros(m); self.g2x = np.zeros(m); beat = np.interp(tt, self.beats, np.arange(len(self.beats))); self.tt = tt
        for p in self.P:
            kd = p.rstrip('0123456789'); az, el, gt = np.zeros(m), np.zeros(m), np.zeros(m); pa, pe = (-30 if hash_(p) % 2 else 30), 0.0
            for s in self.sec:
                i = (tt >= s['t0'] - 1e-9) & (tt < s['t1']) if s is not self.sec[-1] else tt >= s['t0'] - 1e-9; u = tt[i] - s['t0']; b = beat[i] - s['b0'] * 4; mode = s['mode']; fly = back(u / (self.spb * 1.0)) if mode != 'dark' else np.ones(len(u))
                if mode == 'two': a1, e1 = np.full(len(u), -30. if hash_(p) % 2 else 30.), np.zeros(len(u)); fly = out_(u / (.4 * self.spb)); g = 0
                elif mode == 'few': a1, e1 = np.full(len(u), float(FEW[kd][0])), np.full(len(u), float(FEW[kd][1])); g = 1; a1 = 55 * np.cos(b * math.pi / 4) if kd == 'voice' else a1 + 8 * np.sin(b * math.pi / 4 + len(kd))      # the singer, mostly the loudest thing there, swings from side to side: dead ahead the two versions sound nearly alike
                elif mode in ('all', 'there'):
                    a1, e1 = np.full(len(u), float(PLACE[p][0])), np.full(len(u), float(PLACE[p][1])); g = 1
                    if mode == 'all':      # on every bar line after the first somebody goes for a run: the hats all the way round, then the ring, one place on
                        a1 = a1 + (360 * sm(4, 5.5, b) - 360 * sm(8, 9.5, b) if kd == 'hats' else 0) + (180 * sm(6, 7, b) + 180 * sm(10, 11, b) if kd in ('mid', 'left', 'right') else 0) + (105 * sm(1, 3, b) - 210 * sm(5, 7.5, b) + 105 * sm(9, 11, b) if kd == 'voice' else 0)      # and the singer off to one side, a little behind you, then across to the other
                    elif kd in s['set']: a1[:], e1[:] = self.spot(s, u)
                elif mode == 'dark': a1, e1 = self.spot(s, u); g = 1.0 * (kd in s['set'])
                elif mode in ('walk', 'walk2'):
                    turn = 360 * sm(0, 1, np.clip((b - 1) / (4 * (s['b1'] - s['b0']) - 1.5), 0, 1)) * .999 if mode == 'walk' else -360 * np.clip(b / (4 * (s['b1'] - s['b0'])), 0, 1)
                    if p in self.star: a1, e1, g = 0 + turn, np.full(len(u), 2.), 1
                    elif kd == 'hats' and mode == 'walk2': a1, e1, g = PLACE[p][0] + 360 * b / 4, np.full(len(u), 46.), 1
                    else: a1, e1, g = np.full(len(u), 0.), np.zeros(len(u)), 0
                elif mode == 'orbit':
                    n = (s['b1'] - s['b0']) * 4; last = sm(n - 8, n - 4, b); wup = (np.minimum(b, 4) ** 2 / 8 + np.maximum(0, b - 4)) * min(1, self.spb / .5);      # never quicker than one turn in two seconds
                    c_ = n - 6.0; wup = np.where(b < c_, wup, np.interp(c_, b, wup) + (np.minimum(b, c_ + 2) - c_) * (1 - (np.minimum(b, c_ + 2) - c_) / 4) * min(1, self.spb / .5))      # and each one's own way dies out as the last turn begins
                    a1 = PLACE[p][0] + SPIN[kd] * wup / 4; e1 = PLACE[p][1] * (1 - .5 * last) + 14 * np.sin(b * math.pi / 2 + PLACE[p][0] * .05) * sm(0, 4, b) * (kd not in ('voice', 'kick', 'bass')); g = 1
                    if p == self.star1: a1 = 0 + SPIN['voice'] * wup / 4; e1 = np.full(len(u), 2.)
                    a1 = a1 - 360 * sm(n - 7, n - .2, b)                                # the last bars: everybody the same way at once
                if len(u): d0 = a1[0]; pa += 360 * round((d0 - pa) / 360); az[i] = pa + (a1 - pa) * fly; el[i] = np.clip(pe + (e1 - pe) * fly, -40, 88); gt[i] = g; pa, pe = float(az[i][-1]), float(el[i][-1])
            self.az[p], self.el[p], self.gate[p] = az, el, gt
        for s in self.sec: i = (tt >= s['t0'] - 1e-9) & (tt < s['t1'] if s is not self.sec[-1] else True); self.g2[i] = s['mode'] == 'two'; self.g2x[i] = {'walk': 1, 'walk2': 2}.get(s['mode'], 0)

    def spot(self, s, u):
        a, e = s['at']; n = len(u); L = s['t1'] - s['t0']
        if s.get('sweep'): q = sm(.1, .9, u / L) if s['mode'] == 'dark' else np.ones(n); sg_ = 1 if a > 0 else -1; return -a + (2 * a + sg_ * 0) * q + 0 * u, 12 + 0 * u + 40 * np.sin(np.pi * q)      # over the top of you, from one side to the other
        return np.full(n, float(a)), np.full(n, float(e))

    # ------------------------------------------------------------ the sound
    def sound(self):
        E = self.E = EA.Ears(); n = len(self.y0); up = lambda g: np.interp(np.arange(n) / SR, self.tt, g).astype(np.float32)
        def soft(g):      # a gate per hop -> a 9 ms fade per sample that ends on the bar line
            k = np.repeat(g, EA.HOP)[:n]; w = int(.009 * SR); k = np.pad(k, (0, max(0, n - len(k))), mode='edge'); c = np.convolve(np.r_[k, np.full(w, k[-1])], np.ones(w) / w)[w - 1:w - 1 + n]; return c.astype(np.float32)
        step = lambda f: soft_(np.array([f(s) for s in self.sec], float), [s['t0'] for s in self.sec], n)
        two = E.render(self.y2[:, 0], -30, 0) + E.render(self.y2[:, 1], 30, 0); two *= step(lambda s: s['mode'] == 'two')[:, None]; vo = self.star; ha = [p for p in self.P if p.startswith('hats')]
        for m, gone in (('walk', vo), ('walk2', vo + ha)):
            if any(s['mode'] == m for s in self.sec): x = self.y2 - sum(self.P[p] for p in gone)[:, None]; two += (E.render(x[:, 0], -30, 0) + E.render(x[:, 1], 30, 0)) * step(lambda s: .5 * (s['mode'] == m))[:, None]
        many = np.zeros((n, 2), np.float32); sect = np.zeros((6, n), np.float32); ax = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
        self.lev = {}
        for p in self.P:
            kd = p.rstrip('0123456789'); g = step(lambda s: {'two': 0, 'walk': p in vo, 'walk2': p in vo + ha, 'dark': kd in s.get('set', ())}.get(s['mode'], 1)); x = self.P[p] * g * (step(lambda s: 1.5 if s['mode'].startswith('walk') else 1.0) if p in vo + ha else 1); many += E.render(x, self.az[p], self.el[p]); u = EA.unit(self.az[p], self.el[p])
            for k in range(6): sect[k] += x * up(np.maximum(0, u @ ax[k]) ** 2)
            self.lev[p] = x
        # the small room round either version: the first echo off each side, and a short tail that differs at the two ears
        ir = np.zeros((6, int(.42 * SR), 2)); rng = np.random.default_rng(11); q = np.arange(ir.shape[1]) / SR
        for k, (d, a, e) in enumerate(((.0098, 90, 0), (.0117, -90, 0), (.0083, 0, 85), (.0061, 180, -38), (.0142, 0, 6), (.0171, 180, 6))): z = np.zeros(ir.shape[1], np.float32); z[int(d * SR)] = .30; ir[k] += E.render(z, a, e); z[:] = 0; z[int(d * 1.9 * SR)] = .15; ir[k] += E.render(z, -a + 25, e * .5)
        tail = rng.normal(0, 1, (ir.shape[1], 2)) * np.exp(-6.9 * q / .38)[:, None] * np.clip((q - .014) / .02, 0, 1)[:, None]; tail = sg.sosfilt(sg.butter(2, [220, 6500], 'band', fs=SR, output='sos'), tail, axis=0); tail /= np.sqrt((tail ** 2).sum(0)); ir += tail[None] * .13
        hp = sg.butter(2, 160, 'high', fs=SR, output='sos'); wet = lambda S_: sg.sosfilt(hp, sum(np.stack([sg.fftconvolve(S_[k], ir[k][:, c])[:n] for c in (0, 1)], 1) for k in range(6) if np.abs(S_[k]).max() > 1e-6), axis=0)
        s2 = np.zeros((6, n), np.float32); w2 = step(lambda s: s['mode'] == 'two'); f = np.array([max(0, float(EA.unit(30, 0) @ ax[k])) ** 2 for k in range(6)]); fl = np.array([max(0, float(EA.unit(-30, 0) @ ax[k])) ** 2 for k in range(6)])
        for k in range(6): s2[k] = (self.y2[:, 0] * fl[k] + self.y2[:, 1] * f[k]) * w2
        for m, gone in (('walk', vo), ('walk2', vo + ha)):
            if any(s['mode'] == m for s in self.sec): x = (self.y2 - sum(self.P[p] for p in gone)[:, None]) * step(lambda s: .5 * (s['mode'] == m))[:, None]; [s2.__setitem__(k, s2[k] + x[:, 0] * fl[k] + x[:, 1] * f[k]) for k in range(6)]
        A = two + wet(s2) * (np.abs(two).max() > 0); B = many + wet(sect)
        # one tone for both: each is given the song's own long-term spectrum (thirds of an octave, 5 dB at most, the same at both ears)
        only = lambda s: s['mode'] not in ('dark',); mask = step(only); self.tone = {}
        def match(Y, ref, name):
            f, a = sg.welch(Y, SR, nperseg=8192, axis=0); _f, b = sg.welch(ref, SR, nperseg=8192, axis=0); a, b = a.sum(1), b.sum(1); c = np.geomspace(45, 15000, 26); g = np.array([10 * math.log10((b[(f > x / 1.13) & (f < x * 1.13)].mean() + 1e-15) / (a[(f > x / 1.13) & (f < x * 1.13)].mean() + 1e-15)) for x in c]); mid = np.median(g[(c > 200) & (c < 4000)]); g = np.clip(g - mid, -5, 5); g = np.convolve(np.pad(g, 1, mode='edge'), [.25, .5, .25], 'valid'); self.tone[name] = float(np.abs(g).max()); h = sg.firwin2(2047, np.r_[0, c, SR / 2] / (SR / 2), 10 ** (np.r_[g[0], g, g[-1]] / 20)); return sg.fftconvolve(Y, h[:, None], axes=0)[1023:1023 + n]
        w2_ = step(lambda s: s['mode'] == 'two'); wn = step(lambda s: s['mode'] not in ('two', 'dark')); A = match(A, self.y2 * step(lambda s: s['mode'] == 'two')[:, None], 'two') if any(s['mode'] in ('two',) for s in self.sec) and not any(s['mode'].startswith('walk') for s in self.sec) else A; full = A + (match(B, self.y2 * wn[:, None], 'many') if not any(s['mode'].startswith('walk') for s in self.sec) else B)
        # every section at the loudness the song has there
        gains = []; self.match = []
        for s in self.sec: i, j = int(s['t0'] * SR), int(s['t1'] * SR); a, b = lk(full[i:j]), lk(self.y2[i:j]); gains.append(10 ** ((b - a - (4.0 if s['mode'] == 'dark' else 0)) / 20))
        for go in range(4):      # the limiter takes more off some sections than others: measured after it, and evened out
            y = full * soft_(np.array(gains), [s['t0'] for s in self.sec], n)[:, None]; e = int(.05 * SR); y[-e:] *= np.linspace(1, 0, e)[:, None]; self.audio = SND.finish(y, -11.5); self.gains = gains
            off = np.array([lk(self.audio[int(s['t0'] * SR):int(s['t1'] * SR)]) - lk(self.y2[int(s['t0'] * SR):int(s['t1'] * SR)]) + (4.0 if s['mode'] == 'dark' else 0) for s in self.sec]); 
            if np.ptp(off) < .1: break
            gains = [g * 10 ** ((off.min() - o) / 20) for g, o in zip(gains, off)]
        self.match = [(s['mode'], round(lk(self.audio[int(s['t0'] * SR):int(s['t1'] * SR)]) - lk(self.y0[int(s['t0'] * SR):int(s['t1'] * SR)]), 2)) for s in self.sec]
        # what the picture follows, a value a frame
        k = SR / FPS; fr = lambda x: np.array([math.sqrt(float(np.mean(np.square(x[int(i * k):int(i * k) + int(k * 1.3)]))) + 1e-12) if int(i * k) < n else 0 for i in range(self.n + 1)]); self.lv = {}
        for p, x in self.lev.items(): v = fr(x); self.lv[p] = np.clip(v / (np.percentile(fr(self.P[p]), 95) + 1e-6), 0, 1.3)
        ea = np.stack([fr(self.audio[:, 0]), fr(self.audio[:, 1])]); self.ear = np.clip(ea / np.percentile(ea, 96), 0, 1.2); pr = np.stack([fr(self.y2[:, c]) for c in (0, 1)]); self.pair = np.clip(pr / np.percentile(pr, 96), 0, 1.2); self.kicks = np.array([t for t in self.on.get('kick', [])])

    # ------------------------------------------------------------ the picture
    def section(self, t): return max(0, min(len(self.sec) - 1, sum(t >= s['t0'] - 1e-6 for s in self.sec) - 1))
    def at(self, d, t): return float(np.interp(t, self.tt, d))
    @staticmethod
    def place(az, el, grow=1.0): u = EA.unit(az, el) * v3(1, 1, -1); r = 1 / math.sqrt((u[0] / 1.95) ** 2 + (u[1] / 2.15) ** 2 + (u[2] / (2.75 if u[2] < 0 else 2.25)) ** 2); return v3(0, 1.45, 0) + u * r * grow

    def shown(self, k, t):
        """What stands in section k: [(key, kind, names of the parts in it, family)]."""
        s = self.sec[k]; m = s['mode']; one = lambda p: (p, p.rstrip('0123456789'), [p], self.fam[p]); pair = [('L', 'pair', ['L'], 'rest'), ('R', 'pair', ['R'], 'rest')]
        if m == 'two': return pair
        if m == 'few': return [(kd, kd, [p for p in self.P if p.rstrip('0123456789') == kd], PA.KIND[kd]) for kd in self.kinds]
        if m in ('walk', 'walk2'): return pair + [('star', 'voice', self.star, self.fam[self.star1])] + ([one(p) for p in self.P if p.startswith('hats')] if m == 'walk2' else [])
        return [one(p) for p in self.P]

    def count(self, k):
        """The number on the wall: how many directions are being rendered just then, each with its own sound."""
        s = self.sec[k]; return len(self.shown(k, 0))

    def words(self, k, t):
        s = self.sec[k]; m = s['mode']; n = self.count(k)
        if m == 'dark': return '?', 'WHERE IS IT'
        if m == 'there': return 'THERE', None
        return str(n), 'SPEAKERS'

    def caption(self, k, t):
        s = self.sec[k]; m = s['mode']; u = (t - s['t0']) / (self.spb * 4); N = self.N; first = k == 0
        two = [c for c in range(k + 1) if self.sec[c]['mode'] == 'two']
        if self.game == 'count':
            if first: return 'headphones on' if u < 1 else 'this is what|you are used to'
            if m == 'two': return ['', 'back to 2.|where did it go?', '2 again. sorry'][min(2, len(two) - 1)]
            if m == 'few': return 'every part gets|its own speaker'
            if m == 'all': return 'some of them|are behind you' if u < 1.6 else ('now follow the hats' if any(p.startswith('hats') for p in self.P) else 'and they swap places')
            if u < 1.1: return 'and now they move'
            if u < 2.8: return 'the singer is being|carried round you' if self.sings else 'one of them is being|carried round you'
            return ['this was one song,|the whole time', 'still the same song'][self.say]
        if self.game == 'circle':
            if first: return 'headphones on.|someone is about to get up'
            if m == 'walk': return ('the singer is walking|round you' if self.sings else 'one of them is walking|round you') if u < 1.4 else 'right behind you'  if u < 2.4 else 'and back again'
            if m == 'walk2': return 'the hats go|the other way' if any(p.startswith('hats') for p in self.P) else 'and faster,|the other way'
            if m == 'two': return 'everybody, sit down'
            return 'no. everybody up' if u < 1.3 else 'all %d of them' % self.count(k) if u < 2.6 else ['one song,|the whole time', 'do not turn around'][self.say]
        if first: return 'headphones on.|close your eyes'
        if m == 'dark': last = not any(x['mode'] == 'there' for x in self.sec[k:]); return 'last one. point at|%s' % s['who'] if last else ('it moves. follow|%s' if s.get('sweep') else 'point at|%s') % s['who']
        if m == 'there': return 'open. it went right|over your head' if s.get('sweep') else 'open. were you|pointing there?'
        return 'now all of it' if u < 1 else 'every part has|its own place'

    def sky(self, k):
        s = self.sec[k]; W_ = LOOKS[self.look][0]
        if s['mode'] == 'two': return INDOORS
        if s['mode'].startswith('walk'): return WORLDS[W_[0 if s['mode'] == 'walk' else 1]]
        if s['mode'] == 'dark': return NIGHT
        if s['mode'] == 'orbit': return self.tour(s)[0][1]
        j = [i for i, x in enumerate(self.sec) if x['mode'] not in ('two', 'dark')].index(k); return WORLDS[W_[j % 3]]

    def tour(self, s):
        """The last round goes through every world: [(bar it starts on, world)], a new one on each of the last three bar lines, space at the end."""
        W_ = LOOKS[self.look][0]; n = s['b1'] - s['b0']; new = TOUR[self.look]; at = [(0, W_[2]), (n - 3, new[0]), (n - 2, new[1]), (n - 1, 'space')]
        if n > 5: at.insert(1, (n - 5, W_[0]))
        return [(b, WORLDS[w]) for b, w in at]

    def camera(self, k, u, t):
        """From behind, always: yaw stays within 50 degrees of straight behind the listener, so left on screen is left in the ears."""
        s = self.sec[k]; m = s['mode']; L = s['t1'] - s['t0']; x = u / L; sd = 1 if k % 2 else -1; b = u / self.spb
        if m == 'two': return (sd * (24 - 34 * x), 13 + 5 * x, 7.6 - 2.0 * x if k == 0 else 6.9 - 1.2 * x, 47, 1.75, 0)
        if m == 'few': return (sd * (-40 + 72 * sm(0, 1, x)), 12 + 16 * math.sin(math.pi * x), 7.4 - .7 * x, 50, 1.75, sd * .05 * math.sin(math.pi * x))
        if m in ('all', 'there'): return (sd * (44 - 86 * sm(0, 1, x)), 30 - 24 * sm(0, 1, x), 8.1 - 1.5 * math.sin(math.pi * x), 52, 1.8, -sd * .06 * math.sin(math.pi * x))
        if m in ('walk', 'walk2'): return (sd * (34 - 60 * x), 17 + 9 * math.sin(math.pi * 2 * x), 7.2 - .6 * math.sin(math.pi * x), 48, 1.55, 0)
        if m == 'dark': return (sd * (-26 + 46 * x), 12 + 14 * x, 7.7 - .9 * x, 49, 1.7, 0)
        n = (s['b1'] - s['b0']); return (48 * math.sin(2 * math.pi * x * 1.25), 14 + 24 * math.sin(math.pi * x * 2.0) ** 2, 8.3 - 2.3 * math.sin(math.pi * 2 * x) ** 2 + 1.0 * sm(.86, 1, x), 53, 1.85, .10 * math.sin(2 * math.pi * x * 1.25 + 1))

    def frame(self, i):
        import scene as S, actors as A
        G = self.G = getattr(self, 'G', None) or S.Stage((W // 2, H // 2) if os.environ.get('CQ_SURROUND_SMALL') else (W, H)); G.begin(); t = i / FPS; k = self.section(t); s = self.sec[k]; m = s['mode']; u = t - s['t0']; beat = float(np.interp(t, self.beats, np.arange(len(self.beats)))); bk = (1 - (beat % 1)); pulse = math.exp(-5 * (beat % 1)); fam = FAMILY[LOOKS[self.look][2]]; f = min(self.n, i); prev = self.sec[k - 1] if k else s; q = float(sm(0, .30, u)) if k else 1.0
        # the world we are in, and the one we are leaving
        w = {a: b * q + self.sky(max(0, k - 1))[a] * (1 - q) for a, b in self.sky(k).items()}; w['kind'] = self.sky(k)['kind']; since = u
        if m == 'orbit':      # and on through the others, one a bar at the end
            T_ = [(float(self.beats[(s['b0'] + b) * 4]), x) for b, x in self.tour(s)]; j = max(0, sum(t >= a - 1e-6 for a, _x in T_) - 1)
            if j: since = t - T_[j][0]; q = float(sm(0, .25, since)); w = {a: b * q + T_[j - 1][1][a] * (1 - q) for a, b in T_[j][1].items()}; w['kind'] = T_[j][1]['kind']
        inroom = lambda x: x['mode'] == 'two' or x['mode'].startswith('walk') and False
        rq = (0.0 if k == 0 else 1 - out_(u / .34) if inroom(s) else out_(u / 1.5) if inroom(prev) else 1.0); rq = rq if inroom(s) or inroom(prev) else 1.0; w['wave'] *= 1.0; lift = 0.0; b_ = u / self.spb
        if m == 'orbit': lift = 2.6 * float(sm(1, 7, b_)) + .16 * math.sin(t * 2)
        # camera: each section's own move, a fast swing into it, a push on the beat
        c1 = np.array(self.camera(k, u, t), float); e = float(out_(u / .55)) if k else 1.0
        if e < 1: c0 = np.array(self.camera(k - 1, prev['t1'] - prev['t0'], t), float); c1 = c0 + (c1 - c0) * e
        yaw, pit, dist, fov, ty, roll = c1; yaw = np.clip(yaw, -50, 50); dist *= 1 - .022 * pulse; dist += .9 * math.exp(-since * 5) * (k > 0) * (m != 'two'); a, p_ = math.radians(yaw), math.radians(pit); tgt = v3(0, ty + .1, -.35); eye = tgt + dist * v3(math.sin(a) * math.cos(p_), math.sin(p_), math.cos(a) * math.cos(p_)) + .03 * v3(math.sin(t * 1.3), math.sin(t * 1.7 + 1), 0); shake = .05 * math.exp(-u * 7) * (k > 0); eye += shake * v3(math.sin(t * 71), math.cos(t * 83), 0)
        lights, ripples = [], []; floor = -lift; col = lambda fm: fam[fm]; dark = m == 'dark'
        # rings in the ground from every kick
        for x in self.kicks[(self.kicks <= t) & (self.kicks > t - 1.1)][-8:]: d = t - x; ripples.append((1.2 + 7.5 * d, .16 * math.exp(-2.6 * d) * (0 if m == 'two' or dark else 1), 0, 0))
        # the listener
        head = v3(0, 1.45, 0); look = LOOKS[self.look][1]; G.add('disc', S.T(0, -.02 - .10 * (lift > 0), 0) @ S.Sc(1.25, .03 + .10 * min(1, lift), 1.25), look[1], rough=.95, pattern=2); A.stool(G, np.eye(4), look[0]); nod = .13 * pulse; arms = None
        if m == 'orbit': up = float(sm(3, 5, b_)); y = 1.9 + .13 * math.sin(beat * math.pi); arms = tuple(v3(sx * (.27 + .28 * up), .78 + (y - .78) * up, -.46 + .40 * up + .10 * math.sin(beat * math.pi + sx)) for sx in (-1, 1))
        if m in ('dark', 'there') or self.game == 'point' and m == 'two' and k: pass
        if m == 'dark': z = beat * .8; g = v3(math.sin(z) * .62, 1.15 + .15 * math.sin(z * 1.7), -math.cos(z) * .5); arms = ((-.27, .78, -.46), tuple(v3(.30, 1.12, 0) + g * v3(.8, .5, .8)))      # one arm out, sweeping, not knowing
        if m == 'there': pa, pe = self.spot(s, np.array([9.])); d = self.place(float(pa[0]), float(pe[0])) - head; d = d / np.linalg.norm(d); r_ = float(out_(u / .25)); tgt_h = v3((.27 if d[0] >= 0 else -.27), 1.08, 0) + d * .60; home = v3(.27 if d[0] >= 0 else -.27, .78, -.46); h_ = home + (tgt_h - home) * r_; arms = ((-.27, .78, -.46), tuple(h_)) if d[0] >= 0 else (tuple(h_), (.27, .78, -.46))
        gl = col('voice'); ear = self.ear[:, f] * (0 if dark else 1); hp = A.person(G, np.eye(4), self.lead, nod=nod, lean=.04 * pulse, arms=arms, ears=ear if not dark else (.25, .25), glow=gl, shut=self.game == 'point' and m in ('two', 'dark')); lights.append((hp + v3(0, .5, .6), tuple(.25 * v for v in w['key'])))
        A.room(G, rq, look, t, self.seed % 97, pulse)
        if rq < .9: g_ = 1 - rq; lights.append((v3(-1.7, 2.9, -1.6), tuple(v * 3.2 * g_ for v in (1, .72, .42)))); y = 3.0 + 9 * rq; G.add('rod', S.rod((-1.7, y, -1.6), (-1.7, y + 3, -1.6), .012), (.02, .02, .02)); G.add('cone', S.T(-1.7, y, -1.6) @ S.Sc(.42, .8, .42), (1, .55, .2), emit=.5); G.add('ball', S.T(-1.7, y - .06, -1.6) @ S.Sc(.12), (1, .85, .6), emit=5)
        # the speakers of this section, arriving; those of the last one, leaving
        cur = self.shown(k, t); n = len(cur)
        def one(key, kind, names, fm, tt, sec, j, scale, leaving=False):
            md = sec['mode']; c = col(fm); hit = 0.0; lev = 0.0
            if key in ('L', 'R'):
                sx = -1 if key == 'L' else 1; p = self.place(30 * sx, 0) * v3(1, 1, 1) + v3(0, -.42, 0); lev = float(self.pair[0 if sx < 0 else 1, f]); hit = lev * pulse; c = fam['drums'] if sx < 0 else fam['bass']; az = 30 * sx; hop_ = .10 * pulse; p = p + v3(0, hop_, 0); legs = None
            else:
                p0 = names[0]; az = self.at(self.az[p0], tt); el = self.at(self.el[p0], tt); grow = 1.0
                if not leaving: grow = 1 + 5.5 * (1 - float(out_((u - .012 * j) / (.62 * self.spb)))) * (sec['mode'] in ('few', 'all', 'there', 'orbit') and prev['mode'] in ('two', 'dark'))      # in from far away, on the line
                p = self.place(az, el, grow); L_ = [self.lv[q_][f] for q_ in names]; lev = float(max(L_)); on = np.concatenate([self.on[q_] for q_ in names]) if names else np.array([]); d = t - on[(on <= t + .012)]; hit = math.exp(-9 * max(0, float(d.min()))) * min(1, lev * 1.4) if len(d) else 0; legs = None
                if md == 'dark': hit = .10 * pulse; lev = .30 + .55 * pulse; c = (.10, .13, .34); scale *= .74; g_ = PLACE[p0]; p = self.place(g_[0] + 30 * (tt - sec['t0']) / self.spb / 2 * (1 if j % 2 else -1), g_[1])                 # everybody the same: the picture gives nothing away
                if md == 'there' and kind in sec['set']: hit = max(hit, .7); scale *= 1.18
                if md == 'there' and kind not in sec['set']: c = tuple(.55 * v for v in c)
            carried = key == self.star1 and md == 'orbit'; walks = key == 'star' and md.startswith('walk')
            if carried or walks:
                a_ = math.radians(az); R_ = 1.72; b0 = v3(math.sin(a_) * R_, 0, -math.cos(a_) * R_ * 1.12) * (1 if not leaving else 1); fw = v3(math.cos(a_), 0, math.sin(a_)) * (-1 if md == 'orbit' or md == 'walk2' else 1); ph = tt * math.pi / self.spb
                if walks: p = b0 + v3(0, 1.30 + .06 * abs(math.sin(ph)), 0); A.speaker(G, p, head, kind, c, lev, hit, scale * .95, .10 * math.sin(ph), legs=ph)
                else:
                    M = S.T(b0 + v3(0, -.02 - .0 * lift, 0)) @ S.face(-fw); p = b0 + v3(0, 1.98 + .05 * abs(math.sin(ph)), 0); A.speaker(G, p, head, kind, c, lev, hit, scale * .85, .06 * math.sin(ph)); A.person(G, M, self.other, sit=False, step=ph, cans=False, arms=((-.24, 1.60, -.05), (.24, 1.60, -.05)), nod=-.1); G.add('disc', S.T(b0 + v3(0, -.10, 0)) @ S.Sc(.40, .06, .40), c, emit=.5 + hit)
            else:
                st = None if lift > .02 or key in ('L', 'R') or kind == 'hats' or p[1] > 2.6 or md == 'dark' and False else float(sm(.35, .7, (u if not leaving else 0) / self.spb))
                A.speaker(G, p, head, kind, c, lev, hit, scale, .05 * math.sin(t * 2.2 + j) if lift else 0, stand=st, base=floor)
            # what leaves it: rings that cross to the head, and a bright bead to the nearer ear for every hit
            to = head - p; D = np.linalg.norm(to); d_ = to / max(D, 1e-6); F = S.face(d_); r0 = {'kick': .42, 'bass': .44, 'pair': .36, 'voice': .28}.get(kind, .20) * scale
            fire = self.beats[(self.beats <= t) & (self.beats > t - .42)] if key in ('L', 'R') or md == 'dark' else np.concatenate([self.on[q_][(self.on[q_] <= t) & (self.on[q_] > t - .42)] for q_ in names]) if names else []
            fire = [x for x in fire if x >= sec['t0'] - .02]
            for x in fire[-4:]:
                v = min(1, (t - x) / .42); near = p + d_ * (.35 + (D - .75) * v); br = (1 - v) ** 1.2 * (.5 + .7 * min(1, lev + .2)); G.add('thin', S.T(near) @ F @ S.Sc(r0 * (1 - .15 * v) + .03), c, emit=2.0 * br, glow=True)
                v2 = min(1, (t - x) / .20)
                if v2 < 1 and md != 'dark': e_ = head + v3(.33 if p[0] > 0 else -.33, .02, 0); b1 = p + (e_ - p) * v2; G.add('ball', S.T(b1) @ F @ S.Sc(.050, .050, .30), c, emit=3.2, glow=True, soft=True)
            if lev > .05 and md != 'dark': G.add('rod', S.rod(p + d_ * .3, p + d_ * (D - .4), .016 + .03 * lev), c, emit=.22 * lev + .4 * hit, glow=True, soft=True)
            md == 'dark' or lights.append((p + d_ * .55, tuple(v * (.45 * lev + 1.0 * hit) for v in c))); return p
        for j, (key, kind, names, fm) in enumerate(cur):
            born = 1.0 if k == 0 or any(key == x[0] for x in self.shown(k - 1, t)) else float(back((u - .012 * j) / (.55 * self.spb))); one(key, kind, names, fm, t, s, j, max(.02, born))
        if k and u < .26:
            for j, (key, kind, names, fm) in enumerate(self.shown(k - 1, t)):
                if not any(key == x[0] for x in cur): one(key, kind, names, fm, t if key in 'LR' else max(0, s['t0'] - .001), prev, j, max(.02, 1 - u / .26), True)
        # dust, and a burst on the line
        rng = np.random.default_rng(self.seed); Q = rng.uniform(-1, 1, (90, 3)); burst = math.exp(-since * 2.4) * (k > 0 and m != 'dark')
        for j, q_ in enumerate(Q): r_ = 1 + 5.5 * (1 - math.exp(-since * 2.2)) if k else 4.5; P_ = v3(0, 1.8, 0) + q_ * v3(r_, r_ * .7, r_) + .25 * v3(math.sin(t * .7 + j), math.sin(t * .9 + j * 2), math.cos(t * .6 + j)); P_[1] = max(P_[1], .1 + floor); cc = list(fam.values())[j % 4]; G.add('ball', S.T(P_) @ S.Sc(.012 + .030 * burst + .006 * (j % 3)), cc, emit=.7 + 2.6 * burst, glow=True)
        # the number, standing up behind it all
        big, small = self.words(k, t); pop = float(back(u / .30)) if k else 1.0; key = (big, small)
        self.signs = getattr(self, 'signs', {}); im = self.signs.setdefault(key, sign(big, small)); hue = np.array(WALL_SIGN) if not dark else np.array((.5, .6, 1.0)); zf = (tgt - eye) / np.linalg.norm(tgt - eye); xr = np.cross(zf, (math.sin(roll), math.cos(roll), 0)); xr /= np.linalg.norm(xr); yu = np.cross(xr, zf); D = dist + 1.7; th = math.tan(math.radians(fov) / 2); hh = 2 * D * th * (.222 if small else .125); wd = hh * im.shape[1] / im.shape[0]; at_ = eye + D * (zf + yu * th * (.375 if small else .42) + xr * th * W / H * .30 * math.sin(math.radians(yaw)) * -1); Mb = np.eye(4); Mb[:3, 0], Mb[:3, 1], Mb[:3, 2], Mb[:3, 3] = xr, yu, -zf, at_
        Ms = Mb @ S.Ry(.22 * math.sin(t * 1.1)) @ S.Rz(.03 * math.sin(t * 1.7)) @ S.Sc(max(.01, pop) * (1 + .06 * pulse)); side = np.array(col('drums') if not dark else (.1, .1, .3)) * .55
        for q_ in range(7, 0, -1): G.sign(key, im, Ms @ S.T(.020 * q_, -.020 * q_, -.022 * q_), wd, hh, tuple(side * (.35 + .09 * (7 - q_))))
        G.sign(key, im, Ms, wd, hh, tuple(hue * (.95 + .20 * pulse + .8 * math.exp(-u * 4) * (k > 0))))
        img = G.draw(eye, tgt, fov, w, lights, ripples, t, roll=roll, expo=1.05 if not dark else .95, ca=.0015 + .006 * math.exp(-u * 6) * (k > 0), floor=floor)
        if img.shape[1] != W: img = cv2.resize(img, (W, H))
        return self.letter(img, k, t)

    # ------------------------------------------------------------ words on the glass
    def letter(self, im, k, t):
        from PIL import Image, ImageDraw, ImageFont, ImageFilter
        if not hasattr(self, 'tc'): self.tc = {}; self.ft = lambda n, z: ImageFont.truetype(os.path.join(REPO, 'fonts', n), z)
        cap = self.caption(k, t)
        def plate(kind, txt):
            if (kind, txt) in self.tc: return self.tc[kind, txt]
            m = Image.new('L', (W, 330 if kind == 'cap' else 190), 0); d = ImageDraw.Draw(m)
            if kind == 'cap':
                ls = txt.split('|'); z = 74
                while max(d.textlength(l, font=self.ft('Montserrat-ExtraBold.ttf', z)) for l in ls) > 850: z -= 2
                [d.text((496 if False else 540, 90 + 88 * j + (44 if len(ls) == 1 else 0)), l, font=self.ft('Montserrat-ExtraBold.ttf', z), fill=255, anchor='mm') for j, l in enumerate(ls)]
            else: d.text((540, 52), self.song['title'], font=self.ft('Montserrat-ExtraBold.ttf', 60), fill=255, anchor='mm'); d.text((540, 112), 'Close Quarters', font=self.ft('Montserrat-ExtraBold.ttf', 36), fill=235, anchor='mm')
            a = np.asarray(m, np.float32) / 255; sh = np.asarray(m.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(9)), np.float32) / 255; self.tc[kind, txt] = (a[..., None], np.minimum(1, sh * 1.25)[..., None]); return self.tc[kind, txt]
        im = im.copy()
        for kind, txt, y in (('title', '', 228), ('cap', cap, 1298)):
            if kind == 'cap' and not txt: continue
            a, sh = plate(kind, txt); z = im[y:y + len(a)].astype(np.float32); z *= 1 - .62 * sh; z = z * (1 - a) + 255 * np.array([1., .97, .90]) * a; im[y:y + len(a)] = np.clip(z, 0, 255).astype(np.uint8)
        return im


NIGHT = world((.001, .0015, .010), (.004, .004, .020), (.3, .6, -1), (.4, .5, .9), .001, (.10, .13, .26), (.030, .036, .080), (.012, .012, .03), (.006, .007, .018), (.014, .016, .036), (.3, .4, 1), stars=.35, fog=.004, key_dir=(.2, .8, .6))
hash_ = lambda p: sum(map(ord, p)) + len(p)
# (mode, bars, more): the longest plan that fits 28 seconds at the song's tempo is used
PLANS = {'count': [[('two', 2), ('few', 2), ('two', 1), ('all', 3), ('two', 1), ('orbit', 5)], [('two', 2), ('few', 2), ('two', 1), ('all', 3), ('two', 1), ('orbit', 7)], [('two', 1), ('few', 2), ('two', 1), ('all', 3), ('two', 1), ('orbit', 4)]],
         'circle': [[('two', 2), ('walk', 3), ('walk2', 3), ('two', 1), ('orbit', 5)], [('two', 2), ('walk', 4), ('walk2', 3), ('two', 1), ('orbit', 7)], [('two', 1), ('walk', 3), ('walk2', 2), ('two', 1), ('orbit', 4)]],
         'point': [[('two', 1), ('dark', 2), ('there', 1), ('dark', 2), ('there', 1), ('dark', 2, {'sweep': 1}), ('there', 1), ('all', 2), ('dark', 2)], [('two', 2), ('dark', 2), ('there', 2), ('dark', 2), ('there', 2), ('dark', 2, {'sweep': 1}), ('there', 2), ('all', 2), ('dark', 2)], [('two', 1), ('dark', 2), ('there', 1), ('dark', 2, {'sweep': 1}), ('there', 1), ('all', 2), ('dark', 2)]]}


def soft_(v, t0, n, w=.008):
    """A value a section -> a value a sample, going over in the 8 ms before each line."""
    g = np.full(n, v[0], np.float32); w = int(w * SR)
    for a, b, t in zip(v[:-1], v[1:], t0[1:]): i = int(t * SR); g[i:] = b; g[max(0, i - w):i] = np.linspace(a, b, w)[-min(w, i):]
    return g


KW = np.vstack([sg.butter(2, 38, 'high', fs=SR, output='sos'), sg.butter(1, 1500, 'high', fs=SR, output='sos')])
def lk(y):
    """Loudness (dB, both ears summed) through a K-weighting: a 38 Hz high-pass and 4 dB more above 1.5 kHz (BS.1770's shape)."""
    a = sg.sosfilt(KW[:1], y, axis=0); a = a + .585 * sg.sosfilt(KW[1:], a, axis=0); return 10 * math.log10(float(np.mean(a ** 2, axis=0).sum()) + 1e-12)


def sign(big, small):
    from PIL import Image, ImageDraw, ImageFont
    f = lambda n, z: ImageFont.truetype(os.path.join(REPO, 'fonts', n), z); m = Image.new('L', (1024, 1000 if small else 560), 0); d = ImageDraw.Draw(m); z = 860
    while d.textlength(big, font=f('Anton-Regular.ttf', z)) > 960: z -= 10
    b = d.textbbox((512, 0), big, font=f('Anton-Regular.ttf', z), anchor='ma'); hh = b[3] - b[1]; y = ((790 if small else 560) - hh) / 2 - b[1]; d.text((512, y), big, font=f('Anton-Regular.ttf', z), fill=255, anchor='ma')
    if small:
        q = 190
        while d.textlength(small, font=f('Anton-Regular.ttf', q)) > 760: q -= 4
        d.text((512, 895), small, font=f('Anton-Regular.ttf', q), fill=255, anchor='mm')
    return np.asarray(m)


def report(R):
    y = R.audio; mono = y.mean(1); r = {}; r['split left over dB'] = round(R.split_err, 1); r['loudness against the song, by section dB'] = R.match; r['LUFS, peak'] = SND.lufs(y); r['speakers'] = [(s['mode'], R.count(k)) for k, s in enumerate(R.sec)]
    m = {}
    for a, b in ((60, 150), (150, 400), (400, 1500), (1500, 6000), (6000, 14000)): f = sg.butter(4, [a, b], 'band', fs=SR, output='sos'); s, z = sg.sosfilt(f, y, axis=0), sg.sosfilt(f, R.y0, axis=0); q = lambda v: PA.db(PA.rms(v.mean(1))) - 10 * math.log10(np.mean(v ** 2) + 1e-14); m['%d-%d' % (a, b)] = (round(q(s), 1), round(q(z), 1))
    r['folded to mono, dB lost: ours, the master'] = m
    hi = sg.sosfilt(sg.butter(4, 1500, 'high', fs=SR, output='sos'), y, axis=0)
    for s in R.sec:
        z = hi[int(s['t0'] * SR):int(s['t1'] * SR)]; w = SR // 20; z = z[:len(z) // w * w].reshape(-1, w, 2); e = 10 * np.log10((z ** 2).mean(1) + 1e-9); q = 10 ** (e.sum(1) / 20); r.setdefault('how far the two ears differ over 1.5 kHz, dB, by section (mean of |left - right|)', []).append((s['mode'], round(float((np.abs(e[:, 0] - e[:, 1]) * q).sum() / q.sum()), 1)))
    for k, s in enumerate(R.sec): i, j = int(s['t0'] * SR), int(s['t1'] * SR); L, Q = y[i:j].T; r.setdefault('left-right correlation', []).append((s['mode'], round(float(np.corrcoef(L, Q)[0, 1]), 2)))
    return r


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); R = Show(song_dir, seed); info = dict(t0=round(R.t0, 3), t1=round(R.t0 + R.dur, 3), speakers=R.N, source=R.source, notes=R.notes, sections=[(s['mode'], round(s['t0'], 3), R.count(k)) for k, s in enumerate(R.sec)])
    if '--report' in sys.argv: print(json.dumps(report(R), indent=1, default=float))
    if '--audio' in sys.argv: sf.write(sys.argv[sys.argv.index('--audio') + 1], R.audio, SR); return
    if '--frames' in sys.argv:
        a = sys.argv[sys.argv.index('--frames') + 1]; fr = [int((s['t0'] + q * (s['t1'] - s['t0'])) * FPS) for s in R.sec for q in ((.06, .6) if s['mode'] in ('two', 'dark', 'there') else (.05, .3, .6, .9))] if a == 'auto' else [int(x) for x in a.split(',')]
        ims = [cv2.resize(R.frame(min(R.n - 1, f)), (360, 640), interpolation=cv2.INTER_AREA) for f in fr]; per = min(8, len(ims)); ims += [ims[0] * 0] * (-len(ims) % per); cv2.imwrite(out, np.vstack([np.hstack(ims[j:j + per]) for j in range(0, len(ims), per)])[..., ::-1]); print('sheet', out, '%.1f s' % R.dur, info, K.record()['knobs']); return
    tmp = tempfile.mkdtemp(prefix='surround-'); wav = os.path.join(tmp, 'a.wav'); sf.write(wav, R.audio, SR)
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(R.n): p.stdin.write(R.frame(i).tobytes())
    p.stdin.close(); p.wait(); os.remove(wav); os.rmdir(tmp)
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(K.record(), plan=info), f)
    print('done', out, K.record()['knobs'], '%.1f s' % R.dur)


if __name__ == '__main__': main()
