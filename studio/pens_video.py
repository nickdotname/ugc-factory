#!/usr/bin/env python3
"""fourier.reveal, style `pens` (2026-12-27): ride the tip of one pen; it is one of forty-eight, and they are all drawing the same thing.

    python studio/pens_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]    

What got out of this page's test audience held back what was being drawn and stayed close to the pen (pentip 1,524, a mystery 1,359, a US state
1,763). This is those three at once, with more to see: frame 0 is one machine of circles filling the phone. The camera backs away and there is
another one, then nine, then all of them, each on its own chain of circles, each at its own steady speeds. On the drop every line closes and
the country is there, state by state in colour. The lower 48 states (studio/data/us_states.json, Natural Earth, public domain), each outline's
own Fourier series, `NC` circles; every line on screen is the sum of the circles you see. Nothing is said until the picture says it.
Knobs: start (the state we ride; SUBJECT), ink. The stretch is its own choice (CQ_WINDOW is not read): it ends on the beat where the song steps up the most."""
import json, math, os, random, subprocess, sys
import numpy as np, cv2, cairocffi as cairo
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'csviz'), os.path.join(HERE, 'mathviz')]
import knobs as K, pagetake as PT

W, H, FPS, SS = 1080, 1920, 30, 1
NC, NP = 90, 1200                                   # circles a state; points along each line
STARTS = ['ID', 'MI', 'LA', 'MD', 'WV', 'FL', 'MA', 'KY']      # coasts and rivers: something to draw
INKS = {'plum': ((20, 9, 30), (150, 120, 255), (255, 120, 200), (255, 238, 205), [(255, 111, 145), (255, 170, 105), (150, 120, 255), (90, 190, 255), (120, 225, 190), (250, 215, 110)]),
        'rose': ((24, 9, 22), (255, 120, 190), (130, 120, 255), (255, 236, 190), [(255, 92, 138), (255, 150, 120), (200, 110, 255), (120, 140, 255), (255, 205, 130), (110, 210, 230)])}
smooth = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a))))


def albers(lon, lat):
    """The map everybody knows it by: equal areas, parallels 29.5 and 45.5."""
    f = np.pi / 180; p1, p2, p0, l0 = 29.5 * f, 45.5 * f, 37.5 * f, -96 * f; n = (np.sin(p1) + np.sin(p2)) / 2; c = np.cos(p1) ** 2 + 2 * n * np.sin(p1); r = np.sqrt(c - 2 * n * np.sin(lat * f)) / n; r0 = np.sqrt(c - 2 * n * np.sin(p0)) / n; th = n * (lon * f - l0); return r * np.sin(th) - 1j * (r0 - r * np.cos(th))


def drop_of(song_dir, song, before, after):
    """The beat with the biggest step up in level that has room for the film round it."""
    p = subprocess.run(['ffmpeg', '-v', 'error', '-i', os.path.join(song_dir, 'master.ogg'), '-ac', '1', '-ar', '8000', '-f', 'f32le', '-'], capture_output=True, check=True).stdout; y = np.frombuffer(p, 'f4'); c = np.concatenate([[0], np.cumsum(y.astype('f8') ** 2)]); rms = lambda a, b: 10 * math.log10((c[min(len(y), int(b * 8000))] - c[max(0, int(a * 8000))]) / max(1, (b - a) * 8000) + 1e-9)
    bt = song['beat_times']; dead = [tuple(x) if not isinstance(x, dict) else (x['start'], x['end']) for x in song.get('not_music') or []]; best = None
    for k in range(4 * before, len(bt) - 4 * after):
        a, t, b = bt[k - 4 * before], bt[k], bt[k + 4 * after]
        if any(a < q and b > p_ for p_, q in dead) or rms(a, a + 1.5) < -27: continue
        s = min(rms(t, t + 1.2), -8) - rms(t - 1.6, t)
        if best is None or s > best[0]: best = (s, k)
    return best[1] if best else None


