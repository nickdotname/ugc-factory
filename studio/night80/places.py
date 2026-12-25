"""The places of night80: ordinary spots people miss, at night, each with one warm light. All invented; every sign is a
plain word. A place returns its Scene; `anchor` says where our walker goes and where things move (render.py turns those
into screen positions). Groups of lights are named for what they are; night80_video.py decides which sound plays which."""
import math
from kit import Scene, WARM, AMBER, CREAM, RED


def paints(S, wet=.8):
    """The few paints everything is made of: near-black with a little warmth or blue in it."""
    S.mat('ink', (5, 5, 9), .9, .1); S.mat('brick', (26, 20, 24), .9, .12); S.mat('brick2', (20, 19, 28), .9, .12); S.mat('trim', (34, 31, 38), .8, .2)
    S.mat('iron', (12, 12, 18), .55, .4); S.mat('far', (20, 22, 38), .9, .1); S.mat('pane', (12, 15, 30), .12, .6); S.mat('car', (14, 14, 22), .28, .6); S.mat('hub', (70, 70, 84), .35, .6)
    S.mat('road', (15, 16, 24), .3, .5, wet=wet); S.mat('walk', (44, 42, 50), .5, .4); S.mat('blind', (120, 84, 50), .9, .1); S.mat('conc', (52, 52, 66), .85, .15)
    S.mat('cream', (204, 150, 96), .9, .1); S.mat('wood', (96, 58, 34), .7, .2); S.mat('dark', (30, 20, 16), .8, .2); S.mat('white', (224, 214, 200), .7, .3)
    for k, c in enumerate(((186, 70, 34), (214, 140, 60), (120, 44, 30), (230, 200, 150), (84, 40, 34), (160, 100, 60), (50, 34, 44), (206, 104, 40))): S.mat('tape%d' % k, c, .6, .3)


def far_city(S, gap=.25, lit=.13, order=None, base=60, style=None, k=1.0, lo=0.0):
    """Four rows of towers, each paler than the one before, with a slot of open haze at `gap` (-1 left .. 1 right)."""
    r = S.r
    for d, h0, h1, w, l, sc in ((900, .30, .47, .22, lit * .5, 2.2), (520, .24, .50, .26, lit * .8, 1.6), (300, .16, .44, .30, lit, 1.15), (170, .10, .30, .36, lit * 1.2, 1.0)):
        u = -1.25; spans = []
        while u < 1.25:
            ww = w * r.uniform(.6, 1.25); mid = u + ww / 2; clear = min(1, abs(mid - gap) / .55); hh = (h0 + (h1 - h0) * r.random() ** .8) * (.38 + .62 * clear) * k + lo
            if clear > .22 or d > 800: spans.append((u, u + ww, hh))
            u += ww * r.uniform(.86, 1.25)
        S.sky_row(d, spans, l, order=order, scale=sc, style=style)


def shelves(S, x0, x1, y, z0, z1, rows=4, side=None):
    """Racks of tapes, spines out."""
    r = S.r; dz = (z1 - z0) / rows; S.box('dark', x0, y, z0, x1, y + .3, z1)
    for j in range(rows):
        S.box('wood', x0, y - .28, z0 + j * dz, x1, y, z0 + j * dz + .05); a = x0 + .05
        while a < x1 - .1:
            w = r.uniform(.06, .16); S.box('tape%d' % r.randrange(8), a, y - .2, z0 + j * dz + .05, min(a + w, x1 - .04), y - .02, z0 + j * dz + .05 + dz * r.uniform(.6, .78)); a += w + .012 + (.18 if r.random() < .06 else 0)


def video(seed, o):
    S = Scene(seed, (0, -40, 4.0), .5, far=230, near=46, shift=.075, top=.62); paints(S); r = S.r
    S.box('road', -60, -60, -.2, 60, -2.6, 0); S.box('walk', -60, -2.6, -.2, 60, 8, .16); S.box('trim', -60, -2.75, -.1, 60, -2.6, .17)
    for k in range(-14, 15): S.box('road', k * 1.6, -2.6, .15, k * 1.6 + .03, 0, .165)
    x0, x1, zt = -7.6, 3.2, 3.55                                                      # the shop: one storey, all window
    S.box('brick', x0 - .5, 0, .16, x0, 9, 5.6); S.box('brick', x1, 0, .16, x1 + .5, 9, 5.6); S.box('brick', x0, 0, zt, x1, 9, 5.6); S.box('trim', x0 - .75, -.35, 5.4, x1 + .75, 9, 5.75); S.box('brick', x0, 0, .16, x1, .3, .62)
    S.box('cream', x0, 6.9, .16, x1, 7, zt); S.box('cream', x0, 0, zt - .04, x1, 7, zt + .02); S.box('wood', x0, .3, .16, x1, 7, .2); S.box('cream', x0, .1, .16, x0 + .05, 7, zt); S.box('cream', x1 - .05, .1, .16, x1, 7, zt)
    S.glow('tubes', 'shop', CREAM, 15)
    for y in (1.6, 4.0, 6.0):
        for a in (-6.4, -3.6, -.8, 1.6): S.box('tubes', a - .75, y - .06, zt - .16, a + .75, y + .06, zt - .1)
    shelves(S, x0 + .4, x1 - .4, 6.85, .3, 2.75, 5); shelves(S, -6.9, -3.4, 3.7, .3, 1.75, 3); shelves(S, -2.6, .3, 3.7, .3, 1.75, 3)
    S.box('wood', 1.0, 2.6, .2, 2.9, 3.2, 1.2); S.box('dark', 1.35, 2.8, 1.2, 1.85, 3.1, 1.5); S.person('ink', 2.35, 3.5, .2, 1.72, 'stand', face=-1); S.person('ink', -4.6, 4.6, .2, 1.68, 'stand')
    S.box('ink', -.2, 1.0, 2.5, .75, 1.7, 3.2); g = S.glow('crt', 'tv', (1, .72, .45), 5); S.quad(g, (-.12, .98, 2.58), (.67, .98, 2.58), (.67, .98, 3.12), (-.12, .98, 3.12))
    S.beam('ink', (.27, 1.3, 3.2), (.27, 1.3, zt), .07)
    for a in (x0 + .02, -5.45, -3.3, -1.15, .75, 1.95, x1 - .06): S.box('ink', a - .04, -.02, .6, a + .04, .1, zt)
    S.box('ink', x0, -.02, 2.72, x1, .08, 2.79); S.box('ink', x0, -.02, .6, x1, .1, .68)
    S.box('ink', .75, -.02, .16, .83, .1, zt); S.box('ink', 1.87, -.02, .16, 1.95, .1, zt); S.box('cream', 1.1, -.03, 1.5, 1.6, 0, 1.75)
    for k, (a, w) in enumerate(((-7.2, 1.15), (-5.1, 1.2), (2.2, .75))):                    # posters: a sun, a road, a moon
        S.glow('po%d' % k, 'shop', ((1, .16, .03), (1, .42, .12), (1, .26, .05))[k], .38); S.glow('pd%d' % k, 'shop', ((1, .62, .30), (.8, .12, .03), (1, .7, .4))[k], .6)
        S.box('po%d' % k, a, -.01, .8, a + w, .03, 2.45); S.disc('pd%d' % k, (a + w / 2, -.02, 1.8), w * .27); S.box('dark', a, -.02, .8, a + w, .0, 1.2)
    S.glow('sign', 'sign', AMBER, 6.5)
    for a in (-5.2, .8): S.beam('iron', (a, 2.2, 5.7), (a, 2.2, 7.2), .12); S.beam('iron', (a, 2.2, 7.0), (a, 4.5, 5.7), .08)
    S.box('iron', -6.1, 2.1, 6.3, 1.7, 2.2, 6.4); S.box('iron', -6.1, 2.1, 7.5, 1.7, 2.2, 7.6); S.text('sign', o.get('word', 'VIDEO'), (-2.2, 1.95, 7.05), 2.5, 'Poppins-Bold.ttf', .06, gap=1.25)
    S.lamp('sign', (-2.2, .8, 7.0), 22, .5, AMBER)
    S.lamp('shop', (-2.2, -.15, 1.9), 60, kind='AREA', aim=(-2.2, -9, -.8), sx=10, sy=2.2)
    S.walkup(3.9, 13, .2, 40, 'brick', .10, 3.4, 2.3, escape=0); S.walkup(-22, -8.4, .6, 13.4, 'brick2', .12, 3.3, 2.5, escape=3)
    S.roof('ink', -14, -8.6, .6, 13.4, 8, 1.6)
    S.walkup(-15.5, -4.2, 14, 21.5, 'brick2', .13, 3.2, 2.2); S.roof('brick2', -12, -4.6, 14, 21.5, 8, 2.0); S.tank('ink', -6.6, 18, 21.5, 1.9, 3.4, 3.2)
    S.walkup(-3.4, 1.6, 24, 16.5, 'brick', .16, 3.2, 2.1); S.roof('brick', -3, 1.4, 24, 16.5, 8, 1.6)
    far_city(S, gap=.22)
    S.post(-8.9, -2.0, 8.2, -2.2, 'lamps', 130); S.car(-6.6, -1.5 - 2.4, -1); S.box('iron', 3.5, -1.9, .16, 3.95, -1.5, 1.2)
    S.anchor = dict(walk=[(-.4, -1.35, .16), (4.6, -1.35, .16)], pose='side', drive=[(24, -11.5, 0), (-24, -11.5, 0)], glow=(-2.2, 0, 2))
    return S


