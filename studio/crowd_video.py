#!/usr/bin/env python3
"""sonic.dancer, style `crowd` (2026-12-22): games you play with your body, on a crowd of a few hundred people under a split sun.

    python studio/crowd_video.py SONG_DIR SEED OUT.mp4 [--frames 20,150 | auto | sheet]     (CQ_WINDOW="t0,t1": where in the song to look first)
    CQ_KNOBS='{"game": "side", "joke": "switch"}'   forces knobs;  CQ_CROWD_DRAFT=1 takes the repo's 22 kHz stems (pictures only)

After the mechanic of a reel Dylan sent (an instruction to your body in one line, the change is something you HEAR, it gets faster on the
bar lines, a joke you only get the second time). The world, the games' twists and the jokes are ours. 48 beats each, on the song's own grid:

  side    pick a side: the drums alone are the left half's, the bass alone the right half's. 4 beats, 2, 1, half; a silence; everybody.
  freeze  the music stops and one of them does not, because that one is wearing earphones: in the freeze you hear what leaks out of
          them. Three rounds, the answer ringed on a beat; in the third nobody in the crowd moves (it is the sun) or two do.
  wave    a wave goes round and you are the empty spot in the middle: jump when it gets to you. The song opens as it comes nearer. Once it
          stops one person short of you.
  down    the filter closes and the crowd goes down with it, the sun too; stay down; not yet; then the song comes back and so do your knees.

Two colours, and they mean something in every game: whose turn it is (side), moving or frozen (freeze), here or away (wave), up or down (down).
The camera is in there with them (crowd/shots.py: a shot table per game, in beats; whips, cranes, close-ups) and the stage listens to the stems: the skyline
jumps to the drums and the bass, the title rides the voice. Always going on besides the joke: people carried overhead, on shoulders, a conga line, beach balls,
a pit, telephones in the dark. In `freeze` everybody stops in the air and only the camera drifts.
The jokes (knob `joke`), somebody in the crowd with a story of their own: switch (runs across the aisle every time the light changes, then lies
down in the silence), nap (asleep through everything, wakes when it goes quiet), ring (a proposal, one step a section), late (the red hat jumps
in the silence), hat (the Santa hat is on another head after every freeze), stuck (goes down and never gets back up).
Picture: crowd/draw.c + stage.py (capsules lit from behind), crowd/people.py (dance moves as poses). Sound: crowd/sound.py.
Exits 3 when the song has nowhere the drums and the bass both play for a whole game (side), or without full-quality stems (side)."""
import json, math, os, random, subprocess, sys, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'crowd')]
import knobs as K, stage as S, people as PP, sound as SND, shots as SH
W, H, FPS, NB = 1080, 1920, 30, 48
v3 = lambda *a: np.array(a, float)
# two lights (linear), their edges on people, the sky's top and foot
PALETTES = {'duo': (v3(1, .085, .016), v3(.008, .22, 1), v3(1, .50, .24), v3(.42, .78, 1), v3(.008, .004, .026), v3(.050, .012, .075)),
            'saffron': (v3(1, .25, .006), v3(.20, .035, .95), v3(1, .74, .34), v3(.72, .55, 1), v3(.012, .003, .030), v3(.060, .012, .070)),
            'absinthe': (v3(.34, .92, .03), v3(1, .022, .30), v3(.86, 1, .45), v3(1, .55, .72), v3(.003, .012, .022), v3(.020, .020, .070)),
            'lagoon': (v3(.0, .66, .46), v3(1, .16, .05), v3(.55, 1, .85), v3(1, .66, .40), v3(.004, .008, .026), v3(.040, .014, .060))}
VENUES = ['hills', 'roofs', 'school', 'tents']
JOKES = {'side': ['switch', 'nap', 'ring', 'late'], 'freeze': ['hat', 'ring', 'nap'], 'wave': ['late', 'nap', 'ring'], 'down': ['stuck', 'late', 'ring']}
ENDS = {'switch': ['one of them kept|switching sides', 'who ran across|every single time?'], 'nap': ['someone slept|through all of it', 'one of them only woke|when it went quiet'], 'ring': ['somebody just|got engaged', 'did you see|the proposal?'],
        'late': ['red hat jumped|in the silence', 'we all saw|the red hat'], 'hat': ['now watch|the red hat', "that hat had|four owners"], 'stuck': ['one of them|never got back up', 'someone is still|down there']}
sm = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
DROP = 32


