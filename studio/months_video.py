#!/usr/bin/env python3
"""algorithm.races, style `months` (2026-12-18, after Dylan's reference): PICK YOUR MONTH. 12 roaches, one a month,
race down a kitchen floor in low-poly 3D (studio/roachrace/render.py, the listen PS2 kit); 10 traps land on the beats
and take 11 of them; the last one left is the winning month. A pixel-font HUD: racers left, what just happened to
whom, the trap coming next, the twelve months crossed off one by one, and the winner.

    python studio/months_video.py SONG_DIR SEED OUT.mp4          (CQ_WINDOW="t0,t1")
    python studio/months_video.py SONG_DIR SEED SHEET.png --frames 0,300,700
The race is decided by the seed before a frame is drawn (studio/roachrace/sim.py)."""
import json, math, os, random, shutil, subprocess, sys, tempfile
import numpy as np
import soundfile as sf
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, 'mathviz'), os.path.join(HERE, 'roachrace')): sys.path.insert(0, p)
import knobs as K
import beat as audio
import sim
from listen_video import ptext

W, H, FPS = 1080, 1920, 30
RW, RH = int(os.environ.get('CQ_RR_W', 540)), int(os.environ.get('CQ_RR_H', 960))
BEATS = 64
INK, PAPER = (18, 20, 34), (246, 244, 236)


