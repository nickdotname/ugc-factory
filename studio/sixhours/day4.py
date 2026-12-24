"""Day 4: everyone's hands are having their own conversations. One function a shot (named in episodes.py): f(c) -> a float picture.
c: t since the shot began, d its length, T the film's clock, w(word) seconds since he says it (negative before), pulse(fall) 1 on a beat,
near(k) which beat. The hands of strangers talk; HIS stay out of sight until `out`."""
from .art import *

P = PEOPLE; MAN, LADY, CUT, OLD, TEEN, AUNT, BARBER, GRAN = (P[n] for n in ('man', 'lady', 'cut', 'old', 'teen', 'aunt', 'barber', 'gran'))
TOMATO, TEAL, ROSE, AMBER, SKY, MUST, MINT = ['#F0563A', '#F7803C', '#FBB040'], ['#0F8790', '#17A29C', '#45BFAE'], ['#DE7F99', '#EC9FAE', '#F6C4BE'], ['#A8481F', '#C4642A', '#DD8638'], ['#6FBAD2', '#93CEDC', '#BFE3E0'], ['#E9A72C', '#F3BD45', '#F8D272'], ['#7CC8A4', '#9DD8B4', '#C4E8C8']
hin = lambda t, a, d=.25: back(ramp(t, a, a + d))


def hole(p, *a): p.box(*a); p.c.set_operator(k.cairo.OPERATOR_CLEAR); p.c.fill_preserve(); p.c.set_operator(k.cairo.OPERATOR_OVER); p.line(INK, 11)


def coach(p, t, wall='#F6E3B4', low='#2F8F83'):
    """A bus: what is outside the windows is the air itself."""
    p.box(-300, -300, 1700, 1500).fill(wall); p.box(-300, 1130, 1700, 1500).fill(low); p.poly([(-300, 1130), (1400, 1130)], False).line(INK, 11)
    for i in range(3): hole(p, -120 + i * 452, 380, 400, 560, 60)
    p.box(-300, 250, 1700, 26).both('#D9432F', INK, 9)
    for i in range(5):
        x = 90 + i * 225; a = 7 * sin(t * 1.9 + i * .4)
        with p.at(x, 262, a): p.poly([(0, 0), (0, 92)], False).line(INK, 20); p.poly([(0, 0), (0, 92)], False).line('#B5652B', 8); p.oval(0, 128, 34, 34).line(INK, 24); p.oval(0, 128, 34, 34).line(CREAM, 10)
    for i in range(3): box(p, -60 + i * 420, 1010, 360, 900, '#D9432F', 70)


def talkers(p, t, x, y, s, c, seed, a=(-250, -120), b=(250, -90), look=None, mood=.2, big=.62, near=(0, 0)):
    """Somebody whose hands are busy: the owner stares ahead, mouth shut."""
    person(p, t, x, y, s, c, seed=seed, look=near)
    for i, (dx, dy) in enumerate((a, b)):
        sg = -1 if dx < 0 else 1; arm(p, t, (x + sg * 190 * s, y + 330 * s), (x + dx * s, y + dy * s), 92 * s, c['coat'], sg * 70 * s, s=big, rot=(12 * sg if look is None else 14 * (-1 if x > 540 else 1)) + 5 * sin(t * 2.7 + seed + i), flip=sg, c=c['skin'], pose='chat', open_=chat(t, seed + i * 1.7), mood=mood, look=look or (-sg, 0), seed=seed + i)


def bus(c):
    s = Shot(c.T, c.u, 1.02 + .07 * c.u); t = c.T; coach(s.place, t)
    f = s.figs; talkers(f, t, 90, 850, .92, MAN, 1, (-60, -500), (330, -300), (1, .25), big=.74); talkers(f, t, 990, 850, .92, LADY, 4, (-330, -400), (90, -560), (-1, .25), big=.74)
    person(f, t, 540, 850, 1.05, HIM, look=(.5 * sin(t * 1.5), -.2), lid=.2, wide=.2 + .8 * (c.w('hours') > -.1)); cup(f, t, 540, 1350, 1.1, 3 * sin(t * 2))
    q = hin(c.t, c.w0('six') - .05)
    if q > 0:
        with s.front.at(540, 440, -4, q): title(s.front, '6 HOURS', 0, 0, 176, '#FFD84A')
    return s.done(TOMATO)


def four(c):
    s = Shot(c.T, c.u, 1 + .10 * c.u); t = c.T; f = s.figs; person(f, t, 540, 1090, 2.05, HIM, wide=1, lid=.1, look=(-.8 * ease(c.t * 2.5), 0), mood=-.2)
    x = lerp(1400, 985, hin(c.t, .15, .35)); arm(f, t, (1300, 1900), (x, 1130), 150, OLD['coat'], -120, s=1.15, rot=-22, flip=-1, c=OLD['skin'], pose='chat', open_=chat(t, 2), look=(-1, -.3), mood=.4)
    with s.front.at(540, 480, 3, hin(c.t, c.w0('day') - .05)): title(s.front, 'DAY 4', 0, 0, 230, '#FFD84A')
    return s.done(TEAL, wide=95)


