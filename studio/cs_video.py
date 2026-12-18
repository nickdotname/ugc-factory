#!/usr/bin/env python3
"""algorithm.races, style `cs` (2026-12-17, Dylan: "much more animated ... stylized like high quality math videos but for
CS concepts ... operating systems, O(n), architecture ... MILES AND MILES higher quality"): computer-science
explainers drawn as vectors with cairo at full size (studio/csviz/), eased and moving on the song's beats.

    python studio/cs_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1")
    python studio/cs_video.py SONG_DIR SEED SHEET.png --frames 0,200,400
    CQ_KNOBS='{"topic":"memory"}' forces a topic.

Topics (studio/csviz/<topic>.py, each a Scene with its own length in beats and its question on frame 0):
  memory    if reading L1 cache took one second: the memory hierarchy as a tower, a request falling through it
  bigo      a million items, six complexities: the curves, then a race against a real clock at 1 µs an operation
  bsearch   one number in a million: binary search halving and zooming, against a linear scan
Every number on screen is computed. The video starts on the first bar line at or after the stretch nightly picked."""
import importlib, json, math, os, random, subprocess, sys
import numpy as np
import soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
for p in (HERE, os.path.join(HERE, 'mathviz'), os.path.join(HERE, 'csviz')): sys.path.insert(0, p)
import knobs as K
import beat as audio
import core
from core import W, H, FPS

TOPICS = ['memory', 'bigo', 'bsearch']
WEIGHTS = [1, 1, 1]
if os.environ.get('CQ_CS_TOPICS'): TOPICS = os.environ['CQ_CS_TOPICS'].split(','); WEIGHTS = [1] * len(TOPICS)


def credit(song_dir):
    s = json.load(open(os.path.join(song_dir, 'song.json')))
    return '\u266a %s \u2014 %s' % (s.get('title', os.path.basename(os.path.normpath(song_dir))), s.get('artist', 'Close Quarters'))


class Run:
    def __init__(self, song_dir, seed, t0):
        self.song_dir = song_dir; self.slug = os.path.basename(os.path.normpath(song_dir))
        r = random.Random(seed * 7919 + 11)
        topic = K.pick('topic', TOPICS, r, weights=WEIGHTS)
        mod = importlib.import_module(topic)
        self.scene = mod.Scene(random.Random(seed * 31 + 5))
        song = self.song = json.load(open(os.path.join(song_dir, 'song.json')))
        nb = self.scene.beats
        master = os.path.join(song_dir, 'master.ogg'); dur = sf.info(master).duration
        last = math.floor((audio.beat_of_time(song, dur) - nb - 1) / 4) * 4
        b0 = max(0, min(int(math.ceil(audio.beat_of_time(song, t0) / 4.0 - 1e-6) * 4), last))
        self.b0 = b0; self.ts = audio.time_of_beat(song, b0); self.te = audio.time_of_beat(song, b0 + nb)
        self.n = int(round((self.te - self.ts) * FPS))
        self.bpos = np.array([audio.beat_of_time(song, self.ts + i / FPS) - b0 for i in range(self.n)])
        a = audio.load(self.slug, self.ts, self.te)
        self.kick = audio.hits(a['kicks'], self.n, 8.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        self.snare = audio.hits(a['snares'], self.n, 9.0) if len(a.get('snares', [])) else np.zeros(self.n)
        self.scene.credit = credit(song_dir)
        self.frame = core.Frame(seed)

    def picture(self, i):
        c = self.frame.begin(); core.dots(c, float(self.bpos[i]), float(self.kick[i]))
        self.scene.draw(c, float(self.bpos[i]), dict(kick=float(self.kick[i]), snare=float(self.snare[i]), i=i, t=i / FPS, frame=self.frame))
        cr = self.scene.credit[2:]; w = core.text_w(cr, 'sans', 30)
        core.text(c, '\u266a', W / 2 - w / 2 - 8, H - 120, 'sym', 30, core.C['grey'], 0.85, 'r')
        core.text(c, cr, W / 2 - w / 2, H - 120, 'sans', 30, core.C['grey'], 0.85, 'l')
        out = self.frame.finish(i, getattr(self.scene, 'bloom', 0.85))
        z = self.scene.zoom(float(self.bpos[i])) if hasattr(self.scene, 'zoom') else 1.0
        if z > 1.001:                                                      # a punch-in (cuts), scaled about the centre
            import cv2
            M = np.float32([[z, 0, W / 2 * (1 - z)], [0, z, H / 2 * (1 - z)]])
            out = cv2.warpAffine(out, M, (W, H), flags=cv2.INTER_LINEAR)
        return out

    def sound(self, wav):
        m = os.path.join(self.song_dir, 'master.ogg'); sr = sf.info(m).samplerate
        y, _ = sf.read(m, start=int(self.ts * sr), stop=int(self.te * sr), dtype='float32', always_2d=True)
        fi, fo = int(0.03 * sr), int(0.5 * sr)
        y[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)[:, None]; y[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)[:, None]
        sf.write(wav, y, sr)

    def video(self, out):
        part, wav = out[:-4] + '.part.mp4', out[:-4] + '.wav'
        self.sound(wav)
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                              '-pix_fmt', 'yuv420p', '-movflags', '+faststart', part], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.picture(i).tobytes())
        p.stdin.close(); p.wait()
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', part, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k',
                            '-shortest', '-movflags', '+faststart', out])
        os.remove(part); os.remove(wav)
        if r.returncode: sys.exit('mux failed')
        json.dump(dict(K.record(), plan=dict(t0=self.ts, t1=self.te, beats=self.scene.beats)), open(out[:-4] + '.json', 'w'))
        print('done', out, K.record()['knobs'], '%.1f s' % (self.te - self.ts))

    def sheet(self, out, frames):
        from PIL import Image
        fs = [min(int(x), self.n - 1) for x in frames]
        ims = [Image.fromarray(self.picture(i)).resize((W // 3, H // 3)) for i in fs]
        s = Image.new('RGB', (W // 3 * len(ims), H // 3))
        for j, im in enumerate(ims): s.paste(im, (j * W // 3, 0))
        s.save(out); print('sheet', out, K.record()['knobs'], 'n=%d' % self.n)


if __name__ == '__main__':
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 23.0
    run = Run(song_dir, seed, t0)
    if '--frames' in sys.argv: run.sheet(out, sys.argv[sys.argv.index('--frames') + 1].split(','))
    else: run.video(out)
