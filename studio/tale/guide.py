"""`guide`: a museum's audio guide. White wall, oak floor, three oil paintings (bottle green, vermilion, a grey-green sea). The paintings are really
painted: every picture inside a frame is laid down in brush strokes (class Oil), the wall is not. Then the sea gets out, and the wall is."""
import math, cv2, numpy as np
from . import kit as k
from .kit import Pen, W, H, clamp, ease, lerp, ramp, back, out

SERIF, ITAL, SANS = 'Fraunces.ttf', 'Fraunces-Italic.ttf', 'Inter-Medium.otf'
WALL, FLOOR, GOLD, GILT, INKC = '#ECE7DD', '#B98B5A', '#B8883A', '#E9C978', '#2B2521'


class Oil:
    """Turns a flat picture into paint. Every pixel belongs to one stroke of a hidden map; a stroke takes the colour under its middle, a little off,
    and has bristle marks and a thick edge that catch the light. Three maps take turns, so the paint is alive."""
    def __init__(self, seed=0, n=((46, 4200), (24, 15000), (12, 26000))):
        self.maps = []
        for m in range(3):
            r = np.random.RandomState(seed * 10 + m); cx = np.zeros((H, W), np.int16); cy = np.zeros((H, W), np.int16); height = np.zeros((H, W), 'f4'); tint = np.zeros((H, W), 'f4'); fine = np.zeros((H, W), np.uint8); field = k.noise(seed + 3, 260, octaves=2) * 1.5
            for li, (size, cnt) in enumerate(n):
                L, B = int(size * 2.6), size; yy, xx = np.mgrid[-B:B + 1, -L:L + 1].astype('f4'); stamps = []
                for a in range(24):
                    q = a / 24 * math.pi; R = int(math.hypot(L, B)) + 2; Y, X = np.mgrid[-R:R + 1, -R:R + 1].astype('f4'); u = X * math.cos(q) + Y * math.sin(q); v = -X * math.sin(q) + Y * math.cos(q)
                    br = r.uniform(.3, 1, 2 * B + 9).astype('f4'); lim = L * .8 * (.75 + .25 * br[np.clip((v + B + 4).astype(int), 0, 2 * B + 8)]); mask = (np.abs(v) < B * .52) & (np.abs(u) < lim)
                    ht = br[np.clip((v * 1.0 + B + 4).astype(int), 0, 2 * B + 8)] * .5 + .5 * np.exp(-((np.abs(v) - B * .47) / 2.2) ** 2) + .3 * (u / L); stamps.append((R, mask, ht.astype('f4')))
                for x, y, t, j in zip(r.randint(0, W, cnt), r.randint(0, H, cnt), r.normal(0, 1, cnt), range(cnt)):
                    R, mask, ht = stamps[int((field[y, x] + .25 * t) / math.pi * 24) % 24]; x0, y0, x1, y1 = max(0, x - R), max(0, y - R), min(W, x + R + 1), min(H, y + R + 1); s = (slice(y0, y1), slice(x0, x1)); q = mask[y0 - y + R:y1 - y + R, x0 - x + R:x1 - x + R]
                    if li == 2 and t > .1: continue                              # the smallest strokes do not cover everything
                    cx[s][q] = x; cy[s][q] = y; tint[s][q] = t; height[s][q] = ht[y0 - y + R:y1 - y + R, x0 - x + R:x1 - x + R][q]; fine[s][q] = li
            h = cv2.GaussianBlur(height, (0, 0), .9); light = (np.roll(h, 2, 0) - h) * .9 + (np.roll(h, 2, 1) - h) * .5
            self.maps.append((np.clip(cy, 0, H - 1).astype(np.int32) * W + np.clip(cx, 0, W - 1), tint[..., None] * .030, light[..., None] * .30))

    def paint(self, img, i):
        """img: float BGR 0..1 -> the same in oil. Where the drawing is detailed, some of it is kept, as a painter would."""
        idx, tint, light = self.maps[i % 3]; o = cv2.GaussianBlur(img, (0, 0), 5).reshape(-1, 3)[idx]; g = cv2.GaussianBlur(img, (0, 0), 2.2); d = np.abs(img - cv2.GaussianBlur(img, (0, 0), 14)).sum(-1); m = np.clip((cv2.GaussianBlur(d, (0, 0), 5) - .16) * 3.2, 0, .82)[..., None]
        return np.clip((o * (1 - m) + g * m) * (1 + tint) + light, 0, 1)


