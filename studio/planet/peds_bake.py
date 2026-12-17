"""Bake the `nycfeel` pedestrians (studio/planet/peds/) from the MakeHuman base mesh (CC0, see peds/CREDITS.md).

    python studio/planet/peds_bake.py MAKEHUMAN_DATA_DIR          (makehuman/data from github.com/makehumancommunity/makehuman)

For each person in CAST: the base mesh shaped by MakeHuman's macro targets (ethnicity mix, gender, age, weight,
muscle), its own hair/coat helpers where the look needs them, a cap brim or a bag where it has one, the default
skeleton's weights folded onto a 16-bone game rig, decimated to a PS2 count (about 2,000 triangles), and one
256 x 320 texture in the PS2 way: the clothes painted onto the body (shirt, jacket, jeans, sneakers, a tie, an apron, a
hi-vis vest), the face painted (brows, eyes, lips, stubble), the hair painted on the scalp, a strip at the bottom for the
eyes, the hair helper, the coat and the bag. Clothes are drawn from each texel's 3D position, normal and bone, found by
rasterising the full-resolution mesh into its own UV layout. Writes peds/NAME.npz and peds/NAME.png. Needs bpy (for the
decimation) and the source checkout; the game only needs the baked files."""
import json, math, os, random, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, 'peds')
TW, TH, BODY_H = 256, 320, 256          # texture: the body's own UV square on top, a 64 px strip of patches below

BONES = ['hips', 'spine', 'chest', 'neck', 'head', 'shoulder.L', 'upperarm.L', 'forearm.L', 'hand.L', 'shoulder.R', 'upperarm.R', 'forearm.R', 'hand.R',
         'thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R']
PARENT = {'hips': None, 'spine': 'hips', 'chest': 'spine', 'neck': 'chest', 'head': 'neck', 'shoulder.L': 'chest', 'upperarm.L': 'shoulder.L', 'forearm.L': 'upperarm.L',
          'hand.L': 'forearm.L', 'shoulder.R': 'chest', 'upperarm.R': 'shoulder.R', 'forearm.R': 'upperarm.R', 'hand.R': 'forearm.R', 'thigh.L': 'hips', 'shin.L': 'thigh.L',
          'foot.L': 'shin.L', 'thigh.R': 'hips', 'shin.R': 'thigh.R', 'foot.R': 'shin.R'}
# our bone: (MakeHuman bone whose head is ours, MakeHuman bone whose tail is ours, MakeHuman bones folded into it)
MAP = {'hips': ('root', 'spine05', ['root', 'pelvis.L', 'pelvis.R', 'spine05']), 'spine': ('spine04', 'spine03', ['spine04', 'spine03']),
       'chest': ('spine02', 'spine01', ['spine02', 'spine01', 'breast.L', 'breast.R']), 'neck': ('neck01', 'neck03', ['neck01', 'neck02', 'neck03']),
       'head': ('head', 'head', ['head'])}
for s in 'LR':
    MAP.update({'shoulder.' + s: ('clavicle.' + s, 'shoulder01.' + s, ['clavicle.' + s, 'shoulder01.' + s]),
                'upperarm.' + s: ('upperarm01.' + s, 'upperarm02.' + s, ['upperarm01.' + s, 'upperarm02.' + s]),
                'forearm.' + s: ('lowerarm01.' + s, 'lowerarm02.' + s, ['lowerarm01.' + s, 'lowerarm02.' + s]),
                'hand.' + s: ('wrist.' + s, 'wrist.' + s, ['wrist.' + s]),
                'thigh.' + s: ('upperleg01.' + s, 'upperleg02.' + s, ['upperleg01.' + s, 'upperleg02.' + s]),
                'shin.' + s: ('lowerleg01.' + s, 'lowerleg02.' + s, ['lowerleg01.' + s, 'lowerleg02.' + s]),
                'foot.' + s: ('foot.' + s, 'foot.' + s, ['foot.' + s])})

SK = {'light': (232, 188, 156), 'fair': (240, 206, 178), 'tan': (200, 148, 108), 'brown': (156, 104, 70), 'dark': (104, 68, 46), 'olive': (192, 150, 112)}
ETH = {'light': {'caucasian': 1.0}, 'fair': {'caucasian': 1.0}, 'tan': {'caucasian': 0.5, 'african': 0.2, 'asian': 0.3}, 'brown': {'african': 0.7, 'caucasian': 0.3},
       'dark': {'african': 1.0}, 'olive': {'asian': 0.7, 'caucasian': 0.3}}

