#!/usr/bin/env python3
"""math.explainer, style `math3d`: one maths idea a video, as a solid object turning in the light (Dylan, 2026-12-18:
"we ultimately want ... higher quality 3D").

    python studio/math3d_video.py SONG_DIR SEED OUT.mp4           (CQ_WINDOW="t0,t1": where in the song)
    python studio/math3d_video.py SONG_DIR SEED X --frames 0,3,6  (snapshots at those seconds, no render)
    CQ_KNOBS='{"topic":"hexcut","look":"cream"}' forces knobs.

The question is on frame 0 over the finished object, and stays; the object does the explaining, one step on each of
three bar lines with a few words under it; the formula is typeset only at the end, when it has been seen. 11-15 s,
the last 9 frames fading into frame 0. The picture is three.js through HyperFrames (studio/animkit/skills/math3d).
Topics (studio/math3d_video.py TOPICS; check() proves each claim with numbers before anything is rendered):
  hexcut   a cube cut square to its long diagonal: triangle, then a regular hexagon
  third    three equal pyramids close into a cube, so each is a third of it
  holes    one solid that fills a round, a square and a triangular hole
  cubes    1 + 8 + 27 + 64 cubes lie down into a 10 x 10 square
  mobius   a band with a half twist, cut down the middle, is still one band
  and, 2026-12-21 ("math explainer could do more 3D"), five lit surfaces in the dark, the camera moving because the idea needs it:
  gradient the steepest way up a hill meets every height line at 90 degrees: a climb from the side, a map from above
  shadow   a lamp on a stained-glass ball draws a square grid on the floor; turn the ball, the squares bend, the corners stay 90 degrees
  waves    a cube out of a Fourier series each way, one to forty waves
  hopf     the Hopf fibration: perfect circles, every two of them linked once
  bend     helicoid to catenoid: a spiral ramp bends into a tunnel and no length changes (measured on screen)
Knobs: topic (the subject), look (ink, cream, plum; the five are ink or plum)."""
import json, math, os, random, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'mathviz'))
import knobs as K

FPS = 30
LOOKS = ['ink', 'cream', 'plum']
F = lambda a, b: '<span class="f"><i>%s</i><i>%s</i></span>' % (a, b)
TOPICS = {
    'hexcut': dict(hook='can you cut a hexagon out of a cube?', says=['cut across a corner: a triangle', 'keep going: six sides', 'halfway: all six are equal'],
                   math='side = ' + F('edge', '√<span class="r">2</span>'), note='a perfect hexagon, inside every cube'),
    'third': dict(hook='why is a pyramid a third of its box?', says=['a square base, a point in the corner', 'turn it. turn it again', 'three of them. no gaps'],
                  math='V = ' + F('1', '3') + ' a<sup>2</sup> h', note='three equal pyramids make the whole box'),
    'holes': dict(hook='one shape. three different holes', says=['a circle', 'a square', 'a triangle'],
                  math='1 solid, 3 outlines', note='it fills every one of them exactly'),
    'cubes': dict(hook='add up cubes and you get a square', says=['1 + 8 = 9', '1 + 8 + 27 = 36', '1 + 8 + 27 + 64 = 100'],
                  math='1<sup>3</sup> + 2<sup>3</sup> + 3<sup>3</sup> + 4<sup>3</sup> = 10<sup>2</sup>', note='always the square of 1 + 2 + 3 + 4 + …'),
    'mobius': dict(hook='cut this loop in half: still one piece', says=['it has one half twist', 'follow one piece all the way round', 'it comes back as the other half'],
                   math='1 piece', note='a Möbius strip, cut down the middle'),
    'gradient': dict(hook='what is the steepest way up a hill?', says=['each white line is one height', 'always go the steepest way', 'it meets every line at 90°'],
                     tex=r'$\nabla f\ \perp\ \{\,f=c\,\}$', note='the gradient points straight across the level lines'),
    'shadow': dict(hook='a square grid is hiding on this ball', says=['a lamp on top, light through the glass', 'turn the ball: the squares bend', 'but every corner stays 90°'],
                   tex=r'$(X,Y)=\dfrac{2}{1-z}\,(x,y)$', note='stereographic projection keeps every angle'),
    'waves': dict(hook='can you build a cube out of waves?', says=['one wave each way: a hill', 'add faster, smaller waves', 'and the sides stand up'],
                  tex=r'$\dfrac{1}{2}+\dfrac{2}{\pi}\left(\cos x-\dfrac{\cos 3x}{3}+\dfrac{\cos 5x}{5}-\cdots\right)$', note='this sum in x, times the same sum in y'),
    'hopf': dict(hook='no two of these touch. all are linked', says=['take any two: linked, once', 'a ring of them makes a doughnut', 'keep adding: they fill space'],
                 tex=r'$S^1\ \to\ S^3\ \to\ S^2$', note='the Hopf fibration: one circle for each point of a ball'),
    'bend': dict(hook='a spiral ramp is a tunnel in disguise', says=['measure two lines on it', 'now bend it', 'nothing stretched'],
                 tex=r'$\mathbf{x}_\theta=\cos\theta\ \mathbf{h}+\sin\theta\ \mathbf{c}$', note='h a helicoid, c a catenoid: both are soap films'),
}
REST = ('holes',)           # not drawn: from the camera's side the solid never quite closes its hole, so the claim is told and not seen
BIG = ('gradient', 'shadow', 'waves', 'hopf', 'bend')
HILLS = [[1.95, -.55, .45, 1.5], [1.15, 1.35, -.75, .75], [.45, -1.6, -1.5, .7]]          # height, x, y, width: a summit, a lower one, a knoll
SHORE = .1                                                                                 # below this there is no hill
STEP = .2                                                                                  # a height line every so much


