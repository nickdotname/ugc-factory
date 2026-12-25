"""The tower leans because of the bass: twelve set-ups. Drop = all seven bells; the turn = nobody is posing for a photo.
Times that make a sound are in cues.py (sounds_pisa). One man in a yellow cap is in every century."""
from stage import *

NOON = [(-1, '#8fb070'), (-.02, '#fff6dc'), (.10, '#c8ebe6'), (.35, '#6cc0d0'), (1, '#2585a8')]
MARBLE = ('#d9cfbd', '#cfc3ae', '#e2d8c6', '#c6b9a3')
GREEN, SLATE, YEL = '#6d9a45', '#8fa6a6', '#e3a92f'
G0, G1, GB = 2.0, 1.45, 1.75                      # storey heights: the ground floor, a gallery, the bell chamber
RT = 2.6                                         # the radius of a gallery


# ---- the tower ------------------------------------------------------------------------------------------------------------
def storey(k, lit=True, worn=False):
    """One of the eight floors, its foot at z 0: 0 the ground floor, 1-6 galleries of arches, 7 the bell chamber."""
    g = Geo(); h = G0 if k == 0 else GB if k == 7 else G1; r = RT if k < 7 else RT * .80; n = 15 if k == 0 else 22 if k < 7 else 10; rr = np.random.default_rng(k); dim = .86 if worn else 1.0; c = lambda: tuple(np.array(rgb(MARBLE[rr.integers(4)])) * dim); ri = r * (.93 if k == 0 else .76 if k < 7 else .60)
    if k < 7: g.add(lathe([(ri, 0), (ri, h)], 48), 'glow:fl%d:1' % k if lit and k else 'stone', '#ff9a3c' if lit and k else '#c9b79a' if k else MARBLE[1]); 
    if k and k < 7: [g.add(rbox(.10, .10, h * .8, .02), 'stone', '#8a7a62', T(ri * 1.01 * math.cos(a), ri * 1.01 * math.sin(a), h * .42)) for a in np.linspace(0, TAU, n, endpoint=False) + TAU / n / 2]
    zc = h * (.56 if k else .62); da = TAU / n; rc = r * (.985 if k else .98); cr = .085 if k and k < 7 else .13
    for i in range(n):
        a = i * da; x, y = rc * math.cos(a), rc * math.sin(a); g.add(tube([[x, y, .10], [x, y, zc]], cr, 10), 'stone', c()); g.add(rbox(cr * 3, cr * 3, .12, .03), 'stone', c(), T(x, y, zc + .02) @ R('z', a)); g.add(rbox(cr * 2.8, cr * 2.8, .12, .03), 'stone', c(), T(x, y, .08) @ R('z', a)); q = np.linspace(0, math.pi, 11); w = da / 2; b = a + w - w * np.cos(q); rad = rc * w; g.add(tube(np.stack([rc * np.cos(b), rc * np.sin(b), zc + .08 + min(rad, h * .26) * np.sin(q)], 1), cr * .95, 8), 'stone', c())
    top = zc + .08 + min(rc * da / 2, h * .26); g.add(lathe([(rc - .10, top - .02), (rc + .03, top - .02), (rc + .03, h - .16)], 48), 'stone', c()); g.add(lathe([(rc + .045, top + .05), (rc + .045, top + .13)], 48), 'stone', SLATE); g.add(lathe(smooth([(rc, h - .20), (r * 1.05, h - .14), (r * 1.08, h - .06), (r * 1.06, h), (0, h + .005)], 3), 48), 'stone', MARBLE[2] if not worn else MARBLE[3])
    if k == 0: [g.add(lathe(smooth([(0, .06), (.16, .04), (.2, 0)], 3), 4), 'vinyl', SLATE, T(r * .95 * math.cos(a), r * .95 * math.sin(a), h * .45) @ frame_to((math.cos(a), math.sin(a), 0))) for a in np.arange(n) * da + da / 2]
    return g


def bell(r=.5, col='#c98b3e'):
    """A bell hanging from the origin, and in its mouth the cone of a speaker: (still parts, cone)."""
    g = Geo(); g.add(lathe(smooth([(0, -.08 * r), (.36 * r, -.12 * r), (.55 * r, -.45 * r), (.64 * r, -1.0 * r), (.80 * r, -1.40 * r), (1.0 * r, -1.62 * r), (.96 * r, -1.68 * r), (.80 * r, -1.5 * r)], 5), 40), 'bronze', col)
    for z, q in ((-.55, .575), (-.62, .59), (-1.36, .80)): t = np.linspace(0, TAU, 44); g.add(tube(np.stack([q * r * np.cos(t), q * r * np.sin(t), z * r + 0 * t], 1), .028 * r, 6, cap=False), 'gold', GOLD)
    g.add(tube(np.stack([.16 * r * np.cos(np.linspace(0, math.pi, 12)), 0 * np.linspace(0, 1, 12), -.05 * r + .22 * r * np.sin(np.linspace(0, math.pi, 12))], 1), .05 * r, 8), 'bronze', col); k = Geo(); k.add(lathe(smooth([(.80 * r, 0), (.5 * r, .14 * r), (.25 * r, .26 * r)], 4), 36), 'dark', '#1d1a1a'); k.add(lathe(smooth([(.28 * r, .25 * r), (.18 * r, .12 * r), (0, .08 * r)], 4), 28), 'gold', GOLD); return g, k


def cabinet(r=.6, col='#8a4a26'):
    """A loose speaker box, its foot at z 0, its cone looking down -Y: (box, the cone's place)."""
    g = Geo(); g.add(rbox(r * 2.7, r * 2.0, r * 3.0, .07), 'wood', col, T(0, 0, r * 1.5)); M = T(0, -r * 1.42, r * 1.45) @ R('x', math.pi / 2); housing(g, M, r, '#5d3517')
    for sx in (-1, 1): [g.add(rbox(.16, .16, .16, .04), 'gold', GOLD, T(sx * r * 1.33, -r * .98, z)) for z in (.08, r * 2.95)]
    return g, M


class Pisa:
    """The tower as a stack of floors that can bend. frame(root, lean, bend, k): the last floor whips; its lit arches are the level meter."""
    def __init__(s, n=8, lit=True, worn=False, boxes=3, bells=True):
        s.n = n; s.h = [G0] + [G1] * 6 + [GB]; s.lit = lit; s.o = [storey(k, lit, worn).obj('fl') for k in range(n)]; s.sp = Speakers(); s.box = []; s.bl = []
        if boxes:                                    # the bass, on ONE side, where the man left it: outside the third floor
            g = Geo(); s.places = []; g.add(rbox(2.0, 1.9, .16, .04), 'wood', '#8a5428', T(RT + .62, -.9, .02)); [g.add(tube([[RT - .1, y, -1.0], [RT + 1.45, y, -.05]], .07, 8), 'wood', '#5d3517') for y in (-1.6, -.3)]
            for i, (x, z, q) in enumerate(((RT + .62, .10, .70), (RT + .62, 2.22, .60), (RT + .60, 4.04, .46))[:boxes]): b, M = cabinet(q); W = T(x, -.95, z); g.merge(b, W); s.sp.add(W @ M, q)
            s.box = [g.obj('bass')]
        if n == 8 and bells: a, b = bell(.62); a, b = a.mesh('b'), b.mesh('c'); s.bl = [(put(a), put(b), q) for q in (-math.pi / 2, -math.pi / 2 + .75, -math.pi / 2 - .75)]
    def floors(s, root, lean=0.0, bend=0.0):
        """Every floor's foot: the first three lean, the others were built bent back; `bend` bows all of them."""
        M = root @ R('y', lean); out = []
        for k in range(s.n): out.append(M); M = M @ T(0, 0, s.h[k]) @ R('y', bend / 8 - (.016 if k >= 2 else 0))
        return out + [M]
    def frame(s, root, lean=0.0, bend=0.0, k=0.0, fall=None, swing=0.0, meter=1.0):
        F = s.floors(root, lean, bend)
        for i, o in enumerate(s.o):
            z = fall[i] if fall else 0; o.hide_render = z > 40; at(o, F[i] @ T(0, 0, z))
            if s.lit and 0 < i < 7: level('glow:fl%d:1' % i, meter * (.42 + .85 * ease((k * 7.5 - i + 1.2) / 1.6)))
        if s.box: B = F[min(3, s.n)]; at(s.box[0], B); s.sp.frame(k, B)
        for j, (a, b, q) in enumerate(s.bl): W = F[7] @ T(RT * .62 * math.cos(q), RT * .62 * math.sin(q), 1.40) @ R('x', swing * (1 if j % 2 else -1)); W = T(0, 0, fall[7] if fall else 0) @ W; a.hide_render = b.hide_render = s.o[7].hide_render; at(a, W); at(b, W @ T(0, 0, -1.02) @ S(1, 1, 1 + .5 * k))
        return F


