#!/usr/bin/env python3
"""Music-video clips for close__quarters and dylancantor23: a stretch of the band's own posted video, with the words.

    python studio/mv_video.py SONG_DIR SEED OUT.mp4            (CQ_WINDOW="t0,t1": the stretch to play)
    python studio/mv_video.py SONG_DIR SEED SHEET.png --frames 0,60,120

The band's own videos, whole (studio/mv/index.json, studio/mv_lib.py: the first is the Paris montage to Won't Be the
Same Again, a landscape video laid on its side in a portrait reel), cut to the stretch asked for and played over the
clean master, with the lyrics on top. The stretch must lie inside a clip's usable picture (not its title card, not
the black after it ends); one that does not is moved to the nearest stretch that is, keeping its length, and when no
stretch is long enough the renderer exits 3 (nightly: skipped, not failed).

Knobs (studio/knobs.py), so the learner finds out what gets watched:
  frame   fit       the video upright and whole across the middle, a blurred copy of it filling the rest
          square    upright, cropped square and bigger
          (never on its side as posted: a sideways video is turned upright, `rotate` in index.json)
  words   line      the line under the picture, each word lighting up as it is sung
          word      one big word at a time, as it is sung
  grade   none / warm / mono
  punch   0 or 1: the picture punches in a little on each bar
  hook    the line in the yellow box for the first two seconds (or none)
Band footage: only ever for @close__quarters and @dylancantor23 (CLAUDE.md).
"""
import json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import knobs as K
import hook as _hook
import lofi_video as LV                     # the song, its lyrics (checked as in sync), its beats and fonts (it reads the same argv)
import mv_lib as MV
import used                                 # seconds this account has already shown (studio/used.py): never twice

W, H, FPS = LV.W, LV.H, LV.FPS
SKIP = 3                                    # nightly's "no video in this stretch" exit code
ANTON = os.path.join(REPO, 'fonts', 'Anton-Regular.ttf')
SQ = 960                                    # the square picture's side: room under it for two lines and the credit
# Lines true of any stretch of any of these videos; a clip can add its own (index.json "hooks").
HOOKS = ["lyrics on screen. sound on", "read along", "the music video, in pieces"]
GRADES = {'none': None, 'warm': (1.06, 1.0, 0.9), 'mono': 'mono'}


def fit_window(slug, T0, T1):
    """(clip, t0, t1): the stretch asked for if a clip's usable picture holds it, else the nearest one that does."""
    hit = MV.covering(slug, T0, T1)
    if hit: return hit[0], T0, T1
    L = T1 - T0; best = None
    for c in MV.clips_for(slug):
        for a, b in MV.usable(c):
            if b - a < min(L, 8.0): continue
            l = min(L, b - a); t0 = min(max(T0, a), b - l)
            if best is None or abs(t0 - T0) < abs(best[1] - T0): best = (c, t0, t0 + l)
    if best is None:
        print('no usable picture for %s near %.1f-%.1f s' % (slug, T0, T1)); sys.exit(SKIP)
    print('window moved to %.2f-%.2f s (inside %s)' % (best[1], best[2], best[0]['id']))
    return best


def unseen(clip, T0, T1):
    """(t0, t1): the stretch itself if this account has not shown its seconds of the clip yet, else the nearest stretch of
    the same length inside the usable picture that it has not (Instagram recommends only the first of two near-identical
    videos), else exit 3."""
    U = used.load(); key = 'mv:' + clip['id']; L = T1 - T0
    if used.overlap(U, key, T0, T1) <= 0.5: return T0, T1
    found = [f for a, b in MV.usable(clip) for f in (used.free(U, key, max(a, T0), b, L), used.free(U, key, a, b, L)) if f]
    if not found:
        print('every %.0f s stretch of %s is already shown on this account' % (L, clip['id'])); sys.exit(SKIP)
    t0 = min(found, key=lambda f: abs(f[0] - T0))[0]
    print('window moved to %.2f-%.2f s (%.2f-%.2f already shown)' % (t0, t0 + L, T0, T1))
    return t0, t0 + L


