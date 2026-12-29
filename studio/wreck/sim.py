"""Four things, the same wall, the same swings: MuJoCo works out what falls (style `wreck`).

    python studio/wreck/sim.py OUT.npz [--spb 0.5455] [--swings 9]

One doorway bricked up with 6 x 12 blocks, held by mortar that gives when it is pulled too hard. One thing on a 3 m chain, pulled back to
the same angle and let go so that it is at the bottom of its swing on its beat. Every thing gets the same chain, the same angle, the same
aim each time and the same wall; what differs is what it is made of. Everything after the let-go is simulated. Chosen, not found: how
strong the mortar is (so that the race lasts about eight swings), and what each thing weighs.
Units: metres, kilos, seconds. x across the wall, y through it (the thing comes from -y), z up."""
import math, sys
import numpy as np, mujoco

NX, NZ, BX, BY, BZ = 6, 12, .40, .22, .22
W2 = NX * BX / 2; TOPZ = NZ * BZ; PIV = 4.25; DT = .002
AIM = [(0., 1.45), (-.62, 1.10), (.62, 1.10), (0., .75), (-.75, .62), (.75, .62), (-.35, .56), (.40, .56), (-.80, .56), (.80, .56)]     # where each swing goes: across, up. The same for all four
BACK = math.radians(56)
#           shape, size, kilos, contact (time, damping), friction
THINGS = {'steel': dict(shape='sphere', r=.27, kg=640., sol=(.004, 1.0), mu=.4), 'rubber': dict(shape='sphere', r=.52, kg=300., sol=(-60000., -60.), mu=.9),
          'jelly': dict(shape='box', r=.46, kg=330., sol=(.09, 1.0), mu=.9), 'melon': dict(shape='sphere', r=.40, kg=260., sol=(.006, 1.0), mu=.6)}
WEAR = 14.                                                       # how fast a joint that is worked hard loses its strength
NCH = 16                                                        # pieces a melon breaks into


def model(name, swings, seed):
    t = THINGS[name]; q = np.random.default_rng(seed); b = []; rows = []
    for k in range(NZ):
        xs = [-W2 + BX * (i + .5) for i in range(NX)] if k % 2 == 0 else [-W2 + BX / 4] + [-W2 + BX * (i + 1) for i in range(NX - 1)] + [W2 - BX / 4]
        ws = [BX] * NX if k % 2 == 0 else [BX / 2] + [BX] * (NX - 1) + [BX / 2]
        for x, w in zip(xs, ws): rows.append((x, BZ * (k + .5), w))
    for i, (x, z, w) in enumerate(rows):
        b.append(f'<body name="b{i}" pos="{x} 0 {z}"><freejoint/><geom type="box" size="{w/2-.003} {BY/2} {BZ/2-.0005}" density="1500" friction=".75 .01 .001" solref=".006 1"/></body>')
    eq = []
    for i, (x, z, w) in enumerate(rows):
        for j, (x2, z2, w2) in enumerate(rows[:i]):
            side = abs(z - z2) < 1e-6 and abs(abs(x - x2) - (w + w2) / 2) < .01; up = abs(z - z2 - BZ) < 1e-6 and (w + w2) / 2 - abs(x - x2) > .05
            if side or up: eq.append((i, j, 1. if up else .6))
        if abs(x) + w / 2 > W2 - .01: eq.append((i, -1, .8))                   # the end blocks are mortared to the posts
        if z < BZ: eq.append((i, -2, 1.))
    e = ''.join(f'<weld body1="b{i}" ' + (f'body2="b{j}" ' if j >= 0 else '') + 'solref=".008 1" solimp=".9 .95 .001"/>' for i, j, s in eq)
    r = t['r']; s = f'type="sphere" size="{r}"' if t['shape'] == 'sphere' else f'type="box" size="{r} {r} {r}"'
    chunks = ''
    if name == 'melon':
        for k in range(swings * NCH):
            chunks += f'<body name="c{k}" pos="{30+k%40} {30+k//40} .2"><freejoint/><geom type="box" size="{q.uniform(.06,.15):.3f} {q.uniform(.06,.13):.3f} .045" density="500" friction=".9 .02 .002"/></body>'
    x = f'''<mujoco><option timestep="{DT}" cone="pyramidal" iterations="40" integrator="implicitfast"/><size memory="400M"/>
    <default><geom condim="3"/></default><worldbody><geom type="plane" size="60 60 1" friction=".9 .02 .002"/>
    <geom type="box" pos="{-W2-.21} 0 1.6" size=".2 .24 1.6"/><geom type="box" pos="{W2+.21} 0 1.6" size=".2 .24 1.6"/>
    <geom type="plane" pos="0 4.2 0" zaxis="0 -1 0" size="10 10 1"/>
    <body name="piv" mocap="true" pos="0 0 {PIV}"/>
    <body name="ball" pos="0 -3 {PIV}"><freejoint/><geom name="ball" {s} mass="{t['kg']}" solref="{t['sol'][0]} {t['sol'][1]}" friction="{t['mu']} .01 .001" priority="1"/></body>
    {''.join(b)}{chunks}</worldbody><equality>{e}</equality></mujoco>'''
    return mujoco.MjModel.from_xml_string(x), rows, eq


