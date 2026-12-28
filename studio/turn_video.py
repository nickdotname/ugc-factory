#!/usr/bin/env python3
"""Style `turn` (2026-12-23, paused until Dylan has seen the samples): the fake-out. It opens as a dead straight physics explainer, the picture
goes all the way with it, one sentence turns it on the viewer, there is a quiet moment, and the opening fact comes back as the way back, on
which the song comes in. Scripts and their sources: studio/turn/scripts.py. Why it is built like this: docs/brain/reviews/2026-12-23-fakeout.md.

    python studio/turn_video.py SONG_DIR SEED OUT.mp4
    python studio/turn_video.py SONG_DIR SEED SHEET.png --frames auto | 0,3.5,12        (seconds; auto = a grid over the whole film)

The picture is ray-marched in GLSL (studio/turn/*.glsl through studio/gl.py, no graphics card): 720 x 1280 at 24 pictures a second, two exposures a
picture (soft edges, motion blur), then depth of field, glow, one colour, grain, captions at 1080 x 1920. The camera is one unbroken move per film
(studio/turn/<script>.py). The voice: studio/turn/reads (Kokoro, made by studio/turn_read.py); voice.book asks for the paid one first.

Knob: script (SUBJECT). A script belongs to one page: the target's `dice:` in nightly.yaml names it. Exits 3 when it is not drawn, and on a song with
no place where the level jumps by 5 dB and stays (drop_of)."""
import importlib, json, os, random, re, shutil, subprocess, sys, tempfile
import numpy as np, cv2

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gl, knobs as K
from turn import scripts as SC

W, H, w, h, FPS = 1080, 1920, 720, 1280, 24
if os.environ.get('CQ_TURN_SIZE'): w, h = [int(x) for x in os.environ['CQ_TURN_SIZE'].split('x')]
SUB = int(os.environ.get('CQ_TURN_SUB', '2')); SR = 48000
FONT = os.path.join(os.path.dirname(HERE), 'fonts', 'Montserrat-ExtraBold.ttf'); SMALL = os.path.join(os.path.dirname(HERE), 'fonts', 'Inter-SemiBold.otf')
RAMPS = {'amber': [(0, 0, 0), (38, 12, 1), (128, 52, 4), (236, 128, 18), (255, 202, 92), (255, 246, 222)], 'ice': [(0, 0, 0), (2, 14, 32), (8, 62, 104), (40, 150, 196), (142, 220, 240), (240, 252, 255)]}
CAPS = [('a hundred and seventy thousand years', '170,000 years'), ('ninety-three million miles', '93 million miles'), ('eight minutes', '8 minutes')]      # said as words, shown as figures
TEMPO = {'sun': 1.13, 'slinky': 1.04}


