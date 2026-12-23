"""The runners' joints at a time: a run cycle of two steps to two beats, with the acting laid over it. Numbers only; the pictures are GLSL."""
import math
import numpy as np

def clamp(x, a=0., b=1.): return a if x < a else b if x > b else x
def ss(a, b, x): x = clamp((x - a) / (b - a)); return x * x * (3 - 2 * x)
def bump(t, a, b, r=.12): return ss(a, a + r, t) * (1 - ss(b - r, b, t))
def key(t, *ks):
    """Eased between (time, value) keys, held outside."""
    if t <= ks[0][0]: return np.asarray(ks[0][1], float)
    for (a, u), (b, v) in zip(ks, ks[1:]):
        if t < b: return np.asarray(u, float) + (np.asarray(v, float) - np.asarray(u, float)) * ss(a, b, t)
    return np.asarray(ks[-1][1], float)
def rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

THIGH, SHIN, UP, FORE = .37, .37, .30, .29

def ik(a, b, l1, l2, pole):
    """The elbow between shoulder a and hand b (hand pulled in when out of reach)."""
    d = b - a; n = np.linalg.norm(d); m = min(n, l1 + l2 - .01); d = d / max(n, 1e-6); b = a + d * m; c = clamp((l1 * l1 + m * m - l2 * l2) / (2 * l1 * m), -1, 1)
    p = pole - d * pole.dot(d); p /= max(np.linalg.norm(p), 1e-6); return a + d * l1 * c + p * l1 * math.sqrt(1 - c * c), b

def runner(ph, x, z, act):
    """ph: the cycle in turns. act: lean, twist, hop, jump, flip (turns), yaw, arms (None or two targets from the chest with weights), look, nod, tilt, squash."""
    g = act.get; A = 2 * math.pi * ph; st = g('stride', 1.); legs = []
    for s in (0, 1):
        f = A + math.pi * s; th = .30 + .92 * st * math.sin(f); kn = .22 + 1.45 * st * (.5 + .5 * math.cos(f + .25)) ** 1.5; tk = g('tuck', 0.); th = th * (1 - tk) + 1.5 * tk; kn = kn * (1 - tk) + 1.9 * tk; sp = g('split', 0.)
        th = th * (1 - sp) + (1.15 if s else -.75) * sp; kn = kn * (1 - sp) + (.25 if s else .5) * sp
        k = np.array([0, -THIGH * math.cos(th), THIGH * math.sin(th)]); a = th - kn; an = k + np.array([0, -SHIN * math.cos(a), SHIN * math.sin(a)]); toe = a * .75 + .1; legs.append((k, an, np.array([0, math.sin(toe), math.cos(toe)])))
    low = min(l[1][1] - .12 + min(0, l[2][1]) * .12 for l in legs); y = -low + g('hop', .07) * abs(math.sin(A + .5)) + g('jump', 0.)
    pel = np.array([x, y, z]); lean = g('lean', .2); tw = .34 * math.sin(A) * st; yaw = g('yaw', 0.); B = ry(yaw); fl = g('flip', 0.) * 2 * math.pi
    T = B @ rz(g('bank', 0.)) @ rx(lean) @ ry(-tw * .8); chest = pel + T @ np.array([0, .35, 0]); H = B @ rz(g('tilt', 0.) + .05 * math.sin(A)) @ ry(g('look', 0.)) @ rx(g('nod', .06) + .05 * math.sin(2 * A)); head = chest + T @ np.array([0, .25, .02]) + H @ np.array([0, .36, .02])
    J = [pel, chest, head]
    for s in (0, 1):
        sx = -1 if s == 0 else 1; sh = chest + T @ np.array([sx * .27, .12, 0]); f = A + math.pi * (1 - s) + .2; sw = .95 * math.sin(f) * st; d = T @ np.array([sx * .16, -math.cos(sw * .9), math.sin(sw)]); d /= np.linalg.norm(d); el = sh + d * UP; bend = 1.35 + .3 * math.sin(f); fw = T @ np.array([-sx * .22, -math.cos(sw + bend), math.sin(sw + bend)]); fw /= np.linalg.norm(fw); ha = el + fw * FORE
        tgt = (g('arms') or (None, None))[s]
        if tgt is not None:
            w, q, pole = tgt; h2 = chest + T @ np.asarray(q, float) if not (len(q) > 3) else np.asarray(q[:3], float); h2 = ha + (h2 - ha) * w; el, ha = ik(sh, h2, UP, FORE, np.asarray(pole, float) * w + (el - sh) * (1 - w) * 3)
        J += [sh, el, ha]
    F = []
    for s in (0, 1):
        hp = pel + B @ np.array([(-1 if s == 0 else 1) * .125, 0, 0]); k, a, t = legs[s]; J += [hp, hp + B @ k, hp + B @ a]; F.append(B @ t)
    if fl:                                                    # head over heels, round the middle of the body
        R = rx(fl); c = pel + np.array([0, .3, 0]); J = [c + R @ (j - c) for j in J]; F = [R @ f for f in F]; T = R @ T; H = R @ H
    return np.array(J), H, T, np.array(F)

def curls(t, n=24):
    """Dylan's hair: balls over the skull that bounce a little late."""
    out = []; k = 0
    for i in range(n):
        u = 1 - (i + .5) / n * 1.36; a = i * 2.39996 + .5; r = math.sqrt(max(0, 1 - u * u)); v = np.array([r * math.sin(a), u, r * math.cos(a)])
        if v[2] > .55 and v[1] < .45: v = np.array([v[0] * 1.25, .5 + .1 * (i % 2), .72])      # none over the eyes
        b = .022 * math.sin(t * 14.24 - 1.1 + i * .3); p = np.array([v[0] * .37, .13 + v[1] * .36 + b, -.045 + v[2] * .33]); out.append((*p, .102 + .03 * ((i * 7) % 5) / 4))
    return np.array(out, 'f4')
