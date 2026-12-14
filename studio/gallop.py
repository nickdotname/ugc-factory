"""A running four-legged animal as a filled silhouette, for the motion illusion (studio/illusion_video.py, kind 'motion').

    mask = gallop.mask(name, phase, w, h, cx, cy, scale)      # h x w bool, the animal facing right at gallop phase 0..1

A small rig, not a drawing: a spine between shoulder and hip that stretches and arches through the stride, a chest and a
hip mass with a tucked belly, four two-joint legs with thick tapered limbs and paws, a neck, a head with a muzzle and
ears, a tail. The stride is a gallop: at phase 0 the animal is stretched out in the air (forelegs reaching forward, hind
legs trailing), at 0.5 it is gathered (hind legs swung under, forelegs folded back, back arched); the left and right leg
of a pair are a little apart in time, and a leg folds while it swings forward. Everything is filled shapes joined and
then rounded off, so limbs are never thinner than a stroke of the field they are shown in.
"""
import math
import numpy as np, cv2

TAU = 2 * math.pi

# name: proportions in units of U (150 px at scale 1)
RIG = {
    #          body  chest  hip   leg   neck  n.ang  head          ear        tail
    'dog':   dict(body=1.55, chest=.50, hip=.40, leg=1.00, neck=.62, nang=42, head=(.40, .27), muzzle=.42, ear='flop', tail='up', limb=1.0),
    'wolf':  dict(body=1.65, chest=.54, hip=.42, leg=1.08, neck=.60, nang=30, head=(.42, .28), muzzle=.50, ear='point', tail='brush', limb=1.05),
    'fox':   dict(body=1.50, chest=.42, hip=.36, leg=.88, neck=.50, nang=32, head=(.36, .24), muzzle=.46, ear='big', tail='brush', limb=.85),
    'cat':   dict(body=1.45, chest=.42, hip=.40, leg=.86, neck=.38, nang=28, head=(.34, .30), muzzle=.18, ear='point', tail='long', limb=.9),
    'horse': dict(body=1.70, chest=.60, hip=.58, leg=1.42, neck=1.05, nang=48, head=(.50, .26), muzzle=.50, ear='point', tail='flow', limb=1.05),
    'deer':  dict(body=1.50, chest=.48, hip=.46, leg=1.40, neck=.95, nang=58, head=(.38, .23), muzzle=.36, ear='antler', tail='nub', limb=.8),
}
NAMES = list(RIG)


def _capsule(m, p, q, rp, rq):
    """A filled tapered limb from p (radius rp) to q (radius rq)."""
    (px, py), (qx, qy) = p, q
    dx, dy = qx - px, qy - py; n = math.hypot(dx, dy) or 1.0; nx, ny = -dy / n, dx / n
    cv2.fillConvexPoly(m, np.array([[px + nx * rp, py + ny * rp], [qx + nx * rq, qy + ny * rq],
                                    [qx - nx * rq, qy - ny * rq], [px - nx * rp, py - ny * rp]], np.int32), 255)
    cv2.circle(m, (int(px), int(py)), max(1, int(rp)), 255, -1); cv2.circle(m, (int(qx), int(qy)), max(1, int(rq)), 255, -1)


def pose(name, phase, cx, cy, scale=1.0):
    """The joints of the rig at this phase (for tests and for drawing): a dict of points and radii."""
    A = RIG[name]; U = 150.0 * scale
    ext = 0.5 + 0.5 * math.cos(TAU * phase)                 # 1 stretched out in the air, 0 gathered
    L = A['body'] * U * (0.80 + 0.20 * ext)                 # the spine stretches and shortens
    lift = -0.13 * U * math.sin(TAU * (phase + 0.10))       # the body rises and falls once a stride
    pitch = 0.11 * math.sin(TAU * (phase + 0.30))           # and rocks nose-up / nose-down
    c, s = math.cos(pitch), math.sin(pitch)
    S = (cx + L / 2 * c, cy + lift - L / 2 * s)             # shoulder (front)
    Hp = (cx - L / 2 * c, cy + lift + L / 2 * s)            # hip (back)
    return dict(A=A, U=U, ext=ext, S=S, H=Hp, pitch=pitch)


