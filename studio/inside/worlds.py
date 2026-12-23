"""The worlds inside things (studio/inside_video.py): each is a table-top set about 12 units deep that is seen through the
thing it lives in, and each has a place at its far end where the next thing stands.

world(W, o) -> dict(win=width of the window it is seen through, z=the window's middle, path=[camera points after the window],
                    exit=(x, y, z, yaw, size) where the next thing stands, hides=[(place, turn, size)] for the thing to find)
HOSTS[name](W) builds what the world lives in, its window 1 wide around the origin and facing -y."""
import math, random
from kit import TAU, lin
PI = math.pi


# ---- things every world shares ------------------------------------------------------------------------------------
def star(n, R, q=.45, a0=PI / 2): return [((R if k % 2 == 0 else R * q) * math.cos(a0 + PI * k / n), (R if k % 2 == 0 else R * q) * math.sin(a0 + PI * k / n)) for k in range(2 * n)]
def disc(R, n=40, sx=1.0): return [(sx * R * math.cos(TAU * k / n), R * math.sin(TAU * k / n)) for k in range(n)]
def cloud_pts(r, w=1.0):
    pts = []; bl = [(-.62, 0, .34), (-.28, .22, .42), (.16, .30, .46), (.58, .05, .36)]
    for k in range(72):
        a = TAU * k / 72; best = 0; dx, dy = math.cos(a), math.sin(a)
        for bx, by, br in bl:
            b = dx * bx + dy * by; c = bx * bx + by * by - br * br; D = b * b - c
            if D > 0: best = max(best, b + math.sqrt(D))
        x, y = dx * best * w, max(-.2 * w, dy * best * w); pts.append((x, y))
    return pts


def hung(W, o, x, y, z, top=9.0):
    W.wire([(x, y, z), (x, y, top)], .012, W.mat('#e8e2d4', 'paper'), smooth=False); return o


def tree(W, x, y, z, s, cols, snow=None):
    g = W.group((x, y, z), scale=s); W.cyl(.09, .3, W.mat('#6b4226', 'wood'), parent=g)
    for k in range(4):
        W.cone(.52 - .1 * k, .56, W.mat(cols[k % len(cols)], 'felt'), (0, 0, .24 + .3 * k), (0, 0, k), g, 18)
        if snow: W.cone(.40 - .085 * k, .40, W.mat(snow, 'snow'), (0, 0, .44 + .3 * k), (0, 0, k), g, 18)
    return g


def house(W, x, y, z, s, wall, roof, rz=0.0, snow=None, lit='#ffb648', chim=True):
    g = W.group((x, y, z), (0, 0, rz), s); m = W.mat(wall, 'card'); w, d, h = 1.0, .9, .85
    W.box((w, d, h), m, (0, 0, h / 2), bev=.03, parent=g); W.flat([(-w / 2, 0), (w / 2, 0), (0, .55)], d, m, (0, 0, h), parent=g)
    for sx in (-1, 1):
        a = math.atan2(.55, w / 2); W.box((.86, d + .22, .07), W.mat(roof, 'felt'), (sx * .28, 0, h + .27), (0, sx * a, 0), .02, g)
        if snow: W.box((.84, d + .24, .1), W.mat(snow, 'snow'), (sx * .29, 0, h + .345), (0, sx * a, 0), .05, g)
    gl = W.mat(lit, 'plastic', glow=5.0); fr = W.mat('#f7efe0', 'card')
    for wx in (-.27, .27):
        W.box((.25, .04, .3), gl, (wx, -d / 2, .52), bev=.01, parent=g); W.box((.03, .06, .32), fr, (wx, -d / 2 - .01, .52), bev=.005, parent=g); W.box((.27, .06, .03), fr, (wx, -d / 2 - .01, .52), bev=.005, parent=g)
    W.box((.22, .05, .4), W.mat(roof, 'wood'), (0, -d / 2, .2), bev=.015, parent=g); W.ball(.12, gl, (0, -d / 2 + .02, 1.08), (1, .3, 1), parent=g)
    if chim: W.box((.16, .16, .5), W.mat('#a5533c', 'card'), (.25, .1, h + .5), parent=g)
    return g


def bear(W, x, y, z, s, col, belly, rz=0.0):
    g = W.group((x, y, z), (0, 0, rz), s); f = W.mat(col, 'felt'); b = W.mat(belly, 'felt'); k = W.mat('#1a1412', 'candy')
    W.ball(.5, f, (0, 0, .48), (1, .85, 1), parent=g); W.ball(.34, b, (0, -.2, .46), (1, .7, 1.05), parent=g); h = W.group((0, 0, 1.12), parent=g)
    W.ball(.42, f, parent=h); W.ball(.19, b, (0, -.34, -.08), (1.1, .8, .85), parent=h); W.ball(.06, k, (0, -.49, -.02), (1.3, .8, 1), parent=h)
    for sx in (-1, 1):
        W.ball(.16, f, (sx * .33, 0, .32), parent=h); W.ball(.1, b, (sx * .33, -.1, .32), parent=h); W.ball(.05, k, (sx * .15, -.38, .08), parent=h)
        W.ball(.2, f, (sx * .5, -.12, .6), (.8, .8, 1.5), (0, sx * -.6, 0), g); W.ball(.23, f, (sx * .32, -.42, .16), (1, 1.4, .9), parent=g); W.ball(.13, b, (sx * .33, -.72, .17), (1, .4, 1), parent=g)
    W.sway(h, .14, 4); return g


def hide(W, kind, loc, rz=0.0, s=1.0):
    """The thing to find: the same one in every world, small, never named as found."""
    g = W.group(loc, (0, 0, rz), s)
    if kind == 'duck':
        y = W.mat('#ffc400', 'candy'); W.ball(.3, y, (0, 0, .22), (1.25, .95, .8), parent=g); W.ball(.2, y, (.2, 0, .55), parent=g); W.ball(.12, W.mat('#ff6a00', 'candy'), (.41, 0, .52), (1, .9, .4), parent=g)
        W.cone(.14, .24, y, (-.34, 0, .3), (0, -.9, 0), g); [W.ball(.036, W.mat('#120d0a', 'candy'), (.33, sy * .13, .62), parent=g) for sy in (-1, 1)]
    elif kind == 'sock':
        cols = ['#e5262b', '#fff4e6']
        for k in range(6): W.cyl(.15, .115, W.mat(cols[k % 2], 'felt'), (0, 0, .25 + .11 * k), bev=.02, parent=g, n=20)
        W.ball(.165, W.mat(cols[0], 'felt'), (0, 0, .2), parent=g); W.ball(.15, W.mat(cols[1], 'felt'), (.13, 0, .16), parent=g); W.ball(.145, W.mat(cols[0], 'felt'), (.29, 0, .15), (1.2, 1, .95), parent=g)
    else:                                                                                   # a red key with a big round bow
        m = W.mat('#ff2a2a', 'candy'); W.ring(.18, .055, m, (0, 0, .62), (PI / 2, 0, 0), g, 30, 10); W.cyl(.05, .46, m, (0, 0, .0), parent=g, n=16); W.box((.2, .07, .08), m, (.1, 0, .06), bev=.02, parent=g); W.box((.14, .07, .07), m, (.08, 0, .2), bev=.02, parent=g)
    return g


def fairy(W, a, b, n, sag, cols, glow=9.0, r=.055):
    pts = [(a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u - sag * 4 * u * (1 - u)) for u in [k / 24 for k in range(25)]]
    W.wire(pts, .012, W.mat('#20301f', 'plastic'), smooth=False)
    for k in range(n):
        p = pts[min(24, int((k + .5) / n * 24))]; o = W.ball(r, W.mat(cols[k % len(cols)], 'plastic', glow=glow), (p[0], p[1], p[2] - .07), (1, 1, 1.35), sub=2); W.move(o, lambda t, k=k: dict(sq=1 + .45 * W.beat(t) * ((k + int(W.phase(t))) % 2)))


