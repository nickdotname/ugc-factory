"""Acting for the postcard people (studio/planet/hero.py): hands that hold things, arms that reach, recorded motion,
breathing, blinks and glances, all per frame (2026-12-17, pass 10).

Hands. Each hand gets a frame from its own rest bones: Y along the fingers, Z out of the palm (found by curling the
middle finger and seeing where its tip goes, so it is right whatever MakeHuman's bone rolls are), T towards the thumb
side. A prop is placed in that frame (`GRIPS`: where the object sits against the palm and how the fingers close round
it), so the hand and the object can never drift apart: `Hand.set(palm, fingers, palm_dir)` moves an empty; an IK
chain (upper arm to forearm, with an elbow pole) puts the wrist where that palm needs it, a Copy Rotation turns the
wrist, and the prop is the empty's child.

Recorded motion (CMU clips baked by studio/planet/mocap.py into peds/anim) plays on these bodies the same way it plays
on the crowd (studio/planet/nycgta.py: trunk by world rotation, limbs by direction), mapped onto MakeHuman's own
bones, worked out without depsgraph updates so a crowd of them costs nothing per frame.
"""
import json, math, os
import numpy as np
import bpy
from mathutils import Vector, Matrix, Quaternion

HERE = os.path.dirname(os.path.abspath(__file__))
ANIM = os.path.join(HERE, 'peds', 'anim')


def _upd(): bpy.context.view_layer.update()


def empty(name, loc=(0, 0, 0)):
    e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e); e.location = loc; e.empty_display_size = 0.03; return e


# ------------------------------------------------------------------------------------------------ hands and grips
# fingers 2..5 (index..pinky): curl of the three knuckles; the thumb: (base swing towards the palm, curl);
# `at`: the object's centre from the palm centre, in (T thumb side, Y fingers, Z palm) metres; `axes`: the object's
# local x, y, z in hand terms (so a cup's z, its up, is the thumb side).
GRIPS = {
    'cup':    dict(f=[(0.55, 1.05, 0.7), (0.6, 1.1, 0.7), (0.65, 1.1, 0.75), (0.7, 1.15, 0.8)], th=(0.55, 0.35), spread=0.0,
                   at=(0.0, 0.035, 0.05), axes=('Z', 'Y', 'T')),
    # the New York fold: the crust end in a U, fingers curled up one side of it, the thumb up the other; the slice
    # runs out past the index finger (its tip along T)
    'slice':  dict(f=[(0.55, 0.9, 0.6), (0.6, 0.95, 0.6), (0.7, 1.0, 0.65), (0.8, 1.05, 0.7)], th=(0.9, 0.35), spread=0.0,
                   at=(-0.03, 0.035, 0.022), axes=('Y', 'T', 'Z')),
    # the slice held up to the mouth: palm towards the face, the crust's U pinched between the thumb and the fingers,
    # the slice running from the palm towards the face (Z), its fold opening upwards along the fingers (Y)
    'fold':   dict(f=[(0.45, 0.65, 0.45), (0.5, 0.7, 0.45), (0.6, 0.8, 0.5), (0.7, 0.85, 0.55)], th=(0.75, 0.35), spread=0.0,
                   at=(0.0, 0.045, 0.02), axes=('T', 'Z', 'Y')),
    'plate':  dict(f=[(0.08, 0.12, 0.08), (0.08, 0.12, 0.08), (0.1, 0.14, 0.1), (0.12, 0.16, 0.1)], th=(0.1, 0.05), spread=0.08,
                   at=(0.0, 0.045, 0.012), axes=('T', 'Y', 'Z')),
    'pinch':  dict(f=[(0.5, 0.6, 0.4), (0.55, 0.9, 0.6), (0.7, 1.1, 0.7), (0.8, 1.2, 0.8)], th=(0.5, 0.25), spread=0.0,
                   at=(0.012, 0.085, 0.01), axes=('T', 'Y', 'Z')),
    'rod':    dict(f=[(0.75, 1.2, 0.8), (0.8, 1.25, 0.8), (0.85, 1.25, 0.85), (0.9, 1.3, 0.9)], th=(0.7, 0.4), spread=0.0,
                   at=(0.0, 0.04, 0.022), axes=('Y', 'Z', 'T')),
    'phone':  dict(f=[(0.35, 0.5, 0.3), (0.45, 0.8, 0.5), (0.55, 0.9, 0.6), (0.65, 1.0, 0.6)], th=(0.35, 0.2), spread=0.0,
                   at=(0.0, 0.05, 0.016), axes=('T', 'Y', 'Z')),
    'relax':  dict(f=[(0.2, 0.3, 0.2), (0.25, 0.35, 0.25), (0.3, 0.4, 0.25), (0.35, 0.45, 0.3)], th=(0.15, 0.1), spread=0.02, at=(0, 0, 0), axes=('T', 'Y', 'Z')),
    'fist':   dict(f=[(1.1, 1.4, 1.0)] * 4, th=(0.7, 0.6), spread=0.0, at=(0, 0, 0), axes=('T', 'Y', 'Z')),
    'flat':   dict(f=[(0.04, 0.06, 0.04)] * 4, th=(0.05, 0.05), spread=0.06, at=(0, 0, 0), axes=('T', 'Y', 'Z')),
}


