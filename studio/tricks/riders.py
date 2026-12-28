"""The two of them (red Santa hat, blue elf hat: characters, nobody's likeness), their handcar and the tortoise."""
import math
import numpy as np
import filmset as G
from filmset import T, Sc, Rx, Ry, Rz, rod, nrm, lin, hexc, v3
SKIN, FUR, INK, CHEEK, NOSE = hexc('eab58e'), hexc('ece6da'), hexc('15151d'), hexc('ff9a86'), hexc('f7b596')
WHO = dict(red=dict(hat=hexc('e0281f'), shirt=hexc('d8352a'), legs=hexc('2c3354'), boot=hexc('4a2a1c'), mesh='santa'), blue=dict(hat=hexc('2a86ea'), shirt=hexc('2c74dc'), legs=hexc('5a4632'), boot=hexc('2b2320'), mesh='elf'))


def bend(a, c, l1, l2, out):
    a, c = v3(*a), v3(*c); d = c - a; L = min(np.linalg.norm(d), (l1 + l2) * .999); u = nrm(d); x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = math.sqrt(max(0, l1 * l1 - x * x)); o = v3(*out); o = nrm(o - u * (o @ u)); return a + u * x + o * h, a + u * L


def person(K, M, who, hip=.74, lean=0., twist=0., hands=None, feet=None, nod=0., look=0., tilt=0., mouth=0., blink=0., flap=0., scarf=False, wrap=None, sweat=0., scowl=0.):
    """Feet round the origin, facing -z. hands, feet: (left, right) in body coordinates. lean > 0 is forward. flap: the hat's tip thrown back."""
    w = WHO[who]; A = lambda m, L, c, **k: K.add(m, M @ L, c, **k); P = lambda p: (M @ np.r_[p, 1.])[:3]; R = np.linalg.norm(M[:3, 0]); B = T(0, hip, 0) @ Rx(-lean) @ Ry(twist); shirt = wrap or w['shirt']
    def limb(a, b, c, r0, r1, col): K.add('rod', rod(P(a), P(b), r0 * R), col); K.add('rod', rod(P(b), P(c), r1 * R), col); [K.add('bead', T(P(q)) @ Sc(r * 1.03 * R), col) for q, r in ((a, r0), (b, (r0 + r1) / 2), (c, r1))]
    A('ball', B @ T(0, .02, 0) @ Sc(.235, .20, .20), w['legs']); A('ball', B @ T(0, .27, 0) @ Sc(.255, .33, .215), shirt, rough=.9); A('ball', B @ T(0, .44, 0) @ Sc(.235, .17, .185), shirt, rough=.9)
    A('ring', B @ T(0, .10, 0) @ Rx(math.pi / 2) @ Sc(.235, .20, .22), INK)
    for s, f in zip((-1, 1), feet or ((-.15, 0, 0), (.15, 0, 0))): h = v3(s * .125, hip - .02, 0); k, f_ = bend(h, v3(*f) + v3(0, .10, 0), .37, .37, (s * .15, 0, -1)); limb(h, k, f_, .105, .085, w['legs']); A('ball', T(f_[0], f_[1] - .025, f_[2] - .06) @ Sc(.10, .085, .175), w['boot'], rough=.5)
    for s, hd in zip((-1, 1), hands or ((-.30, hip + .02, -.10), (.30, hip + .02, -.10))): sh = (B @ np.array([s * .245, .47, 0, 1]))[:3]; e, h_ = bend(sh, hd, .30, .30, (s * 1., -.8, .35)); limb(sh, e, h_, .082, .066, shirt); A('ball', T(h_) @ Sc(.088), hexc('f2ead8') if scarf else SKIN)
    H = B @ T(0, .60, -.01) @ Rx(lean * .75 - nod) @ Ry(look) @ Rz(tilt) @ T(0, .30, 0); r = .335; A('ball', H @ Sc(r, r * .95, r * .97), SKIN, rim=.6, rough=.65)
    for s in (-1, 1):
        A('ball', H @ T(s * r * .37, r * .05, -r * .885) @ Sc(.046, .062 * (1 - .9 * blink) + .004, .035), INK, rough=.12); A('bead', H @ T(s * r * .37 + .014, r * .05 + .022, -r * .885 - .031) @ Sc(.013 * (1 - blink)), (1, 1, 1), emit=.6); A('ball', H @ T(s * r * .62, -r * .24, -r * .73) @ Sc(.062, .042, .03), CHEEK); A('ball', H @ T(s * r * .98, -.02, .02) @ Sc(.05, .075, .05), SKIN)
        A('rod', H @ G.S.rod((s * r * .20, r * .30 + .03 * mouth - .035 * scowl, -r * .93), (s * r * .54, r * .30 - .03 + .02 * mouth + .035 * scowl, -r * .82), .015), hexc('3a2418'))
    A('ball', H @ T(0, -r * .14, -r * 1.0) @ Sc(.048, .042, .045), NOSE); A('ball', H @ T(0, -r * .46, -r * .845) @ Sc(.052 + .022 * mouth, .014 + .055 * mouth, .03), hexc('5a1c1c'))
    C = H @ Rx(.10 + flap * .55); K.add(w['mesh'], M @ C @ Sc(r * 1.06, r * 1.06 * (1 - .12 * flap), r * 1.06), w['hat'], rough=.9); A('rim', C @ T(0, r * .56, 0) @ Rx(math.pi / 2) @ Sc(r * .89, r * .89, r * .95), FUR, rough=1.)
    tip = v3(1.75 * .68 ** 1.25 * 1.35, .58 + 1.35 * math.sin(.60 * math.pi) - .55 * .45 ** 1.4 * 2, .12) if who == 'red' else v3(.26, 2.53, .10); A('ball', C @ T(tip * v3(1, 1 - .12 * flap, 1) * r * 1.06) @ Sc(r * .26), FUR if who == 'red' else hexc('ffd24a'), rough=1.)
    if scarf: A('rim', B @ T(0, .60, -.01) @ Rx(math.pi / 2) @ Sc(.17, .17, .30), hexc('ffd24a') if who == 'blue' else hexc('f4efe2'), rough=1.)
    for j in range(3):                                                                          # sweat, thrown back
        u = (sweat * 1.7 + j / 3) % 1
        if sweat: A('bead', H @ T((-1) ** j * r * (.9 + .5 * u), r * (.5 + .9 * u - 1.2 * u * u), r * (.2 + 2.2 * u)) @ Sc(.030 * (1 - u)), hexc('bfe6ff'), emit=.3)
    return P((H @ np.array([0, 0, 0, 1.]))[:3])