# ---- the worlds -----------------------------------------------------------------------------------------------------
def bedroom(W, o):
    """Night, one lamp on. It starts and ends here, so the last frame is the first."""
    r = W.r; wall, trim, quilt, rug = [('#3c5a8c', '#f2e8d2', ['#e8574a', '#f5c04a', '#3f8f86', '#f2e8d2'], ['#d9483b', '#f3e3c0', '#2f7f79']),
                                 ('#7a4f8f', '#f6ead6', ['#f07ea0', '#f6c95c', '#57a8d8', '#f6ead6'], ['#f3a93b', '#f6ead6', '#d14f7c']),
                                 ('#3f7a6a', '#f5e9cf', ['#f2803f', '#f4d06a', '#355c9a', '#f5e9cf'], ['#2f5fa8', '#f5e9cf', '#e2603a'])][o['pal'] % 3]
    for k in range(15): W.box((.78, 15, .2), W.mat(['#a8683a', '#b87444', '#9a5c32'][r.randrange(3)], 'wood', scale=-.35), (-5.46 + .78 * k, 6, -.1), bev=.012)
    wm = W.mat(wall, 'wall'); W.box((12, .2, 10), wm, (0, 13, 5), bev=0); W.box((.2, 15, 10), wm, (-5.6, 6, 5), bev=0); W.box((.2, 15, 10), wm, (5.6, 6, 5), bev=0); W.box((12, 15, .2), W.mat('#e9e2d6', 'wall'), (0, 6, 9.4), bev=0)
    W.box((11.4, .14, .5), W.mat(trim, 'wood'), (0, 12.85, .25)); W.dome([(-1, '#060a1e'), (1, '#0a1434')], 70)
    # glow stars and a border of stars on the walls
    for k in range(22): W.flat(star(5, r.uniform(.1, .2)), .03, W.mat('#c8ff9a', 'plastic', glow=1.6), (r.uniform(-5, 5), 12.86, r.uniform(5.6, 8.6)), (PI / 2, r.uniform(0, 1), 0), .008)
    # the window: a blue night and a moon
    W.box((2.5, .1, 3.0), W.mat('#1d3f8f', 'matte', glow=1.3), (3.35, 12.88, 5.3), bev=0); W.ball(.42, W.mat('#fff2c8', 'matte', glow=5), (3.75, 12.8, 5.95), (1, .15, 1))
    for q in ((3.35, 5.3, .1, 3.1), (3.35, 5.3, 2.6, .1), (2.05, 5.3, .16, 3.3), (4.65, 5.3, .16, 3.3), (3.35, 3.75, 2.9, .2), (3.35, 6.85, 2.9, .16)): W.box((q[2], .16, q[3]), W.mat(trim, 'wood'), (q[0], 12.78, q[1]), bev=.03)
    for sx, cx in ((-1, 1.85), (1, 4.85)):
        for k in range(4): W.sway(W.cyl(.15, 3.7, W.mat(quilt[0], 'felt'), (cx + sx * .19 * (k - 1.5), 12.6, 3.4), n=16), .02, 4, k * .4)
    W.area((3.2, 12.2, 5.6), (-1, 5, 0), 2.6, 340, '#6f9cff')
    # the rug, blocks, a wooden train, crayons and the notebook the page came out of
    for k, c in enumerate(rug * 2): W.cyl(3.1 - .5 * k, .05 + .012 * k, W.mat(c, 'felt'), (-.2, 6.6, 0), bev=.02, n=64)
    BL = [(-2.0, 7.9, 0, '#e8453c'), (-1.25, 8.1, .3, '#2f77c9'), (-1.65, 8.0, 0, '#f2b632')]
    for k, (x, y, rz, c) in enumerate(BL):
        W.box((.62, .62, .62), W.mat(c, 'wood'), (x, y, .36 + (.62 if k == 2 else 0)), (0, 0, rz + r.uniform(-.2, .2)), .06); W.flat([star(5, .2), disc(.18), [(-.17, -.15), (.17, -.15), (0, .19)]][k], .04, W.mat('#fff6e2', 'wood'), (x, y - .33, .36 + (.62 if k == 2 else 0)), (PI / 2, 0, rz * 0), .01)
    tr = W.group((1.75, 6.1, .08), (0, 0, .5))
    for k, c in enumerate(['#d9402f', '#2f8f5a', '#e9a92c']):
        W.box((.62, .42, .34), W.mat(c, 'wood'), (.78 * k, 0, .3), parent=tr); [W.cyl(.13, .06, W.mat('#2d2420', 'wood'), (.78 * k + dx, sy * .22, .13), (PI / 2 * sy, 0, 0), parent=tr, n=20) for dx in (-.2, .2) for sy in (-1, 1)]
        if k == 0: W.cyl(.1, .3, W.mat('#222', 'wood') if False else W.mat('#222222', 'wood'), (-.14, 0, .46), parent=tr, n=18); W.box((.28, .4, .3), W.mat('#2f5fa8', 'wood'), (.16, 0, .58), parent=tr)
        else: W.ball(.17, W.mat(['#f2d94a', '#59b7e8'][k - 1], 'candy'), (.78 * k, 0, .55), parent=tr)
    W.move(tr, lambda t: dict(dx=-.35 * math.sin(TAU * W.phase(t) / 8), dy=.0))
    W.box((1.15, 1.5, .1), W.mat('#2d5fb0', 'card'), (-.55, 4.7, .13), (0, 0, .35), .03); W.box((1.05, 1.42, .03), W.mat('#fbf7ea', 'paper'), (-.55, 4.7, .2), (0, 0, .35), .005)
    for k in range(7): W.box((.86, .012, .012), W.mat('#8fb4e0', 'paper'), (-.55 - .16 * (k - 3) * math.sin(.35), 4.7 + .16 * (k - 3), .218), (0, 0, .35), 0)
    for k in range(6):
        c = ['#ff4d3d', '#ffb52e', '#38b26b', '#3a7be0', '#a04fd0', '#ff7fb0'][k]; a = r.uniform(0, 3); q = (r.uniform(.5, 1.6), r.uniform(4.0, 5.2)); W.cyl(.06, .6, W.mat(c, 'matte'), (*q, .12), (PI / 2, 0, a), parent=None, n=14); W.cone(.055, .13, W.mat(c, 'matte'), (q[0] + .6 * math.sin(a), q[1] - .6 * math.cos(a), .12), (PI / 2, 0, a), n=14)
    # the bed with its quilt, a bear at the end of it
    W.box((2.6, 5.2, .7), W.mat('#8a4f2b', 'wood'), (-4.2, 9.6, .5)); W.box((2.6, .22, 2.6), W.mat('#8a4f2b', 'wood'), (-4.2, 12.4, 1.3), bev=.1); W.box((2.5, 5.0, .7), W.mat('#f6efe0', 'felt'), (-4.2, 9.6, 1.1), bev=.2)
    for i in range(4):
        for j in range(6): W.box((.68, .68, .2), W.mat(quilt[(i * 3 + j * 2 + (i * j) % 3) % 4], 'felt'), (-5.18 + .67 * i, 7.45 + .67 * j, 1.46), bev=.09)
    for j in range(5): W.box((.14, .66, .9), W.mat(quilt[j % 4], 'felt'), (-2.88, 7.5 + .68 * j, 1.05), bev=.06)
    W.ball(.8, W.mat('#fffaf0', 'felt'), (-4.2, 11.7, 1.7), (1.2, .6, .42)); bear(W, -3.6, 8.2, 1.5, .95, '#b9783e', '#ecd0a0', .5)
    # the low shelf the way in stands on; books, a rocket, a lamp
    sh = W.mat(trim, 'wood'); W.box((4.6, 1.7, .2), sh, (.6, 11.7, 2.05), bev=.05); W.box((4.6, 1.6, .16), sh, (.6, 11.75, .2)); [W.box((.18, 1.6, 2.0), sh, (x, 11.75, 1.0)) for x in (-1.65, .6, 2.85)]
    bx = -1.5
    while bx < 2.6:
        w, h = r.uniform(.14, .3), r.uniform(1.0, 1.5)
        if abs(bx + w / 2 - .6) > .25: W.box((w, 1.0, h), W.mat(r.choice(['#c8402f', '#2c6fae', '#e8b13a', '#3f8f68', '#7a4fa0', '#f0e6cf', '#e87a9a']), 'card'), (bx + w / 2, 11.6, .28 + h / 2), bev=.02)
        bx += w + .015
    lx = -1.15; W.lathe([(0, 0), (.36, 0), (.38, .05), (.3, .1), (.1, .16), (.07, .3), (.2, .55), (.24, .8), (.08, 1.05), (0, 1.05)], W.mat('#e4573f', 'candy'), (lx, 11.7, 2.15)); W.lathe([(.62, 0), (.36, .8)], W.mat('#ffd890', 'paper', glow=2.2), (lx, 11.7, 3.1)); W.lamp((lx, 11.7, 3.3), 130, '#ffae5c', .25)
    rk = W.group((2.45, 11.5, 2.15), scale=.8); W.lathe([(0, .3), (.26, .3), (.36, .8), (.3, 1.4), (.12, 1.85), (0, 2.0)], W.mat('#f4efe2', 'tin'), parent=rk); [W.flat([(0, 0), (.42, -.3), (.42, .2), (0, .7)], .06, W.mat('#e0382e', 'tin'), (.26 * math.cos(a), .26 * math.sin(a), .35), (PI / 2, 0, a), .015, rk) for a in (.3, 2.4, 4.5)]; W.ball(.15, W.mat('#59c8f0', 'candy'), (0, -.3, 1.15), (1, .4, 1), parent=rk)
    # paper planets on a mobile, fairy lights, a pennant
    mb = W.group((-1.2, 8.2, 7.6)); W.wire([(-1.6, 0, 0), (1.6, 0, 0)], .02, W.mat('#8a4f2b', 'wood'), parent=mb, smooth=False); W.wire([(0, 0, 0), (0, 0, 1.8)], .012, W.mat('#e8e2d4', 'paper'), parent=mb, smooth=False)
    for k, (x, l, R, c) in enumerate([(-1.6, 1.0, .3, '#f08a3c'), (-.8, 1.7, .2, '#6fc4e8'), (.1, 1.1, .38, '#e8c050'), (.9, 1.9, .24, '#d85a7a'), (1.6, 1.2, .28, '#7fc07a')]):
        W.wire([(x, 0, 0), (x, 0, -l)], .01, W.mat('#e8e2d4', 'paper'), parent=mb, smooth=False); W.ball(R, W.mat(c, 'felt'), (x, 0, -l - R), parent=mb)
        if k == 2: W.ring(.56, .05, W.mat('#fff0c0', 'paper'), (x, 0, -l - R), (.4, .2, 0), mb)
    W.spin(mb, .5); fairy(W, (-5.4, 12.6, 7.4), (5.4, 12.6, 7.7), 18, 1.0, ['#ffd27a', '#ff8a6a', '#8ad0ff', '#ffe9a8'])
    W.area((-2, 1, 8.5), (0, 8, 0), 3, 210, '#ffcf98'); W.area((4.5, 3, 5), (0, 9, 2), 2, 60, '#8fb0ff')
    return dict(win=3.0, z=2.6, path=[(-1.0, 2.4, 3.3), (-.9, 4.6, 3.5), (-.1, 7.4, 2.9)], home=1, exit=(.75, 11.55, 2.15, 0, 1.45), hides=[((2.55, 8.0, .05), .4, 1.0), ((-3.3, 9.9, 1.55), .2, .9), ((-2.7, 6.3, .05), -.5, 1.0)])