def run(name, spb, swings, mortar, tail=3.0, fps=30, seed=1, log=True, phase=0.):
    """phase: how many frames after a whole frame of the film this one's clock starts (it is only when it is looked at, the run is the same)."""
    m, rows, eq = model(name, swings, seed); d = mujoco.MjData(m); t = THINGS[name]; n = len(rows)
    bid = m.body('ball').id; gid = m.geom('ball').id; bq = m.jnt_qposadr[m.body_jntadr[bid]]; bv = m.jnt_dofadr[m.body_jntadr[bid]]
    q0 = np.array([m.jnt_qposadr[m.body_jntadr[m.body(f'b{i}').id]] for i in range(n)]); strength = np.array([s for _, _, s in eq]) * mortar
    cid = [m.body(f'c{k}').id for k in range(swings * NCH)] if name == 'melon' else []; cq = [m.jnt_qposadr[m.body_jntadr[c]] for c in cid]; cv_ = [m.jnt_dofadr[m.body_jntadr[c]] for c in cid]
    q = np.random.default_rng(seed + 9); LEAD = spb                                         # the first hit is one beat in
    T = LEAD + 4 * spb * (swings - 1) + tail; ns = int(round(T / DT)); per = 4 * spb; F = []; opened = []; whole = True; cgeom = m.geom_contype.copy()
    L_ = lambda z: PIV - z
    def swing_state(k, back):                                   # held at the back of swing k
        x, z = AIM[k % len(AIM)]; L = L_(z); y0 = -(t['r'] + BY / 2 + .01); return np.array([x, y0 - L * math.sin(back), PIV - L * math.cos(back)]), np.array([x, y0, PIV]), L
    quarter = {}
    for k in range(len(AIM)):                                   # how long from the let-go to the bottom, for this chain
        _, _, L = swing_state(k, BACK); th, w, tt = BACK, 0., 0.
        while th > 0: w -= 9.81 / L * math.sin(th) * .0005; th += w * .0005; tt += .0005
        quarter[k] = tt
    mocap = m.body('piv').mocapid[0]; worn = np.zeros(len(eq)); hitlog = []; step_f = 0; pos = np.zeros(3); hidden = np.zeros(ns, bool)
    piv = swing_state(0, BACK)[1]; Lc = swing_state(0, BACK)[2]; held = True; start = None; whole_at = 0; vis = []
    # the first swing is already under way at t = 0
    for s in range(ns):
        now = s * DT; k = int((now - LEAD + per * .62) // per); k = min(max(k, 0), swings - 1); hit = LEAD + k * per; back, pv, L = swing_state(k, BACK); rel = hit - quarter[k % len(AIM)]
        if now < rel:                                           # the winch brings it back, by a set path
            if start is None or start[0] != k: start = (k, d.qpos[bq:bq + 3].copy(), now, piv.copy(), Lc)
            u = min(1., (now - start[2]) / max(.05, rel - .02 - start[2])); u = u * u * (3 - 2 * u); piv = start[3] + (pv - start[3]) * u; Lc = start[4] + (L - start[4]) * u
            a0 = start[1] - start[3]; ang0 = math.atan2(-a0[1], -a0[2]); an = ang0 + (BACK - ang0) * u; p = np.array([piv[0] + a0[0] * (1 - u), piv[1] - Lc * math.sin(an), piv[2] - Lc * math.cos(an)])
            d.qvel[bv:bv + 3] = (p - d.qpos[bq:bq + 3]) / DT if name != 'melon' or whole else 0; d.qpos[bq:bq + 3] = p; d.qpos[bq + 3:bq + 7] = [math.cos(an / 2), -math.sin(an / 2), 0, 0]; d.qvel[bv + 3:bv + 6] = 0; held = True
            if u > .55: whole = True; m.geom_contype[gid] = 1; m.geom_conaffinity[gid] = 1
        else:
            if held or s == 0:
                piv, Lc = pv, L; held = False; start = None
                if s == 0 or now - rel > .01:                   # already falling when the film starts
                    th, w = BACK, 0.; 
                    for _ in range(int((now - rel) / .0005)): w -= 9.81 / L * math.sin(th) * .0005; th += w * .0005
                    d.qpos[bq:bq + 3] = [pv[0], pv[1] - L * math.sin(th), pv[2] - L * math.cos(th)]; d.qvel[bv:bv + 3] = [0, -w * L * math.cos(th), w * L * math.sin(th)]
                    d.qpos[bq + 3:bq + 7] = [math.cos(th / 2), -math.sin(th / 2), 0, 0]
                else: d.qvel[bv:bv + 6] = 0
            v = d.qpos[bq:bq + 3] - piv; D = np.linalg.norm(v); u = v / D                 # the chain: a stiff one-way spring along itself
            vr = d.qvel[bv:bv + 3] @ u; f = max(0., 4e5 * (D - Lc) + 9e3 * vr) if D > Lc else 0.; d.xfrc_applied[bid, :3] = -f * u
            ax = np.zeros(4); mujoco.mju_mat2Quat(ax, d.xmat[bid]); up = d.xmat[bid].reshape(3, 3)[:, 2]; I = .4 * t['kg'] * t['r'] ** 2
            d.xfrc_applied[bid, 3:] = I * (120 * np.cross(up, -u) - 9 * d.qvel[bv + 3:bv + 6])    # it hangs the right way up
        if name == 'melon' and not whole: d.qpos[bq:bq + 3] = piv + (d.qpos[bq:bq + 3] - piv)
        mujoco.mj_step(m, d)
        # mortar: a joint pulled past its strength is gone
        ne = d.ne
        if ne:
            f = d.efc_force[:ne]; ids = d.efc_id[:ne]; mag = np.zeros(len(eq)); np.add.at(mag, ids, np.abs(f)); worn += np.clip(mag / strength - .30, 0, 1) * DT * WEAR; d.eq_active[(mag > strength * np.maximum(1 - worn, .12)) & (d.eq_active > 0)] = 0
        if name == 'melon' and whole and abs(now - hit) < .4:
            J = 0.
            for c in range(d.ncon):
                if gid in d.contact[c].geom:
                    cf = np.zeros(6); mujoco.mj_contactForce(m, d, c, cf); J += cf[0] * DT
            if not hasattr(run, 'J') or run.J[0] != (id(d), k): run.J = [(id(d), k), 0.]
            run.J[1] += J
            if run.J[1] > 650:                                 # it takes this much push, then it is pieces: they keep its speed, and fan out
                whole = False; m.geom_contype[gid] = 0; m.geom_conaffinity[gid] = 0; P, V = d.qpos[bq:bq + 3].copy(), d.qvel[bv:bv + 3].copy(); hitlog.append((now, k, *P))
                for c in range(k * NCH, (k + 1) * NCH):
                    o = q.normal(size=3); o *= t['r'] * .72 / np.linalg.norm(o); a, bb = cq[c], cv_[c]; d.qpos[a:a + 3] = P + o; r4 = q.normal(size=4); d.qpos[a + 3:a + 7] = r4 / np.linalg.norm(r4)
                    d.qvel[bb:bb + 3] = V * .25 + o / t['r'] * q.uniform(1.2, 3.6) + [0, -1.2, 1.0]; d.qvel[bb + 3:bb + 6] = q.normal(size=3) * 7
        if s % int(round(1 / fps / DT / 1)) == 0 or True:
            if now * fps >= len(F) + phase:
                Q = d.qpos.reshape(-1, 7).copy(); F.append(Q); P = d.qpos[q0[:, None] + np.arange(3)]
                gone = (np.abs(P[:, 1]) > .5) | (P[:, 2] < np.array([z for _, z, _ in rows]) - BZ * 1.5); wt = np.array([w for _, _, w in rows]); opened.append((gone * wt).sum() / wt.sum()); vis.append((whole, *piv, Lc))
    if log: print(name, 'open after each swing:', [round(float(opened[min(len(opened) - 1, int((LEAD + (k + 1) * per - .15) * fps))]) * 100) for k in range(swings)], flush=True)
    return dict(pose=np.array(F, np.float32), open=np.array(opened, np.float32), vis=np.array(vis, np.float32), hits=np.array(hitlog, np.float32).reshape(-1, 5), rows=np.array(rows, np.float32), chunk=np.array([m.geom_size[m.body_geomadr[c]] for c in cid], np.float32))


if __name__ == '__main__':
    a = sys.argv; g = lambda k, v: type(v)(a[a.index(k) + 1]) if k in a else v; o = {}
    for nm in (g('--only', '') or 'steel,rubber,jelly,melon').split(','):
        for k, v in run(nm, g('--spb', 60 / 110), g('--swings', 9), g('--mortar', 9000.)).items(): o[f'{nm}_{k}'] = v
    if not a[1].startswith('--'): np.savez_compressed(a[1], **o)