def funeral(c):
    s = Shot(c.T, c.u, 1.0 + .08 * c.u, y=-20 * c.u); t = c.T; p = s.place; f = s.figs
    p.box(-300, 1180, 1700, 1200).fill('#8E3B5C'); p.poly([(-300, 1180), (1400, 1180)], False).line(INK, 11)
    box(p, 330, 330, 420, 470, '#E0A92E', 30); box(p, 366, 366, 348, 398, '#9CC3A4', 14); 
    with p: p.box(366, 366, 348, 398, 14).clip(); person(p, t, 540, 570, .72, GRAN, mood=.5, look=(0, .7), lid=.1)
    p.box(366, 366, 348, 398, 14).line(INK, 9)
    for sx in (-1, 1): [arm_lily(p, t, 540 + sx * (330 + 70 * i), 1000 - 60 * i, sx * (8 + 10 * i), i) for i in range(3)]
    box(p, 60, 930, 960, 250, '#B5652B', 60); box(p, 30, 880, 1020, 90, '#D9843A', 44); [box(p, 210 + 300 * i, 1050, 130, 26, '#F2C230', 12, 6) for i in range(3)]
    person(f, t, 80, 1190, .95, AUNT, mood=-.6, look=(.8, .2), seed=2); person(f, t, 1010, 1180, .95, dict(OLD, coat='#3A2E52', shirt=CREAM), mood=-.5, look=(-.8, .2), seed=3)
    q = ease(ramp(c.t, .1, c.w0('tea') + .1)); sip = q * (1 - ease(ramp(c.t, c.w0('grandma') + .1, c.w0('grandma') + .5)))
    person(f, t, 540, 1130, 1.12, HIM, look=(0, .9 * sip), lid=.2 + .3 * sip, wide=1 - q if c.t < 1 else ramp(c.t, c.w0('funeral') - .1, c.w0('funeral') + .1))
    x, y = lerp(700, 560, sip), lerp(1560, 1290, sip); arm(f, t, (760, 1560), (x + 130, y + 80), 105, HIM['coat'], -130, CREAM, s=.62, rot=-38, flip=-1, c=HIM['skin'], pose='fist', face=False, wig=0); cup(f, t, x, y, 1.05, -16 * sip)
    return s.done(ROSE)


def arm_lily(p, t, x, y, a, i):
    with p.at(x, y, a + 4 * sin(t * 1.6 + i)):
        limb(p, [(0, 260), (10, 120), (0, 0)], 15, '#5FA35A', 7)
        for b in (-2.8, -2.2, -1.57, -.95, -.35): shape(p, [(0, 0), (40 * cos(b) - 30 * sin(b), 40 * sin(b) + 30 * cos(b)), (128 * cos(b), 128 * sin(b)), (40 * cos(b) + 30 * sin(b), 40 * sin(b) - 30 * cos(b))], '#FFFDF2', 7)
        p.oval(0, -20, 15, 24).both('#F6B63C', INK, 5)


def tiny(p, t, x, y, s, turn=0., fall=0., look=(0, 0), wide=0., mood=0., walk=0.):
    """All of him, small."""
    with p.at(x, y, turn, s):
        for sx in (-1, 1):
            a = sx * (22 + 26 * fall) + 24 * sin(t * 5 + sx) * fall + 26 * walk * sin(t * 9 + (sx > 0) * pi); r = math.radians(a); kx, ky = sx * 44 + 150 * sin(r), 330 + 150 * cos(r); limb(p, [(sx * 44, 320), (kx, ky), (kx + 90 * sin(r * .4), ky + 150)], 62, '#372C55'); limb(p, [(kx + 90 * sin(r * .4), ky + 158), (kx + 90 * sin(r * .4) + 44 * (1 if walk else sx), ky + 164)], 44, INK, 2)
            if fall: b = math.radians(sx * (78 + 30 * sin(t * 6 + sx * 2))); q = (sx * 100 + 200 * sin(b), 90 - 190 * cos(b)); limb(p, [(sx * 96, 100), (sx * 160, 70), q], 54, HIM['coat']); oval(p, q[0], q[1], 33, 33, HIM['skin'])
            else: limb(p, [(sx * 100, 100), (sx * 162, 210), (sx * 96, 316)], 52, HIM['coat'])
        shape(p, [(-118, 90), (-60, 46), (60, 46), (118, 90), (112, 340), (-112, 340)], HIM['coat']); p.poly([(-34, 46), (0, 190), (34, 46)]).both(CREAM, INK, 7)
        person(p, t, 0, -110, .92, HIM, look, mood, body=False, wide=wide, lid=.1)


def teacup(c):
    """From above: the cup is a lake, the lake turns."""
    t = c.T; s = Shot(t, c.u, 1.0 + .5 * ease(c.u), turn=-10 * c.t); f = s.figs; p = s.place
    q = ease(c.u); a = c.t * 2.6; r = 270 * (1 - .75 * q); tiny(f, t, 540 + r * cos(a), 900 + r * sin(a), .80 - .52 * q, 40 * c.t + 30 * sin(t * 2), 1., wide=1)
    p.box(-1400, -1400, 3900, 4600).fill('#C9415A'); [p.box(-1400 + 260 * i, -1400, 130, 4600).fill('#B93350') for i in range(15)]; oval(p, 540, 900, 720, 720, CREAM, 14); oval(p, 1330, 900, 170, 150, CREAM, 14); p.oval(540, 900, 600, 600).both('#E0A92E', INK, 10)
    [p.oval(540 + 660 * cos(i * pi / 9), 900 + 660 * sin(i * pi / 9), 30, 30).both('#D9432F', INK, 6) for i in range(18)]; p.oval(540, 900, 560, 560); p.c.set_operator(k.cairo.OPERATOR_CLEAR); p.c.fill_preserve(); p.c.set_operator(k.cairo.OPERATOR_OVER); p.line(INK, 12)
    return s.done(AMBER, wide=105, spiral=1., speed=1.1, breathe=5) if False else done_spiral(s, AMBER, t)


