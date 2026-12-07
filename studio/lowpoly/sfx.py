"""Sound design for @what.if.town, synthesised here (numpy only, no samples to license): a whoosh on every cut, a pop
when a label lands or a copy pops in, a thud when something lands, a splash when the water rises, a stretch when
something grows. Mixed under the song, which ducks ~5 dB around each sound so the sounds read without hiding it.

    mix(song_audio, events, fps, out_audio)   # events: town.py's events.json plus the labels' frames

Every sound is made from a seeded generator, so a video's sound is the same each time it is rendered.
"""
import os, subprocess, tempfile
import numpy as np
import soundfile as sf

SR = 48000


def _t(dur): return np.arange(int(dur * SR)) / SR


def _env(n, attack, decay):
    """Attack (s) then an exponential decay (s, time constant)."""
    t = np.arange(n) / SR; a = np.clip(t / max(attack, 1e-4), 0, 1)
    return a * np.exp(-np.maximum(t - attack, 0) / decay)


def _band(x, lo, hi):
    """Band-pass by FFT mask (soft edges)."""
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = 1 / (1 + (lo / np.maximum(f, 1)) ** 4) / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x))


def _sweep(f0, f1, dur, shape=1.0):
    t = _t(dur); u = (t / dur) ** shape; f = f0 * (f1 / f0) ** u
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def _norm(x, peak=1.0):
    m = np.abs(x).max() or 1.0
    return x / m * peak


def whoosh(r, dur=0.38):
    """Noise through a band that sweeps up and back, swelling to a peak at 70 % of its length (the cut)."""
    n = int(dur * SR); x = r.normal(0, 1, n); out = np.zeros(n)
    peak = 0.7; k = 8
    for j in range(k):                                  # overlapping bands, each loudest at its moment of the sweep
        u = j / (k - 1); c = 300 * (12 ** (u if u < peak else 1 - (u - peak) / (1 - peak) * 0.6))
        w = np.exp(-0.5 * ((np.arange(n) / n - u) / 0.12) ** 2)
        out += _band(x, c * 0.6, c * 1.8) * w
    t = np.arange(n) / n
    env = np.where(t < peak, (t / peak) ** 2.2, np.exp(-(t - peak) / 0.08))
    return _norm(out * env, 1.0)


def pop(r, pitch=1.0, dur=0.09):
    """A mouth-pop: a sine falling fast in pitch, a click on top."""
    f0 = 900 * pitch * r.uniform(0.92, 1.08)
    s = _sweep(f0, f0 * 0.35, dur, 0.5) * _env(int(dur * SR), 0.002, 0.025)
    click = r.normal(0, 1, len(s)) * _env(len(s), 0.0005, 0.003) * 0.3
    return _norm(s + click, 1.0)


def thud(r, weight=1.0, dur=0.32):
    """Something heavy landing: a low sine dropping in pitch and a short dull knock of noise."""
    f0 = (75 - 20 * weight) * r.uniform(0.9, 1.1)
    body = _sweep(f0 * 1.6, f0, dur, 0.3) * _env(int(dur * SR), 0.003, 0.09 + 0.05 * weight)
    knock = _band(r.normal(0, 1, len(body)), 120, 1400) * _env(len(body), 0.001, 0.02) * 0.5
    return _norm(body + knock, 1.0)


