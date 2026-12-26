"""How does your phone know what song this is? (@how.does.that `ear`, 2026-12-26). Everything on the board is the song itself: the
hills are the real spectrogram of Silver and Gold, the stars its real loudest points (ear.json, made by `python studio/film/ear.py`).
Reference: instagram.com/reel/DhY8h9PC-iZ (conspectus.en, "how your music travels": first person, every song a coloured ribbon, one
true surprise in the middle). Facts: scripts.py."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(os.path.dirname(HERE)); FPS = 24; PI = math.pi
SONG = os.path.join(REPO, 'studio', 'songs', 'silver-and-gold'); DATA = os.path.join(HERE, 'ear.json'); NT, NF = 44, 26; LYRIC = 76.17


def measure(a=74.9, d=5.6):
    """The song's own hills and stars: NT steps of time by NF bands, and the points louder than everything round them."""
    import subprocess, numpy as np
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), '-t', str(d), '-i', os.path.join(SONG, 'master.ogg'), '-ac', '1', '-ar', '11025', '-f', 'f32le', '-'], capture_output=True); x = np.frombuffer(r.stdout, np.float32); n = 1024; h = 128; F = np.abs(np.fft.rfft(np.stack([x[i:i + n] * np.hanning(n) for i in range(0, len(x) - n, h)]), axis=1)); fq = np.fft.rfftfreq(n, 1 / 11025); e = np.geomspace(90, 4600, NF + 1); B = np.stack([F[:, (fq >= max(lo, 0)) & (fq < max(hi, lo + 12))].max(1) if ((fq >= lo) & (fq < max(hi, lo + 12))).any() else F[:, np.argmin(abs(fq - lo))] for lo, hi in zip(e, e[1:])], 1); m = len(B) // NT; G = np.stack([B[k * m:(k + 1) * m].max(0) for k in range(NT)]); G = 20 * np.log10(G + 1e-4); G = G + np.linspace(0, 16, NF)[None]; G = np.clip((G - np.percentile(G, 25)) / (G.max() - np.percentile(G, 25)), 0, 1)
    P = [(float(G[i, j]), i, j) for i in range(NT) for j in range(NF) if G[i, j] >= G[max(0, i - 2):i + 3, max(0, j - 2):j + 3].max() and G[i, j] > .42]; P = sorted(P, reverse=True)[:38]; S = sorted((i, j, round(v, 3)) for v, i, j in P); Q = []
    for k, (i, j, v) in enumerate(S): c = sorted((abs(b - j) + .5 * (q - i), z) for z, (q, b, _) in enumerate(S) if 2 <= q - i <= 9)[:2]; Q += [(k, z) for _, z in c]
    json.dump(dict(hills=[[round(float(v), 3) for v in r] for r in G], stars=S, pairs=Q), open(DATA, 'w')); print(len(S), 'stars', len(Q), 'pairs')


if __name__ == '__main__': measure(); sys.exit()
from kit import TAU, lin
from mathutils import Vector
from land import smooth, back, FONT
SIGN = os.path.join(REPO, 'fonts', 'Inter-Bold.otf')


def plan():
    d = json.load(open(os.path.join(HERE, 'voice', 'read.json')))[6:14]; w = [x['heard'][-1][2] + .12 for x in d]; gaps = [.25, .4, .35, .35, .4, .45, .5, .25]; t, st = .1, []
    for a, g in zip(w, gaps): st.append(t); t += a + g
    c = [0, st[2] - .15, st[3] - .1, st[5] - .15, st[6] - .2, st[7] - .2, t + 4.6]; mk = [cafe, hills, stars, skies, dial, answer]; bg = [('#2a1c22', .5), ('#0b1030', .5), ('#0b1030', .5), ('#0b1030', .5), ('#3a2a22', .5), ('#0b1030', .5)]
    dur = round(c[-1] * FPS) / FPS; lv = [(0, .62), (.05, .30), (t - .25, .30), (t - .05, 1.0), (dur, 1.0)]
    return dict(dur=dur, st=st, w=w, end=t, song0=LYRIC - t, level=lv, words=[x['heard'] for x in d], shots=[dict(t0=a, t1=b, make=m, bg=g, seed=4 + k) for k, (a, b, m, g) in enumerate(zip(c, c[1:], mk, bg))])


