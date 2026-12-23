"""The clock of a format that builds to the song's drop: `Drop` is onewait.Base with the landing chosen by ear.

Of the bar lines in the stretch it is given, it lands on the one where the song lifts most (the loudness of the two seconds after
against the two before, the lows counted double, read from the master), LEAD seconds in at least, with AFTER seconds left to enjoy it.
A subclass says how long it wants before the drop through `lead(beat_seconds)` -> beats."""
import json, os, random, sys
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (HERE, os.path.join(HERE, 'mathviz')):
    if _p not in sys.path: sys.path.insert(0, _p)
import onewait as O
from onewait import Base, audio, FPS, K, TAIL, ease


def lift(song_dir, times):
    """How much the song lifts at each time, dB."""
    import soundfile as sf
    from scipy.signal import butter, sosfilt
    m = next(os.path.join(song_dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'master' + e)))
    sr = sf.info(m).samplerate; a = max(0, min(times) - 2.2); y, _ = sf.read(m, start=int(a * sr), stop=int((max(times) + 2.4) * sr), dtype='float32', always_2d=True); y = y.mean(1)[::4]; sr /= 4
    lo = sosfilt(butter(4, 160, 'low', fs=sr, output='sos'), y); L = lambda x, t0, t1: 10 * np.log10(np.mean(x[max(0, int((t0 - a) * sr)):max(1, int((t1 - a) * sr))] ** 2) + 1e-6)
    return [L(y, t + .02, t + 2) - L(y, t - 2, t - .02) + 2 * (L(lo, t + .02, t + 2) - L(lo, t - 2, t - .02)) for t in times]


class Drop(Base):
    AFTER = 4.6

    def lead(self, spb): return max(8, 4 * round(9 / spb / 4))

    def __init__(self, song_dir, seed, t0, t1):
        self.slug = os.path.basename(os.path.normpath(song_dir)); self.song_dir, self.seed = song_dir, seed
        with open(os.path.join(song_dir, 'song.json')) as fh: s = json.load(fh)
        spb = 60 / s['tempo']; n = self.lead(spb); b0 = int(np.ceil(audio.beat_of_time(s, t0) - .02)); T = []
        for b in range(b0, b0 + 800):
            t = audio.time_of_beat(s, b)
            if t + self.AFTER > t1 + .3: break
            if b % 4 == 0 and b - n >= b0: T.append((b, t))
        if not T: print('not rendered: %.1f s is too short for a drop (%s)' % (t1 - t0, self.slug)); sys.exit(3)
        g = lift(song_dir, [t for _, t in T]); j = int(np.argmax(g)); self.up = float(g[j]); b, t = T[j]
        self.t0 = audio.time_of_beat(s, b - n); self.beatf = lambda k: (audio.time_of_beat(s, b - n + k) - self.t0) * FPS      # the frame of beat k, k = 0 on frame 0
        self.leadn = n; self.land = int(round(self.beatf(n))); self.n = self.land + int(self.AFTER * FPS); self.t1 = self.t0 + self.n / FPS
        a = self.a = audio.load(self.slug, self.t0, self.t1); self.B = [int(round(self.beatf(k))) for k in range(400) if self.beatf(k) < self.n]; self.bars = self.B[::4]
        self.kick = audio.hits(a['kicks'], a['n'], 7.0); self.credit = '\u266a %s \u00b7 %s' % (s.get('title', self.slug), s.get('artist', 'Close Quarters')); self.first = None; self.plan(random.Random(seed))
        self.facts = dict(getattr(self, 'facts', {}), lift=round(self.up, 1))
