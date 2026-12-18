#!/usr/bin/env python3
"""earth.data.live, style `zd` (2026-12-18, Dylan: "almost like Zack D. Films"): cinematic 3D explainers rendered
in Blender Cycles (studio/zd/: kit.py, ep_<episode>.py), cut on the song's beats, one caption at a time with its key
word in gold, a light bloom and grain. Episodes: tower (how your phone reaches a cell tower).

    python studio/zd_video.py SONG_DIR SEED OUT.mp4            (CQ_WINDOW="t0,t1"; CQ_KNOBS='{"episode":"tower"}')
    python studio/zd_video.py SONG_DIR SEED SHEET.png --frames 0,200,400"""
import importlib, json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
import soundfile as sf
import cv2
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, 'mathviz'), os.path.join(HERE, 'csviz'), os.path.join(HERE, 'zd')): sys.path.insert(0, p)
import knobs as K
import beat as audio
import core

W, H, FPS = 1080, 1920, 30
EPISODES = ['tower', 'sphere']
RW, RH = int(os.environ.get('CQ_ZD_W', 540)), int(os.environ.get('CQ_ZD_H', 960))
SAMPLES = int(os.environ.get('CQ_ZD_SAMPLES', 14))
GOLD = (255, 210, 60)
OUTLINE = [(round(7 * math.cos(a_ * math.pi / 8)), round(7 * math.sin(a_ * math.pi / 8)) + 3) for a_ in range(16)]


def dirblur(im, length, ang):
    """Motion blur `length` px along angle `ang` (0 = horizontal), done at quarter size."""
    L = int(length / 4)
    if L < 2: return im
    sm = cv2.resize(im, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    k = np.zeros((2 * L + 1, 2 * L + 1), np.float32)
    if ang == 0: k[L, :] = 1
    else: k[:, L] = 1
    sm = cv2.filter2D(sm, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT)
    bl = cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR)
    return cv2.addWeighted(im, max(0.0, 1 - length / 60.0), bl, min(1.0, length / 60.0), 0)


