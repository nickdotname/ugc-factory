"""The paper kit: real layered card in Blender (bpy, Cycles), for studio/paper_video.py.

Everything is a sheet of card with a thickness, cut with scissors (small straight facets) or torn (the coloured ply stops short
of a rough white core), lying over other sheets at its own height, lit by one lamp from the upper left, so every shadow on
screen is a real one. Scenes are laid out in screen pixels: x 0-1080, y 0-1920 downward at the table (z 0); heights in the same
pixels, toward the camera. A child's place is relative to its parent's own origin.

Stop motion: a scene's pose(t) places everything from scratch for time t, and the renderer asks for 12 poses a second."""
import math, os, random
import numpy as np, cv2, bpy
from mathutils.geometry import delaunay_2d_cdt
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FONT = os.path.join(REPO, 'fonts', 'BagelFatOne-Regular.ttf'); SMALL = os.path.join(REPO, 'fonts', 'Poppins-Bold.ttf')
W, H, TPS = 1080, 1920, 12
U = .01                                                    # one screen pixel in Blender units
PAL = dict(verm='#EB4A22', pink='#EC5C94', gold='#F6AE2D', teal='#149A92', plum='#3A1650', cream='#FBEBD0')   # the whole palette
rng = random.Random(7); nrng = np.random.default_rng(7)

# ---------------------------------------------------------------- shapes: a list of closed loops (outer first, holes after), px
def smooth(pts, n=10):
    p = np.array(pts, float); q = [np.roll(p, k, 0) for k in (1, 0, -1, -2)]; out = []
    for t in np.linspace(0, 1, n, endpoint=False):
        out.append(.5 * (2 * q[1] + (q[2] - q[0]) * t + (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3]) * t * t + (3 * q[1] - q[0] - 3 * q[2] + q[3]) * t ** 3))
    return [np.stack(out, 1).reshape(-1, 2)]
def poly(*pts): return [np.array(pts, float)]
def rect(w, h, x=0, y=0): return poly((x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2))
def ell(rx, ry=None, x=0, y=0, a0=0, a1=2 * math.pi):
    ry = ry or rx; a = np.linspace(a0, a1, 64, endpoint=a1 - a0 < 6.28); return [np.stack([x + rx * np.cos(a), y + ry * np.sin(a)], 1)]
def scallop(r, n, d=.12, x=0, y=0, ph=0):
    a = np.linspace(0, 2 * math.pi, n * 14, endpoint=False); q = r * (1 - d + d * 2 * np.abs(np.sin(n * (a + ph) / 2)) ** .8 - d * .3); return [np.stack([x + q * np.cos(a), y + q * np.sin(a)], 1)]
def star(r, n=5, k=.45, x=0, y=0, ph=-math.pi / 2):
    a = ph + np.arange(2 * n) * math.pi / n; q = np.where(np.arange(2 * n) % 2 == 0, r, r * k); return [np.stack([x + q * np.cos(a), y + q * np.sin(a)], 1)]
def heart(w, x=0, y=0):
    t = np.linspace(0, 2 * math.pi, 90, endpoint=False); k = w / 32
    return [np.stack([x + 16 * np.sin(t) ** 3 * k, y - (13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t) - 2.5) * k], 1)]
def wave(w, h, n, amp, crest=.0, x=0):
    """A strip whose top edge is n waves; its origin is the middle of the top edge."""
    u = np.linspace(-w / 2, w / 2, n * 16 + 1); ph = (u / w + .5) * n * 2 * math.pi
    top = np.stack([u + crest * np.sin(ph) * amp + x, -amp * np.cos(ph)], 1); return [np.concatenate([top, [[w / 2 + x, h], [-w / 2 + x, h]]])]
def hole(outer, *holes): return [outer[0]] + [h[0] for h in holes]
def shift(l, x, y, s=1, r=0):
    c, n = math.cos(r), math.sin(r); return [(q @ np.array([[c, n], [-n, c]])) * s + [x, y] for q in l]