def laundry(seed, o):
    S = Scene(seed, (.25, -34, 1.75), .47, far=62, near=36, shift=.205, top=1.0, low=(46, 68, 176)); paints(S, 1.0); r = S.r
    S.box('road', -40, -60, -.2, 40, 60, 0); S.box('walk', -40, -1.8, 0, 40, 0, .14)
    for s in (-1, 1):                                                               # the alley's two walls
        x = s * 2.75; S.box('brick' if s < 0 else 'brick2', x, -60, 0, x + s * 10, -7, 46)
        for y in range(-30, -8, 3):
            for z in range(3, 44, 4):
                w = .55; on = r.random() < .055
                S.box('trim', x - s * .14, y - w - .1, z - .15, x, y + w + .1, z)
                if on: S.window((x - s * .03, y - w, z), (x - s * .03, y + w, z), (x - s * .03, y + w, z + 1.7), (x - s * .03, y - w, z + 1.7), r.uniform(.5, 1.1), r.random(), .3)
                else: S.quad('pane', (x - s * .03, y - w, z), (x - s * .03, y + w, z), (x - s * .03, y + w, z + 1.7), (x - s * .03, y - w, z + 1.7))
        for z in range(7, 44, 4):                                                    # fire escapes, seen end on
            y0, y1 = (-20, -13) if s < 0 else (-15.5, -9.5)
            S.box('iron', x - s * 1.0, y0, z, x, y1, z + .07)
            for k in (.5, 1.0): S.box('iron', x - s * 1.0, y0, z + k, x - s * .96, y1, z + k + .04); S.box('iron', x - s * 1.0, y0, z + k, x, y0 + .04, z + k + .04)
            for k in range(15): S.box('iron', x - s * 1.0, y0 + (y1 - y0) * k / 14, z, x - s * .97, y0 + (y1 - y0) * k / 14 + .03, z + 1.0)
            for k in range(4): S.box('iron', x - s * (.25 + .25 * k), y0, z, x - s * (.22 + .25 * k), y0 + .03, z + 1.0)
            S.beam('iron', (x - s * .5, y0 + .6, z), (x - s * .5, y1 - .8, z + 4), .1, .5)
        S.beam('iron', (x - s * .12, -11, 0), (x - s * .12, -11, 45), .16)
    for z, y in ((9.5, -17), (13.4, -14), (17.0, -19), (21.5, -12), (26, -16)):          # washing across the alley
        P = lambda u: (-2.75 + 5.5 * u, y, z - .55 * math.sin(math.pi * u)); S.tube('iron', [P(k / 12) for k in range(13)], .025); u = r.uniform(.1, .2)
        while u < .86:
            w = r.uniform(.45, .8); a, b = P(u), P(u + w / 5.5); L = r.uniform(.6, 1.25)
            if r.random() < .55: S.poly('ink', [a, b, (b[0] + .0, y, b[2] - L), (a[0], y, a[2] - L)])
            else:                                                                       # a shirt
                m = (a[0] + b[0]) / 2; q = a[2]; S.poly('ink', [(m - .25, y, q), (m + .25, y, q), (m + .5, y, q - .38), (m + .36, y, q - .48), (m + .24, y, q - .3), (m + .24, y, q - .85), (m - .24, y, q - .85), (m - .24, y, q - .3), (m - .36, y, q - .48), (m - .5, y, q - .38)])
            u += w / 5.5 + r.uniform(.03, .12)
    x0, x1, zt = -4.6, 4.6, 3.3                                                       # the launderette at the end
    S.box('brick', -14, 0, .1, x0, 8, 15); S.box('brick', x1, 0, .1, 14, 8, 15); S.box('brick', x0, 0, zt, x1, 8, 15); S.box('trim', -14, -.4, 14.6, 14, 8, 15.2); S.tank('ink', -.4, 4, 15, 1.35, 2.7, 2.3)
    S.box('trim', x0, -.3, zt, x1, 0, zt + .12)
    for k in range(5): S.quad('pane', (-3.6 + k * 1.7, -.02, 6.2), (-2.8 + k * 1.7, -.02, 6.2), (-2.8 + k * 1.7, -.02, 8), (-3.6 + k * 1.7, -.02, 8)); S.box('trim', -3.75 + k * 1.7, -.12, 6.05, -2.65 + k * 1.7, 0, 6.2)
    S.window((-.2, -.04, 10), (.6, -.04, 10), (.6, -.04, 11.8), (-.2, -.04, 11.8), .9, .4, .3)
    S.box('cream', x0, 5, .1, x1, 5.1, zt); S.box('cream', x0, 0, zt - .03, x1, 5, zt + .02); S.box('white', x0, 0, .12, x1, 5, .15)
    for s in (x0, x1 - .05): S.box('cream', s, 0, .1, s + .05, 5, zt)
    S.glow('tubes', 'shop', CREAM, 13)
    for a in (-2.6, 0, 2.6): S.box('tubes', a - .9, 2.2, zt - .15, a + .9, 2.34, zt - .09)
    drums = []
    for j in range(2):                                                              # eight round doors
        for i in range(4):
            cx, cz = -2.0 + i * 1.18, .82 + j * 1.2; S.box('white', cx - .55, 3.6, cz - .57, cx + .55, 4.6, cz + .59); S.disc('hub', (cx, 3.58, cz), .45); S.disc('ink', (cx, 3.56, cz), .385)
            g = S.glow('drum%d' % (i + j * 4), 'drum%d' % ((i + j * 4) % 4), AMBER, 4.5); S.disc(g, (cx, 3.54, cz), .34); drums.append((cx, 3.54, cz))
    S.box('wood', -3.0, 2.0, .45, -.9, 2.5, .55); S.person('ink', 1.95, 2.6, .15, 1.66, 'stand', face=-1)
    for a in (x0, -2.3, -.75, .75, 2.3, x1 - .07): S.box('ink', a, -.03, .1, a + .07, .06, zt)
    S.box('ink', x0, -.03, 2.55, x1, .05, 2.62); S.box('ink', x0, -.03, .1, -.75, .05, .5); S.box('ink', .75, -.03, .1, x1, .05, .5)
    S.glow('sign', 'sign', AMBER, 6); S.box('ink', -2.55, -.45, zt + .15, 2.55, -.2, zt + 1.15); S.text('sign', o.get('word', 'WASH + DRY'), (0, -.5, zt + .62), .98, 'BarlowCondensed-Bold.ttf', .03, gap=1.12)
    S.lamp('sign', (0, -1.3, zt + .4), 40, .4, AMBER); S.lamp('shop', (0, -.3, 1.9), 60, kind='AREA', aim=(0, -9, -.6), sx=8, sy=2); S.lamp('shop', (0, 2.0, 2.5), 9, .8, WARM); S.lamp('shop', (-3, 2.0, 2.5), 6, .8, WARM); S.lamp('shop', (3, 2.0, 2.5), 6, .8, WARM)
    for a, y, h in ((-2.1, -13, 1.25), (-1.95, -14.6, 1.1), (2.05, -18, 1.2)): S.box('ink', a - .42, y - .4, 0, a + .42, y + .4, h); S.disc('ink', (a, y, h), .5, 'z', 14, .3, .22)
    S.sky_row(120, [(-.6, .1, .95), (.05, .7, .62)], .1, scale=.8); S.sky_row(240, [(-.35, .5, 1.12)], .06, scale=1.4, style='spire')
    S.anchor = dict(walk=[(.5, -16.5, 0), (.2, -8, 0)], pose='back', drums=drums, glow=(0, 0, 2))
    return S