OIL = None


def woman(p, t, look, mouth=0., lid=0., lean=0., smile=0.):
    """Number twelve, about 1000 x 1300, centred."""
    p.ink('#24402F'); p.c.paint()
    for i in range(9): p.oval(-420 + i * 110, -420 + 60 * math.sin(i * 2.1), 210, 330, 20 * i).fill(('#2E5038', '#1C3327', '#3A5B3B')[i % 3], .55)
    s = 1 + .22 * lean
    with p.at(0, 120 * lean, 0, s):
        p.soft([(-250, -60), (-290, -330), (-150, -520), (40, -550), (220, -470), (290, -250), (250, 60), (170, 240), (-190, 240)]).fill('#2A1712')
        p.soft([(-560, 760), (-470, 400), (-240, 270), (0, 330), (240, 270), (470, 400), (560, 760)]).fill('#C8371F'); p.soft([(-430, 760), (-330, 480), (-150, 330), (-60, 760)]).fill('#E4552F', .8); p.soft([(160, 330), (330, 440), (440, 760), (260, 760)]).fill('#8E2114', .8)
        p.soft([(-90, 120), (90, 120), (100, 270), (170, 330), (0, 430), (-170, 330), (-100, 270)]).fill('#D9A27C'); p.soft([(20, 150), (92, 130), (100, 270), (60, 330)]).fill('#A96C50', .75)
        p.soft([(-190, -160), (-160, -340), (0, -410), (160, -340), (190, -160), (170, 30), (80, 170), (0, 205), (-80, 170), (-170, 30)], k=1).fill('#EBBE97')
        p.soft([(70, -380), (170, -320), (192, -150), (170, 40), (80, 168), (20, 196), (110, 40), (120, -150)]).fill('#C98A65', .8); p.oval(-110, 30, 62, 44).fill('#E58A6C', .75); p.oval(112, 30, 50, 42).fill('#C96A52', .7)
        p.soft([(-196, -120), (-205, -330), (-60, -440), (90, -440), (205, -320), (196, -110), (150, -270), (20, -340), (-110, -290)], k=.9).fill('#2A1712')
        for q in (-1, 1):
            x, y = q * 82, -88
            with p: p.soft([(x - 62, y + 6), (x - 20, y - 40), (x + 30, y - 38), (x + 62, y + 4), (x + 22, y + 32), (x - 24, y + 32)]).clip(); p.ink('#F6EEDC'); p.c.paint(); p.oval(x + 27 * look[0], y - 2 + 15 * look[1], 33, 35).fill('#3D5A34'); p.oval(x + 27 * look[0], y - 2 + 15 * look[1], 18, 20).fill('#120D0A'); p.oval(x + 27 * look[0] - 9, y - 13 + 15 * look[1], 8).fill('#FFFDF2'); (lid > 0) and p.box(x - 80, y - 50, 160, 90 * lid).fill('#D9A27C')
            p.soft([(x - 64, y + 6 + 26 * lid), (x - 20, y - 42 + 74 * lid), (x + 30, y - 40 + 72 * lid), (x + 64, y + 4 + 26 * lid)], closed=False).line('#2A1712', 11); p.soft([(x - 62, y - 74 + 8 * q), (x, y - 96), (x + 62, y - 74 - 8 * q)], closed=False).line('#2A1712', 15)
        p.soft([(8, -60), (30, 40), (-12, 52)], closed=False).line('#A96C50', 13)
        m = 26 * mouth; p.soft([(-60, 104 - 8 * smile), (-20, 92 - m * .3), (0, 97 - m * .3), (20, 92 - m * .3), (60, 104 - 8 * smile), (22, 126 + m), (-22, 126 + m)], k=.9).fill('#A32A22')
        if mouth > .12: p.oval(0, 110 + m * .3, 34, 6 + m * .6).fill('#3A0E0C')
        else: p.soft([(-58, 104 - 9 * smile), (0, 109), (58, 104 - 9 * smile)], closed=False).line('#5C1512', 7)
        # the pear
        p.soft([(170, 520), (250, 440), (330, 470), (350, 560), (290, 640), (200, 620)]).fill('#D9A27C'); p.soft([(262, 300), (292, 350), (345, 440), (330, 530), (262, 556), (194, 530), (180, 440), (232, 350)]).fill('#B9B23C'); p.oval(232, 470, 26, 50, 14).fill('#E6DE74', .9); p.c.move_to(262, 304); p.c.curve_to(264, 270, 280, 262, 292, 250); p.line('#4A2F18', 11)
        for i in range(4): p.soft([(178 + i * 6, 500 + i * 34), (250, 486 + i * 36), (300, 506 + i * 34)], closed=False).line('#E3AE88', 32); p.soft([(178 + i * 6, 516 + i * 34), (250, 502 + i * 36), (300, 522 + i * 34)], closed=False).line('#A96C50', 5)