def strike(a, x0, y, x1, col, t=4):
    a[y - t // 2:y + t // 2 + 1, x0:x1] = col


def boxed(a, x, y, w, h, fill, edge, alpha=0.86):
    sub = a[y:y + h, x:x + w].astype(np.float32)
    a[y:y + h, x:x + w] = (sub * (1 - alpha) + np.array(fill) * alpha).astype(np.uint8)
    a[y:y + 4, x:x + w] = edge; a[y + h - 4:y + h, x:x + w] = edge; a[y:y + h, x:x + 4] = edge; a[y:y + h, x + w - 4:x + w] = edge


class Video:
    def __init__(self, song_dir, seed, t0):
        self.song_dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir)); self.seed = seed
        song = json.load(open(os.path.join(song_dir, 'song.json'))); self.song = song
        master = os.path.join(song_dir, 'master.ogg'); dur = sf.info(master).duration
        last = math.floor((audio.beat_of_time(song, dur) - BEATS - 1) / 4) * 4
        b0 = max(0, min(int(math.ceil(audio.beat_of_time(song, t0) / 4.0 - 1e-6) * 4), last))
        self.ts, self.te = audio.time_of_beat(song, b0), audio.time_of_beat(song, b0 + BEATS)
        self.n = int(round((self.te - self.ts) * FPS)); total = self.n / FPS
        beats = [audio.time_of_beat(song, b0 + k) - self.ts for k in range(BEATS)]
        r = random.Random(seed * 13 + 1)
        K.pick('floor', ['kitchen'], r)
        self.race = sim.plan(seed, beats, total)
        K.pick('winner', sim.MONTHS, random.Random(0), weights=[1 if i == self.race['winner'] else 0 for i in range(12)])
        a = audio.load(self.slug, self.ts, self.te)
        self.kick = audio.hits(a['kicks'], self.n, 8.0) if len(a.get('kicks', [])) else np.zeros(self.n)

    # ------------------------------------------------------------------ Blender
    def start(self, frames):
        self.tmp = tempfile.mkdtemp(prefix='months-')
        json.dump(dict(w=RW, h=RH, fps=FPS, n=self.n, frames=frames, race=self.race), open(os.path.join(self.tmp, 'plan.json'), 'w'))
        self.log = open(os.path.join(self.tmp, 'blender.log'), 'w')
        self.p = subprocess.Popen([sys.executable, os.path.join(HERE, 'roachrace', 'render.py'), os.path.join(self.tmp, 'plan.json'), self.tmp],
                                  stdout=subprocess.PIPE, stderr=self.log, text=True, bufsize=1)

    def next(self):
        while True:
            line = self.p.stdout.readline()
            if not line: self.log.flush(); sys.exit('months: Blender stopped:\n' + open(os.path.join(self.tmp, 'blender.log')).read()[-2500:])
            if line.startswith('@@done'):
                _, i, js = line.rstrip('\n').split(' ', 2); i = int(i); path = os.path.join(self.tmp, '%05d.png' % i)
                im = np.asarray(Image.open(path).convert('RGB')); os.remove(path)
                return i, im, {int(k): v for k, v in json.loads(js).items()}

    def stop(self):
        try: self.p.wait(timeout=30)
        except Exception: self.p.kill()
        shutil.rmtree(self.tmp, ignore_errors=True)

    # ------------------------------------------------------------------ the HUD
    def frame(self, i, im, labels):
        import cv2
        a = cv2.resize(im, (W, H), interpolation=cv2.INTER_NEAREST).copy()
        t = i / FPS; R = self.race; kick = float(self.kick[i])
        alive = sim.alive_at(R, t); past = [e for e in R['events'] if e['t'] <= t]
        # labels over the roaches
        for k_, (u, v) in labels.items():
            rc = R['roaches'][k_]; x, y = int(u * W), int(v * H) - 10
            col = rc['colour']; w = ptext(a[:1, :1], rc['month'], 0, 0, col, 4)
            if 20 < x < W - 20 and 60 < y < H - 60:
                boxed(a, x - w // 2 - 8, y - 16, w + 16, 42, INK, col, 0.8); ptext(a, rc['month'], x, y - 5, col, 4, 'c')
        # racers left
        boxed(a, 36, 120, 200, 150, INK, PAPER)
        ptext(a, 'RACERS LEFT', 136, 138, PAPER, 3, 'c'); ptext(a, '%d' % len(alive), 136, 172, PAPER, 11 + int(2 * kick), 'c')
        # the last two things that happened
        log = [(R['roaches'][v], e['says']) for e in past for v in e['victims']][-2:]
        for j, (rc, says) in enumerate(reversed(log)):
            y = 124 + j * 60; boxed(a, 256, y, 790, 52, INK, rc['colour'] if j == 0 else (90, 90, 110))
            ptext(a, rc['month'], 272, y + 12, rc['colour'], 4); ptext(a, says, 400, y + 12, PAPER, 4)
        # the trap coming
        nxt = next((e for e in R['events'] if e['t'] > t - 0.7), None)
        if nxt and nxt['t'] - t < 1.6 and len(past) < 10:
            s = 'TRAP %d/10: %s' % (nxt['k'] + 1, nxt['name']); w = ptext(a[:1, :1], s, 0, 0, PAPER, 4)
            boxed(a, W // 2 - w // 2 - 20, 300, w + 40, 56, (230, 170, 40), INK, 0.95); ptext(a, s, W // 2, 315, INK, 4, 'c')
        if past and t - past[-1]['t'] < 1.2 and len(past[-1]['victims']) and len(alive) > 1:
            e = past[-1]; s = '%s IS OUT!' % sim.LONG[e['victims'][-1]] if len(e['victims']) == 1 else '%s AND %s ARE OUT!' % tuple(sim.LONG[v] for v in e['victims'])
            w = ptext(a[:1, :1], s, 0, 0, PAPER, 5); boxed(a, W // 2 - w // 2 - 24, 380, w + 48, 70, INK, (120, 200, 255), 0.9); ptext(a, s, W // 2, 398, PAPER, 5, 'c')
        # the month board
        for m in range(12):
            r_, c_ = divmod(m, 6); x = 40 + c_ * 168; y = 1600 + r_ * 70
            dead = m not in alive; col = sim.COLOURS[m]
            boxed(a, x, y, 156, 58, INK, (70, 70, 90) if dead else col, 0.85)
            ptext(a, sim.MONTHS[m], x + 78, y + 15, (110, 110, 130) if dead else col, 5, 'c')
            if dead: strike(a, x + 14, y + 29, x + 142, (230, 230, 240), 4)
        # the start: the card, 3-2-1, GO
        if t < sim.GO:
            boxed(a, 90, 640, 900, 300, INK, PAPER, 0.9)
            ptext(a, 'PICK YOUR MONTH', W // 2, 680, (250, 220, 90), 9, 'c')
            ptext(a, '12 ROACHES. 10 TRAPS. 1 WINNER.', W // 2, 790, PAPER, 4, 'c')
            n = 3 - int(t / (sim.GO / 3)); ptext(a, '%d' % max(1, n), W // 2, 850, (250, 120, 90), 7, 'c')
        elif t < sim.GO + 0.8:
            ptext(a, 'GO!', W // 2, 760, (120, 240, 120), 26, 'c')
        # the winner
        if len(alive) == 1 and t > R['events'][-1]['t'] + 0.8:
            wi = alive[0]; s = '%s WINS!' % sim.LONG[wi]; col = sim.COLOURS[wi]
            sc = 9
            while ptext(a[:1, :1], s, 0, 0, col, sc) > 940: sc -= 1
            w = ptext(a[:1, :1], s, 0, 0, col, sc); boxed(a, W // 2 - w // 2 - 30, 560, w + 60, 7 * sc + 60, INK, col, 0.92)
            ptext(a, s, W // 2, 590, col, sc, 'c')
        ptext(a, '%s - CLOSE QUARTERS' % self.song['title'].upper(), W // 2, 1800, (200, 200, 214), 3, 'c')
        return a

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
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-pix_fmt', 'yuv420p', '-movflags', '+faststart', part], stdin=subprocess.PIPE)
        for _ in range(self.n):
            i, im, lab = self.next(); p.stdin.write(self.frame(i, im, lab).tobytes())
        p.stdin.close(); p.wait(); self.stop()
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', part, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                            '-shortest', '-movflags', '+faststart', out])
        os.remove(part); os.remove(wav)
        if r.returncode: sys.exit('mux failed')
        json.dump(dict(K.record(), plan=dict(t0=self.ts, t1=self.te, winner=sim.MONTHS[self.race['winner']])), open(out[:-4] + '.json', 'w'))
        print('done', out, K.record()['knobs'], '%.1f s' % (self.te - self.ts))

    def sheet(self, out, frames):
        fs = sorted(min(int(x), self.n - 1) for x in frames); self.start(fs); got = {}
        for _ in fs:
            i, im, lab = self.next(); got[i] = self.frame(i, im, lab)
        self.stop()
        ims = [Image.fromarray(got[i]).resize((W // 3, H // 3)) for i in fs]
        s = Image.new('RGB', (W // 3 * len(ims), H // 3))
        for j, im in enumerate(ims): s.paste(im, (j * W // 3, 0))
        s.save(out); print('sheet', out, K.record()['knobs'], 'n=%d' % self.n, [(e['kind'], round(e['t'], 1), e['victims']) for e in self.race['events']])


if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 23.0
    v = Video(song_dir, seed, t0)
    if '--frames' in sys.argv: v.sheet(out, sys.argv[sys.argv.index('--frames') + 1].split(','))
    else: v.video(out)