# ---- a town -----------------------------------------------------------------------------------------------------------------
def cap(col, trim, feather=None):
    """A soft felt cap, a little to one side."""
    g = Geo(); g.add(lathe(smooth([(.61, .27), (.66, .33), (.78, .47), (.72, .62), (.40, .72), (0, .73)], 5), 44, .92), 'cloth', col, R('y', .10)); t = np.linspace(0, TAU, 48); g.add(tube(np.stack([.635 * np.cos(t), .585 * np.sin(t), .29 + .0635 * -np.cos(t)], 1), .058, 10, cap=False), 'cloth', trim); g.add(ball(.05, 10, 8), 'cloth', trim, T(.07, 0, .74))
    if feather: p = smooth([(.60, -.12, .38), (.78, .02, .72), (.98, .25, .98)], 8); g.add(tube(p, np.linspace(.02, .008, len(p)), 6), 'vinyl', feather); i = np.repeat(np.arange(2, len(p)), 8); g.add(spikes(p[i], np.tile([[.5, .1, -.4], [-.3, .4, .8]], (len(i) // 2, 1)) + RNG.normal(0, .12, (len(i), 3)), .20, .02), 'hair', feather)
    return g


def coif(col='#f6eedd', trim='#d9c9a8'):
    """A white cloth over the hair."""
    g = Geo(); v, f = ball(1, 48, 18, -.45, 1); q = v * [HA[0] * 1.07, HA[1] * 1.09, HA[2] * 1.12]; q[:, 2] = np.where(q[:, 1] < -.02, np.maximum(q[:, 2], .34 - .55 * np.clip(np.abs(q[:, 0]) - .42, 0, 1)), q[:, 2]); g.add((q, f), 'cloth', col); a = np.linspace(-1.2, 1.2, 25); g.add(tube(np.stack([.655 * np.sin(a), -.60 * np.cos(a), .35 - .28 * np.clip(np.abs(a) - .75, 0, 1)], 1), .035, 8), 'cloth', trim); return g


def straw(col='#e0bd6a', band='#b3402a'):
    g = Geo(); g.add(lathe(smooth([(.98, .30), (.95, .34), (.66, .36), (.60, .42), (.55, .62), (.38, .72), (0, .73)], 4), 44, .95), 'hair', col); t = np.linspace(0, TAU, 40); g.add(tube(np.stack([.62 * np.cos(t), .59 * np.sin(t), .42 + 0 * t], 1), .045, 8, cap=False), 'cloth', band); return g


def mason(shades=False, camera=False):
    """The man this is all the fault of. The same in every century."""
    t = tunic('#17808a', CREAM); t.add(rbox(.46, .05, .50, .02), 'leather', '#7a4a26', T(0, -.335, .56) @ R('x', -.06)); t.add(rbox(.30, .05, .20, .02), 'leather', '#8f5a30', T(0, -.375, .50) @ R('x', -.06)); w = Toy(skin=SK['tan'], eye='#7a5220', brow='#4a2a14', browk=.042, nose=1.12, torso=t, head=[hair_cap('#5a3217', 'curls'), cap(YEL, '#7a4a1c', '#17808a')], jaw=[beard('#5a3217', .13, .95)], legs={})
    if shades: w.wear(glasses(), 'head', T(0, .10, .40) @ R('x', -.55))
    if camera: w.wear(photo(), 'body', T(0, -.47, .60))
    return w


def glasses(col='#17130f'):
    g = Geo()
    for sd in (-1, 1): g.add(lathe(smooth([(0, .03), (.15, .02), (.17, 0)], 3), 26), 'gloss', '#17100c', T(sd * .22, -.60, .02) @ R('z', sd * .2) @ R('x', math.pi / 2)); g.add(tube([[sd * .38, -.55, .04], [sd * .64, -.10, .05]], .02, 6), 'vinyl', col)
    g.add(tube([[-.07, -.65, .04], [.07, -.65, .04]], .02, 6), 'vinyl', col); return g


def photo():
    g = Geo(); g.add(rbox(.34, .16, .22, .04), 'vinyl', '#26343a'); g.add(rbox(.12, .10, .06, .02), 'vinyl', '#26343a', T(0, 0, .13)); g.add(lathe(smooth([(.09, 0), (.09, .10), (.065, .11), (0, .08)], 3), 24), 'gloss', '#111417', T(0, -.08, 0) @ R('x', math.pi / 2)); a = np.linspace(-1.3, 1.3, 20); g.add(tube(np.stack([.30 * np.sin(a) * .8, .10 + .34 * np.cos(a * .6) * .5, .42 - .30 * np.abs(a) / 1.3 + .02], 1), .018, 6), 'leather', '#3a2418'); return g


def pisan(skin, hair, col, hat=None, woman=False, bearded=False, trim=CREAM, eye='#3b2413'):
    return Toy(skin=SK[skin], eye=eye, brow=hair, torso=robe(col, GOLD) if woman else tunic(col, trim), head=[hair_cap(hair, 'braid' if woman else 'curls')] + ([hat] if hat else []), jaw=[beard(hair, .15, .85)] if bearded else [], legs=None if woman else {})


def pisans():
    out = []
    for skin, hair, col, hat, w, bd in (('olive', '#2b1a10', '#b3402a', None, 1, 0), ('tan', '#5a2a14', '#2f6f9a', straw(), 0, 1), ('fair', '#8a4a1c', YEL, coif(), 1, 0), ('brown', '#1a0f0a', '#6d8f3a', cap('#b3402a', '#5d1c14'), 0, 0), ('dark', '#120a08', '#e8dcc6', cap('#2f6f9a', '#1c3f5c'), 0, 1), ('deep', '#170d09', '#c9582e', None, 1, 0), ('olive', '#4a4038', '#8e2f3a', coif('#e8d2a4'), 0, 1)): out.append(extra(SK[skin], robe(col, GOLD) if w else tunic(col, CREAM), ([] if hat else [hair_cap(hair, 'braid')]) + ([hat] if hat else []), [beard(hair, .15)] if bd else [], legs=not w))
    return out


def duomo(g, x, y, w=9.0, yaw=0.0, lit='#ffb45a'):
    """A striped marble front with rows of little arches."""
    M = T(x, y, 0) @ R('z', yaw); d = 6.0; h = 6.0; g.add(rbox(w, d, h, .08), 'stone', MARBLE[0], M @ T(0, d / 2, h / 2)); [g.add(rbox(w + .04, d, .16, .02), 'stone', SLATE, M @ T(0, d / 2 - .02, z)) for z in np.arange(.5, h, .85)]; v = np.array([[-w / 2, 0, h], [w / 2, 0, h], [0, 0, h + 2.6], [-w / 2, d, h], [w / 2, d, h], [0, d, h + 2.6]], float); g.add((v, np.array([[0, 1, 2, 2], [4, 3, 5, 5], [0, 2, 5, 3], [2, 1, 4, 5]])), 'stone', '#b4684a', M); [g.add(tube([[s_ * (w / 2 + .1), -.05, h - .05], [0, -.05, h + 2.68]], .13, 8), 'stone', MARBLE[2], M) for s_ in (-1, 1)]
    n = 7; q = w / n
    for row, z0 in enumerate((0.2, 3.3)):
        for i in range(n):
            cx = -w / 2 + q * (i + .5); zc = z0 + (1.7 if row == 0 else 1.3); t = np.linspace(0, math.pi, 12); g.add(tube(np.stack([cx + q * .46 * np.cos(t), 0 * t - .12, zc + q * .46 * np.sin(t)], 1), .08, 8), 'stone', MARBLE[2], M); g.add(tube([[cx - q / 2, -.12, z0], [cx - q / 2, -.12, zc]], .09, 8), 'stone', MARBLE[3], M)
            if (i + row) % 2 == 0: g.add(rbox(q * .42, .08, .95, .03), 'glow:window:5', lit, M @ T(cx, -.02, zc - .2))
    return g


def baptistery(g, x, y, r=3.0):
    h = 4.2; g.add(lathe([(r, 0), (r, h)], 48), 'stone', MARBLE[1], T(x, y, 0)); g.add(lathe(smooth([(r * 1.05, h - .1), (r * 1.02, h + .3), (r * .86, h + 1.7), (r * .5, h + 3.0), (0, h + 3.8)], 5), 48), 'vinyl', '#b4684a', T(x, y, 0)); g.add(ball(.22, 12, 8), 'gold', GOLD, T(x, y, h + 3.95)); n = 18
    for i in range(n):
        a = i / n * TAU; b = a + TAU / n / 2 - TAU / n / 2 * np.cos(np.linspace(0, math.pi, 10)); g.add(tube([[x + r * 1.02 * math.cos(a), y + r * 1.02 * math.sin(a), 0], [x + r * 1.02 * math.cos(a), y + r * 1.02 * math.sin(a), 2.3]], .09, 8), 'stone', MARBLE[2]); g.add(tube(np.stack([x + r * 1.02 * np.cos(b), y + r * 1.02 * np.sin(b), 2.35 + .5 * np.sin(np.linspace(0, math.pi, 10))], 1), .08, 8), 'stone', MARBLE[2])
    return g


def cypress(g, x, y, h=4.0): g.add(tube([[x, y, 0], [x, y, .8]], .12, 8), 'wood', '#6b4526'); g.add(lathe(smooth([(0, .5), (.42, .9), (.52, 1.7), (.36, h * .7), (0, h)], 5), 20), 'hair', '#3f6b34', T(x, y, 0), jitter=.1)


def bird():
    g = Geo().add((ball(1, 16, 10)[0] * [.13, .20, .12], ball(1, 16, 10)[1]), 'vinyl', '#8f9aa6').add(ball(.09, 14, 10), 'vinyl', '#5f7486', T(0, -.17, .13)).add(tube([[0, -.24, .12], [0, -.36, .09]], [.026, .006], 6), 'vinyl', '#e8a23a').add(tube([[0, .15, .02], [0, .36, .0]], [.07, .03], 8, flat=.35), 'vinyl', '#6b7886')
    for sd in (-1, 1): g.add(ball(.02, 8, 6), 'gloss', '#120c0a', T(sd * .07, -.22, .16)); g.add(tube([[sd * .05, -.02, -.10], [sd * .05, -.03, -.2]], .012, 5), 'vinyl', '#e8703a'); g.add((ball(1, 12, 8)[0] * [.04, .17, .09], ball(1, 12, 8)[1]), 'vinyl', '#75828f', T(sd * .12, .04, .02))
    return g


CONF = ('#f0c060', '#17808a', '#d8512c', '#f3e6c8')


class Town(Shot):
    """The square: lawn, the striped church, the round one with the dome."""
    def day(s, stops=DAWN, sun='#ffe0b0', e=3.4, at_=(-5, -5, 6), fill=240, far=True, flat=12): bpy.context.scene.view_settings.exposure = .1; sky(stops, 1.0, light=.55); lamp('SUN', at_, (0, 0, 0), sun, e, .03); lamp('AREA', (5, -6, 4), (0, 0, 2), '#6fd0e0', fill, 5); lamp('AREA', (-3, -6, 4), (0, -1, 1.5), '#ffe6c0', 260, 3); ground(GREEN, flat=flat, amp=.05); s.far() if far else None
    def night(s, far=True): sky(NIGHT, 1.7, stars=1.4, light=2.6); ground('#56803c', flat=14, amp=.05); lamp('SUN', (-5, -4, 6), (0, 0, 0), '#8fc8ff', 1.2, .05); s.far() if far else None
    def far(s): g = Geo(); duomo(g, -9.5, 17, 9, .25); baptistery(g, 9.6, 19, 3.2); [cypress(g, x, y, h) for x, y, h in ((-5.0, 22, 5), (-3.6, 23, 4.2), (5.4, 23, 5), (13.6, 17, 5.4), (-15, 15, 5))]; g.obj('far')


class Hook(Town):
    """The payoff first: the tower whips over on every kick, floors lit like a meter, the square dancing, and the man to blame."""
    last = False
    def build(s):
        s.night(); s.key = lamp('AREA', (-3.2, -8.4, 4.2), (-.7, -3.7, 1.4), '#ffe2c0', 420, 2.4); lamp('AREA', (-6, -4, 5), (0, 6, 6), '#ffd0a0', 1700, 5); s.rim = lamp('AREA', (6, 1, 5), (0, 6, 5), '#5fe0ee', 1100, 4); s.tw = Pisa(); s.dy, s.ni = dylan(), nick(); s.cr = Crowd(pisans(), box_spots(96, -7.2, 7.2, -1.9, 9, seed=3, avoid=((-3.6, 3.4, 2.6, 9),)), face=(0, -40)); s.w = mason(); s.beams = Beams([(-6.5, 11, .3), (-3.4, 13, .3), (4.6, 13, .3), (7.6, 11, .3)], ['#ffb45a', '#5fe0ee', '#ff7a4a'], 34, 2.4); s.conf = Confetti(560, ((-6, 6), (-5, 9), (0, 13)), CONF, size=.075)
    def frame(s, t, u):
        k = s.k; n = s.nod(); hit = s.b['hit']; q = s.t - hit; on = 1.0 if q > -.06 else (.45 if not s.last else .1); sw = math.sin(s.beat * math.pi); a = s.beat * TAU; s.cr.frame(s.beat, .7 + .5 * on, up=.5 + .5 * on); s.beams.frame(s.beat, k, .8 * on, .4); s.conf.o.hide_render = on < 1; s.conf.frame(s.t); s.rim.data.energy = 600 + 900 * k * on
        base = .115; whip = .10 * n; go = back(q / .30) if q > 0 else 0; lean = ((base + .02) * go + (.20 * math.exp(-q / .55) * math.sin(min(q, 1.4) * 5.2) if q > 0 else 0) if s.last else base + (.05 * math.exp(-q / .5) * math.cos(q * 9) if q > 0 else 0)) + whip * .35 * on
        F = s.tw.frame(T(-.9, 6.2, 0) @ S(.92), lean, whip * on, k * mix(.35, 1, on), swing=.55 * sw * on); top = F[8]
        for w, x, y in ((s.dy, -.85, -.4), (s.ni, .85, -.4)): p = P(top, np.array([x, y, 0.0])); up = .5 + .5 * n; w.pose(p[0], p[1], p[2] + .12 * n, tilt=lean + .1 * sw, squash=1 - .06 * n, hr=.15 * sw, L=(-.60, -.12, 1.15 + .2 * up), R_=(.60, -.12, 1.15 + .2 * (1 - up)), lid=.65, low=.5, brow=.7, mouth=(.5 + .4 * n, .95, 1))
        w = s.said('GO' if s.last else 'BASS', 1.6); q2 = back((s.t - w + .12) / .22) if s.t > w - .12 else 0; out = ease((s.z - s.t) / .45) if s.last else 1; q2 *= out; dance = 1.0 if s.last and s.t > w + .7 else 0; mo = s.talk(.8, .7)
        s.w.pose(-.80, -3.75, (.06 + .10 * dance * out) * n, yaw=.14 - .1 * q2, tilt=(.07 + .08 * dance * out) * sw, squash=1 - .06 * n + .05 * q2, hy=.05, hp=-.05 - .1 * q2, hr=(.08 + .08 * dance * out) * sw, L=mix(np.array([-.55, -.35, .72]), np.array([-.70, -.05, 1.24 + .1 * n]), q2), R_=mix(np.array([.58, -.35, 1.0 + .1 * n]), np.array([.70, .05, 1.30 + .1 * n]), q2), look=(.25, .1), lid=mix(.78, 1 - .3 * dance, q2) * s.blink(.35), low=.35, brow=.45 + .6 * q2 + .2 * mo[0], mouth=(max(mo[0], .9 * q2 * (s.t < w + .5), .5 * dance * out * (.5 + .5 * n)), mo[1], .9)); e = ease(1 - u) if s.last else ease(u); s.cam((.50 - .45 * e, -7.9 + .45 * e, 1.18), (.0, 0, 2.95), 25, focus=(-.7, -4.2, 1.5), f=3.0, shake=.6 * k * on)


class Party(Town):
    """One floor, a party on it, and a plumb line that says: straight."""
    n = 1
    def build(s):
        s.day(DUSK if s.n > 1 else DAWN, '#ffc890' if s.n > 1 else '#ffe0b0', 3.8, (-5, -5, 5)); s.tw = Pisa(s.n, lit=True, boxes=0); s.z0 = G0 + G1 * (s.n - 1); s.sp = Speakers(); s.bx = []; r = .60 if s.n == 1 else .66; b, M = cabinet(r); b = b.mesh('box'); s.M = M; s.r = r
        for x, z in ((-1.55, 0), (1.55, 0)) if s.n == 1 else ((-1.6, 0), (1.6, 0), (-1.6, 1.98), (1.6, 1.98)): s.bx.append((put(b), T(x, .1, z))); s.sp.add(np.eye(4), r)
        s.cr = Crowd(pisans(), ring_spots(7 if s.n == 1 else 9, 0, 0, .3, 1.9, seed=4 + s.n, gap=.78, avoid=((-3, -.8, -1.2, 3), (.8, 3, -1.2, 3))), face=(0, -40)); s.fl = Crowd(pisans(), box_spots(16 if s.n == 1 else 30, -5.5, 5.5, 1.2, 9, seed=8, avoid=((-3.0, 4.2, 1.0, 9),)), face=(0, 4)); s.w = mason(); s.line = Geo().add(tube([[0, 0, 0], [0, 0, -1]], .014, 6), 'hair', '#f3e6c8').obj('line'); s.bob = Geo().add(lathe(smooth([(0, .05), (.07, .02), (.09, -.08), (0, -.28)], 4), 20), 'gold', GOLD).obj('bob'); pole = Geo().add(tube([[0, 0, -.12], [0, 0, .62]], .028, 8), 'wood', '#a9682f'); s.w.hold('R', pole, R('x', .2)); s.gal = pisan('olive', '#2b1a10', '#b3402a', woman=True); s.dust = Dust(26, '#efe0c4', .22); s.conf = Confetti(150 * s.n, ((-4, 4), (-2, 7), (0, 8)), CONF, size=.065)
    def frame(s, t, u):
        k = s.k; n = s.nod(); sw = math.sin(s.beat * math.pi); q = t / .34; fall = [0] * s.n; fall[-1] = 5.5 * (1 - min(1, q)) ** 1 * (1 + min(1, q)) if q < 1 else .10 * math.exp(-(q - 1) * 3) * abs(math.sin((q - 1) * 5)); root = T(.55, 4.1, 0); F = s.tw.frame(root, 0, 0, k, fall=fall); W = root @ T(0, 0, s.z0 + fall[-1]); s.conf.frame(s.t)
        for i, (o, m) in enumerate(s.bx): D = 2.5 * (1 - ease((t - .10 - .06 * i) / .34)); Q = W @ m @ T(0, 0, D + .04 * n); at(o, Q); a, b, _, r = s.sp.p[i]; s.sp.p[i] = (a, b, Q @ s.M, r)
        s.sp.frame(k)
        for p in s.cr.p:
            if 'lx' not in p: p['lx'], p['ly'] = p['x'], p['y']
            p['x'], p['y'], p['z'] = p['lx'] + root[0, 3], p['ly'] + root[1, 3] - .3, W[2, 3] + 1.5 * (1 - ease((t - .15) / .35))
        s.cr.frame(s.beat, 1.1); s.fl.frame(s.beat, .9); s.dust.frame([(.55 + 3.0 * math.cos(a), 4.1 + 3.0 * math.sin(a), s.z0 - (G0 if s.n == 1 else G1) + .2 + .5 * (q - 1), (.45 + .3 * (q - 1)) * max(0, 1 - (q - 1) / 2)) for a in np.linspace(0, TAU, 26, endpoint=False)] if 1 < q < 3 else [])
        w = s.said('STRAIGHT', 1.8); y = back((s.t - w + .1) / .22) if s.t > w - .1 else 0; hand_ = np.array([.42, -.52, 1.18]); s.w.pose(-.95, -1.7, .05 * n, yaw=.30, tilt=.06 * sw, squash=1 - .05 * n, hy=.25 * (1 - y), hr=.06 * sw, L=mix(np.array([-.5, -.4, .7]), np.array([-.66, -.25, 1.25]), y), R_=hand_, hr_='fist', hl='open', lid=mix(.48, .8, y) * s.blink(.3), low=mix(.1, .6, y), slant=.2 * (1 - y), brow=mix(.0, .8, y), look=(.5 * (1 - y), .0), mouth=(mix(.05, .75, y), mix(.3, .95, y), mix(.2, 1, y)))
        tip = P(s.w.B @ T(*s.w.reach(1, hand_)[2]), np.array([.12, -.55, .30])); a, e, h = s.w.reach(1, hand_); d = unit(h - e * .8 - a * .2); tip = P(s.w.B @ T(*h) @ frame_to(d, (0, -1, .2)) @ R('x', .2), np.array([0, 0, .60])); L = .60; sg = .10 * math.exp(-t * 1.5) * math.sin(t * 9); at(s.line, T(*tip) @ R('y', sg) @ S(1, 1, L)); at(s.bob, T(*tip) @ R('y', sg) @ T(0, 0, -L))
        s.gal.pose(1.62, -.9, .12 * n, yaw=-.25, tilt=-.12 * sw, squash=1 - .07 * n, hr=-.16 * sw, L=(-.60, -.15, 1.25 + .1 * n), R_=(.60, -.15, 1.25 + .1 * n), lid=.6 * s.blink(.8), low=.6, brow=.6, mouth=(.55 + .3 * n, .95, 1)); e = ease(u); H = 0 if s.n == 1 else .62; s.cam((.35 - .5 * e, -6.3 - 1.0 * H + .3 * e, 1.5), (.05, 0, 2.15 + .55 * H), 25, focus=(-.6, -1.9, 1.5), f=3.4, shake=.5 * k + 2.6 * math.exp(-abs(t - .34) / .08))


class Party2(Party):
    n = 2


class Shove(Town):
    """On the roof of floor three. He only wanted some room."""
    def build(s):
        s.day(DUSK, '#ffbe84', 4.0, (-5, -4, 4.2), far=False); [setattr(o, 'location', (0, 0, -8.5)) for o in bpy.data.objects if o.name.startswith('ground')]; g = Geo(); duomo(g, -7.5, 15, 9, .3); baptistery(g, 8.4, 16, 3.2); [house(g, x, y, 3, 3, h, yaw=w) for x, y, h, w in ((-1.6, 24, 6.2, .1), (2.2, 25, 7.4, -.1), (-14, 20, 7, .3), (15, 20, 7.4, -.3))]; [cypress(g, x, y, 7) for x, y in ((-3.6, 20), (4.6, 21))]; o = g.obj('town'); at(o, T(0, 0, -7.2)); s.tw = Pisa(3, lit=True, boxes=0); s.zr = G0 + 2 * G1; b, M = cabinet(.60); b = b.mesh('box'); s.M = M; s.sp = Speakers(); s.bx = [(put(b), x0, x1, y, z) for x0, x1, y, z in ((-1.75, .32, .3, 0), (1.72, 1.98, .3, 0), (1.72, 1.98, .3, 1.82), (-1.75, .32, .3, 1.82))]; [s.sp.add(np.eye(4), .60) for _ in s.bx]; s.w = mason(); s.p_ = [pisan('dark', '#120a08', '#e8dcc6', cap('#2f6f9a', '#1c3f5c'), bearded=True), pisan('fair', '#8a4a1c', YEL, coif(), woman=True), pisan('brown', '#1a0f0a', '#6d8f3a')]; s.cup = Geo(); amphora(s.cup, 0, 0, .8, '#b3402a', '#f3e6c8'); s.jar = s.cup.obj('jar')
    def frame(s, t, u):
        k = s.k; n = s.nod(); sw = math.sin(s.beat * math.pi); w = s.said('PUSHES', 1.2); w2 = s.said('SIDE', 2.2) - .05; push = ease((s.t - w + .10) / max(.3, w2 - w + .05)); q = max(0, s.t - w2); lean = .23 * back(q / .30) + .03 * math.exp(-q * 3) * math.sin(q * 16) if q else 0; root = T(0, .9, -s.zr) @ T(RT, 0, 0) @ R('y', lean) @ T(-RT, 0, 0); s.tw.frame(root, 0, 0, k); D = root @ T(0, 0, s.zr); sl = min(.75, 2.2 * q * q) if q else 0
        for i, (o, x0, x1, y, z) in enumerate(s.bx): Q = D @ T(mix(x0, x1, push) + (.05 * math.sin(s.t * 40) * (0 < push < 1)), y, z); at(o, Q); a, b, _, r = s.sp.p[i]; s.sp.p[i] = (a, b, Q @ s.M, r)
        s.sp.frame(k); pos = lambda x, y: P(D, np.array([x, y, 0.0])); busy = 0 < push < 1; o_ = ease(q / .15); x = mix(-2.35, -.72, push) + .25 * o_ + (0 if not q else sl * .5); p = pos(x, mix(-.55, -1.75, ease(q / .3)))
        s.w.pose(p[0], p[1] - .25, p[2] + .03 * n, yaw=mix(1.15, .15, o_), lean=mix(-.34 if busy else -.1, .0, o_), tilt=mix(0, -.12, o_) + lean, squash=1 - .04 * n, L=mix(np.array([-.25, -.62, 1.0]), np.array([-.72, -.05, 1.1]), o_), R_=mix(np.array([.25, -.62, 1.05]), np.array([.72, -.05, 1.0]), o_), step=(s.t * 2.6) % 1 + .001 if busy else 0, lid=mix(.45, 1, o_), slant=.3 * (1 - o_), brow=mix(-.1, 1, o_), tilt_b=mix(.5, -1, o_), look=(mix(.3, .7 * math.sin(q * 6), o_), 0), mouth=(mix(.25, .30, o_), mix(1, .9, o_), mix(.3, -.9, o_)), hy=mix(-.3, 0, o_))
        for i, (a, x, y) in enumerate(zip(s.p_, (-1.55, .75, 1.75), (-.35, -1.25, -.55))):
            xx = min(2.35, x + sl * (1.0 - .15 * i)); p = pos(xx, y); fl = ease(q / .2); a.pose(p[0], p[1], p[2] + .14 * n * (1 - fl), yaw=-.2 * x * (1 - fl), tilt=.12 * sw * (1 - fl) - .22 * fl + lean + .08 * math.sin(q * 20 + i) * fl, squash=1 - .06 * n, L=mix(np.array([-.6, -.15, 1.25]), np.array([-.74, 0, 1.2 + .15 * math.sin(q * 24)]), fl), R_=mix(np.array([.6, -.15, 1.25]), np.array([.74, 0, .9 - .15 * math.sin(q * 24)]), fl), lid=mix(.55, 1, fl) , low=.5 * (1 - fl), brow=mix(.5, 1, fl), tilt_b=-fl, mouth=(mix(.6, .75, fl), mix(.95, .5, fl), mix(1, -.6, fl)), step=.2 * fl, look=(0, 0))
        p = pos(min(2.4, -.2 + 3.4 * q * q), -1.35); at(s.jar, T(*p) @ R('y', lean + min(1.5, 5 * q) + max(0, 9 * q * q))); e = ease(u); cx = .75 * o_; s.cam((.2 - .3 * e + cx, -7.5 + .3 * e, 2.05), (cx, 0, 1.55), 25, focus=(cx, -1.4, 1.2), f=3.4, roll=-.02 * o_, shake=.6 * k + 3.2 * math.exp(-q / .12) * (q > 0))


class Wait(Town):
    """Almost a hundred years, in one stare."""
    def build(s):
        s.day(NOON, '#fff0d0', 3.6, (-5, -5, 6)); s.sun = next(o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN'); s.tw = Pisa(3, lit=False, boxes=2); g = Geo(); g.add(rbox(1.0, .8, .78, .06), 'stone', MARBLE[1], T(-1.62, -1.55, .39)); [g.add(rbox(1.1, .9, .7, .06), 'stone', MARBLE[i % 4], T(x, y, z) @ R('z', a)) for i, (x, y, z, a) in enumerate(((3.6, .6, .35, .3), (4.7, 1.4, .35, -.2), (4.0, 1.0, 1.05, .1), (-4.2, 2.2, .35, .5)))]; [g.add(tube([[x, 1.2, 0], [x + .1, 1.6, 4.6]], .07, 8), 'wood', '#a9682f') for x in (-3.0, -1.6)]; [g.add(tube([[-3.3, 1.3 + .08 * z, z], [-1.2, 1.3 + .08 * z, z]], .05, 8), 'wood', '#8a5428') for z in np.arange(.6, 4.6, .55)]; g.obj('site'); s.w = mason(); s.snow = Dust(90, '#ffffff', .9); r = np.random.default_rng(3); s.sn = r.uniform(0, 1, (90, 4)); s.white = ground('#f2f6f8', flat=12, amp=.05); s.leaves = Confetti(130, ((-4, 4), (-3, 5), (0, 7)), ('#d9792a', '#b3402a', '#e3a92f', '#8a5428'), size=.085); s.ivy = []
        for i in range(26):
            a = r.uniform(-2.9, -.25); L = r.uniform(1.4, 4.2); z = np.linspace(0, 1, 16); an = a + .18 * np.sin(z * 9 + i) + .1 * z * r.normal(); v = Geo(); p = np.stack([RT * 1.07 * np.cos(an), RT * 1.07 * np.sin(an), z * L], 1); v.add(tube(p, .035, 6), 'wood', '#5b6b2c'); m = np.repeat(np.arange(1, 16), 6)
            for j in m: d = unit(np.array([math.cos(an[j]), math.sin(an[j]), 0]) + r.normal(0, .5, 3)); v.add((ball(1, 8, 5)[0] * [.12, .10, .03], ball(1, 8, 5)[1]), 'vinyl', '#4e7a34', T(*(p[j] + r.normal(0, .08, 3) + d * .05)) @ frame_to(d), jitter=.25)
            s.ivy.append((v.obj('ivy'), r.uniform(0, .45)))
        s.bird = bird().obj('bird')
    def frame(s, t, u):
        a = -1.15 + 2.3 * ((u * 2.0) % 1); L = (7 * math.sin(a), -5, 5.2 * math.cos(a) + 1); at(s.sun, T(*L) @ frame_to(L)); root = T(.25, 5.4, 0); F = s.tw.frame(root, .12, 0, 0); win = .30 < u < .64
        for o, d in s.ivy: at(o, F[0] @ S(1, 1, max(.02, ease((u - d) / .5))))
        s.white.location.z = 0.0 if win else -3; s.white.hide_render = not win; s.snow.frame([(-3.5 + 7 * q[0] + .3 * math.sin(s.t * 3 + q[3] * 9), -3.5 + 8 * q[1], (q[2] * 7 - s.t * 2.6 * (1 + q[3])) % 7, .035 + .04 * q[3]) for q in s.sn] if win else []); s.leaves.o.hide_render = u < .64; s.leaves.frame(s.t)
        y = ease(u * 1.1); tp = math.sin(s.t * 5) * .04; s.w.pose(-.80, -1.75, 0, yaw=.32, lean=.02, tilt=-.12, squash=1 - .02 * y, hy=.12, hr=-.14, hp=.06, L=(-.52, -.42, .86), R_=(.20, -.62, .98 + tp), hr_='point', hl='open', lid=mix(.72, .34, y) * s.blink(.05), brow=mix(.3, -.2, y), tilt_b=mix(-.2, -.8, y), look=(.65, .15), mouth=(0, .35, mix(-.1, -.7, y))); J = s.w.H @ T(0, 0, -.3) @ S(1 + .22 * y, 1 + .15 * y, 1 + 2.6 * y) @ T(0, 0, .3); at(s.w.jaw, J); hx = P(s.w.H, np.array([-.05, .02, .74])); b = ease((u - .5) / .12); at(s.bird, T(hx[0] + 2.5 * (1 - b), hx[1], hx[2] + .16 + 2 * (1 - b) + .02 * math.sin(s.t * 8)) @ R('z', .5 + .5 * math.sin(s.t * 3)))
        s.cam((.30 - .3 * ease(u), -5.75, 1.45), (.05, 0, 2.25), 25, focus=(-.7, -2.0, 1.5), f=3.2)


class Crooked(Town):
    """Up it goes again, bent the other way, a floor a beat, and he bends with it."""
    def build(s):
        s.day(DUSK, '#ffc890', 4.0, (-5, -5, 4.6)); s.tw = Pisa(8, lit=True); s.w = mason(); s.cr = Crowd(pisans(), box_spots(46, -6.5, 6.5, -.4, 8, seed=9, avoid=((-3.6, 4.4, 2.2, 8),)), face=(.4, 5)); s.dust = Dust(24, '#efe0c4', .22); s.gal = pisan('deep', '#170d09', '#c9582e', woman=True)
    def times(s): b = cues.beats_in(s.p, s.b, every=1); return b[:5] if len(b) >= 5 else [s.a + .3 + i * s.per for i in range(5)]
    def frame(s, t, u):
        k = s.k; n = s.nod(); sw = math.sin(s.beat * math.pi); B = s.times(); q = [(s.t - b + .30) / .30 for b in B]; fall = [0, 0, 0] + [99 if x <= 0 else 7 * (1 - x * x) if x < 1 else 0 for x in q]; F = s.tw.frame(T(-.15, 6.0, 0), .20, 0, k, fall=fall); F2 = s.tw.floors(T(-.15, 6.0, 0), .20); hit = max([math.exp(-(s.t - b) / .08) for b in B if b <= s.t] or [0]); i = max([j for j, b in enumerate(B) if b <= s.t] or [-1])
        if i >= 0: c = F2[3 + i]; ph = (s.t - B[i]) / .4; s.dust.frame([(*P(c, np.array([(RT + .3 + .5 * ph) * math.cos(a), (RT + .3 + .5 * ph) * math.sin(a), .05])), .42 * max(0, 1 - ph)) for a in np.linspace(0, TAU, 24, endpoint=False)] if ph < 1 else [])
        else: s.dust.frame([])
        s.cr.frame(s.beat, 1.0); w = s.said('REAL', 2.4); y = back((s.t - w + .22) / .22) if s.t > w - .22 else 0; m = ease(u * 1.6); s.w.pose(-.85, -3.0, .04 * n, yaw=mix(.4, .05, y), tilt=mix(.14, -.20, m) * (1 - .5 * y), squash=1 - .05 * n, hr=mix(.18, -.26, m) * (1 - .7 * y), hy=mix(.3, 0, y), hp=-.08, L=mix(np.array([-.62, -.3, .9]), np.array([-.55, -.4, .8]), y), R_=mix(np.array([.55, -.45, 1.22]), np.array([.60, -.30, 1.36]), y), hr_='point', lid=mix(.6, 1, y) * s.blink(.4), low=.3, brow=mix(.2, 1, y), look=(mix(.6, 0, y), mix(.4, 0, y)), mouth=(max(.08 + .2 * n, .85 * y * (s.t < w + .5)), mix(.6, .95, y), mix(.5, 1, y))); s.gal.pose(1.35, -1.9, .12 * n, yaw=-.2, tilt=-.12 * sw, squash=1 - .06 * n, hr=-.14 * sw, L=(-.6, -.15, 1.25 + .1 * n), R_=(.6, -.15, 1.25 + .1 * n), lid=.6, low=.6, brow=.6, mouth=(.6 + .3 * n, .95, 1)); e = ease(u); s.cam((.55 - .6 * e, -8.0 + .4 * e, 1.25), (0, 0, 2.95), 25, focus=(-.7, -3.2, 1.5), f=3.2, shake=.5 * k + 2.4 * hit)


class Bells(Town):
    """The bell chamber at dusk: seven of them, all with a cone inside, and one rope."""
    loud = False
    def build(s):
        bpy.context.scene.view_settings.exposure = -.15; sky(NIGHT if s.loud else DUSK, 1.6 if s.loud else .9, stars=1.4 if s.loud else 0, light=2.2 if s.loud else .55); lamp('SUN', (-5, -4, 4), (0, 0, 1), '#a8d0ff' if s.loud else '#ffb878', 1.6 if s.loud else 3.0, .04); s.key = lamp('AREA', (-2.4, -5, 3.6), (0, 0, 1.6), '#ffe0c0', 230, 2.4); s.rim = lamp('AREA', (3, 2.6, 2.4), (0, 0, 2), '#5fe0ee', 420, 2); lamp('AREA', (0, -3.6, .3), (0, .4, 3), '#ffc890', 110, 2); g = Geo(); rr = np.random.default_rng(2); [g.add(rbox(.98, .98, .2, .03), 'stone', MARBLE[rr.integers(4)], T(-6 + i, -4 + j, -.1), jitter=.06) for i in range(13) for j in range(7)]
        for i in range(6):                           # arches behind, the sky through them
            x = -5.0 + 2.0 * i; g.add(tube([[x, 2.6, 0], [x, 2.6, 2.9]], .22, 14), 'stone', MARBLE[i % 4]); g.add(rbox(.6, .6, .22, .04), 'stone', MARBLE[2], T(x, 2.6, 2.95)); g.add(rbox(.6, .6, .22, .04), 'stone', MARBLE[2], T(x, 2.6, .1)); q = np.linspace(0, math.pi, 14); g.add(tube(np.stack([x + 1 - .98 * np.cos(q), 2.6 + 0 * q, 3.05 + .95 * np.sin(q)], 1), .19, 10), 'stone', MARBLE[(i + 1) % 4])
        g.add(rbox(14, .7, 2.6, .05), 'stone', MARBLE[1], T(0, 2.75, 5.45)); g.add(rbox(14, .1, .18, .02), 'stone', SLATE, T(0, 2.36, 4.5)); g.add(rbox(7.6, .30, .30, .05), 'wood', '#8a5428', T(0, .5, 4.15)); g.add(rbox(7.6, .26, .26, .05), 'wood', '#6b3f1c', T(0, .5, 5.75)); [g.add(tube([[x, .5, 4.2], [x, .5, 7]], .09, 8), 'wood', '#6b3f1c') for x in (-2.9, 2.9)]; g.obj('chamber'); s.bl = []
        for x, z, r in ((-1.62, 4.05, .62), (-.52, 4.05, .52), (.50, 4.05, .47), (1.42, 4.05, .42), (-1.02, 5.65, .40), (.0, 5.65, .36), (.95, 5.65, .32)): a, b = bell(r); s.bl.append((a.obj('bell'), b.obj('cone'), x, z, r)); 
        s.w = mason(); s.rope = Dyn(lambda a, b: [(tube(np.linspace(np.array(a), np.array(b), 9), .045, 8), 'hair', '#e6cf9c')], (0, 0, 0), (0, 0, 1)); s.rope2 = [Dyn(lambda a, b: [(tube(np.linspace(np.array(a), np.array(b), 5), .018, 6), 'hair', '#e6cf9c')], (0, 0, 0), (0, 0, 1)) for _ in s.bl]; s.bird = [bird().obj('bird') for _ in range(2)]
        if s.loud: s.beams = Beams([(-3.6, 7, -3), (-1.2, 8, -3), (1.2, 8, -3), (3.6, 7, -3)], ['#ffb45a', '#5fe0ee', '#ff7a4a'], 26, 2.2); s.conf = Confetti(320, ((-3.4, 3.4), (-3, 3), (0, 6)), CONF, size=.055); s.dy, s.ni = dylan(), nick(); t = np.linspace(0, TAU, 56); s.rings = [put(m) for m in [Geo().add(tube(np.stack([np.cos(t), np.sin(t), 0 * t], 1), .035, 8, cap=False), 'puff:ring', '#ffd79a').mesh('ring')] * 7]; me = s.rings[0].data; a = me.attributes.new('fade', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', np.ones(len(me.vertices) * 3, 'f4')); [setattr(o, 'visible_shadow', False) for o in s.rings]
    def ringing(s, sw, k):
        for i, (a, b, x, z, r) in enumerate(s.bl): W = T(x, .5, z) @ R('x', -.34 + sw * (.62 if i % 2 else -.62) * (1 + .12 * i)); at(a, W); at(b, W @ T(0, 0, -1.62 * r) @ S(1, 1, 1 + .5 * k)); s.rope2[i].set((x, .5, z + .05), (x * .55, .5, 5.75 if i < 4 else 6.8))
    def frame(s, t, u):
        up = ease((u - .45) / .3); breath = .015 * math.sin(s.t * 3); s.ringing(.05 * math.sin(s.t * 2.2), 0); hand_ = np.array([.40, -.30, 1.42 + .05 * up]); s.w.pose(-.05, -1.35, 0, yaw=.02, squash=1 + breath + .03 * up, tilt=-.04, hp=-.10, hr=.05, L=(-.10, -.66, 1.18), hl='point', R_=hand_, hr_='fist', lid=mix(.7, .95, up) * s.blink(.45), low=.35, slant=.25 * (1 - up), brow=mix(.2, .8, up), look=(mix(.5 * math.sin(t * 2.4), 0, up), mix(.6, 0, up)), mouth=(.02, mix(.3, .8, up), mix(.4, 1, up))); h = P(s.w.B, s.w.reach(1, hand_)[2]); s.rope.set((h[0], h[1], h[2] - .5), (.5, .45, 5.9)); [at(b, T(x, -.1, .24) @ R('z', a + .4 * math.sin(s.t * 2 + a))) for b, x, a in zip(s.bird, (-1.7, 1.75), (.6, -.7))]; e = ease(u); s.key.data.energy = 230 - 60 * e; s.cam((.12, -5.2 + .75 * e, 1.15), (0, 0, 2.42 - .10 * e), 25, focus=(0, -1.6, 1.6), f=2.6)


class Ring(Bells):
    """The drop. All of them."""
    loud = True
    def frame(s, t, u):
        k = s.k; n = s.nod(); a = s.beat * math.pi; sw = math.sin(a + .5); on = min(1, t / .10); s.ringing(sw * on, k); s.beams.frame(s.beat, k, 1.2, .5); s.conf.frame(s.t, burst=(t, (0, .5, 4))); s.rim.data.energy = 350 + 700 * k; y = .55 + .55 * math.sin(a + 1.1); hand_ = np.array([.16, -.34, 1.50]); s.w.pose(.02 + .12 * sw, -1.35, max(0, y), yaw=.08 * sw, tilt=.16 * sw, squash=1 + .07 * math.cos(a + 1.1), hp=-.12, hr=.14 * sw, L=(-.16, -.34, 1.40), hl='fist', R_=hand_, hr_='fist', lid=1, low=.2, brow=1, mouth=(.85, .95, 1), step=.15 + .1 * sw, look=(0, 0)); h = P(s.w.B, s.w.reach(1, hand_)[2]); s.rope.set((h[0], h[1], h[2] - .7), (.3, .45, 6.1))
        for w, x in ((s.dy, -1.55), (s.ni, 1.60)): w.pose(x, -.45, .14 * n, yaw=-.12 * x, tilt=.12 * sw, squash=1 - .08 * n, hr=.16 * sw, L=(-.62, -.1, 1.28 + .08 * n), R_=(.62, -.1, 1.28 + .08 * n), lid=.6, low=.6, brow=.8, mouth=(.6 + .35 * n, .95, 1))
        [at(b, T(x * (1 + 1.6 * t), .8 + t, .8 + 4.5 * t) @ R('z', a_) @ R('y', .6 * math.sin(s.t * 40))) for b, x, a_ in zip(s.bird, (-1.7, 1.75), (2.4, -2.4))]; level('puff:ring', .30)
        for i, (o, (_, _, x, z, r)) in enumerate(zip(s.rings, s.bl)): q = (s.beat + .5 * (i % 2)) % 1; at(o, T(x, .3, z - 1.1 * r) @ R('x', 1.2) @ S(r * (1.1 + 1.7 * q))); o.hide_render = q > .82
        e = ease(u); s.cam((.35 - .7 * e, -4.75 + .2 * e, 1.05), (0, 0, 2.45), 24, focus=(0, -1.6, 1.6), f=3.0, roll=.05 * sw, shake=1.6 * k + 2.5 * math.exp(-t / .1))


class Hold(Town):
    """It comes over, and everybody gets a shoulder under it."""
    def build(s):
        s.night(far=False); g = Geo(); duomo(g, 8.5, 19, 9, -.3); [cypress(g, x, y, 5) for x, y in ((3.4, 21), (13.5, 15), (-7, 20))]; g.obj('far'); lamp('AREA', (4.6, -5.5, 4.2), (1, 0, 1.4), '#ffdcb4', 760, 3); lamp('AREA', (-4, -5, 5), (-1, 3, 4), '#ffd0a0', 700, 4); s.rim = lamp('AREA', (6, 6, 5), (1, 2, 2), '#5fe0ee', 700, 3); s.tw = Pisa(8, boxes=0); r = np.random.default_rng(6); ks = pisans(); s.push = [([put(m) for m in ks[i % 7]], q, y, r.uniform(0, 1), i) for i, (q, y) in enumerate([(j * .72 + r.normal(0, .05), .15 + .85 * i_ + r.normal(0, .06)) for i_ in range(4) for j in range(4)])]; s.w = mason(); s.p_ = [pisan('dark', '#120a08', '#e8dcc6', cap('#2f6f9a', '#1c3f5c'), bearded=True), pisan('olive', '#2b1a10', '#b3402a', woman=True)]; s.dy, s.ni = dylan(), nick(); s.beams = Beams([(3.0, 13, .3), (7.0, 12, .3)], ['#ffb45a', '#5fe0ee'], 34, 2.4); s.conf = Confetti(260, ((-4, 5), (-3, 7), (0, 9)), CONF, size=.065); s.dust = Dust(16, '#d6c79a', .14)
    def frame(s, t, u):
        k = s.k; n = s.nod(); hold = ease((s.t - s.said('HOLD', 1.2) + .15) / .25); lean = .17 + .07 * ease(t / .9) * (1 - .55 * hold) + .035 * n; root = T(-2.75, 3.2, 0); F = s.tw.frame(root, lean, .06 * n, k, swing=.5 * math.sin(s.beat * math.pi)); s.beams.frame(s.beat, k, .9, .4); s.conf.frame(s.t); s.rim.data.energy = 400 + 600 * k; dn = .10 * n * hold; wx = lambda z: root[0, 3] + RT * 1.05 + z * math.tan(lean)
        for o, dx, y, ph, i in s.push:
            q = ease((t - .30 * ph - .03 * i) / .40); x = mix(4.6 + dx, wx(2.0) + .42 + dx, q); run = 0 < q < 1; W = T(x, y, .14 * abs(math.sin(s.t * 13 + i)) * run) @ R('z', -1.45) @ R('x', .30 - .10 * dn) @ S(1, 1, 1 - .8 * dn); at(o[0], W); [at(o[1 + j], W @ T(sd * .36, 0, .93) @ R('y', sd * .12) @ R('x', .75 + .3 * dn)) for j, sd in enumerate((-1, 1))]
        q = ease((t + .06) / .40); x = wx(1.8) + .52; s.w.pose(mix(4.2, x, q), -1.05, -.02, yaw=-.95, lean=-.22, tilt=.05, squash=1 - .9 * dn, L=(-.45, -.45, 1.22), R_=(.10, -.68, 1.20), lid=mix(.9, .16, hold * n), slant=.5, brow=mix(.9, -.3, hold), tilt_b=.9, mouth=(.55, 1, -.75), hy=.62, look=(.3, 0), step=(s.t * 2.4) % 1 + .001 if q < 1 else 0)
        for i, (a, dx, y) in enumerate(zip(s.p_, (1.62, 2.55), (-.75, -1.25))): q = ease((t - .04 - .12 * i) / .42); a.pose(mix(4.9 + i, x + dx, q), y, .10 * abs(math.sin(s.t * 13 + i)) * (q < 1), yaw=-.85, lean=-.20, squash=1 - .8 * dn, L=(-.35, -.55, 1.15), R_=(.25, -.62, 1.12), lid=(1, .7)[i], brow=(1, .4)[i], tilt_b=(-1, .6)[i], mouth=((.75, .5, -.5), (.5, 1, .3))[i], hy=.5, step=(s.t * 2.4 + .4) % 1 + .001 if q < 1 else 0)
        for w_, x_, y_ in ((s.dy, 2.1, 7.5), (s.ni, 3.6, 7.8)): w_.pose(x_, y_, .2 * n, L=(-.6, -.1, 1.3), R_=(.6, -.1, 1.3), mouth=(.8, 1, 1), brow=.8)
        s.dust.frame([(x + .6 + .25 * i, -1.0 + .1 * (i % 4), .10, .22 * (1 - (s.t * 3 + i * .3) % 1)) for i in range(16)] if t < .9 else []); e = ease(u); s.cam((.9 - .3 * e, -6.9 + .5 * e, 1.15), (.35, 0, 2.55), 25, focus=(.6, -1.2, 1.4), f=3.4, roll=.02, shake=.9 * k)


def tourist(skin, hair, col, hat=None, woman=False, shades=True):
    t = tunic(col, '#ffffff', rope=col); w = Toy(skin=SK[skin], eye='#3b2413', brow=hair, torso=t, head=[hair_cap(hair, 'long' if woman else 'curls')] + ([hat] if hat else []), legs={}, sleeve=('cloth', rgb(col)))
    if shades: w.wear(glasses(), 'head', T(0, .10, .40) @ R('x', -.55))
    return w


class Today(Town):
    """Noon, a lawn, and that pose."""
    def build(s):
        s.day(NOON, '#fff4dc', 4.2, (-5, -5, 7)); s.tw = Pisa(8, lit=False, worn=True, boxes=0); s.t_ = [tourist('olive', '#2b1a10', '#f0c060', straw(), woman=True), tourist('dark', '#120a08', '#d8512c'), tourist('fair', '#8a4a1c', '#7fc4d8', None, True), tourist('brown', '#1a0f0a', '#f3e6c8', cap('#17808a', '#0f5058'))]; s.ph = tourist('olive', '#4a4038', '#6d8f3a', cap('#d8512c', '#8e2f1a')); s.ph.wear(Geo().add(rbox(.24, .04, .44, .03), 'gloss', '#17130f').add(rbox(.21, .01, .40, .004), 'glow:phone:1', '#bfe6f0', T(0, -.024, 0)).add(rbox(.21, .01, .40, .004), 'gloss', '#26343a', T(0, .024, 0)), 'body', T(0, -.72, 1.26) @ R('z', math.pi)); s.bird = bird().obj('bird')
    def frame(s, t, u):
        s.tw.frame(T(-1.05, 9.0, 0), .125 + .004 * math.sin(s.t * 3), 0, 0); w = s.said('PHOTO', 1.7); q = ease((s.t - w + .1) / .25); st = .02 * math.sin(s.t * 23)
        for i, (a, x, y) in enumerate(zip(s.t_, (.42, 1.95, 3.15, 4.2), (-1.2, .5, 3.0, 5.4))): a.pose(x + st * .3, y, 0, yaw=-.55, lean=-.12, tilt=.04, L=(-.55, -.48, 1.24 + st), R_=(-.12, -.68, 1.12 + st), roll=(0, 0), lid=(.9, .5, .8, .6)[i] * s.blink(.2 * i), brow=(.5, -.2, .6, .2)[i], tilt_b=(-.4, .8, 0, .5)[i], low=.2, mouth=((mix(.25, .05, q), .95, mix(.9, -.7, q)), (.3, 1, -.5), (.3, .9, .8), (.15, .6, .2))[i], hy=mix(.45, .30, q), look=(mix(-.1, .2, q), 0), step=.16)
        s.ph.pose(-1.55, -.9, 0, yaw=1.95, L=(-.20, -.62, 1.22), R_=(.20, -.62, 1.22), hl='fist', hr_='fist', hp=-.05, lean=.08, lid=.6, brow=.4, mouth=(.3, .95, .9)); at(s.bird, T(3.0 - 2.4 * u, 6, 7.4 + .4 * math.sin(s.t * 3)) @ R('z', -1.6)); e = ease(u); s.cam((.0 + .35 * e, -5.7 + .5 * e, 1.45), (.10, 0, 2.55 - .15 * e), 25, focus=(.7, -1.6, 1.5), f=5.0)


class Nose(Town):
    """He has been at it for a very long time. A pigeon has an idea."""
    def build(s):
        s.day(NOON, '#fff4dc', 4.0, (-3, -6, 6)); g = Geo(); s.wall = storey(0, False, True); s.wall.merge(storey(1, False, True), T(0, 0, G0)); o = s.wall.obj('wall'); at(o, T(-3.05, -.55, 0) @ R('y', .16)); s.w = mason(shades=True, camera=True); s.t_ = [tourist('dark', '#120a08', '#d8512c'), tourist('olive', '#2b1a10', '#f0c060', straw(), woman=True)]; s.bird = bird().obj('bird'); s.sweat = [Geo().add(ball(.03, 10, 8), 'gloss', '#a8e4f0').obj('sweat') for _ in range(5)]
    def frame(s, t, u):
        w = s.said('GO', 1.4); land = s.a + .42 * (s.z - s.a); f = ease((s.t - land + .5) / .5); q = ease((s.t - land) / .15); off = ease((s.t - s.z + .52) / .18); st = .012 * math.sin(s.t * 37); s.w.pose(.28 + st, -1.45, 0, yaw=-.50, lean=mix(-.06, .16, off), tilt=-.05, squash=1 - .03 * abs(math.sin(s.t * 5)), hy=.42, hr=.05, hp=-.04 * q, L=mix(np.array([-.66, -.26, 1.18 + st]), np.array([-.46, -.62, 1.40]), off), R_=mix(np.array([-.20, -.68, 1.02 + st]), np.array([.50, -.60, 1.40]), off), lid=mix(.8, 1, q), brow=mix(.1, .9, q), tilt_b=mix(.4, -1, q), look=(mix(.5 * math.sin(t * 5), .0, q), mix(0, -.35, q)), mouth=(mix(.10, .02, q), mix(.8, .25, q), mix(-.5, -.8, q))); H = s.w.H; p = P(H, np.array([0, -.76, .10])); at(s.bird, T(p[0] + 1.8 * (1 - f), p[1] - .3 * (1 - f), p[2] + 1.2 * (1 - f) + .012 * math.sin(s.t * 9) * q) @ R('z', mix(-1.2, 2.2, q) + .3 * math.sin(s.t * 7) * q) @ S(.92))
        for i, o in enumerate(s.sweat): v = (s.t * .7 + i * .21) % 1; at(o, H @ T(.40 + .05 * (i % 3), -.42, .22 - .55 * v) @ S(1, 1, 1.4))
        for i, (a, x, y) in enumerate(zip(s.t_, (1.55, 2.3), (1.1, 2.6))): a.pose(x, y, 0, yaw=-.6, lean=-.1, L=(-.55, -.45, 1.2 + st), R_=(-.15, -.66, 1.1), lid=1, brow=mix(.2, 1, q), tilt_b=-q, mouth=(mix(.1, .45, q), .4, -.5), hy=.3, step=.16)
        e = ease(u); s.cam((.35, -4.6 + .95 * e, 1.58), (.10, 0, 1.72), 26, focus=(.25, -2.0, 1.5), f=2.6, shake=.3 * q)


class Again(Hook):
    """The first picture again: it stands straight for one breath, and over it goes."""
    last = True


SHOTS = dict(hook=[(Hook, 1)], floor1=[(Party, 1)], floor2=[(Party2, 1)], floor3=[(Shove, 1)], stop=[(Wait, 1)], crooked=[(Crooked, 1)], bells=[(Bells, 1)], ring=[(Ring, 1)], town=[(Hold, 1)], today=[(Today, 1)], nose=[(Nose, 1)], again=[(Again, 1)])