def sea(p, t, h=0., b=0., moon=True):
    """Number thirteen: 1200 x 900 about the middle, the water h higher."""
    p.ink('#C9CDB4'); p.c.paint()
    for i in range(8): p.oval(-560 + i * 170 + 12 * math.sin(t * .5 + i), -330 + 44 * math.sin(i * 1.7), 210, 62).fill(('#E7DFC2', '#AEB79F', '#F0D9A8')[i % 3], .7)
    p.oval(230, -240, 52).fill('#F6E7B4')
    for j in range(9):
        y = -70 + j * 62 - h; a = 14 + j * 7; pts = [(x, y + a * math.sin(x * (.011 - j * .0006) + t * (1.6 + .2 * j) + j * 1.9) - a * .5 * abs(math.sin(x * .02 + t + j))) for x in range(-900, 901, 60)]
        p.soft(pts + [(900, 2400), (-900, 2400)], k=1).fill(('#56766A', '#3F6459', '#6C8B77', '#2F5048', '#4C7265')[j % 5])
        for x in range(-880, 880, 150): q = x + 60 * math.sin(j * 3); p.soft([(q - 46, y + 4 + a * math.sin(q * (.011 - j * .0006) + t * (1.6 + .2 * j) + j * 1.9)), (q, y - 9 + a * math.sin(q * (.011 - j * .0006) + t * (1.6 + .2 * j) + j * 1.9)), (q + 50, y + 5 + a * math.sin((q + 50) * (.011 - j * .0006) + t * (1.6 + .2 * j) + j * 1.9))], closed=False).line('#EDEBD6', 7 + j, .85)


def visitor(p, t, turn=0., nod=0.):
    """Number fourteen, from behind: hair, collar, headphones. turn 1: he has looked round, and his face was never painted in."""
    p.soft([(-520, 900), (-430, 470), (-220, 330), (0, 300), (220, 330), (430, 470), (520, 900)]).fill('#6B5136'); p.soft([(-400, 900), (-330, 520), (-180, 380), (-120, 900)]).fill('#86683F', .8); p.soft([(-170, 330), (0, 290), (170, 330), (120, 400), (-120, 400)]).fill('#4A3524')
    with p.at(0, 14 * nod, 3 * math.sin(t * 1.1) * (1 - turn)):
        p.soft([(-90, 160), (90, 160), (100, 350), (-100, 350)]).fill('#C98A65')
        p.soft([(-190, -60), (-160, -250), (0, -330), (160, -250), (190, -60), (150, 130), (60, 215), (-60, 215), (-150, 130)]).fill('#D9A27C')
        w = 1 - turn
        p.soft([(-205, -40), (-180, -270), (0, -365), (180, -270), (205, -40), (lerp(175, 150, turn), lerp(150, -170, turn)), (lerp(60, 40, turn), lerp(205, -235, turn)), (lerp(-60, -50, turn), lerp(205, -230, turn)), (lerp(-175, -155, turn), lerp(150, -160, turn))]).fill('#4B2C1A')
        for i in range(9): p.soft([(-150 + i * 38, -290 + 10 * abs(i - 4)), (-160 + i * 40 + 10 * math.sin(i), lerp(-60, -240, turn)), (-120 + i * 30, lerp(130, -210, turn))], closed=False).line(('#6B4224', '#3A2013')[i % 2], 16, .8)
        if turn > .25:                                    # where a face goes: a few strokes, all in the right places
            a = ramp(turn, .25, .7); p.oval(-70 * w - 62, -40, 46, 20).fill('#B87858', a); p.oval(-70 * w + 66, -40, 46, 20).fill('#B87858', a); p.oval(-70 * w + 4, 30, 24, 60).fill('#EBBE97', a); p.oval(-70 * w, 120, 62, 13).fill('#B06A54', a)
        p.soft([(-206, -40), (-196, -300), (0, -404), (196, -300), (206, -40)], closed=False).line('#1E1A18', 38); p.soft([(-200, -90), (-188, -290), (0, -394), (120, -350)], closed=False).line('#6E6257', 8)
        for s in (-1, 1): p.box(s * 212 - 46, -120, 92, 210, 44).fill('#C8371F'); p.box(s * 212 - 30, -96, 26, 130, 13).fill('#EE7350')


