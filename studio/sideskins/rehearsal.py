"""`rehearsal` (campaign cq_band): The band's rehearsal room seen from the front, one bulb a half: a drummer at a kit on
the left (a friend dancing in the doorway behind), a bassist in front of an amp on the right (a friend sat on the amp,
filming on a phone). A half whose part is heard has its light on and everyone in it plays or moves with that part; the
other is the room with the light off, grey, everyone in it still. The one who never stops: a metronome on a stool.

This file also holds the people of the jamming skins (`Look`, `Figure`, `topdown`, and the small helpers under them):
original, faceless, flat-shaded figures drawn in code, shared by rehearsal, looper, pads, fretboard, tape, daw and jam."""
import math, os, random
import numpy as np
import cv2
from sideskins import PW, PH, REPO, height, at, shade, confetti

CAMPAIGN = 'cq_band'
# The band's own page: warm, a room at night. A serif title like a gig poster, condensed captions; the palettes are
# coloured light gels on a warm bulb (the drums' gel, the bass's gel).
THEME = dict(font='Fraunces.ttf', wt=900, cap='BarlowCondensed-Medium.ttf', cwt=None, bg=(20, 15, 12), ink=(246, 234, 214), dim=(160, 140, 118), rule=(58, 46, 38), case=None, px=1,
             palettes={'tungsten': ((255, 168, 72), (96, 196, 255)), 'gels': ((255, 84, 96), (130, 130, 255)), 'moss': ((236, 210, 90), (110, 220, 170))})
# Said the way a band leader calls it in the room.
SAYS = dict(open=('Full band. Play when lit.', 'Your light on, you play.'), left1=('Drummer, you are up.', 'Just the {L}.'), left2=('Bass, hands off.', 'Let the kit breathe.'),
            right1=('Drummer, sticks down.', 'Bass, take it.'), right2=('Good. Now trade.', 'Listen for your cue.'), swap2='Two beats each.', swap1='One beat each. Stay tight.',
            count='Everybody drop out.', all='FULL BAND.', egg=('The metronome on the {side}', 'never stopped ticking.'), ask=('Did it skip a beat', 'when the room went dark?'))

HW = PW // 2
CREAM = (232, 222, 200); CHROME = (176, 178, 184); BRASS = (214, 170, 82); BLACK = (24, 22, 24)
AA = cv2.LINE_AA


def _starts(a):
    a = np.asarray(a, np.float32); prev = np.concatenate([[-1.0], a[:-1]])
    return np.where((a >= 0) & ((prev < 0) | (a < prev)))[0]


class Clock:
    """The song's time read once from the hop phases: the beat position of every frame, and each side's hits (frame starts)."""
    def __init__(self): self.key = None

    def need(self, st):
        E = st['u']['E']
        if self.key is E: return
        self.key = E; n = len(E); b = _starts(E); f = np.arange(n, dtype=np.float64)
        if len(b) >= 2:
            pos = np.interp(f, b, np.arange(len(b))); g0, g1 = float(b[1] - b[0]), float(b[-1] - b[-2])
            pos = np.where(f < b[0], (f - b[0]) / g0, np.where(f > b[-1], len(b) - 1 + (f - b[-1]) / g1, pos))
        else: pos = f / 15.0
        self.pos = pos; self.hits = {k: _starts(st['u'][k]) for k in ('L', 'R')}

    def beat(self, i):
        return float(self.pos[min(max(i, 0), len(self.pos) - 1)])

    def hit(self, key, i):
        """Number of the hit of side `key` that is sounding at frame i (-1: none yet)."""
        return int(np.searchsorted(self.hits[key], i, 'right')) - 1

    def since(self, key, i, k):
        """Frames since hit number k of side `key` (a big number: none)."""
        h = self.hits[key]
        return i - int(h[k]) if 0 <= k < len(h) else 10 ** 6


# ---------------------------------------------------------------------------------------------------------------- people
# Nobody in particular: round heads without faces, flat clothes with one soft shade, a few hair styles and colours.
TONES = [(244, 208, 172), (228, 180, 138), (204, 148, 104), (170, 112, 76), (128, 84, 58), (94, 62, 46)]
SHIRTS = [(72, 96, 150), (186, 74, 66), (70, 128, 100), (226, 186, 84), (150, 112, 186), (58, 60, 68), (206, 116, 62), (92, 166, 196), (120, 52, 70), (214, 140, 160)]
PANTS = [(46, 52, 74), (36, 36, 42), (96, 82, 62), (62, 78, 104), (124, 114, 98), (70, 58, 52)]
HAIRS = [(30, 24, 22), (60, 40, 28), (112, 72, 40), (196, 156, 96), (18, 18, 22), (146, 64, 42)]
STYLES = ['short', 'long', 'bun', 'cap', 'beanie', 'curly', 'short', 'buzz']
SHOES = [(206, 200, 188), (30, 30, 34), (170, 60, 50), (60, 70, 120)]


class Look:
    """What one person wears: skin, shirt, trousers, hair and its style, shoes, a hat colour; keywords override."""
    def __init__(self, r, **kw):
        self.skin = r.choice(TONES); self.shirt = r.choice(SHIRTS); self.pants = r.choice(PANTS); self.hair = r.choice(HAIRS)
        self.style = r.choice(STYLES); self.long = r.random() < 0.45; self.shoe = r.choice(SHOES); self.hat = r.choice(SHIRTS); self.phones = False
        for k, v in kw.items(): setattr(self, k, v)


def _v(p):
    return np.array(p, np.float32)


def P(p):
    return (int(round(float(p[0]))), int(round(float(p[1]))))


def unit(v):
    v = _v(v); n = float(np.hypot(v[0], v[1])); return v / n if n > 1e-6 else _v((0, 1))


def rot(v, a):
    c, s = math.cos(a), math.sin(a); return _v((v[0] * c - v[1] * s, v[0] * s + v[1] * c))


def ik(s, t, a, b, bend):
    """Two bones from s towards t (lengths a, b): (elbow, hand). bend +1/-1 picks the side the joint goes."""
    s = _v(s); t = _v(t); v = t - s; d = float(np.hypot(v[0], v[1])); d = min(max(d, abs(a - b) + 1e-3), a + b - 1e-3)
    ang = math.atan2(v[1], v[0]); A = math.acos(max(-1.0, min(1.0, (a * a + d * d - b * b) / (2 * a * d))))
    e = s + a * _v((math.cos(ang + bend * A), math.sin(ang + bend * A))); h = s + d * _v((math.cos(ang), math.sin(ang)))
    return e, h