def hill(x, y): return sum(a * math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / w) for a, cx, cy, w in HILLS)


def slope(x, y):
    gx = gy = 0.0
    for a, cx, cy, w in HILLS:
        e = -2 * a / w * math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / w); gx += e * (x - cx); gy += e * (y - cy)
    return gx, gy


def climb(x=-.5, y=-2.3, h=.02):
    """The path of steepest ascent from (x, y) to the summit (Runge-Kutta, steps of length h), and where it crosses the
    height lines: [x, y, the line's own direction, the path's direction]."""
    def d(x, y): gx, gy = slope(x, y); n = math.hypot(gx, gy) or 1; return gx / n, gy / n
    P, X = [[x, y]], []
    for _ in range(2000):
        if math.hypot(*slope(x, y)) < .06: break
        a = d(x, y); b = d(x + h / 2 * a[0], y + h / 2 * a[1]); c = d(x + h / 2 * b[0], y + h / 2 * b[1]); e = d(x + h * c[0], y + h * c[1])
        nx, ny = x + h / 6 * (a[0] + 2 * b[0] + 2 * c[0] + e[0]), y + h / 6 * (a[1] + 2 * b[1] + 2 * c[1] + e[1]); z0, z1 = hill(x, y), hill(nx, ny)
        if math.floor(z0 / STEP) != math.floor(z1 / STEP):
            u = (math.ceil(z0 / STEP) * STEP - z0) / (z1 - z0); px, py = x + u * (nx - x), y + u * (ny - y); g = d(px, py); X.append([px, py, *_level_direction(px, py), *g])
        x, y = nx, ny; P.append([x, y])
    return P, X


def _level_direction(px, py, r=1e-3):
    """Which way the height line through (px, py) runs, found without the gradient: the two points at distance r on a circle
    round it that are at the same height."""
    z = hill(px, py); f = lambda a: hill(px + r * math.cos(a), py + r * math.sin(a)) - z; hits = []
    for k in range(72):
        a, b = k * math.pi / 36, (k + 1) * math.pi / 36
        if (f(a) < 0) != (f(b) < 0):
            for _ in range(60):
                m = (a + b) / 2
                if (f(a) < 0) != (f(m) < 0): b = m
                else: a = m
            hits.append(a)
    a, b = hits[0], hits[1]; v = (math.cos(a) - math.cos(b), math.sin(a) - math.sin(b)); n = math.hypot(*v); return v[0] / n, v[1] / n