def done_spiral(s, cols, t):
    y, x = np.mgrid[0:H, 0:W].astype('f4'); d = np.hypot(x - 540, y - 900); a = np.arctan2(y - 900, x - 540); q = (d / 120 + a / (2 * pi) * 3 - t * .8) % 3; C = np.array([k.rgb(v)[::-1] for v in cols], 'f4'); i = np.floor(q).astype('i4'); e = np.clip((q - i - .5) * 40 + .5, 0, 1)[..., None]; img = C[i % 3] * (1 - e) + C[(i + 1) % 3] * e
    pl = s.place.layer(); img = k.over(img, pl); return k.over(k.over(img, s.figs.layer()), s.front.layer())


def bed(c):
    s = Shot(c.T, c.u, 1.0 + .06 * c.u); t = c.T; p, f = s.place, s.figs
    box(p, 690, 300, 300, 400, '#FBE6A8', 20); p.poly([(840, 300), (840, 700)], False).line(INK, 9); p.poly([(690, 500), (990, 500)], False).line(INK, 9); oval(p, 765, 420, 44, 44, '#F0563A', 7)
    box(p, 120, 760, 840, 700, '#B5652B', 120); [box(f, 190 + 360 * i, 940, 340, 230, '#FFFDF2', 90) for i in range(2)]
    wide = ramp(c.w('wrong'), -.05, .1); person(f, t, 540, 900, 1.0, HIM, look=(-.9 * wide, .2 * wide), lid=.45 - .4 * ease(ramp(c.t, .1, .5)), wide=wide)
    for i, (x, sk, r) in enumerate(((200, OLD['skin'], 10), (880, TEEN['skin'], -10))): q = back(ramp(c.w('wrong'), -.12 + .1 * i, .2 + .1 * i), 1.4); hand(f, t, x, lerp(1700, 1290, q), .95, r, 1 - 2 * i, sk, 'open', .5 * chat(t, i), .7, ((1, -.7), (-1, -.7))[i], i, wrist=360)
    for r in range(4):
        for i in range(6): q = 10 * sin(t * 1.8 + i * .8 + r); box(f, -40 + i * 200, 1330 + r * 180 + q, 200, 200, ('#F0563A', '#F6B63C', '#17A29C', '#F6C4BE', '#3B4C9B')[(i * 2 + r * 3) % 5], 26, 8)
    return s.done(SKY)


def crowd(f, t, c):
    for i, (n, x, y) in enumerate(((TEEN, 150, 610), (AUNT, 540, 560), (OLD, 940, 610))): talkers(f, t, x, y, .66, n, 7 + i, (-190, -210), (190, -230), big=.5)
    talkers(f, t, 90, 1090, .86, MAN, 1, (-30, -330), (255, -200), big=.66); talkers(f, t, 990, 1090, .86, LADY, 4, (-265, -200), (40, -330), big=.66)


def hands(c):
    s = Shot(c.T, c.u, 1.16 - .14 * ease(c.u)); t = c.T; coach(s.place, t, '#F8D9C0', '#B93350'); crowd(s.figs, t, c)
    person(s.figs, t, 540, 1180, .98, HIM, look=(.9 * sin(t * 2.2), -.3), wide=.7, lid=.1, mood=-.2)
    return s.done(TEAL)


def duo_hands(f, t, n, y=1010, d=300, s=.95, say=(1, 0), x=540, mood=.2, look=(0, 0), to=1, low=1700):
    for i, sg in enumerate((-1, 1)): arm(f, t, (x + sg * 330, low), (x + sg * d, y), 130, n['coat'], sg * 60, s=s, rot=-sg * 8 + 5 * sin(t * 3 + i), flip=sg, c=n['skin'], pose='chat', open_=say[i] * abs(sin(t * 11 + i)) if say[i] <= 1 else 0, mood=mood, look=(-sg * to, look[1]), seed=i * 2 + 1)


def fine(c):
    s = Shot(c.T, c.u, 1.0 + .06 * c.u); t = c.T; f = s.figs; person(f, t, 540, 940, 1.45, MAN, mood=.8, look=(0, 0), lid=.05); duo_hands(f, t, MAN, 1290, 370, .72, (0, 0), look=(0, -.6), to=.4)
    bubble(s.front, t, "I'M FINE", 730, 500, 100, (-120, 150), ramp(c.w('fine'), -.12, .1)); return s.done(MUST)


def car(c):
    s = Shot(c.T, c.u, 1.0 + .08 * c.u); t = c.T; f = s.figs; person(f, t, 540, 900, .95, MAN, mood=.8 - 1.3 * ramp(c.w('cried'), 0, .2), look=(0, 0), lid=.05)
    q = ramp(c.w('cried'), .1, 1.0)
    if q > 0: shape(f, [(598, 905 + 190 * q), (616, 945 + 190 * q), (598, 962 + 190 * q), (580, 945 + 190 * q)], '#93CEDC', 6)
    duo_hands(f, t, MAN, 1370, 285, 1.25, (1, 0) if c.w('cried') < .5 else (0, 1), look=(0, 0), low=2000); bubble(s.front, t, 'HE CRIED IN THE CAR', 540, 480, 104, (-190, 330), ramp(c.w('cried'), -.12, .1), 760); return s.done(['#C9415A', '#DB5A62', '#EA7C70'])


