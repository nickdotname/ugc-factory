"""The world of The Wrong Tea: thick ink, flat poster colour, and air that runs away from every body in rings (`aura`: the distance to the figures,
in bands, so the pattern is made of who is in the picture). Drawn with studio/tale/kit.py. RED (Santa hat) and BLUE (elf hat) are the network's duo
(studio/duo.py) in this page's ink: two different heads, funeral suits, a lily each; their eyes ring only while the tea works, and only in their heads
do they grow a beard. The mourners (`PEOPLE`) differ from them and from each other."""
import math, cv2, numpy as np
from tale import kit as k
from tale.kit import Pen, W, H, clamp, ease, lerp, ramp, back, out

INK, CREAM = '#2A1230', '#FFF1D0'
FAT, WORDS = 'BagelFatOne-Regular.ttf', 'TitanOne-Regular.ttf'
sin, cos, pi = math.sin, math.cos, math.pi


# ---- the air ---------------------------------------------------------------------------------------------------------
def aura(mask, cols, t, wide=78, speed=.55, wob=1., spiral=0., c=(540, 900)):
    """Rings of colour running outward from everything in the mask (H x W, 0..1). cols: neighbours in lightness, so nothing blinks."""
    h, w = H // 4, W // 4; m = cv2.resize(mask, (w, h), interpolation=cv2.INTER_AREA); y, x = np.mgrid[0:h, 0:w].astype('f4'); y *= 4; x *= 4
    if m.max() > .3: d = cv2.distanceTransform((m < .3).astype('u1'), cv2.DIST_L2, 5) * 4; d = cv2.GaussianBlur(d, (0, 0), 7)
    else: d = np.hypot(x - c[0], y - c[1])
    d = d + wob * (24 * np.sin(x / 170 + t * .9) + 22 * np.sin(y / 210 - t * .7) + 14 * np.sin((x + y) / 120 + t * .5))
    q = d / wide - t * speed + spiral * np.arctan2(y - c[1], x - c[0]) / (2 * pi) * len(cols); q = cv2.resize(q, (W, H), interpolation=cv2.INTER_LINEAR)
    C = np.array([k.rgb(a)[::-1] for a in cols], 'f4'); n = len(cols); i = np.floor(q); f = q - i; e = np.clip((f - .5) * wide / 2.2 + .5, 0, 1)[..., None]
    i = i.astype('i4') % n; return C[i] * (1 - e) + C[(i + 1) % n] * e