def stairs(seed, o):
    """A payphone at the foot of a long outdoor stair, a lamp at every landing."""
    S = Scene(seed, (-.6, -17, 1.9), .60, far=95, near=26, shift=.20, top=1.0); paints(S, .9); r = S.r
    S.box('road', -60, -40, -.2, 60, 0, 0); S.box('walk', -60, 0, -.2, 60, 2, .15)
    y, z = 2.0, .15; W = 1.9
    for f in range(5):
        for k in range(14): S.box('conc', -W, y, z, W, y + 60, z + .17); S.box('trim', -W, y - .02, z + .13, W, y + .02, z + .172); y += .31; z += .17
        for s in (-1, 1):
            a, b = (s * W, y - 14 * .31, z - 14 * .17), (s * W, y, z)
            S.beam('iron', (a[0], a[1], a[2] + 1.0), (b[0], b[1], b[2] + 1.0), .07); S.beam('iron', (a[0], a[1], a[2] + .55), (b[0], b[1], b[2] + .55), .04)
            for k in range(8): S.beam('iron', (s * W, a[1] + (b[1] - a[1]) * k / 7, a[2] + (b[2] - a[2]) * k / 7), (s * W, a[1] + (b[1] - a[1]) * k / 7, a[2] + (b[2] - a[2]) * k / 7 + 1), .04)
        s = 1 if f % 2 else -1; S.post(s * (W + .25), y + .7, 4.1, -s * .7, 'lamp%d' % f, 60, bright=18, z=z); y += 1.6
        for s in (-1, 1): S.beam('iron', (s * W, y - 1.6, z + 1), (s * W, y, z + 1), .07)
    n = 0
    for k, (d, h) in enumerate(((3, 0), (12, 4.2), (21, 8.0), (31, 11.8), (42, 15))):                 # houses climb with it
        for s in (-1, 1):
            w = r.uniform(5.5, 7.5); H = h + r.uniform(8.0, 10.5) - (1.5 if s > 0 else 0); a = s * (W + .7); x0, x1 = sorted((a, a + s * w)); S.walkup(x0, x1, d, H, 'brick' if (k + (s > 0)) % 2 else 'brick2', .17, 3.1, 2.1, dp=8, z0=h)
            S.quad('ink', (x0 - .3, d - .4, H), (x1 + .3, d - .4, H), (x1 + .3, d + 4, H + 2.4), (x0 - .3, d + 4, H + 2.4)); S.poly('ink', [(x0 - .3, d, H), (x0 - .3, d + 8, H), (x0 - .3, d + 4, H + 2.4)]); S.poly('ink', [(x1 + .3, d, H), (x1 + .3, d + 8, H), (x1 + .3, d + 4, H + 2.4)])
            c = r.uniform(x0 + 1, x1 - 1); S.box('brick', c - .45, d + 2, H, c + .45, d + 3, H + 3.4); S.box('trim', c - .55, d + 1.9, H + 3.4, c + .55, d + 3.1, H + 3.6)
    S.box('ink', -60, 50, -5, 60, 90, 17.5)
    S.sky_row(150, [(-.95, -.55, .62), (-.5, -.18, .80), (.32, .62, .70), (.6, 1.05, .9)], .10, scale=1.0); S.sky_row(300, [(-.75, -.35, 1.0), (-.2, .12, .66), (.12, .45, 1.02)], .06, scale=1.7)
    bx, by = 2.55, -1.6                                                              # the booth
    for i in (0, 1):
        for j in (0, 1): S.box('iron', bx + i * .98 - .04, by + j * .95 - .04, .0, bx + i * .98 + .04, by + j * .95 + .04, 2.42)
    S.box('iron', bx - .08, by - .08, 2.42, bx + 1.06, by + 1.03, 2.62); S.box('iron', bx, by, 0, bx + .98, by + .95, .12)
    for z in (.62, 1.25, 1.9): S.box('iron', bx, by + .92, z, bx + .98, by + .95, z + .035); S.box('iron', bx - .01, by, z, bx + .02, by + .95, z + .035); S.box('iron', bx + .96, by, z, bx + .99, by + .95, z + .035)
    S.box('cream', bx + .03, by + .9, .12, bx + .95, by + .94, .62)
    S.box('ink', bx + .30, by + .72, 1.05, bx + .70, by + .92, 1.75); S.box('hub', bx + .36, by + .70, 1.2, bx + .52, by + .73, 1.42); S.beam('ink', (bx + .34, by + .66, 1.22), (bx + .34, by + .66, 1.56), .07); S.tube('ink', [(bx + .34, by + .66, 1.22), (bx + .38, by + .64, .95), (bx + .55, by + .66, .9), (bx + .62, by + .72, 1.08)], .022)
    g = S.glow('booth', 'booth', CREAM, 16); S.box(g, bx + .1, by + .1, 2.36, bx + .88, by + .85, 2.41); g = S.glow('phone', 'booth', AMBER, 5); S.box('iron', bx - .05, by - .12, 2.44, bx + 1.03, by - .08, 2.64); S.text(g, 'PHONE', (bx + .49, by - .13, 2.54), .2, 'BarlowCondensed-Bold.ttf', .005, gap=1.3)
    S.glow('haze', 'booth', AMBER, .55); S.quad('haze', (bx + .04, by + .945, .62), (bx + .94, by + .945, .62), (bx + .94, by + .945, 2.36), (bx + .04, by + .945, 2.36))
    S.lamp('booth', (bx + .5, by + .45, 2.2), 7, .25, WARM); S.lamp('booth', (bx + .5, by - .5, 1.8), 16, .4, WARM)
    S.anchor = dict(walk=[(-3.4, -.35, 0), (-.3, 1.2, .15)], pose='side', glow=(bx + .5, by, 1.5))
    return S


