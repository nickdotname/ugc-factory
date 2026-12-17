"""Close-up people for the postcard nycfeel (2026-12-17): the full MakeHuman body (CC0; ~13,000 vertices, subdivided
once) with real eyes, lashes, teeth, a hair shell, the full default skeleton (163 bones: fingers, jaw, eyes) and
expression shape keys (blink, talk, smile) from MakeHuman's expression units, lit for real in Cycles (Principled skin
with subsurface, glossy eyes). The game peds (peds/*.npz, ~2,300 triangles) stay for crowds; these are the people in
front of the lens.

Needs the MakeHuman data (studio/planet/mhdata.py pulls what is needed into $CQ_MHDATA, default /tmp/mhdata):
3dobjs/base.obj, rigs/default.mhskel + default_weights.mhw, eyes/brown_eye.png, targets/macrodetails/*.target.gz,
targets/expression/units/<race>/*.target.gz.

    person(spec) -> Hero (rig object, mesh object, helpers to pose and animate)
"""
import gzip, math, os, sys
import numpy as np
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import peds_bake as PB

DATA = os.environ.get('CQ_MHDATA', '/tmp/mhdata')
# lit skin reads warmer than the crowd's flat paint: the same tones a quarter less saturated
PB.SK = {k: tuple(int(round(np.mean(v) + 0.75 * (x - np.mean(v)))) for x in v) for k, v in PB.SK.items()}
TEX = int(os.environ.get('CQ_HERO_TEX', '1024'))
_BASE = {}
KEEP = {'body': 'skin', 'helper-l-eye': 'eye', 'helper-r-eye': 'eye', 'helper-l-eyelashes-1': 'lash', 'helper-l-eyelashes-2': 'lash',
        'helper-r-eyelashes-1': 'lash', 'helper-r-eyelashes-2': 'lash', 'helper-upper-teeth': 'teeth', 'helper-lower-teeth': 'teeth', 'helper-tongue': 'tongue'}
RACE = {'light': 'caucasian', 'fair': 'caucasian', 'tan': 'caucasian', 'brown': 'african', 'dark': 'african', 'olive': 'asian'}
EXPR = {'blinkL': 'eye-left-closure', 'blinkR': 'eye-right-closure', 'open': 'mouth-open', 'smile': 'mouth-corner-puller', 'press': 'mouth-compression',
        'browup': 'eyebrows-left-inner-up', 'browup2': 'eyebrows-right-inner-up', 'purse': 'mouth-pursing'}


def base():
    if not _BASE:
        _BASE['obj'] = PB.load_obj(os.path.join(DATA, '3dobjs', 'base.obj'))
        import json
        _BASE['skel'] = json.load(open(os.path.join(DATA, 'rigs', 'default.mhskel')))
        _BASE['w'] = json.load(open(os.path.join(DATA, 'rigs', 'default_weights.mhw')))['weights']
    return _BASE


def tgt(rel):
    p = os.path.join(DATA, 'targets', rel + '.target.gz')
    d = np.zeros((19158, 3))
    with gzip.open(p, 'rt') as fh:
        for line in fh:
            if line[0] in '#\n': continue
            q = line.split()
            if len(q) == 4: d[int(q[0])] = [float(x) for x in q[1:]]
    return d


def shape(V, c):
    g = 'male' if c['male'] else 'female'
    yo = float(np.clip((90 - c['age']) / 65.0, 0, 1)) if c['age'] > 25 else 1.0
    out = V.copy()
    for eth, w in PB.ETH[c['skin']].items():
        out += w * yo * tgt('macrodetails/%s-%s-young' % (eth, g)) + w * (1 - yo) * tgt('macrodetails/%s-%s-old' % (eth, g))
    wgt = c.get('weight', 0.5); mus = c.get('muscle', 0.5)
    for age_, aw in (('young', yo), ('old', 1 - yo)):
        if wgt > 0.5: out += aw * (wgt - 0.5) * 2 * tgt('macrodetails/universal-%s-%s-averagemuscle-maxweight' % (g, age_))
        else: out += aw * (0.5 - wgt) * 2 * tgt('macrodetails/universal-%s-%s-averagemuscle-minweight' % (g, age_))
        if mus > 0.5: out += aw * (mus - 0.5) * 2 * tgt('macrodetails/universal-%s-%s-maxmuscle-averageweight' % (g, age_))
    return out


def _img(name, arr):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=True)
    rgba = np.ones((h, w, 4), np.float32); rgba[..., :arr.shape[2]] = arr
    rgba[..., :3] = np.clip(rgba[..., :3], 0, 1) ** 2.2                     # painted in sRGB; Blender's float images are linear
    im.pixels.foreach_set(rgba[::-1].ravel()); im.pack(); im.alpha_mode = 'CHANNEL_PACKED'; return im


def _mat(name, setup):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']; setup(m, nt, bsdf); return m


def _tex_node(nt, im, target, k='Base Color', interp='Linear'):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; t.interpolation = interp
    nt.links.new(t.outputs['Color'], target.inputs[k]); return t


def skin_paint(c, P, VT, F, Wt19):
    """The body texture at TEX x TEX: peds_bake's painter (skin, face, the clothes by each texel's 3D place and bone) at
    close-up resolution, then finer face detail: brows of strokes, lip colour and its line, the cheeks' warmth,
    stubble as speckle, pores as noise."""
    tri_v, tri_t = [], []
    for vs, ts, g in F:
        if g != 'body': continue
        for k in range(1, len(vs) - 1):
            tri_v.append((vs[0], vs[k], vs[k + 1])); tri_t.append((ts[0], ts[k], ts[k + 1]))
    tri_v = np.array(tri_v); tri_t = np.array(tri_t)
    Nv = np.zeros_like(P); fn = np.cross(P[tri_v[:, 1]] - P[tri_v[:, 0]], P[tri_v[:, 2]] - P[tri_v[:, 0]])
    for k in range(3): np.add.at(Nv, tri_v[:, k], fn)
    Nv /= np.linalg.norm(Nv, axis=1, keepdims=True) + 1e-9
    Bv = Wt19.argmax(1).astype(np.float32)
    attr = np.concatenate([P[tri_v], Nv[tri_v], Bv[tri_v][..., None]], -1)
    A, M = PB.raster(VT[tri_t], attr, TEX, TEX)
    cov = M >= 0
    Bt = np.zeros(cov.shape, np.int32); Bt[cov] = Bv[tri_v[M[cov], 0]].astype(np.int32)
    Nt = A[..., 3:6] / (np.linalg.norm(A[..., 3:6], axis=-1, keepdims=True) + 1e-9)
    return A[..., :3], Nt, Bt, cov


class Hero:
    pass