def handcar(K, phase, roll_, speed=1., t=0., scared=0.):
    """Rolling along +x, wheels on y = 0. One stroke a beat: an end of the lever is at its lowest exactly on the beat."""
    red, brass, wood, dark, cream = hexc('c62a20'), hexc('e6a93a'), hexc('a9683a'), hexc('23222c'), hexc('f3e6cb'); A = K.add; jolt = .018 * math.exp(-7 * (phase % 1)); D = T(0, jolt, 0)
    for z in (-.34, 0, .34): A('slab', D @ T(0, .60, z) @ Sc(2.72, .10, .325), wood, kind=3)
    for z in (-.53, .53): A('slab', D @ T(0, .50, z) @ Sc(2.78, .17, .09), red, rough=.35); [A('bead', D @ T(x, .50, z * 1.09) @ Sc(.028), brass, rough=.2) for x in np.linspace(-1.25, 1.25, 9)]
    for x in (-1.40, 1.40): A('slab', D @ T(x, .50, 0) @ Sc(.10, .19, 1.14), red, rough=.35)
    for x in (-.88, .88):
        A('rod', rod((x, .31, -.60), (x, .31, .60), .035), dark)
        for z in (-.50, .50):
            W = T(x, .31, z) @ Rz(-roll_); A('ring', W @ Sc(.285, .285, .62), hexc('58606e'), rough=.25); A('disc', W @ Rx(math.pi / 2) @ T(0, -.05, 0) @ Sc(.085, .10, .085), brass, rough=.25); [A('rod', W @ G.S.rod((0, 0, 0), (.27 * math.cos(a), .27 * math.sin(a), 0), .021), red, rough=.4) for a in np.arange(6) * math.pi / 3]
    for z in (-.15, .15): [A('rod', D @ rod((x, .65, z), (0, 1.36, z * .7), .038), red, rough=.35) for x in (-.34, .34)]
    A('rod', D @ rod((0, 1.36, -.2), (0, 1.36, .2), .06), brass, rough=.2); ang = .36 * math.cos(math.pi * phase); L = D @ T(0, 1.36, 0) @ Rz(-ang); A('rod', L @ rod((-.84, 0, 0), (.84, 0, 0), .042), dark, rough=.3); ends = []
    for s in (-1, 1): A('rod', L @ rod((s * .82, 0, -.38), (s * .82, 0, .38), .034), cream, rough=.5); ends.append((L @ np.array([s * .82, 0, 0, 1.]))[:3])
    A('rod', D @ rod((0, .66, 0), (.34 * math.sin(ang), 1.36, 0), .026), brass, rough=.2)
    A('disc', D @ T(1.30, .66, .38) @ Sc(.09, .05, .09), dark); A('can', D @ T(1.30, .71, .38) @ Sc(.07, .15, .07), hexc('ffd890'), emit=2.2); A('disc', D @ T(1.30, .86, .38) @ Sc(.09, .04, .09), dark)      # a lamp
    A('rod', D @ rod((-1.30, .66, -.40), (-1.30, 2.1, -.40), .018), cream)                                   # a flag
    for j in range(7): y = .05 * math.sin(roll_ * .9 - j * .9) * (j + 1) / 5; A('box', D @ T(-1.37 - .085 * j, 1.98 + y, -.40 + y * .6) @ Sc(.10, .20 * (1 - .05 * j), .012), hexc('ffd24a') if j % 2 == 0 else red)
    heads = []
    for who, s, e in (('red', -1, ends[0]), ('blue', 1, ends[1])):      # each faces the lever
        low = float(np.clip((1.36 - (e[1] - jolt)) / .27, -1, 1)); M = T(s * 1.17, .655 + jolt, 0) @ Ry(math.pi / 2 * (-1 if s < 0 else 1)) @ Sc(.92); ry = (np.linalg.inv(M) @ np.r_[e, 1.])[:3]; hip = .66 - .10 * low; heads.append(person(K, M, who, hip=hip, lean=.30 + .34 * low, hands=(ry + v3(-.24, 0, 0), ry + v3(.24, 0, 0)), feet=((-.17, 0, .10), (.17, 0, -.04)), nod=.10 - .22 * low, look=(-.35 if s < 0 else .35) * (1 + .5 * math.sin(t * 1.3 + s)), mouth=.35 + .45 * max(0, low) + .4 * scared, flap=-.0 + (.5 + .12 * math.sin(roll_ * .8 + s)) * (1 if s < 0 else -.75), scowl=.8, sweat=t * .9 + s if speed > 1.1 else 0., blink=float((t * .43 + s * .3) % 1 < .035)))
    return heads