def sway(layer, t, a):
    """The place breathes: a slow bend of a premultiplied layer, a pixels at most."""
    y, x = np.mgrid[0:H:8, 0:W:8].astype('f4'); mx = x + a * np.sin(y / 230 + t * 1.3) + .5 * a * np.sin(x / 190 - t); my = y + a * np.sin(x / 210 + t * 1.1)
    mx, my = (cv2.resize(v, (W, H)) for v in (mx, my)); return cv2.remap(np.dstack(layer), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


class Shot:
    """One picture being made: s.place (what stands still, and breathes), s.figs (who the rings run from), s.front (over all). All three share a camera."""
    def __init__(s, t, u, zoom=1., x=0, y=0, turn=0.):
        s.t, s.u, s.place, s.figs, s.front = t, u, Pen(), Pen(), Pen()
        for p in (s.place, s.figs, s.front): p.c.translate(540 + x, 900 + y); p.c.scale(zoom, zoom); p.c.rotate(math.radians(turn)); p.c.translate(-540, -900)

    def done(s, cols, breathe=9, **kw):
        f = s.figs.layer(); img = aura(f[1][..., 0], cols, s.t, **kw); pl = s.place.layer()
        if pl[1].max() > 0: q = sway(pl, s.t, breathe); img = img * (1 - q[..., 3:]) + q[..., :3]
        return k.over(k.over(img, f), s.front.layer())


# ---- ink -------------------------------------------------------------------------------------------------------------
def shape(p, pts, c, o=9, soft=True): (p.soft if soft else p.poly)(pts); p.both(c, INK, o)
def oval(p, x, y, rx, ry, c, o=9, r=0): p.oval(x, y, rx, ry, r); p.both(c, INK, o)
def box(p, x, y, w, h, c, r=0, o=9): p.box(x, y, w, h, r); p.both(c, INK, o)
def limb(p, pts, w, c, o=9):
    for wide, col in ((w + 2 * o, INK), (w, c)): (p.soft(pts, False) if len(pts) > 2 else p.poly(pts, False)); p.line(col, wide)


def eye(p, x, y, r, look=(0, 0), lid=0., rings=False, t=0., big=.5, skin=CREAM, white='#FFFDF2'):
    """lid 0 open .. 1 shut. rings: his."""
    if lid > .93: p.soft([(x - r, y), (x, y + r * .3), (x + r, y)], False).line(INK, 8); return
    p.oval(x, y, r, r * 1.08).fill(white); px, py = x + look[0] * r * .42, y + look[1] * r * .42; q = r * big
    with p:
        p.oval(x, y, r, r * 1.08).clip()
        if rings:
            q = r * .74
            for i in range(5): v = ((5 - i) - (t * .9) % 1) / 5; p.oval(px, py, q * v, q * v).fill(('#0E7C86', '#F6B63C')[(i + int(t * .9)) % 2])
            p.oval(px, py, q, q).line(INK, 5); p.oval(px, py, q * .34, q * .34).fill(INK)
        else: p.oval(px, py, q, q).fill(INK); p.oval(px + q * .3, py - q * .35, q * .26, q * .26).fill('#FFFFFF')
        if lid > 0: p.box(x - r * 1.2, y - r * 1.3, r * 2.4, r * 2.4 * lid).fill(skin); p.poly([(x - r * 1.1, y - r * 1.3 + r * 2.4 * lid), (x + r * 1.1, y - r * 1.3 + r * 2.4 * lid)], False).line(INK, 7)
    p.oval(x, y, r, r * 1.08).line(INK, 7)


def mouth(p, x, y, w, open_=0., mood=0., o=8):
    """mood -1 sad .. 1 glad."""
    c = 14 * mood * w / 60
    if open_ < .08: p.soft([(x - w, y - c), (x, y + c), (x + w, y - c)], False).line(INK, o); return
    h = w * (.25 + .75 * open_); q = [(x - w, y - c), (x, y - h * .32), (x + w, y - c), (x + w * .62, y + h * .72), (x, y + h * .95), (x - w * .62, y + h * .72)]
    p.soft(q).fill('#5E1230', keep=True); p.c.save(); p.c.clip(); p.oval(x, y + h, w * .62, h * .55).fill('#F2647A'); p.box(x - w, y - h * .6, 2 * w, h * .42).fill('#FFFDF2'); p.c.restore(); p.soft(q).line(INK, o)


# ---- a hand that has a face ------------------------------------------------------------------------------------------
POSE = dict(open=([(-24, 1), (-7, 1), (8, 1), (25, 1)], (-58, 1)), chat=([(-16, .92), (-4, 1), (7, .97), (20, .85)], (-50, .9)), fist=([(-6, .34), (-2, .36), (3, .35), (8, .33)], (-20, .55)),
            point=([(-2, 1.12), (0, .33), (4, .33), (9, .31)], (-34, .55)), sorry=([(-14, .62), (-4, .66), (8, .6), (20, .52)], (-32, .6)), phone=([(-10, .4), (-2, .4), (5, .4), (34, 1.05)], (-72, 1.1)), snap=([(-30, .7), (-22, .62), (6, .4), (14, .36)], (-14, 1.0)))
BASE = [(-74, -232, 126), (-25, -254, 150), (25, -252, 140), (73, -228, 108)]


def hand(p, t, x, y, s=1., rot=0., flip=1, c='#F4B183', pose='open', open_=0., mood=0., look=(0, 0), seed=0, lid=0., face=True, wig=1., mix=None, o=9, wrist=None):
    """The wrist at (x, y), fingers up. flip -1: the other hand. mix (pose, how much). wrist: draws a stub of arm that long."""
    A, th = POSE[pose]
    if mix: B, th2 = POSE[mix[0]]; q = mix[1]; A = [(lerp(a[0], b[0], q), lerp(a[1], b[1], q)) for a, b in zip(A, B)]; th = (lerp(th[0], th2[0], q), lerp(th[1], th2[1], q))
    F = []
    for i, ((a, L), (bx, by, n)) in enumerate(zip(A, BASE)):
        a = math.radians(a + wig * 5 * sin(t * 4.1 + i * .9 + seed)); b = a + math.radians(wig * 7 * sin(t * 3.3 + i * 1.3 + seed * 2)); n = n * L; m = (bx + n * .5 * sin(a), by - n * .5 * cos(a)); F.append([(bx, by + 24), m, (m[0] + n * .5 * sin(b), m[1] - n * .5 * cos(b))])
    a = math.radians(th[0] + wig * 5 * sin(t * 3.7 + seed)); n = 122 * th[1]; T = [(-70, -104), (-70 + n * .55 * sin(a) - 14, -112 - n * .55 * cos(a)), (-74 + n * 1.1 * sin(a), -112 - n * 1.12 * cos(a))]; P = [(-62, 10), (-104, -90), (-104, -226), (0, -262), (104, -222), (98, -80), (60, 10)]; r = o / max(s, .3)
    with p.at(x, y, rot, s * flip, s):
        if wrist: limb(p, [(0, 10), (0, wrist)], 112, c, r)
        for w_, col in ((r * 2, INK), (0, c)):
            for f in F: p.soft(f, False).line(col, 48 + w_)
            p.soft(T, False).line(col, 54 + w_); p.soft(P)
            if w_: p.line(col, w_, keep=True)
            p.fill(col)
        for i in range(4):                                            # nails would be the other side: this is the palm. Two creases a finger
            for z in (.42, .72):
                q0, q1 = F[i][0], F[i][2]; L = math.hypot(q1[0] - q0[0], q1[1] - q0[1])
                if L > 100: xx, yy = lerp(q0[0], q1[0], z), lerp(q0[1], q1[1], z); p.poly([(xx - 10, yy), (xx + 10, yy)], False).line(INK, 4, .35)
        if wrist: p.poly([(-40, 14), (40, 14)], False).line(INK, 5, .4)
        if face:
            lk = (look[0] * flip, look[1]); bl = 1. if (t + 1.2 + seed * 1.7) % 3.1 < .12 else lid
            for sx in (-1, 1): eye(p, sx * 40, -172, 27, lk, bl, skin=c, big=.52)
            if mood < -.3: [p.poly([(sx * 66, -208), (sx * 24, -222)], False).line(INK, 8) for sx in (-1, 1)]
            elif mood > .6: [p.soft([(sx * 62, -210), (sx * 42, -222), (sx * 22, -212)], False).line(INK, 7) for sx in (-1, 1)]
            mouth(p, 0, -94, 40, open_, mood, 7)


def chat(t, seed, talk=1.):
    """A mouth in the middle of a conversation: bursts, then it listens."""
    on = clamp(3 * sin(t * 1.9 + seed * 2.4) + .8); return talk * on * abs(sin(t * 9.5 + seed) * .7 + .3 * sin(t * 15 + seed * 3))


def arm(p, t, a, b, w=92, coat='#888888', bend=60, cuff=None, **h):
    """A sleeve from a to b and the hand at its end, pointing on."""
    mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1; m = (mx - dy / L * bend, my + dx / L * bend); s = h.pop('s', .7); r = h.pop('rot', None); ang = math.atan2(b[1] - m[1], b[0] - m[0]); r = math.degrees(ang) + 90 if r is None else r
    q = math.radians(r); e = (b[0] - sin(q) * 40 * s, b[1] + cos(q) * 40 * s); hand(p, t, b[0], b[1], s, r, wrist=70, **h); limb(p, [a, m, e], w, coat); u = (e[0] + sin(q) * 8, e[1] - cos(q) * 8); v = (cos(q) * w * .5, sin(q) * w * .5)
    limb(p, [(u[0] - v[0], u[1] - v[1]), (u[0] + v[0], u[1] + v[1])], 22, cuff or coat, 7)


# ---- people ----------------------------------------------------------------------------------------------------------
def H_(p, pts, c): shape(p, pts, c)


def hair(p, kind, hw, hh, c, t, back_):
    if kind == 'slept':                                            # his: up on one side, flat on the other
        if back_: return
        w = 7 * sin(t * 2.1); H_(p, [(-hw - 12, -hh * .20), (-hw - 34, -hh * .62), (-hw - 62 + w, -hh * 1.02), (-hw - 14, -hh * .98), (-hw - 22 + w, -hh * 1.42), (-hw * .42, -hh * 1.22), (-hw * .22 + w, -hh * 1.62), (hw * .14, -hh * 1.24), (hw * .62, -hh * 1.20), (hw + 8, -hh * .84), (hw + 10, -hh * .34), (hw - 8, -hh * .56), (hw * .3, -hh * .72), (-hw * .5, -hh * .60), (-hw + 8, -hh * .44)], c)
    elif kind == 'fringe':
        if not back_: H_(p, [(-hw - 10, hh * .02), (-hw - 6, -hh * .6), (0, -hh * .95), (hw + 6, -hh * .6), (hw + 10, hh * .02), (hw * .78, -hh * .34), (hw * .3, -hh * .44), (-hw * .2, -hh * .36), (-hw * .7, -hh * .42)], c)
    elif kind == 'hive' and back_: H_(p, [(-hw - 22, 30), (-hw - 40, -hh * .8), (-hw * .8, -hh * 1.9), (0, -hh * 2.3), (hw * .8, -hh * 1.9), (hw + 40, -hh * .8), (hw + 22, 30)], c); [p.soft([(-hw * (1.1 - .16 * i), -hh * (.95 + .33 * i)), (0, -hh * (1.12 + .34 * i)), (hw * (1.1 - .16 * i), -hh * (.95 + .33 * i))], False).line(INK, 6, .5) for i in range(4)]
    elif kind == 'hive': H_(p, [(-hw - 6, -hh * .2), (-hw * .8, -hh * .9), (0, -hh * 1.1), (hw * .8, -hh * .9), (hw + 6, -hh * .2), (hw * .5, -hh * .62), (-hw * .1, -hh * .5)], c)
    elif kind == 'bald' and not back_: [oval(p, sx * (hw + 2), -hh * .18, 24, 44, c) for sx in (-1, 1)]
    elif kind == 'bob' and back_: H_(p, [(-hw - 46, hh * .72), (-hw - 40, -hh * .6), (0, -hh * 1.28), (hw + 40, -hh * .6), (hw + 46, hh * .72), (hw - 10, hh * .7), (-hw + 10, hh * .7)], c)
    elif kind == 'bob': H_(p, [(-hw - 8, -hh * .1), (-hw * .9, -hh * .95), (0, -hh * 1.16), (hw * .9, -hh * .95), (hw + 8, -hh * .1), (hw * .7, -hh * .46), (0, -hh * .5), (-hw * .7, -hh * .46)], c)
    elif kind == 'choppy' and back_: H_(p, [(-hw - 60, hh * .1), (-hw - 34, -hh * .5), (-hw * .6, -hh * 1.3), (hw * .5, -hh * 1.18), (hw + 26, -hh * .5), (hw + 14, hh * .8), (hw - 10, hh * .7), (-hw + 10, 0)], c)
    elif kind == 'choppy': H_(p, [(-hw - 10, -hh * .2), (-hw * .8, -hh), (0, -hh * 1.2), (hw * .8, -hh), (hw + 8, -hh * .3), (hw * .66, -hh * .78), (hw * .4, -hh * .34), (hw * .12, -hh * .84), (-hw * .1, -hh * .66), (-hw * .36, -hh * .88), (-hw * .6, -hh * .22)], c)
    elif kind == 'bun':
        if back_: oval(p, 0, -hh * 1.36, 74, 62, c)
        else: H_(p, [(-hw - 6, -hh * .1), (-hw * .9, -hh * .9), (0, -hh * 1.16), (hw * .9, -hh * .9), (hw + 6, -hh * .1), (hw * .4, -hh * .74), (-hw * .4, -hh * .74)], c)
    elif kind == 'cap' and not back_: H_(p, [(-hw - 26, -hh * .52), (-hw * .8, -hh * 1.12), (hw * .3, -hh * 1.24), (hw + 20, -hh * .7), (hw + 70, -hh * .5), (hw * .4, -hh * .56)], c)
    elif kind == 'curls':
        n = 11 if back_ else 7
        for i in range(n): a = pi * (i / (n - 1)) + pi; r = 1.14 if back_ else .98; oval(p, cos(a) * hw * r, -hh * .30 + sin(a) * hh * (.86 if back_ else .72), 46, 46, c)


RED = dict(who='red', hw=106, hh=150, skin='#FFC98F', hair='fringe', hc='#7A3B22', coat='#3A3148', lapel='#4C425E', shirt=CREAM, tie='#DE342C', nose='long', hat='santa', suit=1)
BLUE = dict(who='blue', hw=122, hh=132, skin='#EFAF86', hair='fringe', hc='#C9822E', coat='#3A3148', lapel='#4C425E', shirt=CREAM, tie='#2C96EE', nose='round', hat='elf', suit=1)
PRIEST = dict(hw=112, hh=140, skin='#D9A98C', hair='bald', hc='#B9B3C4', coat='#2B2536', shirt='#2B2536', nose='hook', collar=1)
PEOPLE = dict(
    man=dict(hw=138, hh=136, skin='#E2795B', hair='bald', hc='#7A2F2A', coat='#2F8F83', shirt='#F6D66B', nose='round', tache='#7A2F2A'),
    lady=dict(hw=106, hh=130, skin='#C98BB4', hair='hive', hc='#F2C230', coat='#D9432F', shirt='#D9432F', nose='small', lips='#B3202E', ear='#1E9A8E'),
    cut=dict(hw=118, hh=132, skin='#F2A7A0', hair='choppy', hc='#8B2A4A', coat='#F0EAD8', shirt='#F0EAD8', nose='small', lips='#C22F48'),
    old=dict(hw=100, hh=140, skin='#9CC3A4', hair='cap', hc='#8A5A33', coat='#B5652B', shirt='#F3E3B8', nose='hook', specs=1),
    teen=dict(hw=112, hh=122, skin='#8E6AA8', hair='curls', hc='#251038', coat='#F29A2E', shirt='#FFFFFF', nose='small'),
    aunt=dict(hw=130, hh=126, skin='#7FB3C8', hair='bob', hc='#46304F', coat='#3A2E52', shirt='#3A2E52', nose='round', lips='#8A2450', ear='#F2C230'),
    barber=dict(hw=96, hh=146, skin='#D9A441', hair='bun', hc='#5A2A1A', coat='#F6F2E4', shirt='#2F8F83', nose='hook'),
    red=dict(hw=124, hh=140, skin='#D8D06A', hair='curls', hc='#C4452D', coat='#7FB3C8', shirt=CREAM, nose='round'),
    tall=dict(hw=92, hh=160, skin='#6FA8A0', hair='bun', hc='#F29A2E', coat='#C9415A', shirt=CREAM, nose='hook', ear='#FFFDF2', lips='#8A2450'),
    dad=dict(hw=140, hh=124, skin='#F2C08E', hair='cap', hc='#2F8F83', coat='#8E3B5C', shirt='#F6C4BE', nose='small', tache='#E9E4F2'),
    pal=dict(hw=110, hh=138, skin='#B5553F', hair='bob', hc='#F6F2E4', coat='#3F8F5A', shirt='#F6D66B', nose='hook', specs=1),
    gran=dict(hw=116, hh=118, skin='#F3B6A2', hair='curls', hc='#E9E4F2', coat='#7C9A5B', shirt='#F6D66B', nose='round', specs=1, lips='#C22F48'))


def person(p, t, x, y, s, c, look=(0, 0), mood=0., open_=0., tilt=0., lid=.18, arms=None, body=True, wide=0., lily=True, seed=0, trip=0, beard=0., still=False):
    """Head and chest; (x, y) is the middle of the head. arms(p) draws in this person's own measure, after the chest."""
    hw, hh, sk = c['hw'], c['hh'], c['skin']; him = c.get('suit'); blink = t; t = 1.3 if still else t
    with p.at(x, y, 0, s):
        if body:
            sh = 205 + (hw - 104) * .8; yb = 9 * sin(t * 2.0 + seed); hair_back = c['hair'] in ('bob', 'choppy', 'hive')
            shape(p, [(-sh, hh + 190 + yb), (-sh + 34, hh + 108 + yb), (-74, hh + 52 + yb), (74, hh + 52 + yb), (sh - 34, hh + 108 + yb), (sh, hh + 190 + yb), (sh + 16, hh + 620), (sh + 10, hh + 1100), (-sh - 10, hh + 1100), (-sh - 16, hh + 620)], c['coat'])
            if c['shirt'] != c['coat']: p.poly([(-62, hh + 50), (0, hh + 300), (62, hh + 50)]).both(c['shirt'], INK, 8)
            if him:
                p.soft([(-10, hh + 74), (16, hh + 74), (26, hh + 200), (2, hh + 262), (-22, hh + 196)]).both(c['tie'], INK, 7)
                for sx in (-1, 1): p.poly([(sx * 66, hh + 52), (sx * 128, hh + 150), (sx * 92, hh + 176), (sx * 8, hh + 330)]).both(c['lapel'], INK, 8)
                if lily:
                    with p.at(132, hh + 212, 12 + 4 * sin(t * 1.7)):
                        limb(p, [(0, 70), (4, 0)], 9, '#5FA35A', 5); [shape(p, [(0, 0), (22 * cos(a) - 14 * sin(a), 22 * sin(a) + 14 * cos(a)), (74 * cos(a), 74 * sin(a)), (22 * cos(a) + 14 * sin(a), 22 * sin(a) - 14 * cos(a))], '#FFFDF2', 6) for a in (-2.7, -2.1, -1.57, -1.0, -.4)]; p.oval(0, -14, 9, 14).fill('#F6B63C')
        with p.at(0, hh * .7, tilt):
            p.c.translate(0, -hh * .7)
            if body: limb(p, [(0, hh * .72), (0, hh + 74)], 84, sk)
            hair(p, c['hair'], hw, hh, c['hc'], t, True)
            if c['hair'] not in ('bald', 'bob', 'hive', 'choppy'): [oval(p, sx * (hw + 6), 14, 22, 36, sk) for sx in (-1, 1)]
            shape(p, [(-hw, -hh * .25), (-hw * .78, -hh * .88), (0, -hh * 1.06), (hw * .78, -hh * .88), (hw, -hh * .25), (hw * .92, hh * .38), (hw * .52, hh * .92), (0, hh * 1.04), (-hw * .52, hh * .92), (-hw * .92, hh * .38)], sk)
            if c.get('collar'): box(p, -40, hh + 40, 80, 40, '#FFFDF2', 8, 6)
            if beard > 0: shape(p, [(-hw * .95, hh * .15), (-hw * .55, hh * .46), (0, hh * .40), (hw * .55, hh * .46), (hw * .95, hh * .15), (hw * .84, hh * (.7 + .3 * beard)), (hw * .3, hh * (1.0 + .55 * beard)), (0, hh * (1.04 + .7 * beard)), (-hw * .3, hh * (1.0 + .55 * beard)), (-hw * .84, hh * (.7 + .3 * beard))], c['hc'], 8)
            elif trip:
                r = k.rnd(4); [p.oval(q * hw * .74, hh * (.52 + .40 * v * (1 - .5 * q * q)), 3.4, 3.4).fill('#7C5A66', .75) for q, v in zip(r.uniform(-1, 1, 46), r.rand(46)) if abs(q) > .32 or v > .62]
                for sx in (-1, 1): p.soft([(sx * 74, 42), (sx * 48, 56), (sx * 20, 44)], False).line('#C77F6A', 8)
            bl = 1. if not still and (blink + 1.9 + seed * 1.37) % 3.7 < .12 else lid
            er = (41 + 10 * wide) if him else 33; [eye(p, sx * (48 if him else hw * .42), -4, er, look, bl, trip, t, .5, sk) for sx in (-1, 1)]
            if c.get('specs'): [p.oval(sx * hw * .42, -4, 47, 47).line(INK, 9) for sx in (-1, 1)]
            by = -62 - 16 * wide
            for sx in (-1, 1): p.soft([(sx * 84, by + 6 - 10 * mood), (sx * 52, by - 8 - 4 * mood), (sx * 22, by + 2 + (14 * mood if mood < 0 else 0))], False).line(c['hc'] if c['hair'] != 'curls' or c['hc'] < '#8' else '#A79CB8', 13)
            n = c['nose']; ny = 44
            if n == 'long': p.soft([(6, 10), (22, 62), (4, 78), (-14, 70)], False).line(INK, 8)
            elif n == 'round': oval(p, 0, ny, 30, 25, sk, 8)
            elif n == 'hook': p.soft([(-6, 4), (30, 40), (2, 62)], False).line(INK, 8)
            else: p.soft([(-10, 48), (0, 56), (10, 48)], False).line(INK, 8)
            if c.get('tache'): shape(p, [(0, 72), (44, 64), (92, 96), (40, 104), (0, 92), (-40, 104), (-92, 96), (-44, 64)], c['tache'], 7)
            if c.get('lips') and open_ < .08: p.soft([(-30, hh * .66), (0, hh * .60), (30, hh * .66), (0, hh * .76)]).both(c['lips'], INK, 6)
            else: mouth(p, 0, hh * (.74 if c.get('tache') else .66), 36, open_, mood)
            if c.get('ear'): [oval(p, sx * (hw + 14), hh * .42 + 4 * sin(t * 3 + sx), 17, 17, c['ear'], 7) for sx in (-1, 1)]
            hair(p, c['hair'], hw, hh, c['hc'], t, False)
            if c.get('hat'): hat(p, c['hat'], hw, hh, t, still)
        if arms: arms(p, t)


def hat(p, kind, hw, hh, t, still=False):
    """The duo's hats: a red cone that flops, white fur, a pompom; a tall blue cone, a light band, a pompom on the tip."""
    w = 0 if still else 9 * sin(t * 2.3); y = -hh * .60; f = hw + 16
    if kind == 'santa':
        shape(p, [(-f + 6, y), (-hw * .8, y - 120), (-hw * .1, y - 214), (hw * .75, y - 196 + w), (hw * 1.45, y - 70 + w), (hw * 1.62, y + 26 + w), (hw * 1.38, y + 30 + w), (hw * 1.06, y - 58), (f - 6, y)], '#DE342C'); oval(p, hw * 1.52, y + 54 + w, 37, 37, '#FFFDF2')
        shape(p, [(-f, y - 28), (0, y - 44), (f, y - 28), (f + 8, y + 22), (0, y + 10), (-f - 8, y + 22)], '#FFFDF2')
    else:
        shape(p, [(-f + 8, y), (-hw * .55, y - 140), (w * .6, y - 292), (hw * .16 + w * .6, y - 292), (hw * .62, y - 140), (f - 8, y)], '#2C96EE'); oval(p, hw * .08 + w * .7, y - 306, 32, 32, '#FFFDF2')
        shape(p, [(-f, y - 26), (0, y - 42), (f, y - 26), (f + 4, y + 20), (0, y + 8), (-f - 4, y + 20)], '#96D6FF')


# ---- things ----------------------------------------------------------------------------------------------------------
def cup(p, t, x, y, s=1., turn=0., steam=True):
    """Grandma's cup: roses, a gold line, a chip."""
    with p.at(x, y, turn, s):
        if steam:
            for i in (-1, 0, 1): p.soft([(i * 34 + 12 * sin(t * 2 + j * 1.1 + i), -64 - 26 * j) for j in range(5)], False).line(CREAM, 13, .8)
        p.oval(98, 8, 40, 34).line(INK, 40); p.oval(98, 8, 40, 34).line(CREAM, 20)
        shape(p, [(-96, -52), (96, -52), (84, 20), (48, 66), (-48, 66), (-84, 20)], CREAM); oval(p, 0, -52, 96, 22, '#B4552A', 8)
        p.soft([(-90, -22), (0, 0), (90, -22)], False).line('#E0A92E', 8)
        for a, b, r in ((-44, 28, 17), (4, 38, 19), (48, 24, 15)): p.oval(a, b, r, r).both('#D9432F', INK, 4); p.oval(a, b, r * .45, r * .45).line(INK, 3); p.oval(a + r + 6, b + 8, 9, 5, 30).fill('#5FA35A')


def bubble(p, t, text, x, y, size=84, tail=(0, 200), pop=1., wide=700, c=CREAM, ink=INK, font=WORDS):
    if pop <= 0: return
    rows = k.wrap(text, font, size, wide); w = max(k.width(r, font, size) for r in rows) / 2 + 58; h = len(rows) * size * .53 + 44
    with p.at(x, y, 1.6 * sin(t * 2.3), back(pop)):
        n = 22; P = [(cos(a) * abs(cos(a)) ** -.42 * w if abs(cos(a)) > 1e-3 else 0, math.copysign(abs(sin(a)) ** .58, sin(a)) * h) for a in (2 * pi * i / n for i in range(n))]; P = [(a + 5 * sin(t * 5 + i), b + 5 * cos(t * 4.4 + i * 2)) for i, (a, b) in enumerate(P)]
        tx, ty = tail; L = math.hypot(tx, ty) or 1; nx, ny = -ty / L * 34, tx / L * 34; T = [(nx, ny), (tx, ty), (-nx, -ny)]
        p.poly(T).line(INK, 18); p.soft(P).both(c, INK, 18); p.poly(T).fill(c); p.soft(P).fill(c)
        for i, r in enumerate(rows): p.text(r, 0, (i - (len(rows) - 1) / 2) * size * 1.04 + size * .35, size, font, ink)


def title(p, s, x, y, size, c=CREAM, font=FAT, o=22, a=1.): p.letters(s, x, y, size, font); p.line(INK, o, a); p.text(s, x, y, size, font, c, a=a)


def note(p, x, y, s, c=CREAM, turn=0.):
    with p.at(x, y, turn, s):
        for w_, col in ((26, INK), (12, c)): p.poly([(22, 0), (22, -96), (92, -116), (92, -20)], False).line(col, w_)
        for x_, y_ in ((0, 4), (70, -16)): p.oval(x_, y_, 29, 21, -18).both(c, INK, 8)


def pot(p, t, x, y, s, c, tag, turn=0., tagc=CREAM):
    """A teapot with what it is written on it."""
    with p.at(x, y, turn, s):
        limb(p, [(-150, 30), (-230, -10), (-262, -104)], 44, c); p.oval(176, -8, 76, 84).line(INK, 52); p.oval(176, -8, 76, 84).line(c, 32)
        shape(p, [(-160, -60), (-90, -138), (90, -138), (160, -60), (166, 60), (104, 140), (-104, 140), (-166, 60)], c); shape(p, [(-96, -132), (0, -186), (96, -132), (0, -118)], c); oval(p, 0, -196, 24, 24, tagc)
        rows = tag.split(); z = 74 if len(rows) > 1 else 92; w = max(k.width(q, WORDS, z) for q in rows) + 44; h = 84 * len(rows) + 24; box(p, -w / 2, 8 - h / 2, w, h, tagc, 16, 8)
        for i, q in enumerate(rows): p.text(q, 0, 8 + (i - (len(rows) - 1) / 2) * 82 + z * .35, z, WORDS, INK)


def grey(img, q=1.):
    """The real world: most of the colour gone, a little warm; what is loud (their hats, the tag on the pot) keeps it."""
    q = q * (1 - .85 * np.clip((img.max(2) - img.min(2) - .47) / .12, 0, 1))[..., None]
    g = img @ np.array([.114, .587, .299], 'f4'); g = g[..., None] * np.array([.90, .97, 1.0], 'f4'); return img * (1 - .72 * q) + g * (.72 * q)


def drip(img, t, q):
    """The picture runs down like wet paint."""
    if q <= 0: return img
    x = np.arange(W, dtype='f4'); f = 420 * q * q * (.55 + .45 * np.sin(x / 61 + 1.7) * np.sin(x / 23)) ; y, xx = np.mgrid[0:H, 0:W].astype('f4'); lo = np.clip(y / H, 0, 1)
    return cv2.remap(img, xx + 46 * q * np.sin(y / 120 + t * 3), y - f[None] * lo - 40 * q * np.sin(xx / 150 + t * 2), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