def person(c, name='hero', subdiv=1):
    """Build one close-up person from a cast row (peds_bake.CAST style: male, age, skin, weight, hair, hairc, top, topc,
    legs, legc, shoes...). Returns a Hero with .rig, .mesh, .pose(bone, euler), .expr(key, value)."""
    B = base(); V0, VT, F = B['obj']; skel = B['skel']
    Vs = shape(V0, c)
    body_idx = sorted({v for f in F if f[2] == 'body' for v in f[0]})
    foot = Vs[body_idx, 1].min()
    P = PB.to_blender(Vs, foot)
    jpos = lambda j: P[skel['joints'][j]].mean(0)
    # the 19-bone weights the painter wants (folded as peds_bake does)
    mh_parent = {k: v['parent'] for k, v in skel['bones'].items()}
    owner = {}
    for b, (_h, _t, members) in PB.MAP.items():
        for m in members: owner[m] = b
    def ours(mb):
        while mb not in owner: mb = mh_parent[mb]
        return owner[mb]
    Wt19 = np.zeros((len(P), len(PB.BONES)), np.float32)
    for mb, lst in B['w'].items():
        bi = PB.BONES.index(ours(mb))
        for vi, w in lst: Wt19[vi, bi] += w
    heads = {b: jpos(PB.MAP[b][0] + '____head') for b in PB.BONES}
    eyeL = P[sorted({v for f in F if f[2] == 'helper-l-eye' for v in f[0]})].mean(0)
    eyeR = P[sorted({v for f in F if f[2] == 'helper-r-eye' for v in f[0]})].mean(0)
    L = dict(eyeL=eyeL, eyeR=eyeR, neckbase=heads['neck'][2], shoulder=heads['upperarm.L'][2], chest=(heads['chest'][2] + heads['neck'][2]) / 2,
             waist=heads['thigh.L'][2] + 0.1, knee=heads['shin.L'][2], ankle=heads['foot.L'][2])
    L['mouth'] = eyeL[2] - 0.072 * (0.95 if not c['male'] else 1.0); L['chin'] = L['mouth'] - 0.04
    Pt, Nt, Bt, cov = skin_paint(c, P, VT, F, Wt19)
    c = dict(c); c['_sk'] = c['skin']
    _noise = PB.noise
    PB.noise = lambda rs, h_, w_, cell: 0.5 + 0.4 * (_noise(rs, h_, w_, max(1, cell * TEX // 256)) - 0.5)   # its own scale, gentler (cloth, not camouflage)
    try: body = PB.paint(c, Pt, Nt, Bt, cov, L, abs(hash(c['name'])) % 1000)
    finally: PB.noise = _noise
    body = detail(body, c, Pt, Nt, Bt, cov, L)
    body = PB.dilate(body, cov, 6)
    # which texels are skin (alpha 1) and which are cloth (0): by colour against the skin tone, the face always skin
    sk_ = np.array(PB.SK[c['skin']], np.float32) / 255
    chroma = lambda a: a / (a.sum(-1, keepdims=True) + 1e-4)
    dist = np.abs(chroma(body) - chroma(sk_)).sum(-1) + 0.6 * np.abs(body.mean(-1) - sk_.mean())
    skinm = np.clip(1.4 - dist / 0.06, 0, 1)
    skinm[(Bt == PB.BONES.index('head')) & (Pt[..., 2] < L['eyeL'][2] + 0.045)] = 1.0
    if c.get('top') not in ('tank',):                                          # a tucked-in top: no skin between it and the trousers
        trunk = np.isin(Bt, [PB.BONES.index(b_) for b_ in ('hips', 'spine', 'chest')])
        gap = trunk & (Pt[..., 2] > L['waist'] - 0.04) & (Pt[..., 2] < L['waist'] + 0.14) & (skinm > 0.3)
        body[gap] = np.array(c['topc'], np.float32) / 255 * 0.9; skinm[gap] = 0.0
    body = np.concatenate([body, skinm[..., None]], -1)
    # ---- the mesh: every vertex (so the weights and shape keys index straight in), the faces of the parts kept
    me = bpy.data.meshes.new(name)
    faces = [(vs, ts, g) for vs, ts, g in F if g in KEEP]
    me.from_pydata([tuple(p) for p in P], [], [tuple(vs) for vs, _ts, _g in faces])
    uvl = me.uv_layers.new(name='UVMap')
    def uvof(v, t, g):                                                          # the eyes: the iris texture centred on where they look (+y)
        if g in ('helper-l-eye', 'helper-r-eye'):
            e = eyeL if g == 'helper-l-eye' else eyeR; d = P[v] - e; d = d / (np.linalg.norm(d) + 1e-9)
            return (0.5 + 0.5 * d[0] * 1.15, 0.5 + 0.5 * d[2] * 1.15)
        return VT[t] if t >= 0 else (0, 0)
    uv = [uvof(v, t, g) for vs, ts, g in faces for v, t in zip(vs, ts)]
    uvl.data.foreach_set('uv', np.array(uv, np.float32).ravel())
    mats = sorted(set(KEEP.values()))
    me.polygons.foreach_set('material_index', [mats.index(KEEP[g]) for _vs, _ts, g in faces])
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    # materials
    skin_im = _img(name + '_skin', body)
    sk = PB.SK[c['skin']]; skin_rgb = tuple(v / 255 for v in sk)
    def skin_setup(m, nt, b):
        t = _tex_node(nt, skin_im, b)
        # alpha says skin (1) or cloth (0): skin is smoother and lets light in, cloth is matte with weave and folds
        L_ = nt.links.new
        rough = nt.nodes.new('ShaderNodeMapRange'); rough.inputs['To Min'].default_value = 0.88; rough.inputs['To Max'].default_value = 0.56
        L_(t.outputs['Alpha'], rough.inputs['Value']); L_(rough.outputs['Result'], b.inputs['Roughness'])
        ssw = nt.nodes.new('ShaderNodeMath'); ssw.operation = 'MULTIPLY'; ssw.inputs[1].default_value = 0.22
        L_(t.outputs['Alpha'], ssw.inputs[0])
        for k_, v_ in (('Subsurface Radius', (0.8, 0.35, 0.25)), ('Subsurface Scale', 0.008)):
            try: b.inputs[k_].default_value = v_
            except KeyError: pass
        try: L_(ssw.outputs[0], b.inputs['Subsurface Weight'])
        except KeyError: pass
        try: L_(t.outputs['Alpha'], b.inputs['Specular IOR Level']) if False else None
        except KeyError: pass
        # bumps: pores on skin; on cloth a fine weave and long soft folds (noise stretched sideways)
        tc_ = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60.0, 60.0, 14.0)
        L_(tc_.outputs['Object'], mp.inputs['Vector'])
        folds = nt.nodes.new('ShaderNodeTexNoise'); folds.inputs['Scale'].default_value = 1.0; folds.inputs['Detail'].default_value = 3.0
        L_(mp.outputs['Vector'], folds.inputs['Vector'])
        weave = nt.nodes.new('ShaderNodeTexNoise'); weave.inputs['Scale'].default_value = 1400.0
        pores = nt.nodes.new('ShaderNodeTexNoise'); pores.inputs['Scale'].default_value = 900.0
        cloth = nt.nodes.new('ShaderNodeMath'); cloth.operation = 'ADD'; L_(folds.outputs['Fac'], cloth.inputs[0])
        wk = nt.nodes.new('ShaderNodeMath'); wk.operation = 'MULTIPLY'; wk.inputs[1].default_value = 0.08; L_(weave.outputs['Fac'], wk.inputs[0]); L_(wk.outputs[0], cloth.inputs[1])
        mixh = nt.nodes.new('ShaderNodeMix'); mixh.data_type = 'FLOAT'
        L_(t.outputs['Alpha'], mixh.inputs['Factor']); L_(cloth.outputs[0], mixh.inputs['A']); L_(pores.outputs['Fac'], mixh.inputs['B'])
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.18; bump.inputs['Distance'].default_value = 0.004
        L_(mixh.outputs['Result'], bump.inputs['Height']); L_(bump.outputs['Normal'], b.inputs['Normal'])
    eye_im = _img(name + '_eye', iris(c))
    def eye_setup(m, nt, b):
        _tex_node(nt, eye_im, b); b.inputs['Roughness'].default_value = 0.6        # the iris stays dark; the wet look is the coat's catchlight
        try:
            b.inputs['Specular IOR Level'].default_value = 0.0
            b.inputs['Coat Weight'].default_value = 0.5; b.inputs['Coat Roughness'].default_value = 0.02; b.inputs['Coat IOR'].default_value = 1.3
        except KeyError: pass
    def lash_setup(m, nt, b):
        b.inputs['Base Color'].default_value = (0.02, 0.015, 0.012, 1); b.inputs['Roughness'].default_value = 0.6
    def teeth_setup(m, nt, b):
        b.inputs['Base Color'].default_value = (0.78, 0.74, 0.66, 1); b.inputs['Roughness'].default_value = 0.3
    def tongue_setup(m, nt, b):
        b.inputs['Base Color'].default_value = (0.55, 0.22, 0.22, 1); b.inputs['Roughness'].default_value = 0.4
    setups = dict(skin=skin_setup, eye=eye_setup, lash=lash_setup, teeth=teeth_setup, tongue=tongue_setup)
    for k in mats: me.materials.append(_mat(name + '_' + k, setups[k]))
    # ---- the skeleton (163 bones: fingers, jaw, eyes), rolled by MakeHuman's own rotation planes
    arm = bpy.data.armatures.new(name + '_rig'); rig = bpy.data.objects.new(name + '_rig', arm); bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    for bn, bd in skel['bones'].items():
        eb = arm.edit_bones.new(bn); eb.head = Vector(jpos(bd['head'])); eb.tail = Vector(jpos(bd['tail']))
        if (eb.tail - eb.head).length < 1e-4: eb.tail = eb.head + Vector((0, 0, 0.01))
    for bn, bd in skel['bones'].items():
        eb = arm.edit_bones[bn]
        if bd['parent']: eb.parent = arm.edit_bones[bd['parent']]
        pl = skel['planes'].get(bd.get('rotation_plane') or '')
        if pl:
            a_, b_, c_ = (Vector(jpos(j)) for j in pl); nrm = (b_ - a_).cross(c_ - b_)
            if nrm.length > 1e-6: eb.align_roll(nrm.normalized())
    bpy.ops.object.mode_set(mode='OBJECT')
    for bn, lst in B['w'].items():
        vg = ob.vertex_groups.new(name=bn)
        for vi, w in lst: vg.add([vi], w, 'REPLACE')
    md = ob.modifiers.new('arm', 'ARMATURE'); md.object = rig; ob.parent = rig
    if subdiv:
        sd = ob.modifiers.new('sub', 'SUBSURF'); sd.levels = subdiv; sd.render_levels = subdiv
    # ---- expression shape keys
    race = RACE.get(c['skin'], 'caucasian')
    ob.shape_key_add(name='Basis')
    for key, unit in EXPR.items():
        try: d = tgt('expression/units/%s/%s' % (race, unit))
        except OSError: continue
        kb = ob.shape_key_add(name=key)
        co = P + PB.to_blender(Vs + d, foot) - P
        kb.data.foreach_set('co', co.astype(np.float32).ravel()); kb.value = 0.0
    # ---- the eyes: MakeHuman's eye helper has ~70 faces, too few for an iris painted by UV (it smeared into a pale
    # blur), so each eye is a fine sphere of its own, its iris mapped per vertex, riding the eye bone; the helper goes
    eye_m = me.materials[mats.index('eye')]
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f_ for f_ in bm.faces if f_.material_index == mats.index('eye')], context='FACES_ONLY'); bm.to_mesh(me); bm.free()
    for g_, e_, bn in (('helper-l-eye', eyeL, 'eye.L'), ('helper-r-eye', eyeR, 'eye.R')):
        vs_ = P[sorted({v for f in F if f[2] == g_ for v in f[0]})]; rad = float(np.percentile(np.linalg.norm(vs_ - e_, axis=1), 90))
        sm_ = bpy.data.meshes.new(name + '_' + bn); bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=rad); bm.to_mesh(sm_); bm.free()
        R_ = np.array(((1, 0, 0), (0, 0, 1), (0, -1, 0)), float)                 # poles along y: the iris at +y
        co = np.array([v.co[:] for v in sm_.vertices]) @ R_.T + e_
        sm_.vertices.foreach_set('co', co.astype(np.float32).ravel())
        uvl_ = sm_.uv_layers.new(name='UVMap'); uvs_ = []
        for p_ in sm_.polygons:
            for li in p_.loop_indices:
                d_ = co[sm_.loops[li].vertex_index] - e_; d_ = d_ / (np.linalg.norm(d_) + 1e-9)
                uvs_.append((0.5 + 0.5 * d_[0] * 1.15, 0.5 + 0.5 * d_[2] * 1.15) if d_[1] > 0 else (0.97, 0.5))
            p_.use_smooth = True
        uvl_.data.foreach_set('uv', np.array(uvs_, np.float32).ravel()); sm_.materials.append(eye_m)
        eo = bpy.data.objects.new(name + '_' + bn, sm_); bpy.context.scene.collection.objects.link(eo)
        vg_ = eo.vertex_groups.new(name=bn if bn in skel['bones'] else 'head'); vg_.add(list(range(len(sm_.vertices))), 1.0, 'REPLACE')
        mdx = eo.modifiers.new('arm', 'ARMATURE'); mdx.object = rig; eo.parent = rig
    # ---- hair: the hair helper as a shell, a little proud of the scalp, with a strand texture
    hz = hair_shell(c, name, P, VT, F, rig)
    h = Hero(); h.rig = rig; h.mesh = ob; h.hair = hz; h.P = P; h.L = L; h.c = c; h.W19 = Wt19
    for pb in rig.pose.bones: pb.rotation_mode = 'XYZ'
    return h


