#!/usr/bin/env python3
"""Pick a side: a crowd split in two, each half moving only when its own part of the song hits (@close__quarters, style `sides`).

    python studio/sides_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/sides_video.py SONG_DIR SEED SHEET.png --frames 0,90,200

After a friend's reel (2026-12-15): a crowd in two colours, "pick a side. only move when it lights up", one half on the
drums and one on the bass; his went past a million views as a trial reel. Ours is the band's own songs and our own
picture: a show seen from behind the two players (studio/planet/concert.py, Cycles), a crowd of sprouts on a rake, one
side per stem. The lights are not decoration: each side's wall and lamp flash on the hits found in that stem
(studio/songs/<slug>/stems), and that half of the crowd jumps on them, so what you see is what that instrument is
doing. A tally under each name counts its jumps. The last three seconds: everybody, on the beat.
  0 s      "pick a side."                      both sides already moving
  ~2 s     the rule ("only move when your side lights up.")
  ~5.5 s   "which side is working harder?"     the tally is the reason to stay
  end -3 s "everybody."                        both sides, every beat, confetti
Drawn at 270 x 480 (15 pictures a second, each held for two frames), 32 levels a channel with an ordered dither, scaled
up four times with hard pixels, like the planet style. About 2 s a picture on two cores.
Knobs (studio/knobs.py): pair (which two stems; the freshness subject; only pairs that both play in this stretch and
mostly hit apart are on the menu; pairs with the drums are twice as likely, they are the easiest to hear), palette.
Exits 3 (no video) where Blender's Python module is missing, the stretch is under 11 s, or no two stems take turns.
"""
import importlib.util, itertools, json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'mathviz')); sys.path.insert(0, HERE)
import beat as audio
import knobs as K

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
PX = 4; LW, LH = W // PX, H // PX
HOLD = 2
STEMS = {'drums': 'Drums', 'bass': 'Bass', 'vocals': 'Vocals', 'melody': 'Other'}       # what a side is called -> its stem file
PAIRS = ['drums|bass', 'drums|vocals', 'drums|melody', 'bass|vocals', 'bass|melody', 'vocals|melody']
PALETTES = {'ember': ((1.0, 0.48, 0.12), (0.12, 0.78, 0.95)), 'candy': ((1.0, 0.30, 0.55), (0.25, 0.90, 0.55)),
            'royal': ((1.0, 0.80, 0.15), (0.55, 0.35, 1.0)), 'siren': ((1.0, 0.24, 0.18), (0.22, 0.48, 1.0))}
DECAY = {'drums': 4.0, 'bass': 7.0, 'vocals': 6.0, 'melody': 6.0}                       # frames for a flash to fall to a third
GAP = 0.30                                         # a side cannot start a new jump sooner than this after its last (seconds)
APART = 0.07                                       # two hits closer than this are "together"
OPEN = ['pick a side.', 'left or right. pick one.', 'choose your half.']
RULE = ['only move when your side lights up.', 'you only dance when your side is lit.', 'your side lights up, you jump.']
MID = ['which side is working harder?', 'keep count. one side moves more.', 'somebody is doing all the work.']
END = ['everybody.', 'now both sides.', 'all together.']
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) / 16 - 0.5)


def stem_hits(song_dir, name, t0, t1):
    """The hits in one stem of this stretch: (seconds from t0, strength 0..1), hats left out of the drums."""
    song = json.load(open(os.path.join(song_dir, 'song.json'))); off = float(song.get('stems_start_sec') or 0.0)
    y, sr = audio.stretch(song_dir, STEMS[name], t0, t1, off)
    if 20 * math.log10(float(np.sqrt(np.mean(y ** 2))) + 1e-9) < -38: return []            # the stem is not playing here
    t, st = audio.onsets(y, sr, min_gap=0.12, sens=0.6)
    if name == 'drums' and len(t):
        keep = np.array([k != 'hat' for k in audio.drum_kinds(y, sr, t)], bool); t, st = t[keep], st[keep]
    return [(float(a), float(min(1.0, b))) for a, b in zip(t, st) if 0 <= a < t1 - t0]