class Reading:
    """The voice laid out: every line's start and end in the film, its words, and D, where the song comes in."""
    def __init__(self, sid, tmp):
        import voice
        s = SC.S[sid]; self.sid, self.lines, self.clips = sid, [], []; paid = voice.book('turn', [('narrator', t, s['voice'], sp) for _p, t, sp, _g in s['lines']]); t = .10
        with open(os.path.join(HERE, 'turn', 'reads', sid + '.json')) as f: kept = json.load(f)
        if not paid and [x['text'] for x in kept['lines']] != [x[1] for x in s['lines']]: print('skip: the reading of %s is not of these words; run studio/turn_read.py' % sid); sys.exit(3)
        ogg = os.path.join(HERE, 'turn', 'reads', sid + '.ogg'); self.engine = 'eleven' if paid else 'kokoro'; full = None if paid else pcm(ogg)
        for i, (part, text, speed, gap) in enumerate(s['lines']):
            if paid:
                p, d, ws = voice.speak(text, voice=s['voice'], speed=speed, out_wav=os.path.join(tmp, 'l%d.wav' % i)); y = pcm(p); k = 1.0
            else: l = kept['lines'][i]; ws = l['words']; y = full[int(l['at'] * SR):int((l['at'] + l['dur']) * SR)]; k = TEMPO.get(sid, 1.0)
            a = max(0, ws[0][1] - .06); y = y[int(a * SR):]
            if k != 1: y = stretch(y, k, tmp)
            ws = [(x, (b - a) / k + t, (c - a) / k + t) for x, b, c in ws]; e = max(ws[-1][2], t + .2); fade = np.minimum(1, np.arange(len(y))[::-1] / (.03 * SR)); self.clips.append((t, y * fade))
            self.lines.append((t, e, part, text, ws)); t = e + gap
        self.D = t

    def line(self, i): return self.lines[i][:2]

    def word(self, i, x):
        k = re.sub(r'\W', '', x.lower()); return next(b for a, b, _c in self.lines[i][4] if re.sub(r'\W', '', a.lower()) == k)

    def captions(self):
        """[(start, end, text)]: two or three words at a time, numbers as figures, on the voice's own times."""
        out = []
        for n, (t0, t1, _p, text, ws) in enumerate(self.lines):
            low = re.sub(r"[^a-z0-9]", '', ''.join(a for a, _b, _c in ws).lower()); tm = [b for a, b, _c in ws for _ in re.sub(r'[^a-z0-9]', '', a.lower())]; s = text
            for a, z in CAPS: s = re.sub(re.escape(a), lambda m, z=z, a=a: '\x01%s\x02%s\x03' % (z.replace(' ', '~'), re.sub(r'[^a-z0-9]', '', a)), s, flags=re.I)
            toks, i = [], 0
            for x in s.split():
                m = re.search('\x01(.*)\x02(.*)\x03', x); say = m.group(2) if m else re.sub(r'[^a-z0-9]', '', x.lower()); toks.append((re.sub('\x01(.*)\x02(.*)\x03', r'\1', x), tm[min(i, len(tm) - 1)], bool(m))); i += len(say)
            rows, cur = [], []
            for x, b, big in toks:
                if cur and (big or cur[-1][2] or len(' '.join(c[0] for c in cur)) + 1 + len(x) > 15 or len(cur) == 3 or re.search(r'[,.?!]$', cur[-1][0])): rows.append(cur); cur = []
                cur.append((x, b, big))
            rows.append(cur)
            if len(rows) > 1 and len(rows[-1]) == 1 and len(rows[-1][0][0]) < 5 and not rows[-2][-1][2] and not re.search(r'[.?!]$', rows[-2][-1][0]): rows[-2] += rows.pop()      # never one little word left on its own
            for j, r in enumerate(rows): out.append([r[0][1], rows[j + 1][0][1] if j + 1 < len(rows) else t1 + .12, re.sub(r'[,.]$', '', ' '.join(x[0] for x in r)).replace('~', ' ')])
        i = 1
        while i < len(out):                                        # never one little word on a screen of its own
            a, b = out[i - 1], out[i]; own = [k for k, l in enumerate(self.lines) if l[0] <= b[0]][-1] == [k for k, l in enumerate(self.lines) if l[0] <= a[0]][-1]
            if own and (len(b[2]) < 5 or len(a[2]) < 5) and len(a[2]) + len(b[2]) < 20 and not re.search(r'[.?!]', a[2]) and not any(c.isdigit() for c in a[2] + b[2]): out[i - 1] = [a[0], b[1], a[2] + ' ' + b[2]]; out.pop(i)
            else: i += 1
        out[0][0] = 0.0; return out


def pcm(path, ss=0, t=None, ch=1):
    a = ['ffmpeg', '-v', 'error', '-ss', '%.4f' % ss] + (['-t', '%.4f' % t] if t else []) + ['-i', path, '-ac', str(ch), '-ar', str(SR), '-f', 'f32le', '-']; y = np.frombuffer(subprocess.run(a, capture_output=True, check=True).stdout, 'f4'); return y.reshape(-1, ch).copy() if ch > 1 else y.copy()


def stretch(y, k, tmp):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(SR), '-ac', '1', '-i', '-', '-af', 'atempo=%.4f' % k, '-f', 'f32le', '-'], input=y.astype('f4').tobytes(), capture_output=True, check=True); return np.frombuffer(r.stdout, 'f4').copy()


