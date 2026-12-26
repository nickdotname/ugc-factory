#!/usr/bin/env python3
"""tiny.code.loops `graph` (2026-12-26): one of our songs rebuilt from equations, a part at a time, then all of it at once, then the record.

    python studio/graph_video.py SONG_DIR SEED OUT.mp4 [--frames 0,40,90] [--wav]

Every part you hear before the drop is computed from the line under the graph and nothing else: the notes are the song's own
(its Ableton project, project_hits.json), the voice is the singer's pitch and overtones measured from the vocal stem and played back
as 40 sine waves. On the drop the real recording takes over at the same bar, so the ear can check the maths.
Reference: instagram.com/reel/DhW4mZLBgu7 (graph.beats, 53 K likes in a day: a famous song, one equation a part, n/6 counter,
glowing dot on a graph, a gap, then everything). Ours is our own song, keeps the vocals, and prints the words on the voice's curve.
Only numpy, Pillow and ffmpeg."""
import json, math, os, random, subprocess, sys
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE); sys.path.insert(0, HERE)
import knobs as K

W, H, FPS, SR = 1080, 1920, 30, 44100
TAU = math.tau
# at: the beat (of the project) the drop lands on; tracks: which project tracks hold the notes; the words of the hook start there
SONGS = {'hair-of-the-dog': dict(at=144, flute='19-Flute Mellow', bass='31-Operator', kick='Kick 2', kick_i=1, kit='Drum Machine Selector Kit', hats='DrumSynth Rattle', first='flute')}
COL = dict(flute=(64, 224, 208), bass=(255, 158, 61), kick=(255, 84, 112), hats=(190, 242, 80), voice=(186, 140, 255))
NAME = dict(flute='flute', bass='bass', kick='kick', hats='hi-hats', voice='the voice')
ORDER = ['flute', 'bass', 'kick', 'hats', 'voice']
BG = (10, 11, 15)
VB = -8                             # the voice alone sings the two bars before the drop, so the song's name is not heard before the reveal
HOOK = 'representing music with math'                      # Dylan, 2026-12-26: about the idea, never the song; the name comes at the drop, as it is sung


# ---- sound ---------------------------------------------------------------------------------------------------------------
def load(path, t0, dur):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', '%.4f' % t0, '-t', '%.4f' % dur, '-i', path, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True)
    a = np.frombuffer(r.stdout, np.float32).reshape(-1, 2).copy(); n = int(round(dur * SR)); return np.vstack([a, np.zeros((max(0, n - len(a)), 2), np.float32)])[:n]


hz = lambda n: 440 * 2 ** ((n - 69) / 12)


def pitch_track(x, hop=220, lo=70, hi=420):
    """YIN on a mono signal: (f0 a frame, 0 where there is none)."""
    k = np.hanning(33); x = np.convolve(x, k / k.sum(), 'same')[::4]; sr = SR / 4; hp = hop / 4; win = 384; n = int(len(x) / hp); out = np.zeros(n); a, b = int(sr / hi), int(sr / lo); pad = np.concatenate([np.zeros(win), x, np.zeros(2 * win + b)]); rms = np.zeros(n)
    for i in range(n):
        s = int(i * hp) + win - (win + b) // 2; f = pad[s:s + win + b]; w = f[:win]; rms[i] = np.sqrt((f ** 2).mean()); e = np.concatenate([[0], np.cumsum(f ** 2)])
        c = np.correlate(f, w, 'valid')[:b + 1]; d = e[win] + (e[win:win + b + 1] - e[:b + 1])[:len(c)] - 2 * c; d[0] = 0; m = np.concatenate([[1], d[1:] * np.arange(1, len(d)) / (np.cumsum(d[1:]) + 1e-9)])
        z = np.nonzero(m[a:b] < .30)[0]; k = a + z[0] if len(z) else a + int(np.argmin(m[a:b]))
        while k + 1 < b and m[k + 1] < m[k]: k += 1
        if m[k] > .5: continue
        q0, q1, q2 = m[k - 1], m[k], m[min(k + 1, len(m) - 1)]; out[i] = sr / (k + np.clip(.5 * (q0 - q2) / (q0 - 2 * q1 + q2 + 1e-9), -1, 1))
    out[rms < .06 * np.percentile(rms, 95)] = 0; v = out[out > 0]; mid = np.median(v) if len(v) else 150
    for r in (2, .5): out[(out > 0) & (out * r > mid / 1.45) & (out * r < mid * 1.45) & ((out > mid * 1.6) | (out < mid / 1.6))] *= r          # octave slips
    g = out.copy()
    for i in range(3, n - 3):
        v = out[i - 3:i + 4]; v = v[v > 0]; g[i] = np.median(v) if len(v) >= 3 else 0
    return g


