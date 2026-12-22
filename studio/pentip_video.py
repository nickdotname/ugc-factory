#!/usr/bin/env python3
"""fourier.reveal, style `pentip` (2026-12-21): you ride on the tip of the pen. Hundreds of circles, each turning at its own
steady speed, stand on each other's rims; the last one holds the pen. The camera starts right on it, where nothing can be
recognised, and backs away the whole time while the pen speeds up, until the one line it has been drawing is a face.

    python studio/pentip_video.py SONG_DIR SEED OUT.mp4 [--frames a,b,c]    (CQ_WINDOW="t0,t1")

Why: `portrait` (the reference's own mechanic) keeps the drawing small in the middle of a dark page; here the circles fill the
frame from the first one, the question is answered by the picture itself, and it never says who it is (no name anywhere).
The line: studio/csviz/faces (line art of CC0 / public-domain paintings), one closed path, its Fourier series sorted by size.
Knobs: work (whose face; SUBJECT), ink (the colours)."""
import json, math, os, random, subprocess, sys
import numpy as np, cv2, cairocffi as cairo
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'csviz'), os.path.join(HERE, 'mathviz')]
import knobs as K, lineart, pagetake as PT

W, H, FPS = 1080, 1920, 30
MAXS, ZOOM, RUSH = 14.5, 17.0, 6.6                 # seconds; how near it starts; how much the pen speeds up
NC = 700                                            # circles that are really added up and drawn
INKS = {'gold': ((9, 12, 26), (92, 190, 255), (168, 110, 255), (255, 214, 120)), 'mint': ((6, 18, 22), (80, 240, 200), (70, 140, 255), (255, 244, 214)),
        'rose': ((20, 8, 24), (255, 120, 190), (130, 110, 255), (255, 232, 170)), 'fire': ((20, 9, 8), (255, 150, 70), (255, 70, 110), (255, 246, 220))}
BOX = (120, 430, 960, 1390)
FONT = os.path.join(os.path.dirname(HERE), 'fonts')
smooth = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(min(1, max(0, (x - a) / (b - a))))


