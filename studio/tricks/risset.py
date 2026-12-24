"""The Risset rhythm (eternal accelerando), made of a song's own drums, bass and chords.

Several copies of one groove run at tempos an octave apart, and every one of them speeds up all the time. A copy fades in while it is slow and
out by the time it is too fast to follow (the gain depends only on its tempo), so the ear always has a copy to follow and that copy always
speeds up. After `T` seconds each copy is exactly where the next faster one was: the sound is the same again, and the video loops without a seam.
J.-C. Risset, 1970s-80s; how to schedule it: D. Stowell, "Scheduling and composing with Risset eternal accelerando rhythms", ICMC 2011.

    phase of copy k (beats) = 2^k * P * 2^(t/T),  P = B0 T / (60 ln 2),  B0 = tempo of copy 0 at t = 0;   P is a whole number of loops
The phases are all doubles of each other, so a beat of a slow copy is always also a beat of every faster one."""
import json, math, os, sys
import numpy as np
from scipy import signal as sg
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE)] + [os.path.join(os.path.dirname(HERE), d) for d in ('crowd', 'mathviz', 'csviz')]
import sound as SND
SR = SND.SR; LOOP = 4; T = 10.0; TURNS = 2; DUR = T * TURNS; MID = 126.0; KS = range(-2, 5)
gain = lambda bpm: np.where(np.abs(np.log2(np.asarray(bpm, float) / MID)) < 2, np.cos(np.pi / 4 * np.log2(np.asarray(bpm, float) / MID)) ** 2, 0.0)


class Clock:
    """Where every copy is at every moment. b0: about how fast copy 0 is at t = 0; it is moved so that a whole number of loops fits."""
    def __init__(s, b0=72.0): s.P = LOOP * round(b0 * T / (60 * math.log(2)) / LOOP); s.b0 = s.P * 60 * math.log(2) / T
    def phase(s, k, t): return 2.0 ** k * s.P * 2.0 ** (np.asarray(t, float) / T)
    def bpm(s, k, t): return s.b0 * 2.0 ** (k + np.asarray(t, float) / T)
    def when(s, k, ph): return T * np.log2(np.asarray(ph, float) / (2.0 ** k * s.P))
    def lead(s, t): return int(np.argmax([gain(s.bpm(k, t)) for k in KS])) + KS[0]


