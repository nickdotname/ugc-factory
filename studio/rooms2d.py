"""More rooms for the breakdown's panel, in the line art of studio/stage2d.py (one pixel lines, navy, flat fills, one
accent at a time; drawn at 360 x 270 and blown up three times with no smoothing). Each answers only what is heard.

    R = Room('bedroom', seed, font); img = R.draw(t, state)            -> uint8 (270, 360, 3)

    bedroom   a producer at a desk from behind: two monitors (the cones pump with the kick and the bass, the tweeters with
              the hats), a DAW on the screen with one lane a part (a lane is lit only while its part is heard, the
              others are muted), a window on the city, a lamp, a phone on the desk
    car       the back seat at night: the road coming at the windshield a dash a beat, streetlights going over, the
              driver nodding on the kick, the head unit showing the sound as bars and a light for each part heard, the
              air freshener swinging with the bass
    phone     a phone lying on a table playing the song: its cover the sound as bars, its little speaker, rattling on the kick
    door      the hallway outside a party: a closed door, heads going in its frosted glass, the light under it thumping with the kick, the frame on the
              wall shaking with the bass

state: accent (r, g, b), cols {DRUMS, BASS, VOCALS, REST: (r, g, b)}, heard (set of those names), kick, drum, bass,
       voice, rest (0..1, each 0 unless its part is heard), sway (-1..1), beat (beats since the start), bars (14 x 0..1,
       the sound as heard, low notes first), title, prog (0..1 through the video).
"""
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 360, 270
SKY0, SKY1 = (9, 11, 26), (22, 27, 62)
BODY, EDGE, DIM, FAINT = (17, 20, 40), (184, 204, 246), (86, 102, 160), (40, 50, 92)
WALL0, WALL1 = (12, 14, 30), (18, 21, 44)
WARM = (255, 196, 120)
PARTS = ('DRUMS', 'BASS', 'VOCALS', 'REST')
ROOMS = ('bedroom', 'car', 'phone', 'door')


def lerp(a, b, t):
    t = max(0.0, min(1.0, t)); return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def grad(top, bot, h=H, w=W, p=1.0):
    g = (np.arange(h, dtype=np.float32) / max(1, h - 1))[:, None, None] ** p
    return np.array(top, np.float32) + (np.array(bot, np.float32) - np.array(top, np.float32)) * g * np.ones((1, w, 1), np.float32)


def glow(img, x, y, r, col, amt):
    """Light added round a point (soft, so it never covers a line)."""
    if amt <= 0.01: return img
    ys, xs = np.ogrid[:H, :W]; d2 = ((xs - x) ** 2 + (ys - y) ** 2) / float(r * r)
    img += np.exp(-d2)[..., None] * np.array(col, np.float32) * amt
    return img


