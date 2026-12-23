#!/usr/bin/env python3
"""retro.vibes.arcade, style `carts` (2026-12-23, Dylan: "greatly improve ... retro vibes arcade so they feel like they vary more"):
every video is another invented 2D game from another machine: its own picture size, colours, letters, sounds and joke, played to the song.

    python studio/carts_video.py SONG_DIR SEED OUT.mp4 [--frames auto | 0,120,300]      (CQ_WINDOW="t0,t1"; CQ_KNOBS='{"play":"sheet"}')

One game is one file in studio/carts/ on the shared carts/kit.py; each is planned in beats, starts on a beat of the song and lasts 40-48 of
them (15-25 s) from where the stretch starts. Drawn with numpy and OpenCV: no browser, no 3D engine, no recorded sound, no real game.
Knobs: play (which game; SUBJECT, each once in 60 days). To add one: a file with a class Game (see kit.py), its name in GAMES here and campaigns/retro_arcade/captions/carts-<name>.txt."""
import importlib, json, os, random, subprocess, sys, tempfile, shutil
import numpy as np, cv2, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'mathviz')]
import knobs as K
from carts import kit

GAMES = ['park', 'sheet', 'fridge', 'sand', 'lane', 'hold', 'reply', 'heat', 'bill', 'store', 'trip', 'halls']
W, H, FPS = 1080, 1920, kit.FPS


class Video:
    def __init__(self, song_dir, seed, t0):
        self.dir = song_dir; self.game = K.pick('play', GAMES, random.Random('carts:%d' % seed)); mod = importlib.import_module('carts.' + self.game)
        with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: song = json.load(fh)
        bt = song.get('beat_times') or []; self.t0 = min((b for b in bt if b >= t0 - .05), default=t0); info = sf.info(os.path.join(song_dir, 'master.ogg'))
        self.clock = kit.Clock(bt, self.t0, mod.Game.TICKS)
        if self.clock.spb < getattr(mod.Game, 'MIN_BEAT', 0) - .008: print('not rendered: %s needs a slower song' % self.game); sys.exit(3)
        if self.t0 + self.clock.n / FPS > info.duration: print('not rendered: the song ends first'); sys.exit(3)
        self.n = self.clock.n; self.g = mod.Game(self.clock, seed, '%s - %s' % (song.get('title', ''), song.get('artist', 'Close Quarters')))

    def raw(self, i):
        c = self.g.draw(self.clock.beat(i), i)
        return c if c.shape[1] == W else cv2.resize(c, (W, H), interpolation=cv2.INTER_NEAREST)

    def frame(self, i):
        f = self.raw(i); k = i - (self.n - self.g.FADE)
        if k >= 0:
            if not hasattr(self, 'first'): self.first = self.raw(0)
            u = (k + 1) / (self.g.FADE + 1); f = cv2.addWeighted(f, 1 - u, self.first, u, 0)
        return f

    def sound(self, tmp):
        """The song, and the game's own small sounds under it."""
        import sfx
        d = self.n / FPS; song, fx, laid, out = (os.path.join(tmp, f) for f in ('song.wav', 'fx.wav', 'laid.wav', 'a.m4a'))
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-ss', '%.3f' % self.t0, '-t', '%.3f' % d, '-i', os.path.join(self.dir, 'master.ogg'), '-af', 'afade=t=in:d=0.02,afade=t=out:st=%.2f:d=0.5' % (d - .5), song], check=True)
        y = kit.sounds([(n, self.clock.sec(b), g) for n, b, g in self.g.SFX], d); sf.write(fx, (y / max(1., np.abs(y).max())).astype(np.float32), 44100)
        return sfx.master(sfx.lay(song, fx, laid, db=-15), out, lufs=-11)

    def render(self, out):
        tmp = tempfile.mkdtemp(prefix='carts-')
        try:
            v = os.path.join(tmp, 'v.mp4')
            p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '18'),
                                  '-maxrate', os.environ.get('CQ_MAXRATE', '10M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '20M'), '-pix_fmt', 'yuv420p', v], stdin=subprocess.PIPE)
            for i in range(self.n):
                p.stdin.write(self.frame(i).tobytes())
                if i % 150 == 0: print(i, '/', self.n, flush=True)
            p.stdin.close()
            if p.wait(): sys.exit('encode failed')
            r = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-i', v, '-i', self.sound(tmp), '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out])
            if r.returncode: sys.exit('mux failed')
        finally: shutil.rmtree(tmp, ignore_errors=True)
        rec = K.record(); rec['plan'] = dict(caption=self.g.CAPTION, t0=self.t0, t1=self.t0 + self.n / FPS, seconds=round(self.n / FPS, 2))
        with open(out[:-4] + '.json', 'w', encoding='utf-8') as fh: json.dump(rec, fh)
        print('done', out, rec['knobs'], '%.1f s' % (self.n / FPS))

    def sheet(self, out, which):
        from PIL import Image
        T = self.g.TICKS; fs = [int(self.clock.sec(b) * FPS) for b in np.linspace(0, T - .6, 12)] if which == 'auto' else [int(self.clock.sec(float(x[1:])) * FPS) if x[0] == 'b' else int(x) for x in which.split(',')]
        s = Image.new('RGB', (360 * min(6, len(fs)), 640 * ((len(fs) + 5) // 6)))
        for k, f in enumerate(fs): s.paste(Image.fromarray(self.frame(min(f, self.n - 1))).resize((354, 630), Image.LANCZOS), (k % 6 * 360, k // 6 * 640))
        s.save(out); print('sheet', out, self.game, self.n, 'frames, %.2f s a beat' % self.clock.spb)


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); v = Video(sys.argv[1], int(sys.argv[2]), float(w.split(',')[0]) if w else 30.)
    if '--frames' in sys.argv: v.sheet(sys.argv[3], sys.argv[sys.argv.index('--frames') + 1])
    else: v.render(os.path.abspath(sys.argv[3]))