def globe(W, o):
    """A village under glass: it is always snowing and every window is lit."""
    r = W.r; sky, gnd, roofs = [([(-1, '#f0b0a8'), (0, '#ff9f8a'), (.12, '#d86f9c'), (.4, '#5a4a9c'), (1, '#1a1c50')], '#f3f4ff', ['#c23b3b', '#2f6f6a', '#d98a2b', '#5a4a8f']),
                          ([(-1, '#7fb0d8'), (0, '#9fd0f0'), (.15, '#4f86d0'), (.45, '#1f3f90'), (1, '#0a1748')], '#eef4ff', ['#d04a3a', '#e0a030', '#3f8f6a', '#a84f7a']),
                          ([(-1, '#ffd9a0'), (0, '#ffc27a'), (.12, '#ff8f70'), (.4, '#a05a9a'), (1, '#2c2a68')], '#fff5f0', ['#3a6fae', '#c2453a', '#3f8a5a', '#e0a83a'])][o['pal'] % 3]
    W.dome(sky, 40, (0, 6, 0)); hill = lambda x, y: .9 * (1 - math.exp(-(x / 3.4) ** 2)) + .12 * math.sin(x * 1.7 + y) * math.cos(y * .9) + max(0, (y - 11) * .25)
    W.sheet(34, 34, W.mat(gnd, 'snow'), (0, 8, 0), h=hill, n=80); road = W.mat('#b8c2e0', 'snow')
    for k in range(26): y = .3 + .42 * k; x = .7 * math.sin(y * .55); W.box((.5, .3, .07), W.mat(['#8d8aa0', '#a29cab', '#7f7f98'][k % 3], 'card'), (x + r.uniform(-.1, .1), y, hill(x, y) + .02), (0, 0, r.uniform(-.2, .2)), .03)
    S = [(-2.1, 2.6, 1.25, .5), (2.3, 3.4, 1.3, -.5), (-2.3, 5.7, 1.45, .35), (2.5, 6.6, 1.4, -.4), (-2.6, 9.2, 1.6, .3), (3.0, 10.2, 1.5, -.35), (-4.6, 4.3, 1.4, .5), (4.7, 5.0, 1.5, -.5), (-5.2, 7.8, 1.7, .4), (5.3, 8.6, 1.7, -.4), (-1.6, 12.6, 1.6, .1), (1.9, 13.0, 1.7, -.1)]
    for k, (x, y, s, rz) in enumerate(S): house(W, x, y, hill(x, y) - .05, s, r.choice(['#f2dcb8', '#e9b08a', '#c9d8e0', '#f0c9c0', '#d8e0b8']), roofs[k % 4], rz, '#f8faff', r.choice(['#ffb648', '#ffcf6a', '#ff9d3c']))
    for k in range(6): x, y, s, rz = S[k]; W.lamp((x * .72, y - .75, .7), 26, '#ff9d40', .1)
    for k in range(34):
        x, y = r.choice([-1, 1]) * r.uniform(3.2, 8), r.uniform(1, 15); tree(W, x, y, hill(x, y) - .05, r.uniform(1.1, 2.3), ['#1f5a48', '#2a6f55', '#1c4f4a'], '#f8faff')
    for x, y, s in ((-1.25, 1.4, 1.0), (1.35, 4.9, 1.2), (-1.3, 7.5, 1.3), (1.5, 8.8, 1.2)): tree(W, x, y, hill(x, y) - .03, s, ['#1f5a48', '#2a6f55'], '#f8faff')
    # a snowman, street lamps, and a train that goes round behind the houses
    g = W.group((-1.15, 4.1, hill(-1.15, 4.1)), (0, 0, .4), 1.0); [W.ball(R, W.mat('#ffffff', 'snow'), (0, 0, z), parent=g) for R, z in ((.42, .36), (.3, .92), (.21, 1.32))]; W.cone(.05, .3, W.mat('#ff7a1a', 'matte'), (0, -.18, 1.32), (PI / 2, 0, 0), g, 12); W.cyl(.2, .05, W.mat('#1c1a22', 'felt'), (0, 0, 1.48), parent=g); W.cyl(.14, .24, W.mat('#1c1a22', 'felt'), (0, 0, 1.5), parent=g); W.ring(.24, .06, W.mat('#d8332f', 'felt'), (0, 0, 1.13), parent=g, n=24, k=8); [W.ball(.03, W.mat('#111111', 'candy'), (dx, -.19, 1.38), parent=g) for dx in (-.07, .07)]; W.hop(g, .16, 1)
    for x, y in ((.85, 2.2), (-.75, 5.8), (1.0, 7.4), (-.95, 9.7)):
        z = hill(x, y); W.cyl(.035, 1.25, W.mat('#22262e', 'plastic'), (x, y, z), n=12); W.ball(.12, W.mat('#ffd98a', 'plastic', glow=14), (x, y, z + 1.32)); W.lamp((x, y - .05, z + 1.3), 16, '#ffb45a')
    pts = [(4.0 * math.cos(a) , 8.6 + 5.4 * math.sin(a)) for a in [TAU * k / 48 for k in range(48)]]
    tr = [W.group() for _ in range(5)]
    for k, g in enumerate(tr):
        c = ['#c8302a', '#2f6f9f', '#e0a030', '#3f8f5f', '#c8302a'][k]; W.box((.44, .7, .4), W.mat(c, 'tin'), (0, 0, .32), parent=g); W.box((.5, .74, .08), W.mat('#f8faff', 'snow'), (0, 0, .56), parent=g, bev=.03); W.box((.46, .4, .14), W.mat('#ffce70', 'plastic', glow=5), (0, 0, .38), parent=g, bev=.01)
        def at(t, k=k):
            a = 2.4 - .42 * t + .19 * k; x, y = 4.0 * math.cos(a), 8.6 + 5.4 * math.sin(a); return dict(loc=(x, y, hill(x, y) + .05), rot=(0, 0, math.atan2(5.4 * math.cos(a), -4.0 * math.sin(a)) - PI / 2))
        W.move(g, at)
    fl = W.mat('#ffffff', 'matte', glow=.7)
    for k in range(230):
        x, y, z0, v, p = r.uniform(-4, 4), r.uniform(1.2, 9.6), r.uniform(0, 7), r.uniform(.7, 1.3), r.uniform(0, 6); W.move(W.ball(r.uniform(.018, .04), fl, (x, y, z0), sub=1), lambda t, x=x, y=y, z0=z0, v=v, p=p: dict(loc=(x + .3 * math.sin(p + t * 1.3), y + .2 * math.cos(p + t), (z0 - v * t) % 7)))
    fairy(W, (-2.2, 4.4, 3.9), (2.3, 4.8, 4.1), 9, .4, ['#ff5a4a', '#ffd25a', '#5ad08a', '#5aa8ff']); fairy(W, (-2.4, 8.0, 3.5), (2.7, 8.4, 3.5), 10, .5, ['#ff5a4a', '#ffd25a', '#5ad08a', '#5aa8ff'])
    W.sun(24, -38, 1.5, '#ffb0a0' if o['pal'] != 1 else '#bcd4ff', 6); W.area((-4, 0, 9), (0, 7, 0), 6, 420, '#9fb0ff'); W.area((0, 9.0, 3.6), (0, 11.4, .8), 1.2, 60, '#ffd9a0')
    return dict(win=3.4, z=2.0, path=[(.55, 2.9, 1.75), (-.45, 5.7, 2.5), (.35, 8.4, 1.75)], exit=(0, 11.0, hill(0, 11.0) - .02, 0, 1.9), hides=[((1.15, 5.9, hill(1.15, 5.9) - .02), -2.4, 1.05), ((-1.15, 8.6, hill(-1.1, 8.6)), -.7, 1.05), ((1.2, 9.6, hill(1.2, 9.6)), -2.2, 1.0)])


def weather(W, o):
    """The weather on children's television: felt, card and string, and all of it moves."""
    r = W.r; sky, land, cur = [('#49bfe0', ['#6cc24a', '#f2c14a', '#ef7f45', '#58b7a0'], '#d8343a'), ('#f7a8b8', ['#5fb8a8', '#f6d05a', '#f0804f', '#7f8fd8'], '#3a57b8'), ('#ffd25a', ['#4fb0c8', '#f06a4a', '#7cc45a', '#e889b0'], '#2f8f80')][o['pal'] % 3]
    W.dome([(-1, '#2a2036'), (1, '#3a2c48')], 50); W.box((14, .3, 11), W.mat(sky, 'wall'), (0, 12.6, 4.5), bev=0); W.box((14, 15, .3), W.mat('#e8d9b8', 'card'), (0, 6, -.15), bev=0)
    for i in range(9):
        for j in range(12):
            if (i + j) % 2: W.box((1.2, 1.2, .04), W.mat(land[3], 'card'), (-4.8 + 1.2 * i, .3 + 1.2 * j, .01), bev=.01)
    # the map behind: patches of felt that hop on the beat, each with its weather
    CC = [(-2.3, 6.2, 1.5, 0), (.1, 6.7, 1.35, 1), (2.4, 6.3, 1.45, 2), (-2.6, 3.9, 1.25, 1), (2.7, 4.0, 1.3, 3), (-.2, 4.5, 1.2, 2)]
    for k, (x, z, R, c) in enumerate(CC):
        a0 = r.uniform(0, 6); pts = [(R * (1 + .16 * math.sin(3 * a + a0) + .1 * math.sin(5 * a + 2 * a0)) * math.cos(a), R * .82 * (1 + .14 * math.sin(4 * a + a0)) * math.sin(a)) for a in [TAU * j / 60 for j in range(60)]]
        g = W.flat(pts, .22, W.mat(land[c], 'felt'), (x, 12.25, z), bev=.05); W.hop(g, .1, 2, k % 2); q = r.choice(['72', '65', '81', '58', '90', '43']); W.hop(W.words(q, .62, W.mat('#ffffff', 'card'), (x, 12.0, z - .1), depth=.1, font=o['font']), .1, 2, k % 2)
    # the sun: a felt face with two rings of rays turning against each other
    g = W.group((-1.35, 9.2, 5.4), scale=1.25); W.spin(W.flat(star(14, 1.75, .66), .12, W.mat('#ff8a1f', 'felt'), (0, .16, 0), parent=g), .7, 'ry'); W.spin(W.flat(star(12, 1.5, .7), .12, W.mat('#ffc21f', 'felt'), (0, 0, 0), parent=g), -.9, 'ry')
    W.flat(disc(.95), .22, W.mat('#ffdf3a', 'felt'), (0, -.18, 0), parent=g, bev=.08); [W.ball(.1, W.mat('#241a18', 'candy'), (dx, -.34, .2), (1, .6, 1.4), parent=g) for dx in (-.3, .3)]; [W.ball(.17, W.mat('#ff7f7a', 'felt'), (dx, -.3, -.1), (1, .3, .8), parent=g) for dx in (-.56, .56)]; W.wire([(-.36, -.34, -.14), (-.2, -.36, -.36), (.2, -.36, -.36), (.36, -.34, -.14)], .05, W.mat('#241a18', 'candy'), parent=g); W.hop(g, .22, 1)
    # clouds on strings, one of them raining ribbon
    for k, (x, y, z, s, c) in enumerate([(1.75, 4.6, 4.5, 1.25, '#ffffff'), (-2.0, 3.2, 4.4, 1.0, '#ffffff'), (1.9, 8.4, 6.0, 1.5, '#dfe9f5'), (-2.7, 6.6, 3.7, 1.0, '#f4f0ff'), (2.6, 2.2, 3.6, .9, '#fff4f8'), (0.3, 6.4, 7.2, 1.3, '#ffffff')]):
        g = W.group((x, y, z)); W.flat(cloud_pts(r, 1.0), .36, W.mat(c, 'felt'), scale=s, bev=.12, parent=g); [W.wire([(dx * s, 0, .3 * s), (dx * s, 0, 7)], .013, W.mat('#fffaf0', 'paper'), parent=g, smooth=False) for dx in (-.4, .4)]; W.sway(g, .07, 4, k * .7); W.move(g, lambda t, x=x, k=k: dict(dx=.35 * math.sin(t * .9 + k), ry=.05 * math.sin(t * 2 + k)))
        if k in (0, 3):
            for j in range(7):
                for i in range(3): W.move(W.ball(.1, W.mat('#2f86e8', 'candy'), (x, y, z), (.75, .75, 1.5), sub=2), lambda t, x=x, y=y, z=z, j=j, i=i, s=s: dict(loc=(x + (j - 3) * .24 * s + .35 * math.sin(t * .9 + (0 if s > 1.1 else 3)), y - .1, z - .4 - ((t * 2.2 + i * 1.0 + j * .37) % 3.0))))
    # paper waves with a boat, a bolt of lightning, a spinning wind, flowers that hop
    for k in range(5):
        c = ['#1f6fc0', '#2f8fd8', '#4fb0ea', '#2f8fd8', '#1f6fc0'][k]; pts = [(-7, -1)] + [(-7 + 14 * j / 90, .34 * abs(math.sin(j * .35)) + .1) for j in range(91)] + [(7, -1)]
        W.move(W.flat(pts, .1, W.mat(c, 'card'), (0, 7.0 + .62 * k, .35 + .12 * k), bev=.012), lambda t, k=k: dict(dx=.45 * math.sin(t * 1.7 + k * 1.3), dz=.1 * math.sin(t * 2.2 + k)))
    b = W.group((-1.6, 7.9, .95)); W.flat([(-.8, .35), (-.5, -.15), (.5, -.15), (.8, .35)], .5, W.mat('#e8432f', 'card'), parent=b); W.cyl(.04, 1.5, W.mat('#8a5a30', 'wood'), (0, 0, .3), parent=b, n=12); W.flat([(.06, .4), (.85, .4), (.06, 1.6)], .05, W.mat('#fff8e8', 'paper'), parent=b); W.flat([(-.06, .5), (-.6, .5), (-.06, 1.4)], .05, W.mat('#ffd23a', 'paper'), parent=b); W.move(b, lambda t: dict(dx=.75 * t, dz=.12 * math.sin(t * 2.6), ry=.13 * math.sin(t * 2.6 + 1)))
    z = [(.12, .9), (-.42, -.1), (-.05, -.1), (-.22, -1.0), (.42, .18), (.06, .18), (.42, .9)]; W.hop(W.flat(z, .16, W.mat('#ffe11f', 'plastic', glow=1.2), (2.35, 8.1, 4.2), scale=1.0), .25, 1, tilt=.0)
    for x, y, c in ((-1.3, 1.5, '#ff5f8a'), (1.45, 2.3, '#ff9a2f'), (-1.55, 4.7, '#a05fe0'), (1.6, 5.4, '#ff5f5f'), (-2.4, 2.6, '#ffcf2f'), (2.7, 3.9, '#ff7fc0')):
        g = W.group((x, y, 0)); W.cyl(.05, 1.0, W.mat('#3f9f4f', 'felt'), parent=g, n=12); W.flat([(math.cos(a) * (.36 + .13 * math.cos(6 * a)), math.sin(a) * (.36 + .13 * math.cos(6 * a))) for a in [TAU * j / 60 for j in range(60)]], .1, W.mat(c, 'felt'), (0, 0, 1.15), parent=g, bev=.03); W.ball(.15, W.mat('#ffe27a', 'felt'), (0, -.06, 1.15), (1, .6, 1), parent=g); W.sway(g, .22, 2, x); W.hop(g, .15, 1, 0)
    for sx in (-1, 1):
        for k in range(6): W.sway(W.cyl(.3, 9, W.mat(cur, 'felt'), (sx * (3.35 + .46 * k), .8 + .1 * (k % 2), 0), n=20), .012, 4, k)
    for k in range(9): W.box((.6, .5, .9), W.mat([cur, '#ffd25a'][k % 2], 'felt'), (-2.4 + .6 * k, .75, 8.4), bev=.1)
    for x in (-3.4, 0, 3.4): W.area((x, 2.5, 9.5), (x * .4, 9, 2), 1.6, 360, '#fff0d8')
    W.area((0, -1, 4), (0, 8, 3), 4, 260, '#ffe6d0'); W.cyl(1.15, .5, W.mat('#ffffff', 'card'), (0, 11.0, 0), bev=.06); W.ring(1.15, .06, W.mat(cur, 'felt'), (0, 11.0, .5))
    return dict(win=3.4, z=2.6, path=[(-.5, 2.8, 2.5), (.75, 5.6, 3.4), (-.1, 8.4, 2.4)], exit=(0, 11.0, .52, 0, 1.75), hides=[((-1.05, 6.35, .02), -.6, 1.15), ((1.15, 3.7, .02), -2.4, 1.1), ((1.35, 10.6, .02), -2.3, 1.1)])