class Hand:
    """One arm driven by its palm: `set(palm_pos, fingers_dir, palm_dir)` (world). Props parented to `.obj` follow."""

    def __init__(self, h, side, pole=None, grip='relax'):
        self.h, self.s = h, side; rig = h.rig; rb = rig.data.bones; pbs = rig.pose.bones
        _upd(); MW = rig.matrix_world
        w = MW @ pbs['wrist.' + side].head; k = [MW @ pbs['finger%d-1.%s' % (f, side)].head for f in (2, 3, 4, 5)]
        y = (sum(k, Vector()) / 4 - w).normalized()
        # the palm: where the middle finger's tip goes when it curls
        t0 = MW @ pbs['finger3-3.' + side].tail
        for j in (1, 2, 3): pbs['finger3-%d.%s' % (j, side)].rotation_euler = (0.6, 0, 0)
        _upd(); t1 = MW @ pbs['finger3-3.' + side].tail
        for j in (1, 2, 3): pbs['finger3-%d.%s' % (j, side)].rotation_euler = (0, 0, 0)
        _upd()
        # the rest hand is a little cupped: the middle fingertip sits off the knuckle line towards the palm
        k3 = MW @ pbs['finger3-1.' + side].head; nat = t0 - (k3 + y * y.dot(t0 - k3)); z = (nat - y * nat.dot(y)).normalized()
        d = t1 - t0; self.sgn = 1.0 if d.dot(z) > 0 else -1.0                   # which way a positive turn curls this hand's fingers
        tdir = k[0] - k[3]; tdir = (tdir - y * tdir.dot(y) - z * tdir.dot(z)).normalized()
        self.hand_s = 1.0 if y.cross(z).dot(tdir) > 0 else -1.0                 # T = s * (Y x Z)
        self.R0 = Matrix((tdir, y, z)).transposed()                             # rest hand frame (columns T, Y, Z), world
        self.c0 = (w + sum(k, Vector()) / 4) / 2 + z * 0.012                    # the palm's centre, a little in front of the bones
        self.w0 = w; self.Wr = (MW.to_3x3() @ rb['wrist.' + side].matrix_local.to_3x3()).normalized()
        self.obj = empty('hand.' + side); self.obj.rotation_mode = 'QUATERNION'
        self.tgt = empty('ik.' + side); self.rot = empty('rot.' + side); self.rot.rotation_mode = 'QUATERNION'
        shl = pbs['upperarm01.' + side].head; out = 1 if shl.x > 0 else -1
        # the elbow: down, a little out and forward (in front of the body: that is how people eat, drink and hand things over)
        self.pole = empty('pole.' + side, pole if pole is not None else MW @ (shl + Vector((out * 0.3, 0.25, -0.55))))
        self.MW = MW.copy(); self.shl = shl.copy(); self.out = out
        ik = pbs['lowerarm02.' + side].constraints.new('IK'); ik.target = self.tgt; ik.chain_count = 4; ik.pole_target = self.pole
        ik.use_tail = True; ik.use_stretch = False; self.ik = ik
        for b in ('upperarm02.', 'lowerarm02.'): pbs[b + side].lock_ik_y = False
        cr = pbs['wrist.' + side].constraints.new('COPY_ROTATION'); cr.target = self.rot; cr.target_space = 'WORLD'; cr.owner_space = 'WORLD'
        self.cr = cr
        self.grip(grip)
        self.set(self.c0, y, z)
        # the pole angle that puts the elbow nearest its pole (MakeHuman's rolls differ per rig)
        best = None
        for a in (0, 90, -90, 180):
            ik.pole_angle = math.radians(a); _upd()
            e = MW @ pbs['lowerarm01.' + side].head; dd = (e - self.pole.location).length
            if best is None or dd < best[0]: best = (dd, a)
        ik.pole_angle = math.radians(best[1])

    def frame(self, fingers, palm):
        y = Vector(fingers).normalized(); z = Vector(palm); z = (z - y * z.dot(y)).normalized()
        t = self.hand_s * y.cross(z); return Matrix((t, y, z)).transposed()

    def set(self, palm_pos, fingers, palm, pole=None):
        D = self.frame(fingers, palm); R = D @ self.R0.inverted()
        self.obj.matrix_world = Matrix.LocRotScale(Vector(palm_pos), D.to_quaternion() if D.determinant() > 0 else (D @ Matrix.Diagonal((-1, 1, 1))).to_quaternion(), None)
        self.D = D; self.P = Vector(palm_pos)
        self.tgt.location = Vector(palm_pos) - R @ (self.c0 - self.w0)
        self.rot.rotation_quaternion = (R @ self.Wr).to_quaternion()
        if pole is not None: self.pole.location = pole
        else:                                                                    # keep the elbow under and outside the hand
            hl = self.MW.inverted() @ Vector(palm_pos)
            self.pole.location = self.MW @ Vector((self.shl.x + self.out * 0.32, max(self.shl.y, hl.y) + 0.1, min(self.shl.z, hl.z) - 0.45))

    def set_tz(self, palm_pos, tdir, palm, pole=None):
        """Like set, but by where the thumb side points (e.g. along a held slice towards the mouth) and the palm."""
        z = Vector(palm).normalized(); t = Vector(tdir); t = (t - z * t.dot(z)).normalized()
        self.set(palm_pos, self.hand_s * z.cross(t), z, pole)

    def grip(self, kind, k=1.0):
        g = GRIPS[kind]; pbs = self.h.rig.pose.bones; s = self.s; self.g = kind
        for f in range(2, 6):
            for j in range(1, 4):
                pbs['finger%d-%d.%s' % (f, j, s)].rotation_euler = (self.sgn * g['f'][f - 2][j - 1] * k, 0.0, g['spread'] * (f - 3.5) * (1 if s == 'L' else -1))
        a, b = g['th']
        pbs['finger1-1.' + s].rotation_euler = (self.sgn * a * 0.5 * k, 0.0, 0.0)
        pbs['finger1-2.' + s].rotation_euler = (self.sgn * b * k, 0.0, 0.0); pbs['finger1-3.' + s].rotation_euler = (self.sgn * b * 1.2 * k, 0.0, 0.0)

    def at(self, kind=None):
        """Where an object held in grip `kind` sits (world point) and its rotation (world 3x3: columns its x, y, z)."""
        g = GRIPS[kind or self.g]; D = self.D; T, Y, Z = D.col[0], D.col[1], D.col[2]
        ax = {'T': T, 'Y': Y, 'Z': Z}
        p = self.P + T * g['at'][0] + Y * g['at'][1] + Z * g['at'][2]
        x, y, z = (ax[a] for a in g['axes'])
        if x.cross(y).dot(z) < 0: x = -x                                         # keep it a rotation (the mirrored hand)
        return p, Matrix((x, y, z)).transposed()

    def hold(self, ob, kind=None, off=(0, 0, 0)):
        """Parent `ob` (built with its own origin at what the hand grips) to the hand, posed by the grip."""
        p, M = self.at(kind)
        ob.parent = None; ob.matrix_world = Matrix.LocRotScale(p + M @ Vector(off), M.to_quaternion(), None)
        inv = self.obj.matrix_world.inverted(); mw = ob.matrix_world.copy(); ob.parent = self.obj; ob.matrix_world = mw
        return ob


