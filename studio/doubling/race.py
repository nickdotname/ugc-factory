"""What every question of the `doubling` style shares (studio/doubling_video.py): the steps on the song's own beats, the bar line
the slow side wins on, the half beat of quiet before it, and the type.

A question is two sides, a rule each, and numbers worked out here in code: side a grows the obvious way, side b looks like a joke
for most of the video, and at step N, which lands on a bar line, b is past a (or level with it). tests/test_doubling.py checks
every question's numbers, and that b was still behind one step earlier."""
import math, os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
from onewait import *                       # the clock, the type, the sheet and the encoder (W, H, FPS, Base, K, audio, ease, font, fit)



def commas(n): return format(int(n), ',')


class Race(Base):
    """A question: STEPS steps of `every` beats, AFTER more once it is won; TAIL_BEATS beats after the win."""
    STYLE, STEPS, AFTER, TAIL_BEATS = 'doubling', 20, 3, 12
    LEAD, HALF = .14, 0          # step 1 lands LEAD seconds and HALF steps after frame 0: its things are already on their way on the cover

    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir, self.seed = song_dir, seed
        song = json.load(open(os.path.join(song_dir, 'song.json'))); T = lambda b: audio.time_of_beat(song, b); last = len(song.get('beat_times') or []) or 10 ** 6
        q = 60.0 / song['tempo']; self.every = min((1, 2, 4), key=lambda e: abs(self.STEPS * e * q - 15.5) + (9 if self.STEPS * e % 4 else 0))
        span = self.STEPS * self.every; first = max(0, math.ceil(audio.beat_of_time(song, t0) / 4 - .4) * 4); tail = self.TAIL_BEATS
        # the win goes on the bar line, of the next few, where the drums come back hardest (measured on the drum stem)
        best = []
        for b in range(first, first + 17, 4):
            if b + span + tail >= last: break
            y, sr = audio.stretch(song_dir, 'Drums', T(b + span - 4), T(b + span + 4)); h = int((T(b + span) - T(b + span - 4)) * sr); rms = lambda v: math.sqrt(float(np.mean(v * v)) + 1e-9)
            best.append((rms(y[h:]) / (rms(y[:h]) + .01) - .012 * (b - first), b))
        if not best: print('not rendered: %s has no room for %d beats after %.1f s' % (self.slug, span + tail, t0)); sys.exit(3)
        b0 = max(best)[1]; self.t0 = t0 = max(0.0, T(b0 + self.every * (1 - self.HALF)) - self.LEAD); fr = lambda b: (T(b) - t0) * FPS
        self.at = [fr(b0 + self.every * k) for k in range(1, self.STEPS + self.AFTER + 1)]            # the frame each step lands on
        self.land = int(round(self.at[self.STEPS - 1])); self.gap = (T(b0 + span - .75) - t0, T(b0 + span) - t0)
        self.n = int(round(fr(b0 + span + tail))); self.t1 = t0 + self.n / FPS; self.step_f = (self.at[1] - self.at[0])
        self.credit = '\u266a %s \u00b7 %s' % (song.get('title', self.slug), song.get('artist', 'Close Quarters')); self.first = None
        self.facts = dict(steps=self.STEPS, every=self.every, bar=b0 // 4); self.plan(random.Random(seed))

    def step(self, i):
        """How many steps have landed at frame i."""
        return int(np.searchsorted(self.at, i + .5, 'right'))

    def sound(self, aud):
        """The song, with the last three quarters of a beat before the winning step taken away."""
        audio.audio_clip(self.slug, self.t0, self.t1, aud); a, b = self.gap; tmp = aud + '.q.m4a'
        v = "volume='if(between(t,%.4f,%.4f),max(0,1-(t-%.4f)/.03),1)':eval=frame" % (a, b - .004, a)
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', aud, '-af', v, '-c:a', 'aac', '-b:a', '192k', tmp], check=True); os.replace(tmp, aud)

    def render(self, out):
        if '--frames' in sys.argv: return Base.render(self, out)
        tmp = out[:-4] + '.part.mp4'; env = os.environ.get
        p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', env('CQ_PRESET', 'veryfast'),
                              '-crf', env('CQ_CRF', '18'), '-maxrate', env('CQ_MAXRATE', '10M'), '-bufsize', env('CQ_BUFSIZE', '20M'), '-pix_fmt', 'yuv420p', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        for i in range(self.n):
            p.stdin.write(np.ascontiguousarray(self.frame(i)).tobytes())
            if i % 60 == 0: print(i, '/', self.n, flush=True)
        p.stdin.close(); p.wait(); aud = out[:-4] + '.m4a'; self.sound(aud)
        r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-t', '%.3f' % (self.n / FPS), '-movflags', '+faststart', out]); os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        with open(out[:-4] + '.json', 'w') as fh: json.dump(self.record(), fh, ensure_ascii=False)
        print('done', out, K.record()['knobs'])
