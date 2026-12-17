"""Motion capture for the nycfeel people (studio/planet/nycgta.py): real walks, idles, talking, waving and dancing from
the CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu; BVH conversion by Bruce Hahne; free for research and
commercial use, credits in studio/planet/peds/anim/CREDITS.md), baked once into small clips the ped rig plays.

Dylan on pass 7 (2026-12-17): "the walking is still messed up and the animation could be better ... it's still
incredibly amateur." The procedural walk (pass 5-6) was replaced by recorded people. Pure numpy, no Blender:

    python studio/planet/mocap.py BVH_DIR          # bakes CLIPS into studio/planet/peds/anim/*.npz

What a baked clip holds (body-independent; nycgta solves it onto each body's own rest pose once, `Clip.solve`):
- `rot` (n, 5, 4): the world rotation of hips, spine, chest, neck and head relative to standing upright (character
  space: x right... see M below), as quaternions (w, x, y, z), float16;
- `dir` (n, 14, 3): the world direction each limb bone points (shoulders, upper arms, forearms, hands, thighs, shins,
  feet), float16;
- `root` (n, 3): where the hips are, relative to the clip's own travel line, in leg lengths (x sideways, y along, z
  height above the standing height);
- `fps`, and for walks `cycles` (whole gait cycles in the clip, so it loops) and `dist` (leg lengths travelled per
  cycle: the playback advances the phase by distance walked, so the planted foot stays put).

Character space is the ped's: +y forward, +z up, -x the person's left (nycgta's rest pose faces +y, its .L bones at -x).
"""
import json, math, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'peds', 'anim')

# BVH (Daz-friendly CMU: y up, the figure faces +z, its left at +x) -> character space (-x left, +y forward, +z up)
M = np.array([[-1.0, 0, 0], [0, 0, 1.0], [0, 1.0, 0]])
FRAME_BONES = [('hips', 'hip'), ('spine', 'abdomen'), ('chest', 'chest'), ('neck', 'neck'), ('head', 'head')]
DIR_BONES = [('shoulder.L', 'lCollar', 'lShldr'), ('upperarm.L', 'lShldr', 'lForeArm'), ('forearm.L', 'lForeArm', 'lHand'), ('hand.L', 'lHand', 'lMid1'),
             ('shoulder.R', 'rCollar', 'rShldr'), ('upperarm.R', 'rShldr', 'rForeArm'), ('forearm.R', 'rForeArm', 'rHand'), ('hand.R', 'rHand', 'rMid1'),
             ('thigh.L', 'lThigh', 'lShin'), ('shin.L', 'lShin', 'lFoot'), ('foot.L', 'lFoot', 'lFoot/end'),
             ('thigh.R', 'rThigh', 'rShin'), ('shin.R', 'rShin', 'rFoot'), ('foot.R', 'rFoot', 'rFoot/end')]
FPS = 30

# The clips: CMU file, kind, (start, end) seconds or None for the clip's own choice, notes
CLIPS = {
    'walk_a': ('07_01', 'walk', None, 'walk'),
    'walk_b': ('08_01', 'walk', None, 'walk'),
    'walk_c': ('16_15', 'walk', None, 'walk'),
    'walk_d': ('35_01', 'walk', None, 'walk'),
    'walk_e': ('02_01', 'walk', None, 'walk'),
    'walk_f': ('39_01', 'walk', None, 'walk'),
    'walk_slow': ('104_35', 'walk', None, 'slow walk'),
    'walk_cool': ('105_23', 'walk', None, 'cool walk'),
    'walk_quick': ('105_22', 'walk', None, 'casual quick walk'),
    'walk_normal': ('105_29', 'walk', None, 'normal walk'),
    'idle_stand': ('77_02', 'idle', (0.5, 7.5), 'standing'),
    'idle_still': ('113_21', 'idle', (1.0, 11.0), 'standing still'),
    'talk_a': ('18_08', 'talk', (1.0, 16.0), 'conversation: explain with hand gestures (A)'),
    'wave': ('111_37', 'wave', (0.2, 2.6), 'wave'),
    'dance_a': ('111_05', 'dance', (0.5, 7.5), 'dance'),
}