def haircut(c):
    s = Shot(c.T, c.u, 1.0 + .05 * c.u); t = c.T; p, f = s.place, s.figs; p.box(-300, -300, 1700, 2600).fill('#F2A7A0'); [p.box(-300, -300 + 130 * i, 1700, 62).fill('#EC948F') for i in range(20)]
    p.oval(540, 860, 500, 640); p.c.set_operator(k.cairo.OPERATOR_CLEAR); p.c.fill(); p.c.set_operator(k.cairo.OPERATOR_OVER)
    with f:
        f.oval(540, 860, 500, 640).clip(); person(f, t, 760, 640, .82, BARBER, mood=.9, look=(-.8, .5), seed=5)
        with f.at(905, 800, -30 + 8 * sin(t * 9)):
            for sg in (-1, 1): 
                with f.at(0, 0, sg * (12 + 12 * sin(t * 9))): limb(f, [(0, 60), (0, -170)], 18, '#C9D5DC', 7); f.oval(sg * 26, 92, 30, 36).line(INK, 26); f.oval(sg * 26, 92, 30, 36).line('#D9432F', 12)
        person(f, t, 480, 960, 1.12, CUT, mood=.6, look=(0, 0), lid=.02, seed=2)
    p.oval(540, 860, 500, 640).line(INK, 66); p.oval(540, 860, 500, 640).line('#F2C230', 44)
    r = k.rnd(3)
    for i in range(16): y = (r.rand() * 1500 + t * (160 + 120 * r.rand())) % 1500 + 500; x = r.uniform(180, 900); s.front.soft([(x, y), (x + 14, y + 18), (x + 4, y + 40)], False).line(CUT['hc'], 9)
    bubble(s.front, t, 'I LOVE IT', 370, 420, 100, (70, 190), ramp(c.w('loves'), -.12, .1)); return s.done(MINT)


def lawyer(c):
    s = Shot(c.T, c.u, 1.0 + .08 * c.u); t = c.T; f = s.figs; person(f, t, 690, 780, .9, CUT, mood=.6, lid=.02, seed=2); n = CUT; ring = c.w('calling') < 0
    arm(f, t, (980, 2000), (800, 1440), 150, n['coat'], 60, '#D9432F', s=1.2, rot=8, flip=1, c=n['skin'], pose='chat', look=(-1, -.2), mood=-.8, seed=3)
    arm(f, t, (200, 2000), (405, 1400), 150, n['coat'], -60, '#D9432F', s=1.3, rot=-6 + 3 * sin(t * 4), flip=-1, c=n['skin'], pose='phone', open_=0 if ring else abs(sin(t * 10)), look=(.6, 0), mood=-.8, seed=1)
    with f.at(235 + 5 * sin(t * 30) * ring, 1210, -14 + 3 * sin(t * 4)): limb(f, [(-20, -170), (-62, 0), (-20, 170)], 48, '#D9432F'); [shape(f, [(-36, 170 * v - 44), (52, 170 * v - 50), (60, 170 * v + 50), (-36, 170 * v + 44)], '#D9432F') for v in (-1, 1)]
    bubble(s.front, t, "WE'D LIKE TO SUE", 470, 480, 100, (-130, 430), ramp(c.w('calling'), 0, .2), 700); return s.done(TEAL)


def ask(c):
    s = Shot(c.T, c.u, 1.0 + .05 * c.u); t = c.T; coach(s.place, t, '#F8D272', '#D9432F'); f = s.figs; q = c.w('ask'); person(f, t, 540, 720, 1.05, HIM, look=(0, 1), tilt=5 * sin(t * 1.4), lid=.3, open_=.5 * abs(sin(t * 10)) * (q > 0)); hud = ease(ramp(q, .5, .9))
    for i, (x, y, n, r) in enumerate(((120, 1420, MAN, 20), (330, 1500, LADY, 8), (545, 1540, OLD, 0), (755, 1500, TEEN, -8), (960, 1420, CUT, -20))): hand(f, t, x, y + 24 * sin(t * 3 + i), .86, r * (1 - 1.8 * hud * (i % 2)), -1 if x > 540 else 1, n['skin'], 'chat', chat(t, i) * hud, .1, ((540 - x) / 420 * (1 - hud) + hud * (1 if i % 2 else -1), -1 + hud), i, wrist=700)
    bubble(s.front, t, 'HOME?', 800, 480, 110, (-120, 200), ramp(c.w('way'), -.1, .1)); return s.done(TOMATO)


def in_pockets(p, t, wob=0., peek=0.):
    """His two arms, ending in his own pockets (in his own measure)."""
    hh = HIM['hh']
    for sx in (-1, 1): b = wob * 14 * sin(t * 13 + sx); limb(p, [(sx * 196, hh + 200), (sx * 286, hh + 400), (sx * 150, hh + 590)], 104, HIM['coat']); limb(p, [(sx * 170 - 40, hh + 566 - sx * 8), (sx * 170 + 22, hh + 566 + sx * 34)], 20, CREAM, 6); shape(p, [(sx * 40, hh + 610), (sx * 212, hh + 570), (sx * (222 + b), hh + 730 + b), (sx * (140 + b), hh + 800 - b), (sx * 46, hh + 760)], HIM['lapel'], 8); shape(p, [(sx * 26, hh + 618), (sx * 122, hh + 556), (sx * 226, hh + 562), (sx * 214, hh + 600), (sx * 120, hh + 646)], '#160A1E', 8)
    for sx in (-1, 1):
        if peek > 0:
            for e in (-1, 1): eye(p, sx * 122 + e * 25, hh + 602 + 26 * (1 - peek), 19 * peek, (-sx * .9 if (t % 1.3) < .8 else .3 * e, 0), 1. if (t * 1.1 + sx) % 1.7 < .13 else 0.)