def tortoise(K, M, t, look=0., scale=1.):
    """Walks as slowly as he likes (his own time, not the beat's)."""
    A = lambda m, L, c, **k: K.add(m, M @ Sc(scale) @ L, c, **k); g, g2, sh, sh2 = hexc('8fae5a'), hexc('a8c46e'), hexc('8a5a2c'), hexc('c48a44'); w = t * 3.4; b = .012 * abs(math.sin(w))
    A('shell', T(0, .20 + b, 0) @ Sc(.40, .40, .32), sh, rough=.45); A('rim', T(0, .205 + b, 0) @ Rx(math.pi / 2) @ Sc(.37, .295, .20), sh2, rough=.6)
    for x, z in ((0, 0), (.21, 0), (-.21, 0), (.11, .16), (-.11, .16), (.11, -.16), (-.11, -.16)): y = .78 * math.sqrt(max(0, 1 - (x / .40) ** 2 - (z / .32) ** 2)); A('ball', T(x, .20 + b + .40 * y, z) @ Rz(-x * 1.9) @ Rx(z * 2.4) @ Sc(.088, .022, .082), sh2, rough=.4)
    for j, (x, z) in enumerate(((.24, .22), (.24, -.22), (-.24, .22), (-.24, -.22))): q = math.sin(w + (0 if j in (0, 3) else math.pi)); l = max(0, math.cos(w + (0 if j in (0, 3) else math.pi))); A('rod', G.S.rod((x, .22, z), (x + .09 * q, .04 + .05 * l, z * 1.15), .066), g); A('ball', T(x + .09 * q, .045 + .05 * l, z * 1.15) @ Sc(.082, .045, .075), g)
    hd = v3(.56, .42 + .02 * math.sin(w * .5), 0); A('rod', G.S.rod((.30, .26, 0), hd, .062), g); H = T(hd) @ Ry(look); A('ball', H @ T(.03, .02, 0) @ Sc(.125, .105, .10), g2); A('ball', H @ T(.10, -.015, 0) @ Sc(.075, .06, .075), g2)
    for s in (-1, 1): A('ball', H @ T(.075, .055, s * .075) @ Sc(.030), INK, rough=.1); A('bead', H @ T(.092, .066, s * .092) @ Sc(.009), (1, 1, 1), emit=.8); A('ball', H @ T(.070, .080, s * .073) @ Sc(.040, .020, .034), g)      # half-shut lids
    A('rod', H @ G.S.rod((.12, -.045, -.05), (.12, -.045, .05), .009), INK); A('post', T(-.38, .20, 0) @ Rz(1.9) @ Sc(.045, .13, .04), g)