def smooth(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def sway(clock, key, i, st):
    """-1..1: a step to one side on every hit of `key`, the other side on the next (0 before the first)."""
    k = clock.hit(key, i)
    if k < 0: return 0.0
    u = at(st, key, i); tgt = 1.0 if k % 2 else -1.0; f = 1.0 if not (0.0 <= u <= 1.0) else smooth(u * 2.2)
    return -tgt + 2 * tgt * f


class Figure:
    """A person seen from the front, R = the head's radius. pose() places the joints; body() draws legs, torso and head;
    arm() draws one arm reaching for a point (drawn last, so hands go over what they play)."""
    def __init__(self, look, R): self.L = look; self.R = float(R)

    def pose(self, hip, lean=0.0, nod=0.0, tilt=0.0, seated=False, feet=None):
        R = self.R; up = _v((math.sin(lean), -math.cos(lean))); sd = _v((math.cos(lean), math.sin(lean))); hip = _v(hip)
        neck = hip + up * 3.0 * R
        J = dict(hip=hip, up=up, sd=sd, neck=neck, seated=seated, lean=lean)
        J['sh'] = [neck - up * 0.3 * R - sd * 1.42 * R, neck - up * 0.3 * R + sd * 1.42 * R]
        J['hp'] = [hip - sd * 1.0 * R, hip + sd * 1.0 * R]
        J['head'] = neck + up * 1.45 * R + sd * (tilt * 0.5 * R) + _v((0, nod * 0.32 * R))
        if seated:
            kn = [J['hp'][0] + _v((-0.5 * R, 0.6 * R)), J['hp'][1] + _v((0.5 * R, 0.6 * R))]
            ft = [_v(f) for f in feet] if feet else [kn[0] + _v((-0.1 * R, 2.3 * R)), kn[1] + _v((0.1 * R, 2.3 * R))]
        else:
            ft = [_v(f) for f in feet] if feet else [J['hp'][0] + _v((-0.4 * R, 4.4 * R)), J['hp'][1] + _v((0.4 * R, 4.4 * R))]
            kn = [ik(J['hp'][k], ft[k], 2.3 * R, 2.3 * R, (1, -1)[k])[0] for k in (0, 1)]
        J['kn'] = kn; J['ft'] = ft; self.J = J; return J

    def body(self, d, legs=True):
        J, L, R = self.J, self.L, self.R
        if legs:
            for k in (0, 1):
                if J['seated']: cv2.line(d, P(J['hp'][k]), P(J['kn'][k]), L.pants, int(1.3 * R), AA)
                else: cv2.line(d, P(J['hp'][k]), P(J['kn'][k]), L.pants, int(0.98 * R), AA)
                cv2.line(d, P(J['kn'][k]), P(J['ft'][k]), shade(L.pants, 0.86), int(0.84 * R), AA)
                cv2.ellipse(d, P(J['ft'][k] + _v(((-0.25, 0.25)[k] * R, 0.12 * R))), (int(0.62 * R), int(0.34 * R)), 0, 0, 360, L.shoe, -1, AA)
            cv2.line(d, P(J['hp'][0]), P(J['hp'][1]), L.pants, int(0.9 * R), AA)
        if L.style == 'long':
            cv2.ellipse(d, P(J['head'] - J['up'] * 0.6 * R), (int(1.1 * R), int(1.45 * R)), math.degrees(J['lean']), 0, 360, shade(L.hair, 0.85), -1, AA)
        up = J['up']; t0, t1 = J['sh'][0] + up * 0.2 * R, J['sh'][1] + up * 0.2 * R
        cv2.fillPoly(d, [np.array([P(t0), P(t1), P(J['hp'][1] + J['sd'] * 0.15 * R), P(J['hp'][0] - J['sd'] * 0.15 * R)], np.int32)], L.shirt, AA)
        for s in J['sh']: cv2.circle(d, P(s), int(0.6 * R), L.shirt, -1, AA)
        mid0, mid1 = (t0 + t1) / 2 + J['sd'] * 0.35 * R, J['hip'] + J['sd'] * 0.3 * R
        cv2.fillPoly(d, [np.array([P(mid0), P(t1), P(J['hp'][1] + J['sd'] * 0.15 * R), P(mid1)], np.int32)], shade(L.shirt, 0.84), AA)
        cv2.circle(d, P(J['sh'][1]), int(0.6 * R), shade(L.shirt, 0.84), -1, AA)
        self.head(d)

    def head(self, d):
        J, L, R = self.J, self.L, self.R; c = J['head']; r = int(R)
        cv2.line(d, P(J['neck']), P(c), shade(L.skin, 0.8), int(0.72 * R), AA)
        cv2.circle(d, P(c), r, shade(L.skin, 0.84), -1, AA); cv2.circle(d, P(c + _v((-0.1 * R, -0.08 * R))), int(0.9 * R), L.skin, -1, AA)
        hc = c - _v((0, 0.12 * R)); hair = L.hair; st = L.style
        if getattr(L, 'back', False):                                                   # seen from behind: the back of the head
            col = hair if st != 'buzz' else tuple((a + b) // 2 for a, b in zip(hair, L.skin))
            cv2.circle(d, P(c + _v((0, 0.04 * R))), int(1.02 * R), col, -1, AA); cv2.ellipse(d, P(c - _v((0.3 * R, 0.35 * R))), (int(0.4 * R), int(0.25 * R)), -30, 0, 360, shade(col, 1.3), -1, AA)
            if st == 'bun': cv2.circle(d, P(c - _v((0, 0.85 * R))), int(0.45 * R), shade(hair, 0.9), -1, AA)
            if st in ('cap', 'beanie'):
                cv2.ellipse(d, P(hc), (int(1.07 * R), int(1.04 * R)), 0, 180, 360, L.hat, -1, AA)
                cv2.ellipse(d, P(hc), (int(1.09 * R), int(0.26 * R)), 0, 0, 360, shade(L.hat, 0.75), -1, AA)
            st = None
        if st in ('short', 'long', 'bun', 'curly', 'buzz'):
            col = hair if st != 'buzz' else tuple((a + b) // 2 for a, b in zip(hair, L.skin))
            cv2.ellipse(d, P(hc), (int(1.05 * R), int(0.98 * R)), 0, 180 if st != 'long' else 165, 360 if st != 'long' else 375, col, -1, AA)
            if st == 'bun': cv2.circle(d, P(c - _v((0, 1.12 * R))), int(0.42 * R), hair, -1, AA)
            if st == 'curly':
                for a in range(190, 351, 32): cv2.circle(d, P(c + _v((0.92 * R * math.cos(math.radians(a)), 0.92 * R * math.sin(math.radians(a))))), int(0.36 * R), hair, -1, AA)
        elif st == 'cap':
            cv2.ellipse(d, P(hc), (int(1.06 * R), int(1.0 * R)), 0, 180, 360, L.hat, -1, AA)
            cv2.ellipse(d, P(hc), (int(1.16 * R), int(0.22 * R)), 0, 0, 360, shade(L.hat, 0.7), -1, AA)
        elif st == 'beanie':
            cv2.ellipse(d, P(hc), (int(1.07 * R), int(1.08 * R)), 0, 180, 360, L.hat, -1, AA)
            cv2.ellipse(d, P(hc), (int(1.09 * R), int(0.28 * R)), 0, 0, 360, shade(L.hat, 0.78), -1, AA)
        if L.phones:
            cv2.ellipse(d, P(c), (int(1.14 * R), int(1.14 * R)), 0, 195, 345, (40, 40, 44), max(2, int(0.2 * R)), AA)
            for s in (-1, 1): cv2.ellipse(d, P(c + _v((s * 1.02 * R, 0.05 * R))), (int(0.3 * R), int(0.46 * R)), 0, 0, 360, (36, 36, 40), -1, AA)

    def arm(self, d, k, hand, bend=None, long=None):
        J, L, R = self.J, self.L, self.R; sh = J['sh'][k]; bend = bend if bend is not None else (1 if k == 0 else -1)
        e, h = ik(sh, hand, 2.0 * R, 1.95 * R, bend); sl = L.long if long is None else long
        if sl:
            cv2.line(d, P(sh), P(e), L.shirt, int(0.8 * R), AA); cv2.line(d, P(e), P(h), shade(L.shirt, 0.92), int(0.66 * R), AA)
        else:
            m = sh + (e - sh) * 0.5
            cv2.line(d, P(m), P(e), L.skin, int(0.62 * R), AA); cv2.line(d, P(e), P(h), L.skin, int(0.6 * R), AA)
            cv2.line(d, P(sh), P(m), L.shirt, int(0.86 * R), AA)
        cv2.circle(d, P(h), int(0.44 * R), shade(L.skin, 0.8), -1, AA); cv2.circle(d, P(h - _v((0.05 * R, 0.05 * R))), int(0.37 * R), L.skin, -1, AA)
        return e, h


def topdown(d, look, c, ang, R, hands=(), nod=0.0, bends=(1, -1)):
    """A person seen from above, facing `ang` (radians): shoulders, arms reaching for `hands`, the top of the head (hair,
    a little forehead showing on a nod)."""
    f = _v((math.cos(ang), math.sin(ang))); n = _v((-f[1], f[0])); c = _v(c); L = look
    cv2.ellipse(d, P(c + _v((5, 7))), (int(1.8 * R), int(0.95 * R)), math.degrees(ang) + 90, 0, 360, (16, 14, 16), -1, AA)
    cv2.ellipse(d, P(c), (int(1.78 * R), int(0.92 * R)), math.degrees(ang) + 90, 0, 360, shade(L.shirt, 0.8), -1, AA)
    cv2.ellipse(d, P(c + f * 0.12 * R), (int(1.62 * R), int(0.74 * R)), math.degrees(ang) + 90, 0, 360, L.shirt, -1, AA)
    out = []
    for k, h in enumerate(hands):
        sh = c + n * 1.35 * R * (1 if k == 0 else -1) + f * 0.1 * R
        e, hh = ik(sh, h, 1.9 * R, 1.8 * R, bends[k])
        cv2.line(d, P(sh), P(e), L.shirt, int(0.78 * R), AA)
        cv2.line(d, P(e), P(hh), shade(L.shirt, 0.9) if L.long else L.skin, int(0.6 * R), AA)
        cv2.circle(d, P(hh), int(0.46 * R), shade(L.skin, 0.8), -1, AA); cv2.circle(d, P(hh - _v((1, 1))), int(0.38 * R), L.skin, -1, AA)
        out.append(hh)
    r = R * (1.0 + 0.06 * nod); hc = c + f * (0.15 * R + 0.38 * R * nod)
    cv2.circle(d, P(hc), int(r), L.skin, -1, AA)
    top = L.hat if L.style in ('cap', 'beanie') else L.hair
    cv2.circle(d, P(hc - f * r * (0.2 - 0.12 * nod)), int(r * 0.96), top, -1, AA)
    if L.style == 'cap': cv2.ellipse(d, P(hc + f * r * 0.85), (int(0.5 * r), int(0.8 * r)), math.degrees(ang), -90, 90, shade(L.hat, 0.7), -1, AA)
    if L.style == 'bun': cv2.circle(d, P(hc - f * r * 0.75), int(0.36 * r), shade(L.hair, 0.8), -1, AA)
    cv2.circle(d, P(hc - f * r * 0.3 - n * r * 0.25), int(r * 0.3), shade(top, 1.25), -1, AA)
    if L.phones:
        cv2.line(d, P(hc + n * r * 1.05), P(hc - n * r * 1.05), (40, 40, 44), max(2, int(0.24 * R)), AA)
        for s in (-1, 1): cv2.ellipse(d, P(hc + n * r * 1.05 * s), (int(0.3 * r), int(0.42 * r)), math.degrees(ang), 0, 360, (34, 34, 38), -1, AA)
    return out


def layer(fn, shape):
    """Something drawn once to lie over moving things: (premultiplied colour, 255 - alpha), read off a black and a white
    canvas so its soft edges stay soft."""
    b = np.zeros(shape, np.uint8); w = np.full(shape, 255, np.uint8); fn(b); fn(w)
    a = 255 - (w.astype(np.int16) - b.astype(np.int16)).max(-1).clip(0, 255).astype(np.uint8)
    return b, cv2.merge([255 - a] * 3)


def over(d, lay):
    pre, inv = lay; return cv2.add(cv2.multiply(d, inv, scale=1 / 255.0), pre)


def push(d, k, c):
    """A small camera push (zoom by 1 + k about c), only ever on a half that is playing."""
    if k < 0.002: return d
    s = 1.0 + k; M = np.float32([[s, 0, (1 - s) * c[0]], [0, s, (1 - s) * c[1]]])
    return cv2.warpAffine(d, M, (d.shape[1], d.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def motes(d, seed, t, box, col, n=28):
    """Dust drifting down a light beam (only drawn where the light is on)."""
    r = np.random.RandomState(seed); x0, y0, x1, y1 = box
    xs = r.uniform(x0, x1, n); ys = r.uniform(0, y1 - y0, n); sp = r.uniform(5, 16, n); ph = r.uniform(0, 6.3, n); sz = r.randint(1, 3, n)
    X = xs + 9 * np.sin(0.6 * t + ph); Y = y0 + (ys + sp * t) % (y1 - y0)
    for x, y, s in zip(X, Y, sz): cv2.circle(d, (int(x), int(y)), int(s), col, -1, AA)


def grey(d, k=0.38, b=8, blue=5):
    g = cv2.cvtColor(d, cv2.COLOR_RGB2GRAY); g = cv2.convertScaleAbs(g, alpha=k, beta=b)
    return np.dstack([g, g, cv2.add(g, blue)])


# ------------------------------------------------------------------------------------------------------------ the room
def cyl(d, x0, x1, top, h, shell, head):
    """A drum seen from the front, a little above: its shell, hoops and the head on top."""
    w = x1 - x0; cx = (x0 + x1) // 2; eh = max(6, int(w * 0.16))
    cv2.ellipse(d, (cx, top + h), (w // 2, eh), 0, 0, 180, shade(shell, 0.55), -1, AA)
    cv2.rectangle(d, (x0, top), (x1, top + h), shell, -1)
    for k, kk in ((0.0, 0.7), (0.12, 0.82), (0.78, 1.18), (0.9, 0.8)):            # the shell's light: dark edges, a shine
        xa = int(x0 + k * w); xb = int(x0 + (k + 0.1) * w); cv2.rectangle(d, (xa, top), (xb, top + h), shade(shell, kk), -1)
    for y in (top + 4, top + h - 4): cv2.line(d, (x0, y), (x1, y), CHROME, 3, AA)
    for k in range(1, 6):                                                          # tension rods
        x = int(x0 + k * w / 6); cv2.line(d, (x, top + 4), (x, top + h - 4), shade(CHROME, 0.8), 2, AA)
    cv2.ellipse(d, (cx, top), (w // 2, eh), 0, 0, 360, CHROME, -1, AA)
    cv2.ellipse(d, (cx, top), (w // 2 - 4, eh - 3), 0, 0, 360, head, -1, AA)


def stand(d, x, y0, y1, spread=34):
    cv2.line(d, (x, y0), (x, y1 - 30), CHROME, 4, AA)
    for dx in (-spread, 0, spread): cv2.line(d, (x, y1 - 30), (x + dx, y1), shade(CHROME, 0.8), 3, AA)


def stick(d, g, t, w=1.0):
    g = _v(g); t = _v(t); v = t - g; n = unit((-v[1], v[0]))
    poly = np.array([P(g + n * 5 * w), P(t + n * 3 * w), P(t - n * 3 * w), P(g - n * 5 * w)], np.int32)
    cv2.fillPoly(d, [poly], (220, 190, 140), AA); cv2.line(d, P(g + n * 2), P(t + n * 1), (244, 226, 190), 1, AA)
    cv2.circle(d, P(t), int(4 * w), (236, 214, 172), -1, AA)


class Skin:
    """The rehearsal room from the front, one bulb a half. Left: a drummer behind a kit. On every drum hit one stick comes
    down on the piece the pattern says (hat, snare, toms, ride, crash), the head flashes, the kick head ripples and its
    pedal goes down, the cymbals swing, the drummer nods; in the doorway behind, a friend dances a step to each hit.
    Right: a bassist in front of an amp; on every bass note the fretting hand jumps to the note, the plucking hand pulls,
    the string shakes, the cones push, the cable swings; a friend sat on the amp films it and sways. Both halves: dust in
    the bulb's beam, the bulb swinging on its cord, a little push of the camera on the hits, the set list lifting.
    A half that is not heard is the room with the light off: grey, everyone in it at rest. A metronome on a stool,
    white, swings on every beat through all of it."""
    FLOOR = 585
    SNARE, HAT, TOM2, FLOOR_T, RIDE, CRASH = (88, 508), (84, 324), (343, 388), (466, 518), (430, 250), (150, 222)

    def __init__(self, seed, cols, egg_side):
        self.cols = [tuple(int(c) for c in col) for col in cols]; self.seed = seed; self.eside = 1 if egg_side == 'right' else 0
        r = random.Random(seed * 7 + 3)
        self.kit = [r.choice(['kick', 'kick', 'snare', 'tom']) for _ in range(8)]; self.kit[0] = 'kick'; self.kit[2] = 'snare'; self.kit[6] = 'snare'
        self.strings = [r.choice([0, 0, 1, 1, 2, 3]) for _ in range(8)]; self.frets = [r.choice([5, 7, 7, 9, 5, 3]) for _ in range(8)]
        self.mx = 474 if self.eside == 0 else HW + 62; self.my = 690 if self.eside == 0 else 648     # the metronome's pivot
        self.drummer = Figure(Look(r, style=r.choice(['beanie', 'cap', 'short', 'curly']), long=False), 39)
        self.bassist = Figure(Look(r, style=r.choice(['long', 'bun', 'short', 'curly']), long=True), 33)
        self.dancer = Figure(Look(r, long=False), 19); self.filmer = Figure(Look(r, style=r.choice(['cap', 'beanie', 'bun'])), 21)
        self.clock = Clock(); self.room = [self._room(s) for s in (0, 1)]
        self.kitlay = layer(self._kit_static, (PH, HW, 3))
        self._bass_sprite()
        y = np.arange(PH, dtype=np.float32)[:, None]; x = np.arange(HW, dtype=np.float32)[None, :]
        m = 0.30 + 0.8 * np.exp(-((x - HW / 2) ** 2) / (2 * 230.0 ** 2) - ((y - 330) ** 2) / (2 * 420.0 ** 2))
        self.light = (np.clip(m, 0, 1) * 255).astype(np.uint8)[:, :, None].repeat(3, 2)
        self.tint = [(m[:, :, None] * np.array(c, np.float32) * 0.2).astype(np.uint8) for c in self.cols]
        self.off = [None, None]

    # ---- the room, drawn once a half (in the half's own pixels)
    def _room(self, side):
        d = np.zeros((PH, HW, 3), np.uint8); d[:] = (44, 38, 36); F = self.FLOOR
        for px0 in ((34, 214) if side == 0 else (40, 220)):                            # wedge foam on the wall
            for gy in range(5):
                for gx in range(4):
                    x0 = px0 + gx * 44; y0 = 70 + gy * 44
                    if side == 0 and x0 > 380: continue
                    cv2.rectangle(d, (x0, y0), (x0 + 42, y0 + 42), (62, 56, 58), -1)
                    pts = np.array([(x0, y0), (x0 + 42, y0), (x0, y0 + 42)] if (gx + gy) % 2 else [(x0 + 42, y0), (x0 + 42, y0 + 42), (x0, y0 + 42)], np.int32)
                    cv2.fillPoly(d, [pts], (46, 42, 46), AA)
        if side == 0:                                                                  # a doorway to a lit hall
            cv2.rectangle(d, (392, 292), (512, F), (30, 26, 26), -1); cv2.rectangle(d, (400, 300), (504, F), (92, 78, 62), -1)
            cv2.rectangle(d, (400, 300), (504, 330), (110, 94, 74), -1)
        d[F:] = (66, 48, 38)
        for k, y in enumerate(range(F, PH, 34)):
            cv2.line(d, (0, y), (HW, y), (46, 34, 28), 2)
            for x in range((k * 97) % 160, HW, 160): cv2.line(d, (x, y), (x, y + 34), (52, 38, 30), 2)
        cv2.rectangle(d, (0, F - 8), (HW, F), (30, 26, 26), -1)
        if side == 0:
            cv2.fillPoly(d, [np.array([(10, 640), (530, 640), (540, 810), (0, 810)], np.int32)], (98, 34, 38), AA)
            cv2.polylines(d, [np.array([(26, 652), (514, 652), (522, 798), (18, 798)], np.int32)], True, (150, 112, 62), 3, AA)
        else: self._amp(d)
        if side == self.eside:                                                         # the metronome's stool
            x, y = self.mx - (0 if side == 0 else HW), self.my
            cv2.rectangle(d, (x - 52, y + 6), (x + 52, y + 20), (96, 62, 40), -1, AA)
            for dx in (-44, 44): cv2.line(d, (x + dx, y + 20), (x + int(dx * 1.15), PH - 6), (80, 52, 34), 7, AA)
            cv2.line(d, (x - 46, y + 80), (x + 46, y + 80), (80, 52, 34), 4)
        return d

    def _amp(self, d):
        ax0, ax1 = 300, 526
        cv2.rectangle(d, (ax0 - 4, 384), (ax1 + 4, 776), (16, 15, 16), -1)
        cv2.rectangle(d, (ax0, 388), (ax1, 772), (34, 32, 34), -1); cv2.rectangle(d, (ax0 + 14, 400), (ax1 - 14, 760), (22, 22, 24), -1)
        for cy in (488, 672): cv2.circle(d, (413, cy), 84, (70, 70, 74), -1, AA); cv2.circle(d, (413, cy), 84, (100, 100, 106), 3, AA)
        for x, y in ((ax0, 388), (ax1 - 16, 388), (ax0, 756), (ax1 - 16, 756)): cv2.rectangle(d, (x, y), (x + 16, y + 16), CHROME, -1)
        cv2.rectangle(d, (ax0 + 6, 302), (ax1 - 6, 384), (34, 32, 34), -1); cv2.rectangle(d, (ax0 + 16, 318), (ax1 - 16, 370), (150, 148, 150), -1)
        for k in range(6): cv2.circle(d, (ax0 + 66 + k * 30, 344), 9, BLACK, -1, AA); cv2.line(d, (ax0 + 66 + k * 30, 344), (ax0 + 66 + k * 30, 336), (200, 200, 200), 2)
        cv2.circle(d, (ax0 + 34, 344), 6, BLACK, -1, AA)                              # input jack

    def _kit_static(self, d):
        c = self.cols[0]
        stand(d, 150, 230, 745, 40); stand(d, 430, 260, 745, 40); stand(d, 84, 330, 748, 30)       # crash, ride, hi-hat
        stand(d, 88, 560, 748, 30)                                                     # snare
        for x in (200, 340): cv2.line(d, (x, 470), (270, 520), CHROME, 6, AA)        # tom mounts
        cv2.circle(d, (270, 615), 138, shade(c, 0.6), -1, AA); cv2.circle(d, (270, 615), 132, c, -1, AA)
        cv2.circle(d, (270, 615), 122, CHROME, 5, AA)
        for k in range(10):
            a = 2 * math.pi * k / 10; cv2.circle(d, (int(270 + 128 * math.cos(a)), int(615 + 128 * math.sin(a))), 6, CHROME, -1, AA)
        for dx in (-90, 90): cv2.line(d, (270 + dx, 700), (270 + int(dx * 1.6), 760), CHROME, 5, AA)
        cyl(d, 145, 252, 390, 74, c, CREAM); cyl(d, 290, 397, 390, 74, c, CREAM)
        cyl(d, 404, 528, 520, 128, c, CREAM)
        for dx in (412, 520): cv2.line(d, (dx, 640), (dx + (-6 if dx < 450 else 6), 752), CHROME, 4, AA)
        cyl(d, 22, 154, 512, 50, shade(CHROME, 0.9), CREAM)                            # the snare: a metal shell

    def _bass_sprite(self):
        """The bass drawn upright on its own canvas once; every frame its strings are drawn on and it is turned into the
        bassist's hands (an affine M from the canvas to the half)."""
        c = self.cols[1]; cx = 186; d = np.zeros((PH, HW, 3), np.uint8)
        P0 = np.array([(-18, 540), (-34, 524), (-48, 498), (-64, 486), (-80, 502), (-86, 546), (-78, 592), (-96, 640), (-98, 690), (-80, 726), (-40, 744), (0, 748),
                       (40, 744), (80, 726), (98, 690), (96, 642), (80, 600), (78, 560), (68, 524), (54, 508), (40, 516), (28, 534), (18, 540)], np.float32)
        for _ in range(3):
            Q = np.roll(P0, -1, 0); P0 = np.concatenate([0.75 * P0 + 0.25 * Q, 0.25 * P0 + 0.75 * Q], 1).reshape(-1, 2)
        body = np.zeros((PH, HW), np.uint8); cv2.fillPoly(body, [(P0 + [cx, 0]).astype(np.int32)], 255, AA)
        sh = cv2.dilate(body, np.ones((7, 7), np.uint8)); d[sh > 0] = shade(c, 0.42); d[body > 0] = c
        cv2.ellipse(d, (cx + 26, 640), (52, 64), 0, 0, 360, shade(c, 1.18), -1, AA)
        cv2.fillPoly(d, [np.array([(cx - 60, 560), (cx - 10, 540), (cx + 30, 600), (cx + 24, 708), (cx - 54, 690), (cx - 74, 610)], np.int32)], (226, 220, 206), AA)
        cv2.rectangle(d, (cx - 34, 600), (cx + 30, 616), BLACK, -1); cv2.rectangle(d, (cx - 38, 646), (cx + 34, 662), BLACK, -1)
        cv2.rectangle(d, (cx - 36, 694), (cx + 36, 708), CHROME, -1)
        for k in range(2): cv2.circle(d, (cx + 58, 672 + 24 * k), 8, BLACK, -1, AA)
        cv2.rectangle(d, (cx - 17, 150), (cx + 17, 560), (40, 28, 22), -1)
        self.fy = [150]
        for k in range(1, 15):
            y = int(150 + 560 * (1 - 2 ** (-k / 12.0)) * 1.08); self.fy.append(y)
            if y < 548: cv2.line(d, (cx - 17, y), (cx + 17, y), (168, 168, 172), 2)
        for k in (3, 5, 7, 9): yy = (self.fy[k - 1] + self.fy[k]) // 2; cv2.circle(d, (cx, yy), 4, (220, 214, 200), -1, AA)
        cv2.fillPoly(d, [np.array([(cx - 19, 150), (cx + 19, 150), (cx + 24, 70), (cx - 10, 60), (cx - 24, 78)], np.int32)], shade(c, 0.8), AA)
        for k in range(4): cv2.circle(d, (cx + (-26 if k < 2 else 26), 86 + (k % 2) * 34), 7, CHROME, -1, AA)
        cv2.line(d, (cx - 19, 150), (cx + 19, 150), (230, 224, 208), 4)
        self.sx = [(cx - 12 + 8 * k, cx - 21 + 14 * k) for k in range(4)]
        a = (cv2.cvtColor(d, cv2.COLOR_RGB2GRAY) > 0).astype(np.uint8) * 255; a = cv2.GaussianBlur(a, (3, 3), 0)
        self.spr = d; M = cv2.getRotationMatrix2D((cx, 640), -54, 0.6); M[:, 2] += np.float32((206 - cx, 606 - 640)); self.M = M
        aw = cv2.warpAffine(a, M, (HW, PH), flags=cv2.INTER_LINEAR); self.binv = cv2.merge([255 - aw] * 3)

    def tf(self, p):
        return _v((self.M[0, 0] * p[0] + self.M[0, 1] * p[1] + self.M[0, 2], self.M[1, 0] * p[0] + self.M[1, 1] * p[1] + self.M[1, 2]))

    # ---- the drums
    def _plan(self, k):
        """What hit number k plays: [(arm, target)] and its piece (the kick's ripple goes with 'kick')."""
        piece = self.kit[k % 8]
        if piece == 'snare': return [(0, 'snare')], piece
        if piece == 'tom': return [(1, 'tom2' if k % 2 else 'floor')], piece
        return ([(0, 'crash' if k % 8 == 0 else 'hat'), (1, 'ride')]), piece

    def _arms(self, i, live):
        """Each arm's (target name, age in hops: 0 the hit, 1+ back up), and the kick's age."""
        arms = [('snare', 9.0), ('floor', 9.0)]; kick = 9.0
        if not live: return arms, kick
        k = self.clock.hit('L', i); done = [False, False]
        for q in range(k, max(-1, k - 10), -1):
            plan, piece = self._plan(q); age = self.clock.since('L', i, q) / 9.0
            if piece == 'kick' and kick > 8: kick = age
            for arm, tgt in plan:
                if not done[arm]: arms[arm] = (tgt, age); done[arm] = True
            if all(done) and kick < 8: break
        if not done[0]: arms[0] = ('hat', 9.0)
        if not done[1]: arms[1] = ('ride', 9.0)
        return arms, kick

    def _left(self, d, i, st, live):
        c = self.cols[0]; arms, kick = self._arms(i, live)
        h = height(at(st, 'L', i, 2)) if live else 0.0; sw = sway(self.clock, 'L', i, st) if live else 0.0
        D = self.dancer                                                                # the friend in the doorway
        D.pose((452 + 10 * sw, 506 + 7 * h), lean=0.12 * sw, nod=0.6 * h, tilt=-0.4 * sw)
        D.body(d)
        for k, s in ((0, -1), (1, 1)):
            up = 1.0 if live else 0.0
            D.arm(d, k, D.J['sh'][k] + _v((s * 24 + 10 * sw, -32 * up - 14 * h * up + (1 - up) * 70)), bend=(-1, 1)[k] if live else None)
        R = self.drummer; R.pose((270 + 4 * sw, 486 + 4 * h), lean=0.04 * sw, nod=0.9 * h, seated=True); R.body(d, legs=False)
        d = over(d, self.kitlay)
        warm = lambda base, a: tuple(int(b + (255 - b) * a) for b in base)
        hit = lambda name: next((max(0.0, 1 - age) for tgt, age in arms if tgt == name), 0.0)
        kh = max(0.0, 1 - kick)
        cv2.circle(d, (270, 615), 118, warm(CREAM, 0.6 * kh), -1, AA); cv2.circle(d, (304, 668), 22, shade(CREAM, 0.35), -1, AA)
        if kh > 0:
            for q in (0.0, 0.33):
                rr = int(20 + 98 * min(1.0, kick + q)); cv2.circle(d, (270, 615), rr, shade(c, 0.9), max(1, int(6 * kh)), AA)
        press = 18 * kh
        cv2.fillPoly(d, [np.array([(248, 800), (292, 800), (286, int(752 + press)), (254, int(752 + press))], np.int32)], (58, 58, 62), AA)
        cv2.rectangle(d, (240, 798), (300, 806), (40, 40, 44), -1)
        for name, (x0, x1, top) in (('snare', (22, 154, 512)), ('tom2', (290, 397, 390)), ('floor', (404, 528, 520))):
            v = hit(name); w = x1 - x0; eh = max(6, int(w * 0.16)); cx = (x0 + x1) // 2
            cv2.ellipse(d, (cx, top), (w // 2 - 4, eh - 3), 0, 0, 360, warm(CREAM, 0.75 * v), -1, AA)
            if v > 0: cv2.ellipse(d, (cx, top), (int(w * (0.55 + 0.5 * (1 - v))), int(eh * (1.6 + 2.4 * (1 - v)))), 0, 0, 360, shade(c, 1.1), max(1, int(5 * v)), AA)
        hv = hit('hat'); hh = 322 + int(10 * hv)                                      # the hi-hat closes when it is struck
        cv2.ellipse(d, (84, 338), (64, 10), 0, 0, 360, BRASS, -1, AA)
        cv2.ellipse(d, (84, hh), (64, 10), 0, 0, 360, shade(BRASS, 1.12), -1, AA); cv2.ellipse(d, (84, hh), (64, 10), 0, 0, 360, shade(BRASS, 0.6), 2, AA)
        for name, (cx, cy, ax, base, amp) in (('crash', (150, 222, 104, -10, 16)), ('ride', (430, 252, 100, 8, 10))):
            age = next((a for t, a in arms if t == name), 9.0); uu = min(1.0, age / 2.0)
            wob = amp * (1 - uu) * math.sin(uu * math.pi * 6) if uu < 1 else 0.0
            minor = int(20 + 10 * abs(wob) / max(1, amp))
            cv2.ellipse(d, (cx, cy), (ax, minor), base + wob, 0, 360, shade(BRASS, 0.75), -1, AA)
            cv2.ellipse(d, (cx, cy - 2), (ax - 6, minor - 5), base + wob, 0, 360, shade(BRASS, 1.05 + 0.3 * (1 - uu)), -1, AA)
            cv2.ellipse(d, (cx, cy - 4), (16, 6), base + wob, 0, 360, shade(BRASS, 0.7), -1, AA)
            if uu < 1: cv2.ellipse(d, (cx, cy), (int(ax + 40 * uu), int(minor + 14 * uu)), base + wob, 200, 340, shade(c, 1.2 * (1 - uu)), 2, AA)
        T = dict(snare=self.SNARE, hat=self.HAT, tom2=self.TOM2, floor=self.FLOOR_T, ride=self.RIDE, crash=self.CRASH)
        for arm, (tgt, age) in enumerate(arms):                                        # the arms and sticks, over everything
            lift = 0.0 if not live else (1.0 if age >= 1 else max(0.0, age) ** 0.6)
            tp = _v(T[tgt]); sh = R.J['sh'][arm]; s = -1 if arm == 0 else 1
            hand = tp + rot(unit(sh - tp), s * 0.5) * 96 + _v((0, -40 * lift))
            e, hh = R.arm(d, arm, hand, bend=(1, -1)[arm])
            dirn = rot(unit(tp - hh), -s * 1.0 * lift); stick(d, hh, hh + dirn * 112)
            cv2.circle(d, P(hh), int(0.4 * R.R), R.L.skin, -1, AA)
        return d

    # ---- the bass
    def _right(self, d, i, st, live):
        c = self.cols[1]; k = self.clock.hit('R', i) if live else -1; u = at(st, 'R', i) if live else -1.0
        hit = (1 - u) if (k >= 0 and 0 <= u <= 1) else 0.0; q = max(0, k) % 8
        s = self.strings[q] if live and k >= 0 else 1; fret = self.frets[q] if live and k >= 0 else 5
        h = height(at(st, 'R', i, 2)) if live else 0.0; sw = sway(self.clock, 'R', i, st) if live else 0.0
        for cy in (488, 672):                                                          # the cones
            push_ = hit ** 1.5
            cv2.circle(d, (413, cy), 74, (30, 30, 32), -1, AA)
            for rr, kk in ((66, 0.9), (54, 1.1), (42, 1.25)): cv2.circle(d, (413, cy), rr + int(4 * push_), shade((40, 40, 44), kk + 0.6 * push_), 2, AA)
            cv2.circle(d, (413, cy), int(22 + 9 * push_), shade((92, 92, 98), 1 + 0.9 * push_), -1, AA)
            cv2.circle(d, (407, cy - 6), int(7 + 3 * push_), (150, 150, 156), -1, AA)
            if hit:
                for qq in (0.0, 0.4):
                    uu = min(1.0, u + qq); cv2.circle(d, (413, cy), int(84 + 70 * uu), shade(c, 1.0 - 0.6 * uu), max(1, int(5 * (1 - uu))), AA)
        cv2.circle(d, (480, 344), 7, shade(c, 1.4) if live else (70, 70, 70), -1, AA)
        F = self.filmer                                                                # the friend on the amp, filming
        F.pose((452 + 5 * sw, 298 + 2 * h), lean=0.06 * sw, nod=0.4 * h, seated=True, feet=[(430, 372), (476, 372)])
        F.body(d)
        ph = F.J['head'] + _v((-6 + 4 * sw, 30))
        F.arm(d, 0, ph + _v((-9, 6)), bend=1); F.arm(d, 1, ph + _v((9, 6)), bend=-1)
        cv2.rectangle(d, P(ph + _v((-14, -18))), P(ph + _v((14, 16))), (26, 26, 30), -1); cv2.rectangle(d, P(ph + _v((-14, -18))), P(ph + _v((14, 16))), (90, 90, 96), 1)
        cv2.circle(d, P(ph + _v((-7, -11))), 3, (120, 130, 150), -1, AA)
        jack = self.tf((260, 700)); a0 = _v((334, 344)); mid = (jack + a0) / 2 + _v((22 * sw, 120 + 10 * hit))   # the cable to the amp
        tt = np.linspace(0, 1, 24)[:, None]; pts = ((1 - tt) ** 2 * jack + 2 * (1 - tt) * tt * mid + tt ** 2 * a0).astype(np.int32)
        cv2.polylines(d, [pts], False, (16, 16, 18), 6, AA)
        B = self.bassist; B.pose((236 + 3 * sw, 548 + 6 * h), lean=-0.05 + 0.04 * sw, nod=0.8 * h, tilt=0.3 * sw, feet=[(190, 700), (284, 700)]); B.body(d)
        spr = self.spr.copy(); amp = 9 * hit ** 1.2                                   # the strings, on the canvas, then into the hands
        ys = np.linspace(150, 700, 40)
        for qq, (xn, xb) in enumerate(self.sx):
            xs = xn + (xb - xn) * (ys - 150) / 550.0; a = (amp if qq == s else 1.2 * hit) * math.cos(2.7 * i + qq)
            yf = self.fy[fret] if qq == s else 150; sp = np.clip((ys - yf) / max(1.0, 700 - yf), 0, 1)
            pts = np.stack([xs + a * np.sin(math.pi * sp), ys], 1).astype(np.int32)
            if qq == s and hit > 0.05:
                for sg in (-1, 1): cv2.polylines(spr, [np.stack([xs + sg * 9 * hit * np.sin(math.pi * sp), ys], 1).astype(np.int32)], False, shade(c, 0.9), 2, AA)
            cv2.polylines(spr, [pts], False, (240, 240, 244) if qq == s and hit > 0.05 else (196, 196, 200), 3 if qq < 2 else 2, AA)
        yy = (self.fy[fret - 1] + self.fy[fret]) // 2; xx = self.sx[s][0] + (self.sx[s][1] - self.sx[s][0]) * (yy - 150) / 550.0
        if live and hit > 0.05: cv2.circle(spr, (int(xx), yy), int(8 + 6 * hit), shade(c, 1.3), -1, AA)
        d = cv2.add(cv2.multiply(d, self.binv, scale=1 / 255.0), cv2.warpAffine(spr, self.M, (HW, PH), flags=cv2.INTER_LINEAR))
        fh = self.tf((xx + 18, yy)); ph_ = self.tf((150 + 14 * hit, 628 - 8 * hit))
        B.arm(d, 1, fh, bend=1); B.arm(d, 0, ph_, bend=1)
        return d

    def _bulb(self, d, on, fl, sw):
        a = math.radians(7 * sw * fl) if on else 0.0; x, y = int(HW // 2 + 40 * math.sin(a)), int(40 * math.cos(a))
        cv2.line(d, (HW // 2, 0), (x, y - 14), (30, 30, 30), 3, AA)
        if on:
            cv2.circle(d, (x, y), int(40 + 10 * fl), (255, 238, 200), 2, AA)
            cv2.circle(d, (x, y), 18, (255, 250, 230), -1, AA)
        else: cv2.circle(d, (x, y), 18, (60, 58, 56), -1, AA)
        cv2.rectangle(d, (x - 8, y - 24), (x + 8, y - 14), (40, 40, 40), -1)

    def _setlist(self, d, fl):
        lift = int(9 * fl)
        cv2.fillPoly(d, [np.array([(330, 90), (420, 90), (420 + lift // 2, 210 - lift), (330 - lift // 3, 212)], np.int32)], (196, 190, 176), AA)
        for k, y in enumerate(range(108, 200, 14)): cv2.line(d, (342, y), (342 + (60 if k % 3 else 44), y + (lift * (y - 100)) // 260), (120, 116, 110), 3)
        cv2.rectangle(d, (366, 84), (384, 96), (220, 210, 150), -1)

    def side(self, s, i, st):
        live = bool(st['on'][s])
        if not live and self.off[s] is not None: return self.off[s]
        d = self.room[s].copy(); fl = float(st['flash'][s]) if live else 0.0
        if s == 1: self._setlist(d, fl)
        d = (self._left if s == 0 else self._right)(d, i, st, live)
        if not live:
            d = grey(d, 0.36, 8, 5); self._bulb(d, False, 0, 0); self.off[s] = d; return d
        d = cv2.multiply(d, self.light, scale=1 / 255.0); d = cv2.add(d, cv2.convertScaleAbs(self.tint[s], alpha=0.8 + 1.2 * fl))
        motes(d, self.seed * 5 + s, float(st['t']), (110, 70, 430, 560), shade(self.cols[s], 0.5 + 0.4 * fl))
        d = push(d, 0.022 * fl, (HW // 2, 430))
        self._bulb(d, True, fl, sway(self.clock, 'LR'[s], i, st)); return d

    def pendulum(self, i):
        a = math.radians(30) * math.cos(math.pi * self.clock.beat(i)); L = 104
        return a, (int(self.mx + L * math.sin(a)), int(self.my - 16 - L * math.cos(a)))

    def draw(self, i, st):
        self.clock.need(st); img = np.empty((PH, PW, 3), np.uint8)
        img[:, :HW] = self.side(0, i, st); img[:, HW:] = self.side(1, i, st)
        x, y = self.mx, self.my; lit = st['on'][self.eside]                             # the metronome, white, on every beat
        body = np.array([(x - 40, y + 6), (x + 40, y + 6), (x + 14, y - 122), (x - 14, y - 122)], np.int32)
        cv2.fillPoly(img, [body], (40, 40, 44), AA); cv2.fillPoly(img, [body + [[0, -2]]], (214, 214, 210) if lit else (178, 178, 176), AA)
        cv2.fillPoly(img, [np.array([(x - 10, y - 8), (x + 10, y - 8), (x + 5, y - 108), (x - 5, y - 108)], np.int32)], (70, 70, 74), AA)
        a, (tx, ty) = self.pendulum(i); px, py = x, y - 16
        cv2.line(img, (px, py), (tx, ty), (255, 255, 255), 4, AA)
        wx, wy = int(px + 62 * math.sin(a)), int(py - 62 * math.cos(a)); cv2.circle(img, (wx, wy), 9, (255, 255, 255), -1, AA)
        cv2.circle(img, (px, py), 5, (255, 255, 255), -1, AA)
        confetti(img, st, self.cols, self.seed)
        return img

    def egg(self, i, st):
        self.clock.need(st); return self.pendulum(i)[1]
