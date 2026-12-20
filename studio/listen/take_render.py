"""Renders the `arcadetake` video's frames in Blender (retro.vibes.arcade's one-take, 2026-12-20), streaming like
studio/listen/render.py: one PNG a frame (a stunt frame: `mb` PNGs, moments inside its shutter, averaged by the video
process into a motion blur), announced on stdout as "@@done i n".

    python studio/listen/take_render.py PLAN.json OUTDIR

PLAN: {w, h, fps, seed, n, frames, light, title, mb, scenes: [{key, set, place, t0, t1, stunt, sd, side, duo: [[x, y], [x, y]],
cam: [from0, from1, look], neon: [x, y, z, width] | null, moves: [a, b]}], feats: {kick, rms, beat, bands}}

The places are the `listen` / `familiar` sets (studio/listen/rooms.py), each built once, far from the others (fog hides
them), with the duo added before the vertex light is baked: two PS2 people after the EDUCATION cover (studio/duo.py),
red shirt + floppy Santa hat and blue shirt + pointed elf hat, both open over a white tee, boxes and cylinders like the
rooftop's sitter. The camera holds on them dancing and, at each change of place, throws a stunt whose first half is
played in the place it leaves and second half in the place it lands in (the cut sits at the stunt's fastest moment):
whip (a 90 degree pan), push (a dolly through the room), roll (the push with a barrel roll), loop (up to the sky and down
onto the next place), orbit (half round the duo, the rest of the turn landing in the next place)."""
import json, math, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'mathviz'))
import bpy
from mathutils import Vector, Quaternion
from render import setup

DUO = {'santa': dict(shirt=((196, 40, 34), (214, 64, 52), (160, 28, 26)), hat='santa'),
       'elf': dict(shirt=((40, 130, 226), (60, 150, 236), (30, 104, 196)), hat='elf')}


def ease(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def io(s):
    return 4 * s ** 3 if s < 0.5 else 1 - (-2 * s + 2) ** 3 / 2


def lerp(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b))