def point(c):
    s = Shot(c.T, c.u, 1.0 + .10 * out(c.u)); t = c.T; f = s.figs; w = c.w('point'); person(f, t, 540, 560, .92, HIM, look=(0, 1 if c.w('pockets') > -.1 else 0), wide=1, lid=.05, mood=-.4, arms=lambda p, t: in_pockets(p, t, 1. * (c.w('pockets') > 0)))
    who = [MAN, LADY, OLD, TEEN, CUT, AUNT, BARBER, GRAN, MAN, OLD]
    for i, (x, y) in enumerate(((60, 480), (1020, 520), (40, 820), (1040, 860), (70, 1160), (1010, 1200), (190, 1500), (880, 1520))):
        q = back(ramp(w, -.12 + .035 * i, .10 + .035 * i), 1.2)
        if q <= 0: continue
        tx, ty = 540 + (150 if x > 540 else -150) * .9, 1190; a = math.atan2(ty - y, tx - x); L = 260; ex, ey = lerp(x - 700 * cos(a), x, q), lerp(y - 700 * sin(a), y, q); ex -= 40 * cos(a) - 9 * sin(t * 6 + i); n = who[i]
        arm(f, t, (ex - 620 * cos(a), ey - 620 * sin(a)), (ex, ey), 100, n['coat'], 24, s=.78, rot=math.degrees(a) + 90, flip=1 if x < 540 else -1, c=n['skin'], pose='point', open_=.35 * (i % 3 == 0), look=(0, -1), mood=-.2, seed=i, wig=.3)
    return s.done(['#B93350', '#D9432F', '#F0563A'], speed=-.7)


def pockets(c):
    s = Shot(c.T, c.u, 1.0 + .08 * c.u); t = c.T; f = s.figs; q = back(ramp(c.w('own'), 0, .2))
    person(f, t, 540, -770, 2.35, HIM, arms=lambda p, t: in_pockets(p, t, 1., q), lily=False)
    bubble(s.front, t, 'SHH', 300, 610, 120, (-20, 250), ramp(c.w('hands'), 0, .15)); bubble(s.front, t, 'YOU SHH', 730, 440, 110, (90, 420), ramp(c.w('hiding'), -.1, .1)); return s.done(MUST)


def his(f, t, a, b, s=1., flipm=0, poses=('sorry', 'sorry'), mood=-.8, looks=((1, 0), (-1, 0)), opens=(0, 0), y0=1620, r=(-6, 6), x0=230, w=120, m=(None, None)):
    """His own two hands: (viewer's left, viewer's right)."""
    for i, (q, sg) in enumerate(((a, -1), (b, 1))): arm(f, t, (540 + sg * x0, y0), q, w, HIM['coat'], sg * 110, CREAM, s=s, rot=r[i] + 3 * sin(t * 2.4 + i), flip=sg, c=HIM['skin'], pose=poses[i], open_=opens[i], mood=m[i] if m[i] is not None else mood, look=looks[i], seed=11 + i)


def caught(c):
    s = Shot(c.T, c.u, 1.0 + .06 * c.u); t = c.T; f = s.figs; q = hin(c.t, .1, .4); lk = 1 if c.t > .75 else -.1; person(f, t, 540, 800, 1.1, HIM, look=(.9 * sin(c.t * 5), .6), wide=.6, lid=.15, mood=-.2)
    his(f, t, (250, lerp(2100, 1260, q)), (830, lerp(2100, 1260, q)), .95, looks=((lk, .5 * (1 - lk)), (-lk, .5)), opens=(0, 0), y0=1500); return s.done(TEAL)


def cups(c):
    s = Shot(c.T, c.u, 1.0 + .12 * c.u); t = c.T; f = s.figs; w = c.w('we'); say = 0 < w < 1.25; person(f, t, 330, 760, .92, HIM, look=(.8, .7), wide=ramp(c.w('cups'), 0, .15), lid=.1)
    arm(f, t, (120, 2100), (215, 1450), 130, HIM['coat'], -70, CREAM, s=.95, rot=-4, flip=-1, c=HIM['skin'], pose='open' if w > .2 else 'sorry', open_=.9 * ramp(w, .2, .4), look=(1, 0), mood=-1, seed=5)
    arm(f, t, (1000, 2200), (740, 1430), 190, HIM['coat'], 90, CREAM, s=1.6, rot=5, flip=1, c=HIM['skin'], pose='sorry', open_=.8 * abs(sin(t * 11)) * say, look=(-.5, .7) if w < 0 else (-.9, -.3), mood=-1, seed=8)
    bubble(s.front, t, 'WE SWITCHED THE CUPS', 560, 440, 104, (190, 420), ramp(w, -.1, .1), 800); return s.done(ROSE)


def tag(c):
    s = Shot(c.T, c.u, 1.0 + .14 * ease(c.u)); t = c.T; p, f = s.place, s.figs; p.box(-300, 1300, 1700, 1200).fill('#9CC3A4'); [p.box(-300 + 240 * i, 1300, 120, 1200).fill('#86B391') for i in range(8)]; p.poly([(-300, 1300), (1400, 1300)], False).line(INK, 11); oval(f, 480, 1300, 380, 70, CREAM, 11); cup(f, t, 480, 1130, 2.6)
    q = ramp(c.w('mine'), -.15, .22); v = cos(pi * q); f.soft([(660, 960), (720, 850), (770, 790)], False).line(INK, 9)
    with f.at(770, 790, 6 + 5 * sin(t * 2.6), 1.05):
        with f.at(0, 0, 0, max(.03, abs(v)), 1): box(f, -190, 0, 380, 170, '#F6B63C' if v > 0 else '#FFFDF2', 24, 9); f.oval(0, 26, 11, 11).fill(INK); f.text('ME' if v > 0 else 'GRANDMA', 0, 122, 84 if v > 0 else 68, WORDS, INK)
    return s.done(MUST, wide=95)


