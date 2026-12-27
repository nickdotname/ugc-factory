"""The ink of `headvoice` (psychedelic.station, "voice in our heads"): the duo, grandma, the priest, the flowers. Drawn with studio/tale/kit.py.
The drawing (thick ink, the two hats, the suits) is the one Dylan kept from The Wrong Tea; what is new is that they act: `player` turns its head,
lifts and knits its brows, squints, sweats, and its mouth takes the shape of the letter being said; every form has a lit side and a shadow side."""
import math, cairocffi as cairo, numpy as np
from tale import kit as k
from tale.kit import Pen, W, H, clamp, ease, lerp, ramp, back

INK, CREAM = '#2A1230', '#FFF1D0'
FAT, WORDS, SMALL = 'BagelFatOne-Regular.ttf', 'TitanOne-Regular.ttf', 'Poppins-Bold.ttf'
sin, cos, pi = math.sin, math.cos, math.pi
dark = lambda c, q=.34, to='#2B0F45': k.mix(c, to, q)
lite = lambda c, q=.3: k.mix(c, '#FFF3C8', q)


def shape(p, pts, c, o=9, soft=True): (p.soft if soft else p.poly)(pts); p.both(c, INK, o)
def oval(p, x, y, rx, ry, c, o=9, r=0): p.oval(x, y, rx, ry, r); p.both(c, INK, o)
def box(p, x, y, w, h, c, r=0, o=9): p.box(x, y, w, h, r); p.both(c, INK, o)
def limb(p, pts, w, c, o=9):
    for wide, col in ((w + 2 * o, INK), (w, c)): (p.soft(pts, False) if len(pts) > 2 else p.poly(pts, False)); p.line(col, wide)


def glow(p, x, y, r, c, a=1., ry=None):
    """A soft round of colour."""
    g = cairo.RadialGradient(0, 0, 0, 0, 0, 1); q = k.rgb(c)[:3]
    for z, v in ((0, 1), (.45, .55), (1, 0)): g.add_color_stop_rgba(z, *q, a * v)
    with p.at(x, y, 0, r, ry or r): p.c.set_source(g); p.c.rectangle(-1, -1, 2, 2); p.c.fill()


def solid(p, pts, c, o=9, dx=-26, dy=-10, q=.34, hi=0., soft=True):
    """A shape with a lit side: its shadow is the shape itself, moved out of its own light."""
    f = p.soft if soft else p.poly; f(pts).fill(dark(c, q))
    with p:
        f(pts).clip(); f([(x + dx, y + dy) for x, y in pts]).fill(c)
        if hi: f([(x + dx * 3.2, y + dy * 3.2) for x, y in pts]).fill(lite(c, hi))
    if o: f(pts).line(INK, o)


def ball(p, x, y, r, c, o=9, ry=None):
    ry = ry or r; p.oval(x, y, r, ry).fill(dark(c, .26))
    with p: p.oval(x, y, r, ry).clip(); p.oval(x - r * .2, y - r * .22, r, ry).fill(c)
    p.oval(x, y, r, ry).line(INK, o)


# ---- faces -----------------------------------------------------------------------------------------------------------
def eye(p, x, y, r, look, lid, low, pupil, rings, t, skin, sx=1., tone=('#0E7C86', '#F6B63C'), o=7):
    """lid, low: how far the upper and the lower lid have come (0..1). rings 0..1: how far the pattern has got in."""
    rx = r * sx; ry = r * 1.1
    if lid + low > .95: p.soft([(x - rx, y + 2), (x, y + r * .34), (x + rx, y + 2)], False).line(INK, 9); return
    p.oval(x, y, rx, ry).fill('#FFFDF2')
    with p:
        p.oval(x, y, rx, ry).clip(); glow(p, x + r * .2, y - r * 1.25, r * 1.5, '#8C6A9A', .55, r * .9); px, py = x + look[0] * rx * .42, y + look[1] * r * .42; q = r * (.40 + .24 * pupil)
        iris = r * .66 if rings > 0 else 0
        if iris:
            p.oval(px, py, iris * sx, iris).fill(tone[0]); n = 4
            for i in range(n): v = ((n - i) - (t * .8) % 1) / n; p.oval(px, py, iris * v * sx, iris * v).fill(tone[(i + int(t * .8)) % 2], rings)
            p.oval(px, py, iris * sx, iris).line(INK, 5); q = r * (.20 + .16 * pupil)
        p.oval(px, py, q * sx, q).fill(INK); p.oval(px + r * .22, py - r * .26, r * .15, r * .15).fill('#FFFFFF'); p.oval(px - r * .2, py + r * .24, r * .07, r * .07).fill('#FFFFFF', .8)
        if lid > 0: yy = y - ry * 1.05 + ry * 2.1 * lid; p.box(x - r * 1.3, y - ry * 1.4, r * 2.6, yy - y + ry * 1.4).fill(dark(skin, .16)); p.soft([(x - r * 1.2, yy + 3), (x, yy - 3), (x + r * 1.2, yy + 3)], False).line(INK, 8)
        if low > 0: yy = y + ry * 1.05 - ry * 2.1 * low; p.box(x - r * 1.3, yy, r * 2.6, r * 3).fill(skin); p.soft([(x - r * 1.2, yy + 5), (x, yy - 4), (x + r * 1.2, yy + 5)], False).line(INK, 6)
    p.oval(x, y, rx, ry).line(INK, o)


