#!/usr/bin/env python3
"""Small sound effects drawn with numpy (no samples, nothing licensed), for the story formats (blox, savefile, boss).

    track(events, dur, out_wav)         events: [(name, at_seconds[, gain])] -> a 48 kHz stereo wav, or None when empty
    lay(audio, wav, out, db=-9)         the effects under a finished mix
    master(audio, out, lufs=-11)        the whole mix brought to one loudness, peaks held under -1.5 dBFS

Why (2026-12-21): the story pages were silent worlds: a piano fell on the town and nothing landed. And the finished files
sat anywhere from -8.5 to -19 LUFS, voiced ones the quietest, some with peaks over 0 dBFS (docs/brain/traps.md)."""
import os, re, subprocess

SR = 48000


def _env(n, a=0.004, d=0.3):
    import numpy as np
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / d)


def _noise(n, seed=1):
    import numpy as np
    return np.random.default_rng(seed).uniform(-1, 1, n)


def _low(x, k):
    """A one-pole low pass run through a cumulative kernel (k samples of memory)."""
    import numpy as np
    ker = np.exp(-np.arange(min(len(x), k * 6)) / k); ker /= ker.sum()
    m = len(x) + len(ker) - 1; f = 1 << (m - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, f) * np.fft.rfft(ker, f), f)[:len(x)]


def _tone(freqs, n, d=0.3, a=0.004, shape='sin'):
    import numpy as np
    t = np.arange(n) / SR; y = sum(np.sin(2 * np.pi * f * t) * g for f, g in freqs)
    if shape == 'sq': y = np.sign(y) * 0.6
    return y * _env(n, a, d)


def _glide(f0, f1, n, d=0.25, sq=False):
    import numpy as np
    t = np.arange(n) / n; f = f0 * (f1 / f0) ** t; y = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return (np.sign(y) * 0.55 if sq else y) * _env(n, 0.003, d)