def iris(c, n=256):
    """The eye's texture, centred on the pupil: sclera (warm white, darker towards the edge), the iris in radial
    fibres with a dark limbal ring, the pupil."""
    rs = np.random.RandomState(abs(hash(c['name'])) % 997)
    yy, xx = (np.mgrid[0:n, 0:n] + 0.5) / n - 0.5; r = np.hypot(xx, yy) * 2; th = np.arctan2(yy, xx)
    pal = [(84, 52, 30), (60, 38, 24), (96, 70, 40), (70, 96, 120), (88, 100, 64)]; col = np.array(c.get('eyec', pal[rs.randint(len(pal))]), np.float32) / 255
    img = np.ones((n, n, 3), np.float32) * np.array((0.86, 0.82, 0.78)) * (1 - 0.25 * np.clip(r - 0.5, 0, 1))[..., None]
    fib = 0.75 + 0.5 * (np.sin(th * 60 + rs.rand() * 6) * 0.5 + 0.5) * rs.rand(n, n) ** 0.3
    ir = r < 0.46
    img[ir] = (col * fib[..., None] * (0.7 + 0.5 * (r / 0.46))[..., None])[ir]
    img[(r > 0.41) & (r < 0.47)] *= 0.45
    img[r < 0.15] = 0.02
    return np.clip(img, 0, 1)


