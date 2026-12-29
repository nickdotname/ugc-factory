#!/usr/bin/env python3
"""A triangle rolls along a marimba, one side a beat, and its corners break off until it is round (@sonic.dancer, style `corners`).

    python studio/corners_video.py SONG_DIR SEED OUT.mp4 | SHEET.png --frames 0,60,200        (the stretch is the song's own drop, DROPS)

2026-12-29, the daily remake (docs/brain/research/shorts-remakes.md). What travelled on YouTube Shorts: "How many sides until you can't hear it?",
a shape that gets more sides (seen as a title and numbers only, not watched). Ours is a thing you could touch, and the sides are note values: at one turn
every three beats 3 sides land once a beat, 6 twice, 12 four times, 24 eight, 48 sixteen. The brass wheel it ends as is inside it from frame 0; the last of the wood goes on the drop.
The song is the only sound. Blender (bpy) draws it: studio/corners/scene.py, the plan in studio/corners/plan.py. The last frame runs into the first.
CQ_SHOTS=dir keeps the frames (a frame already there is not drawn again); CQ_RS=.5 CQ_SPP=8 for a look; CQ_PART=2/18 draws every frame of part 2 and stops."""
from onewait import *
from ring_video import DROPS
import tempfile
sys.path.insert(0, os.path.join(HERE, 'corners'))
import plan as P

LOOKS = {'evening': dict(bar='cherry', raw='pine', rail='walnut', brass='#d9a650', shell='#d2321f', disc='#f0e4cd', felt='#7c1f1c', air='#1b3a44', wall='#14414a', glow='#ffab45', lamp='#ffb257', key='#ffe6c4', rim='#d8e6f0', low='#ffc88a', wash='#2fb3b8', balls=['#f3ead8', '#f2b32c', '#e2543a', '#2f9aa0', 'raw'])}
#       beat, width in view, camera's side, its height angle, ahead of the wheel, height looked at, distance
CAM = ((-4, 5.0, 24, 13, .15, 1.15, 17), (4, 5.0, 24, 13, .15, 1.15, 17), (10, 4.3, 27, 14, .12, .95, 16), (16, 3.8, 24, 13, .10, .85, 15), (22, 3.45, 20, 12, .08, .80, 14), (27.3, 3.2, 17, 11, .05, .78, 13), (28.6, 5.4, 22, 14, .3, 1.2, 16), (30.5, 4.6, 32, 18, .25, .85, 17), (33, 4.4, 36, 20, .2, .8, 17), (35, 6.0, 36, 21, .3, .75, 18), (38.5, 5.0, 24, 13, .15, 1.15, 17), (44, 5.0, 24, 13, .15, 1.15, 17))
HITS = {3: '1 hit a beat', 6: '2 hits a beat', 12: '4 hits a beat', 24: '8 hits a beat', 48: '16 hits a beat'}


