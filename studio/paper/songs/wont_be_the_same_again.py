"""Won't Be the Same Again, 151.07-164.78 s (8 bars), one paper gag for every phrase. The end is the beginning:

  rut      the page has a groove cut through its layers and he is folded up in it. GET YOUR (a donkey) UP. RUT drops on him;
           the T is knocked off, SH lands, it says RUSH, and the page tips him out
  heart    his chest is a pair of doors; the heart in it is a jug; it fills the cup with CUP cut out of it
  tears    he cries TEARS, letter by letter, on to the umbrella of someone who has not noticed
  world    the umbrella turns into the world, which is her; he carries it. His head opens, she takes the brain, and the world
           opens into a whirl of deeper and deeper layers
  stomach  through the hole of the whirl: his stomach, open like a porthole, with weather in it. He hurls the sea
  oysters  the sea is where the oysters live. Four are empty but for a word, the big one has the pearl
  rut      the pearl goes up, it was the sun of the first frame; the sea drains; he is back in the rut. AW #$@!

The second "world" is the pun: the letters say WORLD (what lines.json has), the picture is a whirl of it."""
from ..kit import *
from ..cast import *

T0, DUR = 151.07, 13.714
WORDS = 'aye get your ass up aint no more time to be down in a rut down aint no rush you pull out your heart now fill up a cup dont waste your tears on a # girl you made her your world now she got your brain all up in the world youre sick to your stomach youre about to hurl theres plenty of oysters youll find a new pearl aw #'.split()
SPAN = (151.1, 164.4)                                       # where the words above are in the song's lines.json


def sun(parent, x, y, z, r=390):
    """The sun of the rut, and the pearl: the same sheets of card."""
    g = group(parent, x, y, z); sheet(g, scallop(r * 1.0, 18, .05), 'cream', curl=5)
    for i, (k, c) in enumerate(((.80, 'pink'), (.765, 'cream'), (.56, 'gold'), (.52, 'cream'))): sheet(g, ell(r * k), c, 0, 0, 7 + 6 * i, curl=0, th=4)
    return g

def rays(parent, x, y, z, n, R, col, r0=0):
    g = group(parent, x, y, z)
    for i in range(n): a = i * 2 * math.pi / n; b = math.pi / n * .5; sheet(g, poly((r0 * math.cos(a), r0 * math.sin(a)), (R * math.cos(a - b), R * math.sin(a - b)), (R * math.cos(a + b), R * math.sin(a + b))), col, curl=0, th=4, z=(i % 2) * .5)
    return g

def under(root): root.at(z=-520, s_=1 + 5.2 / 30)

def turn(root, k, P=700):
    """The page turns over its left edge, k from 0 to 1."""
    a = math.radians(118 * k); root.at(ry=-math.degrees(a), dx=-P + P * math.cos(a), dz=P * math.sin(a))


class Scene:
    a = b = 0
    def __init__(s, tm, beats): s.t, s.beats = tm, beats; s.root = group(None, W / 2, H / 2); s.g = group(s.root, -W / 2, -H / 2); s.words = []; s.build()
    def word(s, text, size, x, y, i, out=None, z=190, **k):
        """A word whose middle is at x, y ON SCREEN (a piece nearer the lens looks further out than where it lies)."""
        c = 1 - z / 3000; q = Word(s.g, text, size * c, 540 + (x - 540) * c, 960 + (y - 960) * c, z=z, tw=s.t[i] if isinstance(i, int) else i, out=out, **k); s.words.append(q); return q
    def row(s, y, size, ws, out=None, x=495, width=800, gap=.42, z=190):
        """A line of words, spaced and made to fit: ws = [(text, word number, {options})]."""
        w = [glyphs(a, 100, track=2)[1] / 100 for a, *_ in ws]; tot = sum(w) + gap * (len(ws) - 1); size = min(size, width / tot); u = x - tot * size / 2
        for (a, i, *k), v in zip(ws, w): s.word(a, size, u + v * size / 2, y, i, out, **dict(dict(z=z), **(k[0] if k else {}))); u += (v + gap) * size
    def page(s, col): return sheet(s.g, rect(1560, 2500, 540, 960), col, cut='clean', curl=0)
    def beat(s, t): return hit(t, s.beats, .25)


