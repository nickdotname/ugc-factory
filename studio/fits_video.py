#!/usr/bin/env python3
"""earth.data.live, style `fits`: what fits inside Africa? Countries lift off, fly over the globe and land inside
another one at their true size (2026-12-21).

    python studio/fits_video.py SONG_DIR SEED OUT.mp4                 (CQ_WINDOW="t0,t1")
    python studio/fits_video.py SONG_DIR SEED SHEET.png --frames 0,150,300

One camera, no cut, and the map only ever gains things: the mechanic of the biggest posts among the map pages looked at
for the 2026-12-21 review (one place in one flat colour from frame 0, then something added every few seconds, nothing
taken away). A country lands on a bar line about every 2-3 s, then the small ones come quicker; the bar underneath says
how full the host is.

Real: borders and areas are Natural Earth 1:50m (public domain), the ground is NASA's Blue Marble. A country moves as a
rigid shape over the sphere, so nothing is stretched: that is its size next to the host's. Where each one lands was
worked out once by scripts/pack_fits.py (studio/data/fits.json); none overlaps another or the edge by more than 3 % of
itself. Countries go largest first. Subjects avoid places at war.
Knobs: host (the subject), inks. No cut, no war topic, no voice."""
import json, math, os, random, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
for p in (HERE, os.path.join(HERE, 'mathviz'), os.path.join(REPO, 'scripts')): sys.path.insert(0, p)
import knobs as K
import beat as audio
import pack_fits as PF

W, H, FPS = 1080, 1920, 30; audio.FPS = FPS
TW, TH = 8192, 4096; CY = 850
ZOOM = {'africa': (560, 690), 'australia': (720, 1330), 'brazil': (700, 1330), 'usa': (720, 1230)}      # the globe's radius in pixels, first and last
INKS = {'pop': dict(host=(226, 52, 62), set=[(255, 205, 40), (40, 196, 255), (120, 230, 90), (255, 128, 40), (186, 120, 255), (255, 120, 190), (60, 226, 196), (250, 246, 236)]),
        'cool': dict(host=(28, 96, 226), set=[(255, 214, 64), (255, 98, 110), (90, 236, 170), (255, 150, 60), (240, 150, 255), (250, 246, 236), (120, 224, 255), (190, 255, 110)])}
FADE = 9


def smooth(u): u = min(1.0, max(0.0, u)); return u * u * u * (u * (6 * u - 15) + 10)


def between(R, u):
    """The rotation u of the way from none to R, turning at one rate about one axis."""
    a = math.acos(min(1.0, max(-1.0, (np.trace(R) - 1) / 2)))
    if a < 1e-6: return np.eye(3)
    k = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * math.sin(a)); X = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); a *= u
    return np.eye(3) + math.sin(a) * X + (1 - math.cos(a)) * X @ X


def tex(v):
    """Unit vectors (..., 3) -> pixel coordinates on the equirectangular texture."""
    return ((np.arctan2(v[..., 1], v[..., 0]) / (2 * np.pi) + .5) * TW - .5).astype(np.float32), ((.5 - np.arcsin(np.clip(v[..., 2], -1, 1)) / np.pi) * TH - .5).astype(np.float32)


class Shape:
    """Some rings drawn on their own stretch of the texture: fill and edge."""
    def __init__(self, rings, wd):
        P = [np.stack([(np.asarray(r, float)[:, 0] / 360 + .5) * TW, (.5 - np.asarray(r, float)[:, 1] / 180) * TH], 1) for r in rings]; A = np.concatenate(P)
        self.x0, self.y0 = int(A[:, 0].min()) - 24, int(A[:, 1].min()) - 24; w, h = int(A[:, 0].max()) - self.x0 + 24, int(A[:, 1].max()) - self.y0 + 24
        Q = [np.round((p - (self.x0, self.y0)) * 16).astype(np.int32) for p in P]; self.fill, self.edge = np.zeros((h, w), np.float32), np.zeros((h, w), np.float32)
        cv2.fillPoly(self.fill, Q, 1.0, cv2.LINE_8, 4); cv2.polylines(self.edge, Q, True, 1.0, wd, cv2.LINE_8, 4)
        self.fill, self.edge = cv2.GaussianBlur(self.fill, (0, 0), .9), cv2.GaussianBlur(self.edge, (0, 0), .9)

    def at(self, mx, my, which='fill'): return cv2.remap(getattr(self, which), mx - self.x0, my - self.y0, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)


def font(size, bold=True):
    p = os.path.join(REPO, 'fonts', 'Montserrat-ExtraBold.ttf' if bold else 'Figtree.ttf'); return ImageFont.truetype(p, size)