def lunch(W, o):
    """The country in a lunchbox: sandwich cliffs, a carton tower, cookies rolling through."""
    r = W.r; tin, sky = [('#e8413a', ['#ffe0a8', '#ffb87a']), ('#2f7fc8', ['#c8f0ff', '#8fd0f0']), ('#f2a62a', ['#ffe8f0', '#f7b0c8'])][o['pal'] % 3]
    W.dome([(-1, sky[1]), (0, sky[0]), (.3, sky[1]), (1, tin)], 45); cl = ['#ffffff', tin]
    for i in range(17):
        for j in range(24): W.box((.82, .82, .06), W.mat(cl[(i + j) % 2] if (i + j) % 2 == 0 or (i % 2) else '#f7b7b0' if tin == '#e8413a' else '#a9d2ee' if tin == '#2f7fc8' else '#f9d59a', 'felt'), (-6.6 + .82 * i, -1 + .82 * j, -.03), bev=.01)
    def sand(x, y, s, rz, fill):
        g = W.group((x, y, 0), (0, 0, rz), s); T = [(-1.25, -.7), (1.25, -.7), (0, 1.0)]; z = 0
        for k, (h, c, kd, e) in enumerate([(.34, '#f0cf96', 'bread', 1), (.08, fill[0], 'felt', 1.07), (.13, fill[1], 'matte', 1.03), (.1, fill[2], 'candy', 1.05), (.34, '#f0cf96', 'bread', 1)]):
            pts = [(a * e, b * e) for a, b in T] if k != 1 else [(a * e * (1 + .035 * math.sin(9 * j)), b * e * (1 + .04 * math.cos(7 * j))) for j, (a, b) in enumerate([(T[i][0] + (T[(i + 1) % 3][0] - T[i][0]) * u / 12, T[i][1] + (T[(i + 1) % 3][1] - T[i][1]) * u / 12) for i in range(3) for u in range(12)])]
            W.flat(pts, h, W.mat(c, kd), (0, 0, z + h / 2), (0, 0, 0), min(.07, h * .4), g)
            if k in (0, 4): W.flat([(a * 1.03, b * 1.03) for a, b in T], h * .72, W.mat('#b8742f', 'bread'), (0, .02, z + h / 2 + .0), (0, 0, 0), .03, g).scale = (1.0, 1.0, .98)
            z += h
        return g
    F = [('#5fae3f', '#ffcf4a', '#d8402f'), ('#6cb84a', '#f7e2b0', '#ff8f7a'), ('#4f9f3a', '#ffb52f', '#c83a5a')]
    sand(-2.35, 3.4, 1.35, .9, r.choice(F)); sand(2.5, 5.3, 1.5, -1.0, r.choice(F)); sand(-2.6, 7.7, 1.55, .7, r.choice(F)); sand(2.75, 9.6, 1.6, -.8, r.choice(F)); g = sand(-2.5, 3.3, 1.2, .5, r.choice(F)); g.location.z = 1.35
    # the carton with its bent straw, an apple, an orange cut in wheels, grapes
    c = W.group((2.25, 2.7, 0), (0, 0, -.35)); W.box((1.15, .8, 2.0), W.mat('#58b84a', 'card'), (0, 0, 1.0), parent=c, bev=.03); W.flat(disc(.4), .03, W.mat('#ffd23a', 'card'), (0, -.41, .95), parent=c, bev=.01); W.words('JUICE', .3, W.mat('#ffffff', 'card'), (0, -.42, 1.62), depth=.03, font=o['font'], parent=c); W.wire([(.2, 0, 1.9), (.2, 0, 2.7), (.2, 0, 2.75), (-.35, 0, 3.05)], .06, W.mat('#ff5f7a', 'plastic'), parent=c, smooth=False); W.hop(c, .1, 2)
    def apple(x, y, z, s, col):
        g = W.group((x, y, z), scale=s); W.lathe([(0, .1), (.25, .02), (.55, .18), (.74, .55), (.72, .9), (.5, 1.18), (.22, 1.2), (0, 1.02)], W.mat(col, 'candy'), parent=g); W.wire([(0, 0, 1.0), (.03, 0, 1.25), (.12, 0, 1.5)], .04, W.mat('#5a3a1f', 'wood'), parent=g, smooth=False); W.flat([(.5 * math.sin(PI * u) * .35 * sgn, u * .6) for sgn, us in ((1, range(0, 11)), (-1, range(10, -1, -1))) for u in [k / 10 for k in us]], .04, W.mat('#5fae3f', 'felt'), (.1, 0, 1.35), (PI / 2, 1.0, .4), .01, g); return g
    apple(-1.75, 5.7, 0, 1.0, '#d8241f'); apple(1.95, 7.6, 0, .9, '#8fc83a')
    def wheel(x, y, s, col, rind, roll, z0=0):
        g = W.group((x, y, s + z0), (PI / 2, 0, 0)); h = W.group(parent=g); W.cyl(s, .24, W.mat(rind, 'matte'), (0, 0, -.12), parent=h); W.cyl(s * .9, .27, W.mat('#fff2d0', 'matte'), (0, 0, -.135), parent=h, bev=.02)
        for k in range(8):
            a = TAU * k / 8; p = [(.1, 0)] + [(.8 * math.cos(u), .8 * math.sin(u)) for u in [-.32 + .08 * j for j in range(9)]]; W.flat([(s * a_, s * b_) for a_, b_ in p], .31, W.mat(col, 'candy'), (0, 0, 0), (0, 0, a), .03, h)
        W.move(h, lambda t: dict(rz=roll * t)); return g
    for k, (x, y, s) in enumerate([(-1.05, 9.7, .55), (1.25, 4.1, .5)]): wheel(x, y, s, ['#ff9a1f', '#ff5f6a'][k], ['#ff8210', '#ff9a3f'][k], .4)
    for k in range(26):
        a = k * 2.4; q = .09 * k ** .6; W.ball(.27, W.mat(['#7a3fa0', '#8f4fb8', '#6a3590'][k % 3], 'candy'), (-3.2 + q * 1.5 * math.cos(a), 5.4 + q * 1.3 * math.sin(a), .25 + max(0, .75 - .12 * q * 8 * .6)))
    # cookies that roll across on the beat, crackers, carrot fence, sweets bouncing, a cup of jelly
    for k in range(5):
        g = W.group(); s = r.uniform(.48, .66); h = W.group(parent=g); W.cyl(s, .2, W.mat('#c98a48', 'bread'), (0, 0, -.1), parent=h, bev=.08); [W.ball(.09, W.mat('#3a1f12', 'candy'), (s * .75 * math.sqrt(r.random()) * math.cos(a), s * .75 * math.sqrt(r.random()) * math.sin(a), sg * .1), (1, 1, .7), parent=h, sub=2) for a in [r.uniform(0, 6) for _ in range(9)] for sg in (-1, 1)]
        y0 = 2.0 + 2.05 * k; d = 1 if k % 2 else -1; W.move(g, lambda t, y0=y0, d=d, s=s, k=k: dict(loc=(d * (-3.4 + ((t * 2.1 + k * 1.7) % 6.8)), y0 + .3 * math.sin(t), s + .4 * abs(math.sin(PI * W.phase(t)))), rot=(PI / 2, 0, 0))); W.move(h, lambda t, d=d, s=s: dict(rz=-d * 2.1 * t / s))
    for k in range(12): W.cone(.17, 1.3 + .2 * math.sin(k * 2), W.mat('#ff8a1f', 'matte'), (-4.2 + .1 * math.sin(k), 1.2 + .8 * k, 0), (0, .05, k)), W.cone(.17, 1.3 + .2 * math.cos(k * 2), W.mat('#ff8a1f', 'matte'), (4.3, 1.4 + .8 * k, 0), (0, -.05, k))
    for k in range(40):
        x, y = r.choice([-1, 1]) * r.uniform(.8, 3.4), r.uniform(.8, 11.5); s = r.uniform(.09, .15); W.hop(W.ball(s, W.mat(r.choice(['#ff3b4a', '#ffd21f', '#3fc05a', '#3f8fff', '#ff7fd0', '#ff8a1f']), 'candy'), (x, y, s), (1, 1, .75), sub=2), r.uniform(.15, .55), 1, r.choice([0, 0, .5]))
    for x, y, c in ((-.95, 6.9, '#ff3f6a'), (3.3, 7.4, '#3fc87a')): j = W.group((x, y, 0)); W.lathe([(0, 0), (.42, 0), (.52, .75), (.48, .75), (.4, .06)], W.mat('#ffffff', 'clear'), parent=j); W.lathe([(0, .04), (.4, .04), (.49, .72), (.3, .86), (0, .9)], W.mat(c, 'candy'), parent=j); W.move(j, lambda t: dict(sq=1 - .16 * W.beat(t)))
    # broccoli woods and lollipops down both sides, a banana for a moon, popcorn coming down
    for k in range(15):
        x, y = r.choice([-1, 1]) * r.uniform(3.6, 5.6), r.uniform(4.5, 14); g = W.group((x, y, 0), (0, 0, k), r.uniform(1.2, 2.1)); W.cyl(.17, 1.1, W.mat('#9fc86a', 'matte'), parent=g, r2=.24, n=14); [W.ball(r.uniform(.24, .36), W.mat(['#3f8f3a', '#4fa045', '#357f33'][j % 3], 'bread'), (.42 * math.cos(j * 2.4) * (j / 9) ** .5, .42 * math.sin(j * 2.4) * (j / 9) ** .5, 1.45 - .3 * j / 9), parent=g, sub=2) for j in range(10)]
    for k, (x, y, z, R) in enumerate([(-1.7, 4.7, 3.3, .62), (1.8, 6.3, 4.1, .72), (-2.0, 8.9, 4.7, .8), (2.2, 11.2, 4.5, .85), (-3.5, 11.8, 5.6, .9), (.9, 13.0, 5.6, .8)]):
        c = ['#ff4f7a', '#3fb8e8', '#ffc21f', '#8f5fe0', '#4fc86a', '#ff7a2f'][(k + o['pal']) % 6]; g = W.group((x, y, 0)); W.cyl(.05, z, W.mat('#ffffff', 'plastic'), parent=g, n=14); h = W.group((0, 0, z), (PI / 2, 0, 0), parent=g); W.cyl(R, .24, W.mat(c, 'candy'), (0, 0, -.12), parent=h, bev=.1); W.wire([((.06 + (R - .14) * u / 50) * math.cos(u * .42), (.06 + (R - .14) * u / 50) * math.sin(u * .42), .1) for u in range(51)], .05, W.mat('#ffffff', 'candy'), parent=h); W.move(h, lambda t, k=k: dict(rz=(1.6 if k % 2 else -1.6) * t)); W.sway(g, .05, 4, k)
    W.wire([(.1 + 1.0 * math.cos(a), 13.4, 7.6 + 1.0 * math.sin(a)) for a in [3.5 + 2.4 * j / 12 for j in range(13)]], .27, W.mat('#ffd83a', 'matte'))
    for k in range(46):
        x, y, z0, v = r.uniform(-3.4, 3.4), r.uniform(1.4, 9.8), r.uniform(0, 7), r.uniform(1.2, 1.9); g = W.group((x, y, z0), scale=r.uniform(.5, .8)); [W.ball(.15, W.mat(['#fff4d8', '#ffe6a8'][j == 4], 'bread', glow=.3), (.13 * math.cos(j * 1.7), .13 * math.sin(j * 1.7), .1 * (j % 2)), parent=g, sub=2) for j in range(5)]; W.move(g, lambda t, x=x, y=y, z0=z0, v=v, k=k: dict(loc=(x, y, .1 + (z0 - v * t) % 7), rot=(t * 2 + k, t * 1.4, k)))
    for k in range(3): W.box((1.1, 1.1, .12), W.mat('#e8b45a', 'bread'), (.0 + .06 * k, 11.1, .06 + .125 * k), (0, 0, .12 * k), .04)
    W.area((-5, 0, 9), (0, 7, 0), 5, 900, '#fff0d8'); W.area((5, 9, 7), (0, 6, 0), 4, 420, '#ffd0a0'); W.area((0, 7.5, 4.2), (0, 11, .8), 1.5, 90, '#ffffff')
    return dict(win=3.4, z=2.0, path=[(.35, 2.9, 1.5), (-.35, 5.7, 2.4), (.4, 8.4, 1.6)], exit=(0, 11.1, .4, 0, 1.8), hides=[((-1.0, 4.2, .02), -.5, 1.05), ((1.05, 6.4, .02), -2.4, 1.05), ((-1.2, 10.6, .02), -.7, 1.0)])