def chair(c):
    s = Shot(c.T, c.u, 1.0 + .16 * ease(c.u), y=60 * c.u); t = c.T; p, f = s.place, s.figs; p.box(-300, 1450, 1700, 1100).fill('#5A2A3F'); p.poly([(-300, 1450), (1400, 1450)], False).line(INK, 11)
    w = c.w('grandma'); see = ramp(w, .05, .2); box(f, 330, 300, 420, 480, '#E0A92E', 210); f.oval(540, 540, 172, 202).both('#9CC3A4', INK, 9)
    with f: f.oval(540, 540, 172, 202).clip(); person(f, t, 540, 540, .78, GRAN, mood=.2 + .7 * ramp(w, .5, .7), look=(-.8 * (1 - see), .6 * (1 - see)), lid=1. if .72 < w < .95 else .15)
    f.oval(540, 540, 172, 202).line(INK, 9); b = 6 * sin(t * 1.6)
    shape(f, [(280, 1400), (262, 1000), (330, 850 - b), (540, 810 - b), (750, 850 - b), (818, 1000), (800, 1400)], '#7C9A5B', 11); [oval(f, 400 + 140 * i, 950 + 90 * (i % 2), 13, 13, '#5F7D45', 6) for i in range(3)]; shape(f, [(300, 1230), (540, 1200 + b), (780, 1230), (790, 1360), (290, 1360)], '#93B26E', 10)
    for sx in (-1, 1): shape(f, [(540 + sx * 230, 1130), (540 + sx * 330, 1100), (540 + sx * 372, 1180), (540 + sx * 350, 1480), (540 + sx * 236, 1480)], '#7C9A5B', 11)
    box(f, 290, 1350, 500, 130, '#7C9A5B', 40, 11); return s.done(ROSE)


def wireless(p, t, x, y, s, b=0.):
    with p.at(x, y, 2 * sin(t * 7) * b, s * (1 + .03 * b)):
        box(p, -330, -210, 660, 420, '#D9843A', 90, 11); box(p, -290, -170, 340, 340, '#F6E3B4', 50, 9)
        for i in range(6): p.poly([(-262, -128 + 50 * i), (22, -128 + 50 * i)], False).line('#8A4A22', 13)
        oval(p, 185, -70, 84, 84, CREAM, 9); a = -.8 + .9 * sin(t * .8); p.poly([(185, -70), (185 + 66 * sin(a), -70 - 66 * cos(a))], False).line('#D9432F', 12); [oval(p, 135 + 100 * i, 100, 34, 34, '#F2C230', 8) for i in range(2)]; limb(p, [(220, -215), (320, -470)], 11, CREAM, 6)


def radio(c):
    s = Shot(c.T, c.u, 1.0 + .10 * c.u); t = c.T; f = s.figs; b = c.pulse(); wireless(f, t, 540, 860, 1.2, b); q = ramp(c.w('song'), -.2, .1)
    for i, (x, n) in enumerate(((140, MAN), (400, LADY), (690, OLD), (950, TEEN))): hand(f, t, x, 1560 + 20 * b * (i % 2), .9, (540 - x) * .03, -1 if x > 540 else 1, n['skin'], 'chat', chat(t, i) * (1 - q), .2 + .5 * q, (lerp((-1, 1, -1, 1)[i], (540 - x) / 400, q), -q), i, wrist=600)
    return s.done(TOMATO, wide=110, speed=.9)


KIN = [MAN, LADY, OLD, TEEN, CUT, AUNT, BARBER, GRAN, P['red'], P['tall'], P['dad'], P['pal']]


def field(f, t, c, up, rows=((640, .42, 7), (900, .62, 6), (1270, .92, 5)), sing=0., gap=True):
    for r, (y, s, n) in enumerate(rows):
        for i in range(n):
            x = 540 + (i - (n - 1) / 2) * 1180 / n + (r % 2) * 40; j = r * 3 + i * 5; g = back(clamp(up * 2.2 - .28 * r - .06 * ((i * 3) % n)), 1.3); b = c.pulse(.3) if (i + r + c.near()) % 2 else 0
            if g > 0: q = KIN[j % 12]; hand(f, t, x, y + 300 * s + 1300 * (1 - g) - 34 * b, s, 9 * sin(t * 2.2 + r + i * .3), -1 if x > 540 else 1, q['skin'], 'open', sing * (.35 + .5 * c.level), .9, (0, -.3), j, mix=('fist', 1 - clamp(g * 1.2) + .0) if g < .9 else ('chat', b), wrist=2000)


def grow(c):
    """The song, in the clear: they all stop talking and come up like flowers."""
    s = Shot(c.T, c.u, 1.14 - .14 * ease(c.u * 1.3)); t = c.T; f = s.figs; up = ramp(c.t, -.1, 1.5); field(f, t, c, up, sing=1.)
    y = lerp(1330, 1150, ease(ramp(c.t, .2, 1.4))); person(f, t, 540, y - 14 * c.pulse(.3), 1.0, HIM, wide=.9, mood=.9, lid=.05, tilt=5 * sin(t * 7.33), look=(0, -.4), open_=.0)
    return s.done(TOMATO if c.t < 1.72 else ['#17A29C', '#45BFAE', '#8AD8BE'], wide=120, speed=1.0)