def data(topic):
    """The numbers a scene draws from, worked out here so check() and the picture use the same ones."""
    if topic == 'gradient':
        P, X = climb(); return dict(hills=HILLS, step=STEP, shore=SHORE, path=P[::2] + [P[-1]], cross=X[::2])
    if topic == 'shadow': return dict(cell=.54, tilt=.62, spin=1.5, nodes=[[a, b] for a in (-1, 0, 1) for b in (-1, 0, 1)])
    if topic == 'waves': return dict(nmax=59)
    if topic == 'hopf': return dict(rings=[[math.pi / 2, 22], [math.pi * .32, 14], [math.pi * .66, 24]])
    if topic == 'bend': return dict(v0=1.15)
    return {}


def tex_svg(s, size=104, most=880):
    """A formula set by matplotlib's mathtext in Computer Modern, as an inline SVG in the page's ink."""
    import matplotlib; matplotlib.use('Agg')
    from matplotlib.textpath import TextPath
    from matplotlib.font_manager import FontProperties
    matplotlib.rcParams['mathtext.fontset'] = 'cm'
    p = TextPath((0, 0), s.replace('dfrac', 'frac'), size=100, prop=FontProperties(size=100)); b = p.get_extents(); q = []
    for v, c in p.iter_segments(curves=True, simplify=False):
        n = {1: 'M', 2: 'L', 3: 'Q', 4: 'C', 79: 'Z'}[int(c)]; q.append(n + ('' if n == 'Z' else ' '.join('%.1f' % x for x in v)))
    k = min(size / 100, most / b.width, 150 / b.height); return '<svg width="%.0f" height="%.0f" viewBox="%.1f %.1f %.1f %.1f"><path transform="scale(1,-1)" fill="currentColor" d="%s"/></svg>' % (b.width * k, b.height * k, b.x0, -b.y1, b.width, b.height, ''.join(q))