def jumps(hits):
    """The hits a crowd can jump on: in time order, the strong ones, never two inside GAP."""
    out = []
    for t, s in hits:
        if s < 0.4: continue
        if out and t - out[-1][0] < GAP:
            if s > out[-1][1] * 1.4 and t - out[-1][0] < 0.1: out[-1] = (t, s)             # the same attack, found twice: keep the louder
            continue
        out.append((t, s))
    return out


def apart(a, b):
    """How much two sides take turns: the smaller of each one's share of jumps the other is not making too."""
    if len(a) < 6 or len(b) < 6: return 0.0
    ta, tb = np.array([t for t, _ in a]), np.array([t for t, _ in b])
    alone = lambda x, y: float(np.mean([np.min(np.abs(y - v)) > APART for v in x]))
    return min(alone(ta, tb), alone(tb, ta))


class Video:
    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.t0, self.t1 = t0, t1; self.seed = seed
        r = random.Random(seed)
        a = audio.load(self.slug, t0, t1); self.n = n = min(a['n'], int(15.5 * FPS)) // HOLD * HOLD; self.spb = a['spb']
        if n < 11 * FPS: print('not rendered: %.1f s is too short' % (n / FPS)); sys.exit(3)
        hits = {k: stem_hits(song_dir, k, t0, t0 + n / FPS) for k in STEMS}; self.hits = hits
        jm = {k: jumps(v) for k, v in hits.items()}
        score = {p: apart(jm[p.split('|')[0]], jm[p.split('|')[1]]) for p in PAIRS}; self.score = score
        menu = [p for p in PAIRS if score[p] >= 0.4]
        if not menu: print('not rendered: no two stems take turns here', {p: round(s, 2) for p, s in score.items()}); sys.exit(3)
        self.pair = K.pick('pair', menu, r, weights=[score[p] ** 2 * (2 if 'drums' in p else 1) for p in menu])
        self.palette = K.pick('palette', sorted(PALETTES), r)
        self.names = self.pair.split('|')
        if r.random() < 0.5: self.names.reverse()                                          # which stem gets the left
        self.cols = PALETTES[self.palette]
        self.beats = sorted({int(round(f)) for _b, f in a['beats'] if 0 <= f < n}) or list(range(0, n, max(1, int(a['spb'] * FPS))))
        self.kick = audio.hits(a['kicks'], n, 6.0)
        on = lambda f: min((b for b in self.beats if b >= f), default=int(f)) // HOLD * HOLD
        self.f_rule = on(2.0 * FPS); self.f_mid = on(self.f_rule + 3.3 * FPS); self.f_all = on(n - 3.3 * FPS)
        if self.f_mid > self.f_all - FPS: self.f_mid = self.f_all
        self.step = max(6, int(round(a['spb'] * FPS)))
        # per side: when it is lit (0..1 per frame) and when its crowd jumps [(frame, strength)]
        self.flash, self.jump = [], []
        for name in self.names:
            e = np.zeros(n, np.float32); d = DECAY[name]
            for t, s in hits[name]:
                f = int(round(t * FPS))
                if s < 0.25 or f >= self.f_all: continue
                k = np.arange(f, min(n, f + int(d * 5))); e[k] = np.maximum(e[k], (0.55 + 0.45 * s) * np.exp(-(k - f) / d))
            js = [(int(round(t * FPS)), s) for t, s in jm[name] if int(round(t * FPS)) < self.f_all - 3]
            for b in self.beats:                                                           # the end: everybody, every beat
                if b >= self.f_all:
                    k = np.arange(b, min(n, b + 30)); e[k] = np.maximum(e[k], np.exp(-(k - b) / 6.0)); js.append((b, 1.0))
            self.flash.append(e); self.jump.append(js)
        self.hop_len = [max(7, int(round(GAP * FPS))), max(8, int(round(0.62 * self.step)))]   # frames a jump takes: on a hit, on a beat
        self.lines = dict(open=r.choice(OPEN), rule=r.choice(RULE), mid=r.choice(MID), end=r.choice(END))
        self.caption = 'left moves on the %s. right moves on the %s.' % tuple(self.names)
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.title = song.get('title', self.slug).lower()
        self.credit = '♪ %s — %s' % (self.title, song.get('artist', 'Close Quarters').lower())
        mono = os.path.join(REPO, 'fonts', 'DejaVuSansMono-Bold.ttf')
        if not os.path.exists(mono): mono = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf'
        self.f_big = ImageFont.truetype(mono, 21); self.f_mid_ = ImageFont.truetype(mono, 15); self.f_num = ImageFont.truetype(mono, 13)
        self.f_credit = ImageFont.truetype(mono, 30)
        rs = random.Random(seed + 9); self.specks = [(rs.random(), rs.random(), rs.uniform(0.6, 1.5), rs.uniform(0, 6.28), rs.randrange(3)) for _ in range(70)]
        self._tmp = None; self._last = (None, None)

    def hop_at(self, k, i):
        """How far side k is through a jump at frame i (-1: standing), and how hard the hit was."""
        prev = [(f, s) for f, s in self.jump[k] if f <= i]
        if not prev: return [-1.0, 0.0]
        f, s = prev[-1]; u = (i - f) / self.hop_len[1 if f >= self.f_all else 0]
        return [u, s] if u <= 1.15 else [-1.0, 0.0]

    def count(self, k, i):
        return sum(1 for f, _ in self.jump[k] if f <= i)

    def frame_plan(self, i):
        return dict(i=i, u=i / self.n, flash=[float(self.flash[0][i]), float(self.flash[1][i])], hop=[self.hop_at(0, i), self.hop_at(1, i)],
                    all=int(i >= self.f_all), kick=float(self.kick[i]))

    def plan(self, frames):
        return dict(w=LW, h=LH, seed=self.seed, samples=int(os.environ.get('CQ_SIDES_SAMPLES', '8')),
                    sides=[dict(stem=STEMS[nm], colour=list(c)) for nm, c in zip(self.names, self.cols)], frames=[self.frame_plan(i) for i in frames])

    def blender(self, frames):
        if importlib.util.find_spec('bpy') is None: print('not rendered: no bpy (Blender as a Python module) on this host'); sys.exit(3)
        self._tmp = tempfile.mkdtemp(prefix='sides_')
        json.dump(self.plan(frames), open(os.path.join(self._tmp, 'plan.json'), 'w'))
        log = open(os.path.join(self._tmp, 'blender.log'), 'w')
        self._proc = subprocess.Popen([sys.executable, os.path.join(HERE, 'planet', 'concert.py'), os.path.join(self._tmp, 'plan.json'), self._tmp], stdout=log, stderr=subprocess.STDOUT)

    def wait(self):
        if self._proc.wait(): print(open(os.path.join(self._tmp, 'blender.log')).read()[-1500:]); sys.exit('sides: Blender failed')

    def layer(self, i):
        k = i // HOLD * HOLD if self._sheet is None else i
        if self._last[0] != k:
            p = os.path.join(self._tmp, 'f%05d.png' % k)
            self._last = (k, np.asarray(Image.open(p).convert('RGB'), np.float32)); os.remove(p)
        return self._last[1], k

    def text(self, im, xy, s, font, fill=(255, 255, 255), anchor='mm'):
        """Words in hard pixels: drawn with no smoothing, a dark edge all round."""
        m = Image.new('1', im.size, 0); ImageDraw.Draw(m).multiline_text(xy, s, font=font, fill=1, anchor=anchor, align='center', spacing=3)
        a = np.asarray(m); edge = np.zeros_like(a)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1): edge |= np.roll(np.roll(a, dy, 0), dx, 1)
        arr = np.asarray(im).copy(); arr[edge] = (8, 6, 16); arr[a] = fill; im.paste(Image.fromarray(arr))

    @staticmethod
    def wrap(s, width=22):
        out, cur = [], ''
        for w in s.split():
            if len(cur) + len(w) + 1 > width and cur: out.append(cur); cur = w
            else: cur = (cur + ' ' + w).strip()
        return '\n'.join(out + [cur])

    def line_at(self, i):
        if i >= self.f_all: return 'end'
        if i >= self.f_mid: return 'mid'
        return 'rule' if i >= self.f_rule else 'open'

    def low(self, i):
        rgb, k = self.layer(i); yy, xx = np.mgrid[0:LH, 0:LW]
        grey = rgb.mean(-1, keepdims=True); img = np.clip(grey + (rgb - grey) * 1.15, 0, 255)
        if i >= self.f_all:                                                     # confetti, in both colours and white
            cols = [tuple(int(255 * c) for c in self.cols[0]), tuple(int(255 * c) for c in self.cols[1]), (255, 255, 255)]; t = k - self.f_all
            for x0, y0, sp, ph, c in self.specks:
                y = int((y0 * LH * 1.2 - LH * 0.25 + t * 2.6 * sp)); x = int((x0 * LW + 7 * math.sin(ph + t * 0.12 * sp)) % LW)
                if 0 <= y < LH - 1: img[y:y + 2, x:x + (2 if math.sin(ph + t * 0.4) > 0 else 1)] = cols[c]
        img = np.clip(np.round(img / 8 + BAYER[yy % 4, xx % 4][..., None]) * 8, 0, 255)
        im = Image.fromarray(img.astype(np.uint8)); self.words(im, i)
        return im

    def words(self, im, i):
        d = ImageDraw.Draw(im); which = self.line_at(i); s = self.lines[which]
        self.text(im, (LW / 2, 50), self.title, self.f_num, fill=(200, 200, 216))
        d.rectangle((LW // 2 - 60, 61, LW // 2 + 60, 63), fill=(8, 6, 16)); d.rectangle((LW // 2 - 59, 62, LW // 2 - 59 + int(118 * i / self.n), 62), fill=(236, 236, 244))
        big = len(s) <= 20
        self.text(im, (LW / 2, 84 if big else 88), self.wrap(s, 20 if big else 24), self.f_big if big else self.f_mid_, fill=(255, 226, 92) if which == 'end' else (255, 255, 255))
        for k, x in enumerate((LW * 0.25, LW * 0.75)):                          # each side: its name, its tally, its level
            lit = float(self.flash[k][i]); col = tuple(int(255 * c) for c in self.cols[k]); hot = tuple(int(c + (255 - c) * 0.6 * lit) for c in col)
            d.rectangle((x - 40, 110, x + 40, 158), fill=(10, 8, 20), outline=hot if lit > 0.35 else (58, 58, 78))           # a scoreboard
            self.text(im, (x, 121), self.names[k].upper(), self.f_mid_, fill=hot)
            self.text(im, (x, 137), '%02d' % self.count(k, i), self.f_num, fill=(255, 255, 255) if lit > 0.5 else (170, 170, 186))
            segs = int(round(8 * min(1.0, lit)))
            for q in range(8):
                x0 = int(x - 28 + q * 7); d.rectangle((x0, 148, x0 + 4, 152), fill=hot if q < segs else (44, 44, 60))

    def frame(self, i):
        big = self.low(i).resize((W, H), Image.NEAREST)
        d = ImageDraw.Draw(big); d.text((W / 2, 1472), self.credit, font=self.f_credit, fill=(214, 214, 228), anchor='mm', stroke_width=3, stroke_fill=(8, 6, 16))
        return np.asarray(big)

    def render(self, out):
        self._sheet = None
        if '--frames' in sys.argv:
            fs = [min(int(x), self.n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; self._sheet = fs
            self.blender(sorted(set(fs))); self.wait()
            ims = [Image.fromarray(self.frame(f)).resize((360, 640), Image.NEAREST) for f in fs]
            sheet = Image.new('RGB', (360 * len(ims), 640))
            for j, im in enumerate(ims): sheet.paste(im, (360 * j, 0))
            sheet.save(out); shutil.rmtree(self._tmp, ignore_errors=True)
            print('sheet', out, K.record()['knobs'], self.n, 'frames;', self.names, 'jumps', [len(j) for j in self.jump], 'apart', {p: round(s, 2) for p, s in self.score.items()},
                  'rule', self.f_rule, 'mid', self.f_mid, 'all', self.f_all); return
        self.blender(list(range(0, self.n, HOLD))); self.wait()
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(self.frame(i).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait(); shutil.rmtree(self._tmp, ignore_errors=True)
        aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t0 + self.n / FPS, aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out])
        os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        rec = K.record(); rec['plan'] = dict(caption=self.caption)
        json.dump(rec, open(out[:-4] + '.json', 'w')); print('done', out, rec['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 45.0)
    Video(sys.argv[1], int(sys.argv[2]), t0, t1).render(sys.argv[3])