class Video:
    def __init__(self, seed):
        if not MV.clips_for(LV.SLUG): sys.exit('no video for %s in studio/mv/index.json' % LV.SLUG)
        w = os.environ.get('CQ_WINDOW'); first = MV.usable(MV.clips_for(LV.SLUG)[0])[0][0]
        T0, T1 = (float(x) for x in w.split(',')) if w else (first + 20, first + 35)
        self.clip, self.T0, self.T1 = fit_window(LV.SLUG, T0, T1)
        self.T0, self.T1 = unseen(self.clip, self.T0, self.T1)
        self.path = MV.fetch(self.clip)
        r = random.Random(seed)
        self.frame_kind = K.pick('frame', ['fit', 'square'], r, weights=[3, 2])
        self.words = K.pick('words', ['line', 'word'], r) if LV.SHOW_LYRICS else 'none'
        if not LV.SHOW_LYRICS: K.drop('words')
        self.grade = K.pick('grade', list(GRADES), r, weights=[3, 1, 1])
        self.punch = int(K.pick('punch', [0, 1], r))
        self.hook = os.environ.get('CQ_HOOK') or K.pick('hook', HOOKS + list(self.clip.get('hooks') or []) + ['none'], r)
        if self.hook == 'none': self.hook = ''
        beats = [b for b in LV.BEATS if self.T0 - 4 <= b <= self.T1 + 1]
        self.bars = np.array(beats[::4] or [self.T0])
        self.lines = [(ws[0][1], min(e + 0.6, LV.LINES[k + 1][1][0][1] if k + 1 < len(LV.LINES) else e + 0.6), ws) for k, (e, ws) in enumerate(LV.LINES)]
        self.wordlist = [(t, wd) for _, ws in LV.LINES for wd, t in ws if self.T0 - 1 <= t < self.T1]
        self.f_line = LV.F(LV.INTER_XB, 62); self.f_word = ImageFont.truetype(ANTON, 170)
        sans = next((p for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',) if os.path.exists(p)), None)
        self.f_credit = ImageFont.truetype(sans, 28) if sans else self.f_line
        self.credit = '♪ %s — close quarters' % LV.SONG.get('title', LV.SLUG).lower()

    # -------------------------------------------------------------- the picture
    def decoded(self, n):
        """The window's frames in order, upright (a clip laid on its side is turned back), as uint8 arrays."""
        v0 = self.T0 - self.clip['offset']; turn = 'transpose=2,' if self.clip.get('rotate') else ''
        if self.frame_kind == 'square': vf, size = turn + 'scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d' % (SQ, SQ, SQ, SQ), (SQ, SQ)
        else: vf, size = turn + 'scale=%d:%d' % (W, W * 9 // 16), (W, W * 9 // 16)
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-ss', '%.3f' % v0, '-i', self.path, '-t', '%.3f' % (n / FPS + 0.2),
                              '-vf', vf + ',fps=%d' % FPS, '-an', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        last = None; bs = size[0] * size[1] * 3
        for _ in range(n):
            b = p.stdout.read(bs)
            if len(b) == bs: last = np.frombuffer(b, np.uint8).reshape(size[1], size[0], 3)
            if last is None: last = np.zeros((size[1], size[0], 3), np.uint8)
            yield last
        p.stdout.close(); p.wait()

    def graded(self, a):
        g = GRADES[self.grade]
        if g is None: return a
        f = a.astype(np.float32)
        if g == 'mono': m = f @ np.array([0.299, 0.587, 0.114], np.float32); f = np.repeat(m[..., None], 3, axis=2) * 1.05
        else: f = f * np.array(g, np.float32)
        return np.clip(f, 0, 255).astype(np.uint8)

    def compose(self, pic, T):
        """The full 1080x1920 frame around the picture; returns (image, y below the picture for the words)."""
        ph, pw = pic.shape[:2]
        small = Image.fromarray(pic).resize((max(1, pw // 12), max(1, ph // 12)), Image.BILINEAR).filter(ImageFilter.GaussianBlur(2.5))
        s = max(W / small.width, H / small.height)            # blurred small, then blown up: the same soft fill at a fraction of the cost
        bg = small.resize((int(small.width * s) + 2, int(small.height * s) + 2), Image.BICUBIC)
        bg = bg.crop(((bg.width - W) // 2, (bg.height - H) // 2, (bg.width - W) // 2 + W, (bg.height - H) // 2 + H))
        canvas = Image.fromarray((np.asarray(bg, np.float32) * 0.45).astype(np.uint8)).convert('RGBA')
        z = 1.0
        if self.punch:
            k = np.searchsorted(self.bars, T) - 1
            if k >= 0: z = 1.0 + 0.045 * math.exp(-(T - self.bars[k]) * 7)
        im = Image.fromarray(pic)
        if z > 1.001:
            cw, ch = int(pw / z), int(ph / z); im = im.crop(((pw - cw) // 2, (ph - ch) // 2, (pw - cw) // 2 + cw, (ph - ch) // 2 + ch)).resize((pw, ph), Image.BILINEAR)
        cy = int(H * (0.40 if ph == SQ else 0.43)); y0 = cy - ph // 2
        canvas.paste(im, ((W - pw) // 2, y0))
        return canvas, y0 + ph + (45 if ph == SQ else 70)

    # -------------------------------------------------------------- the words
    def line_at(self, T):
        return next((ws for a, b, ws in self.lines if a - 0.05 <= T < b), None)

    def draw_words(self, im, T, y):
        d = ImageDraw.Draw(im)
        if self.words == 'line':
            ws = self.line_at(T)
            if not ws: return
            rows, cur = [], []
            for w, t in ws:
                if cur and d.textlength(' '.join(x for x, _ in cur + [(w, t)]), font=self.f_line) > W - 120: rows.append(cur); cur = []
                cur.append((w, t))
            rows.append(cur)
            for k, row in enumerate(rows[:2]):
                x = (W - d.textlength(' '.join(w for w, _ in row), font=self.f_line)) / 2
                for w, t in row:
                    d.text((x, y + k * 78), w, font=self.f_line, fill=(255, 230, 60) if t <= T + 0.03 else (255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))
                    x += d.textlength(w + ' ', font=self.f_line)
        elif self.words == 'word':
            hit = next(((t, wd) for t, wd in reversed(self.wordlist) if t <= T < t + 0.9), None)
            if not hit: return
            age = T - hit[0]; f = self.f_word.font_variant(size=int(170 * (1 + 0.3 * math.exp(-age * 10))))
            d.text((W / 2, y + 60), hit[1].strip(',.?!"').upper(), font=f, fill=(255, 255, 255), anchor='mm', stroke_width=11, stroke_fill=(0, 0, 0))

    def frames(self, n):
        for i, pic in enumerate(self.decoded(n)):
            T = self.T0 + i / FPS
            im, y = self.compose(self.graded(pic), T)
            self.draw_words(im, T, y)
            # the credit just above Instagram's caption area (bottom 420 px)
            ImageDraw.Draw(im).text((W / 2, H - 450), self.credit, font=self.f_credit, fill=(255, 255, 255), anchor='mm', stroke_width=3, stroke_fill=(0, 0, 0))
            a = np.asarray(im.convert('RGB'))
            if self.hook: a = _hook.draw(a, self.hook, T - self.T0, y=0.155)
            yield a

    def render(self, out):
        n = int((self.T1 - self.T0) * FPS)
        if '--frames' in sys.argv:
            want = sorted({min(int(x), n - 1) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')}); got = {}
            for i, a in enumerate(self.frames(want[-1] + 1)):
                if i in want: got[i] = Image.fromarray(a).resize((360, 640))
            sheet = Image.new('RGB', (360 * len(want), 640))
            for k, i in enumerate(want): sheet.paste(got[i], (360 * k, 0))
            sheet.save(out); print('sheet', out, round(self.T0, 2), round(self.T1, 2), K.record()['knobs']); return
        tmp = out[:-4] + '.part.mp4'
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-ss', '%.3f' % self.T0, '-t', '%.3f' % (self.T1 - self.T0), '-i', LV.MASTER,
                              '-af', 'afade=t=in:d=0.04,afade=t=out:st=%.2f:d=0.5' % max(0, self.T1 - self.T0 - 0.5),
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '20'),
                              '-maxrate', os.environ.get('CQ_MAXRATE', '8M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '16M'),
                              '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i, a in enumerate(self.frames(n)):
            p.stdin.write(a.tobytes())
            if i % 90 == 0: print(i, '/', n, flush=True)
        p.stdin.close(); p.wait()
        if p.returncode: sys.exit('encode failed')
        os.replace(tmp, out)
        key = 'mv:' + self.clip['id']                     # what nightly keeps per account (studio/used.py): these seconds are shown now
        json.dump(dict(K.record(), footage=[key], segments=[[key, round(self.T0, 2), round(self.T1, 2)]],
                       plan=dict(hook=self.hook, window=[round(self.T0, 2), round(self.T1, 2)], footage=[self.clip['id']],
                                 trial=bool(self.clip.get('trial')))), open(out[:-4] + '.json', 'w'))
        print('done', out, K.record()['knobs'])


if __name__ == '__main__':
    Video(int(sys.argv[2])).render(sys.argv[3])