class Film:
    rate = 12

    def __init__(self, R, B, credit, seed):
        global OIL
        if OIL is None: OIL = Oil()
        self.R, self.B, self.credit = R, B, credit; L = self.L = R.lines
        self.to13 = R.said(2, 'number') - .1; self.hit = B.near(L[2]['b'] + .55) if len(B.t) else L[2]['b'] + .55; self.to14 = L[4]['a'] - .35; self.dur = L[6]['b'] + 1.7
        s = R.said(5, 'now'); self.off = [B.next(s + .1), 0]; self.off[1] = B.next(self.off[0] + .4); self.face = R.said(4, 'notice') + .1
        self.caps = R.caps(900, SERIF, 80, 2); self.caps[0] = (0,) + self.caps[0][1:]
        self.sfx = [('ding', .0, .25), ('water', self.hit - .4, 1.5), ('water', self.hit + 1.2, 1.2), ('drip', self.to13 + 1.6, 1), ('drip', self.to13 + 2.5, .8), ('drip', self.to14 + .9, 1), ('drip', self.to14 + 2.1, .7), ('clunk', self.off[0], 1.3), ('clunk', self.off[1], 1.5), ('thud', self.off[1], .6)]

    def cam(self, t):
        """(x along the wall, zoom): 0 = twelve, 1600 = thirteen, 3200 = fourteen."""
        u = lambda a, b: ease(ramp(t, a, b)); x = 1600 * u(self.to13 - .1, self.to13 + .8) + 1600 * u(self.to14 - .5, self.to14 + .7); z = lerp(1.22, 1.0, out(ramp(t, 0, 1.6)))
        z += .16 * u(self.L[1]['a'] - .2, self.L[1]['b']) * (1 - u(self.to13 - .2, self.to13 + .5)); z += .34 * u(self.hit - .9, self.hit + 1.1) * (1 - u(self.to14 - .5, self.to14 + .4))
        z += .22 * u(self.face - .5, self.L[4]['b']) * (1 - u(self.L[5]['a'] - .3, self.L[5]['a'] + 1.0)); return x, z

    def frame(self, p, cx, cy, w, h, d=44):
        """Gilt."""
        p.box(cx - w / 2 - d - 6, cy - h / 2 - d - 6, w + 2 * d + 12, h + 2 * d + 12).fill('#5E431B'); 
        for i in range(5): q = d * (1 - i / 5); p.box(cx - w / 2 - q, cy - h / 2 - q, w + 2 * q, h + 2 * q).fill((GOLD, GILT, '#8A6224', GOLD, '#5E431B')[i])

    def draw(self, t):
        t = min(t, self.dur - 1e-3); pose = int(t * self.rate); x0, z = self.cam(t); b = self.B.pulse(t); L = self.L; lean = ease(ramp(t, L[1]['a'] - .1, L[1]['a'] + .9)) * (1 - ease(ramp(t, self.to13 - .3, self.to13)))
        wet = clamp(ramp(t, self.hit - .1, self.hit + 1.5)); spill = ease(wet)
        level = lerp(2300, 700, ease(ramp(t, self.hit - .1, self.hit + 1.2))) + 1010 * ease(ramp(t, self.to14 - .6, self.to14 + .8)); level += 12 * math.sin(t * 2)      # where the water stands on the wall, in the wall's own pixels
        at = lambda cx: p.at(540, 860, 0, z)
        p = Pen(WALL); o = Pen(None)                      # the room, and what is paint in it
        def everything(q, painted):
            with q.at(540, 860, 0, z):
                q.c.translate(-x0, -860 + 0)
                if not painted:
                    g = q.box(-900, -900, 5400, 2580).fill(WALL); q.box(-900, 1600, 5400, 1200).fill(FLOOR); q.box(-900, 1560, 5400, 46).fill('#F7F3EA'); q.box(-900, 1602, 5400, 8).fill('#8C6539')
                    for i in range(28): q.c.move_to(-900 + i * 200, 1608); q.c.line_to(-900 + i * 200 + (i - 14) * 60, 2500)
                    q.line('#9C7145', 3)
                for cx, w, h, n in ((0, 780, 1010, '12'), (1600, 860, 700, '13'), (3200, 780, 1010, '14')):
                    if abs(cx - x0) > 1300: continue
                    cy = 760
                    if not painted: self.frame(q, cx, cy, w, h); q.box(cx - 62, cy + h / 2 - 2, 124, 56, 8).both('#E9C978', '#5E431B', 4); q.text(n, cx, cy + h / 2 + 43, 50, SERIF, INKC); continue
                    with q:
                        q.box(cx - w / 2 - 60, cy - h / 2 - 60, w + 120, h + 120).clip()
                        with q.at(cx, cy):
                            if n == '12':
                                speak = self.R.level(t, 'woman'); lk = (math.sin(t * 1.25) * .95, .15) if t < L[1]['a'] - .2 else (.0, -.55 - .2 * math.sin(t * 3)) if t < self.to13 else (.95, 0)
                                if t < .5: lk = (0, .1)
                                q.c.scale(.82, .82); q.c.translate(0, 60); woman(q, t, lk, speak if t < self.to13 + .5 else 0, 1 if 1.35 < t % 3.1 < 1.5 else 0, lean)
                            elif n == '13': sea(q, t, 40 * b + 330 * spill)
                            else: q.c.scale(.8, .8); q.ink('#8FA08A'); q.c.paint(); self.inner(q, t); q.c.translate(0, 190); f = ease(ramp(t, R_ := L[4]['b'] - .55, R_ + .7)); visitor(q, t, f, max(0, math.sin(ramp(t, L[4]['b'] + .5, L[4]['b'] + 1.1) * math.pi * 2)) if f >= 1 else 0)
        everything(p, False); everything(o, True); room = p.bgr().astype('f4') / 255; pic, al = o.layer()
        # the light: from above, falling off to the sides, a shadow under each frame
        yy = np.linspace(0, 1, H, dtype='f4')[:, None, None]; room = room * (1.04 - .20 * yy)
        fs = Pen()
        with fs.at(540, 860, 0, z):
            fs.c.translate(-x0, -860)
            for cx, w, h in ((0, 780, 1010), (1600, 860, 700), (3200, 780, 1010)): fs.box(cx - w / 2 - 50, 760 - h / 2 - 50, w + 100, h + 100).fill('#ffffff')
        sh = cv2.resize(cv2.GaussianBlur(cv2.warpAffine(fs.raw()[::4, ::4, 3], np.float32([[1, 0, 5], [0, 1, 11]]), (W // 4, H // 4)), (0, 0), 10 * z), (W, H)).astype('f4')[..., None] / 255; fr = fs.raw()[..., 3:].astype('f4') / 255
        room = room * (1 - .42 * sh * (1 - fr)); hole = Pen()
        with hole.at(540, 860, 0, z):
            hole.c.translate(-x0, -860)
            for cx, w, h in ((0, 780, 1010), (1600, 860, 700), (3200, 780, 1010)): hole.box(cx - w / 2, 760 - h / 2, w, h - 3).fill('#ffffff')
        inn = hole.raw()[..., 3].astype('f4') / 255 * al[..., 0]; mask = inn.copy(); wide = room * (1 - al) + pic                   # `wide`: the paintings go on under their frames, so a stroke at the edge never picks up gilt
        comp = room * (1 - inn[..., None]) + wide * inn[..., None]
        if t > self.hit - .2:                              # the sea, out of its frame: down the wall in runs, and up from the floor
            w = Pen(); s = lambda x, y: (540 + (x - x0) * z, 860 + (y - 860) * z)
            with w.at(540, 860, 0, z):
                w.c.translate(-x0, -860); r = np.random.RandomState(3); g = ramp(t, self.hit - .2, self.hit + 1.3)
                pts = [(1600 - 415, 1040)]
                for i in range(13): xx = 1600 - 415 + i * 62; dd = 60 + (900 * r.rand() ** 1.4 + 200) * g ** (1 + r.rand()); pts += [(xx + 10, 1090 + dd * .3), (xx + 28, 1100 + dd), (xx + 46, 1095 + dd * .3)]
                w.soft(pts + [(1600 + 415, 1040)], k=.8).fill('#3F6459'); xs = range(int(x0 - 800), int(x0 + 801), 80)
                for j in range(8):
                    a = 16 + 5 * j; ys = [(x, level + j * 120 + a * math.sin(x * .009 + t * (2.1 + .2 * j) + j * 2) - a * .6 * abs(math.sin(x * .017 + t * 1.3 + j))) for x in xs]; w.soft(ys + [(x0 + 900, 4000), (x0 - 900, 4000)]).fill(('#56766A', '#3F6459', '#6C8B77', '#2F5048')[j % 4])
                    for x, y in ys[::2]: w.soft([(x - 44, y + 8), (x, y - 5), (x + 48, y + 9)], closed=False).line('#EDEBD6', 8 + j, .85)
                if level < 1500:
                    for i, (fx, fy, fs_) in enumerate(((-260, 260, 1), (300, 480, 1.3), (-90, 640, .8), (190, 200, .7))):      # what lives in it: pears
                        with w.at(x0 + fx + 40 * math.sin(t * .8 + i), level + fy * .75 + 14 * math.sin(t * 2 + i), 60 + 16 * math.sin(t * 1.4 + i), .8 * fs_): w.soft([(0, -130), (30, -80), (82, 10), (68, 100), (0, 126), (-68, 100), (-82, 10), (-30, -80)]).fill('#B9B23C'); w.oval(-30, 40, 24, 46, 14).fill('#E6DE74', .9); w.c.move_to(0, -128); w.c.line_to(12, -176); w.line('#4A2F18', 11)
            c, a = w.layer(); comp = comp * (1 - a) + c; wide = wide * (1 - a) + c; mask = np.maximum(mask, a[..., 0])
        if t > self.L[5]['a'] - .2: mask = np.maximum(mask, ease(ramp(t, self.L[5]['a'] - .2, self.L[5]['a'] + 1.2)))        # by closing time the whole room is paint
        base = comp if t > self.L[5]['a'] - .2 else wide; img = comp * (1 - mask[..., None]) + OIL.paint(base, pose // 2) * mask[..., None]
        dk = .5 * (t >= self.off[0]) + .3 * (t >= self.off[1])
        if dk: 
            yy2, xx2 = np.mgrid[0:H, 0:W].astype('f4'); spot = np.exp(-(((xx2 - 540) / 430) ** 2 + ((yy2 - 790) / 560) ** 2)); img = img * (1 - dk + .62 * dk * spot[..., None]) * np.array([1.06, 1.0, .93], 'f4')
        # words
        cap = next((c for c in self.caps if c[0] <= t < c[1]), None); tp = Pen(); dark = dk > 0 or self.hit < t < self.to14; 
        if cap:
            f = ITAL if cap[2] == 'woman' else SERIF; col = ('#FFF6E4' if dark else INKC) if cap[2] == 'guide' else ('#FFC9A8' if dark else '#B8301A')
            for i, r_ in enumerate(cap[3]): tp.text(r_, 540, 1560 + i * 92 - (len(cap[3]) - 1) * 30, 84, f, col)
        tp.text(self.credit, 540, 1735, 30, SERIF, '#FFF6E4' if dark else INKC, a=.75); lay = tp.layer(); img = k.cast_shadow(img, lay, 0, 3, 18, .7, '#1A130F' if dark else '#ECE7DD'); img = k.over(img, lay)
        if t > self.dur - .25: img = img * (1 - .9 * ramp(t, self.dur - .25, self.dur))
        return (np.clip(img + .010 * np.roll(k.noise(9, 1), (pose * 37 % 97, pose * 53 % 89), (0, 1))[..., None], 0, 1) * 255).astype(np.uint8)

    def inner(self, q, t):
        """What he is looking at: number twelve, looking at him."""
        with q.at(0, -330, 0, .62):
            self.frame(q, 0, 0, 720, 900, 36)
            with q: q.box(-360, -450, 720, 900).clip(); q.c.scale(.75, .75); q.c.translate(0, 50); woman(q, t, (0, .5), self.R.level(t, 'woman'), 1 if t > self.L[6]['b'] + .5 else .25 if t > self.L[6]['a'] else 0, 0, 1)