# the cast: who they are decides their body and their clothes
CAST = [
    dict(name='suit', male=1, age=38, weight=0.55, skin='light', hair='short', hairc=(52, 36, 24), top='suit', topc=(38, 40, 48), legs='slacks', legc=(38, 40, 48), shoes='leather', tie=(150, 26, 36), bag='brief'),
    dict(name='hoodie', male=1, age=19, weight=0.4, skin='dark', hair='short', hairc=(16, 12, 10), top='hoodie', topc=(150, 28, 36), legs='jeans', legc=(52, 70, 112), shoes='sneaker', shoec=(240, 240, 236), graphic='BKLYN'),
    dict(name='oldlady', male=0, age=74, weight=0.65, skin='fair', hair='bun', hairc=(196, 192, 186), top='coat', topc=(118, 54, 74), coat=0.62, legs='slacks', legc=(70, 62, 58), shoes='leather', bag='hand', bagc=(70, 40, 26)),
    dict(name='officer', male=1, age=45, weight=0.75, skin='brown', hair='peak', hairc=(20, 16, 14), top='uniform', topc=(32, 42, 74), legs='slacks', legc=(28, 32, 54), shoes='leather'),
    dict(name='vendor', male=1, age=52, weight=0.8, skin='olive', hair='cap', hairc=(30, 24, 20), capc=(200, 40, 40), top='apron', topc=(212, 58, 40), legs='jeans', legc=(60, 66, 80), shoes='sneaker', shoec=(60, 60, 64), beard=True),
    dict(name='jogger', male=0, age=27, weight=0.25, muscle=0.6, skin='tan', hair='pony', hairc=(60, 38, 22), top='tank', topc=(40, 168, 210), legs='shorts', legc=(30, 30, 34), shoes='sneaker', shoec=(244, 244, 244)),
    dict(name='girl', male=0, age=23, weight=0.4, skin='brown', hair='long', hairc=(26, 18, 14), top='jacket', topc=(130, 80, 44), legs='jeans', legc=(70, 96, 142), shoes='boot', shoec=(40, 30, 24), bag='shoulder', bagc=(30, 30, 30)),
    dict(name='puffer', male=1, age=29, weight=0.5, skin='tan', hair='beanie', hairc=(30, 22, 16), capc=(220, 170, 40), top='puffer', topc=(36, 38, 44), legs='jeans', legc=(40, 46, 70), shoes='boot', shoec=(150, 104, 50), beard=True),
    dict(name='trench', male=0, age=34, weight=0.45, skin='light', hair='long', hairc=(150, 100, 52), top='coat', topc=(170, 140, 96), coat=0.45, legs='slacks', legc=(30, 30, 34), shoes='boot', shoec=(24, 22, 20), bag='shoulder', bagc=(110, 60, 30)),
    dict(name='tee', male=1, age=24, weight=0.6, skin='olive', hair='bald', hairc=(20, 16, 14), top='tee', topc=(230, 228, 220), legs='cargo', legc=(90, 84, 60), shoes='sneaker', shoec=(30, 30, 30), graphic='NY', bag='back', bagc=(40, 50, 90)),
    dict(name='worker', male=1, age=41, weight=0.7, skin='light', hair='cap', hairc=(90, 60, 36), capc=(236, 236, 230), top='vest', topc=(70, 80, 96), legs='jeans', legc=(52, 62, 90), shoes='boot', shoec=(120, 80, 40)),
    dict(name='student', male=0, age=20, weight=0.35, skin='olive', hair='long', hairc=(14, 12, 12), top='hoodie', topc=(200, 196, 186), legs='wide', legc=(30, 30, 34), shoes='sneaker', shoec=(236, 236, 232), bag='back', bagc=(160, 40, 50)),
]


# ------------------------------------------------------------------------------------------------ MakeHuman data
def load_obj(path):
    V, VT, F = [], [], []; g = None
    for line in open(path):
        if line.startswith('v '): V.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('vt '): VT.append([float(x) for x in line.split()[1:3]])
        elif line.startswith('g '): g = line.split()[1]
        elif line.startswith('f '):
            ts = [t.split('/') for t in line.split()[1:]]
            F.append(([int(t[0]) - 1 for t in ts], [int(t[1]) - 1 if len(t) > 1 and t[1] else -1 for t in ts], g))
    return np.array(V, np.float64), np.array(VT, np.float64), F


def target(data, name):
    d = np.zeros((19158, 3))
    for line in open(os.path.join(data, 'targets', 'macrodetails', name + '.target')):
        if line[0] in '#\n': continue
        p = line.split()
        if len(p) == 4: d[int(p[0])] = [float(x) for x in p[1:]]
    return d


def shape(data, V, c):
    g = 'male' if c['male'] else 'female'
    yo = float(np.clip((90 - c['age']) / 65.0, 0, 1)) if c['age'] > 25 else 1.0
    out = V.copy()
    for eth, w in ETH[c['skin']].items():
        out += w * yo * target(data, '%s-%s-young' % (eth, g)) + w * (1 - yo) * target(data, '%s-%s-old' % (eth, g))
    wgt = c.get('weight', 0.5); mus = c.get('muscle', 0.5)
    for age_, aw in (('young', yo), ('old', 1 - yo)):
        if wgt > 0.5: out += aw * (wgt - 0.5) * 2 * target(data, 'universal-%s-%s-averagemuscle-maxweight' % (g, age_))
        else: out += aw * (0.5 - wgt) * 2 * target(data, 'universal-%s-%s-averagemuscle-minweight' % (g, age_))
        if mus > 0.5: out += aw * (mus - 0.5) * 2 * target(data, 'universal-%s-%s-maxmuscle-averageweight' % (g, age_))
    return out


def to_blender(P, foot):
    """MakeHuman decimetres, Y up, facing +Z -> metres, Z up, facing +Y, feet at 0."""
    return np.stack([-P[:, 0], P[:, 2], P[:, 1] - foot], 1) * 0.1