class Video(Base):
    STYLE = 'corners'

    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir, self.seed = song_dir, seed; song = json.load(open(os.path.join(song_dir, 'song.json')))
        if self.slug not in DROPS: print('not rendered: no drop known for %s' % self.slug); sys.exit(3)
        bt = np.array(song['beat_times']); k = int(np.abs(bt - DROPS[self.slug]).argmin()); first = max([a[1] for a in song.get('not_music') or ()] + [0])
        if k < P.DROP + 1 or bt[k - P.DROP] - .2 < first or k + 13 > len(bt): print('not rendered: not enough song round the drop'); sys.exit(3)
        bt = bt[k - P.DROP:k + 14]; self.spb = float((bt[P.LOOP] - bt[0]) / P.LOOP); self.t0 = float(bt[0] - 4 / FPS); self.n = int(round((bt[P.LOOP] - bt[0]) * FPS)); self.t1 = self.t0 + self.n / FPS
        if not 11 < self.n / FPS < 25: print('not rendered: %.1f s' % (self.n / FPS)); sys.exit(3)
        self.b = np.interp(self.t0 + np.arange(self.n) / FPS, np.r_[bt[0] - self.spb, bt], np.r_[-1, np.arange(len(bt))]); self.land = int(np.searchsorted(self.b, P.DROP)); self.credit = '\u266a %s \u00b7 @close__quarters' % song.get('title', self.slug)
        self.first = None; r = random.Random(seed); self.look = K.pick('look', sorted(LOOKS), r); self.facts = dict(sides=[3, 6, 12, 24, 48], spb=round(self.spb, 4)); self.dir = os.environ.get('CQ_SHOTS') or tempfile.mkdtemp(prefix='corners_'); os.makedirs(self.dir, exist_ok=True); self.cut = [t for t, _, _ in P.cuts()]

    def shoot(self, frames):
        todo = [f for f in frames if not os.path.exists(os.path.join(self.dir, 'f%04d.jpg' % f))]
        if not todo: return
        py = os.environ.get('CQ_BPY') or sys.executable; rs = float(os.environ.get('CQ_RS', 1)); job = os.path.join(self.dir, 'job_%d.json' % os.getpid())
        with open(job, 'w') as fh: json.dump(dict(beats=[float(x) for x in self.b], spb=self.spb, look=LOOKS[self.look], res=[int(W * rs), int(H * rs)], samples=int(os.environ.get('CQ_SPP', 40)), cam=CAM, frames=todo, out=self.dir), fh)
        if subprocess.run([py, os.path.join(HERE, 'corners', 'scene.py'), job]).returncode: print('not rendered: Blender failed'); sys.exit(3)

    def frame(self, i):
        a = cv2.imread(os.path.join(self.dir, 'f%04d.jpg' % i))[..., ::-1]
        if a.shape[1] != W: a = cv2.resize(a, (W, H), interpolation=cv2.INTER_CUBIC)
        return self.words(a, i)                                                              # no cross-fade at the end (Base.frame): the last frame runs into the first by itself

    def sides(self, b): return 3 + sum(t <= b + 1e-6 for t in self.cut)

    def words(self, img, i):
        b = float(self.b[i]); la = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(la)
        def put(t, y, size, a=1.0, name=HEAD, col=(255, 250, 240)):
            if a > 0: d.text((W / 2, y), t, font=fit(t, name, size, 900), fill=col + (int(255 * a),), anchor='mm')
        ask = 1 - ease((b - 3.55) / .45) if b < P.LOOP - 1 else ease((b - P.LOOP + .9) / .5); cnt = ease((b - 3.95) / .3) * (1 - ease((b - P.DROP + .05) / .12))
        put('how many sides', 262, 92, ask); put('until it rolls?', 366, 92, ask)
        if cnt > 0:
            n = self.sides(b); last = max([t for t in self.cut if t <= b + 1e-6] or [0]); put(str(n), 285, 190 + (10 * max(0, 1 - (b - last) / .3) if n < 13 else 0), cnt); put('sides', 408, 58, cnt); full = {3 * 2 ** k for k in range(1, 5)}
            if n in full: put(HITS[n], 482, 42, cnt * ease((b - last) / .3), BODY, (255, 214, 150))
        put('round.', 300, 132, ease((b - P.DROP) / .12) * (1 - ease((b - P.DROP - 4) / .8)))
        d.text((W / 2, 1500), self.credit, font=fit(self.credit, 'DejaVuSansMono-Bold.ttf', 32, 860), fill=(255, 250, 240, 255), anchor='mm', stroke_width=5, stroke_fill=(24, 12, 6, 215))
        m = np.asarray(la)[..., 3].astype(np.float32) / 255; s = np.zeros_like(m)
        for y0, y1 in ((130, 560), (1440, 1560)): s[y0:y1] = np.clip(cv2.GaussianBlur(m[y0:y1], (0, 0), 14) * 1.2, 0, 1) * .5 + cv2.GaussianBlur(m[y0:y1], (0, 0), 3) * .3
        o = (img.astype(np.float32) * (1 - np.clip(s, 0, .8))[..., None]).astype(np.uint8); return np.asarray(Image.alpha_composite(Image.fromarray(o).convert('RGBA'), la).convert('RGB'))

    def render(self, out):
        if os.environ.get('CQ_PART'): k, n = map(int, os.environ['CQ_PART'].split('/')); self.shoot(range(self.n)[self.n * k // n:self.n * (k + 1) // n]); return
        if '--frames' in sys.argv: self.shoot(sorted({min(int(x), self.n - 1) if int(x) >= 0 else self.n + int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')} | {0}))
        else: self.shoot(range(self.n))
        super().render(out)


if __name__ == '__main__': main(Video)
