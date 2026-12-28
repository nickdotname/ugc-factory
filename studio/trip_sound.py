"""What a trip sounds like before the song (studio/trip_acts.py, 2026-12-28): the room, small things being used, and the people, dry.

The song and the voices never overlap: the room and the talking up to the drop, then the master as it is, from the drop to a bar
line, then the quiet room again for the last line. Everything here is drawn with numpy; the voices are Kokoro's (studio/voice.py)."""
import os, subprocess
import numpy as np

SR = 48000
# one voice a person: (Kokoro voice, pitch, speed). The roast is deep and kind; grandma is small and glad
VOICES = {'OUTER': ('am_michael', 1.0, 1.06), 'INNER': ('am_michael', .95, 1.0), 'MOM': ('af_heart', 1.0, 1.05), 'TEACHER': ('bm_george', .97, 1.08), 'AUNT': ('af_sarah', .97, 1.02),
          'ROAST': ('am_onyx', .82, 1.12), 'GRANDMA': ('bf_emma', 1.07, 1.0), 'X': ('am_puck', 1.22, .95), 'LAMP': ('bm_lewis', .9, 1.05)}
LEVEL = {'INNER': -19.0}                              # LUFS of a voice; the others VOICE
VOICE, TAIL = -16.5, .1


def _bp(x, lo, hi):
    f = np.fft.rfft(x); w = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(f / (1 + (w / hi) ** 4) * (1 - 1 / (1 + (w / max(lo, 1)) ** 4)), len(x))


def _hit(n, partials, d, a=.001):
    t = np.arange(n) / SR; return sum(g * np.sin(2 * np.pi * f * t + f) * np.exp(-t / (d * k)) for f, g, k in partials) * np.minimum(1, t / a)


def clink(r, d=.16):
    f = r.uniform(2300, 4200); return _hit(int(.5 * SR), [(f, .5, 1), (f * 1.53, .3, .7), (f * 2.41, .18, .45), (f * .52, .12, .5)], d) + 0


def scrape(r, sec=.22):
    n = int(sec * SR); t = np.linspace(0, 1, n); return _bp(r.normal(size=n), 2200, 6500) * np.sin(np.pi * t) ** .7 * (1 + .5 * np.sin(2 * np.pi * r.uniform(18, 30) * t)) * .5


def chew(r):
    n = int(.12 * SR); t = np.linspace(0, 1, n); return _bp(r.normal(size=n), 250, 1500) * np.sin(np.pi * t) ** 2 * .8


def tap(r):  # chalk on slate, a small foot
    n = int(.06 * SR); return _bp(r.normal(size=n), 900, 5200) * np.exp(-np.arange(n) / SR / .008) * 2 + _hit(n, [(r.uniform(700, 900), .5, 1)], .012)


def tick(r): return _hit(int(.05 * SR), [(2600, .5, 1), (4100, .3, .6)], .006)


def creak(r):
    n = int(.5 * SR); t = np.arange(n) / SR; f = r.uniform(170, 240) * (1 + .25 * np.sin(np.pi * t / .5)); p = np.cumsum(f) / SR; return _bp(((p % 1) < .12) * 1.0 - .12, 200, 2400) * np.sin(np.pi * t / .5) * .6


def sniff(r):
    n = int(.3 * SR); t = np.linspace(0, 1, n); return _bp(r.normal(size=n), 1200, 5200) * np.sin(np.pi * t) ** 1.5 * .5


def breath(r, sec=1.5):
    n = int(sec * SR); t = np.linspace(0, 1, n); return _bp(r.normal(size=n), 180, 900) * np.sin(np.pi * t) ** 2


ROOM = {'dinner': (90, 420, .010), 'classroom': (110, 700, .008), 'funeral': (60, 330, .010), 'home': (80, 300, .009)}
USED = {'dinner': [(clink, .42, .10), (scrape, .75, .05), (chew, .34, .07)], 'classroom': [(tick, 1.0, .07), (tap, .19, .06)], 'funeral': [(tick, 1.0, .05), (sniff, 2.6, .09), (creak, 2.1, .06)], 'home': [(breath, 1.7, .10), (tick, 1.0, .04), (creak, 3.1, .035)]}