def raster(loops, pad, k=2, solid=False):
    a = np.concatenate(loops); lo = a.min(0) - pad; hi = a.max(0) + pad; m = np.zeros((int((hi[1] - lo[1]) * k) + 2, int((hi[0] - lo[0]) * k) + 2), np.uint8)
    q = [np.round((l - lo) * k).astype(np.int32) for l in loops]
    for part in ([[c] for c in q] if solid else [q]): cv2.fillPoly(m, part, 255, cv2.LINE_AA)
    return m, lo, k
def outline(m, lo, k, eps=.5, holes=True):
    m = cv2.GaussianBlur(m, (0, 0), 1.2); cs, _ = cv2.findContours((m > 127).astype(np.uint8), cv2.RETR_CCOMP if holes else cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); out = []
    for c in cs:
        if cv2.contourArea(c) < 30 * k: continue
        p = c[:, 0].astype(float); s = np.stack([np.convolve(np.r_[p[-3:, i], p[:, i], p[:3, i]], np.ones(7) / 7, 'valid') for i in (0, 1)], 1)
        out.append(cv2.approxPolyDP(s.astype(np.float32)[:, None], eps * k, True)[:, 0] / k + lo)
    return sorted(out, key=lambda c: -cv2.contourArea(c.astype(np.float32)))
def grow(loops, d, k=2, solid=False):
    """The same shape, d px bigger all round (joined up where it meets itself)."""
    m, lo, k = raster(loops, abs(d) + 6, k, solid); e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (int(abs(d) * k) * 2 + 1,) * 2)
    return outline(cv2.dilate(m, e) if d > 0 else cv2.erode(m, e), lo, k, holes=not solid)
def join(*shapes):
    a = np.concatenate([l for s in shapes for l in s]); lo = a.min(0) - 6; hi = a.max(0) + 6; k = 2; M = np.zeros((int((hi[1] - lo[1]) * k) + 2, int((hi[0] - lo[0]) * k) + 2), np.uint8)
    for s in shapes:
        m = np.zeros_like(M); cv2.fillPoly(m, [np.round((l - lo) * k).astype(np.int32) for l in s], 255, cv2.LINE_AA); M = np.maximum(M, m)
    return outline(M, lo, k)
def glyphs(text, size, font=FONT, track=0):
    """Each letter's loops with the whole text centred on 0,0. size: the height of a capital, px."""
    F = ImageFont.truetype(font, 400); b = F.getbbox('H'); cap = b[3] - b[1]; k = size / cap; out = []; x = 0
    for i, ch in enumerate(text):
        adv = F.getlength(text[:i + 1]) - F.getlength(text[:i])
        if ch != ' ':
            im = Image.new('L', (int(adv) + 200, 700), 0); ImageDraw.Draw(im).text((100, 60), ch, font=F, fill=255)
            out.append((ch, [(l - [100 - x, 60 + b[1] + cap / 2]) * k for l in outline(np.array(im), np.zeros(2), 1, .7)]))
        x += adv + track / k
    w = (x - track / k) * k; return [(c, [l - [w / 2, 0] for l in ls]) for c, ls in out], w