def mask(name, phase, w, h, cx, cy, scale=1.0, soft=True):
    P = pose(name, phase, cx, cy, scale); A, U, ext, S, Hp = P['A'], P['U'], P['ext'], P['S'], P['H']
    m = np.zeros((h, w), np.uint8)
    rc, rh = A['chest'] * U, A['hip'] * U; lw = A['limb']
    # torso: chest and hip masses, a back that arches when gathered, a belly tucked up behind the ribs
    mx, my = (S[0] + Hp[0]) / 2, (S[1] + Hp[1]) / 2; arch = (1 - ext) * 0.20 * U
    cv2.circle(m, (int(S[0]), int(S[1])), int(rc), 255, -1); cv2.circle(m, (int(Hp[0]), int(Hp[1])), int(rh), 255, -1)
    cv2.fillPoly(m, [np.array([[S[0], S[1] - rc], [mx, my - (rc + rh) / 2 * 0.92 - arch], [Hp[0], Hp[1] - rh],
                               [Hp[0], Hp[1] + rh * 0.92], [mx - 0.1 * U, my + rh * 0.55 - arch * 0.5], [S[0], S[1] + rc]], np.int32)], 255)

    def leg(o, a1, a2, l1, l2, r0, r1, r2):
        k = (o[0] + l1 * math.sin(a1), o[1] + l1 * math.cos(a1))
        f = (k[0] + l2 * math.sin(a2), k[1] + l2 * math.cos(a2))
        _capsule(m, o, k, r0, r1); _capsule(m, k, f, r1, r2)
        _capsule(m, f, (f[0] + 0.16 * U * lw, f[1] + 0.02 * U), r2 * 1.05, r2 * 0.9)          # paw / hoof, pointing forward

    ll = A['leg'] * U
    for off, shade in ((0.0, 1.0), (0.07, 1.0)):                                # the two legs of a pair, a little apart in time
        t = TAU * (phase + off)
        # foreleg: reaches forward when stretched (phase 0), sweeps back under the chest, folds at the wrist as it recovers
        af = math.radians(52) * math.cos(t) + math.radians(6)
        fold = max(0.0, -math.sin(t))                                           # recovering (swinging forward)
        o = (S[0] + 0.05 * U, S[1] + rc * 0.45)
        leg(o, af, af - math.radians(8 + 78 * fold), ll * 0.50, ll * (0.52 - 0.10 * fold), 0.20 * U * lw, 0.125 * U * lw, 0.085 * U * lw)
        # hind leg: trails behind when stretched, swings under the belly when gathered; thigh forward, shank back (the hock)
        ah = -math.radians(50) * math.cos(t + 0.25) + math.radians(4)
        foldh = max(0.0, math.sin(t + 0.25))
        o = (Hp[0] - 0.02 * U, Hp[1] + rh * 0.35)
        leg(o, ah + math.radians(24), ah - math.radians(22 + 60 * foldh), ll * 0.48, ll * (0.58 - 0.12 * foldh), 0.26 * U * lw, 0.14 * U * lw, 0.085 * U * lw)

    # neck and head: the head stays steadier than the body and reaches forward when stretched out
    na = math.radians(A['nang'] - 14 * ext + 6 * math.sin(TAU * (phase + 0.3)))
    nb = (S[0] + rc * 0.30, S[1] - rc * 0.45); nl = A['neck'] * U
    hd = (nb[0] + nl * math.cos(na), nb[1] - nl * math.sin(na))
    hl, hh = A['head'][0] * U, A['head'][1] * U
    _capsule(m, nb, hd, rc * 0.78, hh * 0.92)
    ha = math.radians(-16 + 10 * ext)                                           # head tilt (nose a little down)
    cv2.ellipse(m, (int(hd[0]), int(hd[1])), (int(hl * 0.62), int(hh)), math.degrees(-ha), 0, 360, 255, -1)
    mz = (hd[0] + (hl * 0.5 + A['muzzle'] * U) * math.cos(ha), hd[1] - (hl * 0.5 + A['muzzle'] * U) * math.sin(ha))
    _capsule(m, (hd[0] + hl * 0.2 * math.cos(ha), hd[1] - hl * 0.2 * math.sin(ha) + hh * 0.15), mz, hh * 0.72, hh * 0.42)
    ear = A['ear']; ex, ey = hd[0] - hl * 0.30, hd[1] - hh * 0.75
    if ear == 'flop':                                                           # a dog's ear, streaming back
        _capsule(m, (ex, ey + 0.05 * U), (ex - 0.34 * U, ey + (0.10 - 0.16 * ext) * U), 0.13 * U, 0.08 * U)
    elif ear in ('point', 'big'):
        e = 0.34 * U if ear == 'point' else 0.50 * U
        cv2.fillPoly(m, [np.array([[ex - 0.14 * U, ey + 0.10 * U], [ex - 0.10 * U, ey - e], [ex + 0.16 * U, ey + 0.06 * U]], np.int32)], 255)
    else:                                                                       # antlers: two branched beams
        for sx in (-0.12, 0.10):
            b0 = (ex + sx * U, ey); b1 = (b0[0] - 0.20 * U, b0[1] - 0.62 * U)
            _capsule(m, b0, b1, 0.055 * U, 0.04 * U)
            _capsule(m, ((b0[0] + b1[0]) / 2, (b0[1] + b1[1]) / 2), (b0[0] + 0.12 * U, b0[1] - 0.52 * U), 0.045 * U, 0.035 * U)
            _capsule(m, b1, (b1[0] + 0.20 * U, b1[1] - 0.20 * U), 0.04 * U, 0.03 * U)
    # tail: streams behind, lifting and falling with the stride
    tb = (Hp[0] - rh * 0.78, Hp[1] - rh * 0.42); wv = math.sin(TAU * (phase + 0.15)); tail = A['tail']
    if tail == 'up':
        p1 = (tb[0] - 0.42 * U, tb[1] - (0.34 + 0.14 * wv) * U); p2 = (p1[0] - 0.30 * U, p1[1] - (0.26 + 0.12 * wv) * U)
        _capsule(m, tb, p1, 0.12 * U, 0.09 * U); _capsule(m, p1, p2, 0.09 * U, 0.05 * U)
    elif tail == 'brush':
        p1 = (tb[0] - 0.55 * U, tb[1] + (0.06 + 0.10 * wv) * U); p2 = (p1[0] - 0.55 * U, p1[1] + (0.10 + 0.14 * wv) * U)
        _capsule(m, tb, p1, 0.13 * U, 0.20 * U); _capsule(m, p1, p2, 0.20 * U, 0.07 * U)
    elif tail == 'long':
        p1 = (tb[0] - 0.55 * U, tb[1] - (0.02 + 0.10 * wv) * U); p2 = (p1[0] - 0.50 * U, p1[1] - (0.22 - 0.16 * wv) * U)
        p3 = (p2[0] - 0.30 * U, p2[1] - (0.26 + 0.10 * wv) * U)
        _capsule(m, tb, p1, 0.10 * U, 0.085 * U); _capsule(m, p1, p2, 0.085 * U, 0.075 * U); _capsule(m, p2, p3, 0.075 * U, 0.06 * U)
    elif tail == 'flow':
        p1 = (tb[0] - 0.50 * U, tb[1] - (0.10 + 0.10 * wv) * U); p2 = (p1[0] - 0.55 * U, p1[1] + (0.30 + 0.16 * wv) * U)
        p3 = (p2[0] - 0.30 * U, p2[1] + (0.42 + 0.10 * wv) * U)
        _capsule(m, tb, p1, 0.13 * U, 0.17 * U); _capsule(m, p1, p2, 0.17 * U, 0.19 * U); _capsule(m, p2, p3, 0.19 * U, 0.07 * U)
        nm = ((nb[0] + hd[0]) / 2 - 0.16 * U, (nb[1] + hd[1]) / 2 - 0.10 * U)       # and a mane along the neck
        _capsule(m, (nb[0] - 0.22 * U, nb[1] - 0.05 * U), nm, 0.16 * U, 0.14 * U); _capsule(m, nm, (hd[0] - 0.22 * U, hd[1] - 0.20 * U), 0.14 * U, 0.08 * U)
    else:
        _capsule(m, tb, (tb[0] - 0.20 * U, tb[1] - 0.16 * U), 0.10 * U, 0.07 * U)
    if soft:                                                                    # round the joins off into one body
        k = max(3, int(0.07 * U) | 1)
        m = cv2.GaussianBlur(m, (0, 0), k / 2.0)
    return m > 120