def tank(W, o):
    """The fish tank: bright gravel, plastic weed, a castle, everybody going somewhere."""
    r = W.r; wat, grav = [(['#0a4f8f', '#1fa0c8', '#8fe8f0'], ['#ff5fa8', '#3fd0e0', '#ffe04a', '#ffffff', '#9f6fff']), (['#0f3f8a', '#3f7fe0', '#b0d8ff'], ['#ff8a2f', '#4fe07a', '#ffe04a', '#ffffff', '#3fa8ff']), (['#0a5f6a', '#2fc0a0', '#c8ffe0'], ['#ff5f5f', '#ffb52f', '#7f6fff', '#ffffff', '#3fd0c0'])][o['pal'] % 3]
    W.dome([(-1, wat[0]), (0, wat[0]), (.25, wat[1]), (.7, wat[2]), (1, '#ffffff')], 30, strength=1.1); h = lambda x, y: .5 * (1 - math.exp(-(x / 3.2) ** 2)) + .12 * math.sin(x * 1.3 + 1) * math.cos(y * .8) - .06
    W.sheet(26, 26, W.mat(grav[1], 'matte'), (0, 8, 0), h=h, n=50)
    for k in range(1500): x, y = r.uniform(-4.6, 4.6), r.uniform(-.4, 12.6); W.ball(r.uniform(.07, .13), W.mat(r.choice(grav), 'candy'), (x, y, h(x, y) + .03), (1, 1, .8), sub=2)
    for k in range(26):                                                                          # weed, in fans that sway together
        x = r.choice([-1, 1]) * r.uniform(1.5, 4.6); y = r.uniform(1.2, 12.5); c = r.choice(['#ff4f9a', '#3fd06a', '#8f5fe8', '#ff8a2f', '#22b0a0']); g = W.group((x, y, h(x, y)), (0, 0, r.uniform(0, 6)), r.uniform(.9, 1.7))
        for j in range(6): a = TAU * j / 6; pts = [(.10, 0), (.17, .5), (.1, 1.2), (.16, 1.8), (0, 2.4), (-.16, 1.8), (-.1, 1.2), (-.17, .5), (-.1, 0)]; W.flat(pts, .04, W.mat(c, 'plastic'), (.12 * math.cos(a), .12 * math.sin(a), 0), (PI / 2 - .3, 0, a + PI / 2), .012, g)
        W.move(g, lambda t, k=k: dict(rx=.14 * math.sin(t * 1.9 + k), ry=.14 * math.cos(t * 1.6 + k * .7)))
    def tower(x, y, s, col, H):
        g = W.group((x, y, h(x, y) - .1), scale=s); m = W.mat(col, 'card'); W.cyl(.6, H, m, parent=g); W.cyl(.74, .3, m, (0, 0, H), parent=g); [W.box((.22, .2, .24), m, (.63 * math.cos(a), .63 * math.sin(a), H + .4), (0, 0, a), .03, g) for a in [TAU * k / 8 for k in range(8)]]
        W.cone(.6, 1.1, W.mat('#e8436a', 'plastic'), (0, 0, H + .3), parent=g); [W.box((.2, .1, .4), W.mat('#ffe08a', 'plastic', glow=4), (.0 + dx, -.57, z), (0, 0, 0), .05, g) for dx, z in ((0, H * .7), (0, H * .38))]; W.cyl(.02, .7, m, (0, 0, H + 1.35), parent=g, n=8); W.sway(W.flat([(0, 0), (.6, .18), (0, .36)], .03, W.mat('#ffd23a', 'felt'), (.0, 0, H + 1.65), parent=g, bev=.006), .3, 2, axis='rz')
    tower(-2.3, 9.2, 1.1, '#b8a8d8', 2.6); tower(2.4, 9.8, 1.15, '#b8a8d8', 3.1); tower(-3.3, 11.4, 1.2, '#a898c8', 3.6)
    ch = W.group((1.35, 5.2, h(1.35, 5.2)), (0, 0, -.5)); W.box((1.2, .8, .55), W.mat('#8a4f24', 'wood'), (0, 0, .28), parent=ch); [W.box((.1, .84, .6), W.mat('#e8b03a', 'metal'), (dx, 0, .29), parent=ch, bev=.02) for dx in (-.4, .4)]; ld = W.group((0, .4, .56), parent=ch); W.cyl(.4, 1.2, W.mat('#8a4f24', 'wood'), (-.6, -.4, 0), (0, PI / 2, 0), parent=ld); W.move(ld, lambda t: dict(rx=-.25 - .5 * abs(math.sin(PI * W.phase(t) / 2)))); [W.ball(.13, W.mat('#ffcf3a', 'metal'), (r.uniform(-.45, .45), r.uniform(-.25, .25), .56), (1, 1, .35), parent=ch, sub=2) for _ in range(16)]; W.lamp((1.35, 5.0, 1.0), 14, '#ffd060')
    def fish(col, col2, s, path):
        g = W.group(scale=s); W.ball(.5, W.mat(col, 'candy'), (0, 0, 0), (1.25, .42, .85), parent=g); [W.ball(.5, W.mat(col2, 'candy'), (dx, 0, 0), (.16, .435, .84 - abs(dx) * .35), parent=g) for dx in (.12, -.28)]
        tl = W.group((-.55, 0, 0), parent=g); W.flat([(0, 0), (-.55, .45), (-.4, 0), (-.55, -.45)], .06, W.mat(col2, 'plastic'), parent=tl); W.flat([(-.3, .3), (.2, .36), (-.35, .8)], .05, W.mat(col2, 'plastic'), parent=g); W.flat([(-.1, -.3), (.2, -.34), (-.3, -.7)], .05, W.mat(col2, 'plastic'), parent=g)
        for sy in (-1, 1): W.ball(.13, W.mat('#ffffff', 'candy'), (.36, sy * .15, .1), (1, .6, 1), parent=g); W.ball(.075, W.mat('#101018', 'candy'), (.4, sy * .2, .1), (1, .6, 1), parent=g)
        W.move(tl, lambda t: dict(rz=.6 * math.sin(t * 11 + s * 9))); W.move(g, path); return g
    cs = [('#ff7a1f', '#ffffff'), ('#ffd21f', '#1f5fd0'), ('#ff4f8a', '#ffd0e0'), ('#3f7fff', '#ffe04a'), ('#8f4fe0', '#ff9f3f'), ('#ff3f3f', '#ffffff')]
    for k in range(9):
        y, z, s, v, x0 = r.uniform(2.2, 10), r.uniform(1.2, 4.6), r.uniform(.55, 1.1), r.uniform(.9, 1.9) * (1 if k % 2 else -1), r.uniform(-4, 4); fish(*cs[k % 6], s, lambda t, y=y, z=z, v=v, x0=x0, k=k: dict(loc=(((x0 + v * t + 5) % 10) - 5, y + .3 * math.sin(t + k), z + .22 * math.sin(t * 2.2 + k)), rot=(0, 0, 0 if v > 0 else PI)))
    for k in range(22): a = r.uniform(0, 6); q = r.uniform(0, .9); fish('#5fe0ff', '#ff5f7a', .26, lambda t, a=a, q=q, k=k: dict(loc=(-3.6 + 1.9 * t + q * math.cos(a), 5.2 + .5 * math.sin(1.3 * t) + q * math.sin(a), 2.9 + .9 * math.sin(t * 1.4) + .6 * q * math.sin(a * 3)), rot=(0, -.5 * math.cos(1.4 * t), .3 * math.cos(1.3 * t))))
    bb = W.mat('#ffffff', 'glass')
    for k in range(75):
        x, y, s, p = r.choice([1.35, -1.2, r.uniform(-3, 3)]), r.choice([5.1, 7.6, r.uniform(1, 11)]), r.uniform(.04, .15), r.uniform(0, 7); W.move(W.ball(s, bb, (x, y, 0), sub=2), lambda t, x=x, y=y, p=p: dict(loc=(x + .14 * math.sin(t * 5 + p), y + .1 * math.cos(t * 4 + p), .5 + (p + 1.9 * t) % 7)))
    W.box((1.9, 1.3, .7), W.mat('#c8b8e0', 'card'), (0, 11.1, .2), bev=.12); W.sun(70, 20, 1.0, '#e8fbff', 8); W.area((0, 5, 9), (0, 7, 0), 5, 480, '#d0f8ff'); W.area((-4, 0, 3), (0, 6, 1), 3, 230, '#80d0ff'); W.area((0, 7.6, 4), (0, 11, 1.2), 1.4, 110, '#fff0d8')
    return dict(win=3.4, z=2.2, path=[(-.4, 2.9, 2.0), (.5, 5.7, 2.6), (-.3, 8.4, 2.0)], exit=(0, 11.1, .55, 0, 1.75), hides=[((-1.0, 4.4, .02), -.5, 1.1), ((-1.1, 7.0, .03), -.6, 1.1), ((1.25, 8.3, .04), -2.4, 1.1)])