def mouth(p, x, y, w, open_, wide, mood, side=0., o=8, teeth=1):
    """open 0..1, wide .4 (an o) .. 1.2 (an ee), mood -1..1, side: said out of the corner."""
    w = w * wide; c = 15 * mood * w / 60; L, R = y - c - 10 * side, y - c + 10 * side
    if open_ < .07: p.soft([(x - w, L), (x - w * .3, y + c * .7), (x + w * .35, y + c * .7), (x + w, R)], False).line(INK, o); [p.poly([(x + s * w, q - 5), (x + s * (w + 5), q + 5)], False).line(INK, 6) for s, q in ((-1, L), (1, R))]; return
    h = w * (.22 + .85 * open_) if wide > .7 else w * (.5 + .8 * open_); q = [(x - w, L), (x, y - h * .34), (x + w, R), (x + w * .66, y + h * .70), (x, y + h * .95), (x - w * .66, y + h * .70)]
    p.soft(q).fill('#5E1230')
    with p:
        p.soft(q).clip(); p.oval(x, y + h * 1.0, w * .66, h * .55).fill('#F2647A')
        if teeth and wide > .6: p.box(x - w, y - h * .9, 2 * w, h * .72).fill('#FFFDF2')
    p.soft(q).line(INK, o); p.soft([(x - w * .4, y + h + 13), (x, y + h + 17), (x + w * .4, y + h + 13)], False).line(INK, 4, .35)


def tears(p, x, y, s):
    if s > 0: p.soft([(x, y - 26 * s), (x + 12 * s, y), (x, y + 13 * s), (x - 12 * s, y)]).both('#CFF1FF', INK, 5)


RED = dict(who='red', hw=106, hh=150, skin='#FFC98F', hc='#7A3B22', coat='#453A5E', lapel='#5B4D78', shirt=CREAM, tie='#DE342C', nose='long', hat='santa')
BLUE = dict(who='blue', hw=122, hh=132, skin='#EFAF86', hc='#C9822E', coat='#3C4668', lapel='#505D86', shirt=CREAM, tie='#2C96EE', nose='round', hat='elf')
PRIEST = dict(who='priest', hw=112, hh=140, skin='#D9A98C', hc='#CFC8DA', coat='#2B2540', shirt='#2B2540', nose='hook', collar=1)
GRAN = dict(who='gran', hw=116, hh=122, skin='#F6BFA6', hc='#F1ECF8', coat='#7A5BA6', shirt='#7A5BA6', nose='round', specs=1, lips='#C9304F')

REST = dict(turn=0., tilt=0., dx=0., dy=0., lx=0., ly=0., lid=.12, low=0., brow=0., knit=0., mood=0., pupil=.5, sweat=0., cup=0., plead=0., side=0., cheek=.35, puff=0., gape=0.)


def curls(p, hw, hh, c, front, sway=0.):
    """Grandma's: a cloud behind, small ones over the forehead."""
    if not front: Q = [(a, 1.12, .92, 50) for a in np.linspace(pi * .93, pi * 2.07, 11)] + [(a, .80, 1.12, 48) for a in np.linspace(pi * 1.15, pi * 1.85, 5)]
    else: Q = [(a, .86, .80, 34) for a in np.linspace(pi * 1.06, pi * 1.94, 7)]
    for a, u, v, r in Q: x, y = cos(a) * hw * u + sway, -hh * .22 + sin(a) * hh * v; ball(p, x, y, r, c, 7); p.oval(x + r * .08, y + r * .05, r * .5, r * .5, 0, 160, 400).line(k.mix(c, INK, .35), 4)