# ---------------------------------------------------------------- cutting
def resample(l, step):
    q = np.vstack([l, l[:1]]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; n = max(6, int(d[-1] / step)); s = np.linspace(0, d[-1], n, endpoint=False)
    return np.stack([np.interp(s, d, q[:, i]) for i in (0, 1)], 1)
def normals(l):
    t = np.roll(l, -1, 0) - np.roll(l, 1, 0); n = np.stack([t[:, 1], -t[:, 0]], 1); n /= np.hypot(*n.T)[:, None] + 1e-9
    a = np.sum(l[:, 0] * np.roll(l[:, 1], -1) - np.roll(l[:, 0], -1) * l[:, 1]); return n if a > 0 else -n
def noise(n, scale):
    v = nrng.normal(size=max(3, int(n / scale))); x = np.linspace(0, len(v), n, endpoint=False); return np.interp(x, np.arange(len(v) + 1), np.r_[v, v[:1]])
def torn(loops, w=9):
    """(the coloured ply, the white core under it): the core sticks out by a width that wanders, with fibres on its edge."""
    ply, core = [], []
    for i, l in enumerate(loops):
        l = resample(l, 4); n = normals(l) * (1 if i == 0 else -1); m = len(l); drift = noise(m, 14) * 2.6 + noise(m, 45) * 3.5; l = l + n * drift[:, None]
        ply.append(l + n * (noise(m, 1.6) * 1.0)[:, None]); core.append(l + n * np.clip(w * (.75 + .5 * noise(m, 9)) + noise(m, 1.1) * 1.5, 1.2, w * 2.2)[:, None])
    return ply, core

def inside(p, loops):
    c = np.zeros(len(p), bool)
    for l in loops:
        a, b = l, np.roll(l, -1, 0)
        for (x0, y0), (x1, y1) in zip(a, b):
            if y0 != y1: k = (p[:, 1] < y0) != (p[:, 1] < y1); c ^= k & (p[:, 0] < (x1 - x0) * (p[:, 1] - y0) / (y1 - y0) + x0)
    return c
def mesh(loops, th, curl, name='card'):
    """A sheet of card: face, back and cut edge (material 0 the face, 1 the edge)."""
    a = np.concatenate(loops); lo, hi = a.min(0), a.max(0); size = float(max(hi - lo)); P = [tuple(p) for p in a]; E = []; k = 0
    for l in loops: E += [(k + i, k + (i + 1) % len(l)) for i in range(len(l))]; k += len(l)
    if curl and size > 90:
        g = max(28, size / 9); gx, gy = np.meshgrid(np.arange(lo[0] + g / 2, hi[0], g), np.arange(lo[1] + g / 2, hi[1], g)); q = np.stack([gx.ravel(), gy.ravel()], 1); q = q[inside(q, loops)]; P += [tuple(p) for p in q]
    v, _, f, *_ = delaunay_2d_cdt(P, E, [], 0, 1e-4); v = np.array([tuple(p) for p in v]); f = np.array([t for t in f if len(t) == 3]); f = f[inside(v[f].mean(1), loops)]
    c = (lo + hi) / 2; ang = rng.uniform(0, 6.28); d = (v - c) @ [math.cos(ang), math.sin(ang)] / size * 2; e = (v - c) @ [-math.sin(ang), math.cos(ang)] / size * 2; z = curl * (d ** 2 + .35 * e * d + .25 * e ** 2)
    X = np.stack([v[:, 0], -v[:, 1], z + th], 1) * U; n = len(X); Y = X.copy(); Y[:, 2] -= th * U
    ar = np.cross(X[f[:, 1]] - X[f[:, 0]], X[f[:, 2]] - X[f[:, 0]])[:, 2]; f[ar < 0] = f[ar < 0][:, ::-1]
    ed = {}
    for t in f:
        for i in range(3): ed[(t[i], t[(i + 1) % 3])] = 1
    rim = [(i, j) for i, j in ed if (j, i) not in ed]
    F = [tuple(map(int, t)) for t in f] + [tuple(int(i) + n for i in t[::-1]) for t in f] + [(int(j), int(i), int(i) + n, int(j) + n) for i, j in rim]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(map(float, p)) for p in np.vstack([X, Y])], [], F); idx = np.zeros(len(F), np.int32); idx[2 * len(f):] = 1
    return me, idx