def zoomblur(im, amt):
    """Radial blur toward the centre: the average of copies scaled up to 1+amt, at half size."""
    if amt < 0.01: return im
    sm = cv2.resize(im, (W // 2, H // 2), interpolation=cv2.INTER_AREA).astype(np.float32); acc = np.zeros_like(sm); n = 10
    for q in range(n):
        s_ = 1 + amt * q / (n - 1); M = np.float32([[s_, 0, (1 - s_) * W / 4], [0, s_, (1 - s_) * H / 4]])
        acc += cv2.warpAffine(sm, M, (W // 2, H // 2), borderMode=cv2.BORDER_REFLECT)
    bl = cv2.resize((acc / n).astype(np.uint8), (W, H), interpolation=cv2.INTER_LINEAR)
    return cv2.addWeighted(im, max(0.0, 1 - amt * 6), bl, min(1.0, amt * 6), 0)


class Video:
    def __init__(self, song_dir, seed, t0):
        self.song_dir = song_dir; self.seed = seed; slug = os.path.basename(os.path.normpath(song_dir))
        self.ep = K.pick('episode', EPISODES, random.Random(seed * 7 + 3))
        epf = os.path.join(HERE, 'zd', 'ep_%s.py' % self.ep); nb = 64
        self.caps = _const(epf, 'CAPS', []); self.cuts = _const(epf, 'CUTS', []); self.length = _const(epf, 'LENGTH', None)
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.song = song
        dur = sf.info(os.path.join(song_dir, 'master.ogg')).duration
        last = math.floor((audio.beat_of_time(song, dur) - nb - 1) / 4) * 4
        b0 = max(0, min(int(math.ceil(audio.beat_of_time(song, t0) / 4.0 - 1e-6) * 4), last))
        self.ts = audio.time_of_beat(song, b0)
        # v2 episodes (LENGTH set) run on their own clock in seconds; the music just plays under them
        self.te = self.ts + self.length if self.length else audio.time_of_beat(song, b0 + nb)
        self.n = int(round((self.te - self.ts) * FPS))
        self.bpos = [round(i / FPS, 4) for i in range(self.n)] if self.length else [round(audio.beat_of_time(song, self.ts + i / FPS) - b0, 4) for i in range(self.n)]
        a = audio.load(slug, self.ts, self.te)
        self.kick = audio.hits(a['kicks'], self.n, 8.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        self.credit = '%s \u2014 %s' % (song.get('title', slug), song.get('artist', 'Close Quarters'))

    def start(self, frames):
        pre = os.environ.get('CQ_ZD_FROM')   # frames already rendered elsewhere (the Mac worker), as one video file
        if pre:
            self.cap = cv2.VideoCapture(pre); self.ci = -1; self.want = frames; self.tmp = None; return
        self.tmp = tempfile.mkdtemp(prefix='zd-')
        json.dump(dict(episode=self.ep, seed=self.seed, w=RW, h=RH, samples=SAMPLES, bpos=self.bpos, frames=frames), open(os.path.join(self.tmp, 'plan.json'), 'w'))
        self.log = open(os.path.join(self.tmp, 'blender.log'), 'w')
        self.p = subprocess.Popen([sys.executable, os.path.join(HERE, 'zd', 'render.py'), os.path.join(self.tmp, 'plan.json'), self.tmp], stdout=subprocess.PIPE, stderr=self.log, text=True, bufsize=1)

    def next(self):
        if self.tmp is None:
            while True:
                ok, im = self.cap.read(); self.ci += 1
                if not ok: sys.exit('zd: prerendered video ended at frame %d' % self.ci)
                if self.want is None or self.ci in self.want: return self.ci, im
        while True:
            line = self.p.stdout.readline()
            if not line: self.log.flush(); sys.exit('zd: Blender stopped:\n' + open(os.path.join(self.tmp, 'blender.log')).read()[-2500:])
            if line.startswith('@@done'):
                i = int(line.split()[1]); path = os.path.join(self.tmp, '%05d.png' % i)
                im = cv2.imread(path); os.remove(path); return i, im

    def stop(self):
        if self.tmp is None: self.cap.release(); return
        try: self.p.wait(timeout=30)
        except Exception: self.p.kill()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def frame(self, i, im):
        big = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC) if im.shape[1] != W else im
        if self.length:
            big = self.transition(i / FPS, big)
        small = cv2.resize(big, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        glow = cv2.GaussianBlur(cv2.subtract(small, (215, 215, 215, 0) if self.length else (150, 150, 150, 0)), (0, 0), 8)
        big = cv2.add(big, cv2.resize(glow, (W, H)))
        a = np.zeros((H, W, 4), np.uint8); a[..., :3] = big; a[..., 3] = 255
        surf = core.cairo.ImageSurface.create_for_data(memoryview(a.reshape(-1)), core.cairo.FORMAT_ARGB32, W, H, W * 4)
        c = core.cairo.Context(surf)
        if self.length: self.captions(c, i / FPS)
        else: self.beat_captions(c, i)
        core.text(c, self.credit, W / 2, H - 120, 'sans', 28, (200, 200, 210), 0.75)
        surf.flush()
        return cv2.cvtColor(a[..., :3], cv2.COLOR_BGR2RGB)

    # --- v2: captions on their own clock, like a voiced explainer: words come in at reading pace, no beat pulse
    def chunks(self):
        """Each caption line split into 1-3 word pieces shown one after another (Zack D.-style), spread over the time
        until the next line at a reading pace."""
        if hasattr(self, '_ch'): return self._ch
        out = []
        for k, (t0, s, gold) in enumerate(self.caps):
            t1 = self.caps[k + 1][0] if k + 1 < len(self.caps) else self.length
            words = s.split(' '); gw = set(gold.split(' ')) if gold else set()
            n = len(words); parts = []
            per = 3 if n > 4 else (2 if n > 2 else n)
            i = 0
            while i < n:
                j = min(n, i + per)
                if n - j == 1: j = n if j - i < 3 else j - 1      # no lonely last word
                parts.append(words[i:j]); i = j
            span = min(t1 - t0, 0.62 * n + 0.6); dt = span / len(parts)
            for q, p_ in enumerate(parts): out.append((t0 + q * dt, p_, gw, t0 + (q + 1) * dt if q + 1 < len(parts) else t1))
        self._ch = out; return out

    def captions(self, c, t):
        cur = [x for x in self.chunks() if x[0] <= t < x[3]]
        if not cur: return
        t0, words, gw, t1 = cur[-1]
        out = 1 - core.smooth((t - (t1 - 0.06)) / 0.06)
        size = 96; sp = core.text_w(' ', 'xbold', size); ws = [core.text_w(w_, 'xbold', size) for w_ in words]
        tot = sum(ws) + sp * (len(ws) - 1)
        if tot > 960: size = int(size * 960 / tot); sp = core.text_w(' ', 'xbold', size); ws = [core.text_w(w_, 'xbold', size) for w_ in words]; tot = sum(ws) + sp * (len(ws) - 1)
        tw = t - t0; al = core.smooth(tw / 0.06) * out; sc = 0.86 + 0.14 * core.out_back(tw / 0.14, 2.0)
        x = W / 2 - tot / 2; y = 1440
        for w_, ww in zip(words, ws):
            col = GOLD if w_ in gw or w_.strip('.,?!') in gw else (255, 255, 255)
            cx = W / 2 + (x + ww / 2 - W / 2) * sc
            for dx, dy in OUTLINE: core.text(c, w_, cx + dx, y + dy, 'xbold', size, (0, 0, 0), al, 'c', scale=sc)
            core.text(c, w_, cx, y, 'xbold', size, col, al, 'c', scale=sc); x += ww + sp

    # --- v2: transitions between shots, done on the finished frames: whip (motion blur along the move), zoom (radial)
    def transition(self, t, im):
        for tc, kind, *arg in self.cuts:
            d = t - tc; span = 0.17
            if abs(d) >= span: continue
            k = 1 - abs(d) / span; k = k * k
            if kind == 'whip':
                ang = {'left': 0, 'right': 0, 'up': 90, 'down': 90}[arg[0] if arg else 'left']
                im = dirblur(im, k * 220, ang)
            elif kind == 'zoom':
                im = zoomblur(im, k * 0.35)
            if kind in ('flash', 'zoom'):
                im = cv2.addWeighted(im, 1.0, np.full_like(im, 255), 0.55 * k if kind == 'flash' else 0.18 * k, 0)
        return im

    def beat_captions(self, c, i):
        b = self.bpos[i]; kick = float(self.kick[i])
        lines = [x for x in self.caps if x[0] <= b]
        if lines:
            t0, s, gold = lines[-1]; al = core.out_cubic(core.ramp(b, t0, t0 + 0.3)); y = 1450 + 24 * (1 - al)
            words = s.split(' '); ws = [core.text_w(w_ + ' ', 'bold', 64) for w_ in words]; x = W / 2 - sum(ws) / 2
            for w_, ww in zip(words, ws):
                col = GOLD if gold and w_ in gold.split(' ') else (255, 255, 255)
                core.text(c, w_, x + 3, y + 4, 'bold', 64, (0, 0, 0), 0.55 * al, 'l')
                core.text(c, w_, x, y, 'bold', 64, col, al, 'l', scale=1 + (0.04 * kick if col == GOLD else 0)); x += ww

    def sound(self, wav):
        m = os.path.join(self.song_dir, 'master.ogg'); sr = sf.info(m).samplerate
        y, _ = sf.read(m, start=int(self.ts * sr), stop=int(self.te * sr), dtype='float32', always_2d=True)
        fi, fo = int(0.03 * sr), int(0.6 * sr)
        y[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]; y[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        sf.write(wav, y, sr)

    def video(self, out):
        part, wav = out[:-4] + '.part.mp4', out[:-4] + '.wav'
        self.sound(wav); self.start(None)
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', part], stdin=subprocess.PIPE)
        for _ in range(self.n):
            i, im = self.next(); p.stdin.write(self.frame(i, im).tobytes())
        p.stdin.close(); p.wait(); self.stop()
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', part, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out])
        os.remove(part); os.remove(wav)
        if r.returncode: sys.exit('mux failed')
        json.dump(dict(K.record(), plan=dict(t0=self.ts, t1=self.te)), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])

    def sheet(self, out, frames):
        fs = sorted(min(int(x), self.n - 1) for x in frames); self.start(fs); got = {}
        for _ in fs:
            i, im = self.next(); got[i] = self.frame(i, im)
        self.stop()
        ims = [Image.fromarray(got[i]).resize((W // 3, H // 3)) for i in fs]
        s = Image.new('RGB', (W // 3 * len(ims), H // 3))
        for j, im in enumerate(ims): s.paste(im, (j * W // 3, 0))
        s.save(out); print('sheet', out, K.record()['knobs'])


def _const(path, name, default):
    """A constant (CAPS, CUTS, LENGTH) from an episode file without importing bpy."""
    import ast
    tree = ast.parse(open(path).read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') == name: return ast.literal_eval(node.value)
    return default


if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 23.0
    v = Video(song_dir, seed, t0)
    if '--frames' in sys.argv: v.sheet(out, sys.argv[sys.argv.index('--frames') + 1].split(','))
    else: v.video(out)