# ------------------------------------------------------------------------------------------------ rasterising
def raster(tris_uv, tris_attr, W, H):
    """Rasterise triangles in UV space: for every covered texel the interpolated attributes (k channels) and the
    triangle's index. tris_uv (n,3,2) in [0,1]; tris_attr (n,3,k)."""
    k = tris_attr.shape[2]
    A = np.zeros((H, W, k), np.float32); M = np.full((H, W), -1, np.int32)
    px = tris_uv * [W, H]; px[..., 1] = H - px[..., 1]
    for i in range(len(px)):
        t = px[i]; x0, y0 = np.floor(t.min(0)).astype(int); x1, y1 = np.ceil(t.max(0)).astype(int)
        x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, W - 1), min(y1, H - 1)
        if x1 < x0 or y1 < y0: continue
        yy, xx = np.mgrid[y0:y1 + 1, x0:x1 + 1] + 0.5
        (ax, ay), (bx, by), (cx, cy) = t
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12: continue
        l1 = ((by - cy) * (xx - cx) + (cx - bx) * (yy - cy)) / den
        l2 = ((cy - ay) * (xx - cx) + (ax - cx) * (yy - cy)) / den
        l3 = 1 - l1 - l2
        m = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
        if not m.any(): continue
        val = l1[..., None] * tris_attr[i, 0] + l2[..., None] * tris_attr[i, 1] + l3[..., None] * tris_attr[i, 2]
        ys, xs = np.nonzero(m)
        A[ys + y0, xs + x0] = val[ys, xs]; M[ys + y0, xs + x0] = i
    return A, M