COL = ['#ff5f6d', '#ffb03b', '#ffe066', '#5fe0b8', '#54b8ff', '#a07bff', '#ff7ac8']
def at(P, k, word, d=0.0):
    """When paragraph k says a word, on the film's clock."""
    q = [x for x in P['words'][k] if x[0].lower().strip('.,?!') == word]; return P['st'][k] + (q[0][1] if q else d)


def phone(W, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), s=1.0, screen='#1c2350', glow=1.2):
    g = W.group(loc, rot, s, parent); W.box((1.0, 2.05, .13), W.mat('#23242e', 'candy'), bev=.06, parent=g, seg=4); W.box((.90, 1.93, .02), W.mat(screen, 'plastic', glow=glow), (0, 0, .066), bev=.005, parent=g); W.box((.24, .055, .02), W.mat('#0c0c12', 'candy'), (0, .87, .078), bev=.008, parent=g); return g


def ribbon(W, pts, col, r=.05, glow=2.2): return W.wire(pts, r, W.mat(col, 'plastic', glow=glow))


def guitar(W, parent=None, loc=(0, 0, 0), s=1.0):
    g = W.group(loc, scale=s, parent=parent); w, d = W.mat('#e08a3c', 'candy'), W.mat('#5b3320', 'wood'); W.flat([((.50 + .16 * math.cos(2 * a) + .06 * math.sin(a) * -1) * math.cos(a), (.72 + .02 * math.cos(2 * a)) * math.sin(a) * (1 if math.sin(a) < 0 else .86)) for a in [TAU * k / 40 for k in range(40)]], .22, w, bev=.05, parent=g); W.cyl(.17, .02, W.mat('#20140e', 'plastic'), (0, -.10, .12), (PI / 2, 0, 0), parent=g); W.box((.16, .1, 1.5), d, (0, -.08, 1.2), bev=.02, parent=g); W.box((.26, .1, .36), d, (0, -.07, 2.05), bev=.03, parent=g); W.box((.36, .06, .09), d, (0, -.13, -.38), bev=.02, parent=g)
    for k in range(4): W.wire([(-.054 + .036 * k, -.155, -.36), (-.054 + .036 * k, -.145, 1.95)], .006, W.mat('#f7f3e8', 'metal'), parent=g, smooth=False)
    return g