def garden(c):
    """Five worlds, one song."""
    s = Shot(c.T, c.u, 1.18 - .16 * ease(c.u), turn=4 * sin(c.T * .6)); t = c.T; f = s.figs; b = c.pulse(); W5 = [(540, 860, 235, '#F8D272'), (235, 540, 180, '#93CEDC'), (850, 560, 190, '#C9415A'), (235, 1210, 190, '#9DD8B4'), (850, 1230, 195, '#8E6AA8')]
    for i, (x, y, r, col) in enumerate(W5):
        q = hin(c.t, .10 * i, .3); x, y = x + 16 * sin(t + i * 2), y + 16 * cos(t * 1.2 + i)
        if q <= 0: continue
        with f.at(x, y, 0, q * (1 + .035 * b)):
            f.oval(0, 0, r, r).both(col, INK, 14)
            with f:
                f.oval(0, 0, r - 5, r - 5).clip(); z = r / 235
                if i == 1: [f.poly([(a, h_), (a - 14, h_ + 46)], False).line('#FFFFFF', 9) for a, h_ in ((-150 + 43 * n, (n * 97 + t * 420) % 460 - 230) for n in range(9))]
                if i == 3: f.c.rotate(pi)
                person(f, t, 0, 10, .78 * z, HIM, lid=.15, look=(0, 0), mood=.3)
                if i == 0: [hand(f, t, sg * 170, 250, .5, -sg * 10, sg, KIN[sg + 2]['skin'], 'open', .5, .8, (-sg, 0), sg + 3, wrist=200) for sg in (-1, 1)]
                if i == 1: shape(f, [(-150, -70), (-100, -150), (0, -180), (100, -150), (150, -70), (75, -90), (0, -70), (-75, -90)], '#F0563A', 8)
                if i == 2: [shape(f, [(sg * 260, -260), (sg * 60, -260), (sg * 96, 0), (sg * 150, 260), (sg * 260, 260)], '#8E1F3C', 9) for sg in (-1, 1)]
                if i == 4: shape(f, [(-52, -110), (0, -200), (52, -110)], '#F2C230', 8)
            f.oval(0, 0, r, r).line(INK, 14)
    return s.done(['#3B4C9B', '#4A62B3', '#6A86CB'], wide=70, speed=.8)


def tap(c):
    s = Shot(c.T, c.u, 1.0 + .06 * c.u); t = c.T; f = s.figs; b = c.pulse(.22); odd = c.near() % 2; person(f, t, 540, 740, 1.15, HIM, lid=1., mood=.7, tilt=6 * sin(t * 7.33))
    his(f, t, (225, 1340 - 90 * (1 - b if odd else 1) * .8), (855, 1340 - 90 * (1 - b if not odd else 1) * .8), .82, poses=('chat', 'chat'), mood=.9, looks=((1, .6), (-1, .6)), r=(24, -24), y0=1560); cup(f, t, 540, 1330 + 10 * b, 1.7, 4 * b * (1 if odd else -1)); return s.done(MUST, wide=100, speed=.9)


def still(c):
    """The rings leave his eyes for a moment."""
    s = Shot(c.T, c.u, 1.0 + .10 * c.u); t = c.T; f = s.figs; w = c.w('still'); calm = w > -.05; h = dict(HIM); person(f, t, 540, 870, 1.75, h, lid=.12, mood=.35 * calm, wide=.3)
    if calm:
        with f.at(540, 870, 0, 1.75):
            for sx in (-1, 1): eye(f, sx * 48, -4, 45.7, (0, 0), 1. if w < .06 else .1, False, t, .46, HIM['skin'])
    his(f, t, (170, 1500), (910, 1500), .9, poses=('chat', 'chat'), mood=.8, looks=((1, -.7), (-1, -.7)), y0=2000, r=(12, -12)); return s.done(TEAL, wide=110, speed=.4)


# ---- the two doors ---------------------------------------------------------------------------------------------------
def door(p, t, x, y, w, h, col, letter, open_=0., glow='#FFE79A'):
    """It stands on (x, y), its bottom middle."""
    box(p, x - w / 2 - 22, y - h - 22, w + 44, h + 22, CREAM, 14); box(p, x - w / 2, y - h, w, h, glow, 4); q = 1 - .82 * open_; d = 46 * open_ * h / 500
    shape(p, [(x - w / 2, y - h), (x - w / 2 + w * q, y - h - d), (x - w / 2 + w * q, y + d), (x - w / 2, y)], col, 9, False); e = x - w / 2 + w * q
    with p.at(x - w / 2 + w * q / 2, y - h * .56, 0, max(.1, q), 1): p.text(letter, 0, h * .13, h * .36, FAT, CREAM)
    oval(p, e - 22 * q, y - h * .42, 11 * max(.4, q), 13, '#F2C230', 6)


def doors(c):
    s = Shot(c.T, c.u, 1.12 - .10 * ease(c.u)); t = c.T; f = s.figs; q = back(ramp(c.t, 0, .5), 1.1); o_ = ease(ramp(c.w('open'), -.15, .3)); hand(f, t, 540, lerp(2700, 1990, q), 3.7, 0, 1, KIN[1]['skin'], 'open', face=False, wig=.35)
    d = hin(c.t, c.w0('two') - .1, .3); y = lerp(1950, 1385, q)
    if d > 0:
        for sx, l, col in ((-1, 'A', '#17A29C'), (1, 'B', '#D9432F')):
            with f.at(540 + sx * 235, y, 0, 1, d): door(f, t, 0, 0, 230, 440, col, l, o_); oval(f, 0, -520, 56, 56, col, 10); f.text(l, 0, -490, 86, FAT, CREAM)
    tiny(f, t, 540, y - 262, .40, walk=1., look=(0, -1), wide=1); return s.done(['#3B4C9B', '#4A62B3', '#6A86CB'], wide=110, speed=.9)


def letter(p, l, t, col): 
    with p.at(190, 420, -6 + 3 * sin(t * 3)): oval(p, 0, 0, 108, 108, col, 12); p.text(l, 0, 62, 176, FAT, CREAM)