def person(st, loc, yaw, kind, seed):
    """One of the duo, standing at loc (local), turned to yaw: a PS2-era low-poly person (tapered smooth limbs, a
    faceted round head with painted eyes, hair, the hat), not blocks. -> joints to animate."""
    import textures as T
    k = st.kit; d = DUO[kind]; x, y = loc
    g = k.empty((x, y, 0), rot=(0, 0, yaw)); body = k.empty((0, 0, 0), parent=g)
    shirt = k.mat('duo_' + kind, tex=T.fabric(500 + seed, *d['shirt'], 64)); white = k.mat('duo_tee', col=(238, 236, 228))
    jean = k.mat('duo_jeans', tex=T.fabric(510, (52, 66, 104), (62, 78, 118), (44, 56, 92), 64)); skin = k.mat('duo_skin', col=(226, 168, 128))
    hair = k.mat('duo_hair_' + kind, col=(92, 52, 28) if kind == 'santa' else (46, 30, 20)); shoe = k.mat('duo_shoe', col=(236, 232, 222))
    eye = k.mat('duo_eye', col=(250, 248, 240), lit=False); pupil = k.mat('duo_pupil', col=(30, 22, 18), lit=False); fur = k.mat('duo_fur', col=(246, 244, 238))
    legs = []
    for sx in (-1, 1):
        hip = k.empty((sx * 0.1, 0, 0.9), parent=body)
        k.cyl(jean, (0, 0, -0.42), 0.075, 0.84, n=8, r2=0.095, parent=hip)                       # a leg, wider at the hip
        k.box(shoe, (0, -0.04, -0.85), (0.13, 0.26, 0.09), parent=hip, bevel=0.035)
        legs.append((hip, sx))
    k.cyl(jean, (0, 0, 0.93), 0.17, 0.14, n=10, parent=body).scale = (1, 0.7, 1)
    t = k.cyl(shirt, (0, 0, 1.17), 0.17, 0.52, n=10, r2=0.215, parent=body); t.scale = (1, 0.62, 1)  # the torso, wider at the shoulders
    k.box(white, (0, -0.133, 1.15), (0.14, 0.01, 0.46), parent=body, bevel=0)                   # the white tee in the open shirt
    neck = k.empty((0, 0, 1.43), parent=body)
    k.cyl(skin, (0, 0, 0.02), 0.05, 0.08, n=8, parent=neck)
    for z, r0, r1, h in ((0.08, 0.07, 0.115, 0.06), (0.165, 0.115, 0.122, 0.11), (0.255, 0.122, 0.07, 0.07)):   # a faceted round head
        k.cyl(skin, (0, 0, z), r0, h, n=12, r2=r1, parent=neck)
    hc = k.cyl(hair, (0, 0.015, 0.245), 0.127, 0.1, n=12, r2=0.09, parent=neck)
    for sx in (-1, 1):
        k.cyl(skin, (sx * 0.12, 0.0, 0.16), 0.025, 0.05, n=6, rot=(0, math.pi / 2, 0), parent=neck)   # ears
        k.cyl(eye, (sx * 0.045, -0.112, 0.175), 0.024, 0.01, n=8, rot=(math.pi / 2, 0, 0), parent=neck)
        k.cyl(pupil, (sx * 0.045, -0.118, 0.172), 0.012, 0.01, n=6, rot=(math.pi / 2, 0, 0), parent=neck)
    k.box(k.mat('duo_mouth', col=(150, 66, 54), lit=False), (0, -0.117, 0.105), (0.05, 0.008, 0.012), parent=neck, bevel=0)
    k.cyl(fur, (0, 0, 0.3), 0.132, 0.05, n=12, parent=neck, smooth=False)
    if d['hat'] == 'santa':
        red = k.mat('duo_hat_red', col=(208, 44, 38)); hp = k.empty((0, 0, 0.32), parent=neck, rot=(0, 0.6, 0))
        k.cyl(red, (0, 0, 0.13), 0.118, 0.26, n=10, r2=0.012, parent=hp); k.cyl(fur, (0, 0, 0.27), 0.038, 0.07, n=8, parent=hp)
    else:
        blue = k.mat('duo_hat_blue', col=(46, 142, 230)); band = k.mat('duo_hat_band', col=(150, 214, 255)); hp = k.empty((0, 0, 0.32), parent=neck, rot=(-0.18, 0, 0))
        k.cyl(blue, (0, 0, 0.21), 0.116, 0.42, n=10, r2=0.008, parent=hp); k.cyl(band, (0, 0, 0.04), 0.122, 0.05, n=10, parent=hp); k.cyl(fur, (0, 0, 0.43), 0.033, 0.06, n=8, parent=hp)
    arms = []
    for sx in (-1, 1):
        sh = k.empty((sx * 0.25, 0, 1.38), parent=body)
        k.cyl(shirt, (0, 0, -0.15), 0.062, 0.3, n=8, r2=0.07, parent=sh)                        # sleeve
        k.cyl(skin, (0, 0, -0.42), 0.042, 0.28, n=8, r2=0.05, parent=sh)                        # forearm
        k.cyl(skin, (0, 0, -0.6), 0.05, 0.09, n=8, r2=0.04, parent=sh)                          # hand
        arms.append((sh, sx))
    k.blob((x, y, 0.0), (0.62, 0.46))
    return dict(g=g, body=body, neck=neck, arms=arms, legs=legs, yaw=yaw, base=g.location.copy())