# ---- the shots -----------------------------------------------------------------------------------------------------------
def cafe(W, S, o):
    """A cafe table: the song comes over as ribbons, the phone lies there. Words and a guitar bounce off it."""
    P = o['plan']; D = o['dur']; t1, t2 = at(P, 1, 'words') - .35, at(P, 1, 'guitar') - .35; tb = W.mat('#a8683c', 'wood'); W.cyl(2.7, .16, tb, (0, 0, -.16), n=80, bev=.05); W.cyl(.16, 3, W.mat('#2b2320', 'metal'), (0, 0, -3.1)); W.sheet(60, 60, W.mat('#5a3a30', 'wood'), (0, 0, -3.1)); W.box((40, .3, 14), W.mat('#3f9c98', 'wall'), (0, 11, 3)); W.box((5.4, .2, 4.2), W.mat('#ffdca0', 'plastic', glow=1.6), (-3.4, 10.75, 3.0), bev=.02)
    for x in (-6.1, -3.4, -.7): W.box((.16, .3, 4.4), W.mat('#5b3a26', 'wood'), (x, 10.7, 3.0), parent=None)
    for z in (.9, 5.1): W.box((5.6, .3, .16), W.mat('#5b3a26', 'wood'), (-3.4, 10.7, z))
    ph = phone(W, None, (0, -.75, .07), (0, 0, .12), 1.0, '#2c3a9a', 1.0); W.move(ph, lambda t: dict(dz=.05 * max(math.exp(-9 * (t - t1 - .42)) if t > t1 + .42 else 0, math.exp(-9 * (t - t2 - .42)) if t > t2 + .42 else 0)))
    for k in range(3): r = W.ring(.16 + .13 * k, .016, W.mat('#8fd0ff', 'plastic', glow=5), (0, 0, .085), parent=ph); W.move(r, lambda t, k=k: dict(scale=1 + .10 * math.sin(t * 7 - k)))
    cup = W.group((1.35, .55, 0)); W.lathe([(0, .02), (.34, .02), (.40, .1), (.48, .62), (.44, .62), (.37, .12), (0, .08)], W.mat('#f4efe4', 'candy'), parent=cup); W.cyl(.43, .02, W.mat('#4b2a18', 'candy'), (0, 0, .5), parent=cup); W.ring(.17, .05, W.mat('#f4efe4', 'candy'), (.53, 0, .34), (PI / 2, 0, 0), cup, 28, 10); W.lathe([(0, 0), (.5, .0), (.72, .07), (.70, .09), (.48, .03), (0, .03)], W.mat('#f4efe4', 'candy'), parent=cup)
    sp = W.group((-1.25, 1.35, 0), (0, 0, .42)); W.box((1.25, .7, 1.75), W.mat('#e2574c', 'candy'), (0, 0, .9), bev=.12, parent=sp); cone = []
    for z, r in ((.62, .43), (1.35, .24)): W.ring(r, .05, W.mat('#f4efe4', 'plastic'), (0, -.36, z), (PI / 2, 0, 0), sp, 40, 10); c = W.ball(r * .9, W.mat('#2b2735', 'felt'), (0, -.35, z), (1, .3, 1), parent=sp); W.move(c, lambda t: dict(dy=-.05 * abs(math.sin((t + W.t0) * TAU * 110.54 / 120)))) 
    for k, c in enumerate(COL):                                                                                               # the ribbons: out of the speaker, over the table, into the phone
        a = k / 6 - .5; g = W.group(); ribbon(W, [(-1.08 + .16 * a, 1.02, (.62 if k % 2 else 1.35) + .10 * a), (-.7 + 1.5 * a, .45 - .4 * abs(a), 1.6 + .26 * k), (.1 + 1.3 * a, -.2, 1.55 + .24 * (k % 3)), (.02 + .5 * a, -.7, .8), (.0 + .25 * a, -.80, .15)], c, .032, 2.6).parent = g; W.move(g, lambda t, k=k: dict(dx=.05 * math.sin(t * 3 + k), dz=.05 * math.sin(t * 4.1 + k * 1.3)))
    def bounce(t, a, sx): u = t - a; v = u / .42; b = max(0, u - .42); return dict(loc=(sx * 2.6 * (1 - v), -1.6 * (1 - v) - .72 * v, 2.9 * (1 - v) + .55 * v + .8 * math.sin(PI * v)) if v < 1 else (-sx * 2.3 * b, -.72 - 1.2 * b, .55 + 3.4 * b - 4.6 * b * b), rot=(.3 * u, sx * 1.6 * u, sx * .8 * u), hide=u < 0 or b > 1.25)
    wd = W.group(); f = W.mat('#fff2da', 'candy'); W.words('la la la', .62, f, (0, 0, 0), (PI / 2.6, 0, 0), .14, os.path.join(REPO, 'fonts', 'BagelFatOne-Regular.ttf'), wd); W.move(wd, lambda t: bounce(t, t1, 1)); gt = W.group(); guitar(W, gt, (0, 0, -.6), .62); W.move(gt, lambda t: bounce(t, t2, -1))
    for x, y, z, p in ((-3, -3, 4.5, 260), (3.2, .5, 3.6, 120)): W.lamp((x, y, z), p, '#ffcf9a', .7)
    W.area((-3.4, 9.5, 3), (0, 0, .4), 4.0, 900, '#ffd9a0'); W.area((1.5, -5.5, 6.5), (0, 0, .4), 3.0, 420, '#fff0dc'); [W.ball(.22, W.mat('#ffcf8a', 'plastic', glow=9), (-5 + 2.6 * k, 8.8, 5.4 - .3 * (k % 2))) for k in range(5)]; S.exposure = .35; S.dof = ((0, -.75, .3), 2.2)
    return lambda t: ((.35 - .25 * smooth(t / D), -5.6 + .9 * smooth(t / D), 3.5 - .3 * smooth(t / D)), (0, .1, .72), 48, 0)