def hat(p, kind, hw, t, y, fx, sw=1.):
    if kind == 'none':                                                                      # somebody took it: hair that has been under a hat
        for a, n in ((-.66, 26), (-.36, 40), (-.02, 34), (.62, 30), (.30, 66)): q = hw * a + fx; b = (30 if a > .2 else -26) + 6 * sin(t * 2.3 + a * 5); solid(p, [(q - 40, y + 4), (q - 24 + b * .5, y - 14 - n * .7), (q + b, y - 22 - n), (q + 22 + b * .4, y - 14 - n * .5), (q + 40, y + 4)], '#C9822E', 8, -6, -6, .3)
        return
    w = sw * 9 * sin(t * 2.3); f = hw + 16; X = lambda q: [(x + fx, v) for x, v in q]
    if kind == 'santa':
        solid(p, X([(-f + 6, y), (-hw * .8, y - 120), (-hw * .1, y - 214), (hw * .75, y - 196 + w), (hw * 1.45, y - 70 + w), (hw * 1.62, y + 26 + w), (hw * 1.38, y + 30 + w), (hw * 1.06, y - 58), (f - 6, y)]), '#E2372E', 9, -22, -14, .36, .10)
        p.soft(X([(hw * .55, y - 150 + w), (hw * .86, y - 104 + w), (hw * 1.04, y - 62)]), False).line(INK, 6, .55); ball(p, hw * 1.52 + fx, y + 54 + w, 37, '#FFFDF2')
        solid(p, X([(-f, y - 28), (0, y - 44), (f, y - 28), (f + 8, y + 22), (0, y + 10), (-f - 8, y + 22)]), '#FFFDF2', 9, -10, -14, .22)
    else:
        solid(p, X([(-f + 8, y), (-hw * .55, y - 140), (w * .6, y - 292), (hw * .16 + w * .6, y - 292), (hw * .62, y - 140), (f - 8, y)]), '#2F98F0', 9, -24, -8, .36, .12); ball(p, hw * .08 + w * .7 + fx, y - 306, 32, '#FFFDF2')
        solid(p, X([(-f, y - 26), (0, y - 42), (f, y - 26), (f + 4, y + 20), (0, y + 8), (-f - 4, y + 20)]), '#9ADBFF', 9, -10, -14, .26)


def hand(p, x, y, s, rot, flip, skin, spread=1., curl=0.):
    """The back of a hand, four fingers and a thumb, wrist at (x, y)."""
    with p.at(x, y, rot, s * flip, s):
        F = [((-52, -96), -20 * spread, 92), ((-18, -110), -6 * spread, 112), ((18, -108), 7 * spread, 104), ((50, -92), 21 * spread, 80)]; T = [(-46, -30), (-86, -66), (-100, -112 + 30 * curl)]
        L = []
        for (bx, by), a, n in F: a = math.radians(a); n *= 1 - .5 * curl; L.append([(bx, by + 40), (bx + n * .5 * sin(a), by - n * .5 * cos(a)), (bx + n * sin(a) * (1 - curl), by - n * cos(a))])
        P = [(-46, 14), (-66, -50), (-62, -112), (0, -126), (62, -106), (62, -44), (44, 14)]
        for w_, col in ((18, INK), (0, skin)):
            for f in L + [T]: p.soft(f, False).line(col, 38 + w_)
            p.soft(P)
            if w_: p.line(col, w_, keep=True)
            p.fill(col)
        [p.soft([(bx - 9, by + 6), (bx, by), (bx + 9, by + 6)], False).line(INK, 5, .5) for (bx, by), _a, _n in F]


def sleeve(p, a, m, b, w, coat, skin, s, rot, flip, **h):
    hand(p, b[0], b[1], s, rot, flip, skin, **h); limb(p, [a, m, b], w, coat); q = math.radians(rot); limb(p, [(b[0] - cos(q) * w * .46, b[1] - sin(q) * w * .46), (b[0] + cos(q) * w * .46, b[1] + sin(q) * w * .46)], 20, CREAM, 7)