# ------------------------------------------------------------------------------------------------ base pose + per-frame life
def snapshot(h):
    """Remember the built pose, so the per-frame motion is added on top of it."""
    h.base = {pb.name: Vector(pb.rotation_euler) for pb in h.rig.pose.bones}


def add(h, bone, dx=0.0, dy=0.0, dz=0.0):
    pb = h.rig.pose.bones[bone]; b = h.base.get(bone, Vector((0, 0, 0)))
    pb.rotation_euler = (b.x + dx, b.y + dy, b.z + dz)


def reset(h):
    for pb in h.rig.pose.bones:
        if pb.name in h.base: pb.rotation_euler = h.base[pb.name]


def noise1(t, seed, f=0.6):
    """Smooth 1-D value noise in -1..1."""
    x = t * f + seed * 13.17; i = math.floor(x); u = x - i; u = u * u * (3 - 2 * u)
    r = lambda n: math.sin(n * 127.1 + seed * 311.7) * 43758.5453 % 1.0 * 2 - 1
    return r(i) * (1 - u) + r(i + 1) * u


def live(h, t, seed=0, breath=1.0, sway=1.0, head=1.0, blinks=(), look=None):
    """Breathing (chest and shoulders), a slight weight sway, small head drift, blinks at the given times (s); `look`
    (yaw, pitch) radians added to the head. Call reset(h) first if nothing else poses this frame."""
    b = math.sin(2 * math.pi * t / 3.6 + seed) * breath
    add(h, 'spine02', dx=0.012 * b); add(h, 'spine03', dx=0.008 * b)
    for s in 'LR':
        if 'clavicle.' + s in h.base: add(h, 'clavicle.' + s, dz=(0.01 if s == 'L' else -0.01) * b)
    add(h, 'spine05', dy=0.012 * sway * noise1(t, seed + 1, 0.3), dz=0.01 * sway * noise1(t, seed + 2, 0.25))
    yaw, pitch = look or (0.0, 0.0)
    add(h, 'head', dx=pitch + 0.025 * head * noise1(t, seed + 3, 0.5), dz=yaw + 0.03 * head * noise1(t, seed + 4, 0.4))
    kb = h.mesh.data.shape_keys.key_blocks if h.mesh.data.shape_keys else None
    if kb and 'blinkL' in kb:
        base = getattr(h, 'lids', 0.0); v = 0.0
        for tb in blinks:
            d = (t - tb) / 0.075
            if -1.5 < d < 2.5: v = max(v, math.exp(-d * d) if d < 0 else math.exp(-(d / 1.6) ** 2))
        kb['blinkL'].value = min(1, base + v); kb['blinkR'].value = min(1, base + 0.05 + v)