# ---------------------------------------------------------------------------------------------------------- BVH
def parse(path):
    """joints [(name, parent index, offset, channels)], frames (n, c), frame time."""
    s = open(path).read(); head, motion = s.split('MOTION')
    toks = re.findall(r'[{}]|[^\s{}]+', head)
    joints, stack, i = [], [], 0
    while i < len(toks):
        t = toks[i]
        if t in ('ROOT', 'JOINT'):
            joints.append([toks[i + 1], stack[-1] if stack else -1, None, []]); i += 2; continue
        if t == 'End':
            joints.append([joints[stack[-1]][0] + '/end', stack[-1], None, []]); i += 2; continue
        if t == '{': stack.append(len(joints) - 1)
        elif t == '}': stack.pop()
        elif t == 'OFFSET': joints[-1][2] = np.array([float(x) for x in toks[i + 1:i + 4]]); i += 4; continue
        elif t == 'CHANNELS':
            n = int(toks[i + 1]); joints[-1][3] = toks[i + 2:i + 2 + n]; i += 2 + n; continue
        i += 1
    lines = motion.strip().split('\n')
    ft = float(lines[1].split(':')[1])
    data = np.array([[float(x) for x in l.split()] for l in lines[2:] if l.strip()])
    return joints, data, ft


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    if axis == 'X': return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    if axis == 'Y': return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def fk(joints, data):
    """World positions (n, J, 3) and world rotations (n, J, 3, 3) of every joint, BVH space."""
    n = len(data); J = len(joints); P = np.zeros((n, J, 3)); R = np.zeros((n, J, 3, 3))
    col = 0; cols = []
    for j in joints: cols.append(col); col += len(j[3])
    for f in range(n):
        for k, (name, par, off, ch) in enumerate(joints):
            loc = off.copy(); Rl = np.eye(3); c0 = cols[k]
            for m, c in enumerate(ch):
                v = data[f, c0 + m]
                if c.endswith('position'): loc['XYZ'.index(c[0])] = v if par < 0 else loc['XYZ'.index(c[0])]
                else: Rl = Rl @ rot(c[0], v)
            if par < 0: P[f, k] = loc; R[f, k] = Rl
            else: P[f, k] = P[f, par] + R[f, par] @ loc; R[f, k] = R[f, par] @ Rl
    return P, R