def player(p, t, x, y, s, c, a, say=(0., 1.), rings=0., seed=0, body=True, blink=True, hatsway=1.):
    """One of them. a: REST with changes. say: (how open, how wide) the mouth is."""
    a = dict(REST, **a); hw, hh, sk = c['hw'], c['hh'], c['skin']; T = clamp(a['turn'], -1, 1); g = c['who'] == 'gran'; fx = T * hw * (.40 if g else .30); br = 5 * sin(t * 1.9 + seed)
    with p.at(x + a['dx'], y + a['dy'], 0, s):
        if body:
            sh = 205 + (hw - 104) * .8; yb = br - 10 * a['puff']; Y = lambda q: hh + q + yb
            solid(p, [(-sh, Y(190)), (-sh + 34, Y(108)), (-74, Y(52)), (74, Y(52)), (sh - 34, Y(108)), (sh, Y(190)), (sh + 16, hh + 620), (sh + 10, hh + 1100), (-sh - 10, hh + 1100), (-sh - 16, hh + 620)], c['coat'], 9, -46, -6, .40, .07)
            if c['shirt'] != c['coat']:
                p.poly([(-62, hh + 50), (0, hh + 300), (62, hh + 50)]).both(c['shirt'], INK, 8); solid(p, [(-10, hh + 74), (16, hh + 74), (26, hh + 200), (2, hh + 262), (-22, hh + 196)], c['tie'], 7, -8, -4)
                for sx in (-1, 1): solid(p, [(sx * 66, hh + 52), (sx * 128, hh + 150), (sx * 92, hh + 176), (sx * 8, hh + 330)], c['lapel'], 8, -8, -8, .3, 0, False)
                for sx in (-1, 1): p.soft([(sx * (sh - 40), hh + 250), (sx * (sh - 62), hh + 400), (sx * (sh - 50), hh + 620)], False).line(INK, 6, .55)
                [oval(p, 4, hh + 380 + 110 * i, 11, 11, dark(c['coat'], .5), 5) for i in range(2)]; solid(p, [(96, hh + 236), (164, hh + 226), (168, hh + 262), (100, hh + 270)], CREAM, 6, -4, -8, .2, 0, False)
        with p.at(0, hh * .7, a['tilt']):
            p.c.translate(0, -hh * .7)
            if body: limb(p, [(0, hh * .72), (0, hh + 74)], 84, dark(sk, .30))
            if c.get('collar'): box(p, -40, hh + 40, 80, 40, '#FFFDF2', 8, 6)
            if g: curls(p, hw, hh, c['hc'], False, -fx * .35)
            for sx in (-1, 1):                                                             # the ear it turns away from comes round
                ex = sx * (hw + 6) - fx * .55
                if not g: ball(p, ex, 14, 22 * clamp(1 - sx * T * .5, .4, 1.3), sk, 8, 36); p.soft([(ex - 6, 2), (ex + 4 * sx, 14), (ex - 4, 28)], False).line(INK, 4, .5)
            F = [(-hw, -hh * .25), (-hw * .78, -hh * .88), (0, -hh * 1.06), (hw * .78, -hh * .88), (hw, -hh * .25), (hw * .92, hh * .38), (hw * .52 + fx * .3, hh * .92), (fx * .5, hh * 1.04), (-hw * .52 + fx * .3, hh * .92), (-hw * .92, hh * .38)]
            if c['who'] == 'priest': [ball(p, sx * (hw + 2) - fx * .3, -hh * .18, 26, c['hc'], 7, 48) for sx in (-1, 1)]
            solid(p, F, sk, 0, -hw * .17, -6, .30, .16)
            with p:
                p.soft(F).clip(); ck = a['cheek']; [glow(p, sx * hw * .58 + fx, hh * .36, hw * .42, '#F2566A', .55 * ck, hw * .30) for sx in (-1, 1)]
                if c.get('hat'): p.box(-hw * 1.2, -hh * 1.2, hw * 2.4, hh * .72 + hh * .12).fill('#7A2C5E', .38)
                if c['who'] in ('red', 'blue'): r = k.rnd(4); [p.oval(q * hw * .74 + fx * .8, hh * (.52 + .40 * v * (1 - .5 * q * q)), 3, 3).fill('#6B3F4F', .5) for q, v in zip(r.uniform(-1, 1, 40), r.rand(40)) if abs(q) > .4 or v > .66]
            p.soft(F).line(INK, 9); him = c['who'] in ('red', 'blue'); bl = 1. if blink and not a['gape'] and (t + 1.9 + seed * 1.37) % 3.9 < .12 else a['lid']; er = {1: 43, 0: 33}[him] + 5 * max(0, a['brow']) * him; gap = 50 if him else hw * .42
            for sx in (-1, 1):
                q = 1 - .24 * T * sx; X = sx * gap * (1 - .12 * abs(T)) + fx; eye(p, X, -4, er, (a['lx'], a['ly']), max(bl, a.get('wink', 0) * (sx > 0)), a['low'], a['pupil'], rings if him else 0, t + sx * .1, sk, q)
                by = -er - 22 - 22 * a['brow'] - (7 * sx * a['side']); inner = 20 * a['knit']; hx = c['hc'] if not g else '#B9AFC6'
                p.soft([(X + sx * 36 * q, by + 9 - 6 * a['knit']), (X + sx * 4, by - 6), (X - sx * 30 * q, by + 4 + inner)], False).line(INK, 21); p.soft([(X + sx * 36 * q, by + 9 - 6 * a['knit']), (X + sx * 4, by - 6), (X - sx * 30 * q, by + 4 + inner)], False).line(hx, 11)
                if a['low'] > .1 or c['who'] in ('gran', 'priest'): p.soft([(X - 24, er + 14), (X, er + 20), (X + 24, er + 14)], False).line(INK, 5, .4)
            if g:
                for sx in (-1, 1): X = sx * gap * (1 - .12 * abs(T)) + fx; p.oval(X, -2, 47 * (1 - .2 * T * sx), 45).line(INK, 15); p.oval(X, -2, 47 * (1 - .2 * T * sx), 45).line('#E8B23A', 7); p.poly([(X + sx * 47, -4), (sx * (hw - 2), -14)], False).line(INK, 7)
                p.soft([(-7 + fx, -6), (fx, -12), (7 + fx, -6)], False).line(INK, 8)
            n = fx * 1.55
            if c['nose'] == 'long': fl = -1 if T < -.15 else 1; p.soft([(n + 6 * fl, 6), (n + 24 * fl, 62), (n + 4 * fl, 80), (n - 14 * fl, 70)]).fill(dark(sk, .22), .8); p.soft([(n + 6 * fl, 6), (n + 24 * fl, 62), (n + 4 * fl, 80), (n - 14 * fl, 70)], False).line(INK, 8)
            elif c['nose'] == 'round': ball(p, n, 46, 30 if him else 23, k.mix(sk, '#F2647A', .28), 8, 25 if him else 20)
            else: p.soft([(n - 6, 4), (n + 30, 40), (n + 2, 62)], False).line(INK, 8)
            o, w = say; my = hh * .66; mx = fx * 1.2 + 22 * a['side']
            if c.get('lips') and o < .07: q = 12 * a['mood']; w = 33; p.soft([(mx - w, my - q), (mx - 11, my - 9 + q * .2), (mx, my - 5 + q * .3), (mx + 11, my - 9 + q * .2), (mx + w, my - q), (mx, my + 13 + q * .6)]).both(c['lips'], INK, 6); p.soft([(mx - w, my - q), (mx, my + q * .55 + 2), (mx + w, my - q)], False).line(INK, 5)
            else: mouth(p, mx, my, 38 * (1 + .25 * a['gape']), o, w, a['mood'], a['side'])
            if g: p.soft([(mx - 46, my - 20), (mx - 50, my - 4)], False).line(INK, 5, .4); p.soft([(mx + 46, my - 20), (mx + 50, my - 4)], False).line(INK, 5, .4); curls(p, hw, hh, c['hc'], True, fx * .35); [ball(p, sx * (hw + 10) - fx * .5, hh * .42, 13, '#FFF6DF', 6) for sx in (-1, 1)]
            if c.get('hat'):
                solid(p, [(-hw - 10, hh * .02), (-hw - 6, -hh * .6), (0, -hh * .95), (hw + 6, -hh * .6), (hw + 10, hh * .02), (hw * .80 + fx * .4, -hh * .36), (hw * .3 + fx * .5, -hh * .47), (-hw * .2 + fx * .5, -hh * .39), (-hw * .72 + fx * .4, -hh * .44)], c['hc'], 8, -14, -8, .3); hat(p, c['hat'], hw, t, -hh * .60, fx * .28, hatsway)
            for i, (sx, ph) in enumerate(((-1, 0.), (1, .45))):
                z = (t * .42 + ph) % 1; tears(p, sx * hw * .86 + fx * .4, lerp(-hh * .22, hh * .62, z * z), a['sweat'] * clamp(z * 8) * clamp((1 - z) * 5))
        u = back(a['cup']) if a['cup'] > .01 else 0                                             # a hand beside the mouth: this is only for him
        if u: sx = -1 if c['who'] == 'red' else 1; b = (sx * 212, lerp(hh + 560, hh * 1.42, u)); sleeve(p, (sx * 190, hh + 640), (sx * 290, hh + 350), b, 104, c['coat'], sk, .92, -sx * 14, sx, spread=.45)
        u = back(a['plead']) if a['plead'] > .01 else 0
        if u:
            for sx in (-1, 1): b = (sx * 215, lerp(hh + 700, hh * 1.75, u)); sleeve(p, (sx * 160, hh + 700), (sx * 280, hh + 460), b, 108, c['coat'], sk, 1.0, sx * (26 + 5 * sin(t * 5)), sx, spread=1.25)