# ------------------------------------------------------------------------------------------------ recorded motion on heroes
FRAME_MAP = [('hips', 'root'), ('spine', 'spine04'), ('chest', 'spine02'), ('neck', 'neck01'), ('head', 'head')]
DIR_MAP = [('shoulder.L', 'clavicle.L'), ('upperarm.L', 'upperarm01.L'), ('forearm.L', 'lowerarm01.L'), ('hand.L', 'wrist.L'),
           ('shoulder.R', 'clavicle.R'), ('upperarm.R', 'upperarm01.R'), ('forearm.R', 'lowerarm01.R'), ('hand.R', 'wrist.R'),
           ('thigh.L', 'upperleg01.L'), ('shin.L', 'lowerleg01.L'), ('foot.L', 'foot.L'), ('thigh.R', 'upperleg01.R'), ('shin.R', 'lowerleg01.R'), ('foot.R', 'foot.R')]
_CL = {}


def clip(name):
    if name not in _CL:
        d = np.load(os.path.join(ANIM, name + '.npz')); idx = json.load(open(os.path.join(ANIM, 'index.json')))
        _CL[name] = dict(rot=d['rot'].astype(np.float64), dir=d['dir'].astype(np.float64), root=d['root'].astype(np.float64),
                         fps=int(d['fps']), meta=idx.get(name, {}))
    return _CL[name]


def clips(kind):
    try: idx = json.load(open(os.path.join(ANIM, 'index.json')))
    except (OSError, ValueError): return []
    return sorted(k for k, v in idx.items() if v['kind'] == kind)