class Run:
    def __init__(self, song_dir, seed):
        r = random.Random(seed * 7919 + 211); works = [w['key'] for w in json.load(open(os.path.join(HERE, 'csviz', 'portraits.json')))]
        self.work = K.pick('work', works, r); self.ink = INKS[K.pick('ink', list(INKS), r)]
        song = PT.song_of(song_dir); w = os.environ.get('CQ_WINDOW'); t0, t1 = (float(x) for x in w.split(',')) if w else (30.0, 44.0)
        bt = [b for b in song['beat_times'] if b >= t0 - .01]; self.t0 = bt[0]; n = int((min(t1, self.t0 + MAXS) - self.t0) / (bt[4] - bt[0])) or 1
        self.dur = bt[min(4 * n, len(bt) - 1)] - self.t0; self.n = int(self.dur * FPS); self.beats = np.array(bt) - self.t0; self.song = song
        z, jump = lineart.from_drawing(os.path.join(HERE, 'csviz', 'faces', self.work.replace(':', '_') + '.png')); x0, y0, x1, y1 = BOX
        sc = min((x1 - x0) / np.ptp(z.real), (y1 - y0) / np.ptp(z.imag)); z = (z - complex(z.real.min() + np.ptp(z.real) / 2, z.imag.min() + np.ptp(z.imag) / 2)) * sc + complex((x0 + x1) / 2, (y0 + y1) / 2)
        N = len(z); F = np.fft.fft(z) / N; fr = np.fft.fftfreq(N, 1 / N); o = np.argsort(-np.abs(F[1:]))[:NC] + 1
        self.c0, self.a, self.f = F[0], F[o], fr[o]; keep = np.zeros(N, bool); keep[o] = True; keep[0] = True
        self.path = np.fft.ifft(np.where(keep, F, 0)) * N; self.N = N                       # what the circles really draw
        d = np.abs(np.diff(z, append=z[:1])); self.lift = jump | np.roll(jump, -1) | (d > 14)
        self.f0 = cairo.ToyFontFace('Montserrat') if False else None

    def at(self, u):                                 # u: 0..1 through the clip -> (how far along the line, the zoom)
        v = min(1, u / .84); s = (math.exp(RUSH * v) - 1) / (math.exp(RUSH) - 1); z = math.exp(math.log(ZOOM) * (1 - smooth(.10, .86, u))); return s, z

    def frame(self, i):
        u = i / max(1, self.n - 1); s, zm = self.at(u); bg, c1, c2, pen = self.ink; t = i / FPS
        k = np.searchsorted(self.beats, t + 1e-6) - 1; kick = math.exp(-5 * (t - self.beats[k])) if k >= 0 else 0
        idx = min(self.N - 1, int(s * (self.N - 1))); th = 2 * np.pi * (s * (self.N - 1)) / self.N
        pts = self.c0 + np.concatenate([[0], np.cumsum(self.a * np.exp(1j * self.f * th))]); tip = pts[-1]
        mid = complex(W / 2, 960); q = smooth(1.0, 3.2, zm); foc = tip * q + mid * (1 - q); C_ = complex(W / 2, 960)
        X = lambda p: (p - foc) * zm + C_
        A = np.zeros((H, W, 4), np.uint8); sf = cairo.ImageSurface.create_for_data(memoryview(A.reshape(-1)), cairo.FORMAT_ARGB32, W, H, W * 4); c = cairo.Context(sf)
        rgb = lambda k_, al=1: (k_[0] / 255, k_[1] / 255, k_[2] / 255, al)
        gone = 1 - smooth(.84, .90, u); P, R = X(pts), np.abs(self.a) * zm
        # the circles: big ones cool, small ones warm
        n = len(R)
        if gone > 0:
            for j in range(n):
                if R[j] < 1.6: continue
                ctr = P[j]; far = abs(ctr - C_)
                if far - R[j] > 1150 or far + 1150 < R[j]: continue
                m = min(1, j / 160); col = [c1[q_] * (1 - m) + c2[q_] * m for q_ in range(3)]; al = (.62 if R[j] > 9 else .5) * gone * (.8 + .35 * kick)
                c.new_path(); c.arc(ctr.real, ctr.imag, float(R[j]), 0, 6.2832); c.set_source_rgba(*rgb(col, min(1, al))); c.set_line_width(2.6 if R[j] > 26 else 1.7); c.stroke()
            c.new_path(); c.move_to(P[0].real, P[0].imag)
            for p in P[1:]: c.line_to(max(-9000, min(9000, p.real)), max(-9000, min(9000, p.imag)))
            c.set_source_rgba(1, 1, 1, .55 * gone); c.set_line_width(2.2); c.stroke()
        # the line so far, only what is in the frame
        q_ = X(self.path[:idx + 1]); vis = (np.abs(q_.real - W / 2) < W) & (np.abs(q_.imag - H / 2) < H); lw = 2.6 + 5.2 * min(1, (zm - 1) / 8)
        step = max(1, int((idx + 1) / 14000)); c.new_path(); down = False
        for m in range(0, idx + 1, step):
            if not vis[m] or self.lift[m]: down = False; continue
            if down: c.line_to(q_[m].real, q_[m].imag)
            else: c.move_to(q_[m].real, q_[m].imag); down = True
        c.line_to(P[-1].real, P[-1].imag) if down else None
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_source_rgba(*rgb(pen)); c.set_line_width(lw); c.stroke()
        if gone > 0: c.arc(P[-1].real, P[-1].imag, 9 + 7 * kick, 0, 6.2832); c.set_source_rgba(1, 1, 1, gone); c.fill()
        sf.flush(); L = A[..., :3]                                                          # premultiplied BGRA over the page
        small = cv2.resize(L, (W // 4, H // 4), interpolation=cv2.INTER_AREA); g = cv2.GaussianBlur(small, (0, 0), 5); g2 = cv2.GaussianBlur(small, (0, 0), 18)
        glow = cv2.resize(cv2.addWeighted(g, .75 + .35 * kick, g2, .9, 0), (W, H), interpolation=cv2.INTER_LINEAR)
        out = cv2.add(cv2.add(np.full((H, W, 3), bg[::-1], np.uint8), glow), L)
        return self.words(out, u, zm)

    def words(self, img, u, zm):
        from PIL import Image, ImageDraw, ImageFont
        if not hasattr(self, 'fn'):
            fs = [f for f in os.listdir(FONT) if 'Montserrat' in f and ('ExtraBold' in f or 'Bold' in f)]; p = os.path.join(FONT, sorted(fs, key=lambda f: 'ExtraBold' not in f)[0]); self.fn = [ImageFont.truetype(p, s) for s in (74, 40, 28)]
        im = Image.fromarray(img[..., ::-1].copy()); d = ImageDraw.Draw(im); tx = lambda y, s, f, a=255: d.text((W / 2, y), s, font=self.fn[f], fill=(255, 255, 255), anchor='mm', stroke_width=5, stroke_fill=tuple(int(v * .8) for v in self.ink[0]))
        if u < .84: tx(262, 'who is it drawing?', 0)
        tx(340 if u < .84 else 262, '%d circles, one line' % NC, 1)
        tx(1500, '♪ %s  -  Close Quarters' % self.song['title'], 2) if False else d.text((W / 2, 1500), '%s - Close Quarters' % self.song['title'], font=self.fn[2], fill=(190, 196, 214), anchor='mm')
        return np.asarray(im)


def main():
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3]); R = Run(song_dir, seed)
    if '--frames' in sys.argv:
        ims = [cv2.resize(R.frame(min(R.n - 1, int(x))), (360, 640), interpolation=cv2.INTER_AREA) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; cv2.imwrite(out, np.hstack(ims)[..., ::-1]); print('sheet', out, R.n, R.N, K.record()['knobs']); return
    vid = out[:-4] + '.v.mp4'; p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', vid], stdin=subprocess.PIPE)
    for i in range(R.n): p.stdin.write(R.frame(i).tobytes())
    p.stdin.close(); p.wait(); PT.mux(vid, song_dir, R.t0, R.n / FPS, out); os.remove(vid)
    json.dump(dict(K.record(), plan=dict(t0=round(R.t0, 3), t1=round(R.t0 + R.dur, 3))), open(out[:-4] + '.json', 'w')); print('done', out, K.record()['knobs'])


if __name__ == '__main__': main()