def book(W, o):
    """A pop-up book that stands up as you come: forest, castle, a dragon over the page."""
    r = W.r; sky, tr, cas = [(['#ffd0a0', '#f07f8a', '#6a4fa0', '#241f5a'], ['#1f6f6a', '#2f8f7a', '#58b08a', '#17525a'], '#f0e0f0'), (['#c0f0e8', '#6fc8d8', '#3f7fc0', '#1f3f80'], ['#3f8f3f', '#68b04a', '#a0cf5a', '#2a6a3a'], '#fff0d8'), (['#ffe0b0', '#ffb060', '#d8604a', '#5a2a5a'], ['#c8552f', '#e88a2f', '#f2b83f', '#8f3a2f'], '#ffe8d0')][o['pal'] % 3]
    W.dome([(-1, '#f4ead2'), (0, sky[0]), (.12, sky[1]), (.4, sky[2]), (1, sky[3])], 40); W.box((15, 15, .4), W.mat('#f7efda', 'paper'), (0, 6.5, -.2), bev=.05); W.box((.06, 15, .02), W.mat('#c9b993', 'paper'), (0, 6.5, .01), bev=0)
    for k in range(26):
        for sx in (-1, 1): W.box((r.uniform(1.4, 2.1), .07, .012), W.mat('#6a5f58', 'paper'), (sx * 2.0 + r.uniform(-.1, .1), .2 + .45 * k, .008), bev=0)
    for k in range(17): W.flat(disc(.34, 24, 1.3), .02, W.mat(['#f2b84a', '#e8903f'][k % 2], 'paper'), (.35 * math.sin(k * .7), .5 + .66 * k, .03), (0, 0, .2 * math.sin(k)), .004)
    for k in range(46):
        x, y = r.choice([-1, 1]) * r.uniform(.75, 2.6), r.uniform(.8, 11.4); g = W.group((x, y, 0), scale=r.uniform(.7, 1.15)); W.box((.03, .02, .42), W.mat('#4f9f4a', 'card'), (0, 0, .2), bev=0, parent=g); W.flat(star(5, .17, .55), .03, W.mat(r.choice(['#ff5f7a', '#ffd23a', '#ffffff', '#ff8a3f', '#b87fff']), 'card'), (0, -.02, .45), bev=.006, parent=g); W.sway(g, .2, 2, k * .3)
    def pop(ob, y, back=False):
        """Lies on the page and springs up just ahead of the camera."""
        def f(t):
            u = max(0, min(1, (o['near'](t) - (y - 7.4)) / 1.9)); s = 1 - (1 - u) ** 3 * math.cos(u * 7.5); return dict(rx=(1.5 if back else -1.5) * (1 - s))
        return W.move(ob, f)
    def pine(R, H): return [(-.1, 0), (-.1, .3)] + [(-R * (1 - k / 4) * (1 if j == 0 else .5), .3 + (H - .3) * (k + j * .75) / 4) for k in range(4) for j in (0, 1)] + [(0, H)] + [(R * (1 - k / 4) * (1 if j == 0 else .5), .3 + (H - .3) * (k + j * .75) / 4) for k in range(3, -1, -1) for j in (1, 0)] + [(.1, .3), (.1, 0)]
    def round_(R, H): return [(-.1, 0), (-.1, H - R)] + [(R * (1 + .08 * math.sin(7 * a)) * math.sin(a), H - R * (1 + .08 * math.sin(7 * a)) * math.cos(a)) for a in [-.15 - (TAU - .3) * j / 40 for j in range(41)]] + [(.1, H - R), (.1, 0)]
    for row in range(8):
        y = 1.6 + 1.25 * row
        for sx in (-1, 1):
            for k in range(3): R, H = r.uniform(.6, 1.0), r.uniform(2.0, 3.8); x = sx * (1.45 + 1.15 * k + r.uniform(-.15, .2)); pop(W.flat((pine if r.random() < .6 else round_)(R, H), .07, W.mat(tr[(row + k) % 4], 'card'), (x, y + r.uniform(-.3, .3), 0), bev=.012), y)
            pts = [(-1.4, 0)] + [(-1.4 + 2.8 * j / 24, .32 + .1 * math.sin(j * 1.9)) for j in range(25)] + [(1.4, 0)]; pop(W.flat(pts, .05, W.mat(tr[(row + 1) % 4], 'card'), (sx * 2.2, y - .55, 0), bev=.01), y - .5)
    def keep(x, y, w, H, c, rf):
        g = W.group((x, y, 0)); m = W.mat(c, 'card'); n = 5; top = []
        for k in range(n): a, b = -w / 2 + w * k / n, -w / 2 + w * (k + 1) / n; top += [(a, H + (.22 if k % 2 == 0 else 0)), (b, H + (.22 if k % 2 == 0 else 0))]
        W.flat([(-w / 2, 0)] + top + [(w / 2, 0)], .12, m, parent=g, bev=.015); W.flat([(-w * .6, H + .22), (w * .6, H + .22), (0, H + 1.5)], .08, W.mat(rf, 'card'), (0, .1, 0), parent=g, bev=.012)
        for zz in (H * .75, H * .45): W.box((.24, .15, .42), W.mat('#ffce5a', 'plastic', glow=5), (0, 0, zz), bev=.06, parent=g)
        pop(g, y)
    for x, y, w, H, c, rf in ((-1.9, 10.3, 1.3, 3.2, cas, '#d8405a'), (1.9, 10.3, 1.3, 3.2, cas, '#d8405a'), (-3.1, 11.4, 1.4, 4.4, cas, '#3f6fc0'), (3.1, 11.4, 1.4, 4.4, cas, '#3f6fc0'), (0, 12.3, 2.4, 5.0, cas, '#e8a02f')): keep(x, y, w, H, c, rf)
    # the dragon, in jointed card, over the path; the moon; stars on threads
    dr = W.group((0, 7.6, 5.0)); seg = [W.group(parent=dr) for _ in range(11)]
    for k, g in enumerate(seg):
        s = .62 - .045 * k if k else .7; c = '#e8432f' if k % 2 == 0 else '#ff7a3f'
        if k == 0: W.flat([(-.5, -.25), (-1.15, -.2), (-1.25, .05), (-.7, .2), (-.5, .55), (-.2, .35), (.1, .75), (.25, .3), (.5, .2), (.5, -.3)], .12, W.mat(c, 'card'), parent=g, bev=.02); W.ball(.1, W.mat('#ffe04a', 'candy'), (-.42, -.08, .22), parent=g); W.ball(.05, W.mat('#111111', 'candy'), (-.44, -.16, .22), parent=g)
        else: W.flat([(s * math.cos(a), s * .8 * math.sin(a)) for a in [TAU * j / 24 for j in range(24)]] , .08, W.mat(c, 'card'), parent=g, bev=.015); W.flat([(-.16, s * .6), (.0, s * 1.35), (.16, s * .6)], .05, W.mat('#ffd23a', 'card'), (0, .02, 0), parent=g, bev=.01)
        W.move(g, lambda t, k=k: dict(loc=(-2.4 + .62 * k + .5 * math.sin(t), .06 * (k % 2), .55 * math.sin(k * .75 - t * 4.5)), rot=(0, .3 * math.cos(k * .75 - t * 4.5), 0)))
    wg = W.flat([(0, 0), (-.5, 1.5), (.3, 1.2), (.7, 1.7), (1.1, 1.0), (1.7, 1.1), (1.0, 0)], .06, W.mat('#ffb03f', 'card'), (-.8, .15, .3), parent=dr, bev=.01); W.sway(wg, .5, 1, axis='rx')
    W.flat([(1.1 * math.cos(a), 1.1 * math.sin(a)) for a in [.7 + (TAU - 1.4) * j / 40 for j in range(41)]] + [(.35 + .85 * math.cos(a), .85 * math.sin(a)) for a in [-.75 - (TAU - 1.5) * j / 40 for j in range(41)]], .1, W.mat('#fff0b0', 'card', glow=.9), (1.8, 12.9, 7.2), bev=.015)
    for k in range(16): x, y, z = r.uniform(-3.6, 3.6), r.uniform(2, 11), r.uniform(4.0, 7.2); W.spin(W.flat(star(5, r.uniform(.16, .3)), .05, W.mat('#ffe48a', 'card', glow=.8), (x, y, z), bev=.01), r.uniform(-2, 2)); hung(W, None, x, y, z, 11)
    W.box((2.2, 1.0, .5), W.mat('#d8405a', 'card'), (0, 11.2, .25), bev=.04); W.area((-4, 0, 8), (0, 8, 1), 3.5, 640, '#ffe2c0'); W.area((5, 5, 6), (0, 8, 1), 3, 260, '#c0c8ff'); W.area((0, 7.6, 3.6), (0, 11, 1.4), 1.2, 110, '#ffe0b0'); [W.lamp((x, 9.6, 1.0), 22, '#ffb050', .15) for x in (-1.2, 1.2)]
    return dict(win=3.4, z=2.2, path=[(.4, 2.9, 1.6), (-.4, 5.7, 2.6), (.3, 8.4, 1.9)], exit=(0, 11.1, .5, 0, 1.75), hides=[((1.05, 4.9, .02), -2.4, 1.05), ((-1.0, 6.9, .02), -.6, 1.05), ((1.1, 9.3, .02), -2.4, 1.0)])