def mocap(h, name, x, skip=(), w=1.0):
    """Pose hero `h` from clip `name` at frame x (float, looping), leaving bones in `skip` (e.g. an arm a Hand drives)
    alone; `w` blends from the built pose (0) to the clip (1). Sets the root's height bob from the clip."""
    c = clip(name); n = len(c['rot']); x = x % n; i = int(x); j = (i + 1) % n; u = x - i
    rig = h.rig; arm = rig.data
    if not hasattr(h, '_rest'):
        h._rest = {b.name: b.matrix_local.to_quaternion() for b in arm.bones}
        h._par = {b.name: (b.parent.name if b.parent else None) for b in arm.bones}
        h._order = [b.name for b in arm.bones]                                   # parents come first
        h._leg = (arm.bones['upperleg01.L'].head_local - arm.bones['foot.L'].head_local).length + 0.07
    rest, par = h._rest, h._par
    fr = {mb: Quaternion(tuple(c['rot'][i, k] * (1 - u) + c['rot'][j, k] * u)).normalized() for k, (_pb, mb) in enumerate(FRAME_MAP)}
    dr = {mb: Vector(tuple(c['dir'][i, k] * (1 - u) + c['dir'][j, k] * u)).normalized() for k, (_pb, mb) in enumerate(DIR_MAP)}
    W = {}; pbs = rig.pose.bones
    for b in h._order:
        p = par[b]; W0 = (W[p] @ (rest[p].inverted() @ rest[b])) if p else rest[b]
        if b in fr: Wb = fr[b] @ rest[b]
        elif b in dr:
            y0 = W0 @ Vector((0, 1, 0)); Wb = y0.rotation_difference(dr[b]) @ W0
        else:
            Wb = W0 @ pbs[b].rotation_euler.to_quaternion() if b.startswith(('finger', 'eye', 'jaw', 'tongue', 'oris', 'special', 'toe')) else W0
        W[b] = Wb
        if (b in fr or b in dr) and b not in skip:
            q = W0.inverted() @ Wb
            if w < 1.0: q = h.base_q(b).slerp(q, w) if hasattr(h, 'base_q') else Quaternion().slerp(q, w)
            pbs[b].rotation_euler = q.to_euler('XYZ', pbs[b].rotation_euler)
        elif b in ('spine05', 'spine03', 'spine01', 'neck02', 'neck03', 'upperarm02.L', 'upperarm02.R', 'lowerarm02.L', 'lowerarm02.R',
                   'shoulder01.L', 'shoulder01.R', 'upperleg02.L', 'upperleg02.R', 'lowerleg02.L', 'lowerleg02.R', 'pelvis.L', 'pelvis.R') and b not in skip:
            pbs[b].rotation_euler = (0, 0, 0)
    r = c['root'][i] * (1 - u) + c['root'][j] * u
    hq = rest['root'].inverted()
    pbs['root'].location = hq @ Vector((r[0] * h._leg * 0.5, 0.0, (r[2] - c['root'][:, 2].mean()) * h._leg))


def walker(h, a, b, t, clip_name, speed=None, rate=1.0, off=0.0):
    """Walk hero `h` from a to b (world, on the ground): it faces the way it goes, the clip plays at the cadence its
    stride needs (distance matching)."""
    c = clip(clip_name); meta = c['meta']; n = len(c['rot'])
    leg = getattr(h, '_leg', 0.9) or 0.9
    stride = float(meta.get('dist', 1.6)) * (leg / 0.92)                     # per cycle, scaled to this body's legs
    cyc = int(meta.get('cycles', 1)); v = speed or float(meta.get('speed', 1.4)) * (leg / 0.92) * rate
    a, b = Vector(a), Vector(b); d = (b - a); L = d.length; dist = (off + v * t) % max(L, 1e-3)
    h.rig.location = a + d.normalized() * dist
    h.rig.rotation_euler = (0, 0, math.atan2(-d.x, d.y))                      # MakeHuman faces +y
    mocap(h, clip_name, (dist / stride) * n / cyc)


def sit(h, seat_z=0.46, knee=90.0, lean=8.0, spread=6.0):
    """Sit a hero on a seat of height seat_z (posed by armature-space turns, so before or after the rig is placed)."""
    import hero as HR
    for s, sx in (('L', -1), ('R', 1)):
        HR.turn(h, 'upperleg01.' + s, (1, 0, 0), 88.0); HR.turn(h, 'upperleg01.' + s, (0, 0, 1), sx * -spread)
        HR.turn(h, 'lowerleg01.' + s, (1, 0, 0), -knee)
        HR.turn(h, 'foot.' + s, (1, 0, 0), -4.0)
    HR.turn(h, 'spine05', (1, 0, 0), lean)
    rb = h.rig.data.bones; hip = rb['upperleg01.L'].head_local.z
    h.rig.location.z += seat_z + 0.06 - hip
    return h
