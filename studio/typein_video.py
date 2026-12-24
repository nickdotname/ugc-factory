#!/usr/bin/env python3
"""@ascii.terminal.dreams, the show "someone is in here" (style `typein`, 2026-12-24): somebody is stuck inside this computer
and typing is the only way to reach them. What the top comment says is typed in the next day, and it happens to them.

    python studio/typein_video.py SONG_DIR SEED OUT.mp4 [--frames 20,140,250] [--day N] [--state FILE]
    python studio/typein_video.py --type "a chair" --as object [--what chair] [--says "for me?"]      # adds a day to the state

The room is a box whose walls, floor and ceiling are pages of this file's own text, seen by a moving camera; the person is a
jointed puppet painted as light and set in letters (coverviz/shade.py); letters hang and fall in the air. studio/typein/state.json
is the memory: every line ever typed, and what it became. All of them are drawn in every later episode:
  object   a small drawing in letters from PROPS, or, for any word there is no drawing of, the word itself standing on the floor
  weather  rain, snow, wind, leaves, stars: letters falling through the room (the last one typed is the weather)
  place    the walls are rewritten with the word, in a new colour (the last one typed is the place)
  action   something they do: jump, dance, wave, spin, sleep
Day 1 is written out (DAY1); later days run on one plan (later()). The comment is pasted by a person: typed_in.clean() limits it,
no username is stored or shown, and nothing is ever made up. The picture: cv2 throughout, no per-pixel Python.
"""
import json, math, os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
for p in ('mathviz', 'coverviz', ''): sys.path.insert(0, os.path.join(HERE, p))
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import beat as audio, knobs as K, typed_in
import page, shade

W, H, FPS = 1080, 1920, 30
STATE = os.path.join(HERE, 'typein', 'state.json')
SONG, BEAT0, BEATS = 'notta-problem', 16, 32              # 105 bpm, no words sung: a step a beat is a walk; eight bars, 18 s
FOCAL, MIDY = 1500.0, 800.0                              # the camera: px at distance 1, and the row its eye is on
RW, RH, RD = 1.25, 2.7, 3.2                              # the room: half its width, its height, how far back the wall is
DOOR = (.74, .52, 1.22)                                  # on the back wall: middle, width, height
AMBER, GREEN, PALE = (255, 190, 84), (120, 255, 170), (226, 236, 244)
INKS = [(70, 150, 170), (92, 120, 200), (120, 100, 190), (60, 160, 130), (120, 140, 160)]
KINDS = ('object', 'weather', 'place', 'action')
WEATHER = {'rain': ("|/'", (90, 150, 255), 3.4), 'snow': ('*.+', (225, 235, 255), .5), 'leaves': ('%&~', (255, 140, 50), .6),
           'stars': ('*+.', (255, 225, 130), .9), 'wind': ('~-=', (150, 200, 200), .3)}
ACTIONS = ('jump', 'dance', 'wave', 'spin', 'sleep')
PROPS = {
    'chair': ['|    ', '|    ', '|____', '|   |', '|   |'], 'lamp': [' /=\\ ', '/===\\', '  |  ', '  |  ', ' _|_ '],
    'plant': [' \\|/ ', '\\\\|//', ' \\|/ ', ' [#] ', ' [#] '], 'box': ['+-----+', '|     |', '|  ?  |', '|     |', '+-----+'],
    'cat': [' /\\_/\\ ', '( o.o )', ' > ^ < ', '/|   |\\', '(_)-(_)'], 'tv': [' \\   / ', '+-----+', '|:::::|', '|:::::|', '+-----+'],
    'ladder': ['|--|', '|--|', '|--|', '|--|', '|--|', '|--|', '|--|'], 'fire': ['  (  ', ' )\\( ', '(/\\\\)', '=====']}
SLOTS = [(-.62, 2.2), (.44, 2.4), (-.30, 2.8), (.62, 1.8), (-.95, 2.9), (.10, 3.0), (-.52, 1.6), (.86, 2.7)]      # where the objects stand, in the order they came
HUES = dict(ocean=105, sea=105, beach=22, forest=60, jungle=65, space=135, mars=4, desert=18, city=120, snow=100, moon=115)      # a place's colour (OpenCV hue); any other word gets one of its own


# ------------------------------------------------------------------ what has been typed so far
def load(path=STATE):
    s = json.load(open(path, encoding='utf-8'))
    for k, e in enumerate(s['typed']):
        if e['kind'] not in KINDS or e['day'] != k + 2 or typed_in.clean(e['text']) != e['text']: raise SystemExit('state: entry %d is not right' % k)
    return s


def add(text, kind, what='', says='', path=STATE):
    """The next day: a line typed in, and what it becomes. -> the entry"""
    if kind not in KINDS: raise SystemExit('--as one of: ' + ', '.join(KINDS))
    s = load(path); t = typed_in.clean(text); what = typed_in.clean(what or t, 14)
    if kind == 'action' and what not in ACTIONS: raise SystemExit('--what one of: ' + ', '.join(ACTIONS))
    if kind == 'weather' and what not in WEATHER: raise SystemExit('--what one of: ' + ', '.join(WEATHER))
    e = dict(day=len(s['typed']) + 2, text=t, kind=kind, what=what, says=typed_in.clean(says, 27) if says else 'oh.')
    s['typed'].append(e); json.dump(s, open(path, 'w', encoding='utf-8'), indent=2); open(path, 'a').write('\n')
    return e


# ------------------------------------------------------------------ moving
def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def key(b, *ks):
    """A value through (beat, value) keys, eased between them."""
    if b <= ks[0][0]: return ks[0][1]
    for (a, x), (c, y) in zip(ks, ks[1:]):
        if b < c: return x + (y - x) * ease((b - a) / (c - a))
    return ks[-1][1]


def bump(b, at, wide): return max(0.0, 1 - abs(b - at) / wide)


REST = dict(x=0, z=1.4, y=0, turn=0, head=0, walk=0, phase=0, side=0, sit=0, lean=0, slump=0, squash=0, lx=0, ly=0, blink=0, mouth='flat', brow=0,
            left=None, right=None, open=False, near=1.0)
LINES1 = [(1.0, 4.6, 'hello?'), (6.6, 9.6, 'where am i?'), (11.2, 13.6, 'wait. you can see me?'), (14.0, 15.7, 'knock knock.'), (16.0, 18.6, 'can you let me out?'), (22.6, 25.4, "it's locked."), (27.0, 99, "type something. i'll do it.")]
KNOCKS = (14.0, 14.5, 15.0)
RATTLES = (21.0, 21.5, 22.0, 22.5)