def dilate(img, mask, n=6):
    """Spread painted texels into the empty ones round them, so the UV seams don't show the gutter."""
    img = img.copy(); m = mask.copy()
    for _ in range(n):
        acc = np.zeros_like(img); cnt = np.zeros(m.shape, np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            sh = np.roll(np.roll(img * m[..., None], dy, 0), dx, 1); sm = np.roll(np.roll(m, dy, 0), dx, 1)
            acc += sh; cnt += sm
        new = (~m) & (cnt > 0)
        img[new] = acc[new] / cnt[new][:, None]; m = m | new
    return img


def c3(c): return np.array(c, np.float32) / 255.0


def noise(rs, h, w, cell):
    g = rs.rand(h // cell + 2, w // cell + 2)
    im = Image.fromarray((g * 255).astype(np.uint8)).resize(((w // cell + 2) * cell, (h // cell + 2) * cell), Image.BICUBIC)
    return np.asarray(im, np.float32)[:h, :w] / 255.0


def paint(c, P, N, B, cov, L, seed):
    """The body texture: skin, the face, the hair on the scalp, then the clothes, by each texel's 3D position P, normal N
    and bone B (index into BONES). L: landmarks."""
    rs = np.random.RandomState(seed)
    H, W = cov.shape
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; nx, ny, nz = N[..., 0], N[..., 1], N[..., 2]
    bone = lambda *names: np.isin(B, [BONES.index(n) for n in names])
    skin = c3(SK[c['skin']])
    img = np.ones((H, W, 3), np.float32) * skin
    img *= (0.94 + 0.08 * noise(rs, H, W, 8))[..., None]
    head = bone('head') | (bone('neck') & (z > L['chin'] - 0.01))
    ex = abs(L['eyeL'][0]); ez = L['eyeL'][2]; ey = L['eyeL'][1]
    front = ny > 0.35
    # face
    for sx in (-1, 1):
        dx = x - sx * ex; dz = z - ez
        brow = head & front & (np.abs(dx) < 0.022) & (dz > 0.014 + 0.004 * (np.abs(dx) / 0.022)) & (dz < 0.024 + 0.002 * np.abs(dx) / 0.022)
        img[brow] = c3(c['hairc']) * 0.85
        socket = head & (np.abs(dx) < 0.02) & (np.abs(dz) < 0.012) & (y > ey - 0.02)
        img[socket] *= 0.82
        lid = head & (np.abs(dx) < 0.017) & (np.abs(dz - 0.008) < 0.003) & (y > ey - 0.01)
        img[lid] *= 0.6
    nose_side = head & front & (np.abs(x) > 0.008) & (np.abs(x) < 0.02) & (z < ez - 0.01) & (z > ez - 0.045)
    img[nose_side] *= 0.85
    nostril = head & front & (np.abs(x) < 0.016) & (np.abs(z - (ez - 0.046)) < 0.004)
    img[nostril] *= 0.7
    mz = L['mouth']
    lips = head & front & (np.abs(z - mz) < 0.0065 - 0.003 * np.clip(np.abs(x) / 0.025, 0, 1)) & (np.abs(x) < 0.025)
    img[lips] = img[lips] * 0.5 + (c3((168, 80, 72)) if not c['male'] else skin * c3((200, 130, 120))) * 0.5
    img[head & front & (np.abs(z - mz) < 0.0012) & (np.abs(x) < 0.022)] *= 0.55
    img[head & front & (np.abs(x) > 0.03) & (np.abs(x) < 0.05) & (np.abs(z - (ez - 0.03)) < 0.015)] *= np.array([1.04, 0.96, 0.96], np.float32)
    if c.get('beard'):
        stub = head & ((z < mz + 0.014) & (z > L['chin'] - 0.02)) & (ny > -0.2) & ~lips
        img[stub] = img[stub] * 0.55 + c3(c['hairc']) * 0.45
    # hair on the scalp
    hc = c3(c['hairc']); hs = c['hair']
    if hs != 'bald':
        line = ez + (0.045 if hs != 'long' else 0.04)
        scalp = head & ((z > line + 0.01 * np.clip(-ny, 0, 1)) | ((ny < -0.25) & (z > ez - (0.06 if hs in ('long', 'pony', 'bun') else 0.035))))
        sideburn = head & (np.abs(nx) > 0.75) & (z > ez - 0.025) & (z < line + 0.02) & (ny < 0.4)
        scalp |= sideburn
        strand = 0.82 + 0.3 * noise(rs, H, W, 2)[..., None] * (0.8 + 0.4 * np.sin(x * 900)[..., None])
        img[scalp] = (hc * strand)[scalp]
        if hs in ('cap', 'peak', 'beanie'):
            capc = c3(c.get('capc', c.get('topc')))
            cap = head & (z > ez + 0.025) & ((ny > -0.9) | (z > ez + 0.03))
            img[cap] = capc * (0.85 + 0.15 * noise(rs, H, W, 3)[..., None])[cap]
            if hs == 'beanie':
                for k in range(0, 40): img[cap & (np.abs(((z - ez) * 400 + np.arctan2(x, y) * 40) % 6 - 3) < 0.6)] *= 0.97
                img[cap & (np.abs(z - (ez + 0.035)) < 0.008)] *= 0.8
            if hs == 'peak':
                img[cap & front & (np.abs(x) < 0.012) & (np.abs(z - (ez + 0.06)) < 0.01)] = c3((200, 180, 80))
    # garments ------------------------------------------------------------------------------------------------
    waist = L['waist']; tc = c3(c['topc']); lc = c3(c['legc'])
    torso = bone('hips', 'spine', 'chest', 'shoulder.L', 'shoulder.R') | (bone('neck') & (z < L['neckbase'] + 0.03))
    uarm = bone('upperarm.L', 'upperarm.R'); farm = bone('forearm.L', 'forearm.R')
    legs = bone('thigh.L', 'thigh.R', 'shin.L', 'shin.R') | (bone('hips') & (z < waist))
    foot = bone('foot.L', 'foot.R')
    top_kind = c['top']
    sleeve_to = {'tee': L['shoulder'] - 0.12, 'tank': 9, 'vest': L['shoulder'] - 0.12}.get(top_kind, -9)        # z where the sleeve ends
    hem = waist - {'suit': 0.09, 'coat': 0.12, 'puffer': 0.06, 'jacket': 0.03, 'hoodie': 0.05, 'apron': 0.0}.get(top_kind, 0.0)
    shirt = (torso & (z > hem)) | ((uarm | farm) & (z > sleeve_to)) | (legs & (z > hem))
    if top_kind == 'tank':
        shirt = torso & (z > hem) & ~((np.abs(x) > 0.11) & (z > L['shoulder'] - 0.08))
        shirt &= ~(front & (z > L['neckbase'] - 0.06) & (np.abs(x) < 0.06))
    fold = (0.86 + 0.2 * noise(rs, H, W, 4))[..., None]
    img[shirt] = (tc * fold)[shirt]
    collar = torso & (np.abs(z - L['neckbase']) < 0.018) & (top_kind in ('suit', 'jacket', 'coat', 'puffer', 'uniform'))
    img[collar] = tc[None] * 1.18
    if top_kind in ('suit', 'jacket', 'coat', 'uniform'):                   # an open front: shirt and tie, lapels, buttons
        vneck = shirt & front & (z > L['chest'] - 0.06) & (np.abs(x) < (z - (L['chest'] - 0.06)) * 0.55)
        if top_kind == 'suit':
            img[vneck] = c3((236, 236, 232))
            tie = vneck & (np.abs(x) < 0.012 + 0.004 * ((L['neckbase'] - z) / 0.2))
            img[tie] = c3(c.get('tie', (150, 26, 36)))
            img[shirt & front & (np.abs(x) < 0.003) & (z < L['chest'] - 0.06)] *= 0.6
            for bz in (waist + 0.06, waist + 0.14): img[shirt & front & (np.abs(x - 0.01) < 0.005) & (np.abs(z - bz) < 0.005)] = c3((20, 20, 20))
            lap = shirt & front & ~vneck & (np.abs(np.abs(x) - (z - (L['chest'] - 0.06)) * 0.55) < 0.012) & (z > L['chest'] - 0.06)
            img[lap] *= 0.7
        elif top_kind == 'jacket':
            img[vneck] = c3((230, 226, 218)) * 0.9
            img[shirt & front & (np.abs(x) < 0.004)] *= 0.55
        elif top_kind == 'coat':
            img[vneck & (z > L['neckbase'] - 0.05)] = c3((60, 50, 44))
            img[shirt & front & (np.abs(x - 0.02) < 0.003)] *= 0.6
            for bz in np.arange(waist - 0.25, L['chest'], 0.09): img[shirt & front & (np.abs(x - 0.045) < 0.006) & (np.abs(z - bz) < 0.006)] = c3((30, 26, 22))
            img[shirt & (np.abs(z - waist) < 0.015) & (ny > -0.9)] *= 0.72            # the belt
        else:   # uniform
            img[shirt & front & (np.abs(x) < 0.004)] *= 0.6
            for sx in (-1, 1): img[shirt & front & (np.abs(x - sx * 0.07) < 0.03) & (np.abs(z - (L['chest'] + 0.01)) < 0.02)] *= 0.8
            img[shirt & front & (np.abs(x + 0.07) < 0.012) & (np.abs(z - (L['chest'] + 0.04)) < 0.014)] = c3((210, 186, 80))
            img[uarm & (np.abs(z - (L['shoulder'] - 0.08)) < 0.03) & (np.abs(nx) > 0.5)] = c3((200, 190, 120))
    if top_kind == 'hoodie':
        img[shirt & front & (z < waist + 0.13) & (z > waist + 0.0) & (np.abs(x) < 0.09)] *= 0.82       # the pocket
        img[shirt & (ny < -0.3) & (z > L['neckbase'] - 0.08) & (z < L['neckbase'] + 0.04)] *= 0.75   # the hood, down
        for sx in (-1, 1): img[shirt & front & (np.abs(x - sx * 0.03) < 0.004) & (z > L['chest'] - 0.04) & (z < L['neckbase'])] = c3((236, 236, 236))
        img[shirt & (np.abs(z - hem) < 0.02)] *= 0.8
    if top_kind == 'puffer':
        for bz in np.arange(hem, L['neckbase'], 0.06): img[shirt & (np.abs(z - bz) < 0.005)] *= 0.55
        img[shirt & front & (np.abs(x) < 0.004)] *= 0.5
    if top_kind == 'vest':                                                     # a hi-vis vest over a shirt
        vest = torso & (z > waist - 0.02) & (z < L['shoulder'] + 0.02)
        img[vest] = c3((250, 130, 20)) * fold[vest]
        for bz in (waist + 0.08, waist + 0.2): img[vest & (np.abs(z - bz) < 0.016)] = c3((230, 232, 220))
    if top_kind == 'apron':
        ap = (torso | legs) & front & (z < L['chest'] + 0.04) & (z > L['knee'] + 0.08) & (np.abs(x) < 0.17)
        img[ap] = c3((236, 234, 226)) * fold[ap]
        img[ap & (np.abs(z - waist) < 0.008)] *= 0.75
        for k in range(5):
            sx, sz = rs.uniform(-0.12, 0.12), rs.uniform(waist - 0.2, waist + 0.1)
            img[ap & ((x - sx) ** 2 + (z - sz) ** 2 < 0.012 ** 2)] *= c3((220, 140, 120))
    if c.get('graphic'):
        from PIL import ImageFont
        gimg = Image.new('L', (64, 32), 0); dd = ImageDraw.Draw(gimg)
        f = ImageFont.truetype(os.path.join(os.path.dirname(os.path.dirname(HERE)), 'fonts', 'Anton-Regular.ttf'), 26)
        bb = dd.textbbox((0, 0), c['graphic'], font=f); dd.text(((64 - bb[2] + bb[0]) // 2 - bb[0], (32 - bb[3] + bb[1]) // 2 - bb[1]), c['graphic'], font=f, fill=255)
        ga = np.asarray(gimg, np.float32) / 255
        gx = ((0.09 - x) / 0.18 * 63).astype(int); gz = ((L['chest'] + 0.05 - z) / 0.09 * 31).astype(int)
        ok = shirt & front & (gx >= 0) & (gx < 64) & (gz >= 0) & (gz < 32)
        gv = np.zeros_like(x); gv[ok] = ga[gz[ok], gx[ok]]
        gc = c3((236, 236, 236)) if tc.mean() < 0.5 else c3((30, 30, 34))
        img = img * (1 - gv[..., None]) + gc * gv[..., None]
    # legs
    lk = c['legs']
    pants = legs & (z <= hem + 0.001) | (legs & (z < waist))
    if lk == 'shorts': pants &= z > L['knee'] + 0.12
    img[pants] = (lc * fold)[pants]
    if lk in ('jeans', 'wide'):
        fade = pants & front & (np.abs(z - (L['knee'] + 0.12)) < 0.1)
        img[fade] = img[fade] * 1.18 + 0.03
        img[pants & (np.abs(nx) > 0.85)] *= 0.8                                # the outseam
    if lk == 'cargo':
        for sx in (-1, 1): img[pants & (np.abs(nx) > 0.6) & (np.sign(x) == sx) & (np.abs(z - (L['knee'] + 0.18)) < 0.06)] *= 0.78
    if lk in ('slacks',): img[pants & front & (np.abs(np.abs(x) - 0.1) < 0.003) & (z < waist - 0.1)] *= 0.75     # creases
    img[pants & (np.abs(z - waist) < 0.012)] = c3((30, 24, 20))                # belt
    img[pants & (z < L['ankle'] + 0.03)] *= 0.8
    if lk == 'shorts':
        sock = bone('shin.L', 'shin.R') & (z < L['ankle'] + 0.05)
        img[sock] = c3((240, 240, 236))
    # shoes
    sh = c['shoes']; sc = c3(c.get('shoec', (24, 22, 20)))
    shoe = foot | (bone('shin.L', 'shin.R') & (z < L['ankle'] + (0.1 if sh == 'boot' else 0.02)))
    img[shoe] = sc * (0.9 + 0.1 * noise(rs, H, W, 2))[..., None][shoe]
    if sh == 'sneaker':
        img[shoe & (z < 0.025)] = c3((236, 236, 230)) if sc.mean() < 0.6 else c3((120, 120, 120))
        img[shoe & (nz > 0.5) & (np.abs(nx) < 0.3) & (z > 0.03)] *= 0.8                  # laces
    if sh == 'leather': img[shoe & (nz > 0.6)] = img[shoe & (nz > 0.6)] * 1.6 + 0.05
    # hands: skin, knuckle shading
    hand = bone('hand.L', 'hand.R')
    img[hand] = skin * (0.95 + 0.05 * noise(rs, H, W, 2))[..., None][hand]
    # baked shading: lighter on top, darker underneath and in the creases
    img *= (0.84 + 0.16 * np.clip(nz * 0.5 + 0.5, 0, 1))[..., None]
    return np.clip(img, 0, 1)


def patch_eye(c):
    a = np.ones((64, 64, 3), np.float32) * c3((236, 232, 224))
    yy, xx = np.mgrid[0:64, 0:64] - 31.5
    r = np.hypot(xx, yy)
    iris = c3(random.Random(c['name']).choice([(70, 44, 26), (50, 34, 22), (60, 90, 120), (80, 100, 60)]))
    a[r < 15] = iris; a[r < 7] = c3((10, 8, 8)); a[(r > 13) & (r < 15)] *= 0.6
    return a


def patch_hair(c):
    rs = np.random.RandomState(7)
    a = np.ones((64, 64, 3), np.float32) * c3(c['hairc'])
    a *= (0.75 + 0.45 * noise(rs, 64, 64, 2)[:, :, None] * (0.85 + 0.15 * np.sin(np.arange(64) * 1.7))[None, :, None])
    return np.clip(a, 0, 1)


def patch_cloth(rgb, seed=3):
    rs = np.random.RandomState(seed)
    a = np.ones((64, 64, 3), np.float32) * c3(rgb); a *= (0.82 + 0.25 * noise(rs, 64, 64, 4))[..., None]
    return np.clip(a, 0, 1)


# ------------------------------------------------------------------------------------------------ the bake
def bake(data, c, base, skel, weights):
    V0, VT, F = base
    Vs = shape(data, V0, c)
    body_idx = sorted({v for f in F if f[2] == 'body' for v in f[0]})
    foot = Vs[body_idx, 1].min()
    P = to_blender(Vs, foot)
    jpos = lambda name: P[skel['joints'][name]].mean(0)
    heads = {b: jpos(MAP[b][0] + '____head') for b in BONES}; tails = {b: jpos(MAP[b][1] + '____tail') for b in BONES}
    tails['head'] = heads['head'] + np.array([0, 0, 0.2])
    # weights folded onto our bones
    mh_parent = {k: v['parent'] for k, v in skel['bones'].items()}
    owner = {}
    for b, (_h, _t, members) in MAP.items():
        for m in members: owner[m] = b
    def ours(mb):
        while mb not in owner: mb = mh_parent[mb]
        return owner[mb]
    Wt = np.zeros((len(P), len(BONES)), np.float32)
    for mb, lst in weights.items():
        bi = BONES.index(ours(mb))
        for vi, w in lst: Wt[vi, bi] += w
    # landmarks
    eyeL = P[sorted({v for f in F if f[2] == 'helper-l-eye' for v in f[0]})].mean(0)
    eyeR = P[sorted({v for f in F if f[2] == 'helper-r-eye' for v in f[0]})].mean(0)
    L = dict(eyeL=eyeL, eyeR=eyeR, neckbase=heads['neck'][2], chin=heads['neck'][2] + 0.6 * (heads['head'][2] - heads['neck'][2]) - 0.02,
             shoulder=heads['upperarm.L'][2], chest=(heads['chest'][2] + heads['neck'][2]) / 2, waist=heads['thigh.L'][2] + 0.1,
             knee=heads['shin.L'][2], ankle=heads['foot.L'][2])
    L['mouth'] = eyeL[2] - 0.072 * (0.95 if not c['male'] else 1.0)
    L['chin'] = L['mouth'] - 0.04
    # ---- the body texture by rasterising the full mesh in its UV square
    tri_v, tri_t = [], []
    for vs, ts, g in F:
        if g != 'body': continue
        for k in range(1, len(vs) - 1):
            tri_v.append((vs[0], vs[k], vs[k + 1])); tri_t.append((ts[0], ts[k], ts[k + 1]))
    tri_v = np.array(tri_v); tri_t = np.array(tri_t)
    # vertex normals
    Nv = np.zeros_like(P)
    fn = np.cross(P[tri_v[:, 1]] - P[tri_v[:, 0]], P[tri_v[:, 2]] - P[tri_v[:, 0]])
    for k in range(3): np.add.at(Nv, tri_v[:, k], fn)
    Nv /= np.linalg.norm(Nv, axis=1, keepdims=True) + 1e-9
    Bv = Wt.argmax(1).astype(np.float32)
    attr = np.concatenate([P[tri_v], Nv[tri_v], Bv[tri_v][..., None]], -1)
    A, M = raster(VT[tri_t], attr, TW, BODY_H)
    cov = M >= 0
    # the bone of a texel: the vertex of its triangle with the most weight (no blending of indices)
    Bt = np.zeros(cov.shape, np.int32); Bt[cov] = Bv[tri_v[M[cov], 0]].astype(np.int32)
    Nt = A[..., 3:6] / (np.linalg.norm(A[..., 3:6], axis=-1, keepdims=True) + 1e-9)
    body = paint(c, A[..., :3], Nt, Bt, cov, L, hash(c['name']) % 1000)
    body = dilate(body, cov, 8)
    tex = np.zeros((TH, TW, 3), np.float32); tex[:BODY_H] = body
    tex[BODY_H:, 0:64] = patch_eye(c); tex[BODY_H:, 64:128] = patch_hair(c)
    tex[BODY_H:, 128:192] = patch_cloth(c['topc'], 4); tex[BODY_H:, 192:256] = patch_cloth(c.get('bagc', (40, 40, 40)), 5)
    # ---- the mesh: body, eyes, the hair/coat helpers it needs, a brim, a bag
    verts, tris, uvs, wts = [], [], [], []
    def add(vidx_faces, uvfun, part):
        """vidx_faces: list of (vertex indices, uv indices) faces of the shaped mesh."""
        loc = {}; base_n = len(verts)
        for vs, ts in vidx_faces:
            ids = []
            for v in vs:
                if v not in loc: loc[v] = len(verts); verts.append(P[v]); wts.append(Wt[v])
                ids.append(loc[v])
            for k in range(1, len(ids) - 1):
                tris.append((ids[0], ids[k], ids[k + 1])); uvs.append([uvfun(vs[0], ts[0]), uvfun(vs[k], ts[k]), uvfun(vs[k + 1], ts[k + 1])])
        return part
    parts = {}
    bf = [(vs, ts) for vs, ts, g in F if g == 'body']
    parts['body'] = (len(tris), None); add(bf, lambda v, t: (VT[t][0], (64 + VT[t][1] * 256) / 320.0), 'body'); parts['body'] = (parts['body'][0], len(tris))
    for g, eye in (('helper-l-eye', eyeL), ('helper-r-eye', eyeR)):
        ef = [(vs, ts) for vs, ts, gg in F if gg == g]
        def euv(v, t, eye=eye):
            d = P[v] - eye; d = d / (np.linalg.norm(d) + 1e-9)
            return ((0.5 + d[0] * 0.9) * 64 / 256, (0.5 + d[2] * 0.9) * 64 / 320)
        add(ef, euv, 'eye')
    def cyl_uv(v, t, u0):
        p = P[v]; a = (math.atan2(p[0], -p[1]) / (2 * math.pi) + 0.5)
        return ((u0 + a * 64) / 256, (2 + 60 * ((p[2] % 0.3) / 0.3)) / 320)
    if c['hair'] in ('long', 'pony'):
        hf = [(vs, ts) for vs, ts, g in F if g == 'helper-hair']
        # open the face: drop the helper's faces in front of it (below the fringe)
        def infront(vs):
            q = P[vs].mean(0)
            return q[1] > eyeL[1] - 0.05 and q[2] < eyeL[2] + 0.035 and abs(q[0]) < 0.085
        hf = [(vs, ts) for vs, ts in hf if not infront(vs)]
        if c['hair'] == 'pony':                                    # the hair helper's crown only, then a tail
            top = eyeL[2] + 0.01
            hf = [(vs, ts) for vs, ts in hf if min(P[v][2] for v in vs) > top]
        add(hf, lambda v, t: cyl_uv(v, t, 64), 'hair')
    if c.get('coat'):
        cut = L['knee'] + (0.62 - c['coat']) * 0.6
        sf = [(vs, ts) for vs, ts, g in F if g == 'helper-skirt' and min(P[v][2] for v in vs) > cut]
        add(sf, lambda v, t: cyl_uv(v, t, 128), 'coat')
    # extra boxes: a brim, a bag, a ponytail, a bun
    def box(cen, size, bone_w, u0, rot=0.0):
        cx, cy, cz = cen; sx, sy, sz = size
        corners = np.array([[i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], np.float64) * [sx / 2, sy / 2, sz / 2]
        if rot:
            cr, sr = math.cos(rot), math.sin(rot); corners = corners @ np.array([[1, 0, 0], [0, cr, -sr], [0, sr, cr]]).T
        b0 = len(verts)
        for p in corners: verts.append(np.array(cen) + p); wts.append(bone_w)
        quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        for q in quads:
            for k in (1, 2):
                tris.append((b0 + q[0], b0 + q[k], b0 + q[k + 1]))
                uvs.append([((u0 + 4) / 256, 4 / 320), ((u0 + 60) / 256, 4 / 320), ((u0 + 60) / 256, 60 / 320)] if k == 1 else [((u0 + 4) / 256, 4 / 320), ((u0 + 60) / 256, 60 / 320), ((u0 + 4) / 256, 60 / 320)])
    one = lambda name, w=1.0: np.eye(len(BONES), dtype=np.float32)[BONES.index(name)] * w
    hd = heads['head']
    if c['hair'] in ('cap', 'peak'):
        box((0, eyeL[1] + 0.06, eyeL[2] + 0.045), (0.17, 0.08, 0.012), one('head'), 128 if c['hair'] == 'peak' else 192, rot=-0.15)
        tex[BODY_H:, 192:256] = patch_cloth(c.get('capc', c['topc']), 6) if c['hair'] == 'cap' else patch_cloth((20, 20, 24), 6)
    if c['hair'] == 'bun':
        box((0, eyeL[1] - 0.13, eyeL[2] + 0.06), (0.07, 0.06, 0.06), one('head'), 64)
    if c['hair'] == 'pony':
        box((0, eyeL[1] - 0.15, eyeL[2] - 0.02), (0.045, 0.04, 0.16), one('head'), 64, rot=0.25)
    if c.get('bag') == 'back':
        ch = heads['chest']; box((0, ch[1] - 0.17, ch[2] - 0.02), (0.28, 0.13, 0.36), one('chest'), 192)
    if c.get('bag') == 'shoulder':
        box((heads['thigh.R'][0] * 1.9, heads['thigh.R'][1], L['waist'] - 0.02), (0.06, 0.24, 0.18), one('hips'), 192)
    if c.get('bag') in ('hand', 'brief'):
        hp = heads['hand.R']; box((hp[0], hp[1], hp[2] - 0.15), (0.06, 0.3 if c['bag'] == 'brief' else 0.22, 0.2), one('hand.R'), 192)
    V = np.array(verts, np.float32); T = np.array(tris, np.int32); UV = np.array(uvs, np.float32); Wa = np.array(wts, np.float32)
    return V, T, UV, Wa, heads, tails, tex


def decimate(V, T, UV, Wa, ratio):
    """Blender's collapse decimation (symmetric in X), keeping UVs and weights."""
    import bpy
    me = bpy.data.meshes.new('p'); me.from_pydata(V.tolist(), [], T.tolist()); me.update()
    uvl = me.uv_layers.new(); uvl.data.foreach_set('uv', UV.reshape(-1))
    ob = bpy.data.objects.new('p', me); bpy.context.scene.collection.objects.link(ob)
    for k, b in enumerate(BONES):
        vg = ob.vertex_groups.new(name=b); idx = np.nonzero(Wa[:, k] > 1e-3)[0]
        for i in idx: vg.add([int(i)], float(Wa[i, k]), 'REPLACE')
    md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = ratio; md.use_symmetry = True; md.symmetry_axis = 'X'
    bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier='d')
    me = ob.data; me.calc_loop_triangles()
    n = len(me.vertices); V2 = np.zeros(n * 3, np.float32); me.vertices.foreach_get('co', V2); V2 = V2.reshape(n, 3)
    lt = me.loop_triangles; T2 = np.zeros(len(lt) * 3, np.int32); lt.foreach_get('vertices', T2); T2 = T2.reshape(-1, 3)
    L2 = np.zeros(len(lt) * 3, np.int32); lt.foreach_get('loops', L2)
    uvall = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uvall); uvall = uvall.reshape(-1, 2)
    UV2 = uvall[L2].reshape(-1, 3, 2)
    W2 = np.zeros((n, len(BONES)), np.float32)
    for v in me.vertices:
        for g in v.groups: W2[v.index, g.group] = g.weight
    bpy.data.objects.remove(ob)
    return V2, T2, UV2, W2


def main():
    data = sys.argv[1]
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    base = load_obj(os.path.join(data, '3dobjs', 'base.obj'))
    skel = json.load(open(os.path.join(data, 'rigs', 'default.mhskel')))
    weights = json.load(open(os.path.join(data, 'rigs', 'default_weights.mhw')))['weights']
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[2].split(',') if len(sys.argv) > 2 else None
    for c in CAST:
        if only and c['name'] not in only: continue
        V, T, UV, Wa, heads, tails, tex = bake(data, c, base, skel, weights)
        V2, T2, UV2, W2 = decimate(V, T, UV, Wa, 2300.0 / len(T))
        # four strongest bones a vertex, normalised
        top = np.argsort(-W2, 1)[:, :4]; tw = np.take_along_axis(W2, top, 1); tw /= tw.sum(1, keepdims=True) + 1e-9
        np.savez_compressed(os.path.join(OUT, c['name'] + '.npz'), V=V2.astype(np.float32), T=T2.astype(np.int32), UV=UV2.astype(np.float16),
                            BI=top.astype(np.uint8), BW=tw.astype(np.float16), heads=np.array([heads[b] for b in BONES], np.float32),
                            tails=np.array([tails[b] for b in BONES], np.float32), bones=np.array(BONES), parents=np.array([PARENT[b] or '' for b in BONES]))
        Image.fromarray((tex * 255).astype(np.uint8)).save(os.path.join(OUT, c['name'] + '.png'), optimize=True)
        print(c['name'], len(V), 'verts ->', len(V2), 'verts,', len(T2), 'tris', flush=True)


if __name__ == '__main__':
    main()