def pose(p, move, beat, side):
    """The duo's moves, on the song's beats (beat = beats since the take started)."""
    f = beat - math.floor(beat); hit = math.exp(-6 * f); sw = math.sin(math.pi * beat); bob = abs(sw)
    lift = 0.0; spin = 0.0; body_z = -0.04 * bob; body_rot = (0.0, 0.06 * sw, 0.0); nod = 0.12 * hit
    arm = {-1: (0.15 * sw, 0.15), 1: (-0.15 * sw, 0.15)}                     # (forward swing, out) per side
    if move == 'groove': arm = {-1: (-0.5 - 0.35 * sw, 0.25), 1: (-0.5 + 0.35 * sw, 0.25)}; body_rot = (0.0, 0.1 * sw, 0.1 * sw)
    elif move == 'arms': arm = {-1: (-0.2, 2.5 + 0.3 * sw), 1: (-0.2, 2.5 - 0.3 * sw)}
    elif move == 'point': up = int(math.floor(beat)) % 2; arm = {-1: (-2.6 if up else -0.3, 0.3), 1: (-0.3 if up else -2.6, 0.3)}
    elif move == 'jump': j = max(0.0, math.sin(math.pi * beat * 0.5)); lift = 0.3 * j * j; arm = {-1: (-0.3, 2.2 + 0.5 * j), 1: (-0.3, 2.2 + 0.5 * j)}
    elif move == 'nod': nod = 0.4 * hit; body_z = -0.08 * hit; arm = {-1: (-1.2, 0.1), 1: (-1.2, 0.1)}
    elif move == 'spin': spin = 2 * math.pi * ease(f * 2) * (1 if int(math.floor(beat)) % 4 == 0 else 0); arm = {-1: (0.0, 1.4), 1: (0.0, 1.4)}
    p['g'].location = p['base'] + Vector((0, 0, lift))
    p['g'].rotation_euler = (0, 0, p['yaw'] + spin)
    p['body'].location = Vector((0, 0, body_z)); p['body'].rotation_euler = body_rot
    p['neck'].rotation_euler = (nod, 0, 0.15 * sw)
    for sh, sx in p['arms']:
        fw, out = arm[sx]; sh.rotation_euler = (fw, -sx * out, 0)
    for hip, sx in p['legs']:                                            # the knees give a little with the bounce, a step on the groove
        hip.rotation_euler = ((0.25 * sw * sx if move in ('groove', 'point') else 0.0) - 0.06 * bob, 0, 0)


def hold(sc, t):
    """The camera in a hold: a slow push from cam[0] to cam[1], looking at cam[2], with a little sway."""
    u = (t - sc['t0']) / max(0.2, sc['hold_end'] - sc['t0']); e = 1 - (1 - min(1.0, max(0.0, u))) ** 1.6
    loc = lerp(sc['cam'][0], sc['cam'][1], e); tgt = sc['cam'][2]
    loc = (loc[0] + 0.03 * math.sin(t * 1.1 + sc['i']), loc[1], loc[2] + 0.02 * math.sin(t * 1.5))
    return Vector(loc), Vector(tgt)


def rot_about(p, c, ang):
    d = p - c; ca, sa = math.cos(ang), math.sin(ang)
    return c + Vector((d.x * ca - d.y * sa, d.x * sa + d.y * ca, d.z))


def camera_at(S, t):
    """-> (scene index, loc, tgt, roll, lens, heat) in that scene's own coordinates."""
    k = 0
    for i, sc in enumerate(S):
        if t >= sc['t0'] - sc.get('sd', 0): k = i
    sc = S[k]; LENS = 22.0
    if k == 0 or t >= sc['t0']:
        loc, tgt = hold(sc, t); dt = t - sc['t0']; lens = LENS
        if k and dt < 0.4: lens -= 3.0 * math.exp(-9 * dt) * math.cos(dt * 30)        # the landing: a short thud
        return k, loc, tgt, 0.0, lens, 0.0
    a = S[k - 1]; s = min(1.0, max(0.0, (t - (sc['t0'] - sc['sd'])) / sc['sd'])); e = io(s); side = sc.get('side', 1); st = sc['stunt']
    heat = math.sin(math.pi * s); lens = LENS - 9.0 * heat
    if s < 0.5:                                         # the first half, in the place it leaves
        q = s * 2; eq = q * q; w = a; loc, tgt = hold(a, sc['t0'] - sc['sd']); fwd = (tgt - loc).normalized(); roll = 0.0
    else:                                               # the second half, in the place it lands in
        q = (1 - s) * 2; eq = q * q; w = sc; loc, tgt = hold(sc, sc['t0']); fwd = (tgt - loc).normalized(); roll = 0.0
    sgn = 1 if s < 0.5 else -1                          # the leaving half moves on, the landing half arrives from the far side
    if st == 'whip':
        ang = sgn * side * (math.pi / 2) * eq; tgt = rot_about(tgt, loc, ang); roll = -side * 0.35 * heat
    elif st in ('push', 'roll'):
        loc = loc + fwd * (sgn * 3.2 * eq); tgt = tgt + fwd * (sgn * 3.2 * eq)
        if st == 'roll': roll = side * 2 * math.pi * e
    elif st == 'loop':
        loc = loc + Vector((0, 0, 5.0 * eq)) - fwd * (sgn * 1.5 * eq)
        up = Vector((0, 0, 1)); tgt = loc + (fwd * (1 - eq) + up * (sgn * eq * 2.2)).normalized() * 4.0
        if s >= 0.5: tgt = loc + (fwd * (1 - eq) - up * (eq * 2.2)).normalized() * 4.0
    elif st == 'orbit':
        c = Vector((w['duo_c'][0], w['duo_c'][1], 1.1)); ang = sgn * side * (math.pi / 2) * (eq if s < 0.5 else eq)
        loc = rot_about(loc, c, ang); loc.z += 0.6 * eq; tgt = c.copy()
    return (k - 1 if s < 0.5 else k), loc, tgt, roll, lens, heat