class Room:
    def __init__(self, kind, seed, font=None):
        assert kind in ROOMS, kind
        self.kind = kind; r = random.Random(seed * 7 + len(kind)); self.r = r
        self.font = font or ImageFont.load_default()
        self.city = []                                          # a skyline: (x0, x1, top) and lit windows
        x = -4
        while x < W + 4:
            w = r.randint(8, 22); top = r.randint(18, 62); self.city.append((x, x + w, top, [(x + 2 + 3 * i, top + 3 + 4 * j) for i in range(max(1, (w - 3) // 3)) for j in range(12) if r.random() < 0.22])); x += w + r.randint(0, 3)
        self.stars = [(r.uniform(0, W), r.uniform(0, 80), r.random()) for _ in range(60)]
        self.clips = {p: [(r.uniform(0, 0.15), r.uniform(0.55, 1.0)) for _ in range(6)] for p in PARTS}
        self.posters = r.choice([((22, 36, 52, 76), (60, 44, 84, 70)), ((26, 30, 58, 72), (64, 50, 90, 74))])
        self.wave = [r.random() for _ in range(64)]

    # ---- shared bits
    def person(self, d, x, y, s, nod, edge=EDGE, phones=False, lean=0.0):
        """Head and shoulders from behind (as stage2d.person), hips at (x, y), s pixels a unit."""
        P = lambda pts: [(x + (px + lean * (-py) * 0.04) * s, y + py * s) for px, py in pts]
        top = -40
        d.polygon(P([(-9.5, 4), (-10.5, top + 14), (-13, top + 6 + nod), (-8, top + 1 + nod), (-3, top + nod), (3, top + nod), (8, top + 1 + nod), (13, top + 6 + nod), (10.5, top + 14), (9.5, 4)]), fill=BODY, outline=edge)
        (hx, hy), = P([(0, top - 8 + nod)]); r = 6.2 * s
        d.rectangle((hx - 2.6 * s, hy + r * 0.6, hx + 2.6 * s, hy + r + 3 * s), fill=BODY, outline=edge)
        d.ellipse((hx - r, hy - r * 1.08, hx + r, hy + r * 1.08), fill=BODY, outline=edge)
        if phones:                                              # headphones: the band over the head, a cup a side
            d.arc((hx - r - 1, hy - r * 1.2 - 1, hx + r + 1, hy + r * 0.9), 190, 350, fill=edge)
            for sx in (-1, 1): d.rectangle((hx + sx * (r + 1) - 2, hy - 3, hx + sx * (r + 1) + 2, hy + 4), fill=BODY, outline=edge)
        return hx, hy

    def speaker(self, d, img, x0, y0, x1, y1, lows, highs, col):
        """A studio monitor: a box, a woofer that pumps with the low end, a tweeter that flickers with the hats."""
        d.rectangle((x0, y0, x1, y1), fill=(13, 15, 31), outline=lerp(DIM, col, 0.5 * lows))
        cx = (x0 + x1) / 2; wy = y1 - (x1 - x0) * 0.55; r = (x1 - x0) * 0.34 * (1 + 0.09 * lows)
        d.ellipse((cx - r, wy - r, cx + r, wy + r), fill=(10, 12, 26), outline=lerp(DIM, col, lows))
        d.ellipse((cx - r * 0.35, wy - r * 0.35, cx + r * 0.35, wy + r * 0.35), outline=lerp(FAINT, col, lows))
        ty = y0 + (x1 - x0) * 0.28; tr = (x1 - x0) * 0.12
        d.ellipse((cx - tr, ty - tr, cx + tr, ty + tr), outline=lerp(DIM, col, highs))
        return cx, wy, r

    # ---- the rooms
    def draw(self, t, st):
        return getattr(self, 'd_' + self.kind)(t, st)

    def d_bedroom(self, t, st):
        heard = st.get('heard', set()); cols = st['cols']; acc = st.get('accent', EDGE)
        kick, drum, bass, voice, rest = (float(st.get(k, 0.0)) for k in ('kick', 'drum', 'bass', 'voice', 'rest'))
        img = grad(WALL0, WALL1, p=1.3)
        # the window, top right: the city at night
        wx0, wy0, wx1, wy1 = 246, 18, 342, 112
        img[wy0:wy1, wx0:wx1] = grad(SKY0, SKY1, wy1 - wy0, wx1 - wx0)
        im = Image.fromarray(img.astype(np.uint8)); d = ImageDraw.Draw(im)
        for x, y, tw in self.stars:
            sx, sy = wx0 + x * (wx1 - wx0) / W, wy0 + y * 0.5
            if wy0 < sy < wy1 - 40: d.point((sx, sy), fill=lerp((40, 46, 80), (150, 160, 210), tw * (0.6 + 0.4 * math.sin(t * 1.1 + tw * 30))))
        d.ellipse((wx1 - 26, wy0 + 8, wx1 - 16, wy0 + 18), outline=(150, 160, 210))
        for x0, x1, top, wins in self.city:
            X0, X1 = wx0 + x0 * (wx1 - wx0) / W, wx0 + x1 * (wx1 - wx0) / W; Y = wy1 - (90 - top) * 0.55
            d.rectangle((X0, Y, X1, wy1), fill=(14, 16, 34), outline=FAINT)
            for (px, py) in wins[:6]:
                PX, PY = wx0 + px * (wx1 - wx0) / W, Y + (py - top) * 0.6
                if PY < wy1 - 2 and X0 < PX < X1: d.point((PX, PY), fill=(120, 110, 70))
        d.rectangle((wx0, wy0, wx1, wy1), outline=DIM); d.line(((wx0 + wx1) / 2, wy0, (wx0 + wx1) / 2, wy1), fill=DIM); d.line((wx0, wy0 + 40, wx1, wy0 + 40), fill=DIM)
        d.line((wx0 - 6, wy0 - 4, wx1 + 6, wy0 - 4), fill=DIM)                 # the curtain rail and the curtain
        for k in range(5): d.line((wx0 - 4 + k * 2, wy0 - 3, wx0 - 6 + k * 3 + int(2 * math.sin(t * 0.7 + k)), wy1 + 10), fill=FAINT)
        # posters, a shelf of records
        for (x0, y0, x1, y1) in self.posters:
            d.rectangle((x0, y0, x1, y1), fill=(14, 16, 34), outline=FAINT)
        (x0, y0, x1, y1) = self.posters[0]; d.ellipse((x0 + 6, y0 + 8, x1 - 6, y0 + 8 + (x1 - x0) - 12), outline=lerp(FAINT, cols['VOCALS'], 0.25))
        d.line((100, 70, 150, 70), fill=DIM)
        for k in range(11): d.line((102 + k * 4, 69, 102 + k * 4 + (k % 3 == 0), 52 + (k * 7) % 6), fill=lerp(FAINT, DIM, (k % 4) / 3))
        # the desk
        d.polygon([(8, 186), (352, 186), (360, 200), (0, 200)], fill=(15, 18, 38), outline=DIM)
        d.line((14, 200, 14, 270), fill=DIM); d.line((346, 200, 346, 270), fill=DIM)
        # the screen: the session, a lane a part, lit only while it is heard
        sx0, sy0, sx1, sy1 = 118, 92, 242, 168
        d.rectangle((sx0 - 3, sy0 - 3, sx1 + 3, sy1 + 3), fill=(10, 12, 24), outline=DIM)
        d.line((180, sy1 + 3, 180, 180), fill=DIM); d.polygon([(166, 186), (194, 186), (188, 180), (172, 180)], fill=BODY, outline=DIM)
        d.rectangle((sx0, sy0, sx1, sy0 + 6), fill=(18, 22, 46)); lh = (sy1 - sy0 - 12) / 4.0
        u = (st.get('beat', 0.0) / 8.0) % 1.0                                   # the playhead goes over two bars and loops
        for k, p in enumerate(PARTS):
            y0 = sy0 + 9 + k * lh; on = p in heard; c = cols[p] if on else (44, 52, 88)
            lvl = {'DRUMS': max(kick, drum), 'BASS': bass, 'VOCALS': voice, 'REST': rest}[p] if on else 0.0
            d.rectangle((sx0 + 1, y0, sx0 + 15, y0 + lh - 3), fill=(14, 17, 36), outline=c)
            d.text((sx0 + 3, y0 + 1), p[0], font=self.font, fill=c)
            if not on: d.rectangle((sx0 + 10, y0 + lh - 9, sx0 + 14, y0 + lh - 4), fill=(120, 60, 70))   # muted
            for a, b in self.clips[p][:3]:
                cx0 = sx0 + 18 + (sx1 - sx0 - 20) * (a + (self.clips[p].index((a, b)) * 0.33)); cx1 = min(sx1 - 2, cx0 + (sx1 - sx0 - 20) * 0.3 * b)
                d.rectangle((cx0, y0, cx1, y0 + lh - 3), fill=lerp((14, 17, 36), c, 0.18 if on else 0.05), outline=lerp((30, 36, 66), c, 0.8 if on else 0.4))
                for q in range(int(cx0) + 2, int(cx1) - 1, 2):
                    a_ = (lh - 6) / 2 * self.wave[q % 64] * (0.4 + 0.6 * b); my = y0 + (lh - 3) / 2
                    d.line((q, my - a_, q, my + a_), fill=lerp((30, 36, 66), c, 0.7 if on else 0.25))
            d.line((sx1 + 5, y0 + lh - 3, sx1 + 5, y0 + lh - 3 - (lh - 4) * lvl), fill=c if on else (30, 36, 66))   # its meter
        px = sx0 + 18 + (sx1 - sx0 - 20) * u; d.line((px, sy0 + 7, px, sy1), fill=WHITEISH)
        # the monitors, on stands
        lows = max(kick if 'DRUMS' in heard else 0.0, bass); highs = drum if 'DRUMS' in heard else 0.0
        img = np.asarray(im).astype(np.float32)
        for cx in (70, 290):
            img = glow(img, cx, 146, 30, acc, 0.22 * lows)
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        for x0 in (50, 270):
            d.line((x0 + 20, 186, x0 + 20, 180), fill=DIM); self.speaker(d, img, x0, 112, x0 + 40, 180, lows, highs, acc)
        # the keyboard, the phone, the lamp
        d.rectangle((126, 188, 234, 196), fill=BODY, outline=DIM)
        for k in range(1, 18): d.line((126 + k * 6, 189, 126 + k * 6, 195), fill=FAINT)
        ph = st.get('phone', 0.0)
        d.polygon([(262, 191), (286, 189), (288, 196), (264, 198)], fill=lerp(BODY, acc, 0.35 * ph), outline=lerp(DIM, acc, ph))
        d.line((22, 186, 28, 140), fill=DIM); d.line((28, 140, 44, 132), fill=DIM); d.polygon([(40, 128), (52, 134), (46, 142), (36, 136)], fill=BODY, outline=DIM)
        img = np.asarray(im).astype(np.float32); img = glow(img, 44, 150, 26, WARM, 0.18)
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        # the producer, from behind, in a chair; the head goes with the kick, or with the voice when there is no kit
        nod = 1.6 * (kick if 'DRUMS' in heard else 0.0) + (0.8 * voice if 'DRUMS' not in heard else 0.0)
        d.rounded_rectangle((144, 222, 216, 290), 10, fill=(14, 16, 32), outline=FAINT)
        self.person(d, 180, 272, 2.0, nod, edge=lerp(EDGE, acc, 0.25 * max(kick, bass, voice)), phones=('phones' in st), lean=0.0)
        return np.asarray(im)

    def d_car(self, t, st):
        heard = st.get('heard', set()); cols = st['cols']; acc = st.get('accent', EDGE)
        kick, drum, bass, voice, rest = (float(st.get(k, 0.0)) for k in ('kick', 'drum', 'bass', 'voice', 'rest'))
        beat = float(st.get('beat', 0.0)); vx, vy = 180.0, 78.0
        img = np.zeros((H, W, 3), np.float32); img[:] = (8, 9, 20)
        # outside, through the windshield
        top, bot = 14, 128
        img[top:bot] = grad(SKY0, SKY1, bot - top, W, 1.8)
        im = Image.fromarray(img.astype(np.uint8)); d = ImageDraw.Draw(im)
        for x0, x1, tp, wins in self.city:                                     # the city low on the horizon
            Y = vy - (70 - tp) * 0.32
            if Y < vy: d.rectangle((x0, Y, x1, vy), fill=(13, 15, 33), outline=(30, 36, 70))
            for px, py in wins[:5]:
                PY = Y + (py - tp) * 0.35
                if PY < vy - 1: d.point((px, PY), fill=(110, 100, 66))
        d.polygon([(0, vy), (W, vy), (W, bot), (0, bot)], fill=(11, 12, 26))
        for sx in (-1, 1):                                                     # the road's edges and the lanes
            d.line((vx + sx * 6, vy, vx + sx * 260, bot + 40), fill=(54, 62, 104))
        fr = beat % 1.0
        for k in range(12):                                                    # the dashes: one passes under us each beat
            z0 = k + 1.0 - fr; z1 = z0 + 0.45
            y0, y1 = vy + 36 / z1, vy + 36 / z0
            if y0 >= bot: continue
            w0, w1 = 2.0 / z1, 2.0 / z0
            d.polygon([(vx - w0, y0), (vx + w0, y0), (vx + w1, min(bot, y1)), (vx - w1, min(bot, y1))], fill=(150, 146, 112))
        img = np.asarray(im).astype(np.float32)
        lamp = 0.0; fr2 = beat % 2.0
        for k in reversed(range(8)):                                           # streetlights down the right side, one every two beats
            z = 2 * k + 1.2 - fr2
            if z <= 0.35: continue
            x = vx + 110 / z; base = vy + 36 / z; yt = base - 120 / z; hx = x - 22 / z
            im2 = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d2 = ImageDraw.Draw(im2)
            d2.line((x, max(top, yt), x, min(bot, base)), fill=(46, 52, 90)); d2.line((x, yt, hx, yt), fill=(46, 52, 90))
            img = np.asarray(im2).astype(np.float32)
            if yt > top - 4: img = glow(img, hx, yt + 1, 2 + 7 / z, (255, 170, 80), 0.6)
            if z < 1.4: lamp = max(lamp, (1.4 - z) / 1.4)
        # the cabin: the roof, the pillars, the dash
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        d.polygon([(0, 0), (W, 0), (W, top + 6), (300, top), (60, top), (0, top + 6)], fill=(10, 11, 24), outline=None); d.line((60, top, 300, top), fill=DIM)
        d.polygon([(0, top + 6), (60, top), (22, bot + 4), (0, bot + 10)], fill=(10, 11, 24)); d.line((60, top, 22, bot + 4), fill=DIM)
        d.polygon([(W, top + 6), (300, top), (338, bot + 4), (W, bot + 10)], fill=(10, 11, 24)); d.line((300, top, 338, bot + 4), fill=DIM)
        d.line((180, top, 180, top + 10), fill=DIM); d.rounded_rectangle((152, top + 10, 208, top + 22), 3, fill=BODY, outline=DIM)   # the mirror
        sw = 0.5 * float(st.get('sway', 0.0)) * (1.0 if 'BASS' in heard else 0.0) + 0.06 * math.sin(t * 1.7)
        ax, ay = 180 + 16 * math.sin(sw), top + 22 + 16 * math.cos(sw)            # the air freshener on its string
        d.line((180, top + 22, ax, ay), fill=FAINT)
        tree = [(0, 0), (5, 7), (2, 7), (6, 13), (-6, 13), (-2, 7), (-5, 7)]
        d.polygon([(ax + x * math.cos(sw) - y * math.sin(sw) * 0.3, ay + y) for x, y in tree], fill=BODY, outline=lerp(DIM, cols['BASS'], abs(sw) * 1.5 if 'BASS' in heard else 0.0))
        d.polygon([(0, bot + 10), (22, bot + 4), (120, bot - 2), (240, bot - 2), (338, bot + 4), (W, bot + 10), (W, 200), (0, 200)], fill=(13, 15, 31), outline=None)
        d.line([(0, bot + 10), (22, bot + 4), (120, bot - 2), (240, bot - 2), (338, bot + 4), (W, bot + 10)], fill=lerp(DIM, acc, 0.3))
        d.line((24, bot + 14, 336, bot + 14), fill=lerp(FAINT, acc, 0.5))      # the dash's light strip, in the colour of the moment
        # the head unit: the sound as bars, and a light for each part heard
        hx0, hy0, hx1, hy1 = 146, bot + 20, 214, bot + 52
        d.rectangle((hx0, hy0, hx1, hy1), fill=(8, 10, 22), outline=DIM)
        bars = st.get('bars') or [0.0] * 14
        for k, v in enumerate(bars):
            x = hx0 + 4 + k * 4.4; hgt = 1 + 18 * float(v)
            d.rectangle((x, hy1 - 12 - hgt, x + 2.6, hy1 - 12), fill=lerp((30, 36, 66), acc, 0.4 + 0.6 * float(v)))
        for k, p in enumerate(PARTS):
            x = hx0 + 8 + k * 16; on = p in heard
            d.ellipse((x - 2, hy1 - 8, x + 2, hy1 - 4), fill=cols[p] if on else (30, 36, 66))
        for k in range(4): d.line((hx0 + 2, hy1 + 6 + k * 3, hx1 - 2, hy1 + 6 + k * 3), fill=FAINT)   # the vents
        # the steering wheel and the driver, from behind
        img = np.asarray(im).astype(np.float32)
        img = glow(img, 180, 140, 140, (255, 170, 80), 0.10 * lamp)              # a streetlight going over washes the cabin
        img = glow(img, 180, bot + 36, 40, acc, 0.12 + 0.12 * max(kick, bass))
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        d.ellipse((40, 150, 150, 232), outline=DIM, width=2)
        tap = drum if 'DRUMS' in heard else 0.0
        nod = 1.8 * (kick if 'DRUMS' in heard else 0.0) + (1.0 * bass if 'DRUMS' not in heard else 0.0)
        for x0, x1 in ((40, 150), (210, 320)):                                 # the front seats' backs
            d.rounded_rectangle((x0, 214, x1, 290), 14, fill=(14, 16, 32), outline=FAINT)
        self.person(d, 95, 268, 1.75, nod, edge=lerp(EDGE, acc, 0.25 * max(kick, bass)))
        d.line((52, 196, 70 - 2 * tap, 182 + 3 * tap), fill=EDGE, width=3)       # a hand on the wheel, tapping with the drums
        d.rounded_rectangle((245, 196, 285, 220), 8, fill=(14, 16, 32), outline=FAINT)   # the passenger's headrest, empty
        for sx in (8, 352):                                                    # the door speakers: they pump with the low end
            lows = max(kick if 'DRUMS' in heard else 0.0, bass); r = 9 * (1 + 0.12 * lows)
            d.ellipse((sx - r, 236 - r, sx + r, 236 + r), outline=lerp(FAINT, acc, lows))
        return np.asarray(im)

    def d_phone(self, t, st):
        heard = st.get('heard', set()); cols = st['cols']; acc = st.get('accent', EDGE)
        kick, bass, voice = (float(st.get(k, 0.0)) for k in ('kick', 'bass', 'voice'))
        img = grad((10, 11, 24), (20, 18, 34), p=0.8)
        im = Image.fromarray(img.astype(np.uint8)); d = ImageDraw.Draw(im)
        for k in range(9):                                                     # the table's boards, in perspective
            x = -200 + k * 95; d.line((180 + (x - 180) * 0.25, 40, x, 270), fill=(26, 28, 52))
        d.line((0, 40, W, 40), fill=(34, 38, 70))
        buzz = 1.2 * kick; jx = buzz * math.sin(t * 90.0)
        cx, cy, ang = 180 + jx, 152, -0.12                                     # the phone, lying a little askew
        def R(px, py):
            return (cx + px * math.cos(ang) - py * math.sin(ang), cy + px * math.sin(ang) + py * math.cos(ang))
        body = [R(-62, -104), R(62, -104), R(62, 104), R(-62, 104)]
        d.polygon([(x + 3, y + 4) for x, y in body], fill=(6, 6, 14))
        d.polygon(body, fill=(12, 13, 26), outline=DIM)
        scr = [R(-56, -96), R(56, -96), R(56, 92), R(-56, 92)]
        d.polygon(scr, fill=(16, 19, 40), outline=FAINT)
        art = [R(-40, -80), R(40, -80), R(40, 0), R(-40, 0)]; d.polygon(art, fill=lerp((16, 19, 40), acc, 0.35), outline=acc)   # the cover
        for k, v in enumerate(st.get('bars') or [0.0] * 14):                    # the cover is alive: the sound as heard, low notes first (2026-12-27: it lay still till the first kick)
            x = -36 + k * 5.3; v = float(v)
            d.polygon([R(x, -6), R(x + 3.4, -6), R(x + 3.4, -8 - 64 * v), R(x, -8 - 64 * v)], fill=lerp((16, 19, 40), acc, 0.45 + 0.55 * v))
        d.text(R(-40, 8), st.get('title', '').upper()[:16], font=self.font, fill=EDGE)
        d.text(R(-40, 20), 'CLOSE QUARTERS', font=self.font, fill=DIM)
        prog = float(st.get('prog', 0.0))
        d.line([R(-40, 40), R(40, 40)], fill=FAINT); d.line([R(-40, 40), R(-40 + 80 * prog, 40)], fill=acc)
        (px, py) = R(0, 62); d.polygon([(px - 5, py - 7), (px - 5, py + 7), (px + 8, py)], fill=EDGE)   # it is playing
        for k in range(6):                                                     # the speaker, at the bottom edge
            (gx, gy) = R(-14 + k * 5, 99); d.point((gx, gy), fill=DIM)
        (sx, sy) = R(0, 106); lvl = max(kick, bass, voice)
        for k in range(3):                                                     # what comes out of it: small arcs, thin, on the hits
            if lvl > 0.2 + 0.25 * k:
                rr = 8 + 8 * k; d.arc((sx - rr, sy - rr * 0.6, sx + rr, sy + rr * 0.6), 20, 160, fill=lerp(FAINT, acc, lvl))
        return np.asarray(im)

    def d_door(self, t, st):
        heard = st.get('heard', set()); acc = st.get('accent', EDGE)
        kick, bass = float(st.get('kick', 0.0)), float(st.get('bass', 0.0))
        img = grad((10, 11, 24), (16, 18, 38), p=1.2)
        im = Image.fromarray(img.astype(np.uint8)); d = ImageDraw.Draw(im)
        d.line((0, 236, W, 236), fill=FAINT)                                   # the floor and the skirting
        for k in range(7): d.line((k * 60 - 20, 236, k * 90 - 120, 270), fill=(22, 24, 48))
        dx0, dx1, dy0, dy1 = 134, 226, 60, 236                                 # the door, shut
        d.rectangle((dx0 - 6, dy0 - 6, dx1 + 6, dy1), fill=(13, 15, 31), outline=DIM)
        d.rectangle((dx0, dy0, dx1, dy1 - 2), fill=(15, 17, 35), outline=DIM)
        for (a, b, c, e) in ((dx0 + 10, dy0 + 10, dx1 - 10, dy0 + 70), (dx0 + 10, dy0 + 84, dx1 - 10, dy1 - 14)): d.rectangle((a, b, c, e), outline=FAINT)
        thump = max(kick, 0.6 * bass)                                          # the light under the door thumps with what gets through
        gx0, gy0, gx1, gy1 = dx0 + 10, dy0 + 10, dx1 - 10, dy0 + 70               # its frosted glass: the party on the other side, heads going with the beat (2026-12-27)
        d.rectangle((gx0, gy0, gx1, gy1), fill=lerp((15, 17, 35), acc, 0.30 + 0.30 * thump), outline=DIM)
        beat = float(st.get('beat', 0.0))
        for k, (px, r, up) in enumerate(((16, 8, 30), (37, 9, 36), (58, 8, 27))):
            bob = 3.5 * math.sin(math.pi * (beat + 0.33 * k)); hx = gx0 + px + 2.0 * math.sin(0.5 * math.pi * beat + k); hy = gy1 - up + 1.2 * abs(bob) + 3
            d.ellipse((hx - r, hy - r, hx + r, hy + r), fill=BODY); d.polygon([(hx - r - 4, gy1 - 1), (hx - r - 1, hy + r + 4), (hx + r + 1, hy + r + 4), (hx + r + 4, gy1 - 1)], fill=BODY)
        d.rectangle((gx0, gy0, gx1, gy1), outline=DIM); d.line(((gx0 + gx1) / 2, gy0, (gx0 + gx1) / 2, gy1), fill=DIM)
        d.ellipse((dx1 - 16, 150, dx1 - 10, 156), outline=EDGE)
        img = np.asarray(im).astype(np.float32)
        img[dy1 - 2:dy1, dx0:dx1] += np.array(acc, np.float32) * (0.35 + 0.65 * thump)
        ys, xs = np.ogrid[:H, :W]
        spill = np.clip(1 - np.abs(xs - (dx0 + dx1) / 2) / 90.0, 0, 1) * np.exp(-np.clip(ys - dy1, 0, None) / 10.0) * (ys >= dy1)
        img += spill[..., None] * np.array(acc, np.float32) * (0.18 + 0.4 * thump)
        for k, ph in enumerate((0.3, 1.9)):                                    # people moving past inside: their feet cut the light
            fx = dx0 + (dx1 - dx0) * (0.5 + 0.45 * math.sin(t * (0.7 + 0.4 * k) + ph))
            img[dy1 - 2:dy1, int(fx) - 4:int(fx) + 4] *= 0.25
        img[dy0 - 6:dy1, dx0 - 7:dx0 - 5] += np.array(acc, np.float32) * 0.10 * thump
        im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        a = (bass if 'BASS' in heard else 0.0) * 0.05 * math.sin(t * 40.0)    # the frame on the wall rattles with the bass
        fx, fy = 64, 110
        pts = [(-26, -20), (26, -20), (26, 20), (-26, 20)]
        P = lambda p: (fx + p[0] * math.cos(a) - p[1] * math.sin(a), fy + p[0] * math.sin(a) + p[1] * math.cos(a))
        d.polygon([P(p) for p in pts], fill=(14, 16, 34), outline=DIM)
        d.line([P((-18, 12)), P((-4, -6)), P((6, 6)), P((12, -2)), P((20, 12))], fill=FAINT)
        d.line((fx, fy - 20, fx, fy - 30), fill=FAINT)
        d.line((290, 90, 290, 104), fill=DIM); d.line((284, 104, 296, 104), fill=DIM)   # a coat on a hook
        d.polygon([(282, 106), (298, 106), (304, 170), (276, 170)], fill=BODY, outline=DIM)
        return np.asarray(im)


WHITEISH = (220, 226, 246)
