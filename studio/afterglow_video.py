#!/usr/bin/env python3
"""A frozen place in the wrong colours; stare at the dot; on the song's drop it starts to MOVE, and you see it in its true colours though the
film is black and white (@eye.trick.lab, style `afterglow`, the 3D successor of `stare` colour).

    python studio/afterglow_video.py SONG_DIR SEED OUT.mp4        (CQ_WINDOW="t0,t1" picks the stretch of the song)
    python studio/afterglow_video.py SONG_DIR SEED SHEET.png --frames 0,150,340,420,560

  0 to ~11 s   the still inducing picture (studio/stare/adapt.py computes it from the film's own true colours), the count at the dot, on the beat
  the drop     black and white (R = G = B in every pixel, from the film's lightness) and everything moves; nothing to read for a bar
  a bar later  one true line, close under the dot so it can be read without looking away; two bars later "now look around": the colours slide
               off with your eyes, and the codes of three points are read off the running picture
Places (the subject): lagoon (the sun is only in the colours you stare at: there is none in the film), carousel (starts turning), reef, twin
(left and right are one film in the mirror; you see a day and a sunset). An afterimage stays put on the eye, so the places are built with
colours that keep their positions while they move; the inducer aims at the colours of the first seconds, not of one frame.
The dot is at DOT in every frame. One switch, one soft fade back at the end: nothing flickers. Always the song without its vocal, the drums
held low until the drop (stare's mix). Knobs: place, line. Exits 3 without Blender (bpy) or without stems. Tests: tests/test_afterglow.py."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, d) for d in ('spheres', 'realkit', 'stare')]
from drop import *
from onewait import W, H, font, HEAD, MONO, main
import numpy as np, cv2
from PIL import Image, ImageDraw
import film, voice
import adapt as A

DOT = (540, 930); GO = .25                   # GO: seconds it takes to come up to speed
PLACES = {'lagoon': dict(rate=2, pts=((170, 520), (830, 640), (640, 1330))), 'carousel': dict(rate=1, loop=72, pts=((160, 560), (540, 690), (880, 1330))),
          'reef': dict(rate=2, pts=((200, 520), (880, 690), (300, 1330))), 'twin': dict(rate=1, pts=((150, 560), (929, 560), (150, 1330), (929, 1330)))}
LINES = ['eyes on the dot.\nit moves at zero.', 'look at the dot.\nwait for zero.', 'stay on the dot\nuntil it moves.']
SAY = {'lagoon': 'there is no sun\nin this film.', 'carousel': 'this film is\nblack and white.', 'reef': 'this film is\nblack and white.', 'twin': 'left and right are\nthe same grey film.'}
END = {'lagoon': 'now look around.\nno sun, no colour.', 'carousel': 'now look around.\nit was always grey.', 'reef': 'now look around.\nit was always grey.', 'twin': 'now look around.\nboth sides are grey.'}
SUN = (*DOT, 150)


def sunlit(c, Y):
    """The lagoon's colours with a low sun round the dot and its glow, which the film does not have."""
    h, w = Y.shape; k = w / W; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); d = np.hypot(xx - SUN[0] * k, yy - SUN[1] * k) / k; gold = A.opp(np.uint8([[[255, 160, 0]]]))[0, 0, 1:]
    disc = np.clip((SUN[2] - d) / 14 + .5, 0, 1); return c * (1 - disc[..., None]) + gold * 1.15 * disc[..., None], disc