class Video:
    def __init__(self, song_dir, seed, t0):
        import soundfile as sf
        r = random.Random(seed * 7919 + 5); self.slug = os.path.basename(os.path.normpath(song_dir)); doc = self._doc()
        self.key = K.pick('host', sorted(doc['subjects']), r); self.inks = K.pick('inks', sorted(INKS), r); self.S = doc['subjects'][self.key]; ink = INKS[self.inks]
        with open(os.path.join(song_dir, 'song.json'), encoding='utf-8') as fh: song = json.load(fh)
        self.pieces = sorted(self.S['pieces'], key=lambda p: -p['km2']); n = len(self.pieces); spb = 60 / song['tempo']; big = min(5, n - 2)
        step = next(b for b in (4, 8, 16) if b * spb >= 2.1); quick = next(b for b in (1, 2, 4, 8) if b * spb >= .85); land = [step * (k + 1) for k in range(big)]; land += [land[-1] + quick * (k + 1) for k in range(n - big)]
        nb = int(math.ceil(land[-1] + 2.6 / spb)); dur = sf.info(os.path.join(song_dir, 'master.ogg')).duration; last = math.floor((audio.beat_of_time(song, dur) - nb - 1) / 4) * 4
        b0 = max(0, min(int(math.ceil(audio.beat_of_time(song, t0) / 4 - 1e-6) * 4), last)); self.t0, self.t1 = audio.time_of_beat(song, b0), audio.time_of_beat(song, b0 + nb); self.n = int(round((self.t1 - self.t0) * FPS))
        self.land = [int(round((audio.time_of_beat(song, b0 + x) - self.t0) * FPS)) for x in land]; self.go = [max(10, f - int(min(1.75, (step if k < big else 2 * quick) * spb * .85) * FPS)) for k, f in enumerate(self.land)]; self.go[0] = 12      # the first one is off the ground before a thumb moves
        a = audio.load(self.slug, self.t0, self.t1); self.kick = audio.hits(a['kicks'], self.n, 7.0) if len(a.get('kicks', [])) else np.zeros(self.n)
        self.credit = '%s \u2014 %s' % (song.get('title', self.slug), song.get('artist', 'Close Quarters')); World = PF.world()
        for k, p in enumerate(self.pieces):
            p['R'] = np.array(p['R'], float); u, _, v = np.linalg.svd(p['R']); p['R'] = u @ v; rings = PF.parts(p['key'], World); p['shape'] = Shape(rings, 5); p['mid'] = PF.centre(rings); p['col'] = np.array(ink['set'][k % len(ink['set'])], np.float32)
        self.B = PF.basis(np.array(self.S['centre'], float)); self.base = self.ground(ink['host'], World); self.done = 0; self.r0, self.r1 = ZOOM[self.key]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); self.px, self.py = xx - W / 2, CY - yy

    @staticmethod
    def _doc():
        with open(PF.OUT, encoding='utf-8') as fh: return json.load(fh)

    def ground(self, col, World):
        """NASA's map, turned down, with the host in its one colour and a white edge."""
        import earthdata
        p = os.path.join(earthdata.CACHE, 'map_day.jpg')
        if not os.path.exists(p):
            try: p = earthdata.pull().get('map_day.jpg', p)
            except Exception as e: print('no NASA map (%s)' % e)
        if not os.path.exists(p): print('not rendered: NASA\'s map is not here'); raise SystemExit(3)
        im = cv2.resize(cv2.imread(p)[..., ::-1], (TW, TH), interpolation=cv2.INTER_CUBIC).astype(np.float32); self.lum = im.mean(2)
        g = self.lum[..., None]; out = (im * .62 + g * .38) * .84 + np.array((4, 10, 22), np.float32)
        rings = [r for c in self.S['host'] for r in PF.parts(c, World, self.key == 'africa')]
        P = [np.round(np.stack([(np.asarray(r, float)[:, 0] / 360 + .5) * TW, (.5 - np.asarray(r, float)[:, 1] / 180) * TH], 1) * 16).astype(np.int32) for r in rings]
        m = np.zeros((TH, TW), np.uint8); cv2.fillPoly(m, P, 1, cv2.LINE_8, 4); m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); e = cv2.dilate(m, np.ones((9, 9), np.uint8)) - m; glow = cv2.GaussianBlur(cv2.dilate(m, np.ones((25, 25), np.uint8)).astype(np.float32), (0, 0), 16)[..., None]
        out += glow * (1 - m[..., None]) * np.array(col, np.float32) * .5; fm = cv2.GaussianBlur(m.astype(np.float32), (0, 0), .9)[..., None]; out = out * (1 - fm) + fm * self.tinted(np.array(col, np.float32), self.lum); ee = cv2.GaussianBlur(e.astype(np.float32), (0, 0), .9)[..., None] * .95
        return out * (1 - ee) + 255 * ee

    @staticmethod
    def tinted(col, lum): return col * (.80 + .28 * np.clip((lum[..., None] - 60) / 150, -.4, 1))      # the land's own relief under one flat colour

    def settle(self, p):
        """Paint a landed country into the texture for good."""
        q = p['R'] @ p['mid']; cx, cy = tex(q[None])[0][0], tex(q[None])[1][0]; hw, hh = int(1500 * math.sqrt(p['km2'] / 1e7) + 260), int(1100 * math.sqrt(p['km2'] / 1e7) + 220); x0, x1, y0, y1 = max(0, int(cx) - hw), min(TW, int(cx) + hw), max(0, int(cy) - hh), min(TH, int(cy) + hh)
        lo, la = np.meshgrid(((np.arange(x0, x1) + .5) / TW - .5) * 2 * np.pi, (.5 - (np.arange(y0, y1) + .5) / TH) * np.pi); v = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1) @ p['R']
        mx, my = tex(v); f, e = p['shape'].at(mx, my)[..., None], p['shape'].at(mx, my, 'edge')[..., None]; t = self.tinted(p['col'], cv2.remap(self.lum, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)); z = self.base[y0:y1, x0:x1]; z[:] = z * (1 - f) + t * f; z[:] = z * (1 - e * .9) + np.array((16, 14, 26), np.float32) * e * .9

    def radius(self, i): return self.r0 + (self.r1 - self.r0) * smooth(i / (.62 * self.n))

    def sphere(self, R):
        x, y = self.px / R, self.py / R; rr = x * x + y * y; z = np.sqrt(np.maximum(0, 1 - rr)); return np.stack([z, x, y], -1) @ self.B.T.astype(np.float32), rr, z

    def raw(self, i):
        if self.done > sum(f <= i for f in self.land): self.base = self.clean.copy(); self.done = 0
        if not hasattr(self, 'clean'): self.clean = self.base.copy()
        while self.done < len(self.pieces) and self.land[self.done] <= i: self.settle(self.pieces[self.done]); self.done += 1
        R = self.radius(i); v, rr, z = self.sphere(R); mx, my = tex(v); img = cv2.remap(self.base, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP); a = 1 / R
        air = [(k, p) for k, p in enumerate(self.pieces) if self.go[k] <= i < self.land[k]]; act = []
        for k, p in air:
            u = (i - self.go[k]) / (self.land[k] - self.go[k]); h = .085 * math.sin(math.pi * min(1, u * 1.02)) ** .8; act.append((k, p, between(p['R'], smooth(u)), h, u))
        for k, p, Q, h, u in act:                                                    # shadows under everything in the air
            sx, sy = tex(v @ Q.astype(np.float32)); s = cv2.GaussianBlur(p['shape'].at(sx + 60 * h / .085 * .35, sy - 60 * h / .085 * .3), (0, 0), 2 + 90 * h)[..., None]; img *= 1 - .55 * s * (rr < 1)[..., None]
        shade = (.62 + .46 * np.clip(.32 * -self.px / R + .42 * self.py / R + .84 * z, 0, 1))[..., None]; inside = np.clip((1 - np.sqrt(rr)) * R / 1.6, 0, 1)[..., None]; rim = np.exp(-np.abs(np.sqrt(rr) - 1) * R / 46)[..., None]
        img = img * shade * inside + rim * np.array((70, 140, 255), np.float32) * (.55 * inside + .8 * (1 - inside))
        for k, p, Q, h, u in act:
            q, r2, z2 = self.sphere(R * (1 + h)); mx, my = tex(q @ Q.astype(np.float32)); f = (p['shape'].at(mx, my) * (r2 < 1))[..., None]; e = (p['shape'].at(mx, my, 'edge') * (r2 < 1))[..., None]; t = self.tinted(p['col'], cv2.remap(self.lum, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)) * 1.06; img = img * (1 - f) + t * f; img = img * (1 - e) + 255 * e
        if self.done and i - self.land[self.done - 1] < 14:                                  # the one that has just landed keeps a white edge for a moment
            p = self.pieces[self.done - 1]; mx, my = tex(v @ p['R'].astype(np.float32)); e = p['shape'].at(mx, my, 'edge')[..., None] * math.exp(-(i - self.land[self.done - 1]) / 5); img = img * (1 - e) + 255 * e
        return self.words(np.clip(img, 0, 255).astype(np.uint8), i, R, act)

    def words(self, img, i, R, act):
        im = Image.fromarray(img); top = Image.new('L', (1, H), 0); top.putdata([int(225 * max(0, 1 - max(0, y - 200) / 260)) if y < 470 else int(215 * min(1, max(0, (y - 1240) / 130))) for y in range(H)]); im.paste((4, 8, 18), (0, 0), top.resize((W, H))); d = ImageDraw.Draw(im)
        def text(x, y, s, size, col=(255, 255, 255), bold=True, wide=960, stroke=0, anchor='mm'):
            f = font(size, bold)
            while d.textlength(s, font=f) > wide and f.size > 14: f = font(f.size - 2, bold)
            d.text((x, y), s, font=f, fill=col, anchor=anchor, stroke_width=stroke, stroke_fill=(10, 10, 20))
        def spot(p, Q, h=0.0):
            q = self.B.T @ (Q @ p['mid']); return W / 2 + q[1] * R * (1 + h), CY - q[2] * R * (1 + h), q[0]
        def label(p, x, y): text(x, y, p['name'].replace(', lower 48', '').upper().replace('UNITED KINGDOM', 'UK'), int(np.clip(math.sqrt(p['km2']) / PF.ER * R * .24, 21, 62)), wide=max(76, math.sqrt(p['km2']) / PF.ER * R * .95), stroke=4)
        gone = self.go[0] + .22 * (self.land[0] - self.go[0])                                  # its name is out of the way before the first one arrives
        if i < gone + 8: x = smooth((gone + 8 - i) / 8); q = self.B.T @ np.array(self.S['centre']); text(W / 2 + q[1] * R, CY - q[2] * R, self.S['name'], int(104 * max(.05, x)), stroke=5, wide=640) if x > .1 else None
        for k, p in enumerate(self.pieces[:self.done]): label(p, *spot(p, p['R'])[:2])
        for k, p, Q, h, u in act:
            x, y, z = spot(p, Q, h)
            if z > .15: label(p, x, y)
        full = sum(p['km2'] for p in self.pieces[:self.done]) / self.S['km2']; end = i >= self.land[-1] + 8
        text(W / 2, 262, 'WHAT FITS INSIDE', 56); text(W / 2, 336, self.S['name'] + '?', 84, INKS[self.inks]['set'][0])
        text(W / 2, 1352, ('%d countries, and %d%% still empty' % (len(self.pieces), round(100 * (1 - full)))) if end else ('%d %s' % (self.done, 'country' if self.done == 1 else 'countries')) if self.done else 'at their true size', 50)
        x0, x1 = 150, W - 150; d.rounded_rectangle((x0, 1394, x1, 1418), 12, fill=(44, 52, 76)); x = x0
        for p in self.pieces[:self.done]: w = (x1 - x0) * p['km2'] / self.S['km2']; d.rectangle((x, 1396, x + w - 2, 1416), fill=tuple(int(c) for c in p['col'])); x += w
        text(W / 2, 1450, 'borders and areas: Natural Earth. ground: NASA Blue Marble', 24, (176, 186, 210), False); f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 26); d.text((W / 2, 1486), '\u266a ' + self.credit, font=f, fill=(214, 220, 236), anchor='mm'); return np.asarray(im).copy()

    def frame(self, i):
        f = self.raw(i); k = i - (self.n - FADE)
        if k < 0: return f
        u = (k + 1) / (FADE + 1); return (f * (1 - u) + self.first * u).astype(np.uint8)

    def render(self, out):
        self.first = self.raw(0).astype(np.float32)
        if '--frames' in sys.argv:
            fs = [int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')]; print(self.key, self.n, 'frames, landings', self.land); ims = [Image.fromarray(self.frame(min(f, self.n - 1))).resize((540, 960), Image.LANCZOS) for f in fs]; sheet = Image.new('RGB', (540 * len(ims), 960))
            for j, im in enumerate(ims): sheet.paste(im, (540 * j, 0))
            sheet.save(out); print('sheet', out); return
        tmp = out[:-4] + '.part.mp4'; p = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (W, H), '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-crf', os.environ.get('CQ_CRF', '19'), '-maxrate', '10M', '-bufsize', '20M', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        for i in range(self.n): p.stdin.write(self.frame(i).tobytes())
        p.stdin.close(); p.wait(); aud = out[:-4] + '.m4a'; audio.audio_clip(self.slug, self.t0, self.t1, aud); r = subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', tmp, '-i', aud, '-map', '0:v', '-map', '1:a', '-c', 'copy', '-shortest', '-movflags', '+faststart', out]); os.remove(tmp); os.remove(aud)
        if r.returncode: sys.exit('mux failed')
        with open(out[:-4] + '.json', 'w') as fh: json.dump(dict(K.record(), plan=dict(t0=self.t0, t1=self.t1, host=self.key, pieces=[q['name'] for q in self.pieces], landings=self.land)), fh)
        print('done', out, K.record()['knobs'])


if __name__ == '__main__':
    w = os.environ.get('CQ_WINDOW'); Video(sys.argv[1], int(sys.argv[2]), float(w.split(',')[0]) if w else 23.0).render(sys.argv[3])