def rain(c):
    s = Shot(c.T, c.u, 1.0 + .16 * ease(c.u)); t = c.T; p, f = s.place, s.figs; p.box(-300, 1340, 1700, 1200).fill('#2C6E8F'); p.poly([(-300, 1340), (1400, 1340)], False).line(INK, 11); box(p, 730, 330, 250, 300, '#E0A92E', 10); box(p, 760, 360, 190, 240, '#9DD8B4', 6)
    limb(p, [(150, 1340), (150, 820)], 20, '#8A4A22'); shape(p, [(60, 830), (100, 660), (200, 660), (240, 830)], '#F6B63C'); shape(f, [(330, 1420), (320, 1130), (420, 1060), (860, 1060), (960, 1130), (950, 1420)], '#D9432F', 11)
    person(f, t, 640, 900, .92, OLD, mood=.7, look=(-.2, 0), lid=.3); arm(f, t, (800, 1230), (900, 1040), 84, OLD['coat'], 40, s=.55, rot=0, flip=1, c=OLD['skin'], pose='fist', face=False, wig=0); limb(f, [(900, 1010), (890, 560)], 14, '#8A4A22', 7)
    shape(f, [(520, 640), (600, 470), (880, 380), (1140, 480), (1220, 640), (1110, 600), (1000, 640), (880, 600), (760, 640), (640, 600)], '#F2C230', 11)
    for i, x in enumerate((60, 330, 620, 900)): g = 14 * sin(t * 1.3 + i); shape(s.front, [(x - 170, 250), (x - 150, 170 + g), (x - 40, 130), (x + 60, 160 - g), (x + 170, 190), (x + 160, 270), (x, 290 + g)], '#F4F7F2', 10)
    r = k.rnd(9)
    for i in range(70): x, v = r.uniform(-60, 1140), r.uniform(1100, 1500); y = (r.rand() * 1700 + t * v) % 1500 + 260; s.front.poly([(x, y), (x - 9, y + 62)], False).line('#EAF6F5', 8, .85)
    [s.front.oval(200 + 230 * i, 1480 + 70 * (i % 2), 60 * ((t * 1.3 + i * .37) % 1), 16 * ((t * 1.3 + i * .37) % 1)).line('#BFE3E0', 6) for i in range(5)]
    bubble(s.front, t, 'LOVELY DAY', 375, 690, 78, (170, 190), ramp(c.w('raining'), .1, .3)); letter(s.front, 'A', t, '#17A29C'); return s.done(SKY)


def clap(c):
    s = Shot(c.T, c.u, 1.0 + .16 * ease(c.u)); t = c.T; f = s.figs; names = [(AUNT, 170), (TEEN, 420), (MAN, 670), (LADY, 920)]
    for r, (y, sc, off) in enumerate(((700, .58, 0), (1000, .70, 120), (1340, .84, -10))):
        for i in range(4):
            n = KIN[(i * 5 + r * 3 + (r > 1) * 0) % 12]; x = 130 + i * 270 + off * (1 if i < 3 else .6); z = abs(sin(t * 12 + i * 1.7 + r)); person(f, t, x, y, sc, n, mood=.9, open_=.75 * (.5 + .5 * sin(t * 6 + i)), look=((540 - x) / 900, .4), seed=i + r)
            for sg in (-1, 1): hand(f, t, x + sg * (26 + 62 * z) * sc, y + 455 * sc, .46 * sc / .7, -sg * 14, sg, n['skin'], 'chat', face=False, wig=.2, wrist=220)
    for sg in (-1, 1): b = 12 * sin(t * 1.4); shape(s.front, [(540 + sg * 760, 60), (540 + sg * 330, 60), (540 + sg * (380 + b), 500), (540 + sg * 480, 900), (540 + sg * (420 - b), 1900), (540 + sg * 760, 1900)], '#B3202E', 12); [s.front.soft([(540 + sg * (430 + 50 * i), 80), (540 + sg * (450 + 46 * i), 600), (540 + sg * (500 + 20 * i), 1900)], False).line('#7E1226', 9) for i in range(2)]
    bubble(s.front, t, "IT'S HIM!", 640, 470, 116, (60, 210), ramp(c.w('know'), -.1, .1)); letter(s.front, 'B', t, '#D9432F'); return s.done(MUST, speed=1.)


def pick(c):
    s = Shot(c.T, c.u, 1.0 + .04 * c.u); t = c.T; f = s.figs; w = c.w('trust'); said = ramp(w, -.05, .2)
    for sx, l, col in ((-1, 'A', '#17A29C'), (1, 'B', '#D9432F')): door(f, t, 540 + sx * 345, 1010, 270, 560, col, l, .25 + .12 * sin(t * 2 + sx), '#FFE79A')
    person(f, t, 540, 1010, 1.05, HIM, look=(0, 0) if w < .2 else ((-.9, .2) if (t % 1.6) < .8 else (.9, .2)), lid=.25, mood=-.1); q = said; o_ = [abs(sin(t * 11)) * ((t * 1.25 + i) % 1.4 < .7) for i in range(2)]
    his(f, t, (235, 1440), (845, 1440), .86, poses=('point', 'point'), mood=-.4, looks=((1, 0), (-1, 0)), opens=o_, r=(-20, 20), y0=1800, m=(-.5, -.5))
    a = hin(c.t, c.w0('pick') - .05, .25)
    with s.front.at(540, 392, -3 + 2 * sin(t * 3), a): title(s.front, 'A or B?', 0, 0, 170, '#FFD84A')
    a = hin(c.w('hands'), .62, .2)
    if a > 0:
        with s.front.at(540, 1560, 0, a): title(s.front, 'the comments decide', 0, 0, 78, '#FFD84A', WORDS)
    return s.done(TEAL, wide=90)