def between(a, b, u=.5):
    """The picture between two pictures of a slow film (dense optical flow, half size)."""
    g = [cv2.cvtColor(cv2.resize(x, (W // 2, H // 2), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY) for x in (a, b)]; D = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); f = cv2.resize(D.calc(g[0], g[1], None), (W, H)) * 2
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); m = lambda x, k: cv2.remap(x, xx + f[..., 0] * k, yy + f[..., 1] * k, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); return cv2.addWeighted(m(a, -u), 1 - u, m(b, 1 - u), u, 0)


class Video(Drop):
    STYLE, AFTER = 'afterglow', 9.4

    def lead(self, spb): return max(8, 4 * round(11 / spb / 4))

    def plan(self, r):
        if not voice.stems_of(self.song_dir): print('not rendered: no stems for an instrumental (%s)' % self.slug); sys.exit(3)
        self.place = K.pick('place', list(PLACES), r); self.P = PLACES[self.place]; self.line = LINES[K.pick('line', [0, 1, 2], r)]; bar = self.beatf(self.leadn + 4) - self.beatf(self.leadn); s = json.load(open(os.path.join(self.song_dir, 'song.json')))
        bars = max(3, int(self.AFTER * FPS / bar)); at = lambda b: int(round(self.beatf(self.leadn + b))); self.n = at(4 * bars); self.t1 = self.t0 + self.n / FPS; self.step = 2 if self.beatf(2) > .8 * FPS else 4
        self.say, self.end = (at(4), at(8)) if bar > 1.9 * FPS else (at(6), at(12)); self.tags = [at(b) for b in ((10, 11, 12, 13) if bar > 1.9 * FPS else (14, 15, 16, 17))]
        self.switch, self.stems_start = self.land, float(s.get('stems_start_sec') or 0); self.pics = None; self.facts = dict(getattr(self, 'facts', {}), stare=round(self.land / FPS, 1), caption='black and white; the colours are an afterimage')

    # ---- the film
    def plate(self, i):
        """Which picture of the film (30 a second) frame i shows: it comes up to speed in a moment."""
        s = (i - self.land) / FPS; k = int(round((s - GO * (1 - np.exp(-s / GO))) * FPS)); return k % self.P['loop'] if 'loop' in self.P else k

    def shoot(self, need):
        q = self.P['rate']; k = sorted({j for p in need for j in ((p, ) if p % q == 0 else (p - p % q, p - p % q + q))} | set(self.early())); res = [W // 2 if self.place == 'twin' else W, H]
        S = [('a%04d' % j, j / FPS, 100 if j == 0 else 67, 24 if j == 0 else 10) for j in k]; job = dict(place=self.place, look='day', seed=11, res=res); self.film = film.Film('afterglow_scene.py', job, S)
        if self.place == 'twin': self.dusk = film.Film('afterglow_scene.py', dict(job, look='dusk'), [('d%04d' % j, j / FPS, 100 if j == 0 else 34, 24 if j == 0 else 10) for j in self.early()])

    def early(self): return [j - j % self.P['rate'] for j in range(0, 60, 12)]      # the first two seconds, when the afterimage is strongest

    def raw(self, j, f=None):
        a = (f or self.film).raw(('d%04d' if f else 'a%04d') % j); w = W // 2 if self.place == 'twin' else W
        return a if a.shape[1] == w else film.crisp(cv2.resize(a, (w, H), interpolation=cv2.INTER_CUBIC), .35)

    def true(self, k):
        """Picture k of the film in its true colours (twin: its left half; the right is its mirror)."""
        q = self.P['rate']; j = k - k % q; a = self.raw(j)
        if k % q: a = between(a, self.raw(j + q), (k % q) / q)
        return np.hstack([a, a[:, ::-1]]) if self.place == 'twin' else a

    def aim(self):
        """The colours to be seen: half the frozen picture's, half the mean of the first seconds, nearer ones counting more."""
        J = self.early(); w = np.exp(-np.array(J) / FPS / 1.5); w = w / w.sum(); mean = lambda f: .5 * A.opp(self.raw(0, f))[..., 1:] + .5 * sum(a * A.opp(self.raw(j, f))[..., 1:] for a, j in zip(w, J)); c = mean(None)
        if self.place == 'twin': c = np.concatenate([c, mean(self.dusk)[:, ::-1]], 1)
        return c.astype(np.float32)

    def rewind(self):
        if self.pics: return
        i = [min(int(x), self.n - 1) if int(x) >= 0 else self.n + int(x) for x in sys.argv[sys.argv.index('--frames') + 1].split(',')] if '--frames' in sys.argv else range(self.n)
        self.shoot({self.plate(k) for k in i if k >= self.land}); t = self.true(0); c = self.aim(); dark = None
        if self.place == 'lagoon': c, dark = sunlit(c, t[..., 0])
        self.target = c; a, b = A.inducer(t, c, keep=(.90, 1.0))
        if dark is not None:      # the sun: the blue whose afterimage is gold (the model: 162 146 44 on this grey), darker than the sky round it
            d = dark[..., None]; a, b = (np.round(x * (1 - d) + np.array(q, np.float32) * d).astype(np.uint8) for x, q in ((a, (22, 132, 240)), (b, (0, 130, 255))))
        self.pics = a, b

    def grey(self, i): return A.grey(self.true(self.plate(i)))

    # ---- frame by frame
    def text(self, d, s, y, size, a=1.0, fill=(255, 255, 255)):
        f = font(HEAD, size); d.multiline_text((W / 2, y), s, font=f, fill=fill + (int(255 * a),), anchor='mm', align='center', spacing=12, stroke_width=5, stroke_fill=(16, 16, 16, int(235 * a)))

    def picture(self, i):
        if self.pics is None: self.rewind()
        x, y = DOT; stare = i < self.land
        if stare:
            img = cv2.addWeighted(self.pics[0], 1 - i / self.land, self.pics[1], i / self.land, 0); u = i / (3.2 * FPS)
            if u < 1: z = 1 + .035 * (1 - ease(u)); img = cv2.warpAffine(img, np.float32([[z, 0, x * (1 - z)], [0, z, y * (1 - z)]]), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        else: img = self.grey(i)
        lay = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(lay); k = float(self.kick[min(i, len(self.kick) - 1)])
        if stare:
            b = next(j for j in range(self.leadn) if i < round(self.beatf(j + 1))); left = (self.leadn - b + self.step - 1) // self.step; R = 56 + 4 * k      # the count sits on the dot, so counting never moves the eyes
            d.ellipse([x - R, y - R, x + R, y + R], fill=(12, 12, 12, 255)); d.arc([x - 70, y - 70, x + 70, y + 70], -90, -90 + 360 * i / self.land, fill=(255, 255, 255, 255), width=7); d.text((x, y), str(left), font=font(HEAD, 68), fill=(255, 255, 255, 255), anchor='mm')
            a = min(1.0, (4.2 * FPS - i) / 12)
            if a > 0: self.text(d, self.line, 300, 78, a)
        else:
            R = 12 + 3 * k; d.ellipse([x - R - 4, y - R - 4, x + R + 4, y + R + 4], fill=(255, 255, 255, 255)); d.ellipse([x - R, y - R, x + R, y + R], fill=(12, 12, 12, 255))
            if self.say <= i < self.end: self.text(d, SAY[self.place], y + 150, 62, min(1, (i - self.say + 1) / 6))
            if self.end <= i < self.n - 12:
                self.text(d, END[self.place], 300, 74, min(1, (i - self.end + 1) / 6))
                for q, (px, py) in enumerate(self.P['pts']):
                    if i < self.tags[q]: continue
                    v = img[py, px]; assert v[0] == v[1] == v[2]; s = '#%02X%02X%02X' % tuple(v); w = 104; d.line([(px, py), (px, py + 46)], fill=(255, 255, 255, 255), width=4); d.rounded_rectangle([px - w, py + 46, px + w, py + 116], 16, fill=(16, 16, 16, 240)); d.text((px, py + 81), s, font=font(MONO, 38), fill=(255, 255, 255, 255), anchor='mm'); d.ellipse([px - 11, py - 11, px + 11, py + 11], fill=tuple(int(c) for c in v) + (255,), outline=(255, 255, 255, 255), width=4)
        d.text((W / 2, 1500), self.credit, font=font(MONO, 26), fill=(255, 255, 255, 235), anchor='mm', stroke_width=3, stroke_fill=(16, 16, 16, 200)); return np.asarray(Image.alpha_composite(Image.fromarray(img).convert('RGBA'), lay).convert('RGB'))

    def model(self):
        """What the adaptation model makes of this very pair of pictures: strength, share of right colours, angle; also two seconds in."""
        self.rewind(); f = lambda a: cv2.resize(a, (W // 3, H // 3), interpolation=cv2.INTER_AREA); I = f(self.pics[1]); t = f(self.true(0)); T = self.land / FPS; o = {}
        o['at 0 s'] = A.check(t, A.seen(I, A.grey(t), T), f(self.target)); j = self.early()[-1]; m = f(self.true(j)); c = None
        if self.place == 'twin': r = self.raw(j, self.dusk); c = f(np.concatenate([A.opp(self.raw(j))[..., 1:], A.opp(r)[:, ::-1, 1:]], 1).astype(np.float32))
        o['at %.1f s' % (j / FPS)] = A.check(m, A.seen(I, A.grey(m), T, j / FPS), c); return o

    def record(self):
        rec = super().record(); rec['plan']['model'] = self.model(); rec['knobs']['audio'] = 'instrumental'; rec['menu']['audio'] = ['instrumental']; rec['lines'] = dict(line=self.line, say=SAY[self.place], end=END[self.place]); return rec

    def render(self, out):
        import stare_video
        def clip(slug, t0, t1, to):
            if not stare_video.Video.sound(self, to): sys.exit('instrumental mix failed')
        audio.audio_clip = clip; super().render(out); print('model', self.model())
        if '--view' in sys.argv: Image.fromarray(A.out(A.seen(self.pics[1], A.grey(self.true(0)), self.land / FPS))).resize((360, 640), Image.LANCZOS).save(sys.argv[sys.argv.index('--view') + 1])      # the model's guess at what is seen, for the sheet only


if __name__ == '__main__': main(Video, (20.0, 46.0))