def board(W, grow=None, dim=None, lit=None, parent=None, scale=(.20, .20)):
    """The song from above: time to the right, pitch away from you, loudness up. Bars that grow, then sink except the loudest."""
    D = json.load(open(DATA)); H, ST = D['hills'], {(i, j) for i, j, _ in D['stars']}; sx, sy = scale; place = lambda i, j, z=0.0: ((i - (NT - 1) / 2) * sx, (j - (NF - 1) / 2) * sy, z); return D, H, ST, place


def night(W, n=140, seed=3):
    import random
    W.dome([(-1, '#0a0f2c'), (0, '#141b4a'), (.25, '#1d2560'), (1, '#0a0e2a')], 120, (0, 0, 0), .9)


def hills(W, S, o):
    """The song as a city of bars, the real one; then only the loudest points keep their light."""
    P = o['plan']; D = o['dur']; T = W.t0; keep = at(P, 2, 'loudest', 1.9) - T - .1; throw = at(P, 2, 'throws', 2.6) - T; night(W); d, H, ST, pl = board(W); W.box((9.4, 5.9, .2), W.mat('#10163c', 'candy'), (0, 0, -.12), bev=.06); star = W.mat('#ffe9a0', 'plastic', glow=16)
    ms = [W.mat(c, 'plastic', glow=.35) for c in ('#27408f', '#2f63c9', '#23a5c4', '#3fd39a', '#ffd257', '#ff7a4a')]
    for i in range(NT):
        for j in range(NF):
            v = H[i][j]
            if v < .06: continue
            h = .08 + 1.75 * v ** 1.6; b = W.group(pl(i, j)); W.box((.17, .17, 1), ms[min(5, int(v * 6.3))], (0, 0, .5), bev=.03, parent=b, seg=1); a = .15 + (i / NT) * (keep - .3); s = (i, j) in ST
            W.move(b, lambda t, h=h, a=a, s=s, i=i, j=j: dict(sq3=(1, 1, max(1e-3, h * back((t - a) / .3) * (1 if s else 1 - .97 * smooth((t - throw - .02 * j) / .5))))))
            if s: q = W.ball(.10, star, pl(i, j, h + .10), sub=2); W.move(q, lambda t, i=i: dict(scale=max(0, back((t - keep - .012 * i) / .35))))
    W.sun(40, -35, 2.4, '#dfe6ff', 6); W.lamp((0, -6, 5), 500, '#8fb4ff', 1.5); S.exposure = .1
    return lambda t: ((-4.4 + 3.2 * smooth(t / D), -8.2 + 1.0 * smooth(t / D), 4.4 + 2.2 * smooth(t / D)), (-.5 + .5 * smooth(t / D), .1, .45), 50, 0)


def links(W, D, pl, z, col, when, r=.02, glow=5, parent=None, only=None):
    for n, (a, b) in enumerate(D['pairs']):
        if only and n not in only: continue
        p, q = Vector(pl(*D['stars'][a][:2], z)), Vector(pl(*D['stars'][b][:2], z)); g = W.group(p, (0, 0, math.atan2(q.y - p.y, q.x - p.x)), parent=parent); L = (q - p).length; W.box((1, r * 2, r * 2), W.mat(col, 'plastic', glow=glow), (.5, 0, 0), bev=.002, parent=g, seg=1); W.move(g, lambda t, L=L, a=when(n): dict(sq3=(max(1e-3, L * smooth((t - a) / .3)), 1, 1)))