def sound(name):
    """One effect as a mono float array, peak about 1."""
    import numpy as np
    s = lambda sec: int(sec * SR)
    if name == 'thud': y = _glide(130, 42, s(.5), .16) + .5 * _low(_noise(s(.5)), 24) * 4 * _env(s(.5), .002, .06)
    elif name == 'boom': y = _glide(90, 28, s(1.4), .5) + .8 * _low(_noise(s(1.4)), 60) * 6 * _env(s(1.4), .004, .35)
    elif name == 'crash': y = _noise(s(1.0)) * _env(s(1.0), .001, .16) + .7 * _glide(160, 50, s(1.0), .14) + sum(_tone([(f, .22)], s(1.0), .25) for f in (1870, 2430, 3310))
    elif name == 'whoosh':
        n = s(.55); t = np.arange(n) / n; y = _low(_noise(n), 7) * np.sin(np.pi * t) ** 2 * 3
    elif name == 'pop': y = _glide(420, 980, s(.09), .05)
    elif name == 'click': y = _noise(s(.03)) * _env(s(.03), .0005, .004)
    elif name == 'tick': y = _tone([(2100, .7), (3300, .3)], s(.06), .012)
    elif name == 'ding': y = _tone([(1318, .6), (2637, .25), (3951, .1)], s(1.1), .35)
    elif name == 'bell': y = _tone([(196, .5), (392, .3), (523, .25), (784, .15), (1175, .08)], s(2.4), .9, .003)
    elif name == 'siren':
        n = s(2.2); t = np.arange(n) / SR; y = np.sin(2 * np.pi * np.cumsum(300 + 160 * np.sin(np.pi * t / 2.2)) / SR) * np.minimum(1, np.minimum(t / .3, (2.2 - t) / .5)) * .7
    elif name == 'crack':
        y = np.zeros(s(.3))
        for k in range(4): c = _noise(s(.04), k) * _env(s(.04), .0004, .008); a = s(.05 * k); y[a:a + len(c)] += c
    elif name == 'rain': y = _low(_noise(s(2.4)), 3) * 1.6 * np.minimum(1, np.minimum(np.arange(s(2.4)) / s(.3), np.arange(s(2.4))[::-1] / s(.6)))
    elif name == 'bark':
        n = s(.16); t = np.arange(n) / SR; y = np.sin(2 * np.pi * np.cumsum(520 - 1400 * t) / SR + 3 * np.sin(2 * np.pi * 260 * t)) * _env(n, .006, .05) + .3 * _low(_noise(n), 6) * _env(n, .004, .04)
    elif name == 'wind':                                         # a clockwork key, five clicks
        y = np.zeros(s(.8))
        for k in range(5): a = s(.13 * k); c = _noise(s(.03), k) * _env(s(.03), .0005, .006) + _tone([(900 + 90 * k, .4)], s(.03), .008); y[a:a + len(c)] += c
    elif name == 'chime':
        y = np.zeros(s(1.6))
        for k, f in enumerate((523, 659, 784, 1047)): c = _tone([(f, .5), (f * 2, .15)], s(1.2), .5); a = s(.09 * k); y[a:a + len(c)] += c
    elif name == 'blip': y = _tone([(880, 1)], s(.07), .03, shape='sq')
    elif name == 'select': y = np.concatenate([_tone([(660, 1)], s(.06), .05, shape='sq'), _tone([(990, 1)], s(.14), .06, shape='sq')])
    elif name == 'hit': y = _glide(520, 90, s(.2), .07, sq=True) + .6 * _noise(s(.2)) * _env(s(.2), .001, .03)
    elif name == 'win':
        y = np.zeros(s(1.1))
        for k, f in enumerate((523, 659, 784, 1047)): c = _tone([(f, 1)], s(.4), .16, shape='sq'); a = s(.1 * k); y[a:a + len(c)] += c
    elif name == 'error': y = np.concatenate([_tone([(196, 1)], s(.14), .3, shape='sq'), np.zeros(s(.05)), _tone([(147, 1)], s(.3), .16, shape='sq')])
    elif name == 'hic':                                          # a hiccup: a gulp up, shut off hard, a little air after
        n = s(.17); t = np.arange(n) / SR; f = 250 + 620 * np.minimum(1, t / .075) ** 1.6; ph = 2 * np.pi * np.cumsum(f) / SR
        y = (np.sin(ph) + .5 * np.sin(2 * ph) + .28 * np.sin(3 * ph)) * np.minimum(1, t / .008) * (t < .085) + .16 * _low(_noise(n), 4) * (t > .1) * np.exp(-np.maximum(0, t - .1) / .02)
    elif name == 'boing':                                        # a spring let go: up, and it wobbles
        n = s(.75); t = np.arange(n) / SR; f = 130 + 330 * (1 - np.exp(-t / .12)) + 60 * np.sin(2 * np.pi * 17 * t) * np.exp(-t / .3)
        ph = 2 * np.pi * np.cumsum(f) / SR; y = (np.sin(ph) + .35 * np.sin(2.01 * ph)) * np.exp(-t / .22) * np.minimum(1, t / .004)
    elif name == 'static': y = _noise(s(.5)) * np.minimum(1, np.arange(s(.5))[::-1] / s(.15)) * .5
    elif name == 'knock':                                       # knuckles, or a spear's end, on a thick door
        y = _glide(230, 120, s(.35), .05) + .7 * _tone([(410, .5), (640, .3), (1010, .15)], s(.35), .035) + .4 * _low(_noise(s(.35)), 5) * 2 * _env(s(.35), .0005, .012)
    elif name == 'creak':
        n = s(.6); t = np.arange(n) / SR; y = np.sign(np.sin(2 * np.pi * np.cumsum(38 + 60 * (t / .6) ** 2) / SR)) * np.minimum(1, np.minimum(t / .05, (.6 - t) / .1)); y = y - _low(y, 30); y = _low(y, 5)
    elif name == 'wave':                                         # the sea coming up a beach and going back
        n = s(2.6); t = np.arange(n) / n; w = _noise(n); y = (_low(w, 5) * 1.6 * np.sin(np.pi * np.minimum(1, t / .55) ** 1.3) ** 2 + _low(w, 16) * 4 * np.exp(-((t - .34) / .16) ** 2) + .25 * w * np.exp(-((t - .5) / .2) ** 2)) * np.minimum(1, (1 - t) / .2)
    elif name == 'clang': y = sum(_tone([(f, g)], s(.9), d) for f, g, d in ((1130, .5, .30), (1710, .35, .22), (2960, .25, .15), (4410, .15, .08))) + .3 * _noise(s(.9)) * _env(s(.9), .0005, .01)
    elif name == 'cheer':                                       # a square full of people: many held vowels, each with its own pitch and start
        n = s(2.2); t = np.arange(n) / SR; r = np.random.default_rng(5); y = np.zeros(n)
        for _ in range(60):
            f = r.uniform(170, 420) * (1 + .10 * np.sin(np.pi * np.minimum(1, t / r.uniform(.5, 1.4))) + .008 * np.sin(2 * np.pi * r.uniform(4, 7) * t)); p = 2 * np.pi * np.cumsum(f) / SR + r.uniform(0, 6); v = sum(np.sin(k * p) * g for k, g in ((1, .5), (2, .7), (3, .55), (4, .3), (6, .12))); y += v * np.clip((t - r.uniform(0, .14)) / .08, 0, 1) * np.exp(-np.maximum(0, t - r.uniform(.6, 1.3)) / .35)
        y = y / 60 + .10 * _low(_noise(n), 3) * np.minimum(1, t / .1) * np.exp(-t / .8)
    else: raise KeyError('no sound called %r' % name)
    p = float(np.abs(y).max()) or 1.0
    return y / p