def hits(drums, beats, n=8):
    """The groove, one bar of it: [(beat, slice)], cut from the drums at their own onsets. beats: seconds of the stretch's beats, n + 1 of them."""
    m = np.abs(drums).max(1); hop = 64; e = sg.lfilter([1], [1, -.9], np.add.reduceat(sg.sosfilt(sg.butter(2, 90, 'high', fs=SR, output='sos'), m) ** 2, np.arange(0, len(m), hop))); d = np.diff(np.log(e + 1e-5 * e.max()), prepend=0); d = d * (e > .004 * e.max())
    pk, _ = sg.find_peaks(np.convolve(d, np.ones(3) / 3, 'same'), height=.12, distance=int(.075 * SR / hop)); t = pk * hop / SR; b = np.interp(t, beats, np.arange(len(beats))); keep = (b > -.06) & (b < n - .06); t, b = t[keep], b[keep]; out = []
    for i, (x, q) in enumerate(zip(t, b)):
        a = max(0, int((x - .006) * SR)); a = max(0, a - 0); z = int(min(t[i + 1] - .004 if i + 1 < len(t) else x + .30, x + .34) * SR); s = drums[a:z].copy(); f = min(len(s) // 3, int(.03 * SR)); s[:60] *= np.linspace(0, 1, 60)[:, None]; s[-f:] *= (np.linspace(1, 0, f) ** 2)[:, None]; out.append((max(0., float(q)), s))
    return out


def stab(y, at, length):
    a = max(0, int((at + .012) * SR)); s = y[a:a + int(length * SR)].copy(); f = int(.6 * len(s)); s[:140] *= np.linspace(0, 1, 140)[:, None]; s[-f:] *= (np.linspace(1, 0, f) ** 1.6)[:, None]; return s


def find(song_dir, song, t0):
    """A steady bar of drums, and ten bars from there with bass in most of them, for the harmony. Beat index or None."""
    import breakdown_video as BV
    bt = SND.bars(song); lv = BV.levels(song_dir); off = float(song.get('stems_start_sec') or 0); best = None
    for k in range(0, len(bt) - 41, 4):
        if not BV.playing(lv, 'Drums', bt[k], bt[k + 4], off): continue
        on = sum(BV.playing(lv, 'Bass', bt[k + 4 * j], bt[k + 4 * j + 4], off) for j in range(10))
        if on < 6: continue
        g = np.diff(bt[k:k + 5]); sc = abs(bt[k] - t0) / 60 + 12 * float(np.std(g) / np.mean(g)) + .3 * (10 - on)
        if best is None or sc < best[0]: best = (sc, k)
    return None if best is None else best[1]


def make(parts, beats, clock, cuts, only=None, harmony=True):
    """The sound, DUR seconds, and the hits in it [(time, copy, beat, gain)]. parts: Drums, Bass, Other over the stretch, beats its beats."""
    import breakdown_video as BV
    n = int(round(DUR * SR)); pad = SR; out = np.zeros((n + 2 * pad, 2)); H = hits(parts['Drums'], beats[:LOOP + 1], LOOP); log = []; bass = parts['Bass']; bass = bass * .8 + 2.0 * BV.overtones(bass.astype(np.float32)); oth = parts['Other']; spb = float(np.mean(np.diff(beats)))
    N = lambda y: y / (np.sqrt((SND.band(y, 'band', [200, 8000]) ** 2).mean()) + 1e-9)
    dg = 1 / (np.sqrt((SND.band(parts['Drums'], 'band', [200, 8000]) ** 2).mean()) + 1e-9); bass, oth = N(bass) * .55, N(oth) * .60; nb = (len(beats) - 1) // 4; lb = [float(np.sqrt((bass[int(beats[4 * j] * SR):int((beats[4 * j] + .4) * SR)] ** 2).mean())) for j in range(nb)]; use = [j for j in range(nb) if lb[j] > .35 * np.median(lb)]      # bars with a bass note on their first beat
    B = [stab(bass, beats[4 * j], min(.42, 1.0 * spb)) for j in use]; C = [stab(oth, beats[4 * j], min(.55, 1.4 * spb)) for j in use]; nb = len(use)
    hp = sg.butter(2, 180, 'high', fs=SR, output='sos'); Hh = [(q, sg.sosfilt(hp, s, axis=0)) for q, s in H]
    def put(t, s, g, room):
        i = int(round((t - .006) * SR)); m = int(min(len(s), max(.03, room) * SR)); s = s[:m] * g
        if m < 40: return
        f = min(m // 2, 400); s = s.copy(); s[-f:] *= np.linspace(1, 0, f)[:, None]
        for off in (-n, 0, n):                                                             # what rings over the end comes in at the start: the seam is only a moment like any other
            a = i + pad + off
            if a >= 0 and a + m <= len(out): out[a:a + m] += s
    for k in (KS if only is None else only):
        p0, p1 = clock.phase(k, 0), clock.phase(k, DUR); lo = clock.bpm(k, 0)
        for L in range(int(math.floor(p0 / LOOP)), int(math.ceil(p1 / LOOP)) + 1):
            for i, (q, s) in enumerate(H):
                ph = L * LOOP + q
                if not p0 - 1e-9 <= ph < p1 - 1e-9: continue
                t = float(clock.when(k, ph)); b = float(clock.bpm(k, t)); g = float(gain(b))
                if g < .004: continue
                w = float(np.clip((b - 170) / 130, 0, 1)); nx = (H[i + 1][0] if i + 1 < len(H) else LOOP + H[0][0]) - q; room = nx * 60 / b * .98 if b > 150 else 9; put(t, s * (1 - w), g * dg, room); put(t, Hh[i][1] * w, g * dg * .8, room); log.append((t, k, ph, g))
            for q in range(LOOP):
                ph = L * LOOP + q
                if not p0 - 1e-9 <= ph < p1 - 1e-9: continue
                t = float(clock.when(k, ph)); b = float(clock.bpm(k, t)); g = float(gain(b)); j = sum(t >= c - 1e-6 for c in cuts) % len(cuts) % nb                  # the harmony moves on at every cut of the picture, so it comes round with the video
                if g < .02 or not harmony: continue
                put(t, B[j], g * (.9 if q % 2 == 0 else .6), .9 * 60 / b)
                if q % 2: put(t, C[j], g, .9 * 60 / b)
    return out[pad:pad + n], sorted(log)


def cuts(clock):
    """Where the picture changes: on a beat of the copy being followed, about every two seconds, and where the ear hands over from one copy to the next."""
    out = []
    for t in (1.9, 4.2, 6.2, 8.2, 10.1, 12.1, 14.2, 16.2, 18.1):
        k = clock.lead(min(t + .3, DUR)); out.append(float(clock.when(k, round(float(clock.phase(k, t))))))
    return out


def tempo_of(y, t, w=1.6):
    """Measured, not assumed: the strength of every beat rate (30-600 a minute) in w seconds round t of the finished sound (wrapped round the loop)."""
    hop = 128; q = np.arange(int((t - w / 2) * SR), int((t + w / 2) * SR)) % len(y); x = SND.band(y[q].mean(1), 'band', [60, 9000]); e = np.sqrt(np.convolve(x ** 2, np.ones(256) / 256, 'same'))[::hop]; d = np.maximum(0, np.diff(e)); d = (d - d.mean()) * np.hanning(len(d)); f = np.arange(30, 600.5, .5); tt = np.arange(len(d)) * hop / SR
    return f, np.abs(np.exp(-2j * np.pi * f[:, None] / 60 * tt[None]) @ d)