# ---------------------------------------------------------------- the card itself
def lin(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
def fibre(n=2048):
    """One sheet's grain: soft mottling, tooth, and long fibres pressed into it (tiles)."""
    r = np.random.default_rng(3); g = np.zeros((n, n), np.float32)
    for s, a in ((90, .030), (22, .022), (5, .030), (1.1, .055)):
        x = r.normal(size=(n, n)).astype(np.float32); x = cv2.GaussianBlur(np.tile(x, (2, 2)), (0, 0), s)[n // 2:n // 2 + n, n // 2:n // 2 + n]; g += a * x / x.std()
    f = np.zeros((n, n), np.float32)
    for _ in range(5200):
        x, y, a, L = r.uniform(0, n), r.uniform(0, n), r.uniform(0, 6.28), r.uniform(10, 46); b = r.normal(0, .5); q = np.array([[x + L * t * math.cos(a + b * t), y + L * t * math.sin(a + b * t)] for t in np.linspace(0, 1, 7)])
        cv2.polylines(f, [np.round(q * 8).astype(np.int32)], False, float(r.choice([-1, 1, 1]) * r.uniform(.35, 1)), 1, cv2.LINE_AA, 3)
    g += cv2.GaussianBlur(f, (0, 0), .6) * .15; return np.clip(.80 + g * .8, 0, 1)
_img = _mats = None
def card(col, shade=1.0):
    """The material for one colour of card. Its grain comes off one big sheet, laid differently on every piece."""
    global _img, _mats
    if _img is None:
        g = fibre(); n = len(g); _img = bpy.data.images.new('fibre', n, n, float_buffer=False, is_data=True); _img.pixels.foreach_set(np.repeat(g[..., None], 4, 2).astype(np.float32).ravel()); _img.pack(); _mats = {}
    key = (col, shade)
    if key in _mats: return _mats[key]
    m = bpy.data.materials.new('card'); m.use_nodes = True; t = m.node_tree; t.nodes.clear(); N = t.nodes.new; L = t.links.new
    out = N('ShaderNodeOutputMaterial'); d = N('ShaderNodeBsdfDiffuse'); tc = N('ShaderNodeTexCoord'); oi = N('ShaderNodeObjectInfo'); mp = N('ShaderNodeMapping'); im = N('ShaderNodeTexImage'); im.image = _img
    mp.inputs['Scale'].default_value = (.075, .075, .075); L(tc.outputs['Object'], mp.inputs['Vector']); mul = N('ShaderNodeVectorMath'); mul.operation = 'SCALE'; mul.inputs[0].default_value = (7.3, 3.1, 0); L(oi.outputs['Random'], mul.inputs['Scale']); L(mul.outputs[0], mp.inputs['Location'])
    L(mp.outputs[0], im.inputs[0]); r = N('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .45; r.inputs['From Max'].default_value = 1.0; lo, hi = (.50, 1.30) if col != 'cream' else (.76, 1.10); r.inputs['To Min'].default_value = lo; r.inputs['To Max'].default_value = hi; L(im.outputs[0], r.inputs['Value'])
    v = N('ShaderNodeMapRange'); v.inputs['To Min'].default_value = .95; v.inputs['To Max'].default_value = 1.05; L(oi.outputs['Random'], v.inputs['Value']); k = N('ShaderNodeMath'); k.operation = 'MULTIPLY'; L(r.outputs[0], k.inputs[0]); L(v.outputs[0], k.inputs[1])
    c = N('ShaderNodeVectorMath'); c.operation = 'SCALE'; c.inputs[0].default_value = [x * shade for x in lin(PAL.get(col, col))]; L(k.outputs[0], c.inputs['Scale']); L(c.outputs[0], d.inputs['Color'])
    b = N('ShaderNodeBump'); b.inputs['Strength'].default_value = .5; b.inputs['Distance'].default_value = .02; L(im.outputs[0], b.inputs['Height']); L(b.outputs[0], d.inputs['Normal']); L(d.outputs[0], out.inputs[0]); _mats[key] = m; return m

# ---------------------------------------------------------------- things on the table
class Node:
    """A sheet of card or a handle for several. at() places it: everything not given goes back to its resting place."""
    def __init__(s, obj, parent=None, x=0, y=0, z=0, r=0, sc=1):
        s.o = obj; s.kids = []; s.rest = dict(x=x, y=y, z=z, r=r, s=sc); s.up = parent; s.vis = True; s.j = rng.uniform(0, 100); s.boil = 1.0
        bpy.context.scene.collection.objects.link(obj); obj.rotation_mode = 'XYZ'
        if parent: obj.parent = parent.o; parent.kids.append(s)
        s.at()
    def at(s, x=None, y=None, z=None, r=None, s_=None, rx=0, ry=0, sx=1, sy=1, dx=0, dy=0, dz=0, dr=0, show=True):
        q = s.rest; x = (q['x'] if x is None else x) + dx; y = (q['y'] if y is None else y) + dy; z = (q['z'] if z is None else z) + dz; r = (q['r'] if r is None else r) + dr; k = q['s'] if s_ is None else s_
        if s.up is None: x -= W / 2; y -= H / 2
        s.p = (x, y, z, r, k * sx, k * sy, rx, ry); s.o.location = (x * U, -y * U, z * U); s.o.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(-r)); s.o.scale = (max(k * sx, 1e-3), max(k * sy, 1e-3), max(k, 1e-3) if k < 1 else k); s.show(show); return s
    def show(s, v=True): s.vis = bool(v); return s
    def flush(s, on, tick, amt):
        """Hand the visibility down, and set every sheet down a hair differently on every pose (it was touched by a hand)."""
        on = on and s.vis
        if s.o.type == 'MESH': s.o.hide_render = not on
        if on and amt and s.boil:
            q = random.Random(int(s.j * 1000) * 31 + tick); x, y, z, r = s.p[:4]; s.o.location = ((x + q.gauss(0, .55) * s.boil * amt) * U, -(y + q.gauss(0, .55) * s.boil * amt) * U, z * U); s.o.rotation_euler[2] = math.radians(-r + q.gauss(0, .16) * s.boil * amt)
        for k in s.kids: k.flush(on, tick, amt)
def group(parent=None, x=0, y=0, z=0, r=0, sc=1): return Node(bpy.data.objects.new('g', None), parent, x, y, z, r, sc)
def sheet(parent, loops, col, x=0, y=0, z=0, r=0, sc=1, cut='scissor', th=5, curl=3, shade=1.0, edge=9, step=None):
    """One piece of card. cut: scissor (small straight snips), torn (a white rough edge) or clean."""
    core = None
    if cut == 'torn': loops, core = torn(loops, edge)
    elif cut == 'scissor':
        a = np.concatenate(loops); st = step or np.clip(float(max(np.ptp(a, 0))) / 26, 5, 24); loops = [resample(l, st) + nrng.normal(0, .5, (max(6, int(np.hypot(*np.diff(np.vstack([l, l[:1]]), axis=0).T).sum() / st)), 2)) for l in loops]
    me, idx = mesh(loops, th, curl); o = bpy.data.objects.new('card', me); me.materials.append(card(col, shade)); me.materials.append(card('cream')); me.polygons.foreach_set('material_index', idx); n = Node(o, parent, x, y, z, r, sc)
    if core: st = rng.getstate(); me2, i2 = mesh(core, th * .7, 0); o2 = bpy.data.objects.new('core', me2); me2.materials.append(card('cream')); me2.materials.append(card('cream')); c = Node(o2, n, 0, 0, -th * .75); c.boil = 0
    return n
def sticker(parent, loops, col, x=0, y=0, z=0, r=0, sc=1, edge=8, back='cream', th=5, curl=3, bc='scissor', **k):
    """A piece glued on a slightly bigger piece of another card (reads on any ground)."""
    g = group(parent, x, y, z, r, sc); b = sheet(g, grow(loops, edge, solid=False), back, 0, 0, 0, th=th, curl=0, cut=bc); b.boil = 0; f = sheet(g, loops, col, 0, 0, th + 3, th=th, curl=0, **k); f.boil = 0; g.face = f; g.back = b; return g

class Word:
    """A word cut out letter by letter, on one backing card. at time tw it lands: drop (from above, with a squash), pop (hinges up
    like a pop-up book), slide (from the side) or slam (from close to the lens)."""
    def __init__(s, parent, text, size, x, y, z=60, col='cream', back='plum', r=0, tw=0., out=None, way='drop', edge=11, wob=2.5, width=None, arc=0, by='plum', track=2):
        gl, w = glyphs(text, size, track=track)
        if width and w > width: gl, w = glyphs(text, size * width / w, track=track); size *= width / w
        s.w, s.size, s.tw, s.out, s.way, s.text = w, size, tw, out, way, text; s.g = group(parent, x, y, z, r); s.L = []; placed = []
        for i, (c, l) in enumerate(gl):
            a = np.concatenate(l); cx, cy = (a.min(0) + a.max(0)) / 2; rr = rng.uniform(-wob, wob); dy = rng.uniform(-1, 1) * size * .025
            if arc: th = cx / arc; dy += arc * (1 - math.cos(th)); nx = arc * math.sin(th); rr += math.degrees(th)
            else: nx = cx
            placed.append((shift(shift(l, -cx, -cy), 0, 0, 1, math.radians(rr)), nx, cy + dy))
        if back: s.b = sheet(s.g, grow(join(*[shift(l, a, b) for l, a, b in placed]), edge, solid=True), back, th=6, curl=0); s.b.boil = .4
        for i, (l, a, b) in enumerate(placed): n = sheet(s.g, l, col, a, b, 10 + 3 * (i % 2), th=6, curl=0, step=max(5, size / 16)); s.L.append(n)
        s.g.boil = .8
    def pose(s, t, **k):
        g = s.g; d = (t - s.tw) * TPS + .5;              # it lands on the pose nearest the sung word
        show = d >= (-1 if s.way in ('drop', 'slam') else 0); q = dict(k); n = int(math.floor(d))
        if s.out is not None and t >= s.out - .5 / TPS: show = False
        if s.way == 'drop':
            if n < 0: q.update(dz=q.get('dz', 0) + 170, dr=q.get('dr', 0) - 7, dy=q.get('dy', 0) + 14)
            elif n == 0: q.update(sx=1.10, sy=.86, dy=q.get('dy', 0) + s.size * .06)
            elif n == 1: q.update(sx=.96, sy=1.06, dy=q.get('dy', 0) - s.size * .03)
        elif s.way == 'slam':
            if n < 0: q.update(dz=q.get('dz', 0) + 520, dr=q.get('dr', 0) + 9)
            elif n == 0: q.update(sx=1.16, sy=1.10, dr=q.get('dr', 0) - 3)
            elif n == 1: q.update(sx=.95, sy=.97, dr=q.get('dr', 0) + 1.5)
        elif s.way == 'pop':
            q['rx'] = (62, -16, 7, 0)[min(n, 3)] if n >= 0 else 80
        elif s.way == 'slide':
            q['dx'] = q.get('dx', 0) + (-150, 16, -5, 0)[min(n, 3)] if n >= 0 else 0
        g.at(show=show, **q); return s

# ---------------------------------------------------------------- time
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def lerp(a, b, k): return a + (b - a) * k
def ease(t, a, b): k = clamp((t - a) / max(1e-6, b - a)); return k * k * (3 - 2 * k)
def ein(t, a, b): return clamp((t - a) / max(1e-6, b - a)) ** 2
def eout(t, a, b): return 1 - (1 - clamp((t - a) / max(1e-6, b - a))) ** 3
def back(t, a, b, o=1.9): k = clamp((t - a) / max(1e-6, b - a)) - 1; return 1 + (o + 1) * k ** 3 + o * k * k
def key(t, *kv):
    """key(t, (t0, v0), (t1, v1), ...): straight from pose to pose, eased."""
    if t <= kv[0][0]: return kv[0][1]
    for (a, x), (b, y) in zip(kv, kv[1:]):
        if t < b: return lerp(x, y, ease(t, a, b))
    return kv[-1][1]
def hit(t, ts, d=.3):
    """1 on each of the times ts, falling to 0 over d seconds."""
    p = [x for x in ts if x <= t + 1e-3]; return max(0., 1 - (t - p[-1]) / d) if p else 0.

# ---------------------------------------------------------------- the stage
def stage(samples=8, scale=100, threads=0):
    s = bpy.context.scene
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    s.render.engine = 'CYCLES'; c = s.cycles; c.device = 'CPU'; c.samples = samples; c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    for k, v in dict(denoising_quality='FAST', denoising_prefilter='FAST', denoising_input_passes='RGB_ALBEDO_NORMAL', max_bounces=0, diffuse_bounces=0, glossy_bounces=0, transmission_bounces=0, use_light_tree=False, use_adaptive_sampling=False, seed=1).items():
        try: setattr(c, k, v)
        except Exception as e: print('cycles', k, e)
    r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, scale; r.use_persistent_data = True; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 96
    if threads: r.threads_mode = 'FIXED'; r.threads = threads
    s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'; s.view_settings.exposure = 0.0
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(cam); cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 36; cam.data.lens = 36 * 30 / 19.2; cam.location = (0, 0, 30); s.camera = cam; cam.data.clip_end = 200
    la = bpy.data.lights.new('key', 'AREA'); la.energy = 4000; la.size = 3.4; la.color = (1, .95, .87); k = bpy.data.objects.new('key', la); s.collection.objects.link(k); k.location = (-9, 13, 17)
    from mathutils import Vector
    k.rotation_euler = (Vector((0, -1, 0)) - k.location).to_track_quat('-Z', 'Y').to_euler()
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (.80, .82, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .40
    return cam