def stars(W, S, o):
    """The same points with the city gone: a sky. Then pairs, and one pair measured."""
    P = o['plan']; D_ = o['dur']; T = W.t0; night(W); d, H, ST, pl = board(W, scale=(.112, .30)); t1 = at(P, 4, 'joins') - T; t2 = at(P, 4, 'two') - T; t3 = at(P, 4, 'time') - T; t4 = at(P, 4, "that's") - T; W.box((40, 30, .1), W.mat('#0c1238', 'felt'), (0, 0, -.3)); r = W.r
    for k, (i, j, v) in enumerate(d['stars']): q = W.ball(.055 + .075 * v, W.mat('#fff1c0' if k % 3 else '#cfe2ff', 'plastic', glow=14), pl(i, j, .1), sub=2); W.move(q, lambda t, k=k: dict(scale=1 + .22 * math.sin(t * 5 + k * 1.7)))
    for k in range(130): W.ball(r.uniform(.008, .02), W.mat('#8fa0e0', 'plastic', glow=1.6), (r.uniform(-8, 8), r.uniform(-9, 9), 0), sub=1)
    n = len(d['pairs']); links(W, d, pl, .1, '#7fb4ff', lambda k: t1 + 1.1 * k / n)
    mid = min(range(n), key=lambda k: abs(d['stars'][d['pairs'][k][0]][0] - NT * .42) + abs(d['stars'][d['pairs'][k][0]][1] - NF * .5) - .8 * (d['stars'][d['pairs'][k][1]][0] - d['stars'][d['pairs'][k][0]][0])); a, b = [Vector(pl(*d['stars'][q][:2], .14)) for q in d['pairs'][mid]]; links(W, d, pl, .15, '#ffd257', lambda k: t2, .035, 12, only={mid})
    for q, c in ((a, 0), (b, .25)): g = W.ring(.24, .03, W.mat('#ffd257', 'plastic', glow=10), q); W.move(g, lambda t, c=c: dict(scale=max(0, back((t - t2 - c) / .35))))
    lo = min(a.y, b.y) - .62; br = W.group((a.x, lo, .16)); L = b.x - a.x; gold = W.mat('#ffd257', 'plastic', glow=8); W.box((L, .045, .045), gold, (L / 2, 0, 0), bev=.005, parent=br); [W.box((.045, .24, .045), gold, (x, 0, 0), bev=.005, parent=br) for x in (0, L)]; W.words('%.1f s' % ((b.x - a.x) / .112 * 5.6 / NT), .34, gold, (L / 2, -.32, 0), (0, 0, 0), .02, SIGN, br); W.move(br, lambda t: dict(sq3=(1, max(1e-3, back((t - t3) / .35)), 1), hide=t < t3))
    c = (a + b) / 2; S.exposure = 0
    def cam(t): u = smooth((t - t2 + .35) / .9) * (1 - .9 * smooth((t - t4 + .1) / .8)); p = Vector((0, -2.6 + 1.6 * smooth(t / 1.6), 9.4 + .5 * smooth(t / D_))); return p.lerp(Vector((c.x, c.y - 1.4, 4.4)), u), Vector((0, .1, 0)).lerp(Vector((c.x, c.y - .25, 0)), u), 52, 0
    return cam