# ---- things ----------------------------------------------------------------------------------------------------------
def lily(p, x, y, a, s, b=1., open_=1., c='#FFFDF2', heart='#F6B63C', mid='#F7B7C9', stem=170):
    """b: its breath (1 = at rest); open_: how wide the petals stand."""
    with p.at(x, y, a, s * b):
        limb(p, [(0, stem), (6, stem / 2), (0, 0)], 13, '#4F8F56', 7); shape(p, [(4, 130), (58, 80), (84, 30), (46, 62)], '#5FA35A', 6)
        for back_, A in ((1, (-2.62, -.52, -1.57)), (0, (-2.12, -1.02, 1.3))):
            for th in A:
                th = -pi / 2 + (th + pi / 2) * open_; n = 128 if back_ else 118; R = lambda u, v: (u * cos(th) - v * sin(th), u * sin(th) + v * cos(th))
                if th > 0: n = 52
                q = [R(0, 0), R(n * .42, 34), R(n * .82, 18), R(n, 0), R(n * .82, -18), R(n * .42, -34)]; solid(p, q, c, 7, -7, -7, .24)
                p.poly([R(12, 0), R(n * .7, 0)], False).line(mid, 7, .85)
        for d in (-.5, -.1, .34): e = (46 * sin(d), -46 * cos(d)); p.poly([(0, 0), e], False).line('#8FB04A', 5); p.oval(*e, 9, 6, 30).both(heart, INK, 4)