def quat(Rm):
    """(w, x, y, z) of a rotation matrix."""
    m = Rm; tr = m[0, 0] + m[1, 1] + m[2, 2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2; return np.array([0.25 * s, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s])
    i = int(np.argmax([m[0, 0], m[1, 1], m[2, 2]]))
    if i == 0:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2; return np.array([(m[2, 1] - m[1, 2]) / s, 0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s])
    if i == 1:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2; return np.array([(m[0, 2] - m[2, 0]) / s, (m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s])
    s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2; return np.array([(m[1, 0] - m[0, 1]) / s, (m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s])


def yaw_mat(a):
    c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


# ---------------------------------------------------------------------------------------------------------- bake
def bake(path, kind, span=None):
    joints, data, ft = parse(path)
    names = [j[0] for j in joints]; ix = {n: k for k, n in enumerate(names)}
    # resample to FPS (nearest frame: the source is 120 fps)
    step = (1.0 / FPS) / ft
    idx = np.clip(np.round(np.arange(0, len(data) - 1, step)).astype(int), 0, len(data) - 1)
    data = data[idx]
    P, R = fk(joints, data)
    P = P @ M.T; R = np.einsum('ij,fkjl,ml->fkim', M, R, M)             # into character space (M R M^T)
    # leg length = the standing hip's height over the ground (the rest pose: hip down to the toe's end)
    leg = -sum(joints[ix[j]][2][1] for j in ('lButtock', 'lThigh', 'lShin', 'lFoot', 'lFoot/end'))
    feet = np.minimum(P[:, ix['lFoot/end'], 2], P[:, ix['rFoot/end'], 2])
    ground = np.percentile(feet, 5)
    hip = P[:, ix['hip']]
    n = len(P); t = np.arange(n) / FPS
    if span and span[0] == 'auto':                                          # the calmest stretch of this length: upright, standing in one place
        L = int(span[1] * FPS); up = np.einsum('fij,j->fi', R[:, ix['chest']], np.array([0, 0, 1.0]))[:, 2]
        lean = np.degrees(np.arccos(np.clip(up, -1, 1))); mv = np.linalg.norm(np.gradient(hip[:, :2], axis=0), axis=1) * FPS / max(1.0, abs(joints[ix['lThigh']][2][1]) * 4)
        best = min(range(0, max(1, n - L), FPS // 2), key=lambda a: np.percentile(lean[a:a + L], 95) + 20 * mv[a:a + L].mean())
        sel = np.arange(best, min(n, best + L))
    elif span:
        a, b = int(span[0] * FPS), min(n, int(span[1] * FPS)); sel = np.arange(a, b)
    else:
        sel = np.arange(n)
    out = dict(kind=kind, fps=FPS)
    if kind == 'walk':
        # the steadiest straight stretch: heading of the hip's travel within 12 degrees, the longest such run
        v = np.gradient(hip[:, :2], axis=0) * FPS
        ker = np.ones(FPS) / FPS; v = np.stack([np.convolve(v[:, 0], ker, 'same'), np.convolve(v[:, 1], ker, 'same')], 1)   # over a second: no sway
        sp = np.linalg.norm(v, axis=1); hd = np.arctan2(v[:, 1], v[:, 0])
        best = (0, 0)
        for a in range(0, n, 3):
            if sp[a] < 0.4 * leg: continue
            b = a
            while b + 1 < n and sp[b + 1] > 0.4 * leg and abs((hd[b + 1] - hd[a] + math.pi) % (2 * math.pi) - math.pi) < math.radians(12): b += 1
            if b - a > best[1] - best[0]: best = (a, b)
        a, b = best
        # gait cycles: the left foot's forward speed (relative to the hip's) crossing into stance
        fwd = (hip[b] - hip[a])[:2]; fwd = fwd / (np.linalg.norm(fwd) + 1e-9)
        lf = P[:, ix['lFoot']][:, :2] @ fwd
        lv = np.gradient(lf) * FPS
        strikes = []
        for k in range(a + 2, b - 1):                                     # one left heel strike a gait cycle (cycles last 0.8-1.4 s)
            if lv[k - 1] > 0.15 * leg and lv[k] <= 0.15 * leg and (not strikes or k - strikes[-1] > int(0.75 * FPS)): strikes.append(k)
        if len(strikes) < 2: raise ValueError('%s: no two whole gait cycles in a straight stretch (%d strikes)' % (path, len(strikes)))
        k0, k1 = strikes[0], strikes[min(len(strikes) - 1, 2)]            # two whole cycles where possible
        cyc = min(len(strikes) - 1, 2); sel = np.arange(k0, k1)
        ang = math.atan2(fwd[1], fwd[0]) - math.pi / 2                     # turn the clip so it walks +y
        Y = yaw_mat(-ang)
        d = (hip[k1] - hip[k0]); dist = float(np.linalg.norm(d[:2])) / cyc / leg
        out.update(cycles=cyc, dist=dist, speed=float(np.linalg.norm(d[:2]) / ((k1 - k0) / FPS) / leg))
        line = hip[k0] + np.outer((sel - k0) / (k1 - k0), d)
        root = (Y @ (hip[sel] - line).T).T
    else:
        # in place: the mean facing (from the hips' forward axis) turned to +y, the drift taken out but the sway kept
        Fw = R[sel, ix['hip']] @ np.array([0, 1.0, 0]); ang = math.atan2(Fw[:, 1].mean(), Fw[:, 0].mean()) - math.pi / 2
        Y = yaw_mat(-ang)
        h = hip[sel]; lin = h[0] + np.outer(np.linspace(0, 1, len(sel)), h[-1] - h[0])
        root = (Y @ (h - lin).T).T; root[:, :2] -= root[:, :2].mean(0)
    root[:, 2] = (hip[sel, 2] - ground) - leg                               # height over standing
    out['root'] = (root / leg).astype(np.float32)
    rots = np.zeros((len(sel), len(FRAME_BONES), 4))
    for k, (_b, j) in enumerate(FRAME_BONES):
        for f, fr in enumerate(sel): rots[f, k] = quat(Y @ R[fr, ix[j]])
        for f in range(1, len(sel)):                                        # keep the hemisphere so playback can blend
            if np.dot(rots[f, k], rots[f - 1, k]) < 0: rots[f, k] *= -1
    dirs = np.zeros((len(sel), len(DIR_BONES), 3))
    for k, (_b, j0, j1) in enumerate(DIR_BONES):
        v = P[sel, ix[j1]] - P[sel, ix[j0]]; dirs[:, k] = (Y @ v.T).T / np.linalg.norm(v, axis=1, keepdims=True)
    if kind != 'walk':                                                      # loop: the last half second blends into the first
        L = min(len(sel) // 4, FPS // 2)
        w = np.linspace(0, 1, L)[:, None]
        for arr in (rots, dirs, out['root']):
            arr[-L:] = arr[-L:] * (1 - w[..., None] if arr.ndim == 3 else 1 - w) + arr[:L] * (w[..., None] if arr.ndim == 3 else w)
    dirs /= np.linalg.norm(dirs, axis=-1, keepdims=True)                     # the loop's blend shortens them a little
    rots /= np.linalg.norm(rots, axis=-1, keepdims=True)
    out['rot'] = rots.astype(np.float16); out['dir'] = dirs.astype(np.float16)
    return out


def main():
    src = sys.argv[1]; os.makedirs(OUT, exist_ok=True); index = {}
    for name, (cmu, kind, span, note) in CLIPS.items():
        p = os.path.join(src, cmu + '.bvh')
        try:
            c = bake(p, kind, span)
        except ValueError as e:
            print('skip', name, e); continue
        np.savez_compressed(os.path.join(OUT, name + '.npz'), **{k: (np.array(v) if not isinstance(v, str) else np.array(v)) for k, v in c.items()})
        index[name] = dict(cmu=cmu, kind=kind, note=note, frames=int(len(c['rot'])), **({'cycles': c['cycles'], 'dist': round(c['dist'], 3), 'speed': round(c['speed'], 3)} if kind == 'walk' else {}))
        print(name, index[name])
    json.dump(index, open(os.path.join(OUT, 'index.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