def skies(W, S, o):
    """A library of skies, one a song. The wrong ones pass; on the right one every pair lands."""
    P = o['plan']; D_ = o['dur']; T = W.t0; night(W); d, H, ST, pl = board(W); r = W.r; hit = at(P, 5, 'line') - T; k0 = .32; dk = W.mat('#1a2358', 'candy'); fr = W.mat('#3a4aa0', 'plastic', glow=.5); wh = W.mat('#cfd8ff', 'plastic', glow=5); go = W.mat('#ffd257', 'plastic', glow=12); n = 13; gap = 2.35; goal = 9
    def sky(parent, right):
        W.box((3.1, 1.95, .06), dk, (0, 0, 0), (PI / 2, 0, 0), .05, parent); W.box((3.18, 2.03, .04), fr, (0, .03, 0), (PI / 2, 0, 0), .05, parent); S2 = d['stars'] if right else [(r.randrange(NT), r.randrange(NF), r.random()) for _ in range(30)]
        for i, j, v in S2: W.ball(.022 + .022 * v, wh, ((i - 21.5) * .066, -.06, (j - 12.5) * .068), sub=1, parent=parent)
    for k in range(n):
        for row in (-1, 0, 1):
            g = W.group((k * 3.4 + (0 if row == 0 else 1.7), 0 if row == 0 else 1.4, row * gap)); sky(g, row == 0 and k == goal); W.move(g, lambda t, g_=k, row=row: dict(dz=.04 * math.sin(t * 2 + g_ + row)))
    me = W.group((0, -.35, 0)); mv = lambda t: 3.4 * goal * (.12 * smooth(t / .6) + .88 * smooth((t - .3) / (hit - .35)))                                      # what the phone heard, slid along the shelf until it fits
    for n_, (a, b) in enumerate(d['pairs']):
        p, q = [Vector(((d['stars'][x][0] - 21.5) * .066, 0, (d['stars'][x][1] - 12.5) * .068)) for x in (a, b)]; g = W.group(p, (0, -math.atan2(q.z - p.z, q.x - p.x), 0), parent=me); L = (q - p).length; W.box((L, .018, .018), go, (L / 2, 0, 0), bev=.002, parent=g, seg=1)
    for i, j, v in d['stars']: W.ball(.035, go, ((i - 21.5) * .066, 0, (j - 12.5) * .068), sub=1, parent=me)
    W.move(me, lambda t: dict(dx=mv(t) + .10 * math.sin(t * 9) * (1 - smooth((t - hit + .5) / .4)), dy=.24 * smooth((t - hit) / .2))); fl = W.box((3.3, .02, 2.15), W.mat('#ffd257', 'plastic', glow=5), (3.4 * goal, .06, 0), bev=.06); W.move(fl, lambda t: dict(sq3=(1 + .03 * math.sin(t * 8), 1, 1 + .05 * math.sin(t * 8)), hide=t < hit + .1)); W.sun(30, 20, 1.6, '#cfd8ff', 8); S.exposure = 0
    return lambda t: ((mv(t) - .5 * (1 - smooth(t / hit)), -9.4 + 2.6 * smooth((t - hit + .4) / .9), .35), (mv(t) + .2 * (1 - smooth(t / hit)), 0, 0), 50, 0)