def rooms(place, dur, stop, drop, back, seed):
    """The room for the whole length, silent under the song. At `stop` every head turns: nobody moves a fork, only the air stays."""
    r = np.random.default_rng(seed + 11); n = int(dur * SR); y = np.zeros(n + SR); lo, hi, g = ROOM[place]; bed = _bp(r.normal(size=n), lo, hi); bed *= g / (np.std(bed) + 1e-9)
    if place == 'home': t = np.arange(n) / SR; bed += .006 * np.sin(2 * np.pi * 120 * t) + .003 * np.sin(2 * np.pi * 240 * t)
    for f, every, level in USED[place]:
        t = r.uniform(.02, .2)
        while t < dur - .1:
            if t < stop or back + .25 < t: x = f(r); i = int(t * SR); x = x / (np.abs(x).max() + 1e-9) * level * r.uniform(.55, 1.0); y[i:i + len(x)] += x[:len(y) - i]
            t += every * (1 if f is tick else r.uniform(.6, 1.5))
    y = y[:n] + bed; t = np.arange(n) / SR
    y *= np.where((t >= drop) & (t < back), 0.0, 1.0) * np.where(t < drop, 1 - .55 * np.clip((t - stop) / .12, 0, 1), 1.0)
    rise = np.clip((t - (drop - 1.1)) / 1.1, 0, 1) * (t < drop); y += .16 * rise ** 2.2 * np.sin(2 * np.pi * np.cumsum(38 + 26 * rise) / SR)      # going in: only a low swell
    return y * np.minimum(1, np.minimum(t / .01, (dur - t) / .02))


def read(path, sr=SR, t0=0.0, dur=None, ch=1):
    cmd = ['ffmpeg', '-v', 'error', '-ss', '%.4f' % t0] + (['-t', '%.4f' % dur] if dur else []) + ['-i', path, '-ac', str(ch), '-ar', str(sr), '-f', 'f32le', '-']
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).reshape(-1, ch).astype(np.float64)


def loud(x):
    """Loudness close enough for speech: the RMS of the loud half of its 50 ms windows, K-weighting left out (dBFS)."""
    k = int(.05 * SR); e = np.array([np.mean(x[i:i + k] ** 2) for i in range(0, max(1, len(x) - k), k)]) + 1e-12; return 10 * np.log10(np.mean(np.sort(e)[len(e) // 2:]))


def say(who, text, fast=1.0):
    """One line, dry, at its level -> (mono 48 kHz, seconds)."""
    import voice
    v, pitch, speed = VOICES[who]; wav = voice.speak(text, voice=v, speed=speed * fast / pitch if pitch < 1 else speed * fast, tail=.06)[0]
    x = read(wav)[:, 0]; os.remove(wav)
    if pitch != 1.0: m = int(len(x) / pitch); x = np.interp(np.arange(m) * pitch, np.arange(len(x)), x)
    on = np.nonzero(np.abs(x) > .01 * np.abs(x).max())[0]; x = x[max(0, on[0] - 480):on[-1] + int(TAIL * SR)]; f = np.fft.rfft(x); w = np.fft.rfftfreq(len(x), 1 / SR); x = np.fft.irfft(f * (1 - 1 / (1 + (w / 75) ** 4)), len(x))
    x *= 10 ** ((LEVEL.get(who, VOICE) - loud(x)) / 20); x = np.tanh(x / .8) * .8; x[-480:] *= np.linspace(1, 0, 480); return x, len(x) / SR


def mix(master, song_at, dur, drop, back, room, lines, out):
    """lines: [(at, samples)]. The song's samples are the master's own; the last 30 ms before the bar line close it."""
    n = int(round(dur * SR)); y = np.repeat(room[:n, None], 2, 1); y = np.pad(y, ((0, n - len(y)), (0, 0)))
    for at, x in lines: i = int(at * SR); x = x[:n - i]; y[i:i + len(x)] += x[:, None]
    a, b = int(round(drop * SR)), int(round(back * SR)); s = read(master, t0=song_at, dur=(b - a) / SR + .02, ch=2)[:b - a]; s[:48] *= np.linspace(0, 1, 48)[:, None]; s[-1440:] *= np.linspace(1, 0, 1440)[:, None]; y[a:a + len(s)] += s
    p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s16le', out], input=y.astype(np.float32).tobytes(), capture_output=True)
    if p.returncode: raise RuntimeError(p.stderr[-300:]); 
    return out