def day1(b):
    """Day 1, beat by beat -> (the person's pose, the camera (x, y, z))."""
    p = dict(REST)
    p['x'] = key(b, (0, -.42), (5, -.42), (10.5, 0), (18.6, 0), (21, .60), (23.6, .60), (25.4, .0))
    p['z'] = key(b, (0, 3.35), (4, 3.35), (5.5, 2.8), (10.8, .42), (13.2, .42), (14, .34), (18.4, .34), (21, 2.86), (23.6, 2.86), (25.4, 1.62))
    p['walk'] = max(key(b, (4.5, 0), (5.2, 1), (10.2, 1), (10.8, 0)), key(b, (18.4, 0), (18.8, 1), (20.6, 1), (21, 0)), .8 * key(b, (23.6, 0), (24, 1), (25, 1), (25.4, 0)))
    p['phase'] = b * math.pi * (2 if 18 < b < 21.2 else 1)                         # a step a beat; two when running to the door
    p['turn'] = key(b, (18.2, 0), (18.9, 150), (20.8, 168), (23.2, 168), (24.0, 20), (25.2, 0))
    p['side'] = key(b, (18.4, 0), (19, .5), (21, 0), (23.6, 0), (24, -.6), (25.4, 0))
    p['head'] = p['turn'] + key(b, (5.5, 0), (6.4, -48), (7.2, -48), (8.0, 46), (8.9, 46), (9.8, 0), (12.8, 0), (13.4, 0), (22.8, 0), (23.2, 0))
    p['sit'] = key(b, (25.2, 0), (26.4, 1)); p['slump'] = key(b, (22.8, 0), (23.6, 1), (26.2, 1), (27.2, .15))
    p['squash'] = .5 * bump(b, 26.4, .5) + .25 * bump(b, 11.2, .35)
    p['lean'] = key(b, (11.4, 0), (12.2, .10), (13.4, .03), (14, 0))
    p['near'] = key(b, (11.4, 1), (12.4, 1.06), (13.6, 1))
    p['lx'] = key(b, (0, 0), (6.4, -.6), (7.2, -.6), (8, .6), (8.9, .6), (9.8, 0), (17.2, 0), (17.8, .8), (18.4, .8), (18.9, 0))
    p['ly'] = key(b, (9, 0), (11, 0), (25, .0), (26, .9), (26.8, .9), (27.2, -.15))
    p['mouth'] = 'o' if 3 < b < 5 or 10.9 < b < 13 else 'smile' if b > 27.4 else 'talk' if 16 < b < 17.6 else 'sad' if b > 22.8 else 'flat'
    p['brow'] = key(b, (10.6, 0), (11.1, 1), (13.4, 1), (14, .2), (16, .7), (18, .7), (22.8, 0), (23.4, -.7), (26.8, -.7), (27.4, .6))
    for at in (6.0, 10.0, 16.9, 25.0, 26.9, 28.7, 31.0): p['blink'] = max(p['blink'], bump(b, at, .16) * 1.4)
    if 2.6 < b < 5.4:                                                           # two hands holding the letters apart
        q = key(b, (2.6, 0), (3.6, 1), (4.6, 1), (5.4, 0)); p['left'], p['right'] = (-.20 - .08 * q, .60 + .02 * q), (.20 + .08 * q, .56 + .02 * q); p['open'] = True
    if 13.4 < b < 15.6:
        q = key(b, (13.4, 0), (13.8, 1), (15.2, 1), (15.6, .9)); hit = max(bump(b, k, .22) for k in KNOCKS)
        p['right'] = (.14 + .08 * q, .30 + .40 * q + .05 * (1 - hit)); p['reach'] = 1 + .55 * q + .5 * hit
    if 15.6 <= b < 18.4:
        q = key(b, (15.6, 0), (16.2, 1), (17.8, 1), (18.4, 0)); p['left'], p['right'] = (-.26, .34 + .30 * q), (.26, .36 + .32 * q); p['open'] = True; p['reach'] = 1 + .8 * q
    if 20.7 < b < 23.2:
        hit = max(bump(b, k, .25) for k in RATTLES); p['left'], p['right'] = (.02, .50), (.13, .47 + .03 * hit); p['lean'] = -.10 * hit; p['squash'] = .18 * hit
    if b > 28.6: p['tap'] = 1
    cam = (key(b, (0, -.36), (4.2, -.40), (8, -.06), (18.2, 0), (20.8, .50), (23.4, .52), (26, 0)),
           key(b, (0, .60), (4, .62), (8.5, .82), (11.5, .72), (18.4, .72), (21, .74), (26, .78)),
           key(b, (0, 1.95), (3.4, 1.62), (8.6, -1.18), (12, -1.02), (15.8, -1.10), (18.3, -1.14), (21.2, .36), (23.4, .52), (26.4, -.86), (32, -.62)))
    return p, cam


def later(b, e, seated=True):
    """Any later day: they are sitting; the line is typed (1-4), it happens (5), they get up, look, say something, sit."""
    p = dict(REST, x=0, z=1.42); up = key(b, (4.6, 0), (5.4, 1), (24, 1), (25.6, 0)); p['sit'] = 1 - up
    p['ly'] = key(b, (1, .5), (2, -.4), (4.6, -.4), (6, 0)); p['brow'] = key(b, (4.6, 0), (5, 1), (9, .4)); p['mouth'] = 'o' if 4.6 < b < 8 else 'smile' if b > 10 else 'flat'
    p['squash'] = .4 * bump(b, 6, .4) + .4 * bump(b, 25.6, .5)
    if e['kind'] in ('weather', 'place'):
        p['head'] = key(b, (6, 0), (7.4, -45), (9, -45), (11, 45), (13, 45), (14.5, 0)); p['ly'] = key(b, (5, 0), (6, -.8), (13, -.8), (15, 0))
        if e['kind'] == 'weather' and 9 < b < 20: q = key(b, (9, 0), (10, 1), (19, 1), (20, 0)); p['left'], p['right'] = (-.30, .40 + .18 * q), (.30, .40 + .18 * q); p['open'] = True
    if e['kind'] == 'object':
        sx, sz = e['at']; go = key(b, (9, 0), (12.5, 1), (20, 1), (23.5, 0)); p['x'] = go * (sx - math.copysign(.40, sx)); p['z'] = 1.42 + go * (sz - 1.42) * .9
        p['walk'] = max(key(b, (9, 0), (9.6, 1), (12, 1), (12.5, 0)), key(b, (20, 0), (20.6, 1), (23, 1), (23.5, 0))); p['phase'] = b * math.pi; p['head'] = 50 * math.copysign(1, sx) * key(b, (6, 0), (7, 1), (19, 1), (20, 0))
        if 13 < b < 19: q = key(b, (13, 0), (14, 1), (18, 1), (19, 0)); p['right' if sx > 0 else 'left'] = (math.copysign(.12 + .16 * q, sx), .34 + .14 * q + .03 * math.sin(b * 6.3))
    if e['kind'] == 'action' and 6 < b < 23:
        q = key(b, (6, 0), (7, 1), (22, 1), (23, 0)); f = b % 1; w = e['what']
        if w == 'jump': p['y'] = q * 1.5 * f * (1 - f); p['squash'] = q * .5 * bump(f, 0, .2); p['left'], p['right'] = (-.28, .4 + .45 * q * f), (.28, .4 + .45 * q * f)
        if w == 'dance': s = math.sin(b * math.pi); p['x'] = .22 * s * q; p['lean'] = .16 * s * q; p['left'], p['right'] = (-.26, .52 + .26 * s * q), (.26, .52 - .26 * s * q); p['walk'] = .7 * q; p['phase'] = b * math.pi * 2
        if w == 'wave': p['right'] = (.24 + .07 * math.sin(b * 2 * math.pi) * q, .36 + .44 * q); p['open'] = True
        if w == 'spin': p['turn'] = p['head'] = 360 * q * ((b - 6) / 2 % 1); p['turn'] = p['head'] = (p['turn'] + 180) % 360 - 180
        if w == 'sleep': p['sit'] = max(p['sit'], q); p['blink'] = q; p['slump'] = q; p['mouth'] = 'flat'
    for at in (3.0, 9.4, 17, 27, 30): p['blink'] = max(p['blink'], bump(b, at, .16) * 1.4)
    return p, (key(b, (0, 0), (8, .08), (16, -.08), (26, 0)), .78, key(b, (0, -.62), (5, -1.0), (12, -.6), (22, -.95), (32, -.62)))