def space(W, o):
    """The solar system in a shoebox, due on Monday."""
    r = W.r; ink, acc = [('#1f2a78', '#ff7a4a'), ('#48207a', '#4fd0e0'), ('#0f4470', '#ffc83f')][o['pal'] % 3]; W.dome([(-1, ink), (1, ink)], 45)
    card = W.mat('#c08a54', 'card'); inn = W.mat(ink, 'wall'); W.box((13, .3, 12), inn, (0, 13.4, 4.5), bev=0); W.box((.3, 15, 12), inn, (-5.4, 6.4, 4.5), bev=0); W.box((.3, 15, 12), inn, (5.4, 6.4, 4.5), bev=0); W.box((12, 15, .3), inn, (0, 6.4, 9.6), bev=0); fl = lambda x, y: .16 * math.sin(x * 1.1) * math.cos(y * .9) + .25 * (1 - math.exp(-(x / 3) ** 2))
    W.sheet(13, 17, W.mat('#c9c3cf', 'bread'), (0, 6.5, 0), h=fl, n=60)
    for k in range(24): x, y, s = r.uniform(-4.4, 4.4), r.uniform(.8, 12), r.uniform(.2, .75); W.ring(s, s * .2, W.mat('#b3acbd', 'bread'), (x, y, fl(x, y)), n=36, k=10); W.cyl(s * .9, .03, W.mat('#8f899c', 'bread'), (x, y, fl(x, y) - .0), n=36, bev=.01)
    for k in range(150):
        wall = r.choice('blrt'); p, q = r.uniform(0, 1), r.uniform(.12, 1); s = r.uniform(.04, .16); loc, rot = {'b': ((-5 + 10 * p, 13.2, 9 * q), (PI / 2, r.random(), 0)), 'l': ((-5.2, 13 * p, 9 * q), (PI / 2, r.random(), PI / 2)), 'r': ((5.2, 13 * p, 9 * q), (PI / 2, r.random(), -PI / 2)), 't': ((-5 + 10 * p, 13 * q, 9.4), (0, 0, r.random()))}[wall]; W.flat(star(r.choice([4, 5]), s), .02, W.mat(r.choice(['#fff6d0', '#ffe48a', '#c8f0ff']), 'paper', glow=2.2), loc, rot, .004)
    P = [(-1.9, 4.4, 4.0, .85, ['#e8703f', '#f0a060', '#c8502f'], 0), (2.0, 6.2, 4.9, 1.15, ['#e8c890', '#d89a5a', '#f4e0b8'], 1), (-2.3, 8.6, 5.2, 1.0, ['#4f8fe0', '#6fb8f0', '#3f6fc0'], 0), (1.7, 2.7, 3.7, .5, ['#d8d0c8', '#b8b0a8', '#e8e0d8'], 0), (2.7, 10.2, 3.2, .7, ['#58c0a8', '#88e0c8', '#3f9f90'], 0), (-3.4, 6.2, 2.7, .55, ['#f07fa8', '#ffb0c8', '#d8608f'], 2), (.2, 9.4, 7.0, .8, ['#a878e0', '#c8a0f0', '#8858c0'], 1), (-1.5, 2.2, 3.0, .42, ['#ffd23a', '#fff0a0', '#e8a82f'], 1), (1.8, 8.4, 3.1, .5, ['#ff7f6a', '#ffb09a', '#d85a48'], 1), (-1.3, 10.4, 3.9, .55, ['#6fd0f0', '#b0ecff', '#4fa8d0'], 0), (3.2, 4.4, 2.5, .5, ['#b8e05a', '#dcf29a', '#8fb83a'], 0)]
    for k, (x, y, z, R, c, rg) in enumerate(P):
        g = W.group((x, y, z), (.25, .2, 0)); b = W.group(parent=g); W.ball(R, W.mat(c[0], 'felt'), parent=b)
        for j in range(3): q = (-.5 + .5 * j) * .9; e = math.sqrt(1 - q * q); W.ring(R * e * .985, R * .1, W.mat(c[1 + j % 2], 'felt'), (0, 0, R * q), parent=b, n=44, k=10)
        [W.ball(R * .2, W.mat(c[2], 'felt'), (R * .93 * math.cos(a) * math.cos(u), R * .93 * math.sin(a) * math.cos(u), R * .93 * math.sin(u)), (1, 1, 1), parent=b, sub=2) for a, u in [(r.uniform(0, 6), r.uniform(-.9, .9)) for _ in range(5)]]
        if rg: [W.ring(R * q, .045, W.mat(cc, 'card'), (0, 0, 0), (.25, 0, 0), g, 60, 8) for q, cc in ((1.45, '#fff0c8'), (1.62, acc), (1.8, '#fff0c8'))][:rg + 1]
        W.spin(b, .9 + .3 * k); W.wire([(x, y, z + R), (x, y, 9.5)], .014, W.mat('#f4f0e4', 'paper'), smooth=False); W.move(g, lambda t, k=k: dict(dx=.12 * math.sin(t * 1.4 + k), dz=.07 * math.sin(t * 2.1 + k)))
    # the foil rocket goes round the lot; a lander, flags, a saucer that hops on the beat, a paper comet
    rk = W.group(scale=.75); W.lathe([(0, -1.0), (.3, -1.0), (.42, -.3), (.36, .5), (.16, 1.05), (0, 1.25)], W.mat('#d8dce8', 'foil'), parent=rk); [W.flat([(0, 0), (.45, -.4), (.45, .1), (0, .6)], .06, W.mat(acc, 'card'), (.3 * math.cos(a), .3 * math.sin(a), -.95), (PI / 2, 0, a), .012, rk) for a in (0, TAU / 3, 2 * TAU / 3)]; W.ring(.2, .05, W.mat(acc, 'candy'), (0, -.36, .2), (PI / 2, 0, 0), rk, 24, 8); W.ball(.17, W.mat('#8fe8ff', 'candy', glow=1), (0, -.32, .2), (1, .5, 1), parent=rk)
    fm = W.group((0, 0, -1.0), (PI, 0, 0), parent=rk); W.cone(.28, .95, W.mat('#ff8a1f', 'plastic', glow=6), parent=fm); W.cone(.17, .65, W.mat('#fff0a0', 'plastic', glow=14), (0, 0, .02), parent=fm); W.move(fm, lambda t: dict(sq=1 + .3 * math.sin(t * 40) + .4 * W.beat(t))); W.lamp((0, 0, -1.5), 30, '#ff9a3f', .2, rk)
    def orb(t):
        a = 2.6 - 1.15 * t; return dict(loc=(2.6 * math.cos(a), 6.6 + 3.2 * math.sin(a), 3.2 + .8 * math.sin(2 * a)), rot=(PI / 2, 0, a + PI) if False else (PI / 2 * 1.0, 0, a + PI))
    W.move(rk, orb); u = W.group((-1.5, 7.0, .9)); W.lathe([(0, 0), (.4, .02), (.95, .22), (.95, .28), (.45, .45), (0, .5)], W.mat('#d8dce8', 'tin'), parent=u); W.ball(.42, W.mat('#7fffb0', 'clear'), (0, 0, .42), (1, 1, .9), parent=u); W.ball(.2, W.mat('#5fe05f', 'felt'), (0, 0, .55), (1, 1, 1.2), parent=u); [W.ball(.07, W.mat(['#ff4f4f', '#ffe04a', '#4fc0ff'][k % 3], 'plastic', glow=9), (.8 * math.cos(TAU * k / 9), .8 * math.sin(TAU * k / 9), .18), parent=u, sub=2) for k in range(9)]; W.spin(u, 2.2); W.hop(u, .6, 2)
    c = W.group((1.4, 11.8, 6.6), (0, .6, 0)); W.ball(.3, W.mat('#ffffff', 'foil'), parent=c); [W.flat([(0, .16 - .1 * k), (2.2 - .3 * abs(k), .3 - .3 * k), (0, .0 - .1 * k)], .03, W.mat(['#fff0a0', acc, '#8fe0ff'][k], 'paper', glow=.8), (.1, .02 * k, .1), parent=c, bev=.005) for k in range(3)]
    f = W.group((1.25, 4.3, fl(1.25, 4.3))); W.cyl(.03, 1.3, W.mat('#e8e8f0', 'metal'), parent=f, n=10); W.sway(W.flat([(0, 0), (.75, 0), (.75, .45), (0, .45)], .02, W.mat(acc, 'felt'), (0, 0, .8), parent=f, bev=.004), .3, 1, axis='rz')
    W.box((1.9, 1.2, .5), card, (0, 11.2, .28), bev=.03); W.area((-3.5, 1, 8.5), (0, 8, 2), 2.5, 620, '#ffe8c8'); W.area((4, 4, 8), (-1, 9, 2), 2.5, 420, '#9fb8ff'); W.area((0, 7.4, 4), (0, 11, 1.4), 1.4, 110, '#fff0d8'); W.area((0, -1, 5), (0, 8, 3), 3, 160, '#ffd0c0')
    return dict(win=3.4, z=2.4, path=[(.3, 2.9, 2.1), (-.3, 5.7, 3.2), (.35, 8.4, 2.1)], exit=(0, 11.2, .53, 0, 1.75), hides=[((-1.0, 4.6, .05), -.5, 1.1), ((1.15, 7.6, .05), -2.4, 1.1), ((-1.25, 10.3, .06), -.7, 1.0)])