NAMES = ('thud', 'boom', 'crash', 'whoosh', 'pop', 'click', 'tick', 'ding', 'bell', 'siren', 'crack', 'rain', 'bark', 'wind', 'chime', 'blip', 'select', 'hit', 'win', 'error', 'static', 'hic', 'boing', 'knock', 'creak', 'clang', 'cheer', 'wave')


def track(events, dur, out_wav):
    """The effects laid on one silent track of `dur` seconds."""
    if not events: return None
    import numpy as np, wave
    y = np.zeros(int(dur * SR) + 1)
    for ev in events:
        name, at, gain = ev[0], max(0.0, float(ev[1])), float(ev[2]) if len(ev) > 2 else 1.0
        c = sound(name) * gain; a = int(at * SR); b = min(len(y), a + len(c))
        if b > a: y[a:b] += c[:b - a]
    y = np.tanh(y * .9)
    pcm = (np.clip(np.repeat(y[:, None], 2, 1), -1, 1) * 32000).astype('<i2')
    with wave.open(out_wav, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    return out_wav


def lay(audio, wav, out, db=-9.0):
    """The effects track mixed under a finished audio file. No track = the file as it was."""
    if not wav: return audio
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', audio, '-i', wav, '-filter_complex',
                        '[0:a]aresample=48000,aformat=channel_layouts=stereo[a];[1:a]volume=%.1fdB[b];[a][b]amix=inputs=2:normalize=0:duration=first[o]' % db,
                        '-map', '[o]', '-c:a', 'pcm_s16le' if out.endswith('.wav') else 'aac', '-ar', '48000', out], capture_output=True, text=True)
    return out if r.returncode == 0 and os.path.exists(out) else audio


def loudness(path, af=''):
    r = subprocess.run(['ffmpeg', '-nostats', '-i', path, '-vn', '-af', (af + ',' if af else '') + 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    v = [float(x) for x in re.findall(r'^\s*I:\s*(-?[\d.]+) LUFS', r, re.M)]
    return v[-1] if v and v[-1] > -60 else None


def master(audio, out, lufs=-11.0, ceiling=0.79):
    """`audio` at `lufs`, measured and corrected once (a limiter eats some of a big gain), peaks under -2 dBFS before AAC (4x
    oversampled, so they stay under 0 after it). Returns `out`, or `audio` untouched when ffmpeg can't."""
    gain, best = 0.0, None
    lim = 'aresample=192000,volume=%.2fdB,alimiter=limit=%.2f:attack=4:release=80:level=disabled,aresample=48000'
    now = loudness(audio)
    if now is None: return audio
    gain = lufs - now
    for _ in range(3):
        got = loudness(audio, lim % (gain, ceiling))
        if got is None or abs(got - lufs) < 0.4: break
        gain += max(-6.0, min(6.0, lufs - got))
        if gain > 24: gain = 24.0; break
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', audio, '-vn', '-af', lim % (gain, ceiling), '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', out], capture_output=True, text=True)
    return out if r.returncode == 0 and os.path.exists(out) else audio