def old(W, parent=None):
    """A phone of 2002, nobody's in particular: straight down the middle of its keys is 2, 5, 8, 0."""
    g = W.group(parent=parent); W.box((1.15, 2.75, .42), W.mat('#31508f', 'candy'), bev=.17, parent=g, seg=5); W.box((.92, .86, .06), W.mat('#1b2438', 'candy'), (0, .72, .20), bev=.05, parent=g); W.box((.80, .64, .03), W.mat('#b7d977', 'plastic', glow=1.4), (0, .72, .235), bev=.02, parent=g); K = {}
    for n, s in enumerate('123456789*0#'):
        x, y = (n % 3 - 1) * .32, -.13 - .30 * (n // 3); k = W.group((x, y, .20), parent=g); W.box((.27, .21, .09), W.mat('#e9ecf2', 'plastic'), bev=.05, parent=k); W.words(s, .15, W.mat('#22305a', 'plastic'), (0, -.005, .05), (0, 0, 0), .008, SIGN, k); K[s] = k
    W.box((.34, .13, .08), W.mat('#e9ecf2', 'plastic'), (0, .13, .21), bev=.04, parent=g); [W.box((.03, .09, .03), W.mat('#101628', 'plastic'), ((q - 2) * .08, 1.22, .205), bev=.008, parent=g) for q in range(5)]; W.cyl(.09, .34, W.mat('#22305a', 'candy'), (.40, 1.52, 0), (PI / 2, 0, 0), parent=g) if False else None; return g, K


def dial(W, S, o):
    """2002: ring a number, hold the phone up, and get a text."""
    P = o['plan']; D = o['dur']; T = W.t0; ink = W.mat('#26331a', 'plastic'); dl = next((x for x in P['words'][6] if x[0].startswith('2580')), (0, 2.6, 3.8)); tm = [P['st'][6] + dl[1] + (dl[2] - dl[1]) * k / 4 + .06 - T for k in range(4)]; held = at(P, 6, 'held', 4.2) - T; hung = at(P, 6, 'hung', 6.8) - T; tx = at(P, 6, 'texted', 7.2) - T
    W.box((60, .3, 30), W.mat('#2f97a3', 'wall'), (0, 7, 4)); W.box((60, 40, .3), W.mat('#7a4a30', 'wood'), (0, 0, -2.6)); g = W.group(); ph, K = old(W, g); dg = []
    for k, (s, a) in enumerate(zip('2580', tm)): q = W.words(s, .44, ink, (-.27 + .18 * k, .70, .256), (0, 0, 0), .006, SIGN, ph); W.move(q, lambda t, a=a: dict(hide=t < a or t > tx - .1)); r = W.box((.31, .25, .05), W.mat('#ffd257', 'plastic', glow=6), (0, 0, 0), bev=.05, parent=K[s]); W.move(K[s], lambda t, a=a: dict(dz=-.06 * math.exp(-((t - a) / .08) ** 2))); W.move(r, lambda t, a=a: dict(hide=not (a - .03 < t < a + .85)))
    for k, (s, y, z) in enumerate((('1 message', .90, .125), ('Silver', .72, .19), ('and Gold', .53, .19))): q = W.words(s, z, ink, (0, y, .256), (0, 0, 0), .006, SIGN, ph); W.move(q, lambda t, k=k: dict(hide=t < tx + .12 * k))
    W.move(g, lambda t: (lambda u, v: dict(loc=(.75 * u, .3 * u, .1 + .5 * u + .04 * math.sin(t * 2) + .03 * math.sin(t * 60) * (tx < t < tx + .5)), rot=(PI / 2 - .32 + .10 * u - .05 * v, -.55 * u, -.12 + .06 * math.sin(t * 1.1) - .35 * u)))(smooth((t - held) / .6) * (1 - smooth((t - hung) / .5)), smooth((t - hung) / .5)))
    sp = W.group((-2.15, 1.5, .1), (0, 0, .55), .8); W.box((2.2, 1.5, 3.6), W.mat('#4a2f22', 'wood'), bev=.10, parent=sp); W.box((2.0, .1, 3.4), W.mat('#1d1a20', 'felt'), (0, -.74, 0), bev=.04, parent=sp)
    for z, r in ((-.62, .78), (.95, .42)): W.ring(r, .08, W.mat('#c9ccd1', 'metal'), (0, -.80, z), (PI / 2, 0, 0), sp, 48, 10); c = W.ball(r * .92, W.mat('#3b3a44', 'felt'), (0, -.76, z), (1, .3, 1), parent=sp); W.move(c, lambda t: dict(dy=-.09 * abs(math.sin((t + W.t0) * TAU * 110.54 / 120))))
    W.move(sp, lambda t: dict(dx=-4.2 * (1 - smooth((t - held + .15) / .6) * (1 - smooth((t - hung) / .5)))))
    for k, c in enumerate(COL[:5]): rb = ribbon(W, [(-1.75, .7, .9 - .32 * k), (-1.25, .1, 1.2 - .22 * k), (-.6, -.1, 1.1 - .1 * k), (.12, .2, 1.45)], c, .035, 2.6); W.move(rb, lambda t, k=k: dict(dz=.05 * math.sin(t * 5 + k), hide=not (held + .45 + .04 * k < t < hung)))
    W.lamp((-3, -5, 5), 520, '#ffd9a8', 1.2); W.lamp((4, -3, 2), 220, '#ff9f7a', 1.2); W.sun(45, -30, 1.4, '#ffe6c8', 6); S.exposure = .45
    return lambda t: ((.35 - .3 * smooth(t / D), -6.4 + .5 * smooth(t / 2.5) - 2.0 * smooth((t - held) / .6) * (1 - smooth((t - hung) / .5)) + 1.1 * smooth((t - hung) / .8), .55), (-.62 * smooth((t - held) / .6) * (1 - smooth((t - hung) / .5)), 0, .12 + .25 * smooth((t - hung) / .8)), 40, 0)


def answer(W, S, o):
    """So, what's this one? The sky answers when the line is sung."""
    P = o['plan']; D = o['dur']; T = W.t0; e = P['end'] - T; night(W); d, H, ST, pl = board(W); r = W.r; sv, gd = W.mat('#dfe8ff', 'plastic', glow=9), W.mat('#ffc83d', 'plastic', glow=9); ss, gs = e + (76.17 - LYRIC), e + (78.35 - LYRIC)
    W.box((40, 40, .1), W.mat('#0c1238', 'felt'), (0, 0, -.3)); ph = phone(W, None, (0, -3.42, .3), (0, 0, 0), 1.05, '#2c3a9a', 1.0)
    for k in range(3): g = W.ring(.18 + .15 * k, .018, W.mat('#8fd0ff', 'plastic', glow=5), (0, 0, .09), parent=ph); W.move(g, lambda t, k=k: dict(scale=1 + .14 * math.sin(t * 7 - k)))
    up = lambda i, j, z=.1: (lambda q: (q[0] * .53, q[1] * .60 + 1.3, z))(pl(i, j))
    for k, (i, j, v) in enumerate(d['stars']):
        for m, w0, w1 in ((W.mat('#cfd8ff', 'plastic', glow=5), -9, ss), (sv if k % 2 else gd, ss, 99)): q = W.ball(.05 + .05 * v, m, up(i, j), sub=2); W.move(q, lambda t, k=k, w0=w0, w1=w1: dict(scale=1 + .3 * math.sin(t * 6 + k), hide=not (w0 + (.004 * k if w0 > 0 else 0) <= t < w1 + .004 * k)))
    for n_, (a, b) in enumerate(d['pairs']):
        p, q = [Vector(up(*d['stars'][x][:2])) for x in (a, b)]; g = W.group(p, (0, 0, math.atan2(q.y - p.y, q.x - p.x))); L = (q - p).length; W.box((1, .02, .02), W.mat('#5f7ad0', 'plastic', glow=3), (.5, 0, 0), bev=.002, parent=g, seg=1); W.move(g, lambda t, L=L, n_=n_: dict(sq3=(max(1e-3, L * smooth((t - .15 - .012 * n_) / .3)), 1, 1)))
    f = os.path.join(REPO, 'fonts', 'Fraunces.ttf')
    for s, m, y, a in (('Silver', sv, -.95, ss + .5), ('and Gold', gd, -1.75, gs + .5)): g = W.group((0, y, .2)); W.words(s, .95, m, (0, 0, 0), (0, 0, 0), .05, f, g); W.move(g, lambda t, a=a: dict(scale=max(0, back((t - a) / .45))))
    for k in range(150): W.ball(r.uniform(.008, .022), W.mat('#8fa0e0', 'plastic', glow=1.6), (r.uniform(-6, 6), r.uniform(-9, 9), 0), sub=1)
    W.sun(60, -20, 1.2, '#cfd8ff', 8); S.exposure = 0
    return lambda t: ((0, -2.2 + .6 * smooth(t / D), 10.6 - .7 * smooth(t / D)), (0, -.55, 0), 48, 0)