def venue(kind, seed):
    """What stands on the horizon, as a mask: hills with pines, roofs with water towers, a school with its clock, festival tents."""
    r = random.Random(seed); m = np.zeros((H * 2, W * 2), np.uint8); hz = 1010; P = lambda pts: cv2.fillPoly(m, [np.round(np.array(pts, float) * 2 * 16).astype(np.int32)], 255, cv2.LINE_AA, 4); B = lambda x, y, w, h: P([(x, y), (x + w, y), (x + w, y + h), (x, y + h)]); off = lambda x: abs(x - 540) / 540
    hole = lambda x, y, w, h: cv2.rectangle(m, (int(x * 2), int(y * 2)), (int((x + w) * 2), int((y + h) * 2)), 0, -1)
    if kind == 'hills':
        xs = np.arange(-20, W + 21, 8); y = 1000 - 150 * (np.abs(xs - 540) / 540.) ** 1.5 - 16 * np.sin(xs * .012 + seed) - 8 * np.sin(xs * .031); P([(-20, hz)] + list(zip(xs, y)) + [(W + 20, hz)])
        for _ in range(64):
            x = r.uniform(-10, W + 10)
            if off(x) < .42: continue
            b = np.interp(x, xs, y) + 6; h = r.uniform(34, 104) * (.4 + .7 * off(x)); [P([(x - h * (.10 + .10 * k), b - h * (.74 - .25 * k)), (x, b - h * (1.02 - .22 * k)), (x + h * (.10 + .10 * k), b - h * (.74 - .25 * k))]) for k in range(3)]; B(x - 1.5, b - 12, 3, 16)
    elif kind == 'roofs':
        for side in (-1, 1):
            x = 250.
            while x < 590:
                w = r.uniform(48, 98); h = r.uniform(40, 120) + 190 * ((x - 240) / 340) ** 1.4; X = 540 + side * x - (w if side < 0 else 0); B(X, hz - h, w + 2, h); [hole(X + a, hz - h + 14 + 22 * j, 5, 9) for j in range(int(h // 24)) for a in np.arange(8, w - 8, 14) if r.random() < .30]
                if r.random() < .5: q = X + w * r.uniform(.25, .7); t = hz - h; P([(q - 15, t - 20), (q + 15, t - 20), (q + 14, t - 50), (q - 14, t - 50)]); P([(q - 17, t - 50), (q + 17, t - 50), (q, t - 66)]); [B(q + a, t - 22, 2.4, 24) for a in (-12, -1, 10)]
                else: B(X + w * .5, hz - h - r.uniform(12, 46), 2.4, 60)
                x += w + r.choice([0, 0, 5])
    elif kind == 'school':
        B(-10, 880, 250, 130); P([(-10, 880), (-10, 846), (118, 818), (246, 880)]); [hole(18 + 44 * k, 906 + 46 * j, 26, 28) for k in range(5) for j in range(2)]
        B(866, 780, 92, 230); P([(856, 780), (912, 690), (968, 780)]); cv2.circle(m, (1824, 1650), 52, 0, -1, cv2.LINE_AA); cv2.line(m, (1824, 1650), (1824, 1614), 255, 6, cv2.LINE_AA); cv2.line(m, (1824, 1650), (1850, 1660), 255, 6, cv2.LINE_AA); B(940, 890, 160, 120); [hole(972 + 40 * k, 914, 22, 34) for k in range(3)]; B(911, 640, 3, 60); P([(914, 642), (962, 652), (914, 668)])
        B(196, 700, 4, 190); P([(200, 702), (268, 716), (200, 738)])
    else:
        for side in (-1, 1):
            for x, w, h in ((300, 130, 96), (410, 170, 150), (540, 180, 210)): X = 540 + side * x; P([(X - w / 2, hz), (X - w * .40, hz - h * .46), (X - w * .10, hz - h * .80), (X, hz - h), (X + w * .10, hz - h * .80), (X + w * .40, hz - h * .46), (X + w / 2, hz)]); B(X - 1.5, hz - h - 26, 3, 30); P([(X, hz - h - 26), (X + 26, hz - h - 19), (X, hz - h - 11)])
        for side in (-1, 1): cv2.polylines(m, [np.array([(int((540 + side * (300 + 24 * k)) * 2), int((hz - 96 - 10 * k - 26 * math.sin(k / 10 * math.pi) * -1) * 2)) for k in range(11)], np.int32)], False, 255, 3, cv2.LINE_AA)
    B(-5, hz - 14, W + 10, 40); return np.ascontiguousarray(cv2.resize(m, (W, H), interpolation=cv2.INTER_AREA))


class Show:
    def __init__(self, song_dir, seed):
        r = random.Random(seed * 7919 + 1207); self.seed = seed; self.game = K.pick('game', list(JOKES), r, weights=[3, 3, 2, 2]); self.joke = K.pick('joke', JOKES[self.game], r); self.palette = K.pick('palette', list(PALETTES), r); self.venue = K.pick('venue', VENUES, r); self.say = r.randrange(2)
        self.third = K.pick('third', ['sun', 'two'], r) if self.game == 'freeze' else None; self.A, self.B, self.rA, self.rB, self.s0, self.s1 = PALETTES[self.palette]
        with open(os.path.join(song_dir, 'song.json')) as f: self.song = json.load(f)
        w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 40.0; bt = SND.bars(self.song); need = [(4, 28), (DROP, NB)] if self.game == 'side' else [(0, 8), (DROP, NB)]
        k = SND.pick(song_dir, self.song, t0, NB, need, DROP) if len(bt) > NB + 2 else None
        if k is None: print('not rendered: nowhere in this song do the drums and the bass play for a whole game'); sys.exit(3)
        self.t0 = bt[k]; self.bt = np.array(bt[k:k + NB + 1]) - bt[k]; self.dur = float(self.bt[-1]); self.n = int(round(self.dur * FPS)); self.spb = self.dur / NB; self.song_dir = song_dir
        self.L = S.lib(); self.L.init(seed % 9973); self.aimed = None; self.plate = venue(self.venue, seed); self.cam = S.Cam(); self.masks = {}; self.level(song_dir); getattr(self, 'plan_' + self.game)(); self.people(seed); self.title_masks(); c, h = self.c, self.h; p = lambda i: (float(c.x[i]), float(c.z[i])); at = dict(red=p(h['red']), blue=p(h['blue'])); at.update(dict(one=p(self.movers[0]), two=p(self.movers[1]), pair=self.third == 'two') if self.game == 'freeze' else {}); at.update(dict(stuck=p(h['stuck'])) if 'stuck' in h else {}); self.film = SH.Director(SH.shots(self.game, at)); self.hidden = {}

    time = lambda s, b: float(np.interp(b, np.arange(NB + 1), s.bt))
    beat = lambda s, t: float(np.interp(t, s.bt, np.arange(NB + 1)))

    def level(self, song_dir):
        """How loud each part of the song is at every frame, 0..1, quick up and slow down: drums, bass, voice, the rest. The page listens to these."""
        off = float(self.song.get('stems_start_sec') or 0.0); out = []
        for s in ('Drums', 'Bass', 'Vocals', 'Other'):
            f = os.path.join(song_dir, 'stems', s + '.ogg'); sr = SND.sf.info(f).samplerate; y = SND.sf.read(f, start=max(0, int((self.t0 - off) * sr)), frames=int(self.dur * sr) + sr, always_2d=True)[0].mean(1); q = sr / FPS; e = np.array([np.sqrt((y[int(i * q):int((i + 1) * q) + 1] ** 2).mean()) if int(i * q) < len(y) else 0 for i in range(self.n)]); e = np.clip(e / (np.percentile(e, 94) + 1e-6), 0, 1.15) * (e.max() > 1e-3)
            for i in range(1, len(e)): e[i] = max(e[i], e[i - 1] * (.80 if s == 'Drums' else .88))
            out.append(e)
        self.ear = np.array(out)

    # ------------------------------------------------------------ the games' timetables, in beats
    def plan_side(self):
        g = [(0, 4, 'full')]; self.lit = [(0, 4, 'B', 1)]
        def on(a, b, s, rate=1): g.append((a, b, 'drums' if s == 'L' else 'bass')); self.lit.append((a, b, s, rate))
        on(4, 8, 'L'); on(8, 12, 'R'); [on(12 + 2 * k, 14 + 2 * k, 'LR'[k % 2]) for k in range(4)]; [on(20 + k, 21 + k, 'LR'[k % 2]) for k in range(4)]
        if self.spb > .335: [on(24 + k / 2, 24.5 + k / 2, 'LR'[k % 2], 2) for k in range(8)]      # half beats, unless that would flicker (each half stays under 3 a second)
        else: [on(24 + k, 25 + k, 'LR'[k % 2]) for k in range(4)]
        g += [(28, 32, 'hush'), (32, NB, 'full')]; self.lit.append((32, NB, 'B', 1)); self.segs = g; self.tails = (28,); self.quiet = [(28, 32)]
        self.words = [(0, 4, ['PICK', 'A SIDE'], 'disc'), (4, 28, 'DRUMS|BASS', 'halves'), (28, 32, ['NOBODY', 'MOVE'], 'disc'), (32, 40, ['EVERY', 'BODY'], 'disc'), (40, NB, ['EVERY', 'BODY'], 'disc')]
        self.caps = [(.0, 4, 'move only when|your side lights up'), (4, 8, 'left side, you|are the drums'), (8, 12, 'right side, you|are the bass'), (12, 20, 'now keep up'), (20, 28, 'faster'), (33, 40, 'both sides. jump'), (41, NB - .4, self.end())]

    def plan_freeze(self):
        self.rounds = [(8, 12, 14), (18, 22, 24), (28, 33, 36)]; g = []; b = 0
        for a, z, _r in self.rounds: g += [(b, a, 'full'), (a, z, 'leak')]; b = z
        self.segs = g + [(b, NB, 'full')]; self.tails = [a for a, _z, _r in self.rounds]; self.quiet = [(a, z) for a, z, _r in self.rounds]
        sun = self.third == 'sun'
        self.words = [(0, 4, ['ONE', "WON'T", 'FREEZE'], 'disc'), (4, 8, ['READY'], 'disc')]
        for k, (a, z, r_) in enumerate(self.rounds): self.words += [(a, z, ['FREEZE'], 'disc'), (z, r_, ['IT WAS', 'ME'] if k == 2 and sun else (['BOTH', 'OF US'] if k == 2 else ['THERE']), 'disc')] + ([(r_, self.rounds[k + 1][0], ['AGAIN', 'HARDER'], 'disc')] if k < 2 else [(r_, NB, ['EVERY', 'BODY'], 'disc')])
        self.caps = [(0, 4, 'when the music stops,|find who keeps going'), (4, 8, 'you stop too'), (8, 12, 'who is it?'), (12, 14.5, 'earphones in'), (14.5, 18, 'that was the easy one'), (18, 22, 'who is it?'), (22, 24.5, 'way back there'), (24.5, 28, 'last one'), (28, 33, 'who moved?'),
                     (33, 36.5, 'nobody in the crowd did' if sun else 'there were two'), (36.5, 41, 'okay. jump'), (42, NB - .4, self.end())]

    def plan_wave(self):
        # (start, end, dir): the crest goes from one edge to the other; at the middle it is on you
        self.passes = [(4, 8, 1), (8, 12, -1), (12, 14, 1), (14, 16, -1), (16, 18, 1), (18, 20, -1), (20, 21, 1), (21, 22, -1), (22, 23, 1), (23, 24, -1)]; self.segs = [(0, NB, 'full')]; self.tails = (); self.quiet = [(28, 32)]
        self.words = [(0, 4, ['CATCH', 'THE', 'WAVE'], 'disc'), (4, 12, ['WAIT', 'FOR IT'], 'disc'), (12, 20, ['QUICKER'], 'disc'), (20, 24, ['GO GO', 'GO GO'], 'disc'), (24, 28, ['HERE', 'IT COMES'], 'disc'), (28, 32, ['OH NO'], 'disc'), (32, NB, ['EVERY', 'BODY'], 'disc')]
        self.caps = [(0, 4, 'you are|the empty spot'), (4, 12, 'jump when it|gets to you'), (12, 20, 'twice as fast'), (20, 24, "don't stop"), (24, 28, 'big one'), (28, 32, 'it stopped|right next to you'), (33, 40, 'there it is'), (41, NB - .4, self.end())]

    def plan_down(self):
        self.segs = [(0, 4, 'full'), (4, 8, 'low3000'), (8, 12, 'low1400'), (12, 28, 'low700'), (28, 32, 'hush'), (32, NB, 'full')]; self.tails = (28,); self.quiet = [(28, 32)]
        self.words = [(0, 4, ['GET', 'LOW'], 'disc'), (4, 8, ['LOWER'], 'disc'), (8, 12, ['LOWER', 'THAN', 'THAT'], 'disc'), (12, 20, ['STAY', 'DOWN'], 'disc'), (20, 28, ['NOT', 'YET'], 'disc'), (28, 32, ['WAIT'], 'disc'), (32, NB, ['UP'], 'disc')]
        self.caps = [(0, 4, 'go down|with the music'), (4, 8, 'bend your knees'), (8, 12, 'touch the floor'), (12, 20, 'feel that in|your legs?'), (20, 28, 'hold it. hold it'), (28, 32, 'shh'), (33, 40, 'jump'), (41, NB - .4, self.end())]

    def end(self): return ENDS[self.joke][self.say]

    # ------------------------------------------------------------ who is there
    def people(self, seed):
        lane = lambda x, z, r=.47: [(x * q / z, q, r) for q in np.arange(z - .8, 5.9, -.6)]      # nobody stands between them and us
        rng = np.random.default_rng(seed * 31 + 7); g = self.game; keep = [(-1.08, 9.2, .5), (1.08, 9.2, .5)] if g == 'side' else [(0, 12.0, .80)] + lane(0, 12.0) + [(-1.25, 12.0, .46), (1.25, 12.0, .46)] if g == 'wave' else [(-1.5, 9.3, .5), (1.7, 9.9, .5)]
        self.nap_at = (2.5, 9.6) if self.joke == 'nap' else (4.3, 10.6); self.ring_at_ = (0, 10.6) if g == 'side' else (-2.6, 11.4) if self.joke == 'ring' else (-4.6, 12.4); self.ride_at = [(-3.5, 9.4), (3.0, 12.2), (-1.9, 14.8), (4.6, 8.4)]; keep += [(x, z, .42) for x, z in self.ride_at]
        if self.joke == 'ring': keep += [(-2.6, 11.4, .8)] if g != 'side' else [(0, 10.6, .3)]
        if self.joke == 'nap': keep += [(2.5, 9.6, .6)]
        if self.joke in ('ring', 'nap'): keep += lane(*keep[-1][:2], .40)
        if self.joke == 'stuck': keep += [(.3, 11.4, .95)] + lane(.3, 11.4)
        c = self.c = PP.Crowd(rng, aisle=.66 if g == 'side' else .05, keep=keep, cut=None if g == 'side' else (6.6, 7.3)); self.h = {}
        def join(name, x, z, **k):      # somebody with a part: one more row entry in every array
            for a in ('x', 'z', 'row', 'h', 'w', 'yaw', 'skin', 'top', 'pants', 'haircol', 'hair', 'wear', 'shade', 'hat', 'm1', 'm2', 'amp', 'off', 'start', 'd', 'hop', 'breath', 'sec', 'high', 'air'): v = getattr(c, a); setattr(c, a, np.concatenate([v, v[:1]]))
            i = self.h[name] = c.n; c.n += 1; c.x[i], c.z[i] = x, z; c.row[i] = c.row[int(np.argmin(np.abs(c.z[:i] - z)))]; d = dict(h=1., w=1., yaw=0., hat=0, shade=False, off=0., wear=1, hair=0, amp=1.1, high=False); d.update(k); [getattr(c, a).__setitem__(i, v) for a, v in d.items()]; return i
        pump, fist = PP.NAMES.index('pump'), PP.NAMES.index('fist'); hats = {'side': ((-1.08, 9.2), (1.08, 9.2)), 'wave': ((-1.25, 12.0), (1.25, 12.0))}.get(g, ((-1.5, 9.3), (1.7, 9.9)))
        join('red', *hats[0], hat=1, top=v3(.80, .10, .08), pants=v3(.10, .11, .18), haircol=v3(.10, .05, .03), hair=2 if False else 0, skin=v3(.86, .56, .40), m1=pump, m2=fist); join('blue', *hats[1], hat=2, top=v3(.10, .34, .85), pants=v3(.10, .10, .13), skin=v3(.86, .56, .40), m1=fist, m2=pump, yaw=-.1)
        if self.joke == 'switch': join('runner', 0, 9.9, top=v3(1, .96, .80), pants=v3(.85, .82, .70), hair=1, haircol=v3(.05, .03, .02), h=1.02, m1=PP.NAMES.index('roof'), m2=pump)
        if self.joke == 'nap' or g != 'freeze': join('nap', *self.nap_at, top=v3(.90, .88, .80), hair=6, wear=1)
        if self.joke == 'ring' or g in ('wave', 'down'): x, z = self.ring_at_; join('he', x - .36, z, top=v3(.95, .93, .88), pants=v3(.08, .08, .1), yaw=-1.0, wear=3, w=1.05); join('she', x + .42, z + .02, top=v3(1, .90, .55), wear=2, hair=2, haircol=v3(.05, .03, .02), yaw=.9, h=.95)
        if self.joke == 'stuck': join('stuck', .3, 11.5, top=v3(1.3, 1.25, 1.1), pants=v3(.9, .85, .7), hair=7, w=1.25)
        q = np.random.default_rng(seed + 17); bright = [v3(1, .92, .74), v3(1, .72, .30), v3(.55, .85, 1), v3(1, .55, .62), v3(.70, 1, .62)]; any_ = lambda: dict(hair=int(q.integers(0, 6)), wear=int(q.integers(0, 4)), top=bright[int(q.integers(0, 5))], m1=pump, m2=PP.NAMES.index('fist'))
        self.riders = [(join('under%d' % k, x, z, **dict(any_(), h=1.05)), join('rider%d' % k, x, z - .05, **dict(any_(), h=.86))) for k, (x, z) in enumerate(self.ride_at)]      # up on somebody's shoulders
        self.surf = [join('surf%d' % k, 0, 9., **dict(any_(), h=.95, wear=(0, 3, 2)[k])) for k in range(3)]                          # carried over everybody's heads
        self.conga = [] if g == 'side' else [join('conga%d' % k, -8, 6.95, **dict(any_(), h=1.0)) for k in range(17)]
        self.backs = [join('back%d' % k, 0, -60, hair=(1, 5)[k], top=(v3(.95, .92, .84), v3(.16, .16, .20))[k], h=1.04, high=False) for k in (0, 1)]          # the two whose shoulders we look over
        self.pack = np.ones(c.n, bool); self.pack[[self.h[k] for k in self.h]] = False                                                 # everybody without a part
        c.mood = np.zeros(c.n); c.shut = np.zeros(c.n, bool); on = lambda x, z: c.nearest(x, z)
        if g == 'freeze':
            q = np.random.default_rng(seed + 5); s = 1 if q.random() < .5 else -1; self.movers = [on(-s * 2.7, 9.0), on(s * 3.6, 13.6)]; self.third_m = [on(-s * .6, 16.5), on(s * 3.4, 11.0)] if self.third == 'two' else []
            for i in self.movers + self.third_m: c.off[i] = 0; c.top[i] = v3(.94, .92, .86); c.shade[i] = False
            c.m1[self.movers[0]] = c.m2[self.movers[0]] = PP.NAMES.index('lasso'); c.m1[self.movers[1]] = c.m2[self.movers[1]] = PP.NAMES.index('clap')
            for i in self.third_m: c.m1[i] = c.m2[i] = PP.NAMES.index('cool')
            self.pack[self.movers + self.third_m] = False
            for i in self.movers + self.third_m: c.x[self.pack & (np.abs(c.x - c.x[i] * (.35 + .65 * c.z / c.z[i])) < .62) & (c.z < c.z[i] + .1) & (c.z > c.z[i] - 3.2)] = 99.      # a fair game: nobody right in front of an answer
            self.wearers = [self.h['red'], on(-.3, 11.8), on(3.3, 11.4), on(.2, 8.2)] if self.joke == 'hat' else [self.h['red']]
        self.side = np.where(c.x < 0, 0, 1); self.white = v3(.55, .55, .55)

    def title_masks(self):
        t = self.song['title'].upper(); self.title = S.arch(t, 960, 330, 176, bow=6, name='chango-latin-400-normal.woff2' if len(t) <= 12 else 'Anton-Regular.ttf'); x = np.linspace(-1, 1, self.title.shape[1])[None]; soft = np.clip(.5 - x * 12, 0, 1); self.tl = np.ascontiguousarray((self.title * soft).astype(np.uint8)); self.tr = np.ascontiguousarray((self.title * (1 - soft)).astype(np.uint8)); self.band = S.arch('CLOSE QUARTERS', 560, 46, 0, name='Anton-Regular.ttf')

    # ------------------------------------------------------------ one frame
    def clock(self, b, s=None):
        """The beats a side has been allowed (side), or that anybody has (the quiet spans do not count)."""
        if self.game == 'side': return sum(rate * max(0, min(b, z) - a) for a, z, w, rate in self.lit if w in ('B', s))
        return b - sum(max(0, min(b, z) - a) for a, z in self.quiet)

    def crest(self, b):
        """Where the wave is, in metres across at the middle row (None: there is none), and how big."""
        E = 5.2
        for a, z, d in self.passes:
            if a <= b < z: return d * E * (2 * (b - a) / (z - a) - 1), 1.0
        if 24 <= b < 28: return -6.4 + (6.4 - 1.05) * float(sm(24, 27.6, b)), 1.15
        if 28 <= b < 32: return -1.05, 1.15
        return None, 0.0

    def pal(self, b):
        """The round's colours: `side` keeps its two (they are the teams) under a new sky each round; the others change both."""
        names = list(PALETTES); k0 = names.index(self.palette); cuts = {'side': (12, 20, 28), 'freeze': (14, 24, 36), 'wave': (12, 20, 28), 'down': (12, 20, 28)}[self.game]; k = sum(b >= c for c in cuts); k = 0 if b >= (36 if self.game == 'freeze' else 32) else k
        skies = [(self_s0, self_s1) for self_s0, self_s1 in ((v3(.008, .004, .026), v3(.090, .016, .13)), (v3(.004, .014, .045), v3(.012, .085, .13)), (v3(.030, .004, .022), v3(.16, .035, .035)), (v3(.004, .004, .020), v3(.030, .022, .16)))]
        p = PALETTES[names[(k0 + (0 if self.game == 'side' else k)) % 4]]; return p[:4] + skies[(k0 + k) % 4]

    def light(self, b):
        """levels and hues of the two halves of the sun, the sun's place, a flash"""
        self.A, self.B, self.rA, self.rB, self.s0, self.s1 = self.pal(b); g = self.game; k = b - math.floor(b); pulse = math.exp(-4.2 * k); hL, hR, eL, eR = self.A, self.B, self.rA, self.rB; x, y = 540., 792.; quiet = any(a <= b < z for a, z in self.quiet)
        if g == 'side':
            lv = [0., 0.]
            for a, z, w, _r in self.lit:
                for i, s in enumerate('LR'):
                    if w in ('B', s) and a - .02 <= b: lv[i] = max(lv[i], float(sm(a - .02, a + .06, b) * (1 - sm(z - .10, z + .02, b))))
            if b >= NB - .11 or b < .1: lv = [1., 1.]
            la, lb = lv
        elif g == 'freeze':
            f = max([float(sm(a - .03, a + .08, b) * (1 - sm(z - .05, z + .05, b))) for a, z in self.quiet]); mixv = lambda p, q: p * (1 - f) + q * f; hL = hR = mixv(self.A, self.B); eL = eR = mixv(self.rA, self.rB); la = lb = 1 - .42 * f
            if self.third == 'sun' and 28 <= b < 33: x += 34 * math.sin((b - 28) * math.pi); y -= 26 * abs(math.sin((b - 28) * math.pi))      # it is the sun that is dancing
        elif g == 'wave':
            c, _ = self.crest(b); hL, hR, eL, eR = self.B, self.B, self.rB, self.rB; la = lb = .62
            if b >= DROP or b < 4 or b > NB - 1: f = float(sm(DROP - .03, DROP + .06, b)) if b > 4 else 1 - float(sm(3.4, 4, b)); hL = hR = self.B * (1 - f) + self.A * f; eL = eR = self.rB * (1 - f) + self.rA * f; la = lb = .62 + .38 * f
        else:
            d = self.depth(b); hL = hR = self.A * (1 - d) + self.B * d; eL = eR = self.rA * (1 - d) + self.rB * d; la = lb = 1 - .45 * d; y += 176 * d
        if quiet and g in ('side',): la = lb = .0
        p = 0 if quiet else pulse; return la * (1 + .10 * p), lb * (1 + .10 * p), hL, hR, eL, eR, x, y, quiet

    def depth(self, b): return float(max(0, .34 * sm(4, 4.8, b) + .33 * sm(8, 8.8, b) + .33 * sm(12, 12.9, b) - sm(DROP - .02, DROP + .22, b)))

    def bodies(self, b):
        """Everybody's pose, how high they are off the ground, and how much of the light each one gets (and of which colour)."""
        c = self.c; n = c.n; g = self.game; J = np.zeros(n); drop = b >= DROP and (g != 'freeze' or b >= 36); c.mood[:] = 0; c.shut[:] = False; self.x_ = c.x.copy(); self.z_ = c.z.copy(); self.yaw_ = c.yaw.copy()
        if g == 'side': ph = np.where(self.side == 0, self.clock(b, 'L'), self.clock(b, 'R'))
        else: ph = np.full(n, self.clock(b))
        ph = ph.astype(float)
        if g == 'freeze':
            fr = next((k for k, (a, z) in enumerate(self.quiet) if a <= b < z), None)
            if fr is not None:
                who = [self.movers[0]] if fr == 0 else [self.movers[1]] if fr == 1 else self.third_m; ph[who] += b - self.quiet[fr][0]
            for k, i in enumerate(self.movers): a, z = self.quiet[k]; ph[i] += (z - a) * (b >= z)
            for i in self.third_m: a, z = self.quiet[2]; ph[i] += (z - a) * (b >= z)
        pose = c.dance(ph)
        u = (ph + c.off) % 1; on = np.array([next((1. for a, z, w, _r in self.lit if a <= b < z and w in ('B', s)), 0.) for s in 'LR'])[self.side] if g == 'side' else np.full(n, 0. if any(a <= b < z for a, z in self.quiet) else 1.)
        J = on * (.13 + .24 * c.high) * c.hop * np.maximum(0, 4 * u * (1 - u) - .1) * (1 if g != 'down' else 1 - self.depth(b)); self.ph = ph
        home = float(sm(NB - 1, NB, b)); tr = (np.sin(ph * math.pi / 2 + c.sec * 1.3) * (1 - home) + np.sin((b - NB) * math.pi / 2 + c.sec * 1.3) * home) * np.where(c.sec % 3 == 0, .34, .16) * self.pack; self.x_ += tr                       # sections go left and right together
        k = np.floor(ph + c.off).astype(int) + c.start; sp = np.where((k // 8) % 2 == 0, c.m1, c.m2) == PP.NAMES.index('spin'); self.yaw_ += sp * (k % 2) * 2 * math.pi * PP.ease(u, .8) * (b < NB - 1)
        if g == 'wave':
            x, amp = self.crest(b); idle = PP.KEYS[PP.NAMES.index('cool')][np.floor(ph).astype(int) % 8]; idle = pose * .45 + idle * .55; e = np.zeros(n)
            if x is not None: v = c.x / (.34 + .083 * c.z); e = np.exp(-((v - x) / .95) ** 2) * amp; front = (b >= 27.6) & (v > -.95 + 0 * v); e = np.where((b >= 24) & (b < DROP) & (v > -.95), e * .0, e)
            if b >= 28 and b < DROP: e = np.where(np.abs(v + 1.05) < 1.1, e, 0)
            up = np.stack(PP.AIR)[c.air] if b >= 20 else PP.P(0, -.02, hn=.05, L=(.10, .51, .05), R=(.10, .51, .05)); f = 1 - float(sm(3.2, 4, b)) if b < 5 else 0.; base = pose * f + idle * (1 - f); pose = base * (1 - np.minimum(1, e))[:, None] + up * np.minimum(1, e)[:, None]; J = J * .35 * (1 - np.minimum(1, e)) + (.72 * e ** 2 * c.hop if not 28 <= b < DROP else .55 * e ** 2); self.e = e; c.mood[:] = e > .4
        if g == 'down':
            d = self.depth(b); low = PP.P(0, .58, lf=.46, hn=-.02, L=(.02, -.34, .36), R=(.02, -.34, .36), l=(.10, 0, .02), r=(.10, 0, .02)); q = np.minimum(1, d * c.hop / c.hop.mean() * .97)[:, None]; pose = pose * (1 - q) + low * q
            if d > 0: pose[:, 1] += .035 * np.sin(np.floor(b * 2) * 2.1 + c.breath) * (0 if 28 <= b < 32 else 1) * d
        if drop or b > NB - 1:
            jp, jj = c.jumping(np.full(n, b)); q = float(sm(NB - 1, NB, b)) if b > NB - 1 else 0.; pose = jp * (1 - q) + c.dance(np.full(n, b - NB)) * q; J = jj * (1 - q); c.mood[:] = 1
            if q > .5: c.mood[:] = 0
        if g == 'freeze':                                                     # they jump on the last beat and stop up there
            for k, (a, z) in enumerate(self.quiet):
                if a - .5 < b < z + .3:
                    w = float(sm(a - .5, a - .02, b)) if b < z else 1 - ((b - z) / .3) ** 2; hang = np.array([.42, .72, 1.05])[k] * (.55 + .75 * (c.breath / 6.28)); air = np.stack(PP.AIR)[(c.air + k * 2) % len(PP.AIR)]; it = np.ones(n, bool); it[self.movers + self.third_m] = False
                    q = (w * it)[:, None]; pose = pose * (1 - q) + air * q; J = np.where(it, J * (1 - w) + hang * w, J * (1 - w) + (hang * w if k else 0))
        self.places(b, pose, J); self.story(b, pose, J, drop); self.carried(b, pose, J); return pose, J

    def pit(self, b):
        """The hole that opens in the crowd: middle x, z, radius, whether people run round in it."""
        g = self.game; o = lambda a, z, r, back=.4: r * float(sm(a, a + 1.6, b) * (1 - sm(z, z + back, b)))
        if b >= 39: return 0., 10.6, o(39.4, 43.4, 2.5, .9), True
        if g == 'freeze': return 0., 10.6, o(33.3, 36, 2.6), True
        if g == 'wave': return 0., 12., o(28.1, 32, 1.9), False
        if g == 'down': return .3, 11.2, o(20, 32, 2.5), False
        return 0., 10., 0., False

    def places(self, b, pose, J):
        """Where the crowd has got to: the pit, and in `side` the two halves backing off for a run at each other."""
        c = self.c; g = self.game; x0, z0, R, run = self.pit(b)
        if R > .02:
            who = self.pack.copy(); who[[i for p in self.riders for i in p]] = True; dx, dz = self.x_ - x0, (self.z_ - z0); d = np.hypot(dx, dz) + 1e-3; push = np.sqrt(d * d + R * R * np.exp(-(d / 7) ** 2)) / d; self.x_ = np.where(who, x0 + dx * push, self.x_); self.z_ = np.where(who, z0 + dz * push, self.z_)
            if run:
                idx = np.argsort(np.where(self.pack, np.hypot(c.x - x0, c.z - z0), 99))[:14]; q = min(1, R / 1.6); th = np.arange(14) / 14 * 2 * math.pi + b * 1.25 + .2 * np.sin(np.arange(14) * 5); rr = R * (.66 + .16 * np.sin(np.arange(14) * 2.4)); self.x_[idx] = self.x_[idx] * (1 - q) + (x0 + rr * np.cos(th)) * q; self.z_[idx] = self.z_[idx] * (1 - q) + (z0 + rr * np.sin(th)) * q
                self.yaw_[idx] = self.yaw_[idx] * (1 - q) + (math.pi - th) * q; k = b * 2 + np.arange(14) * .37; kn = PP.KEYS[PP.NAMES.index('knees')]; f = np.floor(k).astype(int); e = np.minimum(1, (k - f) * 1.8)[:, None]; w = kn[f % 8] * (1 - e) + kn[(f + 1) % 8] * e; w[:, 4] += .35; pose[idx] = pose[idx] * (1 - q) + w * q; J[idx] = J[idx] * (1 - q) + .16 * np.abs(np.sin(k * math.pi)) * q; self.lift[idx] = np.maximum(self.lift[idx], .75 * q)
        if g == 'side' and b >= 20:
            gone = [min(1, (self.clock(min(b, 28), s) - self.clock(20, s)) / max(1e-6, self.clock(28, s) - self.clock(20, s))) for s in 'LR']; sg = np.where(self.side == 0, -1, 1); back = np.array(gone)[self.side] * 1.15 * (1 - float(sm(32, 32.45, b))); hit = .50 * float(sm(32, 32.45, b) * (1 - sm(35, 38, b))); self.x_ += sg * (back - hit) * (self.pack | np.isin(np.arange(c.n), [i for p in self.riders for i in p]))

    def carried(self, b, pose, J):
        """The ones on shoulders, the ones on everybody's hands, the conga line, the two backs."""
        c = self.c; g = self.game; ph = self.ph; low = self.depth(b) if g == 'down' else 0.
        for i, j in self.riders: self.x_[j] = self.x_[i]; self.z_[j] = self.z_[i] - .05; self.yaw_[j] = self.yaw_[i]; arms = pose[j].copy(); pose[j] = PP.RIDE; pose[j][7:13] = arms[7:13] * .5 + PP.RIDE[7:13] * .5; pose[j][3] = .10 * math.sin(ph[i] * math.pi); J[j] = J[i] + .64 - .52 * low; pose[i][7:13] = [.02, .06, .20, .02, .06, .20]; c.mood[j] = 1; self.glow(i, .15)
        act = [self.clock(b, s) / self.clock(NB, s) for s in 'LR'] if g == 'side' else [self.clock(b) / self.clock(NB)] * 2
        for k, (i, (x, z, rx, rz, s, a0)) in enumerate(zip(self.surf, ((-3.0, 9.2, 1.5, 2.4, 0, .5), (3.2, 10.8, 1.6, 2.8, 1, 2.6), ((-4.2, 15., 1.8, 2.5, 0, 4.) if g == 'side' else (0., 15.5, 3.6, 1.8, 0, 4.))))):
            a = a0 + 2 * math.pi * act[s] * (1 if k % 2 else -1); q = self.clock(b, 'LR'[s]) if g == 'side' else ph[i]; self.x_[i] = x + rx * math.cos(a); self.z_[i] = z + rz * math.sin(a); self.yaw_[i] = .5 * math.sin(a); p = PP.LIE.copy(); f = .5 + .5 * math.sin(q * math.pi); p[7:10] = [.30 - .1 * f, .10 + .35 * f, .30]; p[10:13] = [.20 + .2 * f, .40 - .3 * f, .20]; p[14] += .20 * f; p[17] += .20 * (1 - f); pose[i] = p
            J[i] = 1.50 + .16 * abs(math.sin(q * math.pi)) - .62 * low + (.35 if g == 'freeze' and any(a_ <= b < z_ for a_, z_ in self.quiet) else 0); c.mood[i] = 1; self.lift[i] = max(self.lift[i], .30)
        for k, i in enumerate(self.conga):
            f = ph[i]; q = math.floor(f); u = float(PP.ease(f - q, .5)); st = [PP.P(0, .06, 0, .06, L=(-.10, -.10, .44), R=(-.10, -.10, .44), l=(0, .16, .16)), PP.P(0, .06, 0, -.06, L=(-.10, -.10, .44), R=(-.10, -.10, .44), r=(0, .16, .16)), PP.P(0, .06, 0, .06, L=(-.10, -.10, .44), R=(-.10, -.10, .44), l=(0, .16, .16)), PP.P(0, .02, 0, -.34, L=(.0, -.05, .44), R=(.0, -.05, .44), r=(.62, .34, .05))]
            hang = J[i] if g == 'freeze' and any(a - .5 < b < z + .3 for a, z in self.quiet) else 0.; pose[i] = st[(q - 1) % 4] * (1 - u) + st[q % 4] * u; pose[i][1] += .30 * low; J[i] = hang + .12 * math.sin(math.pi * min(1, (f - q) * 1.4)); self.x_[i] = -7.5 + 26 * act[0] - k * .64; self.z_[i] = 6.95 + .22 * math.sin(self.x_[i] * 1.1) * .5; self.yaw_[i] = math.pi / 2 - .15; c.mood[i] = 1; self.lift[i] = max(self.lift[i], .35)
        over = self.film.t[self.film.at(b)][6]
        for k, i in enumerate(self.backs): sd = (-1, 1)[k]; self.x_[i] = self.cam.x + sd * .62; self.z_[i] = self.cam.z + 1.62 + .1 * k if over else -60; self.yaw_[i] = math.pi - .12 * sd

    def story(self, b, pose, J, drop):
        """The people with a part. Positions go into x_, poses into place."""
        c = self.c; h = self.h; P = PP.P; run = lambda q: PP.KEYS[PP.NAMES.index('knees')][int(q) % 8]
        quiet = any(a <= b < z for a, z in self.quiet); jk = self.joke; dn = lambda i, q: c.dance([q], [i])[0]
        if 'runner' in h:
            i = h['runner']; X = .98; to = lambda s: -X if s == 'L' else X if s == 'R' else 0.; seg = next(k for k, (a, z, *_r) in enumerate(self.lit + [(28, 32, 'S', 1)]) if a <= b < z); L = self.lit + [(28, 32, 'S', 1)]; a, z, s, rate = L[seg]; prev = 0. if a == 0 else to(next(w for (q, e, w, _r) in L if abs(e - a) < .01)) if a != 32 and s != 'S' else 0.
            tired = 24 <= b < 28; u = float(sm(a + .02, a + min(.62, (z - a) * .8), b)); x = prev + ((to(s) if not tired else 0.) - prev) * u
            if tired: x = X * .55 * math.sin((b - 24) * math.pi * 2) * (1 - (b - 24) / 5)
            moving = (abs(x - prev) > .02 and u < .98 and a > 0) or tired; self.x_[i] = x
            if s == 'S':
                f = float(sm(28, 28.7, b)); lie = P(0, .70, lx=5.0, hx=.05, L=(.10, .20, .30), R=(.45, .05, .05), l=(.62, .02, .05), r=(-.80, .03, .12)); pose[i] = PP.STAND * (1 - f) + lie * f; self.yaw_[i] = 0; c.shut[i] = True; J[i] = 0
            elif moving: k = b * 4; q = k % 1; w0, w1 = run(int(k) - 1), run(int(k)); pose[i] = w0 + (w1 - w0) * min(1, q * 2); d = np.sign((to(s) if not tired else math.cos((b - 24) * math.pi * 2)) - prev) or 1; pose[i][3] = .32 * d; self.yaw_[i] = 1.0 * d; J[i] = .05 * abs(math.sin(k * math.pi)); c.mood[i] = 1
            elif drop: w = float(sm(32.05, 32.9, b) * (1 - sm(45.2, 46.6, b))); pose[i] = pose[i] * (1 - w) + PP.LIE * w; pose[i][8] += .3 * w * math.sin(b * math.pi); J[i] = J[i] * (1 - w) + w * (1.52 + .18 * abs(math.sin(b * math.pi))); self.z_[i] = c.z[i] - 3.6 * math.sin(math.pi * float(np.clip((b - 32.5) / 13.5, 0, 1))); self.yaw_[i] = 1.1 * math.sin((b - 32) * .5) * w      # they pick them up
            else: pose[i] = c.jumping([b], [i])[0][0]; J[i] = c.jumping([b], [i])[1][0] * .6; c.mood[i] = 1
            self.glow(i, .55)
        if 'nap' in h:
            i = h['nap']; aw = float(sm(28.5, 28.9, b) * (1 - sm(31.6, 32.4, b))) if self.game != 'freeze' else max(float(sm(z + .1, z + .4, b) * (1 - sm(z + 1.4, z + 2, b))) for a, z in self.quiet); s = .5 + .5 * math.sin(b * math.pi / 4)
            pose[i] = P(.02, .05 + .02 * s, lf=.10, hx=.07, hn=-.02 - .12 * (1 - aw), L=(-.02, -.48, .06), R=(-.02, -.48, .06)) * (1 - aw) + P(0, .02, tw=.0, hx=.05 * math.sin(b * 5), L=(.2, -.10, .2), R=(.2, -.10, .2)) * aw; J[i] = 0; c.shut[i] = aw < .5; c.mood[i] = aw > .5; self.yaw_[i] = .5 * math.sin((b - 28) * 3) * aw; c.shade[i] = False; self.glow(i, .25)
        if 'he' in h:
            a, s = h['he'], h['she']; steps = {'side': (8, 12, 20, 28, 32), 'freeze': (4, 14, 24, 35, 36), 'wave': (4, 12, 20, 28, 32), 'down': (4, 8, 12, 28, 32)}[self.game]; k1, k2, k3, k4, k5 = steps; kn = float(sm(k1, k1 + 1.2, b) * (1 - sm(k5 - .2, k5 + .4, b))); box = float(sm(k2, k2 + .8, b)); aw = float(sm(k3, k3 + .8, b)); yes = float(sm(k4 + 1.4, k4 + 2, b)); hug = float(sm(k5, k5 + .6, b) * (1 - sm(NB - 1, NB, b)))
            stand = P(0, .02, L=(.05, -.46, .1), R=(.05, -.46, .1)); kneel = P(0, .37, lf=.02, L=(-.10, -.16 + .10 * box, .30 + .16 * box), R=(-.10, -.16 + .10 * box, .30 + .16 * box), l=(.02, 0, .26), r=(.02, .03, -.40))
            pose[a] = stand * (1 - kn) + kneel * kn; gasp = P(0, .03, lf=.05, hn=-.05, L=(-.16, .10, .16), R=(-.16, .10, .16)); nod = P(0, .03, lf=.08, hn=-.05 - .08 * abs(math.sin(b * 4)), L=(-.16, .10, .16), R=(-.16, .10, .16)); pose[s] = stand * (1 - aw) + (gasp * (1 - yes) + nod * yes) * aw; J[a] = J[s] = 0
            emb = P(0, .02, lf=.12, L=(-.12, .06, .40), R=(-.12, .06, .40)); jj = .16 * abs(math.sin(b * math.pi)) * hug
            for i, d in ((a, .20), (s, -.18)): pose[i] = pose[i] * (1 - hug) + emb * hug; J[i] = jj; self.x_[i] = c.x[i] + d * hug; c.mood[i] = max(aw * (i == s), hug) > .5; self.glow(i, .40)
            self.ring = (a, box * (1 - hug))
        if jk == 'late' and quiet and 29.2 <= b < 31.2: i = h['red']; u = (b - 29.2) / 1.1; p, _ = c.jumping([0.0], [i]); q = max(0, 4 * u * (1 - u)); k = float(sm(29.2, 29.5, b) * (1 - sm(30.2, 30.8, b))); pose[i] = pose[i] * (1 - k) + p[0] * k; J[i] = .42 * q; c.mood[i] = 1; self.glow(i, .6); self.yaw_[i] = .8 * float(sm(30.4, 30.7, b) * (1 - sm(31, 31.2, b)))
        if self.game == 'freeze' and jk == 'hat':
            k = sum(b >= a for a, _z in self.quiet); own = self.wearers[k] if b < NB - .5 else self.wearers[0]; c.hat[self.wearers] = 0; c.hat[own] = 1
        if 'stuck' in h:
            i = h['stuck']; J[i] = 0
            if b >= 12: w = .5 + .5 * math.sin(b * math.pi); back = float(sm(NB - 1, NB, b)); try_ = .10 * w * (b >= 32); low = P(0, .55 - try_, lf=.25, hx=.05 * w, L=(.14, -.40, .30), R=(.05, -.10 - .1 * w, .30) if b < 36 else (.10, .30 + .18 * w, .20), l=(.10, 0, .10), r=(.10, 0, .10)); pose[i] = low * (1 - back) + pose[i] * back; self.glow(i, .3); c.mood[i] = 1

    def glow(self, i, v): self.lift[i] = max(self.lift[i], v)

    def draw(self, i, post=True):
        t = i / FPS; b = min(NB - 1e-4, self.beat(t)); c = self.c; L = self.L; self.lift = np.zeros(c.n); g = self.game; dr, ba, vo, ot = self.ear[:, min(i, self.n - 1)]; cam = self.cam
        la, lb, hL, hR, eL, eR, sx, sy, quiet = self.light(b); k = b - math.floor(b); pulse = 0 if quiet else math.exp(-4.5 * k); drop = b >= (DROP if g != 'freeze' else 36); self.quiet_ = quiet; first = DROP if g != 'freeze' else 36
        if quiet: dr = ba = vo = ot = 0.
        elif g == 'side' and not drop and b >= 4: dr, ba, vo, ot = dr * (la > .5), ba * (lb > .5), 0., 0.
        v, shot, drag = self.film.view(b); word = next((w for w in self.words if w[0] <= b < w[1]), None); hit = math.exp(-7 * (b - word[0])) * (word[0] > 0 and b - word[0] > .16) if word else 0.; shake = 9 * hit + (16 * math.exp(-1.6 * (b - first)) if drop else 0)
        cam.set(v[0] + .05 * math.sin(b * math.pi / 3), v[1] * (1 - .035 * pulse * (not quiet)), v[2] + .10 * pulse, v[3], v[4] + .010 * math.sin(b * math.pi) * (not quiet), 1130 * v[5] * (1 + .030 * pulse * (1.6 if drop else 1)), shake * math.sin(t * 71)); L.aim(540, 792, cam.f / 1130, cam.roll, *cam.far(540, 905))
        R = 296 * (1 + .075 * ba + .02 * pulse); full = lambda q: self.clock(q, 'L') + self.clock(q, 'R') if g == 'side' else self.clock(q); act = full(b) / full(NB); self.act = act      # 0..1 over the video, stopping when they stop: everything that turns comes home for the loop
        dim = lambda h: min(1., .17 / float(h @ v3(.3, .55, .15))); dL, dR = dim(hL), dim(hR)      # a bright yellow or green would bleach the ground and the haze
        L.sky(S.a32([sx, sy, R, *self.s0, *self.s1, *hL, *hR, la, lb, act * math.pi * 2, .10 + .22 * dr, 60, act * math.pi * 2, .55 + .5 * ot, k * 1.1 if not quiet else 0., 909, sx if g == 'freeze' else 540, dL, dR, act * 2 * math.pi * 9]))
        self.birds(b); self.fireworks(b, first)
        L.plate(self.plate, S.a32([.006, .004, .014, *(hL * la * .14), *(hR * lb * .14), 540, 420, 1010, .05 + .24 * (dr if g == 'side' else ba) if la > .2 and not quiet else 0, .05 + .24 * ba if lb > .2 and not quiet else 0, act * 2 * math.pi * 12]))
        self.lettering(b, la, lb, hL, hR, eL, eR, sx, sy, R / 296)
        pose, J = self.bodies(b); x0, yw, z0 = c.x, c.yaw, c.z; c.x, c.yaw, c.z = self.x_, self.yaw_, self.z_; D = cam.depth(c.x, c.z)
        joints, WL, loc = PP.limbs(c, pose, J); s = sm(-.35, .35, c.x)[:, None] if g == 'side' else (c.x > 0)[:, None].astype(float); hue = hL * (1 - s) + hR * s; edge = eL * (1 - s) + eR * s; lev = la * (1 - s[:, 0]) + lb * s[:, 0]
        if g == 'wave' and b < DROP and b >= 4: e = np.minimum(1, self.e)[:, None]; hue = self.B * (1 - e) + self.A * e; edge = self.rB * (1 - e) + self.rA * e; lev = .42 + .75 * e[:, 0]
        lev = np.maximum(lev, self.lift); near = np.clip((D - .9) / 2.0, .10, 1); fill = (hue * .95 + .05) * (lev * (.78 + .16 * pulse) * near)[:, None] + v3(.010, .012, .036); rim = edge * (lev * 1.55)[:, None] + v3(.030, .040, .10)
        fill *= np.minimum(1, .30 / (hue @ v3(.3, .55, .15) + .05))[:, None] ** .35
        lf = self.lift[:, None] * (1 - np.minimum(1, (la + lb) / 2)); fill += lf * v3(.42, .40, .40); rim += lf * .25; fill += (self.lift * near)[:, None] * .10
        caps, dep = S.capsules(c, joints, WL, loc, cam, fill, rim, cam.far(540, sy)); hide = self.out_of_the_way(shot, x0, z0); caps[hide, :, 0:6] = [-9999, -9999, 0, -9999, -9999, 0]
        pl, sp = S.pile(D, caps, dep, self.props(b, joints, fill, rim, D)); rows = []
        for a, m, zz in sp: am = .085 * min(1, max(0, (zz - 2.5) / 9)); rows.append([a, m, cam.hor + (cam.h - 1.9) * cam.f / zz, cam.hor + cam.h * cam.f / zz, am, *(hL * la * .34 * dL + .006), *(hR * lb * .34 * dR + .006)])
        L.crowd(pl, S.a32(rows), len(rows), float(cam(v3(0, 1., 12.))[0])); self.smoke(b, first, hL * la + hR * lb)
        bm = []; swing = act * 2 * math.pi
        for q in range(5):
            for sd, co, lv in ((-1, hL, la), (1, hR, lb)): th = sd * ((-.03 if g == 'side' else -.12) + .10 * q + (.05 if g == 'side' else .26) * math.sin(swing * 8 + q * 1.7)) + cam.roll; bm.append([540 + sd * (60 + q * 150), -80, math.sin(th), math.cos(th), .075, *(co * lv * (.08 + .20 * dr))])
        L.air(S.a32(bm), len(bm), 1.4 * math.cos(swing) + 5, 1.4 * math.sin(swing) + 5, 1.0)
        if drag > 6: L.smear(int(min(120, drag * .55)))
        if drop: self.confetti(b, hL, hR)
        self.answer(b, joints, *cam.far(sx, sy), R * cam.f / 1130)
        if g == 'wave' and (b < 33.9 or 36 <= b < 40): self.you(b)
        self.over(b, la, lb, hL, hR, eL, eR, vo, pulse); c.x, c.yaw, c.z = x0, yw, z0
        out = np.empty((H, W, 3), np.uint8); fl = .35 * math.exp(-5 * max(0, b - DROP)) * (b >= DROP) * (g != 'freeze'); L.finish(out, 1.28 + fl, .50, i); return out

    def out_of_the_way(self, shot, x, z):
        """Who would stand between the camera and what this shot is for: they are left out of it from its first frame to its last."""
        last = len(self.film.t) - 1
        if shot in (0, last) and last not in self.hidden and not getattr(self, 'pair_', 0): self.pair_ = 1; self.out_of_the_way(0, x, z); self.out_of_the_way(last, x, z)
        if shot not in self.hidden:
            _a, _z, p, q, _how, see, _over = self.film.t[shot]; h = np.zeros(self.c.n, bool)
            if see:
                for v in (np.array(p) * (1 - u) + np.array(q) * u for u in (0, .5, 1)):
                    if v[1] > 5.5: continue
                    dx, dz = see[0] - v[0], see[1] - v[2]; n = math.hypot(dx, dz); u = ((x - v[0]) * dx + (z - v[2]) * dz) / n; w = np.abs((x - v[0]) * dz - (z - v[2]) * dx) / n; h |= (u > -.3) & (u < min(n - .45, 6.5 if len(see) == 2 else 9.)) & (w < (.46 if _how == 'push' else .26) + (.075 if len(see) == 2 else .27) * np.maximum(0, u))
            h &= self.pack; self.hidden[shot] = h
            if shot == last: self.hidden[shot] = self.hidden[0] = h | self.hidden[0]      # the last picture is the first one: the same people are in it
        h = self.hidden[shot].copy(); see = self.film.t[shot][5]
        if see and self.game != 'side':                                       # whoever is passing by, only while they are in the way
            i = np.array(self.conga + self.surf); D = self.cam.depth(self.x_[i], self.z_[i]); X = self.cam(np.stack([self.x_[i], D * 0 + 1.2, self.z_[i]], 1))[0]; tx = self.cam(v3(see[0], 1.2, see[1]))[0]; far = self.cam.depth(see[0], see[1]); push = self.film.t[shot][4] == 'push'; h[i] = (D < far - .5) & (np.abs(X - tx) < (520 if push else 230)) & (D < (9 if push else 4.2))
        for i, j in self.riders: h[j] = h[i]
        return h

    def cap(self, p, r0, q, r1, col, fill=(1, 1, 1), rim=(0, 0, 0), sh=1., flat=0): X, Y, s = self.cam(np.asarray(p, float)); U, V, w = self.cam(np.asarray(q, float)); return np.array([X, Y, r0 * s, U, V, r1 * w, *col, *fill, *rim, sh, sh, 0, -1, flat], float)

    def props(self, b, J, fill, rim, D):
        ex = []; c = self.c; cap = lambda i, p, r0, q, r1, col, sh=1., flat=0: self.cap(p, r0, q, r1, col, fill[i], rim[i], sh, flat); g = self.game
        if 'he' in self.h and self.ring[1] > .05: i = self.ring[0]; p = (J['haL'][i] + J['haR'][i]) / 2 + v3(.06, .05, -.08); tw = .7 + .3 * math.sin(b * 9); ex.append((D[i] - .5, np.array([cap(i, p, .052, p + v3(.03, 0, 0), .052, (.05, .02, .03)), cap(i, p + v3(.015, .075, -.02), .034 * self.ring[1], p + v3(.015, .075, -.02), .034 * self.ring[1], tuple(np.array([1.5, 1.4, 1.1]) * tw), 1., 1)])))
        if g == 'freeze':                                              # the one who keeps going has earphones in; you can see them if you know
            for i in self.movers + self.third_m: h = J['hd'][i]; ex.append((D[i] - .12, np.array([cap(i, h + v3(sd * .150, .0, -.02), .046, h + v3(sd * .150, .0, -.02), .046, (1.0, .95, .85), 1.2) for sd in (-1, 1)] + [cap(i, h + v3(sd * .150, .05, -.01), .020, h + v3(sd * .08, .175, -.01), .020, (1.0, .95, .85), 1.2) for sd in (-1, 1)] + [cap(i, h + v3(-.08, .175, -.01), .020, h + v3(.08, .175, -.01), .020, (1.0, .95, .85), 1.2)])))
        if g == 'wave': ex.append((60., np.array([cap(self.h['red'], v3(.46 * math.cos(q), .01, 11.9 + .46 * math.sin(q)), .028, v3(.46 * math.cos(q + .27), .01, 11.9 + .46 * math.sin(q + .27)), .028, (.80, .77, .68), 1., 1) for q in np.arange(24) * math.pi / 12])))       # your spot: a chalk ring on the ground with nobody in it
        # the beach balls: a tap on every other beat, always coming down somewhere else; they stop in the air when everybody stops
        T = self.act * 24
        ex.append(self.horizon(b, fill, rim, D))
        for k in range(2):
            r = np.random.default_rng(self.seed + 40 + k); px, pz = r.uniform(-4.2, 4.2, 24), r.uniform(6.5, 14, 24); f = T + .5 * k; j = int(f) % 24; u = f - int(f); p = v3(px[j] * (1 - u) + px[(j + 1) % 24] * u, 2.05 + (2.3 + k) * 4 * u * (1 - u), pz[j] * (1 - u) + pz[(j + 1) % 24] * u); d = float(self.cam.depth(p[0], p[2]))
            if d > 1.6: q = self.cap(p, .36, p, .36, ((1, .16, .08), (.10, .45, 1))[k], (.75, .72, .70), tuple(rim.max(0) * .6), f * 4.4, 2); ex.append((d, q[None]))
        # telephones held up in the dark
        on = {'side': (28.5, 32), 'wave': (28.5, 32), 'down': (12.5, 32), 'freeze': (99, 99)}[g]
        if on[0] <= b < on[1]:
            who = np.where(self.pack & (c.breath < 2.6) & (D > 1.8))[0]; lit = who[c.hop[who] < .7 + .6 * min(1, (b - on[0]) / 2)]; fade = 1 - float(sm(on[1] - .1, on[1], b))
            for i in lit: p = J['haR'][i]; tw = .75 + .25 * math.sin(b * 2 + c.breath[i] * 9); ex.append((D[i] - .3, np.array([self.cap(p + v3(0, .03, -.03), .035, p + v3(0, .13, -.03), .035, np.array([1.9, 1.8, 1.55]) * tw * fade, flat=1)])))
        return ex

    def horizon(self, b, fill, rim, D):
        """The crowd goes on to the horizon: past thirty metres a person is a head and a coat, hopping."""
        if not hasattr(self, 'back'):
            r = np.random.default_rng(self.seed + 8); z = 30 * (1 - r.random(2300) * .74) ** -1.; x = r.uniform(-1, 1, 2300) * (.52 * z + 5); ok = np.abs(x) > (.9 if self.game == 'side' else 0); self.back = x[ok], z[ok], r.uniform(.35, 1, ok.sum()), r.uniform(.05, .16, ok.sum()), r.random(ok.sum())
        x, z, tone, hop, off = self.back; c = self.c; ph = b if self.game != 'side' else np.where(x < 0, self.clock(b, 'L'), self.clock(b, 'R')); y = hop * 2.4 * np.abs(np.sin((ph + off * .3) * math.pi)) * (0 if self.quiet_ else 1) - (.62 * self.depth(b) if self.game == 'down' else 0); d = self.cam.depth(x, z); far = c.z > 18; F = [fill[far & (c.x < 0)].mean(0), fill[far & (c.x > 0)].mean(0)]; G = [rim[far & (c.x < 0)].mean(0), rim[far & (c.x > 0)].mean(0)]; lf = (x < 0)[:, None]; q = np.zeros((2 * len(x), 20))
        for k, (u, v, r0) in enumerate(((.7, 1.25, .24), (1.62, 1.66, .15))):
            X, Y, s = self.cam(np.stack([x, y + u, z], 1)); U, V, _ = self.cam(np.stack([x, y + v, z], 1)); a = q[k::2]; a[:, 0], a[:, 1], a[:, 2], a[:, 3], a[:, 4], a[:, 5] = X, Y, r0 * s, U, V, r0 * s * (.9 if k else .8); a[:, 6:9] = (tone * (.75 if k == 0 else .35))[:, None]; a[:, 9:12] = np.where(lf, F[0], F[1]); a[:, 12:15] = np.where(lf, G[0], G[1])
        q[:, 15:17] = .9; q[:, 18] = -1; return np.repeat(d, 2), q

    def birds(self, b):
        """A flock crossing the sky once a video (they hang there too while everybody is frozen)."""
        r = np.random.default_rng(self.seed + 3); n = 11; k = np.arange(n); u = (self.act * 2) % 1; X = -260 + 1650 * u - np.abs(k - 5) * 34 + r.uniform(-9, 9, n); Y = 700 - 150 * math.sin(u * 3) + (k - 5) * 15 + r.uniform(-9, 9, n); f = np.sin(self.act * 300 + k) * 9; q = np.zeros((2 * n, 20))
        for j in range(n):
            for s in (0, 1): x, y = self.cam.far(X[j], Y[j]); U, V = self.cam.far(X[j] + (-15, 15)[s], Y[j] - f[j]); q[2 * j + s, :6] = x, y, 3, U, V, 1.2
        q[:, 6:9] = v3(.012, .006, .02); q[:, 19] = 1; self.L.caps_over(S.a32(q), len(q))

    def fireworks(self, b, first):
        if b < first: return
        r = np.random.default_rng(self.seed + 11); out = []; T = self.time(b)
        for k in range(9):
            t = T - self.time(min(NB, first + .15 + k * 1.35)); x, y, sz = r.uniform(120, 960), r.uniform(430, 720), r.uniform(230, 380); n = 34; a = np.arange(n) / n * 2 * math.pi + r.uniform(0, 1); sp = r.uniform(.72, 1, n) * sz; col = [self.A, self.B, v3(1, .9, .6)][k % 3] * 2.2 + .25
            if not 0 < t < 1.5: continue
            f = lambda q: 1 - math.exp(-3.2 * max(0, q)); fade = max(0, 1 - t / 1.45) ** 1.4
            for j in range(n):
                p0, p1 = f(t - .09), f(t); X0, Y0 = self.cam.far(x + math.cos(a[j]) * sp[j] * p0, y + math.sin(a[j]) * sp[j] * p0 + 90 * t * t); X1, Y1 = self.cam.far(x + math.cos(a[j]) * sp[j] * p1, y + math.sin(a[j]) * sp[j] * p1 + 90 * t * t); q = np.zeros(20); q[:6] = X0, Y0, 1.2, X1, Y1, 6.5 * fade + .4; q[6:9] = col * fade; q[19] = 1; out.append(q)
        if out: self.L.caps_over(S.a32(out), len(out))

    def smoke(self, b, first, col):
        """Jets from the edge of the crowd at the drop, and the dust a word kicks up when it lands."""
        t = self.time(b) - self.time(first); q = []; tint = col / (col.max() + .2) * .5 + .28
        if 0 <= t < 2.4:
            for j, x in enumerate((-3.9, -2.3, 2.3, 3.9)):
                for k in range(30):
                    a = t - k * .045
                    if a <= 0: continue
                    up = 1 - math.exp(-2.6 * a); p = v3(x * (1 + .10 * up) + .16 * up * math.sin(k * 2.1 + x), 5.4 * up * (1 - .02 * k), 12.5); X, Y, s = self.cam(p); q.append([X, Y, s * (.24 + .42 * a), *tint, .42 * max(0, 1 - a / 1.7)])
        if q: self.L.puffs(S.a32(q), len(q))

    def confetti(self, b, hL, hR):
        r = np.random.default_rng(self.seed); n = 300; x = r.uniform(-20, W + 20, n); sp = r.uniform(190, 330, n); st = r.uniform(0, 2.2, n); t = (self.time(b) - self.time(DROP if self.game != 'freeze' else 36)) - st; y = -30 + sp * t + 40 * (1 - np.exp(-t.clip(0) * 3)); ok = (t > 0) & (y < H); left = float(1 - sm(NB - 3.5, NB - .6, b))
        a = r.uniform(0, 6.28, n) + t * r.uniform(2, 7, n); fl = np.abs(np.sin(t * r.uniform(3, 8, n) + a)); x = x + 34 * np.sin(t * r.uniform(1, 3, n) + a); s = r.uniform(6, 12, n) * np.where(r.random(n) < .12, 2.6, 1); L_ = s * (.2 + .8 * fl); q = np.zeros((n, 20)); q[:, 0] = x - np.cos(a) * L_; q[:, 1] = y - np.sin(a) * L_; q[:, 2] = q[:, 5] = s * .42; q[:, 3] = x + np.cos(a) * L_; q[:, 4] = y + np.sin(a) * L_
        kind = r.integers(0, 3, n)[:, None]; q[:, 6:9] = np.where(kind == 0, self.A * 1.3 + .05, np.where(kind == 1, self.B * 1.3 + .05, v3(1, .93, .80))) * (.35 + .65 * fl)[:, None]; q[:, 19] = 1; q = q[ok & (r.random(n) < left)]
        if len(q): self.L.caps_over(S.a32(q), len(q))

    def ring_at(self, x, y, r, a, col, wd=9):
        n = 40; q = np.zeros((n, 20)); m = int(n * a); th = -math.pi / 2 + np.arange(n + 1) / n * 2 * math.pi; q[:, 0], q[:, 1], q[:, 3], q[:, 4] = x + r * np.cos(th[:-1]), y + r * np.sin(th[:-1]), x + r * np.cos(th[1:]), y + r * np.sin(th[1:]); q[:, 2] = q[:, 5] = wd; q[:, 6:9] = col; q[:, 19] = 1
        if m: self.L.caps_over(S.a32(q[:m]), m)

    def answer(self, b, J, sx, sy, R):
        if self.game != 'freeze': return
        for k, (a, z, e) in enumerate(self.rounds):
            if z <= b < e + .3:
                u = min(1, (b - z) / .35); fade = 1 - float(sm(e - .1, e + .3, b)); who = [self.movers[0]] if k == 0 else [self.movers[1]] if k == 1 else self.third_m; pts = [(*[float(v) for v in self.cam(J['che'][i] + v3(0, .1, 0))],) for i in who]
                if not who: self.ring_at(sx, sy, R + 26, u, v3(1.3, 1.2, 1.0) * fade, 9); continue
                if len(pts) == 1: self.L.spot(pts[0][0], pts[0][1], min(300, pts[0][2] * 1.05 + 26), 1 - .62 * fade)
                for X, Y, s in pts: self.ring_at(X, Y, min(270, s * .95 + 26), u, v3(1.3, 1.2, 1.0) * fade + v3(.02, .02, .05), 8)

    def you(self, b):
        """The tag over the empty spot; it hops when the wave gets there."""
        x, _ = self.crest(b); e = 1. if b >= DROP else math.exp(-(x / .9) ** 2) if x is not None and b < 24 else 0.; X, Y, s = [float(v) for v in self.cam(v3(0, 1.75, 12.0))]; k = b - math.floor(b); Y -= 26 + (70 * 4 * k * (1 - k) if b >= DROP else 60 * e) + 5 * math.sin(b * math.pi); m = self.mask('you', lambda: S.arch('YOU', 118, 54, 0)); col = v3(1, .95, .82); dk = v3(.01, .004, .02)
        q = np.zeros((2, 20)); q[0, :6] = X - 52, Y, 42, X + 52, Y, 42; q[1, :6] = X, Y + 30, 22, X, Y + 74, 2; q[:, 6:9] = dk; q[:, 19] = 1; o = q.copy(); o[0, [2, 5]] = 50; o[1, [2, 5]] = 32, 9; o[:, 6:9] = col * .9; self.L.caps_over(S.a32(np.concatenate([o, q])), 4); self.put(m, X, Y, 1, col)

    # ------------------------------------------------------------ words
    def mask(self, key, fn):
        if key not in self.masks: self.masks[key] = np.ascontiguousarray(fn())
        return self.masks[key]

    def put(self, m, x, y, s, col, a=1., add=0, rot=0., wave=0., ph=0.): self.L.mask(m, m.shape[1], m.shape[0], float(x), float(y), float(s), *[float(v) for v in col], float(a), add, float(rot), float(wave), float(ph))

    def lettering(self, b, la, lb, hL, hR, eL, eR, sx, sy, grow):
        """What the sun says: dark letters cut out of it while it is lit, its own colour when it is not. A new word falls on it from close up."""
        ink = v3(.020, .004, .030); cur = next((w for w in self.words if w[0] <= b < w[1]), None)
        if not cur: return
        a, z, txt, shape = cur; k = b - math.floor(b); beat = 0 if self.quiet_ else math.exp(-5 * k); u = (b - a) / .30; land = 1. if a == 0 or u >= 2.4 else 1 + 1.5 * (1 - u) ** 2 if u < 1 else 1 - .13 * math.sin((u - 1) / 1.4 * math.pi); al = min(1, u * 3) if a else 1.; cam = self.cam; q = cam.f / 1130 * grow; tilt = 0 if self.quiet_ else .035 * math.sin(math.floor(b) * math.pi + math.pi / 2) * (1 - beat) * (b > .6) * (b < NB - 1)
        if shape == 'halves':
            for side, word, lv, hue, edge in zip((-1, 1), txt.split('|'), (la, lb), (hL, hR), (eL, eR)):
                m = self.mask((word, side), lambda: S.bent([word], 236, 330, side, round_=.86)); j = min(1, lv); X, Y = cam.far(sx + side * 136 * grow, sy - 62); self.put(m, X, Y, q * land * (1 + .13 * j * beat), ink * j + (hue * .42 + .02) * (1 - j), al, rot=cam.roll + tilt * j)
            return
        m = self.mask(tuple(txt), lambda: S.bent(txt, 500, (210, 350, 400)[len(txt) - 1])); j = min(1, (la + lb) / 2); top = sy - 262; f = min(1, (888 - top) / m.shape[0]); y = min(sy - 70, 888 - m.shape[0] * f / 2)      # all of it above the heads on the horizon
        lit = 0. if self.game == 'freeze' and any(a_ <= b < e for a_, e in self.quiet) else float(sm(.12, .5, j)); X, Y = cam.far(sx, y); self.put(m, X, Y, q * land * f * (1 + .05 * beat), ink * lit + v3(.62, .57, .48) * (1 - lit), al, rot=cam.roll + tilt)

    def over(self, b, la, lb, hL, hR, eL, eR, vo, pulse):
        """The bill: who and what, across the top the whole time, riding on the voice; and the line that talks to you."""
        cream = v3(.78, .69, .53); lv = max(.55, min(1, (la + lb) / 2)); c1 = cream * (.55 + .45 * lv); w = 3 + 13 * vo; ph = self.act * 2 * math.pi * 10; s = 1 + .030 * pulse; still = 0 if self.quiet_ else 1; r = .010 * math.sin(b * math.pi / 2) * still
        self.put(self.band, 540, 262 - 5 * pulse, 1, c1); [self.put(m, 540 + 7, 465 + 9 + 7 * pulse, s, h * (.10 + .55 * min(1, l)) + v3(.01, .004, .02), 1, rot=r, wave=w, ph=ph) for m, h, l in ((self.tl, hL, la), (self.tr, hR, lb))]; self.put(self.title, 540, 465, s, c1, rot=r, wave=w, ph=ph)
        cur = next((x for x in self.caps if x[0] <= b < x[1]), None)
        if cur:
            a, z, txt = cur; ls = txt.split('|'); al = float(sm(a - .01, a + .16, b) * (1 - sm(z - .14, z, b))) if a > 0 else 1 - float(sm(z - .14, z, b)); u = (b - a) / .34; pop = 1. if a == 0 or u > 2 else .55 + .53 * u if u < 1 else 1.08 - .08 * (u - 1); tl = (.025 if int(a) % 8 < 4 else -.025) * (a > 0)
            for j, s in enumerate(ls): m, d = self.caption(s); mid = 1470 - 40 * (len(ls) - 1); y = mid + pop * 80 * (j - (len(ls) - 1) / 2); self.put(d, 495, y + 3, pop, v3(.004, .002, .010), .90 * al, rot=tl); self.put(m, 495, y, pop * (1 + .025 * pulse), v3(.86, .80, .68), al, rot=tl)

    def caption(self, s):
        def make():
            from PIL import Image, ImageDraw, ImageFont
            f = ImageFont.truetype(os.path.join(os.path.dirname(HERE), 'fonts', 'Montserrat-ExtraBold.ttf'), 66); w = int(f.getlength(s)) + 90; q = 66
            while w > 960: q -= 2; f = f.font_variant(size=q); w = int(f.getlength(s)) + 90
            im = Image.new('L', (w, 150), 0); ImageDraw.Draw(im).text((w / 2, 75), s, font=f, fill=255, anchor='mm'); return np.asarray(im)
        m = self.mask(('cap', s), make); d = self.mask(('capd', s), lambda: np.clip(cv2.GaussianBlur(cv2.dilate(m, np.ones((9, 9), np.uint8)), (0, 0), 9).astype(float) * 1.5, 0, 255).astype(np.uint8)); return m, d

    # ------------------------------------------------------------ sound
    def sound(self):
        sg = SND.Song(self.song_dir, self.t0, self.t0 + self.dur, self.game == 'side'); self.src = sg.source; t = self.time
        if self.game == 'wave':
            n = sg.n; far = sg.state('far'); q = np.arange(0, n, 256); g = np.zeros(len(q)); pan = np.zeros(len(q))
            for k, i in enumerate(q):
                b = self.beat(i / SND.SR); x, _ = self.crest(b); g[k] = 1 if b < 4 or b >= DROP else 0 if x is None else .06 + .94 * math.exp(-(x / 2.0) ** 2); pan[k] = 0 if x is None else max(-1, min(1, x / 4))
                if 24 <= b < 28: g[k] = .06 + .62 * float(sm(24.5, 28, b))
                if 28 <= b < DROP: g[k] = 0
            I = np.arange(n); g = np.interp(I, q, g)[:, None]; pan = np.interp(I, q, pan)[:, None] * [[-.45, .45]]; hush = np.ones(n); a, z = int(t(28) * SND.SR), int(t(32) * SND.SR); hush[a:z] = 0; hush[a - 260:a] = np.linspace(1, 0, 260); hush[z:z + 90] = np.linspace(0, 1, 90); g[z:] = 1
            y = (sg.full * g + far * (1 - g)) * (1 + pan) * hush[:, None]; e = 264; y[-e:] *= np.linspace(1, 0, e)[:, None]; y[:88] *= np.linspace(0, 1, 88)[:, None]
        else:
            y = SND.cut(sg, self.segs, t, self.tails)
            if self.game == 'down': y += SND.rise(int(t(20) * SND.SR), int(t(28) * SND.SR), sg.n, sg.level * .5)
        self.mix = SND.finish(y); return self.mix

    def measure(self, y=None):
        """How loud each state is on a phone (300 Hz - 8 kHz), in dB, one line per state."""
        y = self.mix if y is None else y; p = SND.sg.sosfiltfilt(SND.PHONE, y, axis=0); out = {}
        for a, z, s in self.segs: out.setdefault(s, []).append(p[int(self.time(a) * SND.SR):int(self.time(z) * SND.SR)])
        return {s: round(SND.db(SND.rms(np.concatenate(v))), 1) for s, v in out.items()}


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); V = Show(song_dir, seed); rec = K.record()
    if '--frames' in sys.argv:
        a = sys.argv[sys.argv.index('--frames') + 1]; auto = [.5, 5.3, 9.3, 13.2, 14.4, 21.3, 24.2, 29, 30, 32.4, 35.3, 45]; fr = [int(V.time(b) * FPS) for b in auto] if a == 'auto' else [int(V.time(float(b[1:])) * FPS) if b[0] == 'b' else int(b) for b in a.split(',')]
        w = int(os.environ.get('CQ_TILE', '360')); ims = [cv2.resize(V.draw(min(V.n - 1, f)), (w, w * 16 // 9), interpolation=cv2.INTER_AREA) for f in fr]; col = int(os.environ.get('CQ_COLS', '6')); ims += [ims[0] * 0] * (-len(ims) % min(col, len(ims))); col = min(col, len(ims)); cv2.imwrite(out, np.vstack([np.hstack(ims[k:k + col]) for k in range(0, len(ims), col)])[..., ::-1]); print('sheet', out, '%.1f s from %.1f' % (V.dur, V.t0), rec['knobs']); return
    y = V.sound(); tmp = tempfile.mkdtemp(prefix='crowd-'); wav = os.path.join(tmp, 'a.wav'); SND.sf.write(wav, y, SND.SR); print('sound: %s, %.1f LUFS, %.1f dBTP; on a phone %s' % ((V.src,) + SND.lufs(y) + (V.measure(),)), flush=True)
    if '--sound' in sys.argv: os.replace(wav, out); return
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'), '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', '224k', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    for i in range(V.n): p.stdin.write(V.draw(i).tobytes())
    p.stdin.close()
    if p.wait(): sys.exit('ffmpeg failed')
    os.remove(wav); os.rmdir(tmp)
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(rec, plan=dict(t0=round(V.t0, 3), t1=round(V.t0 + V.dur, 3), game=V.game, joke=V.joke)), f)
    print('done', out, rec['knobs'], '%.1f s' % V.dur)


if __name__ == '__main__': main()