def play(W, o):
    """Down the tube and out over the ball pit."""
    r = W.r; cs = [['#ff3f3f', '#ffd21f', '#2f8fff', '#3fc85a'], ['#ff5fa8', '#ffb52f', '#3fc8d8', '#8f5fe8'], ['#ff7a2f', '#ffe04a', '#3f6fe8', '#ff4f6a']][o['pal'] % 3]; W.dome([(-1, '#f0e0c8'), (0, '#fff0d8'), (.4, '#a8d8f0'), (1, '#6fb8e8')], 45)
    cx = lambda y: .55 * math.sin(y * 1.0); cz = lambda y: 2.4 + .35 * math.sin(y * .9)
    for k in range(9):                                                                          # the tube: thick rings you can see daylight through, ribbed and bolted
        y = .15 + .5 * k; c = cs[(k // 2) % 4]; dy = .1; ang = math.atan2(cx(y + dy) - cx(y - dy), 2 * dy); pit = math.atan2(cz(y + dy) - cz(y - dy), 2 * dy); g = W.group((cx(y), y, cz(y)), (pit, 0, -ang)); W.lathe([(1.5, -.0), (1.5, .54)], W.mat(c, 'plastic', glow=.32), (0, 0, 0), (-PI / 2, 0, 0), 1, g, 48); W.ring(1.5, .07, W.mat(c, 'candy', glow=.25), (0, 0, 0), (PI / 2, 0, 0), g, 48, 8)
        if k % 2: [W.ball(.05, W.mat('#e8e8f0', 'metal'), (1.44 * math.cos(a), 0, 1.44 * math.sin(a)), parent=g, sub=2) for a in [TAU * j / 10 for j in range(10)]]
    for k in range(1150):                                                                        # the pit, and the balls thrown up on the beat
        x, y = r.uniform(-5, 5), r.uniform(4.8, 13); W.ball(.3, W.mat(r.choice(cs), 'candy'), (x, y, r.uniform(-.25, .3)), sub=3)
    for k in range(38):
        x, y, a, v = r.uniform(-3, 3), r.uniform(5.6, 11.5), r.uniform(0, 6), r.uniform(2.2, 4.6); W.move(W.ball(.3, W.mat(r.choice(cs), 'candy'), (x, y, 0)), lambda t, x=x, y=y, a=a, v=v, k=k: (lambda p: dict(loc=(x + .8 * math.cos(a) * p, y + .5 * math.sin(a) * p, .1 + v * 4 * p * (1 - p)), rot=(0, 0, 0)))(((W.phase(t) + (k % 4) * .5) / 2) % 1))
    for x in (-4.2, 4.2):
        for j, y in enumerate((5.4, 8.6, 11.8)): [W.cyl(.34, 1.15, W.mat(cs[(j + k) % 4], 'felt'), (x, y, 1.15 * k), bev=.1) for k in range(7)]
    net = W.mat('#1f2a4a', 'plastic')
    for x in (-4.4, 4.4): [W.wire([(x, 5 + .8 * k, .3), (x, 5 + .8 * k + (4 if x < 0 else 4), 8)], .02, net, smooth=False) for k in range(-4, 10)], [W.wire([(x, 5 + .8 * k, 8), (x, 5 + .8 * k + 4, .3)], .02, net, smooth=False) for k in range(-4, 10)]
    # an open spiral slide, a climbing wall behind, bunting, foam shapes that bob
    sp = [(-2.7 + 1.2 * math.cos(a), 9.4 + 1.2 * math.sin(a), .6 + 5.6 * a / 9.4) for a in [9.4 * j / 40 for j in range(41)]]; W.wire(sp, .5, W.mat(cs[0], 'candy')); W.cyl(.2, 7, W.mat(cs[1], 'candy'), (-2.7, 9.4, 0)); W.box((11, .5, 9), W.mat(cs[2], 'wall'), (0, 13.4, 4), bev=0)
    for k in range(46): W.ball(r.uniform(.14, .26), W.mat(r.choice([cs[0], cs[1], cs[3], '#ffffff']), 'candy'), (r.uniform(-4.4, 4.4), 13.1, r.uniform(1, 8)), (1, .6, .8), (0, r.uniform(0, 3), 0))
    for k, (x, y, z) in enumerate([(2.6, 6.6, 3.2), (-1.5, 7.2, 5.4), (1.7, 9.4, 5.9), (3.1, 10.6, 3.9), (.2, 11.6, 6.6)]): g = W.group((x, y, z)); [lambda: W.flat(star(5, .7, .55), .4, W.mat(cs[k % 4], 'felt'), parent=g, bev=.1), lambda: W.ring(.5, .2, W.mat(cs[k % 4], 'felt'), (0, 0, 0), (PI / 2, 0, 0), g), lambda: W.box((.9, .9, .9), W.mat(cs[k % 4], 'felt'), bev=.14, parent=g)][k % 3](); W.spin(g, .9 - .3 * k, 'rz'); W.hop(g, .3, 1, k * .5); W.wire([(x, y, z + .4), (x, y, 11)], .02, W.mat('#ffffff', 'plastic'), smooth=False)
    W.cyl(1.25, .8, W.mat('#ffffff', 'felt'), (0, 11.0, 0), bev=.15); W.area((-3, 5, 9.5), (0, 9, 0), 4, 900, '#fff4e0'); W.area((3.5, 8, 9), (0, 9, 0), 3, 500, '#ffffff'); W.area((0, 7.4, 4.4), (0, 11, 1.6), 1.4, 100, '#fff0d8'); W.sun(55, -30, 2.0)
    return dict(win=2.9, z=2.4, path=[(cx(2.6), 2.6, cz(2.6)), (-.1, 5.7, 2.9), (.3, 8.4, 2.1)], exit=(0, 11.0, .8, 0, 1.75), hides=[((-1.1, 7.2, .42), -.5, 1.2), ((1.3, 8.4, .42), -2.4, 1.2), ((1.45, 10.2, .45), -2.4, 1.1)])


# ---- what each world lives in: the window is 1 wide, in the plane y = 0; the thing stands on z = 0 ---------------------
def h_globe(W, P):
    z = .86; W.ball(.6, P, (0, .1, z), sub=5); W.lathe([(0, 0), (.62, 0), (.66, .04), (.66, .1), (.58, .16), (.54, .3), (.46, .38), (0, .38)], W.mat('#8a3f22', 'wood'), (0, .1, 0)); W.ring(.475, .03, W.mat('#e8b04a', 'metal'), (0, .1, .37)); W.box((.4, .03, .11), W.mat('#e8b04a', 'metal'), (0, -.47, .2), (-.12, 0, 0), .012); return z, 1.08


def h_weather(W, P):
    w, h = 1.0, .78; z = .72; wd = W.mat('#9a5a30', 'wood', scale=-.6); W.box((1.5, .75, 1.12), wd, (0, .42, z - .02), bev=.09); W.flat(_rr(1.14, .92, .14), .1, W.mat('#2a2522', 'plastic'), (0, .02, z), holes=[_rr(w, h, .12)], bev=.02); W.flat(_rr(w, h, .12), .01, P, (0, .0, z), bev=0)
    for k, x in enumerate((-.18, 0, .18)): W.cyl(.05, .05, W.mat('#e8c060', 'metal'), (.62, .03, z + .28 - .22 * k), (PI / 2, 0, 0), n=20)
    [W.cyl(.05, .2, W.mat('#5a341c', 'wood'), (sx * .55, .4, -.02), (0, sx * -.15, 0), n=16) for sx in (-1, 1)]; [W.wire([(sx * .05, .4, 1.22), (sx * .55, .45, 1.95)], .014, W.mat('#d8d8e0', 'metal'), smooth=False) for sx in (-1, 1)]; [W.ball(.035, W.mat('#e8432f', 'candy'), (sx * .55, .45, 1.95)) for sx in (-1, 1)]; return z, .8


def _rr(w, h, q, n=8): return [(sx * (w / 2 - q) + q * math.cos(a), sy * (h / 2 - q) + q * math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, PI / 2), (-1, -1, PI), (1, -1, 1.5 * PI)) for a in [a0 + PI / 2 * j / n for j in range(n + 1)]]


def h_lunch(W, P):
    z = .56; c = W.mat('#e8413a', 'tin'); W.flat(_rr(1.2, .98, .14), .5, c, (0, .25, z), holes=[_rr(1.0, .78, .08)], bev=.03); W.flat(_rr(1.0, .78, .08), .01, P, (0, .02, z), bev=0); W.flat(_rr(1.2, .98, .14), .12, W.mat('#ffd23a', 'tin'), (0, .55, z + .62), (PI / 2 - .5, 0, 0), .04)
    W.wire([(-.25, .3, 1.06), (-.25, .3, 1.25), (.25, .3, 1.25), (.25, .3, 1.06)], .035, W.mat('#2a2522', 'plastic'), smooth=False); [W.box((.14, .06, .2), W.mat('#e0e0e8', 'metal'), (sx * .35, -.03, .1), bev=.02) for sx in (-1, 1)]; W.cyl(.17, .62, W.mat('#2f7fc8', 'tin'), (.86, .25, 0)); W.cyl(.18, .24, W.mat('#ffd23a', 'candy'), (.86, .25, .63)); return z, .8


def h_tank(W, P):
    z = .62; W.box((1.16, .7, .1), W.mat('#22262e', 'plastic'), (0, .35, .12)); W.box((1.16, .7, .16), W.mat('#22262e', 'plastic'), (0, .35, 1.14)); [W.box((.06, .06, 1.0), W.mat('#22262e', 'plastic'), (sx * .55, y, z), bev=.01) for sx in (-1, 1) for y in (.03, .67)]; W.box((1.0, .02, .9), P, (0, .01, z), bev=0); [W.box((.02, .6, .9), W.mat('#2f9fd0', 'candy', glow=.5), (sx * .56, .35, z), bev=0) for sx in (-1, 1)]; W.box((1.0, .02, .9), W.mat('#2f9fd0', 'candy', glow=.5), (0, .68, z), bev=0); W.box((.8, .3, .1), W.mat('#fff8e0', 'plastic', glow=3), (0, .3, 1.26), bev=.03); return z, .9


def h_book(W, P):
    z = .66; cov = W.mat('#7a2f4a', 'card'); pg = W.mat('#f7efda', 'paper'); [W.box((.92, .1, 1.3), cov, (sx * .46, .16 - .0, z), (0, 0, sx * -.12), .03) for sx in (-1, 1)]; [W.flat([(0, -.6), (.86, -.6), (.86, .6), (0, .6)], .08, pg, (0 if sx > 0 else 0, .08, z), (PI / 2, 0, -.12 if sx > 0 else PI + .12), .01) for sx in ()]
    arch = [(-.5, -.42), (.5, -.42)] + [(.5 * math.cos(a), .08 + .42 * math.sin(a)) for a in [PI * j / 20 for j in range(21)]]; W.flat(_rr(1.74, 1.22, .04), .09, pg, (0, .06, z), holes=[arch], bev=.01); W.flat(arch, .01, P, (0, .02, z), bev=0); g = W.mat('#e8b04a', 'metal'); W.wire([(x, .0, z + y) for x, y in arch], .02, g, cyclic=True, smooth=False)
    for sx in (-1, 1): W.flat(star(5, .09), .03, g, (sx * .72, .0, z + .42), bev=.006); [W.box((.24, .01, .02), W.mat('#6a5f58', 'paper'), (sx * .69, .005, z + .2 - .1 * k), bev=0) for k in range(5)]
    return z, .92


def h_space(W, P):
    z = .5; c = W.mat('#c08a54', 'card'); W.flat(_rr(1.14, .94, .02), .8, c, (0, .4, z), holes=[_rr(1.0, .8, .01)], bev=.008); W.flat(_rr(1.0, .8, .01), .01, P, (0, .01, z), bev=0); [W.box((1.12, .02, .34), c, (0, -.1, z + .56), (-.9, 0, 0), .006), W.box((.02, .3, .8), c, (-.68, -.1, z), (0, 0, .7), .006), W.box((.02, .3, .8), c, (.68, -.1, z), (0, 0, -.7), .006)]
    W.flat(star(5, .13), .02, W.mat('#ffd23a', 'foil'), (.42, -.02, z + .45), bev=.004); [W.ball(.1, W.mat(k, 'felt'), (x, .3, 1.06)) for x, k in ((-.3, '#e8703f'), (.05, '#4f8fe0'))]; return z, .8


def h_play(W, P):
    z = .72; c, d = W.mat('#ffd21f', 'candy'), W.mat('#ff3f3f', 'candy'); W.lathe([(.5, 0), (.5, .7), (.58, .7), (.62, .03), (.66, 0), (.62, -.05), (.54, -.05), (.5, 0)], c, (0, 0, z), (-PI / 2, 0, 0), n=56); W.flat(disc(.5, 56), .01, P, (0, .02, z), bev=0); W.ring(.6, .05, d, (0, .45, z), (PI / 2, 0, 0)); [W.cyl(.05, .3, W.mat('#2f6fe0', 'plastic'), (sx * .42, .3, 0), n=16) for sx in (-1, 1)]; W.box((1.2, .7, .08), W.mat('#2f6fe0', 'plastic'), (0, .3, .02)); return z, 1.0


def h_bedroom(W, P):
    """The way home: a doll's house with one window lit."""
    z = .78; m = W.mat('#f2dcb8', 'wood'); sq = _rr(1.0, .92, .03); W.flat(_rr(1.36, 1.5, .02), .7, m, (0, .35, .76), holes=[[(x, y + .02) for x, y in sq]], bev=.015); W.flat(sq, .01, P, (0, .02, z), bev=0); a = .72; [W.box((1.08, .95, .09), W.mat('#c23b3b', 'wood'), (sx * .38, .35, 1.84), (0, sx * a, 0), .02) for sx in (-1, 1)]; W.flat([(-.66, 0), (.66, 0), (0, .62)], .68, m, (0, .35, 1.5), bev=.01); W.flat(disc(.14), .02, W.mat('#ffce5a', 'plastic', glow=5), (0, -.0, 1.72), bev=.004)
    f = W.mat('#fff6e6', 'wood'); [W.box((q[2], .08 if q[2] > .5 else .06, q[3]), f, (q[0], -.02 if q[2] > .5 else -.005, z + q[1]), bev=.012) for q in ((-.53, 0, .07, 1.05), (.53, 0, .07, 1.05), (0, .49, 1.13, .07), (0, -.49, 1.2, .08))]; W.box((.2, .2, .5), W.mat('#a5533c', 'card'), (.42, .4, 2.05), bev=.02); [W.box((.24, .04, .96), W.mat('#2f7f79', 'wood'), (sx * .7, -.02, z), (0, 0, sx * .25), .015) for sx in (-1, 1)]; return z, .92


WORLDS = dict(bedroom=bedroom, globe=globe, weather=weather, lunch=lunch, tank=tank, book=book, space=space, play=play)
HOSTS = dict(bedroom=h_bedroom, globe=h_globe, weather=h_weather, lunch=h_lunch, tank=h_tank, book=h_book, space=h_space, play=h_play)