def main(plan_path, out):
    P = json.load(open(plan_path))
    sc_, wd, cam, cd = setup(P['w'], P['h'])
    import rooms as sets
    from ps2kit import lin
    S = P['scenes']; built = []
    t0 = time.time()
    for i, s in enumerate(S):
        s['i'] = i; s['hold_end'] = S[i + 1]['t0'] - S[i + 1]['sd'] if i + 1 < len(S) else s['t1']
        s['duo_c'] = ((s['duo'][0][0] + s['duo'][1][0]) / 2, (s['duo'][0][1] + s['duo'][1][1]) / 2)
        st = sets.SETS[s['set']](offset=(i * 400.0, 0, 0), seed=P['seed'] + i, place=s['place'], light=P.get('light', 'night'))
        st.build()
        c = s['cam'][1]; ppl = []
        for j, (kind, (x, y)) in enumerate(zip(s['kinds'], s['duo'])):
            yaw = math.atan2(c[0] - x, -(c[1] - y)) * 0.85
            ppl.append(person(st, (x, y), yaw, kind, i * 2 + j))
        if s.get('neon') and P.get('title'):
            nx, ny, nz, wmax = s['neon']; txt = P['title'][:18]; cell = min(0.045, wmax / max(1, len(txt) * 6 - 1))
            st.neon(txt, (nx, ny, nz), cell, (255, 70, 190) if i % 2 else (70, 220, 255))
        st.finish(); st.kit.bake()
        for o in st.kit.objs:
            if o.get('glow'):
                con = o.constraints.new('TRACK_TO'); con.target = cam; con.track_axis = 'TRACK_NEGATIVE_Y'; con.up_axis = 'UP_Z'
        built.append((st, ppl))
    print('built %s in %.1fs' % ([s['key'] for s in S], time.time() - t0), file=sys.stderr, flush=True)
    F = P['feats']; bg = wd.node_tree.nodes['Background']; fps = P['fps']; mb = max(1, int(P.get('mb', 4)))
    frames = P.get('frames') if P.get('frames') is not None else list(range(P['n']))
    for i in frames:
        t = i / fps; k0, _l, _t, _r, _len, heat = camera_at(S, t)
        n = mb if heat > 0.02 else 1
        for j in range(n):
            tt = t + ((j + 0.5) / n - 0.5) * 0.85 / fps if n > 1 else t
            k, loc, tgt, roll, lens, _h = camera_at(S, tt)
            st, ppl = built[k]; sc = S[k]
            bg.inputs['Color'].default_value = (*lin(st.kit.fog_col), 1)
            fi = min(len(F['beat']) - 1, max(0, int(round(tt * fps))))
            u = min(1.0, max(0.0, (tt - sc['t0']) / max(1e-6, sc['t1'] - sc['t0'])))
            feat = dict(kick=F['kick'][fi], rms=F['rms'][fi], beat=F['beat'][fi], bands=F['bands'][fi], t=tt - sc['t0'], u=u, dur=sc['t1'] - sc['t0'], gt=tt, shot=0, wide=1.0)
            st.animate(feat)
            for jj, p in enumerate(ppl): pose(p, sc['moves'][jj], F['beat'][fi] + (0.0 if jj == 0 else 0.0), jj)
            if heat <= 0.02:
                qg = 0.006; loc = Vector([round(c / qg) * qg for c in loc]); tgt = Vector([round(c / qg) * qg for c in tgt])
            off = st.kit.off; cd.shift_y = -0.06; cam.location = loc + off
            cam.rotation_quaternion = (tgt - loc).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), roll); cd.lens = lens
            sc_.render.filepath = os.path.join(out, '%05d_%d.png' % (i, j))
            bpy.ops.render.render(write_still=True)
        print('@@done %d %d' % (i, n), flush=True)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