def rose(p, x, y, r, c, b=1.):
    with p.at(x, y, 0, b):
        for i in range(5): a = i * 2 * pi / 5 + .4; ball(p, r * .55 * cos(a), r * .55 * sin(a), r * .62, c, 6)
        ball(p, 0, 0, r * .62, lite(c, .18), 6); p.soft([(r * u * cos(a), r * u * sin(a)) for u, a in ((.06, 0), (.16, 1.6), (.24, 3.2), (.31, 4.8), (.38, 6.4), (.42, 7.6))], False).line(INK, 5)


def mic(p, x, y, t, s=1.):
    with p.at(x, y, 0, s):
        limb(p, [(0, 1000), (0, 60)], 18, '#8D86A6', 7); p.poly([(-4, 1000), (-4, 60)], False).line('#D8D3EA', 4); limb(p, [(0, 70), (0, 40)], 34, '#3B3350', 7)
        solid(p, [(-30, 40), (-24, -30), (24, -30), (30, 40)], '#3B3350', 8, -8, 0); ball(p, 0, -66, 50, '#A9A3C2', 9, 56)
        with p: p.oval(0, -66, 46, 52).clip(); [p.poly([(-60, -120 + 17 * i), (60, -108 + 17 * i)], False).line(INK, 3.5, .55) for i in range(8)]; [p.poly([(-54 + 17 * i, -130), (-60 + 17 * i, 0)], False).line(INK, 3.5, .55) for i in range(8)]
        p.box(-52, -72, 104, 14, 6).both('#E8B23A', INK, 5)


def title(p, s, x, y, size, c=CREAM, font=FAT, o=22, a=1., track=0.): p.letters(s, x, y, size, font, 'c', track); p.line(INK, o, a); p.text(s, x, y, size, font, c, 'c', track, a)