class Run:
    def __init__(self, song_dir, seed):
        r = random.Random(seed * 7919 + 47); self.start = K.pick('start', STARTS, r); self.ink = INKS[K.pick('ink', list(INKS), r)]; self.song = song = PT.song_of(song_dir); bt = song['beat_times']
        bar = (bt[40] - bt[8]) / 8; before, after = max(4, round(9.6 / bar)), max(1, round(3.6 / bar)); k = drop_of(song_dir, song, before, after)
        if k is None or k + 4 * after >= len(bt): print('skip: no room for the film'); sys.exit(3)
        self.t0, self.td, t1 = bt[k - 4 * before], bt[k], bt[k + 4 * after]; self.dur = t1 - self.t0; self.n = int(self.dur * FPS); self.D = self.td - self.t0; self.beats = np.array([b - self.t0 for b in bt if self.t0 - .01 <= b <= t1]); self.build(r)

    def build(self, r):
        S = json.load(open(os.path.join(HERE, 'data', 'us_states.json')))['states']; self.names = [k for k in S if k not in ('AK', 'HI', 'DC')]; st = []
        for k in self.names:
            big = max(S[k]['polys'], key=lambda q: abs(area(q))); q = np.array(big, float); z = albers(q[:, 0], q[:, 1]); z = np.append(z, z[0]); d = np.concatenate([[0], np.cumsum(np.abs(np.diff(z)))]); u = np.linspace(0, d[-1], NP, endpoint=False); st.append(np.interp(u, d, z.real) + 1j * np.interp(u, d, z.imag))
        z = np.array(st); a, b = z.real.min(), z.real.max(); c, e = z.imag.min(), z.imag.max(); sc = 1000 / (b - a); z = (z - complex((a + b) / 2, (c + e) / 2)) * sc + complex(W / 2, 930); F = np.fft.fft(z, axis=1) / NP; fr = np.fft.fftfreq(NP, 1 / NP); self.c0 = F[:, 0]; o = np.argsort(-np.abs(F[:, 1:]), axis=1)[:, :NC] + 1
        self.a = np.take_along_axis(F, o, 1); self.f = fr[o]; G = np.zeros_like(F); np.put_along_axis(G, o, self.a, 1); G[:, 0] = self.c0; self.path = np.fft.ifft(G, axis=1) * NP; self.size = np.abs(z - z.mean(1)[:, None]).max(1); me = self.names.index(self.start); self.me = me
        far = np.abs(self.c0 - self.c0[me]); self.far = far / far.max(); self.col = [None] * len(z); near = np.abs(self.c0[:, None] - self.c0[None]); adj = [set(np.argsort(near[i])[1:7]) for i in range(len(z))]; pal = self.ink[4]
        for i in np.argsort(self.c0.real): used = [self.col[j] for j in adj[i] if self.col[j] is not None]; free = [k for k in range(len(pal)) if k not in used] or list(range(len(pal))); self.col[i] = r.choice(free)
        self.phase = np.array([r.random() for _ in z]); self.phase[me] = 0

    def cam(self, t):
        """(what the middle of the frame is, zoom): on the pen, then the machine, then the neighbours, then everything, a breath before the drop."""
        u = t / self.D; z0 = 330 / self.size[self.me] * 4.2; z1 = 1.0; e = smooth(.16, 1.0, u) ** 1.25; zm = math.exp(math.log(z0) * (1 - e) + math.log(z1) * e) * (1 + .035 * math.exp(-max(0, t - self.D) * 3.2) * (t >= self.D)); return zm, 1 - smooth(.16, .46, u), smooth(.42, .99, u)

    def along(self, t):
        """How far each line is drawn (0..1): ours from frame 0; the others are under way when we first see them; all of them close on the drop."""
        u = min(1, t / self.D); own = .06 + .94 * u ** 1.15; d = .02 + .98 * np.clip((u - .18 * (1 - self.phase)) / (1 - .18 * (1 - self.phase)), 0, 1) ** 1.25; d[self.me] = own; return np.minimum(1, d)

    def rise(self, t, j):
        """(how much of its colour, how high it stands, px): out from the state we rode, then a slow swell that crosses the country."""
        x = t - self.D - .42 * self.far[j]
        if x < -.04: return 0, 0
        x += .04; return min(1, x / .10), max(0, 30 * (1 - math.exp(-7 * x) * math.cos(11 * x)) + 16 * math.sin(2.6 * x) * min(1, x / 1.2) * (1 - self.far[j] * .3))

    def frame(self, i):
        t = i / FPS; bg, c1, c2, pen, pal = self.ink; zm, onpen, away = self.cam(t); s = self.along(t); k = int(np.searchsorted(self.beats, t + 1e-6)) - 1; kick = math.exp(-5 * (t - self.beats[k])) if k >= 0 else 0; done = smooth(self.D - .05, self.D + .5, t); gone = 1 - smooth(self.D - .10, self.D + .25, t)
        th = 2 * np.pi * s[:, None]; arms = self.a * np.exp(1j * self.f * th); pts = self.c0[:, None] + np.concatenate([np.zeros((len(s), 1)), np.cumsum(arms, 1)], 1); tip = pts[:, -1]; C_ = complex(W / 2, 960); foc = (tip[self.me] * onpen + self.c0[self.me] * (1 - onpen)) * (1 - away) + complex(W / 2, 945) * away; X = lambda p: (p - foc) * zm + C_
        A = np.zeros((H, W, 4), np.uint8); sf = cairo.ImageSurface.create_for_data(memoryview(A.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4); c = cairo.Context(sf); c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); fill = np.zeros((H, W, 3), np.uint8)
        P = X(pts); R = np.abs(self.a) * zm; L = X(self.path); vis = [j for j in range(len(s)) if abs(P[j, 0].real - W / 2) < W / 2 + self.size[j] * zm * 1.3 and abs(P[j, 0].imag - H / 2) < H / 2 + self.size[j] * zm * 1.3]; big = np.clip(np.log(zm) / math.log(9), 0, 1); lw = 2.3 + 4.6 * big
        if done > 0:
            up = [self.rise(t, j) for j in range(len(s))]
            for j in np.argsort(self.path.imag.max(1)):                                    # from the back of the map to the front
                q, h = up[j]; col = pal[self.col[j]]
                if q <= 0: continue
                p = np.stack([L[j].real, L[j].imag], 1); at = lambda dy: [np.int32(np.round((p - [0, dy]) * 16))]
                for dy in np.arange(0, h, 1.5): cv2.fillPoly(fill, at(dy), tuple(int(v * q * .46) for v in col[::-1]), cv2.LINE_AA, 4)
                cv2.fillPoly(fill, at(h), tuple(int(v * q * .95) for v in col[::-1]), cv2.LINE_AA, 4); cv2.polylines(fill, at(h), True, tuple(int(20 + v * .45) for v in bg[::-1]), 2, cv2.LINE_AA, 4)
        for j in vis:
            own = j == self.me; col = pen if own else tuple(.55 * p_ + .45 * q_ for p_, q_ in zip(pen, pal[self.col[j]])); m = max(2, int(s[j] * NP)); st = max(1, int(1.5 / max(.2, zm * self.size[j] / 160))) if not own else 1; c.new_path(); c.move_to(L[j, 0].real, L[j, 0].imag)
            for q in L[j, st:m:st]: c.line_to(q.real, q.imag)
            c.line_to(P[j, -1].real, P[j, -1].imag); c.close_path() if s[j] >= 1 else None; k_ = 1 - done; c.set_source_rgba(col[0] / 255, col[1] / 255, col[2] / 255, k_); c.set_line_width(lw * (1 if own else .82)); c.stroke() if done < .6 else c.new_path()
            if gone > 0:
                for q in range(NC):
                    if R[j, q] < 1.5: continue
                    m_ = min(1, q / 26); cc = [(c1[v] * (1 - m_) + c2[v] * m_) / 255 for v in range(3)]; c.new_path(); c.arc(P[j, q].real, P[j, q].imag, float(R[j, q]), 0, 6.2832); c.set_source_rgba(*cc, (.72 if own else .50) * gone * (.8 + .35 * kick)); c.set_line_width(1.2 + 1.7 * big); c.stroke()
                c.new_path(); c.move_to(P[j, 0].real, P[j, 0].imag); [c.line_to(p.real, p.imag) for p in P[j, 1:]]; c.set_source_rgba(1, 1, 1, .6 * gone); c.set_line_width(1.1 + 1.3 * big); c.stroke(); c.new_path(); c.arc(P[j, -1].real, P[j, -1].imag, 3.2 + 7 * big + (1 + 5 * big) * kick, 0, 6.2832); c.set_source_rgba(1, 1, 1, gone); c.fill()
        sf.flush(); top = A[..., :3]; al = A[..., 3:].astype('f4') / 255; small = cv2.resize(top, (W // 4, H // 4), interpolation=cv2.INTER_AREA); glow = cv2.resize(cv2.addWeighted(cv2.GaussianBlur(small, (0, 0), 4), .6 * (1 - .8 * done), cv2.GaussianBlur(small, (0, 0), 16), .75 * (1 - .8 * done), 0), (W, H), interpolation=cv2.INTER_LINEAR); base = np.full((H, W, 3), bg[::-1], np.uint8)
        if done > 0:
            f = fill.max(-1, keepdims=True) > 0; base = np.where(f, np.maximum(fill, base), base); sh = cv2.resize(cv2.GaussianBlur(cv2.resize(fill, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 22), (W, H)); base = np.where(f, base, cv2.add(base, (sh * .38).astype(np.uint8)))
        out = cv2.add(base, glow).astype('f4') * (1 - al) + top; out = np.clip(out, 0, 255).astype(np.uint8); return self.words(out[..., ::-1], t, done)

    def words(self, img, t, done):
        from PIL import Image, ImageDraw, ImageFont
        if not hasattr(self, 'fn'): fd = os.path.join(os.path.dirname(HERE), 'fonts'); p = sorted((f for f in os.listdir(fd) if 'Montserrat' in f and 'Bold' in f), key=lambda f: 'ExtraBold' not in f)[0]; self.fn = [ImageFont.truetype(os.path.join(fd, p), s) for s in (74, 44, 28)]
        im = Image.fromarray(np.ascontiguousarray(img)); d = ImageDraw.Draw(im); edge = tuple(int(v * .8) for v in self.ink[0]); tx = lambda y, s, f: d.text((W / 2, y), s, font=self.fn[f], fill=(255, 255, 255), anchor='mm', stroke_width=6, stroke_fill=edge); u = t / self.D
        if done < .5: tx(268, 'what is it drawing?' if self.count(t) < 2 else 'what are they drawing?', 0); n = self.count(t); tx(352, '1 pen' if n < 2 else '%d pens' % n, 1)
        else: tx(268, '48 pens, one map', 0); tx(352, '%s circles' % format(48 * NC, ','), 1)
        d.text((W / 2, 1500), '%s - Close Quarters' % self.song['title'], font=self.fn[2], fill=(196, 196, 214), anchor='mm'); return np.asarray(im)

    def count(self, t):
        """How many of the pens are in the frame now."""
        zm, onpen, away = self.cam(t); s = self.along(t); tip = self.path[self.me, min(NP - 1, int(s[self.me] * NP))]; foc = (tip * onpen + self.c0[self.me] * (1 - onpen)) * (1 - away) + complex(W / 2, 945) * away; p = (self.path[np.arange(len(s)), np.minimum(NP - 1, (s * NP).astype(int))] - foc) * zm + complex(W / 2, 960); n = int(((np.abs(p.real - W / 2) < W / 2) & (np.abs(p.imag - H / 2) < H / 2)).sum()); self.most = max(getattr(self, 'most', 1), n); return self.most


def area(q): p = np.array(q, float); return .5 * float((p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum())


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); R = Run(song_dir, seed)
    if '--frames' in sys.argv:
        ims = [cv2.resize(R.frame(min(R.n - 1, int(x))), (360, 640), interpolation=cv2.INTER_AREA) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; cv2.imwrite(out, np.hstack(ims)[..., ::-1]); print('sheet', out, 'frames', R.n, 'drop', round(R.D, 2), 'song', round(R.t0, 2), K.record()['knobs']); return
    vid = out[:-4] + '.v.mp4'; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '15', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    for i in range(R.n): p.stdin.write(np.ascontiguousarray(R.frame(i)).tobytes())
    p.stdin.close(); p.wait(); PT.mux(vid, song_dir, R.t0, R.n / FPS, out); os.remove(vid)
    json.dump(dict(K.record(), plan=dict(t0=round(R.t0, 3), drop=round(R.td, 3), t1=round(R.t0 + R.dur, 3))), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


if __name__ == '__main__': main()
