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
GOLD = (255, 200, 70)


class Video:
    def __init__(self, song_dir, seed, t0):
        self.song_dir = song_dir; self.seed = seed; slug = os.path.basename(os.path.normpath(song_dir))
        self.ep = K.pick('episode', EPISODES, random.Random(seed * 7 + 3))
        self.caps = _caps(os.path.join(HERE, 'zd', 'ep_%s.py' % self.ep)); nb = 64
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.song = song
        dur = sf.info(os.path.join(song_dir, 'master.ogg')).duration
        last = math.floor((audio.beat_of_time(song, dur) - nb - 1) / 4) * 4
        b0 = max(0, min(int(math.ceil(audio.beat_of_time(song, t0) / 4.0 - 1e-6) * 4), last))
        self.ts, self.te = audio.time_of_beat(song, b0), audio.time_of_beat(song, b0 + nb)
        self.n = int(round((self.te - self.ts) * FPS))
        self.bpos = [round(audio.beat_of_time(song, self.ts + i / FPS) - b0, 4) for i in range(self.n)]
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
        b = self.bpos[i]; kick = float(self.kick[i])
        big = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        small = cv2.resize(big, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        glow = cv2.GaussianBlur(cv2.subtract(small, (150, 150, 150, 0)), (0, 0), 8)
        big = cv2.add(big, cv2.resize(glow, (W, H)))
        fr = core.Frame.__new__(core.Frame)
        a = np.zeros((H, W, 4), np.uint8); a[..., :3] = big; a[..., 3] = 255
        surf = core.cairo.ImageSurface.create_for_data(memoryview(a.reshape(-1)), core.cairo.FORMAT_ARGB32, W, H, W * 4)
        c = core.cairo.Context(surf)
        lines = [x for x in self.caps if x[0] <= b]
        if lines:
            t0, s, gold = lines[-1]; al = core.out_cubic(core.ramp(b, t0, t0 + 0.3)); y = 1450 + 24 * (1 - al)
            words = s.split(' '); ws = [core.text_w(w_ + ' ', 'bold', 64) for w_ in words]; x = W / 2 - sum(ws) / 2
            for w_, ww in zip(words, ws):
                col = GOLD if gold and w_ in gold.split(' ') else (255, 255, 255)
                core.text(c, w_, x + 3, y + 4, 'bold', 64, (0, 0, 0), 0.55 * al, 'l')
                core.text(c, w_, x, y, 'bold', 64, col, al, 'l', scale=1 + (0.04 * kick if col == GOLD else 0)); x += ww
        core.text(c, self.credit, W / 2, H - 120, 'sans', 28, (200, 200, 210), 0.75)
        surf.flush()
        return cv2.cvtColor(a[..., :3], cv2.COLOR_BGR2RGB)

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


def _caps(path):
    """CAPS from an episode file without importing bpy."""
    import ast
    tree = ast.parse(open(path).read())
    for node in tree.body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], 'id', '') == 'CAPS': return ast.literal_eval(node.value)
    return []


if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 23.0
    v = Video(song_dir, seed, t0)
    if '--frames' in sys.argv: v.sheet(out, sys.argv[sys.argv.index('--frames') + 1].split(','))
    else: v.video(out)
