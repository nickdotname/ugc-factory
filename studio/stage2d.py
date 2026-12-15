"""A show in pixel line art, seen from behind the band: a dark stage, three players in outline, a crowd to the horizon,
a truss and beams (studio/breakdown_video.py draws its videos with it).

The look is measured from the reel it answers (docs/brain/styles.md, breakdown): four fifths of the frame under 40 of
255, one line colour on navy, one accent colour at a time, a crowd that moves by a pixel, and a camera that moves when
the part of the song changes. Everything is drawn again each frame at the camera's zoom, so a line is one pixel wide at
any distance; nothing is a scaled bitmap.

    S = Stage(seed); img = S.draw(cam=(zoom, fx, fy), t=..., state)        -> uint8 (H, W, 3)

state: dict(accent=(r, g, b), bob=0..1, sway=-1..1, up=0..1 (share of arms in the air), jump=0..1, beams=0..1,
            fan=radians, drum=0..1 (the kit is hit), kick=0..1, bass=0..1 (a note sounds), voice=0..1,
            tag=None | ('DRUMS' | 'BASS' | 'VOCALS', 0..1 how far it has drawn in))
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 360, 270
SKY0, SKY1 = (9, 11, 26), (22, 27, 62)             # top of the sky, at the horizon
FILL_FAR, FILL_NEAR = (13, 16, 36), (15, 18, 38)
LINE_FAR, LINE_NEAR = (40, 50, 92), (86, 102, 160)
BODY, EDGE = (17, 20, 40), (184, 204, 246)         # the players: flat, outlined
HORIZON, FLOOR = 84.0, 262.0                       # where the crowd starts and ends, at zoom 1
ROWS = 34
PLAYERS = {'BASS': (86.0, 266.0), 'DRUMS': (180.0, 268.0), 'VOCALS': (276.0, 266.0)}   # each player's hips (seen from the waist up, like someone standing behind them)
SPOTS = {'DRUMS': 180.0, 'BASS': 110.0, 'VOCALS': 250.0}                                # where the camera goes for each
TAGS = {'DRUMS': ((207.0, 226.0), (30, -72)), 'BASS': ((33.0, 194.0), (14, -50)), 'VOCALS': ((247.0, 182.0), (-46, -26))}  # what a tag points at, and where it sits from there


def lerp(a, b, t): return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


class Stage:
    def __init__(self, seed, font=None):
        r = random.Random(seed); self.people = []
        for j in range(ROWS):                                                   # back to front
            t = j / (ROWS - 1); y = HORIZON + (FLOOR - HORIZON) * t ** 1.55; w = 3.2 + 17.5 * t ** 1.45
            x = -90.0 + r.uniform(0, w)
            while x < W + 90:
                self.people.append((j, t, x, y + r.uniform(-0.6, 0.6) * (1 + 2 * t), w * r.uniform(0.9, 1.1), r.random(), r.random(), r.uniform(0, 6.28)))
                x += w * r.uniform(0.98, 1.3)
        self.stars = [(r.uniform(-60, W + 60), r.uniform(0, HORIZON - 6), r.random()) for _ in range(120)]
        self.cache = {}; self.font = font or ImageFont.load_default()
        self.sky = np.zeros((H, W, 3), np.float32)

    # ---- one member of the crowd, as a tiny picture: (mask of its body, mask of its outline), by width and pose
    def sprite(self, w, pose):
        key = (w, pose)
        if key in self.cache: return self.cache[key]
        h = int(round(w * 1.25)) + (int(round(w * 0.4)) if pose else 0) + 2; top = h - int(round(w * 1.25)) - 1
        body = Image.new('L', (w + 2, h), 0); line = Image.new('L', (w + 2, h), 0); b, l = ImageDraw.Draw(body), ImageDraw.Draw(line)
        cx = (w + 1) / 2.0; hr = max(1.0, w * 0.24); hy = top + hr + 0.5; sh = top + hr * 2 + 0.5       # head radius, its centre, where the shoulders start
        if w <= 4:                                                              # far away: an arch and a dot
            b.rectangle((1, top + 1, w, h), fill=255); l.line((1, h, 1, top + 2), fill=255); l.line((w, h, w, top + 2), fill=255); l.line((2, top + 1, w - 1, top + 1), fill=255)
        else:
            pts = [(1, h), (1, sh + w * 0.22), (1 + w * 0.2, sh), (w - w * 0.2, sh), (w, sh + w * 0.22), (w, h)]
            b.polygon(pts, fill=255); l.line(pts, fill=255)
            b.ellipse((cx - hr, hy - hr, cx + hr, hy + hr), fill=255); l.ellipse((cx - hr, hy - hr, cx + hr, hy + hr), outline=255)
            if pose:                                                            # an arm in the air (1: its right, 2: both)
                for sx in ((1,) if pose == 1 else (-1, 1)):
                    x0 = cx + sx * w * 0.36; x1 = cx + sx * w * 0.52; y1 = max(1, top - w * 0.3)
                    l.line((x0, sh + 1, x1, y1), fill=255)
                    if w >= 9: l.line((x0 - sx, sh + 1, x1 - sx, y1), fill=255); b.line((x0, sh + 1, x1, y1), fill=255)
        out = (np.asarray(body) > 0, np.asarray(line) > 0); self.cache[key] = out
        return out

    def project(self, cam, x, y):
        z, fx, fy = cam
        return (x - fx) * z + W / 2.0, (y - fy) * z + H / 2.0

    # ---- the frame
    def draw(self, cam, t, st):
        z = cam[0]; acc = np.array(st.get('accent', (255, 255, 255)), np.float32)
        img = np.zeros((H, W, 3), np.float32)
        _, hy = self.project(cam, 0, HORIZON); hy = int(np.clip(hy, 0, H))
        ys = np.arange(H, dtype=np.float32)[:, None, None]
        g = np.clip(ys / max(1.0, float(hy)), 0, 1) ** 1.6
        img[:] = np.array(SKY0, np.float32) + (np.array(SKY1, np.float32) - np.array(SKY0, np.float32)) * g
        for x, y, tw in self.stars:                                             # stars, a few of them breathing
            sx, sy = self.project(cam, x, y)
            if 0 <= sx < W and 0 <= sy < hy:
                img[int(sy), int(sx)] = 70 + 70 * tw * (0.6 + 0.4 * math.sin(t * 1.3 + tw * 40))
        im = Image.fromarray(img.astype(np.uint8)); d = ImageDraw.Draw(im)
        # the truss: two rails and a zigzag, sloping a little like a thing seen from below
        tr = lambda x: self.project(cam, x, 18 + (x - 180) * -0.035)
        tr2 = lambda x: self.project(cam, x, 27 + (x - 180) * -0.035)
        col = (46, 54, 98)
        d.line((*tr(-80), *tr(440)), fill=col); d.line((*tr2(-80), *tr2(440)), fill=col)
        for k in range(-8, 44):
            d.line((*tr2(k * 12), *tr(k * 12 + 6)), fill=col); d.line((*tr(k * 12 + 6), *tr2(k * 12 + 12)), fill=col)
        img = np.asarray(im).astype(np.float32)
        # the beams: fans of thin lines from three lamps, added as light so they never cover a line
        bm = float(st.get('beams', 0.0))
        if bm > 0.02:
            lay = Image.new('L', (W, H), 0); dl = ImageDraw.Draw(lay); fan = float(st.get('fan', 0.0))
            for li, lx in enumerate((62.0, 180.0, 298.0)):
                ox, oy = self.project(cam, lx, 23 + (lx - 180) * -0.035)
                for q in range(-2, 3):
                    a = math.pi / 2 + (1 - li) * 0.42 + q * 0.085 + 0.35 * math.sin(fan + li * 2.1) ; L = 330 * z
                    dl.line((ox, oy, ox + math.cos(a) * L, oy + math.sin(a) * L), fill=255)
            m = np.asarray(lay, np.float32)[..., None] / 255.0
            fade = np.clip(1.25 - ys / H, 0.25, 1.0)                            # brightest at the lamp
            img = np.clip(img + m * fade * acc * (0.16 + 0.34 * bm), 0, 255)
        # the crowd, back to front
        bob, sway, up, jump = (float(st.get(k, 0.0)) for k in ('bob', 'sway', 'up', 'jump'))
        for j, tt, x, y, w0, pose_r, amp_r, ph in self.people:
            w = int(round(w0 * z))
            if w < 2: continue
            sx, sy = self.project(cam, x + sway * (0.6 + 2.2 * tt) * math.sin(ph * 0.3 + 0.9), y)
            if sx < -w or sx > W + w or sy < -2 or sy - w * 2.4 > H: continue
            arms = 0
            if pose_r < up and w >= 5: arms = 2 if (pose_r * 7.3) % 1 < 0.45 else 1
            lag = 0.06 * tt + 0.05 * amp_r                                      # the front rows a moment later than the back: a ripple, not a block
            dy = -(bob * (0.7 + 0.6 * amp_r) + jump * (1.2 + 2.2 * tt) * (0.6 + 0.8 * amp_r)) * z
            body, line = self.sprite(w, arms); sh, sw = body.shape
            x0 = int(round(sx - sw / 2.0)); y0 = int(round(sy + dy)) - sh + int(round(w * 0.9))
            xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + sw), min(H, y0 + sh)
            if xa >= xb or ya >= yb: continue
            bs = body[ya - y0:yb - y0, xa - x0:xb - x0]; ls = line[ya - y0:yb - y0, xa - x0:xb - x0]
            reg = img[ya:yb, xa:xb]
            near = max(0.0, 1.0 - max(0.0, tt - 0.6) / 0.4 * 0.86)           # the last rows before the stage sink into its shadow
            reg[bs] = lerp(FILL_FAR, FILL_NEAR, tt)
            lc = np.array(lerp(LINE_FAR, LINE_NEAR, tt), np.float32) * near
            reg[ls] = lc + (acc - lc) * (0.22 * up if arms else 0.0)            # raised arms pick up the colour of the moment
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        self.band(d, cam, t, st)
        if st.get('tag'): self.tag(d, cam, st['tag'][0], st['tag'][1], tuple(int(c) for c in acc))
        return np.asarray(im)

    # ---- the three players, from behind: flat shapes with one outline
    def shape(self, d, cam, pts, fill=BODY, edge=EDGE, closed=True):
        p = [self.project(cam, x, y) for x, y in pts]
        if fill is not None: d.polygon(p, fill=fill)
        d.line(p + ([p[0]] if closed else []), fill=edge)

    def stroke(self, d, cam, pts, width, edge=EDGE, fill=BODY):
        """A thick outlined line (an arm, a neck, a stand): the outline colour drawn wide, the body colour inside it."""
        p = [self.project(cam, x, y) for x, y in pts]; w = max(1, int(round(width * cam[0])))
        d.line(p, fill=edge, width=w + 2, joint='curve'); d.line(p, fill=fill, width=w, joint='curve')

    def person(self, d, cam, P, nod=0.0, edge=EDGE, seated=False):
        """A back, shoulders, a neck and a head, in the player's own coordinates (P)."""
        top = -40 if seated else -44
        self.shape(d, cam, P([(-9.5, 4), (-10.5, top + 14), (-13, top + 6 + nod), (-8, top + 1 + nod), (-3, top + nod), (3, top + nod), (8, top + 1 + nod), (13, top + 6 + nod), (10.5, top + 14), (9.5, 4)]), edge=edge)
        self.shape(d, cam, P([(-2.6, top + nod + 0.5), (-2.6, top - 3 + nod), (2.6, top - 3 + nod), (2.6, top + nod + 0.5)]), edge=edge, closed=False)
        (wx, wy), = P([(0, top - 8 + nod)]); cx, cy = self.project(cam, wx, wy); r = 6.2 * self._sc * cam[0]
        d.ellipse((cx - r, cy - r * 1.08, cx + r, cy + r * 1.08), fill=BODY, outline=edge)
        return top

    def band(self, d, cam, t, st):
        acc = tuple(int(c) for c in st.get('accent', (255, 255, 255))); z = cam[0]
        drum, kick, bass, voice = (float(st.get(k, 0.0)) for k in ('drum', 'kick', 'bass', 'voice'))
        mix = lambda a, b, u: lerp(a, b, max(0.0, min(1.0, u)))
        def local(bx, by, sc):                                                  # a player's own coordinates: origin at the hips, one unit = sc pixels
            self._sc = sc
            return lambda pts: [(bx + x * sc, by + y * sc) for x, y in pts]
        def oval(P, x, y, rw, rh, sc, fill, edge):
            (wx, wy), = P([(x, y)]); px, py = self.project(cam, wx, wy)
            d.ellipse((px - rw * sc * z, py - rh * sc * z, px + rw * sc * z, py + rh * sc * z), fill=fill, outline=edge)
        dim = (96, 110, 162)
        # the backline: a cabinet behind each standing player gives the stage its weight
        for bx, wide in ((22.0, 34), (338.0, 34)):
            self.shape(d, cam, [(bx - wide / 2, 232), (bx + wide / 2, 232), (bx + wide / 2, 280), (bx - wide / 2, 280)], fill=(13, 15, 31), edge=dim)
            for cy in (246, 266):
                px, py = self.project(cam, bx, cy); r = 8 * z; d.ellipse((px - r, py - r, px + r, py + r), outline=(64, 76, 122))
        # --- the bass, on the left: the neck runs up and out to the left
        sc = 1.7; P = local(*PLAYERS['BASS'], sc); e = mix(EDGE, acc, bass); pe = mix(EDGE, acc, 0.45 * bass); nod = 1.0 * bass
        top = self.person(d, cam, P, nod=nod, edge=pe)
        self.shape(d, cam, P([(-2, -17), (9, -22), (15, -7), (5, -1), (-3, -6)]), edge=e)                          # its body, at his right hip
        self.stroke(d, cam, P([(3, -14 + nod), (-30, -41 + nod)]), 2.4 * sc, edge=e)                                # the neck
        self.shape(d, cam, P([(-30, -42.5 + nod), (-37, -46 + nod), (-35.5, -50 + nod), (-28.5, -45.5 + nod)]), edge=e)   # the head of it
        self.stroke(d, cam, P([(-12, top + 8 + nod), (-18, -24 + nod), (-21, -33 + nod)]), 3.6 * sc, edge=pe)       # the left arm, on the neck
        self.stroke(d, cam, P([(12, top + 8 + nod), (15, -20 + nod), (8, -12)]), 3.6 * sc, edge=pe)                 # the right arm, at the strings
        # --- the drums, in the middle
        sc = 1.55; P = local(*PLAYERS['DRUMS'], sc); hit = mix(EDGE, acc, drum); kk = mix(EDGE, acc, kick)
        for x in (-34, 36): self.shape(d, cam, P([(x, -42), (x, 6)]), fill=None, edge=dim, closed=False)           # the cymbal stands
        oval(P, 0, -10, 17 * (1 + 0.05 * kick), 17 * (1 + 0.05 * kick), sc, (12, 14, 30), kk)                      # the kick drum, seen past him
        oval(P, 0, -10, 12, 12, sc, (12, 14, 30), mix((54, 64, 108), acc, kick))
        top = self.person(d, cam, P, nod=1.0 * max(drum, kick), seated=True)
        oval(P, -34, -43, 15, 3.8, sc, (14, 17, 34), hit); oval(P, 36, -46, 17, 4.2, sc, (14, 17, 34), hit)        # the cymbals
        oval(P, -17, -27, 10, 3.4, sc, (14, 17, 34), hit); oval(P, 18, -27, 10, 3.4, sc, (14, 17, 34), hit)        # the toms
        sd = 3.5 * drum                                                         # the arms and sticks come down on a hit
        self.stroke(d, cam, P([(-12, top + 8), (-19, -31 + sd)]), 3.4 * sc); self.shape(d, cam, P([(-19, -31 + sd), (-25, -41 + sd * 2.2)]), fill=None, closed=False)
        self.stroke(d, cam, P([(12, top + 8), (20, -31 + sd)]), 3.4 * sc); self.shape(d, cam, P([(20, -31 + sd), (28, -42 + sd * 2.2)]), fill=None, closed=False)
        # --- the voice, on the right: a mic on a stand, a guitar neck out to the right
        sc = 1.7; P = local(*PLAYERS['VOCALS'], sc); e = mix(EDGE, acc, voice); pe = mix(EDGE, acc, 0.45 * voice); nod = -1.0 * voice
        self.shape(d, cam, P([(-17, 6), (-17, -47)]), fill=None, edge=dim, closed=False)
        top = self.person(d, cam, P, nod=nod, edge=pe)
        oval(P, -17, -49.5, 2.3, 3.1, sc, BODY, e)
        self.stroke(d, cam, P([(-2, -14), (31, -39)]), 2.2 * sc)                                                    # the guitar's neck
        self.shape(d, cam, P([(31, -40.5), (37, -43.5), (38.5, -39.5), (32.5, -37)]), edge=EDGE)
        self.stroke(d, cam, P([(-12, top + 8 + nod), (-17, -30), (-16.5, -42)]), 3.6 * sc, edge=pe)                 # the left arm, up at the mic
        self.stroke(d, cam, P([(12, top + 8 + nod), (17, -25), (20, -31)]), 3.6 * sc, edge=pe)                      # the right arm, on the neck
        if voice > 0.15:                                                        # the voice leaving the mic: three small arcs
            (wx, wy), = P([(-17, -49.5)]); px, py = self.project(cam, wx, wy)
            for k in range(3):
                rr = (6 + 5 * k) * z; a0 = 200 - 6 * k
                if voice > 0.2 + 0.2 * k: d.arc((px - rr, py - rr, px + rr, py + rr), a0, a0 + 60 + 6 * k, fill=mix((60, 70, 110), acc, voice))

    def tag(self, d, cam, name, u, acc):
        """A label on a leader line, like a note on a drawing: the dot on the thing, then the line, then the box."""
        (tx, ty), (ox, oy) = TAGS[name]; ax, ay = self.project(cam, tx, ty); bx, by = ax + ox, ay + oy
        bx = min(max(bx, 26), W - 26); by = min(max(by, 12), H - 12)
        u1 = min(1.0, u / 0.5); d.ellipse((ax - 1, ay - 1, ax + 1, ay + 1), fill=acc)
        d.line((ax, ay, ax + (bx - ax) * u1, ay + (by - ay) * u1), fill=acc)
        if u > 0.5:
            tw = int(d.textlength(name, font=self.font)); x0 = int(bx - (tw / 2 + 5) if ox < 0 else bx - (tw / 2 + 5)); y0 = int(by - 6)
            d.rectangle((x0, y0, x0 + tw + 9, y0 + 12), fill=(10, 12, 26), outline=acc); d.text((x0 + 5, y0 + 1), name, font=self.font, fill=acc)