# ------------------------------------------------------------------ the person
class Person:
    """The puppet: joints from a pose, painted at half the screen's size, then set in 9 x 16 px letters on the screen's own grid."""
    CW, CH = 9, 16
    SKIN, HAIR, KNIT, LEGS, BOOT, DARK = (1.0, .80, .60), (.98, .30, .22), (1.0, .62, .10), (.26, .36, .95), (.92, .92, .88), (.03, .03, .07)

    def __init__(self): self.atlas = page.Atlas(self.CW, self.CH, .92)

    def _part(self, m, colour, lit=1.0):
        """One shape laid over what is there: a dark edge round it, light from the upper left, its own shade below."""
        ys = np.flatnonzero(m.max(1)); xs = np.flatnonzero(m.max(0))
        if not len(ys) or not len(xs): return
        e = max(1, int(self.u * .010)); h, w = m.shape; pad = 3 * e + 2
        a = slice(max(0, ys[0] - pad), min(h, ys[-1] + pad)), slice(max(0, xs[0] - pad), min(w, xs[-1] + pad)); q = m[a]
        edge = cv2.dilate(q, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * e + 1, 2 * e + 1))).astype(np.float32)[..., None] / 255
        s = max(1.0, self.u * .035); soft = cv2.GaussianBlur(q, (0, 0), s).astype(np.float32) / 255; d = int(s * 1.3)
        far = cv2.warpAffine(soft, np.float32([[1, 0, -d], [0, 1, -d]]), (soft.shape[1], soft.shape[0]))
        tone = np.clip(.92 + 1.25 * (soft - far), .42, 1.5) * lit; k = q.astype(np.float32)[..., None] / 255
        img = self.img[a]; img += (np.float32(self.DARK) - img) * edge; img += (np.float32(colour) * tone[..., None] - img) * k
        self.mask[a] = np.maximum(self.mask[a], edge[..., 0])

    def _pt(self, x, y): return (int(round((self.ox + x * self.u) * 16)), int(round((self.oy - y * self.u) * 16)))
    def _new(self): return np.zeros(self.mask.shape, np.uint8)

    def _limb(self, pts, r0, r1, colour, lit=1.0):
        m = self._new()
        for k, (a, b) in enumerate(zip(pts, pts[1:])):
            n = 6
            for j in range(n + 1):
                f = (k + j / n) / (len(pts) - 1); x, y = a[0] + (b[0] - a[0]) * j / n, a[1] + (b[1] - a[1]) * j / n
                cv2.circle(m, self._pt(x, y), int(self.u * (r0 + (r1 - r0) * f) * 16), 255, -1, cv2.LINE_AA, 4)
        self._part(m, colour, lit)

    def _oval(self, x, y, rx, ry, colour, lit=1.0, ang=0, clip=None, plain=False):
        m = self._new(); cv2.ellipse(m, self._pt(x, y), (max(1, int(rx * self.u * 16)), max(1, int(ry * self.u * 16))), ang, 0, 360, 255, -1, cv2.LINE_AA, 4)
        if clip is not None: m = np.minimum(m, clip)
        if plain: k = m.astype(np.float32)[..., None] / 255; self.img += (np.float32(colour) * lit - self.img) * k
        else: self._part(m, colour, lit)
        return m

    @staticmethod
    def _bend(a, b, long, way):
        """The joint between a and b for two bones of `long`: bent to `way`."""
        dx, dy = b[0] - a[0], b[1] - a[1]; d = math.hypot(dx, dy) or 1e-6; k = math.sqrt(max(0, long * long - d * d / 4))
        return (a[0] + dx / 2 - way * dy / d * k, a[1] + dy / 2 + way * dx / d * k)

    def paint(self, p, u):
        """The pose at `u` px a body height (half size). Feet at (ox, oy)."""
        self.u = u; w, h = int(u * 1.3) + 8, int(u * 1.32) + 8; self.ox, self.oy = w / 2, h - u * .16
        self.img = np.zeros((h, w, 3), np.float32); self.mask = np.zeros((h, w), np.float32)
        t = math.radians(p['turn']); front = math.cos(t); sit, sq = p['sit'], p['squash']; wk, ph = p['walk'], p['phase']
        bob = .022 * wk * abs(math.sin(ph)) - .05 * sq
        hip = .30 + bob - .19 * sit; chest = hip + .245 - .03 * sq - .02 * p['slump']; lean = p['lean']; wide = .115 * (.72 + .28 * abs(front))
        sway = .018 * wk * math.sin(ph) + lean * .5
        legs, arms = [], []
        for s in (-1, 1):
            sw = math.sin(ph + (0 if s < 0 else math.pi)); hx = s * .062 * (.35 + .65 * abs(front)); lift = max(0, math.cos(ph + (0 if s < 0 else math.pi)))
            foot = (hx * 1.15 + p['side'] * .15 * sw * wk, .035 + .075 * wk * lift + (.03 * sw * wk if abs(front) > .5 else 0))
            if sit > 0:
                tap = .025 * abs(math.sin(ph if False else p.get('beat', 0) * math.pi)) if p.get('tap') and s > 0 else 0
                foot = (foot[0] * (1 - sit) + s * .125 * sit, foot[1] * (1 - sit) + (.02 + tap) * sit)
            knee = self._bend((hx, hip), foot, .137, -1 if s < 0 else 1) if sit < .05 else None
            if knee is None: k0 = ((hx + foot[0]) / 2, (hip + foot[1]) / 2); knee = (k0[0] * (1 - sit) + s * .135 * sit, k0[1] * (1 - sit) + .265 * sit)
            legs.append((s, (hx, hip), knee, foot))
            sh = (s * wide * 1.0 + sway, chest - .015 - .02 * p['slump']); want = p['left'] if s < 0 else p['right']
            idle = (s * (wide + .055) + sway + p['side'] * -.10 * sw * wk, hip + .035 + .05 * abs(sw) * wk)
            if sit > 0: idle = (idle[0] * (1 - sit) + s * .10 * sit, idle[1] * (1 - sit) + .285 * sit)
            hand = (want[0] + sway, want[1] + bob) if want else idle
            arms.append((s, sh, self._bend(sh, hand, .120, s if hand[1] < sh[1] else -s), hand, bool(want)))
        def leg(q):
            s, a, k, f = q; lit = .80 if s * p['side'] < 0 else 1
            self._limb([a, k, (f[0], f[1] + .03)], .052, .040, self.LEGS, lit); self._oval(f[0] + .02 * p['side'], f[1], .062, .042, self.BOOT, lit)
        def arm(q):
            s, a, k, h_, on = q; self._limb([a, k, h_], .044, .036, self.KNIT, .92)
            r = .040 * (p.get('reach', 1) if on else 1)
            if p['open'] and on:
                for j in range(4): g = math.radians(90 + s * (j * 24 - 34)); self._limb([h_, (h_[0] + r * 1.75 * math.cos(g), h_[1] + r * 1.75 * math.sin(g))], r * .34, r * .27, self.SKIN)
            self._oval(h_[0], h_[1], r, r * 1.05, self.SKIN)
        back = front < 0
        if back: [arm(q) for q in arms if q[4]]
        if sit < .5: [leg(q) for q in sorted(legs, key=lambda q: math.sin(ph + (0 if q[0] < 0 else math.pi)))]
        m = self._new(); r = .05                                                      # the jumper: too big, a ">" on the front
        cv2.fillPoly(m, [np.array([self._pt(-wide * .92 + sway, chest + .02), self._pt(wide * .92 + sway, chest + .02), self._pt(wide * 1.22 + sway * .3, hip - .02), self._pt(-wide * 1.22 + sway * .3, hip - .02)])], 255, cv2.LINE_AA, 4)
        for s in (-1, 1): cv2.circle(m, self._pt(s * wide * .82 + sway, chest - .015), int(r * self.u * 16), 255, -1, cv2.LINE_AA, 4)
        self._part(m, self.KNIT)
        if front > .2 and sit < .6:
            cx = sway + wide * .8 * math.sin(t); g = .034 * front; mid = (hip + chest) / 2 + .02
            m = self._new(); cv2.polylines(m, [np.array([self._pt(cx - g, mid + .036), self._pt(cx + g, mid), self._pt(cx - g, mid - .036)])], False, 255, max(1, int(self.u * .017)), cv2.LINE_AA, 4)
            self.img += (np.float32((.25, .08, .02)) - self.img) * (m.astype(np.float32)[..., None] / 255)
        if sit >= .5: [leg(q) for q in legs]
        if not back: [arm(q) for q in arms if not (q[4] and q[3][1] > chest)]
        self._head(p, sway + lean * .55, chest + .185 - .045 * p['slump'] - .012 * sq)
        if not back: [arm(q) for q in arms if q[4] and q[3][1] > chest]
        elif True: [arm(q) for q in arms if not q[4]]
        return self.img, np.clip(self.mask, 0, 1)

    def _head(self, p, x, y):
        t = math.radians(p['head']); R, sq = .172 * p['near'], p['squash']; rx, ry = R * (1 + .10 * sq), R * .95 * (1 - .10 * sq); c, s = math.cos(t), math.sin(t)
        for k, (dx, dy, a, long) in enumerate(((-.115, .075, 168, .085), (-.07, .115, 138, .10), (.06, .115, 40, .09), (.115, .07, 10, .08), (0, .135, 84, .17))):
            a0 = a + 7 * math.sin(p.get('beat', 0) * math.pi + k) - 12 * p['side']; pts = [(x + dx, y + dy * p['near'])]       # slept-on hair, one long lock that flops over, never still
            for j in range(3): g = math.radians(a0 - j * (46 if k == 4 else 0)); pts.append((pts[-1][0] + long / 2 * math.cos(g), pts[-1][1] + long / 2 * math.sin(g)))
            self._limb(pts, .050, .006, self.HAIR)
        head = self._oval(x, y, rx, ry, self.HAIR)
        if c < -.45: return
        fx = x + rx * .62 * s; w = rx * (.36 + .50 * max(0, c)); self._oval(fx, y - ry * .13, w, ry * .80, self.SKIN, clip=head, plain=True)
        for k in (-1, 0, 1):
            if c > .2: self._oval(fx + k * w * .50, y + ry * .60, w * .36, ry * .26, self.HAIR, .95, ang=-k * 24, clip=head, plain=True)
        for d in (-1, 1):
            az = t + d * .46
            if math.cos(az) < .12: continue
            ex, ey = x + rx * .93 * math.sin(az), y - ry * .06 - .014 * p['ly']; sx = max(.35, math.cos(az)); op = max(.10, 1 - p['blink']); big = 1 + .22 * max(0, p['brow'])
            self._oval(ex, y - ry * .42, .030 * sx, .017, (1.0, .42, .34), plain=True, clip=head)                     # cheek
            if op > .3:
                self._oval(ex, ey, .040 * sx * big, .054 * op * big, (1.35, 1.35, 1.35), plain=True, clip=head)
                px, py = ex + .013 * p['lx'], ey - .016 * p['ly']
                self._oval(px, py, .027 * sx * big, .040 * op * big, (.02, .02, .06), plain=True, clip=head); self._oval(px - .008, py + .015, .009, .011, (1.6, 1.6, 1.6), plain=True, clip=head)
            else: self._oval(ex, ey, .040 * sx, .008, (.10, .03, .05), plain=True, clip=head)
            bx = ex; by = ey + .078 + .014 * p['brow']; g = d * 9 * p['brow'] if p['brow'] < 0 else 0
            self._oval(bx, by, .036 * sx, .009, (.55, .12, .08), ang=-g * 2.2, plain=True, clip=head)
        if c > .25:
            mx, my = x + rx * .90 * s, y - ry * .56; k = p['mouth']; open_ = .5 + .5 * abs(math.sin(p.get('beat', 0) * 4 * math.pi))
            if k in ('o', 'talk'): self._oval(mx, my, .020 * c, .024 * (open_ if k == 'talk' else 1), (.30, .03, .05), plain=True)
            else:
                m = self._new(); r = int(.034 * self.u * 16); q = dict(smile=(20, 160, -.018), sad=(200, 340, .026), flat=(65, 115, -.026))[k]; at = self._pt(mx, my - q[2]) if k != 'sad' else self._pt(mx, my - q[2])
                cv2.ellipse(m, at, (max(1, int(r * c)), r), 0, q[0], q[1], 255, max(1, int(self.u * .011)), cv2.LINE_AA, 4)
                self.img += (np.float32((.35, .04, .06)) - self.img) * (m.astype(np.float32)[..., None] / 255)

    def put(self, frame, p, sx, sy, u, light=1.0, gap=None):
        """The person over the frame: feet at screen (sx, sy), `u` px tall. gap: (middle, half width by row) they are seen through."""
        img, mask = self.paint(p, u / 2); cw, ch = self.CW, self.CH; x0, y0 = sx - self.ox * 2, sy - self.oy * 2
        gx, gy = int(math.floor(x0 / cw)) * cw, int(math.floor(y0 / ch)) * ch; C, R = int((img.shape[1] * 2 + cw) // cw) + 1, int((img.shape[0] * 2 + ch) // ch) + 1
        M = np.float32([[2, 0, x0 - gx], [0, 2, y0 - gy]]); size = (C * cw, R * ch)
        big = cv2.warpAffine(img, M, size); a = cv2.warpAffine(mask, M, size)
        chars, col = shade.letters(cv2.resize(big, (C * 2, R * 3), interpolation=cv2.INTER_AREA) ** 2.2 * 1.5, cell=(cw, ch), hold=0, floor=.55)
        ink, _ = self.atlas.draw(chars, col)
        if gap: a = a * gap(gx, gy, size)
        X0, Y0, X1, Y1 = max(gx, 0), max(gy, 0), min(gx + size[0], W), min(gy + size[1], H)
        if X1 <= X0 or Y1 <= Y0: return
        q = slice(Y0 - gy, Y1 - gy), slice(X0 - gx, X1 - gx); under = big[q] * 255 * .42; full = np.maximum(under, ink[q] * .98) * light
        dst = frame[Y0:Y1, X0:X1]; k = a[q][..., None]; frame[Y0:Y1, X0:X1] = np.clip(dst * (1 - k) + np.clip(full, 0, 255) * k, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ the room
def font(px): return ImageFont.truetype(page.BOLD, px)


def paper(w, h, scale, rows, seed, inks=INKS, big=.062):
    """A wall: w x h units of text at `scale` px a unit, a colour a line, on a wall that is not quite black."""
    im = Image.new('RGB', (int(w * scale), int(h * scale)), (9, 13, 22)); d = ImageDraw.Draw(im); px = max(8, int(big * scale * .74)); f = font(px); lh = big * scale
    r = random.Random(seed); n = int(w * scale / f.getlength('m')) + 2; k = r.randrange(len(rows)); y = 0
    while y < im.height:
        line = ''
        while len(line) < n: line += rows[k % len(rows)] + '  '; k += 1
        c = inks[r.randrange(len(inks))]; g = r.uniform(.72, 1.25); d.text((0, y), line[:n], font=f, fill=tuple(min(255, int(v * g)) for v in c)); y += lh
    return np.asarray(im)[..., ::1].copy()


class Air:
    """Letters in the air: some hang and drift, some are knocked loose, fall, bounce and stay on the floor."""
    SIZES = (10, 14, 20, 28, 40, 58)

    def __init__(self, seed): self.r = np.random.default_rng(seed); self.cache = {}
    def glyph(self, c, px):
        k = self.SIZES[int(np.argmin([abs(px - s) for s in self.SIZES]))]
        if (c, k) not in self.cache:
            f = font(k); w = int(f.getlength('m')) + 2; im = Image.new('L', (w, k + 6)); ImageDraw.Draw(im).text((w / 2, (k + 6) / 2), c, font=f, fill=255, anchor='mm'); self.cache[c, k] = np.asarray(im, np.float32)[..., None] / 255
        return self.cache[c, k]

    def stamp(self, frame, c, sx, sy, px, colour, a=1.0):
        g = self.glyph(c, px); h, w = g.shape[:2]; x, y = int(sx - w / 2), int(sy - h / 2)
        if x < 0 or y < 0 or x + w >= W or y + h >= H: return
        q = frame[y:y + h, x:x + w]; k = g * a; q[:] = (q * (1 - k) + np.float32(colour) * k).astype(np.uint8)


class Video:
    def __init__(self, song_dir, seed, day=None, state=STATE):
        self.st = load(state); self.day = day or len(self.st['typed']) + 1; self.typed = [dict(e) for e in self.st['typed'][:self.day - 1]]
        if len(self.typed) < self.day - 1: raise SystemExit('nothing has been typed for day %d yet' % self.day)
        for e, at in zip([e for e in self.typed if e['kind'] == 'object'], SLOTS * 9): e['at'] = at
        self.today = self.typed[-1] if self.day > 1 else None
        self.slug = os.path.basename(os.path.normpath(song_dir)); song = json.load(open(os.path.join(song_dir, 'song.json'))); b0 = BEAT0 if self.slug == SONG else None
        if b0 is None:                                                             # another song: eight bars from the window's first bar line
            w = os.environ.get('CQ_WINDOW', '30,48').split(','); b0 = int(math.ceil(audio.beat_of_time(song, float(w[0])) / 4) * 4)
        self.t0, self.t1 = audio.time_of_beat(song, b0), audio.time_of_beat(song, b0 + BEATS); a = audio.load(self.slug, self.t0, self.t1); self.n = a['n']
        self.beat = np.array([audio.beat_of_time(song, self.t0 + i / FPS) - b0 for i in range(self.n)]); self.kick = audio.hits(a['kicks'], self.n, 5.0)
        self.bass = np.convolve(a['bass'], np.ones(5) / 5, 'same'); self.kicks = [k for k in np.asarray(a['kicks'], int) if k < self.n]
        self.person = Person(); self.air = Air(seed); self._walls(seed); self._loose(seed); self.f = {k: font(k) for k in (30, 36, 40, 54)}

    def _walls(self, seed):
        rows = [l.strip() for l in open(__file__, encoding='utf-8') if len(l.strip()) > 12 and '"""' not in l]
        for e in self.typed: rows[seed % 7::9] = ['> ' + e['text']] * len(rows[seed % 7::9])
        inks = INKS; place = [e for e in self.typed if e['kind'] == 'place']
        self.newwall = place and self.today and self.today['kind'] == 'place'
        def make(rows, inks):
            back = paper(2 * RW, RH, 900, rows, 1, inks); s = 340
            return dict(back=back, mid=cv2.resize(back, None, fx=.4, fy=.4, interpolation=cv2.INTER_AREA), floor=paper(2 * RW, 4.6, s, rows, 2, inks, .085), top=paper(2 * RW, 4.6, s, rows, 3, inks, .085), left=paper(4.6, RH, s, rows, 4, inks, .075), right=paper(4.6, RH, s, rows, 5, inks, .075))
        def words(e):
            r = random.Random(e['what']); c = [tuple(int(v) for v in np.array(cv2.cvtColor(np.uint8([[[(HUES.get(e['what'], sum(map(ord, e['what'])) * 7) + d) % 180, 150, v]]]), cv2.COLOR_HSV2RGB)[0, 0])) for d, v in ((0, 190), (12, 150), (24, 210))]
            return [' '.join([e['what']] * 9)], c
        self.walls = make(rows, inks)
        if place:
            new = make(*words(place[-1])); self.old, self.walls = self.walls, new
        self.door = self._door()

    def _door(self):
        s = 900; w, h = int(DOOR[1] * s), int(DOOR[2] * s); im = Image.new('RGB', (w, h), (30, 40, 66)); d = ImageDraw.Draw(im); f = font(34); cw = f.getlength('m'); n = int(w / cw); c = (190, 214, 246)
        for r in range(int(h / 36)):
            row = '#' + ('=' * (n - 2) if r in (0, int(h / 36) - 1) else ('|' + ':' * (n - 6) + '|').center(n - 2) if r % 9 not in (4,) else (' ' + '-' * (n - 6) + ' ').center(n - 2)) + '#'
            d.text((0, r * 36), row, font=f, fill=c if r % 9 != 4 else (110, 130, 170))
        for k, l in enumerate(('/@\\', '\\@/')): d.text((44, h * .56 + k * 36), l, font=f, fill=(255, 206, 90))
        return np.asarray(im).copy()

    def _loose(self, seed):
        r = np.random.default_rng(seed + 5); n = 110; self.dust = np.stack([r.uniform(-1.2, 1.2, n), r.uniform(0, 2.6, n), r.uniform(-.6, 3.1, n), r.random(n)], 1); self.dc = r.choice(list('.:*+-~=<>/01'), n)
        fall = []                                                                 # (beat it comes loose, x, y, z, vx, vy, vz, letter)
        def burst(b, x, y, z, m, v):
            for _ in range(m): fall.append((b + r.uniform(0, .5), x + r.normal(0, .12), y + r.normal(0, .25), z, r.normal(0, v), r.uniform(.1, 1.0) * v * 2, -abs(r.normal(.5, .3)) * v, 'abcdefx01{}()=+'[r.integers(15)]))
        if self.day == 1:
            burst(3.0, -.42, .7, 3.15, 14, .5); burst(4.6, -.42, .6, 3.1, 42, .8)
            for q in RATTLES: burst(q, DOOR[0] - .1, 1.0, 3.12, 9, .5)
            burst(26.3, 0, .06, 1.3, 14, .4)
        elif self.today['kind'] == 'object': burst(6, self.today['at'][0], .1, self.today['at'][1], 46, .8)
        self.fall = fall

    # ---- a point of the room on the screen
    def at(self, x, y, z):
        d = max(.08, z - self.cam[2]); return W / 2 + FOCAL * (x - self.cam[0]) / d, MIDY - FOCAL * (y - self.cam[1]) / d, FOCAL / d

    def _lay(self, img, tex, corners, scale, scroll=(0, 0)):
        """A wall onto the frame: corners are ((u, v) on the wall in units, (x, y, z)) four times."""
        src = np.float32([[(u + scroll[0]) * scale, (v + scroll[1]) * scale] for (u, v), _ in corners]); dst = np.float32([self.at(*p)[:2] for _, p in corners])
        cv2.warpPerspective(tex, cv2.getPerspectiveTransform(src, dst), (W, H), dst=img, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_TRANSPARENT)

    def _parted(self, tex, scale, b):
        """The back wall with the letters pushed aside where somebody comes through: how far, a half width a row."""
        g = key(b, (0, .10), (.7, .125), (1.2, .125), (2.4, .14), (3.6, .22), (4.6, .27), (5.6, .25), (7.0, 0)); g *= 1 + .10 * math.sin(b * math.pi * 2) * (b < 2.6); self.gap = g
        if self.day > 1 or g < .002: self.gap = 0; return tex
        cx, L = (-.42 + RW), .62; x0, x1 = int((cx - L) * scale), int((cx + L) * scale); y0, y1 = int((RH - 1.25) * scale), int(RH * scale); y1 = min(y1, tex.shape[0]); x0 = max(0, x0)
        yy = np.arange(y0, y1, dtype=np.float32) / scale; xx = np.arange(x0, x1, dtype=np.float32) / scale - cx; up = RH - yy
        half = (g * np.sqrt(np.clip(1 - ((up - .50) / .66) ** 2, 0, 1)) * (1 + .10 * np.sin(up * 9 + b * 2)))[:, None]
        d = np.abs(xx)[None]; s = np.clip((d - half) * L / np.maximum(L - half, .05), 0, L); mx = (cx + np.sign(xx)[None] * s) * scale; my = np.repeat((yy * scale)[:, None], len(xx), 1)
        cut = cv2.remap(tex, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); edge = np.clip((d - half) / .012, 0, 1)
        hot = np.exp(-np.maximum(d - half, 0) / .05) * min(1, g * 6); out = tex.copy(); out[y0:y1, x0:x1] = np.clip((cut * (1 + 1.2 * hot[..., None]) + np.float32((60, 34, 8)) * hot[..., None]) * edge[..., None], 0, 255).astype(np.uint8)
        return out

    def room(self, b, i, p):
        cx, cy, cz = self.cam; n = cz + .22; img = np.zeros((H, W, 3), np.uint8); t = i / FPS; w = self.walls
        if self.newwall and b < 5: w = self.old
        near = max(n, -1.4); L = RD - near; sh = lambda tex: np.roll(tex, int(.12 * t * 340), 0)      # the side walls keep scrolling, like a log
        m = int(L * 340)      # only the part in front of the camera: what is behind it would come out mirrored
        self._lay(img, w['floor'][:m], [((0, 0), (-RW, 0, RD)), ((2 * RW, 0), (RW, 0, RD)), ((2 * RW, L), (RW, 0, near)), ((0, L), (-RW, 0, near))], 340)
        self._lay(img, w['top'][:m], [((0, 0), (-RW, RH, RD)), ((2 * RW, 0), (RW, RH, RD)), ((2 * RW, L), (RW, RH, near)), ((0, L), (-RW, RH, near))], 340)
        for s, k in ((-1, 'left'), (1, 'right')):
            self._lay(img, sh(w[k][:, :m]), [((0, 0), (s * RW, RH, near)), ((L, 0), (s * RW, RH, RD)), ((L, RH), (s * RW, 0, RD)), ((0, RH), (s * RW, 0, near))], 340)
        close = FOCAL / (RD - cz) > 520; tex, sc = (w['back'], 900) if close else (w['mid'], 360); tex = self._parted(tex, sc, b)
        self._lay(img, tex, [((0, 0), (-RW, RH, RD)), ((2 * RW, 0), (RW, RH, RD)), ((2 * RW, RH), (RW, 0, RD)), ((0, RH), (-RW, 0, RD))], sc)
        shake = 0
        if self.day == 1: shake = .014 * max(bump(b, k + .08, .22) for k in RATTLES) * math.sin(t * 70)
        dx, dw, dh = DOOR; dx += shake
        self._lay(img, self.door, [((0, 0), (dx - dw / 2, dh, RD)), ((dw, 0), (dx + dw / 2, dh, RD)), ((dw, dh), (dx + dw / 2, 0, RD)), ((0, dh), (dx - dw / 2, 0, RD))], 900)
        # the light: a lamp over the middle, the person's own warm glow, and a ring over the floor from their feet on each kick
        h, wd = H // 8, W // 8; X = ((np.arange(wd, dtype=np.float32) + .5) * 8 - W / 2) / FOCAL; Y = (MIDY - (np.arange(h, dtype=np.float32) + .5) * 8) / FOCAL; X, Y = np.meshgrid(X, Y)
        big = 1e6; s = np.minimum.reduce([np.full_like(X, RD - cz), np.where(np.abs(X) > 1e-6, (np.sign(X) * RW - cx) / np.where(np.abs(X) < 1e-6, 1, X), big), np.where(Y < 0, -cy / np.minimum(Y, -1e-6), (RH - cy) / np.maximum(Y, 1e-6))])
        Px, Py, Pz = cx + X * s, cy + Y * s, cz + s; k = float(self.kick[i]); bass = float(self.bass[i])
        d2 = (Px - p['x']) ** 2 + (Py - .45) ** 2 * .8 + (Pz - p['z']) ** 2; me = 1 / (1 + d2 / .30); lamp = np.exp(-((Px * .9) ** 2 + (Pz - 1.7) ** 2) / 1.5) * (.55 + .45 * np.clip(1 - Py / RH, 0, 1))
        ex = np.exp(-((Px - DOOR[0]) ** 2 + (Py - DOOR[2] - .14) ** 2) / .10) * (Pz > RD - .05)
        ring = 0
        for q in self.kicks:
            a = (i - q) / FPS
            if 0 <= a < 1.1: r = np.sqrt((Px - p['x']) ** 2 + (Pz - p['z']) ** 2 + Py * Py); ring = ring + np.exp(-((r - .25 - 2.2 * a) / .13) ** 2) * (1 - a / 1.1) ** 1.5
        foot = 1 - .75 * np.exp(-(((Px - p['x']) / .22) ** 2 + ((Pz - p['z']) / .16) ** 2)) * (Py < .02) * (p['y'] < .3)
        open_ = key(b, (0, .75), (5, .6), (9, 0)) if self.day == 1 else 0
        lit = (.52 + open_ * .55 + 1.7 * lamp)[..., None] * np.float32((.80, 1.0, 1.15)) + (me * (.95 + .35 * bass))[..., None] * np.float32((1.5, .95, .45)) + (np.asarray(ring) * .55)[..., None] * np.float32((.6, 1.0, .9)) + ex[..., None] * np.float32((.2, 1.6, .6))
        lit = cv2.resize(np.clip(lit * foot[..., None] * 72, 0, 255).astype(np.uint8), (W, H), interpolation=cv2.INTER_LINEAR)
        return cv2.multiply(img, lit, scale=1 / 72)

    def exit_sign(self, img):
        x, y, u = self.at(DOOR[0], DOOR[2] + .13, RD); px = max(16, int(u * .15)); im = Image.fromarray(img); ImageDraw.Draw(im).text((x, y), 'EXIT', font=font(px), fill=GREEN, anchor='mm', stroke_width=max(2, px // 10), stroke_fill=(4, 30, 18)); return np.asarray(im).copy()

    def drift(self, img, b, i, z0, z1):
        t = i / FPS
        for (x, y, z, q), c in zip(self.dust, self.dc):
            if not z0 <= z < z1: continue
            yy = (y + .06 * t * (1 + q)) % 2.6; sx, sy, u = self.at(x + .05 * math.sin(t * .8 + q * 20), yy, z)
            if z - self.cam[2] > .3: self.air.stamp(img, c, sx, sy, u * .045, (110, 190, 200), .25 + .45 * q * (.6 + .4 * float(self.bass[i])))
        for fb, x, y, z, vx, vy, vz, c in self.fall:
            a = (b - fb) * (self.t1 - self.t0) / BEATS
            if a < 0: continue
            y0, g = max(y, .03), 4.0; land = (vy + math.sqrt(vy * vy + 2 * g * (y0 - .02))) / g; f = min(a, land); yy = y0 + vy * f - g * f * f / 2; d = min(a, land + .25)
            if a > land: q = min(1, (a - land) / .25); yy = .02 + .10 * q * (1 - q)
            zz = z + vz * d
            if z0 <= zz < z1 and zz - self.cam[2] > .3: sx, sy, u = self.at(x + vx * d, max(yy, .02), zz); self.air.stamp(img, c, sx, sy, u * .055, (255, 200, 120) if a < land else (190, 150, 100), .95 if a < land else .7)
        w = [e for e in self.typed if e['kind'] == 'weather']
        if w and not (w[-1] is self.today and b < 5):
            glyphs, colour, v = WEATHER[w[-1]['what']]; r = np.random.default_rng(3); m = r.random((260, 4)); grow = ease((b - 5) / 4) if w[-1] is self.today else 1
            for q in m[:int(260 * grow)]:
                z = -.4 + 3.4 * q[2]; yy = RH * (1 - (q[1] + v * t * (.8 + .4 * q[3]) / RH) % 1); x = -1.2 + 2.4 * ((q[0] + (.35 * t if w[-1]['what'] == 'wind' else .02 * math.sin(2 * t + 9 * q[3]))) % 1)
                if z0 <= z < z1 and z - self.cam[2] > .3: sx, sy, u = self.at(x, yy, z); self.air.stamp(img, glyphs[int(q[3] * 2.99)], sx, sy, u * .06, colour, .85)

    def things(self, img, b, z0, z1):
        """Every object typed so far, standing where it landed: its drawing, or the word itself."""
        for e in self.typed:
            if e['kind'] != 'object' or not z0 <= e['at'][1] < z1: continue
            y = 0
            if e is self.today:
                if b < 5: continue
                y = 2.4 * max(0, 1 - (b - 5) ** 2)
            art = PROPS.get(e['what']) or [e['what']]; tall = .62 if len(art) > 1 else min(.34, 1.0 / max(3, len(art[0]))); sx, sy, u = self.at(e['at'][0], y, e['at'][1]); px = max(10, int(u * tall / len(art) * .95)); f = font(px); wide = f.getlength('m') * max(map(len, art)); lh = u * tall / len(art)
            im = Image.fromarray(img); d = ImageDraw.Draw(im); c = AMBER if e is self.today else (150, 214, 220)
            for k, l in enumerate(art):
                yy = sy - lh * (len(art) - k)
                for j in range(6, 0, -1) if len(art) == 1 else (1,): d.text((sx - wide / 2 + j * px * .02, yy + j * px * .02), l, font=f, fill=tuple(int(v * .35) for v in c), stroke_width=max(1, px // 14), stroke_fill=(6, 8, 14))
                d.text((sx - wide / 2, yy), l, font=f, fill=c)
            img[:] = np.asarray(im)

    def glass(self, img, b):
        """Knuckles on the inside of the screen: rings run through the picture from where they land."""
        if self.day > 1: return img
        for k in KNOCKS:
            a = (b - k) * .573
            if not 0 <= a < .62: continue
            if not hasattr(self, 'grid'): self.grid = np.meshgrid(np.arange(W // 4, dtype=np.float32) * 4, np.arange(H // 4, dtype=np.float32) * 4)
            gx, gy = self.grid; dx, dy = gx - 772, gy - 838; r = np.sqrt(dx * dx + dy * dy) + 1; wv = np.exp(-((r - 60 - 1250 * a) / 70) ** 2) * (1 - a / .62) * 26
            mx, my = (cv2.resize(m.astype(np.float32), (W, H)) for m in (gx - dx / r * wv, gy - dy / r * wv)); img = cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            img = cv2.addWeighted(img, 1, cv2.cvtColor(cv2.resize(np.clip(wv * 2.2, 0, 60).astype(np.uint8), (W, H)), cv2.COLOR_GRAY2RGB), 1, 0)
        return img

    def lines(self):
        if self.day == 1: return LINES1
        return [(6.6, 10.5, 'what was that?' if self.today['kind'] != 'action' else 'what is happening'), (13, 20, self.today['says']), (27, 99, 'what else?')]

    def screen(self, img, b, i):
        """The terminal on top: the show's name, the day, and the one line at the bottom."""
        a = np.ones(H, np.float32); y = np.arange(H); a -= .78 * np.clip(1 - np.abs(y - 262) / 74, 0, 1) ** .5; end = ease(b - 26.5); a -= .84 * np.clip(1 - np.abs(y - 1424 - 26 * end) / (118 + 52 * end), 0, 1) ** .4
        img = (img * a[:, None, None]).astype(np.uint8); im = Image.fromarray(img); d = ImageDraw.Draw(im); on = b % 1 < .55
        d.text((72, 262), 'someone is in here', font=self.f[40], fill=PALE, anchor='lm'); d.text((W - 72, 262), 'day %d' % self.day, font=self.f[40], fill=GREEN, anchor='rm'); d.line([72, 300, W - 72, 300], fill=(70, 96, 104), width=2)
        now = [l for l in self.lines() if l[0] <= b < l[1]]; text = now[0][2][:max(0, int((b - now[0][0]) * 13) + 1)] if now else ''
        last = now and now[0][1] >= 99; f = self.f[54]; x = 90
        if last:
            d.text((x, 1384), text, font=f, fill=AMBER, anchor='lm'); d.text((x, 1520), '>', font=f, fill=GREEN, anchor='lm'); at, yy = x + f.getlength('> '), 1520
            if b > now[0][0] + 2.6: d.text((x, 1448), 'the top comment gets typed in tomorrow', font=self.f[36], fill=PALE, anchor='lm')
        else:
            yy = 1424; mine = self.today and 1 <= b < 6.4
            if mine: text = self.today['text'][:int((b - 1) * len(self.today['text']) / 3) + 1]
            f = self.f[54] if len(text) < 26 else self.f[36]; d.text((x, yy), '>', font=f, fill=GREEN, anchor='lm'); d.text((x + f.getlength('> '), yy), text, font=f, fill=GREEN if mine else AMBER, anchor='lm'); at = x + f.getlength('> ' + text)
            if mine and b > 5: on = False
        if on or (now and b - now[0][0] < len(now[0][2]) / 13): d.rectangle([at + 4, yy - 30, at + 34, yy + 30], fill=GREEN)
        return np.asarray(im)

    def frame(self, i):
        i = min(i, self.n - 1); b = float(self.beat[i]); p, cam = day1(b) if self.day == 1 else later(b, self.today); p['beat'] = b; s = i / FPS
        self.cam = (cam[0] + .022 * math.sin(s * .9), cam[1] + .014 * math.sin(s * 1.3), cam[2] - .02 * float(self.kick[i]))      # the camera breathes
        if not p['walk'] and p['sit'] < 1: p['squash'] += .10 * float(self.kick[i])
        if p['sit'] > .9: p['lean'] += .035 * math.sin(b * math.pi)                                            # sitting, they sway with the song
        img = self.room(b, i, p); img = self.exit_sign(img); z = p['z']; self.drift(img, b, i, z, 9); self.things(img, b, z, 9)
        sx, sy, u = self.at(p['x'], p['y'], min(z, 3.2) if self.day == 1 else z); gap = None
        if self.day == 1 and b < 5.1 and self.gap:
            gx, gy, _ = self.at(-.42, .50, RD); U = FOCAL / (RD - self.cam[2]); G = self.gap
            def gap(x0, y0, size): xs = np.abs(np.arange(size[0]) + x0 - gx) / U; ys = (np.arange(size[1]) + y0 - gy) / U / .66; h_ = G * np.sqrt(np.clip(1 - ys * ys, 0, 1))[:, None] * .97 + key(b, (2.8, 0), (3.6, .10), (4.4, .5), (5.1, 2)); return np.clip((h_ - xs[None]) / .01, 0, 1).astype(np.float32)
        self.person.put(img, p, sx, sy, u, light=key(b, (0, .42), (2.4, .5), (3.6, .9), (5, 1)) if self.day == 1 else 1, gap=gap)
        self.things(img, b, -9, z); self.drift(img, b, i, -9, z); img = self.glass(img, b)
        return self.screen(img, b, i)

    sheet = page.Video.sheet
    render = page.Video.render


def main():
    A = sys.argv
    opt = lambda k, d=None: A[A.index(k) + 1] if k in A else d
    if '--type' in A: print('added', add(opt('--type'), opt('--as', ''), opt('--what', ''), opt('--says', ''), opt('--state', STATE))); return
    song, seed, out = A[1], int(A[2]), A[3]; v = Video(song, seed, int(opt('--day', 0)) or None, opt('--state', STATE)); K.pick('day', [v.day], random.Random(seed))
    if '--frames' in A: v.sheet(out, [int(x) for x in opt('--frames').split(',')]); print('sheet', out, v.n, 'frames'); return
    v.render(out); json.dump(dict(K.record(), plan=dict(window=[round(v.t0, 2), round(v.t1, 2)], day=v.day, typed=v.today and v.today['text'])), open(out[:-4] + '.json', 'w')); print('done', out)


if __name__ == '__main__': main()