def splash(r, dur=0.7):
    """Water: a plunk and a fizz of bubbles (band noise, amplitude flickering)."""
    n = int(dur * SR)
    plunk = _sweep(380, 140, 0.18, 0.4) * _env(int(0.18 * SR), 0.002, 0.05)
    fizz = _band(r.normal(0, 1, n), 1500, 7000) * _env(n, 0.01, 0.22)
    flick = np.repeat(r.uniform(0.3, 1.0, n // 480 + 1), 480)[:n]
    out = fizz * flick * 0.6; out[:len(plunk)] += plunk
    return _norm(out, 1.0)


def stretch(r, dur=0.42):
    """Growing: a rubbery rising tone with a wobble."""
    t = _t(dur); f = 140 * (5 ** (t / dur) ** 0.7) * (1 + 0.04 * np.sin(2 * np.pi * 18 * t))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.3 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return _norm(s * _env(len(t), 0.02, 0.18), 1.0)


def poof(r, dur=0.5):
    """Snow: a soft low-passed breath."""
    n = int(dur * SR)
    return _norm(_band(r.normal(0, 1, n), 80, 900) * _env(n, 0.03, 0.15), 1.0)


def lift(r, dur=0.6):
    """Gravity off: an airy rise."""
    w = whoosh(r, dur)[::-1].copy(); t = _t(dur)
    return _norm(w + 0.25 * np.sin(2 * np.pi * np.cumsum(300 * 3 ** (t / dur)) / SR) * _env(len(t), 0.3, 0.2), 1.0)


def clink(r, dur=0.35):
    """A coin landing: a few bright inharmonic partials (a struck metal disc) ringing out fast."""
    t = _t(dur); f0 = r.uniform(2300, 3100); out = np.zeros(len(t))
    for ratio, amp, dec in ((1.0, 1.0, 0.09), (1.47, 0.6, 0.07), (2.09, 0.45, 0.05), (2.76, 0.3, 0.035)):
        out += amp * np.sin(2 * np.pi * f0 * ratio * t + r.uniform(0, 6)) * np.exp(-t / dec)
    out += r.normal(0, 1, len(t)) * _env(len(t), 0.0005, 0.004) * 0.4
    return _norm(out, 1.0)


def register(r, dur=0.7):
    """Money in: a cash-register "cha-ching": a short noisy "cha" and a bell's two notes."""
    n = int(dur * SR); out = np.zeros(n); t = _t(dur)
    cha = _band(r.normal(0, 1, int(0.09 * SR)), 2000, 9000) * _env(int(0.09 * SR), 0.002, 0.03)
    out[:len(cha)] += cha * 0.7
    for at, f in ((0.10, 2093.0), (0.10, 2637.0)):
        i = int(at * SR); tt = t[:n - i]
        out[i:] += (np.sin(2 * np.pi * f * tt) + 0.3 * np.sin(2 * np.pi * f * 2.01 * tt)) * np.exp(-tt / 0.22) * 0.5
    return _norm(out, 1.0)


def scratch(r, dur=0.32):
    """A record scratch (the song stops): a band of noise whose pitch is dragged down and back, twice."""
    n = int(dur * SR); t = np.arange(n) / SR; u = t / dur
    speed = np.abs(np.sin(np.pi * 2 * u)) ** 0.7 * (1 - 0.5 * u)                  # the hand moving the record
    ph = np.cumsum(220 + 1400 * speed) / SR
    tone = np.sign(np.sin(2 * np.pi * ph)) * 0.35 + np.sin(2 * np.pi * ph * 1.5) * 0.3
    hiss = _band(r.normal(0, 1, n), 700, 5000) * (0.3 + speed)
    return _norm((tone + hiss) * _env(n, 0.004, 0.12) * (0.4 + speed), 1.0)


def deflate(r, dur=0.75):
    """The flip: a slide whistle falling, the sound of a balloon let go (things shrink away)."""
    t = _t(dur); f = 1300 * (0.18 ** (t / dur) ** 0.8) * (1 + 0.03 * np.sin(2 * np.pi * 7 * t))
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.15 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return _norm(s * _env(len(t), 0.02, 0.4) * np.clip((dur - t) / 0.08, 0, 1), 1.0)


STEP_SOUND = {'grow': (stretch, 0.55), 'flood': (splash, 0.6), 'snow': (poof, 0.5), 'float': (lift, 0.5), 'counter': (register, 0.5)}
LIGHT_HITS = {'coin': clink, 'cash': None, 'vinyl': None, 'phone': None, 'headphones': None, 'box': None}   # None: a light pop


def thin(frames, gap):
    """Frames at least `gap` apart (the first of each cluster), with how many each stands for."""
    out = []
    for f in sorted(frames):
        if out and f - out[-1][0] < gap: out[-1][1] += 1
        else: out.append([f, 1])
    return out


def track(events, fps, n, seed=0):
    """The effects alone: (n samples, 2) float, and a 0..1 envelope of where they sound (for the ducking)."""
    r = np.random.default_rng(seed)
    out = np.zeros(n)
    def put(x, at_sec, gain, align=0.0):
        i = int((at_sec - align) * SR)
        if i >= n or i + len(x) <= 0: return
        a = max(0, -i); b = min(len(x), n - i)
        out[i + a:i + b] += x[a:b] * gain
    for c in events.get('cuts', []):                  # whoosh peaking on the cut
        w = whoosh(r); put(w, c / fps, 0.38, align=0.7 * len(w) / SR)
    for f in events.get('labels', []):                # a label landing
        put(pop(r, 1.0), f / fps + 0.01, 0.42)
    snd = STEP_SOUND.get(events.get('rule'))
    if snd:
        for f in events.get('steps', []): put(snd[0](r), f / fps, snd[1])
    hits = thin(events.get('hits', []), 3); kind = events.get('hit_kind')
    for f, k in hits:
        g = min(0.75, 0.42 + 0.06 * k) / (1 + 0.15 * max(0, len(hits) - 20) ** 0.5)
        if kind in LIGHT_HITS: put(LIGHT_HITS[kind](r) if LIGHT_HITS[kind] else pop(r, r.uniform(0.45, 0.7), 0.08), f / fps, g * 0.55)
        else: put(thud(r, 1.0 if k > 1 else 0.6), f / fps, g)
    pops = thin(events.get('pops', []), 2)
    dense = len(pops) / max(1.0, n / SR)
    for f, k in pops:
        put(pop(r, r.uniform(1.1, 1.6), 0.06), f / fps, 0.26 / (1 + 0.04 * dense))
    if events.get('payoff') is not None:              # the payoff: a low boom under the label's pop (and a deflating whistle
        put(thud(r, 1.4, 0.6), events['payoff'] / fps, 0.6)          # when things shrink away)
        if events.get('flip') in ('shrink', 'gone'): put(deflate(r), events['payoff'] / fps + 0.05, 0.45)
    if events.get('hush'):                           # the record scratch that stops the song before the payoff
        put(scratch(r), events['hush'][0], 0.55)
    env = np.abs(out); k = int(0.08 * SR)
    env = np.convolve(env, np.ones(k) / k, mode='same'); env = np.clip(env / (env.max() or 1) * 2.5, 0, 1)
    return np.stack([out, out], 1), env


def limit(x, ceiling=0.85, block=240):
    """A look-ahead peak limiter: per 5 ms block the gain that keeps the block's peak under the ceiling, held over the
    neighbouring blocks (attack before the peak) and released over ~60 ms, applied smoothly. Leaves room for AAC."""
    n = len(x); nb = -(-n // block)
    pad = np.zeros((nb * block, x.shape[1]), x.dtype); pad[:n] = x
    pk = np.abs(pad).reshape(nb, block, -1).max(axis=(1, 2))
    g = np.minimum(1.0, ceiling / np.maximum(pk, 1e-9))
    g = np.minimum.reduce([np.roll(g, k) for k in (-1, 0, 1)])           # hold: the block before and after too
    for k in range(1, nb):                                               # release: back towards 1 over ~12 blocks
        g[k] = min(g[k], g[k - 1] + (1 - g[k - 1]) * 0.08)
    gs = np.interp(np.arange(nb * block), np.arange(nb) * block + block / 2, g)[:n]
    y = x * gs[:, None]
    return np.clip(y, -ceiling, ceiling)


def voice_mask(n, voice, up=0.08, down=0.3):
    """0..1 over the samples: 1 while the narrator speaks ((start, end) seconds), ramping in and out."""
    m = np.zeros(n, np.float32); t = np.arange(n) / SR
    for a, b in voice or []:
        m = np.maximum(m, np.clip(np.minimum((t - (a - up)) / up, ((b + down) - t) / down), 0, 1))
    return m


def hush_gain(n, hush, floor_db=-32.0, down=0.03, up=0.012):
    """0..1 gain over the samples: 1, except inside hush (start, end seconds) where the bed falls to floor_db."""
    g = np.ones(n, np.float32)
    if not hush: return g
    a, b = hush; t = np.arange(n) / SR; lo = 10 ** (floor_db / 20)
    inside = np.clip(np.minimum((t - a) / down, (b - t) / up), 0, 1)
    return (1 - (1 - lo) * inside).astype(np.float32)


def mix(song, events, fps, out, seed=0, duck_db=-5.0, voice=(), voice_db=-8.0, hush=None):
    """song (any audio ffmpeg reads; with the narration already in it) + the effects -> out (.m4a, AAC 192k). While the
    narrator speaks (voice: (start, end) seconds) the effects drop voice_db and stop ducking the bed, so the words win.
    hush (start, end seconds): the song and voice drop out there (a record scratch at its start), back on the payoff."""
    tmp = tempfile.mkdtemp(prefix='sfx-')
    try:
        wav = os.path.join(tmp, 'song.wav')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', song, '-ar', str(SR), '-ac', '2', wav], check=True)
        y, _sr = sf.read(wav, dtype='float32')
        fx, env = track(dict(events, hush=hush), fps, len(y), seed)
        g = 10 ** (duck_db / 20); vm = voice_mask(len(y), voice)
        env = env * (1 - vm); fxg = 1.6 * (1 - (1 - 10 ** (voice_db / 20)) * vm)
        mixd = y * ((1 - (1 - g) * env) * hush_gain(len(y), hush))[:, None] + fx * fxg[:, None]
        mixd = limit(mixd)
        sf.write(os.path.join(tmp, 'mix.wav'), mixd.astype(np.float32), SR)
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', os.path.join(tmp, 'mix.wav'), '-c:a', 'aac', '-b:a', '192k', out], check=True)
    finally:
        import shutil; shutil.rmtree(tmp, ignore_errors=True)