def drivein(seed, o):
    S = Scene(seed, (-3, -78, 6.2), .44, far=420, near=95, shift=.085, top=.75, low=(52, 74, 182)); paints(S, .75); r = S.r
    S.box('road', -400, -120, -.2, 400, 400, 0); x0, x1, z0, z1 = -13.5, 10.5, 6.5, 19.0
    g = S.glow('screen', 'screen', (1.0, .40, .11), .80); S.disc(S.glow('sun', 'screen', (1.0, .62, .28), 2.3), (2.4, -.03, 11.3), 2.7, 'y', 40); S.mat('reel', (20, 10, 10), .9, .1); S.box('ink', x0 - .6, .05, z0 - .6, x1 + .6, 1.2, z1 + .6); S.quad(g, (x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1))
    q = [(x0 + (x1 - x0) * k / 30, 9.2 + 1.1 * math.sin(k * .42 + 1) + .5 * math.sin(k * .9)) for k in range(31)]
    for a_, b_ in zip(q, q[1:]): S.quad('reel', (a_[0], -.06, z0), (b_[0], -.06, z0), (b_[0], -.06, b_[1]), (a_[0], -.06, a_[1]))
    S.quad('reel', (-9.6, -.07, z0), (-9.2, -.07, z0), (-9.35, -.07, 14.2), (-9.45, -.07, 14.2)); [S.quad('reel', (-9.4, -.07, 14.2 - .5 * j), (-9.4 + s_ * (.9 + .35 * j), -.07, 13.2 - 1.1 * j), (-9.4 + s_ * (.5 + .35 * j), -.07, 13.4 - 1.1 * j), (-9.4, -.07, 13.4 - .6 * j)) for j in range(4) for s_ in (-1, 1)]
    for a in (-12, -6.5, -1.5, 4, 9): S.beam('iron', (a, .8, 0), (a, .8, z0), .5); S.beam('iron', (a, 7, 0), (a, 1.2, z1 - 2), .35)
    for a, b in ((-12, -6.5), (-1.5, 4)): S.beam('iron', (a, .8, .5), (b, .8, z0 - .5), .16); S.beam('iron', (b, .8, .5), (a, .8, z0 - .5), .16)
    S.glow('tail', 'cars', RED, 5)
    for y, off, n in ((-22, 0, 9), (-35, 1.6, 8), (-48, .4, 6)):                              # the cars, all watching
        for k in range(-n, n + 1):
            if r.random() < .16: continue
            x = -3 + k * 3.5 + off + r.uniform(-.25, .25)
            if y == -48 and abs(x - 1.5) < 5: continue
            S.car_back(x, y, tail='tail' if r.random() < .13 else None, w=r.uniform(1.7, 1.9), h=r.choice([1.3, 1.34, 1.38, 1.42]))
            S.beam('iron', (x + 1.75, y, 0), (x + 1.75, y, 1.25), .09); S.box('iron', x + 1.6, y - .1, 1.05, x + 1.9, y + .1, 1.4)
    kx = -13.6; S.box('brick2', kx - 3, -17.5, 0, kx + 2.4, -13, 3.2); S.box('trim', kx - 3.3, -17.9, 3.1, kx + 2.7, -12.8, 3.4); S.glow('kiosk', 'kiosk', WARM, 1.5); S.quad('kiosk', (kx - 1.7, -17.55, 1.2), (kx + 1.4, -17.55, 1.2), (kx + 1.4, -17.55, 2.55), (kx - 1.7, -17.55, 2.55)); S.lamp('kiosk', (kx, -18.6, 2.2), 12, .3); S.lamp('screen', (-1.5, -1.5, 11), 320, kind='AREA', aim=(-1.5, -40, 0), sx=20, sy=9); S.person('ink', kx - .3, -17.7, .55, 1.65, 'stand')
    for d, h, m in ((330, .05, 'far'), (800, .12, 'far'), (1700, .20, 'far')):            # hills, paler and paler
        n = 60; ph = [r.uniform(0, 6.28) for _ in range(4)]; w = .5 * d; f = lambda u: S.cam_at.z + d * h * (.62 + .26 * math.sin(3.1 * u + ph[0]) + .16 * math.sin(7.3 * u + ph[1]) + .05 * math.sin(19 * u + ph[2]))
        for k in range(n): u0, u1 = 2 * k / n - 1, 2 * (k + 1) / n - 1; S.quad(m, (u0 * w, d, -60), (u1 * w, d, -60), (u1 * w, d, f(u1)), (u0 * w, d, f(u0)))
    for d, x, H in ((112, -15, 84), (300, 34, 118), (640, 104, 150)):                            # pylons walking off
        p = lambda u, z: (x + u, d, z); w = H * .10
        for s in (-1, 1): S.beam('far', p(s * w, 0), p(s * w * .28, H * .62), H * .012); S.beam('far', p(s * w * .28, H * .62), p(0, H), H * .010)
        for k in range(7): a, b = H * .62 * k / 7, H * .62 * (k + 1) / 7; wa, wb = w * (1 - .72 * k / 7), w * (1 - .72 * (k + 1) / 7); S.beam('far', p(-wa, a), p(wb, b), H * .006); S.beam('far', p(wa, a), p(-wb, b), H * .006)
        for zz, ww in ((.64, .22), (.76, .17), (.87, .11)): S.beam('far', p(-H * ww, H * zz), p(H * ww, H * zz), H * .010)
        for zz, ww in ((.64, .22), (.76, .17)):
            for s in (-1, 1):
                q0 = p(s * H * ww, H * zz); q1 = (x + s * H * ww - 60, d - 230, H * zz + 8); S.tube('far', [(q0[0] + (q1[0] - q0[0]) * t, q0[1] + (q1[1] - q0[1]) * t, q0[2] + (q1[2] - q0[2]) * t - 60 * t * (1 - t) * .35) for t in [k / 14 for k in range(15)]], .16)
    S.anchor = dict(walk=[(-3.2, -53, 0), (1.9, -53, 0)], pose='side', glow=(-1.5, 0, 12), shadow=(-1.5, 0, 12))
    return S