def detail(img, c, P, N, Bt, cov, L):
    """Finer face paint over the painter's: soft brows of strokes, lip colour with a darker line, cheek warmth, pores,
    stubble speckle."""
    rs = np.random.RandomState(abs(hash(c['name'])) % 1000)
    H, W = cov.shape; x, y, z = P[..., 0], P[..., 1], P[..., 2]; ny = N[..., 1]
    head = (Bt == PB.BONES.index('head')) | ((Bt == PB.BONES.index('neck')) & (z > L['neckbase'] + 0.02))
    ex, ez = abs(L['eyeL'][0]), L['eyeL'][2]; front = ny > 0.3
    # the face from scratch (the crowd painter's boxes are too coarse this close): skin with soft shading, pores,
    # a little darker round the eyes and under the nose, warmer on the cheeks and nose, the scalp's hair under the shell
    sk = np.array(PB.SK[c['skin']], np.float32) / 255
    sm = lambda a, s_: np.clip(a / s_, 0, 1)
    base_ = sk * (0.93 + 0.05 * PB.noise(rs, H, W, max(2, TEX // 64)))[..., None] * (0.97 + 0.05 * rs.rand(H, W))[..., None]
    for sx in (-1, 1):
        d2 = ((x - sx * ex) / 0.024) ** 2 + ((z - ez) / 0.016) ** 2
        base_ *= (1 - 0.12 * np.exp(-d2 * 1.5))[..., None]
    base_ *= (1 - 0.1 * np.exp(-((x / 0.012) ** 2 + ((z - (ez - 0.05)) / 0.006) ** 2)))[..., None]
    warm = np.exp(-(((np.abs(x) - 0.04) / 0.02) ** 2 + ((z - (ez - 0.03)) / 0.018) ** 2)) + 0.6 * np.exp(-((x / 0.012) ** 2 + ((z - (ez - 0.04)) / 0.015) ** 2))
    base_ *= (1 + np.array([0.03, -0.01, -0.015], np.float32) * np.clip(warm, 0, 1)[..., None])
    base_ *= (0.88 + 0.12 * np.clip(N[..., 2] * 0.5 + 0.6, 0, 1))[..., None]
    if c.get('hair') not in ('bald', None):
        line = ez + 0.05
        ey = L['eyeL'][1]
        scalp = (z > line + 0.012 * np.clip((y - ey + 0.06) / 0.06, 0, 1)) | ((y < ey - 0.075) & (z > ez - 0.04))
        ear = np.zeros_like(scalp)
        for sx in (-1, 1):
            ear |= ((x - sx * 0.075) ** 2 + (y - (ey - 0.085)) ** 2 + (z - (ez - 0.012)) ** 2) < 0.03 ** 2
        temple = (np.abs(x) > 0.058) & (z > ez - 0.03) & (y < ey - 0.03) & ~ear
        scalp = scalp | temple
        hcol = np.array(c['hairc'], np.float32) / 255
        fade = (0.55 * sm(z - line + 0.002, 0.025) + 0.82 * temple * sm(ey - 0.03 - y, 0.012) * sm(z - ez + 0.03, 0.012))[..., None]
        fade = np.clip(fade, 0, 0.88) * (0.85 + 0.15 * rs.rand(*z.shape))[..., None]
        base_ = np.where((head & scalp)[..., None], base_ * (1 - fade) + hcol * fade, base_)
    img = np.where(head[..., None], base_, img)
    for sx in (-1, 1):                                                         # brows: arched, thicker inside, strokes
        dx = (x - sx * ex) * sx; dz = z - ez
        arch = 0.019 + 0.006 * np.exp(-((dx - 0.004) / 0.012) ** 2)
        th = 0.0045 - 0.0018 * np.clip((dx + 0.02) / 0.04, 0, 1)
        a = np.exp(-((dz - arch) / th) ** 4) * np.clip((dx + 0.022) / 0.006, 0, 1) * np.clip((0.026 - dx) / 0.008, 0, 1) * (head & front)
        a = a * (0.75 + 0.25 * PB.noise(rs, H, W, 2))                          # soft-edged, a little uneven
        hc = np.array(c['hairc'], np.float32) / 255
        img = img * (1 - 0.85 * a[..., None]) + hc * 0.85 * a[..., None]
    mz = L['mouth']
    for k, (zz, wd) in enumerate(((mz + 0.004, 0.0045), (mz - 0.005, 0.0055))):          # upper and lower lip
        lip = head & front & (np.abs(z - zz) < wd * (1 - 0.6 * np.clip(np.abs(x) / 0.026, 0, 1))) & (np.abs(x) < 0.026)
        tone = np.array((0.62, 0.34, 0.32) if not c['male'] else (0.56, 0.38, 0.34), np.float32)
        img[lip] = img[lip] * 0.6 + tone * img[lip].mean(-1, keepdims=True) * 1.25 * 0.4
    img[head & front & (np.abs(z - mz) < 0.0007) & (np.abs(x) < 0.022)] *= 0.72
    img = face_life(img, c, x, y, z, N, head, front, ex, ez, mz, L, rs)
    # the collar: a clean line round the neck (the crowd painter decides it texel by bone, which is ragged this close)
    if c.get('dressed'):                                                       # a garment goes over it: the trunk and arms are skin
        under = ~np.isin(Bt, [PB.BONES.index(b_) for b_ in ('head', 'hand.L', 'hand.R', 'thigh.L', 'thigh.R', 'shin.L', 'shin.R', 'foot.L', 'foot.R')])
        under &= z > L['waist'] - 0.12
        sk3 = sk * (0.93 + 0.05 * PB.noise(rs, H, W, max(2, TEX // 64)))[..., None] * (0.9 + 0.1 * np.clip(N[..., 2] * 0.5 + 0.6, 0, 1))[..., None]
        img = np.where(under[..., None], sk3, img)
    elif c.get('top') in ('tee', 'hoodie', 'tank', 'vest'):
        nb = L['neckbase']; tc = np.array(c['topc'], np.float32) / 255
        neckish = (Bt == PB.BONES.index('neck')) | (Bt == PB.BONES.index('chest')) | (Bt == PB.BONES.index('head'))
        cz = nb + 0.012 - 0.012 * np.clip(ny, 0, 1) + 0.01 * np.clip(-ny, 0, 1)
        k = np.clip((cz - z) / 0.004 + 0.5, 0, 1) * (neckish & (z > nb - 0.05) & (z < nb + 0.05))
        sk2 = np.array(PB.SK[c['skin']], np.float32) / 255 * 0.9
        sel = neckish & (z > nb - 0.05) & (z < nb + 0.05)
        img[sel] = (img[sel] * 0 + tc * k[sel][:, None] * 0.92 + sk2 * (1 - k[sel][:, None]))
        rib = sel & (np.abs(z - cz) < 0.006) & (k > 0.5); img[rib] *= 0.85
    if c.get('beard'):                                                         # stubble: a blue-grey shadow and fine dark speckle, fading at its edges
        reg = head & (z < mz + 0.022) & (z > L['chin'] - 0.04) & (ny > -0.4)
        lipsoff = 1 - np.exp(-((x / 0.028) ** 2 + ((z - mz) / 0.009) ** 2) ** 2)
        cheek_edge = np.clip(1 - (np.abs(x) - 0.045) / 0.025, 0, 1) * np.clip((mz + 0.022 - z) / 0.015, 0, 1) * np.clip((z - L['chin'] + 0.04) / 0.02, 0, 1)
        k = (reg * cheek_edge * lipsoff)[..., None]
        img = img * (1 - 0.14 * k) + np.array([0.22, 0.21, 0.22], np.float32) * 0.14 * k
        img *= (1 - 0.06 * k * (rs.rand(H, W) > 0.5)[..., None])
    return np.clip(img, 0, 1)


def face_life(img, c, x, y, z, N, head, front, ex, ez, mz, L, rs):
    """What makes a painted face read as skin, not plastic: blotchy tone, warmth on the nose, cheeks, ears and chin,
    darker creases (nose to mouth corners, under the eyes, the lids' folds, a forehead line with age), lips shaded
    (upper darker, lower fuller with a soft light, corners in shadow), a lash line, and a little asymmetry."""
    H_, W_ = img.shape[:2]; age = c.get('age', 30); dark = np.mean(PB.SK[c['skin']]) < 150
    asy = 0.0015 * (rs.rand() - 0.5)                                           # one side's features a hair higher
    zz = z + asy * np.sign(x)
    blot = PB.noise(rs, H_, W_, max(2, TEX // 40)) - 0.5; fine = PB.noise(rs, H_, W_, max(1, TEX // 220)) - 0.5
    img = img * (1 + (0.07 * blot + 0.035 * fine)[..., None] * head[..., None])
    g = lambda cx, cz, sx_, sz_: np.exp(-(((x - cx) / sx_) ** 2 + ((zz - cz) / sz_) ** 2))
    red = 0.9 * g(0, ez - 0.045, 0.012, 0.012) + 0.7 * (g(0.042, ez - 0.03, 0.02, 0.016) + g(-0.042, ez - 0.03, 0.02, 0.016)) + 0.4 * g(0, L['chin'] + 0.004, 0.018, 0.01)
    red += 0.8 * (np.abs(x) > 0.07) * (zz < ez + 0.01) * (zz > ez - 0.06) * (y < L['eyeL'][1] - 0.06)      # the ears
    k_red = 0.06 if dark else 0.11
    img = img * (1 + np.array([0.6, -0.35, -0.4], np.float32) * k_red * np.clip(red, 0, 1)[..., None] * head[..., None])
    crease = np.zeros_like(x)
    for sx in (-1, 1):
        # nose wing to the mouth's corner
        t = np.clip((ez - 0.04 - zz) / 0.035, 0, 1); cx = sx * (0.019 + 0.012 * t)
        crease += np.exp(-((x - cx) / 0.0028) ** 2) * (t > 0) * (t < 1) * (0.5 + 0.5 * min(1, age / 50))
        # the lid fold and the lash line
        dx = x - sx * ex; d = (dx / 0.016) ** 2
        crease += 1.2 * np.exp(-((zz - (ez + 0.0085 - 0.004 * d)) / 0.0016) ** 2) * (d < 1)
        img_lash = np.exp(-((zz - (ez + 0.0045 - 0.003 * d)) / 0.0009) ** 2) * (d < 1.1)
        crease += 2.2 * img_lash
        crease += 0.7 * np.exp(-((zz - (ez - 0.011 - 0.003 * d)) / 0.003) ** 2) * (d < 1) * (0.3 + min(1, age / 45))    # under the eye
        if age > 45: crease += 0.6 * np.exp(-((np.abs(dx) - 0.022) / 0.002) ** 2) * (np.abs(zz - ez) < 0.008)       # crow's feet
    if age > 40: crease += 0.5 * np.exp(-((zz - (ez + 0.048)) / 0.0015) ** 2) * (np.abs(x) < 0.03) + 0.4 * np.exp(-((zz - (ez + 0.058)) / 0.0015) ** 2) * (np.abs(x) < 0.025)
    img = img * (1 - 0.16 * np.clip(crease, 0, 1.6)[..., None] * (head & front)[..., None])
    # lips: the upper lip darker and the lower fuller, a soft light along the lower, the corners in shadow
    lipw = 0.024; ax_ = np.abs(x) / lipw
    bow = 0.0016 * np.exp(-((np.abs(x) - 0.005) / 0.004) ** 2)
    up = (zz > mz) & (zz < mz + 0.0065 + bow - 0.004 * ax_ ** 2) & (ax_ < 1)
    lo = (zz <= mz) & (zz > mz - 0.0085 + 0.006 * ax_ ** 2) & (ax_ < 1)
    tone = np.array((0.66, 0.36, 0.36) if not c['male'] else (0.6, 0.4, 0.37), np.float32)
    for sel_, k_ in ((up & head & front, 0.78), (lo & head & front, 0.95)):
        img[sel_] = img[sel_] * 0.45 + tone * img[sel_].mean(-1, keepdims=True) * 1.6 * 0.55 * k_
    hl = lo & head & front & (np.abs(zz - (mz - 0.0045)) < 0.0015) & (ax_ < 0.5); img[hl] *= 1.08
    corner = np.exp(-(((np.abs(x) - lipw) / 0.003) ** 2 + ((zz - mz) / 0.003) ** 2))
    img = img * (1 - 0.25 * corner[..., None] * (head & front)[..., None])
    img[head & front & (np.abs(zz - mz) < 0.0009) & (ax_ < 0.95)] *= 0.62
    # a few moles and freckles, the odd darker speck
    sp = (rs.rand(H_, W_) > 0.9993) & head & front
    img[sp] *= 0.72
    return img


def hair_shell(c, name, P, VT, F, rig):
    """Short hair as a shell over the scalp: the head's own faces above the hairline (and down the back), pushed out
    along their normals a few millimetres, with a strand material (wave bands for the comb lines, a bump)."""
    if c.get('hair') in ('bald', None): return None
    hf = [(vs, ts) for vs, ts, g in F if g == 'body']
    eye = P[sorted({v for vs, ts, g in F if g == 'helper-l-eye' for v in vs})].mean(0)
    top = eye[2] + (0.05 if c['hair'] != 'long' else 0.045)
    def on(v):
        p = P[v]
        if p[2] < eye[2] - 0.02: return False
        back = p[1] < eye[1] - 0.075 and p[2] > eye[2] - (0.07 if c['hair'] in ('long', 'pony', 'bun') else 0.04)
        side = abs(p[0]) > 0.072 and p[2] > eye[2] + 0.025 and p[1] < eye[1] - 0.02
        for sx in (-1, 1):                                                     # not over the ears
            if np.linalg.norm(p - (eye + np.array([sx * 0.045 - eye[0] + sx * 0.03, -0.085, -0.012]))) < 0.034: return False
        return p[2] > top + 0.012 * max(0.0, (p[1] - eye[1] + 0.06) / 0.06) or back or side
    keep = [(vs, ts) for vs, ts in hf if all(on(v) for v in vs) and np.linalg.norm(P[vs[0]] - eye) < 0.2]
    if not keep: return None
    idx = sorted({v for vs, _ in keep for v in vs}); loc = {v: k for k, v in enumerate(idx)}
    Nv = np.zeros((len(idx), 3))
    for vs, _ in keep:
        a_, b_, c_ = P[vs[0]], P[vs[1]], P[vs[2]]; n = np.cross(b_ - a_, c_ - a_)
        for v in vs: Nv[loc[v]] += n
    Nv /= np.linalg.norm(Nv, axis=1, keepdims=True) + 1e-9
    thick = {'short': 0.006, 'fade': 0.003, 'long': 0.012, 'pony': 0.009, 'bun': 0.009, 'cap': 0.004, 'peak': 0.004, 'beanie': 0.004}.get(c['hair'], 0.007)
    fr = np.clip((P[idx][:, 2] - top) / 0.02, 0.0, 1.0)                         # thin at the front hairline, full on top and at the back
    fr = np.where(P[idx][:, 1] < eye[1] - 0.075, np.maximum(fr, np.clip((P[idx][:, 2] - (eye[2] - 0.04)) / 0.02, 0, 1)), fr)
    Q = P[idx] + Nv * thick * (0.15 + 0.85 * fr)[:, None]
    me = bpy.data.meshes.new(name + '_hair'); me.from_pydata([tuple(q) for q in Q], [], [tuple(loc[v] for v in vs) for vs, _ in keep])
    for p in me.polygons: p.use_smooth = True
    # how solid the hair is at each vertex: thin to nothing over the front hairline, so it melts into the painted scalp
    edge = set()
    from collections import Counter
    ec = Counter(tuple(sorted((a_, b_))) for vs, _ in keep for a_, b_ in zip(vs, vs[1:] + vs[:1]))
    for (a_, b_), n_ in ec.items():
        if n_ == 1: edge.update((a_, b_))
    ed = np.array([P[v] for v in edge]) if edge else np.zeros((1, 3))
    dist = np.array([np.min(np.linalg.norm(ed - P[v], axis=1)) for v in idx])
    solid = np.clip(dist / 0.012, 0, 1) ** 0.7
    ca = me.color_attributes.new('solid', 'FLOAT_COLOR', 'POINT')
    ca.data.foreach_set('color', np.repeat(solid[:, None], 4, 1).astype(np.float32).ravel())
    ob = bpy.data.objects.new(name + '_hair', me); bpy.context.scene.collection.objects.link(ob)
    hc = tuple((v / 255) ** 2.2 for v in c['hairc'])
    def setup(m, nt, b):
        b.inputs['Roughness'].default_value = 0.65
        try: b.inputs['Specular IOR Level'].default_value = 0.15
        except KeyError: pass
        w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'BANDS'; w.bands_direction = 'Z'; w.inputs['Scale'].default_value = 220.0; w.inputs['Distortion'].default_value = 9.0
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.25
        nt.links.new(w.outputs['Fac'], bump.inputs['Height']); nt.links.new(bump.outputs['Normal'], b.inputs['Normal'])
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        mix.inputs[6].default_value = (*hc, 1); mix.inputs[7].default_value = (*(min(1, v * 2.2 + 0.01) for v in hc), 1)
        nt.links.new(w.outputs['Fac'], mix.inputs['Factor']); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
        at = nt.nodes.new('ShaderNodeVertexColor'); at.layer_name = 'solid'
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 600.0
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; nt.links.new(at.outputs['Color'], mul.inputs[0])
        nt.links.new(nz.outputs['Fac'], mul.inputs[1])
        cmp_ = nt.nodes.new('ShaderNodeMath'); cmp_.operation = 'GREATER_THAN'; cmp_.inputs[1].default_value = 0.22
        nt.links.new(mul.outputs[0], cmp_.inputs[0])
        nt.links.new(cmp_.outputs[0], b.inputs['Alpha'])                       # broken, strand-like edge at the hairline
    me.materials.append(_mat(name + '_hairm', setup))
    vg = ob.vertex_groups.new(name='head'); vg.add(list(range(len(idx))), 1.0, 'REPLACE')
    md = ob.modifiers.new('arm', 'ARMATURE'); md.object = rig; ob.parent = rig
    sd = ob.modifiers.new('sub', 'SUBSURF'); sd.levels = 1; sd.render_levels = 1
    hair_cards(c, name, Q, Nv, [tuple(loc[v] for v in vs) for vs, _ in keep], solid, eye, rig)
    return ob


def strand_tex(n=128, seed=1):
    """Strands for a hair card: thin lighter and darker lines along v, tapering at the tip (alpha)."""
    rs = np.random.RandomState(seed); a = np.zeros((n, n, 4), np.float32)
    for k in range(70):
        x = rs.randint(0, n); w = [1, 1, 2][rs.randint(3)]; top = rs.randint(0, n // 3); sh = rs.uniform(0.75, 1.25)
        a[top:, x:x + w, :3] = sh; a[top:, x:x + w, 3] = (np.linspace(0.2, 1.0, n - top)[:, None] ** 0.6)
    a[..., 3] *= np.clip(np.linspace(0, 1, n)[:, None] * 4, 0, 1)
    a[..., :3] = np.clip(a[..., :3], 0, 1)
    return a


def hair_cards(c, name, Q, Nv, faces, solid, eye, rig, density=1.0):
    """Hair with volume: cards lying along the scalp, combed back and down, each a little lifted, with a strand
    texture and alpha, over the shell."""
    rs = np.random.RandomState(abs(hash(name)) % 1000)
    L = {'short': 0.024, 'fade': 0.016, 'long': 0.09, 'pony': 0.06, 'bun': 0.05}.get(c.get('hair'), 0.03)
    tri = []
    for f in faces:
        for k in range(1, len(f) - 1): tri.append((f[0], f[k], f[k + 1]))
    tri = np.array(tri); A = np.linalg.norm(np.cross(Q[tri[:, 1]] - Q[tri[:, 0]], Q[tri[:, 2]] - Q[tri[:, 0]]), axis=1) / 2
    n = int(min(2600, A.sum() / 0.000018) * density)
    pick = rs.choice(len(tri), n, p=A / A.sum())
    V, Fc, UV = [], [], []
    for t in pick:
        w = rs.dirichlet((1, 1, 1)); i0, i1, i2 = tri[t]
        p = w[0] * Q[i0] + w[1] * Q[i1] + w[2] * Q[i2]; nn = w[0] * Nv[i0] + w[1] * Nv[i1] + w[2] * Nv[i2]; nn /= np.linalg.norm(nn) + 1e-9
        sol = w[0] * solid[i0] + w[1] * solid[i1] + w[2] * solid[i2]
        if sol < 0.08: continue
        comb = np.array([0.25 * np.sign(p[0] + 1e-6), -1.0, -0.6]) + rs.normal(0, 0.12, 3)
        d = comb - nn * comb.dot(nn); d /= np.linalg.norm(d) + 1e-9
        side = np.cross(nn, d); wd = rs.uniform(0.008, 0.014); ln = L * rs.uniform(0.6, 1.2) * (0.5 + 0.5 * sol)
        q0 = p - side * wd / 2 + nn * 0.0008; q1 = p + side * wd / 2 + nn * 0.0008
        q2 = p + side * wd / 2 + d * ln + nn * 0.004; q3 = p - side * wd / 2 + d * ln + nn * 0.004
        b = len(V); V += [tuple(q0), tuple(q1), tuple(q2), tuple(q3)]; Fc.append((b, b + 1, b + 2, b + 3))
        u0 = rs.uniform(0, 0.75); UV += [(u0, 0), (u0 + 0.25, 0), (u0 + 0.25, 1), (u0, 1)]
    me = bpy.data.meshes.new(name + '_cards'); me.from_pydata(V, [], Fc)
    uvl = me.uv_layers.new(); uvl.data.foreach_set('uv', np.array(UV, np.float32).ravel())
    ob = bpy.data.objects.new(name + '_cards', me); bpy.context.scene.collection.objects.link(ob)
    hc = tuple((v / 255) ** 2.2 for v in c['hairc'])
    im = _img(name + '_strands', strand_tex())
    def setup(m, nt, b):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0
        mix.inputs[6].default_value = (*(min(1, v * 1.8 + 0.006) for v in hc), 1)
        nt.links.new(t.outputs['Color'], mix.inputs[7]); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
        nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
        b.inputs['Roughness'].default_value = 0.42
        try: b.inputs['Specular IOR Level'].default_value = 0.3
        except KeyError: pass
    me.materials.append(_mat(name + '_cardm', setup))
    vg = ob.vertex_groups.new(name='head'); vg.add(list(range(len(V))), 1.0, 'REPLACE')
    md = ob.modifiers.new('arm', 'ARMATURE'); md.object = rig; ob.parent = rig
    return ob


def ik(h, bone, target, pole=None, chain=2):
    """An IK constraint on a bone (e.g. lowerarm02.R) reaching for an empty at target (and a pole)."""
    pb = h.rig.pose.bones[bone]
    e = bpy.data.objects.new(bone + '_ik', None); bpy.context.scene.collection.objects.link(e); e.location = target
    c = pb.constraints.new('IK'); c.target = e; c.chain_count = chain
    if pole is not None:
        p = bpy.data.objects.new(bone + '_pole', None); bpy.context.scene.collection.objects.link(p); p.location = pole
        c.pole_target = p; c.pole_angle = 0.0
    return e


def curl(h, side, amount=1.0, thumb=0.5, spread=0.0):
    """Close the fingers (all three knuckles) round a cup or a slice; the thumb less."""
    for f in range(1, 6):
        for j in range(1, 4):
            bn = 'finger%d-%d.%s' % (f, j, side)
            if bn in h.rig.pose.bones:
                a = (thumb if f == 1 else amount) * (0.55 if j == 1 else 0.8)
                h.rig.pose.bones[bn].rotation_euler = (a, 0.0, spread * (f - 3) * 0.1)


def turn(h, bone, axis, deg):
    """Rotate a bone (and so its children) about a WORLD axis through its head: posing by directions anyone can
    read ("swing the upper arm down about the forward axis"), whatever the bone's own roll."""
    from mathutils import Matrix
    bpy.context.view_layer.update()
    pb = h.rig.pose.bones[bone]; M_ = pb.matrix.copy(); piv = M_.translation.copy()
    R = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(deg), 4, Vector(axis).normalized()) @ Matrix.Translation(-piv)
    pb.matrix = R @ M_
    bpy.context.view_layer.update()


# ------------------------------------------------------------------------------------------------ clothes as cloth
def _vnormals(P, faces):
    N = np.zeros_like(P)
    for vs in faces:
        a, b, c = P[vs[0]], P[vs[1]], P[vs[2]]; n = np.cross(b - a, c - a)
        for v in vs: N[v] += n
    return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)


def _smooth(P, faces, sel, it=4, k=0.5):
    """Laplacian smoothing of the selected vertices (the cloth doesn't follow every muscle)."""
    nb = {}
    for vs in faces:
        for a, b in zip(vs, vs[1:] + vs[:1]):
            nb.setdefault(a, set()).add(b); nb.setdefault(b, set()).add(a)
    Q = P.copy(); sel = list(sel)
    for _ in range(it):
        R = Q.copy()
        for v in sel:
            if v in nb: R[v] = Q[v] * (1 - k) + k * Q[list(nb[v])].mean(0)
        Q = R
    return Q


def cloth_mat(name, rgb, rough=0.86, fold=0.25, pattern=None, sag=0.0, sag_scale=1.0, rib=False):
    col = tuple((v / 255) ** 2.2 for v in rgb)
    def setup(m, nt, b):
        L_ = nt.links.new
        b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
        try: b.inputs['Sheen Weight'].default_value = 0.08; b.inputs['Specular IOR Level'].default_value = 0.25
        except KeyError: pass
        tc_ = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (9.0, 9.0, 3.0)
        L_(tc_.outputs['Object'], mp.inputs['Vector'])
        folds = nt.nodes.new('ShaderNodeTexNoise'); folds.inputs['Scale'].default_value = 2.2; folds.inputs['Detail'].default_value = 2.0; folds.inputs['Distortion'].default_value = 0.6
        L_(mp.outputs['Vector'], folds.inputs['Vector'])
        weave = nt.nodes.new('ShaderNodeTexWave'); weave.inputs['Scale'].default_value = 900.0
        add = nt.nodes.new('ShaderNodeMath'); add.operation = 'MULTIPLY_ADD'; add.inputs[1].default_value = 0.04
        L_(weave.outputs['Fac'], add.inputs[0]); L_(folds.outputs['Fac'], add.inputs[2])
        # folds: soft horizontal sag bands (gravity), wobbling and broken by a noise, deeper where the noise says so
        fw = nt.nodes.new('ShaderNodeTexWave'); fw.wave_type = 'BANDS'; fw.bands_direction = 'Z'; fw.wave_profile = 'SIN'
        fw.inputs['Scale'].default_value = 7.0 * sag_scale; fw.inputs['Distortion'].default_value = 9.0; fw.inputs['Detail'].default_value = 1.5; fw.inputs['Detail Scale'].default_value = 1.2
        L_(tc_.outputs['Object'], fw.inputs['Vector'])
        msk = nt.nodes.new('ShaderNodeTexNoise'); msk.inputs['Scale'].default_value = 4.0; L_(tc_.outputs['Object'], msk.inputs['Vector'])
        mr2 = nt.nodes.new('ShaderNodeMapRange'); mr2.inputs['From Min'].default_value = 0.42; mr2.inputs['From Max'].default_value = 0.62; L_(msk.outputs['Fac'], mr2.inputs['Value'])
        sagm = nt.nodes.new('ShaderNodeMath'); sagm.operation = 'MULTIPLY'; L_(fw.outputs['Fac'], sagm.inputs[0]); L_(mr2.outputs['Result'], sagm.inputs[1])
        sagk = nt.nodes.new('ShaderNodeMath'); sagk.operation = 'MULTIPLY_ADD'; sagk.inputs[1].default_value = sag * 1.4; L_(sagm.outputs[0], sagk.inputs[0]); L_(add.outputs[0], sagk.inputs[2])
        bump = nt.nodes.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = fold; bump.inputs['Distance'].default_value = 0.02
        L_(sagk.outputs[0], bump.inputs['Height']); L_(bump.outputs['Normal'], b.inputs['Normal'])
        # the folds darken a little in their valleys (a cheap occlusion)
        cr = nt.nodes.new('ShaderNodeMapRange'); cr.inputs['From Min'].default_value = 0.3; cr.inputs['From Max'].default_value = 0.7
        cr.inputs['To Min'].default_value = 0.8; cr.inputs['To Max'].default_value = 1.06; cr.inputs['From Min'].default_value = 0.2; cr.inputs['From Max'].default_value = 1.0 + 0.8 * sag
        L_(sagk.outputs[0], cr.inputs['Value'])
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0
        mul.inputs[6].default_value = (*col, 1)
        if pattern == 'check':
            ck = nt.nodes.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value = 60.0
            ck.inputs['Color1'].default_value = (*col, 1); ck.inputs['Color2'].default_value = (*(v * 0.55 for v in col), 1)
            L_(tc_.outputs['Object'], ck.inputs['Vector']); L_(ck.outputs['Color'], mul.inputs[6])
        if rib:
            rw = nt.nodes.new('ShaderNodeTexWave'); rw.wave_type = 'BANDS'; rw.bands_direction = 'X'; rw.inputs['Scale'].default_value = 260.0
            rgeo = nt.nodes.new('ShaderNodeNewGeometry'); L_(rgeo.outputs['Position'], rw.inputs['Vector'])
            rb_ = nt.nodes.new('ShaderNodeBump'); rb_.inputs['Strength'].default_value = 0.6; rb_.inputs['Distance'].default_value = 0.004
            L_(rw.outputs['Fac'], rb_.inputs['Height']); L_(rb_.outputs['Normal'], b.inputs['Normal'])
        cc = nt.nodes.new('ShaderNodeCombineColor'); [L_(cr.outputs['Result'], cc.inputs[j]) for j in range(3)]
        L_(cc.outputs[0], mul.inputs[7]); L_(mul.outputs[2], b.inputs['Base Color'])
    return _mat(name, setup)


def garment(h, kind='shirt', rgb=(150, 170, 200), sleeve='short', tuck=False, pattern=None):
    """A top as cloth over the body: the body's own surface where the top covers it, smoothed (no muscles through the
    shirt) and pushed out a few millimetres, weighted to the same bones; the body under it hidden. kind: shirt (collar,
    placket, buttons, a chest pocket), tee (a ribbed crew neck), hoodie (thick, a hood lying on the back, a front
    pocket, drawstrings)."""
    c = h.c; B = base(); _V0, VT, F = B['obj']; P = h.P; L = h.L; Wt = h.W19
    bones = PB.BONES; arg = Wt.argmax(1)
    trunk = np.isin(arg, [bones.index(b) for b in ('hips', 'spine', 'chest', 'shoulder.L', 'shoulder.R', 'neck')])
    arm_ = np.isin(arg, [bones.index(b) for b in ('upperarm.L', 'upperarm.R', 'forearm.L', 'forearm.R')])
    hem = L['waist'] - (0.02 if tuck else 0.1)
    sh = {s: h.rig.data.bones['upperarm01.%s' % s].head_local for s in 'LR'}
    wr = {s: h.rig.data.bones['wrist.%s' % s].head_local for s in 'LR'}
    sl = {'short': 0.2, 'long': None, 'none': 0.0}[sleeve]
    def covered(v):
        p = P[v]
        if trunk[v]: return p[2] > hem and p[2] < L['neckbase'] + (0.035 if kind == 'hoodie' else 0.012)
        if arm_[v]:
            s = 'L' if p[0] < 0 else 'R'; d = np.linalg.norm(p - sh[s])
            return (d < sl) if sl is not None else (np.linalg.norm(p - wr[s]) > 0.03)
        if arg[v] in (bones.index('thigh.L'), bones.index('thigh.R')): return p[2] > hem
        return False
    cov = np.array([covered(v) for v in range(len(P))])
    faces = [vs for vs, ts, g in F if g == 'body' and all(cov[v] for v in vs)]
    sel = sorted({v for vs in faces for v in vs})
    N = _vnormals(P, faces)
    Q = _smooth(P, faces, sel, it=6, k=0.5)
    thick = {'shirt': 0.007, 'tee': 0.005, 'hoodie': 0.016}[kind]
    belly = np.clip((L['chest'] - P[:, 2]) / 0.3, 0, 1) * 0.006                # it hangs a little looser below the chest
    armv = np.array([arm_[v] for v in range(len(P))])
    Q = Q + N * (thick + belly + armv * (0.008 if kind == 'shirt' else 0.004))[:, None]
    loc = {v: k for k, v in enumerate(sel)}
    me = bpy.data.meshes.new(c['name'] + '_' + kind)
    me.from_pydata([tuple(Q[v]) for v in sel], [], [tuple(loc[v] for v in vs) for vs in faces])
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(c['name'] + '_' + kind, me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(cloth_mat(c['name'] + '_cloth', rgb, fold=0.55 if kind != 'tee' else 0.4, pattern=pattern,
                                  sag={'hoodie': 0.9, 'shirt': 0.45, 'tee': 0.35}[kind], sag_scale={'hoodie': 1.0, 'shirt': 1.4, 'tee': 1.6}[kind]))
    # weights: the body's own, vertex for vertex
    wmap = {}
    for bn, lst in B['w'].items():
        for vi, w in lst:
            if vi in loc: wmap.setdefault(bn, []).append((loc[vi], w))
    for bn, lst in wmap.items():
        vg = ob.vertex_groups.new(name=bn)
        for i, w in lst: vg.add([i], w, 'REPLACE')
    md = ob.modifiers.new('arm', 'ARMATURE'); md.object = h.rig; ob.parent = h.rig
    sd = ob.modifiers.new('sub', 'SUBSURF'); sd.levels = 1; sd.render_levels = 1
    so = ob.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.003; so.offset = -1
    # hide the body where the cloth covers it (no skin poking through when it bends)
    hide_body(h, set(tuple(vs) for vs in faces if max(P[v][2] for v in vs) < L['neckbase'] - 0.045))
    # the details, as geometry (a little proud of the cloth), weighted to the chest
    det = MBuild(); nb = L['neckbase']; front_y = max(Q[v][1] for v in sel if abs(Q[v][0]) < 0.02 and abs(Q[v][2] - (nb - 0.1)) < 0.03) if sel else 0.1
    ring = [Q[v] for v in sel if abs(Q[v][2] - nb) < 0.012]
    if ring:
        ring = np.array(ring); cx, cy = ring[:, 0].mean(), ring[:, 1].mean(); rad = np.mean(np.hypot(ring[:, 0] - cx, ring[:, 1] - cy))
    else: cx, cy, rad = 0.0, 0.0, 0.06
    if kind == 'shirt':
        # the collar: a stand round the neck, then two leaves folded over it, each widening to a point that lies on the
        # chest either side of the top button; the leaves roll a little (their middle stands proud)
        pt = lambda a, r, z: (cx + r * math.sin(a), cy + r * math.cos(a), z)
        r0 = rad + 0.004; top = nb + 0.022
        det.grid([[pt(math.radians(22 + 316 * k / 30), r0, nb - 0.004), pt(math.radians(22 + 316 * k / 30), r0 + 0.002, top)] for k in range(31)])
        for sx in (1, -1):
            n_ = 14; rows = []
            for k in range(n_ + 1):
                u = k / n_; a = sx * math.radians(180 - 158 * u)                      # from the back of the neck to the front
                fr = u ** 2.2
                w = 0.014 + 0.013 * fr; drop = 0.009 + 0.026 * fr
                inner = pt(a, r0 + 0.004, top + 0.002); mid = pt(a, r0 + 0.004 + 0.55 * w, top - 0.45 * drop + 0.004)
                outer = pt(a, r0 + 0.004 + w, top - drop)
                rows.append((inner, mid, outer))
            det.grid([list(r_) for r_ in (rows if sx > 0 else rows)])
            i_, m_, o_ = rows[-1]                                                     # the point, down onto the chest
            tip = (sx * 0.03, front_y + 0.004, nb - 0.052)
            det.tri(m_, o_, tip); det.tri(i_, m_, tip)
        # the placket, one strip down the front following the cloth, and its buttons
        zs = np.arange(nb - 0.05, hem + 0.01, -0.02)
        ys = [max([Q[v][1] for v in sel if abs(Q[v][0]) < 0.015 and abs(Q[v][2] - z) < 0.012] or [front_y]) + 0.0018 for z in zs]
        det.strip([((-0.015, ys[k], zs[k]), (0.015, ys[k], zs[k])) for k in range(len(zs))])
        for k in range(0, len(zs), 4): det.disc((0.0, ys[k] + 0.0015, zs[k] - 0.01), 0.0048, 'button')
        # a chest pocket on the left, with its top hem
        pz = L['chest'] - 0.035; px = -0.072
        yy = max([Q[v][1] for v in sel if abs(Q[v][0] - px) < 0.03 and abs(Q[v][2] - pz) < 0.03] or [front_y]) + 0.002
        det.quad((px - 0.045, yy, pz - 0.055), (px + 0.045, yy, pz - 0.055), (px + 0.045, yy, pz + 0.045), (px - 0.045, yy, pz + 0.045), 'pocket')
        det.quad((px - 0.045, yy + 0.0012, pz + 0.035), (px + 0.045, yy + 0.0012, pz + 0.035), (px + 0.045, yy + 0.0012, pz + 0.045), (px - 0.045, yy + 0.0012, pz + 0.045), 'rib')
    elif kind == 'tee':
        for k in range(32):                                                    # the ribbed crew neck
            a0 = 2 * math.pi * k / 32; a1 = 2 * math.pi * (k + 1) / 32; r0 = rad + 0.005
            pt = lambda a, r, z: (cx + r * math.sin(a), cy + r * math.cos(a), z)
            det.quad(pt(a0, r0, nb - 0.006), pt(a1, r0, nb - 0.006), pt(a1, r0 + 0.003, nb + 0.012), pt(a0, r0 + 0.003, nb + 0.012), 'rib')
    elif kind == 'hoodie':
        # the hood, down: a thick rolled edge round the neck (front ends meeting low at the chest), the hood's bulk
        # lying folded on the upper back
        pt = lambda a, r, z: np.array((cx + r * math.sin(a), cy + r * math.cos(a), z))
        roll = []
        for k in range(25):
            a = math.radians(-150 + 300 * k / 24); fr = abs(math.cos(a / 2)) ** 3           # 1 at the front, 0 at the back
            roll.append(pt(a, rad + 0.028 - 0.012 * fr, nb + 0.012 - 0.035 * fr))
        det.tube(roll, 0.017, '')
        for k in range(12):
            a0 = math.radians(120 + 120 * k / 12); a1 = math.radians(120 + 120 * (k + 1) / 12)
            for j in range(4):
                r0_, r1_ = rad + 0.04 + 0.012 * j, rad + 0.04 + 0.012 * (j + 1)
                det.quad(pt(a0, r0_, nb + 0.01 - 0.045 * j), pt(a1, r0_, nb + 0.01 - 0.045 * j), pt(a1, r1_, nb + 0.01 - 0.045 * (j + 1)), pt(a0, r1_, nb + 0.01 - 0.045 * (j + 1)))
        pz = L['waist'] + 0.02
        yy = max([Q[v][1] for v in sel if abs(Q[v][0]) < 0.03 and abs(Q[v][2] - pz) < 0.03] or [front_y]) + 0.003
        det.quad((-0.1, yy, pz - 0.06), (0.1, yy, pz - 0.06), (0.08, yy, pz + 0.07), (-0.08, yy, pz + 0.07), 'pocket')
        for sx in (-1, 1):                                                     # drawstrings: round cords hanging from the hood's eyelets, metal tips
            a_ = np.array((sx * 0.032, front_y + 0.012, nb - 0.004)); b_ = np.array((sx * (0.038 + 0.006 * sx * 0), front_y + 0.022, nb - 0.2 - 0.02 * (sx > 0)))
            det.tube([a_ + (b_ - a_) * u + np.array((0.004 * math.sin(u * 3 + sx), 0.006 * math.sin(u * math.pi), 0)) for u in np.linspace(0, 1, 9)], 0.0026, 'cord')
            det.tube([b_ + np.array((0, 0.0, 0.003)), b_ - np.array((0, 0, 0.022))], 0.0032, 'tip')
            det.disc((sx * 0.032, front_y + 0.009, nb - 0.004), 0.0045, 'tip')
    # the openings: a turned-up band on short sleeves; on long sleeves a ribbed cuff gathered at the wrist; a ribbed hem
    from collections import Counter
    ec = Counter(tuple(sorted((a_, b_))) for vs in faces for a_, b_ in zip(vs, vs[1:] + vs[:1]))
    for (a_, b_), n_ in ec.items():
        if n_ != 1: continue
        if arm_[a_] and arm_[b_]:
            s_ = 'L' if P[a_][0] < 0 else 'R'; up = np.array(sh[s_]) - (Q[a_] + Q[b_]) / 2; up /= np.linalg.norm(up) + 1e-9
            if sleeve == 'short':
                na, nb_ = N[a_] * 0.004, N[b_] * 0.004
                det.quad(Q[a_] + na, Q[b_] + nb_, Q[b_] + nb_ + up * 0.02, Q[a_] + na + up * 0.02, 'pocket')
            elif sleeve == 'long':
                # the cuff: from just inside the sleeve's end, drawn in towards the wrist bone
                w_ = np.array(wr[s_]); pa, pb_ = Q[a_] + N[a_] * 0.003, Q[b_] + N[b_] * 0.003
                ia = w_ + (pa - w_) * 0.55 - up * 0.04; ib = w_ + (pb_ - w_) * 0.55 - up * 0.04
                det.quad(pa + up * 0.01, pb_ + up * 0.01, ib, ia, 'rib')
        elif trunk[a_] and trunk[b_] and P[a_][2] < hem + 0.05 and P[b_][2] < hem + 0.05:
            na, nb_ = N[a_] * 0.004, N[b_] * 0.004
            det.quad(Q[a_] + na - (0, 0, 0.004), Q[b_] + nb_ - (0, 0, 0.004), Q[b_] + nb_ * 0.6 + (0, 0, 0.055), Q[a_] + na * 0.6 + (0, 0, 0.055), 'rib')
    # seams: where the sleeve meets the body (a thin raised line), and down each side
    if kind in () :
        for (a_, b_), n_ in ec.items():
            if n_ != 2: continue
            if (trunk[a_] and arm_[b_]) or (arm_[a_] and trunk[b_]):
                na, nb_ = N[a_] * 0.0035, N[b_] * 0.0035; t_ = np.cross(Q[b_] - Q[a_], N[a_]); t_ = t_ / (np.linalg.norm(t_) + 1e-9) * 0.0016
                det.quad(Q[a_] + na - t_, Q[b_] + nb_ - t_, Q[b_] + nb_ + t_, Q[a_] + na + t_, 'seam')
    if det.v:
        dob = det.obj(c['name'] + '_detail', {'': cloth_mat(c['name'] + '_det', rgb, fold=0.15, pattern=pattern),
                                               'pocket': cloth_mat(c['name'] + '_pk', tuple(int(v * 0.93) for v in rgb), fold=0.2, pattern=pattern),
                                               'rib': cloth_mat(c['name'] + '_rib', tuple(int(v * 0.9) for v in rgb), fold=0.1, rib=True),
                                               'button': _mat(c['name'] + '_btn', lambda m, nt, b: (b.inputs['Base Color'].__setattr__('default_value', (0.85, 0.83, 0.78, 1)), b.inputs['Roughness'].__setattr__('default_value', 0.25))),
                                               'cord': _mat(c['name'] + '_cord', lambda m, nt, b: b.inputs['Base Color'].__setattr__('default_value', (0.8, 0.8, 0.77, 1))),
                                               'tip': _mat(c['name'] + '_tip', lambda m, nt, b: (b.inputs['Base Color'].__setattr__('default_value', (0.7, 0.68, 0.62, 1)), b.inputs['Metallic'].__setattr__('default_value', 0.9), b.inputs['Roughness'].__setattr__('default_value', 0.35))),
                                               'seam': cloth_mat(c['name'] + '_seam', tuple(int(v * 0.8) for v in rgb), fold=0.1)})
        # each trim vertex takes the weights of the nearest cloth vertex (cuffs follow the arms, the collar the neck)
        from mathutils import kdtree
        kd = kdtree.KDTree(len(sel))
        for i, v in enumerate(sel): kd.insert(Q[v], i)
        kd.balance()
        near = [sel[kd.find(p_)[1]] for p_ in det.v]
        vw = {}
        for bn, lst in B['w'].items():
            for vi, w in lst: vw.setdefault(vi, []).append((bn, w))
        groups = {}
        for i, v in enumerate(near):
            for bn, w in vw.get(v, []):
                if bn not in groups: groups[bn] = dob.vertex_groups.new(name=bn)
                groups[bn].add([i], w, 'REPLACE')
        md = dob.modifiers.new('arm', 'ARMATURE'); md.object = h.rig; dob.parent = h.rig
        so = dob.modifiers.new('sol', 'SOLIDIFY'); so.thickness = 0.002
    return ob


def hide_body(h, faces):
    me = h.mesh.data
    fs = {tuple(sorted(f)) for f in faces}
    hid = [i for i, p in enumerate(me.polygons) if tuple(sorted(p.vertices)) in fs]
    if not hid: return
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in hid], context='FACES_ONLY'); bm.to_mesh(me); bm.free()


class MBuild:
    """A few faces of trim (collars, plackets, pockets, buttons, cords), each with a material slot by name."""

    def __init__(self): self.v, self.f, self.m = [], [], []

    def quad(self, a, b, c, d, slot=''):
        k = len(self.v); self.v += [tuple(a), tuple(b), tuple(c), tuple(d)]; self.f.append((k, k + 1, k + 2, k + 3)); self.m.append(slot)

    def strip(self, pairs, slot=''):
        """A ribbon through pairs of points, sharing its vertices (smooth, no seams between its quads)."""
        k0 = len(self.v)
        for a, b in pairs: self.v += [tuple(a), tuple(b)]
        for k in range(len(pairs) - 1):
            i = k0 + 2 * k; self.f.append((i, i + 1, i + 3, i + 2)); self.m.append(slot)

    def grid(self, rows, slot=''):
        """A sheet through rows of points (each row the same length), its vertices shared so it shades smooth."""
        k0 = len(self.v); m = len(rows[0])
        for r in rows: self.v += [tuple(p) for p in r]
        for i in range(len(rows) - 1):
            for j in range(m - 1):
                a = k0 + i * m + j; self.f.append((a, a + m, a + m + 1, a + 1)); self.m.append(slot)

    def tri(self, a, b, c, slot=''):
        k = len(self.v); self.v += [tuple(a), tuple(b), tuple(c)]; self.f.append((k, k + 1, k + 2)); self.m.append(slot)

    def disc(self, c, r, slot='', n=10):
        k = len(self.v); self.v.append(tuple(c))
        for i in range(n): self.v.append((c[0] + r * math.cos(2 * math.pi * i / n), c[1] + 0.001, c[2] + r * math.sin(2 * math.pi * i / n)))
        for i in range(n): self.f.append((k, k + 1 + i, k + 1 + (i + 1) % n)); self.m.append(slot)

    def cord(self, a, b, r=0.003, slot='cord'):
        a, b = np.array(a), np.array(b)
        for t0 in np.linspace(0, 1, 5)[:-1]:
            p0 = a + (b - a) * t0; p1 = a + (b - a) * (t0 + 0.25)
            self.quad(p0 + (-r, 0, 0), p0 + (r, 0, 0), p1 + (r, 0, 0), p1 + (-r, 0, 0), slot)

    def tube(self, pts, r=0.003, slot='cord', n=6):
        pts = [np.array(p_, float) for p_ in pts]; k0 = len(self.v)
        for i, p_ in enumerate(pts):
            d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]; d /= np.linalg.norm(d) + 1e-9
            u = np.cross(d, (1, 0, 0) if abs(d[0]) < 0.9 else (0, 1, 0)); u /= np.linalg.norm(u); w = np.cross(d, u)
            for j in range(n):
                a = 2 * math.pi * j / n; self.v.append(tuple(p_ + r * (math.cos(a) * u + math.sin(a) * w)))
        for i in range(len(pts) - 1):
            for j in range(n):
                a = k0 + i * n + j; b = k0 + i * n + (j + 1) % n; self.f.append((a, b, b + n, a + n)); self.m.append(slot)
        self.f.append(tuple(k0 + (len(pts) - 1) * n + j for j in range(n))); self.m.append(slot)

    def obj(self, name, mats):
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f)
        slots = sorted(set(self.m)); [me.materials.append(mats[s]) for s in slots]
        me.polygons.foreach_set('material_index', [slots.index(s) for s in self.m])
        for p in me.polygons: p.use_smooth = True
        ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob
