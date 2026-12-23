#!/usr/bin/env python3
"""@nyc.daily.aesthetic, style `held` (2026-12-22): "the whole L train in 20 seconds", and it gets held at Bedford.

    python studio/held_video.py SONG_DIR SEED OUT.mp4            (always Subway Maintenance: the title is the punchline)
    python studio/held_video.py SONG_DIR SEED SHEET.png --frames 0,200,500

One line as a model cut open along the track (studio/animkit/skills/held/held.html): the city above, the tunnel, the river. The real stops in
order, spaced by the real weekday timetable (the median of the L's 245 weekday trips to 8 Av in studio/data/nyc/subway.npz, MTA GTFS 2026-07-31:
37 minutes, 28 of them to Bedford), squeezed so that the ride would take 20.0 seconds, each stop on the song's half-beat. At Bedford Av the train
is held: the song stops dead, the clock does not. The clock passes zero, the platform sign counts up, a pigeon walks past the train, and then the
train and the song go on from the exact place they stopped. The last stop is the word "train" in the song's own line, "hop off the L train".

The song's grid is measured here, not read from song.json: its beat_times (119 BPM, "tracked", R .16) are wrong. The drums sit on 90.00 BPM
with the first beat at .119 s, the whole song long (473 onsets; coherence .82 to .98 at the sixteenth in every 12 s stretch but two).
"""
import json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); sys.path.insert(0, HERE)
import knobs as K
FPS, SR = 30, 48000
SLUG, BPM, PHASE = 'subway-maintenance', 90.0, .119; BEAT = 60 / BPM

# name, where the track is (grade / el / sub), from the MTA's own station list; New Lots to Broadway Junction stand on the viaduct
L = [('Canarsie-Rockaway Pkwy', 'grade'), ('E 105 St', 'grade'), ('New Lots Av', 'el'), ('Livonia Av', 'el'), ('Sutter Av', 'el'), ('Atlantic Av', 'el'),
     ('Broadway Junction', 'el'), ('Bushwick Av-Aberdeen St', 'sub'), ('Wilson Av', 'sub'), ('Halsey St', 'sub'), ('Myrtle-Wyckoff Avs', 'sub'), ('DeKalb Av', 'sub'),
     ('Jefferson St', 'sub'), ('Morgan Av', 'sub'), ('Montrose Av', 'sub'), ('Grand St', 'sub'), ('Graham Av', 'sub'), ('Lorimer St', 'sub'), ('Bedford Av', 'sub'),
     ('1 Av', 'sub'), ('3 Av', 'sub'), ('14 St-Union Sq', 'sub'), ('6 Av', 'sub'), ('8 Av', 'sub')]
# Flushing-bound, as the timetable has it: 52 St and 69 St are skipped from 2026-05-25 through 2027 while they are rebuilt (secretnyc.co/7-train-service-changes-disruptions-through-2027;
# the MTA's September 2026 slides for Queens CB2 say Q3 2027), so they go by unlit, with "skipped" beside the name. Order: mta.info/maps/subway-line-maps/7-line
S7 = [('34 St-Hudson Yards', 'sub'), ('Times Sq-42 St', 'sub'), ('5 Av', 'sub'), ('Grand Central-42 St', 'sub'), ('Vernon Blvd-Jackson Av', 'sub'), ('Hunters Point Av', 'sub'),
      ('Court Sq', 'el'), ('Queensboro Plaza', 'el'), ('33 St-Rawson St', 'el'), ('40 St-Lowery St', 'el'), ('46 St-Bliss St', 'el'), ('61 St-Woodside', 'el'), ('74 St-Broadway', 'el'),
      ('82 St-Jackson Hts', 'el'), ('90 St-Elmhurst Av', 'el'), ('Junction Blvd', 'el'), ('103 St-Corona Plaza', 'el'), ('111 St', 'el'), ('Mets-Willets Point', 'el'), ('Flushing-Main St', 'sub')]
NIGHTS = {'L': dict(line='L', col='#7c858c', lit='#e8ecf2', dest='8 Av', stops=L, ends=((2.8, -6.5), (-5.7, 3.8)), at='Bedford Av', secs=20,
                    run=23, wait=8, after=[6, 7.5, 9, 10, 12], resume=41.452,                # beats to the hold, beats held, the stops after it; where the song stops and goes on
                    say=[(1.0, 4.3, ['we are being held momentarily']), (4.8, 7.8, ['because of train traffic', 'ahead of us'])],
                    board=[(-99, '1 min'), (1.5, '2 min'), (4.0, '3 min'), (6.0, '5 min')],
                    sing=[('hop', 48.33), ('off', 48.59), ('the', 48.75), ('L', 49.03), ('train', 49.15)]),
          # `soon`: made only when CQ_KNOBS asks for it, until Dylan has seen a sample; then take the two words out and the nightly picks it up (nightly.held_ok)
          '7': dict(soon=True, line='7', col='#9a38a1', lit='#f0b8f4', dest='Flushing', stops=S7, at='Flushing-Main St', secs=20)}


def timetable(ends, n):
    """Minutes from the first stop, the median of every weekday trip that runs the whole way."""
    z = np.load(os.path.join(HERE, 'data', 'nyc', 'subway.npz')); idx, sh, pi, P, tm = (z[k] for k in ('idx', 'shape', 'pidx', 'pts', 'tm')); T = []
    for i in np.flatnonzero(np.diff(idx) == n):
        k = int(sh[i]); a, b = P[pi[k]], P[pi[k + 1] - 1]
        if np.hypot(*(a - ends[0])) < .3 and np.hypot(*(b - ends[1])) < .3: v = tm[idx[i]:idx[i + 1]]; T.append(v - v[0])
    return np.median(np.array(T), 0), len(T)


class Ride:
    def __init__(self, seed, night='L'):
        r = self.r = random.Random(seed * 6007 + 11); self.night = night; G = self.G = NIGHTS[self.night]; st = G['stops']; self.seed = seed
        tt, self.trips = timetable(G['ends'], len(st)); h = [s[0] for s in st].index(G['at']); self.h = h
        at = [0.0]
        for q in range(1, h + 1): at.append(min(G['run'] - (h - q) * 1.0 - (.5 if q < h else 0), max(at[-1] + 1, round(float(tt[q] / tt[h]) * G['run'] * 2) / 2)))           # to the half-beat, and never under a beat
        self.bt = at + [G['run'] + G['wait'] + a for a in G['after']]              # each stop's beat
        self.held = (G['run'], G['run'] + G['wait']); self.arrive = self.bt[-1]; self.dur = self.arrive * BEAT + 2.4; self.n = int(round(self.dur * FPS)); self.t0 = G['resume'] - G['run'] * BEAT
        self.move(); self.film()

    # ---- where the nose of the train is, metres, at every sixtieth of a second
    def move(self):
        G = self.G; fine = np.arange(0, self.dur + 1, 1 / 240); b = fine / BEAT; a, z = self.held; bt = self.bt
        v = np.full(len(b), 31.0); v[(b > bt[6] + .1) & (b < bt[7])] = 52                                                                # metres a beat; down the ramp the model needs room
        s = lambda x, y, q: (lambda u: u * u * (3 - 2 * u))(np.clip((q - x) / (y - x), 0, 1))
        v = np.where(b < a, v * (1 - s(a - .8, a, b)), np.where(b < z, 0, 26 * s(z - .02, z + .9, b) * (1 - s(self.arrive - 1.3, self.arrive, b))))
        v = np.convolve(np.r_[np.full(30, v[0]), v, np.full(30, v[-1])], np.ones(25) / 25, 'same')[30:-30]; v[(b >= a) & (b < z - .02)] = 0; v[b > self.arrive] = 0
        x = np.cumsum(v) / 240 / BEAT; self.fx = lambda t: np.interp(t, fine, x); self.fv = lambda t: np.interp(t, fine, v); self.sx = [float(self.fx(q * BEAT)) for q in bt]

    def film(self):
        G = self.G; st, sx, bt = G['stops'], self.sx, self.bt; h = self.h; ne = max(i for i, s in enumerate(st) if s[1] == 'el'); g1 = max(i for i, s in enumerate(st) if s[1] == 'grade')
        rv = (sx[h] + 27, sx[h + 1] - 24); el = (sx[g1] + 12, sx[ne] + 6); wide = (rv[0] + rv[1]) / 2
        rail = [[sx[0] - 300, .9], [sx[g1] + 8, .9], [sx[g1 + 1] - 9, 6.4], [sx[ne] + 5, 6.4], [sx[ne + 1] - 10, -9.2], [sx[h] + 14.5, -9.2], [rv[0] + 13, -16.8], [rv[1] - 13, -16.8], [sx[h + 1] - 13, -10.4], [sx[-1] + 300, -10.4]]
        bed = [[rv[0] - 1.5, 0], [rv[0], -2.6], [rv[0] + 12, -10.3], [rv[1] - 12, -10.5], [rv[1], -2.6], [rv[1] + 1.5, 0]]
        key = lambda Q, x: Q[0][1] if x <= Q[0][0] else next((p[1] + (q[1] - p[1]) * (lambda u: u * u * (3 - 2 * u))((x - p[0]) / (q[0] - p[0])) for p, q in zip(Q, Q[1:]) if x < q[0]), Q[-1][1])
        sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a)))); hb, he = self.held; F = []; sway = vel = 0.0; pv = self.fv(0)
        ys = np.array([key(rail, float(self.fx(i / FPS)) - 8) for i in range(-20, self.n + 20)]); k = np.hanning(29); ys = np.convolve(np.pad(ys, 14, 'edge'), k / k.sum(), 'valid')[20:]     # the camera follows the track's height softly
        import beat as audio; audio.FPS = FPS
        for i in range(self.n):
            t = i / FPS; b = t / BEAT; x = float(self.fx(t)); v = float(self.fv(t)); acc = v - pv; pv = v; vel += (-sway * .16 - vel * .16 - acc * .10); sway += vel; hold = sm(hb, hb + .25, b) * (1 - sm(he, he + .25, b))
            zi = sm(hb - .3, hb + 5.5, b) * (1 - sm(he - .1, he + 1.4, b)); w = 31 - 12.5 * zi; ri = sm(rv[0] - 34, rv[0] + 26, x) * (1 - sm(rv[1] - 22, rv[1] + 26, x)); w += 33 * ri; en = sm(self.arrive - 2, self.arrive + 1.5, b); w -= 5 * en; w += 5 * (1 - sm(0, 3, b)) 
            D = w / (2 * math.tan(math.radians(15)) * 1080 / 1920); ox = -.24 * w + 3.2 * zi; ax = D * .19; ly = ys[i] + 1.7 + (.155 + .02 * zi) * w * 1.0 + 6.5 * ri + 2.0 * zi * .2; cam = [x + ox + ax, ly + D * (.075 + .012 * ri), D - 2.5, x + ox, ly, -2.5, 30]
            j = max(q for q in range(len(bt)) if bt[q] <= b + 1e-6); at = j + (min(1, max(0, (x - sx[j]) / (sx[j + 1] - sx[j]))) if j + 1 < len(sx) else 0); held = hb <= b < he
            say = next(((s, min(1, (b - hb - a) * 5, (z - (b - hb)) * 5)) for a, z, s in G['say'] if a <= b - hb < z), (None, 0)); clock = G['secs'] - min(t, self.arrive * BEAT)
            lamp = 1.0
            if held: q = (b - hb) * BEAT; lamp = .22 if .10 < q < .17 or .26 < q < .30 else .80 + .06 * math.sin(q * 5)
            pig = None; px = lambda q: sx[h] - 12.5 + 3.75 * q
            if hb + .4 <= b < he + .3: q = b - hb - .4; stop = 1.0 if 3.0 < q < 3.7 else 0; q2 = q if q < 3.0 else max(3.0, q - .7); pig = [px(q2 * 1.02), px(q2 * 1.02) / .62, stop * -.9]
            elif bt[h + 1] - 3 < b < bt[h + 1] + 2: pig = [sx[h + 1] + 4.5, 0, .7]                                                               # it got there first
            d = dict(x=round(x, 3), v=round(v / 31, 3), b=round(b, 3), cam=[round(float(c), 3) for c in cam], clock=round(clock, 2), tick=round(math.exp(-7 * (b % 1)) if held or clock < 5 else 0, 3), at=round(at, 3), name='under the East River' if rv[0] < x < sx[h + 1] else st[j][0].replace('-', ' \u2013 ') if '-' in st[j][0] and len(st[j][0]) > 14 else st[j][0], kick=0, hold=round(hold, 3), lamp=round(lamp, 3), sway=round(max(-1.6, min(1.6, sway * .10)), 3), sing=None, say=say[0], sa=round(say[1], 2), board=next(s for a, s in reversed(G['board']) if b - hb >= a))
            if pig: d['pig'] = [round(p, 3) for p in pig]
            ts = G['resume'] + (b - he) * BEAT
            if b > he and ts >= G['sing'][0][1] - .03: d['sing'] = [[w_, (2 if ts < G['sing'][min(q + 1, len(G['sing']) - 1)][1] or q == len(G['sing']) - 1 else 1) if ts >= a - .03 else 0] for q, (w_, a) in enumerate(G['sing'])]
            if b >= self.arrive: d['strike'] = '%.1f' % (self.arrive * BEAT); d['sk'] = round(sm(self.arrive + .3, self.arrive + 1.0, b), 3); d['end'] = 1
            F.append(d)
        a = audio.load(SLUG, self.t0, self.t0 + G['run'] * BEAT); kk = audio.hits(a['kicks'], a['n'], 7.0) if len(a.get('kicks', [])) else np.zeros(a['n'])
        for i in range(min(len(kk), int(hb * BEAT * FPS))): F[i]['kick'] = round(float(kk[i]), 3)
        self.spec = dict(n=self.n, seed=self.seed, F=F, line=G['line'], col=G['col'], lit=G['lit'], dest=G['dest'], at=G['at'], secs=str(G['secs']), title=['the whole %s train' % G['line'], 'in %d seconds' % G['secs']], stations=[dict(name=s[0], k=s[1], x=round(x, 2), cx=round(x + (1.0 if s[0] == G['at'] else -4 if i_ < len(st) - 1 else -3), 2), hw=12.5 if s[0] == G['at'] else 8.5) for i_, (s, x) in enumerate(zip(st, sx))], span=[round(sx[0] - 20, 1), round(sx[-1] + 40, 1)], el=[round(q, 1) for q in el],
                         rail=rail, bed=bed, river=[round(q, 1) for q in rv], water=-2.4, half=8.0, cars=4, bridge=dict(z=-760, half=118), moon=[-.115, .105], board0='1 min', fishT=round((bt[h] + G['wait'] + 3.4) * BEAT, 2), credit=['Subway Maintenance \u2013 Close Quarters'],
                         eggs=[dict(k='bones', x=sx[10] + 6, y=-19.5), dict(k='metro', x=sx[13] + 9, y=-15.5), dict(k='chest', x=wide - 8, y=-21.5)])

    # ---- the sound: the song, cut where the train is cut, and a small room tone in between
    def sound(self, song_dir, wav):
        import soundfile as sf
        import pagetake as PT
        G = self.G; m = PT.master_of(song_dir); raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', m, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout; y = np.frombuffer(raw, np.float32).reshape(-1, 2)
        N = int(self.dur * SR); out = np.zeros((N, 2), np.float32); S = lambda s: int(round(s * SR)); rng = np.random.default_rng(self.seed + 5)
        hb, he = (q * BEAT for q in self.held); a = y[S(self.t0):S(G['resume'])].copy(); f = S(.006); a[-f:] *= np.linspace(1, 0, f)[:, None]; f = S(.02); a[:f] *= np.linspace(0, 1, f)[:, None]; out[:len(a)] = a
        end = G['resume'] + (self.arrive * BEAT - he); c = y[S(G['resume']):S(end) + S(.02)].copy(); f = S(.004); c[:f] *= np.linspace(0, 1, f)[:, None]; f = S(.03); c[-f:] *= np.linspace(1, 0, f)[:, None]; p = S(he); out[p:p + len(c)] += c
        ref = float(np.sqrt(np.mean(a ** 2)))
        # the last word rings on: echoes a beat apart, each duller, under the end card
        tail = c[-S(BEAT * .62):].copy(); g = .42; q = p + len(c)
        for k in range(1, 5):
            tail = np.stack([np.convolve(tail[:, j], np.ones(9 * k) / (9 * k), 'same') for j in (0, 1)], 1); o = p + len(c) - len(tail) + S(BEAT * k * .75); L_ = min(len(tail), N - o)
            if L_ > 0: out[o:o + L_] += tail[:L_] * g * np.linspace(0, 1, L_)[:, None].clip(0, .1) * 10 * (1 if k % 2 else .8)
            g *= .52
        fx = np.zeros(N, np.float32); tt = lambda d: np.arange(S(d)) / SR
        def put(t, s, k): i = S(t); n = min(len(s), N - i); fx[i:i + n] += (s[:n] * k).astype(np.float32)
        def noise(d, lo, hi): n = S(d); X = np.fft.rfft(rng.standard_normal(n)); fr = np.fft.rfftfreq(n, 1 / SR); X *= np.exp(-(np.maximum(0, lo - fr) / (lo * .3)) ** 2) * np.exp(-(np.maximum(0, fr - hi) / (hi * .3)) ** 2); s = np.fft.irfft(X, n); return s / np.abs(s).max()
        d = tt(he - hb); hum = sum(a_ * np.sin(2 * np.pi * f_ * d + ph) for f_, a_, ph in ((60, .5, 0), (120, .8, 1), (240, .55, 2), (360, .30, .4), (600, .12, 1.4))) * (1 + .08 * np.sin(2 * np.pi * .7 * d)) + .22 * noise(he - hb, 300, 2600); env = np.minimum(1, np.minimum(d / .12, (d[-1] - d) / .05)); put(hb, hum * env, ref * .16)
        s = tt(.5); put(hb - .42, (np.sin(2 * np.pi * (1850 - 500 * s) * s) + .5 * np.sin(2 * np.pi * (2790 - 700 * s) * s)) * np.sin(np.pi * s / .5) ** 2, ref * .16)                          # brakes
        h = tt(.55); put(hb + .02, noise(.55, 2500, 9000) * np.exp(-h * 7), ref * .75); k_ = tt(.16); put(hb, np.sin(2 * np.pi * 95 * k_ + 6 * np.exp(-k_ * 40)) * np.exp(-k_ * 26), ref * 1.5)     # air, and the couplings
        for q in range(int(self.held[0]) , int(self.held[1])): c_ = tt(.03); put(q * BEAT, (np.sin(2 * np.pi * 2300 * c_) + .6 * np.sin(2 * np.pi * 3410 * c_)) * np.exp(-c_ * 190), ref * (.62 if q % 4 else .85))              # the clock does not stop
        ph = [f_.get('pig', [0, 0, 1])[1] if hb <= i / FPS < he else 0 for i, f_ in enumerate(self.spec['F'])]
        for i in range(1, len(ph)):
            if ph[i] and ph[i - 1] and int(ph[i]) != int(ph[i - 1]): c_ = tt(.012); put(i / FPS, noise(.012, 1800, 6000) * np.exp(-c_ * 330), ref * .42)                                          # its feet
        for t_, f0 in ((hb + 3.45 * BEAT, 330), (hb + 3.75 * BEAT, 300)): c_ = tt(.17); put(t_, np.sin(2 * np.pi * (f0 + 26 * np.sin(2 * np.pi * 23 * c_)) * c_ + .4 * np.sin(2 * np.pi * 2 * f0 * c_)) * np.sin(np.pi * c_ / .17) ** 1.5, ref * .42)          # it looks at you
        for t_, f0 in ((hb + 1.0 * BEAT, 587), (hb + 1.0 * BEAT + .22, 440)): c_ = tt(.7); put(t_, (np.sin(2 * np.pi * f0 * c_) + .3 * np.sin(2 * np.pi * 2 * f0 * c_)) * np.exp(-c_ * 6), ref * .30)                                  # our own two-note bell before the announcement
        h = tt(.4); put(he - .34, noise(.4, 1800, 7000) * np.exp(-(h - .3).clip(0) * 30) * (h / .3).clip(0, 1) ** 2, ref * .55)                                                                            # brakes off
        out += fx[:, None]; e = S(.5); out[-e:] *= np.linspace(1, 0, e)[:, None] ** 1.5; pk = np.abs(out).max(); out *= min(1, .97 / pk); sf.write(wav, out, SR); return ref


def evening(col, n, start):
    """One real trip: the weekday train of a colour with n stops that leaves at a minute of the day. Minutes from its start, km along the line."""
    z = np.load(os.path.join(HERE, 'data', 'nyc', 'subway.npz')); idx, tm, ds = z['idx'], z['tm'], z['dist']
    i = next(i for i in np.flatnonzero((z['color'] == col) & (np.diff(idx) == n)) if tm[idx[i]] == start); a, b = idx[i], idx[i + 1]; return (tm[a:b] - start).astype(float), ds[a:b].astype(float)


class Pass(Ride):
    """The 7: the 5:29 local, and the 5:31 express that goes by and takes the song with it. Two real trains (evening()): the express leaves two minutes after,
    catches the local just before 90 St and is in Flushing two and a half minutes before it. On the clock the express makes the 20 seconds; you do not."""
    LOCAL, EXPRESS = 1049.5, 1051.5; PASS, CLEAR = 21.0, 25.3; HOME = 32.0; TAIL = 11.6      # beats: its nose at our last car, its last car off our nose, our last stop, the end
    SKIP = (('52 St', 10.5), ('69 St', 11.5))                                                  # between which stops (index) the two closed ones go by
    DROP, RESUME = 84.119, 106.119                                                             # the song's bass drop under the pass; "that station is under maintenance" (Dylan, 2026-12-23)
    SLAM = 39.0                                                                                # the gate shuts, and the song with it, on the last s of "maintenance" (110.79 s in the song)

    SING = [('that', 106.43), ('station', 106.77), ('is', 107.85), ('under', 108.19), ('maintenance', 109.26)]     # as in lines.json
    JOLT = [(36.67, .0), (36.95, .30), (38.0, .30), (38.25, .62), (38.75, .62), (39.0, 1.0)]                # main, te, nance: how far down the gate is

    def gate(self, b): return float(np.interp(b, *zip(*self.JOLT))) - (.05 * abs(math.sin((b - self.SLAM) * 9)) * math.exp(-(b - self.SLAM) * 5) if b > self.SLAM else 0)

    def __init__(self, seed):
        self.r = random.Random(seed * 6007 + 11); self.night = '7'; G = self.G = NIGHTS['7']; self.seed = seed; st = G['stops']
        self.tl, self.kl = evening(0x9a38a1, 20, self.LOCAL); self.te, self.ke = evening(0x9a38a1, 15, self.EXPRESS); self.lead = (self.LOCAL + self.tl[-1]) - (self.EXPRESS + self.te[-1]); per = 30 / (self.tl[-1] - self.lead)       # beats a minute, so that the express is in at 20.0 s
        b = [0.0]
        for q in range(1, len(st)): b.append(self.HOME if q == len(st) - 1 else max(b[-1] + 1, round(self.tl[q] * per * 2) / 2))
        self.bt = b; self.per = per; self.arrive = self.HOME; self.held = (99, 99); self.dur = (self.HOME + self.TAIL) * BEAT; self.n = int(round(self.dur * FPS)); self.t0 = self.DROP - self.PASS * BEAT; self.move(); self.film()

    def move(self):
        fine = np.arange(0, self.dur + 1, 1 / 240); b = fine / BEAT; bt = self.bt; s = lambda x, y, q: (lambda u: u * u * (3 - 2 * u))(np.clip((q - x) / (y - x), 0, 1))
        v = np.full(len(b), 31.0); v[(b > bt[5] + .15) & (b < bt[6] + .1)] = 70; v[(b > bt[18] + .3) & (b < 30.6)] = 62; v *= 1 - .24 * s(20.2, 21.2, b) * (1 - s(25.5, 27, b)); v *= 1 - s(self.arrive - 1.5, self.arrive, b); v = np.convolve(np.r_[np.full(30, v[0]), v, np.full(30, v[-1])], np.ones(25) / 25, 'same')[30:-30]; v[b > self.arrive] = 0
        x = np.cumsum(v) / 240 / BEAT; self.fx = lambda t: np.interp(t, fine, x); self.fv = lambda t: np.interp(t, fine, v); self.sx = [float(self.fx(q * BEAT)) for q in bt]

    def ahead(self, b):
        """Metres the express's nose is ahead of ours. Four cars each: from our last car (-74) to its last car clear of our nose (+75) is the pass."""
        return float(np.interp(b, [0, 17, 18.6, 19.6, 20.4, self.PASS, 22.2, 23.6, self.CLEAR, 26.3, 27.5, 30], [-400, -330, -170, -118, -92, -76, -34, 22, 76, 112, 180, 420]))

    def film(self):
        G = self.G; st, sx, bt = G['stops'], self.sx, self.bt; sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a)))); rv = (sx[3] + 28, sx[4] - 24)
        rail = [[sx[0] - 300, -9.2], [sx[3] + 8, -9.2], [rv[0] + 13, -16.8], [rv[1] - 13, -16.8], [sx[4] - 11, -9.4], [sx[5] + 5, -9.2], [sx[6] - 9, 6.4], [sx[18] + 9, 6.4], [sx[19] - 24, -9.2], [sx[19] + 300, -9.2]]
        bed = [[rv[0] - 1.5, 0], [rv[0], -2.6], [rv[0] + 12, -10.3], [rv[1] - 12, -10.5], [rv[1], -2.6], [rv[1] + 1.5, 0]]
        key = lambda Q, x: Q[0][1] if x <= Q[0][0] else next((p[1] + (q[1] - p[1]) * (lambda u: u * u * (3 - 2 * u))((x - p[0]) / (q[0] - p[0])) for p, q in zip(Q, Q[1:]) if x < q[0]), Q[-1][1])
        el = (sx[5] + 6, sx[19] - 26); F = []; ys = np.array([key(rail, float(self.fx(i / FPS)) - 8) for i in range(-20, self.n + 20)]); k = np.hanning(29); ys = np.convolve(np.pad(ys, 14, 'edge'), k / k.sum(), 'valid')[20:]; sway = vel = 0.0; pv = self.fv(0); h = lambda m: '%d:%02d' % (int(m) // 60 % 12, int(m) % 60)
        import beat as audio; audio.FPS = FPS; a = audio.load(SLUG, self.t0, self.t0 + 27 * BEAT); kk = audio.hits(a['kicks'], a['n'], 7.0) if len(a.get('kicks', [])) else np.zeros(a['n']); el2 = self.LOCAL - self.EXPRESS; sing = self.SING
        for i in range(self.n):
            t = i / FPS; b = t / BEAT; x = float(self.fx(t)); v = float(self.fv(t)); acc = v - pv; pv = v; gap = self.ahead(b); near = math.exp(-(max(0, abs(gap) - 60) / 40) ** 2); buff = near * .5 * math.sin(t * 9); vel += -sway * .16 - vel * .16 - acc * .10 - buff * .25; sway += vel
            ri = sm(rv[0] - 34, rv[0] + 26, x) * (1 - sm(rv[1] - 22, rv[1] + 26, x)); out = sm(bt[6] - .6, bt[6] + 1.5, b) * (1 - sm(18.4, 20.8, b)); pas = sm(18.6, 21, b) * (1 - sm(25.2, 27.0, b)); lone = sm(26, 28.2, b) * (1 - sm(29.6, 31.6, b)); en = sm(31, 33.5, b)
            w = 31 + 5 * (1 - sm(0, 3, b)) + 27 * ri + 12 * out - 6.5 * pas + 14 * lone - 6 * en; D = w / (2 * math.tan(math.radians(15)) * 1080 / 1920); ox = -.24 * w + 7 * pas * sm(21, 24.5, b) + 3 * en - 4 * out; pig_ = sm(35.0, 44.2, b); w -= 8 * pig_; shut = b - self.SLAM; slam = math.exp(-5 * shut) * .22 if shut >= 0 else 0; ox += (3.2 - ox) * pig_; D = w / (2 * math.tan(math.radians(15)) * 1080 / 1920); ax = D * (.19 + .16 * out * math.sin((b - bt[6]) * .45) - .10 * pas); ly = ys[i] + 1.7 + .155 * w + 5.5 * ri + 3.0 * out + 1.2 * lone; shake = near * .10 + slam; cam = [x + ox + ax + shake * math.sin(t * 47), ly + D * (.075 + .012 * ri + .045 * pas) + shake * math.sin(t * 61 + 1), D - 2.5, x + ox, ly + shake * .6 * math.sin(t * 53), -2.5, 30]
            j = max(q for q in range(len(bt)) if bt[q] <= b + 1e-6); at = j + (min(1, max(0, (x - sx[j]) / (sx[j + 1] - sx[j]))) if j + 1 < len(sx) else 0); m = b / self.per; mk = float(np.interp(m + el2, self.te, self.ke)); at2 = float(np.interp(mk, self.kl, range(len(st)))); inr = rv[0] < x < sx[4] - 4
            if 19 < b < 27.5: at2 = at + float(np.interp(b, [19, 20.5, 23, 25.3, 27.5], [-.9, -.55, 0, .75, at2 - at if b >= 27.4 else 1.4]))
            skip = next((n for n, q in self.SKIP if q - (.2 if q < 11 else .12) < at < q + .5), None)
            say = next(((s, min(1, (b - p) * 5, (q - b) * 5)) for p, q, s in ((.5, 5.0, ['you: the %s local' % h(self.LOCAL)]), (11.4, 16.6, ['behind you:', 'the %s express' % h(self.EXPRESS)]), (27.0, 30.6, ['it took the song', 'with it']), (40.0, 50, ['the pigeon', 'took the express'])) if p <= b < q), (None, 0)); gone = sm(25.6, 27.4, b) * (1 - sm(31.8, 32.1, b))
            d = dict(x=round(x, 3), v=round(v / 31, 3), b=round(b, 3), cam=[round(float(c), 3) for c in cam], clock=round(G['secs'] - min(t, self.arrive * BEAT), 2), tick=round(math.exp(-7 * (b % 1)) if b > 25.5 and b < 32 else 0, 3), at=round(at, 3), at2=round(at2, 3), name='under the East River' if inr else skip or st[j][0].replace('-', ' \u2013 '), skip=1 if skip else 0, kick=round(float(kk[i]), 3) if i < len(kk) and b < 26 else 0, hold=round(max(.62 * gone, .55 * sm(self.SLAM, self.SLAM + .25, b)), 3), lamp=round(1 - .12 * gone - .42 * sm(self.SLAM + .1, self.SLAM + .4, b), 3), sway=round(max(-1.8, min(1.8, sway * .10)), 3), sing=None, say=say[0], sa=round(say[1], 2), board=' ')
            if m + el2 < 0: d.pop('at2')                                                       # the express has not left yet
            d['rush'] = round(max(.38 * sm(1, 2, b) * (1 - sm(31, 32, b)), .62 * sm(19.4, 20.4, b) * (1 - sm(25.5, 27, b)), sm(9.55, 10.1, b) * (1 - sm(11.2, 12.2, b)), sm(28.9, 29.5, b) * (1 - sm(30.6, 31.2, b))), 3)          # up out of the tunnel and down into it: near windows would strobe
            if b > 16: d['ex'] = [round(x + gap, 3), round(math.exp(-4 * (b % 1)), 3)]
            if 16 < b < 30: d['pig'] = [round(x + gap - 13.5, 3), 0, -.25 + .12 * math.sin(t * 3), 1]
            elif b >= self.SLAM + 1.2: q = min(b - self.SLAM - 1.2, 1.9); d['pig'] = [round(sx[-1] + 3.6 + 1.15 * q, 3), round(q * 2, 3), round(-1.0 * sm(1.9, 2.3, b - self.SLAM - 1.2), 3)]          # it walks along the shut gate, stops and looks at you
            elif b >= 30: d['pig'] = [round(sx[-1] + 3.6 + .5 * abs(math.sin(math.pi * b / 2)) * (b > self.HOME) * (1 - sm(self.SLAM - .2, self.SLAM + 1.1, b)), 3), round(b * 2, 3) if b > self.HOME else 0, round((.35 + .5 * math.cos(math.pi * b) * (b > self.HOME)) * (1 - sm(self.SLAM, self.SLAM + 1.1, b)), 3)]          # it dances
            ts = self.RESUME + (b - self.HOME) * BEAT
            if b >= self.HOME and ts >= sing[0][1] - .03 and b < self.SLAM + .85: d['sing'] = [[w_, (2 if q == 4 or ts < sing[q + 1][1] else 1) if ts >= a_ - .03 else 0, int(q == 4)] for q, (w_, a_) in enumerate(sing)]
            if b >= self.JOLT[0][0]: d['gate'] = round(self.gate(b), 4)
            if b >= self.arrive: d['strike'] = '%.1f' % (self.arrive * BEAT); d['sk'] = round(sm(self.arrive + .3, self.arrive + 1.0, b), 3); d['end'] = 1
            F.append(d)
        self.spec = dict(n=self.n, seed=self.seed, F=F, line='7', col=G['col'], lit=G['lit'], dest=G['dest'], bdest='last stop', at=G['at'], secs='20', title=['the whole 7 train', 'in 20 seconds'], stations=[dict(name=s[0], k=s[1], x=round(q, 2), cx=round(q + (1.0 if s[0] == G['at'] else -4 if i_ else 1), 2), hw=12.5 if s[0] == G['at'] else 8.5) for i_, (s, q) in enumerate(zip(st, sx))], span=[round(sx[0] - 60, 1), round(sx[-1] + 40, 1)], el=[round(q, 1) for q in el],
                         zones=[[round(sx[6] + 50, 1), 2], [round(sx[18] - 10, 1), 0], [1e9, 1]], snow=1, calm=1, gate=dict(x=round(sx[-1] + 1.0, 2), sx=14.6), skips=[[n, q, round(sx[int(q)] + (sx[int(q) + 1] - sx[int(q)]) * .5 - 4, 2)] for n, q in self.SKIP], sky=['.40, .20, .30', '.115, .085, .235', '.012, .026, .095'], rail=rail, bed=bed, river=[round(q, 1) for q in rv], water=-2.4, half=8.0, cars=4, bridge=dict(z=-520, half=92, kind='cantilever'), moon=[9.0, 9.0], board0='', fishT=round(6.7 * BEAT, 2),
                         **{'pass': dict(z=4.2, cars=4, deck=[round(sx[7] + 6, 1), round(el[1], 1)])}, credit=['Subway Maintenance \u2013 Close Quarters'], eggs=[dict(k='metro', x=sx[2] + 9, y=-17.5), dict(k='bones', x=sx[13] + 4, y=-8.0), dict(k='chest', x=(rv[0] + rv[1]) / 2 - 8, y=-21.5)])

    # ---- the song rides on the express: full until it is past, then further and further down the track, then back at the last stop
    def sound(self, song_dir, wav):
        import soundfile as sf, pagetake as PT
        from scipy.signal import butter, sosfilt
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', PT.master_of(song_dir), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout; y = np.frombuffer(raw, np.float32).reshape(-1, 2); S = lambda s: int(round(s * SR)); N = int(self.dur * SR); rng = np.random.default_rng(self.seed + 5); out = np.zeros((N, 2), np.float32)
        a = y[S(self.t0):S(self.t0 + self.HOME * BEAT)].copy(); f = S(.02); a[:f] *= np.linspace(0, 1, f)[:, None]; ref = float(np.sqrt(np.mean(a ** 2))); bb = np.arange(len(a)) / SR / BEAT; g = np.array([self.ahead(q) for q in bb[::256]]); g = np.interp(np.arange(len(a)), np.arange(len(g)) * 256, g)
        far = np.interp(g, [76, 110, 180, 420], [0, 1, 2, 3]); far[bb < self.PASS] = 0; lay = [a] + [sosfilt(butter(2, [lo, hi], 'band', fs=SR, output='sos'), a, axis=0) * k for lo, hi, k in ((60, 2600, .62), (120, 1100, .34), (220, 750, .20))]
        mix = sum(l * np.clip(1 - np.abs(far - q), 0, 1)[:, None] for q, l in enumerate(lay)); pan = np.interp(bb, [19.5, 21, 23.2, 25.3, 27], [0, -.45, 0, .5, .75]); mono = mix.mean(1, keepdims=True); wd = np.abs(pan)[:, None]; mix = mix * (1 - wd * .6) + mono * wd * .6; mix[:, 0] *= 1 - np.maximum(0, pan) * .75; mix[:, 1] *= 1 + np.minimum(0, pan) * .75
        out[:len(mix)] += mix; p = S(self.HOME * BEAT); c = y[S(self.RESUME):S(self.RESUME + (self.SLAM - self.HOME) * BEAT)].copy(); f = S(.004); c[:f] *= np.linspace(0, 1, f)[:, None]; f = S(.012); c[-f:] *= np.linspace(1, 0, f)[:, None]; out[p:p + len(c)] += c
        fx = np.zeros((N, 2), np.float32); tt = lambda d: np.arange(S(d)) / SR
        def put(t, s, k, l=1.0, r=1.0): i = max(0, S(t)); n = min(len(s), N - i); fx[i:i + n, 0] += (s[:n] * k * l).astype(np.float32); fx[i:i + n, 1] += (s[:n] * k * r).astype(np.float32)
        def noise(d, lo, hi): n = S(d); X = np.fft.rfft(rng.standard_normal(n)); fr = np.fft.rfftfreq(n, 1 / SR); X *= np.exp(-(np.maximum(0, lo - fr) / (lo * .3)) ** 2) * np.exp(-(np.maximum(0, fr - hi) / (hi * .3)) ** 2); s = np.fft.irfft(X, n); return s / np.abs(s).max()
        d = 7.2 * BEAT; q = tt(d); whoosh = noise(d, 180, 3200); e = np.exp(-((q - 3.6 * BEAT) / (1.5 * BEAT)) ** 2); put(19.5 * BEAT, whoosh * e * np.linspace(1.3, .2, len(q)), ref * .85); fx[S(19.5 * BEAT):S(19.5 * BEAT) + len(q), 1] = fx[S(19.5 * BEAT):S(19.5 * BEAT) + len(q), 0] * np.linspace(.2, 5, len(q)).clip(0, 5) ** .9 * .8                         # the wall of air, left to right
        h = tt(1.5 * BEAT); hf = 392 * np.where(h < BEAT * .7, 1.03, .955); put((self.PASS - 1.6) * BEAT, sum(k * np.sin(2 * np.pi * np.cumsum(hf * m) / SR) for m, k in ((1, 1), (1.26, .8), (2.0, .3))) * np.minimum(1, h / .04) * np.exp(-np.maximum(0, h - .75) * 6) * .33, ref * .55, 1, .45)       # two horns of our own
        d = (self.HOME - 25.6) * BEAT; q = tt(d); env = np.minimum(1, np.minimum(q / 1.0, (d - q) / .10)); room = .5 * noise(d, 70, 420) + .16 * noise(d, 900, 3600); put(25.6 * BEAT, room * env, ref * 1.0)                                                                      # what is left: our own train
        b = 25.75
        while b < self.HOME - .8:
            c_ = tt(.05); k = min(1, (b - 25.4) / 1.4) * (1 if b < 30.5 else .7)
            for o in (0, .19): put((b + o) * BEAT, (np.sin(2 * np.pi * 170 * c_) + .7 * noise(.05, 700, 3500)) * np.exp(-c_ * 75), ref * 1.35 * k)                                                                 # the joints in the rail, in time
            b += 1.0 if b < 30 else 1.25
        s = tt(.6); put((self.HOME - .95) * BEAT, (np.sin(2 * np.pi * (1850 - 420 * s) * s) + .5 * np.sin(2 * np.pi * (2790 - 600 * s) * s)) * np.sin(np.pi * s / .6) ** 2, ref * .14)
        # the gate: a rattle for each syllable, the slam, the hum of the shut station, and the pigeon
        for (b0, h0), (b1, h1_) in zip(self.JOLT, self.JOLT[1:]):
            if h1_ > h0:
                d = (b1 - b0) * BEAT; q = tt(d); put(b0 * BEAT, noise(d, 900, 6500) * (.55 + .45 * np.sign(np.sin(2 * np.pi * 38 * q))) * np.minimum(1, q / .01), ref * .55); k_ = tt(.12); put(b1 * BEAT, np.sin(2 * np.pi * 140 * k_) * np.exp(-k_ * 34), ref * .7)
        T_ = self.SLAM * BEAT; q = tt(1.6); put(T_, sum(k * np.sin(2 * np.pi * f_ * q + f_) * np.exp(-q * r_) for f_, k, r_ in ((187, .9, 5), (311, .7, 6), (523, .5, 7), (887, .4, 9), (1433, .25, 12))) * .5, ref * 1.5); q = tt(.5); put(T_, noise(.5, 300, 7500) * np.exp(-q * 13), ref * 2.0); q = tt(.3); put(T_, np.sin(2 * np.pi * 62 * q + 7 * np.exp(-q * 30)) * np.exp(-q * 13), ref * 2.4)
        d = self.dur - T_; q = tt(d); put(T_, sum(k * np.sin(2 * np.pi * f_ * q) for f_, k in ((60, .5), (120, .8), (240, .5), (360, .25))) * np.minimum(1, q / .4), ref * .16)
        ph = [f_.get('pig', [0, 0, 1])[1] if i / FPS > T_ + .5 else 0 for i, f_ in enumerate(self.spec['F'])]
        for i in range(1, len(ph)):
            if ph[i] and int(ph[i] * 2) != int(ph[i - 1] * 2): c_ = tt(.012); put(i / FPS, noise(.012, 1800, 6000) * np.exp(-c_ * 330), ref * .6)
        for b_, f0 in ((self.SLAM + 3.3, 330), (self.SLAM + 3.6, 300)): c_ = tt(.17); put(b_ * BEAT, np.sin(2 * np.pi * (f0 + 26 * np.sin(2 * np.pi * 23 * c_)) * c_ + .4 * np.sin(2 * np.pi * 2 * f0 * c_)) * np.sin(np.pi * c_ / .17) ** 1.5, ref * .6)
        out += fx; e = S(.7); out[-e:] *= np.linspace(1, 0, e)[:, None] ** 1.5; v = np.abs(out); out = np.where(v > .78, np.sign(out) * (.78 + .17 * np.tanh((v - .78) / .17)), out); sf.write(wav, out, SR); return ref          # only the peaks give way: the slam must not turn the song down


def ride(seed):
    """Tonight's night: one that is live, or the one CQ_KNOBS asks for."""
    ok = [k for k in NIGHTS if not NIGHTS[k].get('soon') or K.FORCED.get('night') == k]; night = K.pick('night', ok, random.Random(seed * 6007 + 11)); return Pass(seed) if night == '7' else Ride(seed, night)


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); song_dir = os.path.join(os.path.dirname(os.path.normpath(song_dir)), SLUG); sys.path.insert(0, os.path.join(HERE, 'mathviz')); R = ride(seed)
    import pagetake as PT
    tmp = tempfile.mkdtemp(prefix='held-'); sj = os.path.join(tmp, 'v.json'); vid = os.path.join(tmp, 'v.mp4'); build = os.path.join(HERE, 'animkit', 'skills', 'held', 'build_held.py')
    with open(sj, 'w') as f: json.dump(dict(spec=R.spec, dur=R.n / FPS, out=vid), f, default=float)
    print('held: %s, %d trips, stops on beats %s, %.1f s' % (R.night, getattr(R, 'trips', 2), R.bt, R.dur), flush=True)
    if '--spec' in sys.argv: shutil.copy(sj, out); return
    if '--sound' in sys.argv: R.sound(song_dir, out); return
    env = PT.chrome_env()
    if '--frames' in sys.argv:
        import cv2
        a = sys.argv[sys.argv.index('--frames') + 1]; fr = [int(R.n * k) for k in (0, .2, .45, .62, .8, .97)] if a == 'auto' else [int(x) for x in a.split(',')]
        q = subprocess.run([sys.executable, build, sj, '--snap', ','.join('%.4f' % (x / FPS) for x in fr)], env=env, capture_output=True, text=True); d = sj[:-5] + '.snaps'
        files = sorted(os.path.join(d, x) for x in os.listdir(d) if x.endswith('.png')) if os.path.isdir(d) else sys.exit(q.stdout[-1500:] + q.stderr[-1500:])
        cv2.imwrite(out, np.hstack([cv2.resize(cv2.imread(x), (432, 768), interpolation=cv2.INTER_AREA) for x in files])); print('sheet', out, K.record()['knobs']); return
    q = subprocess.run([sys.executable, build, sj], env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('held: the scene failed\n' + q.stdout[-2000:] + q.stderr[-2000:])
    wav = os.path.join(tmp, 'a.wav'); R.sound(song_dir, wav)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '18'), '-preset', 'medium', '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], check=True)
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(K.record(), plan=dict(t0=round(R.t0, 3), t1=round(R.t0 + R.arrive * BEAT if R.night == '7' else R.G['resume'] + (R.arrive - R.held[1]) * BEAT, 3), what=R.night, song=SLUG)), f)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, K.record()['knobs'], '%.1f s' % (R.n / FPS))


if __name__ == '__main__': main()
