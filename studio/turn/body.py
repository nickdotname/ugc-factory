"""The person in the turn films: sixteen joints for common.glsl's person(), from a few plain numbers. Metres, y up."""
import numpy as np

TH, SH, UA, FA = .43, .42, .28, .26
V = lambda *a: np.array(a, 'f8')


def ik(a, c, l1, l2, pole):
    """The joint between a and c for two bones, bent towards `pole`; c is pulled in when it is out of reach."""
    d = c - a; n = np.linalg.norm(d) + 1e-9; r = min(n, (l1 + l2) * .999); u = d / n; c = a + u * r
    x = (l1 * l1 - l2 * l2 + r * r) / (2 * r); h = np.sqrt(max(l1 * l1 - x * x, 0)); p = pole - u * np.dot(pole, u); p /= np.linalg.norm(p) + 1e-9
    return a + u * x + p * h, c


def pose(hip, yaw=0.0, lean=0.0, feet=None, hands=None, nod=0.0, side=0.0, twist=0.0):
    """hip (x, y, z); yaw: 0 looks at -z, pi/2 at +x. lean and nod in radians, forwards. feet and hands: (left, right) in the world, None = hanging."""
    hip = np.asarray(hip, 'f8'); f = V(np.sin(yaw), 0, -np.cos(yaw)); r = V(np.cos(yaw), 0, np.sin(yaw)); up = V(0, 1, 0)
    t = up * np.cos(lean) + f * np.sin(lean) + r * side; t /= np.linalg.norm(t); fr = f * np.cos(twist) + r * np.sin(twist); rr = r * np.cos(twist) - f * np.sin(twist)
    chest, neck = hip + t * .33, hip + t * .50; h = t * np.cos(nod) + (fr * np.cos(lean) - up * np.sin(lean)) * np.sin(nod); head = neck + h * .17 + fr * .015
    J = [hip, chest, neck, head]
    hands = hands or (None, None); feet = feet or (hip - up * (hip[1] - .08) - r * .1, hip - up * (hip[1] - .08) + r * .1)
    for s, hd in zip((-1, 1), hands):
        sh = hip + t * .45 + rr * .175 * s; hd = sh - up * .5 + fr * .06 + rr * .05 * s if hd is None else np.asarray(hd, 'f8')
        e, hd = ik(sh, hd, UA, FA, -up * .8 - fr * .5 + rr * .5 * s); J += [sh, e, hd]
    for s, ft in zip((-1, 1), feet):
        hp = hip + r * .09 * s - up * .02; k, ft = ik(hp, np.asarray(ft, 'f8'), TH, SH, f + up * .3 + r * .12 * s); J += [hp, k, ft]
    return np.array(J), f


def walk(p0, p1, u, yaw, steps=4, lean=.06):
    """Part-way (u 0..1) along a straight walk."""
    p0, p1 = np.asarray(p0, 'f8'), np.asarray(p1, 'f8'); a = u * steps * np.pi; w = min(1, u * 6, (1 - u) * 6); p = p0 + (p1 - p0) * u; f = V(np.sin(yaw), 0, -np.cos(yaw)); r = V(np.cos(yaw), 0, np.sin(yaw))
    hip = p + V(0, .90 + .018 * np.cos(2 * a) * w, 0); ft = []
    for s, ph in ((-1, 0), (1, np.pi)): ft.append(p + r * .09 * s + f * .26 * np.sin(a + ph) * w + V(0, .08 + .10 * max(0, np.cos(a + ph)) * w, 0))
    hd = [hip + r * .25 * s + V(0, -.02, 0) + f * (.05 - .20 * np.sin(a + ph) * w) for s, ph in ((-1, 0), (1, np.pi))]
    return pose(hip, yaw, lean, ft, hd, .05, twist=.10 * np.sin(a) * w)


def mix(a, b, u):
    u = min(max(u, 0), 1); u = u * u * (3 - 2 * u); return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