def motel(seed, o):
    S = Scene(seed, (0, -48, 13.5), .52, far=260, near=58, shift=-.02, top=.62); paints(S, .6); r = S.r
    S.box('road', -200, -80, -.2, 200, 120, 0); S.box('conc', -11, -27, 0, 9, -9, .12)
    pts = [(-1.6 + 6.2 * math.cos(a) * (1 + .16 * math.cos(2 * a + .6)), -18 + 4.9 * math.sin(a), .16) for a in (2 * math.pi * k / 48 for k in range(48))]
    m = S.mat('water', (30, 70, 150), .04, .9); S.poly(m, pts); S.glow('pool', 'pool', (.10, .32, 1.0), .75); S.poly('pool', [(x, y, .15 + .02) for x, y, z in pts])
    for a, b in zip(pts, pts[1:] + pts[:1]):
        k = 1.06; S.quad('white', (*a[:2], .2), (*b[:2], .2), (-1.6 + (b[0] + 1.6) * k, -18 + (b[1] + 18) * k, .2), (-1.6 + (a[0] + 1.6) * k, -18 + (a[1] + 18) * k, .2))
    S.lamp('pool', (-1.6, -18, 1.6), 90, 2.5, (.12, .36, 1.0))
    for a in (-9.6, -7.9): S.box('trim', a, -24, .35, a + .75, -22.2, .45); S.quad('trim', (a, -22.2, .45), (a + .75, -22.2, .45), (a + .75, -21.5, 1.05), (a, -21.5, 1.05))
    S.beam('hub', (5.0, -17.4, .2), (5.0, -17.4, 1.3), .07); S.beam('hub', (5.0, -16.9, .2), (5.0, -16.9, 1.3), .07)
    n = 0; x0, x1 = -15, 8.4                                                          # two floors of doors, a lamp beside each
    S.box('brick2', x0, 0, 0, 14.5, 9, 6.6); S.box('trim', x0 - .4, -2.1, 6.5, 14.9, 9, 6.85); S.box('conc', x0, -1.9, 3.15, 14, 0, 3.35)
    for k in range(int((x1 - x0) / .28)): a = x0 + k * .28; S.box('iron', a, -1.86, 3.35, a + .03, -1.83, 4.3)
    S.box('iron', x0, -1.88, 4.28, x1, -1.8, 4.34)
    for k in range(8): S.beam('iron', (x0 + 3.35 * k, -1.8, 0), (x0 + 3.35 * k, -1.8, 6.5), .12)
    for f in (0, 1):
        for k in range(7):
            a, z = x0 + .55 + k * 3.35, .02 + f * 3.35; S.box('tape4', a, -.04, z, a + .92, 0, z + 2.1); S.box('trim', a - .07, -.06, z, a, 0, z + 2.17); S.box('trim', a + .92, -.06, z, a + .99, 0, z + 2.17)
            on = r.random() < .3; q = ((a + 1.35, -.03, z + .8), (a + 2.75, -.03, z + .8), (a + 2.75, -.03, z + 2.0), (a + 1.35, -.03, z + 2.0))
            if on: S.window(*q, .8, r.random(), .2)
            else: S.quad('pane', *q)
            S.box('trim', a + 1.27, -.08, z + .7, a + 2.83, 0, z + .8); S.box('ink', a + 2.02, -.06, z + .8, a + 2.08, 0, z + 2.0)
            gr = 'door%d' % (n // 2); g = S.glow('b' + gr, gr, CREAM, 26); S.box(g, a + 1.04, -.2, z + 1.72, a + 1.2, -.04, z + 1.94); S.lamp(gr, (a + 1.12, -.42, z + 1.8), 14, .1, WARM); n += 1
    S.box('brick', 9.2, -34, 0, 24, 9, 6.6); S.box('trim', 8.9, -34, 6.5, 24, 9, 6.85)                      # the near wing, dark
    for y in range(-30, 0, 4): S.quad('pane', (9.18, y, .8), (9.18, y + 1.5, .8), (9.18, y + 1.5, 2.1), (9.18, y, 2.1)); S.quad('pane', (9.18, y, 4.1), (9.18, y + 1.5, 4.1), (9.18, y + 1.5, 5.4), (9.18, y, 5.4))
    mx = -9.6; S.beam('iron', (mx - 1.0, 4, 6.8), (mx - 1.0, 4, 23), .22); S.beam('iron', (mx + 1.0, 4, 6.8), (mx + 1.0, 4, 23), .22); S.box('ink', mx - 1.35, 3.6, 12.2, mx + 1.35, 4.2, 23.2)
    S.glow('sign', 'sign', AMBER, 6.5); S.text('sign', 'MOTEL', (mx, 3.5, 22.7), 2.35, 'Poppins-Bold.ttf', .04, vertical=True); S.box('ink', mx - 2.2, 3.6, 10.2, mx + 2.2, 4.2, 11.6); S.glow('vac', 'vacancy', (1, .5, .2), 5); S.text('vac', 'VACANCY', (mx, 3.5, 10.9), 1.1, 'BarlowCondensed-Bold.ttf', .03, gap=1.15)
    S.lamp('sign', (mx, 2.2, 17), 60, 1.2, AMBER)
    for x, y, h, l in ((5.8, 12, 19.5, 1.3), (8.2, 14, 15.6, -.8), (-13.2, 12, 14.5, -1.0), (-6.8, -30.5, 9.0, -.7), (11.5, -6, 15.2, 1.2)): S.palm(x, y, h, 'ink', l)
    y = 95; S.box('far', -200, y, 15.5, 200, y + 9, 17.4); S.box('far', -200, y - .3, 17.4, 200, y, 18.4)                        # a flyover behind
    for x in range(-60, 61, 24): S.box('far', x, y + 2, 0, x + 3, y + 6, 15.5); S.quad('far', (x - 2.5, y, 15.5), (x + 5.5, y, 15.5), (x + 3, y, 12), (x, y, 12))
    for x in range(-55, 60, 18): S.post(x, y, 9, 2.2, 'lamps', 0, 'far', bright=9, z=17.4)
    far_city(S, gap=.12, lit=.12, k=.86)
    S.anchor = dict(walk=[(-10.2, -1.05, 3.35), (-3.0, -1.05, 3.35)], pose='side', traffic=[(-60, y - .5, 18.7), (60, y - .5, 18.7)], glow=(-3, 0, 3), water=[(p[0], p[1], .16) for p in pts[::3]])
    return S


def bus(seed, o):
    """A wide wet street by a gasworks. The bus is drawn on its own (render.py, `mover`) and slides through."""
    S = Scene(seed, (0, -44, 3.0), .52, far=240, near=52, shift=.085, top=.66); paints(S, 1.0); r = S.r
    S.box('road', -80, -70, -.2, 80, 0, 0); S.box('walk', -80, 0, -.2, 80, 5, .15); S.box('trim', -80, -.12, -.1, 80, 0, .16)
    S.box('brick', -80, 5, 0, 80, 5.5, 3.1); S.box('trim', -80, 4.9, 3.1, 80, 5.6, 3.3)
    for k in range(-20, 21): S.box('trim', k * 3.2 - .2, 4.85, 0, k * 3.2 + .2, 5.0, 3.35)
    def holder(cx, cy, R, H, fill, tiers, n=22, m='far'):                                  # a gasholder: a ring of columns, the tank inside
        for k in range(n):
            a = 2 * math.pi * k / n; p = (cx + R * math.cos(a), cy + R * math.sin(a)); S.beam(m, (*p, 0), (*p, H), R * .035)
            q = (cx + R * math.cos(2 * math.pi * (k + 1) / n), cy + R * math.sin(2 * math.pi * (k + 1) / n))
            for t in range(1, tiers + 1):
                z = H * t / tiers; S.beam(m, (*p, z), (*q, z), R * .028)
                S.beam(m, (*p, H * (t - 1) / tiers), (*q, z), R * .009); S.beam(m, (*q, H * (t - 1) / tiers), (*p, z), R * .009)
        S.disc(m, (cx, cy, 0), R * .95, 'z', 48, R * .95, H * fill); S.disc(m, (cx, cy, H * fill), R * .95, 'z', 48, .1, H * .07)
    S.mat('works', (13, 14, 24), .9, .1); holder(-7.5, 38, 11.5, 31, .42, 4, m='works'); holder(17, 95, 19, 50, .66, 4); holder(-34, 170, 27, 88, .35, 5)
    for x, y, h, w in ((8.2, 26, 41, 1.15), (11.2, 28, 33, 1.0)): S.disc('works', (x, y, 0), w, 'z', 20, w * .66, h); S.disc('works', (x, y, h - 1.6), w * .8, 'z', 20, w * .8, .7)
    S.box('works', 4.8, 22, 0, 16, 34, 9.5); S.roof('works', 5, 15, 22, 9.5, 9, 2); S.windows(5.2, 15.6, 2.8, 9.0, 22, 3.0, 2.0, .16)
    for k in range(4): a = 5 + k * 2.75; S.poly('works', [(a, 22, 9.5), (a + 2.75, 22, 9.5), (a, 22, 11.4)])
    S.beam('works', (4.8, 24, 7), (-3, 30, 10.5), .7)
    cx, cy = 27, 130; S.beam('far', (cx, cy, 0), (cx, cy, 74), 2.2); S.beam('far', (cx + 18, cy, 74), (cx - 52, cy, 78), 1.6); S.beam('far', (cx, cy, 90), (cx - 46, cy, 78), .5); S.beam('far', (cx, cy, 74), (cx, cy, 90), 1.4); S.beam('far', (cx, cy, 90), (cx + 16, cy, 75), .5)
    far_city(S, gap=-.1, lit=.13, k=.92)
    S.post(-9.4, .8, 8.6, 2.4, 'lamps', 170); S.post(8.8, .8, 8.6, -2.4, 'lamps', 170)
    S.beam('iron', (3.2, .7, .1), (3.2, .7, 3.0), .09); S.disc('iron', (3.2, .62, 3.0), .36); S.box('iron', 3.0, .6, 1.7, 3.4, .66, 2.3)
    S.anchor = dict(mover=[(-21, -4.2, 0), (21, -4.2, 0)], pose=None, glow=(0, -4, 2))
    return S


def bus_car(S):
    """The late bus, side on, nose to the right, 11 m long, with its few passengers; our walker by the third window."""
    S.mat('shell', (30, 26, 36), .3, .5); S.mat('stripe', (120, 74, 44), .5, .4); L = 11.0; x0, x1 = -L / 2, L / 2; y0, y1 = -5.4, -2.9
    S.box('shell', x0, y0, .42, x1, y1, 1.42); S.box('stripe', x0, y0 - .01, 1.06, x1, y0, 1.2); S.box('shell', x0, y0, 2.62, x1, y1, 3.0); S.box('shell', x0 + .2, y0 + .15, 3.0, x1 - .3, y1 - .15, 3.12)
    S.box('cream', x0 + .1, y1 - .1, 1.42, x1 - .1, y1 - .02, 2.62); S.box('cream', x0, y0, 2.58, x1, y1, 2.62); S.box('wood', x0, y0, 1.38, x1, y1, 1.42); S.box('shell', x0, y0, 1.4, x0 + .1, y1, 2.64)
    n = 8
    for k in range(n + 1): a = x0 + .08 + (L - 1.75) * k / n; S.box('shell', a - .06, y0 - .01, 1.4, a + .06, y0 + .05, 2.64)
    S.box('shell', x1 - .5, y0 - .01, .42, x1 - .42, y0 + .05, 2.64); S.box('shell', x1 - .08, y0, 1.4, x1, y0 + .06, 2.64)
    g = S.glow('strip', 'bus', CREAM, 15)
    for k in range(5): a = x0 + 1.0 + k * 2.05; S.box(g, a, -4.2, 2.52, a + 1.3, -4.05, 2.57)
    S.lamp('bus', (0, -4.2, 2.2), 9, 1.2, WARM); S.lamp('bus', (-3.5, -4.2, 2.2), 7, 1.2, WARM)
    seat = (L - 1.75) / n
    for k in range(n): a = x0 + .25 + seat * (k + .28); S.box('tape2', a, -5.2, 1.4, a + .12, -4.6, 2.02)
    def rider(k, hat=False, lean=0.0):
        a = x0 + .25 + seat * (k + .62)
        from kit import ell
        S.poly('ink', [(a - .26, -5.0, 1.42), (a + .24, -5.0, 1.42), (a + .19, -5.0, 1.86), (a + .06, -5.0, 1.96), (a - .08, -5.0, 1.96), (a - .22, -5.0, 1.84)]); S.poly('ink', [(x, -5.0, z) for x, z in ell(a + .02 + lean, 2.10, .105, .125)]); S.box('ink', a - .05 + lean * .6, -5.0, 1.9, a + .06 + lean * .6, -4.99, 2.04)
        if hat: S.poly('ink', [(x, -5.0, z) for x, z in ell(a + .01 + lean, 2.165, .125, .09)]); S.poly('ink', [(x, -5.0, z) for x, z in ell(a - .01 + lean, 2.27, .035, .035)])
    rider(2, True, .03); rider(6); rider(5)
    for wx in (x0 + 2.2, x1 - 2.3): S.disc('iron', (wx, y0 - .02, .5), .5, 'y', 24, None, .3); S.disc('hub', (wx, y0 - .04, .5), .2, 'y', 16)
    g = S.glow('head', 'bus', (1, .8, .55), 40); S.box(g, x1 - .02, y0 + .1, .72, x1 + .03, y0 + .45, .95); S.glow('tail', 'bus', RED, 9); S.box('tail', x0 - .02, y0 - .02, .8, x0 + .05, y0 + .2, 1.05)
    g = S.glow('dest', 'bus', AMBER, 5); S.box('ink', -.9 + 3.0, y0 - .03, 2.68, .9 + 3.0, y0, 2.94); S.text(g, 'LAST BUS', (3.0, y0 - .04, 2.81), .24, 'BarlowCondensed-Bold.ttf', .004, gap=1.2)


def city(seed, o):
    """The whole city from a rooftop. Every window knows when it comes on: a wave running from the far end to us."""
    S = Scene(seed, (0, 0, 92), .60, far=1050, near=190, shift=.035, top=.62, low=(54, 76, 186), high=(13, 18, 68)); paints(S, 1.0); r = S.r
    S.mat('ground', (16, 18, 32), .9, .1); S.box('ground', -4000, 60, -1, 4000, 9000, 0); wave = lambda y: max(0, min(1, 1 - (y - 150) / 2300))
    rows = [150, 200, 262, 335, 420, 520, 640, 790, 970, 1190, 1450, 1760, 2150]
    for j, y in enumerate(rows):
        dep = (rows[j + 1] - y if j + 1 < len(rows) else 500) * .62; sc = max(1.0, y / 400); half = .40 * (y + 60); street = 9 * max(1, sc * .75)
        for s in (-1, 1):                                                            # blocks from the avenue outwards, so it stays clear
            x = street
            while x < half:
                w = r.uniform(20, 38) * max(1, sc * .8); mid = s * (x + w / 2); near = math.exp(-((mid / y - .02) / .17) ** 2) * min(1, max(0, (y - 380) / 420)); tall = near * r.uniform(.25, 1.0) ** 1.2 * .47 * y
                h = r.uniform(18, 42) + 30 * r.random() ** 3 + (30 * sc * r.random() if y > 700 else 0) + tall; h = min(h, 60 + max(0, y - 280) * .5)
                o_ = lambda a, b, y=y: max(0, min(1, wave(y) * .84 + r.uniform(0, .16)))
                S.tower(mid, y, w * .92, h, dep, .36, o_, 'flat' if h < 62 else None, 'far', max(1.0, sc * .8), bay=2.5, floor=3.9)
                if h < 62 and y < 700: S.roof('far', mid - w * .45, mid + w * .45, y, h, dep, 1.8, 1.25)
                x += w + (r.uniform(.5, 2) if r.random() < .72 else 10) * max(1, sc * .8)
    for k in range(110):                                                             # the avenue: lamps on both kerbs, cars between them
        y = 140 * 1.030 ** k; q = max(.40, y / 1000)
        for s in (-1, 1): xx = s * 7.6; S.window((xx - q, y, 8 - q), (xx + q, y, 8 - q), (xx + q, y, 8 + q), (xx - q, y, 8 + q), 2.0, wave(y) * .84, .45)
        for s in (-1, 1):
            if r.random() < .6:
                xx, yy = s * r.uniform(1.6, 4.6), y + r.uniform(0, 3)
                for e in (-.75, .75): S.window((xx + e - q * .6, yy, .8), (xx + e + q * .6, yy, .8), (xx + e + q * .6, yy, .8 + q), (xx + e - q * .6, yy, .8 + q), 1.6, wave(y) * .84, .8 if s < 0 else 0)
    S.glow('avenue', 'avenue', AMBER, .05); S.quad('avenue', (-6.8, 120, .3), (6.8, 120, .3), (6.8, 5000, .3), (-6.8, 5000, .3))
    z = 92 - 7.6; y = 15.0; S.box('ink', -40, 2, 0, 40, y, z); S.box('trim', -40, y - .5, z, 40, y, z + .95); S.box('ink', -40, y - .6, z + .95, 40, y + .1, z + 1.08)            # our roof
    S.box('ink', -9.5, y - 5.5, z, -3.6, y - 1.5, z + 2.9); S.box('trim', -9.7, y - 5.7, z + 2.9, -3.4, y - 1.3, z + 3.08); S.tank('ink', -5.2, y - 3, z + 3, 1.25, 2.5, 1.9)
    g = S.glow('bulb', 'door', CREAM, 20); S.box(g, -4.2, y - 5.72, z + 2.25, -3.98, y - 5.52, z + 2.45); S.lamp('door', (-3.3, y - 5.9, z + 2.3), 10, .1)
    for a, h in ((4.8, 1.7), (5.6, 1.2)): S.disc('ink', (a, y - 2, z), .22, 'z', 12, .22, h); S.disc('ink', (a, y - 2, z + h), .32, 'z', 12, .05, .3)
    S.beam('ink', (6.9, y - 1.4, z), (6.9, y - 1.4, z + 4.6), .06)
    for k in range(5): S.beam('ink', (6.9 - .9 + k * .12, y - 1.4, z + 3.3 + k * .3), (6.9 + .9 - k * .12, y - 1.4, z + 3.3 + k * .3), .035)
    S.anchor = dict(walk=[(1.55, y - 1.5, z), (1.75, y - 1.5, z)], pose='back', still=True, glow=(0, 900, 60))
    return S


def home(seed, o):
    """One big block of flats, face on. Windows go out one hit at a time until ours is the only one."""
    S = Scene(seed, (0, -62, 8.0), .455, far=240, near=70, shift=.125, top=.62); paints(S, .95); r = S.r
    S.box('road', -80, -90, -.2, 80, -4, 0); S.box('walk', -80, -4, -.2, 80, 0, .15); x0, x1, H, nx, nz = -9.1, 9.1, 35.6, 7, 9; bx, fl = (x1 - x0) / nx, 3.2
    S.box('brick', x0, 0, 0, x1, 12, H); S.box('trim', x0 - .5, -.8, H - .5, x1 + .5, 12, H + .3); S.box('trim', x0 - .2, -.3, H - 1.2, x1 + .2, 0, H - .5); S.box('trim', x0 - .1, -.18, 3.55, x1 + .1, 0, 3.85)
    for k in range(34): a = x0 + (x1 - x0) * k / 33; S.box('trim', a - .1, -.62, H - 1.05, a + .1, 0, H - .5)
    mine = tuple(o.get('mine', (4, 5))); wins = []; order = {}
    cells = [(i, j) for j in range(nz) for i in range(nx)]
    for i, j in cells:
        cx, zb = x0 + (i + .5) * bx, 4.75 + j * fl; w, h = .74, 1.9; d = .9; me = (i, j) == mine
        S.box('trim', cx - w - .2, -.22, zb - .2, cx + w + .2, 0, zb); S.box('trim', cx - w - .16, -.14, zb + h, cx + w + .16, 0, zb + h + .3)
        for k, (a, b) in enumerate((((-w, 0), (-w, 0)),)): pass
        kind = r.random(); br = r.uniform(.55, 1.15) if not me else 1.35; wh = r.random() ** 2 * .7 if not me else .55
        S.quad('winback', (cx - w, -.02, zb), (cx + w, -.02, zb), (cx + w, -.02, zb + h), (cx - w, -.02, zb + h)) if 'winback' in S.mats else (S.mat('winback', (10, 12, 26), .15, .6), S.quad('winback', (cx - w, -.02, zb), (cx + w, -.02, zb), (cx + w, -.02, zb + h), (cx - w, -.02, zb + h)))
        # the room behind the glass, in flat bands: ceiling light at the top, darker below, a curtain either side
        for u in range(8): a, b = zb + h * u / 8, zb + h * (u + 1) / 8; f = .62 + .38 * (u / 7) ** 1.3; S.window((cx - w, -.03, a), (cx + w, -.03, a), (cx + w, -.03, b), (cx - w, -.03, b), br * f, .5, wh)
        cur = r.uniform(.18, .55) * w if kind < .75 else 0
        if me: cur = .16
        for s in (-1, 1):
            if cur: S.quad('curt', (cx + s * w, -.05, zb), (cx + s * (w - cur), -.05, zb), (cx + s * (w - cur * .7), -.05, zb + h), (cx + s * w, -.05, zb + h)) if 'curt' in S.mats else S.mat('curt', (26, 15, 14), .9, .1)
        if kind > .88 and not me: k = r.uniform(.3, .6); S.quad('blind', (cx - w, -.05, zb + h * (1 - k)), (cx + w, -.05, zb + h * (1 - k)), (cx + w, -.05, zb + h), (cx - w, -.05, zb + h))
        if not me and r.random() < .16:                                                                        # a plant on the sill
            a = cx + r.uniform(-.35, .35); S.box('ink', a - .11, -.06, zb, a + .11, -.05, zb + .22)
            for e in range(6): g_ = -1.1 + e * .44; S.poly('ink', [(a - .03, -.06, zb + .2), (a + math.sin(g_) * .30 - .04, -.06, zb + .22 + math.cos(g_) * .42), (a + math.sin(g_) * .36, -.06, zb + .2 + math.cos(g_) * .5), (a + .03, -.06, zb + .2)])
        S.box('trim', cx - w, -.09, zb + h * .52, cx + w, -.05, zb + h * .52 + .07)
        if not me: S.box('trim', cx - .03, -.08, zb, cx + .03, -.05, zb + h)
        for s in (-1, 1): S.box('trim', cx + s * w - .05, -.1, zb, cx + s * w + .05, 0, zb + h)
        wins.append([(cx - w, -.03, zb + h), (cx + w, -.03, zb)])
    S.box('trim', -1.5, -1.6, 3.0, 1.5, 0, 3.25); S.box('dark', -.95, -.05, .15, .95, 0, 2.7)                              # the front door
    for s in (-1, 1): S.beam('iron', (s * 1.35, -1.5, .15), (s * 1.35, -1.5, 3.0), .12)
    g = S.glow('porch', 'porch', CREAM, 11); S.box(g, -.3, -1.0, 2.86, .3, -.7, 2.96); S.lamp('porch', (0, -1.0, 2.7), 25, .2); S.glow('fan', 'porch', WARM, 1.1); S.quad('fan', (-.8, -.06, 2.2), (.8, -.06, 2.2), (.8, -.06, 2.62), (-.8, -.06, 2.62)); 
    for k in (-2, -1, 1, 2): S.quad('winback', (k * 3.1 - .9, -.03, .9), (k * 3.1 + .9, -.03, .9), (k * 3.1 + .9, -.03, 2.9), (k * 3.1 - .9, -.03, 2.9)); S.box('trim', k * 3.1 - 1.05, -.2, .7, k * 3.1 + 1.05, 0, .9)
    S.tank('ink', 4.6, 5, H + .3, 1.6, 3, 2.4); S.box('ink', -6.5, 3, H, -3.2, 8, H + 2.8); S.beam('ink', (-1, 4, H), (-1, 4, H + 5), .08)
    for k in range(4): S.beam('ink', (-1.8 + k * .15, 4, H + 3 + k * .4), (-.2 - k * .15, 4, H + 3 + k * .4), .05)
    S.walkup(-30, -9.9, 2, 22, 'brick2', .05); S.walkup(10.0, 30, 3, 15, 'brick2', .05); far_city(S, gap=.6, lit=.10, k=.95)
    S.post(-7.4, -3.4, 7.4, 1.9, 'lamps', 120); S.car(4.8, -5.4, 1); S.car(-1.2, -5.6, -1) if o.get('two') else None
    S.anchor = dict(wins=wins, cells=cells, mine=cells.index(mine), walk=[(-4.6, -2.3, .15), (-.4, -2.3, .15)], pose='side', glow=(0, 0, 2))
    return S


PLACES = dict(video=video, laundry=laundry, stairs=stairs, drivein=drivein, motel=motel, bus=bus, city=city, home=home)
MOVERS = dict(bus=bus_car)