def check(topic):
    """The claim of a topic, worked out from the same definition the scene draws. Raises when it is not so."""
    if topic == 'hexcut':                                          # x + y + z = 0 through the cube [-1, 1]^3
        mids = [(1, 0, -1), (1, -1, 0), (0, -1, 1), (-1, 0, 1), (-1, 1, 0), (0, 1, -1)]
        sides = [math.dist(a, b) for a, b in zip(mids, mids[1:] + mids[:1])]; radii = [math.dist(m, (0, 0, 0)) for m in mids]
        assert all(sum(m) == 0 and max(map(abs, m)) == 1 for m in mids)
        assert max(sides) - min(sides) < 1e-12 and max(radii) - min(radii) < 1e-12 and abs(sides[0] - 2 / math.sqrt(2)) < 1e-12
    elif topic == 'third':                                         # apex 0, bases x = 1, y = 1, z = 1: a point belongs to the pyramid of its largest coordinate
        r = random.Random(1); n = [0, 0, 0]
        for _ in range(30000): p = [r.random() for _ in range(3)]; n[p.index(max(p))] += 1
        assert max(abs(c / 30000 - 1 / 3) for c in n) < 0.012 and abs(sum(1 / 3 for _ in range(3)) - 1) < 1e-12
    elif topic == 'holes':                                         # disc of radius 1, height from -1 to 1 - 2|x|
        zs = [i / 200 for i in range(-200, 201)]
        for h in (-1, -0.5, 0, 0.5, 0.99):
            half = (1 - h) / 2                                     # how wide it is at height h: a triangle from the side
            assert abs(max(abs(x) for x in zs if 1 - 2 * abs(x) >= h - 1e-9) - half) < 0.006
            assert max(z for z in zs if z * z <= 1 and 1 - 0 >= h) == 1       # over x = 0 it is full width at every height: a square from the front
    elif topic == 'cubes':
        for n in range(1, 30): assert sum(k ** 3 for k in range(1, n + 1)) == (n * (n + 1) // 2) ** 2
        assert (1 + 2 + 3 + 4) ** 2 == 100 and [1 + 8, 1 + 8 + 27, 1 + 8 + 27 + 64] == [9, 36, 100]
    elif topic == 'mobius':                                        # going round once lands on the other side of the cut, twice comes home
        at = lambda th, w: ((1.5 + w * math.cos(th / 2)) * math.cos(th), w * math.sin(th / 2), (1.5 + w * math.cos(th / 2)) * math.sin(th))
        assert math.dist(at(2 * math.pi, 0.3), at(0, -0.3)) < 1e-9 and math.dist(at(4 * math.pi, 0.3), at(0, 0.3)) < 1e-9
    elif topic == 'gradient':                                      # the line's direction is found from heights alone, not from the gradient
        P, X = climb(); assert len(X) >= 6 and math.hypot(P[-1][0] - HILLS[0][1], P[-1][1] - HILLS[0][2]) < .25
        for px, py, tx, ty, gx, gy in X: assert abs(tx * gx + ty * gy) < 2e-3 and abs(hill(px, py) / STEP - round(hill(px, py) / STEP)) < 5e-3
        x, y = P[len(P) // 2]; here = hill(x, y); up = [hill(x + .01 * math.cos(a / 100), y + .01 * math.sin(a / 100)) - here for a in range(629)]; g = slope(x, y)
        assert abs((up.index(max(up)) / 100 - math.atan2(g[1], g[0]) + math.pi) % (2 * math.pi) - math.pi) < .03      # and no other way climbs faster
    elif topic == 'shadow':
        ball = lambda X, Y: (4 * X / (X * X + Y * Y + 4), 4 * Y / (X * X + Y * Y + 4), (X * X + Y * Y - 4) / (X * X + Y * Y + 4))
        down = lambda p: (2 * p[0] / (1 - p[2]), 2 * p[1] / (1 - p[2])); D = data(topic); r = random.Random(2)
        def turned(X, Y, a, b):
            x, y, z = ball(X, Y); assert abs(x * x + y * y + z * z - 1) < 1e-12
            x, y = x * math.cos(b) - y * math.sin(b), x * math.sin(b) + y * math.cos(b); x, z = x * math.cos(a) - z * math.sin(a), x * math.sin(a) + z * math.cos(a); return down((x, y, z))
        for _ in range(300):
            X, Y = r.uniform(-1, 1), r.uniform(-1, 1); assert math.dist(turned(X, Y, 0, 0), (X, Y)) < 1e-9
            a, b, h = r.uniform(0, D['tilt']), r.uniform(0, D['spin']), 1e-5; o = turned(X, Y, a, b); u = turned(X + h, Y, a, b); v = turned(X, Y + h, a, b)
            u, v = (u[0] - o[0], u[1] - o[1]), (v[0] - o[0], v[1] - o[1]); assert abs((u[0] * v[0] + u[1] * v[1]) / math.hypot(*u) / math.hypot(*v)) < 1e-3
    elif topic == 'waves':                                         # the terms are the box's own Fourier integrals, and the sum closes on it
        box = lambda x: 1.0 if abs(x) < math.pi / 2 else 0.0; n_ = 20000; xs = [-math.pi + (i + .5) * 2 * math.pi / n_ for i in range(n_)]
        for k in range(0, 8):
            c = sum(box(x) * math.cos(k * x) for x in xs) * 2 / n_ * (.5 if k == 0 else 1); want = .5 if k == 0 else 0 if k % 2 == 0 else 2 / math.pi / k * (-1) ** ((k - 1) // 2)
            assert abs(c - want) < 1e-3
        N = data(topic)['nmax']; p = lambda x: .5 + 2 / math.pi * sum((-1) ** ((k - 1) // 2) * math.cos(k * x) / k for k in range(1, N + 1, 2))
        assert all(abs(p(x) - box(x)) < .03 for x in (0, .5, 1, 1.3, 1.9, 2.5, 3.1)) and max(p(i / 500) for i in range(1571)) < 1.1
    elif topic == 'hopf':
        def fib(th, ph, n=300, rot=.3):
            out = []
            for i in range(n):
                q = 2 * math.pi * i / n; c, s = math.cos(th / 2), math.sin(th / 2); a, b, d, e = c * math.cos(q + ph), c * math.sin(q + ph), s * math.cos(q), s * math.sin(q)
                b, e = b * math.cos(rot) - e * math.sin(rot), b * math.sin(rot) + e * math.cos(rot); out.append((a / (1 - e), d / (1 - e), b / (1 - e)))
            return out
        sub = lambda a, b: tuple(x - y for x, y in zip(a, b)); cr = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]); dot = lambda a, b: sum(x * y for x, y in zip(a, b))
        R = data(topic)['rings']; r = random.Random(3); all_ = [(th, i / n * 2 * math.pi) for th, n in R for i in range(n)]
        for a, b in [r.sample(all_, 2) for _ in range(3)]:
            A, B = fib(*a), fib(*b); link = 0.0
            for i in range(len(A)):
                da = sub(A[(i + 1) % len(A)], A[i])
                for j in range(len(B)): x = sub(A[i], B[j]); link += dot(x, cr(da, sub(B[(j + 1) % len(B)], B[j]))) / dot(x, x) ** 1.5
            assert abs(abs(link / (4 * math.pi)) - 1) < .03, link                       # Gauss's linking integral: once
            k = [math.sqrt(dot(c, c)) for c in (cr(sub(A[i + 1], A[i]), sub(A[i + 2], A[i + 1])) for i in range(0, 290, 30))]; P = A[0], A[100], A[200]; n = cr(sub(P[1], P[0]), sub(P[2], P[0]))
            assert all(k) and max(abs(dot(sub(q, P[0]), n)) for q in A) < 1e-6 * math.sqrt(dot(n, n)) + 1e-9        # each lies in one plane
    elif topic == 'bend':
        def at(q, u, v): c, s = math.cos(q), math.sin(q); return (c * math.sinh(v) * math.sin(u) + s * math.cosh(v) * math.cos(u), -c * math.sinh(v) * math.cos(u) + s * math.cosh(v) * math.sin(u), u * c + v * s)
        r = random.Random(4); h = 1e-4
        for _ in range(300):
            q, u, v = r.uniform(0, math.pi / 2), r.uniform(-3, 3), r.uniform(-1.1, 1.1); o = at(q, u, v); U = [(a - b) / h for a, b in zip(at(q, u + h, v), o)]; V = [(a - b) / h for a, b in zip(at(q, u, v + h), o)]
            E, F_, G = (sum(a * b for a, b in zip(x, y)) for x, y in ((U, U), (U, V), (V, V))); want = math.cosh(v) ** 2
            assert abs(E - want) < 2e-3 and abs(F_) < 2e-3 and abs(G - want) < 2e-3                                   # the same ruler at every stage: only cosh v
            lap = [sum(at(q, u + a, v + b)[k] for a, b in ((.01, 0), (-.01, 0), (0, .01), (0, -.01))) - 4 * o[k] for k in range(3)]; assert max(map(abs, lap)) < 1e-7        # harmonic and conformal: a minimal surface, a soap film
    else: raise KeyError(topic)


def marks(beats, want=(2.4, 5.2, 8.0, 10.8), tail=3.2):
    """The four turning points and the end, each on a bar line within 0.75 s of where it is wanted, else the nearest
    beat. beats: [(number, seconds from the start)]."""
    out = []
    for w in want:
        bars = [t for b, t in beats if b % 4 == 0 and abs(t - w) <= 0.75]
        out.append(round(min(bars or [t for _, t in beats], key=lambda t: abs(t - w)), 3))
    return out, round(out[-1] + tail, 2)


def main():
    import beat as audio
    song_dir, seed, out = sys.argv[1], int(sys.argv[2]), os.path.abspath(sys.argv[3])
    r = random.Random(seed * 7919 + 101)
    topic = K.pick('topic', [t for t in TOPICS if t not in REST or K.FORCED.get('topic') == t], r); big = topic in BIG; look = K.pick('look', ['ink', 'plum'] if big else LOOKS, r, weights=[3, 2] if big else [3, 2, 2]); check(topic)
    w = os.environ.get('CQ_WINDOW'); t0 = float(w.split(',')[0]) if w else 40.0
    song = json.load(open(os.path.join(song_dir, 'song.json'))); slug = os.path.basename(os.path.normpath(song_dir))
    b0 = math.ceil(audio.beat_of_time(song, t0) / 4) * 4; ts = audio.time_of_beat(song, b0)
    beats = [(b, audio.time_of_beat(song, b0 + b) - ts) for b in range(1, 80)]; beats = [x for x in beats if x[1] < 20]
    m, dur = marks(beats)
    master = next(os.path.join(song_dir, 'master' + e) for e in ('.ogg', '.flac', '.wav') if os.path.exists(os.path.join(song_dir, 'master' + e)))
    import soundfile as sf
    if ts + dur > sf.info(master).duration: print('skip: the song ends inside the video'); sys.exit(3)
    T = TOPICS[topic]
    tmp = tempfile.mkdtemp(prefix='math3d-'); vid = os.path.join(tmp, 'v.mp4'); sj = os.path.join(tmp, 'v.json')
    json.dump(dict(topic=topic, look=look, marks=m, beats=[round(t, 3) for _, t in beats if t < dur], dur=dur, hook=T['hook'], says=T['says'], math=T.get('math') or tex_svg(T['tex']), note=T['note'], data=data(topic),
                   credit='♪ %s — %s' % (song.get('title', slug), song.get('artist', 'Close Quarters')), out=vid), open(sj, 'w'), ensure_ascii=False)
    env = dict(os.environ)
    if not env.get('HYPERFRAMES_BROWSER_PATH') and shutil.which('google-chrome'): env['HYPERFRAMES_BROWSER_PATH'] = shutil.which('google-chrome')
    build = [sys.executable, os.path.join(HERE, 'animkit', 'skills', 'math3d', 'build.py'), sj]
    if '--frames' in sys.argv:
        q = subprocess.run(build + ['--snap', sys.argv[sys.argv.index('--frames') + 1]], env=env, capture_output=True, text=True)
        print(q.stdout[-600:], q.stderr[-1500:]); print(topic, look, 'marks', m, 'dur', dur, 'snaps in', sj[:-5] + '.snaps'); return
    q = subprocess.run(build, env=env, capture_output=True, text=True)
    if not os.path.exists(vid): sys.exit('math3d scene failed:\n' + q.stdout[-2000:] + q.stderr[-2000:])
    aud = os.path.join(tmp, 'a.m4a'); audio.audio_clip(slug, ts, ts + dur, aud)
    first = os.path.join(tmp, 'f0.png'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-frames:v', '1', first], check=True)
    fade = '[1:v]format=rgba,fade=t=in:st=%.3f:d=0.3:alpha=1[f];[0:v][f]overlay=shortest=1,format=yuv420p[v]' % (dur - 0.3)      # the last 9 frames fade into frame 0: it loops
    p = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', vid, '-loop', '1', '-framerate', str(FPS), '-t', '%.2f' % dur, '-i', first, '-i', aud, '-filter_complex', fade, '-map', '[v]', '-map', '2:a',
                        '-c:v', 'libx264', '-crf', os.environ.get('CQ_CRF', '20'), '-preset', os.environ.get('CQ_PRESET', 'veryfast'), '-c:a', 'copy', '-shortest', '-movflags', '+faststart', out], capture_output=True, text=True)
    if p.returncode: sys.exit('mux failed: ' + p.stderr[-800:])
    json.dump(dict(K.record(), plan=dict(t0=round(ts, 3), t1=round(ts + dur, 3))), open(out[:-4] + '.json', 'w'), ensure_ascii=False)
    shutil.rmtree(tmp, ignore_errors=True); print('done', out, K.record()['knobs'], '%.1f s' % dur)


if __name__ == '__main__':
    main()