def fill(f):
    """The pitch between voiced stretches slides from one to the next, so the curve is one line."""
    i = np.nonzero(f)[0]; return np.interp(np.arange(len(f)), i, f[i]) if len(i) else f + 150


def sines(x, f0, hop=220, N=40):
    """The voice as N sine waves: overtone h of the measured pitch, as loud as that overtone is in the recording."""
    n = len(x); fr = len(f0); win = np.hanning(1764); f = np.interp(np.arange(n), np.arange(fr) * hop, f0); ph = TAU * np.cumsum(f) / SR; y = np.zeros(n); pad = np.concatenate([np.zeros(882), x, np.zeros(1764)])
    A = np.zeros((fr, N))
    for i in range(fr):
        s = np.abs(np.fft.rfft(pad[i * hop:i * hop + 1764] * win, 4096)) / win.sum() * 2
        for h in range(1, N + 1):
            c = h * f0[i] * 4096 / SR
            if h * f0[i] < 11000: A[i, h - 1] = s[max(0, int(c - 4)):int(c + 5)].max()
    for h in range(1, N + 1): y += np.interp(np.arange(n), np.arange(fr) * hop, A[:, h - 1]) * np.sin(h * ph)
    return y


frac = lambda x: x - np.floor(x)


class Song:
    """The parts in beats from `at`, and each computed from its line."""
    def __init__(self, d, cfg):
        self.dir, self.cfg = d, cfg; p = json.load(open(os.path.join(d, 'project_hits.json'))); self.T = 60 / p['tempo'] * p['scale']; self.at = cfg['at']; self.t0 = self.at * self.T + p['offset_sec']; tr = p['tracks']
        def notes(name, i=0): t = [x for x in tr if x['name'] == name][i]; return [(x[0] - self.at, x[1]) for x in (t.get('notes') or t.get('hits'))]
        self.n = dict(flute=notes(cfg['flute']), bass=[x for x in notes(cfg['bass']) if x[1] >= 36], kick=notes(cfg['kick'], cfg['kick_i']), hats=[x for x in notes(cfg['hats']) if x[1] > .2]); self.snare = [x for x in notes(cfg['kit']) if x[1] > .9]
        self.song = json.load(open(os.path.join(d, 'song.json'))); L = json.load(open(os.path.join(d, 'lines.json'))); self.words = [(w[0], w[1], min(w[1] + .6, (ws + [[0, e]])[i + 1][1])) for e, ws in L for i, w in enumerate(ws)]

    def part(self, k, b0, b1):
        """The part's samples for beats b0..b1 (mono)."""
        n = int(round((b1 - b0) * self.T * SR)); y = np.zeros(n + SR)
        if k == 'voice':
            x, f = self.voice(b0, b1); return sines(x, f)[:n] * 1.0
        for j, (b, v) in enumerate(self.n[k]):
            if not b0 - 1e-3 <= b < b1 - 1e-3: continue
            s = max(0, int(round((b - b0) * self.T * SR))); nx = [c for c, _ in self.n[k][j + 1:] if c > b + 1e-3][:1]; gap = ((nx[0] - b) if nx else 1.5) * self.T
            m = min(len(y) - s, int(SR * (gap + .03 if k == 'bass' else .9 if k == 'flute' else .5))); t = np.arange(m) / SR; end = np.minimum(1, (m - np.arange(m)) / 600)
            if k == 'flute': th = TAU * hz(v) * t + .12 * np.sin(TAU * 5.5 * t); w = np.exp(-3.2 * t) * (np.sin(th) + .35 * np.sin(2 * th) + .12 * np.sin(3 * th)) * .34
            elif k == 'bass': w = np.tanh(5 * np.sin(TAU * hz(v) * t)) * np.exp(-1.6 * t) * .5
            elif k == 'kick': w = np.sin(TAU * (50 * t + 9 * (1 - np.exp(-34 * t)))) * np.exp(-7 * t) * .95
            else: q = np.floor(t * SR); w = (2 * frac(43758.5453 * np.sin(12.9898 * (q % 9973 + j))) - 1) * np.exp(-70 * t) * .34 * v; w = w - np.concatenate([[0], w[:-1]]) * .85
            y[s:s + m] += w * end * np.minimum(1, t * 900)
        if k == 'hats':
            for j, (b, v) in enumerate(self.snare):
                if b0 - 1e-3 <= b < b1 - 1e-3: s = max(0, int(round((b - b0) * self.T * SR))); m = min(len(y) - s, SR // 3); t = np.arange(m) / SR; q = np.floor(t * SR); y[s:s + m] += (2 * frac(43758.5453 * np.sin(12.9898 * (q % 9973 + 3 * j + 1))) - 1) * np.exp(-17 * t) * .42
        return y[:n]

    def voice(self, b0, b1):
        x = load(os.path.join(self.dir, 'stems', 'Vocals.ogg'), self.t0 + b0 * self.T, (b1 - b0) * self.T).mean(1).astype(np.float64); return x, fill(pitch_track(x))


# ---- formulas ------------------------------------------------------------------------------------------------------------
_F = {}
def font(kind, size):
    k = (kind, size)
    if k not in _F: _F[k] = ImageFont.truetype(os.path.join(REPO, 'fonts', {'r': 'lmroman10-regular.otf', 'i': 'lmroman10-italic.otf', 'b': 'lmroman10-bold.otf', 'm': 'lmmono10-regular.otf', 's': 'Inter-Bold.otf', 'g': 'LiberationSerif-Italic.ttf'}[kind]), size)
    return _F[k]


GREEK = set('πτθφΣ∫')
def layout(e, size, x=0, y=0, out=None):
    """A formula from nested parts -> [(x, y, kind, size, text) | (x0, y, x1, 'bar')], its width. y is the baseline.
    str: letters italic, the rest roman; ('^', e), ('_', e): raised, lowered; ('/', a, b): a fraction; ('S', lo, hi): a sum."""
    out = [] if out is None else out
    if isinstance(e, (list,)):
        for p in e: x = layout(p, size, x, y, out)[1]
        return out, x
    if isinstance(e, str):
        run = ''; kind = None
        def flush(x):
            if run: out.append((x, y, kind, size, run)); return x + font(kind, size).getlength(run)
            return x
        i = 0
        while i < len(e):
            if e[i] == '\\':                                              # \name: an upright word
                j = i + 1
                while j < len(e) and e[j].isalpha(): j += 1
                x = flush(x); run = ''; kind = 'r'; run = e[i + 1:j]; x = flush(x); run = ''; i = j; continue
            c = e[i]; k = 'g' if c in GREEK else 'i' if c.isalpha() else 'r'
            if k != kind: x = flush(x); run = ''; kind = k
            run += c; i += 1
        x = flush(x); return out, x + size * .02
    op = e[0]
    if op == '^': return out, layout(e[1], int(size * .66), x + size * .03, y - size * .38, out)[1] + size * .05
    if op == '_': return out, layout(e[1], int(size * .62), x + size * .01, y + size * .16, out)[1] + size * .05
    if op == '/':
        s = int(size * .74); wa, wb = layout(e[1], s)[1], layout(e[2], s)[1]; w = max(wa, wb) + size * .16; layout(e[1], s, x + (w - wa) / 2, y - size * .44, out); layout(e[2], s, x + (w - wb) / 2, y + size * .36, out); out.append((x + size * .03, y - size * .27, x + w - size * .03, 'bar')); return out, x + w + size * .06
    if op == 'S':
        s = int(size * .52); big = int(size * 1.5); w = font('g', big).getlength('Σ'); a, b = layout(e[2], s)[1], layout(e[1], s)[1]; m = max(w, a, b); out.append((x + (m - w) / 2, y + size * .22, 'g', big, 'Σ')); layout(e[2], s, x + (m - a) / 2, y - size * .98, out); layout(e[1], s, x + (m - b) / 2, y + size * .72, out); return out, x + m + size * .12
    raise ValueError(op)


def draw_formula(d, e, size, x, y, col, k=1.0, align='l'):
    """k: how much of it is written yet (left to right)."""
    items, w = layout(e, size); x0 = x - (w / 2 if align == 'c' else 0); lim = w * k + 1
    for it in items:
        if it[-1] == 'bar':
            if it[0] < lim: d.line([(x0 + it[0], y + it[1]), (x0 + min(it[2], lim), y + it[1])], fill=col, width=max(2, size // 18))
        elif it[0] < lim:
            tx = it[4]; f = font(it[2], it[3])
            if k < 1:
                while tx and it[0] + f.getlength(tx) > lim: tx = tx[:-1]
            if tx: d.text((x0 + it[0], y + it[1]), tx, font=f, fill=col, anchor='ls')
    return w


EQ = dict(
    flute=[['y = e', ('^', '−3.2t'), '(\\sin θ + .35 \\sin 2θ + .12 \\sin 3θ)'], ['θ = 2π · 440 · 2', ('^', ['(n−69) / 12']), 't + .12 \\sin 11πt']],
    bass=[['y = \\tanh(5 \\sin 2πft) · e', ('^', '−1.6t')], ['f = 440 · 2', ('^', ['(n−69) / 12'])]],
    kick=[['y = \\sin 2π(50t + 9 − 9e', ('^', '−34t'), ') · e', ('^', '−7t')], ['f = 50 + 306 e', ('^', '−34t'), ' \\Hz']],
    hats=[['y = \\noise(k) · e', ('^', '−70t')], ['\\noise(k) = \\frac(43758.5453 · \\sin 12.9898k)']],
    voice=[['y = ', ('S', 'h = 1', '40'), ' a', ('_', 'h'), '(t) \\sin(2πh ∫ f \\dt)'], ['f(t) = \\the \\singer’s \\pitch']])
NAME_X = 90


# ---- picture -------------------------------------------------------------------------------------------------------------
class Film:
    def __init__(self, song, seed):
        self.s = song; T = song.T; self.bar = 4 * T; r = random.Random(seed); cfg = song.cfg
        self.order = [cfg['first']] + [k for k in ORDER if k != cfg['first']]; self.seg = 8 * T                                    # two bars each
        self.t_all = self.seg * len(self.order); self.t_gap = self.t_all + 7 * T; self.t_drop = self.t_all + 8 * T; self.dur = self.t_drop + 18 * T; self.n = int(self.dur * FPS)
        self.audio = self.sound(); self.curves()

    def sound(self):
        s, T = self.s, self.s.T; n = int(self.dur * SR) + SR; y = np.zeros((n, 2)); self.solo = {}
        def put(x, t, g=1.0): i = int(round(t * SR)); m = min(len(x), n - i); y[i:i + m] += (x[:m] if x.ndim == 2 else x[:m, None]) * g
        fade = lambda x: x * np.minimum(1, np.minimum(np.arange(len(x)), len(x) - np.arange(len(x))) / 250)
        rms = lambda x: np.sqrt((x ** 2).mean()) + 1e-9; v = s.part('voice', VB, VB + 8); vg = .16 / rms(v)
        for i, k in enumerate(self.order): x = v * vg if k == 'voice' else s.part(k, 0, 8); self.solo[k] = x; put(fade(x) * {'flute': 1.15, 'bass': 1.15, 'kick': 1.0, 'hats': 1.0, 'voice': 1.15}[k], i * self.seg)
        mix = sum(s.part(k, -8, -1) * g for k, g in dict(flute=.55, bass=.75, kick=.85, hats=.6).items()); m = int(7 * T * SR); vv = s.part('voice', -8, -1)[:m] * vg * .75; put(fade(np.tanh(mix[:m] + vv)), self.t_all)
        real = load(next(os.path.join(s.dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(s.dir, 'master' + e))), s.t0 - .012, self.dur - self.t_drop + .012); e = np.ones(len(real)); q = int(.35 * SR); e[-q:] = np.linspace(1, 0, q) ** 1.5; e[:200] = np.linspace(0, 1, 200); put(real * e[:, None], self.t_drop - .012)
        pre = y[:int(self.t_drop * SR)]; pre *= rms(real) * .92 / rms(pre[int(self.t_all * SR):int(self.t_gap * SR)]); return np.tanh(y[:int(self.dur * SR)] * .98)

    def curves(self):
        """Each part's line, sampled 64 a beat from -8 to 18 beats: y in 0..1 of the graph."""
        s, T = self.s, self.s.T; b = np.arange(-8, 18.6, 1 / 64); self.b = b; self.y = {}
        def held(notes, lo, hi, glide=.05):
            y = np.zeros(len(b)); ev = sorted(notes); bs = np.array([x[0] for x in ev]); vs = np.array([x[1] for x in ev]); i = np.clip(np.searchsorted(bs, b + 1e-6) - 1, 0, len(ev) - 1); pv = vs[np.maximum(0, i - 1)]; u = np.clip((b - bs[i]) / .16, 0, 1); u = u * u * (3 - 2 * u); y = pv + (vs[i] - pv) * u; return (y - lo) / (hi - lo)
        fl = s.n['flute']; ps = [v for _, v in fl]; self.y['flute'] = held(fl, min(ps) - 2, max(ps) + 1)
        bs = s.n['bass']; ps = [v for _, v in bs]; self.y['bass'] = held(bs, min(ps) - 2, max(ps) + 2) + .02 * np.sin(b * TAU * 4)
        def since(notes): t = np.array([x[0] for x in notes]); i = np.searchsorted(t, b + 1e-6) - 1; return np.where(i >= 0, b - t[np.maximum(i, 0)], 99) * T, np.array([x[1] for x in notes])[np.maximum(i, 0)]
        d, _ = since(s.n['kick']); self.y['kick'] = .08 + .86 * np.exp(-9 * d)
        d, v = since(s.n['hats']); q, _ = since(s.snare); self.y['hats'] = .5 + .42 * np.maximum(np.exp(-26 * d) * (.3 + .6 * v), np.exp(-11 * q)) * np.where(np.arange(len(b)) % 2, 1, -1)
        x, f = s.voice(-8, 18.6); lg = 12 * np.log2(np.maximum(60, f) / 440) + 69; k = np.hanning(9); k /= k.sum(); lg = np.convolve(np.pad(lg, 4, 'edge'), k, 'valid'); lo, hi = np.percentile(lg, 2) - 1.5, np.percentile(lg, 98) + 1.5; self.y['voice'] = np.clip((np.interp((b + 8) * T, np.arange(len(lg)) * 220 / SR, lg) - lo) / (hi - lo), .02, .98)
        self.words = [((w[1] - s.t0) / T, (w[2] - s.t0) / T, w[0].strip(',.?!').lower()) for w in s.words if -8 * T < w[1] - s.t0 < 18 * T]
        e = np.abs(self.audio).mean(1); h = SR // FPS; self.loud = np.array([e[i * h:(i + 1) * h].max(initial=0) for i in range(self.n + 1)]); self.loud /= self.loud.max()

    def grid(self, d, bx, sc, x0, y0, x1, y1, k=1.0):
        """Graph paper: bx = the beat at the left edge, sc = px a beat."""
        a = math.floor(bx * 4)
        for j in range(a, a + int((x1 - x0) / sc * 4) + 3):
            x = x0 + (j / 4 - bx) * sc
            if x0 - 1 <= x <= x1: c = (62, 66, 80) if j % 16 == 0 else (38, 41, 52) if j % 4 == 0 else (22, 24, 31); d.line([(x, y0), (x, y1)], fill=c, width=2 if j % 4 == 0 else 1)
        for j in range(17): y = y1 - (y1 - y0) * j / 16; d.line([(x0, y), (x1, y)], fill=(38, 41, 52) if j % 4 == 0 else (22, 24, 31), width=2 if j % 4 == 0 else 1)

    def line(self, k, bx, sc, x0, y0, x1, y1, upto):
        i = (self.b >= bx - .1) & (self.b <= min(upto, bx + (x1 - x0) / sc + .1)); return [(x0 + (b - bx) * sc, y1 - (y1 - y0) * v) for b, v in zip(self.b[i], self.y[k][i])]

    def frame(self, f):
        t = f / FPS; T = self.s.T; im = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(im); gl = Image.new('RGB', (W // 4, H // 4)); g = ImageDraw.Draw(gl)
        def stroke(p, c, w, glow=1.0):
            if len(p) > 1: d.line(p, fill=c, width=w, joint='curve'); g.line([(x / 4, y / 4) for x, y in p], fill=tuple(int(v * glow) for v in c), width=max(1, int(w * .8)), joint='curve')
        def dot(x, y, c, r): d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255)); g.ellipse([x / 4 - r * .75, y / 4 - r * .75, x / 4 + r * .75, y / 4 + r * .75], fill=c)
        X0, X1 = 0, W; i = int(t / self.seg + 1e-6); ease = lambda u: (lambda v: v * v * (3 - 2 * v))(max(0., min(1., u)))
        if t < self.t_all:
            k = self.order[i]; u = t - i * self.seg; c = COL[k]; vb = VB if k == 'voice' else 0; bt = u / T + vb; bl = u / T; Y0, Y1 = 450, 1130; sc = 210 + 20 * ease(bl); bx = bt - 3.1; self.grid(d, bx, sc, X0, Y0, X1, Y1)
            ax = X0 + (vb - bx) * sc
            if ax > -4: d.line([(ax, Y0 - 30), (ax, Y1 + 30)], fill=(235, 238, 245), width=4)
            d.line([(max(0, ax - 700), Y1), (W, Y1)], fill=(235, 238, 245), width=4)
            for m in range(0, 9):
                x = X0 + (m + vb - bx) * sc
                if 0 < x < W: d.text((x + 8, Y1 + 34), str(m), font=font('r', 30), fill=(120, 126, 142), anchor='ls')
            p = [q for q in self.line(k, max(bx, vb), sc, X0 + max(0, vb - bx) * sc, Y0 + 30, X1, Y1 - 30, bt)]; p = p or [(ax, Y1)]
            if k in ('kick', 'hats'): g.polygon([(x / 4, y / 4) for x, y in p + [(p[-1][0], Y1), (p[0][0], Y1)]], fill=tuple(v // 7 for v in c)) if len(p) > 2 and k == 'kick' else None
            fu = self.line(k, max(bx, bt), sc, X0 + (bt - bx) * sc, Y0 + 30, X1, Y1 - 30, bt + 9); d.line(fu, fill=tuple(int(v * .26) + 6 for v in c), width=4, joint='curve')
            stroke(p, c, 9); hit = self.loud[min(f, self.n)]; dot(*p[-1], c, 15 + 9 * hit)
            if k in ('flute', 'bass'):
                nb = [x for x in self.s.n[k] if x[0] <= bt + 1e-3 and x[0] >= 0]
                if nb: n = int(nb[-1][1]); d.text((p[-1][0], p[-1][1] - 62), 'n = %d' % n, font=font('i', 46), fill=c, anchor='ms')
            if k == 'voice':
                last = -999
                for a, e, w in self.words:
                    if vb <= a + .3 and a <= bt and (vb or a < 8): x = X0 + ((a + min(e, bt)) / 2 - bx) * sc; wd = font('i', 52).getlength(w) / 2 / sc; q = self.y[k][(self.b >= (a + min(e, bt)) / 2 - wd) & (self.b <= min(bt, (a + min(e, bt)) / 2 + wd))]; lft = x - wd * sc; ok = lft > last; last = x + wd * sc + 14 if ok else last; ok and d.text((x, Y1 - 30 - (Y1 - Y0 - 60) * (q.max() if len(q) else .5) - 34), w, font=font('i', 52), fill=(255, 255, 255), anchor='ms')
            wr = ease((bl + (1.1 if i == 0 else .15)) / 1.6); d.text((W / 2, 372), NAME[k], font=font('i', 76), fill=c, anchor='ms'); d.text((W - 80, 372), '%d/6' % (i + 1), font=font('r', 60), fill=(150, 156, 172), anchor='rs')
            size = {'flute': 54, 'bass': 62, 'kick': 58, 'hats': 58, 'voice': 66}[k]; y = 1275
            draw_formula(d, EQ[k][0], size, W / 2, y + 0, c, wr, 'c'); draw_formula(d, EQ[k][1], int(size * .78), W / 2, y + (124 if k == 'voice' else 104), (176, 182, 198), ease((bl - .8) / 1.6), 'c')
            x = self.solo[k]; a = int(u * SR); s = x[max(0, a - 900):a + 900:3]; s = np.pad(s, (0, max(0, 600 - len(s)))); q = max(.12, np.abs(x).max()); pts = [(90 + j * 900 / 600, 1490 - 62 * float(v) / q) for j, v in enumerate(s[:600])]; d.line([(90, 1490), (990, 1490)], fill=(34, 37, 47), width=2); stroke(pts, c, 4, .6)
        else:
            u = t - self.t_all; bt = u / T - 8; drop = t >= self.t_drop - 1e-6; gap = self.t_gap <= t < self.t_drop; z = ease((bt + 8) / 2); Y0, Y1 = 400, 1130; sc = 200 - 60 * z; bx = (bt if not gap else -1) - 4.6 * (210 / sc) * .72; kd = 0.0
            if drop: q = [x for x, _ in self.s.n['kick'] if x <= bt + .02]; kd = math.exp(-7 * (bt - q[-1]) * T) if q else 0; bang = math.exp(-3.2 * (t - self.t_drop)); Y0 -= 14 * kd; Y1 += 10 * kd
            self.grid(d, bx, sc, X0, Y0, X1, Y1); d.line([(0, Y1), (W, Y1)], fill=(235, 238, 245), width=4); lane = dict(hats=(.86, 1.0), flute=(.60, .86), voice=(.36, .62), bass=(.14, .36), kick=(.0, .16)); now = bt if not gap else -1
            for k in ('kick', 'hats', 'bass', 'flute', 'voice'):
                a, e = lane[k]; hgt = Y1 - Y0; p = self.line(k, bx, sc, X0, Y1 - hgt * e, X1, Y1 - hgt * a, now); c = COL[k]; d.line(self.line(k, now, sc, X0 + (now - bx) * sc, Y1 - hgt * e, X1, Y1 - hgt * a, now + 9), fill=tuple(v // 5 + 4 for v in c), width=3, joint='curve')
                if not p: continue
                c = COL[k]; w = 7 if k != 'voice' else 9
                if gap: c = tuple(v // 3 for v in c)
                stroke(p, c, w, 1.0 + .5 * kd if drop else .8); dot(*p[-1], c, (11 + 10 * kd if k == 'kick' else 12) if not gap else 8)
                if k == 'voice' and not gap:
                    last = -999
                    for ws, we, tx in self.words:
                        if ws <= now:
                            mid = (ws + min(we, now)) / 2; x = X0 + (mid - bx) * sc; wd = font('i', 50).getlength(tx); q = self.y[k][(self.b >= mid - wd / 2 / sc) & (self.b <= min(now, mid + wd / 2 / sc))]
                            if x > -200 and x - wd / 2 > last: d.text((x, Y1 - hgt * (a + (e - a) * (q.max() if len(q) else .5)) - 22), tx, font=font('i', 50), fill=(255, 255, 255), anchor='ms', stroke_width=5, stroke_fill=BG); last = x + wd / 2 + 12
            d.text((W - 80, 372), '6/6', font=font('r', 56), fill=(150, 156, 172), anchor='rs') if not drop else None
            d.text((W / 2, 372), 'all of it', font=font('i', 76), fill=(240, 242, 248), anchor='ms') if not gap and not drop else None
            for j, k in enumerate(self.order):
                y = 1232 + 68 * j; c = COL[k] if not gap else tuple(v // 3 for v in COL[k]); r = 9; d.ellipse([86 - r, y - 12 - r, 86 + r, y - 12 + r], fill=c); draw_formula(d, EQ[k][0], 41 if k != 'voice' else 36, 122, y, c)
            if drop and bang > .02: g.rectangle([0, 0, W, H], fill=tuple(int(16 * bang) for _ in range(3))); [stroke(self.line(k, bx, sc, X0, Y1 - (Y1 - Y0) * lane[k][1], X1, Y1 - (Y1 - Y0) * lane[k][0], now), COL[k], 7, 1) for k in ORDER]
        title = self.s.song['title']; now = (t - self.t_drop) / T
        if now < -1e-6: d.text((W / 2, 236), HOOK, font=font('b', 60), fill=(245, 246, 250), anchor='ms'); cr = '@close__quarters'
        else:                                                                                    # the reveal: each word of the title as it is sung
            ws = title.split(); F = font('b', 104); x = W / 2 - F.getlength(title) / 2; said = [a for a, _, _ in self.words if a > -.3][:len(ws)]; cr = title + ' · @close__quarters'
            for j, w in enumerate(ws):
                q = min(1, (now - (said[j] if j < len(said) else j * .5)) * T / .16)
                if q > 0: z = ImageFont.truetype(F.path, int(104 * (1.35 - .35 * q))); d.text((x + F.getlength(w) / 2, 262), w, font=z, fill=(255, 255, 255), anchor='ms'); g.text(((x + F.getlength(w) / 2) / 4, 262 / 4), w, font=font('b', 26), fill=(150, 130, 220), anchor='ms')
                x += F.getlength(w + ' ')
            q = min(1, max(0, now - 2.2)); d.text((W / 2, 336), 'Close Quarters', font=font('i', 56), fill=tuple(int(10 + 180 * q) for _ in range(3)), anchor='ms') if q > 0 else None
        d.text((80, 1575), '♪', font=ImageFont.truetype(os.path.join(REPO, 'fonts', 'LiberationSans-Regular.ttf'), 34), fill=(150, 156, 172), anchor='ls'); d.text((110, 1575), cr, font=font('s', 30), fill=(150, 156, 172), anchor='ls')
        a = np.asarray(im, np.float32); b1 = np.asarray(gl.filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BILINEAR), np.float32); b2 = np.asarray(gl.resize((W // 16, H // 16), Image.BOX).filter(ImageFilter.GaussianBlur(3)).resize((W, H), Image.BICUBIC), np.float32)
        return np.clip(a + b1 * .55 + b2 * 1.0, 0, 255).astype(np.uint8)


FILM = None
def _one(f): return FILM.frame(f).tobytes()


def main():
    global FILM
    d, seed, out = sys.argv[1].rstrip('/'), int(sys.argv[2]), os.path.abspath(sys.argv[3]); slug = os.path.basename(d)
    if slug not in SONGS: sys.exit('graph: no part list for %s yet (SONGS)' % slug)
    FILM = Film(Song(d, SONGS[slug]), seed); F = FILM; tmp = out[:-4] + '.wav'; print('graph: %s, drop at %.2f (song %.2f), %.1f s' % (slug, F.t_drop, F.s.t0, F.dur), flush=True)
    import wave
    with wave.open(tmp, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(F.audio, -1, 1) * 32000).astype('<i2').tobytes())
    if '--wav' in sys.argv: return
    if '--frames' in sys.argv:
        fr = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; ims = [Image.fromarray(F.frame(x)).resize((360, 640), Image.LANCZOS) for x in fr]; c = min(6, len(ims)); s = Image.new('RGB', (360 * c, 640 * ((len(ims) + c - 1) // c)))
        for i, m in enumerate(ims): s.paste(m, (360 * (i % c), 640 * (i // c)))
        s.save(out); os.remove(tmp); return
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-i', tmp, '-c:v', 'libx264', '-preset', 'medium', '-crf', '18', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    with Pool(os.cpu_count()) as pool:
        for b in pool.imap(_one, range(F.n), 4): p.stdin.write(b)
    p.stdin.close(); p.wait(); os.remove(tmp); K.pick('song_part', ['hook'], random.Random(seed)); json.dump(dict(K.record(), plan=dict(t0=F.s.t0, t1=F.s.t0 + F.dur - F.t_drop)), open(out[:-4] + '.json', 'w')); print('done', out)


if __name__ == '__main__': main()