class Rut(Scene):
    end = False
    def build(s):
        t, g = s.t, s.g; s.page('gold'); s.rays = rays(g, 500, 600, 8, 14, 1600, 'verm', 200)
        s.halo = [sheet(g, scallop(520, 15, .09), 'pink', 500, 600, 22), sheet(g, scallop(462, 15, .09, ph=.2), 'plum', 500, 600, 40), sheet(g, scallop(428, 18, .06), 'teal', 500, 600, 58)]
        s.sun = sun(g, 500, 600, 76)
        if not s.end:                                       # "no more time": the sun is a clock, and it runs out
            c = s.clock = group(g, 500, 600, 112); s.ticks = [sheet(c, rect(22 if i % 3 else 34, 52 if i % 3 else 76, 322 * math.sin(i * math.pi / 6), -322 * math.cos(i * math.pi / 6)), 'plum' if i % 3 else 'verm', curl=0) for i in range(12)]
            s.hands = [sticker(c, smooth([(-15, 30), (-19, -L * .7), (-40, -L * .72), (0, -L), (40, -L * .72), (19, -L * .7), (15, 30)], 5), col, z=z, edge=6) for L, col, z in ((200, 'teal', 10), (290, 'plum', 26))]; sticker(c, ell(30), 'verm', z=42, edge=6)
        def ground(y, w, d, col, z, amp, ph):
            x = np.linspace(-240, 1320, 40); top = [(q, y + amp * math.sin(q / 170 + ph)) for q in x]; l = [p for p in top if p[0] < 500 - w / 2 - 26]; r = [p for p in top if p[0] > 500 + w / 2 + 26]
            u = [(500 - w / 2 + 6, y + 14), (500 - w / 2 + 18, y + d * .45), (500 - w * .36, y + d * .82), (500 - w * .16, y + d * .98), (500 + w * .16, y + d * .98), (500 + w * .36, y + d * .82), (500 + w / 2 - 18, y + d * .45), (500 + w / 2 - 6, y + 14)] if w else []
            return sheet(g, poly(*l, *u, *r, (1320, 2250), (-240, 2250)), col, 0, 0, z, cut='torn', curl=0, th=9, edge=11)
        ground(985, 0, 0, 'teal', 96, 16, 0); ground(1005, 400, 390, 'gold', 118, 9, 1.5); ground(1022, 480, 425, 'pink', 146, 8, 3); ground(1040, 560, 455, 'verm', 178, 8, 4); 
        s.guy = Chump(g, 500, 1420, 250, .92, body=True); s.guy.body.at(show=True)
        ground(1062, 650, 470, 'plum', 430, 8, 5.2)
        for i, (c, y) in enumerate((('teal', 1585), ('gold', 1650), ('pink', 1715), ('verm', 1780))): sheet(g, wave(1560, 700, 5, 20, .5), c, 540, y, 446 + 10 * i, curl=0, cut='torn', edge=6)
        s.feet = []
        for k in (-1, 1):
            f = group(g, 500 + k * 262, 1120, 452); sticker(f, smooth([(-50, 0), (50, 0), (66, 210), (-66, 210)], 6), 'teal', z=-170); q = group(f, 0, 0, 0); sticker(q, smooth([(-58, 40), (-64, -20), (-52, -92), (0, -118), (52, -92), (64, -20), (58, 40), (0, 56)], 6), 'verm', edge=7); sheet(q, smooth([(-36, 26), (-42, -20), (-32, -72), (0, -90), (32, -72), (42, -20), (36, 26), (0, 36)], 6), 'plum', z=20, curl=0); sheet(q, rect(58, 9, 0, -30), 'gold', z=26, curl=0); sheet(q, rect(58, 9, 0, -52), 'gold', z=26, curl=0); s.feet.append(f)
        s.flowers = []
        for x, y, c, d in ((90, 1010, 'cream', 'verm'), (930, 1002, 'pink', 'gold'), (1030, 1040, 'cream', 'pink'), (-10, 1035, 'verm', 'cream')):
            f = group(g, x, y + 60, 440); sheet(f, rect(9, 90, 0, -40), 'teal', curl=0); sheet(f, scallop(44, 7, .2, 0, -92), c, z=8, curl=0); sheet(f, ell(15, None, 0, -92), d, z=16, curl=0); s.flowers.append(f)
        s.donkey = s.make_donkey(g) if not s.end else None
        if s.end:
            s.word('AW', 190, 495, 420, 70, way='slam', col='verm', z=170); s.word('#$@!', 250, 495, 690, 71, way='slam', col='verm', z=170, width=720)
        else:
            u = t[5] - .02; v = t[16] - .05
            s.word('AYE!', 270, 495, 570, -1., out=t[1], col='verm', z=170)
            s.row(350, 150, [('GET', 1), ('YOUR', 2)], u); s.word('UP!', 180, 715, 640, 4, u, way='slam', z=330, col='verm')
            o = t[9] - .03; s.row(335, 135, [("AIN'T", 5), ('NO', 6), ('MORE', 7)], o); s.word('TIME', 118, 495, 462, 8, t[11] - .03, col='verm', way='slam')
            s.row(328, 122, [('TO', 9), ('BE', 10)], v); s.row(465, 135, [('DOWN', 11, dict(col='verm')), ('IN A', 12)], v, width=780)
            wr, wt, wh = [glyphs(q, 215, track=2)[1] for q in ('RU', 'T', 'SH')]; s.dru = (wh - wt) / 2; x = 500 - (wr + wt) / 2 + 40
            for n, q, xx, i, c in (('ru', 'RU', x + wr / 2, 14, 'verm'), ('tt', 'T', x + wr + 6 + wt / 2, 14, 'verm'), ('sh', 'SH', x - s.dru + wr + 6 + wh / 2, 18, 'gold')): setattr(s, n, s.word(q, 215, xx, 1330, i, way='slam', col=c, edge=14, z=620))
            s.row(400, 175, [("AIN'T", 16), ('NO', 17)])
    def make_donkey(s, g):
        d = group(g, 370, 960, 300); n = sticker(d, smooth([(-70, 40), (-60, -170), (20, -330), (150, -260), (150, -60), (170, 40)], 6), 'teal'); sheet(d, smooth([(60, -390), (110, -360), (190, -250), (196, -60), (206, 30), (160, 30), (150, -90), (130, -230), (60, -310)], 6), 'plum', z=-10, curl=0)
        s.ears = [sticker(d, smooth([(-20, 10), (-34, -70), (0, -160), (34, -70), (20, 10)], 6), 'teal', 20 + 76 * i, -335 + 8 * i, 14 - 26 * i) for i in (0, 1)]; [sheet(e, smooth([(-9, -6), (-15, -66), (0, -122), (15, -66), (9, -6)], 5), 'pink', z=18, curl=0) for e in s.ears]
        h = s.dhead = group(d, 60, -230, 30); s.jaw = group(h, -40, 52, -4); sticker(s.jaw, smooth([(30, -26), (-80, -6), (-190, -4), (-226, 26), (-190, 62), (-70, 62), (30, 40)], 6), 'cream', back='plum', edge=6); [sheet(s.jaw, rect(27, 30, -186 + 31 * i, -20), 'cream', z=-8, curl=0, th=4) for i in range(4)]
        sheet(h, smooth([(20, -10), (-90, 10), (-196, 20), (-170, 90), (-60, 130), (20, 90)], 5), 'plum', z=-24, curl=0); sticker(h, smooth([(64, -84), (-10, -104), (-110, -46), (-216, -34), (-262, 6), (-236, 44), (-120, 40), (-20, 66), (62, 40)], 6), 'teal', z=6)
        sticker(h, smooth([(-150, -46), (-216, -38), (-264, 6), (-238, 46), (-150, 44), (-136, 0)], 6), 'cream', z=22, edge=4, back='plum'); sheet(h, ell(11, 15, -226, -4), 'plum', z=42, curl=0); [sheet(h, rect(28, 34, -218 + 32 * i, 62), 'cream', z=4, curl=0, th=4) for i in range(4)]
        sheet(h, ell(33, 36, -24, -46), 'plum', z=30, curl=0); sheet(h, ell(28, 31, -24, -46), 'cream', z=36, curl=0); sheet(h, ell(12, 14, -34, -40), 'plum', z=42, curl=0); return d
    def pose(s, t):
        T = s.t; bt = s.beat(t); s.root.at(); s.rays.at(r=t * 5 if not s.end else (t - DUR) * 5); s.sun.at(s_=1 + .015 * bt)
        for i, h in enumerate(s.halo): h.at(r=(t if not s.end else t - DUR) * (9, -7, 5)[i], s_=1 + .035 * bt * (1 - .2 * i))
        for i, f in enumerate(s.flowers): f.at(r=7 * math.sin(t * 3.3 + i))
        for w in s.words: w.pose(t)
        if not s.end:
            on = T[5] - .1 <= t < T[16] - .05; s.clock.at(show=on, s_=clamp(back(t, T[5] - .1, T[5] + .12), .02, 2)); f = ein(t, T[10], T[11] + .08)      # the hands race round, then hang at half past six
            w = min(t, T[10]) - T[5]; sag = 14 * math.sin(max(0, t - T[11]) * 16) * math.exp(-5 * max(0, t - T[11])); s.hands[0].at(r=lerp(40 + 330 * w, 40 + 330 * (T[10] - T[5]) // 360 * 360 + 552, f) + sag); s.hands[1].at(r=lerp(1500 * w, 1500 * (T[10] - T[5]) // 360 * 360 + 548, f) - sag)
        G = s.guy; G.breathe(t, bt)
        if s.end:
            low = t < T[70] + .17; U_ = 1 + 5.2 / 30; under(s.root) if low else s.root.at()
            if low:                                         # this page still lies under the sea: its words and the falling man are lifted over it, same place and size on screen
                for w in s.words: q = w.g.rest; w.pose(t, x=540 + (q['x'] - 540) / U_, y=960 + (q['y'] - 960) / U_, z=(q['z'] + 520) / U_, s_=1 / U_)
            s.sun.show(t >= T[70] + .17); a = T[70] - .02; b = T[70] + .27; k = ein(t, a, b); y = lerp(100, 1420, k); land = hit(t, [b], .3); G.g.at(y=y, r=lerp(-150, 0, k), sy=1 - .22 * land, sx=1 + .16 * land, show=t >= a)
            if low: G.g.at(x=540 + (500 - 540) / U_, y=960 + (y - 960) / U_, z=(700 + 520) / U_, r=lerp(-150, 0, k), s_=.92 / U_, show=t >= a)
            G.face_is('yell' if t < T[71] + .3 else 'sad', look=(0, -.6) if t < T[71] else (0, .35), lids=.32 if t < T[71] + .3 else .52, brow=-16, wide=1.1 if t < T[71] else 1)
            for i, f in enumerate(s.feet): k = 1 if i else -1; f.at(r=k * (16 + 14 * land), dy=lerp(260, 0, back(t, b - .05, b + .2)), show=t >= b - .05)
            G.reach(0, -60, 250, z=20, show=False); G.reach(1, 60, 250, z=20, show=False); return
        up = back(t, T[4] - .06, T[4] + .2) * (1 - ein(t, T[11] - .05, T[14])); tip = ein(t, T[18] + .06, T[19] + .14); out = ein(t, T[18] + .04, T[19] + .14); slam = hit(t, [T[14]], .28); shout = T[3] - .02 <= t < T[5]
        if t < T[3]: m, lk, ld, br = ('sad', (0, .35), .52, -16) if t < T[1] else ('flat', (.1, -.7), .52, -10)
        elif t < T[4]: m, lk, ld, br = 'o', (-.3, -.9), None, 0
        elif t < T[11]: m, lk, ld, br = 'smile', (.2, -.2), None, 10
        elif t < T[16]: m, lk, ld, br = 'grit', (0, .5), .32, -18
        else: m, lk, ld, br = 'yell', (.7, .3), None, 6
        G.face_is(m, look=lk, lids=ld, brow=br, lift=14 * (ld is None), wide=1.12 if ld is None else 1, tilt=4 * math.sin(t * 9) * (up > .5))
        G.g.at(dy=-250 * up + 40 * slam - 160 * math.sin(out * 3.1), dx=900 * out, r=130 * out, sy=1 - .16 * slam, sx=1 + .12 * slam, dz=150 * min(1, out * 5))
        a = up > .05; G.reach(0, -60, 250, z=20, show=False) if not a else G.reach(0, -235, lerp(120, -235, up), z=50); G.reach(1, 60, 250, z=20, show=False) if not a else G.reach(1, 235, lerp(120, -235, up), z=50)
        for i, f in enumerate(s.feet): k = 1 if i else -1; f.at(r=k * (16 + 5 * math.sin(t * 11 + i) * (1 - tip) + 20 * up), dy=60 * up + 24 * slam, dx=900 * out if out > .15 else 0, show=out < .5)
        k = back(t, T[3] - .08, T[3] + .12, 2.4); s.donkey.at(rx=lerp(85, 0, clamp(k)) - 10 * max(0, k - 1) * 4, show=T[3] - .08 <= t < T[5] - .04, sy=1 + .05 * math.sin(t * 40)); s.dhead.at(r=10 * math.sin(t * 24)); s.jaw.at(r=-24 - 14 * math.sin(t * 38)); [e.at(r=(-14, 22)[i] + 14 * math.sin(t * 30 + i)) for i, e in enumerate(s.ears)]
        knock = clamp((t - T[18] + .04) / .35); s.ru.pose(t, dx=-s.dru * ease(t, T[18] - .1, T[18] + .03)); s.tt.pose(t, dx=500 * knock, dy=-300 * knock + 1100 * knock ** 2, r=150 * knock, dz=200 * knock)
        s.root.at(r=26 * tip, dx=0)
        if t >= T[19] - .05: turn(s.root, ein(t, T[19] - .07, T[19] + .25)); s.root.at(r=26, ry=s.root.p[7], dx=s.root.p[0], dz=s.root.p[2])

class Again(Rut):
    end = True


class Heart(Scene):
    def build(s):
        t, g = s.t, s.g; s.page('plum'); s.rings = [sheet(g, scallop(r, n, .1), c, 430, 1150, 14 + 18 * i) for i, (r, n, c) in enumerate(((980, 20, 'teal'), (800, 18, 'gold'), (640, 16, 'verm'), (490, 14, 'cream')))]
        c = heart(196, 0, 176); s.guy = G = Chump(g, 430, 1035, 150, 1.05, chest=[c]); b = G.body
        for i, (w, col) in enumerate(((172, 'verm'), (146, 'gold'), (118, 'teal'), (90, 'plum'))): sheet(b, hole(rect(250, 250, 0, 176), heart(w, 0, 176)) if i < 3 else rect(250, 250, 0, 176), col, z=-2 - 9 * i, curl=0, th=4)
        h = heart(196)[0]; L = [np.array([p for p in h if p[0] <= .5]), np.array([p for p in h if p[0] >= -.5])]; s.doors = [group(b, k * 98, 176, 16) for k in (-1, 1)]
        for k, d, l in zip((-1, 1), s.doors, L): sheet(d, [l - [k * 98, 0]], 'pink', curl=0); sheet(d, ell(9, None, -k * 80, -14), 'gold', z=6, curl=0)
        j = s.jug = group(g, 0, 0, 380); sheet(j, hole(ell(62, 74, 106, -8), ell(38, 50, 106, -8)), 'gold', z=-8, curl=0); sheet(j, smooth([(-60, -60), (-150, -104), (-138, -56), (-84, 6)], 5), 'gold', z=-10, curl=0); sticker(j, heart(250), 'verm', cut='torn', edge=9); sheet(j, smooth([(-70, -62), (-48, -84), (-22, -76), (-52, -56), (-66, -26), (-80, -36)], 5), 'pink', z=24, curl=0)
        s.jf = [sheet(j, ell(9, 12, k * 34, -14), 'plum', z=22, curl=0) for k in (-1, 1)]; sheet(j, smooth([(-26, 18), (0, 30), (26, 18), (20, 34), (0, 42), (-20, 34)], 5), 'plum', z=22, curl=0)
        s.table = sheet(g, wave(1560, 900, 3, 9), 'teal', 540, 1408, 300, cut='torn', curl=0, th=9); [sheet(g, wave(1560, 700, 6, 16, .4), c, 540, 1530 + 80 * i, 316 + 12 * i, cut='torn', curl=0, edge=6) for i, c in enumerate(('gold', 'pink', 'verm', 'plum'))]
        c = s.cup = group(g, 748, 1400, 330); gl, w = glyphs('CUP', 150); body = smooth([(-172, -250), (0, -254), (172, -250), (150, -30), (128, 0), (-128, 0), (-150, -30)], 8); sheet(c, hole(ell(66, 72, 190, -140), ell(40, 46, 190, -140)), 'gold', z=-6, curl=0); sheet(c, body, 'plum', z=0, curl=0); s.liq = sheet(c, smooth([(-160, 4), (-100, -5), (-50, 5), (0, -5), (50, 5), (100, -5), (160, 4), (126, 196), (0, 200), (-126, 196)], 4), 'verm', 0, 0, 10, curl=0)
        sheet(c, body, 'plum', z=-30, curl=0, sc=1.0); sheet(c, [grow(body, 1)[0]] + [l for _, ls in gl for l in [ls[0] + [0, -128]]], 'cream', z=26, curl=0, th=9, step=6); [sheet(c, [l + [0, -128]], 'cream', z=26, curl=0, th=9, step=5) for _, ls in gl for l in ls[1:]]; sheet(c, smooth([(-180, -262), (0, -268), (180, -262), (178, -238), (0, -242), (-178, -238)], 6), 'gold', z=38, curl=0)
        s.stream = [sheet(g, smooth([(-22, 0), (20, -6), (26 + d, 90), (14, 190), (20 - d, 300), (-20, 300), (-14 - d, 190), (-28, 90)], 6), 'verm', 0, 0, 350, curl=0) for d in (9, -7)]
        s.drops = [sheet(g, ell(13), 'verm', 0, 0, 390, curl=0) for _ in range(5)]
        o = t[24] - .03
        s.row(340, 130, [('YOU', 19), ('PULL', 20), ('OUT', 21)], o); s.row(490, 150, [('YOUR', 22), ('HEART', 23, dict(way='slam', col='verm'))], o)
        s.row(340, 140, [('NOW', 24), ('FILL', 25, dict(col='verm'))]); s.row(495, 140, [('UP', 26, dict(way='pop', col='gold')), ('A', 27)])
    def pose(s, t):
        T = s.t; bt = s.beat(t); G = s.guy; under(s.root) if t < T[19] + .28 else s.root.at()
        for i, r in enumerate(s.rings): r.at(r=(6, -8, 10, -12)[i] * t, s_=1 + .03 * bt * (1 + .3 * i))
        for w in s.words: w.pose(t)
        op = back(t, T[20] - .05, T[21] + .02, 1.2); [d.at(ry=k * 128 * op) for k, d in zip((-1, 1), s.doors)]
        pull = eout(t, T[22] - .02, T[23] + .02); jx, jy = lerp(430, 640, pull), lerp(1220, 925, pull); tilt = -58 * back(t, T[25] - .1, T[25] + .1) * (1 - ease(t, T[28] + .25, T[28] + .4)); jx += 170 * ease(t, T[24], T[25]); jy -= 60 * ease(t, T[24], T[25])
        b = back(t, T[23] - .02, T[23] + .16); s.jug.at(jx, jy, r=tilt + 6 * math.sin(t * 9) * (pull > 0), s_=lerp(.62, 1.0, pull) * (1 + .12 * hit(t, [T[23]], .3)), z=lerp(185, 402, clamp(pull * 3)), show=True)
        G.breathe(t, bt); hx, hy = (jx + 100 - 430) / 1.05, (jy + 30 - 1035) / 1.05
        if t < T[20]: G.reach(0, -118, 200, z=70); G.reach(1, 118, 200, z=70)
        elif pull < .05: G.reach(0, -190, 176, z=80); G.reach(1, 60, 190, z=95)
        else: G.reach(0, -165, 265, z=70); G.reach(1, hx, hy, z=192)
        G.face_is(('flat' if t < T[20] else 'grit' if t < T[23] - .05 else 'smile' if t < T[25] else 'o'), look=(clamp((jx - 430) / 300), clamp((jy - 840) / 260, -1, 1)), lids=.52 if t < T[20] else .32 if t < T[23] - .05 else None, brow=-10 if t < T[23] else 8, lift=10 * (t >= T[23]), tilt=(-5 if t < T[23] else 6) + 2 * math.sin(t * 6))
        pour = T[25] <= t < T[28] + .3; q = int(t * TPS) % 2; [x.at(748 - 38, 905, show=pour and i == q) for i, x in enumerate(s.stream)]
        lv = ease(t, T[25] + .08, T[28] + .15); s.liq.at(dy=-8 - 200 * lv, dx=5 * math.sin(t * 13), sy=max(.02, lv), show=lv > .04); ci = back(t, T[24] - .12, T[24] + .1); s.cup.at(dx=700 * (1 - ci), r=14 * (1 - ci), show=t > T[24] - .1, sx=1 + .07 * hit(t, [T[28]], .3), sy=1 - .06 * hit(t, [T[28]], .3) + .04 * hit(t, [T[26]], .2))
        for i, d in enumerate(s.drops): p = (t * 2.6 + i * .37) % 1; a = (i - 2) * .5; d.at(735 + a * 230 * p, 1150 - 210 * p + 300 * p * p, s_=1.2 - .5 * p, show=pour and lv > .1)
        k = ein(t, T[29] - .02, T[29] + .22)
        if k > 0: s.root.at(dy=-2300 * k)                       # the whole page is pulled up and the next one is under it


class Tears(Scene):
    def build(s):
        t, g = s.t, s.g; s.page('plum'); s.halo = [sheet(g, scallop(r, n, .1), c, 500, 860, 12 + 16 * i) for i, (r, n, c) in enumerate(((760, 22, 'verm'), (640, 20, 'plum'), (560, 18, 'gold'), (450, 16, 'verm'), (385, 14, 'cream')))]
        s.guy = Chump(g, 500, 965, 150, .86, body=True); [sheet(g, wave(1560, 900, n, 18, .5), c, 540, y, z, cut='torn', curl=0, edge=8) for n, c, y, z in ((4, 'teal', 1470, 260), (5, 'cream', 1560, 420), (4, 'teal', 1610, 436), (5, 'gold', 1730, 450))]
        s.girl = Girl(g, 500, 1430, 330, 1.12); sheet(g, smooth([(-60, 0), (60, 0), (110, 160), (-110, 160)], 5), 'teal', 500, 1405, 312, curl=0)
        u = s.umb = group(g, 500, 1236, 372, 0, .84); sheet(u, rect(13, 330, 175, 120), 'gold', z=-60, curl=0); rim = [(-330, 0), (-300, -96), (-215, -176), (-110, -216), (0, -226), (110, -216), (215, -176), (300, -96), (330, 0), (275, -26), (220, 0), (165, -28), (110, 0), (55, -28), (0, 0), (-55, -28), (-110, 0), (-165, -28), (-220, 0), (-275, -26)]
        sticker(u, smooth(rim, 5), 'pink', cut='scissor', step=9); [sheet(u, smooth([(a * .1, -222), (b * .1 + 6, -222), (b * .8, -110), (b, -8), ((a + b) / 2, -24), (a, -8), (a * .8, -110)], 5), 'verm', z=17, curl=0) for a, b in ((-220, -110), (0, 110), (220, 322))]; sheet(u, ell(13, 20, 0, -236), 'gold', z=8, curl=0)
        s.gw = Word(g, 'GIRL', 122, 500, 1158, 430, tw=t[36], way='slam', edge=11); s.words.append(s.gw)
        def tear(k, col='teal'): return smooth([(0, -86 * k), (26 * k, -34 * k), (48 * k, 14 * k), (34 * k, 52 * k), (0, 64 * k), (-34 * k, 52 * k), (-48 * k, 14 * k), (-26 * k, -34 * k)], 6)
        s.fall = [sticker(g, tear(.42 + .1 * (i % 2)), 'teal', 0, 0, 300, edge=5) for i in range(8)]; s.big = []
        for i, c in enumerate('TEARS'):
            d = group(g, 452 + 108 * i, 520, 250); sticker(d, tear(1.06), 'teal', edge=7); sheet(d, glyphs(c, 74)[0][0][1], 'cream', 0, 12, 24, curl=0, step=5); s.big.append(d)
        o = t[33] - .02; k = dict(back='verm'); s.row(335, 140, [("DON'T", 29, k), ('WASTE', 30, k)], o); s.word('YOUR', 88, 215, 510, 31, o, back='verm')
        s.row(345, 130, [('ON', 33, k), ('A', 34, k)]); s.sw = [s.word(c, 155, 165 + 140 * i, 500, t[35] + .085 * i, z=200, way='slam', col=q, back='verm' if q == 'gold' else 'cream', edge=12) for i, (c, q) in enumerate(zip("#$@!", ('gold', 'plum', 'gold', 'plum')))]; s.word("IN'", 118, 800, 505, t[35] + .36, back='verm')
        cn = s.canopy = group(g, 500, 1060, 700)
        for i in range(12):
            a = i * math.pi / 6 - math.pi / 2; b = math.pi / 12; r = 800; sheet(cn, smooth([(0, 0), (r * .6 * math.cos(a - b), r * .6 * math.sin(a - b)), (r * math.cos(a - b), r * math.sin(a - b)), (r * .93 * math.cos(a), r * .93 * math.sin(a)), (r * math.cos(a + b), r * math.sin(a + b)), (r * .6 * math.cos(a + b), r * .6 * math.sin(a + b))], 5), ('verm', 'pink')[i % 2], z=i % 2, curl=0, cut='clean')
        sheet(cn, ell(84), 'gold', z=14, curl=0)
    def pose(s, t):
        T = s.t; bt = s.beat(t); G = s.guy; under(s.root) if t < T[29] + .25 else s.root.at()
        for i, r in enumerate(s.halo): r.at(r=(5, -7, 9, -11, 13)[i] * t, s_=1 + .03 * bt)
        for w in s.words: w.pose(t)
        sob = math.sin(t * 15); G.breathe(t, bt); G.face_is('yell' if t < T[33] or t > T[35] - .03 else 'sad', look=(0, .5), lids=.97 if t < T[32] else .52 if t < T[35] else .32, brow=-24, nod=7 * sob, tilt=3 * math.sin(t * 5), wide=1); G.reach(0, -175, 60 + 8 * sob, z=70); G.reach(1, 175, 60 - 8 * sob, z=70)
        for i, d in enumerate(s.big):
            a = T[32] + .05 * i - .02; f = T[33] + .07 * i; k = back(t, a, a + .14); q = ein(t, f, f + .42); x0, y0 = 452 + 108 * i, 520; x1 = 500 + (i - 2) * 118; sx = (x1 - 500) * 1.0; b = clamp((t - f - .42) / .4)
            d.at(lerp(x0, x1, q) + sx * 1.6 * b, lerp(y0, 1020 + .0016 * (x1 - 500) ** 2, q) - 260 * b + 620 * b * b, s_=(k if q == 0 else 1) * (1 - .35 * b), r=(i - 2) * 30 * b, z=250 + 220 * q, show=t >= a and b < 1)
        for i, d in enumerate(s.fall):
            k = -1 if i % 2 else 1; p = (t * 1.7 + i * .29) % 1; q = clamp((p - .55) / .45); fall = clamp(p / .55); d.at(500 + k * (54 + 80 * fall + 150 * q), 815 + 225 * fall ** 1.7 - 90 * q + 260 * q * q, s_=min(1, .4 + fall * 1.4) * (1 - .4 * q), z=300 + 140 * fall, r=k * 50 * q)
        bump = hit(t, [T[33] + .42 + .07 * i for i in range(5)], .1); chew = int(t * 5) % 2; s.girl.face_is(look=(-.6 if t < T[35] else .5, -.2 if t < T[36] else -1), lips=chew, shut=int(t * 12) % 23 in (0, 1)); s.girl.g.at(r=3 * math.sin(t * 3))
        z = eout(t, T[37] - .18, T[37] + .06); s.umb.at(dy=7 * bump, r=2 * math.sin(t * 4), show=z < .12); s.gw.g.show(s.gw.g.vis and z < .12); s.canopy.at(500, lerp(1060, 960, z), s_=lerp(.3, 2.0, z), r=90 * z, show=z > 0)


class World(Scene):
    def build(s):
        t, g = s.t, s.g; s.page('pink'); s.rays = rays(g, 500, 850, 10, 14, 1700, 'verm'); s.bk = [sheet(g, scallop(430, 16, .1), 'plum', 500, 850, 26), sheet(g, scallop(370, 16, .1), 'gold', 500, 850, 44)]
        sheet(g, wave(1560, 900, 3, 22), 'plum', 540, 1580, 60, cut='torn', curl=0); sheet(g, wave(1560, 900, 5, 18, .5), 'teal', 540, 1690, 80, cut='torn', curl=0)
        w = s.world = group(g, 500, 850, 200); sticker(w, ell(278), 'teal', edge=12); s.land = group(w, 0, 0, 12)
        for q in ([(-272, -40), (-240, -140), (-150, -232), (-40, -262), (60, -262), (150, -226), (60, -196), (-30, -206), (-90, -170), (-150, -110), (-170, -10), (-150, 90), (-190, 150), (-252, 90)], [(160, -200), (236, -120), (270, -10), (246, 110), (196, 170), (160, 110), (176, 20), (150, -70), (118, -130)], [(-60, 236), (30, 214), (96, 232), (20, 268)]): sheet(s.land, smooth(q, 5), 'gold', cut='torn', edge=6, curl=0)
        s.face = Girl(w, 0, 148, 26, 1.95, head=False); sheet(w, hole(ell(278), ell(262)), 'plum', z=11, curl=0, th=3)
        s.guy = G = Chump(g, 500, 1430, 150, .78); s.brain = b = group(g, 500, 1100, 420)
        sticker(b, scallop(92, 9, .12), 'pink', edge=7); [sheet(b, smooth([(x, y), (x + 26, y - 22), (x + 52, y), (x + 34, y + 20), (x + 44, y + 34), (x + 22, y + 26), (x + 28, y + 6), (x + 10, y + 8)], 5), 'verm', z=17, curl=0, th=3) for x, y in ((-72, -34), (-14, -46), (22, 0), (-64, 18), (-14, 24))]; [sheet(b, ell(17), 'cream', k * 26, 0, 21, curl=0) for k in (-1, 1)]; s.be = [sheet(b, ell(7), 'plum', k * 26, 0, 27, curl=0) for k in (-1, 1)]
        # the whirl: rings, each deeper than the one round it
        s.wh = group(g, 500, 850, 0); s.ring = []; C = ['verm', 'gold', 'plum', 'pink', 'cream', 'teal', 'verm', 'gold', 'plum']; R = [1500, 730, 612, 512, 420, 336, 262, 196, 138, 90]
        for i in range(9): n = 18 - i; s.ring.append(sheet(s.wh, hole(ell(R[i]) if i == 0 else ell(R[i] * 1.5), scallop(R[i + 1], n, .12)), C[i], z=560 - 58 * i, curl=0, th=7, step=10))
        s.pg = s.g.kids[0]; s.floor = sheet(s.wh, ell(120), 'plum', z=20, curl=0)
        o = t[42] - .03; s.row(335, 130, [('YOU', 37), ('MADE', 38), ('HER', 39)], o); s.row(465, 105, [('YOUR', 40)], o); s.word('WORLD', 185, 495, 1075, 41, o, way='slam', z=330, col='gold', width=780)
        o = t[47] - .03; s.row(335, 130, [('NOW', 42), ('SHE', 43), ('GOT', 44)], o); s.row(480, 135, [('YOUR', 45), ('BRAIN', 46, dict(way='slam', col='pink'))], o)
        s.row(335, 130, [('ALL', 47), ('UP', 48, dict(way='pop', col='gold')), ('IN THE', 49)], z=700)
        s.wl = [(Word(s.wh, c, 150, 0, 0, 640, tw=t[51] - .05 + .03 * i, way='slam', back='plum', edge=13), i) for i, c in enumerate('WORLD')]
    def pose(s, t):
        T = s.t; bt = s.beat(t); G = s.guy; s.root.at(); s.rays.at(r=t * 8); [b.at(r=(-1) ** i * t * 12, s_=1 + .05 * bt) for i, b in enumerate(s.bk)]
        for w in s.words: w.pose(t)
        A = T[42]; op = eout(t, T[46] + .10, T[48] + .05); whirl = t >= T[46] + .10
        s.world.at(dy=-10 * bt + 14 * hit(t, [T[41]], .25), r=5 * math.sin(t * 4), s_=back(t, T[37] - .02, T[37] + .2) * (1 - .3 * op) if t < T[46] + .3 else .01, show=op < .55); s.land.at(dx=10 * math.sin(t * 3))
        s.face.face_is(look=(0, .3) if t < A else (0, 1), shut=T[40] <= t < T[40] + .17, lips=1 if t >= T[45] - .1 else 0)
        lidup = back(t, T[45] - .05, T[45] + .12) * (t < T[47] + .2); G.breathe(t, bt); G.fringe.at(dy=-90 * lidup, r=38 * lidup, dx=70 * lidup); G.hair[1].at(dy=-90 * lidup, r=30 * lidup, dx=70 * lidup); G.hair[0].at(dy=-60 * lidup, r=20 * lidup, dx=50 * lidup)
        gone = ease(t, T[47] - .1, T[51]); ang = 360 * gone + 90; rr = lerp(570, 300, gone)
        if t < T[47] - .1: G.g.at(sy=1 - .08 * hit(t, [T[41]], .25), dy=20 * hit(t, [T[41]], .25))
        else: G.g.at(500 + rr * math.cos(math.radians(ang)), 850 + rr * math.sin(math.radians(ang)), r=ang - 90 + 300 * (t - T[47]), s_=lerp(.8, .46, gone), z=640)
        G.face_is('smile' if t < A else 'o' if t < T[46] else 'sick', look=(0, -.9), eyes='heart' if t < A else 'dot' if t < T[46] - .04 else 'swirl', lids=None, spin=t * 500, brow=8, lift=10); G.reach(0, -262, -235 + 14 * bt, z=130) if t < T[47] else G.reach(0, -210, -120, z=60); G.reach(1, 262, -235 + 14 * bt, z=130) if t < T[47] else G.reach(1, 210, -120, z=60)
        f = ease(t, T[46] - .02, T[47] + .1); b0 = back(t, T[45] - .02, T[46] + .02); s.brain.at(500, lerp(lerp(1160, 1010, b0), 850, f), s_=(.75 + .35 * hit(t, [T[46]], .25)) * lerp(1, .75, f), r=700 * max(0, t - T[46]), z=lerp(300, 420, b0), show=t >= T[45]); [e.at(dx=5 * math.sin(t * 20 + i), dy=5 * math.cos(t * 20)) for i, e in enumerate(s.be)]
        z = ein(t, T[52] - .05, T[52] + .22)                     # into the hole: every ring flies past
        for i, r in enumerate(s.ring): k = eout(t, T[46] + .10 + .028 * (8 - i), T[47] + .28 + .02 * (8 - i)); m = lerp(.12, 1, k) if i else lerp(.5, 1, op); r.at(r=(1 if i % 2 else -1) * (34 + 15 * i) * (t - T[46]), s_=m * (1 + (2.2 + 1.6 * i) * z * (1 + z * 3)) * (1 + .03 * bt), show=whirl and m * (1 + 30 * z) > 0)
        s.floor.at(show=whirl and z <= 0); s.brain.show(s.brain.vis and z < .3); G.g.show(z < .2)
        for w, i in s.wl: a = math.radians(-90 + (i - 2) * 35 + 110 * max(0, t - T[51] - .12) - 4); w.pose(t, x=262 * math.cos(a), y=262 * math.sin(a), r=math.degrees(a) + 90); w.g.show(w.g.vis and z < .25)
        if z > 0: [w.g.show(False) for w in s.words if z > .25]
        for q in (s.rays, *s.bk): q.show(op < .9)
        if op >= .95: [k.show(False) for k in s.g.kids if k not in (s.wh, s.brain, G.g) and k not in [w.g for w in s.words]]; s.pg.show(z <= 0)
        else: [k.show(True) for k in s.g.kids if k not in (s.wh, s.brain, G.g, s.world, s.rays, *s.bk) and k not in [w.g for w in s.words]]


class Stomach(Scene):
    def build(s):
        t, g = s.t, s.g; s.page('gold'); s.halo = [sheet(g, scallop(r, n, .1), c, 500, 1100, 12 + 15 * i) for i, (r, n, c) in enumerate(((1020, 22, 'cream'), (860, 20, 'gold'), (720, 18, 'verm'), (600, 16, 'gold'), (490, 14, 'plum')))]
        s.guy = Chump(g, 500, 965, 120, 1.0, skin='teal'); b = s.belly = group(g, 500, 1222, 230)
        s.rg = [sheet(b, hole(scallop(R, n, d), scallop(r, m, .10)), c, z=z, curl=0, th=7, step=9) for R, n, d, r, m, c, z in ((296, 20, .03, 222, 16, 'pink', 70), (270, 18, .05, 200, 15, 'cream', 52), (262, 18, .05, 180, 14, 'verm', 34), (255, 18, .05, 160, 13, 'gold', 16))]; s.sky = sheet(b, ell(200), 'plum', z=-60, curl=0)
        s.cloud = [sheet(b, join(ell(40, 26, 0, 0), ell(30, 30, 30, -12), ell(28, 24, -30, -8)), 'cream', k * 62, -98 + 14 * k, -46 + 4 * k, curl=0) for k in (-1, 1)]; s.bolt = sheet(b, poly((0, 0), (26, 0), (8, 34), (28, 34), (-14, 96), (0, 48), (-18, 48)), 'gold', -50, -78, -40, curl=0)
        s.sea = [sheet(b, wave(360, h, 3, 13, .5), c, 0, y, z, curl=0, cut='torn', edge=5) for h, c, y, z in ((150, 'teal', 26, -34), (118, 'cream', 62, -14), (100, 'teal', 74, -6))]
        s.boat = q = group(b, 0, 10, -24); sheet(q, smooth([(-56, -6), (56, -6), (36, 28), (-36, 28)], 4), 'verm', curl=0, step=8); sheet(q, rect(6, 84, 0, -46), 'gold', z=-2, curl=0); sheet(q, poly((6, -88), (6, -14), (52, -14)), 'cream', z=2, curl=0); sheet(q, poly((-4, -76), (-4, -14), (-38, -14)), 'pink', z=2, curl=0)
        s.fl = []; F = [('teal', 0, 4), ('cream', 150, 5), ('teal', 190, 4), ('pink', 400, 5), ('plum', 450, 4), ('cream', 660, 5), ('teal', 700, 4)]
        for i, (c, y, n) in enumerate(F): s.fl.append((sheet(g, wave(1700, 2700, n, 44, .6), c, 540, 2300, 420 + 16 * i, cut='torn', curl=0, edge=10), y))
        s.boat2 = q = group(g, 0, 0, 560, 0, 2.0); sheet(q, smooth([(-56, -6), (56, -6), (36, 28), (-36, 28)], 4), 'verm', curl=0, step=8); sheet(q, rect(6, 84, 0, -46), 'gold', z=-2, curl=0); sheet(q, poly((6, -88), (6, -14), (52, -14)), 'cream', z=2, curl=0); sheet(q, poly((-4, -76), (-4, -14), (-38, -14)), 'pink', z=2, curl=0)
        j = s.jet = group(g, 500, 925, 560); s.jl = [sheet(j, smooth([(-w * .16, 0), (0, -14), (w * .16, 0), (w * .42, 260), (w * .75, 620), (w, 1250), (-w, 1250), (-w * .75, 620), (-w * .42, 260)], 8), c, z=12 * i, cut='torn', curl=0, edge=7) for i, (w, c) in enumerate(((330, 'teal'), (225, 'cream'), (165, 'teal'), (80, 'pink')))]
        s.spit = [sheet(g, ell(20 + 7 * (i % 3)), ('teal', 'cream', 'pink')[i % 3], 0, 0, 640 + 8 * i, curl=0) for i in range(8)]
        o = t[57] - .03; s.row(335, 130, [("YOU'RE", 52), ('SICK', 53, dict(col='teal'))], o, z=300); s.row(455, 80, [('TO', 54), ('YOUR', 55)], o, z=300); s.word('STOMACH', 150, 495, 1370, 56, o, way='slam', z=400, width=700, col='pink')
        s.row(335, 130, [("YOU'RE", 57), ('ABOUT', 58)], z=300); s.row(455, 80, [('TO', 59)], z=300); s.hurl = Word(g, 'HURL', 300, 508, 920, 620, tw=t[60], way='slam', width=640, edge=15); s.words.append(s.hurl)
    def pose(s, t):
        T = s.t; bt = s.beat(t); G = s.guy; under(s.root) if t < T[52] + .23 else s.root.at(); H_ = T[60]
        for i, r in enumerate(s.halo): r.at(r=(8, -9, 11, -13, 15)[i] * t, s_=1 + .035 * bt)
        for w in s.words: w.pose(t)
        up = ease(t, T[57], H_); sw = lerp(.90, .98, up) * (1 + .03 * math.sin(t * 9)); s.belly.at(r=5 * math.sin(t * 6), s_=sw)
        for i, r in enumerate(s.rg): k = back(t, T[52] - .1 + .06 * i, T[53] + .12 + .06 * i, 1.4); r.at(r=(-1) ** i * 24 * t, s_=max(.05, k), dz=0)
        s.sky.at(s_=max(.05, ease(t, T[52] - .1, T[53] + .1)))
        for i, w in enumerate(s.sea): w.at(dx=16 * math.sin(t * 7 + i * 2), dy=8 * math.cos(t * 7 + i) - 62 * up)
        s.boat.at(dy=9 * math.cos(t * 7) - 62 * up, r=20 * math.sin(t * 7), dx=10 * math.sin(t * 3.5)); s.bolt.at(show=int(t * 4) % 2 == 0); [c.at(dx=6 * math.sin(t * 5 + i)) for i, c in enumerate(s.cloud)]
        sh = math.sin(t * 40) * up * 7; G.breathe(t, bt); G.face_is('sick' if t < T[58] else 'puff' if t < H_ - .05 else 'yell', flap=9 * math.sin(t * 38) * (t > H_ - .1), look=(.2 * math.sin(t * 5), .8 if t < T[58] else -.2), lids=.52 if t < T[58] else None, brow=-14, puff=1 + 1.1 * ease(t, T[57], T[59] + .05) * (t < H_ - .05), tilt=5 * math.sin(t * 5) + sh, wide=1 + .16 * up, nod=-26 * ease(t, T[59], H_ - .06) * (t < H_) + 16 * (t >= H_)); G.reach(0, -205, 235, z=120); G.reach(1, 205, 235, z=120)
        f = clamp((t - H_ + .06) / (T[61] - .02 - H_ + .06)) ** .85
        for i, (w, y) in enumerate(s.fl): w.at(540 + 60 * math.sin(t * 9 + i * 1.3), lerp(2300 + y * .3, -260 + y * .25, clamp(f * 1.12 - .02 * i)), show=f > 0)
        s.hurl.pose(t, dy=lerp(330, -60, f), r=-6 + 8 * math.sin(t * 9)); q = clamp((t - H_ + .1) / .3); s.jet.at(show=t >= H_ - .1, sx=lerp(.55, 1.5, q), sy=lerp(.6, 1.2, q), r=3 * math.sin(t * 40)); [n.at(dx=14 * math.sin(t * 50 + i * 2)) for i, n in enumerate(s.jl)]
        for i, d in enumerate(s.spit): a = math.radians(20 + 20 * i); u = clamp((t - H_ + .12) / .34); d.at(500 + 560 * u * math.cos(a), 900 + 420 * u * math.sin(a) - 260 * u * (1 - u) + 200 * u * u, show=0 < u < 1)
        s.boat2.at(lerp(590, 850, f), lerp(1030, 560, f), s_=lerp(1.0, 2.1, f), r=24 * math.sin(t * 13) - 30 * (1 - f), show=t >= H_ - .1)


class Oysters(Scene):
    def build(s):
        t, g = s.t, s.g; s.page('teal'); s.halo = [sheet(g, scallop(r, n, .1), c, 500, 860, 12 + 15 * i, shade=q) for i, (r, n, c, q) in enumerate(((1040, 22, 'teal', .72), (860, 20, 'teal', 1.0), (680, 18, 'teal', .72), (500, 16, 'teal', 1.0)))]
        s.weed = []
        for x, y, k, c in ((40, 1450, 1.5, 'verm'), (960, 1440, 1.7, 'pink'), (1040, 1480, 1.2, 'gold'), (-30, 1490, 1.1, 'pink'), (880, 1500, 1.0, 'verm')):
            w = group(g, x, y, 90, 0, k); sheet(w, smooth([(-18, 60), (-30, -60), (6, -150), (-26, -250), (4, -390), (22, -250), (44, -150), (12, -60), (24, 60)], 7), c, curl=4); s.weed.append(w)
        for i, (y, c, n) in enumerate(((1400, 'plum', 3), (1520, 'gold', 4), (1640, 'pink', 5), (1750, 'verm', 4))): sheet(g, wave(1560, 900, n, 20, .4), c, 540, y, 130 + 24 * i, cut='torn', curl=0, edge=8)
        s.oy = [s.oyster(g, x, y, z, k, a, b) for x, y, z, k, a, b in ((262, 610, 170, 1.0, 'plum', 'pink'), (728, 690, 170, 1.0, 'verm', 'gold'), (252, 1000, 200, 1.0, 'verm', 'gold'), (720, 1090, 200, 1.0, 'plum', 'pink'))]; s.ow = []
        for o, tx, i, c in zip(s.oy, ("THERE'S", 'PLENTY', 'OF', 'OYSTERS'), (61, 62, 63, 64), ('verm', 'plum', 'plum', 'verm')): s.ow.append(Word(o[0], tx, 118 if tx == 'OF' else 100, 0, -112, 36, tw=t[i], way='pop', col=c, back=None, width=300, wob=3))
        s.big = s.oyster(g, 500, 1130, 330, 2.02, 'plum', 'pink'); s.pearl = sun(g, 500, 960, 520); s.guy = Chump(g, 500, 1540, 260, .8)
        s.bub = [sheet(g, hole(ell(24), ell(17)), 'cream', 0, 0, 300, curl=0, th=4, sc=.6 + .3 * (i % 3)) for i in range(9)]
        s.row(335, 135, [("YOU'LL", 65), ('FIND', 66, dict(col='gold'))], z=420); s.row(485, 135, [('A', 67), ('NEW', 68)], z=420); s.pw = s.word('PEARL', 190, 495, 1300, 69, way='slam', z=640, width=620, col='verm')
    def oyster(s, g, x, y, z, k, a, b):
        """A shell seen from the front: the lid stands up behind the lower half when open and folds down over it when shut."""
        o = group(g, x, y, z, 0, k); fan = [np.array([(0, 8), (-90, 2)] + [((206 + 13 * abs(math.sin(u * 4.5))) * -math.cos(u), -14 - (212 + 13 * abs(math.sin(u * 4.5))) * math.sin(u) ** .75) for u in np.linspace(.12, math.pi - .12, 90)] + [(90, 2)], float)]
        low = group(o, 0, 0, 14); sticker(low, [q * [1, -.42] for q in fan], a, edge=6); [sheet(low, smooth([(x0 * .3, 8), (x0 * .3 + 10, 8), (x0 + 12, 74 - abs(x0) * .16), (x0 - 12, 74 - abs(x0) * .16)], 4), b, z=16, curl=0, th=3) for x0 in (-140, -72, 0, 72, 140)]; e = [(sheet(low, ell(22, 25), 'cream', i * 62, 34, 24, curl=0), sheet(low, ell(9), 'plum', i * 62, 34, 32, curl=0)) for i in (-1, 1)]
        lid_ = group(o, 0, 0, 20); sheet(lid_, [q * .87 + [0, -9] for q in fan], 'pink' if k > 1.5 else 'cream', z=4, curl=0); sheet(lid_, fan, a, z=-5, curl=0)
        [sheet(lid_, smooth([(x0 * .3 - 5, -20), (x0 * .3 + 5, -20), (x0 + 13, -205 + abs(x0) * .42), (x0 - 13, -205 + abs(x0) * .42)], 4), b, z=-12, curl=0, th=3) for x0 in (-140, -72, 0, 72, 140)]
        return o, lid_, low, e
    def pose(s, t):
        T = s.t; bt = s.beat(t); G = s.guy; dr = ein(t, T[70] - .10, T[70] + .17); s.root.at(); s.g.at(-W / 2, -H / 2 + 2300 * dr)
        for i, r in enumerate(s.halo): r.at(r=(6, -8, 10, -12)[i] * t, s_=1 + .03 * bt)
        for i, w in enumerate(s.weed): w.at(r=9 * math.sin(t * 4 + i * 1.7))
        for w in s.words: w.pose(t)
        B = T[65] - .05; k = back(t, B - .05, B + .2, 1.2); away = ein(t, B - .06, B + .16)
        for i, (o, l, low, e) in enumerate(s.oy):
            a = T[61 + i]; op = back(t, a - .1, a + .09, 2.2); q = back(t, T[61] - .16 + .05 * i, T[61] + .06 + .05 * i); d = -1 if i % 2 == 0 else 1
            l.at(rx=lerp(158, 0, op) if op <= 1 else -60 * (op - 1)); o.at(s_=max(.02, q) * (1 + .06 * hit(t, [a], .2)), dx=d * 800 * away, r=d * 30 * away + 3 * math.sin(t * 5 + i), show=q > 0 and away < 1); [p.at(dx=4 * math.sin(t * 3 + i), dy=-6 if t >= a else 6) for _, p in e]; s.ow[i].pose(t)
        o, l, low, e = s.big; P = T[68] + .06; op = back(t, P - .13, P + .08, 1.9); jit = math.sin(t * 50) * 3 * (B < t < P - .1); o.at(dy=lerp(1100, 0, clamp(k)) - 20 * max(0, k - 1), r=jit, s_=2.02 * (1 + .05 * hit(t, [P], .25)), show=t > B - .05); l.at(rx=lerp(156, -4, min(op, 1)) - 30 * max(0, op - 1)); [p.at(dy=lerp(2, -8, clamp(op)), dx=3 * math.sin(t * 8)) for _, p in e]
        up = ease(t, T[70] - .14, T[70] + .09); s.pearl.at(500, lerp(948, 600, up) - 2300 * dr, z=lerp(470, 76, up), s_=lerp(.40, 1, up) * (1 + .08 * hit(t, [P], .2)), show=t >= P - .1, r=0)
        s.pw.pose(t); y = lerp(1900, 1510, back(t, T[61] - .1, T[61] + .15)); dn = ease(t, B, B + .15)
        look = [(-.8, -.8), (.8, -.7), (-.9, -.4), (.9, -.2)][sum(t >= T[q] - .04 for q in (62, 63, 64))] if t < B else (0, -1); G.breathe(t, bt)
        G.g.at(lerp(500, 215, dn), lerp(y, 1530, dn), s_=lerp(.8, .78, dn), z=560 if dn > 0 else 260, r=4 * math.sin(t * 5)); G.face_is('o' if t < T[62] else 'flat' if t < T[64] else 'sad' if t < B else 'o' if t < P else 'smile', look=look, lids=None if t < T[62] else .32 if t < B else None, eyes='heart' if t >= P - .02 else 'dot', brow=6, lift=8, spin=t * 700); G.reach(0, -230, -60 if t < P else -190, z=60); G.reach(1, 230, -60 if t < P else -190, z=60)
        for i, b in enumerate(s.bub): p = (t * .55 + i * .137) % 1; b.at(80 + (i * 211) % 940 + 24 * math.sin(t * 5 + i), 1700 - 1700 * p)


def build(tm, beats):
    """The scenes with the time each is on the table (they overlap where one opens on to the next)."""
    t = tm; e = 1e-3
    plan = [(Rut, 0, t[19] + .26), (Heart, t[19] - .17, t[29] + .22), (Tears, t[29] - .02, t[37] + .03), (World, t[37] + .03, t[52] + .23), (Stomach, t[52] - .05, t[61] - .03), (Oysters, t[61] - .03, t[70] + .17), (Again, t[70] - .2, 99)]
    out = []
    for C, a, b in plan: s = C(tm, beats); s.a, s.b = a - e, b - e; out.append(s)
    return out