# ---- the picture ----------------------------------------------------------------------------------------------------
class Screen:
    def __init__(self, film, tint):
        import moderngl
        self.film, self.sh = film, {}; d = os.path.join(HERE, 'turn'); self.common = '#version 330\n' + open(os.path.join(d, 'common.glsl')).read(); self.dir = d; self.mgl = moderngl
        r = np.array(RAMPS[tint], 'f4'); x = np.linspace(0, 1, 1024); self.lut = np.stack([np.interp(x, [0, .10, .32, .58, .82, 1], r[:, k]) for k in (2, 1, 0)], -1).astype('f4')
        yy, xx = np.mgrid[0:H, 0:W].astype('f4'); self.vig = 1 - .34 * np.clip(((xx / W - .5) / .62) ** 2 + ((yy / H - .5) / .66) ** 2, 0, 1.4)

    def one(self, name, u, jit):
        if name not in self.sh:
            with open(os.path.join(self.dir, name + '.glsl')) as f: self.sh[name] = gl.Shader(self.common + f.read(), (w, h))
            self.sh[name].set(**self.film.textures.get(name, {}))
        s = self.sh[name]; u = dict(u); J = u.pop('J', None); tr = u.pop('trail', None)
        if J is not None and 'uJ' in s.prog: s.prog['uJ'].write(np.asarray(J, 'f4').tobytes())
        if tr is not None and 'uTrail' in s.prog: a = np.zeros((24, 4), 'f4'); a[:len(tr), :3] = np.array(tr, 'f4').reshape(-1, 3)[:24]; s.prog['uTrail'].write(a.tobytes()); s.set(uN=len(tr))
        s.set(uJit=jit, **{k: (float(v) if np.ndim(v) == 0 else v) for k, v in u.items()}); s.fbo.use(); s.vao.render(self.mgl.TRIANGLE_STRIP)
        return np.frombuffer(s.fbo.read(components=2, dtype='f2'), np.float16).reshape(h, w, 2)[::-1].astype('f4')

    def draw(self, t):
        acc = 0; J = [(.25, .125), (-.25, -.125), (.125, -.375), (-.125, .375)]
        n = SUB * 2 if SUB > 1 and any(a <= t < b for a, b in getattr(self.film, 'fast', ())) else SUB
        for k in range(n):
            q = min(max(t + (k + .5 - n / 2) / n * .5 / FPS, 0), self.film.dur - 1e-3); q = q if self.shot(q) == self.shot(t) else t
            name, u, look = self.film.frame(q); a = self.one(name, u, J[k % 4]); a = np.nan_to_num(a, nan=0, posinf=8, neginf=0); a[..., 0] = np.minimum(a[..., 0], 6); acc = acc + a
        a = acc / n; L, z = a[..., 0] * look.get('gain', 1), a[..., 1]
        if look.get('dof'):                                       # out of focus: blurred copies, chosen by how far each point is from the focus
            f = look['focus']; coc = np.clip(np.abs(1 - f / np.maximum(z, .05)) * look['dof'] * 15 * h / 1280, 0, 15 * h / 1280); coc = cv2.GaussianBlur(coc, (0, 0), 2.2 * h / 1280); out = L
            for r in (3, 7, 14):
                r2 = max(1, r * h / 1280); n = int(r2) * 2 + 1; k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (n, n)).astype('f4'); b = cv2.filter2D(L, -1, k / k.sum(), borderType=cv2.BORDER_REFLECT); m = np.clip((coc - r2 * .45) / (r2 * .55), 0, 1); out = out * (1 - m) + b * m
            L = out
        s = cv2.resize(L, (w // 4, h // 4), interpolation=cv2.INTER_AREA); hot = np.maximum(s - .75, 0) + .10 * s; g = cv2.GaussianBlur(hot, (0, 0), 3 * h / 1280) * .28 + cv2.GaussianBlur(hot, (0, 0), 11 * h / 1280) * .30 + cv2.GaussianBlur(hot, (0, 0), 34 * h / 1280) * .30
        L = L + cv2.resize(g, (w, h), interpolation=cv2.INTER_LINEAR); L = cv2.resize(L, (W, H), interpolation=cv2.INTER_CUBIC); L = L * self.vig + look.get('flash', 0) + 3 * look.get('out', 0) ** 2
        L = np.maximum(L, 0); L = (L * (2.51 * L + .03)) / (L * (2.43 * L + .59) + .14); L = np.clip(L, 0, 1) ** (1 / 1.65)
        r = np.random.RandomState(int(t * FPS) % (2 ** 31)); gr = cv2.resize(r.normal(0, 1, (H // 2, W // 2)).astype('f4'), (W, H), interpolation=cv2.INTER_LINEAR); L = np.clip(L + gr * .016, 0, 1)
        return self.lut[(L * 1023).astype(np.int32)]

    def shot(self, t): return next((i for i, (a, b) in enumerate(self.film.shots) if a <= t < b), len(self.film.shots) - 1)


class Words:
    """The captions and the small lines, drawn once each."""
    def __init__(self, caps, y=1290): self.caps, self.kept, self.y = caps, {}, y

    def plate(self, text, size, font=FONT, wide=960):
        from PIL import Image, ImageDraw, ImageFont
        if (text, size) in self.kept: return self.kept[(text, size)]
        f = ImageFont.truetype(font, size); n = f.getlength(text)
        if n > wide: f = ImageFont.truetype(font, int(size * wide / n))
        b = f.getbbox(text); im = Image.new('L', (int(f.getlength(text)) + 120, int((b[3] - b[1]) + 120)), 0); ImageDraw.Draw(im).text((60 - b[0], 60 - b[1]), text, font=f, fill=255); a = np.asarray(im, 'f4') / 255
        sh = np.clip(cv2.GaussianBlur(cv2.dilate(a, np.ones((7, 7))), (0, 0), 13) * 1.15, 0, 1); self.kept[(text, size)] = (a, sh); return a, sh

    def put(self, img, pl, cx, cy, k=1.0, scale=1.0, shade=.72):
        a, s = pl
        if abs(scale - 1) > .004: a, s = [cv2.resize(x, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR) for x in (a, s)]
        hh, ww = a.shape; x, y = int(cx - ww / 2), int(cy - hh / 2); x0, y0 = max(0, x), max(0, y); x1, y1 = min(W, x + ww), min(H, y + hh); a, s = [q[y0 - y:y1 - y, x0 - x:x1 - x, None] * k for q in (a, s)]
        r = img[y0:y1, x0:x1]; r *= 1 - shade * s; r += (np.array([250, 252, 255], 'f4') - r) * a

    def draw(self, img, t):
        for a, b, text in self.caps:
            if a <= t < b: big = any(c.isdigit() for c in text); self.put(img, self.plate(text, 138 if big else 112), W / 2, self.y, 1, 1 + .10 * max(0, 1 - (t - a) / .12))


# ---- the sound ------------------------------------------------------------------------------------------------------
def drop_of(song_dir, tail, seed=0):
    """Where in the song it should come in: the bar line with the biggest rise in level that then stays up for `tail` seconds."""
    with open(os.path.join(song_dir, 'song.json')) as f: s = json.load(f)
    y = pcm(os.path.join(song_dir, 'master.ogg')); n = int(.02 * SR); e = np.sqrt((y[:len(y) // n * n].reshape(-1, n) ** 2).mean(1) + 1e-9); db = 20 * np.log10(e); lv = lambda a, b: float(np.median(db[max(0, int(a / .02)):max(1, int(b / .02))])); rms = lambda a, b: 10 * np.log10(float(np.mean(y[int(max(a, 0) * SR):int(b * SR)] ** 2)) + 1e-9); best = []
    for b in s.get('beat_times') or []:
        if b < 3 or b + tail > len(y) / SR - 1: continue
        rise = min(lv(b, b + 2) - lv(b - 2, b), 14) + .5 * (lv(b, b + tail) - np.percentile(db, 60)); k = int(b / .02); jump = db[k:k + 5].max() - db[max(0, k - 12):max(1, k - 2)].max(); best.append((rise + .5 * min(jump, 10), b, rms(b, b + 3) - rms(b - 1.6, b - .05)))
    best = [x for x in best if x[2] >= 5.0]                       # a song that only carries on is not a way back
    return max(best)[1] if best else None


def env(n, a, r, hold=0): t = np.arange(n) / SR; return np.minimum(t / max(a, 1e-4), 1) * np.exp(-np.maximum(t - a - hold, 0) / r)


def low(y, fc, order=2, kind='low'):
    from scipy.signal import butter, sosfilt
    return sosfilt(butter(order, fc, kind, fs=SR, output='sos'), y, axis=0)


def effects(events, dur, seed=1):
    """The film's own sounds, made here: knocks, a burst, a rush of air, a curtain on its rail, steel rings, wheels, a tube of light."""
    r = np.random.RandomState(seed); n = int((dur + 1) * SR); out = np.zeros((n, 2), 'f4')
    def add(t, y, g=1., pan=0.):
        i = int(t * SR); y = y[max(0, -i):]; i = max(i, 0); y = y[:n - i]
        if len(y): out[i:i + len(y), 0] += y * g * np.sqrt((1 - pan) / 2) * 1.41; out[i:i + len(y), 1] += y * g * np.sqrt((1 + pan) / 2) * 1.41
    def noise(s): return r.normal(0, 1, int(s * SR)).astype('f4')
    def swell(s, peak, lo, hi):
        y = noise(s); t = np.arange(len(y)) / SR; e = np.where(t < peak, (t / peak) ** 2.2, np.exp(-(t - peak) / (s - peak) * 4.5)); a = low(low(y, hi), lo, 1, 'high'); return a / (np.abs(a).max() + 1e-9) * e
    for kind, t, a in events:
        if kind == 'tick':
            f = r.choice([740, 880, 988, 1175, 1318]) * .5; m = int(.35 * SR); x = np.arange(m) / SR; add(t, (np.sin(2 * np.pi * f * x) * np.exp(-x * 16) + .4 * np.sin(2 * np.pi * f * 2.76 * x) * np.exp(-x * 34) + .25 * low(noise(.35), 2500) * np.exp(-x * 90)).astype('f4'), .16 * a, r.uniform(-.6, .6))
        elif kind == 'burst': add(t - .55, swell(2.4, .55, 60, 1800), .55); m = int(1.6 * SR); x = np.arange(m) / SR; add(t, np.sin(2 * np.pi * (62 * x - 14 * x * x)) * np.exp(-x * 2.6), .55)
        elif kind == 'pass': add(t - .42, swell(1.2, .42, 90, 900), .5 * a, .5 if a > .8 else -.5)
        elif kind == 'rush': add(t - .1, swell(3.4, 2.5, 200, 3200), .34)
        elif kind == 'thud': m = int(.9 * SR); x = np.arange(m) / SR; add(t, np.sin(2 * np.pi * (70 * x - 30 * x * x)) * np.exp(-x * 9) + .35 * low(noise(.9), 700) * np.exp(-x * 22), .75)
        elif kind == 'hum': m = int((a - t) * SR); x = np.arange(m) / SR; y = .012 * np.sin(2 * np.pi * 60 * x) + .006 * np.sin(2 * np.pi * 120 * x) + .010 * low(r.normal(0, 1, m), 400); add(t, (y * np.minimum(1, x / .8) * np.minimum(1, (m / SR - x) / .15)).astype('f4'), 1.)
        elif kind == 'rings':
            for k in range(16): m = int(.12 * SR); x = np.arange(m) / SR; f = r.uniform(3200, 5200); add(t + .42 * (k / 16) ** .8, np.sin(2 * np.pi * f * x) * np.exp(-x * 70) + .5 * low(noise(.12), 5000) * np.exp(-x * 110), .10, r.uniform(-.8, .8))
            add(t - .02, swell(.7, .2, 500, 5000), .22)
        elif kind == 'coil':                                       # steel rings meeting: short, bright, a little off from each other
            m = int(.30 * SR); x = np.arange(m) / SR; f = r.uniform(1500, 3400); add(t, (np.sin(2 * np.pi * f * x) + .6 * np.sin(2 * np.pi * f * 1.51 * x) + .3 * np.sin(2 * np.pi * f * 2.33 * x)) * np.exp(-x * r.uniform(18, 40)), .045 * a, r.uniform(-.5, .5))
        elif kind == 'uncoil':
            for k in range(46): m = int(.2 * SR); x = np.arange(m) / SR; f = 900 + 60 * k; add(t + a * k / 46, np.sin(2 * np.pi * f * x) * np.exp(-x * 30), .028, r.uniform(-.5, .5))
        elif kind == 'tube':
            m = int(.5 * SR); x = np.arange(m) / SR; add(t, (.6 * low(noise(.5), 3000) * np.exp(-x * 60) + .25 * np.sign(np.sin(2 * np.pi * 120 * x)) * np.exp(-x * 7) * .4), .22 * a, r.uniform(-.4, .4))
        elif kind == 'clang':
            m = int(1.3 * SR); x = np.arange(m) / SR; y = sum(np.sin(2 * np.pi * f * x + p) * np.exp(-x * q) for f, p, q in [(412, 0, 5), (977, 1, 6), (1630, 2, 7), (2410, 3, 9), (3720, 1, 12)]); add(t, y * .2 + .5 * np.sin(2 * np.pi * 85 * x) * np.exp(-x * 16) + .3 * low(noise(1.3), 5000) * np.exp(-x * 40), .7 * a)
        elif kind == 'wheels':                                     # a cart: a rattle whose speed follows the ride
            t1, g = a; m = int((t1 - t) * SR); x = np.arange(m) / SR; y = low(low(r.normal(0, 1, m), 1500), 250, 1, 'high'); y = y * (.55 + .45 * np.sign(np.sin(2 * np.pi * 13 * x + 2 * np.sin(x * 3)))); add(t, (y * np.minimum(1, x / .4) * np.minimum(1, (m / SR - x) / .3)).astype('f4'), .12 * g)
    return out


def loud(y):
    r = subprocess.run(['ffmpeg', '-nostats', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-af', 'ebur128', '-f', 'null', '-'], input=y.astype('f4').tobytes(), capture_output=True).stderr.decode(); v = [float(x.split()[1]) for x in r.split('\n') if x.strip().startswith('I:') and 'LUFS' in x]; return v[-1] if v else -20.


def sound(R, film, song_dir, drop, out, tmp):
    """The voice in front; the song far away behind the fact (its low end only), gone for the quiet, all there from D."""
    dur = film.dur; n = int(dur * SR); s0 = drop - film.D; song = np.zeros((n, 2), 'f4'); x = pcm(os.path.join(song_dir, 'master.ogg'), max(0, s0), dur + .1, 2); i = int(max(0, -s0) * SR); x = x[:n - i]; song[i:i + len(x)] = x
    t = np.arange(n) / SR; quiet = next(k for k, l in enumerate(R.lines) if l[2] == 'turn'); q0 = R.lines[quiet - 1][1]; q1 = R.lines[next(k for k, l in enumerate(R.lines) if l[2] == 'back')][0]
    far = low(song, 230, 4) * (np.interp(t, [0, .3, q0 - .3, q0 + .1, q1 + .5, film.D - .1, film.D], [0, 1, 1, 0, 0, .9, 0]) * .55)[:, None]; full = song * np.interp(t, [film.D - .012, film.D, dur - .35, dur], [0, 1, 1, 0])[:, None]
    v = np.zeros(n, 'f4')
    for a, y in R.clips: i = int(a * SR); y = y[:n - i]; v[i:i + len(y)] += y
    v = low(v, 85, 2, 'high'); v = v + .35 * low(low(v, 2200, 1, 'high'), 5200, 1); g = np.sqrt(low(v * v, 12, 1).clip(1e-8)); v = v / np.maximum(g / .10, 1) ** .55
    room = np.zeros(n, 'f4');                                       # a little of the place round the voice
    for d, k in ((.013, .16), (.029, .11), (.047, .07)): j = int(d * SR); room[j:] += v[:-j] * k
    V2 = np.stack([v + room, v + np.roll(room, 90)], -1); V2 *= 10 ** ((-15.0 - loud(V2[:int(film.D * SR)])) / 20); full *= 10 ** ((-11.5 - loud(full[int(film.D * SR):])) / 20) if len(x) else 1
    fx = effects(film.sfx, dur)[:n]; y = V2 + full + far + fx * .8; k = np.maximum(np.abs(y).max(1), 1e-6); y = np.tanh(y * .98) / .98 * .94
    import soundfile as sf
    sf.write(out, y, SR); return dict(voice=round(loud(V2[:int(film.D * SR)]), 1), song=round(loud(y[int(film.D * SR):]), 1), quiet=round(loud(y[int((R.lines[quiet - 1][1] + .2) * SR):int((R.lines[quiet][0]) * SR)]), 1))


def main():
    a = sys.argv[1:]; song_dir, seed, out = a[0], int(a[1]), os.path.abspath(a[2]); rng = random.Random(seed * 7919 + 211); mine = K.DICE.get('script') or {}
    ids = [x for x in SC.DRAWN if mine.get(x, 0 if mine else 1) > 0]      # the target's `dice:` says which scripts are this page's; only those go on its menu
    if not ids: print('skip: none of these scripts is drawn: %s' % sorted(mine)); sys.exit(3)
    sid = K.pick('script', ids, rng); K.CHOSEN['voice'] = 'on'; S = SC.S[sid]; tmp = tempfile.mkdtemp(prefix='turn-'); R = Reading(sid, tmp); film = importlib.import_module('turn.' + S['look']).Film(R); caps = R.captions(); scr, words = Screen(film, S['tint']), Words(caps, getattr(film, 'cap_y', 1290))
    with open(os.path.join(song_dir, 'song.json')) as f: song = json.load(f)
    credit = '♪ %s / %s' % (song['title'].lower(), song.get('artist', 'Close Quarters').lower()); slow = getattr(film, 'note', None)

    def picture(t):
        img = scr.draw(t); words.draw(img, t)
        if t >= film.D: words.put(img, words.plate(credit.replace('♪ ', ''), 36, SMALL), W / 2, words.y + 125, min(1, (t - film.D) / .4), shade=.5)
        if slow and slow[0] <= t < slow[1]: words.put(img, words.plate(slow[2], 30, SMALL), W / 2, words.y + 100, .8, shade=.5)
        return np.clip(img, 0, 255).astype(np.uint8)
    if '--frames' in a:
        x = a[a.index('--frames') + 1]; ts = [film.dur * (i + .02) / 24 for i in range(24)] if x == 'auto' else [float(q) for q in x.split(',')]; th = []
        for t in ts: im = cv2.resize(picture(t), (270, 480) if len(ts) > 4 else (540, 960), interpolation=cv2.INTER_AREA); cv2.putText(im, '%.1f' % t, (6, 16), 0, .45, (255, 255, 255), 1, cv2.LINE_AA); th.append(im)
        c = 8 if len(ts) > 8 else len(ts); th += [np.zeros_like(th[0])] * (-len(th) % c); cv2.imwrite(out, np.vstack([np.hstack(th[i:i + c]) for i in range(0, len(th), c)])); print('%s %.1f s, D %.1f' % (sid, film.dur, film.D), [(round(l[0], 1), l[3]) for l in R.lines]); return
    drop = drop_of(song_dir, film.tail)
    if drop is None: print('skip: no place in %s for it to come in' % song['slug']); sys.exit(3)
    wav = os.path.join(tmp, 'mix.wav'); lv = sound(R, film, song_dir, drop, wav, tmp); print('sound', lv, 'drop at %.2f' % drop, flush=True)
    if '--sound' in a: shutil.copy(wav, out); return
    n = int(film.dur * FPS); enc = ['-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '20'), '-maxrate', os.environ.get('CQ_MAXRATE', '10M'), '-bufsize', os.environ.get('CQ_BUFSIZE', '20M'), '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-pix_fmt', 'yuv420p']

    def stretch_of(i0, i1, path):
        """Pictures i0 to i1, without sound."""
        import time
        t0 = time.time(); vid = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', *enc, '-f', 'mp4', path + '.part'], stdin=subprocess.PIPE)
        for i in range(i0, i1): vid.stdin.write(picture(i / FPS).tobytes())
        vid.stdin.close()
        if vid.wait(): sys.exit('encode failed')
        os.replace(path + '.part', path); print('pictures %d-%d of %d, %.0f s' % (i0, i1, n, time.time() - t0), flush=True)
    # a long film can be made in pieces, on two processes or on two days: CQ_TURN_PARTS=DIR keeps every 96 pictures there and never makes one twice
    parts = os.environ.get('CQ_TURN_PARTS') or tmp; os.makedirs(parts, exist_ok=True); ps = [(i, min(i + 96, n), os.path.join(parts, '%s_%04d.mp4' % (sid, i))) for i in range(0, n, 96)]; only = a[a.index('--share') + 1] if '--share' in a else None
    for j, (i0, i1, p) in enumerate(ps):
        if (only is None or j % int(only.split('/')[1]) == int(only.split('/')[0])) and not os.path.exists(p): stretch_of(i0, i1, p)
    if only is not None: return
    lst = os.path.join(tmp, 'parts.txt')
    with open(lst, 'w') as f: f.write(''.join("file '%s'\n" % os.path.abspath(p) for _a, _b, p in ps))
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if r.returncode: sys.exit('joining failed: ' + r.stderr[-500:])
    with open(out[:-4] + '.json', 'w') as f: json.dump(dict(K.record(), plan=dict(t0=round(drop - film.D, 3), t1=round(drop + film.tail, 3), script=sid, drop=round(film.D, 3), dur=round(film.dur, 2), voice=R.engine, levels=lv, src=S['src'])), f, ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, K.record()['knobs'], '%.1f s' % film.dur)


if __name__ == '__main__': main()
